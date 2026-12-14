"""The ``npu-gate ci`` report: what a chip project's CI checks (update 1, section 6).

``npu-gate ci`` validates every product-research document, runs
``state_valid``, re-runs the checks of every passed or waived gate (a failure
fails the build: this catches drift in frozen files) and runs the next open
gate's checks for information. A check that already failed when a gate was
*waived* (the waive record lists it as failed) is reported as ``waived`` and
does not fail the build; any other failure does.

This module is pure: :func:`build_report` takes data the CLI has read, and
:func:`report_to_dict` and :func:`render_summary` turn the report into the
``--json`` output and the Markdown summary.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from npu_harness import checks, gates, integrity, validators
from npu_harness import state as st

_SHOWN_PROBLEMS = 20


@dataclass(frozen=True)
class GateRun:
    """The checks of one gate as CI ran them.

    Attributes:
        gate: Gate ID.
        name: Gate name.
        status: The gate's status in ``state.json``.
        ok: True when every check passes or failed only as the waiver accepted.
        checks: ``(result, waived)`` pairs in gate order.
    """

    gate: str
    name: str
    status: str
    ok: bool
    checks: tuple[tuple[gates.CheckResult, bool], ...]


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


def gate_run(
    gate: gates.GateDef,
    status: str,
    results: Sequence[gates.CheckResult],
    record: Mapping[str, Any],
) -> GateRun:
    """Judge one gate's fresh check results.

    Args:
        gate: The gate.
        status: Its status in the state.
        results: Fresh check results.
        record: Its gate record (empty when there is none).

    Returns:
        The run; failures the waiver accepted are marked ``waived``.
    """
    accepted = accepted_failures(record) if status == "waived" else frozenset()
    pairs = tuple((result, not result.passed and result.id in accepted) for result in results)
    ok = all(result.passed or waived for result, waived in pairs)
    return GateRun(gate.id, gate.name, status, ok, pairs)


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
        gate_run(gate, status(gate), gates.run_gate(gate, snap), records.get(gate.id, {}))
        for gate in built
        if status(gate) in st.PASSED_STATUSES
    )
    upcoming = next((gate for gate in built if status(gate) not in st.PASSED_STATUSES), None)
    following = (
        gate_run(upcoming, status(upcoming), gates.run_gate(upcoming, snap), {})
        if upcoming is not None
        else None
    )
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
            {"id": r.id, "passed": r.passed, "detail": r.detail, "waived": waived}
            for r, waived in run.checks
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
    """Summarise a gate run: counts, waived checks and failures."""
    passed = sum(result.passed for result, _ in run.checks)
    parts = [f"{passed}/{len(run.checks)} checks pass"]
    waived = [result.id for result, flag in run.checks if flag]
    failing = [result.id for result, flag in run.checks if not result.passed and not flag]
    if waived:
        parts.append("waived at the decision: " + ", ".join(waived))
    if failing:
        parts.append("failing: " + ", ".join(failing))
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
        for result, waived in run.checks
        if not result.passed and not waived
    ]
    return found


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
    problems = _problems(report)
    if problems:
        shown = problems[:_SHOWN_PROBLEMS]
        more = len(problems) - len(shown)
        lines += ["", "## Problems", "", *(f"- {item}" for item in shown)]
        lines += [f"- ... {more} more"] if more else []
    return "\n".join(lines) + "\n"
