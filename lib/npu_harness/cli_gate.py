"""``npu-gate``: run gate checks, record gate decisions, and the Stop hook.

Subcommands (contract section 7):

* ``check G1 [--partial S1] [--json]``: run the checks; exit 1 if any fail.
  Gates without checks (G3-G12 in this version) are refused as not built.
* ``record G1 --decision pass|fail|waive --reviewer NAME [--mode M] [--notes T]
  [--reopen [--cascade]]``: re-run the checks, write ``.npu/gates/G1.json``
  (with the gate's freeze globs and the SHA-256 of every file under them on
  pass or waive) and update the state, including a digest of those hashes
  (``frozen_digest``). Refused while another decided gate's record is
  missing, invalid or disagrees with the state. A gate that is not open needs
  ``--reopen --notes``; if later gates are already decided, ``--cascade`` too,
  which sets them back to open. A ``--mode`` weaker than the configured one
  needs ``--notes``.
* ``exit-check [--hook]``: Stop hook; keeps Claude working while the active
  stage's gate checks fail (never when ``stop_hook_active`` is true).
* ``ci [--summary FILE] [--json]``: validate every product-research document,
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
    checks,
    ci,
    cli_trace,
    gates,
    gitinfo,
    hookio,
    integrity,
    schema,
    versioning,
)
from npu_harness import state as st
from npu_harness.cli_common import (
    Io,
    add_project_dir,
    default_io,
    emit,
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

    for subparser in (check, record, exit_check, ci_parser):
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
    gate = _gate(gates.read_gates(root, io.plugin_root), args.gate)
    if args.partial is not None and args.partial not in st.STAGES:
        raise UsageError(f"--partial must be a sub-stage S0 to S16, got '{args.partial}'")
    results = gates.run_gate(gate, _snapshot(root, gate, io), args.partial)
    passed = not gates.failing(results)
    if args.json:
        data = {
            "gate": gate.id,
            "partial": args.partial,
            "passed": passed,
            "checks": [{"id": r.id, "passed": r.passed, "detail": r.detail} for r in results],
        }
        emit(io, json.dumps(data, indent=2))
    else:
        scope = f" (partial {args.partial})" if args.partial else ""
        count = sum(r.passed for r in results)
        emit(io, f"{gate.id} {gate.name}{scope}: {count}/{len(results)} checks pass")
        for line in gates.render_results(results):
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


def _doc_versions(gate: gates.GateDef, snap: checks.Snapshot) -> dict[str, str]:
    """Return the control-table version of each versioned document of the gate."""
    versioned = set(snap.layout.versioned_documents())
    found = (
        (path, versioning.version_of(snap.files[path]))
        for path in gate.artifacts
        if path in versioned and path in snap.files
    )
    return {path: version for path, version in found if version}


_SHOWN_CHANGES = 10


def _warn_uncommitted(io: Io, info: gitinfo.GitInfo) -> None:
    """Warn on stderr when product-research documents have uncommitted changes."""
    if not info.changed:
        return
    shown = ", ".join(info.changed[:_SHOWN_CHANGES])
    more = (
        f" (+{len(info.changed) - _SHOWN_CHANGES} more)"
        if len(info.changed) > _SHOWN_CHANGES
        else ""
    )
    warn(
        io,
        f"npu-gate record: warning: uncommitted changes in product-research documents: "
        f"{shown}{more}. Commit them so the record and the tag point at the approved text.",
    )


def _tag(
    root: Path, project: str, gate: gates.GateDef, record: gates.GateRecord, io: Io
) -> str | None:
    """Create the annotated tag for a pass or waive; warn and return None on failure."""
    name = gitinfo.free_tag(root, f"npu/{project}/{gate.id}", record.reopened_from is not None)
    message = f"{gate.id} {gate.name}: {gates.DECISIONS[record.decision]} by {record.reviewer}"
    created = gitinfo.create_tag(root, name, message)
    if created is None:
        warn(io, f"npu-gate record: warning: could not create tag {name}; the decision stands")
    return created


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
        record = replace(record, doc_versions=_doc_versions(gate, snap))
    info = gitinfo.inspect(root, snap.layout.validated_dirs)
    if info is not None:
        record = replace(record, git=gitinfo.to_record(info))
        _warn_uncommitted(io, info)
    data = gates.record_to_dict(record)
    problems = schema.validate(data, schema.load_schema("gate-record", io.plugin_root))
    if problems:
        raise gates.GateError("gate record fails its schema: " + "; ".join(problems))
    if closes and info is not None and not args.no_tag:
        record = replace(record, tag=_tag(root, state.project, gate, record, io))
        data = gates.record_to_dict(record)
    decided = st.gate_state(new, gate.id)
    digest = integrity.record_digest(data) if closes else None
    new = st.set_gate(new, gate.id, replace(decided, frozen_digest=digest))
    path = root / ".npu" / "gates" / f"{gate.id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    st.write_state(root, new)
    emit(io, f"{gate.id} {gate.name}: {gates.DECISIONS[args.decision]} by {record.reviewer}.")
    emit(io, f"Record: {path.relative_to(root).as_posix()}. Stage: {new.stage}.")
    if record.tag and info is not None:
        emit(io, f"Tag: {record.tag} on {info.commit[:12]}.")
    if cascade:
        was = ", ".join(f"{gid} (was {st.gate_state(state, gid).status})" for gid in cascade)
        emit(io, f"Reopened by --cascade: {was}.")
    if closes and gate.freeze:
        emit(io, "Frozen now: " + ", ".join(gate.freeze))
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
    """
    if state.active is None:
        return None
    fed = gates.feeding_gate(state.active.stage, defs)
    if fed is None:
        return None
    gate, partial = fed
    failed = gates.failing(gates.run_gate(gate, snap, partial))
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
