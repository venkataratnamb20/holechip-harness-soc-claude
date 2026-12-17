"""``npu-trace``: validate machine tables and build the traceability matrix.

* ``validate [PATH ...] [--json] [--hook]``: validate the machine tables (and
  document-level rules) of the given files, or of every document of the
  project's layout that exists (product research and, from Phase 2, the
  ``docs/architecture-and-plan/`` documents; from Phase 3, ``docs/design/``
  and ``docs/verification/``). A relative PATH is read from the current
  directory when it exists there, else from the project root; a directory
  stands for every ``*.md`` file under it (recursively). Trace IDs cited
  anywhere in a document (prose included) that no project document defines
  are ``dangling-reference`` warnings, except IDs on a line that says
  ``retired`` or ``withdrawn`` and IDs in the document control table or the
  revision history, which are history (:mod:`npu_harness.citations`).
  ``--hook`` is the PostToolUse hook for ``Write|Edit``: it validates only
  files under the layout's document folders
  (``docs/product-research/`` in layout 2; ``docs/business/``,
  ``docs/competition/`` and ``docs/requirements/`` in layout 1; and
  ``docs/architecture-and-plan/``, ``docs/design/`` and
  ``docs/verification/`` in both) and prints
  ``{"decision": "block", "reason": ...}`` on errors so Claude fixes them.
* ``matrix [--write] [--json]``: build MR -> PR -> REQ -> SPEC; ``--write``
  writes the layout's ``traceability.md``. Exit 1 on dangling references or
  uncovered ``Must`` MRs. IDs cited in prose that do not exist are listed as
  warnings (stderr; ``cited_dangling`` in JSON) and do not change the exit code
  or the written matrix.
* ``evidence [PATH ...] [--strict] [--json]``: lint prose for numbers without
  an ``[S#]``/``[A#]`` tag or a trace ID (see :mod:`npu_harness.evidence`); a
  directory PATH stands for every ``*.md`` file under it. Without a PATH the
  scope is what the current stage can still change: every document of the
  layout and every decision record (``docs/decisions/*.md``), except files a
  passed gate froze and no open ECO reopens, which are listed as skipped (in
  a stage-2 project: the stage-2 documents, the risk register and the ADRs).
  An explicit PATH is linted whether frozen or not.
  Warnings by default; ``--strict`` exits 1 when any line is untagged.
* ``allocation [--write] [--json]``: build the stage-2 allocation report
  (requirements to blocks, KPIs, numerics and verification items, see
  :mod:`npu_harness.allocation`); ``--write`` writes
  ``docs/architecture-and-plan/allocation.md``. Exit 1 on unallocated ``Must``
  requirements, uncovered blocks or requirements once the verification plan
  exists (an ``Analysis`` requirement needs an ``analysis`` VP row), or
  dangling ``REQ-``/``BLK-`` references. Once ``verification-status.md``
  exists it also prints the stage-3 chain VP -> TEST (JSON:
  ``verification``), which ``--write`` leaves out of ``allocation.md``.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from npu_harness import allocation, citations, evidence, guard, hookio, layout, trace, validators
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
    lint = sub.add_parser("evidence", help="numbers in prose without an evidence tag")
    lint.add_argument("paths", nargs="*", help="files (default: all Phase 1 documents)")
    lint.add_argument("--strict", action="store_true", help="exit 1 when a line is untagged")
    lint.add_argument("--json", action="store_true")
    alloc = sub.add_parser("allocation", help="build the stage-2 allocation report")
    alloc.add_argument("--write", action="store_true", help="write allocation.md")
    alloc.add_argument("--json", action="store_true")
    for subparser in (validate, matrix, lint, alloc):
        add_project_dir(subparser)
    return parser


def _resolve(raw: str, root: Path, cwd: Path | None) -> Path:
    """Place a requested path: absolute as is, else the current directory first, else the root."""
    if Path(raw).is_absolute():
        return Path(raw)
    here = cwd / raw if cwd is not None else None
    return here if here is not None and here.exists() else root / raw


def _expand(raw: str, path: Path) -> tuple[tuple[str, Path], ...]:
    """Expand a directory to its Markdown files (recursively, sorted); keep a file as is."""
    if not path.is_dir():
        return ((raw, path),)
    return tuple(
        (f"{raw.rstrip('/')}/{found.relative_to(path).as_posix()}", found)
        for found in sorted(path.rglob("*.md"))
        if found.is_file()
    )


def _targets(
    paths: Sequence[str], root: Path, cwd: Path | None = None
) -> tuple[tuple[str, Path], ...]:
    """Map requested paths to ``(display/rel path, file path)`` pairs.

    A directory stands for every ``*.md`` file under it.
    """
    if not paths:
        documents = layout.for_project(root).documents()
        return tuple((rel, root / rel) for rel in documents if (root / rel).is_file())
    files = (pair for raw in paths for pair in _expand(raw, _resolve(raw, root, cwd)))
    return tuple((relative_path(str(file), root) or raw, file) for raw, file in files)


def freeze_data(root: Path) -> dict[str, Any]:
    """Read the frozen globs and the ECOs of a project's state, tolerating a bad state.

    Args:
        root: Project root.

    Returns:
        ``{"frozen": [globs], "eco": [ECO objects]}``; empty lists when the
        state is missing, unreadable or malformed (nothing is then frozen).
    """
    try:
        data = json.loads(st.state_path(root).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        data = {}
    data = data if isinstance(data, dict) else {}
    frozen, ecos = data.get("frozen"), data.get("eco")
    return {
        "frozen": [g for g in frozen if isinstance(g, str)] if isinstance(frozen, list) else [],
        "eco": [e for e in ecos if isinstance(e, dict)] if isinstance(ecos, list) else [],
    }


def frozen_by(rel: str, freeze: Mapping[str, Any]) -> str | None:
    """Return the frozen glob that keeps a document from changing.

    Args:
        rel: Project-relative path.
        freeze: From :func:`freeze_data`.

    Returns:
        The first frozen glob matching the path, or None when none matches or
        an open ECO covers the path (as the freeze guard decides).
    """
    glob = guard.frozen_match(rel, freeze["frozen"])
    return None if glob is None or guard.eco_cover(rel, freeze["eco"]) else glob


def evidence_scope(root: Path) -> tuple[tuple[tuple[str, Path], ...], tuple[tuple[str, str], ...]]:
    """Choose the default files of ``npu-trace evidence``: what the stage can still change.

    Args:
        root: Project root.

    Returns:
        ``(targets, skipped)``: the layout's documents and the decision records
        (``docs/decisions/*.md``) that exist, as ``(rel, path)`` pairs, without
        the frozen ones; and each frozen one as ``(rel, frozen glob)``.
    """
    decisions = root / citations.DECISIONS_DIR
    adrs = sorted(p for p in decisions.glob("*.md") if p.is_file()) if decisions.is_dir() else []
    found = (
        *((rel, root / rel) for rel in layout.for_project(root).documents()),
        *((p.relative_to(root).as_posix(), p) for p in adrs),
    )
    freeze = freeze_data(root)
    present = [(rel, path) for rel, path in found if path.is_file()]
    marks = {rel: frozen_by(rel, freeze) for rel, _ in present}
    targets = tuple((rel, path) for rel, path in present if marks[rel] is None)
    skipped = tuple((rel, glob) for rel, glob in marks.items() if glob is not None)
    return targets, skipped


def _read(path: Path) -> str | None:
    """Read a UTF-8 file, or return None when it cannot be read."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def known_ids(root: Path, docs: dict[str, str]) -> citations.Known:
    """Collect the IDs the project defines (its documents and decision records).

    Args:
        root: Project root.
        docs: Documents already read (path to text); the others are read here.

    Returns:
        See :func:`npu_harness.citations.defined`.
    """
    lay = layout.for_project(root)
    texts = {rel: docs.get(rel) or _read(root / rel) for rel in lay.documents()}
    folder = root / citations.DECISIONS_DIR
    names = sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []
    perf_runs, eda_runs = (
        sorted(p.name for p in folder.iterdir()) if folder.is_dir() else None
        for folder in (root / citations.RUNS_DIR, root / citations.EDA_RUNS_DIR)
    )
    present = {k: v for k, v in texts.items() if v}
    return citations.defined(present, lay, names, perf_runs, eda_runs)


def _defined_in(known: citations.Known, ref: str, kind: str) -> str:
    """Say where a missing ID should have been defined."""
    if kind == "ADR":
        return f"no {citations.DECISIONS_DIR}/{ref}-*.md exists"
    if kind == "RUN":
        return f"no {citations.run_files(ref, citations.where(known, kind))} exists"
    return f"{citations.where(known, kind)} does not define it"


def dangling_issues(path: str, text: str, known: citations.Known) -> tuple[validators.Issue, ...]:
    """Warn about IDs a document cites that no project document defines.

    Args:
        path: Project-relative path of the document.
        text: Its text.
        known: From :func:`known_ids`.

    Returns:
        One ``dangling-reference`` warning per citation.
    """
    return tuple(
        validators.Issue(
            path,
            found.line,
            "dangling-reference",
            f"{found.ref} is cited, but {_defined_in(known, found.ref, found.kind)}",
            "warning",
        )
        for found in citations.dangling(text, known)
    )


def validate_files(
    paths: Sequence[str], root: Path, cwd: Path | None = None
) -> tuple[tuple[str, ...], tuple[validators.Issue, ...]]:
    """Validate files from disk.

    Args:
        paths: Requested paths (empty for every Phase 1 document of the
            project's layout that is present).
        root: Project root.
        cwd: Current directory; a relative path that exists there is read
            from there, else from ``root``.

    Returns:
        ``(checked paths, issues)``; in a layout-2 project the versioned
        documents also get ``versioning`` warnings, and every document gets
        ``dangling-reference`` warnings for IDs no project document defines.
    """
    checked: list[str] = []
    issues: list[validators.Issue] = []
    docs: dict[str, str] = {}
    versioned = set(layout.for_project(root).versioned_documents())
    for rel, file in _targets(paths, root, cwd):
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
    known = known_ids(root, docs) if docs else None
    issues.extend(i for rel, text in docs.items() for i in dangling_issues(rel, text, known))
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
    checked, issues = validate_files(args.paths, root, Path(io.cwd))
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
    cited = _cited_dangling(root, lay)
    if args.json:
        data = trace.report_to_dict(report)
        data["cited_dangling"] = [
            {"path": path, "line": found.line, "ref": found.ref, "defined_in": where}
            for path, found, where in cited
        ]
        emit(io, json.dumps(data, indent=2))
    else:
        emit(io, text.rstrip())
        for path, found, where in cited:
            files = {
                "ADR": f"{where}/{found.ref}-*.md",
                "RUN": citations.run_files(found.ref, where),
            }
            what = (
                f"but no {files[found.kind]} exists"
                if found.kind in files
                else f"which {where} does not define"
            )
            warn(
                io,
                f"warning: dangling reference in prose: {path}:{found.line} cites {found.ref}, "
                f"{what}",
            )
    return 0 if report.ok else 1


def _cited_dangling(
    root: Path, lay: layout.Layout
) -> tuple[tuple[str, citations.Citation, str], ...]:
    """Find IDs cited anywhere in the project's documents that no document defines."""
    docs = {rel: text for rel in lay.documents() if (text := _read(root / rel)) is not None}
    known = known_ids(root, docs)
    return tuple(
        (path, found, citations.where(known, found.kind))
        for path, text in docs.items()
        for found in citations.dangling(text, known)
    )


def cmd_evidence(args: argparse.Namespace, io: Io) -> int:
    """Lint prose for numbers without an evidence tag or a trace ID.

    Without paths the scope is :func:`evidence_scope`: frozen documents are
    reported as skipped, never as failures.
    """
    root = project_dir(args.project_dir, io)
    checked: list[str] = []
    issues: list[validators.Issue] = []
    numeric = 0
    if args.paths:
        targets, skipped = _targets(args.paths, root, Path(io.cwd)), ()
    else:
        targets, skipped = evidence_scope(root)
    for rel, file in targets:
        checked.append(rel)
        text = _read(file)
        if text is None:
            issues.append(validators.Issue(rel, 0, "unreadable", "cannot read the file"))
            continue
        found = evidence.scan(rel, text)
        numeric += found.numeric_lines
        issues.extend(evidence.issues(found))
    unreadable = validators.errors(issues)
    untagged = len(issues) - len(unreadable)
    ok = not unreadable and not (args.strict and untagged)
    if args.json:
        data = {
            "ok": ok,
            "strict": args.strict,
            "files": checked,
            "numeric_lines": numeric,
            "untagged_lines": untagged,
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
            "skipped": [{"path": rel, "frozen_by": glob} for rel, glob in skipped],
        }
        emit(io, json.dumps(data, indent=2))
    else:
        for issue in issues:
            emit(io, issue.render())
        for rel, glob in skipped:
            emit(io, f"{rel}: skipped: frozen by '{glob}' (name the path to lint it anyway)")
        frozen = f"; {len(skipped)} frozen files skipped" if skipped else ""
        emit(
            io,
            f"{len(checked)} files checked, {numeric} numeric prose lines, {untagged} without "
            f"an evidence tag or a trace ID{frozen}.",
        )
    return 0 if ok else 1


def cmd_allocation(args: argparse.Namespace, io: Io) -> int:
    """Build (and optionally write) the stage-2 allocation report."""
    root = project_dir(args.project_dir, io)
    lay = layout.for_project(root)
    files = {rel: text for rel in lay.documents() if (text := _read(root / rel)) is not None}
    report = allocation.build(files, lay)
    text = allocation.render(report)
    if args.write:
        target = root / lay.allocation
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        warn(io, f"wrote {lay.allocation}")
    tests = allocation.verification(files, lay)
    if args.json:
        data = allocation.report_to_dict(report)
        data["verification"] = allocation.verification_to_dicts(tests)
        emit(io, json.dumps(data, indent=2))
    else:
        emit(io, text.rstrip())
        if tests:
            emit(io, "\n" + allocation.render_verification(tests).rstrip())
        for problem in allocation.problems(report):
            warn(io, f"npu-trace allocation: {problem}")
    return 0 if report.ok else 1


_COMMANDS = {
    "validate": cmd_validate,
    "matrix": cmd_matrix,
    "evidence": cmd_evidence,
    "allocation": cmd_allocation,
}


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
