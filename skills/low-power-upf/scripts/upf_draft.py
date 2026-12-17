#!/usr/bin/env python3
r"""Check the S5 Power-domain table and write a UPF draft from it.

The ``low-power-upf`` skill writes the Power-domain table (phase2-contract
§4.2) in ``docs/architecture-and-plan/micro-architecture/power-intent.md``::

    | Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |

This script checks the table (identifier domain and supply names, a positive
voltage, ``Yes``/``No`` in Switchable, at least one state, ``BLK-`` blocks,
``REQ-`` IDs, unique domains, each block in one domain only, at least one
always-on domain, isolation and retention on every switchable domain, no
pilot-die domain in the production table) and writes an IEEE 1801 (UPF 2.1)
draft to ``constraints/upf/top.upf``:

* the first always-on domain is the top domain (``-include_scope``); every
  other domain lists its blocks as instances ``u_<slug>``;
* one supply port and net per supply that enters the die (always-on, or
  switched off-chip), a switched net per other switchable domain with
  ``create_power_switch`` fed from the top supply (or the supply its Supply
  cell names);
* ``set_isolation``/``set_isolation_control`` with ``-domain`` for every
  switchable domain (clamp 0 unless the Isolation cell says clamp 1), then one
  ``set_isolation ... -elements`` strategy per exception the Isolation cell
  states, and ``set_retention``/``set_retention_control`` for every
  switchable domain that retains state in flops (a retention of ``none`` gets
  a ``# Retention:`` comment and no retention strategy; a Retention cell that
  starts with ``sram:``, an SRAM macro kept by its own retention mode, gets a
  ``# Retention by SRAM macro`` comment for S6 and no retention strategy);
* the device power states in which each domain is on, as comments.

**Supply notes.** The Supply cell is a net name, optionally followed by one
note in parentheses on a switchable row:

* ``VDD_CORE (PMIC-switched)`` (also ``(off-chip)`` or ``(external)``): the
  rail is switched outside the die, so it enters the die on its own supply
  port and the domain gets no ``create_power_switch``; its isolation and
  retention stay;
* ``VDD_NPU (from VDD_CORE)``: the domain's on-die switch takes that supply
  (the Supply of an always-on row, or of a row switched off-chip) as its
  input instead of the top supply.

**Ground net.** ``--ground NET`` names the ground net of every supply set
(default ``VSS``; the Tiny Tapeout harness uses ``VGND``); a draft with
another ground says so in its header.

**Isolation exceptions.** The Isolation cell is prose, optionally followed by
exceptions, separated by ``;``. An exception is
``<kind>[@<SUPPLY>]: BLK-<id>/<port>[, BLK-<id>/<port> ...]`` where kind is
``clamp0``, ``clamp1``, ``latch`` (hold the last value), ``io-retention``
(the pads keep driving their last value while the domain is off; latch
isolation with its own control signal ``<domain>_ioret``), ``no-isolation``
(every receiver is off whenever the domain is) or ``analog`` (a net with no
logic level, such as an antenna, that no isolation cell may clamp; both are
drafted as ``-no_isolation`` element lists, which isolate nothing).
``@SUPPLY`` names the always-on supply of those isolation cells (default: the
top domain's supply). Example::

    clamp 0 on outputs into PD_AON; clamp1: BLK-ddr/ddr_reset_n;
    io-retention@VDDIO: BLK-ddr/ddr_cke

**Pilot die.** ``top.upf`` is the production die. The pilot die's domains go
in a separate table under ``## 4. Pilot die`` whose first header cell is
``Pilot domain`` (no gate reads it); ``--pilot`` checks that table and drafts
``constraints/upf/pilot.upf``.

**Paths.** An optional ``| Path | Blocks | States |`` table lists the paths
that must work in low-power states (wake, doorbell, watchdog, safety): every
block of a path must be in a domain that is on in each state the row names,
else a warning.

The draft is a starting point for S6: instance paths, switch cells and the
control signals are confirmed against the RTL. G4's ``power_intent_valid``
reads only the ``create_power_domain``, ``set_isolation`` and
``set_retention`` lines.

Usage::

    upf_draft.py [PATH] [--project-dir DIR] [--pilot] [--out FILE] [--ground NET]
                 [--check] [--json]

Exit codes: 0 when there are no errors (warnings allowed), 1 when there are
errors (nothing is written), 2 on a usage error. Only the Python standard
library is used.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

# --------------------------------------------------------------- vocabulary

#: Exact Power-domain table header (phase2-contract §4.2).
POWER_HEADER: tuple[str, ...] = (
    "Domain",
    "Supply",
    "Voltage (V)",
    "States",
    "Switchable",
    "Isolation",
    "Retention",
    "Blocks",
    "Req",
)
#: The pilot die's table: same columns, a header no gate reads.
PILOT_HEADER: tuple[str, ...] = ("Pilot domain", *POWER_HEADER[1:])
#: Paths that must work in the named states.
PATH_HEADER: tuple[str, ...] = ("Path", "Blocks", "States")
DEFAULT_PATH = "docs/architecture-and-plan/micro-architecture/power-intent.md"
DEFAULT_OUT = "constraints/upf/top.upf"
PILOT_OUT = "constraints/upf/pilot.upf"
SCRIPT_NAME = "skills/low-power-upf/scripts/upf_draft.py"
GROUND = "VSS"
ERROR, WARNING = "error", "warning"

_EMPTY = frozenset({"", "—", "–", "-", "n/a", "N/A"})
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_BLK = re.compile(r"^BLK-[a-z0-9]+(?:-[a-z0-9]+)*$")
_REQ = re.compile(r"^REQ-[A-Z]+-\d{3,}$")
_TAG = re.compile(r"\[[SA]\d+\]")
_PLACEHOLDER = re.compile(r"(?<![\w])(?:TBD|TBC|TODO|XXX)(?![\w])|^\?$", re.IGNORECASE)
_ALIGN_CELL = re.compile(r"^:?-+:?$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_CLAMP_HIGH = re.compile(r"clamp[\s_-]*(?:to[\s_-]*)?(?:1|high)\b", re.IGNORECASE)
_DECLARED = re.compile(r"^\s*create_power_domain\s+([A-Za-z_][A-Za-z0-9_]*)")
_REQUIRED = ("Domain", "Supply", "Voltage (V)", "States", "Switchable", "Blocks")
_DIRECTIVE = re.compile(
    r"^(clamp[\s_-]?[01]|latch|io[\s_-]?retention|no[\s_-]?isolation|analog)"
    r"\s*(@\s*([^:]*?))?\s*:(.*)$",
    re.IGNORECASE | re.DOTALL,
)
_KINDS = {
    "clamp0": "clamp0",
    "clamp1": "clamp1",
    "latch": "latch",
    "ioretention": "io-retention",
    "noisolation": "no-isolation",
    "analog": "analog",
}
#: Clamp value of each exception kind (the unisolated kinds have none).
_VALUES = {"clamp0": "0", "clamp1": "1", "latch": "latch", "io-retention": "latch"}
#: Exception kinds drafted as ``-no_isolation`` (no isolation cell, no supply).
_UNISOLATED = frozenset({"no-isolation", "analog"})
#: Strategy-name suffix of each exception kind.
_SUFFIX = {
    "clamp0": "clamp0",
    "clamp1": "clamp1",
    "latch": "latch",
    "io-retention": "ioret",
    "no-isolation": "none",
    "analog": "analog",
}
#: A Supply cell: a net name and an optional note in parentheses.
_SUPPLY = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*(?:\((.*)\))?$", re.DOTALL)
#: Notes (lower case, words joined by ``-``) that mean the rail is switched off-chip.
_OFF_CHIP = frozenset(
    {
        "pmic",
        "pmic-switched",
        "off-chip",
        "off-chip-switched",
        "switched-off-chip",
        "external",
        "external-switched",
        "externally-switched",
        "switched-externally",
    }
)
#: A Retention cell kept by an SRAM macro's own retention mode, not by retention flops.
_SRAM_RETENTION = re.compile(r"^\s*sram\s*:\s*(.*)$", re.IGNORECASE | re.DOTALL)
#: A note naming the input supply of the domain's on-die switch.
_FROM = re.compile(r"^(?:switched[\s_-]+)?from(?:\s+(.*))?$", re.IGNORECASE | re.DOTALL)
_NOTE_HELP = "write (PMIC-switched) for a rail switched off-chip, or (from <NET>)"
_PORT = re.compile(r"^(BLK-[a-z0-9]+(?:-[a-z0-9]+)*)/([A-Za-z_][A-Za-z0-9_]*)$")
#: Prose in an Isolation cell that describes an exception without stating it.
_PROSE_EXCEPTION = re.compile(
    r"\b(retention|retain(?:s|ed)?|held|holds?|latch(?:es|ed)?|except(?:ions?)?|"
    r"not isolated|unisolated|no isolation)\b",
    re.IGNORECASE,
)
_PILOT_WORD = re.compile(r"\bpilot\b", re.IGNORECASE)


# --------------------------------------------------------------- data types


@dataclass(frozen=True)
class RawRow:
    """One body row of a table.

    Attributes:
        line: 1-based line number.
        cells: Cells normalised to the header width.
        width: Number of cells the row really had.
    """

    line: int
    cells: tuple[str, ...]
    width: int


@dataclass(frozen=True)
class IsolationRule:
    """One isolation exception stated in an Isolation cell.

    Attributes:
        kind: ``clamp0``, ``clamp1``, ``latch``, ``io-retention`` or
            ``no-isolation``.
        supply: Always-on supply of the isolation cells (``""``: the top
            domain's supply).
        ports: ``BLK-<id>/<port>`` items.
    """

    kind: str
    supply: str
    ports: tuple[str, ...]


@dataclass(frozen=True)
class Domain:
    """One parsed power domain.

    Attributes:
        name: Domain name.
        supply: Primary supply net (the Supply cell without its note).
        voltage: Nominal voltage in volts.
        states: Device power states in which the domain is on.
        switchable: Whether the domain can be powered off.
        isolation: Isolation cell text (prose and exceptions).
        retention: Retention strategy text.
        blocks: ``BLK-`` IDs in the domain.
        line: Line of the row.
        exceptions: Isolation exceptions stated in the Isolation cell.
        external: The supply is switched outside the die (``(PMIC-switched)``).
        source: Input supply of the domain's on-die switch (``(from <NET>)``;
            ``""``: the top domain's supply).
    """

    name: str
    supply: str
    voltage: float
    states: tuple[str, ...]
    switchable: bool
    isolation: str
    retention: str
    blocks: tuple[str, ...]
    line: int
    exceptions: tuple[IsolationRule, ...] = ()
    external: bool = False
    source: str = ""


@dataclass(frozen=True)
class Finding:
    """One problem found.

    Attributes:
        rule: Short rule name.
        line: 1-based line (0 for the whole file).
        message: What is wrong.
        severity: ``error`` (blocks the draft) or ``warning``.
    """

    rule: str
    line: int
    message: str
    severity: str = ERROR


@dataclass(frozen=True)
class Report:
    """The result of checking a Power-domain table.

    Attributes:
        domains: Domains that parsed, in order.
        findings: Errors and warnings, sorted by line.
    """

    domains: tuple[Domain, ...]
    findings: tuple[Finding, ...]

    @property
    def top(self) -> Domain | None:
        """The first always-on domain (the UPF top domain), if any."""
        return next((d for d in self.domains if not d.switchable), None)

    @property
    def errors(self) -> tuple[Finding, ...]:
        """The findings that block the draft."""
        return tuple(f for f in self.findings if f.severity == ERROR)

    @property
    def warnings(self) -> tuple[Finding, ...]:
        """The findings that only warn."""
        return tuple(f for f in self.findings if f.severity == WARNING)


# ------------------------------------------------------------------ parsing


def split_row(line: str) -> tuple[str, ...]:
    r"""Split one pipe-table row into trimmed cells (``\|`` is a literal pipe).

    Args:
        line: Table row.

    Returns:
        The cells.
    """
    body = line.strip()
    cells: list[str] = []
    current: list[str] = []
    index = 0
    while index < len(body):
        if body.startswith("\\|", index):
            current.append("|")
            index += 2
            continue
        if body[index] == "|":
            cells.append("".join(current))
            current = []
        else:
            current.append(body[index])
        index += 1
    cells.append("".join(current))
    if body.startswith("|"):
        cells = cells[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        cells = cells[:-1]
    return tuple(cell.strip() for cell in cells)


def _visible_lines(text: str) -> Iterator[tuple[int, str]]:
    """Yield ``(line number, line)`` outside fenced code and HTML comments."""
    fence: str | None = None
    in_comment = False
    for number, line in enumerate(text.splitlines(), start=1):
        if in_comment:
            in_comment = "-->" not in line
            continue
        opening = _FENCE.match(line)
        if fence is not None:
            if opening and opening.group(1)[0] == fence[0]:
                fence = None
            continue
        if opening:
            fence = opening.group(1)
            continue
        if line.lstrip().startswith("<!--"):
            in_comment = "-->" not in line
            continue
        yield number, line


def find_rows(text: str, header: tuple[str, ...] = POWER_HEADER) -> tuple[RawRow, ...]:
    """Return the body rows of every table with the given header.

    Args:
        text: Markdown document.
        header: Exact header cells (default: the Power-domain table).

    Returns:
        The rows, in order.
    """
    lines = list(_visible_lines(text))
    found: list[RawRow] = []
    index = 0
    while index < len(lines) - 1:
        delimiter = split_row(lines[index + 1][1])
        if (
            split_row(lines[index][1]) == header
            and len(delimiter) == len(header)
            and all(_ALIGN_CELL.match(cell) for cell in delimiter)
        ):
            index += 2
            while index < len(lines) and "|" in lines[index][1] and lines[index][1].strip():
                number, row = lines[index]
                cells = split_row(row)
                padded = (cells + ("",) * len(header))[: len(header)]
                found.append(RawRow(number, padded, len(cells)))
                index += 1
            continue
        index += 1
    return tuple(found)


def _items(cell: str) -> tuple[str, ...]:
    """Split a comma-separated cell; ``—`` means none."""
    if cell.strip() in _EMPTY:
        return ()
    return tuple(item.strip() for item in cell.split(",") if item.strip())


def _number(cell: str) -> float | None:
    """Parse a plain decimal, ignoring evidence tags."""
    try:
        return float(_TAG.sub("", cell).strip())
    except ValueError:
        return None


def clamp_value(isolation: str) -> str:
    """Return the isolation clamp value named in isolation prose (default 0)."""
    return "1" if _CLAMP_HIGH.search(isolation) else "0"


def parse_isolation(cell: str) -> tuple[str, tuple[IsolationRule, ...], tuple[str, ...]]:
    """Split an Isolation cell into prose and exceptions.

    Segments are separated by ``;``. A segment
    ``<kind>[@<SUPPLY>]: BLK-<id>/<port>, ...`` is an exception; every other
    segment is prose describing the domain-wide strategy.

    Args:
        cell: The Isolation cell.

    Returns:
        ``(prose, exceptions, problems)``: the prose segments joined by
        ``"; "``, the exceptions in cell order, and syntax problems.
    """
    prose: list[str] = []
    found: list[IsolationRule] = []
    problems: list[str] = []
    for segment in (part.strip() for part in cell.split(";")):
        match = _DIRECTIVE.match(segment)
        if match is None:
            if segment:
                prose.append(segment)
            continue
        keyword = match.group(1)
        kind = _KINDS[re.sub(r"[\s_-]", "", keyword.lower())]
        supply = (match.group(3) or "").strip()
        if match.group(2) is not None and not _NAME.match(supply):
            problems.append(f"{keyword}@{supply}: '{supply}' is not a supply net name")
        items = tuple(item.strip() for item in match.group(4).split(",") if item.strip())
        if not items:
            problems.append(f"{keyword}: name at least one BLK-<id>/<port>")
        problems += [
            f"{keyword}: '{item}' is not BLK-<id>/<port>" for item in items if not _PORT.match(item)
        ]
        found.append(IsolationRule(kind, supply, items))
    return "; ".join(prose), tuple(found), tuple(problems)


def parse_supply(cell: str) -> tuple[str, bool, str, tuple[str, ...]]:
    """Split a Supply cell into its net and its note.

    The cell is ``<NET>`` or ``<NET> (<note>)`` where the note is
    ``PMIC-switched`` (also ``PMIC``, ``off-chip``, ``external``, with or
    without ``switched``, any case) for a rail switched outside the die, or
    ``from <NET>`` for the input supply of the domain's on-die switch.

    Args:
        cell: The Supply cell.

    Returns:
        ``(net, external, source, problems)``: the net (``""`` when the cell
        is not a net name), whether the rail is switched off-chip, the input
        supply named by ``from`` (``""`` when none) and syntax problems.
    """
    match = _SUPPLY.match(cell.strip())
    if match is None:
        return "", False, "", (f"'{cell}' not a net name",)
    net, note = match.group(1), match.group(2)
    if note is None:
        return net, False, "", ()
    words = "-".join(re.split(r"[\s_-]+", note.strip().lower()))
    if words in _OFF_CHIP:
        return net, True, "", ()
    found = _FROM.match(note.strip())
    source = (found.group(1) or "").strip() if found else ""
    if not source:
        return net, False, "", (f"'({note})' is not a supply note: {_NOTE_HELP}",)
    if not _NAME.match(source):
        return net, False, "", (f"(from {source}): '{source}' is not a net name",)
    return net, False, source, ()


def default_clamp(isolation: str) -> str:
    """Return the domain-wide clamp value of an Isolation cell (its prose only)."""
    return clamp_value(parse_isolation(isolation)[0])


def retains(retention: str) -> bool:
    """Return False when the Retention cell says ``none``."""
    return not retention.strip().lower().startswith("none")


def instance_name(block: str) -> str:
    """Return the RTL instance name assumed for a block (``u_<slug>``)."""
    return "u_" + block.removeprefix("BLK-").replace("-", "_")


def port_path(item: str) -> str:
    """Return the UPF element for a ``BLK-<id>/<port>`` item (``u_<slug>/<port>``)."""
    block, _, port = item.partition("/")
    return f"{instance_name(block)}/{port}"


# ------------------------------------------------------------------ rules


def _cell_findings(raw: RawRow) -> list[Finding]:
    """Row width, placeholder and required-cell findings."""
    found: list[Finding] = []
    if raw.width != len(POWER_HEADER):
        found.append(Finding("row-width", raw.line, f"row has {raw.width} cells, header has 9"))
    for column, cell in zip(POWER_HEADER, raw.cells, strict=True):
        if _PLACEHOLDER.search(cell):
            found.append(Finding("placeholder", raw.line, f"{column}: placeholder '{cell}'"))
        elif column in _REQUIRED and cell.strip() in _EMPTY:
            found.append(Finding("required", raw.line, f"{column} must not be blank"))
    return found


def parse_row(raw: RawRow) -> tuple[Domain | None, tuple[Finding, ...]]:
    """Parse one row into a domain and its cell-level findings.

    Args:
        raw: The row.

    Returns:
        ``(domain or None, findings)``.
    """
    found = _cell_findings(raw)
    if found:
        return None, tuple(found)
    cells = dict(zip(POWER_HEADER, raw.cells, strict=True))
    voltage = _number(cells["Voltage (V)"])
    states = _items(cells["States"])
    blocks = _items(cells["Blocks"])
    reqs = _items(cells["Req"])
    supply, external, source, supply_problems = parse_supply(cells["Supply"])
    checks = (
        (bool(_NAME.match(cells["Domain"])), "domain-name", f"'{cells['Domain']}' not a name"),
        *((False, "supply", problem) for problem in supply_problems),
        (voltage is not None and voltage > 0, "voltage", "Voltage (V) must be a number > 0"),
        (cells["Switchable"] in ("Yes", "No"), "switchable", "Switchable must be Yes or No"),
        (bool(states), "states", "States must list the device states the domain is on in"),
        (all(_BLK.match(b) for b in blocks), "blocks", "Blocks must be BLK- IDs"),
        (all(_REQ.match(r) for r in reqs), "req", "Req must be REQ- IDs or —"),
    )
    problems = [Finding(rule, raw.line, message) for ok, rule, message in checks if not ok]
    _, exceptions, syntax = parse_isolation(cells["Isolation"])
    problems += [
        Finding("isolation-syntax", raw.line, f"{cells['Domain']}: {problem}") for problem in syntax
    ]
    if problems:
        return None, tuple(problems)
    domain = Domain(
        cells["Domain"],
        supply,
        voltage or 0.0,
        states,
        cells["Switchable"] == "Yes",
        cells["Isolation"],
        cells["Retention"],
        blocks,
        raw.line,
        exceptions,
        external,
        source,
    )
    return domain, ()


def _exception_findings(domain: Domain, always_on: frozenset[str]) -> list[Finding]:
    """Check one domain's isolation exceptions against its blocks and the supplies."""
    if not domain.switchable:
        message = f"{domain.name} is always on: isolation exceptions belong to a switchable domain"
        return [Finding("isolation-always-on", domain.line, message)]
    found: list[Finding] = []
    seen: set[str] = set()
    for rule in domain.exceptions:
        if rule.supply and rule.kind in _UNISOLATED:
            message = f"{domain.name}: {rule.kind}@{rule.supply} takes no supply"
            found.append(Finding("isolation-supply", domain.line, message))
        elif rule.supply and rule.supply not in always_on:
            message = (
                f"{domain.name}: {rule.kind}@{rule.supply}: {rule.supply} is not the supply "
                "of an always-on domain (Switchable No)"
            )
            found.append(Finding("isolation-supply", domain.line, message))
        for item in rule.ports:
            block = item.partition("/")[0]
            if block not in domain.blocks:
                message = f"{item}: {block} is not in {domain.name}'s Blocks"
                found.append(Finding("isolation-port", domain.line, message))
            if item in seen:
                message = f"{domain.name}: {item} is named in more than one exception"
                found.append(Finding("isolation-twice", domain.line, message))
            seen.add(item)
    return found


def _prose_finding(domain: Domain) -> list[Finding]:
    """Warn when the prose names an exception that no directive states."""
    if not domain.switchable or domain.exceptions:
        return []
    match = _PROSE_EXCEPTION.search(domain.isolation)
    if match is None:
        return []
    message = (
        f"{domain.name}: the Isolation cell names an exception in prose ('{match.group(1)}'), "
        f"but the UPF clamps every output to {default_clamp(domain.isolation)}; state it as a "
        "clamp1:, latch:, io-retention:, no-isolation: or analog: exception with "
        "BLK-<id>/<port> items"
    )
    return [Finding("isolation-prose", domain.line, message, WARNING)]


def _supply_findings(domains: Sequence[Domain]) -> list[Finding]:
    """Check the Supply notes: switchable rows only, and nets that enter the die."""
    entering = {d.supply for d in domains if not d.switchable or d.external}
    off_chip = {d.supply: d.name for d in reversed(domains) if d.switchable and d.external}
    found: list[Finding] = []
    for domain in domains:
        if not domain.switchable and (domain.external or domain.source):
            message = (
                f"{domain.name} is always on (Switchable No): a supply note belongs to a "
                "switchable domain"
            )
            found.append(Finding("supply-note", domain.line, message))
            continue
        if domain.source and domain.source not in entering:
            message = (
                f"{domain.name}: (from {domain.source}): {domain.source} is not a supply port of "
                "the die: name the Supply of an always-on row or of a row switched off-chip"
            )
            found.append(Finding("supply-source", domain.line, message))
        if domain.supply in off_chip and not domain.external:
            message = (
                f"{domain.name}: {domain.supply} is switched off-chip ({off_chip[domain.supply]}), "
                "so every domain on it is switchable and marked (PMIC-switched) too; give "
                f"{domain.name} its own supply otherwise"
            )
            found.append(Finding("supply-shared", domain.line, message))
    return found


def _table_findings(domains: Sequence[Domain]) -> list[Finding]:
    """Duplicates, blocks in two domains, strategies, exceptions, always-on domain."""
    found: list[Finding] = []
    names: set[str] = set()
    owner: dict[str, str] = {}
    always_on = frozenset(d.supply for d in domains if not d.switchable)
    for domain in domains:
        if domain.name in names:
            found.append(Finding("duplicate-domain", domain.line, f"{domain.name} listed twice"))
        names.add(domain.name)
        for block in domain.blocks:
            if block in owner:
                where = (
                    f"listed twice in {domain.name}"
                    if owner[block] == domain.name
                    else f"in {owner[block]} and {domain.name}"
                )
                found.append(Finding("block-twice", domain.line, f"{block} is {where}"))
            owner.setdefault(block, domain.name)
        if domain.switchable:
            for rule, cell in (("isolation", domain.isolation), ("retention", domain.retention)):
                if cell.strip() in _EMPTY:
                    message = f"switchable {domain.name} needs a {rule} strategy (or 'none …')"
                    found.append(Finding(rule, domain.line, message))
        if domain.exceptions:
            found += _exception_findings(domain, always_on)
        found += _prose_finding(domain)
    found += _supply_findings(domains)
    if domains and all(d.switchable for d in domains):
        found.append(Finding("always-on", 0, "list at least one always-on domain (Switchable No)"))
    return found


def _pilot_findings(domains: Sequence[Domain]) -> list[Finding]:
    """Production table only: pilot-die domains are errors, pilot states warnings."""
    found: list[Finding] = []
    for domain in domains:
        pilot_states = [s for s in domain.states if _PILOT_WORD.search(s)]
        if "PILOT" in domain.name.upper().split("_") or len(pilot_states) == len(domain.states):
            message = (
                f"{domain.name} is a pilot-die domain: top.upf is the production die; move it "
                "to the Pilot power-domain table under '## 4. Pilot die' and draft "
                f"{PILOT_OUT} with --pilot"
            )
            found.append(Finding("pilot-domain", domain.line, message))
        elif pilot_states:
            message = (
                f"{domain.name} lists pilot-die states ({', '.join(pilot_states)}); describe the "
                "pilot die in the Pilot power-domain table instead"
            )
            found.append(Finding("pilot-state", domain.line, message, WARNING))
    return found


def _path_findings(text: str, domains: Sequence[Domain]) -> list[Finding]:
    """Warn about paths that cross a domain that is off in a state they must work in."""
    owner = {block: domain for domain in domains for block in domain.blocks}
    known = {state for domain in domains for state in domain.states}
    found: list[Finding] = []
    for raw in find_rows(text, PATH_HEADER):
        name, blocks, states = raw.cells[0], _items(raw.cells[1]), _items(raw.cells[2])
        if (
            raw.width != len(PATH_HEADER)
            or name in _EMPTY
            or not blocks
            or not states
            or not all(_BLK.match(block) for block in blocks)
        ):
            message = f"path '{name}': give a name, BLK- IDs in Blocks and the states in States"
            found.append(Finding("path-syntax", raw.line, message, WARNING))
            continue
        unknown = [block for block in blocks if block not in owner]
        if unknown:
            message = f"path '{name}': {', '.join(unknown)} is in no power domain"
            found.append(Finding("path-block", raw.line, message, WARNING))
        strange = [state for state in states if state not in known]
        if strange:
            message = f"path '{name}': no domain is on in {', '.join(strange)}"
            found.append(Finding("path-state", raw.line, message, WARNING))
        for block in (b for b in blocks if b in owner):
            domain = owner[block]
            off = [s for s in states if s in known and s not in domain.states]
            if off:
                message = (
                    f"path '{name}' crosses {block} ({domain.name}), which is off in "
                    f"{', '.join(off)}: give the path an always-on route or keep {domain.name} "
                    "on in those states"
                )
                found.append(Finding("path-off", raw.line, message, WARNING))
    return found


def _missing(text: str, header: tuple[str, ...], label: str) -> Report:
    """The report for a document without rows in the wanted table."""
    empty = "| " + " | ".join(header) + " |" in text
    rule = "empty-table" if empty else "missing-table"
    message = f"the {label} table has no rows" if empty else f"no {label} table"
    return Report((), (Finding(rule, 0, message),))


def analyse(text: str, *, pilot: bool = False, production: bool = True) -> Report:
    """Check a power-intent document.

    Args:
        text: Markdown document.
        pilot: Check the Pilot power-domain table instead of the production one.
        production: Apply the production-die rules (no pilot-die domain, the
            Path table); ignored with ``pilot``.

    Returns:
        The domains and every finding, sorted by line.
    """
    header, label = (
        (PILOT_HEADER, "Pilot power-domain") if pilot else (POWER_HEADER, "Power-domain")
    )
    raws = find_rows(text, header)
    if not raws:
        return _missing(text, header, label)
    domains: list[Domain] = []
    findings: list[Finding] = []
    for raw in raws:
        domain, found = parse_row(raw)
        findings.extend(found)
        if domain is not None:
            domains.append(domain)
    findings.extend(_table_findings(domains))
    if production and not pilot:
        findings += _pilot_findings(domains) + _path_findings(text, domains)
    return Report(tuple(domains), tuple(sorted(findings, key=lambda f: (f.line, f.rule))))


# ---------------------------------------------------------------------- UPF


def _domain_lines(domain: Domain, top: Domain) -> list[str]:
    """``create_power_domain`` for one domain."""
    if domain is top:
        return [f"create_power_domain {domain.name} -include_scope"]
    elements = " ".join(instance_name(block) for block in domain.blocks)
    return [f"create_power_domain {domain.name} -elements {{{elements}}}"]


def _supply_lines(domains: Sequence[Domain], ground: str) -> list[str]:
    """Ports and nets: one per supply entering the die, a switched net per on-die switch."""
    ports = list(dict.fromkeys(d.supply for d in domains if not d.switchable or d.external))
    lines = [f"create_supply_port {port}" for port in (*ports, ground)]
    lines += [f"create_supply_net {net}" for net in (*ports, ground)]
    lines += [f"connect_supply_net {port} -ports {port}" for port in (*ports, ground)]
    switched = dict.fromkeys(d.supply for d in domains if d.switchable and d.supply not in ports)
    lines += [f"create_supply_net {net}" for net in switched]
    return lines


def _isolation_lines(
    strategy: str, domain: str, elements: str, net: str, value: str, signal: str, ground: str
) -> list[str]:
    """One ``set_isolation`` strategy (``-elements`` when given) and its control line."""
    scope = f" -elements {{{elements}}}" if elements else ""
    return [
        f"set_isolation {strategy} -domain {domain}{scope} -isolation_power_net {net} "
        f"-isolation_ground_net {ground} -clamp_value {value} -applies_to outputs",
        f"set_isolation_control {strategy} -domain {domain} -isolation_signal {signal} "
        "-isolation_sense high -location parent",
    ]


def _exception_lines(domain: Domain, top: Domain, ground: str) -> list[str]:
    """One ``set_isolation ... -elements`` strategy per exception kind and supply."""
    groups: dict[tuple[str, str], list[str]] = {}
    for rule in domain.exceptions:
        groups.setdefault((rule.kind, rule.supply), []).extend(rule.ports)
    lines = [f"# Isolation exceptions of {domain.name} (from its Isolation cell)"]
    for (kind, supply), ports in groups.items():
        strategy = f"iso_{domain.name}_{_SUFFIX[kind]}" + (f"_{supply}" if supply else "")
        elements = " ".join(port_path(port) for port in ports)
        if kind in _UNISOLATED:
            # No isolation cell on these ports; this strategy does not isolate the domain.
            lines.append(
                f"set_isolation {strategy} -domain {domain.name} -elements {{{elements}}} "
                "-no_isolation"
            )
            continue
        signal = domain.name.lower() + ("_ioret" if kind == "io-retention" else "_iso")
        net = supply or top.supply
        lines += _isolation_lines(
            strategy, domain.name, elements, net, _VALUES[kind], signal, ground
        )
    return lines


def _switch_line(domain: Domain, top: Domain) -> str:
    """The domain's ``create_power_switch``, or a comment when its rail is switched off-chip."""
    name = domain.name
    if domain.external:
        return (
            f"# No create_power_switch: {domain.supply} is switched off-chip and enters the die "
            "on its own supply port"
        )
    return (
        f"create_power_switch sw_{name} -domain {name} "
        f"-input_supply_port {{vin {domain.source or top.supply}}} "
        f"-output_supply_port {{vout {domain.supply}}} -control_port {{en {name.lower()}_en}} "
        "-on_state {on vin {en}}"
    )


def _strategy_lines(domain: Domain, top: Domain, ground: str) -> list[str]:
    """Switch, isolation (default and exceptions) and retention for one switchable domain."""
    name, signal = domain.name, domain.name.lower()
    clamp = default_clamp(domain.isolation)
    lines = [
        _switch_line(domain, top),
        *_isolation_lines(f"iso_{name}", name, "", top.supply, clamp, f"{signal}_iso", ground),
    ]
    if domain.exceptions:
        lines += _exception_lines(domain, top, ground)
    sram = _SRAM_RETENTION.match(domain.retention)
    if sram:
        # A macro retention mode is not flop retention: no save/restore strategy.
        lines.append(
            "# Retention by SRAM macro (no set_retention: the macro's own retention mode keeps "
            "its array; S6 connects its array supply and retention pins from the library): "
            + sram.group(1).strip()
        )
    elif retains(domain.retention):
        lines += [
            f"set_retention ret_{name} -domain {name} -retention_power_net {top.supply} "
            f"-retention_ground_net {ground}",
            f"set_retention_control ret_{name} -domain {name} -save_signal {{{signal}_save high}} "
            f"-restore_signal {{{signal}_restore low}}",
        ]
    else:
        lines.append(f"# Retention: {domain.retention}")
    return lines


def render_upf(report: Report, source: str, *, pilot: bool = False, ground: str = GROUND) -> str:
    """Render a UPF 2.1 draft from an error-free report.

    Args:
        report: A report without errors (it must have a top domain).
        source: Document path named in the header.
        pilot: Mark the file as the pilot die's.
        ground: Ground net of every supply set (``VSS`` by default; the header
            names any other).

    Returns:
        The UPF text.
    """
    top = report.top
    assert top is not None, "render_upf needs an always-on domain"
    lines = [
        f"# UPF draft generated by {SCRIPT_NAME} from {source}.",
        "# Review before S6: instance paths, switch cells and control signals come from the RTL.",
        *(
            ["# Pilot die: no gate reads this file; npu-lint checks it on its own."]
            if pilot
            else []
        ),
        *([f"# Ground net {ground} (drafted with --ground {ground})."] if ground != GROUND else []),
        "upf_version 2.1",
        "",
        "# Power domains",
    ]
    for domain in report.domains:
        lines += _domain_lines(domain, top)
    lines += ["", "# Supplies", *_supply_lines(report.domains, ground)]
    for domain in report.domains:
        lines.append(
            f"set_domain_supply_net {domain.name} -primary_power_net {domain.supply} "
            f"-primary_ground_net {ground}"
        )
    lines += ["", "# Power states (from the Power-domain table)"]
    lines += [
        f"# {d.name} is on in: {', '.join(d.states)} ({d.supply} at {d.voltage:g} V)"
        for d in report.domains
    ]
    for domain in (d for d in report.domains if d.switchable):
        lines += ["", f"# Switchable domain {domain.name}", *_strategy_lines(domain, top, ground)]
    return "\n".join(lines) + "\n"


def declared_domains(upf: str) -> tuple[str, ...]:
    """Return the domain names a UPF file declares with ``create_power_domain``.

    Args:
        upf: UPF text; lines starting with ``#`` are comments.

    Returns:
        The names, in order.
    """
    matches = (_DECLARED.match(line) for line in upf.splitlines())
    return tuple(m.group(1) for m in matches if m)


# ------------------------------------------------------------------ output


def _plural(count: int, word: str) -> str:
    """Return ``"1 word"`` or ``"N words"``."""
    return f"{count} {word}{'' if count == 1 else 's'}"


def render_text(report: Report, path: str) -> str:
    """Render findings and a summary line.

    Args:
        report: The report.
        path: Document path to show.

    Returns:
        One line per finding, then ``N domains, E errors.`` (with
        ``, W warnings`` before the full stop when there are warnings).
    """
    lines = [f"{path}:{f.line}: {f.severity}: [{f.rule}] {f.message}" for f in report.findings]
    summary = f"{_plural(len(report.domains), 'domain')}, {_plural(len(report.errors), 'error')}"
    if report.warnings:
        summary += f", {_plural(len(report.warnings), 'warning')}"
    lines.append(summary + ".")
    return "\n".join(lines)


# ---------------------------------------------------------------------- CLI


def _parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(
        prog="upf_draft.py",
        description="Check the S5 Power-domain table and write a UPF 2.1 draft.",
    )
    parser.add_argument("path", nargs="?", default=DEFAULT_PATH, help="power-intent file")
    parser.add_argument(
        "--project-dir",
        default=os.environ.get("CLAUDE_PROJECT_DIR") or ".",
        help="project root for relative paths (default: $CLAUDE_PROJECT_DIR or .)",
    )
    parser.add_argument(
        "--pilot",
        action="store_true",
        help="check the Pilot power-domain table and draft constraints/upf/pilot.upf",
    )
    parser.add_argument(
        "--out",
        help="UPF file (default: constraints/upf/top.upf, or pilot.upf with --pilot)",
    )
    parser.add_argument(
        "--ground",
        type=_net_name,
        default=GROUND,
        help=f"ground net of every supply set (default {GROUND}; Tiny Tapeout: VGND)",
    )
    parser.add_argument("--check", action="store_true", help="check only; write nothing")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    return parser


def _net_name(text: str) -> str:
    """Parse ``--ground``: a UPF net name.

    Args:
        text: The option value.

    Returns:
        The name.

    Raises:
        argparse.ArgumentTypeError: When it is not an identifier.
    """
    if not _NAME.match(text):
        raise argparse.ArgumentTypeError(f"'{text}' is not a net name")
    return text


def _resolve(project_dir: str, path: str) -> Path:
    """Resolve a path against the project directory unless it is absolute."""
    candidate = Path(path)
    return candidate if candidate.is_absolute() else Path(project_dir) / candidate


def _same(project_dir: str, first: str, second: str) -> bool:
    """Return True when two project paths name the same file."""
    return _resolve(project_dir, first).resolve() == _resolve(project_dir, second).resolve()


def main(argv: Sequence[str] | None = None) -> int:
    """Check the Power-domain table and write the UPF draft.

    Args:
        argv: Arguments without the program name; defaults to ``sys.argv[1:]``.

    Returns:
        0 when there are no errors, 1 when there are errors, 2 on a usage error.
    """
    args = _parser().parse_args(argv)
    out = args.out or (PILOT_OUT if args.pilot else DEFAULT_OUT)
    if args.pilot and _same(args.project_dir, out, DEFAULT_OUT):
        print(
            f"upf_draft: --pilot never writes {DEFAULT_OUT} (the production die)", file=sys.stderr
        )
        return 2
    source = _resolve(args.project_dir, args.path)
    try:
        text = source.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"upf_draft: cannot read {source}: {exc}", file=sys.stderr)
        return 2
    # A production-header table drafted to pilot.upf is the older pilot working file.
    legacy_pilot = not args.pilot and _same(args.project_dir, out, PILOT_OUT)
    report = analyse(text, pilot=args.pilot, production=not legacy_pilot)
    shown = args.path if not Path(args.path).is_absolute() else str(source)
    written: str | None = None
    if not report.errors and not args.check:
        target = _resolve(args.project_dir, out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            render_upf(report, shown, pilot=args.pilot or legacy_pilot, ground=args.ground),
            encoding="utf-8",
        )
        written = out
    if args.json:
        data = {
            "path": shown,
            "ok": not report.errors,
            "domains": [d.name for d in report.domains],
            "findings": [
                {"rule": f.rule, "line": f.line, "message": f.message, "severity": f.severity}
                for f in report.findings
            ],
            "written": written,
        }
        print(json.dumps(data, indent=2))
    else:
        print("\n".join([*([f"Wrote {written}"] if written else []), render_text(report, shown)]))
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
