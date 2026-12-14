"""``npu-trace``: validate machine tables and build the traceability matrix.

* ``validate [PATH ...] [--json] [--hook]``: validate the machine tables (and
  document-level rules) of the given files, or of every Phase 1 document of
  the project's layout that exists. ``--hook`` is the PostToolUse hook for
  ``Write|Edit``: it validates only files under the layout's document folders
  (``docs/product-research/`` in layout 2; ``docs/business/``,
  ``docs/competition/`` and ``docs/requirements/`` in layout 1) and prints
  ``{"decision": "block", "reason": ...}`` on errors so Claude fixes them.
* ``matrix [--write] [--json]``: build MR -> PR -> REQ -> SPEC; ``--write``
  writes the layout's ``traceability.md``. Exit 1 on dangling references or
  uncovered ``Must`` MRs.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from npu_harness import hookio, layout, trace, validators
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

_HOOK_LINES = 10


def build_parser() -> argparse.ArgumentParser:
    """Build the ``npu-trace`` argument parser.

    Returns:
        The parser.
    """
    parser = argparse.ArgumentParser(prog="npu-trace", description="tables and traceability")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="validate machine tables")
    validate.add_argument("paths", nargs="*", help="files (default: all Phase 1 documents)")
    validate.add_argument("--json", action="store_true")
    validate.add_argument("--hook", action="store_true", help="PostToolUse hook mode")
    matrix = sub.add_parser("matrix", help="build the traceability matrix")
    matrix.add_argument("--write", action="store_true", help="write traceability.md")
    matrix.add_argument("--json", action="store_true")
    for subparser in (validate, matrix):
        add_project_dir(subparser)
    return parser


def _targets(paths: Sequence[str], root: Path) -> tuple[tuple[str, Path], ...]:
    """Map requested paths to ``(display/rel path, file path)`` pairs."""
    if not paths:
        documents = layout.for_project(root).documents()
        return tuple((rel, root / rel) for rel in documents if (root / rel).is_file())
    pairs = []
    for raw in paths:
        file = Path(raw) if Path(raw).is_absolute() else root / raw
        pairs.append((relative_path(str(file), root) or raw, file))
    return tuple(pairs)


def validate_files(
    paths: Sequence[str], root: Path
) -> tuple[tuple[str, ...], tuple[validators.Issue, ...]]:
    """Validate files from disk.

    Args:
        paths: Requested paths (empty for every Phase 1 document of the
            project's layout that is present).
        root: Project root.

    Returns:
        ``(checked paths, issues)``; in a layout-2 project the versioned
        documents also get ``versioning`` warnings.
    """
    checked: list[str] = []
    issues: list[validators.Issue] = []
    docs: dict[str, str] = {}
    versioned = set(layout.for_project(root).versioned_documents())
    for rel, file in _targets(paths, root):
        checked.append(rel)
        try:
            text = file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            issues.append(validators.Issue(rel, 0, "unreadable", f"cannot read: {exc}"))
            continue
        docs[rel] = text
        issues.extend(validators.validate_document(rel, text))
        issues.extend(validators.versioning_issues(rel, text) if rel in versioned else ())
    issues.extend(validators.cross_document_issues(_with_competitors(docs, root)))
    return tuple(checked), tuple(issues)


def _with_competitors(docs: dict[str, str], root: Path) -> dict[str, str]:
    """Add the project's competitor list when only the scorecard was requested."""
    lay = layout.for_project(root)
    competitors = lay.path("competitors")
    path = root / competitors
    if lay.path("scorecard") not in docs or competitors in docs or not path.is_file():
        return docs
    try:
        return docs | {competitors: path.read_text(encoding="utf-8")}
    except (OSError, UnicodeDecodeError):
        return docs


def cmd_validate(args: argparse.Namespace, io: Io) -> int:
    """Validate files and print the issues."""
    root = project_dir(args.project_dir, io)
    checked, issues = validate_files(args.paths, root)
    errors = validators.errors(issues)
    if args.json:
        data = {
            "ok": not errors,
            "files": list(checked),
            "issues": [
                {
                    "path": i.path,
                    "line": i.line,
                    "rule": i.rule,
                    "message": i.message,
                    "severity": i.severity,
                }
                for i in issues
            ],
        }
        emit(io, json.dumps(data, indent=2))
    else:
        for issue in issues:
            emit(io, issue.render())
        warnings = len(issues) - len(errors)
        emit(io, f"{len(checked)} files checked, {len(errors)} errors, {warnings} warnings.")
    return 1 if errors else 0


def hook_validate(io: Io) -> int:
    """PostToolUse hook: block with the errors of the file just written."""
    payload, problem = hookio.read_hook_input(io.stdin)
    if problem:
        warn(io, f"npu-trace validate --hook: {problem}")
        return 0
    root = project_dir(None, io, payload)
    file_path = hookio.tool_file_path(payload)
    if file_path is None or not st.has_state(root):
        return 0
    rel = relative_path(file_path, root)
    if rel is None or not layout.for_project(root).in_validated_dirs(rel):
        return 0
    _, issues = validate_files((rel,), root)
    errors = validators.errors(issues)
    if errors:
        shown = [f"- line {i.line} [{i.rule}] {i.message}" for i in errors[:_HOOK_LINES]]
        more = [f"- ... {len(errors) - _HOOK_LINES} more"] if len(errors) > _HOOK_LINES else []
        reason = "\n".join([f"npu-trace: {len(errors)} problems in {rel}:", *shown, *more])
        emit(io, hookio.block_output(reason))
    return 0


class UnreadableError(Exception):
    """Raised when a trace document exists but cannot be read."""


def read_trace_docs(root: Path) -> dict[str, str]:
    """Read the MRD, PRD, SRS and spec sheet of the project's layout that exist.

    Args:
        root: Project root.

    Returns:
        Path to text.

    Raises:
        UnreadableError: When a document exists but is not readable UTF-8.
    """
    docs: dict[str, str] = {}
    for source in trace.sources_for(layout.for_project(root)):
        path = root / source.path
        if not path.exists():
            continue
        try:
            docs[source.path] = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise UnreadableError(f"{source.path} is unreadable: {exc}") from exc
    return docs


def cmd_matrix(args: argparse.Namespace, io: Io) -> int:
    """Build (and optionally write) the traceability matrix."""
    root = project_dir(args.project_dir, io)
    lay = layout.for_project(root)
    sources = trace.sources_for(lay)
    report = trace.build_report(trace.collect_nodes(read_trace_docs(root), sources))
    text = trace.render_matrix(report)
    if args.write:
        target = root / lay.traceability
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        warn(io, f"wrote {lay.traceability}")
    if args.json:
        emit(io, json.dumps(trace.report_to_dict(report), indent=2))
    else:
        emit(io, text.rstrip())
    return 0 if report.ok else 1


_COMMANDS = {"validate": cmd_validate, "matrix": cmd_matrix}


def main(argv: Sequence[str] | None = None, io: Io | None = None) -> int:
    """Run ``npu-trace``.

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
    if args.command == "validate" and args.hook:
        try:
            return hook_validate(io)
        except Exception as exc:  # a hook must never break the session
            warn(io, f"npu-trace validate --hook: {type(exc).__name__}: {exc}")
            return 0
    try:
        return _COMMANDS[args.command](args, io)
    except BrokenPipeError:
        raise  # guarded() ends quietly
    except (UnreadableError, OSError) as exc:
        warn(io, f"npu-trace {args.command}: {exc}")
        return 1
