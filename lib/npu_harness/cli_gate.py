"""``npu-gate``: run gate checks, record gate decisions, and the Stop hook.

Subcommands (contract section 7):

* ``check G1 [--partial S1] [--json]``: run the checks; exit 1 if any fail.
  Gates without checks (G6-G12 in this version) are refused as not built.
  While an earlier gate the gate needs (G3 for G4) is not passed or waived,
  a ``warning:`` line says the gate cannot be recorded as passed until then
  (the exit code does not change); ``--json`` lists it under ``warnings``.
* ``record G1 --decision pass|fail|waive --reviewer NAME [--mode M] [--notes T]
  [--reopen [--cascade]] [--no-tag] [--json]``: re-run the checks, write
  ``.npu/gates/G1.json`` (with the gate's freeze globs and the SHA-256 of every
  file under them on pass or waive, and the version of every versioned
  document present) and update the state, including a digest of those hashes
  (``frozen_digest``). Refused while another decided gate's record is
  missing, invalid or disagrees with the state. A gate that is not open needs
  ``--reopen --notes``; if later gates are already decided, ``--cascade`` too,
  which sets them back to open. A ``--mode`` weaker than the configured one
  needs ``--notes``. In a git work tree it stores the commit and tags it; a
  project nested below the work tree's top level stores and tags the latest
  commit that touched the project folder. The output lists the files to
  commit afterwards (``to_commit``): the state and the new record.
* ``approve-docs G1 [--reviewer NAME] [--date YYYY-MM-DD] [--dry-run] [--json]``:
  set the gate's versioned documents to Approved at the next major version
  with a revision row (see :mod:`npu_harness.approval`); it never commits.
* ``exit-check [--hook]``: Stop hook; keeps Claude working while the active
  stage's gate checks fail (never when ``stop_hook_active`` is true). The
  active stage is the latest begun: S6 runs G5 ``--partial S6``, S8 runs G5,
  and S7 (whose exit gate G6 is not built) is never blocked.
* ``ci [--summary FILE] [--json]``: validate every product-research,
  architecture-and-plan, design and verification document,
  run ``state_valid``, re-run every passed or waived gate (a failure fails;
  failures a waiver accepted do not) and the next open gate for information;
  write a Markdown summary (to ``$GITHUB_STEP_SUMMARY`` in GitHub Actions).
  Exit 0 or 1. See :mod:`npu_harness.ci`.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable, Sequence
from dataclasses import replace
from pathlib import Path

from npu_harness import (
    approval,
    checks,
    ci,
    cli_trace,
    gates,
    gitinfo,
    hookio,
    integrity,
    layout,
    schema,
    versioning,
)
from npu_harness import state as st
from npu_harness.cli_common import (
    Io,
    add_project_dir,
    default_io,
    emit,
    iso_date,
    parse_args,
    project_dir,
    warn,
)

_REASON_LIMIT = 600


def build_parser() -> argparse.ArgumentParser:
    """Build the ``npu-gate`` argument parser.

    Returns:
        The parser.
    """
    parser = argparse.ArgumentParser(prog="npu-gate", description="npu gate checks and decisions")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="run a gate's checks")
    check.add_argument("gate", help="gate ID, for example G1")
    check.add_argument("--partial", default=None, help="only the checks of this sub-stage")
    check.add_argument("--json", action="store_true")

    record = sub.add_parser("record", help="record a gate decision")
    record.add_argument("gate", help="gate ID, for example G1")
    record.add_argument("--decision", required=True, choices=tuple(gates.DECISIONS))
    record.add_argument("--reviewer", required=True)
    record.add_argument("--mode", choices=gates.MODES, default=None)
    record.add_argument("--notes", default="")
    record.add_argument(
        "--reopen", action="store_true", help="re-decide a gate that is not open (needs --notes)"
    )
    record.add_argument(
        "--cascade",
        action="store_true",
        help="with --reopen: also reopen the later gates that are already decided",
    )
    record.add_argument(
        "--no-tag", action="store_true", help="do not create the npu/<project>/<gate> git tag"
    )
    record.add_argument("--json", action="store_true")

    approve = sub.add_parser(
        "approve-docs", help="approve the gate's versioned documents (never commits)"
    )
    approve.add_argument("gate", help="G0 to G5")
    approve.add_argument(
        "--reviewer", default=None, help="revision-row author (default: each document's Owner)"
    )
    approve.add_argument("--date", type=iso_date, default=None, help="YYYY-MM-DD (default: today)")
    approve.add_argument("--dry-run", action="store_true", help="show the changes, write nothing")
    approve.add_argument("--json", action="store_true")

    exit_check = sub.add_parser("exit-check", help="Stop hook: block while stage checks fail")
    exit_check.add_argument("--hook", action="store_true")

    ci_parser = sub.add_parser("ci", help="CI: validate documents and re-run decided gates")
    ci_parser.add_argument(
        "--summary",
        default=None,
        metavar="FILE",
        help="append the Markdown summary here (default: $GITHUB_STEP_SUMMARY when set)",
    )
    ci_parser.add_argument("--json", action="store_true")

    for subparser in (check, record, approve, exit_check, ci_parser):
        add_project_dir(subparser)
    return parser


def _gate(defs: Sequence[gates.GateDef], gate_id: str) -> gates.GateDef:
    """Find a built gate; raise a usage error for an unknown one."""
    gate = gates.gate_by_id(defs, gate_id)
    if gate is None:
        raise UsageError(f"unknown gate '{gate_id}' (known: {', '.join(g.id for g in defs)})")
    if not gates.is_built(gate):
        raise gates.GateError(f"{gate.id} is not built in this plugin version")
    return gate


class UsageError(Exception):
    """Raised for a bad gate or stage argument (exit code 2)."""


def _snapshot(root: Path, gate: gates.GateDef, io: Io) -> checks.Snapshot:
    """Read the project files a gate needs."""
    return checks.read_snapshot(root, io.plugin_root, gate.artifacts)


def cmd_check(args: argparse.Namespace, io: Io) -> int:
    """Run a gate's checks and print one line per check."""
    root = project_dir(args.project_dir, io)
    defs = gates.read_gates(root, io.plugin_root)
    gate = _gate(defs, args.gate)
    if args.partial is not None and args.partial not in st.STAGES:
        raise UsageError(f"--partial must be a sub-stage S0 to S16, got '{args.partial}'")
    snap = _snapshot(root, gate, io)
    results = gates.run_gate(gate, snap, args.partial)
    passed = not gates.failing(results)
    blocking = gates.unpassed_entry_gates(gate, defs, snap.files)
    warnings = [gates.entry_warning(gate.id, blocking)] if blocking else []
    if args.json:
        data = {
            "gate": gate.id,
            "partial": args.partial,
            "passed": passed,
            "checks": [{"id": r.id, "passed": r.passed, "detail": r.detail} for r in results],
            "warnings": warnings,
        }
        emit(io, json.dumps(data, indent=2))
    else:
        scope = f" (partial {args.partial})" if args.partial else ""
        count = sum(r.passed for r in results)
        emit(io, f"{gate.id} {gate.name}{scope}: {count}/{len(results)} checks pass")
        for line in (*gates.render_results(results), *(f"warning: {w}" for w in warnings)):
            emit(io, line)
    return 0 if passed else 1


def _as_open(snap: checks.Snapshot, gate_ids: Iterable[str]) -> checks.Snapshot:
    """Return the snapshot with gates set back to open in its ``state.json``.

    ``npu-gate record`` judges the state the decision starts from: a gate
    being re-decided (and the later gates ``--cascade`` reopens) no longer
    counts as decided, so its own missing or stale record does not block it.
    """
    data = json.loads(snap.files[checks.STATE_PATH])
    for gid in gate_ids:
        data["gates"][gid] = {
            "status": "open",
            "mode": data["gates"][gid]["mode"],
            "decided_at": None,
            "record": None,
        }
    return checks.with_files(snap, {checks.STATE_PATH: json.dumps(data)})


def _cascade(state: st.State, gate: gates.GateDef, args: argparse.Namespace) -> tuple[str, ...]:
    """Return the later decided gates a ``--reopen`` must reopen (refuse without --cascade)."""
    current = st.gate_state(state, gate.id)
    if not args.reopen or current is None or current.status == "open":
        return ()
    later = gates.later_decided(state, gate.id)
    if later and not args.cascade:
        listing = ", ".join(f"{gid} ({status})" for gid, status in later)
        raise gates.GateError(
            f"{gate.id} has later decisions that rest on it: {listing}. Re-deciding {gate.id} "
            "needs --cascade, which reopens them too; ask the user first."
        )
    return tuple(gid for gid, _ in later)


def _doc_versions(snap: checks.Snapshot) -> dict[str, str]:
    """Return the control-table version of every versioned document present.

    Not only the gate's own documents: a concept document re-approved at G2,
    or the risk register at G0, is recorded too.
    """
    found = (
        (path, versioning.version_of(snap.files[path])) for path in checks.versioned_present(snap)
    )
    return {path: version for path, version in found if version}


_SHOWN_CHANGES = 10


def _uncommitted(info: gitinfo.GitInfo) -> str | None:
    """Describe uncommitted changes in the watched documents, or return None."""
    if not info.changed:
        return None
    shown = ", ".join(info.changed[:_SHOWN_CHANGES])
    more = (
        f" (+{len(info.changed) - _SHOWN_CHANGES} more)"
        if len(info.changed) > _SHOWN_CHANGES
        else ""
    )
    return (
        f"uncommitted changes in product-research documents: {shown}{more}. "
        "Commit them so the record and the tag point at the approved text."
    )


def _nesting(info: gitinfo.GitInfo) -> str | None:
    """Explain which commit a nested project records, or return None at HEAD."""
    if not info.commit:
        return (
            f"no commit touches {info.path} yet, so the record stores no commit and no tag is "
            "made; commit the project's files first"
        )
    if not info.behind_head:
        return None
    return (
        f"the project is nested at {info.path} in a larger git work tree; recorded and tagged "
        f"{info.commit[:12]}, the latest commit that touched it, not HEAD ({info.head[:12]})"
    )


def _git_warnings(info: gitinfo.GitInfo | None) -> tuple[str, ...]:
    """Return the git warnings of a record: uncommitted documents and nesting."""
    if info is None:
        return ()
    return tuple(text for text in (_uncommitted(info), _nesting(info)) if text)


def _tag(
    root: Path,
    project: str,
    gate: gates.GateDef,
    record: gates.GateRecord,
    commit: str,
) -> tuple[str, str | None]:
    """Create the annotated tag for a pass or waive on the recorded commit.

    Returns:
        ``(name tried, name created or None when git refused)``.
    """
    name = gitinfo.free_tag(root, f"npu/{project}/{gate.id}", record.reopened_from is not None)
    message = f"{gate.id} {gate.name}: {gates.DECISIONS[record.decision]} by {record.reviewer}"
    return name, gitinfo.create_tag(root, name, message, commit)


def _watched(lay: layout.Layout) -> tuple[str, ...]:
    """Return the folders and files whose uncommitted changes a record warns about."""
    return (
        *lay.validated_dirs,
        *(p for p in lay.versioned_documents() if p.startswith("docs/program/")),
    )


def cmd_record(args: argparse.Namespace, io: Io) -> int:
    """Re-run the checks, then record the decision and update the state."""
    root = project_dir(args.project_dir, io)
    state = st.read_state(root, io.plugin_root)
    defs = gates.read_gates(root, io.plugin_root)
    gate = _gate(defs, args.gate)
    cascade = _cascade(state, gate, args)
    snap = _as_open(_snapshot(root, gate, io), (gate.id, *cascade))
    problems = checks.integrity_problems(snap)
    if problems:
        raise gates.GateError(f"cannot record {gate.id}: {problems[0]}")
    results = gates.run_gate(gate, snap)
    new, record = gates.apply_decision(
        gates.reopen_gates(state, cascade),
        gate,
        args.decision,
        args.reviewer,
        args.mode or gate.mode,
        args.notes,
        results,
        io.now(),
        gates.entry_gates(gate.closes, defs),
        reopen=args.reopen,
        configured_mode=gate.mode,
    )
    closes = args.decision in ("pass", "waive")
    if closes:
        frozen = integrity.matching_files(root, gate.freeze) if gate.freeze else ()
        record = gates.with_hashes(record, integrity.digests(root, frozen))
        record = replace(record, doc_versions=_doc_versions(snap))
    info = gitinfo.inspect(root, _watched(snap.layout))
    warnings = list(_git_warnings(info))
    committed = info if info is not None and info.commit else None
    if committed is not None:
        record = replace(record, git=gitinfo.to_record(committed))
    data = gates.record_to_dict(record)
    problems = schema.validate(data, schema.load_schema("gate-record", io.plugin_root))
    if problems:
        raise gates.GateError("gate record fails its schema: " + "; ".join(problems))
    if closes and committed is not None and not args.no_tag:
        name, tag = _tag(root, state.project, gate, record, committed.commit)
        if tag is None:
            warnings.append(f"could not create tag {name}; the decision stands")
        record = replace(record, tag=tag)
        data = gates.record_to_dict(record)
    decided = st.gate_state(new, gate.id)
    digest = integrity.record_digest(data) if closes else None
    new = st.set_gate(new, gate.id, replace(decided, frozen_digest=digest))
    path = root / ".npu" / "gates" / f"{gate.id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    st.write_state(root, new)
    for text in warnings:
        warn(io, f"npu-gate record ({state.project}): warning: {text}")
    record_path = path.relative_to(root).as_posix()
    to_commit = [layout.STATE_PATH, record_path]
    reopened = [(gid, st.gate_state(state, gid).status) for gid in cascade]
    frozen_now = list(gate.freeze) if closes else []
    if args.json:
        result = {
            "project": state.project,
            "gate": gate.id,
            "name": gate.name,
            "decision": args.decision,
            "status": gates.DECISIONS[args.decision],
            "reviewer": record.reviewer,
            "mode": record.mode,
            "record": record_path,
            "stage": new.stage,
            "git": dict(record.git) if record.git is not None else None,
            "nested": bool(info is not None and info.nested),
            "tag": record.tag,
            "reopened": [{"gate": gid, "was": was} for gid, was in reopened],
            "frozen": frozen_now,
            "warnings": warnings,
            "to_commit": to_commit,
        }
        emit(io, json.dumps(result, indent=2))
        return 0
    status = gates.DECISIONS[args.decision]
    emit(io, f"{state.project}: {gate.id} {gate.name}: {status} by {record.reviewer}.")
    emit(io, f"Record: {record_path}. Stage: {new.stage}.")
    if record.tag and committed is not None:
        emit(io, f"Tag: {record.tag} on {committed.commit[:12]}.")
    if reopened:
        emit(io, "Reopened by --cascade: " + ", ".join(f"{g} (was {w})" for g, w in reopened) + ".")
    if frozen_now:
        emit(io, "Frozen now: " + ", ".join(frozen_now))
    emit(io, "To commit: " + ", ".join(to_commit))
    return 0


def cmd_approve_docs(args: argparse.Namespace, io: Io) -> int:
    """Approve the gate's versioned documents: Approved, next major version, revision row."""
    root = project_dir(args.project_dir, io)
    state = st.read_state(root, io.plugin_root)
    defs = gates.read_gates(root, io.plugin_root)
    gate = gates.gate_by_id(defs, args.gate)
    if gate is None:
        raise UsageError(f"unknown gate '{args.gate}' (known: {', '.join(g.id for g in defs)})")
    if gate.id not in approval.GATES:
        raise gates.GateError(
            f"approve-docs covers {', '.join(approval.GATES[:-1])} and {approval.GATES[-1]}, "
            f"not {gate.id}"
        )
    lay = layout.for_project(root)
    date = args.date or io.now()[:10]
    if lay.version < 2:
        emit(
            io, f"{state.project}: layout 1: documents carry no control table; nothing to approve."
        )
        return 0
    docs = {
        path: (root / path).read_text(encoding="utf-8")
        for path in approval.scope(lay, gate.id)
        if (root / path).is_file()
    }
    data = json.loads((root / layout.STATE_PATH).read_text(encoding="utf-8"))
    result = approval.plan(lay, gate.id, docs, data, date, args.reviewer or "")
    if not result.ok:
        for problem in result.problems:
            warn(io, f"npu-gate approve-docs ({state.project}): {problem.path}: {problem.reason}")
        warn(io, "npu-gate approve-docs: nothing written; fix the documents above and run it again")
        return 1
    if not args.dry_run:
        for change in result.approved:
            (root / change.path).write_text(change.text, encoding="utf-8")
    files = [change.path for change in result.approved]
    if args.json:
        summary = {
            "project": state.project,
            "gate": gate.id,
            "dry_run": args.dry_run,
            "date": date,
            "reviewer": args.reviewer,
            "changed": [
                {
                    "path": c.path,
                    "from": c.old_version,
                    "to": c.new_version,
                    "status_from": c.old_status,
                }
                for c in result.approved
            ],
            "skipped": [{"path": k.path, "reason": k.reason} for k in result.skipped],
            "problems": [],
            "files": files,
        }
        emit(io, json.dumps(summary, indent=2))
        return 0
    verb = "would approve" if args.dry_run else "approved"
    emit(io, f"{state.project}: {gate.id} {gate.name}: {verb} {len(files)} documents ({date}).")
    for change in result.approved:
        emit(
            io,
            f"  {change.path}: {change.old_version} {change.old_status} -> "
            f"{change.new_version} {approval.APPROVED}",
        )
    for skip in result.skipped:
        emit(io, f"  skipped {skip.path}: {skip.reason}")
    if files and not args.dry_run:
        emit(io, "Changed (not committed): " + ", ".join(files))
    return 0


def blocking_reason(
    state: st.State, defs: Sequence[gates.GateDef], snap: checks.Snapshot
) -> str | None:
    """Explain why the active stage is not finished, or return None.

    Args:
        state: The state (``active`` must be set for a block).
        defs: Gate definitions.
        snap: Project snapshot.

    Returns:
        A short, actionable reason listing failing check IDs and missing files.
        A failing check that only the user can make pass
        (:attr:`npu_harness.checks.CheckSpec.decision`, such as accepting an
        ADR) does not block: the agent has nothing to fix there.
    """
    if state.active is None:
        return None
    fed = gates.feeding_gate(state.active.stage, defs)
    if fed is None:
        return None
    gate, partial = fed
    users = {cid for cid, spec in checks.REGISTRY.items() if spec.decision}
    failed = [r for r in gates.failing(gates.run_gate(gate, snap, partial)) if r.id not in users]
    if not failed:
        return None
    missing = gates.missing_artifacts(gate, snap.files, partial, snap.layout)
    scope = f" --partial {partial}" if partial else ""
    parts = [
        f"npu: {state.active.command} ({state.active.stage}) is not finished.",
        f"`npu-gate check {gate.id}{scope}` fails: {', '.join(r.id for r in failed)}.",
    ]
    if missing:
        parts.append(f"Missing: {', '.join(missing)}.")
    parts.append(
        "Fix these (run the command for details), or run `npu-state end` if you are "
        "deliberately stopping (for example while a subagent is still writing)."
    )
    return hookio.truncate(" ".join(parts), _REASON_LIMIT)


def hook_exit_check(io: Io) -> int:
    """Stop hook: print a block decision while the active stage's checks fail."""
    payload, problem = hookio.read_hook_input(io.stdin)
    if problem:
        warn(io, f"npu-gate exit-check --hook: {problem}")
    if payload.get("stop_hook_active") is True:
        return 0
    root = project_dir(None, io, payload)
    if not st.has_state(root):
        return 0
    state = st.read_state(root, io.plugin_root)
    defs = gates.read_gates(root, io.plugin_root)
    snap = checks.read_snapshot(root, io.plugin_root, tuple(a for g in defs for a in g.artifacts))
    reason = blocking_reason(state, defs, snap)
    if reason:
        emit(io, hookio.block_output(reason))
    return 0


def cmd_exit_check(args: argparse.Namespace, io: Io) -> int:
    """Manual exit check: print the reason and exit 1 while the stage is unfinished."""
    root = project_dir(args.project_dir, io)
    state = st.read_state(root, io.plugin_root)
    defs = gates.read_gates(root, io.plugin_root)
    snap = checks.read_snapshot(root, io.plugin_root, tuple(a for g in defs for a in g.artifacts))
    reason = blocking_reason(state, defs, snap)
    emit(io, reason or "Nothing blocks stopping: no stage command is unfinished.")
    return 1 if reason else 0


def cmd_ci(args: argparse.Namespace, io: Io) -> int:
    """CI: validate documents, check the state, re-run decided gates, preview the next one."""
    root = project_dir(args.project_dir, io)
    state = st.read_state(root, io.plugin_root)
    defs = gates.read_gates(root, io.plugin_root)
    checked, issues = cli_trace.validate_files((), root)
    snap = checks.read_snapshot(root, io.plugin_root, tuple(a for g in defs for a in g.artifacts))
    report = ci.build_report(state, defs, snap, checked, issues)
    summary = ci.render_summary(report)
    target = args.summary or io.env.get("GITHUB_STEP_SUMMARY") or None
    if target:
        with Path(target).open("a", encoding="utf-8") as handle:
            handle.write(summary)
    if args.json:
        emit(io, json.dumps(ci.report_to_dict(report, target), indent=2))
    else:
        emit(io, summary.rstrip())
    return 0 if report.ok else 1


_COMMANDS = {
    "check": cmd_check,
    "record": cmd_record,
    "approve-docs": cmd_approve_docs,
    "exit-check": cmd_exit_check,
    "ci": cmd_ci,
}


def main(argv: Sequence[str] | None = None, io: Io | None = None) -> int:
    """Run ``npu-gate``.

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
    if args.command == "exit-check" and args.hook:
        try:
            return hook_exit_check(io)
        except Exception as exc:  # a hook must never break the session
            warn(io, f"npu-gate exit-check --hook: {type(exc).__name__}: {exc}")
            return 0
    try:
        return _COMMANDS[args.command](args, io)
    except UsageError as exc:
        warn(io, f"npu-gate {args.command}: {exc}")
        return 2
    except BrokenPipeError:
        raise  # guarded() ends quietly
    except (st.StateError, gates.GateError, OSError) as exc:
        warn(io, f"npu-gate {args.command}: {exc}")
        return 1
