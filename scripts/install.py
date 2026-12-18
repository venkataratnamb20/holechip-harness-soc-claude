#!/usr/bin/env python3
"""Install the npu harness for Claude Code, Codex, Cursor and Antigravity.

Run it from a checkout of the plugin repository (``install.sh`` and
``install.ps1`` are thin wrappers)::

    python3 scripts/install.py --target all --project-dir ~/chips/my-npu

What each target does:

* ``claude``: adds the ``holechip`` marketplace and installs ``npu@holechip``
  with the ``claude`` CLI, or explains the app route when the CLI is missing.
* ``codex``: adds the marketplace with ``codex plugin marketplace add``; the
  plugin is then installed from Codex's ``/plugins`` list.
* ``cursor``: copies the skills (as ``npu-<skill>``), the always-on rule and the
  guard hook into ``.cursor/`` of the project (``--scope project``) or of the
  home folder (``--scope user``).
* ``antigravity``: installs with ``agy plugin install`` when ``agy`` is on PATH,
  otherwise copies the skills into ``.agents/skills/`` (project) or
  ``~/.gemini/config/skills/`` (user).

Unless ``--no-cli`` is given, the npu CLIs (``npu-state``, ``npu-gate``,
``npu-trace``, ``npu-guard``, ``npu-source``, ``npu-perf``, ``npu-lint``) are installed first
with pipx or pip, because the
skills and hooks of every tool call them. ``--dry-run`` prints the plan only.

The module uses the standard library only, so it runs before anything else is
installed.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import shlex
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

REPO = "venkataratnamb20/holechip-harness-soc-claude"
MARKETPLACE = "holechip"
PLUGIN = "npu"
PYTHON = sys.executable or "python3"
ROOT = Path(__file__).resolve().parents[1]
TARGETS = ("claude", "codex", "cursor", "antigravity")
GUARD_MATCHER = "Write|Delete"

Which = Callable[[str], "str | None"]
Runner = Callable[[list[str]], int]

# A frontmatter `name:` line, and a Claude Code dynamic command `!`cmd``.
_NAME = re.compile(r"^name:[ \t]*(\S+)[ \t]*$", re.MULTILINE)
_DYNAMIC = re.compile(r"!`([^`]+)`")


# ------------------------------------------------------------------ actions


@dataclass(frozen=True)
class Run:
    """Run a command.

    Attributes:
        argv: The command and its arguments.
    """

    argv: tuple[str, ...]


@dataclass(frozen=True)
class Note:
    """Tell the user something they must do themselves.

    Attributes:
        text: The message.
    """

    text: str


@dataclass(frozen=True)
class CopySkills:
    """Copy every plugin skill, rendered for a tool other than Claude Code.

    Attributes:
        root: The plugin checkout.
        dest: The skills folder of the target tool.
    """

    root: Path
    dest: Path


@dataclass(frozen=True)
class CopyFile:
    """Copy one text file, writing the plugin root in for ``<plugin root>``.

    Attributes:
        src: The file to copy.
        dest: Where it goes.
        root: The plugin checkout.
    """

    src: Path
    dest: Path
    root: Path


@dataclass(frozen=True)
class MergeHooks:
    """Add the npu guard to a Cursor ``hooks.json``.

    Attributes:
        path: The ``hooks.json`` file (created if missing).
        command: The guard command line.
    """

    path: Path
    command: str


Action = Run | Note | CopySkills | CopyFile | MergeHooks


def describe(action: Action) -> str:
    """Return a one-line description of an action.

    Args:
        action: A planned action.

    Returns:
        The description printed before the action runs, or for ``--dry-run``.
    """
    match action:
        case Run(argv):
            return "run: " + " ".join(argv)
        case Note(text):
            return "note: " + text
        case CopySkills(_, dest):
            return f"copy skills to {dest}"
        case CopyFile(src, dest, _):
            return f"copy {src} to {dest}"
        case MergeHooks(path, _):
            return f"merge the npu guard into {path}"
    raise TypeError(f"not an install action: {action!r}")


# ------------------------------------------------------------------ rendering


def prefixed(name: str) -> str:
    """Return a skill name with exactly one ``npu-`` prefix.

    Cursor and Antigravity have no plugin namespace, so the prefix keeps the
    copies from clashing with other skills (``gate`` becomes ``npu-gate``).

    Args:
        name: A skill name, prefixed or not.

    Returns:
        The prefixed name.
    """
    return "npu-" + name.removeprefix("npu-")


def _instruction(match: re.Match[str]) -> str:
    """Turn a dynamic command into a plain instruction, dropping its fallback.

    Args:
        match: A ``!`cmd``` match.

    Returns:
        ``Run `cmd` and read its output before going on.``
    """
    command = match.group(1).split(" || ", 1)[0].strip()
    return f"Run `{command}` and read its output before going on."


def render_skill(text: str, skill_dir: Path, plugin_root: Path) -> str:
    """Render a SKILL.md for a tool that does not expand Claude Code syntax.

    Replaces ``${CLAUDE_SKILL_DIR}`` and ``${CLAUDE_PLUGIN_ROOT}`` with real
    paths, prefixes the frontmatter name, and turns each dynamic command into
    an instruction to run it.

    Args:
        text: The SKILL.md text.
        skill_dir: The folder the rendered skill lives in.
        plugin_root: The plugin checkout.

    Returns:
        The rendered text.
    """
    text = text.replace("${CLAUDE_SKILL_DIR}", str(skill_dir))
    text = text.replace("${CLAUDE_PLUGIN_ROOT}", str(plugin_root))
    text = _NAME.sub(lambda m: f"name: {prefixed(m.group(1))}", text, count=1)
    return _DYNAMIC.sub(_instruction, text)


def copy_skills(root: Path, dest: Path) -> list[Path]:
    """Copy every skill of the plugin into another tool's skills folder.

    Each skill folder is copied whole (scripts, templates, references) under
    its ``npu-`` name, then its SKILL.md is rendered in place. Copying again
    overwrites the earlier copies.

    Args:
        root: The plugin checkout.
        dest: The target skills folder.

    Returns:
        The skill folders written, in name order.
    """
    sources = sorted(p.parent for p in (root / "skills").glob("*/SKILL.md"))
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    copied = []
    for source in sources:
        target = dest / prefixed(source.name)
        shutil.copytree(source, target, dirs_exist_ok=True, ignore=ignore)
        skill = target / "SKILL.md"
        text = (source / "SKILL.md").read_text(encoding="utf-8")
        skill.write_text(render_skill(text, target, root), encoding="utf-8")
        copied.append(target)
    return copied


# ------------------------------------------------------------------ cursor hooks


def merge_cursor_hooks(existing: dict | None, command: str) -> dict:
    """Add the guard to a Cursor hooks document without dropping other hooks.

    Args:
        existing: The parsed ``hooks.json``, or None when there is none.
        command: The guard command line.

    Returns:
        A new document with the guard on shell commands and file writes. A
        hook that already runs the same command is not added twice.
    """
    merged = copy.deepcopy(existing) if existing else {}
    merged.setdefault("version", 1)
    hooks = merged.setdefault("hooks", {})
    wanted = {
        "beforeShellExecution": {"command": command},
        "preToolUse": {"command": command, "matcher": GUARD_MATCHER},
    }
    for event, entry in wanted.items():
        entries = hooks.setdefault(event, [])
        if all(item.get("command") != command for item in entries):
            entries.append(entry)
    return merged


# ------------------------------------------------------------------ plans


def cli_command(root: Path, which: Which) -> tuple[str, ...]:
    """Return the command that installs the four npu CLIs.

    Args:
        root: The plugin checkout (it is a pip-installable package).
        which: Finds a program on PATH.

    Returns:
        ``pipx install`` when pipx is available, otherwise ``pip install``
        (with ``--user`` outside a virtual environment).
    """
    if which("pipx"):
        return ("pipx", "install", "--force", str(root))
    user = () if sys.prefix != sys.base_prefix else ("--user",)
    return (PYTHON, "-m", "pip", "install", *user, str(root))


def _claude(which: Which) -> list[Action]:
    """Plan the Claude Code install.

    Args:
        which: Finds a program on PATH.

    Returns:
        The marketplace and install commands, or a note for the app route.
    """
    if which("claude"):
        return [
            Run(("claude", "plugin", "marketplace", "add", REPO)),
            Run(("claude", "plugin", "install", f"{PLUGIN}@{MARKETPLACE}")),
        ]
    return [
        Note(
            "claude CLI not found. In Claude Code run `/plugin marketplace add "
            f"{REPO}` then `/plugin install {PLUGIN}@{MARKETPLACE}`; in the "
            f"Claude app use Add marketplace with {REPO}."
        )
    ]


def _codex(which: Which) -> list[Action]:
    """Plan the Codex install.

    Args:
        which: Finds a program on PATH.

    Returns:
        The marketplace command and the install step, or a note.
    """
    install = (
        f"Then open Codex, run /plugins, pick the {MARKETPLACE} marketplace and install {PLUGIN}."
    )
    if which("codex"):
        return [Run(("codex", "plugin", "marketplace", "add", REPO)), Note(install)]
    return [Note(f"codex CLI not found. Run `codex plugin marketplace add {REPO}`. {install}")]


def _cursor(scope: str, project: Path, home: Path, root: Path) -> list[Action]:
    """Plan the Cursor install.

    Args:
        scope: ``project`` or ``user``.
        project: The chip project folder.
        home: The user's home folder.
        root: The plugin checkout.

    Returns:
        Copies of the skills (and, for a project, the rule) and the guard hook.
    """
    base = (project if scope == "project" else home) / ".cursor"
    guard = shlex.quote(str(root / "scripts" / "cli" / "npu-guard")) + " --hook"
    actions: list[Action] = [CopySkills(root, base / "skills")]
    if scope == "project":
        rule = "npu-harness.mdc"
        actions.append(CopyFile(root / "rules" / rule, base / "rules" / rule, root))
    actions.append(MergeHooks(base / "hooks.json", guard))
    return actions


def _antigravity(scope: str, project: Path, home: Path, root: Path, which: Which) -> list[Action]:
    """Plan the Antigravity install.

    Args:
        scope: ``project`` or ``user``.
        project: The chip project folder.
        home: The user's home folder.
        root: The plugin checkout.
        which: Finds a program on PATH.

    Returns:
        The native plugin install, or a copy of the skills.
    """
    if which("agy"):
        return [Run(("agy", "plugin", "install", f"https://github.com/{REPO}"))]
    if scope == "project":
        return [CopySkills(root, project / ".agents" / "skills")]
    return [CopySkills(root, home / ".gemini" / "config" / "skills")]


def plan(
    target: str,
    scope: str,
    project: Path,
    home: Path,
    root: Path,
    which: Which,
    *,
    cli: bool,
) -> list[Action]:
    """Plan an install.

    Args:
        target: One of TARGETS, or ``all``.
        scope: ``project`` or ``user`` (Cursor and Antigravity copies only;
            Claude Code and Codex plugins are always per user).
        project: The chip project folder.
        home: The user's home folder.
        root: The plugin checkout.
        which: Finds a program on PATH.
        cli: Install the eight CLIs first.

    Returns:
        The actions, in order.
    """
    builders = {
        "claude": lambda: _claude(which),
        "codex": lambda: _codex(which),
        "cursor": lambda: _cursor(scope, project, home, root),
        "antigravity": lambda: _antigravity(scope, project, home, root, which),
    }
    targets: Iterable[str] = TARGETS if target == "all" else (target,)
    actions: list[Action] = [Run(cli_command(root, which))] if cli else []
    for name in targets:
        actions.extend(builders[name]())
    return actions


# ------------------------------------------------------------------ applying


def _merge_hooks(path: Path, command: str) -> None:
    """Merge the guard into a hooks file, creating it if needed.

    Args:
        path: The ``hooks.json`` file.
        command: The guard command line.
    """
    existing = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    path.parent.mkdir(parents=True, exist_ok=True)
    merged = merge_cursor_hooks(existing, command)
    path.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")


def _copy_file(src: Path, dest: Path, root: Path) -> None:
    """Copy a text file with the plugin root written in, creating the folder.

    Args:
        src: The file to copy.
        dest: Where it goes.
        root: The plugin checkout, written in for ``<plugin root>``.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    text = src.read_text(encoding="utf-8").replace("<plugin root>", str(root))
    dest.write_text(text, encoding="utf-8")


def _perform(action: Action, run: Runner) -> int:
    """Carry out one action.

    Args:
        action: The action.
        run: Runs a command and returns its exit code.

    Returns:
        The exit code (0 for everything but a failed command).
    """
    match action:
        case Run(argv):
            return run(list(argv))
        case CopySkills(root, dest):
            copy_skills(root, dest)
        case CopyFile(src, dest, root):
            _copy_file(src, dest, root)
        case MergeHooks(path, command):
            _merge_hooks(path, command)
    return 0


def apply(actions: Sequence[Action], run: Runner, out: TextIO) -> int:
    """Carry out a plan, stopping at the first failed command.

    Args:
        actions: The plan.
        run: Runs a command and returns its exit code.
        out: Where progress is printed.

    Returns:
        0, or the exit code of the command that failed.
    """
    for action in actions:
        print(describe(action), file=out)
        code = _perform(action, run)
        if code:
            print(f"  failed with exit code {code}", file=out)
            return code
    return 0


# ------------------------------------------------------------------ command line


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    """Parse the command line.

    Args:
        argv: The arguments, or None for ``sys.argv[1:]``.

    Returns:
        The parsed options.
    """
    parser = argparse.ArgumentParser(
        description="Install the npu harness for Claude Code, Codex, Cursor and Antigravity."
    )
    parser.add_argument("--target", choices=(*TARGETS, "all"), default="all")
    parser.add_argument(
        "--scope",
        choices=("project", "user"),
        default="project",
        help="where Cursor and Antigravity copies go (default: project)",
    )
    parser.add_argument(
        "--project-dir",
        type=Path,
        default=Path.cwd(),
        help="the chip project folder (default: the current folder)",
    )
    parser.add_argument("--no-cli", action="store_true", help="do not install the CLIs")
    parser.add_argument("--dry-run", action="store_true", help="print the plan only")
    return parser.parse_args(argv)


def main(
    argv: Sequence[str] | None = None,
    *,
    which: Which | None = None,
    run: Runner | None = None,
) -> int:
    """Run the installer.

    Args:
        argv: The arguments, or None for ``sys.argv[1:]``.
        which: Finds a program on PATH (default ``shutil.which``).
        run: Runs a command (default ``subprocess.call``).

    Returns:
        The exit code.
    """
    args = parse_args(argv)
    actions = plan(
        args.target,
        args.scope,
        args.project_dir.resolve(),
        Path.home(),
        ROOT,
        which or shutil.which,
        cli=not args.no_cli,
    )
    if args.dry_run:
        for action in actions:
            print(describe(action))
        return 0
    return apply(actions, run or (lambda command: subprocess.call(command)), sys.stdout)


if __name__ == "__main__":
    sys.exit(main())
