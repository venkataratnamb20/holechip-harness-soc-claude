#!/usr/bin/env python3
"""Weighted competitor scorecard: validate, total, rank, gap and position.

Reads the Scorecard machine table of ``docs/product-research/competition/scorecard.md``
(contract section 4: ``| Criterion | Weight | <COMP- IDs...> | OURS |``) and:

* checks that weights are non-negative and sum to 1.00 +/- 0.01, that scores
  are 0-10 and that product columns are ``COMP-`` IDs plus ``OURS``;
* computes each product's raw weighted total (sum of weight x score, 0-10);
* multiplies it by an evidence-confidence multiplier (default High 1.00,
  Medium 0.85, Low 0.70; configurable) and ranks by the adjusted total;
* re-totals under the segment weight profiles in the same file; only the
  project's own profile column (``--profile`` or ``profile`` in
  ``.npu/state.json``) is required, other incomplete columns are skipped;
* writes ``## Weighted totals`` with every number inside a table and the
  method sentence tagged with the multiplier assumption's ``[A#]``;
* in ``check``, flags template sample or placeholder text left in the file;
* builds the KPI gap table against ``OURS`` and the candidate differentiators;
  on a tied best score it names a competitor whose ``## Score basis`` cell
  holds a published value rather than a neutral score for a missing one;
* emits a Mermaid ``quadrantChart`` positioning matrix for two criteria, with
  a lower-is-better axis (power, latency, price) labelled from high to low.

Optional tables read from the same file (none is a contract machine table):

* ``| Product | Confidence | Basis |`` evidence confidence per product;
* ``| Confidence | Multiplier |`` overrides of the default multipliers;
* ``| Criterion | Edge weight | Client weight | ... |`` segment profiles.

Standard library only (Python >= 3.11). Pure functions do the work; ``main``
and the ``_read``/``_write`` helpers are the only I/O.

Example:
    python3 scorecard.py check docs/product-research/competition/scorecard.md
    python3 scorecard.py totals docs/product-research/competition/scorecard.md \
        --competitors docs/product-research/competition/competitors.md --write
    python3 scorecard.py gaps docs/product-research/competition/scorecard.md
    python3 scorecard.py quadrant docs/product-research/competition/scorecard.md --x Energy --y LLM
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from types import MappingProxyType

#: Default evidence-confidence multipliers; a project may override them.
DEFAULT_MULTIPLIERS: Mapping[str, float] = MappingProxyType(
    {"High": 1.0, "Medium": 0.85, "Low": 0.7}
)
#: Confidence levels allowed by the Phase 1 contract.
LEVELS: tuple[str, ...] = ("High", "Medium", "Low")
#: A target is an estimate until a model or silicon backs it.
DEFAULT_OURS_CONFIDENCE = "Low"
#: Allowed deviation of the weight sum from 1.00 (contract section 4).
WEIGHT_TOLERANCE = 0.01
#: Score scale bounds (contract section 4).
SCORE_MIN, SCORE_MAX = 0.0, 10.0
#: Default lead or lag, in score points, that separates Lead/Gap from Parity.
DEFAULT_BAND = 1.0
OURS = "OURS"
TOTALS_HEADING = "## Weighted totals"
#: Project profiles (``npu-state show --json``); each may have a weight column.
PROFILES: tuple[str, ...] = ("edge", "client", "datacenter", "embedded")

SCORECARD_PREFIX = ("Criterion", "Weight")
EVIDENCE_PREFIX = ("Product", "Confidence")
MULTIPLIER_HEADER = ("Confidence", "Multiplier")
MVP_HEADER = ("Criterion", "MVP scaled", "Normalised basis")
#: Criteria an automotive ADAS scorecard must name (ISO 26262 ASIL, AEC-Q100 grade).
AUTOMOTIVE_TERMS: tuple[str, ...] = ("ASIL", "AEC-Q100")
COMPETITOR_HEADER = (
    "ID",
    "Vendor",
    "Product",
    "Segment",
    "Process",
    "Peak TOPS",
    "Precision",
    "Power (W)",
    "TOPS/W",
    "Memory",
    "Interfaces",
    "Software",
    "Source",
    "Confidence",
)
PROFILE_SUFFIX = " weight"

_COMP_ID = re.compile(r"^COMP-[a-z0-9]+(?:-[a-z0-9]+)*$")
_NUMBER = re.compile(r"^\s*([+-]?\d+(?:\.\d+)?)\s*((?:\[[SA]\d+\][,\s]*)*)$")
_ALIGN = re.compile(r"^:?-+:?$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_HEADING = re.compile(r"^(#{1,6})\s")
_UNSAFE_LABEL = re.compile(r"[^A-Za-z0-9 _./-]")
_SAMPLE_MARK = re.compile(r"\(\s*EXAMPLE\s*\)|\bEXAMPLE\s*:?")
#: Template sample and placeholder markers that must not survive into a project file.
#: Upper-case EXAMPLE only (as in lib/npu_harness/validators.py): lower-case
#: "(example)" is prose, such as an author cell "product owner (example)".
_MARKERS = (
    re.compile(r"(?<![\w])EXAMPLE(?![\w])"),
    re.compile(r"\(placeholder\)", re.IGNORECASE),
    re.compile(r"\{\{"),
    re.compile(r"<[A-Za-z][^<>\n]*>"),
)
_ASSUMPTION_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s*\[(A\d+)\]\s*(.*)$")
#: Score-basis wording that marks a neutral score for a value nobody published.
_UNPUBLISHED = re.compile(
    r"\b(?:neutral|not published|unpublished|no published|no figure|not stated|not disclosed)\b",
    re.IGNORECASE,
)
BASIS_HEADING = "## Score basis"

Row = tuple[str, ...]
RawTable = tuple[Row, tuple[Row, ...]]


class ScorecardError(ValueError):
    """Raised when a scorecard, table or argument cannot be used."""


@dataclass(frozen=True)
class Criterion:
    """One scorecard row.

    Attributes:
        name: Criterion text from the first column.
        weight: Weight as a decimal (the column should sum to 1.00).
        scores: One 0-10 score per product, in the scorecard's product order.
    """

    name: str
    weight: float
    scores: tuple[float, ...]


@dataclass(frozen=True)
class Scorecard:
    """A parsed Scorecard machine table.

    Attributes:
        products: Product column headers (``COMP-`` IDs and ``OURS``).
        criteria: Criterion rows in document order.
    """

    products: tuple[str, ...]
    criteria: tuple[Criterion, ...]


@dataclass(frozen=True)
class Total:
    """One product's totals.

    Attributes:
        product: Product column header.
        raw: Sum of weight x score (0-10 when weights sum to 1).
        confidence: Evidence confidence level (``High``, ``Medium``, ``Low``).
        multiplier: Multiplier applied for that confidence.
        adjusted: ``raw * multiplier``.
    """

    product: str
    raw: float
    confidence: str
    multiplier: float
    adjusted: float


@dataclass(frozen=True)
class Gap:
    """OURS against the best competitor on one criterion.

    Attributes:
        criterion: Criterion name.
        weight: Criterion weight.
        ours: OURS score.
        best_product: Competitor with the highest score; on ties, the first
            whose score rests on a published value, else the first.
        best: That competitor's score.
        gap: ``ours - best``; positive means OURS leads.
        verdict: ``Lead``, ``Parity`` or ``Gap``.
        best_unpublished: Whether the best score is a neutral score for a
            value the competitor did not publish.
    """

    criterion: str
    weight: float
    ours: float
    best_product: str
    best: float
    gap: float
    verdict: str
    best_unpublished: bool = False


# --- Markdown tables -----------------------------------------------------------


def split_row(line: str) -> Row:
    """Split one pipe-table row into trimmed cells.

    Args:
        line: A Markdown table row, with or without outer pipes.

    Returns:
        The cells, with escaped pipes turned into literal pipes.
    """
    body = line.strip()
    # Protect escaped pipes, split on the rest, then restore them.
    cells = body.replace("\\|", "\x00").split("|")
    if body.startswith("|"):
        cells = cells[1:]
    if body.endswith("|") and cells:
        cells = cells[:-1]
    return tuple(cell.replace("\x00", "|").strip() for cell in cells)


def _masked_lines(text: str) -> tuple[str, ...]:
    """Return the lines of ``text`` with fenced code and HTML comments blanked.

    Args:
        text: A Markdown document.

    Returns:
        One entry per line; ignored lines become empty strings so line
        numbers are preserved.
    """
    masked: list[str] = []
    fence: str | None = None
    in_comment = False
    for line in text.splitlines():
        if fence is not None:
            stripped = line.strip()
            if stripped.startswith(fence) and set(stripped) == {fence[0]}:
                fence = None
            masked.append("")
        elif in_comment:
            in_comment = "-->" not in line
            masked.append("")
        elif opening := _FENCE.match(line):
            fence = opening.group(1)
            masked.append("")
        elif line.lstrip().startswith("<!--"):
            in_comment = "-->" not in line.split("<!--", 1)[1]
            masked.append("")
        else:
            masked.append(line)
    return tuple(masked)


def iter_tables(text: str) -> tuple[RawTable, ...]:
    """Find every pipe table outside code fences and HTML comments.

    Args:
        text: A Markdown document.

    Returns:
        ``(header, rows)`` pairs in document order; each row is padded or
        truncated to the header width.
    """
    lines = _masked_lines(text)
    found: list[RawTable] = []
    index = 0
    while index < len(lines) - 1:
        if "|" not in lines[index]:
            index += 1
            continue
        header = split_row(lines[index])
        delimiter = split_row(lines[index + 1])
        if len(delimiter) != len(header) or not all(_ALIGN.match(c) for c in delimiter):
            index += 1
            continue
        rows: list[Row] = []
        cursor = index + 2
        while cursor < len(lines) and lines[cursor].strip() and "|" in lines[cursor]:
            cells = split_row(lines[cursor])
            rows.append((cells + ("",) * len(header))[: len(header)])
            cursor += 1
        found.append((header, tuple(rows)))
        index = cursor
    return tuple(found)


def _tables_with_prefix(text: str, prefix: Row) -> tuple[RawTable, ...]:
    """Return the tables whose header starts with ``prefix``."""
    return tuple(t for t in iter_tables(text) if t[0][: len(prefix)] == prefix)


def parse_number(cell: str) -> float:
    """Parse a numeric cell, allowing trailing evidence tags such as ``[A1]``.

    Args:
        cell: Cell text, for example ``"0.20"`` or ``"7 [S2]"``.

    Returns:
        The number.

    Raises:
        ScorecardError: When the cell is not a finite number.
    """
    match = _NUMBER.match(cell)
    if not match:
        raise ScorecardError(f"not a number: {cell!r}")
    return float(match.group(1))


def _number_in(cell: str, what: str) -> float:
    """Parse ``cell`` and name ``what`` in the error message."""
    try:
        return parse_number(cell)
    except ScorecardError as error:
        raise ScorecardError(f"{what}: {error}") from None


# --- Parsing the scorecard and its side tables ---------------------------------


def parse_scorecard(text: str) -> Scorecard:
    """Parse the Scorecard machine table(s) of a document.

    Tables with an identical header are concatenated (contract section 4);
    a second scorecard table with different product columns is an error,
    because one file holds one product set. Segment views belong in the
    weight-profile table instead.

    Args:
        text: The scorecard Markdown document.

    Returns:
        The parsed scorecard.

    Raises:
        ScorecardError: When no table is found, product columns differ
            between tables, or a weight or score is not a number.
    """
    tables = _tables_with_prefix(text, SCORECARD_PREFIX)
    if not tables:
        raise ScorecardError("no Scorecard table (header starts | Criterion | Weight |)")
    header = tables[0][0]
    if any(other != header for other, _ in tables[1:]):
        raise ScorecardError("Scorecard tables have different product columns")
    products = header[2:]
    criteria = tuple(
        Criterion(
            name=row[0],
            weight=_number_in(row[1], f"Weight of {row[0]!r}"),
            scores=tuple(
                _number_in(cell, f"score of {product} on {row[0]!r}")
                for product, cell in zip(products, row[2:], strict=True)
            ),
        )
        for _, rows in tables
        for row in rows
    )
    return Scorecard(products, criteria)


def parse_confidence(text: str) -> dict[str, str]:
    """Read the ``| Product | Confidence | ... |`` evidence table.

    Args:
        text: The scorecard document.

    Returns:
        Product header to confidence level.

    Raises:
        ScorecardError: When a confidence is not High, Medium or Low.
    """
    found: dict[str, str] = {}
    for _, rows in _tables_with_prefix(text, EVIDENCE_PREFIX):
        for row in rows:
            if row[1] not in LEVELS:
                raise ScorecardError(f"confidence of {row[0]} must be one of {LEVELS}")
            found[row[0]] = row[1]
    return found


def competitor_confidence(text: str) -> dict[str, str]:
    """Read ID -> Confidence from the Competitor table of ``competitors.md``.

    Args:
        text: The competitors document.

    Returns:
        ``COMP-`` ID to confidence level, for rows with a valid level.
    """
    return {
        row[0]: row[13]
        for header, rows in iter_tables(text)
        if header == COMPETITOR_HEADER
        for row in rows
        if row[13] in LEVELS
    }


def parse_multiplier_arg(spec: str) -> dict[str, float]:
    """Parse ``"High=1,Medium=0.85,Low=0.7"`` (any subset).

    Args:
        spec: Comma-separated ``Level=value`` pairs.

    Returns:
        The multipliers given.

    Raises:
        ScorecardError: On a malformed pair, unknown level or a value outside
            (0, 1].
    """
    pairs: dict[str, float] = {}
    for item in filter(None, (part.strip() for part in spec.split(","))):
        level, sep, value = item.partition("=")
        if not sep:
            raise ScorecardError(f"multiplier {item!r} must look like Level=value")
        pairs[level.strip()] = parse_number(value)
    return _checked_multipliers(pairs)


def _checked_multipliers(pairs: Mapping[str, float]) -> dict[str, float]:
    """Reject unknown levels and values outside (0, 1]."""
    for level, value in pairs.items():
        if level not in LEVELS:
            raise ScorecardError(f"unknown confidence level {level!r}")
        if not 0 < value <= 1:
            raise ScorecardError(f"multiplier for {level} must be in (0, 1], got {value}")
    return dict(pairs)


def parse_multipliers(text: str) -> dict[str, float]:
    """Return the defaults merged with any ``| Confidence | Multiplier |`` table.

    Args:
        text: The scorecard document.

    Returns:
        A multiplier for every level.

    Raises:
        ScorecardError: On an unknown level or a value outside (0, 1].
    """
    table = {
        row[0]: parse_number(row[1])
        for header, rows in iter_tables(text)
        if header == MULTIPLIER_HEADER
        for row in rows
    }
    return {**DEFAULT_MULTIPLIERS, **_checked_multipliers(table)}


def criterion_key(name: str) -> str:
    """Return a matching key for a criterion name.

    Template sample markers (``(EXAMPLE)``, ``EXAMPLE:``), case and repeated
    spaces are ignored, so a profile row ``Perf`` matches ``Perf (EXAMPLE)``.

    Args:
        name: Criterion text.

    Returns:
        The normalised key.
    """
    return " ".join(_SAMPLE_MARK.sub(" ", name).split()).casefold()


def parse_profiles(text: str) -> dict[str, dict[str, float]]:
    """Read segment weight profiles: ``| Criterion | Edge weight | ... |``.

    Cells that are not numbers (``n/a``, blank) are skipped, so a project may
    fill only the column of its own profile.

    Args:
        text: The scorecard document.

    Returns:
        Profile name (header without `` weight``) to criterion key -> weight.
    """
    profiles: dict[str, dict[str, float]] = {}
    for header, rows in iter_tables(text):
        if header[0] != "Criterion" or len(header) < 2:
            continue
        if not all(cell.endswith(PROFILE_SUFFIX) for cell in header[1:]):
            continue
        for column, cell in enumerate(header[1:], start=1):
            weights = profiles.setdefault(cell[: -len(PROFILE_SUFFIX)], {})
            for row in rows:
                if _NUMBER.match(row[column]):
                    weights[criterion_key(row[0])] = parse_number(row[column])
    return profiles


def with_profile(card: Scorecard, weights: Mapping[str, float]) -> Scorecard:
    """Return ``card`` re-weighted with a segment profile.

    Args:
        card: The scorecard.
        weights: Criterion key (see :func:`criterion_key`) to weight; plain
            names are accepted and normalised.

    Returns:
        A new scorecard with the profile's weights.

    Raises:
        ScorecardError: When the profile lacks a criterion of the card.
    """
    keyed = {criterion_key(name): weight for name, weight in weights.items()}
    missing = [c.name for c in card.criteria if criterion_key(c.name) not in keyed]
    if missing:
        raise ScorecardError(f"profile has no weight for: {', '.join(missing)}")
    return replace(
        card,
        criteria=tuple(replace(c, weight=keyed[criterion_key(c.name)]) for c in card.criteria),
    )


def template_markers(text: str) -> tuple[int, ...]:
    """Return the lines that still hold template sample or placeholder text.

    Markers: upper-case ``EXAMPLE``, ``(placeholder)``, ``{{``, ``<word ...>``
    placeholders, and a table cell that is exactly ``example``; lower-case
    prose such as "product owner (example)" is not a marker.
    Fenced code and HTML comments are ignored.

    Args:
        text: A Markdown document.

    Returns:
        1-based line numbers.
    """
    found: list[int] = []
    for number, line in enumerate(_masked_lines(text), start=1):
        cells = split_row(line) if "|" in line else ()
        if any(p.search(line) for p in _MARKERS) or any(
            cell.casefold() == "example" for cell in cells
        ):
            found.append(number)
    return tuple(found)


def multiplier_tag(text: str) -> str:
    """Return the ``[A#]`` of the assumption that states the multipliers.

    Args:
        text: The scorecard document.

    Returns:
        The first ``## Assumptions`` item mentioning "multiplier", as
        ``"[A3]"``, or ``""`` when there is none.
    """
    inside = False
    for line in _masked_lines(text):
        if _HEADING.match(line):
            inside = line.strip() == "## Assumptions"
            continue
        item = _ASSUMPTION_ITEM.match(line) if inside else None
        if item and "multiplier" in item.group(2).casefold():
            return f"[{item.group(1)}]"
    return ""


def profile_from_state(state_json: str) -> str | None:
    """Read the project profile from ``.npu/state.json`` text.

    Args:
        state_json: The file's text.

    Returns:
        The lower-case profile (for example ``edge``), or None when absent or
        unreadable.
    """
    try:
        state = json.loads(state_json)
    except json.JSONDecodeError:
        return None
    profile = state.get("profile") if isinstance(state, dict) else None
    return profile.casefold() if isinstance(profile, str) else None


def automotive_from_state(state_json: str) -> bool:
    """Read the ``automotive`` flag from ``.npu/state.json`` text.

    Args:
        state_json: The file's text.

    Returns:
        True only when the flag is the JSON value ``true``.
    """
    try:
        state = json.loads(state_json)
    except json.JSONDecodeError:
        return False
    return isinstance(state, dict) and state.get("automotive") is True


def missing_automotive_criteria(card: Scorecard) -> tuple[str, ...]:
    """Return the automotive criteria the scorecard lacks.

    An automotive ADAS scorecard needs a criterion naming ASIL capability and
    one naming the AEC-Q100 grade.

    Args:
        card: The scorecard.

    Returns:
        ``ASIL`` and/or ``AEC-Q100`` when no criterion mentions them.
    """
    names = " ".join(c.name for c in card.criteria).casefold()
    return tuple(term for term in AUTOMOTIVE_TERMS if term.casefold() not in names)


def basis_key(name: str) -> str:
    """Return the key that matches a criterion to its ``## Score basis`` row.

    The basis table often shortens the criterion name, so a trailing
    parenthetical is dropped on both sides (``Power (W)`` matches ``Power``).

    Args:
        name: Criterion text from either table.

    Returns:
        The normalised key.
    """
    return criterion_key(name.split(" (", 1)[0])


def unpublished_cells(text: str) -> frozenset[tuple[str, str]]:
    """Find score-basis cells that stand for a value nobody published.

    Reads the tables of the ``## Score basis`` section (``| Criterion |
    <products...> |``). A cell counts when it says ``neutral``, ``not
    published``, ``no figure``, ``not stated`` or similar.

    Args:
        text: The scorecard document.

    Returns:
        ``(basis key, product)`` pairs; empty without a score-basis section.
    """
    section = section_text(text, BASIS_HEADING)
    if section is None:
        return frozenset()
    return frozenset(
        (basis_key(row[0]), product)
        for header, rows in iter_tables(section)
        if header and header[0] == "Criterion"
        for row in rows
        for product, cell in zip(header[1:], row[1:], strict=False)
        if _UNPUBLISHED.search(cell)
    )


def parse_mvp(text: str) -> dict[str, str]:
    """Read the criteria the MVP scales on purpose.

    Table ``| Criterion | MVP scaled | Normalised basis |`` (from the MRD's
    MVP scale): rows with ``yes`` mark a deliberate MVP scaling.

    Args:
        text: The scorecard document.

    Returns:
        Criterion key to the normalised basis (for example ``per W``).
    """
    return {
        criterion_key(row[0]): row[2]
        for header, rows in iter_tables(text)
        if header == MVP_HEADER
        for row in rows
        if row[1].casefold() in ("yes", "true", "y")
    }


# --- Validation ------------------------------------------------------------------


def validate(
    card: Scorecard,
    tolerance: float = WEIGHT_TOLERANCE,
    known_ids: frozenset[str] | None = None,
) -> tuple[str, ...]:
    """Check a scorecard against the contract rules.

    Args:
        card: The scorecard.
        tolerance: Allowed deviation of the weight sum from 1.00.
        known_ids: ``COMP-`` IDs defined in ``competitors.md``; when given,
            every ``COMP-`` column must be one of them.

    Returns:
        Error messages; empty when the card is valid.
    """
    errors: list[str] = []
    if not card.criteria:
        errors.append("no criteria rows")
    else:
        total = sum(c.weight for c in card.criteria)
        if abs(total - 1.0) > tolerance:
            errors.append(f"weights sum to {total:.2f}, not 1.00 +/- {tolerance:.2f}")
    names = [c.name for c in card.criteria]
    errors.extend(f"duplicate criterion {n!r}" for n in sorted(set(names)) if names.count(n) > 1)
    errors.extend(f"negative weight on {c.name!r}" for c in card.criteria if c.weight < 0)
    errors.extend(
        f"score {score:g} for {product} on {c.name!r} is outside 0-10"
        for c in card.criteria
        for product, score in zip(card.products, c.scores, strict=True)
        if not SCORE_MIN <= score <= SCORE_MAX
    )
    products = list(card.products)
    errors.extend(f"duplicate product {p}" for p in sorted(set(products)) if products.count(p) > 1)
    errors.extend(
        f"column {p!r} is not a COMP- ID or OURS"
        for p in products
        if p != OURS and not _COMP_ID.match(p)
    )
    if OURS not in products:
        errors.append("no OURS column")
    comps = [p for p in products if _COMP_ID.match(p)]
    if not comps:
        errors.append("no COMP- product column")
    if known_ids is not None:
        errors.extend(f"{p} is not in competitors.md" for p in comps if p not in known_ids)
    return tuple(errors)


# --- Arithmetic --------------------------------------------------------------------


def normalise_weights(weights: Sequence[float]) -> tuple[float, ...]:
    """Scale weights so they sum to 1, keeping their ratios.

    Args:
        weights: Non-negative weights with a positive sum.

    Returns:
        The normalised weights.

    Raises:
        ScorecardError: On a negative weight or a non-positive sum.
    """
    if any(w < 0 for w in weights):
        raise ScorecardError("weights must be non-negative")
    total = math.fsum(weights)
    if total <= 0:
        raise ScorecardError("weights must have a positive sum")
    return tuple(w / total for w in weights)


def weighted_totals(card: Scorecard) -> dict[str, float]:
    """Return each product's raw total: the sum of weight x score.

    Args:
        card: The scorecard (validate it first).

    Returns:
        Product header to raw total.
    """
    return {
        product: math.fsum(c.weight * c.scores[index] for c in card.criteria)
        for index, product in enumerate(card.products)
    }


def relative_score(value: float, best: float, higher_is_better: bool = True) -> float:
    """Score a metric 0-10 relative to the best value in the comparison set.

    ``10 * value / best`` when higher is better, ``10 * best / value`` when
    lower is better (latency, power, cost); clipped to 0-10.

    Args:
        value: The product's metric.
        best: The best metric in the set (same unit and basis).
        higher_is_better: Direction of the metric.

    Returns:
        The score on the 0-10 scale.

    Raises:
        ScorecardError: On a non-positive ``best`` or a negative ``value``,
            or a zero ``value`` when lower is better.
    """
    if best <= 0 or value < 0:
        raise ScorecardError("relative scoring needs best > 0 and value >= 0")
    if higher_is_better:
        return min(SCORE_MAX, SCORE_MAX * value / best)
    if value == 0:
        raise ScorecardError("lower-is-better metric cannot be 0")
    return min(SCORE_MAX, SCORE_MAX * best / value)


def resolve_confidence(
    products: Sequence[str],
    evidence: Mapping[str, str],
    competitors: Mapping[str, str],
    ours_default: str,
) -> tuple[dict[str, str], tuple[str, ...]]:
    """Choose each product's confidence: evidence table, competitors.md, default.

    Args:
        products: Product headers.
        evidence: From the scorecard's ``| Product | Confidence |`` table.
        competitors: From the Competitor table of ``competitors.md``.
        ours_default: Level for ``OURS`` when the evidence table omits it.

    Returns:
        Product to level, and warnings for competitors that fell back to Low.
    """
    resolved: dict[str, str] = {}
    warnings: list[str] = []
    for product in products:
        if product in evidence:
            resolved[product] = evidence[product]
        elif product in competitors:
            resolved[product] = competitors[product]
        elif product == OURS:
            resolved[product] = ours_default
        else:
            resolved[product] = "Low"
            warnings.append(f"no confidence found for {product}; using Low")
    return resolved, tuple(warnings)


def adjusted_totals(
    raw: Mapping[str, float],
    confidence: Mapping[str, str],
    multipliers: Mapping[str, float],
) -> tuple[Total, ...]:
    """Apply confidence multipliers and rank by the adjusted total.

    Args:
        raw: Product to raw total.
        confidence: Product to level.
        multipliers: Level to multiplier.

    Returns:
        Totals sorted by adjusted total (descending), then product name.

    Raises:
        ScorecardError: When a product has no confidence level.
    """
    missing = [p for p in raw if p not in confidence]
    if missing:
        raise ScorecardError(f"no confidence for: {', '.join(missing)}")
    totals = (
        Total(
            p, value, confidence[p], multipliers[confidence[p]], value * multipliers[confidence[p]]
        )
        for p, value in raw.items()
    )
    return tuple(sorted(totals, key=lambda t: (-t.adjusted, t.product)))


def gaps(
    card: Scorecard,
    band: float = DEFAULT_BAND,
    mvp_scaled: Mapping[str, str] | None = None,
    unpublished: frozenset[tuple[str, str]] = frozenset(),
) -> tuple[Gap, ...]:
    """Compare OURS with the best competitor on every criterion.

    Args:
        card: The scorecard.
        band: Lead or lag (score points) needed for ``Lead`` or ``Gap``.
        mvp_scaled: Criterion keys the MVP scales on purpose (see
            :func:`parse_mvp`); a gap there is ``Gap (MVP scale)``.
        unpublished: ``(basis key, product)`` cells scored neutrally for a
            missing value (see :func:`unpublished_cells`); on a tied best
            score a published value wins.

    Returns:
        One gap per criterion, in document order.

    Raises:
        ScorecardError: When the card has no OURS column or no competitor.
    """
    scaled = mvp_scaled or {}
    if OURS not in card.products or len(card.products) < 2:
        raise ScorecardError("gap analysis needs OURS and at least one competitor")
    ours_index = card.products.index(OURS)
    rivals = [i for i, p in enumerate(card.products) if p != OURS]
    found: list[Gap] = []
    for c in card.criteria:
        key = basis_key(c.name)

        def rank(i: int, c: Criterion = c, key: str = key) -> tuple[float, bool, int]:
            return c.scores[i], (key, card.products[i]) not in unpublished, -i

        best_index = max(rivals, key=rank)
        delta = c.scores[ours_index] - c.scores[best_index]
        verdict = "Lead" if delta >= band - 1e-9 else "Gap" if delta <= -band + 1e-9 else "Parity"
        if verdict == "Gap" and criterion_key(c.name) in scaled:
            verdict = "Gap (MVP scale)"
        found.append(
            Gap(
                c.name,
                c.weight,
                c.scores[ours_index],
                card.products[best_index],
                c.scores[best_index],
                delta,
                verdict,
                (key, card.products[best_index]) in unpublished,
            )
        )
    return tuple(found)


def differentiators(found: Sequence[Gap]) -> tuple[Gap, ...]:
    """Return the criteria where OURS leads, heaviest weight first.

    Args:
        found: Output of :func:`gaps`.

    Returns:
        ``Lead`` gaps sorted by weight (descending), then by lead.
    """
    leads = (g for g in found if g.verdict == "Lead")
    return tuple(sorted(leads, key=lambda g: (-g.weight, -g.gap)))


def find_criterion(card: Scorecard, name: str) -> Criterion:
    """Find a criterion by exact or unique case-insensitive prefix match.

    Args:
        card: The scorecard.
        name: Criterion name or prefix.

    Returns:
        The criterion.

    Raises:
        ScorecardError: When nothing or more than one criterion matches.
    """
    wanted = name.casefold()
    exact = [c for c in card.criteria if c.name.casefold() == wanted]
    if exact:
        return exact[0]
    matches = [c for c in card.criteria if c.name.casefold().startswith(wanted)]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise ScorecardError(f"no criterion matches {name!r}")
    raise ScorecardError(f"{name!r} is ambiguous: {', '.join(c.name for c in matches)}")


# --- Rendering ---------------------------------------------------------------------


def _label(text: str) -> str:
    """Make text safe for a Mermaid quadrant label."""
    return " ".join(_UNSAFE_LABEL.sub(" ", text).split())


def _short(name: str) -> str:
    """Drop a trailing parenthetical from a criterion name."""
    return _label(name.split(" (", 1)[0])


def _phrase(text: str) -> str:
    """Lower-case the first letter for use after Low or High, keeping acronyms."""
    first = text.split(" ", 1)[0]
    if len(first) > 1 and (first[1].isupper() or first[1].isdigit()):
        return text
    return text[:1].lower() + text[1:]


def _axis(short: str, lower_is_better: bool) -> str:
    """Axis text from the low-score end to the high-score end."""
    words = _phrase(short)
    return f"High {words} --> Low {words}" if lower_is_better else f"Low {words} --> High {words}"


def _only(short: str, lower_is_better: bool) -> str:
    """Quadrant text for a product that is strong on one criterion only."""
    return f"Low {_phrase(short)} only" if lower_is_better else f"{short} only"


def quadrant_chart(
    card: Scorecard,
    x: str,
    y: str,
    title: str = "Positioning",
    x_lower_is_better: bool = False,
    y_lower_is_better: bool = False,
) -> str:
    """Render a Mermaid quadrantChart from two criteria (score / 10).

    A higher score is always better, so for a lower-is-better metric (power,
    latency, energy per inference, price) the axis runs from high to low.

    Args:
        card: The scorecard.
        x: Criterion name or prefix for the x axis.
        y: Criterion name or prefix for the y axis.
        title: Chart title.
        x_lower_is_better: The x criterion's metric is better when lower.
        y_lower_is_better: The y criterion's metric is better when lower.

    Returns:
        A fenced ``mermaid`` code block.
    """
    cx, cy = find_criterion(card, x), find_criterion(card, y)
    xs, ys = _short(cx.name), _short(cy.name)
    points = (
        f"    {_label(p)}: [{min(1.0, sx / SCORE_MAX):.2f}, {min(1.0, sy / SCORE_MAX):.2f}]"
        for p, sx, sy in zip(card.products, cx.scores, cy.scores, strict=True)
    )
    lines = [
        "```mermaid",
        "quadrantChart",
        f"    title {_label(title)}",
        f"    x-axis {_axis(xs, x_lower_is_better)}",
        f"    y-axis {_axis(ys, y_lower_is_better)}",
        "    quadrant-1 Strong on both",
        f"    quadrant-2 {_only(ys, y_lower_is_better)}",
        "    quadrant-3 Weak on both",
        f"    quadrant-4 {_only(xs, x_lower_is_better)}",
        *points,
        "```",
    ]
    return "\n".join(lines) + "\n"


def _row(cells: Sequence[str]) -> str:
    """Render one Markdown table row."""
    return "| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |"


def _table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """Render a Markdown table."""
    lines = [_row(header), _row(["---"] * len(header)), *(_row(r) for r in rows)]
    return "\n".join(lines) + "\n"


def _fixed(value: float) -> str:
    """Format a number in plain decimal notation (no exponent), 12 places max."""
    text = f"{value:.12f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def render_scorecard(card: Scorecard) -> str:
    """Render a scorecard as its machine table.

    Args:
        card: The scorecard.

    Returns:
        The Markdown table.
    """
    rows = [[c.name, _fixed(c.weight), *(_fixed(s) for s in c.scores)] for c in card.criteria]
    return _table(["Criterion", "Weight", *card.products], rows)


def render_totals(
    ranked: Sequence[Total],
    profiles: Mapping[str, Sequence[Total]],
    tag: str = "",
) -> str:
    """Render the ``## Weighted totals`` section.

    Every number sits in a table; the method sentence carries no number, so
    the evidence rule (every prose number tagged) holds for generated text.

    Args:
        ranked: Totals for the scorecard's own weights, ranked.
        profiles: Profile name to totals under that profile's weights.
        tag: The ``[A#]`` that states the multipliers (see
            :func:`multiplier_tag`); appended to the method sentence.

    Returns:
        The section, starting with its heading.
    """
    cite = f" {tag}" if tag else ""
    rows = [
        [
            str(rank),
            t.product,
            f"{t.raw:.2f}",
            t.confidence,
            f"{t.multiplier:.2f}",
            f"{t.adjusted:.2f}",
        ]
        for rank, t in enumerate(ranked, start=1)
    ]
    parts = [
        TOTALS_HEADING,
        "",
        "Generated by `scorecard.py totals` from the Scorecard table; do not edit by hand. "
        "Raw total is the sum of weight times score; adjusted total is the raw total times "
        f"the evidence-confidence multiplier of the product's confidence level{cite}; "
        "rank follows the adjusted total.",
        "",
        _table(
            ["Rank", "Product", "Raw total", "Confidence", "Multiplier", "Adjusted total"], rows
        ),
    ]
    if profiles:
        names = list(profiles)
        by_profile = {n: {t.product: t.adjusted for t in profiles[n]} for n in names}
        profile_rows = [
            [t.product, *(f"{by_profile[n][t.product]:.2f}" for n in names)] for t in ranked
        ]
        parts += [
            "### Adjusted totals by segment profile",
            "",
            _table(["Product", *names], profile_rows),
        ]
    return "\n".join(parts).rstrip("\n") + "\n"


def _signed(value: float) -> str:
    """Format a gap with an explicit sign; zero is written ``0``."""
    return f"{value:+g}" if value else "0"


def render_gaps(found: Sequence[Gap]) -> str:
    """Render the KPI gap table against OURS.

    Args:
        found: Output of :func:`gaps`.

    Returns:
        The Markdown table.
    """
    rows = [
        [
            g.criterion,
            f"{g.weight:.2f}",
            f"{g.ours:g}",
            f"{g.best_product} (no published value)" if g.best_unpublished else g.best_product,
            f"{g.best:g}",
            _signed(g.gap),
            g.verdict,
        ]
        for g in found
    ]
    header = ["Criterion", "Weight", "OURS", "Best competitor", "Best score", "Gap", "Verdict"]
    return _table(header, rows)


def _heading_level(line: str) -> int:
    """Return the ATX heading level of a line, or 0."""
    match = _HEADING.match(line)
    return len(match.group(1)) if match else 0


def _section_bounds(text: str, heading: str) -> tuple[int, int] | None:
    """Return the [start, end) line range of a section, or None."""
    masked = _masked_lines(text)
    level = _heading_level(heading + " ")
    start = next((i for i, line in enumerate(masked) if line.strip() == heading), None)
    if start is None:
        return None
    end = next(
        (i for i in range(start + 1, len(masked)) if 0 < _heading_level(masked[i]) <= level),
        len(masked),
    )
    return start, end


def section_text(text: str, heading: str) -> str | None:
    """Return a section (heading line included), or None when absent.

    Args:
        text: The Markdown document.
        heading: The exact heading line, for example ``## Weighted totals``.

    Returns:
        The section text without trailing blank lines, or None.
    """
    bounds = _section_bounds(text, heading)
    if bounds is None:
        return None
    return "\n".join(text.splitlines()[bounds[0] : bounds[1]]).rstrip() + "\n"


def replace_section(text: str, heading: str, new_section: str) -> str:
    """Replace a section, or append it when the heading is absent.

    The section runs from the heading to the next heading of the same or a
    higher level (headings inside code fences do not count).

    Args:
        text: The Markdown document.
        heading: The exact heading line.
        new_section: Replacement text, starting with the heading.

    Returns:
        The updated document, ending with one newline.
    """
    body = new_section.rstrip("\n")
    bounds = _section_bounds(text, heading)
    if bounds is None:
        prefix = text.rstrip("\n")
        return (prefix + "\n\n" if prefix else "") + body + "\n"
    lines = text.splitlines()
    before = "\n".join(lines[: bounds[0]]).rstrip()
    after = "\n".join(lines[bounds[1] :]).strip("\n")
    return (before + "\n\n" if before else "") + body + ("\n\n" + after if after else "") + "\n"


# --- Orchestration (pure) ----------------------------------------------------------


def profile_cards(
    card: Scorecard, text: str, project_profile: str | None
) -> tuple[dict[str, Scorecard], tuple[str, ...], tuple[str, ...]]:
    """Re-weight the card with each segment profile in the document.

    Columns are named ``<Profile> weight`` after the project profile
    (``Edge weight``, ``Client weight``, ``Datacenter weight``,
    ``Embedded weight``). The project's own column, when present, must be
    complete and sum to 1.00. When it is absent, the Scorecard's own
    ``Weight`` column stands for it (a warning says so). Any other column
    with a gap is skipped with a warning.

    Args:
        card: The scorecard.
        text: The scorecard document.
        project_profile: Lower-case project profile (``edge``, ``client``,
            ``datacenter``, ``embedded``), or None when unknown.

    Returns:
        ``(profile name -> card, errors, warnings)``.
    """
    profiles = parse_profiles(text)
    cards: dict[str, Scorecard] = {}
    errors: list[str] = []
    warnings: list[str] = []
    names = {name.casefold() for name in profiles}
    if project_profile and profiles and project_profile not in names:
        warnings.append(
            f"no {project_profile.capitalize()} weight column in the segment profile table; "
            "the Scorecard's own Weight column stands for the project's profile"
        )
    for name, weights in profiles.items():
        try:
            reweighted = with_profile(card, weights)
            problems = [e for e in validate(reweighted) if "weights sum" in e]
        except ScorecardError as error:
            reweighted, problems = card, [str(error)]
        if not problems:
            cards[name] = reweighted
        elif name.casefold() == project_profile:
            errors.extend(f"profile {name}: {p}" for p in problems)
        else:
            warnings.extend(f"skipping profile {name}: {p}" for p in problems)
    return cards, tuple(errors), tuple(warnings)


def build_totals(
    text: str,
    competitors_text: str | None,
    ours_confidence: str,
    multiplier_overrides: Mapping[str, float],
    project_profile: str | None = None,
) -> tuple[str, tuple[str, ...], tuple[str, ...]]:
    """Compute the ``## Weighted totals`` section for a scorecard document.

    Args:
        text: The scorecard document.
        competitors_text: ``competitors.md`` text, or None.
        ours_confidence: Default level for OURS.
        multiplier_overrides: Levels overriding the file's multipliers.
        project_profile: The project's profile, whose weight column is
            required when a profile table exists; None when unknown.

    Returns:
        ``(section, errors, warnings)``; the section is empty when there are
        errors.
    """
    card = parse_scorecard(text)
    known = frozenset(competitor_confidence(competitors_text)) if competitors_text else None
    competitors = competitor_confidence(competitors_text) if competitors_text else {}
    cards, profile_errors, profile_warnings = profile_cards(card, text, project_profile)
    errors = (*validate(card, known_ids=known), *profile_errors)
    if errors:
        return "", errors, profile_warnings
    multipliers = {**parse_multipliers(text), **multiplier_overrides}
    confidence, warnings = resolve_confidence(
        card.products, parse_confidence(text), competitors, ours_confidence
    )

    def rank(c: Scorecard) -> tuple[Total, ...]:
        return adjusted_totals(weighted_totals(c), confidence, multipliers)

    section = render_totals(
        rank(card), {n: rank(c) for n, c in cards.items()}, multiplier_tag(text)
    )
    return section, (), (*profile_warnings, *warnings)


# --- CLI -----------------------------------------------------------------------------


def _read(path: str) -> str:
    """Read a UTF-8 text file."""
    return Path(path).read_text(encoding="utf-8")


def _write(path: str, text: str) -> None:
    """Write a UTF-8 text file."""
    Path(path).write_text(text, encoding="utf-8")


def _parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    def with_options(name: str, help_text: str) -> argparse.ArgumentParser:
        command = sub.add_parser(name, help=help_text)
        command.add_argument("path", help="scorecard.md")
        command.add_argument("--competitors", help="competitors.md for IDs and confidence")
        command.add_argument("--ours-confidence", default=DEFAULT_OURS_CONFIDENCE, choices=LEVELS)
        command.add_argument("--multipliers", default="", help="e.g. High=1,Medium=0.85,Low=0.7")
        command.add_argument(
            "--profile",
            type=str.casefold,
            choices=PROFILES,
            help="project profile whose weight column is required (default: .npu/state.json)",
        )
        command.add_argument("--project-dir", default=".", help="project root holding .npu/")
        return command

    with_options("check", "validate the scorecard and its totals section")
    totals = with_options("totals", "print (or --write) the ## Weighted totals section")
    totals.add_argument("--write", action="store_true", help="update the file in place")
    gap = sub.add_parser("gaps", help="KPI gap table vs OURS and candidate differentiators")
    gap.add_argument("path")
    gap.add_argument("--band", type=float, default=DEFAULT_BAND)
    quad = sub.add_parser("quadrant", help="Mermaid quadrantChart for two criteria")
    quad.add_argument("path")
    quad.add_argument("--x", required=True, help="criterion (name or prefix) for the x axis")
    quad.add_argument("--y", required=True, help="criterion (name or prefix) for the y axis")
    quad.add_argument("--title", default="Positioning (scores / 10)")
    quad.add_argument(
        "--x-lower-is-better", action="store_true", help="x metric is better when lower (power)"
    )
    quad.add_argument(
        "--y-lower-is-better", action="store_true", help="y metric is better when lower (power)"
    )
    score = sub.add_parser("score", help="0-10 score of VALUE relative to BEST")
    score.add_argument("value", type=float)
    score.add_argument("best", type=float)
    score.add_argument("--lower-is-better", action="store_true")
    return parser


def _run(args: argparse.Namespace) -> int:
    """Execute a parsed command; may raise ScorecardError or OSError."""
    if args.command == "score":
        print(f"{relative_score(args.value, args.best, not args.lower_is_better):.2f}")
        return 0
    text = _read(args.path)
    if args.command == "gaps":
        scaled = parse_mvp(text)
        found = gaps(parse_scorecard(text), args.band, scaled, unpublished_cells(text))
        leads = differentiators(found)
        print(render_gaps(found))
        print(f"Candidate differentiators (OURS leads the best competitor by >= {args.band:g}):")
        print(
            "\n".join(f"- {g.criterion} (+{g.gap:g} vs {g.best_product})" for g in leads) or "none"
        )
        deliberate = [
            f"- {g.criterion} ({scaled[criterion_key(g.criterion)]})"
            for g in found
            if g.verdict == "Gap (MVP scale)"
        ]
        if deliberate:
            print("\nDeliberate MVP scaling (compare these on the normalised basis):")
            print("\n".join(deliberate))
        return 0
    if args.command == "quadrant":
        chart = quadrant_chart(
            parse_scorecard(text),
            args.x,
            args.y,
            args.title,
            args.x_lower_is_better,
            args.y_lower_is_better,
        )
        print(chart, end="")
        return 0
    competitors_text = _read(args.competitors) if args.competitors else None
    overrides = parse_multiplier_arg(args.multipliers)
    state = Path(args.project_dir) / ".npu" / "state.json"
    profile = args.profile or (profile_from_state(_read(str(state))) if state.is_file() else None)
    section, errors, warnings = build_totals(
        text, competitors_text, args.ours_confidence, overrides, profile
    )
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if args.command == "check":
        if section_text(text, TOTALS_HEADING) is None:
            errors = (
                *errors,
                f"missing {TOTALS_HEADING} section (run: scorecard.py totals --write)",
            )
        errors = (
            *errors,
            *(f"line {n}: template sample or placeholder text" for n in template_markers(text)),
        )
        if errors:
            print("\n".join(f"error: {e}" for e in errors))
            return 1
        if section_text(text, TOTALS_HEADING) != section_text(section, TOTALS_HEADING):
            print(f"warning: {TOTALS_HEADING} is stale (run: scorecard.py totals --write)")
        card = parse_scorecard(text)
        automotive = state.is_file() and automotive_from_state(_read(str(state)))
        missing = missing_automotive_criteria(card) if automotive else ()
        if missing:
            print(
                "warning: the automotive profile is on but no criterion names "
                f"{' or '.join(missing)}; use the automotive ADAS criteria set"
            )
        print(f"ok: {len(card.criteria)} criteria, {len(card.products)} products")
        return 0
    if errors:
        print("\n".join(f"error: {e}" for e in errors))
        return 1
    if args.write:
        _write(args.path, replace_section(text, TOTALS_HEADING, section))
        print(f"wrote {TOTALS_HEADING} to {args.path}")
    else:
        print(section, end="")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI.

    Args:
        argv: Arguments without the program name; ``sys.argv[1:]`` if None.

    Returns:
        0 on success, 1 on a failed check, 2 on a usage or input error.
    """
    args = _parser().parse_args(argv)
    try:
        return _run(args)
    except (ScorecardError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
