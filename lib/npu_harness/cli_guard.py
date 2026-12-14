"""``npu-guard``: protect project state and frozen paths from tool calls.

* ``npu-guard --hook``: PreToolUse hook for ``Write|Edit|NotebookEdit`` and
  ``Bash``.

  - ``Write``/``Edit``/``NotebookEdit``: reads ``tool_input.file_path`` (or
    ``notebook_path``). Writes to ``.npu/**`` and ``config/gates.toml`` are
    always denied (only the npu CLIs change them); a frozen path is denied
    unless an open ECO lists it. Paths compare case-insensitively.
  - ``Bash``: reads ``tool_input.command`` and analyses it with
    :mod:`npu_harness.shellguard`. A command is denied when it may write,
    move or delete a protected or frozen path, a folder holding one, the
    project root or a folder holding the root (targets are tilde- and
    glob-expanded first), or when it runs program text (interpreter code,
    scripts, ``xargs`` input, computed paths) that names such a path.
    ``npu-gate record``, ``npu-state eco open|close``, ``npu-state set`` and
    ``npu-state init --force`` get ``permissionDecision: "ask"`` so a human
    approves them. A denial wins over an ask. A command longer than
    :data:`MAX_ANALYSED` characters is not analysed: it gets an ask when it
    names a guarded path or an npu CLI, else it is allowed. Wildcard
    expansion reads at most :data:`GLOB_BUDGET` directory entries per
    command; a command that needs more gets an ask.

  Paths are checked in both their lexical and their symlink-resolved
  project-relative form. Paths outside the project, non-npu projects and
  malformed input are always allowed. The guard is a guard rail against
  mistakes, not a security boundary; the ``frozen_intact`` and
  ``state_valid`` gate checks detect what slips through.
* ``npu-guard PATH``: manual check; exit 1 when an edit would be denied.
"""

from __future__ import annotations

import argparse
import fnmatch
import itertools
import json
import os
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

from npu_harness import guard, hookio, hosts, shellguard
from npu_harness import state as st
from npu_harness.cli_common import (
    Io,
    add_project_dir,
    default_io,
    emit,
    parse_args,
    project_dir,
    relative_paths,
    shell_paths,
    warn,
)

#: Longest command (in characters) the Bash guard analyses in full.
MAX_ANALYSED = 64 * 1024
#: Most glob matches checked per wildcard path segment.
MAX_GLOB = 512
#: Directory entries the Bash guard may read to expand wildcards, per command.
GLOB_BUDGET = 20_000
#: Most absolute or parent-relative words checked per piece of program text.
MAX_WORDS = 2000
_NPU_TOOLS = ("npu-gate", "npu-state", "cli_gate", "cli_state")


def build_parser() -> argparse.ArgumentParser:
    """Build the ``npu-guard`` argument parser.

    Returns:
        The parser.
    """
    parser = argparse.ArgumentParser(prog="npu-guard", description="frozen-path guard")
    parser.add_argument("path", nargs="?", default=None, help="path to check (manual mode)")
    parser.add_argument("--hook", action="store_true", help="PreToolUse hook mode")
    add_project_dir(parser)
    return parser


def _state_data(io: Io, root: Path) -> dict[str, Any] | None:
    """Read raw ``state.json`` data, or None when unreadable (reported on stderr)."""
    try:
        data = json.loads(st.state_path(root).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        warn(io, f"npu-guard: cannot read state: {exc}")
        return None
    return data if isinstance(data, dict) else None


def _first(reasons: Sequence[str | None]) -> str | None:
    """Return the first denial reason, if any."""
    return next((reason for reason in reasons if reason), None)


def file_decision(path: str, root: Path, state: Mapping[str, Any]) -> str | None:
    """Decide a Write or Edit of one path.

    Args:
        path: ``tool_input.file_path``.
        root: Project root.
        state: Parsed state data (may be empty).

    Returns:
        A denial reason, or None.
    """
    return _first([guard.decide(rel, state) for rel in relative_paths(path, root)])


class _TooManyFiles(Exception):
    """Raised when wildcard expansion would read more than :data:`GLOB_BUDGET` entries."""


def _glob_segment(folders: Sequence[str], part: str, allowance: int) -> tuple[list[str], int]:
    """Match one wildcard path segment in each folder, as Bash does (no dot files by default)."""
    found: list[str] = []
    for folder in folders:
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            continue
        allowance -= len(names)
        if allowance < 0:
            raise _TooManyFiles
        hidden_ok = part.startswith(".")
        found += [
            os.path.join(folder, name)
            for name in names
            if fnmatch.fnmatchcase(name, part) and (hidden_ok or not name.startswith("."))
        ]
    return found, allowance


def _expand_glob(pattern: str, allowance: int) -> tuple[tuple[str, ...], int]:
    """Expand an absolute wildcard path, reading at most ``allowance`` directory entries.

    Returns:
        The matching paths and the allowance left.

    Raises:
        _TooManyFiles: When the expansion needs more entries than allowed.
    """
    folders = [os.sep]
    parts = [part for part in pattern.split("/") if part]
    for index, part in enumerate(parts):
        if any(char in part for char in "*?["):
            folders, allowance = _glob_segment(folders, part, allowance)
        else:
            last = index == len(parts) - 1
            joined = (os.path.join(folder, part) for folder in folders)
            folders = [path for path in joined if last or os.path.isdir(path)]
        folders = folders[:MAX_GLOB]
    return tuple(folders), allowance


def _candidates(target: str, base: Path, allowance: int) -> tuple[tuple[str, ...], int]:
    """Return the absolute paths a write target may stand for, and the allowance left.

    ``~`` is expanded, and a target with wildcards is also expanded against
    the file system as Bash would; the literal path is always included.
    """
    path = target.replace("\x00", "")
    path = os.path.expanduser(path) if path.startswith("~") else path
    joined = path if os.path.isabs(path) else os.path.join(base, path)
    if not any(char in joined for char in "*?["):
        return (joined,), allowance
    matches, allowance = _expand_glob(joined, allowance)
    return (joined, *matches), allowance


def _target_reason(
    target: str, root: Path, base: Path, state: Mapping[str, Any], allowance: int
) -> tuple[str | None, int]:
    """Return why a Bash command may not write a target (or None), and the allowance left."""
    paths, allowance = _candidates(target, base, allowance)
    for path in paths:
        for rel in shell_paths(path, root):
            reason = guard.decide_shell_target(rel, state)
            if reason:
                return reason, allowance
    return None, allowance


def _suspects(item: shellguard.Opaque, cwd_rel: str, state: Mapping[str, Any]) -> Iterator[str]:
    """Yield the words of program text worth checking, the likeliest first."""
    words = tuple(dict.fromkeys(guard.path_words(item.text)))
    if guard.inside_guarded(cwd_rel, state):
        yield from words[:MAX_WORDS]
        return
    keys = guard.mention_keys(state, cwd_rel)
    named = {word for word in words if any(key in word.casefold() for key in keys)}
    yield from (word for word in words if word in named)
    others = (
        word
        for word in words
        if word not in named and ((word[:1] in "/~" and len(word) > 1) or word.startswith("../"))
    )
    yield from itertools.islice(others, MAX_WORDS)


def _opaque_reason(
    item: shellguard.Opaque, root: Path, base: Path, state: Mapping[str, Any], allowance: int
) -> tuple[str | None, int]:
    """Return why program text may not run (or None), and the allowance left."""
    cwd = Path(_candidates(item.cwd, base, 0)[0][0]) if item.cwd else base
    places = shell_paths(str(cwd), root)
    cwd_rel = places[0] if places and places[0] != ".." else ""
    for word in _suspects(item, cwd_rel, state):
        reason, allowance = _target_reason(word, root, cwd, state, allowance)
        if reason:
            return (
                f"This command runs {item.label} that names {word}, and the guard cannot tell "
                f"a read from a write there: {reason} To only read the file, use the Read tool, "
                "cat or grep."
            ), allowance
    return None, allowance


def _huge(command: str, state: Mapping[str, Any]) -> tuple[str, str] | None:
    """Decide a command too long to analyse: ask when it names something guarded."""
    folded = command.casefold()
    named = next((key for key in guard.mention_keys(state, "") if key in folded), None)
    named = named or next((tool for tool in _NPU_TOOLS if tool in folded), None)
    if named is None:
        return None
    return "ask", (
        f"This command is too long for npu-guard to analyse ({len(command)} characters) and "
        f"it names {named}; check it before allowing it."
    )


def bash_decision(
    command: str, root: Path, base: Path, state: Mapping[str, Any]
) -> tuple[str, str] | None:
    """Decide a Bash command.

    Args:
        command: ``tool_input.command``.
        root: Project root.
        base: The shell's working directory (relative paths start here).
        state: Parsed state data (may be empty).

    Returns:
        ``("deny", reason)``, ``("ask", reason)`` or None to allow.
    """
    if len(command) > MAX_ANALYSED:
        return _huge(command, state)
    intent = shellguard.analyse(command)
    allowance = GLOB_BUDGET
    try:
        for target in intent.writes:
            reason, allowance = _target_reason(target, root, base, state, allowance)
            if reason:
                return "deny", f"This command would change {target}: {reason}"
        for item in intent.opaque:
            reason, allowance = _opaque_reason(item, root, base, state, allowance)
            if reason:
                return "deny", reason
    except _TooManyFiles:
        return "ask", (
            "This command's wildcards match more files than npu-guard reads "
            f"({GLOB_BUDGET} directory entries); check it before allowing it."
        )
    if intent.approvals:
        return "ask", "; ".join(intent.approvals)
    return None


def _verdict(
    call: hosts.ToolCall, payload: Mapping[str, Any], root: Path, state: Mapping[str, Any]
) -> hosts.Verdict:
    """Decide on a normalised tool call: a shell command, or the files it changes."""
    if call.command is not None:
        cwd = payload.get("cwd")
        base = Path(cwd) if isinstance(cwd, str) and os.path.isabs(cwd) else root
        return bash_decision(call.command, root, base, state)
    reason = _first([file_decision(path, root, state) for path in call.paths])
    return ("deny", reason) if reason else None


def hook_guard(io: Io) -> int:
    """Pre-tool hook for every host: print the decision in the host's own format.

    Claude Code and Codex treat silence as allow; Cursor and Antigravity need
    an explicit allow (see :mod:`npu_harness.hosts`).
    """
    payload, problem = hookio.read_hook_input(io.stdin)
    if problem:
        warn(io, f"npu-guard --hook: {problem}")
        return 0
    call = hosts.normalise(payload)
    root = project_dir(None, io, payload)
    verdict = (
        _verdict(call, payload, root, _state_data(io, root) or {}) if st.has_state(root) else None
    )
    text = hosts.reply(call.host, verdict)
    if text:
        emit(io, text)
    return 0


def check_path(args: argparse.Namespace, io: Io) -> int:
    """Manual mode: report whether editing a path is allowed."""
    root = project_dir(args.project_dir, io)
    if not args.path:
        warn(io, "npu-guard: give a PATH, or use --hook")
        return 2
    data = _state_data(io, root) if st.has_state(root) else {}
    if data is None:
        return 1
    reason = file_decision(args.path, root, data)
    rels = relative_paths(args.path, root)
    emit(io, f"denied: {reason}" if reason else f"allowed: {rels[0] if rels else args.path}")
    return 1 if reason else 0


def main(argv: Sequence[str] | None = None, io: Io | None = None) -> int:
    """Run ``npu-guard``.

    Args:
        argv: Arguments without the program name (``sys.argv[1:]`` when None).
        io: I/O bundle (the real process when None).

    Returns:
        The exit code.
    """
    io = io or default_io()
    args = parse_args(build_parser(), argv, io)
    if isinstance(args, int):
        return args
    if args.hook:
        try:
            return hook_guard(io)
        except Exception as exc:  # a hook must never break the session
            warn(io, f"npu-guard --hook: {type(exc).__name__}: {exc}")
            return 0
    return check_path(args, io)
