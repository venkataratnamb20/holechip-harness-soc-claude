#!/usr/bin/env python3
r"""Check the PPA budget roll-up in ``docs/product-research/requirements/ppa-budget.md``.

The ``ppa-budget`` skill writes one or more Budget tables (contract section 4)::

    | Block | Metric | Budget | Unit | Margin | Parent | Req |

Each ``Metric`` value (for example ``Power (pilot)`` or ``Area (production)``)
is its own tree: the ``Parent`` column names another ``Block`` of the same
metric, and the single root has ``—`` as its parent. Budgets are additive caps
(power, area, latency, bandwidth share), so the rule at every parent is::

    sum(children budgets) <= parent budget - parent margin

``Margin`` is an absolute number in the row's unit or a percentage of the row's
own budget. Budget and Margin cells hold one plain number (plus ``%`` for a
margin) and evidence tags, nothing else, as G2's ``budget_valid`` requires. The
script also checks duplicate blocks, unknown parents, missing or extra roots,
unit mismatches, cycles, Req IDs (optionally against the SRS), placeholders,
evidence tags on numbers (``[S#]`` or ``[A#]``) and the metric name format
``<Quantity> (pilot|production)`` (the last two as warnings).

Usage::

    budget_rollup.py [PATH] [--project-dir DIR] [--srs SRS] [--json] [--strict]

Exit codes: 0 when there are no errors, 1 when there are errors, 2 on a usage
error (bad option, missing file). Only the Python standard library is used.

Example:
    >>> text = "\n".join([
    ...     "| Block | Metric | Budget | Unit | Margin | Parent | Req |",
    ...     "| --- | --- | --- | --- | --- | --- | --- |",
    ...     "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
    ...     "| MAC | Power (pilot) | 12 [A1] | mW | 0 | Tile | REQ-PWR-001 |",
    ... ])
    >>> [f.rule for f in analyse(text).findings]
    ['rollup']
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

# --------------------------------------------------------------- vocabulary

#: Exact Budget table header (contract section 4).
BUDGET_HEADER: tuple[str, ...] = ("Block", "Metric", "Budget", "Unit", "Margin", "Parent", "Req")

#: Exact SRS table header (contract section 4); only its ID column is read.
SRS_HEADER: tuple[str, ...] = (
    "ID",
    "Title",
    "Requirement",
    "Rationale",
    "Source",
    "Owner",
    "Priority",
    "Acceptance criterion",
    "Verification",
    "Status",
)

#: Parent cells that mark the root of a metric tree (same set as G2's budget_valid).
ROOT_MARKERS: frozenset[str] = frozenset({"", "—", "–", "-", "n/a", "N/A"})

#: Margin cells that mean "no margin".
NO_MARGIN: frozenset[str] = ROOT_MARKERS

DEFAULT_PATH = "docs/product-research/requirements/ppa-budget.md"

_AREAS = "PERF|PWR|AREA|MEM|NUM|IF|SW|SEC|PKG|REL|DBG|CLK|PROC|SAF"
_REQ_ID = re.compile(rf"^REQ-(?:{_AREAS})-\d{{3,}}$")
_TAG = re.compile(r"\[[SA]\d+\]")
# A whole cell, once its tags are removed: a plain number, optionally a percentage.
# Units or words in the cell are rejected, because G2's budget_valid rejects them too.
_NUMBER = re.compile(r"^\s*(?P<num>\d+(?:,\d{3})*(?:\.\d+)?|\.\d+)\s*(?P<pct>%)?\s*$")
#: Metric names: ``<Quantity> (pilot)`` or ``<Quantity> (production)`` (contract §4).
_METRIC = re.compile(r"^\S.* \((?:pilot|production)\)$")
_PLACEHOLDER_WORD = re.compile(r"\b(?:TBD|TBC|TODO|XXX)\b", re.IGNORECASE)
_ALIGN_CELL = re.compile(r"^:?-+:?$")
_FENCE = re.compile(r"^ {0,3}(?:`{3,}|~{3,})")

#: Relative tolerance for floating-point roll-up sums.
_REL_TOL = 1e-9

# ------------------------------------------------------------ data classes


@dataclass(frozen=True)
class RawRow:
    """One body row of a Budget table, before interpretation.

    Attributes:
        line: 1-based line number in the document.
        cells: Trimmed cells, padded or truncated to the header width.
        width: Number of cells the row really had.
    """

    line: int
    cells: tuple[str, ...]
    width: int


@dataclass(frozen=True)
class Quantity:
    """A number read from the start of a cell.

    Attributes:
        value: The number.
        percent: True when the number is followed by ``%``.
        tags: Evidence tags (``[S#]``, ``[A#]``) found anywhere in the cell.
    """

    value: float
    percent: bool
    tags: tuple[str, ...]


@dataclass(frozen=True)
class BudgetRow:
    """One interpreted Budget row.

    Attributes:
        line: 1-based line number in the document.
        block: Block name, unique within its metric.
        metric: Metric (tree) name, for example ``Power (pilot)``.
        budget: Budget value in ``unit``.
        unit: Unit text, identical for every row of a metric.
        margin: Absolute margin in ``unit`` (percentages already applied).
        parent: Parent block name, or None for the root.
        reqs: Valid ``REQ-`` IDs from the Req cell.
    """

    line: int
    block: str
    metric: str
    budget: float
    unit: str
    margin: float
    parent: str | None
    reqs: tuple[str, ...]


@dataclass(frozen=True)
class Finding:
    """A problem found in the budget.

    Attributes:
        severity: ``error`` or ``warning``.
        rule: Short rule ID, for example ``rollup`` or ``parent``.
        line: 1-based line number (0 when the whole file is concerned).
        metric: Metric of the row concerned, or empty.
        block: Block of the row concerned, or empty.
        message: Human-readable explanation.
    """

    severity: str
    rule: str
    line: int
    metric: str
    block: str
    message: str


@dataclass(frozen=True)
class Rollup:
    """The roll-up of one parent block over its direct children.

    Attributes:
        metric: Metric (tree) name.
        block: Parent block name.
        unit: Unit of the metric.
        line: Line of the parent row.
        budget: Parent budget.
        margin: Parent margin (absolute).
        allocated: Sum of the children's budgets.
        children: Child block names, in document order.
    """

    metric: str
    block: str
    unit: str
    line: int
    budget: float
    margin: float
    allocated: float
    children: tuple[str, ...]

    @property
    def available(self) -> float:
        """Budget the parent can hand to its children (budget minus margin)."""
        return self.budget - self.margin

    @property
    def headroom(self) -> float:
        """Unallocated budget left after the children (negative when over)."""
        return self.available - self.allocated

    @property
    def ok(self) -> bool:
        """True when the children fit, within a small floating-point tolerance."""
        return self.allocated <= self.available + _REL_TOL * max(1.0, abs(self.available))


@dataclass(frozen=True)
class Report:
    """Result of analysing one budget document.

    Attributes:
        rows: Rows that could be interpreted.
        rollups: One roll-up per parent block that has children.
        findings: Errors and warnings, sorted by line.
    """

    rows: tuple[BudgetRow, ...]
    rollups: tuple[Rollup, ...]
    findings: tuple[Finding, ...]

    @property
    def errors(self) -> tuple[Finding, ...]:
        """Findings with severity ``error``."""
        return tuple(f for f in self.findings if f.severity == "error")

    @property
    def warnings(self) -> tuple[Finding, ...]:
        """Findings with severity ``warning``."""
        return tuple(f for f in self.findings if f.severity == "warning")

    @property
    def ok(self) -> bool:
        """True when there are no errors."""
        return not self.errors


# ------------------------------------------------------------ table parsing


def split_row(line: str) -> tuple[str, ...]:
    r"""Split one Markdown pipe-table row into trimmed cells.

    Args:
        line: A table row, with or without outer pipes. ``\|`` is a literal pipe.

    Returns:
        The trimmed cells.
    """
    body = line.strip()
    cells: list[str] = []
    current: list[str] = []
    index = 0
    while index < len(body):
        char = body[index]
        if char == "\\" and body[index + 1 : index + 2] == "|":
            current.append("|")
            index += 2
            continue
        if char == "|":
            cells.append("".join(current))
            current = []
        else:
            current.append(char)
        index += 1
    cells.append("".join(current))
    # Outer pipes leave an empty first and last fragment; drop them.
    if body.startswith("|"):
        cells = cells[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        cells = cells[:-1]
    return tuple(cell.strip() for cell in cells)


def _visible_lines(text: str) -> Iterator[tuple[int, str]]:
    """Yield (line number, line) pairs outside fenced code and HTML comments.

    Hidden lines are yielded as empty strings so that tables end there.

    Args:
        text: The Markdown document.

    Yields:
        1-based line numbers with the line text, or ``""`` for hidden lines.
    """
    in_fence = False
    in_comment = False
    for number, line in enumerate(text.splitlines(), start=1):
        if in_comment:
            in_comment = "-->" not in line
            yield number, ""
        elif _FENCE.match(line):
            in_fence = not in_fence
            yield number, ""
        elif in_fence:
            yield number, ""
        elif line.lstrip().startswith("<!--"):
            in_comment = "-->" not in line
            yield number, ""
        else:
            yield number, line


def find_tables(text: str, header: tuple[str, ...]) -> tuple[RawRow, ...]:
    """Find every body row of every table whose header matches exactly.

    Args:
        text: The Markdown document.
        header: The exact header cells to match.

    Returns:
        Body rows of all matching tables, in document order.
    """
    lines = list(_visible_lines(text))
    rows: list[RawRow] = []
    index = 0
    while index < len(lines) - 1:
        _, line = lines[index]
        delimiter = split_row(lines[index + 1][1]) if "|" in lines[index + 1][1] else ()
        is_table = (
            "|" in line
            and split_row(line) == header
            and len(delimiter) == len(header)
            and all(_ALIGN_CELL.match(cell) for cell in delimiter)
        )
        if not is_table:
            index += 1
            continue
        index += 2
        while index < len(lines) and "|" in lines[index][1] and lines[index][1].strip():
            number, body = lines[index]
            cells = split_row(body)
            padded = (cells + ("",) * len(header))[: len(header)]
            rows.append(RawRow(number, padded, len(cells)))
            index += 1
    return tuple(rows)


def find_budget_rows(text: str) -> tuple[RawRow, ...]:
    """Find every Budget table body row in a document.

    Args:
        text: The Markdown document.

    Returns:
        Body rows of all Budget tables, concatenated in document order.
    """
    return find_tables(text, BUDGET_HEADER)


def read_req_ids(text: str) -> frozenset[str]:
    """Read the requirement IDs defined in an SRS document.

    Args:
        text: The SRS Markdown document.

    Returns:
        Every well-formed ``REQ-<AREA>-NNN`` in the ID column of SRS tables.
    """
    return frozenset(row.cells[0] for row in find_tables(text, SRS_HEADER) if _is_req(row.cells[0]))


# ----------------------------------------------------------- cell parsing


def parse_quantity(cell: str) -> Quantity | None:
    """Read a cell that holds one non-negative number, a ``%`` and evidence tags.

    Args:
        cell: Cell text such as ``12.5 [A3]`` or ``10% [S2]``.

    Returns:
        The quantity, or None when the cell holds anything else (a unit, a word,
        a negative or non-finite number), matching G2's ``budget_valid``.
    """
    match = _NUMBER.match(_TAG.sub("", cell))
    if match is None:
        return None
    value = float(match.group("num").replace(",", ""))
    return Quantity(value, match.group("pct") is not None, tuple(_TAG.findall(cell)))


def _is_req(text: str) -> bool:
    """Return True when the text is one well-formed ``REQ-<AREA>-NNN`` ID."""
    return _REQ_ID.match(text) is not None


def parse_reqs(cell: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Split a Req cell into valid and invalid IDs.

    Args:
        cell: Comma-separated requirement IDs, or ``—`` / empty.

    Returns:
        A pair ``(valid_ids, bad_parts)``.
    """
    parts = tuple(part.strip() for part in cell.split(",") if part.strip() not in ROOT_MARKERS)
    return tuple(p for p in parts if _is_req(p)), tuple(p for p in parts if not _is_req(p))


def is_placeholder(cell: str) -> bool:
    """Return True when a cell holds a placeholder the contract forbids.

    Args:
        cell: The cell text.

    Returns:
        True for ``TBD``, ``TBC``, ``TODO``, ``XXX`` (any case) or a lone ``?``.
    """
    return cell.strip() == "?" or _PLACEHOLDER_WORD.search(cell) is not None


# --------------------------------------------------------- row interpretation


def _finding(severity: str, rule: str, raw: RawRow, message: str) -> Finding:
    """Build a finding located at a raw row."""
    return Finding(severity, rule, raw.line, raw.cells[1], raw.cells[0], message)


def _cell_findings(raw: RawRow) -> tuple[Finding, ...]:
    """Check row width, placeholders and required text cells."""
    width = (
        (_finding("error", "width", raw, f"row has {raw.width} cells, expected 7"),)
        if raw.width != len(BUDGET_HEADER)
        else ()
    )
    placeholders = tuple(
        _finding("error", "placeholder", raw, f"{name} cell holds a placeholder: {cell!r}")
        for name, cell in zip(BUDGET_HEADER, raw.cells, strict=True)
        if is_placeholder(cell)
    )
    empty = tuple(
        _finding("error", "cell", raw, f"{name} cell is empty")
        for name, cell in zip(BUDGET_HEADER, raw.cells, strict=True)
        if name in ("Block", "Metric", "Unit") and not cell
    )
    return width + placeholders + empty


def _req_findings(raw: RawRow) -> tuple[Finding, ...]:
    """Check that the Req cell holds at least one valid ID and nothing else."""
    ids, bad = parse_reqs(raw.cells[6])
    missing = () if ids or bad else (_finding("error", "req", raw, "Req cell has no REQ- ID"),)
    malformed = tuple(
        _finding("error", "req", raw, f"Req {part!r} is not a REQ-<AREA>-NNN ID") for part in bad
    )
    return missing + malformed


def _tag_warning(raw: RawRow, name: str, quantity: Quantity) -> tuple[Finding, ...]:
    """Warn when a non-zero number carries no evidence tag."""
    if quantity.value == 0 or quantity.tags:
        return ()
    return (
        _finding(
            "warning",
            "tag",
            raw,
            f"{name} {raw.cells[BUDGET_HEADER.index(name)]!r} has no [S#] or [A#] evidence tag",
        ),
    )


def _margin(raw: RawRow, budget: float) -> tuple[float, tuple[Finding, ...]]:
    """Interpret the Margin cell as an absolute value in the row's unit.

    Args:
        raw: The raw row.
        budget: The row's budget, used for percentages and the upper bound.

    Returns:
        The absolute margin (0 when unusable) and any findings.
    """
    cell = raw.cells[4]
    if cell in NO_MARGIN:
        return 0.0, ()
    quantity = parse_quantity(cell)
    if quantity is None:
        return 0.0, (_finding("error", "margin", raw, f"Margin {cell!r} is not a number or %"),)
    if quantity.percent and quantity.value > 100:
        return 0.0, (_finding("error", "margin", raw, f"Margin {cell!r} is over 100%"),)
    margin = budget * quantity.value / 100 if quantity.percent else quantity.value
    if margin > budget:
        message = f"Margin {fmt(margin)} exceeds the budget {fmt(budget)}"
        return 0.0, (_finding("error", "margin", raw, message),)
    return margin, _tag_warning(raw, "Margin", quantity)


def parse_row(raw: RawRow) -> tuple[BudgetRow | None, tuple[Finding, ...]]:
    """Interpret one raw Budget row.

    Args:
        raw: The raw row.

    Returns:
        The interpreted row (None when it cannot join a tree) and its findings.
    """
    findings = _cell_findings(raw) + _req_findings(raw)
    block, metric, budget_cell, unit, _, parent, req_cell = raw.cells
    quantity = parse_quantity(budget_cell)
    if quantity is None or quantity.percent:
        message = f"Budget {budget_cell!r} is not a non-negative number"
        return None, findings + (_finding("error", "number", raw, message),)
    if any(f.rule in ("cell", "width") for f in findings):
        return None, findings
    margin, margin_findings = _margin(raw, quantity.value)
    row = BudgetRow(
        line=raw.line,
        block=block,
        metric=metric,
        budget=quantity.value,
        unit=unit,
        margin=margin,
        parent=None if parent in ROOT_MARKERS else parent,
        reqs=parse_reqs(req_cell)[0],
    )
    return row, findings + _tag_warning(raw, "Budget", quantity) + margin_findings


# ------------------------------------------------------------- tree checks


def _row_finding(severity: str, rule: str, row: BudgetRow, message: str) -> Finding:
    """Build a finding located at an interpreted row."""
    return Finding(severity, rule, row.line, row.metric, row.block, message)


def _by_metric(rows: Iterable[BudgetRow]) -> dict[str, tuple[BudgetRow, ...]]:
    """Group rows by metric, keeping document order inside each group."""
    groups: dict[str, list[BudgetRow]] = {}
    for row in rows:
        groups.setdefault(row.metric, []).append(row)
    return {metric: tuple(group) for metric, group in groups.items()}


def _first_by_block(rows: Sequence[BudgetRow]) -> dict[str, BudgetRow]:
    """Map block name to its first row (later duplicates are reported separately)."""
    first: dict[str, BudgetRow] = {}
    for row in rows:
        first.setdefault(row.block, row)
    return first


def _metric_findings(metric: str, rows: Sequence[BudgetRow]) -> tuple[Finding, ...]:
    """Run the structural checks for one metric tree.

    Args:
        metric: The metric name.
        rows: The metric's rows in document order.

    Returns:
        Duplicate, parent, root, unit and cycle findings.
    """
    blocks = _first_by_block(rows)
    duplicates = tuple(
        _row_finding("error", "duplicate", row, f"block {row.block!r} appears twice in {metric!r}")
        for row in rows
        if blocks[row.block] is not row
    )
    unique = tuple(blocks.values())
    unknown = tuple(
        _row_finding("error", "parent", row, f"parent {row.parent!r} is not a block of {metric!r}")
        for row in unique
        if row.parent is not None and row.parent not in blocks
    )
    roots = tuple(row for row in unique if row.parent is None)
    root_findings: tuple[Finding, ...] = (
        (_row_finding("error", "root", unique[0], f"{metric!r} has no root (Parent —)"),)
        if not roots
        else tuple(
            _row_finding("error", "root", row, f"{metric!r} has a second root {row.block!r}")
            for row in roots[1:]
        )
    )
    reference_unit = (roots or unique)[0].unit
    units = tuple(
        _row_finding("error", "unit", row, f"unit {row.unit!r} differs from {reference_unit!r}")
        for row in unique
        if row.unit != reference_unit
    )
    cycles = tuple(
        _row_finding("error", "cycle", row, f"block {row.block!r} is its own ancestor")
        for row in unique
        if _on_cycle(row.block, blocks)
    )
    metric_format = (
        ()
        if _METRIC.match(metric)
        else (
            _row_finding(
                "warning",
                "metric",
                unique[0],
                f"metric {metric!r} should read '<Quantity> (pilot)' or '<Quantity> (production)'",
            ),
        )
    )
    return duplicates + unknown + root_findings + units + cycles + metric_format


def _on_cycle(block: str, blocks: dict[str, BudgetRow]) -> bool:
    """Return True when following parents from ``block`` comes back to it.

    Args:
        block: The starting block.
        blocks: Block name to row, for one metric.

    Returns:
        True if ``block`` lies on a parent cycle.
    """
    seen: set[str] = set()
    current = blocks[block].parent
    while current is not None and current in blocks and current not in seen:
        if current == block:
            return True
        seen.add(current)
        current = blocks[current].parent
    return False


def compute_rollups(rows: Sequence[BudgetRow]) -> tuple[Rollup, ...]:
    """Sum the direct children of every parent block, per metric.

    Args:
        rows: Interpreted rows (duplicates beyond the first are ignored).

    Returns:
        One roll-up per block that has at least one child, in document order.
    """
    rollups: list[Rollup] = []
    for metric, group in _by_metric(rows).items():
        blocks = _first_by_block(group)
        for parent in blocks.values():
            children = tuple(row for row in blocks.values() if row.parent == parent.block)
            if children:
                rollups.append(
                    Rollup(
                        metric=metric,
                        block=parent.block,
                        unit=parent.unit,
                        line=parent.line,
                        budget=parent.budget,
                        margin=parent.margin,
                        allocated=sum(child.budget for child in children),
                        children=tuple(child.block for child in children),
                    )
                )
    return tuple(rollups)


def _rollup_findings(rollups: Iterable[Rollup]) -> tuple[Finding, ...]:
    """Turn over-allocated roll-ups into errors."""
    return tuple(
        Finding(
            "error",
            "rollup",
            r.line,
            r.metric,
            r.block,
            f"children sum {fmt(r.allocated)} {r.unit} exceeds budget {fmt(r.budget)} "
            f"minus margin {fmt(r.margin)} = {fmt(r.available)} {r.unit}",
        )
        for r in rollups
        if not r.ok
    )


def _known_req_findings(
    rows: Iterable[BudgetRow], known: frozenset[str] | None
) -> tuple[Finding, ...]:
    """Report Req IDs that the SRS does not define (only when ``known`` is given)."""
    if known is None:
        return ()
    return tuple(
        _row_finding("error", "req", row, f"{req} is not defined in the SRS")
        for row in rows
        for req in row.reqs
        if req not in known
    )


# ----------------------------------------------------------------- analysis


def analyse(text: str, known_reqs: frozenset[str] | None = None, strict: bool = False) -> Report:
    """Analyse a budget document.

    Args:
        text: The Markdown document holding Budget tables.
        known_reqs: SRS requirement IDs; when given, unknown Req IDs are errors.
        strict: Promote warnings (untagged numbers) to errors.

    Returns:
        The report with interpreted rows, roll-ups and sorted findings.
    """
    raws = find_budget_rows(text)
    if not raws:
        missing = Finding("error", "table", 0, "", "", "no Budget table found")
        return Report((), (), (missing,))
    parsed = tuple(parse_row(raw) for raw in raws)
    rows = tuple(row for row, _ in parsed if row is not None)
    row_findings = tuple(f for _, findings in parsed for f in findings)
    tree_findings = tuple(
        f for metric, group in _by_metric(rows).items() for f in _metric_findings(metric, group)
    )
    rollups = compute_rollups(rows)
    findings = (
        row_findings
        + tree_findings
        + _rollup_findings(rollups)
        + _known_req_findings(rows, known_reqs)
    )
    if strict:
        findings = tuple(replace(f, severity="error") for f in findings)
    ordered = tuple(sorted(findings, key=lambda f: (f.line, f.rule, f.block)))
    return Report(rows, rollups, ordered)


# ---------------------------------------------------------------- rendering


#: Decimal places kept when printing; float noise below this is dropped.
_PLACES = 9


def tidy(value: float) -> float:
    """Round away floating-point noise (``0.1 + 0.2 - 0.3`` becomes ``0.0``).

    Args:
        value: A computed budget quantity.

    Returns:
        The value rounded to ``_PLACES`` decimals, with negative zero made positive.
    """
    return round(value, _PLACES) + 0.0


def fmt(value: float) -> str:
    """Format a number as a plain decimal, without exponents or float noise.

    Args:
        value: The number to print.

    Returns:
        Fixed-point text with trailing zeros removed (``10.0`` becomes ``10``,
        ``1e-7`` becomes ``0.0000001``, ``1.4e-17`` becomes ``0``).
    """
    # "0.000000000" strips to "0", never to "" or "-0": tidy() already removed -0.0.
    return f"{tidy(value):.{_PLACES}f}".rstrip("0").rstrip(".")


def _plural(count: int, word: str) -> str:
    """Return ``"1 error"`` or ``"2 errors"``."""
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def render_text(report: Report, path: str) -> str:
    """Render a report for people.

    Args:
        report: The analysis report.
        path: The file name to show.

    Returns:
        A multi-line summary: one block per metric, then findings and a verdict.
    """
    lines = [f"PPA budget roll-up: {path}"]
    for metric, rollups in _group_rollups(report.rollups).items():
        lines.append(f"{metric} [{rollups[0].unit}]")
        lines.extend(
            f"  {'✓' if r.ok else '✗'} {r.block}: allocated {fmt(r.allocated)} of "
            f"{fmt(r.available)} available (budget {fmt(r.budget)}, margin {fmt(r.margin)}), "
            f"headroom {fmt(r.headroom)}"
            for r in rollups
        )
    if report.findings:
        lines.append("Findings:")
        lines.extend(
            f"  line {f.line}: {f.severity}: [{f.rule}] "
            f"{' / '.join(part for part in (f.metric, f.block) if part)}: {f.message}"
            for f in report.findings
        )
    verdict = "PASS" if report.ok else "FAIL"
    counts = f"{_plural(len(report.errors), 'error')}, {_plural(len(report.warnings), 'warning')}"
    lines.append(f"Result: {verdict} ({counts})")
    return "\n".join(lines)


def _group_rollups(rollups: Iterable[Rollup]) -> dict[str, tuple[Rollup, ...]]:
    """Group roll-ups by metric, keeping order."""
    groups: dict[str, list[Rollup]] = {}
    for rollup in rollups:
        groups.setdefault(rollup.metric, []).append(rollup)
    return {metric: tuple(group) for metric, group in groups.items()}


def report_to_dict(report: Report, path: str) -> dict[str, object]:
    """Convert a report to JSON-ready data.

    Args:
        report: The analysis report.
        path: The file name to record.

    Returns:
        A dict with ``file``, ``ok``, ``errors``, ``warnings``, ``findings`` and ``rollups``.
    """
    return {
        "file": path,
        "ok": report.ok,
        "errors": len(report.errors),
        "warnings": len(report.warnings),
        "findings": [
            {
                "severity": f.severity,
                "rule": f.rule,
                "line": f.line,
                "metric": f.metric,
                "block": f.block,
                "message": f.message,
            }
            for f in report.findings
        ],
        "rollups": [
            {
                "metric": r.metric,
                "block": r.block,
                "unit": r.unit,
                "budget": tidy(r.budget),
                "margin": tidy(r.margin),
                "available": tidy(r.available),
                "allocated": tidy(r.allocated),
                "headroom": tidy(r.headroom),
                "children": list(r.children),
                "ok": r.ok,
            }
            for r in report.rollups
        ],
    }


# ---------------------------------------------------------------------- CLI


def _parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(
        prog="budget_rollup.py",
        description="Check PPA budget roll-ups, margins and Req links in a Budget table.",
    )
    parser.add_argument("path", nargs="?", default=DEFAULT_PATH, help="budget file")
    parser.add_argument(
        "--project-dir",
        default=os.environ.get("CLAUDE_PROJECT_DIR") or ".",
        help="project root for relative paths (default: $CLAUDE_PROJECT_DIR or .)",
    )
    parser.add_argument("--srs", help="SRS file; Req IDs it does not define become errors")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    return parser


def _resolve(project_dir: str, path: str) -> Path:
    """Resolve a path against the project directory unless it is absolute."""
    candidate = Path(path)
    return candidate if candidate.is_absolute() else Path(project_dir) / candidate


def main(argv: Sequence[str] | None = None) -> int:
    """Run the roll-up check from the command line.

    Args:
        argv: Arguments without the program name; defaults to ``sys.argv[1:]``.

    Returns:
        0 when there are no errors, 1 when there are errors, 2 on a usage error.
    """
    args = _parser().parse_args(argv)
    budget_path = _resolve(args.project_dir, args.path)
    if not budget_path.is_file():
        print(f"budget_rollup: {budget_path} not found", file=sys.stderr)
        return 2
    known: frozenset[str] | None = None
    if args.srs:
        srs_path = _resolve(args.project_dir, args.srs)
        if not srs_path.is_file():
            print(f"budget_rollup: SRS {srs_path} not found", file=sys.stderr)
            return 2
        known = read_req_ids(srs_path.read_text(encoding="utf-8"))
    report = analyse(budget_path.read_text(encoding="utf-8"), known_reqs=known, strict=args.strict)
    shown = args.path if not Path(args.path).is_absolute() else str(budget_path)
    if args.json:
        print(json.dumps(report_to_dict(report, shown), indent=2))
    else:
        print(render_text(report, shown))
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
