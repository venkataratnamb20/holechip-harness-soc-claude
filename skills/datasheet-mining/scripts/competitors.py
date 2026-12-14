#!/usr/bin/env python3
"""Datasheet-mining helpers: COMP- IDs, peak TOPS, power units, table lint.

Supports the ``datasheet-mining`` skill when it fills the Competitor machine
table of ``docs/product-research/competition/competitors.md`` (contract section 4):

* ``comp_id``: a stable ``COMP-<vendor>-<product>`` slug, so the same product
  found twice gets the same ID (deduplication starts here);
* ``peak_tops``: dense peak = MACs/cycle x ops per MAC (2) x clock;
* ``to_watts``: power in W from uW, mW, W or kW;
* ``lint``: row checks beyond the header check of ``npu-trace validate``:
  ID shape and uniqueness, duplicate products, ``n/a`` instead of blanks,
  placeholders, numeric columns, Source and ``[S#]``/``[A#]`` resolution,
  Confidence, template sample text, and claims hygiene (TOPS/W consistent
  with Peak TOPS / Power, a precision for every peak, sparse or "equivalent"
  TOPS never High, an ID that matches Vendor + Product after normalising
  case, punctuation, qualification suffixes such as ``-Q1`` and short vendor
  names, and may carry a configuration suffix) and, with an as-of date,
  sources dated after the project's concept date (a source item that says
  ``undated`` is accepted without a date).

Standard library only (Python >= 3.11). Pure functions do the work; ``main``
and ``_read`` are the only I/O.

Example:
    python3 competitors.py id "Hailo" "Hailo-10H"        # COMP-hailo-10h
    python3 competitors.py tops --macs 4096 --clock-ghz 1.0
    python3 competitors.py watts 2500 mW
    python3 competitors.py lint docs/product-research/competition/competitors.md
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

COMPETITOR_HEADER: tuple[str, ...] = (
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
LEVELS: tuple[str, ...] = ("High", "Medium", "Low")
#: Columns that must hold ``n/a`` or start with a number.
NUMERIC_COLUMNS: tuple[str, ...] = ("Peak TOPS", "Power (W)", "TOPS/W")
#: Relative mismatch above which a stated TOPS/W is flagged against Peak / Power.
TOPS_PER_W_TOLERANCE = 0.10
#: Power units -> factor to watts.
POWER_UNITS: Mapping[str, float] = MappingProxyType(
    {"uW": 1e-6, "µW": 1e-6, "mW": 1e-3, "W": 1.0, "kW": 1e3}
)
#: Words that mark a non-comparable (marketing) compute figure.
HYPE_TERMS: tuple[str, ...] = ("sparse", "sparsity", "etops", "equivalent", "effective", "ai tops")

_COMP_ID = re.compile(r"^COMP-[a-z0-9]+(?:-[a-z0-9]+)*$")
_LEADING = re.compile(r"^\s*(\d+(?:\.\d+)?)(?=\s|$|\[|,|;)")
_TAG = re.compile(r"\[([SA]\d+)\]")
_URL = re.compile(r"https?://\S+")
_PLACEHOLDER = re.compile(r"\b(?:TBD|TBC|TODO|XXX)\b|^\s*\?\s*$", re.IGNORECASE)
#: Quoted text (vendor wording such as a datasheet's "TBD") is not our placeholder; a
#: straight quote opens only after a non-word character (mirrors lib/npu_harness/validators.py).
_QUOTED = re.compile(r"(?<![\w\"])\"(?=\S)[^\"\n]*?(?<=\S)\"(?!\w)|\u201c[^\u201d\n]*\u201d")
_LIST_TAG = re.compile(r"^\s*(?:[-*+]|\d+\.)?\s*\[([SA]\d+)\]")
_ALIGN = re.compile(r"^:?-+:?$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
_CONFIGURATION = re.compile(r"\([^()]*\)")
#: Qualification or grade suffixes that name a variant, not a product (``TDA4VM-Q1``).
_QUALIFICATION = re.compile(r"(?:-(?:q\d{1,3}|aec-q\d{3}|auto(?:motive)?))+$")
#: Company-form words a short vendor name may leave out (``Nordic Semiconductor`` -> ``nordic``).
_CORPORATE = frozenset(
    {
        "ag",
        "ai",
        "bv",
        "co",
        "company",
        "corp",
        "corporation",
        "electronics",
        "gmbh",
        "inc",
        "incorporated",
        "limited",
        "llc",
        "ltd",
        "nv",
        "plc",
        "sa",
        "semiconductor",
        "semiconductors",
        "technologies",
        "technology",
    }
)
#: Template sample and placeholder markers that must not survive into a project file.
#: Upper-case EXAMPLE only (as in lib/npu_harness/validators.py): lower-case
#: "(example)" is prose, such as an author cell "product owner (example)".
_MARKERS = (
    re.compile(r"(?<![\w])EXAMPLE(?![\w])"),
    re.compile(r"\(placeholder\)", re.IGNORECASE),
    re.compile(r"\{\{"),
    re.compile(r"<[A-Za-z][^<>\n]*>"),
)
_ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
_ACCESSED = re.compile(
    r"\b(?:accessed|retrieved|visited|fetched)\b(?:\s+on)?[\s:]*[^,;()\[\]]*?\d{4}(?:-\d{2}-\d{2})?",
    re.IGNORECASE,
)
_LOCAL_PATH = re.compile(r"(?:^|[\s`(\[])(?:\.{1,2}/|docs/)[\w./-]+")
#: Explicit marker for a page that carries no publication date.
_UNDATED = re.compile(r"\bundated\b", re.IGNORECASE)


class MiningError(ValueError):
    """Raised for an empty slug, a bad unit or a non-positive input."""


@dataclass(frozen=True)
class Finding:
    """One lint finding.

    Attributes:
        severity: ``error`` (blocks) or ``warning`` (review).
        row_id: Row ID, or ``-`` for document-level findings.
        message: What is wrong and how to fix it.
    """

    severity: str
    row_id: str
    message: str


# --- IDs, arithmetic, units ------------------------------------------------------------


def slug(text: str) -> str:
    """Return a lower-case ASCII kebab slug.

    Args:
        text: Any text; accents are folded (``É`` -> ``e``).

    Returns:
        The slug, possibly empty.
    """
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def comp_id(vendor: str, product: str, keep_configuration: bool = False) -> str:
    """Return the ``COMP-<vendor>-<product>`` ID for a product.

    The vendor is not repeated when the product name already starts with it
    (``Hailo`` + ``Hailo-10H`` -> ``COMP-hailo-10h``). A configuration in
    parentheses (``Ethos-U85 (256 MACs)``) is left out of the ID unless
    ``keep_configuration`` is set; a row may add a short suffix itself
    (``COMP-arm-ethos-u85-256``).

    Args:
        vendor: Vendor name as it appears in the Competitor table.
        product: Product name as it appears in the Competitor table.
        keep_configuration: Keep parenthesised configuration text (used to
            tell two configurations of one product apart when deduplicating).

    Returns:
        The ID.

    Raises:
        MiningError: When vendor and product both slug to nothing.
    """
    base = product if keep_configuration else _CONFIGURATION.sub(" ", product)
    v, p = slug(vendor), slug(base)
    if not v and not p:
        raise MiningError(f"no letters or digits in {vendor!r} / {product!r}")
    if not v or p == v or p.startswith(f"{v}-"):
        return f"COMP-{p}"
    return f"COMP-{v}-{p}" if p else f"COMP-{v}"


def _vendor_forms(vendor: str) -> frozenset[str]:
    """Slugs a row ID may use for a vendor: full, without company-form words, initials.

    Args:
        vendor: Vendor name from the Competitor table.

    Returns:
        Non-empty slugs, for example ``texas-instruments`` and ``ti``.
    """
    words = slug(vendor).split("-")
    short = "-".join(word for word in words if word not in _CORPORATE)
    initials = "".join(word[0] for word in words if word) if len(words) > 1 else ""
    return frozenset(form for form in ("-".join(words), short, initials) if form)


def _product_forms(product: str) -> frozenset[str]:
    """Slugs a row ID may use for a product: with and without a qualification suffix.

    Args:
        product: Product name from the Competitor table.

    Returns:
        Non-empty slugs without any parenthesised configuration.
    """
    base = slug(_CONFIGURATION.sub(" ", product))
    return frozenset(form for form in (base, _QUALIFICATION.sub("", base)) if form)


def id_matches(cell_id: str, vendor: str, product: str) -> bool:
    """Tell whether a row ID names its Vendor and Product, after normalisation.

    Case and punctuation are ignored (``R-Car V3M`` matches ``rcar-v3m``), a
    qualification suffix may be dropped (``TDA4VM-Q1`` matches ``tda4vm``),
    the vendor may be shortened (``Nordic Semiconductor`` to ``nordic``, or
    initials such as ``ti``), and the ID may add a configuration suffix after
    a hyphen (``COMP-hailo-10h-m2``).

    Args:
        cell_id: The row's ID, for example ``COMP-ti-tda4vm``.
        vendor: Vendor name.
        product: Product name.

    Returns:
        True when some normalised Vendor + Product form is a prefix of the ID
        that ends at a hyphen.
    """
    tokens = cell_id.removeprefix("COMP-").split("-")
    prefixes = {"".join(tokens[:end]) for end in range(1, len(tokens) + 1)}
    names = (
        _join(v, p)
        for v in _vendor_forms(vendor) | {""}
        for p in _product_forms(product) or frozenset({""})
    )
    return any(name and name.replace("-", "") in prefixes for name in names)


def _join(vendor: str, product: str) -> str:
    """Join vendor and product slugs as :func:`comp_id` does (no repeated vendor).

    Args:
        vendor: A vendor slug, possibly empty.
        product: A product slug, possibly empty.

    Returns:
        The joined slug, possibly empty.
    """
    if not vendor or product == vendor or product.startswith(f"{vendor}-"):
        return product or vendor
    return f"{vendor}-{product}" if product else vendor


def peak_tops(macs_per_cycle: float, clock_ghz: float, ops_per_mac: int = 2) -> float:
    """Return dense peak TOPS = MACs/cycle x ops per MAC x clock.

    Args:
        macs_per_cycle: MAC units at the stated precision.
        clock_ghz: Clock in GHz.
        ops_per_mac: Operations counted per MAC (multiply + add = 2).

    Returns:
        Peak TOPS (1e12 operations per second).

    Raises:
        MiningError: When any input is not positive.
    """
    if min(macs_per_cycle, clock_ghz, ops_per_mac) <= 0:
        raise MiningError("MACs, clock and ops per MAC must all be > 0")
    return macs_per_cycle * ops_per_mac * clock_ghz * 1e9 / 1e12


def to_watts(value: float, unit: str) -> float:
    """Convert a power figure to watts.

    Args:
        value: The figure.
        unit: ``uW``, ``mW``, ``W`` or ``kW``.

    Returns:
        Watts.

    Raises:
        MiningError: On an unknown unit.
    """
    if unit not in POWER_UNITS:
        raise MiningError(f"unknown power unit {unit!r}; use {', '.join(POWER_UNITS)}")
    return value * POWER_UNITS[unit]


def leading_number(cell: str) -> float | None:
    """Return the number a cell starts with (``"2.5 typ"`` -> 2.5), or None.

    Args:
        cell: Cell text.

    Returns:
        The leading number, or None for ``n/a`` or text-first cells.
    """
    match = _LEADING.match(cell)
    return float(match.group(1)) if match else None


# --- Markdown parsing (self-contained; mirrors lib/npu_harness/tables.py) ----------------


def _split_row(line: str) -> tuple[str, ...]:
    """Split one pipe-table row into trimmed cells (an escaped pipe is literal)."""
    body = line.strip()
    cells = body.replace("\\|", "\x00").split("|")
    if body.startswith("|"):
        cells = cells[1:]
    if body.endswith("|") and cells:
        cells = cells[:-1]
    return tuple(cell.replace("\x00", "|").strip() for cell in cells)


def _masked_lines(text: str) -> tuple[str, ...]:
    """Blank fenced code and HTML comment lines, keeping line numbers."""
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


def table_rows(
    text: str, header: tuple[str, ...]
) -> tuple[tuple[tuple[str, ...], int], ...] | None:
    """Return ``(padded row, raw cell count)`` for tables with ``header``.

    Args:
        text: The Markdown document.
        header: The exact header cells.

    Returns:
        Rows of every matching table in order, or None when there is none.
    """
    lines = _masked_lines(text)
    rows: list[tuple[tuple[str, ...], int]] = []
    found = False
    index = 0
    while index < len(lines) - 1:
        cells = _split_row(lines[index]) if "|" in lines[index] else ()
        delimiter = _split_row(lines[index + 1])
        is_table = (
            cells and len(delimiter) == len(cells) and all(_ALIGN.match(c) for c in delimiter)
        )
        if not is_table:
            index += 1
            continue
        cursor = index + 2
        while cursor < len(lines) and lines[cursor].strip() and "|" in lines[cursor]:
            if cells == header:
                raw = _split_row(lines[cursor])
                rows.append(((raw + ("",) * len(header))[: len(header)], len(raw)))
            cursor += 1
        found = found or cells == header
        index = cursor
    return tuple(rows) if found else None


def section_items(text: str, section: str) -> dict[str, str]:
    """Return the ``[S#]``/``[A#]`` list items of a section, by tag.

    Args:
        text: The Markdown document.
        section: Heading text without the hashes, for example ``Sources``.

    Returns:
        Tag (such as ``S1``) to the full list-item line.
    """
    items: dict[str, str] = {}
    inside = False
    for line in _masked_lines(text):
        heading = _HEADING.match(line)
        if heading:
            inside = heading.group(2) == section
            continue
        match = _LIST_TAG.match(line) if inside else None
        if match:
            items[match.group(1)] = line
    return items


def defined_tags(text: str, section: str) -> frozenset[str]:
    """Return the ``[S#]``/``[A#]`` tags that start list items in a section.

    Args:
        text: The Markdown document.
        section: Heading text without the hashes, for example ``Sources``.

    Returns:
        Tags such as ``S1`` defined in that section.
    """
    return frozenset(section_items(text, section))


def source_status(item: str, as_of: str) -> str:
    """Classify a source list item against the as-of date.

    A project file (a ``docs/`` or relative path, no URL) is never dated
    against ``as_of``. URLs and access notes (``accessed``, ``retrieved``,
    ``visited``, ``fetched`` and the date after them) are ignored, so an
    access date is never read as a publication date.

    Args:
        item: One ``## Sources`` list item.
        as_of: Concept date, ``YYYY-MM-DD``.

    Returns:
        ``project``, ``after`` (an ISO date after ``as_of`` or a year after
        its year), ``ok`` (dated on or before), ``declared`` (no date, but
        the item says ``undated``, so the author checked) or ``undated``.
    """
    if not _URL.search(item) and _LOCAL_PATH.search(item):
        return "project"
    text = _ACCESSED.sub(" ", _URL.sub(" ", item))
    dates = _ISO_DATE.findall(text)
    years = _YEAR.findall(_ISO_DATE.sub(" ", text))
    if any(date > as_of for date in dates) or any(year > as_of[:4] for year in years):
        return "after"
    if dates or years:
        return "ok"
    return "declared" if _UNDATED.search(text) else "undated"


def source_dated_after(item: str, as_of: str) -> bool:
    """Tell whether a source list item postdates the as-of date.

    Args:
        item: One ``## Sources`` list item.
        as_of: Concept date, ``YYYY-MM-DD``.

    Returns:
        True when :func:`source_status` is ``after``.
    """
    return source_status(item, as_of) == "after"


def as_of_from_state(state_json: str) -> str | None:
    """Read ``as_of`` (``YYYY-MM-DD``) from ``.npu/state.json`` text.

    Args:
        state_json: The file's text.

    Returns:
        The concept date, or None when absent, malformed or unreadable.
    """
    try:
        state = json.loads(state_json)
    except json.JSONDecodeError:
        return None
    value = state.get("as_of") if isinstance(state, dict) else None
    return value if isinstance(value, str) and _ISO_DATE.fullmatch(value) else None


# --- Lint ------------------------------------------------------------------------------------


def _hygiene(cell: Mapping[str, str]) -> list[str]:
    """Claims-hygiene warnings for one row."""
    warnings: list[str] = []
    peak, power, tpw = (leading_number(cell[c]) for c in NUMERIC_COLUMNS)
    if peak is not None and power and tpw is not None:
        derived = peak / power
        if derived and abs(tpw - derived) / derived > TOPS_PER_W_TOLERANCE:
            warnings.append(
                f"TOPS/W {tpw:g} differs from Peak TOPS / Power = {derived:.3g} by more than "
                f"{TOPS_PER_W_TOLERANCE:.0%}: check precision and power basis"
            )
    if peak is not None and cell["Precision"] == "n/a":
        warnings.append("Peak TOPS without a precision is not comparable; name the precision")
    claim_text = f"{cell['Peak TOPS']} {cell['Precision']}".casefold()
    if cell["Confidence"] == "High" and any(term in claim_text for term in HYPE_TERMS):
        warnings.append("sparse or 'equivalent' TOPS is a marketing figure; it cannot be High")
    try:
        expected = comp_id(cell["Vendor"], cell["Product"])
    except MiningError:
        expected = ""
    matches = id_matches(cell["ID"], cell["Vendor"], cell["Product"])
    if expected and _COMP_ID.match(cell["ID"]) and not matches:
        warnings.append(
            f"ID {cell['ID']!r} does not match Vendor + Product (expected {expected}, "
            "optionally with a configuration suffix)"
        )
    return warnings


def _marker_errors(cell: Mapping[str, str]) -> list[str]:
    """Errors for template sample or placeholder text left in a row."""
    return [
        f"template sample or placeholder text in column {c!r}: replace it"
        for c in COMPETITOR_HEADER
        if any(p.search(cell[c]) for p in _MARKERS) or cell[c].casefold() == "example"
    ]


def _row_errors(
    cell: Mapping[str, str], sources: frozenset[str], assumptions: frozenset[str]
) -> list[str]:
    """Blocking errors for one row (no cross-row checks)."""
    errors = [f"blank cell in column {c!r} (write n/a)" for c in COMPETITOR_HEADER if not cell[c]]
    errors += [
        f"placeholder in column {c!r}"
        for c in COMPETITOR_HEADER
        if _PLACEHOLDER.search(_QUOTED.sub(" ", cell[c]))
    ]
    if not _COMP_ID.match(cell["ID"]):
        errors.append(f"ID {cell['ID']!r} must look like COMP-<vendor>-<product> (lower case)")
    errors += [
        f"{c} {cell[c]!r} must be n/a or start with a number"
        for c in NUMERIC_COLUMNS
        if cell[c] and cell[c] != "n/a" and leading_number(cell[c]) is None
    ]
    if cell["Source"] and not (_URL.search(cell["Source"]) or _TAG.search(cell["Source"])):
        errors.append(f"Source {cell['Source']!r} must be a URL or [S#] tag")
    for tag in sorted(set(_TAG.findall(" ".join(cell.values())))):
        listed, section = (
            (sources, "Sources") if tag.startswith("S") else (assumptions, "Assumptions")
        )
        if tag not in listed:
            errors.append(f"[{tag}] is not listed in ## {section}")
    if cell["Confidence"] not in LEVELS:
        errors.append(f"Confidence {cell['Confidence']!r} must be High, Medium or Low")
    return errors


def _as_of_warnings(cell: Mapping[str, str], items: Mapping[str, str], as_of: str) -> list[str]:
    """Warnings for cited sources dated after the project's as-of date."""
    return [
        f"[{tag}] is dated after the as-of date {as_of}: use a source available by then, "
        "or keep it only with Confidence Low and an [A#] note"
        for tag in sorted(set(_TAG.findall(cell["Source"])))
        if tag in items and source_dated_after(items[tag], as_of)
    ]


def undated_finding(
    cited: Sequence[str], items: Mapping[str, str], as_of: str
) -> tuple[Finding, ...]:
    """Return one warning listing cited sources without a publication date.

    Args:
        cited: Tags (``S1``) cited in the table's Source cells.
        items: ``## Sources`` items by tag.
        as_of: Concept date, ``YYYY-MM-DD``.

    Returns:
        A single document-level warning, or nothing.
    """
    undated = sorted(
        {t for t in cited if t in items and source_status(items[t], as_of) == "undated"},
        key=lambda tag: int(tag[1:]),
    )
    if not undated:
        return ()
    listed = ", ".join(f"[{tag}]" for tag in undated)
    message = (
        f"undated sources cannot be checked against the as-of date {as_of}: {listed}; "
        "add their publication dates, or write undated in the source item when the page "
        "carries none"
    )
    return (Finding("warning", "-", message),)


def lint(text: str, as_of: str | None = None) -> tuple[Finding, ...]:
    """Check the Competitor machine table of ``competitors.md``.

    Args:
        text: The competitors document.
        as_of: The project's concept date (``YYYY-MM-DD``); when given, rows
            citing sources dated later get a warning.

    Returns:
        Findings in row order; empty when the table is clean.
    """
    rows = table_rows(text, COMPETITOR_HEADER)
    if rows is None:
        return (Finding("error", "-", "no Competitor table with the contract header"),)
    items = section_items(text, "Sources")
    sources, assumptions = frozenset(items), defined_tags(text, "Assumptions")
    findings: list[Finding] = []
    ids: set[str] = set()
    products: dict[str, str] = {}
    for row, width in rows:
        cell = dict(zip(COMPETITOR_HEADER, row, strict=True))
        rid = cell["ID"] or "-"
        errors = [] if width == len(COMPETITOR_HEADER) else [f"row has {width} cells, expected 14"]
        if cell["ID"] in ids:
            errors.append(f"duplicate ID {cell['ID']!r}")
        ids.add(cell["ID"])
        try:
            key = comp_id(cell["Vendor"], cell["Product"], keep_configuration=True)
        except MiningError:
            key = ""
        if key in products:
            errors.append(f"duplicate product: same Vendor + Product as {products[key]}")
        elif key:
            products[key] = rid
        errors += _row_errors(cell, sources, assumptions) + _marker_errors(cell)
        warnings = _hygiene(cell) + (_as_of_warnings(cell, items, as_of) if as_of else [])
        findings += [Finding("error", rid, m) for m in errors]
        findings += [Finding("warning", rid, m) for m in warnings]
    if as_of:
        cited = [tag for row, _ in rows for tag in _TAG.findall(row[-2])]
        findings += undated_finding(cited, items, as_of)
    return tuple(findings)


# --- CLI -------------------------------------------------------------------------------------


def _read(path: str) -> str:
    """Read a UTF-8 text file."""
    return Path(path).read_text(encoding="utf-8")


def _parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    ident = sub.add_parser("id", help="COMP- ID for VENDOR PRODUCT")
    ident.add_argument("vendor")
    ident.add_argument("product")
    tops = sub.add_parser("tops", help="dense peak TOPS from MACs and clock")
    tops.add_argument("--macs", type=float, required=True, help="MACs per cycle")
    tops.add_argument("--clock-ghz", type=float, required=True)
    tops.add_argument("--ops-per-mac", type=int, default=2)
    watts = sub.add_parser("watts", help="convert a power figure to W")
    watts.add_argument("value", type=float)
    watts.add_argument("unit")
    lnt = sub.add_parser("lint", help="check the Competitor table of competitors.md")
    lnt.add_argument("path")
    lnt.add_argument("--as-of", help="concept date YYYY-MM-DD (default: as_of in .npu/state.json)")
    lnt.add_argument("--project-dir", default=".", help="project root holding .npu/")
    return parser


def _as_of(args: argparse.Namespace) -> str | None:
    """Resolve the as-of date from ``--as-of`` or the project state file."""
    if args.as_of is not None:
        if not _ISO_DATE.fullmatch(args.as_of):
            raise MiningError(f"--as-of must be YYYY-MM-DD, got {args.as_of!r}")
        return args.as_of
    state = Path(args.project_dir) / ".npu" / "state.json"
    return as_of_from_state(_read(str(state))) if state.is_file() else None


def _run(args: argparse.Namespace) -> int:
    """Execute a parsed command; may raise MiningError or OSError."""
    if args.command == "id":
        print(comp_id(args.vendor, args.product))
        return 0
    if args.command == "tops":
        value = peak_tops(args.macs, args.clock_ghz, args.ops_per_mac)
        print(f"{value:.6g} TOPS (= MACs/cycle x {args.ops_per_mac} ops/MAC x clock)")
        return 0
    if args.command == "watts":
        print(f"{to_watts(args.value, args.unit):.6g} W")
        return 0
    findings = lint(_read(args.path), _as_of(args))
    for f in findings:
        print(f"{f.severity} {f.row_id}: {f.message}")
    errors = sum(f.severity == "error" for f in findings)
    print(f"failed: {errors} error(s)" if errors else "ok: Competitor table is clean")
    return 1 if errors else 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI.

    Args:
        argv: Arguments without the program name; ``sys.argv[1:]`` if None.

    Returns:
        0 on success, 1 when lint finds errors, 2 on a usage or input error.
    """
    args = _parser().parse_args(argv)
    try:
        return _run(args)
    except (MiningError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
