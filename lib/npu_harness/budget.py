"""PPA budget tree rules for ``docs/requirements/ppa-budget.md`` (G2 ``budget_valid``).

The Budget table (``| Block | Metric | Budget | Unit | Margin | Parent | Req |``)
is a forest: each row budgets one additive metric (for example
``Power (production)``) for one block, and ``Parent`` names the block whose
budget it is carved from (``—`` for a root). Rules:

* ``Budget`` is a finite number >= 0; ``Margin`` is absolute (same unit), a
  percentage of the row's own budget such as ``10%``, or empty (``—``), and
  lies between 0 and 100% of the budget; evidence tags such as ``20 [A4]`` or
  ``10% [A2]`` are ignored when reading the numbers;
* every non-root ``Parent`` names an existing block with the same metric and
  the same unit; a block appears once per metric; the parent links have no
  cycles;
* for each parent, the children's budgets sum to at most the parent's budget
  minus the parent's margin.
"""

from __future__ import annotations

import math
import re
from collections import defaultdict
from dataclasses import dataclass

from npu_harness.layout import HEADERS
from npu_harness.tables import find_tables

_ROOT_MARKERS = frozenset({"", "—", "–", "-", "n/a", "N/A"})
_TOLERANCE = 1e-9
_TAG = re.compile(r"\[[SA]\d+\]")


@dataclass(frozen=True)
class BudgetRow:
    """One row of the Budget table.

    Attributes:
        block: Block name.
        metric: Budgeted metric, for example ``Power (production)``.
        budget: Budget value text.
        unit: Unit text.
        margin: Margin text (absolute, percentage or empty).
        parent: Parent block name, or ``—`` for a root.
        req: Requirement IDs.
        line: 1-based line number in the document.
    """

    block: str
    metric: str
    budget: str
    unit: str
    margin: str
    parent: str
    req: str
    line: int = 0


def _strip_tags(text: str) -> str:
    """Remove ``[S#]``/``[A#]`` evidence tags and surrounding whitespace."""
    return _TAG.sub("", text).strip()


def _number(text: str) -> float | None:
    """Parse a finite decimal number, ignoring evidence tags and thousands separators."""
    try:
        value = float(_strip_tags(text).replace(",", ""))
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def parse_margin(text: str, budget: float) -> float | None:
    """Convert a margin cell to an absolute amount.

    Args:
        text: Margin cell, for example ``10%``, ``0.25`` or ``—``.
        budget: The row's own budget (the base of a percentage).

    Returns:
        The margin in the row's unit, 0 for an empty margin, or None when the
        text is neither a number nor a percentage.
    """
    clean = _strip_tags(text)
    if clean in _ROOT_MARKERS:
        return 0.0
    if clean.endswith("%"):
        percent = _number(clean[:-1])
        return None if percent is None else budget * percent / 100
    return _number(clean)


def rows_from_text(text: str) -> tuple[BudgetRow, ...]:
    """Read every Budget-table row from a document.

    Args:
        text: ``ppa-budget.md`` text.

    Returns:
        The rows in document order.
    """
    return tuple(
        BudgetRow(*row, line=line)
        for table in find_tables(text, HEADERS["budget"])
        for row, line in zip(table.rows, table.row_lines, strict=True)
    )


def _is_root(row: BudgetRow) -> bool:
    """Return True for a row without a parent."""
    return row.parent.strip() in _ROOT_MARKERS


def _label(row: BudgetRow) -> str:
    """Describe a row for a violation message."""
    return f"row {row.line} '{row.block}' ({row.metric})"


def _row_violations(rows: tuple[BudgetRow, ...]) -> list[str]:
    """Check numbers, duplicates, parents and units row by row."""
    found: list[str] = []
    nodes: dict[tuple[str, str], BudgetRow] = {}
    for row in rows:
        key = (row.block, row.metric)
        if key in nodes:
            found.append(f"row {row.line}: duplicate block '{row.block}' for metric '{row.metric}'")
            continue
        nodes[key] = row
    for row in rows:
        value = _number(row.budget)
        margin = parse_margin(row.margin, value) if value is not None else None
        if value is None:
            found.append(f"{_label(row)}: Budget '{row.budget}' is not a number")
        elif value < 0:
            found.append(f"{_label(row)}: Budget '{row.budget}' must be a finite number >= 0")
        elif margin is None:
            found.append(f"{_label(row)}: Margin '{row.margin}' is not a number or a percentage")
        # A 100% margin computed as percent / 100 * value can round a hair above value,
        # so the upper bound allows a relative tolerance.
        elif not 0 <= margin <= value * (1 + _TOLERANCE) + _TOLERANCE:
            message = f"Margin '{row.margin}' must be between 0 and 100% of the budget"
            found.append(f"{_label(row)}: {message}")
        if _is_root(row):
            continue
        parent = nodes.get((row.parent, row.metric))
        if parent is None:
            found.append(f"{_label(row)}: parent '{row.parent}' has no row with that metric")
        elif parent.unit != row.unit:
            found.append(
                f"{_label(row)}: unit '{row.unit}' differs from parent '{parent.block}' "
                f"unit '{parent.unit}'"
            )
    return found


def _cycles(rows: tuple[BudgetRow, ...]) -> list[str]:
    """Report each parent-link cycle once, per metric."""
    links = {(r.block, r.metric): (r.parent, r.metric) for r in rows if not _is_root(r)}
    reported: set[frozenset[tuple[str, str]]] = set()
    found: list[str] = []
    for start in links:
        path = [start]
        node = links[start]
        while node in links and node not in path:
            path.append(node)
            node = links[node]
        if node in path:
            cycle = path[path.index(node) :]
            if frozenset(cycle) not in reported:
                reported.add(frozenset(cycle))
                names = " -> ".join(block for block, _ in (*cycle, node))
                found.append(f"cycle in {node[1]}: {names}")
    return found


def _sum_violations(rows: tuple[BudgetRow, ...]) -> list[str]:
    """Check that each parent's children fit under its budget minus margin."""
    children: dict[tuple[str, str], list[float]] = defaultdict(list)
    for row in rows:
        value = _number(row.budget)
        if not _is_root(row) and value is not None and value >= 0:
            children[(row.parent, row.metric)].append(value)
    found: list[str] = []
    for row in rows:
        kids = children.get((row.block, row.metric))
        value = _number(row.budget)
        if not kids or value is None:
            continue
        margin = parse_margin(row.margin, value) or 0.0
        total = sum(kids)
        if total > value - margin + _TOLERANCE:
            found.append(
                f"children of '{row.block}' ({row.metric}) sum to {total:g} {row.unit} > "
                f"{value:g} - {margin:g} = {value - margin:g} {row.unit}"
            )
    return found


def violations(rows: tuple[BudgetRow, ...]) -> tuple[str, ...]:
    """Check a budget forest.

    Args:
        rows: Budget-table rows.

    Returns:
        One message per violation; empty when the budget is consistent.
    """
    return tuple(_row_violations(rows) + _cycles(rows) + _sum_violations(rows))
