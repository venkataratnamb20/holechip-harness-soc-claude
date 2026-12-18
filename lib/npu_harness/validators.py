"""Validation rules for the Phase 1 to Phase 3 machine tables (contracts, section 4).

Rules are data: each table kind has a :class:`TableRules` value listing its
required columns, per-column checks and whole-table checks. The validators are
pure functions from ``(path, text)`` to a tuple of :class:`Issue` values, so the
CLIs, gate checks and hooks all share one implementation.

Rule names used in :attr:`Issue.rule`:

* ``missing-table``, ``empty-table``, ``row-width``, ``required``,
  ``placeholder``, ``example-row`` (a template sample row left in),
  ``duplicate-id``, ``bad-id``, ``enum``, ``int-range``, ``number``,
  ``refs``, ``evidence``, ``source``, ``basis``, ``shall``, ``measurable``,
  ``owner``, ``no-value``, ``no-pursue``;
* scorecard: ``scorecard-column``, ``missing-ours``, ``score-range``,
  ``weights-sum``, ``weighted-totals``;
* document level: ``differentiators``, ``spec-header``, ``spec-status``,
  ``budget`` (PPA budget tree, see :mod:`npu_harness.budget`);
* Phase 2 cells: ``year``, ``positive``, ``positive-or-na``, ``nonnegative``,
  ``int-min``, ``hex``, ``mnemonic``, ``golden``, ``target``;
* Phase 2 cells (S5): ``date`` (a Sign-off date);
* Phase 2 rows: ``intensity``, ``roofline``, ``margin``, ``verdict``,
  ``alignment``, ``reset-width``, ``fields``, ``reset-clock``, ``cdc``,
  ``switchable``, ``states`` (a Partition function on a block names its power
  states), ``peer`` (a Port counterpart);
* Phase 2 tables: ``duplicate-row``, ``duplicate-opcode``,
  ``duplicate-mnemonic``, ``design-points``, ``selected``, ``dataflows``,
  ``overlap``;
* selection matrix: ``selection-column``, ``score-range``, ``weights-sum``,
  and at document level ``weighted-totals``, ``selection-columns`` and
  ``selection-total``;
* Phase 3 cells and rows: ``verilog-name``, ``path`` (an RTL file),
  ``license`` (SPDX), ``pin-direction``, ``instance``, ``location`` (a
  waiver's path or glob), ``expiry``, ``approver`` (not the owner), ``note``
  (a Deferred or Not applicable row's reason), ``implementation`` (an
  Implemented DFT row names its RTL) and ``test-ref``.
"""

from __future__ import annotations

import datetime
import math
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from npu_harness import budget, ids, layout, perfinputs, versioning
from npu_harness.tables import (
    Table,
    find_tables,
    find_tables_by_prefix,
    iter_tables,
    mask_ignored_lines,
)

_PLACEHOLDER = re.compile(
    r"(?<![\w])(?:TBD|TBC|TODO|XXX)(?![\w])|<placeholder>|\(placeholder\)|\{\{", re.IGNORECASE
)
# Template sample marker: the upper-case token EXAMPLE ("EXAMPLE:", "(EXAMPLE)",
# "(pilot, EXAMPLE)"). Lower-case "(example)" is prose, such as an author cell
# "product owner (example)".
_EXAMPLE = re.compile(r"(?<![\w])EXAMPLE(?![\w])")
# Quoted text (vendor wording such as a datasheet's "TBD") is not our placeholder.
# A straight quote opens only after a non-word character, so the inch marks in
# '5" screen ... 7"' do not hide what lies between them.
_QUOTED = re.compile(r"(?<![\w\"])\"(?=\S)[^\"\n]*?(?<=\S)\"(?!\w)|\u201c[^\u201d\n]*\u201d")
_DROPPED = re.compile(r"^[*_\s]*dropped(?![a-z])", re.IGNORECASE)
_TOP_BULLET = re.compile(r"^ ?(?:[-*+]|\d+[.)])\s+(\S.*)$")
_TITLE_SCOPE = re.compile(r"^\[(?:Pilot|Prod|Both)\]\s*\S")
_METRIC_SCOPE = re.compile(r"^\S.*\s\((?:pilot|production)\)$")
_BENCHMARK_ID = re.compile(r"^BM-\d{2,}$")
_MEASURABLE = re.compile(r"\d|>=|<=|[<>=±≥≤]|\bpass\b", re.IGNORECASE)
_SHALL = re.compile(r"\bshall\b", re.IGNORECASE)
_URL = re.compile(r"https?://\S+")
_INT = re.compile(r"^\d+$")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_YEAR = re.compile(r"^\d{4}$")
_HEX = re.compile(r"^0x[0-9A-Fa-f]+$")
_MNEMONIC = re.compile(r"^[A-Z][A-Z0-9_.]*$")
_DOTTED = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+$")
_TARGET = re.compile(r"^(>=|<=|==|=|\u2265|\u2264)\s*(\S+)$")
_COMPARATORS = MappingProxyType(
    {">=": ">=", "\u2265": ">=", "<=": "<=", "\u2264": "<=", "==": "=", "=": "="}
)
_FIELD = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\[(\d+)(?::(\d+))?\]$")
_DEFERRED = re.compile(r"^\s*(?:deferred|not in pilot)(?![a-z])", re.IGNORECASE)
#: One Port counterpart: ``BLK-<block>.<port>``.
_PEER = re.compile(r"^(BLK-[a-z0-9]+(?:-[a-z0-9]+)*)\.(\S+)$")
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
#: Relative tolerance of Phase 2 arithmetic (contract §4.1).
TOLERANCE = 0.01
#: Absolute tolerance, in percentage points, of a KPI margin.
MARGIN_TOLERANCE = 0.5
#: Relative tolerance of a KPI margin (``npu-perf`` prints four significant digits).
MARGIN_RELATIVE_TOLERANCE = 0.001
#: Absolute tolerance of a candidate's score against the selection matrix.
SCORE_TOLERANCE = 0.05
_EMPTY_VALUES = frozenset({"", "—", "–", "-", "n/a", "N/A"})
_WEIGHT_TOLERANCE = 0.01
_SPEC_HEADER_KEYS = ("Product", "Revision", "Date", "Status")

#: A cell check returns an error message, or None when the cell is fine.
CellCheck = Callable[[str], str | None]


@dataclass(frozen=True)
class Issue:
    """One validation finding.

    Attributes:
        path: Project-relative path of the document.
        line: 1-based line number (0 when the issue concerns the whole file).
        rule: Short rule name, for example ``"enum"``.
        message: Human-readable explanation with the fix.
        severity: ``"error"`` or ``"warning"``.
    """

    path: str
    line: int
    rule: str
    message: str
    severity: str = "error"

    def render(self) -> str:
        """Return the issue as ``path:line: severity: [rule] message``."""
        return f"{self.path}:{self.line}: {self.severity}: [{self.rule}] {self.message}"


@dataclass(frozen=True)
class ColumnRule:
    """A check applied to every non-blank cell of one column.

    Attributes:
        column: Header text of the column.
        rule: Rule name reported on failure.
        check: Function returning an error message or None.
        severity: ``"error"`` (fails gates) or ``"warning"`` (reported only).
    """

    column: str
    rule: str
    check: CellCheck
    severity: str = "error"


#: A row-aware cell check: ``(cell, {column: cell})`` to an error message or None.
RowCheck = Callable[[str, Mapping[str, str]], str | None]


@dataclass(frozen=True)
class RowRule:
    """A check of one column's non-blank cells that also sees the rest of the row.

    Attributes:
        column: Header text of the column.
        rule: Rule name reported on failure.
        check: Function of the cell and the whole row (by header).
        severity: ``"error"`` or ``"warning"``.
    """

    column: str
    rule: str
    check: RowCheck
    severity: str = "error"


TableCheck = Callable[[str, tuple[Table, ...]], tuple[Issue, ...]]


@dataclass(frozen=True)
class TableRules:
    """All rules for one machine-table kind.

    Attributes:
        kind: Table kind, a key of :data:`npu_harness.layout.HEADERS`.
        required: Columns whose cells must not be blank.
        columns: Per-cell checks.
        table_checks: Checks over all rows of all tables of this kind.
        blank_hint: Advice appended to ``required`` messages.
        row_rules: Per-cell checks that depend on other cells of the row.
    """

    kind: str
    required: tuple[str, ...]
    columns: tuple[ColumnRule, ...] = ()
    table_checks: tuple[TableCheck, ...] = ()
    blank_hint: str = ""
    row_rules: tuple[RowRule, ...] = ()


# --------------------------------------------------------------------------
# Cell predicates
# --------------------------------------------------------------------------


def unquoted(text: str) -> str:
    """Blank out quoted text: ``"..."`` and curly double quotes.

    Args:
        text: Cell or line text.

    Returns:
        The text with each quoted span replaced by a space.
    """
    return _QUOTED.sub(" ", text)


def is_placeholder(cell: str) -> bool:
    """Return True for placeholder text.

    Placeholders are the words ``TBD``, ``TBC``, ``TODO`` and ``XXX`` (any case),
    ``<placeholder>``, ``(placeholder)``, a ``{{`` template marker, or a lone
    ``?``. Text inside double quotes is quoted vendor wording (a datasheet that
    says "TBD"), not ours, so it does not count.

    Args:
        cell: Cell or line text.

    Returns:
        Whether the text is, or contains, a placeholder.
    """
    return cell.strip() == "?" or bool(_PLACEHOLDER.search(unquoted(cell)))


def is_example(cell: str) -> bool:
    """Return True for a template sample marker.

    Templates mark sample rows with the upper-case token ``EXAMPLE`` (as in
    ``EXAMPLE:``, ``(EXAMPLE)`` or ``(pilot, EXAMPLE)``), or with a cell that is
    exactly ``example``; such a row left in a project file is a defect. Prose
    such as "the MLPerf example workload" or an author "product owner
    (example)" is not a marker.

    Args:
        cell: Cell text.

    Returns:
        Whether the cell carries a template example marker.
    """
    return cell.strip().lower() == "example" or bool(_EXAMPLE.search(cell))


def _example_issue(path: str, row: tuple[str, ...], line: int) -> Issue:
    """Build the issue for a template example row left in a document."""
    name = path.rsplit("/", 1)[-1]
    message = f"{name} row {row[0] or '?'}: template example row left in"
    return Issue(path, line, "example-row", message)


def is_measurable(cell: str) -> bool:
    """Return True when an acceptance criterion is measurable.

    Args:
        cell: Acceptance-criterion text.

    Returns:
        Whether it holds a number, a comparison or the word ``pass``.
    """
    return bool(_MEASURABLE.search(cell))


def parse_number(cell: str) -> float | None:
    """Parse a plain decimal number, allowing thousands separators.

    Args:
        cell: Cell text such as ``"1,000"`` or ``"0.25"``.

    Returns:
        The value, or None when the text is not a finite number (``nan`` and
        ``inf`` are rejected).
    """
    try:
        value = float(cell.strip().replace(",", ""))
    except ValueError:
        return None
    return value if math.isfinite(value) else None


_EVIDENCE_TAGS = re.compile(r"\[[SA]\d+\]")


def parse_value(cell: str) -> float | None:
    """Parse a Phase 2 numeric cell, ignoring ``[S#]``/``[A#]`` evidence tags.

    Phase 2 tables may tag a number in its own cell (``50 [A1]``), as the
    Phase 1 budget table does; the tags are dropped before parsing.

    Args:
        cell: Cell text such as ``"1.2 [S3]"``.

    Returns:
        The value, or None when what is left is not a finite number.
    """
    return parse_number(_EVIDENCE_TAGS.sub("", cell))


def weights_sum_ok(weights: Iterable[float]) -> bool:
    """Return True when weights sum to 1.00 within the contract tolerance.

    Args:
        weights: Scorecard weights.

    Returns:
        Whether ``|sum - 1| <= 0.01``.
    """
    return abs(sum(weights) - 1.0) <= _WEIGHT_TOLERANCE + 1e-9


def _is_blank(cell: str) -> bool:
    """Return True for an empty cell."""
    return not cell.strip()


def _is_empty_value(cell: str) -> bool:
    """Return True for a cell that states no value (blank, dash or n/a)."""
    return cell.strip() in _EMPTY_VALUES


# --------------------------------------------------------------------------
# Cell-check factories
# --------------------------------------------------------------------------


def _id_check(kind: str) -> CellCheck:
    """Build a check that the cell is an ID of ``kind``."""
    return lambda cell: None if ids.is_id(kind, cell) else f"'{cell}' is not a valid {kind} ID"


def _enum_check(values: tuple[str, ...]) -> CellCheck:
    """Build a check that the cell is one of ``values``."""
    allowed = ", ".join(values)
    return lambda cell: None if cell in values else f"'{cell}' must be one of: {allowed}"


def _int_range_check(low: int, high: int) -> CellCheck:
    """Build a check that the cell is an integer in ``[low, high]``."""

    def check(cell: str) -> str | None:
        if _INT.match(cell) and low <= int(cell) <= high:
            return None
        return f"'{cell}' must be an integer {low}-{high}"

    return check


def _number_check(cell: str) -> str | None:
    """Check that the cell is a number."""
    return None if parse_number(cell) is not None else f"'{cell}' must be a number"


def _refs_check(kinds: tuple[str, ...]) -> CellCheck:
    """Build a check that the cell lists one or more IDs of ``kinds``."""
    names = "/".join(f"{k}-" for k in kinds)

    def check(cell: str) -> str | None:
        items = ids.split_refs(cell)
        bad = [item for item in items if ids.kind_of(item) not in kinds]
        if not items or bad:
            shown = ", ".join(bad) or cell
            return f"'{shown}' must be one or more comma-separated {names} IDs"
        return None

    return check


def _evidence_check(cell: str) -> str | None:
    """Check an MRD Evidence cell: an [S#] tag or a COMP-/WL-/IDEA- ID."""
    if ids.has_source_tag(cell) or ids.find_ids(cell, ("COMP", "WL", "IDEA")):
        return None
    return f"'{cell}' needs an [S#] source tag or a COMP-, WL- or IDEA- ID"


def _source_check(cell: str) -> str | None:
    """Check a Source cell: a URL or an [S#] tag."""
    if _URL.search(cell) or ids.has_source_tag(cell):
        return None
    return f"'{cell}' must be a URL or an [S#] source tag"


#: ID kinds an ``OURS`` benchmark row may cite as its source (its targets come
#: from the workload catalogue, the MRD or a decision record).
OURS_SOURCE_KINDS: tuple[str, ...] = ("WL", "MR", "ADR")


def _benchmark_source_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check a benchmark Source cell; ``OURS`` rows may cite WL-, MR- or ADR- IDs.

    This matches the benchmark-normalization skill and its ``normalize.py lint``.
    """
    if _source_check(cell) is None:
        return None
    if row.get("Product") == layout.OURS and ids.find_ids(cell, OURS_SOURCE_KINDS):
        return None
    return f"'{cell}' must be a URL or an [S#] source tag (OURS rows may cite WL-, MR- or ADR- IDs)"


def _basis_check(cell: str) -> str | None:
    """Check a spec Basis cell: [S#], [A#], or a WL-, COMP- or ADR- ID."""
    if ids.has_evidence_tag(cell) or ids.find_ids(cell, ("WL", "COMP", "ADR")):
        return None
    return f"'{cell}' must be an [S#] source, [A#] assumption, WL-, COMP- or ADR-NNNN ID"


def _shall_check(cell: str) -> str | None:
    """Check that a requirement statement uses 'shall'."""
    return None if _SHALL.search(cell) else "requirement must contain the word 'shall'"


def _measurable_check(cell: str) -> str | None:
    """Check that an acceptance criterion is measurable."""
    if is_measurable(cell):
        return None
    return f"'{cell}' is not measurable: add a number, a comparison (>=, <=, <, >, =, ±) or 'pass'"


def _owner_check(cell: str) -> str | None:
    """Check that the owner is a Phase 1 or Phase 2 subagent."""
    if cell in layout.AGENTS:
        return None
    return f"owner '{cell}' must be a subagent: {', '.join(layout.AGENTS)}"


def _title_scope_check(cell: str) -> str | None:
    """Warn when an SRS title lacks its [Pilot]/[Prod]/[Both] scope prefix."""
    if _TITLE_SCOPE.match(cell):
        return None
    return f"'{cell}' should start with [Pilot], [Prod] or [Both]"


def _spec_range_check(cell: str) -> str | None:
    """Warn when a SPEC number is outside 001-499 (production) and 501-999 (pilot)."""
    if not ids.is_id("SPEC", cell):
        return None
    number = int(cell.split("-", 1)[1])
    if 1 <= number <= 499 or 501 <= number <= 999:
        return None
    return f"'{cell}' is outside SPEC-001..499 (production) and SPEC-501..999 (pilot)"


def _metric_scope_check(cell: str) -> str | None:
    """Warn when a budget metric is not '<Quantity> (pilot|production)'."""
    if _METRIC_SCOPE.match(cell):
        return None
    return f"'{cell}' should be written '<Quantity> (pilot)' or '<Quantity> (production)'"


def _benchmark_id_check(cell: str) -> str | None:
    """Warn when a benchmark ID is not BM-NN."""
    return None if _BENCHMARK_ID.match(cell) else f"'{cell}' should look like BM-NN"


# --------------------------------------------------------------------------
# Phase 2 cell and row checks
# --------------------------------------------------------------------------


def is_close(value: float, expected: float, tolerance: float = TOLERANCE) -> bool:
    """Return True when two numbers agree within a relative tolerance.

    Args:
        value: A stated number.
        expected: The number it should equal.
        tolerance: Relative tolerance (default 1 %).

    Returns:
        Whether ``|value - expected| <= tolerance * max(|value|, |expected|)``,
        or both are within 1e-12 of each other.
    """
    return abs(value - expected) <= max(tolerance * max(abs(value), abs(expected)), 1e-12)


def _or_dash(check: CellCheck) -> CellCheck:
    """Build a check that also accepts an empty value (``—`` or ``n/a``)."""
    return lambda cell: None if _is_empty_value(cell) else check(cell)


def _value_check(cell: str) -> str | None:
    """Check that the cell is a number (evidence tags allowed)."""
    return None if parse_value(cell) is not None else f"'{cell}' must be a number"


def _nonnegative_check(cell: str) -> str | None:
    """Check that the cell is a number >= 0."""
    value = parse_value(cell)
    return None if value is not None and value >= 0 else f"'{cell}' must be a number >= 0"


def _positive_check(cell: str) -> str | None:
    """Check that the cell is a number > 0."""
    value = parse_value(cell)
    return None if value is not None and value > 0 else f"'{cell}' must be a number > 0"


def _positive_or_na_check(cell: str) -> str | None:
    """Check a number > 0, or ``n/a`` (never 0) for an unknown value."""
    if _is_empty_value(cell) or _positive_check(cell) is None:
        return None
    return f"'{cell}' must be a number > 0, or n/a when unknown (never 0)"


def _int_min_check(low: int) -> CellCheck:
    """Build a check that the cell is an integer >= ``low``."""

    def check(cell: str) -> str | None:
        value = parse_value(cell)
        if value is not None and value.is_integer() and value >= low:
            return None
        return f"'{cell}' must be an integer >= {low}"

    return check


def _year_check(cell: str) -> str | None:
    """Check a four-digit year."""
    return None if _YEAR.match(cell) else f"'{cell}' must be a four-digit year"


def _hex_check(cell: str) -> str | None:
    """Check a hexadecimal number written ``0x…``."""
    return None if _HEX.match(cell) else f"'{cell}' must be hexadecimal, for example 0x04"


def _mnemonic_check(cell: str) -> str | None:
    """Check an instruction mnemonic."""
    if _MNEMONIC.match(cell):
        return None
    return f"'{cell}' must be upper case: a letter, then letters, digits, '_' or '.'"


def _golden_check(cell: str) -> str | None:
    """Check the dotted name of a golden-model function."""
    if _DOTTED.match(cell):
        return None
    return f"'{cell}' must be a dotted function name such as npu_golden.softmax.softmax_i8"


def parse_target(cell: str) -> tuple[str, float] | None:
    """Parse a KPI target such as ``>= 20``, ``≤ 1.5`` or ``= 16``.

    Args:
        cell: Target text.

    Returns:
        ``(">=", "<=" or "=", value)`` (``==`` reads as ``=``), or None when the
        text is not a comparator followed by a number.
    """
    match = _TARGET.match(cell.strip())
    value = parse_value(match.group(2)) if match else None
    if match is None or value is None:
        return None
    return _COMPARATORS[match.group(1)], value


def _valid_target(parsed: tuple[str, float] | None) -> bool:
    """Return True for ``>= T`` or ``<= T`` with ``T > 0``, or ``= X`` with ``X >= 0``."""
    return parsed is not None and (parsed[1] >= 0 if parsed[0] == "=" else parsed[1] > 0)


def kpi_margin(target: str, model: float) -> float | None:
    """Return a KPI's margin in percent.

    Args:
        target: Target text (``>= T`` or ``<= T`` with ``T > 0``, or ``= X``).
        model: The modelled value.

    Returns:
        ``(model / T - 1) * 100`` for ``>=``, ``(1 - model / T) * 100`` for
        ``<=``; for ``= X`` 0 when the model is within 0.5 % of X and negative
        otherwise (:func:`npu_harness.perfinputs.margin_pct`); None for a
        malformed target.
    """
    parsed = parse_target(target)
    if parsed is None or not _valid_target(parsed):
        return None
    return perfinputs.margin_pct(parsed[0], parsed[1], model)


def is_exact_target(target: str) -> bool:
    """Tell whether a KPI target is an exact value (``= X`` or ``== X``).

    Args:
        target: Target text.

    Returns:
        True for a valid exact target; its margin is exempt from ``kpi_margin_pct``.
    """
    parsed = parse_target(target)
    return parsed is not None and parsed[0] == "=" and _valid_target(parsed)


def margin_close(stated: float, expected: float) -> bool:
    """Tell whether a stated KPI margin agrees with the recomputed one.

    Args:
        stated: The table's ``Margin (%)``.
        expected: The margin recomputed from Target and Model.

    Returns:
        Whether they differ by at most 0.5 percentage points or 0.1 % of the
        margin's magnitude, whichever is larger.
    """
    relative = MARGIN_RELATIVE_TOLERANCE * max(abs(stated), abs(expected))
    return abs(stated - expected) <= max(MARGIN_TOLERANCE, relative)


def _target_check(cell: str) -> str | None:
    """Check a KPI target: ``>= T`` or ``<= T`` with ``T > 0``, or ``= X`` with ``X >= 0``."""
    if _valid_target(parse_target(cell)):
        return None
    return f"'{cell}' must be '>= T' or '<= T' with a number T > 0, or '= X' with a number X >= 0"


def _pd_basis_check(cell: str) -> str | None:
    """Check a PD-plan basis: an evidence tag, or an ADR-, RUN- or DP- ID."""
    if ids.has_evidence_tag(cell) or ids.find_ids(cell, ("ADR", "RUN", "DP")):
        return None
    return f"'{cell}' must be an [S#] or [A#] tag, or an ADR-, RUN- or DP- ID"


def _blocks_or_all_check(cell: str) -> str | None:
    """Check a DFT Blocks cell: ``all`` or one or more BLK- IDs."""
    return None if cell == "all" else _refs_check(("BLK",))(cell)


def _numbers(row: Mapping[str, str], *columns: str) -> tuple[float, ...] | None:
    """Parse several cells of a row; None when any is not a number."""
    values = tuple(parse_value(row[column]) for column in columns)
    return None if any(value is None for value in values) else values  # type: ignore[return-value]


def _intensity_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that Intensity equals GOP x 1000 / MB (``—`` when MB is 0)."""
    values = _numbers(row, "GOP", "MB")
    if values is None or values[1] < 0:
        return None
    gop, mb = values
    if mb == 0:
        return None if _is_empty_value(cell) else "must be — when MB is 0"
    expected = gop * 1000 / mb
    value = parse_value(cell)
    if value is not None and is_close(value, expected):
        return None
    return f"'{cell}' must be GOP x 1000 / MB = {expected:.4g} (within 1 %)"


def _attainable_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that attainable performance is under the peak and the bandwidth roof."""
    values = _numbers(row, "Attainable GOPS", "Peak GOPS", "DRAM GB/s")
    if values is None:
        return None
    attainable, peak, bandwidth = values
    if attainable > peak * (1 + TOLERANCE):
        return f"'{cell}' exceeds Peak GOPS {row['Peak GOPS']}"
    intensity = parse_value(row["Intensity"])
    if intensity is not None and attainable > intensity * bandwidth * (1 + TOLERANCE):
        return f"'{cell}' exceeds Intensity x DRAM GB/s = {intensity * bandwidth:.4g}"
    return None


def _bound_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check the Bound against the roofline: memory-bound means Intensity x bandwidth."""
    attainable = parse_value(row["Attainable GOPS"])
    if cell not in layout.BOUNDS or attainable is None:
        return None
    if _is_empty_value(row["Intensity"]):
        return None if cell == "compute" else "with no external traffic the bound is compute"
    values = _numbers(row, "Intensity", "DRAM GB/s")
    if values is None or cell == "compute":
        return None
    roof = values[0] * values[1]
    if is_close(attainable, roof):
        return None
    return f"a memory-bound point attains Intensity x DRAM GB/s = {roof:.4g}, not {attainable:g}"


def _margin_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that a KPI margin matches its target and model."""
    stated, model = parse_value(cell), parse_value(row["Model"])
    expected = kpi_margin(row["Target"], model) if model is not None else None
    if stated is None or expected is None or margin_close(stated, expected):
        return None
    return (
        f"'{cell}' must be {expected:.2f} (from Target and Model, within 0.5 percentage "
        "points or 0.1 %)"
    )


def _verdict_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that the Verdict is Pass exactly when the margin is >= 0."""
    margin = parse_value(row["Margin (%)"])
    if margin is None or cell not in layout.VERDICTS:
        return None
    expected = "Pass" if margin >= 0 else "Fail"
    return None if cell == expected else f"'{cell}' must be {expected} for a margin of {margin:g} %"


def parse_int(cell: str) -> int | None:
    """Parse a hexadecimal (``0x…``) or decimal integer.

    Args:
        cell: Cell text.

    Returns:
        The value, or None.
    """
    text = cell.strip()
    if _HEX.match(text):
        return int(text, 16)
    return int(text) if _INT.match(text) else None


def _width(row: Mapping[str, str]) -> int | None:
    """Return a register's width in bits, or None when it is not a valid width."""
    return int(row["Width"]) if row["Width"] in layout.REGISTER_WIDTHS else None


def _alignment_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that a register offset is aligned to its width."""
    width, offset = _width(row), parse_int(cell) if _HEX.match(cell) else None
    if width is None or offset is None or offset % (width // 8) == 0:
        return None
    return f"'{cell}' is not aligned to the {width}-bit width ({width // 8} bytes)"


def _reset_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that a reset value is a number that fits the register width."""
    width = _width(row)
    if width is None:
        return None
    value = parse_int(cell)
    if value is not None and value < 2**width:
        return None
    return f"'{cell}' must be hex or decimal and fit in {width} bits"


def field_bits(cell: str, width: int) -> tuple[tuple[str, int, int], ...] | str:
    """Parse a register's Fields cell.

    Args:
        cell: ``NAME[msb:lsb]`` or ``NAME[bit]`` items separated by ``;``.
        width: Register width in bits.

    Returns:
        ``(name, msb, lsb)`` per field, or an error message when an item is
        malformed, reversed, outside the width or overlaps another.
    """
    fields: list[tuple[str, int, int]] = []
    used: set[int] = set()
    for item in (part.strip() for part in cell.split(";") if part.strip()):
        match = _FIELD.match(item)
        if match is None:
            return f"'{item}' must be NAME[msb:lsb] or NAME[bit]"
        msb = int(match.group(2))
        lsb = int(match.group(3)) if match.group(3) is not None else msb
        if msb < lsb or msb >= width:
            return f"'{item}' must have msb >= lsb inside the {width}-bit register"
        bits = set(range(lsb, msb + 1))
        if bits & used:
            return f"'{item}' overlaps another field"
        used |= bits
        fields.append((match.group(1), msb, lsb))
    return tuple(fields)


def _fields_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check a register's fields against its width (``—``: one field over the whole register)."""
    if _is_empty_value(cell):
        return None
    width = _width(row)
    found = field_bits(cell, width) if width is not None else ()
    return found if isinstance(found, str) else None


def _reset_clock_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that only a power-on reset has no clock."""
    if _is_empty_value(cell) and row["Kind"] != "por":
        return "name the clock the reset release is synchronised to (— only for por)"
    return None


def _cdc_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that a crossing runs into a clock from another clock or an asynchronous input.

    ``async`` is a From clock only: an asynchronous input (a pin) synchronised
    into the To clock.
    """
    if cell == layout.ASYNC_CLOCK:
        return "To clock must be a clock (async is a From clock: an input synchronised into To)"
    return "From clock and To clock must differ" if cell == row["From clock"] else None


def _dft_target_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check a DFT target: measurable, or ``n/a`` for an item deferred or not in the pilot."""
    if _is_empty_value(cell) and _DEFERRED.match(row["Approach"]):
        return None
    return _measurable_check(cell)


def _switchable_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that a switchable power domain names its isolation and retention."""
    if cell == "Yes" and (_is_empty_value(row["Isolation"]) or _is_empty_value(row["Retention"])):
        return "a switchable domain needs Isolation and Retention (write none with a reason)"
    return None


def _states_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that a Partition function on a block names the power states it runs in."""
    if ids.is_id("BLK", row["Block"]) and _is_empty_value(cell):
        return "a function on a block names the S3 power states it runs in (comma-separated)"
    return None


def parse_peers(cell: str) -> tuple[tuple[str, str], ...] | None:
    """Parse a Port-table Peer cell into ``(block, port)`` counterparts.

    Args:
        cell: ``external`` (the port leaves the design) or one or more
            comma-separated ``BLK-<block>.<port>`` items.

    Returns:
        The counterparts in cell order; ``()`` for ``external``; None when the
        cell is neither.
    """
    if cell.strip() == layout.PEER_EXTERNAL:
        return ()
    items = cell.split(",")
    found = [match for item in items if (match := _PEER.match(item.strip())) is not None]
    peers = tuple((match.group(1), match.group(2)) for match in found)
    return peers if len(peers) == len(items) else None


def _peer_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check a Peer cell: ``external`` or counterparts ``BLK-<block>.<port>`` in other blocks."""
    peers = parse_peers(cell)
    if peers is None:
        return (
            f"'{cell}' must be {layout.PEER_EXTERNAL} or one or more comma-separated "
            "BLK-<block>.<port> counterparts"
        )
    if any(block == row["Block"] for block, _ in peers):
        return "a counterpart lies in another block (a connection inside a block is not a port)"
    return None


def _scopes_check(cell: str) -> str | None:
    """Check a Sign-off Scope cell: one or more of :data:`layout.SIGNOFF_SCOPES`."""
    items = [item.strip() for item in cell.split(",")]
    if all(item in layout.SIGNOFF_SCOPES for item in items):
        return None
    return f"'{cell}' must be one or more of: {', '.join(layout.SIGNOFF_SCOPES)}"


def is_iso_date(cell: str) -> bool:
    """Tell whether a text is a calendar date written ``YYYY-MM-DD``.

    Args:
        cell: The text.

    Returns:
        True for a real date in that form.
    """
    try:
        return bool(_ISO_DATE.match(cell)) and bool(datetime.date.fromisoformat(cell))
    except ValueError:
        return False


def _date_check(cell: str) -> str | None:
    """Check an ISO date ``YYYY-MM-DD``."""
    return None if is_iso_date(cell) else f"'{cell}' must be a date written YYYY-MM-DD"


#: The Datapath-table columns that name a golden parameter or say ``none:``.
DATAPATH_TERMS: tuple[str, ...] = ("Bias", "Zero point", "Clamp")
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_REASON_WORD = re.compile(r"[A-Za-z]{2,}")
#: Words a ``none:`` reason needs.
_MIN_REASON_WORDS = 3


def parse_datapath(cell: str) -> tuple[str, tuple[str, ...]] | None:
    """Parse a Bias, Zero point or Clamp cell of the Datapath table.

    Args:
        cell: ``none: <reason>``, ``in <Op>: <text>`` or
            ``<parameter>[, <parameter>]: <text>`` (names may be in backticks).

    Returns:
        ``("none", ())`` when the op has none and says why (at least three
        words); ``("in", (op,))`` when another Numerics op applies it;
        ``("names", parameters)`` when golden-function parameters carry it;
        None for any other text.
    """
    head, colon, rest = cell.partition(":")
    head = head.replace("`", "").strip()
    if not colon:
        return None
    if head.casefold() == "none":
        return ("none", ()) if len(_REASON_WORD.findall(rest)) >= _MIN_REASON_WORDS else None
    if head.casefold().startswith("in ") and rest.strip():
        return "in", (head[3:].strip(),)
    names = tuple(name.strip() for name in head.split(","))
    if rest.strip() and all(_NAME.match(name) for name in names):
        return "names", names
    return None


def _datapath_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check the form of a Bias, Zero point or Clamp cell (:func:`parse_datapath`)."""
    if parse_datapath(cell) is not None:
        return None
    op = row.get("Op", "")
    if cell.replace("`", "").strip().casefold().startswith("none"):
        return f"{op}: none needs its reason, 'none: <why the op has none>' (three words or more)"
    return (
        f"{op}: '{cell}' must start with the golden-function parameter that carries it "
        "('bias: <what it does>'), with 'in <Op>:' when another Numerics op applies it, or "
        "with 'none: <reason>'"
    )


def _stated_check(cell: str) -> str | None:
    """Check that a cell says something: a dash or n/a states nothing."""
    if _is_empty_value(cell):
        return f"'{cell}' states nothing: name the rounding, or write 'none: <reason>'"
    return None


def _accuracy_evidence_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check an Accuracy-table Evidence cell against the row's Kind.

    A ``measured`` result cites the one run that evaluated it; a ``cited`` or
    ``proxy`` result cites its published source.
    """
    if row.get("Kind") == "measured":
        if len(ids.find_ids(cell, ("RUN",))) == 1:
            return None
        return f"'{cell}' must be the one RUN- ID of the evaluation a measured result comes from"
    return _source_check(cell)


# --------------------------------------------------------------------------
# Phase 3 cell and row checks (Phase 3 contract §4)
# --------------------------------------------------------------------------

#: A Verilog or SystemVerilog identifier (simple, not escaped).
VERILOG_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")
#: A hierarchical name: a module, or ``<module>.<instance>`` (more levels allowed).
_INSTANCE = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*(?:\.[A-Za-z_][A-Za-z0-9_$]*)*$")
#: A project-relative path or glob: no spaces or pipes, not absolute, no ``..`` part.
_PROJECT_PATH = re.compile(r"^(?![/\\~])(?!.*(?:^|/)\.\.(?:/|$))[^\s|]+$")
_RTL_SUFFIXES = (".v", ".sv")
#: An SPDX licence expression: identifiers joined by ``AND``, ``OR`` or ``WITH``.
_SPDX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+-]*(?: (?:AND|OR|WITH) [A-Za-z0-9][A-Za-z0-9.+-]*)*$")
_GATE_ID = re.compile(r"^G(?:[0-9]|1[0-2])$")
#: The direction each Tiny Tapeout pin must have (``uio`` pins may be any).
_PIN_DIRECTIONS: Mapping[str, str] = MappingProxyType(
    {
        **{pin: "in" for pin in layout.TT_PINS if pin.startswith("ui_in")},
        **{pin: "out" for pin in layout.TT_PINS if pin.startswith("uo_out")},
        "clk": "in",
        "rst_n": "in",
        "ena": "in",
    }
)


def _verilog_name_check(cell: str) -> str | None:
    """Check a Verilog identifier (a Module-table module name)."""
    return None if VERILOG_NAME.match(cell) else f"'{cell}' is not a Verilog module name"


def _rtl_path_check(cell: str) -> str | None:
    """Check an RTL File cell: a project-relative ``.v`` or ``.sv`` path, or a dash.

    A dash states that the module has no file yet, which only a ``Deferred``
    row may say (:func:`_module_file_check`).
    """
    if _is_empty_value(cell) or (_PROJECT_PATH.match(cell) and cell.endswith(_RTL_SUFFIXES)):
        return None
    return f"'{cell}' must be a project-relative .v or .sv path"


def _module_file_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that only a ``Deferred`` Module row leaves its File out."""
    if _is_empty_value(cell) and row["Status"] != "Deferred":
        return "an Implemented row names the File that declares the module (— only when Deferred)"
    return None


def _note_needed(statuses: tuple[str, ...]) -> RowCheck:
    """Build a row check: a row whose Status is one of ``statuses`` needs a Note."""

    def check(cell: str, row: Mapping[str, str]) -> str | None:
        if cell in statuses and _is_empty_value(row["Note"]):
            return f"a {cell} row needs a Note (the reason)"
        return None

    return check


def _license_check(cell: str) -> str | None:
    """Check an IP licence: an SPDX identifier or expression."""
    if _SPDX.match(cell):
        return None
    return f"'{cell}' must be an SPDX identifier such as Apache-2.0 (or an SPDX expression)"


def _pin_direction_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check a pin's direction: ``ui_in``, ``clk``, ``rst_n`` and ``ena`` in, ``uo_out`` out."""
    wanted = _PIN_DIRECTIONS.get(row["Pin"])
    if wanted is None or cell not in layout.DIRECTIONS or cell == wanted:
        return None
    return f"{row['Pin']} is an {wanted} pin"


def _instance_check(cell: str) -> str | None:
    """Check an RTL instance: a module name or ``<module>.<instance>``."""
    if _INSTANCE.match(cell):
        return None
    return f"'{cell}' must be a module name or <module>.<instance>"


def _instances_check(cell: str) -> str | None:
    """Check an Implementation cell: comma-separated modules or instances, or a dash."""
    if _is_empty_value(cell):
        return None
    bad = [item for item in ids.split_refs(cell) if not _INSTANCE.match(item)]
    if bad:
        return f"'{', '.join(bad)}' must be module names or <module>.<instance>"
    return None


def _review_status_check(cell: str) -> str | None:
    """Check a CDC-review Status: ``Reviewed`` or a ``WAIV-`` ID."""
    if cell == layout.REVIEWED or ids.is_id("WAIV", cell):
        return None
    return f"'{cell}' must be {layout.REVIEWED} or a WAIV- ID"


def _location_check(cell: str) -> str | None:
    """Check a waiver Location: ``path``, ``path:line`` or a glob, project-relative."""
    if _PROJECT_PATH.match(cell):
        return None
    return f"'{cell}' must be a project-relative path, path:line or glob (no spaces)"


def _approver_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that a waiver's Approver is not its Owner."""
    if cell.strip().casefold() == row["Owner"].strip().casefold():
        return "the Approver must differ from the Owner"
    return None


def _expiry_check(cell: str) -> str | None:
    """Check a waiver Expiry: a gate ID (G0 to G12) or a date ``YYYY-MM-DD``."""
    if _GATE_ID.match(cell) or _date_check(cell) is None:
        return None
    return f"'{cell}' must be a gate ID (G0 to G12) or a date YYYY-MM-DD"


def _implemented_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check that an Implemented DFT row names the RTL that implements it."""
    if cell == "Implemented" and _is_empty_value(row["Implementation"]):
        return "an Implemented row names the modules or instances that implement it"
    return None


def _test_ref_check(cell: str, row: Mapping[str, str]) -> str | None:
    """Check a Test cell: ``path::function`` (cocotb) or ``path`` (formal and other checks)."""
    path, sep, function = cell.partition("::")
    shaped = bool(_PROJECT_PATH.match(path)) and (not sep or bool(VERILOG_NAME.match(function)))
    if not shaped:
        return f"'{cell}' must be path::function or path (project-relative, no spaces)"
    if row["Kind"] == "cocotb" and not sep:
        return "a cocotb test is named path::function (the test file and its test function)"
    return None


# --------------------------------------------------------------------------
# Whole-table checks
# --------------------------------------------------------------------------


def _rows_with_lines(found: tuple[Table, ...]) -> tuple[tuple[Table, tuple[str, ...], int], ...]:
    """Flatten tables into ``(table, row, line)`` triples."""
    return tuple(
        (table, row, line)
        for table in found
        for row, line in zip(table.rows, table.row_lines, strict=True)
    )


def _unique_ids(path: str, found: tuple[Table, ...]) -> tuple[Issue, ...]:
    """Report IDs that appear more than once across all tables of a kind."""
    seen: set[str] = set()
    issues: list[Issue] = []
    for table, row, line in _rows_with_lines(found):
        value = row[table.header.index("ID")]
        if value and value in seen:
            issues.append(Issue(path, line, "duplicate-id", f"ID '{value}' is used more than once"))
        seen.add(value)
    return tuple(issues)


def _has_pursue(path: str, found: tuple[Table, ...]) -> tuple[Issue, ...]:
    """Require at least one idea with Decision ``Pursue``."""
    decisions = {row[-1] for _, row, _ in _rows_with_lines(found)}
    if "Pursue" in decisions:
        return ()
    line = found[0].start_line
    return (Issue(path, line, "no-pursue", "at least one idea must have Decision 'Pursue'"),)


def _spec_has_value(path: str, found: tuple[Table, ...]) -> tuple[Issue, ...]:
    """Require a Min, Typ or Max value on every spec row."""
    issues = []
    for table, row, line in _rows_with_lines(found):
        values = [row[table.header.index(col)] for col in ("Min", "Typ", "Max")]
        if all(_is_empty_value(v) for v in values):
            issues.append(Issue(path, line, "no-value", "give at least one of Min, Typ or Max"))
    return tuple(issues)


def _records(found: tuple[Table, ...]) -> tuple[tuple[Mapping[str, str], int], ...]:
    """Return every row of the tables as a header-to-cell mapping with its line."""
    return tuple(
        (dict(zip(table.header, row, strict=True)), line)
        for table, row, line in _rows_with_lines(found)
    )


def _unique_rows(*columns: str) -> TableCheck:
    """Build a table check that reports rows repeating the key ``columns``."""
    label = " and ".join(columns)

    def check(path: str, found: tuple[Table, ...]) -> tuple[Issue, ...]:
        seen: set[tuple[str, ...]] = set()
        issues = []
        for row, line in _records(found):
            key = tuple(row[column] for column in columns)
            if key in seen:
                message = f"{label} {' / '.join(key)} appear more than once"
                issues.append(Issue(path, line, "duplicate-row", message))
            seen.add(key)
        return tuple(issues)

    return check


def _first_line(found: tuple[Table, ...]) -> int:
    """Return the header line of the first table."""
    return found[0].start_line


def _design_points(path: str, found: tuple[Table, ...]) -> tuple[Issue, ...]:
    """Require three design points, exactly one ``Selected: Yes`` and at most one ``Pilot``."""
    rows = _records(found)
    issues = []
    if len(rows) < 3:
        message = f"{len(rows)} design points; compare at least three"
        issues.append(Issue(path, _first_line(found), "design-points", message))
    chosen = [row["ID"] for row, _ in rows if row["Selected"] == "Yes"]
    if len(chosen) != 1:
        message = f"exactly one design point must be Selected Yes (found {len(chosen)})"
        issues.append(Issue(path, _first_line(found), "selected", message))
    pilots = [row["ID"] for row, _ in rows if row["Selected"] == "Pilot"]
    if len(pilots) > 1:
        message = f"at most one design point may be Selected Pilot (found {len(pilots)})"
        issues.append(Issue(path, _first_line(found), "selected", message))
    return tuple(issues)


def _two_dataflows(path: str, found: tuple[Table, ...]) -> tuple[Issue, ...]:
    """Require references with at least two distinct dataflows."""
    flows = {row["Dataflow"] for row, _ in _records(found) if row["Dataflow"] in layout.DATAFLOWS}
    if len(flows) >= 2:
        return ()
    message = f"survey at least two dataflows (found {', '.join(sorted(flows)) or 'none'})"
    return (Issue(path, _first_line(found), "dataflows", message),)


def _one_selected_candidate(path: str, found: tuple[Table, ...]) -> tuple[Issue, ...]:
    """Require exactly one Selected candidate (the matrix totals decide the best one)."""
    chosen = [row for row, _ in _records(found) if row["Decision"] == "Selected"]
    if len(chosen) == 1:
        return ()
    message = f"exactly one candidate must be Selected (found {len(chosen)})"
    return (Issue(path, _first_line(found), "selected", message),)


def _rejection_reasons(path: str, found: tuple[Table, ...]) -> tuple[Issue, ...]:
    """Require a Rationale on every Rejected candidate (other decisions may leave it blank)."""
    return tuple(
        Issue(path, line, "rationale", f"{row['ID']}: a rejected candidate names what it misses")
        for row, line in _records(found)
        if row["Decision"] == "Rejected" and _is_blank(row["Rationale"])
    )


def _isa_unique(path: str, found: tuple[Table, ...]) -> tuple[Issue, ...]:
    """Report opcodes (by value) and mnemonics that are used twice."""
    issues = []
    opcodes: set[int] = set()
    mnemonics: set[str] = set()
    for row, line in _records(found):
        opcode = parse_int(row["Opcode"]) if _HEX.match(row["Opcode"]) else None
        if opcode is not None and opcode in opcodes:
            message = f"opcode {row['Opcode']} is used more than once"
            issues.append(Issue(path, line, "duplicate-opcode", message))
        if row["Mnemonic"] in mnemonics:
            message = f"mnemonic {row['Mnemonic']} is used more than once"
            issues.append(Issue(path, line, "duplicate-mnemonic", message))
        if opcode is not None:
            opcodes.add(opcode)
        mnemonics.add(row["Mnemonic"])
    return tuple(issues)


def _register_overlap(path: str, found: tuple[Table, ...]) -> tuple[Issue, ...]:
    """Report registers of one block whose byte ranges overlap."""
    spans: dict[str, list[tuple[int, int, str]]] = {}
    issues = []
    for row, line in _records(found):
        width, offset = _width(row), parse_int(row["Offset"]) if _HEX.match(row["Offset"]) else None
        if width is None or offset is None:
            continue
        end = offset + width // 8
        for start, stop, name in spans.get(row["Block"], []):
            if offset < stop and start < end:
                message = f"{row['Register']} overlaps {name} in {row['Block']}"
                issues.append(Issue(path, line, "overlap", message))
        spans.setdefault(row["Block"], []).append((offset, end, row["Register"]))
    return tuple(issues)


# --------------------------------------------------------------------------
# Rule table
# --------------------------------------------------------------------------

_ALL = layout.HEADERS
_REQ = _refs_check(("REQ",))
_REQ_OR_DASH = _or_dash(_REQ)
_BLK = _id_check("BLK")
_RUN = ColumnRule("Run", "bad-id", _id_check("RUN"))


def _domain_rules(kind: str, name: str) -> TableRules:
    """Build the rules of a power-domain table (production, or the pilot die's)."""
    return TableRules(
        kind,
        required=(name, "Supply", "Voltage (V)", "States", "Switchable", "Blocks", "Req"),
        columns=(
            ColumnRule("Voltage (V)", "positive", _positive_check),
            ColumnRule("Switchable", "enum", _enum_check(layout.YES_NO)),
            ColumnRule("Blocks", "refs", _refs_check(("BLK",))),
            ColumnRule("Req", "refs", _REQ_OR_DASH),
        ),
        table_checks=(_unique_rows(name),),
        row_rules=(RowRule("Switchable", "switchable", _switchable_check),),
    )


#: Phase 2 rules (contract §4.1 and §4.2).
_PHASE2_RULES: dict[str, TableRules] = {
    "reference": TableRules(
        "reference",
        required=_ALL["reference"],
        columns=(
            ColumnRule("ID", "bad-id", _id_check("REF")),
            ColumnRule("Year", "year", _year_check),
            ColumnRule("Kind", "enum", _enum_check(layout.REF_KINDS)),
            ColumnRule("Dataflow", "enum", _enum_check(layout.DATAFLOWS)),
            ColumnRule("Peak TOPS", "positive-or-na", _positive_or_na_check),
            ColumnRule("TOPS/W", "positive-or-na", _positive_or_na_check),
            ColumnRule("Source", "source", _source_check),
            ColumnRule("Confidence", "enum", _enum_check(layout.CONFIDENCE)),
        ),
        table_checks=(_unique_ids, _two_dataflows),
        blank_hint=" (write n/a for an unknown value)",
    ),
    "technique": TableRules(
        "technique",
        required=_ALL["technique"],
        columns=(
            ColumnRule("ID", "bad-id", _id_check("TECH")),
            ColumnRule("Category", "enum", _enum_check(layout.TECH_CATEGORIES)),
            ColumnRule("Evidence", "source", _source_check),
            ColumnRule("Refs", "refs", _refs_check(("REF",))),
        ),
        table_checks=(_unique_ids,),
    ),
    "candidate": TableRules(
        "candidate",
        required=_ALL["candidate"][:-1],
        columns=(
            ColumnRule("ID", "bad-id", _id_check("CAND")),
            ColumnRule("Based on", "refs", _refs_check(("REF",))),
            ColumnRule("Techniques", "refs", _or_dash(_refs_check(("TECH",)))),
            ColumnRule("Design points", "refs", _refs_check(("DP",))),
            ColumnRule("Score", "number", _value_check),
            ColumnRule("Decision", "enum", _enum_check(layout.CANDIDATE_DECISIONS)),
        ),
        table_checks=(_unique_ids, _one_selected_candidate, _rejection_reasons),
    ),
    "op": TableRules(
        "op",
        required=_ALL["op"],
        columns=(
            ColumnRule("Workload", "bad-id", _id_check("WL")),
            ColumnRule("Phase", "enum", _enum_check(layout.PHASES)),
            ColumnRule("GOP", "nonnegative", _nonnegative_check),
            ColumnRule("MB", "nonnegative", _nonnegative_check),
            _RUN,
        ),
        table_checks=(_unique_rows("Workload", "Phase", "Operator"),),
        row_rules=(RowRule("Intensity", "intensity", _intensity_check),),
    ),
    "roofline": TableRules(
        "roofline",
        required=_ALL["roofline"],
        columns=(
            ColumnRule("Point", "bad-id", _id_check("DP")),
            ColumnRule("Workload", "bad-id", _id_check("WL")),
            ColumnRule("Phase", "enum", _enum_check(layout.PHASES)),
            ColumnRule("Peak GOPS", "positive", _positive_check),
            ColumnRule("DRAM GB/s", "positive", _positive_check),
            ColumnRule("Intensity", "nonnegative", _or_dash(_nonnegative_check)),
            ColumnRule("Attainable GOPS", "positive", _positive_check),
            ColumnRule("Bound", "enum", _enum_check(layout.BOUNDS)),
            _RUN,
        ),
        table_checks=(_unique_rows("Point", "Workload", "Phase"),),
        row_rules=(
            RowRule("Attainable GOPS", "roofline", _attainable_check),
            RowRule("Bound", "roofline", _bound_check),
        ),
    ),
    "design_point": TableRules(
        "design_point",
        required=_ALL["design_point"],
        columns=(
            ColumnRule("ID", "bad-id", _id_check("DP")),
            ColumnRule("Dataflow", "enum", _enum_check(layout.DATAFLOWS)),
            ColumnRule("MACs", "int-min", _int_min_check(1)),
            ColumnRule("Clock (MHz)", "positive", _positive_check),
            ColumnRule("SRAM (KB)", "nonnegative", _nonnegative_check),
            ColumnRule("DRAM (GB/s)", "positive", _positive_check),
            ColumnRule("Peak (TOPS)", "positive", _positive_check),
            ColumnRule("Area (mm2)", "positive", _positive_check),
            ColumnRule("Power (W)", "nonnegative", _nonnegative_check),
            ColumnRule("Selected", "enum", _enum_check(layout.SELECTIONS)),
            _RUN,
        ),
        table_checks=(_unique_ids, _design_points),
    ),
    "kpi": TableRules(
        "kpi",
        required=_ALL["kpi"],
        columns=(
            ColumnRule("ID", "bad-id", _id_check("KPI")),
            ColumnRule("Req", "refs", _REQ),
            ColumnRule("Workload", "bad-id", _or_dash(_id_check("WL"))),
            ColumnRule("Phase", "enum", _or_dash(_enum_check(layout.PHASES))),
            ColumnRule("Target", "target", _target_check),
            ColumnRule("Model", "number", _value_check),
            ColumnRule("Margin (%)", "number", _value_check),
            ColumnRule("Verdict", "enum", _enum_check(layout.VERDICTS)),
            _RUN,
        ),
        table_checks=(_unique_ids,),
        row_rules=(
            RowRule("Margin (%)", "margin", _margin_check),
            RowRule("Verdict", "verdict", _verdict_check),
        ),
    ),
    "numerics": TableRules(
        "numerics",
        required=_ALL["numerics"],
        columns=(
            ColumnRule("Max error", "nonnegative", _nonnegative_check),
            ColumnRule("Metric", "enum", _enum_check(layout.ERROR_METRICS)),
            ColumnRule("Golden", "golden", _golden_check),
            ColumnRule("Req", "refs", _REQ),
        ),
    ),
    "datapath": TableRules(
        "datapath",
        required=_ALL["datapath"],
        columns=(ColumnRule("Rounding", "datapath", _stated_check),),
        table_checks=(_unique_rows("Op"),),
        blank_hint=" (write 'none: <reason>' when the op has none)",
        row_rules=tuple(RowRule(column, "datapath", _datapath_check) for column in DATAPATH_TERMS),
    ),
    "accuracy": TableRules(
        "accuracy",
        required=_ALL["accuracy"],
        columns=(
            ColumnRule("Workload", "bad-id", _id_check("WL")),
            ColumnRule("Reference", "number", _or_dash(_value_check)),
            ColumnRule("Target", "target", _target_check),
            ColumnRule("Result", "number", _value_check),
            ColumnRule("Kind", "enum", _enum_check(layout.ACCURACY_KINDS)),
            ColumnRule("Req", "refs", _REQ),
        ),
        row_rules=(RowRule("Evidence", "evidence", _accuracy_evidence_check),),
        blank_hint=" (write — for an unknown Reference, none for no Fallback)",
    ),
    "isa": TableRules(
        "isa",
        required=_ALL["isa"],
        columns=(
            ColumnRule("Opcode", "hex", _hex_check),
            ColumnRule("Mnemonic", "mnemonic", _mnemonic_check),
            ColumnRule("Block", "bad-id", _BLK),
            ColumnRule("Req", "refs", _REQ_OR_DASH),
        ),
        table_checks=(_isa_unique,),
        blank_hint=" (write — for a control, DMA or synchronisation command)",
    ),
    "block": TableRules(
        "block",
        required=_ALL["block"],
        columns=(ColumnRule("ID", "bad-id", _BLK), ColumnRule("Req", "refs", _REQ)),
        table_checks=(_unique_ids,),
    ),
    "memory": TableRules(
        "memory",
        required=_ALL["memory"],
        columns=(
            ColumnRule("Block", "bad-id", _or_dash(_BLK)),
            ColumnRule("Size (KB)", "nonnegative", _nonnegative_check),
            ColumnRule("Bandwidth (GB/s)", "nonnegative", _nonnegative_check),
            ColumnRule("Req", "refs", _REQ),
        ),
    ),
    "partition": TableRules(
        "partition",
        required=_ALL["partition"],
        columns=(
            ColumnRule("Partition", "enum", _enum_check(layout.PARTITIONS)),
            ColumnRule("Block", "bad-id", _or_dash(_BLK)),
        ),
        row_rules=(RowRule("States", "states", _states_check),),
    ),
    "subblock": TableRules(
        "subblock",
        required=_ALL["subblock"],
        columns=(ColumnRule("Block", "bad-id", _BLK), ColumnRule("Req", "refs", _REQ_OR_DASH)),
        table_checks=(_unique_rows("Block", "Sub-block"),),
    ),
    "port": TableRules(
        "port",
        required=_ALL["port"][:-1],
        columns=(
            ColumnRule("Block", "bad-id", _BLK),
            ColumnRule("Direction", "enum", _enum_check(layout.DIRECTIONS)),
            ColumnRule("Width", "int-min", _int_min_check(1)),
        ),
        table_checks=(_unique_rows("Block", "Port"),),
        blank_hint=f" (write {layout.PEER_EXTERNAL} for a port that leaves the design)",
        row_rules=(RowRule("Peer", "peer", _peer_check),),
    ),
    "signoff": TableRules(
        "signoff",
        required=_ALL["signoff"][:-1],
        columns=(
            ColumnRule("Role", "enum", _enum_check(layout.AGENTS)),
            ColumnRule("Scope", "enum", _scopes_check),
            ColumnRule("Date", "date", _date_check),
        ),
    ),
    "register": TableRules(
        "register",
        required=_ALL["register"][:-1],
        columns=(
            ColumnRule("Block", "bad-id", _BLK),
            ColumnRule("Offset", "hex", _hex_check),
            ColumnRule("Width", "enum", _enum_check(layout.REGISTER_WIDTHS)),
            ColumnRule("Access", "enum", _enum_check(layout.ACCESS_TYPES)),
        ),
        table_checks=(_unique_rows("Block", "Register"), _register_overlap),
        row_rules=(
            RowRule("Offset", "alignment", _alignment_check),
            RowRule("Reset", "reset-width", _reset_check),
            RowRule("Fields", "fields", _fields_check),
        ),
    ),
    "clock": TableRules(
        "clock",
        required=_ALL["clock"][:-1],
        columns=(
            ColumnRule("Frequency (MHz)", "positive", _positive_check),
            ColumnRule("Blocks", "refs", _refs_check(("BLK",))),
            ColumnRule("Req", "refs", _REQ_OR_DASH),
        ),
        table_checks=(_unique_rows("Clock"),),
    ),
    "reset": TableRules(
        "reset",
        required=_ALL["reset"],
        columns=(
            ColumnRule("Kind", "enum", _enum_check(layout.RESET_KINDS)),
            ColumnRule("Blocks", "refs", _refs_check(("BLK",))),
        ),
        table_checks=(_unique_rows("Reset"),),
        row_rules=(RowRule("Clock", "reset-clock", _reset_clock_check),),
    ),
    "cdc": TableRules(
        "cdc",
        required=_ALL["cdc"],
        columns=(
            ColumnRule("Synchronizer", "enum", _enum_check(layout.SYNCHRONIZERS)),
            ColumnRule("Block", "bad-id", _BLK),
        ),
        row_rules=(RowRule("To clock", "cdc", _cdc_check),),
    ),
    "power_domain": _domain_rules("power_domain", "Domain"),
    "pilot_domain": _domain_rules("pilot_domain", "Pilot domain"),
    "vp": TableRules(
        "vp",
        required=_ALL["vp"],
        columns=(
            ColumnRule("ID", "bad-id", _id_check("VP")),
            ColumnRule("Block", "bad-id", _BLK),
            ColumnRule("Req", "refs", _REQ),
            ColumnRule("Method", "enum", _enum_check(layout.VP_METHODS)),
            ColumnRule("Coverage goal", "measurable", _measurable_check),
            ColumnRule("Stage", "enum", _enum_check(layout.VP_STAGES)),
        ),
        table_checks=(_unique_ids,),
    ),
    "dft": TableRules(
        "dft",
        required=_ALL["dft"],
        columns=(
            ColumnRule("Blocks", "refs", _blocks_or_all_check),
            ColumnRule("Req", "refs", _REQ_OR_DASH),
        ),
        row_rules=(RowRule("Target", "measurable", _dft_target_check),),
    ),
    "pd": TableRules(
        "pd",
        required=_ALL["pd"],
        columns=(ColumnRule("Basis", "basis", _pd_basis_check),),
    ),
    "cell_count": TableRules(
        "cell_count",
        required=_ALL["cell_count"],
        columns=(
            ColumnRule("Block", "bad-id", _BLK),
            ColumnRule("Flops", "int-min", _int_min_check(0)),
            ColumnRule("Gates (NAND2)", "int-min", _int_min_check(0)),
            ColumnRule("Macros (um2)", "nonnegative", _nonnegative_check),
            ColumnRule("Basis", "basis", _pd_basis_check),
        ),
        table_checks=(_unique_rows("Block"),),
    ),
}

#: Phase 3 rules (Phase 3 contract §4); cross-document rules are the G5 checks'.
_PHASE3_RULES: dict[str, TableRules] = {
    "module": TableRules(
        "module",
        required=_ALL["module"][:-1],
        columns=(
            ColumnRule("Module", "verilog-name", _verilog_name_check),
            ColumnRule("File", "path", _rtl_path_check),
            ColumnRule("Block", "bad-id", _BLK),
            ColumnRule("Target", "enum", _enum_check(layout.MODULE_TARGETS)),
            ColumnRule("Status", "enum", _enum_check(layout.MODULE_STATUSES)),
        ),
        table_checks=(_unique_rows("Module"),),
        row_rules=(
            RowRule("File", "file", _module_file_check),
            RowRule("Status", "note", _note_needed(("Deferred",))),
        ),
    ),
    "ip": TableRules(
        "ip",
        required=_ALL["ip"][:-1],
        columns=(
            ColumnRule("ID", "bad-id", _id_check("IP")),
            ColumnRule("Source", "source", _source_check),
            ColumnRule("License", "license", _license_check),
            ColumnRule("Blocks", "refs", _refs_check(("BLK",))),
        ),
        table_checks=(_unique_ids,),
    ),
    "pin": TableRules(
        "pin",
        required=_ALL["pin"][:-1],
        columns=(
            ColumnRule("Pin", "enum", _enum_check(layout.TT_PINS)),
            ColumnRule("Block", "bad-id", _BLK),
            ColumnRule("Direction", "enum", _enum_check(layout.DIRECTIONS)),
        ),
        table_checks=(_unique_rows("Pin"),),
        row_rules=(RowRule("Direction", "pin-direction", _pin_direction_check),),
    ),
    "cdc_review": TableRules(
        "cdc_review",
        required=_ALL["cdc_review"],
        columns=(
            ColumnRule("Synchronizer", "enum", _enum_check(layout.SYNCHRONIZERS)),
            ColumnRule("Instance", "instance", _instance_check),
            ColumnRule("Status", "enum", _review_status_check),
        ),
        row_rules=(RowRule("To clock", "cdc", _cdc_check),),
    ),
    "waiver": TableRules(
        "waiver",
        required=_ALL["waiver"],
        columns=(
            ColumnRule("ID", "bad-id", _id_check("WAIV")),
            ColumnRule("Tool", "enum", _enum_check(layout.WAIVER_TOOLS)),
            ColumnRule("Location", "location", _location_check),
            ColumnRule("Expiry", "expiry", _expiry_check),
            ColumnRule("Status", "enum", _enum_check(layout.WAIVER_STATUSES)),
        ),
        table_checks=(_unique_ids,),
        row_rules=(RowRule("Approver", "approver", _approver_check),),
    ),
    "dft_impl": TableRules(
        "dft_impl",
        required=("Item", "Approach", "Blocks", "Status"),
        columns=(
            ColumnRule("Implementation", "instance", _instances_check),
            ColumnRule("Blocks", "refs", _blocks_or_all_check),
            ColumnRule("Status", "enum", _enum_check(layout.DFT_IMPL_STATUSES)),
        ),
        row_rules=(
            RowRule("Status", "implementation", _implemented_check),
            RowRule("Status", "note", _note_needed(("Deferred", "Not applicable"))),
        ),
    ),
    "test": TableRules(
        "test",
        required=_ALL["test"],
        columns=(
            ColumnRule("ID", "bad-id", _id_check("TEST")),
            ColumnRule("VP", "refs", _refs_check(("VP",))),
            ColumnRule("Block", "bad-id", _BLK),
            ColumnRule("Kind", "enum", _enum_check(layout.TEST_KINDS)),
            ColumnRule("Status", "enum", _enum_check(layout.TEST_STATUSES)),
        ),
        table_checks=(_unique_ids,),
        row_rules=(RowRule("Test", "test-ref", _test_ref_check),),
    ),
    # Which Numerics ops of a judged block the RTL implements (``golden_compared``
    # matches the rows with the ISA; Target and Status as in the Module table).
    "op_impl": TableRules(
        "op_impl",
        required=_ALL["op_impl"][:-1],
        columns=(
            ColumnRule("Block", "bad-id", _BLK),
            ColumnRule("Target", "enum", _enum_check(layout.MODULE_TARGETS)),
            ColumnRule("Status", "enum", _enum_check(layout.MODULE_STATUSES)),
        ),
        table_checks=(_unique_rows("Op", "Block"),),
        row_rules=(RowRule("Status", "note", _note_needed(("Deferred",))),),
    ),
}

RULES: Mapping[str, TableRules] = MappingProxyType(
    {
        "idea": TableRules(
            "idea",
            required=_ALL["idea"],
            columns=(
                ColumnRule("ID", "bad-id", _id_check("IDEA")),
                ColumnRule("Value", "int-range", _int_range_check(1, 5)),
                ColumnRule("Feasibility", "int-range", _int_range_check(1, 5)),
                ColumnRule("Differentiation", "int-range", _int_range_check(1, 5)),
                ColumnRule("Score", "number", _number_check),
                ColumnRule("Decision", "enum", _enum_check(layout.DECISIONS)),
            ),
            table_checks=(_unique_ids, _has_pursue),
        ),
        "workload": TableRules(
            "workload",
            required=("ID", "Workload", "Model", "Metric", "Target", "Source"),
            columns=(ColumnRule("ID", "bad-id", _id_check("WL")),),
            table_checks=(_unique_ids,),
        ),
        "mrd": TableRules(
            "mrd",
            required=_ALL["mrd"],
            columns=(
                ColumnRule("ID", "bad-id", _id_check("MR")),
                ColumnRule("Priority", "enum", _enum_check(layout.PRIORITIES)),
                ColumnRule("Evidence", "evidence", _evidence_check),
            ),
            table_checks=(_unique_ids,),
        ),
        "competitor": TableRules(
            "competitor",
            required=_ALL["competitor"],
            columns=(
                ColumnRule("ID", "bad-id", _id_check("COMP")),
                ColumnRule("Source", "source", _source_check),
                ColumnRule("Confidence", "enum", _enum_check(layout.CONFIDENCE)),
            ),
            table_checks=(_unique_ids,),
            blank_hint=" (write n/a for an unknown value)",
        ),
        "benchmark": TableRules(
            "benchmark",
            required=tuple(c for c in _ALL["benchmark"] if not c.startswith("Normalized")),
            columns=(
                ColumnRule("ID", "benchmark-id", _benchmark_id_check, "warning"),
                ColumnRule("Confidence", "enum", _enum_check(layout.CONFIDENCE)),
            ),
            table_checks=(_unique_ids,),
            blank_hint=" (write n/a for an unknown value)",
            row_rules=(RowRule("Source", "source", _benchmark_source_check),),
        ),
        "prd": TableRules(
            "prd",
            required=_ALL["prd"],
            columns=(
                ColumnRule("ID", "bad-id", _id_check("PR")),
                ColumnRule("Requirement", "shall", _shall_check),
                ColumnRule("Source", "refs", _refs_check(("MR",))),
                ColumnRule("Priority", "enum", _enum_check(layout.PRIORITIES)),
            ),
            table_checks=(_unique_ids,),
        ),
        "srs": TableRules(
            "srs",
            required=_ALL["srs"],
            columns=(
                ColumnRule("ID", "bad-id", _id_check("REQ")),
                ColumnRule("Title", "title-scope", _title_scope_check, "warning"),
                ColumnRule("Requirement", "shall", _shall_check),
                ColumnRule("Source", "refs", _refs_check(("PR", "MR"))),
                ColumnRule("Owner", "owner", _owner_check),
                ColumnRule("Priority", "enum", _enum_check(layout.PRIORITIES)),
                ColumnRule("Acceptance criterion", "measurable", _measurable_check),
                ColumnRule("Verification", "enum", _enum_check(layout.VERIFICATION)),
                ColumnRule("Status", "enum", _enum_check(layout.REQ_STATUS)),
            ),
            table_checks=(_unique_ids,),
        ),
        "budget": TableRules(
            "budget",
            required=("Block", "Metric", "Budget", "Unit", "Req"),
            columns=(
                ColumnRule("Metric", "metric-scope", _metric_scope_check, "warning"),
                ColumnRule("Req", "refs", _refs_check(("REQ",))),
            ),
        ),
        "power_state": TableRules(
            "power_state",
            required=("State", "Description", "Power", "Unit", "Req"),
            columns=(ColumnRule("Req", "refs", _refs_check(("REQ",))),),
        ),
        "interface": TableRules(
            "interface",
            required=("Interface", "Type", "Purpose", "Req"),
            columns=(ColumnRule("Req", "refs", _refs_check(("REQ",))),),
        ),
        "spec": TableRules(
            "spec",
            required=_ALL["spec"],
            columns=(
                ColumnRule("ID", "bad-id", _id_check("SPEC")),
                ColumnRule("ID", "spec-range", _spec_range_check, "warning"),
                ColumnRule("Category", "enum", _enum_check(layout.SPEC_CATEGORIES)),
                ColumnRule("Req", "refs", _refs_check(("REQ",))),
                ColumnRule("Basis", "basis", _basis_check),
                ColumnRule("Confidence", "enum", _enum_check(layout.CONFIDENCE)),
            ),
            table_checks=(_unique_ids, _spec_has_value),
            blank_hint=" (write — for an empty value)",
        ),
        "risk": TableRules(
            "risk",
            required=_ALL["risk"],
            columns=(
                ColumnRule("ID", "bad-id", _id_check("RISK")),
                ColumnRule("Likelihood", "int-range", _int_range_check(1, 5)),
                ColumnRule("Impact", "int-range", _int_range_check(1, 5)),
                ColumnRule("Status", "enum", _enum_check(layout.RISK_STATUS)),
            ),
            table_checks=(_unique_ids,),
        ),
        **_PHASE2_RULES,
        **_PHASE3_RULES,
    }
)


# --------------------------------------------------------------------------
# Table validation
# --------------------------------------------------------------------------


def _cell_issues(path: str, rules: TableRules, table: Table) -> tuple[Issue, ...]:
    """Apply row-width, placeholder, required and column checks to one table."""
    issues: list[Issue] = []
    width = len(table.header)
    checks: dict[str, list[ColumnRule]] = {}
    for rule in rules.columns:
        checks.setdefault(rule.column, []).append(rule)
    row_checks: dict[str, list[RowRule]] = {}
    for row_rule in rules.row_rules:
        row_checks.setdefault(row_rule.column, []).append(row_rule)
    for row, line, raw_width in zip(table.rows, table.row_lines, table.widths, strict=True):
        if raw_width != width:
            message = f"row has {raw_width} cells, header has {width} (escape literal pipes as \\|)"
            issues.append(Issue(path, line, "row-width", message))
        if any(is_example(cell) for cell in row):
            issues.append(_example_issue(path, row, line))
        cells = dict(zip(table.header, row, strict=True))
        for column, cell in zip(table.header, row, strict=True):
            if is_placeholder(cell):
                message = f"{column}: placeholder '{cell}' is not allowed in a machine table"
                issues.append(Issue(path, line, "placeholder", message))
            elif _is_blank(cell):
                if column in rules.required:
                    message = f"{column} must not be blank{rules.blank_hint}"
                    issues.append(Issue(path, line, "required", message))
            else:
                found = [(r.rule, r.check(cell), r.severity) for r in checks.get(column, ())]
                found += [
                    (r.rule, r.check(cell, cells), r.severity) for r in row_checks.get(column, ())
                ]
                issues.extend(
                    Issue(path, line, rule, f"{column}: {message}", severity)
                    for rule, message, severity in found
                    if message
                )
    return tuple(issues)


def _validate_kind(path: str, kind: str, found: tuple[Table, ...]) -> tuple[Issue, ...]:
    """Validate every table of one kind found in a document."""
    rules = RULES[kind]
    issues = [issue for table in found for issue in _cell_issues(path, rules, table)]
    issues.extend(issue for check in rules.table_checks for issue in check(path, found))
    return tuple(issues)


def _scorecard_issues(path: str, table: Table) -> tuple[Issue, ...]:
    """Validate one scorecard table: product columns, weights and scores."""
    issues: list[Issue] = []
    products = table.header[2:]
    for column in products:
        if column != layout.OURS and not ids.is_id("COMP", column):
            message = f"column '{column}' must be a COMP- ID or {layout.OURS}"
            issues.append(Issue(path, table.start_line, "scorecard-column", message))
    if layout.OURS not in products:
        message = f"add an {layout.OURS} column for the target product"
        issues.append(Issue(path, table.start_line, "missing-ours", message))
    weights: list[float] = []
    for row, line in zip(table.rows, table.row_lines, strict=True):
        weight = parse_number(row[1])
        if weight is None or weight < 0:
            message = f"Weight '{row[1]}' must be a decimal >= 0"
            issues.append(Issue(path, line, "number", message))
        if weight is not None:
            weights.append(weight)
        for column, cell in zip(products, row[2:], strict=True):
            score = parse_number(cell)
            if score is None or not 0 <= score <= 10:
                message = f"{column}: score '{cell}' must be a number 0-10"
                issues.append(Issue(path, line, "score-range", message))
    if weights and not weights_sum_ok(weights):
        message = f"weights sum to {sum(weights):.3f}; they must sum to 1.00 ± 0.01"
        issues.append(Issue(path, table.start_line, "weights-sum", message))
    return tuple(issues)


def _missing(path: str, kind: str) -> Issue:
    """Build the issue for an expected machine table that is absent."""
    header = " | ".join(layout.HEADERS.get(kind) or layout.PREFIX_KINDS[kind])
    return Issue(path, 0, "missing-table", f"no {kind} table with header | {header} |")


def _empty(path: str, kind: str, table: Table) -> Issue:
    """Build the issue for a machine table without body rows."""
    return Issue(path, table.start_line, "empty-table", f"the {kind} table has no rows")


def validate_scorecard(path: str, text: str) -> tuple[Issue, ...]:
    """Validate every scorecard table in a document.

    Args:
        path: Project-relative path, used in issues.
        text: Document text.

    Returns:
        The issues; ``missing-table`` when there is no scorecard table.
    """
    found = find_tables_by_prefix(text, layout.SCORECARD_PREFIX)
    if not found:
        return (_missing(path, "scorecard"),)
    issues: list[Issue] = []
    for table in found:
        issues.extend(_cell_issues(path, TableRules("scorecard", table.header), table))
        issues.extend(_scorecard_issues(path, table) if table.rows else ())
        issues.extend((_empty(path, "scorecard", table),) if not table.rows else ())
    return tuple(issues)


def _selection_issues(path: str, table: Table) -> tuple[Issue, ...]:
    """Validate one selection matrix: candidate columns, weights and scores."""
    issues: list[Issue] = []
    size = len(layout.SELECTION_PREFIX)
    seen: set[str] = set()
    for column in table.header[size:]:
        if not ids.is_id("CAND", column) or column in seen:
            message = f"column '{column}' must be a CAND- ID, used once"
            issues.append(Issue(path, table.start_line, "selection-column", message))
        seen.add(column)
    # As in selection_matrix.py: a negative weight is an error and still counts in the sum.
    weights: list[float] = []
    for row, line in zip(table.rows, table.row_lines, strict=True):
        weight = parse_value(row[1])
        if weight is None or weight < 0:
            issues.append(Issue(path, line, "number", f"Weight '{row[1]}' must be a decimal >= 0"))
        if weight is not None:
            weights.append(weight)
        for column, cell in zip(table.header[size:], row[size:], strict=True):
            score = parse_value(cell)
            if score is None or not 0 <= score <= 10:
                message = f"{column}: score '{cell}' must be a number 0-10"
                issues.append(Issue(path, line, "score-range", message))
    if not weights_sum_ok(weights):
        message = f"weights sum to {sum(weights):.3f}; they must sum to 1.00 ± 0.01"
        issues.append(Issue(path, table.start_line, "weights-sum", message))
    return tuple(issues)


def validate_selection(path: str, text: str) -> tuple[Issue, ...]:
    """Validate every selection matrix in a document (Phase 2 contract §4.1).

    Args:
        path: Project-relative path, used in issues.
        text: Document text.

    Returns:
        The issues; ``missing-table`` when there is no selection matrix.
    """
    found = find_tables_by_prefix(text, layout.SELECTION_PREFIX)
    if not found:
        return (_missing(path, "selection"),)
    rules = (ColumnRule("Req", "refs", _refs_check(("REQ",))),)
    issues: list[Issue] = []
    for table in found:
        issues.extend(_cell_issues(path, TableRules("selection", table.header, rules), table))
        issues.extend(_selection_issues(path, table) if table.rows else ())
        issues.extend((_empty(path, "selection", table),) if not table.rows else ())
    return tuple(issues)


def selection_totals(text: str) -> dict[str, float]:
    """Return each candidate's weighted total from the selection matrix.

    Args:
        text: Document text.

    Returns:
        Column name to the sum of weight x score over the rows divided by the
        sum of the weights, so a total stays on the 0-10 scale (the rule of
        ``skills/architecture-selection/scripts/selection_matrix.py``). A weight
        or score that is not a number, and a negative weight, count as 0; with
        no positive weight every total is 0. Empty when there is no matrix.
    """
    size = len(layout.SELECTION_PREFIX)
    sums: dict[str, float] = {}
    total_weight = 0.0
    for table in find_tables_by_prefix(text, layout.SELECTION_PREFIX):
        for column in table.header[size:]:
            sums.setdefault(column, 0.0)
        for row in table.rows:
            weight = max(parse_value(row[1]) or 0.0, 0.0)
            total_weight += weight
            for column, cell in zip(table.header[size:], row[size:], strict=True):
                sums[column] += weight * (parse_value(cell) or 0.0)
    if total_weight <= 0:
        return dict.fromkeys(sums, 0.0)
    return {column: value / total_weight for column, value in sums.items()}


_PREFIX_VALIDATORS: Mapping[str, Callable[[str, str], tuple[Issue, ...]]] = MappingProxyType(
    {"scorecard": validate_scorecard, "selection": validate_selection}
)


def expected_kind(path: str) -> str | None:
    """Return the (first) machine-table kind expected at a project path.

    Args:
        path: Project-relative path.

    Returns:
        The table kind, or None for files without a machine table.
    """
    artifact = layout.artifact_for(path)
    return artifact.table if artifact else None


def expected_kinds(path: str) -> tuple[str, ...]:
    """Return every machine-table kind expected at a project path.

    Args:
        path: Project-relative path.

    Returns:
        The kinds (several for multi-table documents such as the architecture
        spec); empty for files without a machine table.
    """
    artifact = layout.artifact_for(path)
    return artifact.table_kinds if artifact else ()


def validate_tables(path: str, text: str) -> tuple[Issue, ...]:
    """Validate the machine tables of one document.

    Every known machine table found by its exact header is validated. When the
    path is a registered artifact, its expected tables must also be present and
    non-empty; tables found by a header prefix (the scorecard and the selection
    matrix) are validated only in the document that expects them.

    Args:
        path: Project-relative path; decides which tables are expected.
        text: Document text.

    Returns:
        All issues, in kind order.
    """
    expected = expected_kinds(path)
    if expected == ("scorecard",):
        return validate_scorecard(path, text)
    issues: list[Issue] = [
        issue
        for kind in expected
        if kind in _PREFIX_VALIDATORS
        for issue in _PREFIX_VALIDATORS[kind](path, text)
    ]
    for kind, header in layout.HEADERS.items():
        found = find_tables(text, header)
        if not found:
            issues.extend((_missing(path, kind),) if kind in expected else ())
            continue
        issues.extend(_empty(path, kind, t) for t in found if not t.rows and kind in expected)
        if any(t.rows for t in found):
            issues.extend(_validate_kind(path, kind, found))
    return tuple(issues)


# --------------------------------------------------------------------------
# Document-level rules
# --------------------------------------------------------------------------


def _section_lines(text: str, title: str) -> tuple[str, ...] | None:
    """Return the lines of the level-2 section ``## <title>``, or None if absent."""
    lines = mask_ignored_lines(text)
    start = None
    for index, line in enumerate(lines):
        heading = _HEADING.match(line)
        if start is None:
            if heading and len(heading.group(1)) == 2 and heading.group(2) == title:
                start = index + 1
        elif heading and len(heading.group(1)) <= 2:
            return lines[start:index]
    return None if start is None else lines[start:]


def section_text(text: str, title: str) -> str | None:
    """Return the body of the level-2 section ``## <title>``.

    Args:
        text: Document text.
        title: Exact heading text after ``## ``.

    Returns:
        The lines up to the next level-1 or level-2 heading (code blocks and
        HTML comments blanked), joined by newlines; None when the section is
        absent.
    """
    lines = _section_lines(text, title)
    return None if lines is None else "\n".join(lines)


def has_section(text: str, title: str) -> bool:
    """Return True when the document has a ``## <title>`` heading.

    Args:
        text: Document text.
        title: Exact heading text after ``## ``.

    Returns:
        Whether the section exists.
    """
    return _section_lines(text, title) is not None


def differentiator_count(text: str) -> int:
    """Count the differentiators listed under ``## Differentiators``.

    A differentiator is a top-level bullet or numbered item of the section
    (nested items are details of the one above). Items that start with
    "Dropped" (emphasis and case ignored), such as "**Dropped from S1:** ...",
    record a claim that was given up and do not count.

    Args:
        text: MRD text.

    Returns:
        Number of differentiators in the section; 0 if absent.
    """
    section = _section_lines(text, "Differentiators") or ()
    items = (match.group(1) for match in map(_TOP_BULLET.match, section) if match)
    return sum(1 for item in items if not _DROPPED.match(item))


def _plain(text: str) -> str:
    """Strip Markdown emphasis and table pipes from a header-block value."""
    return text.replace("*", "").replace("|", " ").strip().strip("_").strip()


def _spec_header_issues(path: str, text: str) -> tuple[Issue, ...]:
    """Check the spec-sheet header block: product, revision, date and status."""
    first = find_tables(text, layout.HEADERS["spec"])
    limit = first[0].start_line - 1 if first else None
    block = mask_ignored_lines(text)[:limit]
    issues: list[Issue] = []
    for key in _SPEC_HEADER_KEYS:
        pattern = re.compile(rf"^[\s>*_|-]*{key}[\s*_]*[:|]\s*(.+)$", re.IGNORECASE)
        values = [m.group(1) for m in map(pattern.match, block) if m]
        if not values:
            message = f"header block must name the {key.lower()} (for example '**{key}:** ...')"
            issues.append(Issue(path, 1, "spec-header", message))
        elif key == "Status" and not _plain(values[0]).lower().startswith("target"):
            message = f"status '{_plain(values[0])}' must start with 'Target' (not 'Datasheet')"
            issues.append(Issue(path, 1, "spec-status", message))
    return tuple(issues)


def document_issues(path: str, text: str) -> tuple[Issue, ...]:
    """Return document-level issues that are not about table cells.

    Args:
        path: Project-relative path; decides which rules apply.
        text: Document text.

    Returns:
        Issues for the MRD differentiators, scorecard totals section,
        spec-sheet header block and PPA budget tree.
    """
    kind = expected_kind(path)
    if kind == "mrd" and differentiator_count(text) < 3:
        message = "add '## Differentiators' with at least three bullet points"
        return (Issue(path, 0, "differentiators", message),)
    if kind == "scorecard" and not has_section(text, "Weighted totals"):
        return (Issue(path, 0, "weighted-totals", "add a '## Weighted totals' section"),)
    if kind == "spec":
        return _spec_header_issues(path, text)
    if kind == "budget":
        return tuple(
            Issue(path, 0, "budget", message)
            for message in budget.violations(budget.rows_from_text(text))
        )
    if kind == "selection":
        return _selection_document_issues(path, text)
    return ()


def _selection_document_issues(path: str, text: str) -> tuple[Issue, ...]:
    """Check the selection document: totals section, one column per candidate, totals."""
    issues: list[Issue] = []
    if not has_section(text, "Weighted totals"):
        issues.append(Issue(path, 0, "weighted-totals", "add a '## Weighted totals' section"))
    totals = selection_totals(text)
    candidates = {
        row["ID"]: row for row, _ in _records(find_tables(text, layout.HEADERS["candidate"]))
    }
    if totals and candidates:
        missing = sorted(set(candidates) - set(totals))
        unknown = sorted(c for c in totals if ids.is_id("CAND", c) and c not in candidates)
        if missing or unknown:
            parts = [f"not scored: {', '.join(missing)}"] if missing else []
            parts += [f"not in the Candidate table: {', '.join(unknown)}"] if unknown else []
            issues.append(Issue(path, 0, "selection-columns", "; ".join(parts)))
        for cid, row in candidates.items():
            score = parse_value(row["Score"])
            off = score is not None and abs(score - totals.get(cid, score)) > SCORE_TOLERANCE + 1e-9
            if off:
                message = (
                    f"{cid} Score {row['Score']} must equal its weighted total {totals[cid]:.2f}"
                )
                issues.append(Issue(path, 0, "selection-total", message))
        issues += _best_selected(path, totals, candidates)
    return tuple(issues)


def _best_selected(
    path: str, totals: Mapping[str, float], candidates: Mapping[str, Mapping[str, str]]
) -> list[Issue]:
    """Require the one Selected candidate to have the highest weighted total (ties allowed)."""
    chosen = [cid for cid, row in candidates.items() if row["Decision"] == "Selected"]
    if len(chosen) != 1:
        return []
    best = max(totals.values())
    if totals.get(chosen[0], -1.0) >= best - 1e-9:
        return []
    leader = next(cid for cid, value in totals.items() if value == best)
    message = f"{chosen[0]} is Selected but {leader} has a higher weighted total"
    return [Issue(path, 0, "selected", message)]


def validate_document(path: str, text: str) -> tuple[Issue, ...]:
    """Validate machine tables and document-level rules of one document.

    Args:
        path: Project-relative path.
        text: Document text.

    Returns:
        All issues.
    """
    return validate_tables(path, text) + document_issues(path, text)


def versioning_issues(path: str, text: str) -> tuple[Issue, ...]:
    """Report control-table and revision-history problems as warnings.

    ``npu-trace validate`` adds them for the versioned documents of a layout-2
    project; the ``docs_versioned`` gate check makes them errors at the gate.

    Args:
        path: Project-relative path.
        text: Document text.

    Returns:
        One ``versioning`` warning per problem.
    """
    return tuple(
        Issue(path, 1, "versioning", message, "warning")
        for message in versioning.problems(path, text)
    )


def placeholder_issues(path: str, text: str) -> tuple[Issue, ...]:
    """Find placeholders anywhere in a document outside code and comments.

    Args:
        path: Project-relative path, used in issues.
        text: Document text.

    Returns:
        One issue per line holding a placeholder (see :func:`is_placeholder`),
        a template example marker (``EXAMPLE``, ``(example ...)``) or a table
        cell that is a lone ``?``.
    """
    issues = []
    for number, line in enumerate(mask_ignored_lines(text), start=1):
        cells = line.split("|") if "|" in line else ()
        parts = cells or (line,)
        marked = any(_PLACEHOLDER.search(unquoted(part)) for part in parts)
        if marked or _EXAMPLE.search(line) or any(cell.strip() == "?" for cell in cells):
            issues.append(Issue(path, number, "placeholder", f"placeholder in: {line.strip()}"))
    return tuple(issues)


def _is_machine_header(header: tuple[str, ...]) -> bool:
    """Return True for a known machine-table header (scorecard and selection by prefix)."""
    prefixes = layout.PREFIX_KINDS.values()
    return header in layout.HEADERS.values() or any(header[: len(p)] == p for p in prefixes)


def example_row_issues(path: str, text: str) -> tuple[Issue, ...]:
    """Find template example rows left in any machine table of a document.

    Args:
        path: Project-relative path, used in issues.
        text: Document text.

    Returns:
        One ``example-row`` issue per machine-table row with a cell that
        contains the whole word ``example``.
    """
    return tuple(
        _example_issue(path, row, line)
        for table in iter_tables(text)
        if _is_machine_header(table.header)
        for row, line in zip(table.rows, table.row_lines, strict=True)
        if any(is_example(cell) for cell in row)
    )


def cross_document_issues(docs: Mapping[str, str]) -> tuple[Issue, ...]:
    """Return warnings that need two documents at once.

    Today: every ``COMP-`` column of the scorecard should name a competitor
    that the competitor list (``competitors.md`` of the same layout) defines.

    Args:
        docs: Project-relative path to text, for the documents available.

    Returns:
        Warning issues; empty when a needed document is absent.
    """
    scorecard_path = next((p for p in docs if layout.key_of(p) == "scorecard"), None)
    competitors_path = next((p for p in docs if layout.key_of(p) == "competitors"), None)
    if scorecard_path is None or competitors_path is None:
        return ()
    header = layout.HEADERS["competitor"]
    known = {row[0] for table in find_tables(docs[competitors_path], header) for row in table.rows}
    return tuple(
        Issue(
            scorecard_path,
            table.start_line,
            "scorecard-unknown-comp",
            f"column '{column}' is not a competitor ID in {competitors_path}",
            "warning",
        )
        for table in find_tables_by_prefix(docs[scorecard_path], layout.SCORECARD_PREFIX)
        for column in table.header[2:]
        if column.startswith("COMP-") and column not in known
    )


def errors(issues: Iterable[Issue]) -> tuple[Issue, ...]:
    """Keep only error-severity issues.

    Args:
        issues: Any issues.

    Returns:
        The errors.
    """
    return tuple(issue for issue in issues if issue.severity == "error")
