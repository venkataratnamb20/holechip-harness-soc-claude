"""DFT rule runs: latches, loops, clocks, asynchronous resets, clock gating, nets (§5.1).

``npu-eda dftcheck`` reads the target into Yosys and runs

```text
read_verilog [-sv] -D<def>… -I<dir>… <sources>   # one per run of files of one language
hierarchy -check -top <top>; proc; flatten
tee -q -o <check.log> check            # undriven, multi-driven nets, logic loops
synth -flatten -top <top> -noabc
write_json <net.json>                  # the gate-level netlist the rules read
```

Yosys's own ``check`` runs before optimisation, which would turn an undriven
net into a constant and merge conflicting drivers; its warnings give the
``undriven``, ``multi-driven`` and ``comb-loop`` findings. The other rules
read the gate-level netlist (``-noabc`` keeps Yosys's simple gates):

* ``latch``: a latch, unless it is the latch of a clock-gating cell (its
  output feeds logic in a flop's clock path, as in a latch-based ICG);
* ``undeclared-clock``: flops whose clock is not declared by the target's SDC
  (``create_clock -name`` names and their ``get_ports`` ports;
  ``create_generated_clock`` objects for a clock made by a flop);
* ``gated-clock``: flops whose clock passes through logic other than buffers
  and inverters, with no test bypass;
* ``async-reset``: flops whose asynchronous reset, set or load is not driven
  from a top-level port (through buffers and inverters) and has no test
  bypass.

A **test bypass** is a top-level input that, held at 0 or 1, makes the net
equal to a top-level input (a clock port for a clock), found by constant
propagation through the gates; a transparent latch passes its data input
(the steady state of an ICG with a test enable). So
``clk & (en_l | test_mode)``, ``test_mode ? clk : gclk`` and
``test_mode ? rst_n : rst_sync`` are controllable; a clock gated by a flop's
output, or a reset from a synchroniser without a bypass, is not. A primary
input that enables a gate is itself controllable by the tester.

Each finding is ``{rule, severity, object, message, waived_by}`` (every rule
is an ``error``); ``object`` is the net (or the loop's wires) and the message
names the source line. A finding is waived by an ``Approved`` waiver with
Tool ``dft``, its Rule and a Location matching the object (exact or glob) or
the source ``path``/``path:line``. Results: ``findings``, ``errors``
(unwaived), ``waived`` and ``flops_by_clock`` (clock name, or port or net name
for an undeclared one, to flop count). The run is ok when ``errors`` is 0.
"""

from __future__ import annotations

import json
import re
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from npu_harness import edaconfig as ec
from npu_harness import edasynth as sy
from npu_harness import edatools as et
from npu_harness import waivers as wv

#: Seconds Yosys may run.
TIMEOUT = 1800.0
#: Deepest gate chain the evaluator follows before it gives up on a net.
MAX_DEPTH = 400
#: Most top-level inputs tried as a test control for one net.
MAX_CONTROLS = 64
RULES: tuple[str, ...] = (
    "latch",
    "comb-loop",
    "undeclared-clock",
    "gated-clock",
    "async-reset",
    "undriven",
    "multi-driven",
)

# Symbolic values of a net: a constant, a top-level input bit (maybe inverted), or unknown.
Value = tuple[Any, ...]
_C0: Value = ("const", 0)
_C1: Value = ("const", 1)
_OPAQUE: Value = ("opaque",)

_LATCH = re.compile(r"^\$_(?:DLATCH|DLATCHSR)_")
_ASYNC_R = re.compile(r"^\$_DFFE?_[NP]{2}[01][NP]?_$")
_ASYNC_SR = re.compile(r"^\$_DFFSRE?_")
_ASYNC_L = re.compile(r"^\$_ALDFFE?_")
_SRC = re.compile(r"^(?P<file>[^|]+?):(?P<line>\d+)\.")
_UNDRIVEN = re.compile(r"^Warning: Wire [^.\s]+\.\\?(?P<name>.+?) is used but has no driver\.")
_MULTI = re.compile(
    r"^Warning: multiple conflicting drivers for [^.\s]+\.\\?(?P<name>\S+)(?: \[(?P<bit>\d+)\])?:"
)
_LOOP = re.compile(r"^Warning: found logic loop in module \S+:")
_LOOP_WIRE = re.compile(r"^\s+wire \\?(?P<name>\S+)(?: source: (?P<src>\S+))?")
_LOOP_CELL = re.compile(r"^\s+cell (?P<name>\S+) \((?P<type>[^)]+)\)(?: source: (?P<src>\S+))?")
_SDC_OBJECT = re.compile(
    r"\[\s*get_(?P<kind>ports|pins|nets|clocks)\s+(?P<body>\{[^}]*\}|[^\]]*)\]"
)


class DftError(ValueError):
    """A DFT run cannot read its inputs."""


# --------------------------------------------------------------------------
# SDC clocks
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class SdcClocks:
    """The clocks an SDC file declares.

    Attributes:
        names: ``create_clock`` and ``create_generated_clock`` names.
        ports: Port of each ``create_clock`` name (``get_ports`` objects).
        generated: Object of each generated clock (pins or nets), by object.
    """

    names: frozenset[str] = frozenset()
    ports: Mapping[str, str] = field(default_factory=dict)
    generated: Mapping[str, str] = field(default_factory=dict)


def _sdc_commands(text: str) -> list[str]:
    """SDC commands: continuations joined, comments and blank lines dropped."""
    joined = re.sub(r"\\\r?\n", " ", text)
    lines = (line.split("#", 1)[0].strip() for line in joined.splitlines())
    return [line for line in lines if line]


def _objects(command: str) -> list[tuple[str, str]]:
    """The ``[get_<kind> …]`` objects of a command, as ``(kind, name)``."""
    found = []
    for match in _SDC_OBJECT.finditer(command):
        body = match["body"].strip().strip("{}")
        found += [(match["kind"], name) for name in body.split()]
    return found


def _option(words: Sequence[str], option: str) -> str | None:
    """The value after ``option`` in a command's words."""
    return words[words.index(option) + 1] if option in words[:-1] else None


def sdc_clocks(text: str) -> SdcClocks:
    """Read the clocks an SDC file declares.

    Args:
        text: The SDC text.

    Returns:
        The clock names, the port of each ``create_clock`` (a clock without
        ``-name`` is named after its first port) and each generated clock's
        object.
    """
    names: set[str] = set()
    ports: dict[str, str] = {}
    generated: dict[str, str] = {}
    for command in _sdc_commands(text):
        words = command.split()
        if words[0] not in ("create_clock", "create_generated_clock"):
            continue
        tail = command.split(" -source ", 1)[-1] if " -source " in command else command
        if words[0] == "create_generated_clock":
            tail = re.sub(r"^\s*\[[^\]]*\]", "", tail)
        objects = [name for kind, name in _objects(tail) if kind != "clocks"]
        name = _option(words, "-name") or (objects[0] if objects else None)
        if name is None:
            continue
        names.add(name)
        for obj in objects:
            if words[0] == "create_clock":
                ports[obj] = name
            else:
                generated[obj] = name
    return SdcClocks(frozenset(names), ports, generated)


# --------------------------------------------------------------------------
# Yosys check log
# --------------------------------------------------------------------------


def parse_src(src: str | None) -> tuple[str, int]:
    """Read the first ``file:line.col-line.col`` of a Yosys ``src`` attribute.

    Args:
        src: The attribute, or None.

    Returns:
        ``(file, line)``; ``("", 0)`` when absent or unreadable.
    """
    match = _SRC.match(src or "")
    return (match["file"], int(match["line"])) if match else ("", 0)


def raw(rule: str, obj: str, message: str, file: str = "", line: int = 0) -> dict[str, Any]:
    """Build an unwaived DFT finding with its source place (for waivers).

    Args:
        rule: One of :data:`RULES`.
        obj: The net, port or loop it is about.
        message: What is wrong.
        file: Source file of the object ("" when unknown).
        line: Source line (0 when unknown).

    Returns:
        ``{rule, severity, object, message, file, line}``; ``file`` and
        ``line`` are dropped from the recorded results.
    """
    where = f" ({file}:{line})" if file else ""
    return {
        "rule": rule,
        "severity": "error",
        "object": obj,
        "message": message + where,
        "file": file,
        "line": line,
    }


def _loop_finding(block: Sequence[str]) -> dict[str, Any]:
    """One logic-loop warning block into a finding."""
    wires = [m for line in block if (m := _LOOP_WIRE.match(line))]
    cells = [m for line in block if (m := _LOOP_CELL.match(line))]
    places = [parse_src(m["src"]) for m in cells if m["src"]]
    names = [m["name"] for m in wires] or [f"{f}:{n}" for f, n in places]
    file, line = next(
        (p for p in (*places, *(parse_src(m["src"]) for m in wires)) if p[0]), ("", 0)
    )
    obj = ", ".join(dict.fromkeys(names)) or "unknown"
    return raw("comb-loop", obj, f"combinational loop through {obj}", file, line)


def parse_check_log(text: str) -> list[dict[str, Any]]:
    """Read the ``undriven``, ``multi-driven`` and ``comb-loop`` problems of ``check``.

    Args:
        text: The log of Yosys's ``check`` pass.

    Returns:
        One finding per problem, in log order (a multi-driven bit once).
    """
    lines = text.splitlines()
    found: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, line in enumerate(lines):
        if match := _UNDRIVEN.match(line):
            name = match["name"]
            found.append(raw("undriven", name, f"net {name} is used but has no driver"))
        elif match := _MULTI.match(line):
            name = match["name"] + (f"[{match['bit']}]" if match["bit"] else "")
            if name not in seen:
                seen.add(name)
                found.append(raw("multi-driven", name, f"net {name} has more than one driver"))
        elif _LOOP.match(line):
            block = []
            for following in lines[index + 1 :]:
                if not following.startswith(" "):
                    break
                block.append(following)
            found.append(_loop_finding(block))
    return found


# --------------------------------------------------------------------------
# Netlist
# --------------------------------------------------------------------------


def _not(value: Value) -> Value:
    """Invert a symbolic value."""
    if value[0] == "const":
        return ("const", 1 - value[1])
    if value[0] == "port":
        return ("port", value[1], not value[2])
    return _OPAQUE


def _and(a: Value, b: Value) -> Value:
    """AND of two symbolic values."""
    if _C0 in (a, b):
        return _C0
    if a == _C1:
        return b
    if b == _C1 or a == b:
        return a
    if a[0] == b[0] == "port" and a[1] == b[1]:
        return _C0
    return _OPAQUE


def _or(a: Value, b: Value) -> Value:
    """OR of two symbolic values."""
    return _not(_and(_not(a), _not(b)))


def _xor(a: Value, b: Value) -> Value:
    """XOR of two symbolic values."""
    if a[0] == "const":
        return _not(b) if a[1] else b
    if b[0] == "const":
        return _not(a) if b[1] else a
    if a[0] == b[0] == "port" and a[1] == b[1]:
        return ("const", int(a[2] != b[2]))
    return _OPAQUE


def _mux(a: Value, b: Value, s: Value) -> Value:
    """Yosys ``$_MUX_``: ``s ? b : a``."""
    if s[0] == "const":
        return b if s[1] else a
    return a if a == b else _OPAQUE


_GATES: Mapping[str, Any] = {
    "$_BUF_": lambda p: p["A"],
    "$_TBUF_": lambda p: p["A"],
    "$_NOT_": lambda p: _not(p["A"]),
    "$_AND_": lambda p: _and(p["A"], p["B"]),
    "$_NAND_": lambda p: _not(_and(p["A"], p["B"])),
    "$_OR_": lambda p: _or(p["A"], p["B"]),
    "$_NOR_": lambda p: _not(_or(p["A"], p["B"])),
    "$_XOR_": lambda p: _xor(p["A"], p["B"]),
    "$_XNOR_": lambda p: _not(_xor(p["A"], p["B"])),
    "$_ANDNOT_": lambda p: _and(p["A"], _not(p["B"])),
    "$_ORNOT_": lambda p: _or(p["A"], _not(p["B"])),
    "$_MUX_": lambda p: _mux(p["A"], p["B"], p["S"]),
    "$_NMUX_": lambda p: _not(_mux(p["A"], p["B"], p["S"])),
    "$_AOI3_": lambda p: _not(_or(_and(p["A"], p["B"]), p["C"])),
    "$_OAI3_": lambda p: _not(_and(_or(p["A"], p["B"]), p["C"])),
    "$_AOI4_": lambda p: _not(_or(_and(p["A"], p["B"]), _and(p["C"], p["D"]))),
    "$_OAI4_": lambda p: _not(_and(_or(p["A"], p["B"]), _or(p["C"], p["D"]))),
}


def async_pins(cell_type: str) -> tuple[str, ...]:
    """Return the asynchronous reset, set or load pins of a Yosys flop type.

    Args:
        cell_type: A gate-level Yosys cell type.

    Returns:
        ``("R",)``, ``("S", "R")``, ``("L",)`` or nothing (synchronous resets
        of ``$_SDFF*`` are not asynchronous).
    """
    if _ASYNC_R.match(cell_type):
        return ("R",)
    if _ASYNC_SR.match(cell_type):
        return ("S", "R")
    return ("L",) if _ASYNC_L.match(cell_type) else ()


@dataclass(frozen=True)
class _Cell:
    """One cell of the netlist."""

    name: str
    type: str
    inputs: Mapping[str, Any]
    outputs: Mapping[str, Any]
    src: str | None


class Netlist:
    """A flattened gate-level module of Yosys's ``write_json``, ready for the rules.

    Attributes:
        cells: Cells by name.
        driver: Bit to ``(cell, output pin)``.
        inputs: Input bit to its name (``clk``, ``a[1]``).
        names: Bit to its preferred net name.
    """

    def __init__(self, module: Mapping[str, Any]) -> None:
        """Index one module of a Yosys JSON netlist.

        Args:
            module: ``modules[<top>]`` of the JSON.
        """
        self.cells: dict[str, _Cell] = {}
        self.driver: dict[Any, tuple[str, str]] = {}
        for name, cell in module.get("cells", {}).items():
            directions = cell.get("port_directions", {})
            connections = cell.get("connections", {})
            ins = {p: bits[0] for p, bits in connections.items() if directions.get(p) != "output"}
            outs = {p: bits for p, bits in connections.items() if directions.get(p) == "output"}
            src = cell.get("attributes", {}).get("src")
            self.cells[name] = _Cell(name, cell.get("type", ""), ins, outs, src)
            for pin, bits in outs.items():
                for bit in bits:
                    self.driver.setdefault(bit, (name, pin))
        self.inputs: dict[Any, str] = {}
        self.names: dict[Any, str] = {}
        ports = module.get("ports", {})
        for port, info in ports.items():
            bits = info.get("bits", [])
            for index, bit in enumerate(bits):
                label = port if len(bits) == 1 else f"{port}[{index}]"
                self.names.setdefault(bit, label)
                if info.get("direction") == "input":
                    self.inputs.setdefault(bit, label)
        netnames = sorted(module.get("netnames", {}).items(), key=lambda item: len(item[0]))
        for net, info in netnames:
            bits = info.get("bits", [])
            if info.get("hide_name"):
                continue
            for index, bit in enumerate(bits):
                self.names.setdefault(bit, net if len(bits) == 1 else f"{net}[{index}]")

    def name(self, bit: Any) -> str:
        """The net name of a bit (a constant's value, or ``$<n>``)."""
        return self.names.get(bit, str(bit) if isinstance(bit, str) else f"${bit}")

    def value(self, bit: Any, held: Mapping[Any, int], depth: int = 0) -> Value:
        """Evaluate a bit symbolically with some inputs held constant.

        Args:
            bit: A netlist bit.
            held: Input bits held at 0 or 1.
            depth: Current gate depth.

        Returns:
            A constant, a top-level input (maybe inverted), or opaque.
        """
        if bit in ("0", "1"):
            return ("const", int(bit))
        if bit in held:
            return ("const", held[bit])
        if bit in self.inputs:
            return ("port", self.inputs[bit], False)
        driver = self.driver.get(bit)
        if driver is None or depth > MAX_DEPTH:
            return _OPAQUE
        cell = self.cells[driver[0]]
        if _LATCH.match(cell.type):
            return self.value(cell.inputs["D"], held, depth + 1)
        gate = _GATES.get(cell.type)
        if gate is None:
            return _OPAQUE
        pins = {pin: self.value(b, held, depth + 1) for pin, b in cell.inputs.items()}
        return gate(pins)

    def cone(self, bit: Any) -> tuple[set[str], list[Any]]:
        """Return the combinational cone of a bit: its cells and its input bits.

        Args:
            bit: A netlist bit.

        Returns:
            ``(cell names, top-level input bits in order)``; flops end the
            cone, transparent latches do not.
        """
        cells: set[str] = set()
        ports: list[Any] = []
        stack = [bit]
        seen = set()
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            if current in self.inputs:
                ports.append(current)
                continue
            driver = self.driver.get(current)
            cell = self.cells[driver[0]] if driver else None
            if cell is None or not (cell.type in _GATES or _LATCH.match(cell.type)):
                continue
            cells.add(cell.name)
            stack.extend(cell.inputs.values())
        return cells, ports

    def bypass(self, bit: Any, targets: Iterable[str] | None) -> str | None:
        """Find a top-level input that, held constant, makes a net a top-level input.

        Args:
            bit: The net.
            targets: Input names the net may become (None: any input).

        Returns:
            ``<input>=<value>`` for the first control found, or None.
        """
        allowed = set(targets) if targets is not None else None
        _, ports = self.cone(bit)
        for control in ports[:MAX_CONTROLS]:
            for level in (1, 0):
                result = self.value(bit, {control: level})
                if result[0] != "port" or result[1] == self.inputs[control]:
                    continue
                if allowed is None or result[1] in allowed:
                    return f"{self.inputs[control]}={level}"
        return None


def _flops(net: Netlist) -> list[_Cell]:
    """The flops of a netlist, in name order."""
    return [cell for _, cell in sorted(net.cells.items()) if sy.FLOP_TYPE.match(cell.type)]


def _clock_ports(net: Netlist, clocks: SdcClocks) -> set[str]:
    """Inputs that are clocks: SDC ports, and inputs that clock a flop directly."""
    found = {name for name in net.inputs.values() if name in clocks.ports}
    for flop in _flops(net):
        value = net.value(flop.inputs["C"], {})
        if value[0] == "port":
            found.add(value[1])
    return found


@dataclass
class _Group:
    """Flops sharing one clock or reset problem."""

    count: int = 0
    src: str | None = None


def _bump(groups: dict[tuple[str, str], _Group], key: tuple[str, str], src: str | None) -> None:
    """Count one flop in a problem group."""
    group = groups.setdefault(key, _Group(src=src))
    group.count += 1


def _clock_of(
    net: Netlist, flop: _Cell, clocks: SdcClocks, clock_ports: set[str]
) -> tuple[str, bool, str | None]:
    """Classify a flop's clock: ``(label, declared, gated net or None)``."""
    bit = flop.inputs["C"]
    value = net.value(bit, {})
    if value[0] == "port":
        port = value[1]
        label = clocks.ports.get(port, port)
        return label, port in clocks.ports or port in clocks.names, None
    if value[0] == "const":
        return f"constant {value[1]}", False, None
    _, ports = net.cone(bit)
    roots = {net.inputs[p] for p in ports if net.inputs[p] in clock_ports}
    if not roots:
        names = {net.name(bit)}
        driver = net.driver.get(bit)
        if driver is not None:
            names |= {net.name(b) for bits in net.cells[driver[0]].outputs.values() for b in bits}
        matched = next((clocks.generated[o] for o in clocks.generated if _names(o) & names), None)
        label = matched or net.name(bit)
        return label, matched is not None or label in clocks.names, None
    if len(roots) == 1:
        (root,) = roots
        label = clocks.ports.get(root, root)
        return label, root in clocks.ports or root in clocks.names, net.name(bit)
    return net.name(bit), False, net.name(bit)


def _names(obj: str) -> set[str]:
    """The net names an SDC pin or net object can stand for (``u_div_reg/Q`` → ``u_div``)."""
    head = obj.split("/")[0]
    return {obj, head, head.removesuffix("_reg")}


def analyse(net: Netlist, clocks: SdcClocks) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Apply the netlist rules: latches, clocks, clock gating and asynchronous resets.

    Args:
        net: The gate-level netlist.
        clocks: The SDC's clocks.

    Returns:
        ``(findings, flops by clock label)``.
    """
    clock_ports = _clock_ports(net, clocks)
    by_clock: dict[str, int] = {}
    groups: dict[tuple[str, str], _Group] = {}
    clock_cells: set[str] = set()
    for flop in _flops(net):
        label, declared, gated = _clock_of(net, flop, clocks, clock_ports)
        by_clock[label] = by_clock.get(label, 0) + 1
        if not declared:
            _bump(groups, ("undeclared-clock", label), flop.src)
        if gated is not None:
            clock_cells |= net.cone(flop.inputs["C"])[0]
            if net.bypass(flop.inputs["C"], clock_ports) is None:
                _bump(groups, ("gated-clock", gated), flop.src)
        for pin in async_pins(flop.type):
            bit = flop.inputs[pin]
            value = net.value(bit, {})
            if value[0] in ("port", "const") or net.bypass(bit, None):
                continue
            _bump(groups, ("async-reset", net.name(bit)), flop.src)
    findings = []
    for name, cell in sorted(net.cells.items()):
        if _LATCH.match(cell.type) and name not in clock_cells:
            obj = net.name(cell.outputs["Q"][0])
            file, line = parse_src(cell.src)
            findings.append(raw("latch", obj, f"latch inferred on {obj}", file, line))
    messages = {
        "undeclared-clock": "{n} flop(s) on clock {o}, which the SDC does not declare",
        "gated-clock": "{n} flop(s) on gated clock {o} without a test bypass "
        "(no top-level input forces the clock through)",
        "async-reset": "{n} flop(s) with an asynchronous reset or set from {o}, not a top-level "
        "port, without a test bypass",
    }
    for (rule, obj), group in sorted(groups.items()):
        file, line = parse_src(group.src)
        findings.append(raw(rule, obj, messages[rule].format(n=group.count, o=obj), file, line))
    return findings, dict(sorted(by_clock.items()))


def apply_waivers(
    findings: Iterable[Mapping[str, Any]], waivers: Sequence[wv.Waiver]
) -> list[dict[str, Any]]:
    """Set ``waived_by`` and drop the source place used for matching.

    Args:
        findings: Raw findings.
        waivers: The Waiver table.

    Returns:
        ``{rule, severity, object, message, waived_by}`` findings.
    """
    return [
        {
            "rule": f["rule"],
            "severity": f["severity"],
            "object": f["object"],
            "message": f["message"],
            "waived_by": wv.waiver_for(
                waivers, "dft", f["rule"], f["file"], f["line"], f["object"]
            ),
        }
        for f in findings
    ]


def dft_results(
    findings: Sequence[Mapping[str, Any]], flops_by_clock: Mapping[str, int]
) -> dict[str, Any]:
    """Build the ``dftcheck`` results of contract §5.1.

    Args:
        findings: Findings with ``waived_by`` set.
        flops_by_clock: Flops per clock label.

    Returns:
        ``{findings, errors, waived, flops_by_clock}``.
    """
    ordered = sorted(findings, key=lambda f: (RULES.index(f["rule"]), f["object"]))
    waived = sum(1 for f in ordered if f["waived_by"])
    return {
        "findings": [dict(f) for f in ordered],
        "errors": len(ordered) - waived,
        "waived": waived,
        "flops_by_clock": dict(flops_by_clock),
    }


def yosys_script(target: ec.Target, sources: Sequence[str], check: str, netlist: str) -> str:
    """Write the Yosys script of a DFT run.

    Args:
        target: The target.
        sources: Its sources, project-relative.
        check: Where the ``check`` log goes.
        netlist: Where the JSON netlist goes.

    Returns:
        The script.
    """
    return (
        "\n".join(
            [
                *sy.read_commands(target, sources),
                f"hierarchy -check -top {target.top}",
                "proc",
                "flatten",
                f"tee -q -o {sy.quote_arg(check)} check",
                f"synth -flatten -top {target.top} -noabc",
                f"write_json {sy.quote_arg(netlist)}",
            ]
        )
        + "\n"
    )


# --------------------------------------------------------------------------
# Edge
# --------------------------------------------------------------------------


def _sdc(root: Path, target: ec.Target) -> tuple[SdcClocks, list[str], tuple[str, ...]]:
    """The target's SDC clocks, messages and inputs."""
    if not target.sdc:
        return SdcClocks(), [f"target {target.name} names no sdc: every clock is undeclared"], ()
    path = root / target.sdc
    if not path.is_file():
        return SdcClocks(), [f"{target.sdc} is missing: every clock is undeclared"], ()
    text = path.read_text(encoding="utf-8", errors="replace")
    return sdc_clocks(text), [], (target.sdc,)


def _netlist(path: Path, top: str) -> Netlist:
    """Load the top module of a Yosys JSON netlist."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DftError(f"yosys netlist is not valid JSON: {exc}") from exc
    modules = data.get("modules", {}) if isinstance(data, dict) else {}
    if top not in modules:
        raise DftError(f"yosys netlist has no module {top}")
    return Netlist(modules[top])


def run_dftcheck(
    root: Path, target: ec.Target, box: et.Toolbox, timeout: float = TIMEOUT
) -> et.Outcome:
    """Apply the DFT rules to a target.

    Args:
        root: Project root.
        target: The target.
        box: The toolbox.
        timeout: Seconds Yosys may run.

    Returns:
        The outcome of a ``dftcheck`` run (not ok when Yosys fails).

    Raises:
        MissingTool: When Yosys is missing.
        ConfigError: When a source pattern matches nothing.
    """
    exe = box.require("yosys")
    sources = ec.expand_sources(root, target)
    includes = ec.included_files(root, target, sources)
    clocks, messages, sdc_inputs = _sdc(root, target)
    waiver_path, waivers = wv.read_waivers(root)
    findings: list[dict[str, Any]] = []
    flops: dict[str, int] = {}
    ran = False
    with tempfile.TemporaryDirectory(prefix="npu-eda-dft-") as folder:
        scratch = Path(folder)
        check, netlist = scratch / "check.log", scratch / "net.json"
        script = yosys_script(target, sources, str(check), str(netlist))
        ok_run, notes = sy.run_yosys(root, exe, script, scratch, box.env, timeout)
        messages += notes + sy.missing_module_notes(root, target, sources, "\n".join(notes))
        if ok_run:
            try:
                rules, flops = analyse(_netlist(netlist, target.top), clocks)
                findings = parse_check_log(check.read_text(encoding="utf-8")) + rules
                ran = True
            except (DftError, OSError) as exc:
                messages.append(str(exc))
    results = dft_results(apply_waivers(findings, waivers), flops)
    messages += [f"{f['rule']}: {f['message']}" for f in results["findings"] if not f["waived_by"]]
    messages.append(
        f"dftcheck: {results['errors']} errors, {results['waived']} waived, flops by clock "
        f"{results['flops_by_clock']} (target {target.name})"
    )
    params = {
        "target": target.name,
        "tool": "yosys",
        "tool_version": box.version("yosys"),
        "top": target.top,
        "language": target.language,
        "defines": list(target.defines),
        "include_dirs": list(target.include_dirs),
    }
    inputs = (
        ec.CONFIG_PATH,
        *sources,
        *includes,
        *sdc_inputs,
        *((waiver_path,) if waiver_path else ()),
    )
    ok = ran and results["errors"] == 0
    return et.Outcome("dftcheck", ok, params, inputs, results, tuple(messages))
