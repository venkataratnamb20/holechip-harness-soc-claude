"""Validation rules for the Phase 1 machine tables (contract section 4).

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
  ``budget`` (PPA budget tree, see :mod:`npu_harness.budget`).
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from npu_harness import budget, ids, layout, versioning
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
    """Check that the owner is a Phase 1 subagent."""
    if cell in layout.PHASE1_AGENTS:
        return None
    return f"owner '{cell}' must be a subagent: {', '.join(layout.PHASE1_AGENTS)}"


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


# --------------------------------------------------------------------------
# Rule table
# --------------------------------------------------------------------------

_ALL = layout.HEADERS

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
    header = " | ".join(layout.HEADERS.get(kind, layout.SCORECARD_PREFIX))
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


def expected_kind(path: str) -> str | None:
    """Return the machine-table kind expected at a project path.

    Args:
        path: Project-relative path.

    Returns:
        The table kind, or None for files without a machine table.
    """
    artifact = layout.artifact_for(path)
    return artifact.table if artifact else None


def validate_tables(path: str, text: str) -> tuple[Issue, ...]:
    """Validate the machine tables of one document.

    Every known machine table found by its exact header is validated. When the
    path is a registered artifact, its expected table must also be present and
    non-empty.

    Args:
        path: Project-relative path; decides which table is expected.
        text: Document text.

    Returns:
        All issues, in kind order.
    """
    expected = expected_kind(path)
    if expected == "scorecard":
        return validate_scorecard(path, text)
    issues: list[Issue] = []
    for kind, header in layout.HEADERS.items():
        found = find_tables(text, header)
        if not found:
            issues.extend((_missing(path, kind),) if kind == expected else ())
            continue
        issues.extend(_empty(path, kind, t) for t in found if not t.rows and kind == expected)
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
    return ()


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
    """Return True for a known machine-table header (scorecard by prefix)."""
    prefix = layout.SCORECARD_PREFIX
    return header in layout.HEADERS.values() or header[: len(prefix)] == prefix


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
