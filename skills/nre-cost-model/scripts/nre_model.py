#!/usr/bin/env python3
"""NRE cost model for the nre-cost-model skill.

Reads a TOML inputs file with one or more scenarios. The first scenario
follows the project's pilot kind (``npu-state show --json``: ``pilot``):
an open shuttle, an FPGA prototype, a commercial shuttle, or no tape-out at
all (soft IP). A production full-mask scenario is optional. Each scenario lists
cost lines as ``quantity x unit cost``; every number carries evidence tags
(``S#`` cited source, ``A#`` assumption; one tag or a list) as the Phase 1
contract (§4) requires.

The script converts currencies with tagged rates, applies minimum charges
(for example a minimum billable MPW area), repeats per-round lines for
recurring shuttle rounds (for example a yearly course run), rolls costs up by
category, adds a tagged contingency, and computes the break-even volume
(commercial products with unit revenue), the cost per adopter (open-source,
academic or internal projects), or how licence fees and royalties recover the
NRE (an ``ip-licensing`` business)::

    charged quantity = max(quantity, minimum)
    line cost        = charged quantity x unit cost x fx rate x rounds (per-round lines)
    total NRE        = subtotal x (1 + contingency)
    break-even       = ceil(total NRE / (ASP - unit cost))
    cost per adopter = total NRE / adopters
    fee licensees    = ceil(total NRE / licence fee)
    royalty units    = ceil(max(0, total NRE - licence fee x licensees) / royalty)

Derived numbers are printed with the union of their input tags, so the output
can be pasted into ``docs/product-research/concept/nre-cost-model.md``.

Usage::

    python3 nre_model.py docs/product-research/concept/nre-inputs.toml [--json]
        [--host docs/product-research/concept/nre-cost-model.md]

A tag defined in ``[tags]`` counts as used when a number carries it, when
another tag's text cites it, or when the host document (``--host``, default
``nre-cost-model.md`` next to the inputs) cites it outside its own definition.

Exit codes follow contract §7: 0 success, 1 invalid inputs, 2 usage error
(unreadable file or invalid TOML).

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
SLUG_RE = re.compile(r"[a-z0-9][a-z0-9-]*")

# Fixed cost categories, in report order. "EDA tools" stays in the list even
# for an open flow (licence cost zero) so the zero is explicit, not forgotten.
# "Qualification" holds AEC-Q100 and similar stress-test campaigns (automotive).
CATEGORIES: tuple[str, ...] = (
    "Silicon",
    "EDA tools",
    "IP licences",
    "Packaging",
    "Test",
    "Qualification",
    "Boards",
    "Compute",
    "People",
    "Other",
)

# Scenario kinds: the four pilot kinds of npu-state, plus production.
KINDS: tuple[str, ...] = ("open-shuttle", "commercial-shuttle", "fpga", "none", "production")
# Kinds that make no chip, so Silicon cost lines are suspicious.
NO_SILICON_KINDS = frozenset({"fpga", "none"})

_SCALES: tuple[tuple[float, str], ...] = ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K"))
#: A tag mentioned in free text, bracketed or not: S1, [A2], (S3).
TAG_MENTION_RE = re.compile(r"(?<![A-Za-z0-9])([SA][1-9][0-9]*)(?![0-9])")
#: A bracketed citation in a markdown document.
CITATION_RE = re.compile(r"\[([SA][1-9][0-9]*)\]")
#: The leading tag of a Sources or Assumptions list item, which defines it.
DEFINITION_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s*\[[SA][1-9][0-9]*\]")
HOST_NAME = "nre-cost-model.md"

Errors = tuple[str, ...]
Tags = tuple[str, ...]


class ModelError(Exception):
    """The inputs parsed as TOML but break the model rules.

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
    """The inputs file could not be read or is not valid TOML."""


@dataclass(frozen=True)
class Tagged:
    """A number with its evidence tags.

    Attributes:
        value: The number itself.
        tags: ``S#`` and ``A#`` tags without brackets, sorted and unique.
    """

    value: float
    tags: Tags


@dataclass(frozen=True)
class Line:
    """One cost line.

    Attributes:
        category: One of :data:`CATEGORIES`.
        item: What is bought or spent.
        quantity: How many (tiles, mm², wafers, people-months, ...).
        unit_cost: Cost of one unit, in ``currency``.
        currency: Currency of ``unit_cost``.
        per_round: Whether the line repeats in every round of the scenario.
        minimum: Minimum billable quantity, if the seller has one.
    """

    category: str
    item: str
    quantity: Tagged
    unit_cost: Tagged
    currency: str
    per_round: bool = False
    minimum: Tagged | None = None


@dataclass(frozen=True)
class Economics:
    """Per-unit economics for the break-even volume.

    Attributes:
        asp: Average selling price per unit, base currency.
        unit_cost: Cost per shipped unit (die, package, test), base currency.
    """

    asp: Tagged
    unit_cost: Tagged


@dataclass(frozen=True)
class Adoption:
    """Adoption count for a cost per adopter (no unit revenue).

    Attributes:
        label: What one adopter is, singular (``tape-out``, ``user``, ``course``).
        count: Expected adopters over the scenario.
    """

    label: str
    count: Tagged


@dataclass(frozen=True)
class Licensing:
    """Licence fees and royalties that recover the NRE (``ip-licensing``).

    Attributes:
        licence_fee: Upfront fee per licensee (per licensed design), or ``None``.
        licensees: Expected licensees over the scenario, or ``None``.
        royalty: Royalty per unit the licensees ship, or ``None``.
    """

    licence_fee: Tagged | None
    licensees: Tagged | None
    royalty: Tagged | None


@dataclass(frozen=True)
class LicensingResult:
    """How licence fees and royalties recover one scenario's NRE.

    Attributes:
        licensing: The inputs.
        fee_licensees: Licensees whose fees alone cover the NRE, or ``None``.
        fees: Fee income from the expected licensees, or ``None``.
        remaining: NRE left after that fee income (the whole NRE without it).
        royalty_units: Royalty-bearing units that recover ``remaining``, or ``None``.
    """

    licensing: Licensing
    fee_licensees: int | None
    fees: float | None
    remaining: float
    royalty_units: int | None


@dataclass(frozen=True)
class Scenario:
    """One NRE scenario (pilot, recurring rounds, production, ...).

    Attributes:
        id: Lower-case slug, for example ``pilot-tt-ihp``.
        name: Human-readable name.
        contingency: Fraction added on top of the subtotal.
        lines: Cost lines in file order.
        economics: Optional per-unit economics for the break-even volume.
        kind: One of :data:`KINDS`, or ``None`` when not declared.
        rounds: Number of rounds that per-round lines repeat, or ``None``.
        adoption: Optional adoption count for a cost per adopter.
        licensing: Optional licence fees and royalties (``ip-licensing``).
    """

    id: str
    name: str
    contingency: Tagged
    lines: tuple[Line, ...]
    economics: Economics | None
    kind: str | None = None
    rounds: Tagged | None = None
    adoption: Adoption | None = None
    licensing: Licensing | None = None


@dataclass(frozen=True)
class Model:
    """Validated NRE inputs.

    Attributes:
        currency: Base currency code for every total.
        tags: ``(tag, description)`` pairs from the ``[tags]`` table.
        fx: ``(currency, rate to base)`` pairs from the ``[fx]`` table.
        scenarios: Scenarios in file order.
    """

    currency: str
    tags: tuple[tuple[str, str], ...]
    fx: tuple[tuple[str, Tagged], ...]
    scenarios: tuple[Scenario, ...]


@dataclass(frozen=True)
class LineResult:
    """Cost of one line in the base currency.

    Attributes:
        line: The input line.
        cost: ``charged x unit_cost x rate x rounds``.
        tags: Tags behind ``cost``.
        charged: Quantity charged (the minimum when it binds).
    """

    line: Line
    cost: float
    tags: Tags
    charged: float = 0.0


@dataclass(frozen=True)
class ScenarioResult:
    """Totals for one scenario.

    Attributes:
        scenario: The input scenario.
        lines: Per-line results.
        by_category: ``(category, cost)`` in :data:`CATEGORIES` order, only for
            categories that have lines.
        subtotal: Sum of line costs.
        contingency: Contingency amount.
        total: Subtotal plus contingency.
        tags: Tags behind ``total``.
        break_even: Break-even units, or ``None``.
        margin: Unit margin (ASP minus unit cost), or ``None`` without economics.
        notes: Findings worth a sentence in the document.
        cost_per_adopter: Total divided by the adoption count, or ``None``.
        licensing: How licence fees and royalties recover the total, or ``None``.
    """

    scenario: Scenario
    lines: tuple[LineResult, ...]
    by_category: tuple[tuple[str, float], ...]
    subtotal: float
    contingency: float
    total: float
    tags: Tags
    break_even: int | None
    margin: float | None
    notes: tuple[str, ...]
    cost_per_adopter: float | None = None
    licensing: LicensingResult | None = None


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
    """Render tags in the bracketed document form, for example ``[S1][A2]``.

    Args:
        tags: Tags without brackets.

    Returns:
        The bracketed tags; an empty string for none.
    """
    return "".join(f"[{tag}]" for tag in tags)


def human(value: float) -> str:
    """Format a number with a K/M/B/T suffix and two decimals.

    Args:
        value: Any finite number.

    Returns:
        For example ``1.25 M`` or ``12.50``.
    """
    magnitude = abs(value)
    for threshold, suffix in _SCALES:
        if magnitude >= threshold:
            return f"{value / threshold:.2f} {suffix}"
    return f"{value:.2f}"


def money(value: float, currency: str) -> str:
    """Format a money value with its currency code.

    Args:
        value: Amount.
        currency: Currency code.

    Returns:
        For example ``USD 1.25 M``.
    """
    return f"{currency} {human(value)}"


def quantity_text(value: float) -> str:
    """Format a quantity: exact below 1,000, scaled above.

    Args:
        value: A quantity such as tiles, mm² or people-months.

    Returns:
        For example ``4``, ``18.5`` or ``1.50 K``.
    """
    return human(value) if abs(value) >= 1000 else f"{value:g}"


def percent(value: float) -> str:
    """Format a fraction as a percentage with up to four significant digits.

    Args:
        value: A fraction, for example ``0.2``.

    Returns:
        For example ``20%``.
    """
    return f"{value * 100:.4g}%"


def tagged_text(tagged: Tagged) -> str:
    """Render a tagged quantity, for example ``16 [A1]``.

    Args:
        tagged: The tagged value.

    Returns:
        The quantity text followed by its tags.
    """
    return f"{quantity_text(tagged.value)} {format_tags(tagged.tags)}"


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
    is_list = isinstance(raw, list)
    items = raw if is_list else [raw]
    if not items:
        return (), (f"{where} must name at least one tag",)
    errors = tuple(
        error
        for index, item in enumerate(items, start=1)
        for error in _check_tag(item, f"{where}[{index}]" if is_list else where, defined)
    )
    return ((), errors) if errors else (merge_tags(items), ())


def parse_tagged(
    raw: object,
    where: str,
    defined: frozenset[str],
    upper: float | None = None,
    positive: bool = False,
) -> tuple[Tagged | None, Errors]:
    """Parse ``{ value = ..., tag = "A1" }`` (or a tag list) into :class:`Tagged`.

    Args:
        raw: The raw TOML value.
        where: Dotted location for error messages.
        defined: Tags defined in the ``[tags]`` table.
        upper: Optional inclusive upper bound (``1`` for fractions).
        positive: Require a value strictly greater than zero.

    Returns:
        ``(Tagged, ())`` on success, else ``(None, errors)``.
    """
    if not isinstance(raw, Mapping):
        return None, (f'{where} must be a table like {{ value = 1.0, tag = "A1" }}',)
    value, errors = _number(raw.get("value"), f"{where}.value")
    if value is not None and positive and value <= 0:
        errors += (f"{where}.value must be > 0",)
    elif value is not None and value < 0:
        errors += (f"{where}.value must be >= 0",)
    if value is not None and upper is not None and value > upper:
        errors += (f"{where}.value must be <= {upper:g} (it is a fraction)",)
    tags, tag_errors = parse_tags_field(raw.get("tag"), f"{where}.tag", defined)
    errors += tag_errors
    if errors or value is None:
        return None, errors
    return Tagged(value, tags), ()


def _parse_currency(raw: object) -> tuple[str, Errors]:
    """Parse the base currency from ``[meta]``.

    Args:
        raw: The raw ``meta`` value (``None`` when absent).

    Returns:
        ``(currency, errors)``; ``USD`` when absent or invalid.
    """
    if raw is None:
        return "USD", ()
    if not isinstance(raw, Mapping):
        return "USD", ("[meta] must be a table",)
    currency = raw.get("currency", "USD")
    if not isinstance(currency, str) or not CURRENCY_RE.fullmatch(currency):
        return "USD", (f"meta.currency must be a three-letter code such as USD, got {currency!r}",)
    return currency, ()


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


def _parse_fx(
    raw: object, base: str, defined: frozenset[str]
) -> tuple[tuple[tuple[str, Tagged], ...], Errors]:
    """Parse the ``[fx]`` table of exchange rates to the base currency.

    Args:
        raw: The raw ``fx`` value (``None`` when absent).
        base: The base currency code.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(rates, errors)`` with ``(code, Tagged rate)`` pairs.
    """
    if raw is None:
        return (), ()
    if not isinstance(raw, Mapping):
        return (), ('[fx] must be a table of CODE = { value = rate, tag = "A1" }',)
    errors: Errors = ()
    rates: list[tuple[str, Tagged]] = []
    for code, value in raw.items():
        if not isinstance(code, str) or not CURRENCY_RE.fullmatch(code):
            errors += (f"fx.{code} is not a three-letter currency code",)
        elif code == base:
            errors += (f"fx.{code} is the base currency; remove it",)
        else:
            rate, rate_errors = parse_tagged(value, f"fx.{code}", defined, positive=True)
            errors += rate_errors
            if rate is not None:
                rates.append((code, rate))
    return tuple(rates), errors


def _parse_line(
    raw: object,
    where: str,
    base: str,
    rates: frozenset[str],
    defined: frozenset[str],
    has_rounds: bool,
) -> tuple[Line | None, Errors]:
    """Parse one ``[[scenario.line]]`` table.

    Args:
        raw: The raw table.
        where: Location prefix for error messages.
        base: The base currency code.
        rates: Currency codes that have an exchange rate.
        defined: Tags defined in ``[tags]``.
        has_rounds: Whether the scenario declares ``rounds``.

    Returns:
        ``(Line, ())`` on success, else ``(None, errors)``.
    """
    if not isinstance(raw, Mapping):
        return None, (f"{where} must be a table",)
    errors: Errors = ()
    category = raw.get("category")
    if category not in CATEGORIES:
        errors += (f"{where}.category must be one of {', '.join(CATEGORIES)}; got {category!r}",)
    item = raw.get("item")
    if not isinstance(item, str) or not item.strip():
        errors += (f"{where}.item must be a non-empty string",)
    quantity, quantity_errors = parse_tagged(raw.get("quantity"), f"{where}.quantity", defined)
    unit_cost, cost_errors = parse_tagged(raw.get("unit_cost"), f"{where}.unit_cost", defined)
    errors += quantity_errors + cost_errors
    currency = raw.get("currency", base)
    if not isinstance(currency, str):
        errors += (f"{where}.currency must be a currency code string",)
    elif currency != base and currency not in rates:
        errors += (f"{where}.currency {currency} has no rate in [fx]",)
    per_round = raw.get("per_round", False)
    if not isinstance(per_round, bool):
        errors += (f"{where}.per_round must be true or false",)
    elif per_round and not has_rounds:
        errors += (f"{where}.per_round needs scenario.rounds",)
    minimum, minimum_errors = (
        parse_tagged(raw["minimum"], f"{where}.minimum", defined)
        if "minimum" in raw
        else (None, ())
    )
    errors += minimum_errors
    if errors or quantity is None or unit_cost is None:
        return None, errors
    return Line(category, item, quantity, unit_cost, currency, per_round, minimum), ()


def _parse_economics(
    raw: object, where: str, defined: frozenset[str]
) -> tuple[Economics | None, Errors]:
    """Parse the optional ``[scenario.economics]`` table.

    Args:
        raw: The raw table (``None`` when absent).
        where: Location prefix for error messages.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(Economics or None, errors)``.
    """
    if raw is None:
        return None, ()
    if not isinstance(raw, Mapping):
        return None, (f"{where} must be a table",)
    asp, asp_errors = parse_tagged(raw.get("asp"), f"{where}.asp", defined)
    cost, cost_errors = parse_tagged(raw.get("unit_cost"), f"{where}.unit_cost", defined)
    if asp is None or cost is None:
        return None, asp_errors + cost_errors
    return Economics(asp, cost), ()


def _parse_adoption(
    raw: object, where: str, defined: frozenset[str]
) -> tuple[Adoption | None, Errors]:
    """Parse the optional ``[scenario.adoption]`` table.

    Args:
        raw: The raw table (``None`` when absent).
        where: Location prefix for error messages.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(Adoption or None, errors)``.
    """
    if raw is None:
        return None, ()
    if not isinstance(raw, Mapping):
        return None, (f"{where} must be a table",)
    label = raw.get("label")
    errors: Errors = ()
    if not isinstance(label, str) or not label.strip():
        errors += (f"{where}.label must name one adopter, such as tape-out or user",)
    count, count_errors = parse_tagged(raw.get("count"), f"{where}.count", defined, positive=True)
    errors += count_errors
    if errors or count is None:
        return None, errors
    return Adoption(label, count), ()  # type: ignore[arg-type]


def _parse_licensing(
    raw: object, where: str, defined: frozenset[str]
) -> tuple[Licensing | None, Errors]:
    """Parse the optional ``[scenario.licensing]`` table.

    Args:
        raw: The raw table (``None`` when absent).
        where: Location prefix for error messages.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(Licensing or None, errors)``.
    """
    if raw is None:
        return None, ()
    if not isinstance(raw, Mapping):
        return None, (f"{where} must be a table",)
    if "licence_fee" not in raw and "royalty" not in raw:
        return None, (f"{where} needs licence_fee, royalty or both",)
    if "licensees" in raw and "licence_fee" not in raw:
        return None, (f"{where}.licensees needs licence_fee",)
    parsed = {
        key: parse_tagged(raw[key], f"{where}.{key}", defined, positive=key != "licensees")
        if key in raw
        else (None, ())
        for key in ("licence_fee", "licensees", "royalty")
    }
    errors = tuple(error for _, field_errors in parsed.values() for error in field_errors)
    licensees = parsed["licensees"][0]
    if licensees is not None and not licensees.value.is_integer():
        errors += (f"{where}.licensees.value must be a whole number",)
    if errors:
        return None, errors
    return Licensing(parsed["licence_fee"][0], licensees, parsed["royalty"][0]), ()


def _parse_rounds(raw: object, where: str, defined: frozenset[str]) -> tuple[Tagged | None, Errors]:
    """Parse the optional ``rounds`` of a scenario: a whole number of at least one.

    Args:
        raw: The raw value (``None`` when absent).
        where: Location for error messages.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(Tagged or None, errors)``.
    """
    if raw is None:
        return None, ()
    rounds, errors = parse_tagged(raw, where, defined)
    if rounds is not None and (rounds.value < 1 or not rounds.value.is_integer()):
        return None, (f"{where}.value must be a whole number >= 1",)
    return rounds, errors


def _parse_kind(raw: object, where: str) -> tuple[str | None, Errors]:
    """Parse the optional scenario ``kind``.

    Args:
        raw: The raw value (``None`` when absent).
        where: Location for error messages.

    Returns:
        ``(kind or None, errors)``.
    """
    if raw is None or raw in KINDS:
        return raw, ()  # type: ignore[return-value]
    return None, (f"{where} must be one of {', '.join(KINDS)}; got {raw!r}",)


def _parse_scenario(
    raw: object, index: int, base: str, rates: frozenset[str], defined: frozenset[str]
) -> tuple[Scenario | None, Errors]:
    """Parse one ``[[scenario]]`` table with its lines and optional blocks.

    Args:
        raw: The raw table.
        index: 1-based position, for error messages.
        base: The base currency code.
        rates: Currency codes that have an exchange rate.
        defined: Tags defined in ``[tags]``.

    Returns:
        ``(Scenario, ())`` on success, else ``(None, errors)``.
    """
    where = f"scenario[{index}]"
    if not isinstance(raw, Mapping):
        return None, (f"{where} must be a table",)
    errors: Errors = ()
    ident = raw.get("id")
    if not isinstance(ident, str) or not SLUG_RE.fullmatch(ident):
        errors += (f"{where}.id must be a lower-case slug such as pilot-open, got {ident!r}",)
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        errors += (f"{where}.name must be a non-empty string",)
    kind, kind_errors = _parse_kind(raw.get("kind"), f"{where}.kind")
    contingency, contingency_errors = parse_tagged(
        raw.get("contingency"), f"{where}.contingency", defined, 1.0
    )
    rounds, rounds_errors = _parse_rounds(raw.get("rounds"), f"{where}.rounds", defined)
    errors += kind_errors + contingency_errors + rounds_errors
    raw_lines = raw.get("line")
    lines: tuple[Line, ...] = ()
    if not isinstance(raw_lines, list) or not raw_lines:
        errors += (f"{where} needs at least one [[scenario.line]] table",)
    else:
        has_rounds = "rounds" in raw
        parsed = [
            _parse_line(item, f"{where}.line[{j}]", base, rates, defined, has_rounds)
            for j, item in enumerate(raw_lines, start=1)
        ]
        lines = tuple(item for item, _ in parsed if item is not None)
        errors += tuple(error for _, item_errors in parsed for error in item_errors)
    economics, economics_errors = _parse_economics(
        raw.get("economics"), f"{where}.economics", defined
    )
    adoption, adoption_errors = _parse_adoption(raw.get("adoption"), f"{where}.adoption", defined)
    licensing, licensing_errors = _parse_licensing(
        raw.get("licensing"), f"{where}.licensing", defined
    )
    errors += economics_errors + adoption_errors + licensing_errors
    if errors or contingency is None:
        return None, errors
    return (
        Scenario(ident, name, contingency, lines, economics, kind, rounds, adoption, licensing),
        (),
    )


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
        raise ModelError(("the inputs must be a TOML table",))
    currency, errors = _parse_currency(data.get("meta"))
    tags, tag_errors = _parse_tags(data.get("tags"))
    defined = frozenset(tag for tag, _ in tags)
    fx, fx_errors = _parse_fx(data.get("fx"), currency, defined)
    errors += tag_errors + fx_errors
    raw_scenarios = data.get("scenario")
    scenarios: tuple[Scenario, ...] = ()
    if not isinstance(raw_scenarios, list) or not raw_scenarios:
        errors += ("the inputs need at least one [[scenario]] table",)
    else:
        rates = frozenset(code for code, _ in fx)
        parsed = [
            _parse_scenario(item, i, currency, rates, defined)
            for i, item in enumerate(raw_scenarios, start=1)
        ]
        scenarios = tuple(item for item, _ in parsed if item is not None)
        errors += tuple(error for _, item_errors in parsed for error in item_errors)
        ids = [item.id for item in scenarios]
        errors += tuple(
            f"duplicate scenario id {ident!r}"
            for ident in sorted({i for i in ids if ids.count(i) > 1})
        )
    if errors:
        raise ModelError(errors)
    return Model(currency, tags, fx, scenarios)


# --- arithmetic --------------------------------------------------------------------


def evaluate_line(model: Model, line: Line, rounds: Tagged | None = None) -> LineResult:
    """Cost one line in the base currency.

    Args:
        model: The validated model (for exchange rates).
        line: The line to cost.
        rounds: The scenario's rounds; applied only to per-round lines.

    Returns:
        The line cost, the tags behind it and the charged quantity.
    """
    rate = dict(model.fx).get(line.currency)
    binding = line.minimum is not None and line.minimum.value > line.quantity.value
    charged = line.minimum.value if binding else line.quantity.value  # type: ignore[union-attr]
    repeat = rounds if line.per_round and rounds is not None else None
    cost = charged * line.unit_cost.value
    cost *= rate.value if rate is not None else 1.0
    cost *= repeat.value if repeat is not None else 1.0
    tags = merge_tags(
        line.quantity.tags,
        line.unit_cost.tags,
        rate.tags if rate is not None else (),
        line.minimum.tags if binding else (),  # type: ignore[union-attr]
        repeat.tags if repeat is not None else (),
    )
    return LineResult(line, cost, tags, charged)


def category_totals(lines: Sequence[LineResult]) -> tuple[tuple[str, float], ...]:
    """Roll line costs up by category.

    Args:
        lines: Costed lines.

    Returns:
        ``(category, cost)`` pairs in :data:`CATEGORIES` order, only for
        categories that have at least one line.
    """
    present = {result.line.category for result in lines}
    return tuple(
        (category, sum(r.cost for r in lines if r.line.category == category))
        for category in CATEGORIES
        if category in present
    )


def break_even_units(total: float, economics: Economics) -> tuple[int | None, float]:
    """Compute the smallest volume whose unit margin covers the NRE.

    Args:
        total: Total NRE in the base currency.
        economics: ASP and unit cost.

    Returns:
        ``(units, margin)``; ``units`` is ``None`` when the margin is not
        positive. ``ceil`` can overshoot by one unit when the quotient carries
        floating-point noise (100 / 0.1), so one unit is taken back when the
        smaller volume already covers the NRE.
    """
    margin = economics.asp.value - economics.unit_cost.value
    if margin <= 0:
        return None, margin
    units = math.ceil(total / margin)
    if units > 0 and (units - 1) * margin >= total:
        units -= 1
    return units, margin


def _cover(amount: float, per_unit: float) -> int:
    """Return the smallest whole count whose ``count x per_unit`` covers ``amount``.

    Args:
        amount: What must be covered, >= 0.
        per_unit: Value of one unit, > 0.

    Returns:
        The count; one is taken back when ``ceil`` overshoots on floating-point noise.
    """
    count = math.ceil(amount / per_unit)
    return count - 1 if count > 0 and (count - 1) * per_unit >= amount else count


def evaluate_licensing(total: float, licensing: Licensing) -> LicensingResult:
    """Work out how licence fees and royalties recover a total NRE.

    Args:
        total: Total NRE in the base currency.
        licensing: Fee per licensee, expected licensees and royalty per unit.

    Returns:
        Licensees that fees alone need, the fee income, the NRE left after it
        and the royalty-bearing units that recover the rest.
    """
    fee, count, royalty = licensing.licence_fee, licensing.licensees, licensing.royalty
    fees = fee.value * count.value if fee is not None and count is not None else None
    remaining = max(0.0, total - fees) if fees is not None else total
    return LicensingResult(
        licensing,
        _cover(total, fee.value) if fee is not None else None,
        fees,
        remaining,
        _cover(remaining, royalty.value) if royalty is not None else None,
    )


def _scenario_notes(scenario: Scenario, lines: Sequence[LineResult], units: int | None) -> Tags:
    """Collect the findings a scenario's numbers imply.

    Args:
        scenario: The scenario.
        lines: Its costed lines.
        units: Break-even units, or ``None``.

    Returns:
        Notes worth a sentence in the document.
    """
    notes: list[str] = []
    silicon = any(r.line.category == "Silicon" and r.cost > 0 for r in lines)
    if scenario.kind in NO_SILICON_KINDS and silicon:
        notes.append(
            f"a {scenario.kind} scenario has Silicon cost lines; an FPGA or no-tape-out pilot "
            "carries no mask or shuttle cost"
        )
    if scenario.economics is not None and units is None:
        notes.append("unit margin (ASP minus unit cost) is not positive: no break-even volume")
    return tuple(notes)


def evaluate_scenario(model: Model, scenario: Scenario) -> ScenarioResult:
    """Cost a whole scenario.

    Args:
        model: The validated model.
        scenario: The scenario to cost.

    Returns:
        Line costs, category roll-up, contingency, total, break-even and cost
        per adopter.
    """
    lines = tuple(evaluate_line(model, line, scenario.rounds) for line in scenario.lines)
    subtotal = sum(result.cost for result in lines)
    contingency = subtotal * scenario.contingency.value
    total = subtotal + contingency
    tags = merge_tags(*(result.tags for result in lines), scenario.contingency.tags)
    units, margin = (
        break_even_units(total, scenario.economics)
        if scenario.economics is not None
        else (None, None)
    )
    per_adopter = total / scenario.adoption.count.value if scenario.adoption is not None else None
    licensing = (
        evaluate_licensing(total, scenario.licensing) if scenario.licensing is not None else None
    )
    return ScenarioResult(
        scenario,
        lines,
        category_totals(lines),
        subtotal,
        contingency,
        total,
        tags,
        units,
        margin,
        _scenario_notes(scenario, lines, units),
        per_adopter,
        licensing,
    )


def evaluate(model: Model) -> tuple[ScenarioResult, ...]:
    """Cost every scenario.

    Args:
        model: The validated model.

    Returns:
        One result per scenario, in file order.
    """
    return tuple(evaluate_scenario(model, scenario) for scenario in model.scenarios)


def host_citations(text: str) -> frozenset[str]:
    """Return the tags a host document cites, outside their own definition lines.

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

    A tag is used when a number carries it, when another tag's text cites it,
    or when the host document cites it outside its own definition line.

    Args:
        model: The validated model.
        host_text: The host document (``nre-cost-model.md``), if read.

    Returns:
        Unused tags, sorted.
    """
    values: list[Tagged] = [rate for _, rate in model.fx]
    for scenario in model.scenarios:
        values.append(scenario.contingency)
        values += [v for line in scenario.lines for v in (line.quantity, line.unit_cost)]
        values += [line.minimum for line in scenario.lines if line.minimum is not None]
        if scenario.rounds is not None:
            values.append(scenario.rounds)
        if scenario.economics is not None:
            values += [scenario.economics.asp, scenario.economics.unit_cost]
        if scenario.adoption is not None:
            values.append(scenario.adoption.count)
        if scenario.licensing is not None:
            lic = scenario.licensing
            values += [v for v in (lic.licence_fee, lic.licensees, lic.royalty) if v is not None]
    used = {tag for value in values for tag in value.tags}
    used |= {
        cited for tag, text in model.tags for cited in TAG_MENTION_RE.findall(text) if cited != tag
    }
    used |= host_citations(host_text) if host_text is not None else frozenset()
    return merge_tags(tag for tag, _ in model.tags if tag not in used)


# --- rendering ---------------------------------------------------------------------


def _quantity_cell(result: LineResult, rounds: Tagged | None) -> str:
    """Render the quantity cell: minimum charge and rounds when they apply.

    Args:
        result: The costed line.
        rounds: The scenario's rounds, or ``None``.

    Returns:
        For example ``16 [A1] per round × 3 [A5] rounds``.
    """
    line = result.line
    text = tagged_text(line.quantity)
    if line.minimum is not None and line.minimum.value > line.quantity.value:
        text += f" (minimum {tagged_text(line.minimum)} charged)"
    if line.per_round and rounds is not None:
        text += f" per round × {tagged_text(rounds)} rounds"
    return text


def _line_row(result: LineResult, currency: str, rounds: Tagged | None) -> str:
    """Render one cost line as a table row.

    Args:
        result: The costed line.
        currency: Base currency code.
        rounds: The scenario's rounds, or ``None``.

    Returns:
        One pipe-table row.
    """
    line = result.line
    cells = (
        line.category,
        line.item,
        _quantity_cell(result, rounds),
        f"{money(line.unit_cost.value, line.currency)} {format_tags(line.unit_cost.tags)}",
        money(result.cost, currency),
        format_tags(result.tags),
    )
    return "| " + " | ".join(cells) + " |"


def _economics_tags(result: ScenarioResult) -> Tags:
    """Tags behind the break-even figure.

    Args:
        result: A scenario result with economics.

    Returns:
        The total's tags plus the ASP and unit-cost tags.
    """
    economics = result.scenario.economics
    extra = () if economics is None else (*economics.asp.tags, *economics.unit_cost.tags)
    return merge_tags(result.tags, extra)


def _adoption_tags(result: ScenarioResult) -> Tags:
    """Tags behind the cost per adopter.

    Args:
        result: A scenario result with an adoption block.

    Returns:
        The total's tags plus the adoption count's tags.
    """
    adoption = result.scenario.adoption
    return merge_tags(result.tags, adoption.count.tags if adoption is not None else ())


def _licensing_tags(result: ScenarioResult) -> tuple[Tags, Tags, Tags]:
    """Tags behind the fee-licensee count, the NRE left and the royalty-unit count.

    Args:
        result: A scenario result with a licensing block.

    Returns:
        ``(fee tags, remaining tags, royalty tags)``.
    """
    lic = result.licensing.licensing  # type: ignore[union-attr]
    fee = merge_tags(result.tags, lic.licence_fee.tags if lic.licence_fee else ())
    income = merge_tags(*(v.tags for v in (lic.licence_fee, lic.licensees) if v is not None))
    remaining = merge_tags(result.tags, income)
    royalty = merge_tags(remaining, lic.royalty.tags if lic.royalty else ())
    return fee, remaining, royalty


def _licensing_lines(result: ScenarioResult, currency: str) -> list[str]:
    """Render how licence fees and royalties recover the scenario's NRE.

    Args:
        result: The scenario result.
        currency: Base currency code.

    Returns:
        Markdown lines; none without a licensing block.
    """
    outcome = result.licensing
    if outcome is None:
        return []
    lic = outcome.licensing
    fee_tags, remaining_tags, royalty_tags = _licensing_tags(result)
    lines: list[str] = []
    if lic.licence_fee is not None:
        lines += [
            "",
            f"Licence fees: {money(lic.licence_fee.value, currency)} "
            f"{format_tags(lic.licence_fee.tags)} per licensee; fees alone recover the NRE at "
            f"{outcome.fee_licensees:,} licensees {format_tags(fee_tags)}.",
        ]
    if lic.licensees is not None and lic.licence_fee is not None:
        income = merge_tags(lic.licence_fee.tags, lic.licensees.tags)
        lines += [
            "",
            f"With {tagged_text(lic.licensees)} licensees, fees bring "
            f"{money(outcome.fees or 0.0, currency)} {format_tags(income)}; the NRE left to "
            f"recover is {money(outcome.remaining, currency)} {format_tags(remaining_tags)}.",
        ]
    if lic.royalty is not None:
        head = f"Royalties: {tagged_text_money(lic.royalty, currency)} per licensee unit; "
        body = (
            "the licence fees already cover the NRE, so every royalty is margin."
            if outcome.remaining <= 0
            else f"the NRE left is recovered after {outcome.royalty_units:,} royalty-bearing units "
            f"{format_tags(royalty_tags)}."
        )
        lines += ["", head + body]
    return lines


def tagged_text_money(tagged: Tagged, currency: str) -> str:
    """Render a tagged money value, for example ``USD 0.40 [A2]``.

    Args:
        tagged: An amount with tags.
        currency: Its currency code.

    Returns:
        The amount and its tags.
    """
    return f"{money(tagged.value, currency)} {format_tags(tagged.tags)}"


def _outcome_lines(result: ScenarioResult, currency: str) -> list[str]:
    """Render the break-even, cost-per-adopter and note lines of a scenario.

    Args:
        result: The scenario result.
        currency: Base currency code.

    Returns:
        Markdown lines (possibly none).
    """
    lines: list[str] = []
    economics = result.scenario.economics
    if result.break_even is not None and result.margin is not None and economics is not None:
        margin_tags = merge_tags(economics.asp.tags, economics.unit_cost.tags)
        lines += [
            "",
            f"Break-even: {result.break_even:,} units at a unit margin of "
            f"{money(result.margin, currency)} {format_tags(margin_tags)} "
            f"(ASP {money(economics.asp.value, currency)} {format_tags(economics.asp.tags)} "
            f"minus unit cost {money(economics.unit_cost.value, currency)} "
            f"{format_tags(economics.unit_cost.tags)}); the volume carries the tags "
            f"{format_tags(_economics_tags(result))}.",
        ]
    adoption = result.scenario.adoption
    if adoption is not None and result.cost_per_adopter is not None:
        lines += [
            "",
            f"Cost per {adoption.label}: {money(result.cost_per_adopter, currency)} "
            f"{format_tags(_adoption_tags(result))} (total NRE ÷ "
            f"{tagged_text(adoption.count)} {adoption.label}s).",
        ]
    lines += _licensing_lines(result, currency)
    lines += [f"\nNote: {note}." for note in result.notes]
    return lines


def _scenario_section(result: ScenarioResult, currency: str) -> list[str]:
    """Render the cost table, category roll-up and outcomes of one scenario.

    Args:
        result: The scenario result.
        currency: Base currency code.

    Returns:
        Markdown lines.
    """
    scenario = result.scenario
    kind = f" ({scenario.kind})" if scenario.kind else ""
    subtotal_tags = merge_tags(*(r.tags for r in result.lines))
    contingency = scenario.contingency
    lines = [
        f"### Scenario `{scenario.id}`{kind}: {scenario.name}",
        "",
        f"| Category | Item | Quantity | Unit cost | Cost ({currency}) | Tags |",
        "| --- | --- | --- | --- | --- | --- |",
        *(_line_row(r, currency, scenario.rounds) for r in result.lines),
        f"| **Subtotal** |  |  |  | **{money(result.subtotal, currency)}** "
        f"| {format_tags(subtotal_tags)} |",
        f"| Contingency | {percent(contingency.value)} {format_tags(contingency.tags)} "
        f"of subtotal |  |  | {money(result.contingency, currency)} | {format_tags(result.tags)} |",
        f"| **Total NRE** |  |  |  | **{money(result.total, currency)}** "
        f"| {format_tags(result.tags)} |",
        "",
        f"| Category | Cost ({currency}) | Share of subtotal | Tags |",
        "| --- | --- | --- | --- |",
    ]
    for category, cost in result.by_category:
        share = cost / result.subtotal if result.subtotal > 0 else 0.0
        tags = merge_tags(*(r.tags for r in result.lines if r.line.category == category))
        lines.append(
            f"| {category} | {money(cost, currency)} | {percent(share)} | {format_tags(tags)} |"
        )
    return lines + _outcome_lines(result, currency)


def _comparison_row(result: ScenarioResult, currency: str) -> str:
    """Render one row of the scenario comparison table.

    Args:
        result: The scenario result.
        currency: Base currency code.

    Returns:
        One pipe-table row.
    """
    largest = max(result.by_category, key=lambda pair: pair[1])[0]
    break_even = (
        "n/a"
        if result.break_even is None
        else f"{result.break_even:,} {format_tags(_economics_tags(result))}"
    )
    outcome = result.licensing
    if result.break_even is None and outcome is not None:
        fee_tags, _, royalty_tags = _licensing_tags(result)
        break_even = (
            f"{outcome.royalty_units:,} royalty units {format_tags(royalty_tags)}"
            if outcome.royalty_units is not None
            else f"{outcome.fee_licensees:,} licensees {format_tags(fee_tags)}"
        )
    adoption = result.scenario.adoption
    per_adopter = (
        "n/a"
        if adoption is None or result.cost_per_adopter is None
        else f"{money(result.cost_per_adopter, currency)} per {adoption.label} "
        f"{format_tags(_adoption_tags(result))}"
    )
    cells = (
        f"`{result.scenario.id}`",
        result.scenario.kind or "n/a",
        f"{money(result.total, currency)} {format_tags(result.tags)}",
        largest,
        break_even,
        per_adopter,
    )
    return "| " + " | ".join(cells) + " |"


def render_markdown(model: Model, results: Sequence[ScenarioResult], source_name: str) -> str:
    """Render every scenario and a comparison table as markdown.

    Args:
        model: The validated model.
        results: One result per scenario.
        source_name: File name of the inputs, for the provenance note.

    Returns:
        Markdown text for nre-cost-model.md.
    """
    lines = [
        f"<!-- Generated by nre_model.py from {source_name}. Edit the TOML and re-run; "
        "do not hand-edit this block. Derived values carry the tags of their inputs. -->",
        "",
    ]
    for result in results:
        lines += [*_scenario_section(result, model.currency), ""]
    lines += [
        "### Scenario comparison",
        "",
        f"| Scenario | Kind | Total NRE ({model.currency}) | Largest category "
        "| Break-even units | Cost per adopter |",
        "| --- | --- | --- | --- | --- | --- |",
        *(_comparison_row(result, model.currency) for result in results),
    ]
    return "\n".join(lines) + "\n"


def results_to_dict(
    model: Model, results: Sequence[ScenarioResult], host_text: str | None = None
) -> dict[str, Any]:
    """Convert the results to a JSON-ready dictionary.

    Args:
        model: The validated model.
        results: One result per scenario.
        host_text: The host document, for the unused-tag list.

    Returns:
        Plain dictionaries, lists, strings, numbers and ``None``.
    """
    return {
        "currency": model.currency,
        "scenarios": [
            {
                "id": r.scenario.id,
                "name": r.scenario.name,
                "kind": r.scenario.kind,
                "rounds": int(r.scenario.rounds.value) if r.scenario.rounds else None,
                "lines": [
                    {
                        "category": x.line.category,
                        "item": x.line.item,
                        "charged": x.charged,
                        "cost": x.cost,
                        "tags": list(x.tags),
                    }
                    for x in r.lines
                ],
                "by_category": dict(r.by_category),
                "subtotal": r.subtotal,
                "contingency": r.contingency,
                "total": r.total,
                "tags": list(r.tags),
                "break_even": r.break_even,
                "margin": r.margin,
                "cost_per_adopter": r.cost_per_adopter,
                "adoption_label": r.scenario.adoption.label if r.scenario.adoption else None,
                "licensing": _licensing_dict(r.licensing),
                "notes": list(r.notes),
            }
            for r in results
        ],
        "unused_tags": list(unused_tags(model, host_text)),
    }


def _licensing_dict(outcome: LicensingResult | None) -> dict[str, Any] | None:
    """Convert a licensing outcome to plain values.

    Args:
        outcome: The outcome, or ``None``.

    Returns:
        A dictionary, or ``None`` without a licensing block.
    """
    if outcome is None:
        return None
    lic = outcome.licensing
    return {
        "licence_fee": lic.licence_fee.value if lic.licence_fee else None,
        "licensees": lic.licensees.value if lic.licensees else None,
        "royalty": lic.royalty.value if lic.royalty else None,
        "fee_licensees": outcome.fee_licensees,
        "fees": outcome.fees,
        "remaining": outcome.remaining,
        "royalty_units": outcome.royalty_units,
    }


# --- I/O edge ----------------------------------------------------------------------


def read_model(path: Path) -> Model:
    """Read and validate an inputs file.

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


def read_host(path: Path | None, inputs: Path) -> str | None:
    """Read the host document named by ``--host``, else ``nre-cost-model.md`` beside the inputs.

    Args:
        path: The ``--host`` path, or ``None``.
        inputs: The inputs file, whose folder holds the default host.

    Returns:
        The host text, or ``None`` when no host was named and none sits beside the inputs.

    Raises:
        InputError: When the named host cannot be read.
    """
    target = path if path is not None else inputs.with_name(HOST_NAME)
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
        prog="nre_model.py", description="NRE scenarios from a tagged inputs file (TOML)."
    )
    parser.add_argument(
        "inputs", help="inputs file, e.g. docs/product-research/concept/nre-inputs.toml"
    )
    parser.add_argument("--json", action="store_true", help="print JSON instead of markdown")
    parser.add_argument(
        "--host",
        type=Path,
        help="host document whose prose citations count as tag uses "
        f"(default: {HOST_NAME} beside the inputs)",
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
    path = Path(args.inputs)
    try:
        model = read_model(path)
        host_text = read_host(args.host, path)
    except InputError as exc:
        print(f"nre_model: {exc}", file=sys.stderr)
        return 2
    except ModelError as exc:
        for error in exc.errors:
            print(f"nre_model: error: {error}", file=sys.stderr)
        return 1
    results = evaluate(model)
    for tag in unused_tags(model, host_text):
        print(f"nre_model: warning: unused tag {tag} in [tags]", file=sys.stderr)
    if args.json:
        print(json.dumps(results_to_dict(model, results, host_text), indent=2))
    else:
        print(render_markdown(model, results, path.name), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
