#!/usr/bin/env python3
"""Bottom-up market model for the market-sizing skill.

The model reads an assumptions file (TOML) in which every input number carries
evidence tags: ``S#`` for a cited source or ``A#`` for a stated assumption,
matching the evidence-tag rule of the Phase 1 contract (§4). A value may carry
one tag (``tag = "S1"``) or several (``tag = ["S1", "A2"]``) when a source and
an assumption both stand behind it.

Two modes cover the project's business model:

* ``revenue`` (default, commercial products): per segment ::

      TAM = units per year x attach rate x ASP
      SAM = TAM x serviceable share
      SOM = SAM x obtainable share

* ``adoption`` (open-source, academic or internal projects with no unit
  revenue): the same chain counts adopters (designs, tape-outs, users,
  courses) instead of money. An optional ``value_per_unit`` (displaced
  licence or royalty value, or cost avoided per adopter) adds a money figure
  next to each count.

A segment may name its own ``unit_label`` (PCs, design projects) and, in
revenue mode, its revenue ``stream``: ``product`` (unit sales, the default),
``royalty`` (a royalty per licensee unit) or ``licence-fee`` (an upfront fee
per licensed design), which together size an ``ip-licensing`` business.
Money totals add across segments; unit counts are totalled per unit label,
never across different units.

The bottom-up TAM is cross-checked against published top-down anchors. Every
derived number is printed with the union of its input tags, so the generated
tables can be pasted into ``docs/product-research/concept/market-sizing.md`` without breaking
the tag rule.

Usage::

    python3 market_model.py docs/product-research/concept/market-model.toml [--json] [--strict]
        [--host docs/product-research/concept/market-sizing.md]

A tag defined in ``[tags]`` counts as used when a number carries it, when
another tag's text cites it, or when the host document (``--host``, default
``market-sizing.md`` next to the TOML file) cites it outside its own
definition line.

Exit codes follow contract §7: 0 success, 1 failed check (invalid model, or an
anchor outside tolerance with ``--strict``), 2 usage error (unreadable file or
invalid TOML).

Runtime dependencies: the Python >= 3.11 standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TAG_RE = re.compile(r"[SA][1-9][0-9]*")
CURRENCY_RE = re.compile(r"[A-Z]{3}")
DEFAULT_MAX_RATIO = 3.0
YEAR_RANGE = (2000, 2100)
MODES = ("revenue", "adoption")
DEFAULT_UNIT_LABELS = {"revenue": "units", "adoption": "adopters"}
#: Revenue streams of a segment (revenue mode), in report order.
STREAMS: tuple[str, ...] = ("product", "royalty", "licence-fee")
STREAM_NAMES = {"product": "Product sales", "royalty": "Royalty", "licence-fee": "Licence fee"}
PER_UNIT_NAMES = {"royalty": "royalty per unit", "licence-fee": "licence fee per design"}
#: A tag mentioned in free text, bracketed or not: S1, [A2], (S3).
TAG_MENTION_RE = re.compile(r"(?<![A-Za-z0-9])([SA][1-9][0-9]*)(?![0-9])")
#: A bracketed citation in a markdown document.
CITATION_RE = re.compile(r"\[([SA][1-9][0-9]*)\]")
#: The leading tag of a Sources or Assumptions list item, which defines it.
DEFINITION_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s*\[[SA][1-9][0-9]*\]")
HOST_NAME = "market-sizing.md"

# Count fields of a segment in table order; the flag marks fractions (<= 1).
COUNT_FIELDS: tuple[tuple[str, bool], ...] = (
    ("units", False),
    ("attach_rate", True),
    ("serviceable_share", True),
    ("obtainable_share", True),
)

# Thresholds for human-readable scaling, largest first.
_SCALES: tuple[tuple[float, str], ...] = ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K"))

Errors = tuple[str, ...]
Tags = tuple[str, ...]


class ModelError(Exception):
    """The assumptions file parsed as TOML but breaks the model rules.

    Attributes:
        errors: Every problem found, so the user can fix them in one pass.
    """

    def __init__(self, errors: Errors) -> None:
        """Store the collected error messages.

        Args:
            errors: One human-readable message per problem.
        """
        super().__init__("; ".join(errors))
        self.errors = errors


class InputError(Exception):
    """The assumptions file could not be read or is not valid TOML."""


@dataclass(frozen=True)
class Tagged:
    """A number with its evidence tags.

    Attributes:
        value: The number itself.
        tags: ``S#`` (cited source) and ``A#`` (assumption) tags, without
            brackets, sorted and unique.
    """

    value: float
    tags: Tags


@dataclass(frozen=True)
class Segment:
    """One market segment in the bottom-up model.

    Attributes:
        name: Segment name as it appears in market-sizing.md.
        units: Revenue mode: devices shipped per year. Adoption mode: the
            yearly base population (design teams, courses, users).
        attach_rate: Fraction of ``units`` that need (or would adopt) a part
            of our class.
        per_unit: ASP (revenue mode) or value per adopter (adoption mode);
            ``None`` in adoption mode when no money value is modelled.
        serviceable_share: Fraction of TAM we can serve.
        obtainable_share: Fraction of SAM we can realistically win.
        unit_label: What one counted unit is for this segment, or ``None``
            for the model's ``meta.unit_label``.
        stream: Revenue stream (``product``, ``royalty`` or ``licence-fee``).
    """

    name: str
    units: Tagged
    attach_rate: Tagged
    per_unit: Tagged | None
    serviceable_share: Tagged
    obtainable_share: Tagged
    unit_label: str | None = None
    stream: str = "product"


@dataclass(frozen=True)
class Anchor:
    """A published top-down figure used as a cross-check.

    Attributes:
        label: Short description (publisher, scope, year).
        value: The published figure: money when the model is priced, a count
            of adopters otherwise.
        scope_share: Fraction of the published scope that matches our TAM
            definition.
    """

    label: str
    value: Tagged
    scope_share: Tagged


@dataclass(frozen=True)
class Model:
    """A validated market model.

    Attributes:
        currency: ISO-style currency code for every money value.
        year: The year the units and prices refer to.
        max_ratio: Allowed factor between bottom-up and top-down TAM.
        tags: ``(tag, description)`` pairs from the ``[tags]`` table.
        segments: Segments in file order.
        anchors: Top-down anchors in file order.
        max_ratio_tags: Evidence tags of ``max_ratio`` (empty when untagged).
        mode: ``revenue`` or ``adoption``.
        unit_label: What one counted unit is (``units``, ``designs``, ...).
    """

    currency: str
    year: int
    max_ratio: float
    tags: tuple[tuple[str, str], ...]
    segments: tuple[Segment, ...]
    anchors: tuple[Anchor, ...]
    max_ratio_tags: Tags = ()
    mode: str = "revenue"
    unit_label: str = "units"

    @property
    def priced(self) -> bool:
        """Whether every segment has a money value per unit."""
        return all(segment.per_unit is not None for segment in self.segments)


@dataclass(frozen=True)
class SegmentResult:
    """Bottom-up results for one segment.

    ``tam``, ``sam`` and ``som`` are money when the segment has a per-unit
    value and counts otherwise; the ``*_count`` fields are always counts.

    Attributes:
        segment: The input segment.
        tam: Total addressable market.
        sam: Serviceable available market.
        som: Serviceable obtainable market.
        tam_tags: Tags behind ``tam``.
        sam_tags: Tags behind ``sam``.
        som_tags: Tags behind ``som``.
        tam_count: Addressable units or adopters.
        sam_count: Serviceable units or adopters.
        som_count: Obtainable units or adopters.
        tam_count_tags: Tags behind ``tam_count``.
        sam_count_tags: Tags behind ``sam_count``.
        som_count_tags: Tags behind ``som_count``.
    """

    segment: Segment
    tam: float
    sam: float
    som: float
    tam_tags: Tags
    sam_tags: Tags
    som_tags: Tags
    tam_count: float
    sam_count: float
    som_count: float
    tam_count_tags: Tags
    sam_count_tags: Tags
    som_count_tags: Tags


@dataclass(frozen=True)
class AnchorCheck:
    """Comparison of the bottom-up TAM with one top-down anchor.

    Attributes:
        anchor: The anchor checked.
        comparable: Anchor value times its scope share.
        ratio: Bottom-up TAM divided by ``comparable``; ``None`` when the
            comparable value is zero.
        within: Whether the ratio lies inside the tolerance.
        tags: Tags behind ``comparable``.
    """

    anchor: Anchor
    comparable: float
    ratio: float | None
    within: bool
    tags: Tags


@dataclass(frozen=True)
class ModelResult:
    """Results for the whole model.

    Attributes:
        segments: Per-segment results.
        tam: Sum of segment TAMs.
        sam: Sum of segment SAMs.
        som: Sum of segment SOMs.
        tags: Every tag behind the totals.
        anchors: One check per top-down anchor.
        tam_count: Sum of segment TAM counts, or ``None`` when the segments
            count different units.
        sam_count: Sum of segment SAM counts, or ``None`` (as above).
        som_count: Sum of segment SOM counts, or ``None`` (as above).
        counts_by_unit: ``(unit label, TAM, SAM, SOM)`` counts per unit, in
            first-appearance order.
        streams: ``(stream, TAM, SAM, SOM)`` money per revenue stream, in
            first-appearance order.
    """

    segments: tuple[SegmentResult, ...]
    tam: float
    sam: float
    som: float
    tags: Tags
    anchors: tuple[AnchorCheck, ...]
    tam_count: float | None = 0.0
    sam_count: float | None = 0.0
    som_count: float | None = 0.0
    counts_by_unit: tuple[tuple[str, float, float, float], ...] = ()
    streams: tuple[tuple[str, float, float, float], ...] = ()


@dataclass(frozen=True)
class _Meta:
    """Parsed ``[meta]`` settings (internal).

    Attributes:
        currency: Currency code.
        year: Model year.
        max_ratio: Triangulation tolerance.
        max_ratio_tags: Tags of the tolerance.
        mode: ``revenue`` or ``adoption``.
        unit_label: What one counted unit is.
    """

    currency: str = "USD"
    year: int = YEAR_RANGE[0]
    max_ratio: float = DEFAULT_MAX_RATIO
    max_ratio_tags: Tags = ()
    mode: str = "revenue"
    unit_label: str = "units"


# --- tags and formatting -----------------------------------------------------------


def tag_sort_key(tag: str) -> tuple[int, int]:
    """Sort key that puts sources before assumptions, then orders by number.

    Args:
        tag: A valid tag such as ``S2`` or ``A10``.

    Returns:
        ``(0 for S or 1 for A, number)``.
    """
    return (0 if tag[0] == "S" else 1, int(tag[1:]))


def merge_tags(*groups: Iterable[str]) -> Tags:
    """Merge tag groups into one sorted tuple without duplicates.

    Args:
        *groups: Any number of tag iterables.

    Returns:
        The union of all tags, sources first, each kind in numeric order.
    """
    return tuple(sorted({tag for group in groups for tag in group}, key=tag_sort_key))


def format_tags(tags: Iterable[str]) -> str:
    """Render tags in the bracketed form used in documents.

    Args:
        tags: Tags without brackets.

    Returns:
        For example ``[S1][A2]``; an empty string for no tags.
    """
    return "".join(f"[{tag}]" for tag in tags)


def human(value: float) -> str:
    """Format a number with a K/M/B/T suffix and two decimals.

    Args:
        value: Any finite number.

    Returns:
        For example ``143.11 M`` or ``999.00``.
    """
    magnitude = abs(value)
    for threshold, suffix in _SCALES:
        if magnitude >= threshold:
            return f"{value / threshold:.2f} {suffix}"
    return f"{value:.2f}"


def count_text(value: float) -> str:
    """Format a count: exact below 1,000, scaled above.

    Args:
        value: A count of units or adopters.

    Returns:
        For example ``5``, ``12.5`` or ``1.50 K``.
    """
    return human(value) if abs(value) >= 1000 else f"{value:.4g}"


def percent(value: float) -> str:
    """Format a fraction as a percentage with up to four significant digits.

    Args:
        value: A fraction, for example ``0.055``.

    Returns:
        For example ``5.5%``.
    """
    return f"{value * 100:.4g}%"


def money(value: float, currency: str) -> str:
    """Format a money value with its currency code.

    Args:
        value: Amount in ``currency``.
        currency: Currency code.

    Returns:
        For example ``USD 1.20 M``.
    """
    return f"{currency} {human(value)}"


# --- parsing -----------------------------------------------------------------------


def _number(raw: object, where: str) -> tuple[float | None, Errors]:
    """Convert a TOML value to a finite float.

    Args:
        raw: The raw TOML value.
        where: Dotted location for error messages.

    Returns:
        ``(value, ())`` on success, else ``(None, errors)``.
    """
    if isinstance(raw, bool) or not isinstance(raw, int | float):
        return None, (f"{where} must be a number",)
    try:
        value = float(raw)
    except OverflowError:
        return None, (f"{where} is too large to use",)
    if not math.isfinite(value):
        return None, (f"{where} must be finite",)
    return value, ()


def _check_tag(tag: object, where: str, defined: frozenset[str]) -> Errors:
    """Check that one tag is well formed and defined in ``[tags]``.

    Args:
        tag: The raw tag value.
        where: Location for error messages.
        defined: Tags defined in the ``[tags]`` table.

    Returns:
        Error messages; empty when the tag is fine.
    """
    if not isinstance(tag, str) or not TAG_RE.fullmatch(tag):
        return (f"{where} must look like S1 or A1, got {tag!r}",)
    if tag not in defined:
        return (f"{where} {tag} is not defined in [tags]",)
    return ()


def parse_tags_field(raw: object, where: str, defined: frozenset[str]) -> tuple[Tags, Errors]:
    """Parse a ``tag`` field: one tag string or a non-empty list of tags.

    Args:
        raw: The raw ``tag`` value.
        where: Location for error messages (``...tag``).
        defined: Tags defined in the ``[tags]`` table.

    Returns:
        ``(sorted unique tags, ())`` on success, else ``((), errors)``.
    """
    items = raw if isinstance(raw, list) else [raw]
    if not items:
        return (), (f"{where} must name at least one tag",)
    errors = tuple(
        error
        for index, item in enumerate(items, start=1)
        for error in _check_tag(
            item, f"{where}[{index}]" if isinstance(raw, list) else where, defined
        )
    )
    return ((), errors) if errors else (merge_tags(items), ())


def parse_tagged(
    raw: object, where: str, defined: frozenset[str], upper: float | None = None
) -> tuple[Tagged | None, Errors]:
    """Parse ``{ value = ..., tag = "A1" }`` (or a tag list) into :class:`Tagged`.

    Args:
        raw: The raw TOML value.
        where: Dotted location for error messages.
        defined: Tags defined in the ``[tags]`` table.
        upper: Optional inclusive upper bound (``1`` for fractions).

    Returns:
        ``(Tagged, ())`` on success, else ``(None, errors)``.
    """
    if not isinstance(raw, Mapping):
        return None, (f'{where} must be a table like {{ value = 1.0, tag = "A1" }}',)
    value, errors = _number(raw.get("value"), f"{where}.value")
    if value is not None and value < 0:
        errors += (f"{where}.value must be >= 0",)
    if value is not None and upper is not None and value > upper:
        errors += (f"{where}.value must be <= {upper:g} (it is a fraction)",)
    tags, tag_errors = parse_tags_field(raw.get("tag"), f"{where}.tag", defined)
    errors += tag_errors
    if errors or value is None:
        return None, errors
    return Tagged(value, tags), ()


def _parse_max_ratio(raw: object, defined: frozenset[str]) -> tuple[float, Tags, Errors]:
    """Parse ``meta.max_ratio``: a plain number or a tagged table, above 1.

    Args:
        raw: The raw value; the default applies when the key is absent.
        defined: Tags defined in the ``[tags]`` table.

    Returns:
        ``(ratio, tags, errors)``; the default ratio on error.
    """
    if isinstance(raw, Mapping):
        tagged, errors = parse_tagged(raw, "meta.max_ratio", defined)
        ratio, tags = (tagged.value, tagged.tags) if tagged else (None, ())
    else:
        (ratio, errors), tags = _number(raw, "meta.max_ratio"), ()
    if ratio is not None and ratio <= 1:
        errors += ("meta.max_ratio must be greater than 1",)
    if errors or ratio is None:
        return DEFAULT_MAX_RATIO, (), errors
    return ratio, tags, ()


def _parse_meta(raw: object, defined: frozenset[str]) -> tuple[_Meta, Errors]:
    """Parse the ``[meta]`` table.

    Args:
        raw: The raw ``meta`` value (``None`` when absent).
        defined: Tags defined in the ``[tags]`` table (for a tagged max_ratio).

    Returns:
        ``(settings, errors)``; defaults fill bad fields.
    """
    if raw is None:
        raw = {}
    if not isinstance(raw, Mapping):
        return _Meta(), ("[meta] must be a table",)
    errors: Errors = ()
    currency = raw.get("currency", "USD")
    if not isinstance(currency, str) or not CURRENCY_RE.fullmatch(currency):
        errors += (f"meta.currency must be a three-letter code such as USD, got {currency!r}",)
        currency = "USD"
    year = raw.get("year")
    year_ok = isinstance(year, int) and not isinstance(year, bool)
    if not year_ok or not YEAR_RANGE[0] <= year <= YEAR_RANGE[1]:
        errors += (
            f"meta.year must be an integer year between {YEAR_RANGE[0]} and "
            f"{YEAR_RANGE[1]}, got {year!r}",
        )
        year = YEAR_RANGE[0]
    mode = raw.get("mode", "revenue")
    if mode not in MODES:
        errors += (f"meta.mode must be one of {', '.join(MODES)}; got {mode!r}",)
        mode = "revenue"
    label = raw.get("unit_label", DEFAULT_UNIT_LABELS[mode])
    if not isinstance(label, str) or not label.strip():
        errors += ("meta.unit_label must be a non-empty string such as designs or users",)
        label = DEFAULT_UNIT_LABELS[mode]
    ratio, ratio_tags, ratio_errors = _parse_max_ratio(
        raw.get("max_ratio", DEFAULT_MAX_RATIO), defined
    )
    return _Meta(currency, year, ratio, ratio_tags, mode, label), errors + ratio_errors


def _parse_tags(raw: object) -> tuple[tuple[tuple[str, str], ...], Errors]:
    """Parse the ``[tags]`` table of tag descriptions.

    Args:
        raw: The raw ``tags`` value (``None`` when absent).

    Returns:
        ``(pairs, errors)`` with valid ``(tag, description)`` pairs sorted.
    """
    if raw is None:
        return (), ()
    if not isinstance(raw, Mapping):
        return (), ('[tags] must be a table of TAG = "description"',)
    errors: Errors = ()
    pairs: list[tuple[str, str]] = []
    for key, text in raw.items():
        if not isinstance(key, str) or not TAG_RE.fullmatch(key):
            errors += (f"tags.{key} is not a valid tag name (use S1, A1, ...)",)
        elif not isinstance(text, str) or not text.strip():
            errors += (f"tags.{key} needs a non-empty description",)
        else:
            pairs.append((key, text))
    return tuple(sorted(pairs, key=lambda pair: tag_sort_key(pair[0]))), errors


def _parse_per_unit(
    raw: Mapping[str, Any], where: str, defined: frozenset[str], mode: str
) -> tuple[Tagged | None, Errors]:
    """Parse the per-unit money field that the mode allows.

    Revenue mode requires ``asp``; adoption mode allows an optional
    ``value_per_unit``. The other mode's key is an error, so a model never
    mixes prices with displaced values.

    Args:
        raw: The segment table.
        where: Location prefix for error messages.
        defined: Tags defined in ``[tags]``.
        mode: ``revenue`` or ``adoption``.

    Returns:
        ``(Tagged or None, errors)``.
    """
    if mode == "revenue":
        if "value_per_unit" in raw:
            return None, (f"{where}.value_per_unit is only used in adoption mode; use asp",)
        return parse_tagged(raw.get("asp"), f"{where}.asp", defined)
    if "asp" in raw:
        return None, (f"{where}.asp is only used in revenue mode; use value_per_unit",)
    if "value_per_unit" not in raw:
        return None, ()
    return parse_tagged(raw["value_per_unit"], f"{where}.value_per_unit", defined)


def _parse_segment(
    raw: object, index: int, defined: frozenset[str], mode: str
) -> tuple[Segment | None, Errors]:
    """Parse one ``[[segment]]`` table.

    Args:
        raw: The raw table.
        index: 1-based position, for error messages.
        defined: Tags defined in ``[tags]``.
        mode: ``revenue`` or ``adoption``.

    Returns:
        ``(Segment, ())`` on success, else ``(None, errors)``.
    """
    where = f"segment[{index}]"
    if not isinstance(raw, Mapping):
        return None, (f"{where} must be a table",)
    name = raw.get("name")
    errors: Errors = ()
    if not isinstance(name, str) or not name.strip():
        errors += (f"{where}.name must be a non-empty string",)
    parsed = {
        field: parse_tagged(raw.get(field), f"{where}.{field}", defined, 1.0 if frac else None)
        for field, frac in COUNT_FIELDS
    }
    errors += tuple(error for _, field_errors in parsed.values() for error in field_errors)
    per_unit, per_unit_errors = _parse_per_unit(raw, where, defined, mode)
    label, stream, extra_errors = _parse_unit_and_stream(raw, where, mode)
    errors += per_unit_errors + extra_errors
    if errors:
        return None, errors
    values = {field: value for field, (value, _) in parsed.items()}
    segment = Segment(
        name,  # type: ignore[arg-type]
        values["units"],  # type: ignore[arg-type]
        values["attach_rate"],  # type: ignore[arg-type]
        per_unit,
        values["serviceable_share"],  # type: ignore[arg-type]
        values["obtainable_share"],  # type: ignore[arg-type]
        label,
        stream,
    )
    return segment, ()


def _parse_unit_and_stream(
    raw: Mapping[str, Any], where: str, mode: str
) -> tuple[str | None, str, Errors]:
    """Parse a segment's optional ``unit_label`` and ``stream``.

    Args:
        raw: The segment table.
        where: Location prefix for error messages.
        mode: ``revenue`` or ``adoption``.

    Returns:
        ``(unit label or None, stream, errors)``.
    """
    errors: Errors = ()
    label = raw.get("unit_label")
    if "unit_label" in raw and (not isinstance(label, str) or not label.strip()):
        errors += (f"{where}.unit_label must be a non-empty string such as PCs or designs",)
        label = None
    stream = raw.get("stream", "product")
    if "stream" in raw and mode != "revenue":
        errors += (f"{where}.stream is only used in revenue mode",)
    elif stream not in STREAMS:
        errors += (f"{where}.stream must be one of {', '.join(STREAMS)}; got {stream!r}",)
    return label, stream, errors


def _parse_segments(
    raw: object, defined: frozenset[str], mode: str
) -> tuple[tuple[Segment, ...], Errors]:
    """Parse the ``[[segment]]`` list; reject duplicates and mixed pricing.

    Args:
        raw: The raw ``segment`` value.
        defined: Tags defined in ``[tags]``.
        mode: ``revenue`` or ``adoption``.

    Returns:
        ``(segments, errors)``.
    """
    if not isinstance(raw, list) or not raw:
        return (), ("the model needs at least one [[segment]] table",)
    parsed = [_parse_segment(item, i, defined, mode) for i, item in enumerate(raw, start=1)]
    segments = tuple(segment for segment, _ in parsed if segment is not None)
    errors = tuple(error for _, item_errors in parsed for error in item_errors)
    names = [segment.name for segment in segments]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    errors += tuple(f"duplicate segment name {name!r}" for name in duplicates)
    if len({segment.per_unit is not None for segment in segments}) > 1:
        errors += ("adoption mode needs value_per_unit on every segment or on none",)
    return segments, errors


def _parse_anchor(raw: object, index: int, defined: frozenset[str]) -> tuple[Anchor | None, Errors]:
    """Parse one ``[[top_down]]`` anchor table.

    Args:
        raw: The raw table.
        index: 1-based position, for error messages.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(Anchor, ())`` on success, else ``(None, errors)``.
    """
    where = f"top_down[{index}]"
    if not isinstance(raw, Mapping):
        return None, (f"{where} must be a table",)
    label = raw.get("label")
    errors: Errors = ()
    if not isinstance(label, str) or not label.strip():
        errors += (f"{where}.label must be a non-empty string",)
    value, value_errors = parse_tagged(raw.get("value"), f"{where}.value", defined)
    share, share_errors = parse_tagged(raw.get("scope_share"), f"{where}.scope_share", defined, 1.0)
    errors += value_errors + share_errors
    if errors or value is None or share is None:
        return None, errors
    return Anchor(label, value, share), ()


def _parse_anchors(raw: object, defined: frozenset[str]) -> tuple[tuple[Anchor, ...], Errors]:
    """Parse the optional ``[[top_down]]`` list.

    Args:
        raw: The raw ``top_down`` value (``None`` when absent).
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(anchors, errors)``.
    """
    if raw is None:
        return (), ()
    if not isinstance(raw, list):
        return (), ("[[top_down]] must be a list of tables",)
    parsed = [_parse_anchor(item, i, defined) for i, item in enumerate(raw, start=1)]
    anchors = tuple(anchor for anchor, _ in parsed if anchor is not None)
    return anchors, tuple(error for _, item_errors in parsed for error in item_errors)


def parse_model(data: Mapping[str, Any]) -> Model:
    """Validate a decoded TOML document and build a :class:`Model`.

    Args:
        data: The decoded TOML document.

    Returns:
        The validated model.

    Raises:
        ModelError: With every problem found, when the document breaks a rule.
    """
    if not isinstance(data, Mapping):
        raise ModelError(("the model must be a TOML table",))
    tags, tag_errors = _parse_tags(data.get("tags"))
    defined = frozenset(tag for tag, _ in tags)
    meta, meta_errors = _parse_meta(data.get("meta"), defined)
    segments, segment_errors = _parse_segments(data.get("segment"), defined, meta.mode)
    anchors, anchor_errors = _parse_anchors(data.get("top_down"), defined)
    errors = meta_errors + tag_errors + segment_errors + anchor_errors
    if errors:
        raise ModelError(errors)
    return Model(
        meta.currency,
        meta.year,
        meta.max_ratio,
        tags,
        segments,
        anchors,
        meta.max_ratio_tags,
        meta.mode,
        meta.unit_label,
    )


# --- arithmetic --------------------------------------------------------------------


def evaluate_segment(segment: Segment) -> SegmentResult:
    """Compute counts and, when priced, money for one segment.

    Args:
        segment: The segment inputs.

    Returns:
        The segment results with the tags behind each figure.
    """
    tam_count = segment.units.value * segment.attach_rate.value
    sam_count = tam_count * segment.serviceable_share.value
    som_count = sam_count * segment.obtainable_share.value
    tam_ct = merge_tags(segment.units.tags, segment.attach_rate.tags)
    sam_ct = merge_tags(tam_ct, segment.serviceable_share.tags)
    som_ct = merge_tags(sam_ct, segment.obtainable_share.tags)
    counts = (tam_count, sam_count, som_count, tam_ct, sam_ct, som_ct)
    if segment.per_unit is None:
        return SegmentResult(segment, *counts[:3], *counts[3:], *counts)
    price, price_tags = segment.per_unit.value, segment.per_unit.tags
    return SegmentResult(
        segment,
        tam_count * price,
        sam_count * price,
        som_count * price,
        merge_tags(tam_ct, price_tags),
        merge_tags(sam_ct, price_tags),
        merge_tags(som_ct, price_tags),
        *counts,
    )


def check_anchor(anchor: Anchor, tam: float, max_ratio: float) -> AnchorCheck:
    """Compare a bottom-up TAM with one top-down anchor.

    Args:
        anchor: The published figure and its scope share.
        tam: The bottom-up TAM, in the same measure as the anchor.
        max_ratio: Allowed factor either way.

    Returns:
        The check, with ``ratio`` ``None`` when the comparable value is zero.
    """
    comparable = anchor.value.value * anchor.scope_share.value
    tags = merge_tags(anchor.value.tags, anchor.scope_share.tags)
    if comparable <= 0:
        return AnchorCheck(anchor, comparable, None, False, tags)
    ratio = tam / comparable
    return AnchorCheck(anchor, comparable, ratio, 1 / max_ratio <= ratio <= max_ratio, tags)


def unit_of(model: Model, segment: Segment) -> str:
    """Return what one counted unit of a segment is.

    Args:
        model: The validated model.
        segment: One of its segments.

    Returns:
        The segment's ``unit_label``, else the model's.
    """
    return segment.unit_label or model.unit_label


def _grouped(
    keys: Sequence[str], results: Sequence[SegmentResult], money: bool
) -> tuple[tuple[str, float, float, float], ...]:
    """Total TAM, SAM and SOM per key, keys in first-appearance order.

    Args:
        keys: One key per segment result (unit label or stream).
        results: The segment results.
        money: Total money (``tam``) rather than counts (``tam_count``).

    Returns:
        ``(key, TAM, SAM, SOM)`` tuples.
    """
    fields = ("tam", "sam", "som") if money else ("tam_count", "sam_count", "som_count")
    order = list(dict.fromkeys(keys))
    return tuple(
        (
            key,
            *(
                math.fsum(getattr(r, f) for r, k in zip(results, keys, strict=True) if k == key)
                for f in fields
            ),
        )
        for key in order
    )


def evaluate(model: Model) -> ModelResult:
    """Evaluate every segment, the totals and the top-down checks.

    Money adds across segments (one currency). Counts add only within one
    unit label: when segments count different units, the totals carry
    ``None`` and ``counts_by_unit`` holds the per-unit totals.

    Args:
        model: The validated model.

    Returns:
        The model results.
    """
    segments = tuple(evaluate_segment(segment) for segment in model.segments)
    tam = sum(result.tam for result in segments)
    anchors = tuple(check_anchor(anchor, tam, model.max_ratio) for anchor in model.anchors)
    by_unit = _grouped([unit_of(model, s) for s in model.segments], segments, money=False)
    one_unit = len(by_unit) == 1
    streams = _grouped([s.stream for s in model.segments], segments, money=True)
    return ModelResult(
        segments,
        tam,
        sum(result.sam for result in segments),
        sum(result.som for result in segments),
        merge_tags(*(result.som_tags for result in segments)),
        anchors,
        by_unit[0][1] if one_unit else None,
        by_unit[0][2] if one_unit else None,
        by_unit[0][3] if one_unit else None,
        by_unit,
        streams,
    )


def host_citations(text: str) -> frozenset[str]:
    """Return the tags a host document cites, outside their own definition lines.

    A ``## Sources`` or ``## Assumptions`` item defines its leading tag; that
    tag is not a citation, but tags cited later on the same line are.

    Args:
        text: The host markdown document.

    Returns:
        Cited tags such as ``S3``.
    """
    return frozenset(
        tag
        for line in text.splitlines()
        for tag in CITATION_RE.findall(DEFINITION_RE.sub("", line))
    )


def unused_tags(model: Model, host_text: str | None = None) -> Tags:
    """List tags defined in ``[tags]`` that nothing uses.

    A tag is used when a number carries it, when another tag's text cites it
    (``bracketed by the filing (S3)``), or when the host document cites it.

    Args:
        model: The validated model.
        host_text: The host document (``market-sizing.md``), if read.

    Returns:
        Unused tags, sorted.
    """
    values = [getattr(seg, field) for seg in model.segments for field, _ in COUNT_FIELDS]
    values += [seg.per_unit for seg in model.segments if seg.per_unit is not None]
    values += [item for anchor in model.anchors for item in (anchor.value, anchor.scope_share)]
    used = {tag for value in values for tag in value.tags} | set(model.max_ratio_tags)
    used |= {
        cited for tag, text in model.tags for cited in TAG_MENTION_RE.findall(text) if cited != tag
    }
    used |= host_citations(host_text) if host_text is not None else frozenset()
    return merge_tags(tag for tag, _ in model.tags if tag not in used)


# --- rendering ---------------------------------------------------------------------


def _figure(
    model: Model,
    counts: Sequence[tuple[str, float, Tags]],
    value: float,
    tags: Tags,
) -> str:
    """Render one TAM, SAM or SOM figure for the model's mode.

    Args:
        model: The validated model.
        counts: ``(unit label, count, tags)`` per unit; one entry for a
            segment, one per unit label for a total.
        value: Money when priced (equal to the count otherwise).
        tags: Tags behind ``value``.

    Returns:
        ``USD 1.20 M [..]`` (revenue), ``12.00 K designs [..]`` (adoption, with
        one figure per unit when units differ), or counts and money separated
        by a semicolon (adoption with a value per adopter).
    """
    if model.mode == "revenue":
        return f"{money(value, model.currency)} {format_tags(tags)}"
    counted = "; ".join(f"{count_text(c)} {label} {format_tags(t)}" for label, c, t in counts)
    if not model.priced:
        return counted
    return f"{counted}; {money(value, model.currency)} {format_tags(tags)}"


def _amount(model: Model, value: float, tags: Tags) -> str:
    """Render an anchor amount: money when priced, a count otherwise.

    Args:
        model: The validated model.
        value: The amount.
        tags: Tags behind it.

    Returns:
        For example ``USD 26.14 B [S2]`` or ``1.00 M designs [S2]``.
    """
    text = (
        money(value, model.currency) if model.priced else f"{count_text(value)} {model.unit_label}"
    )
    return f"{text} {format_tags(tags)}"


def _tagged_percent(tagged: Tagged) -> str:
    """Render a tagged fraction as a percentage with its tags.

    Args:
        tagged: A fraction with tags.

    Returns:
        For example ``40% [A3]``.
    """
    return f"{percent(tagged.value)} {format_tags(tagged.tags)}"


def _segment_row(model: Model, result: SegmentResult) -> str:
    """Render one segment as a markdown table row.

    Args:
        model: The validated model.
        result: The segment result.

    Returns:
        One pipe-table row.
    """
    seg = result.segment
    stream = f" ({PER_UNIT_NAMES[seg.stream]})" if seg.stream in PER_UNIT_NAMES else ""
    per_unit = (
        "n/a"
        if seg.per_unit is None
        else f"{money(seg.per_unit.value, model.currency)} {format_tags(seg.per_unit.tags)}{stream}"
    )
    label = unit_of(model, seg)
    own_label = f" {seg.unit_label}" if seg.unit_label else ""
    cells = (
        seg.name,
        f"{count_text(seg.units.value)}{own_label} {format_tags(seg.units.tags)}",
        _tagged_percent(seg.attach_rate),
        per_unit,
        _tagged_percent(seg.serviceable_share),
        _tagged_percent(seg.obtainable_share),
        _figure(
            model, ((label, result.tam_count, result.tam_count_tags),), result.tam, result.tam_tags
        ),
        _figure(
            model, ((label, result.sam_count, result.sam_count_tags),), result.sam, result.sam_tags
        ),
        _figure(
            model, ((label, result.som_count, result.som_count_tags),), result.som, result.som_tags
        ),
    )
    return "| " + " | ".join(cells) + " |"


def _total_row(model: Model, result: ModelResult) -> str:
    """Render the totals row.

    Args:
        model: The validated model.
        result: The model results.

    Returns:
        One pipe-table row.
    """
    segs = result.segments
    labels = [unit_of(model, s.segment) for s in segs]
    totals = (
        (1, "tam_count_tags", result.tam, "tam_tags"),
        (2, "sam_count_tags", result.sam, "sam_tags"),
        (3, "som_count_tags", result.som, "som_tags"),
    )
    figures = tuple(
        _figure(
            model,
            tuple(
                (
                    group[0],
                    group[index],
                    merge_tags(
                        *(
                            getattr(s, count_field)
                            for s, label in zip(segs, labels, strict=True)
                            if label == group[0]
                        )
                    ),
                )
                for group in result.counts_by_unit
            ),
            value,
            merge_tags(*(getattr(s, value_field) for s in segs)),
        )
        for index, count_field, value, value_field in totals
    )
    return "| **Total** |  |  |  |  |  | " + " | ".join(f"**{f}**" for f in figures) + " |"


def _stream_lines(model: Model, result: ModelResult) -> list[str]:
    """Render the revenue-stream table (royalties, licence fees, product sales).

    Args:
        model: The validated model.
        result: The model results.

    Returns:
        Markdown lines; none unless a segment is a royalty or licence-fee stream.
    """
    if model.mode != "revenue" or all(s.stream == "product" for s in model.segments):
        return []
    lines = [
        "",
        "### Revenue streams",
        "",
        "| Stream | TAM | SAM | SOM |",
        "| --- | --- | --- | --- |",
    ]
    for stream, tam, sam, som in result.streams:
        members = [r for r in result.segments if r.segment.stream == stream]

        def cell(value: float, field: str, members: list[SegmentResult] = members) -> str:
            tags = merge_tags(*(getattr(r, field) for r in members))
            return f"{money(value, model.currency)} {format_tags(tags)}"

        cells = (cell(tam, "tam_tags"), cell(sam, "sam_tags"), cell(som, "som_tags"))
        lines.append(f"| {STREAM_NAMES[stream]} | " + " | ".join(cells) + " |")
    return lines


def _anchor_row(model: Model, check: AnchorCheck) -> str:
    """Render one top-down check as a markdown table row.

    Args:
        model: The validated model.
        check: The anchor check.

    Returns:
        One pipe-table row.
    """
    anchor = check.anchor
    ratio = "n/a" if check.ratio is None else f"{check.ratio:.2f}"
    cells = (
        anchor.label,
        _amount(model, anchor.value.value, anchor.value.tags),
        _tagged_percent(anchor.scope_share),
        _amount(model, check.comparable, check.tags),
        ratio,
        "Yes" if check.within else "No",
    )
    return "| " + " | ".join(cells) + " |"


def _heading(model: Model) -> str:
    """Return the bottom-up table heading for the model's mode.

    Args:
        model: The validated model.

    Returns:
        A level-3 markdown heading.
    """
    if model.mode == "revenue":
        return f"### Bottom-up model ({model.year}, {model.currency})"
    suffix = f"; displaced value in {model.currency}" if model.priced else ""
    return f"### Bottom-up adoption model ({model.year}, {model.unit_label}{suffix})"


def render_markdown(model: Model, result: ModelResult, source_name: str) -> str:
    """Render the model as markdown for market-sizing.md.

    Args:
        model: The validated model.
        result: Its results.
        source_name: File name of the assumptions file, for the provenance note.

    Returns:
        Markdown text: the bottom-up table and, when anchors exist, the
        top-down cross-check table.
    """
    header = (
        "| Segment | Units/yr | Attach | ASP | Serviceable | Obtainable | TAM | SAM | SOM |"
        if model.mode == "revenue"
        else "| Segment | Base/yr | Adoption | Value per adopter | Serviceable | Obtainable "
        "| TAM | SAM | SOM |"
    )
    lines = [
        f"<!-- Generated by market_model.py from {source_name}. Edit the TOML and re-run; "
        "do not hand-edit this block. Derived values carry the tags of their inputs. -->",
        "",
        _heading(model),
        "",
        header,
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        *(_segment_row(model, seg) for seg in result.segments),
        _total_row(model, result),
        *_stream_lines(model, result),
    ]
    if result.anchors:
        ratio_note = (
            format_tags(model.max_ratio_tags)
            if model.max_ratio_tags
            else "(meta.max_ratio, untagged)"
        )
        lines += [
            "",
            "### Top-down cross-check",
            "",
            f"Tolerance: the bottom-up TAM should lie within a factor of {model.max_ratio:g} "
            f"{ratio_note} of each comparable top-down figure.",
            "",
            "| Anchor | Value | Scope share | Comparable TAM | Bottom-up ÷ top-down "
            "| Within tolerance |",
            "| --- | --- | --- | --- | --- | --- |",
            *(_anchor_row(model, check) for check in result.anchors),
        ]
    return "\n".join(lines) + "\n"


def result_to_dict(
    model: Model, result: ModelResult, host_text: str | None = None
) -> dict[str, Any]:
    """Convert the results to a JSON-ready dictionary.

    ``totals.counts`` is ``None`` when the segments count different units;
    ``totals.counts_by_unit`` always holds the per-unit totals.

    Args:
        model: The validated model.
        result: Its results.
        host_text: The host document, for the unused-tag list.

    Returns:
        Plain dictionaries, lists, strings, numbers, booleans and ``None``.
    """
    counts = (
        None
        if result.tam_count is None
        else {"tam": result.tam_count, "sam": result.sam_count, "som": result.som_count}
    )
    return {
        "currency": model.currency,
        "year": model.year,
        "mode": model.mode,
        "unit_label": model.unit_label,
        "priced": model.priced,
        "max_ratio": model.max_ratio,
        "segments": [
            {
                "name": seg.segment.name,
                "unit_label": unit_of(model, seg.segment),
                "stream": seg.segment.stream,
                "tam": seg.tam,
                "sam": seg.sam,
                "som": seg.som,
                "counts": {"tam": seg.tam_count, "sam": seg.sam_count, "som": seg.som_count},
                "tags": {
                    "tam": list(seg.tam_tags),
                    "sam": list(seg.sam_tags),
                    "som": list(seg.som_tags),
                },
            }
            for seg in result.segments
        ],
        "totals": {
            "tam": result.tam,
            "sam": result.sam,
            "som": result.som,
            "counts": counts,
            "counts_by_unit": {
                label: {"tam": tam, "sam": sam, "som": som}
                for label, tam, sam, som in result.counts_by_unit
            },
            "tags": list(result.tags),
        },
        "streams": {
            stream: {"tam": tam, "sam": sam, "som": som} for stream, tam, sam, som in result.streams
        },
        "anchors": [
            {
                "label": check.anchor.label,
                "comparable": check.comparable,
                "ratio": check.ratio,
                "within": check.within,
                "tags": list(check.tags),
            }
            for check in result.anchors
        ],
        "unused_tags": list(unused_tags(model, host_text)),
    }


def warnings_for(
    model: Model, result: ModelResult, host_text: str | None = None
) -> tuple[str, ...]:
    """List non-fatal findings: anchors outside tolerance and unused tags.

    Args:
        model: The validated model.
        result: Its results.
        host_text: The host document, so tags cited only in its prose count.

    Returns:
        Human-readable warnings.
    """
    anchor_warnings = tuple(
        f"anchor {check.anchor.label!r}: bottom-up TAM is outside the {model.max_ratio:g}x "
        "tolerance of the comparable top-down figure; explain the gap or revise the inputs"
        for check in result.anchors
        if not check.within
    )
    tag_warnings = tuple(f"unused tag {tag} in [tags]" for tag in unused_tags(model, host_text))
    return anchor_warnings + tag_warnings


# --- I/O edge ----------------------------------------------------------------------


def read_model(path: Path) -> Model:
    """Read and validate an assumptions file.

    Args:
        path: Path to the TOML file.

    Returns:
        The validated model.

    Raises:
        InputError: When the file cannot be read or is not valid TOML.
        ModelError: When the TOML breaks a model rule.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(f"cannot read {path}: {exc.strerror or exc}") from exc
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise InputError(f"invalid TOML in {path}: {exc}") from exc
    return parse_model(data)


def read_host(path: Path | None, model_path: Path) -> str | None:
    """Read the host document named by ``--host``, else ``market-sizing.md`` beside the model.

    Args:
        path: The ``--host`` path, or ``None``.
        model_path: The model file, whose folder holds the default host.

    Returns:
        The host text, or ``None`` when no host was named and none sits beside the model.

    Raises:
        InputError: When the named host cannot be read.
    """
    target = path if path is not None else model_path.with_name(HOST_NAME)
    if path is None and not target.is_file():
        return None
    try:
        return target.read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(f"cannot read {target}: {exc.strerror or exc}") from exc


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser.

    Returns:
        The argument parser.
    """
    parser = argparse.ArgumentParser(
        prog="market_model.py",
        description="Bottom-up TAM/SAM/SOM (revenue or adoption) from a tagged TOML file.",
    )
    parser.add_argument(
        "model", help="assumptions file, e.g. docs/product-research/concept/market-model.toml"
    )
    parser.add_argument("--json", action="store_true", help="print JSON instead of markdown")
    parser.add_argument(
        "--strict", action="store_true", help="exit 1 when a top-down anchor is out of tolerance"
    )
    parser.add_argument(
        "--host",
        type=Path,
        help="host document whose prose citations count as tag uses "
        f"(default: {HOST_NAME} beside the model)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments without the program name; ``None`` uses ``sys.argv``.

    Returns:
        The process exit code (0, 1 or 2).
    """
    args = build_parser().parse_args(argv)
    path = Path(args.model)
    try:
        model = read_model(path)
        host_text = read_host(args.host, path)
    except InputError as exc:
        print(f"market_model: {exc}", file=sys.stderr)
        return 2
    except ModelError as exc:
        for error in exc.errors:
            print(f"market_model: error: {error}", file=sys.stderr)
        return 1
    result = evaluate(model)
    for warning in warnings_for(model, result, host_text):
        print(f"market_model: warning: {warning}", file=sys.stderr)
    if args.json:
        print(json.dumps(result_to_dict(model, result, host_text), indent=2))
    else:
        print(render_markdown(model, result, path.name), end="")
    outside = any(not check.within for check in result.anchors)
    return 1 if args.strict and outside else 0


if __name__ == "__main__":
    raise SystemExit(main())
