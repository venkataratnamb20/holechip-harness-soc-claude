#!/usr/bin/env python3
"""Plugin self-check for the npu Claude Code plugin (standard library only).

Usage::

    python3 scripts/plugin_health.py [PLUGIN_ROOT] [--json] [--no-claude]

Checks whatever exists, so it works while the plugin is being built:

* ``.claude-plugin/plugin.json`` is valid JSON with a ``name``;
* every ``skills/<dir>/SKILL.md`` has frontmatter whose ``name`` equals the
  folder, a ``description`` that starts with "Use when" (warning) and has at
  most 1,024 characters, a body under 500 lines, every
  ``${CLAUDE_SKILL_DIR}/...`` file it references, and (capability skills)
  the contract's section-9 headings (warning); command skills
  (``disable-model-invocation: true``) need an ``argument-hint`` (warning);
* ``agents/*.md`` have ``name`` (warning if it differs from the file name),
  ``description``, ``model`` in opus/sonnet/haiku/inherit, and every listed
  skill exists;
* ``hooks/hooks.json`` is valid, uses known events, and every
  ``${CLAUDE_PLUGIN_ROOT}/scripts/cli/...`` command exists and is executable;
* there is no top-level ``bin/`` folder: claude.ai and Cowork refuse a plugin
  that has one, so the CLIs live in ``scripts/cli/``;
* the Codex, Cursor and Antigravity manifests and the Codex marketplace, when
  present, are valid JSON, name the same plugin at the same version as
  ``.claude-plugin/plugin.json`` and point at paths that exist; and
  ``pyproject.toml`` and ``npu_harness.__version__`` carry that version too;
* every MCP config (``.mcp.json`` and each file a manifest's ``mcpServers``
  names) is a JSON object with an ``mcpServers`` map whose servers have a
  ``command`` (with ``args`` a list of strings) or a ``url``, and every
  ``${CLAUDE_PLUGIN_ROOT}/scripts/cli/...`` they reference exists;
* ``claude plugin validate --strict`` passes, when the ``claude`` binary is
  on PATH (skipped with ``--no-claude``).

The report lists errors, warnings and notes; the exit code is 1 when there
is at least one error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, TextIO

DESCRIPTION_LIMIT = 1024
BODY_LIMIT = 500
MODELS = ("opus", "sonnet", "haiku", "inherit")
SECTIONS = ("Purpose", "Inputs", "Outputs", "Procedure", "Quality checks", "Pitfalls")
HOOK_EVENTS = frozenset(
    {
        "SessionStart",
        "Setup",
        "UserPromptSubmit",
        "UserPromptExpansion",
        "PreSkillShellCommand",
        "PreToolUse",
        "PermissionRequest",
        "PermissionDenied",
        "PostToolUse",
        "PostToolUseFailure",
        "PostToolBatch",
        "Notification",
        "MessageDisplay",
        "SubagentStart",
        "SubagentStop",
        "TaskCreated",
        "TaskCompleted",
        "Stop",
        "StopFailure",
        "Interrupt",
        "TeammateIdle",
        "InstructionsLoaded",
        "ConfigChange",
        "CwdChanged",
        "DirectoryAdded",
        "FileChanged",
        "WorktreeCreate",
        "WorktreeRemove",
        "PreCompact",
        "PostCompact",
        "PreModelSwitch",
        "PostModelSwitch",
        "Elicitation",
        "ElicitationResult",
        "SessionEnd",
    }
)

_KEY = re.compile(r"^([A-Za-z0-9_-]+):\s*(.*)$")
_ITEM = re.compile(r"^\s+-\s*(.*)$")
_SKILL_REF = re.compile(r"\$\{CLAUDE_SKILL_DIR\}/([A-Za-z0-9_./-]+)")
_BIN_REF = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/((?:scripts/cli|bin)/[A-Za-z0-9_.-]+)")
_HEADING = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)


@dataclass(frozen=True)
class Finding:
    """One health-check result.

    Attributes:
        level: ``error``, ``warning`` or ``info``.
        where: File or component the finding is about.
        message: What is wrong (or, for info, what happened).
    """

    level: str
    where: str
    message: str


# --------------------------------------------------------------------------
# Frontmatter (a small YAML subset)
# --------------------------------------------------------------------------


def _unquote(value: str) -> str:
    """Strip matching single or double quotes."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def _inline_list(value: str) -> list[str]:
    """Parse ``[a, 'b', "c"]``."""
    inner = value[1:-1].strip()
    return [_unquote(item.strip()) for item in inner.split(",")] if inner else []


def _block(lines: list[str], start: int) -> tuple[list[str], int]:
    """Collect the indented lines that follow a key."""
    collected: list[str] = []
    index = start
    while index < len(lines) and (lines[index].startswith((" ", "\t")) or not lines[index]):
        collected.append(lines[index])
        index += 1
    while collected and not collected[-1].strip():
        collected.pop()
    return collected, index


def _parse_value(raw: str, block: list[str]) -> Any:
    """Turn a key's inline value plus its indented block into a value."""
    if raw in (">", ">-", "|", "|-"):
        texts = [line.strip() for line in block]
        return (" " if raw.startswith(">") else "\n").join(texts)
    if raw.startswith("[") and raw.endswith("]"):
        return _inline_list(raw)
    if not raw and block and all(_ITEM.match(line) for line in block if line.strip()):
        return [_unquote(_ITEM.match(line).group(1).strip()) for line in block if line.strip()]
    return _unquote(raw)


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str, str | None]:
    """Parse the frontmatter subset used by skills and agents.

    Supported: ``key: value`` (optionally quoted), inline lists ``[a, b]``,
    block lists (``- item`` lines), folded (``>``, ``>-``) and literal
    (``|``, ``|-``) block scalars, blank lines and ``#`` comments.

    Args:
        text: The whole Markdown file.

    Returns:
        ``(metadata, body, error)``; on error the metadata is empty.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text, "missing frontmatter"
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return {}, text, "unterminated frontmatter"
    head = lines[1:end]
    meta: dict[str, Any] = {}
    index = 0
    while index < len(head):
        line = head[index]
        if not line.strip() or line.lstrip().startswith("#"):
            index += 1
            continue
        match = _KEY.match(line)
        if not match:
            return {}, text, f"cannot parse frontmatter line '{line.strip()}'"
        block, index = _block(head, index + 1)
        meta[match.group(1)] = _parse_value(match.group(2).strip(), block)
    body = "\n".join(lines[end + 1 :])
    return meta, body + ("\n" if body else ""), None


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------


def check_manifest(root: Path) -> tuple[Finding, ...]:
    """Check ``.claude-plugin/plugin.json``.

    Args:
        root: Plugin root.

    Returns:
        Findings.
    """
    where = ".claude-plugin/plugin.json"
    path = root / where
    if not path.is_file():
        return (Finding("error", where, "plugin.json is missing"),)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return (Finding("error", where, f"not valid JSON: {exc}"),)
    if not isinstance(data, dict) or not data.get("name"):
        return (Finding("error", where, "plugin.json needs a 'name'"),)
    return ()


def _skill_findings(skill_dir: Path) -> list[Finding]:
    """Check one skill folder."""
    where = f"skills/{skill_dir.name}/SKILL.md"
    path = skill_dir / "SKILL.md"
    if not path.is_file():
        return [Finding("error", where, "SKILL.md is missing")]
    meta, body, error = parse_frontmatter(path.read_text(encoding="utf-8"))
    if error:
        return [Finding("error", where, error)]
    found: list[Finding] = []
    name = meta.get("name")
    if name != skill_dir.name:
        found.append(
            Finding("error", where, f"name '{name}' does not match folder '{skill_dir.name}'")
        )
    description = str(meta.get("description", ""))
    if not description.startswith("Use when"):
        found.append(Finding("warning", where, "description should start with 'Use when'"))
    if len(description) > DESCRIPTION_LIMIT:
        message = f"description is {len(description)} characters (max {DESCRIPTION_LIMIT})"
        found.append(Finding("error", where, message))
    body_lines = len(body.splitlines())
    if body_lines >= BODY_LIMIT:
        found.append(Finding("error", where, f"body has {body_lines} lines (max {BODY_LIMIT - 1})"))
    is_command = str(meta.get("disable-model-invocation", "")).lower() == "true"
    if is_command and not meta.get("argument-hint"):
        found.append(Finding("warning", where, "command skill has no argument-hint"))
    if not is_command:
        headings = set(_HEADING.findall(body))
        found += [
            Finding("warning", where, f"missing section '## {section}'")
            for section in SECTIONS
            if section not in headings
        ]
    for ref in dict.fromkeys(m.rstrip(".") for m in _SKILL_REF.findall(body)):
        if not (skill_dir / ref).exists():
            found.append(Finding("error", where, f"referenced file missing: {ref}"))
    return found


def check_skills(root: Path) -> tuple[Finding, ...]:
    """Check every skill folder.

    Args:
        root: Plugin root.

    Returns:
        Findings, in folder order.
    """
    folder = root / "skills"
    dirs = sorted(p for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []
    return tuple(f for skill_dir in dirs for f in _skill_findings(skill_dir))


def skill_names(root: Path) -> set[str]:
    """Return the names of the skill folders that hold a SKILL.md.

    Args:
        root: Plugin root.

    Returns:
        Skill folder names.
    """
    folder = root / "skills"
    if not folder.is_dir():
        return set()
    return {p.name for p in folder.iterdir() if (p / "SKILL.md").is_file()}


def _as_list(value: Any) -> list[str]:
    """Accept a list or a comma-separated string."""
    if isinstance(value, list):
        return [str(item) for item in value]
    return [item.strip() for item in str(value).split(",") if item.strip()]


def check_agents(root: Path, skills: set[str]) -> tuple[Finding, ...]:
    """Check ``agents/*.md``.

    Args:
        root: Plugin root.
        skills: Existing skill names.

    Returns:
        Findings, in file order.
    """
    folder = root / "agents"
    found: list[Finding] = []
    for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        where = f"agents/{path.name}"
        meta, _, error = parse_frontmatter(path.read_text(encoding="utf-8"))
        if error:
            found.append(Finding("error", where, error))
            continue
        if meta.get("name") != path.stem:
            message = f"name '{meta.get('name')}' does not match file name '{path.stem}'"
            found.append(Finding("warning", where, message))
        if not meta.get("description"):
            found.append(Finding("error", where, "description is missing"))
        if meta.get("model") not in MODELS:
            message = f"model '{meta.get('model')}' must be one of {', '.join(MODELS)}"
            found.append(Finding("error", where, message))
        for skill in _as_list(meta.get("skills", [])):
            if skill.removeprefix("soc:") not in skills:
                found.append(Finding("error", where, f"skill '{skill}' does not exist"))
    return tuple(found)


def _commands(groups: Iterable[Any]) -> list[str]:
    """Collect command strings from an event's matcher groups."""
    return [
        str(hook.get("command", ""))
        for group in groups
        if isinstance(group, dict)
        for hook in group.get("hooks", [])
        if isinstance(hook, dict) and hook.get("type") == "command"
    ]


def check_hooks(root: Path) -> tuple[Finding, ...]:
    """Check ``hooks/hooks.json``.

    Args:
        root: Plugin root.

    Returns:
        Findings; none when the plugin has no hooks file.
    """
    where = "hooks/hooks.json"
    path = root / where
    if not path.is_file():
        return ()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return (Finding("error", where, f"not valid JSON: {exc}"),)
    if not isinstance(data, dict) or not isinstance(data.get("hooks"), dict):
        return (Finding("error", where, "needs a top-level 'hooks' object"),)
    found: list[Finding] = []
    for event, groups in data["hooks"].items():
        if event not in HOOK_EVENTS:
            found.append(Finding("error", where, f"unknown hook event '{event}'"))
            continue
        for command in _commands(groups):
            for rel in _BIN_REF.findall(command):
                target = root / rel
                if not target.is_file():
                    found.append(Finding("error", where, f"{rel} does not exist"))
                elif not os.access(target, os.X_OK):
                    found.append(Finding("error", where, f"{rel} is not executable"))
    return tuple(dict.fromkeys(found))


def check_layout(root: Path) -> tuple[Finding, ...]:
    """Check the plugin's top-level layout for what claude.ai refuses.

    claude.ai and Cowork refuse the whole plugin when it has executables in a
    top-level ``bin/`` folder (Claude Code would accept it), so the plugin
    keeps its CLIs in ``scripts/cli/``.

    Args:
        root: Plugin root.

    Returns:
        Findings.
    """
    if (root / "bin").is_dir():
        message = (
            "claude.ai and Cowork refuse a plugin with a top-level bin/ folder; "
            "keep executables in scripts/cli/"
        )
        return (Finding("error", "bin/", message),)
    return ()


#: Other tools' manifests and the component paths each one names.
ADAPTER_MANIFESTS = (
    (".codex-plugin/plugin.json", ("skills", "hooks", "mcpServers")),
    (".cursor-plugin/plugin.json", ("skills", "agents", "rules", "hooks", "mcpServers")),
    (".antigravity-plugin/plugin.json", ()),
)
#: Marketplace files for other tools.
MARKETPLACES = (".agents/plugins/marketplace.json",)
_INIT_VERSION = re.compile(r'^__version__\s*=\s*"([^"]+)"', re.MULTILINE)


def _json(path: Path) -> tuple[Any, str | None]:
    """Read a JSON file; return its data and a problem message, if any."""
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except json.JSONDecodeError as exc:
        return None, f"not valid JSON: {exc}"


def _claude_manifest(root: Path) -> dict[str, Any]:
    """Return the Claude manifest, or an empty mapping when it cannot be read."""
    path = root / ".claude-plugin" / "plugin.json"
    data, problem = _json(path) if path.is_file() else (None, "missing")
    return data if problem is None and isinstance(data, dict) else {}


def _differs(found: Any, version: str) -> str:
    """Return the message for a version that is not the plugin's."""
    return f"version {found} differs from .claude-plugin/plugin.json ({version})"


def _adapter(root: Path, rel: str, keys: Sequence[str], name: str, version: Any) -> list[Finding]:
    """Check one tool's manifest against the Claude manifest."""
    data, problem = _json(root / rel)
    if problem or not isinstance(data, dict):
        return [Finding("error", rel, problem or "must be a JSON object")]
    found = []
    if data.get("name") != name:
        found.append(Finding("error", rel, f"name '{data.get('name')}' differs from '{name}'"))
    if version and data.get("version") != version:
        found.append(Finding("error", rel, _differs(data.get("version"), version)))
    for key in keys:
        value = data.get(key)
        if isinstance(value, str) and not (root / value).exists():
            found.append(Finding("error", rel, f"{value} does not exist"))
    return found


def _marketplace(root: Path, rel: str, name: str, version: Any) -> list[Finding]:
    """Check that a marketplace lists the plugin at the plugin's version."""
    data, problem = _json(root / rel)
    if problem or not isinstance(data, dict):
        return [Finding("error", rel, problem or "must be a JSON object")]
    entries = [e for e in data.get("plugins", []) if isinstance(e, dict) and e.get("name") == name]
    if not entries:
        return [Finding("error", rel, f"lists no plugin named '{name}'")]
    return [
        Finding("error", rel, f"plugin '{name}' has version {e['version']}, expected {version}")
        for e in entries
        if version and e.get("version") not in (None, version)
    ]


def check_adapters(root: Path) -> tuple[Finding, ...]:
    """Check the Codex, Cursor and Antigravity manifests and marketplaces.

    Each one is optional; when present it must be valid JSON, name the same
    plugin at the same version as ``.claude-plugin/plugin.json``, and point
    at component paths that exist.

    Args:
        root: Plugin root.

    Returns:
        Findings.
    """
    claude = _claude_manifest(root)
    name, version = claude.get("name", "soc"), claude.get("version")
    found: list[Finding] = []
    for rel, keys in ADAPTER_MANIFESTS:
        if (root / rel).is_file():
            found += _adapter(root, rel, keys, name, version)
    for rel in MARKETPLACES:
        if (root / rel).is_file():
            found += _marketplace(root, rel, name, version)
    return tuple(found)


#: Manifests whose ``mcpServers`` may name an MCP config file, in load order.
MCP_MANIFESTS = (
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
    ".cursor-plugin/plugin.json",
)


def mcp_files(root: Path) -> list[str]:
    """List the plugin's MCP config files that exist.

    Args:
        root: Plugin root.

    Returns:
        ``.mcp.json`` (Claude Code's default) when present, then each file a
        manifest's ``mcpServers`` names, relative to the root, without repeats.
    """
    found = [".mcp.json"] if (root / ".mcp.json").is_file() else []
    for rel in MCP_MANIFESTS:
        data, problem = _json(root / rel) if (root / rel).is_file() else (None, "missing")
        value = data.get("mcpServers") if problem is None and isinstance(data, dict) else None
        if isinstance(value, str) and (root / value).is_file():
            found.append(Path(value).as_posix())
    return list(dict.fromkeys(found))


def _mcp_server(root: Path, rel: str, name: str, server: Any) -> list[Finding]:
    """Check one server entry of an MCP config."""
    if not isinstance(server, dict):
        return [Finding("error", rel, f"server '{name}' needs a command or a url")]
    command, args = server.get("command"), server.get("args", [])
    if not (isinstance(command, str) and command) and not isinstance(server.get("url"), str):
        return [Finding("error", rel, f"server '{name}' needs a command or a url")]
    if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
        return [Finding("error", rel, f"server '{name}': args must be a list of strings")]
    text = " ".join([command or "", *args])
    return [
        Finding("error", rel, f"server '{name}': {ref} does not exist")
        for ref in _BIN_REF.findall(text)
        if not (root / ref).exists()
    ]


def check_mcp(root: Path) -> tuple[Finding, ...]:
    """Check the plugin's MCP server configs.

    Args:
        root: Plugin root.

    Returns:
        Findings: unreadable files, a missing ``mcpServers`` map, servers with
        neither command nor URL, bad ``args``, and bundled launchers that do
        not exist.
    """
    found: list[Finding] = []
    for rel in mcp_files(root):
        data, problem = _json(root / rel)
        if problem:
            found.append(Finding("error", rel, problem))
            continue
        servers = data.get("mcpServers") if isinstance(data, dict) else None
        if not isinstance(servers, dict):
            found.append(Finding("error", rel, "needs an 'mcpServers' object"))
            continue
        for name, server in servers.items():
            found += _mcp_server(root, rel, name, server)
    return tuple(found)


def check_versions(root: Path) -> tuple[Finding, ...]:
    """Check that the Python package carries the plugin's version.

    Args:
        root: Plugin root.

    Returns:
        Findings for ``pyproject.toml`` and ``lib/npu_harness/__init__.py``.
    """
    version = _claude_manifest(root).get("version")
    found: list[Finding] = []
    pyproject = root / "pyproject.toml"
    if version and pyproject.is_file():
        declared = tomllib.loads(pyproject.read_text(encoding="utf-8")).get("project", {})
        if declared.get("version") != version:
            found.append(
                Finding("error", "pyproject.toml", _differs(declared.get("version"), version))
            )
    init = root / "lib" / "npu_harness" / "__init__.py"
    match = _INIT_VERSION.search(init.read_text(encoding="utf-8")) if init.is_file() else None
    if version and match and match.group(1) != version:
        found.append(
            Finding("error", "lib/npu_harness/__init__.py", _differs(match.group(1), version))
        )
    return tuple(found)


def check_plugin(root: Path) -> tuple[Finding, ...]:
    """Run every static check.

    Args:
        root: Plugin root.

    Returns:
        All findings.
    """
    return (
        check_manifest(root)
        + check_layout(root)
        + check_skills(root)
        + check_agents(root, skill_names(root))
        + check_hooks(root)
        + check_adapters(root)
        + check_mcp(root)
        + check_versions(root)
    )


# --------------------------------------------------------------------------
# claude plugin validate
# --------------------------------------------------------------------------


def run_command(argv: Sequence[str]) -> tuple[int, str]:
    """Run a command and return its exit code and combined output.

    Args:
        argv: Command and arguments.

    Returns:
        ``(code, output)``; 127 when the command cannot start.
    """
    try:
        done = subprocess.run(list(argv), capture_output=True, text=True, timeout=300, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, str(exc)
    return done.returncode, done.stdout + done.stderr


def claude_validate(
    root: Path,
    which: Callable[[str], str | None],
    run: Callable[[Sequence[str]], tuple[int, str]],
) -> Finding | None:
    """Run ``claude plugin validate --strict`` when ``claude`` is installed.

    Args:
        root: Plugin root.
        which: Resolves an executable (``shutil.which``).
        run: Runs a command (:func:`run_command`).

    Returns:
        An info finding when it passes, an error when it fails, or None when
        the ``claude`` binary is not available.
    """
    claude = which("claude")
    if claude is None:
        return None
    code, output = run([claude, "plugin", "validate", "--strict", str(root)])
    tail = [line.strip() for line in output.splitlines() if line.strip()]
    if code == 0:
        return Finding("info", "claude plugin validate", f"passed: {tail[-1] if tail else ''}")
    return Finding(
        "error", "claude plugin validate", f"failed (exit {code}): " + " | ".join(tail[-5:])
    )


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------


def render_report(root: Path, findings: Sequence[Finding]) -> str:
    """Render findings as a text report.

    Args:
        root: Plugin root.
        findings: All findings.

    Returns:
        The report.
    """
    counts = {level: sum(f.level == level for f in findings) for level in ("error", "warning")}
    lines = [f"Plugin health: {root}"]
    lines += [f"  {f.level.upper():7} {f.where}: {f.message}" for f in findings]
    lines.append(f"{counts['error']} errors, {counts['warning']} warnings.")
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None, stdout: TextIO | None = None) -> int:
    """Run the self-check.

    Args:
        argv: ``[PLUGIN_ROOT] [--json] [--no-claude]``.
        stdout: Output stream (``sys.stdout`` when None).

    Returns:
        1 when there is an error, else 0.
    """
    out = stdout or sys.stdout
    parser = argparse.ArgumentParser(prog="plugin_health", description="soc plugin self-check")
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--no-claude", action="store_true", help="skip claude plugin validate")
    args = parser.parse_args(argv)
    findings = list(check_plugin(args.root))
    if not args.no_claude:
        result = claude_validate(args.root, shutil.which, run_command)
        findings += [result] if result else []
    errors = sum(f.level == "error" for f in findings)
    if args.json:
        data = {
            "root": str(args.root),
            "errors": errors,
            "warnings": sum(f.level == "warning" for f in findings),
            "findings": [asdict(f) for f in findings],
        }
        out.write(json.dumps(data, indent=2) + "\n")
    else:
        out.write(render_report(args.root, findings))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
