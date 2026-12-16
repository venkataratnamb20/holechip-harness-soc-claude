#!/usr/bin/env python3
r"""Check the S5 Power-domain table and write a UPF draft from it.

The ``low-power-upf`` skill writes the Power-domain table (phase2-contract
§4.2) in ``docs/architecture-and-plan/micro-architecture/power-intent.md``::

    | Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |

This script checks the table (identifier domain and supply names, a positive
voltage, ``Yes``/``No`` in Switchable, at least one state, ``BLK-`` blocks,
``REQ-`` IDs, unique domains, each block in one domain only, at least one
always-on domain, and isolation and retention on every switchable domain) and
writes an IEEE 1801 (UPF 2.1) draft to ``constraints/upf/top.upf``:

* the first always-on domain is the top domain (``-include_scope``); every
  other domain lists its blocks as instances ``u_<slug>``;
* one supply port and net per always-on supply, a switched net per
  switchable domain with ``create_power_switch`` fed from the top supply;
* ``set_isolation``/``set_isolation_control`` with ``-domain`` for every
  switchable domain, and ``set_retention``/``set_retention_control`` for
  every switchable domain that retains state (a retention of ``none`` gets a
  ``# Retention:`` comment and no retention strategy);
* the device power states in which each domain is on, as comments.

The draft is a starting point for S6: instance paths, switch cells and the
control signals are confirmed against the RTL. G4's ``power_intent_valid``
reads only the ``create_power_domain``, ``set_isolation`` and
``set_retention`` lines. ``--out constraints/upf/pilot.upf`` with a pilot
Power-domain table as PATH drafts the optional pilot-die UPF.

Usage::

    upf_draft.py [PATH] [--project-dir DIR] [--out FILE] [--check] [--json]

Exit codes: 0 when there are no errors, 1 when there are errors (nothing is
written), 2 on a usage error. Only the Python standard library is used.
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
DEFAULT_PATH = "docs/architecture-and-plan/micro-architecture/power-intent.md"
DEFAULT_OUT = "constraints/upf/top.upf"
SCRIPT_NAME = "skills/low-power-upf/scripts/upf_draft.py"
GROUND = "VSS"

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


# --------------------------------------------------------------- data types


@dataclass(frozen=True)
class RawRow:
    """One body row of a Power-domain table.

    Attributes:
        line: 1-based line number.
        cells: Cells normalised to the header width.
        width: Number of cells the row really had.
    """

    line: int
    cells: tuple[str, ...]
    width: int


@dataclass(frozen=True)
class Domain:
    """One parsed power domain.

    Attributes:
        name: Domain name.
        supply: Primary supply net.
        voltage: Nominal voltage in volts.
        states: Device power states in which the domain is on.
        switchable: Whether the domain can be powered off.
        isolation: Isolation strategy text.
        retention: Retention strategy text.
        blocks: ``BLK-`` IDs in the domain.
        line: Line of the row.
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


@dataclass(frozen=True)
class Finding:
    """One problem found.

    Attributes:
        rule: Short rule name.
        line: 1-based line (0 for the whole file).
        message: What is wrong.
    """

    rule: str
    line: int
    message: str


@dataclass(frozen=True)
class Report:
    """The result of checking a Power-domain table.

    Attributes:
        domains: Domains that parsed, in order.
        findings: Errors, sorted by line.
    """

    domains: tuple[Domain, ...]
    findings: tuple[Finding, ...]

    @property
    def top(self) -> Domain | None:
        """The first always-on domain (the UPF top domain), if any."""
        return next((d for d in self.domains if not d.switchable), None)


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


def find_rows(text: str) -> tuple[RawRow, ...]:
    """Return the body rows of every Power-domain table.

    Args:
        text: Markdown document.

    Returns:
        The rows, in order.
    """
    lines = list(_visible_lines(text))
    found: list[RawRow] = []
    index = 0
    while index < len(lines) - 1:
        delimiter = split_row(lines[index + 1][1])
        if (
            split_row(lines[index][1]) == POWER_HEADER
            and len(delimiter) == len(POWER_HEADER)
            and all(_ALIGN_CELL.match(cell) for cell in delimiter)
        ):
            index += 2
            while index < len(lines) and "|" in lines[index][1] and lines[index][1].strip():
                number, row = lines[index]
                cells = split_row(row)
                padded = (cells + ("",) * len(POWER_HEADER))[: len(POWER_HEADER)]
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
    """Return the isolation clamp value named in the Isolation cell (default 0)."""
    return "1" if _CLAMP_HIGH.search(isolation) else "0"


def retains(retention: str) -> bool:
    """Return False when the Retention cell says ``none``."""
    return not retention.strip().lower().startswith("none")


def instance_name(block: str) -> str:
    """Return the RTL instance name assumed for a block (``u_<slug>``)."""
    return "u_" + block.removeprefix("BLK-").replace("-", "_")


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
    checks = (
        (bool(_NAME.match(cells["Domain"])), "domain-name", f"'{cells['Domain']}' not a name"),
        (bool(_NAME.match(cells["Supply"])), "supply", f"'{cells['Supply']}' not a net name"),
        (voltage is not None and voltage > 0, "voltage", "Voltage (V) must be a number > 0"),
        (cells["Switchable"] in ("Yes", "No"), "switchable", "Switchable must be Yes or No"),
        (bool(states), "states", "States must list the device states the domain is on in"),
        (all(_BLK.match(b) for b in blocks), "blocks", "Blocks must be BLK- IDs"),
        (all(_REQ.match(r) for r in reqs), "req", "Req must be REQ- IDs or —"),
    )
    problems = [Finding(rule, raw.line, message) for ok, rule, message in checks if not ok]
    if problems:
        return None, tuple(problems)
    domain = Domain(
        cells["Domain"],
        cells["Supply"],
        voltage or 0.0,
        states,
        cells["Switchable"] == "Yes",
        cells["Isolation"],
        cells["Retention"],
        blocks,
        raw.line,
    )
    return domain, ()


def _table_findings(domains: Sequence[Domain]) -> list[Finding]:
    """Duplicates, blocks in two domains, switchable strategies, always-on domain."""
    found: list[Finding] = []
    names: set[str] = set()
    owner: dict[str, str] = {}
    for domain in domains:
        if domain.name in names:
            found.append(Finding("duplicate-domain", domain.line, f"{domain.name} listed twice"))
        names.add(domain.name)
        for block in domain.blocks:
            if block in owner:
                message = f"{block} is in {owner[block]} and {domain.name}"
                found.append(Finding("block-twice", domain.line, message))
            owner.setdefault(block, domain.name)
        if domain.switchable:
            for rule, cell in (("isolation", domain.isolation), ("retention", domain.retention)):
                if cell.strip() in _EMPTY:
                    message = f"switchable {domain.name} needs a {rule} strategy (or 'none …')"
                    found.append(Finding(rule, domain.line, message))
    if domains and all(d.switchable for d in domains):
        found.append(Finding("always-on", 0, "list at least one always-on domain (Switchable No)"))
    return found


def analyse(text: str) -> Report:
    """Check a power-intent document.

    Args:
        text: Markdown document.

    Returns:
        The domains and every finding, sorted by line.
    """
    raws = find_rows(text)
    if not raws:
        empty = "| " + " | ".join(POWER_HEADER) + " |" in text
        rule = "empty-table" if empty else "missing-table"
        message = "the Power-domain table has no rows" if empty else "no Power-domain table"
        return Report((), (Finding(rule, 0, message),))
    domains: list[Domain] = []
    findings: list[Finding] = []
    for raw in raws:
        domain, found = parse_row(raw)
        findings.extend(found)
        if domain is not None:
            domains.append(domain)
    findings.extend(_table_findings(domains))
    return Report(tuple(domains), tuple(sorted(findings, key=lambda f: (f.line, f.rule))))


# ---------------------------------------------------------------------- UPF


def _domain_lines(domain: Domain, top: Domain) -> list[str]:
    """``create_power_domain`` for one domain."""
    if domain is top:
        return [f"create_power_domain {domain.name} -include_scope"]
    elements = " ".join(instance_name(block) for block in domain.blocks)
    return [f"create_power_domain {domain.name} -elements {{{elements}}}"]


def _supply_lines(domains: Sequence[Domain]) -> list[str]:
    """Ports and nets: one per always-on supply, a switched net per switchable domain."""
    ports = list(dict.fromkeys(d.supply for d in domains if not d.switchable))
    lines = [f"create_supply_port {port}" for port in (*ports, GROUND)]
    lines += [f"create_supply_net {net}" for net in (*ports, GROUND)]
    lines += [f"connect_supply_net {port} -ports {port}" for port in (*ports, GROUND)]
    switched = dict.fromkeys(d.supply for d in domains if d.switchable and d.supply not in ports)
    lines += [f"create_supply_net {net}" for net in switched]
    return lines


def _strategy_lines(domain: Domain, top: Domain) -> list[str]:
    """Switch, isolation and retention for one switchable domain."""
    name, signal = domain.name, domain.name.lower()
    lines = [
        f"create_power_switch sw_{name} -domain {name} -input_supply_port {{vin {top.supply}}} "
        f"-output_supply_port {{vout {domain.supply}}} -control_port {{en {signal}_en}} "
        "-on_state {on vin {en}}",
        f"set_isolation iso_{name} -domain {name} -isolation_power_net {top.supply} "
        f"-isolation_ground_net {GROUND} -clamp_value {clamp_value(domain.isolation)} "
        "-applies_to outputs",
        f"set_isolation_control iso_{name} -domain {name} -isolation_signal {signal}_iso "
        "-isolation_sense high -location parent",
    ]
    if retains(domain.retention):
        lines += [
            f"set_retention ret_{name} -domain {name} -retention_power_net {top.supply} "
            f"-retention_ground_net {GROUND}",
            f"set_retention_control ret_{name} -domain {name} -save_signal {{{signal}_save high}} "
            f"-restore_signal {{{signal}_restore low}}",
        ]
    else:
        lines.append(f"# Retention: {domain.retention}")
    return lines


def render_upf(report: Report, source: str) -> str:
    """Render a UPF 2.1 draft from an error-free report.

    Args:
        report: A report without findings (it must have a top domain).
        source: Document path named in the header.

    Returns:
        The UPF text.
    """
    top = report.top
    assert top is not None, "render_upf needs an always-on domain"
    lines = [
        f"# UPF draft generated by {SCRIPT_NAME} from {source}.",
        "# Review before S6: instance paths, switch cells and control signals come from the RTL.",
        "upf_version 2.1",
        "",
        "# Power domains",
    ]
    for domain in report.domains:
        lines += _domain_lines(domain, top)
    lines += ["", "# Supplies", *_supply_lines(report.domains)]
    for domain in report.domains:
        lines.append(
            f"set_domain_supply_net {domain.name} -primary_power_net {domain.supply} "
            f"-primary_ground_net {GROUND}"
        )
    lines += ["", "# Power states (from the Power-domain table)"]
    lines += [
        f"# {d.name} is on in: {', '.join(d.states)} ({d.supply} at {d.voltage:g} V)"
        for d in report.domains
    ]
    for domain in (d for d in report.domains if d.switchable):
        lines += ["", f"# Switchable domain {domain.name}", *_strategy_lines(domain, top)]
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
        One line per finding, then ``N domains, E errors.``.
    """
    lines = [f"{path}:{f.line}: error: [{f.rule}] {f.message}" for f in report.findings]
    lines.append(
        f"{_plural(len(report.domains), 'domain')}, {_plural(len(report.findings), 'error')}."
    )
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
        "--out", default=DEFAULT_OUT, help="UPF file (default: constraints/upf/top.upf)"
    )
    parser.add_argument("--check", action="store_true", help="check only; write nothing")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    return parser


def _resolve(project_dir: str, path: str) -> Path:
    """Resolve a path against the project directory unless it is absolute."""
    candidate = Path(path)
    return candidate if candidate.is_absolute() else Path(project_dir) / candidate


def main(argv: Sequence[str] | None = None) -> int:
    """Check the Power-domain table and write the UPF draft.

    Args:
        argv: Arguments without the program name; defaults to ``sys.argv[1:]``.

    Returns:
        0 when there are no errors, 1 when there are errors, 2 on a usage error.
    """
    args = _parser().parse_args(argv)
    source = _resolve(args.project_dir, args.path)
    try:
        text = source.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"upf_draft: cannot read {source}: {exc}", file=sys.stderr)
        return 2
    report = analyse(text)
    shown = args.path if not Path(args.path).is_absolute() else str(source)
    written: str | None = None
    if not report.findings and not args.check:
        target = _resolve(args.project_dir, args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render_upf(report, shown), encoding="utf-8")
        written = args.out
    if args.json:
        data = {
            "path": shown,
            "ok": not report.findings,
            "domains": [d.name for d in report.domains],
            "findings": [
                {"rule": f.rule, "line": f.line, "message": f.message} for f in report.findings
            ],
            "written": written,
        }
        print(json.dumps(data, indent=2))
    else:
        print("\n".join([*([f"Wrote {written}"] if written else []), render_text(report, shown)]))
    return 1 if report.findings else 0


if __name__ == "__main__":
    sys.exit(main())
