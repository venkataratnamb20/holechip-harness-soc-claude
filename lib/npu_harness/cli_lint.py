"""``npu-lint``: lint what agents write (hooks 7, 8, 10 and 12 to 15; Phase 2 and 3 contracts §11).

* ``npu-lint [PATH ...] [--json]``: lint the named files (a relative PATH is read
  from the current directory when it exists there, else from the project
  root), or, with no PATH, every HDL, UPF, SystemRDL, SDC and ``perf/*.toml``
  file of the project and the Tiny Tapeout ``pilot/tt/info.yaml`` and
  ``pilot/tt/docs/info.md``, without simulation and formal work output
  (``sim_build/`` folders, ``results.xml``, ``formal/<name>_<task>/``). Exit 1
  when there are problems.
* ``--hook``: the post-tool hook (Claude Code and Codex ``PostToolUse``, Cursor
  ``postToolUse``). It lints the written files and, on problems, prints the
  host's reply: ``{"decision": "block", "reason": …}``, or Cursor's
  ``{"additional_context": …}``.
* In every mode, RTL files of one ``eda/config.toml`` target that are linted
  together share one whole-target run of Verilator (hook 13); one RTL file is
  linted exactly as the hook lints a single written file.
* ``--evidence-hook``: the Claude Code ``SubagentStop`` hook (hook 12). For an
  ``npu:`` subagent it blocks a final report whose prose states numbers without
  an evidence tag, a URL, a trace ID or a project file path. It honours
  ``stop_hook_active``, so a subagent gets one correction round.
* ``--tools``: list the optional stage-2 tools the linters and engines use.

Every hook mode exits 0 silently outside an npu project and never crashes on
bad input (the problem goes to stderr).
"""

from __future__ import annotations

import argparse
import json
import shutil
from collections.abc import Callable, Sequence
from pathlib import Path

from npu_harness import doctor, hookio, lint
from npu_harness import state as st
from npu_harness.cli_common import (
    Io,
    add_project_dir,
    default_io,
    emit,
    parse_args,
    project_dir,
    relative_path,
    warn,
)

_HOOK_PROBLEMS = 10
_REPORT_LINES = 10
_EXCERPT = 160
_EVIDENCE_ADVICE = (
    "Give each number an [S#] or [A#] tag (listed under ## Sources or ## Assumptions), a "
    "URL, a run or trace ID (RUN-, REF-, TECH-, CAND-, KPI-, DP-, BLK-, VP-, REQ- …) or the "
    "project file it comes from, then finish the report again."
)


def build_parser() -> argparse.ArgumentParser:
    """Build the ``npu-lint`` argument parser.

    Returns:
        The parser.
    """
    parser = argparse.ArgumentParser(
        prog="npu-lint",
        description="lint HDL (RTL by its eda/config.toml target), golden model, UPF, SystemRDL, "
        "SDC, perf inputs and the Tiny Tapeout info.yaml and docs/info.md",
    )
    parser.add_argument("paths", nargs="*", help="files (default: every lintable project file)")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--hook", action="store_true", help="post-tool hook mode")
    parser.add_argument(
        "--evidence-hook", action="store_true", help="SubagentStop hook: evidence in reports"
    )
    parser.add_argument("--tools", action="store_true", help="list the optional stage-2 tools")
    add_project_dir(parser)
    return parser


def make_tools(io: Io) -> lint.Tools:
    """Return the external-tool access for this process.

    Args:
        io: I/O bundle (its environment is passed to the tools).

    Returns:
        The tools.
    """
    return lint.real_tools(io.env)


def _plural(count: int, word: str) -> str:
    """Return ``"1 word"`` or ``"N words"``."""
    return f"{count} {word}{'' if count == 1 else 's'}"


def _resolve(raw: str, root: Path, cwd: str) -> Path:
    """Place a path: absolute as is, else the current directory first, else the root."""
    if Path(raw).is_absolute():
        return Path(raw)
    here = Path(cwd) / raw
    return here if here.exists() else root / raw


def cmd_lint(args: argparse.Namespace, io: Io) -> int:
    """Lint named files or every lintable project file."""
    root = project_dir(args.project_dir, io)
    rels: list[str] = []
    skipped: list[str] = []
    for raw in args.paths:
        rel = relative_path(str(_resolve(raw, root, io.cwd)), root)
        if rel is None:
            skipped.append(raw)
        else:
            rels.append(rel)
    if not args.paths:
        rels = list(lint.find_lintable(root))
    files = list(dict.fromkeys(rels))
    problems = lint.lint_files(root, files, make_tools(io))
    if args.json:
        data = {
            "ok": not problems,
            "files": files,
            "skipped": skipped,
            "problems": [{"path": p.path, "tool": p.tool, "message": p.message} for p in problems],
        }
        emit(io, json.dumps(data, indent=2))
    else:
        for problem in problems:
            emit(io, problem.render())
        for raw in skipped:
            warn(io, f"npu-lint: skipped {raw} (outside the project)")
        emit(io, f"{_plural(len(files), 'file')} checked, {_plural(len(problems), 'problem')}.")
    return 1 if problems else 0


def cmd_tools(args: argparse.Namespace, io: Io) -> int:
    """List the optional stage-2 tools."""
    statuses = doctor.probe_stage2(shutil.which, lint.has_module)
    if args.json:
        emit(io, json.dumps({"tools": doctor.statuses_to_dicts(statuses)}, indent=2))
    else:
        emit(io, "Stage 2 tools (optional):")
        for line in doctor.stage2_lines(statuses):
            emit(io, line)
    return 0


def _indent(problem: lint.Problem) -> str:
    """Render a problem as a list item, indenting continuation lines."""
    return "- " + problem.render().replace("\n", "\n  ")


def lint_reason(problems: Sequence[lint.Problem]) -> str:
    """Build the hook message for lint problems.

    Args:
        problems: The problems, in file order.

    Returns:
        A header naming the files, then at most ten problems.
    """
    files = ", ".join(dict.fromkeys(p.path for p in problems))
    shown = [_indent(p) for p in problems[:_HOOK_PROBLEMS]]
    more = len(problems) - _HOOK_PROBLEMS
    tail = [f"- ... {more} more"] if more > 0 else []
    return "\n".join([f"npu-lint: {_plural(len(problems), 'problem')} in {files}:", *shown, *tail])


def lint_hook(io: Io) -> int:
    """Post-tool hook: lint the written files and reply in the host's format."""
    payload, problem = hookio.read_hook_input(io.stdin)
    if problem:
        warn(io, f"npu-lint --hook: {problem}")
        return 0
    root = project_dir(None, io, payload)
    if not st.has_state(root):
        return 0
    host, paths = lint.hook_paths(payload)
    rels = dict.fromkeys(rel for path in paths if (rel := relative_path(path, root)) is not None)
    problems = lint.lint_files(root, rels, make_tools(io))
    if problems:
        emit(io, lint.hook_reply(host, lint_reason(problems)))
    return 0


def _shorten(text: str) -> str:
    """Shorten a report line for the hook message."""
    return text if len(text) <= _EXCERPT else text[: _EXCERPT - 3].rstrip() + "..."


def _report_text(payload: dict) -> str | None:
    """Return the subagent's final report: the hook field, else its transcript."""
    message = payload.get("last_assistant_message")
    if isinstance(message, str) and message.strip():
        return message
    transcript = payload.get("agent_transcript_path")
    if not isinstance(transcript, str) or not transcript:
        return None
    try:
        text = Path(transcript).expanduser().read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return lint.last_assistant_text(text)


def evidence_hook(io: Io) -> int:
    """SubagentStop hook: block an ``npu:`` report that states numbers without evidence."""
    payload, problem = hookio.read_hook_input(io.stdin)
    if problem:
        warn(io, f"npu-lint --evidence-hook: {problem}")
        return 0
    agent = payload.get("agent_type")
    if payload.get("stop_hook_active") is True or not (
        isinstance(agent, str) and agent.startswith("npu:")
    ):
        return 0
    if not st.has_state(project_dir(None, io, payload)):
        return 0
    report = _report_text(payload)
    findings = lint.unevidenced_lines(report) if report is not None else ()
    if not findings:
        return 0
    shown = [f"- line {f.line}: {_shorten(f.text)}" for f in findings[:_REPORT_LINES]]
    more = len(findings) - _REPORT_LINES
    lines = [
        f"npu-lint: the {agent} report states numbers without evidence on "
        f"{_plural(len(findings), 'line')}:",
        *shown,
        *([f"- ... {more} more"] if more > 0 else []),
        _EVIDENCE_ADVICE,
    ]
    emit(io, hookio.block_output("\n".join(lines)))
    return 0


def _guarded_hook(run: Callable[[Io], int], name: str, io: Io) -> int:
    """Run a hook mode; any error goes to stderr and the hook exits 0."""
    try:
        return run(io)
    except Exception as exc:  # a hook must never break the session
        warn(io, f"npu-lint {name}: {type(exc).__name__}: {exc}")
        return 0


def main(argv: Sequence[str] | None = None, io: Io | None = None) -> int:
    """Run ``npu-lint``.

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
    if args.evidence_hook:
        return _guarded_hook(evidence_hook, "--evidence-hook", io)
    if args.hook:
        return _guarded_hook(lint_hook, "--hook", io)
    if args.tools:
        return cmd_tools(args, io)
    return cmd_lint(args, io)
