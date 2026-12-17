"""The ``npu-gate ci`` report: what a chip project's CI checks (update 1, section 6).

``npu-gate ci`` validates every project document (product research, the
stage-2 architecture-and-plan documents and the stage-3 design and
verification documents that exist), runs
``state_valid``, re-runs the checks of every passed or waived gate (a failure
fails the build: this catches drift in frozen files) and runs the next open
gate's checks for information. A check that already failed when a gate was
*waived* (the waive record lists it as failed) is reported as ``waived`` and
does not fail the build; any other failure does.

A decided gate is judged by the checks its record lists, the checks it was
decided on, plus the integrity checks it defines (``state_valid`` and
``frozen_intact``), which are always required even when an older record does
not list them: drift in frozen files must fail CI. Any other check the gate
has now but the record does not list (the plugin added it after the decision)
is run and reported as ``new``: advisory, it never fails the build. A
recorded check this plugin version no longer has is reported as ``retired``
and not run. So a plugin upgrade cannot fail a frozen project for a new check;
the project sees the new checks' results and can act on them. A gate
without a record (``state_valid`` fails then) runs all its current checks.

This module is pure: :func:`build_report` takes data the CLI has read, and
:func:`report_to_dict` and :func:`render_summary` turn the report into the
``--json`` output and the Markdown summary.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from npu_harness import checks, gates, integrity, validators
from npu_harness import state as st

_SHOWN_PROBLEMS = 20


#: Roles of a check in a CI run: decided on (``required``), a failure the
#: waiver accepted (``waived``), added after the decision (``new``), or no
#: longer in this plugin version (``retired``). Only ``required`` failures fail.
REQUIRED, WAIVED, NEW, RETIRED = "required", "waived", "new", "retired"
#: Integrity checks: always required for a decided gate that defines them,
#: whether or not its record lists them (they never become ``new``).
ALWAYS_REQUIRED: tuple[str, ...] = ("state_valid", "frozen_intact")
_ADVISORY_ROLES = frozenset({WAIVED, NEW, RETIRED})


@dataclass(frozen=True)
class GateRun:
    """The checks of one gate as CI ran them.

    Attributes:
        gate: Gate ID.
        name: Gate name.
        status: The gate's status in ``state.json``.
        ok: True when every required check passes.
        checks: ``(result, role)`` pairs: recorded checks in record order, then
            new ones in gate order (see :data:`REQUIRED` and the other roles).
    """

    gate: str
    name: str
    status: str
    ok: bool
    checks: tuple[tuple[gates.CheckResult, str], ...]


@dataclass(frozen=True)
class CiReport:
    """Everything ``npu-gate ci`` found.

    Attributes:
        project: Project name.
        layout_version: The project's document layout.
        checked: Documents validated.
        issues: Validation issues (errors and warnings).
        state_valid: ``(passed, detail)`` of the ``state_valid`` check.
        decided: The passed or waived gates, re-run.
        next_gate: The first built gate that is not passed or waived, run for
            information only; None when every built gate is decided.
    """

    project: str
    layout_version: int
    checked: tuple[str, ...]
    issues: tuple[validators.Issue, ...]
    state_valid: tuple[bool, str]
    decided: tuple[GateRun, ...]
    next_gate: GateRun | None

    @property
    def ok(self) -> bool:
        """Return True when CI passes: no validation error, a valid state, intact gates."""
        return (
            not validators.errors(self.issues)
            and self.state_valid[0]
            and all(run.ok for run in self.decided)
        )


def accepted_failures(record: Mapping[str, Any]) -> frozenset[str]:
    """Return the checks a waive record lists as failed.

    Args:
        record: Gate record data.

    Returns:
        Check IDs that failed when the gate was waived; empty for any other
        decision.
    """
    if record.get("decision") != "waive":
        return frozenset()
    listed = record.get("checks")
    rows = listed if isinstance(listed, list) else []
    return frozenset(
        str(row.get("id")) for row in rows if isinstance(row, dict) and row.get("passed") is False
    )


def recorded_checks(record: Mapping[str, Any]) -> tuple[str, ...] | None:
    """Return the check IDs a gate record lists, in record order.

    Args:
        record: Gate record data.

    Returns:
        The distinct IDs, or None when the record lists no checks (no record).
    """
    listed = record.get("checks")
    if not isinstance(listed, list):
        return None
    found = (row.get("id") for row in listed if isinstance(row, dict))
    return tuple(dict.fromkeys(str(cid) for cid in found if cid))


def _role(result: gates.CheckResult, accepted: frozenset[str]) -> str:
    """Return a recorded check's role: waived when the waiver accepted its failure."""
    return WAIVED if not result.passed and result.id in accepted else REQUIRED


def gate_run(
    gate: gates.GateDef,
    status: str,
    snap: checks.Snapshot,
    record: Mapping[str, Any],
    registry: Mapping[str, checks.CheckSpec] = checks.REGISTRY,
) -> GateRun:
    """Re-run one gate the way CI judges it.

    Args:
        gate: The gate (its current definition).
        status: Its status in the state.
        snap: Project snapshot.
        record: Its gate record (empty when there is none).
        registry: Check registry (injectable for tests).

    Returns:
        The run: the recorded checks, and the gate's integrity checks
        (:data:`ALWAYS_REQUIRED`) even when the record omits them, are required
        (failures a waiver accepted are ``waived``); the gate's other checks
        are ``new`` and recorded IDs unknown to the registry are ``retired``.
        Without a record every current check is required.
    """
    accepted = accepted_failures(record) if status == "waived" else frozenset()
    recorded = recorded_checks(record)
    if recorded is None:
        results = gates.run_gate(gate, snap, registry=registry)
        pairs = tuple((r, _role(r, accepted)) for r in results)
    else:
        unlisted = tuple(cid for cid in gate.checks if cid not in recorded)
        integrity = tuple(cid for cid in unlisted if cid in ALWAYS_REQUIRED)
        added = tuple(cid for cid in unlisted if cid not in ALWAYS_REQUIRED)
        known = (*(cid for cid in recorded if cid in registry), *integrity)
        required = gates.run_gate(replace(gate, checks=known), snap, registry=registry)
        fresh = gates.run_gate(replace(gate, checks=added), snap, registry=registry)
        by_id = {r.id: (r, _role(r, accepted)) for r in required}
        retired = {
            cid: (gates.CheckResult(cid, False, "not run: not in this plugin version"), RETIRED)
            for cid in recorded
            if cid not in registry
        }
        pairs = (
            *(by_id.get(cid) or retired[cid] for cid in recorded),
            *(by_id[cid] for cid in integrity),
            *((r, NEW) for r in fresh),
        )
    ok = all(result.passed or role in _ADVISORY_ROLES for result, role in pairs)
    return GateRun(gate.id, gate.name, status, ok, tuple(pairs))


def build_report(
    state: st.State,
    defs: Sequence[gates.GateDef],
    snap: checks.Snapshot,
    checked: Sequence[str],
    issues: Sequence[validators.Issue],
) -> CiReport:
    """Run the CI checks on data the CLI has read.

    Args:
        state: The project state.
        defs: Gate definitions.
        snap: Project snapshot (every gate artifact and record).
        checked: Documents validated.
        issues: Their validation issues.

    Returns:
        The report.
    """
    records = integrity.parse_records(snap.files)
    built = [gate for gate in defs if gates.is_built(gate)]

    def status(gate: gates.GateDef) -> str:
        found = st.gate_state(state, gate.id)
        return found.status if found else "open"

    decided = tuple(
        gate_run(gate, status(gate), snap, records.get(gate.id, {}))
        for gate in built
        if status(gate) in st.PASSED_STATUSES
    )
    upcoming = next((gate for gate in built if status(gate) not in st.PASSED_STATUSES), None)
    following = gate_run(upcoming, status(upcoming), snap, {}) if upcoming is not None else None
    return CiReport(
        state.project,
        state.layout_version,
        tuple(checked),
        tuple(issues),
        checks.state_valid(snap, ()),
        decided,
        following,
    )


def _run_to_dict(run: GateRun) -> dict[str, Any]:
    """Convert a gate run to JSON-ready data."""
    return {
        "gate": run.gate,
        "name": run.name,
        "status": run.status,
        "ok": run.ok,
        "checks": [
            {
                "id": r.id,
                "passed": r.passed,
                "detail": r.detail,
                "waived": role == WAIVED,
                "new": role == NEW,
                "retired": role == RETIRED,
            }
            for r, role in run.checks
        ],
    }


def report_to_dict(report: CiReport, summary_file: str | None) -> dict[str, Any]:
    """Convert a report to the ``npu-gate ci --json`` output.

    Args:
        report: The report.
        summary_file: Where the Markdown summary was written, or None.

    Returns:
        ``{"ok", "project", "layout_version", "validation", "state_valid",
        "decided_gates", "next_gate", "summary_file"}``.
    """
    errors = validators.errors(report.issues)
    return {
        "ok": report.ok,
        "project": report.project,
        "layout_version": report.layout_version,
        "validation": {
            "ok": not errors,
            "files": len(report.checked),
            "errors": len(errors),
            "warnings": len(report.issues) - len(errors),
            "issues": [
                {
                    "path": i.path,
                    "line": i.line,
                    "rule": i.rule,
                    "message": i.message,
                    "severity": i.severity,
                }
                for i in report.issues
            ],
        },
        "state_valid": {"passed": report.state_valid[0], "detail": report.state_valid[1]},
        "decided_gates": [_run_to_dict(run) for run in report.decided],
        "next_gate": _run_to_dict(report.next_gate) if report.next_gate else None,
        "summary_file": summary_file,
    }


def _cell(text: str) -> str:
    """Make text safe for one Markdown table cell."""
    return " ".join(text.split()).replace("|", "\\|")


def _mark(ok: bool) -> str:
    """Return ✓ or ✗."""
    return "✓" if ok else "✗"


def _run_detail(run: GateRun) -> str:
    """Summarise a gate run: counts, waived, failing, new and retired checks."""
    decided = [(r, role) for r, role in run.checks if role in (REQUIRED, WAIVED)]
    passed = sum(result.passed for result, _ in decided)
    parts = [f"{passed}/{len(decided)} checks pass"]
    waived = [result.id for result, role in run.checks if role == WAIVED]
    failing = [r.id for r, role in run.checks if role == REQUIRED and not r.passed]
    new = [f"{r.id} {_mark(r.passed)}" for r, role in run.checks if role == NEW]
    retired = [result.id for result, role in run.checks if role == RETIRED]
    if waived:
        parts.append("waived at the decision: " + ", ".join(waived))
    if failing:
        parts.append("failing: " + ", ".join(failing))
    if new:
        parts.append("new since the decision (advisory): " + ", ".join(new))
    if retired:
        parts.append("retired (not in this plugin version): " + ", ".join(retired))
    return "; ".join(parts)


def _problems(report: CiReport) -> list[str]:
    """List the problems that fail CI, most useful first."""
    found = [
        f"`{i.path}:{i.line}` [{i.rule}] {_cell(i.message)}"
        for i in validators.errors(report.issues)
    ]
    if not report.state_valid[0]:
        found.append(f"state_valid: {_cell(report.state_valid[1])}")
    found += [
        f"{run.gate} {result.id}: {_cell(result.detail)}"
        for run in report.decided
        for result, role in run.checks
        if not result.passed and role == REQUIRED
    ]
    return found


def _advisories(report: CiReport) -> list[str]:
    """List failing checks added since a gate's decision (they never fail CI)."""
    return [
        f"{run.gate} {result.id} (new since the decision): {_cell(result.detail)}"
        for run in report.decided
        for result, role in run.checks
        if not result.passed and role == NEW
    ]


def render_summary(report: CiReport) -> str:
    """Render the Markdown summary (``$GITHUB_STEP_SUMMARY`` in GitHub Actions).

    Args:
        report: The report.

    Returns:
        Markdown ending with a newline.
    """
    errors = validators.errors(report.issues)
    warnings = len(report.issues) - len(errors)
    lines = [
        f"# npu product research CI: {report.project}",
        "",
        f"**Result: {'passed' if report.ok else 'failed'}**",
        "",
        "| Step | Result | Detail |",
        "| --- | --- | --- |",
        f"| Validate documents | {_mark(not errors)} | {len(report.checked)} files, "
        f"{len(errors)} errors, {warnings} warnings |",
        f"| state_valid | {_mark(report.state_valid[0])} | {_cell(report.state_valid[1])} |",
    ]
    lines += [
        f"| {run.gate} {run.name} ({run.status}) | {_mark(run.ok)} | {_run_detail(run)} |"
        for run in report.decided
    ]
    upcoming = report.next_gate
    if upcoming is None:
        last = report.decided[-1].gate if report.decided else "the decided gates"
        lines.append(f"| Next gate | — | No open gate is built after {last} |")
    else:
        lines.append(
            f"| Next: {upcoming.gate} {upcoming.name} ({upcoming.status}, information only) "
            f"| {_mark(upcoming.ok)} | {_run_detail(upcoming)} |"
        )
    for title, items in (
        ("Problems", _problems(report)),
        ("Advisory (does not fail CI)", _advisories(report)),
    ):
        shown = items[:_SHOWN_PROBLEMS]
        more = len(items) - len(shown)
        lines += ["", f"## {title}", "", *(f"- {item}" for item in shown)] if items else []
        lines += [f"- ... {more} more"] if more else []
    return "\n".join(lines) + "\n"
