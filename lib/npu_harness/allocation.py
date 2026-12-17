"""The stage-2 allocation report: requirements down to blocks, KPIs and tests.

Phase 1 traces requirements upward (MR -> PR -> REQ -> SPEC, see
:mod:`npu_harness.trace`). Main stage 2 allocates them downward (Phase 2
contract §3 and §6 ``allocation_complete``):

* **S4 (G3):** every ``Must`` requirement in a hardware area (``PERF``,
  ``PWR``, ``AREA``, ``MEM``, ``NUM``, ``IF``, ``CLK``) is cited in the ``Req``
  cell of a Block, Memory, ISA, Numerics or KPI row. A KPI row allocates only
  the requirements of the area its metric measures (:func:`kpi_area`: a
  throughput KPI carries ``PERF`` requirements, a power KPI ``PWR`` ones), so a
  broad ``Req`` cell does not inflate the allocation. A ``Must`` requirement of
  another area that nothing cites is a warning.
* **S5 (G4, once ``verification-plan.md`` exists):** every ``Must``
  requirement verified by ``Test``, ``Simulation``, ``Demonstration`` or
  ``Inspection`` has a VP row, every ``Must`` requirement verified by
  ``Analysis`` has a VP row whose Method is ``analysis``, and every block has a
  VP row. A ``Must`` ``REQ-PERF-`` verified by ``Analysis`` or ``Simulation``
  is also proven at G3 by a KPI, Numerics or ISA row (``kpis_met``).
* Always: every ``REQ-`` cited in a stage-2 ``Req`` cell (the selection
  matrix included) exists in the SRS, and every ``BLK-`` cited in a stage-2
  table is defined in the Block table.

``npu-trace allocation --write`` renders the report as
``docs/architecture-and-plan/allocation.md``; the gate check requires that file
to equal the current rendering. Everything here is pure.

Main stage 3 extends the chain with ``VP -> TEST`` (Phase 3 contract §3):
:func:`verification` lists, for every VP row, the Test-table rows of
``verification-status.md`` that cite it and those of them that pass.
``npu-trace allocation`` prints it after the report once the verification
status exists; it is not part of ``allocation.md``, which G4 freezes and
G3 and G4 re-check in ``npu-gate ci``.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from npu_harness import ids
from npu_harness.layout import HEADERS, SELECTION_PREFIX, STAGE2_ROOT, Layout
from npu_harness.tables import (
    find_tables,
    find_tables_by_prefix,
    iter_tables,
    row_records,
)

#: Requirement areas whose ``Must`` rows must be allocated to hardware at G3.
HARDWARE_AREAS: tuple[str, ...] = ("PERF", "PWR", "AREA", "MEM", "NUM", "IF", "CLK")
#: Verification methods that any verification-plan row covers at G4 (all but ``Analysis``).
TESTABLE: tuple[str, ...] = ("Test", "Simulation", "Demonstration", "Inspection")
#: The SRS method whose ``Must`` rows need a VP row with the VP Method ``analysis``.
ANALYSIS = "Analysis"
#: Requirement areas a KPI can measure, by its metric (contract §5.6): throughput,
#: latency, utilisation, peak compute and MAC count (``PERF``); power, energy and
#: efficiency (``PWR``); area (``AREA``); on-chip memory (``MEM``); clock (``CLK``).
KPI_AREAS: tuple[str, ...] = ("PERF", "PWR", "AREA", "MEM", "CLK")
#: ``(area, unit pattern)`` tried in order on the lower-cased KPI unit; any other unit
#: (``tokens/s``, ``ms``, ``fraction``, ``TOPS``, ``MACs``, ``frames/s``) is ``PERF``.
_UNIT_AREAS: tuple[tuple[str, re.Pattern[str]], ...] = (
    # Power (W), energy (J), current (A), and efficiency per W or per J.
    ("PWR", re.compile(r"^[pnuµμmk]?[wja](?![a-z])|(?:/|\bper\s+)[pnuµμmk]?[wj](?![a-z])")),
    # Area: mm2, µm², um^2, cm2, or gate equivalents (GE, kGE, MGE).
    ("AREA", re.compile(r"^(?:[mµμu]m|cm)(?:2|²|\^2)(?![a-z0-9])|^[km]?ge(?![a-z])")),
    # Memory capacity: B, KB, KiB, MB, MiB, GB, bytes (a rate such as MB/s is not).
    ("MEM", re.compile(r"^(?:[kmgt]?i?b|bytes?)(?![a-z/])")),
    ("CLK", re.compile(r"^[kmg]?hz(?![a-z])")),
)
_DASH = "—"
#: ``(artifact key, table kind, column holding the BLK- ID)`` of the tables
#: that allocate a requirement to a block.
_ALLOCATING: tuple[tuple[str, str, str], ...] = (
    ("arch_spec", "block", "ID"),
    ("arch_spec", "memory", "Block"),
    ("isa", "isa", "Block"),
)


@dataclass(frozen=True)
class Allocation:
    """Where one requirement is allocated.

    Attributes:
        req: The ``REQ-`` ID.
        priority: ``Must``, ``Should`` or ``Could``.
        verification: The SRS verification method.
        blocks: ``BLK-`` IDs of Block, Memory and ISA rows that cite it.
        kpis: ``KPI-`` IDs that cite it.
        numerics: Numerics-table ops that cite it.
        vps: ``VP-`` IDs that cite it.
        analyses: Those of ``vps`` whose Method is ``analysis``.
    """

    req: str
    priority: str
    verification: str
    blocks: tuple[str, ...]
    kpis: tuple[str, ...]
    numerics: tuple[str, ...]
    vps: tuple[str, ...]
    analyses: tuple[str, ...] = ()

    @property
    def allocated(self) -> bool:
        """True when a block, KPI or numerics row carries the requirement."""
        return bool(self.blocks or self.kpis or self.numerics)

    @property
    def hardware(self) -> bool:
        """True for a requirement in a hardware area (:data:`HARDWARE_AREAS`)."""
        return self.req.split("-")[1] in HARDWARE_AREAS


@dataclass(frozen=True)
class Report:
    """The allocation report of a project.

    Attributes:
        rows: One allocation per SRS requirement, in SRS order.
        blocks: The ``BLK-`` IDs the Block table defines.
        planned: True once the verification plan exists (G4 rules apply).
        blocks_with_vp: Blocks that have at least one VP row.
        dangling: ``"<path> -> <ID>"`` for each cited ``REQ-`` or ``BLK-`` ID
            that is not defined.
    """

    rows: tuple[Allocation, ...]
    blocks: tuple[str, ...]
    planned: bool
    blocks_with_vp: tuple[str, ...]
    dangling: tuple[str, ...]

    @property
    def unallocated(self) -> tuple[str, ...]:
        """Return the ``Must`` hardware requirements that nothing carries."""
        return tuple(
            r.req for r in self.rows if r.priority == "Must" and r.hardware and not r.allocated
        )

    @property
    def unallocated_other(self) -> tuple[str, ...]:
        """Return the ``Must`` requirements of other areas that nothing carries (warnings)."""
        return tuple(
            r.req
            for r in self.rows
            if r.priority == "Must" and not r.hardware and not r.allocated and not r.vps
        )

    @property
    def unverified(self) -> tuple[str, ...]:
        """Return the testable ``Must`` requirements without a VP row (G4 only)."""
        if not self.planned:
            return ()
        return tuple(
            r.req
            for r in self.rows
            if r.priority == "Must" and r.verification in TESTABLE and not r.vps
        )

    @property
    def unanalysed(self) -> tuple[str, ...]:
        """Return the ``Must`` requirements verified by Analysis without an analysis VP row."""
        if not self.planned:
            return ()
        return tuple(
            r.req
            for r in self.rows
            if r.priority == "Must" and r.verification == ANALYSIS and not r.analyses
        )

    @property
    def blocks_without_vp(self) -> tuple[str, ...]:
        """Return the blocks without a VP row (G4 only)."""
        if not self.planned:
            return ()
        return tuple(b for b in self.blocks if b not in self.blocks_with_vp)

    @property
    def ok(self) -> bool:
        """True when nothing is unallocated, unverified, uncovered or dangling."""
        return not (
            self.unallocated
            or self.unverified
            or self.unanalysed
            or self.blocks_without_vp
            or self.dangling
        )


def _records(text: str, kind: str) -> tuple[Mapping[str, str], ...]:
    """Return the rows of every table of a kind as header-to-cell mappings."""
    return tuple(
        record for table in find_tables(text, HEADERS[kind]) for record in row_records(table)
    )


def _citing(rows: tuple[Mapping[str, str], ...], req: str, column: str) -> tuple[str, ...]:
    """Return the ``column`` values of the rows whose Req cell cites ``req``."""
    return tuple(
        dict.fromkeys(
            row[column] for row in rows if req in ids.find_ids(row.get("Req", ""), ("REQ",))
        )
    )


def kpi_area(unit: str) -> str:
    """Return the requirement area a KPI measures, from its Unit cell.

    The KPI table carries no metric column, so the unit stands for the metric
    (contract §5.6 default units, or the author's own such as ``frames/s``).

    Args:
        unit: The KPI's Unit cell, such as ``tokens/s``, ``W`` or ``mm2 die``.

    Returns:
        One of :data:`KPI_AREAS`: ``PWR`` for power, energy, current and
        per-watt or per-joule efficiency; ``AREA`` for area and gate counts;
        ``MEM`` for a memory capacity; ``CLK`` for a frequency; ``PERF`` for
        anything else (throughput, latency, utilisation, peak compute, MACs).
    """
    text = unit.strip().lower()
    return next((area for area, pattern in _UNIT_AREAS if pattern.search(text)), "PERF")


def kpi_allocates(row: Mapping[str, str], req: str) -> bool:
    """Tell whether a KPI row allocates a requirement.

    Args:
        row: A KPI-table row (its ``Req`` and ``Unit`` cells are read).
        req: A ``REQ-`` ID.

    Returns:
        True when the row's Req cell cites the requirement and the requirement's
        area (``REQ-<AREA>-NNN``) is the one the KPI's unit measures.
    """
    cited = req in ids.find_ids(row.get("Req", ""), ("REQ",))
    return cited and req.split("-")[1] == kpi_area(row.get("Unit", ""))


def _req_cells(text: str) -> tuple[str, ...]:
    """Return the Req cells of every machine table and selection matrix in a document."""
    cells = [
        row[table.header.index("Req")]
        for table in iter_tables(text)
        if table.header in HEADERS.values() and "Req" in table.header
        for row in table.rows
    ]
    for table in find_tables_by_prefix(text, SELECTION_PREFIX):
        cells.extend(row[2] for row in table.rows)
    return tuple(cells)


def _block_cells(text: str) -> tuple[str, ...]:
    """Return every cell of every table in a document (for BLK- citations)."""
    return tuple(cell for table in iter_tables(text) for row in table.rows for cell in row)


def _dangling(
    files: Mapping[str, str], lay: Layout, reqs: set[str], blocks: set[str]
) -> tuple[str, ...]:
    """List the REQ- and BLK- IDs that stage-2 documents cite but nothing defines."""
    found: list[str] = []
    stage2 = (p for p in lay.documents() if p.startswith(STAGE2_ROOT) and p in files)
    for path in stage2:
        text = files[path]
        cited_reqs = (ref for cell in _req_cells(text) for ref in ids.find_ids(cell, ("REQ",)))
        cited_blocks = (ref for cell in _block_cells(text) for ref in ids.find_ids(cell, ("BLK",)))
        missing = [r for r in dict.fromkeys(cited_reqs) if reqs and r not in reqs]
        missing += [b for b in dict.fromkeys(cited_blocks) if b not in blocks]
        found.extend(f"{path} -> {ref}" for ref in missing)
    return tuple(found)


def build(files: Mapping[str, str], lay: Layout) -> Report:
    """Build the allocation report from project documents.

    Args:
        files: Project-relative path to text (missing documents are absent).
        lay: The project's document layout.

    Returns:
        The report. Without an SRS it has no rows; without a Block table no
        blocks (and every cited ``BLK-`` is dangling).
    """

    def text(key: str) -> str:
        return files.get(lay.path(key), "")

    srs = _records(text("srs"), "srs")
    block_rows = _records(text("arch_spec"), "block")
    kpi_rows = _records(text("performance_model"), "kpi")
    numeric_rows = _records(text("numerics"), "numerics")
    vp_rows = _records(text("verification_plan"), "vp")
    analysis_rows = tuple(r for r in vp_rows if r["Method"].strip().lower() == "analysis")
    allocating = tuple((_records(text(key), kind), column) for key, kind, column in _ALLOCATING)
    rows = tuple(
        Allocation(
            row["ID"],
            row["Priority"],
            row["Verification"],
            tuple(
                dict.fromkeys(
                    block
                    for table_rows, column in allocating
                    for block in _citing(table_rows, row["ID"], column)
                    if ids.is_id("BLK", block)
                )
            ),
            tuple(dict.fromkeys(k["ID"] for k in kpi_rows if kpi_allocates(k, row["ID"]))),
            _citing(numeric_rows, row["ID"], "Op"),
            _citing(vp_rows, row["ID"], "ID"),
            _citing(analysis_rows, row["ID"], "ID"),
        )
        for row in srs
    )
    blocks = tuple(dict.fromkeys(row["ID"] for row in block_rows))
    with_vp = tuple(dict.fromkeys(row["Block"] for row in vp_rows))
    planned = lay.path("verification_plan") in files
    dangling = _dangling(files, lay, {row["ID"] for row in srs}, set(blocks))
    return Report(rows, blocks, planned, with_vp, dangling)


def _cell(items: tuple[str, ...]) -> str:
    """Join IDs for a table cell; an em dash when there are none."""
    return ", ".join(items) if items else _DASH


def _summary(report: Report) -> list[str]:
    """Render the summary bullet list."""

    def listed(items: tuple[str, ...]) -> str:
        return ", ".join(items) if items else "none"

    # The counts go in a table: `npu-trace evidence` lints prose lines, not tables.
    lines = [
        "| Requirements | Blocks | Verification plan |",
        "| --- | --- | --- |",
        f"| {len(report.rows)} | {len(report.blocks)} | "
        f"{'yes' if report.planned else 'not yet (S5)'} |",
        "",
        f"- Unallocated Must hardware requirements: {listed(report.unallocated)}.",
        f"- Must requirements of other areas not yet carried (warning): "
        f"{listed(report.unallocated_other)}.",
        f"- Dangling references: {listed(report.dangling)}.",
    ]
    if report.planned:
        lines += [
            f"- Testable Must requirements without a VP row: {listed(report.unverified)}.",
            "- Analysis Must requirements without an analysis VP row: "
            f"{listed(report.unanalysed)}.",
            f"- Blocks without a VP row: {listed(report.blocks_without_vp)}.",
        ]
    return lines


def render(report: Report) -> str:
    """Render ``allocation.md``.

    Args:
        report: The report.

    Returns:
        The Markdown text, ending with a newline.
    """
    header = (
        "| Requirement | Priority | Verification | Blocks | KPIs | Numerics | Verification plan |"
    )
    lines = [
        "# Requirement allocation",
        "",
        "Generated by `npu-trace allocation --write` from the SRS and the "
        "architecture-and-plan documents. Do not edit by hand; fix the source "
        "documents and regenerate.",
        "",
        header,
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| {r.req} | {r.priority} | {r.verification} | {_cell(r.blocks)} | {_cell(r.kpis)} | "
        f"{_cell(r.numerics)} | {_cell(r.vps)} |"
        for r in report.rows
    ]
    lines += ["", "## Summary", "", *_summary(report)]
    return "\n".join(lines) + "\n"


def is_current(existing: str, report: Report) -> bool:
    """Return True when a written ``allocation.md`` equals the current rendering.

    Args:
        existing: The file's text.
        report: The current report.

    Returns:
        Whether they match (line endings and trailing whitespace ignored).
    """

    def normal(text: str) -> list[str]:
        return [line.rstrip() for line in text.replace("\r\n", "\n").strip().split("\n")]

    return normal(existing) == normal(render(report))


def allocation_problems(report: Report) -> tuple[str, ...]:
    """Return the architecture-allocation failures (the G3 scope).

    Args:
        report: The report.

    Returns:
        Unallocated ``Must`` requirements and dangling references; the
        verification-plan coverage belongs to G4 (``verification_planned``).
    """
    found = []
    if report.unallocated:
        found.append(
            "Must requirements not carried by a block, KPI or numerics row: "
            + ", ".join(report.unallocated)
        )
    if report.dangling:
        found.append("dangling references: " + ", ".join(report.dangling))
    return tuple(found)


def problems(report: Report) -> tuple[str, ...]:
    """Return the report's failures as messages.

    Args:
        report: The report.

    Returns:
        One message per kind of failure; empty when :attr:`Report.ok`.
    """
    found = list(allocation_problems(report))
    if report.unverified:
        found.append("testable Must requirements without a VP row: " + ", ".join(report.unverified))
    if report.unanalysed:
        found.append(
            "Must requirements verified by Analysis without an analysis VP row: "
            + ", ".join(report.unanalysed)
        )
    if report.blocks_without_vp:
        found.append("blocks without a VP row: " + ", ".join(report.blocks_without_vp))
    return tuple(found)


def report_to_dict(report: Report) -> dict[str, Any]:
    """Convert a report to JSON-ready data.

    Args:
        report: The report.

    Returns:
        ``{"ok", "planned", "blocks", "rows": [...], "unallocated",
        "unallocated_other", "unverified", "unanalysed", "blocks_without_vp",
        "dangling"}``.
    """
    return {
        "ok": report.ok,
        "planned": report.planned,
        "blocks": list(report.blocks),
        "rows": [
            {
                "req": r.req,
                "priority": r.priority,
                "verification": r.verification,
                "blocks": list(r.blocks),
                "kpis": list(r.kpis),
                "numerics": list(r.numerics),
                "vps": list(r.vps),
                "analyses": list(r.analyses),
            }
            for r in report.rows
        ],
        "unallocated": list(report.unallocated),
        "unallocated_other": list(report.unallocated_other),
        "unverified": list(report.unverified),
        "unanalysed": list(report.unanalysed),
        "blocks_without_vp": list(report.blocks_without_vp),
        "dangling": list(report.dangling),
    }


# --------------------------------------------------------------------------
# Stage 3: VP -> TEST
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Verification:
    """The tests of one verification-plan row (Phase 3 contract §3).

    Attributes:
        vp: The ``VP-`` ID.
        block: Its ``BLK-`` ID.
        stage: Its Stage (``S6``, ``S7`` ...).
        tests: ``TEST-`` IDs whose VP cell cites it.
        passing: Those of ``tests`` whose Status is ``Pass``.
    """

    vp: str
    block: str
    stage: str
    tests: tuple[str, ...]
    passing: tuple[str, ...]


def verification(files: Mapping[str, str], lay: Layout) -> tuple[Verification, ...]:
    """Map each VP row to the tests that verify it.

    Args:
        files: Project-relative path to text.
        lay: The project's document layout.

    Returns:
        One entry per VP row, in plan order; empty until
        ``verification-status.md`` exists.
    """
    status = files.get(lay.path("verification_status"))
    if status is None:
        return ()
    tests = _records(status, "test")
    vps = _records(files.get(lay.path("verification_plan"), ""), "vp")

    def citing(vp: str, passing: bool) -> tuple[str, ...]:
        return tuple(
            row["ID"]
            for row in tests
            if vp in ids.find_ids(row["VP"], ("VP",)) and (not passing or row["Status"] == "Pass")
        )

    return tuple(
        Verification(
            vp["ID"], vp["Block"], vp["Stage"], citing(vp["ID"], False), citing(vp["ID"], True)
        )
        for vp in vps
    )


def render_verification(rows: tuple[Verification, ...]) -> str:
    """Render the VP -> TEST section ``npu-trace allocation`` prints.

    Args:
        rows: From :func:`verification`.

    Returns:
        A ``## Verification status (VP -> TEST)`` section with one table row
        per VP row, ending with a newline.
    """
    lines = [
        "## Verification status (VP -> TEST)",
        "",
        "| VP | Block | Stage | Tests | Passing |",
        "| --- | --- | --- | --- | --- |",
        *(
            f"| {r.vp} | {r.block} | {r.stage} | {_cell(r.tests)} | {_cell(r.passing)} |"
            for r in rows
        ),
    ]
    return "\n".join(lines) + "\n"


def verification_to_dicts(rows: tuple[Verification, ...]) -> list[dict[str, Any]]:
    """Convert the VP -> TEST rows to JSON-ready data.

    Args:
        rows: From :func:`verification`.

    Returns:
        ``[{"vp", "block", "stage", "tests", "passing"}]``.
    """
    return [
        {
            "vp": r.vp,
            "block": r.block,
            "stage": r.stage,
            "tests": list(r.tests),
            "passing": list(r.passing),
        }
        for r in rows
    ]
