"""Approve a gate's versioned documents (``npu-gate approve-docs``, findings A4/A5).

At a gate the documents it judges move to ``Approved`` at the next major
version and gain a revision-history row. Doing that by hand, or with a naive
script that appends to the end of the file, breaks on documents whose
``## Revision history`` is not the last section (the risk register). This
module computes the new text of each document; the CLI writes it and never
commits.

Scope per gate (layout 2 only; layout-1 documents carry no control table):

* ``G0``: the risk register.
* ``G1``: the concept and competition documents and the risk register.
* ``G2``: the requirements documents (not the generated traceability
  matrix), the risk register, and any concept or competition document changed
  since its approval.
* ``G3``: the S4 architecture documents (not the generated allocation
  report) and the risk register.
* ``G4``: the S5 micro-architecture documents, the risk register, and any S4
  document changed since its approval.
* ``G5``: the stage-3 design and verification documents (S6, S7 and S8) and
  the risk register.

A document already ``Approved`` or ``Frozen`` at a major version ``X.0`` with
no later revision row is skipped; any other present document gets Status
``Approved``, Version ``next major`` (``0.x`` -> ``1.0``, ``1.y`` -> ``2.0``),
Date the approval date, and the row
``| <version> | <date> | <reviewer, else the Owner cell> | Approved for <gate> |``.
Everything here is pure.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from npu_harness import guard, versioning
from npu_harness.layout import Layout
from npu_harness.tables import find_tables, mask_ignored_lines, render_row

#: Gates whose documents ``approve-docs`` covers.
GATES: tuple[str, ...] = ("G0", "G1", "G2", "G3", "G4", "G5")
APPROVED = "Approved"
_SETTLED = ("Approved", "Frozen")


@dataclass(frozen=True)
class Approval:
    """A document to approve and its new text.

    Attributes:
        path: Project-relative path.
        old_version: Version before the approval.
        new_version: The next major version.
        old_status: Status before the approval.
        text: The document with the new control row and revision row.
    """

    path: str
    old_version: str
    new_version: str
    old_status: str
    text: str


@dataclass(frozen=True)
class Skip:
    """A document in scope that stays as it is.

    Attributes:
        path: Project-relative path.
        reason: Why, for example ``already Approved at 1.0`` or ``missing``.
    """

    path: str
    reason: str


@dataclass(frozen=True)
class Problem:
    """A document in scope that cannot be approved.

    Attributes:
        path: Project-relative path.
        reason: What blocks it.
    """

    path: str
    reason: str


@dataclass(frozen=True)
class Plan:
    """The approvals of one gate.

    Attributes:
        gate: Gate ID.
        approved: Documents to change.
        skipped: Documents left as they are.
        problems: Documents that block the approval.
    """

    gate: str
    approved: tuple[Approval, ...]
    skipped: tuple[Skip, ...]
    problems: tuple[Problem, ...]

    @property
    def ok(self) -> bool:
        """True when no document blocks the approval."""
        return not self.problems


def scope(lay: Layout, gate_id: str) -> tuple[str, ...]:
    """Return the versioned documents a gate approves.

    Args:
        lay: The project's document layout.
        gate_id: ``G0`` to ``G5``.

    Returns:
        Paths in approval order; empty for layout 1 and for other gates.
    """
    if lay.version < 2 or gate_id not in GATES:
        return ()
    risks = lay.path("risk_register")
    versioned = lay.versioned_documents()

    def of_stage(stage: str) -> tuple[str, ...]:
        produced = set(lay.stage_artifacts(stage))
        return tuple(path for path in versioned if path in produced and path != risks)

    concept, competition, requirements = of_stage("S1"), of_stage("S2"), of_stage("S3")
    architecture, micro = of_stage("S4"), of_stage("S5")
    design = (*of_stage("S6"), *of_stage("S7"), *of_stage("S8"))
    return {
        "G0": (risks,),
        "G1": (*concept, *competition, risks),
        "G2": (*requirements, risks, *concept, *competition),
        "G3": (*architecture, risks),
        "G4": (*micro, risks, *architecture),
        "G5": (*design, risks),
    }[gate_id]


def _revision_table_line(text: str) -> tuple[int, int] | None:
    """Return ``(header line, insert-after line)`` of the revision table, 1-based.

    The table is the first ``| Version | Date | Author | Change |`` table after
    the ``## Revision history`` heading; the new row goes after its last row.
    """
    lines = mask_ignored_lines(text)
    heading = next(
        (n for n, line in enumerate(lines, 1) if line.strip() == versioning.REVISION_HEADING), 0
    )
    tables = [t for t in find_tables(text, versioning.REVISION_HEADER) if t.start_line > heading]
    if not tables:
        return None
    table = tables[0]
    return table.start_line, (table.row_lines[-1] if table.rows else table.start_line + 1)


def _is_settled(control: versioning.Control, current: tuple[int, int], text: str) -> bool:
    """Return True for a document approved at ``X.0`` with no later revision row."""
    major, minor = current
    later = (
        parsed
        for parsed in map(versioning.parse_version, (r.version for r in versioning.revisions(text)))
        if parsed is not None and parsed > current
    )
    return control.status in _SETTLED and major >= 1 and minor == 0 and next(later, None) is None


def approve(
    path: str, text: str, gate_id: str, date: str, reviewer: str
) -> Approval | Skip | Problem:
    """Approve one document for a gate.

    Args:
        path: Project-relative path.
        text: The document.
        gate_id: The gate, named in the revision row.
        date: Approval date ``YYYY-MM-DD``.
        reviewer: Author of the revision row; empty for the Owner cell.

    Returns:
        The approval with the new text, a skip for a settled document, or the
        problem that blocks it (no control table, a malformed version, no
        revision-history section or table).
    """
    control = versioning.control(text)
    if control is None:
        return Problem(path, "no document control table")
    current = versioning.parse_version(control.version)
    if current is None:
        return Problem(path, f"Version '{control.version}' is not MAJOR.MINOR")
    lines = mask_ignored_lines(text)
    if all(line.strip() != versioning.REVISION_HEADING for line in lines):
        return Problem(path, f"no '{versioning.REVISION_HEADING}' section")
    where = _revision_table_line(text)
    if where is None:
        return Problem(path, "no revision-history table")
    if _is_settled(control, current, text):
        return Skip(path, f"already {control.status} at {control.version}")
    new_version = versioning.next_major(control.version)
    author = reviewer.strip() or control.owner
    raw = text.split("\n")
    control_line = find_tables(text, versioning.CONTROL_HEADER)[0].row_lines[0]
    ending = "\r" if raw[control_line - 1].endswith("\r") else ""
    row = (control.document, new_version, APPROVED, date, control.owner)
    raw[control_line - 1] = render_row(row) + ending
    revision = render_row((new_version, date, author, f"Approved for {gate_id}")) + ending
    raw.insert(where[1], revision)
    return Approval(path, control.version, new_version, control.status, "\n".join(raw))


def plan(
    lay: Layout,
    gate_id: str,
    docs: Mapping[str, str],
    state: Mapping[str, Any],
    date: str,
    reviewer: str,
) -> Plan:
    """Plan the approvals of a gate.

    Args:
        lay: The project's document layout.
        gate_id: ``G0`` to ``G5``.
        docs: Project-relative path to text of the documents that exist.
        state: Parsed ``state.json`` (``frozen`` and ``eco``): a frozen
            document needs an open ECO before its approval can change.
        date: Approval date.
        reviewer: Revision-row author; empty for each document's Owner.

    Returns:
        What to change, what to skip and what blocks the approval.
    """
    approved: list[Approval] = []
    skipped: list[Skip] = []
    problems: list[Problem] = []
    for path in scope(lay, gate_id):
        result = (
            approve(path, docs[path], gate_id, date, reviewer)
            if path in docs
            else Skip(path, "missing")
        )
        glob = guard.frozen_match(path, state.get("frozen", ()))
        if (
            isinstance(result, Approval)
            and glob
            and not guard.eco_cover(path, state.get("eco", ()))
        ):
            result = Problem(path, f"is frozen ({glob}); approving it needs an open ECO for it")
        if isinstance(result, Approval):
            approved.append(result)
        elif isinstance(result, Skip):
            skipped.append(result)
        else:
            problems.append(result)
    return Plan(gate_id, tuple(approved), tuple(skipped), tuple(problems))
