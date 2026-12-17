"""Tests for npu_harness.edadft: the DFT rules on a Yosys netlist."""

from __future__ import annotations

import json
import shutil

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import edaconfig as ec
from npu_harness import edadft as dft
from npu_harness import edatools as et
from npu_harness import waivers as wv
from tests.conftest import FIXTURES
from tests.edakit import CONFIG, make_project, stub, write

EDA = FIXTURES / "eda"
NET = json.loads((EDA / "dft_net.json").read_text())["modules"]["d"]
# Named .txt, not .log: the repository ignores *.log, so a .log fixture is never committed.
CHECK = (EDA / "dft_check.txt").read_text()
SDC = (EDA / "dft_rules.sdc").read_text()


def test_sdc_clocks_names_ports_and_generated_objects():
    clocks = dft.sdc_clocks(SDC)
    assert clocks.names == {"sys", "div_clk"}
    assert clocks.ports == {"clk": "sys"}
    assert clocks.generated == {"div_reg/Q": "div_clk"}


def test_sdc_clocks_without_name_and_odd_commands():
    text = (
        "create_clock -period 5 [get_ports clk_a]  # unnamed\n"
        "create_clock -name virt -period 5\n"
        "create_clock -period 5\n"
        "create_generated_clock -name g -source [get_ports clk_a] -master_clock [get_clocks x] "
        "[get_nets {gen_q other}]\n"
        "set_false_path -from [get_ports a]\n"
    )
    clocks = dft.sdc_clocks(text)
    assert clocks.names == {"clk_a", "virt", "g"}
    assert clocks.ports == {"clk_a": "clk_a"}
    assert clocks.generated == {"gen_q": "g", "other": "g"}


def test_parse_src():
    assert dft.parse_src("rtl/a.v:27.3-27.34|rtl/b.v:1.1-2.2") == ("rtl/a.v", 27)
    assert dft.parse_src(None) == ("", 0)
    assert dft.parse_src("garbage") == ("", 0)


def test_parse_check_log_of_the_fixture():
    found = dft.parse_check_log(CHECK)
    assert [(f["rule"], f["object"]) for f in found] == [
        ("multi-driven", "a[1]"),
        ("undriven", "nod"),
        ("comb-loop", "d.v:35, d.v:34"),
    ]
    assert found[2]["file"] == "d.v" and found[2]["line"] == 35


def test_parse_check_log_loop_wires_and_repeats():
    text = (
        "Warning: multiple conflicting drivers for top.\\x:\n"
        "Warning: multiple conflicting drivers for top.\\x:\n"
        "Warning: found logic loop in module top:\n"
        "    cell $and$1 ($and)\n"
        "    wire \\l2 source: rtl/t.v:4.1-4.9\n"
        "    wire \\l1\n"
        "Done.\n"
        "Warning: found logic loop in module top:\n"
    )
    found = dft.parse_check_log(text)
    assert [(f["rule"], f["object"], f["line"]) for f in found] == [
        ("multi-driven", "x", 0),
        ("comb-loop", "l2, l1", 4),
        ("comb-loop", "unknown", 0),
    ]


def test_analyse_the_fixture_netlist():
    findings, by_clock = dft.analyse(dft.Netlist(NET), dft.sdc_clocks(SDC))
    assert [(f["rule"], f["object"], f["line"]) for f in findings] == [
        ("latch", "lat_q", 30),
        ("async-reset", "r2", 9),
        ("gated-clock", "gclk", 12),
        ("undeclared-clock", "clk2", 26),
    ]
    assert by_clock == {"clk2": 1, "div_clk": 1, "sys": 8}
    _, undeclared = dft.analyse(dft.Netlist(NET), dft.SdcClocks())
    assert undeclared == {"clk": 8, "clk2": 1, "div": 1}


def _module(cells, inputs=("clk",), outputs=(), netnames=None):
    """A tiny netlist: one-bit ports numbered from 2."""
    ports = {}
    bit = 2
    for name in inputs:
        ports[name] = {"direction": "input", "bits": [bit]}
        bit += 1
    for name in outputs:
        ports[name] = {"direction": "output", "bits": [bit]}
        bit += 1
    return {"ports": ports, "cells": cells, "netnames": netnames or {}}


def _cell(kind, outputs, **pins):
    directions = {pin: "output" if pin in outputs else "input" for pin in pins}
    return {
        "type": kind,
        "port_directions": directions,
        "connections": {p: [b] for p, b in pins.items()},
    }


def test_clock_from_two_ports_constant_and_blackbox():
    cells = {
        "g": _cell("$_AND_", ("Y",), A=2, B=3, Y=10),
        "f1": _cell("$_DFF_P_", ("Q",), C=10, D=4, Q=11),
        "f2": _cell("$_DFF_P_", ("Q",), C="1", D=4, Q=12),
        "bb": _cell("macro", ("Y",), A=4, Y=13),
        "f3": _cell("$_DFF_P_", ("Q",), C=13, D=4, Q=14),
    }
    net = dft.Netlist(_module(cells, inputs=("clk_a", "clk_b", "d")))
    clocks = dft.SdcClocks(frozenset({"a", "b"}), {"clk_a": "a", "clk_b": "b"}, {})
    findings, by_clock = dft.analyse(net, clocks)
    assert by_clock == {"$10": 1, "$13": 1, "constant 1": 1}
    # Holding clk_a at 1 passes clk_b: a two-clock gate has a bypass, but no declared clock.
    assert {(f["rule"], f["object"]) for f in findings} == {
        ("undeclared-clock", "$10"),
        ("undeclared-clock", "constant 1"),
        ("undeclared-clock", "$13"),
    }


def test_bypass_must_reach_an_allowed_input_and_undriven_clocks():
    cells = {
        "g": _cell("$_AND_", ("Y",), A=2, B=3, Y=10),
        "f": _cell("$_DFF_P_", ("Q",), C=99, D=3, Q=11),
    }
    net = dft.Netlist(_module(cells, inputs=("clk", "en")))
    assert net.bypass(10, {"clk"}) == "en=1"
    assert net.bypass(10, {"other"}) is None
    _, by_clock = dft.analyse(net, dft.SdcClocks())
    assert by_clock == {"$99": 1}


def test_async_set_reset_and_load_pins():
    cells = {
        "sr": _cell("$_DFFSR_PNN_", ("Q",), C=2, S=3, R="0", D=4, Q=10),
        "ld": _cell("$_ALDFF_PP_", ("Q",), C=2, L=10, AD=4, D=4, Q=11),
        "sync": _cell("$_SDFF_PN0_", ("Q",), C=2, R=11, D=4, Q=12),
    }
    net = dft.Netlist(_module(cells, inputs=("clk", "set_n", "d")))
    findings, _ = dft.analyse(net, dft.SdcClocks(frozenset({"clk"}), {"clk": "clk"}, {}))
    assert [(f["rule"], f["object"]) for f in findings] == [("async-reset", "$10")]
    assert dft.async_pins("$_DFFE_PN0P_") == ("R",)
    assert dft.async_pins("$_DFFSRE_PPPP_") == ("S", "R")
    assert dft.async_pins("$_ALDFFE_PPP_") == ("L",)
    assert dft.async_pins("$_SDFF_PN0_") == ()


def test_evaluator_depth_limit_and_names(monkeypatch):
    cells = {f"b{i}": _cell("$_BUF_", ("Y",), A=10 + i, Y=11 + i) for i in range(5)}
    cells["drv"] = _cell("$_BUF_", ("Y",), A=2, Y=10)
    net = dft.Netlist(_module(cells, netnames={"hidden": {"hide_name": 1, "bits": [11]}}))
    assert net.value(15, {}) == ("port", "clk", False)
    monkeypatch.setattr(dft, "MAX_DEPTH", 2)
    assert net.value(15, {}) == ("opaque",)
    assert net.name(11) == "$11" and net.name("x") == "x" and net.name(2) == "clk"
    wide = dft.Netlist(
        {
            "ports": {"bus": {"direction": "input", "bits": [2, 3]}},
            "netnames": {"pair": {"hide_name": 0, "bits": [4, 5]}},
        }
    )
    assert (wide.name(3), wide.name(5)) == ("bus[1]", "pair[1]")


_BITS = st.sampled_from([0, 1])
_TRUTH = {
    "$_BUF_": lambda p: p["A"],
    "$_TBUF_": lambda p: p["A"],
    "$_NOT_": lambda p: 1 - p["A"],
    "$_AND_": lambda p: p["A"] & p["B"],
    "$_NAND_": lambda p: 1 - (p["A"] & p["B"]),
    "$_OR_": lambda p: p["A"] | p["B"],
    "$_NOR_": lambda p: 1 - (p["A"] | p["B"]),
    "$_XOR_": lambda p: p["A"] ^ p["B"],
    "$_XNOR_": lambda p: 1 - (p["A"] ^ p["B"]),
    "$_ANDNOT_": lambda p: p["A"] & (1 - p["B"]),
    "$_ORNOT_": lambda p: p["A"] | (1 - p["B"]),
    "$_MUX_": lambda p: p["B"] if p["S"] else p["A"],
    "$_NMUX_": lambda p: 1 - (p["B"] if p["S"] else p["A"]),
    "$_AOI3_": lambda p: 1 - ((p["A"] & p["B"]) | p["C"]),
    "$_OAI3_": lambda p: 1 - ((p["A"] | p["B"]) & p["C"]),
    "$_AOI4_": lambda p: 1 - ((p["A"] & p["B"]) | (p["C"] & p["D"])),
    "$_OAI4_": lambda p: 1 - ((p["A"] | p["B"]) & (p["C"] | p["D"])),
}


@given(st.sampled_from(sorted(_TRUTH)), st.fixed_dictionaries(dict.fromkeys("ABCDS", _BITS)))
def test_every_gate_evaluates_constants_like_its_truth_table(kind, levels):
    pins = {pin: ("const", level) for pin, level in levels.items()}
    assert dft._GATES[kind](pins) == ("const", _TRUTH[kind](levels))


@given(
    st.sampled_from(sorted(_TRUTH)),
    st.fixed_dictionaries(dict.fromkeys("ABCDS", _BITS)),
    st.sampled_from("ABCDS"),
    st.booleans(),
)
def test_a_symbolic_result_agrees_with_every_value_of_the_input(kind, levels, free, inverted):
    pins = {pin: ("const", level) for pin, level in levels.items()}
    pins[free] = ("port", "x", inverted)
    result = dft._GATES[kind](pins)
    for level in (0, 1):
        concrete = {**levels, free: level ^ int(inverted)}
        expected = _TRUTH[kind](concrete)
        if result[0] == "const":
            assert result[1] == expected
        elif result[0] == "port":
            assert (level ^ int(result[2])) == expected


def test_symbolic_identities_on_the_same_input():
    x, nx = ("port", "x", False), ("port", "x", True)
    assert dft._and(x, nx) == ("const", 0) and dft._and(x, x) == x
    assert dft._or(x, nx) == ("const", 1)
    assert dft._xor(x, nx) == ("const", 1) and dft._xor(x, x) == ("const", 0)
    assert dft._mux(x, x, ("port", "s", False)) == x
    assert dft._not(("opaque",)) == ("opaque",)
    assert dft._xor(x, ("port", "y", False)) == ("opaque",)
    assert dft._xor(x, ("const", 1)) == nx and dft._xor(x, ("const", 0)) == x
    assert dft._xor(("const", 1), x) == nx


def _waivers(root):
    write(
        root,
        wv.WAIVERS_PATH,
        "| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "| WAIV-001 | dft | latch | lat_* | Status latch | dft-engineer | chief-architect | G7 "
        "| Approved |\n"
        "| WAIV-002 | dft | comb-loop | d.v:35 | Ring oscillator | dft-engineer | "
        "chief-architect | G7 | Approved |\n",
    )


def _yosys(tmp_path, net_doc=None, code=0):
    bin_dir = tmp_path / "tools"
    net_text = json.dumps(net_doc if net_doc is not None else {"modules": {"tt_um_demo": NET}})
    stub(
        bin_dir,
        "yosys",
        f"""\
if argv == ["-V"]:
    print("Yosys 0.72+25"); sys.exit(0)
script = Path(argv[argv.index("-s") + 1]).read_text()
for line in script.splitlines():
    words = line.split()
    if line.startswith("tee -q -o"):
        Path(words[3]).write_text({CHECK!r})
    if words and words[0] == "write_json":
        Path(words[1]).write_text({net_text!r})
sys.exit({code})
""",
    )
    return et.toolbox({"PATH": str(bin_dir)}, None)


def test_run_dftcheck_records_findings_waivers_and_inputs(tmp_path):
    root = make_project(tmp_path / "chip")
    write(root, "constraints/sdc/pilot.sdc", SDC)
    _waivers(root)
    outcome = dft.run_dftcheck(root, ec.read_config(root).targets[0], _yosys(tmp_path))
    results = outcome.results
    assert set(results) == {"findings", "errors", "waived", "flops_by_clock"}
    assert (results["errors"], results["waived"]) == (5, 2)
    assert results["flops_by_clock"] == {"clk2": 1, "div_clk": 1, "sys": 8}
    first = results["findings"][0]
    assert first == {
        "rule": "latch",
        "severity": "error",
        "object": "lat_q",
        "message": "latch inferred on lat_q (d.v:30)",
        "waived_by": "WAIV-001",
    }
    assert not outcome.ok
    assert outcome.inputs == (
        "eda/config.toml",
        "pilot/tt/src/project.v",
        "constraints/sdc/pilot.sdc",
        "docs/design/waivers.md",
    )
    assert outcome.params["tool"] == "yosys" and outcome.params["target"] == "pilot"
    assert any(m.startswith("gated-clock: 1 flop(s) on gated clock gclk") for m in outcome.messages)


def test_run_dftcheck_clean_design_passes(tmp_path):
    clean = {
        "ports": {
            "clk": {"direction": "input", "bits": [2]},
            "rst_n": {"direction": "input", "bits": [3]},
        },
        "cells": {"f": _cell("$_DFF_PN0_", ("Q",), C=2, R=3, D=4, Q=4)},
        "netnames": {},
    }
    root = make_project(tmp_path / "chip")
    box = _yosys(tmp_path, {"modules": {"tt_um_demo": clean}})
    stub(
        tmp_path / "tools",
        "yosys",
        (tmp_path / "tools" / "yosys").read_text().split("\n", 1)[1].replace(repr(CHECK), "''"),
    )
    outcome = dft.run_dftcheck(root, ec.read_config(root).targets[0], box)
    assert outcome.ok and outcome.results["flops_by_clock"] == {"clk": 1}


def test_run_dftcheck_without_sdc_or_with_a_missing_one(tmp_path):
    config = CONFIG.replace('sdc = "constraints/sdc/pilot.sdc"', 'sdc = ""')
    root = make_project(tmp_path / "chip", config=config)
    outcome = dft.run_dftcheck(root, ec.read_config(root).targets[0], _yosys(tmp_path))
    assert any("names no sdc" in m for m in outcome.messages)
    root2 = make_project(tmp_path / "chip2")
    (root2 / "constraints/sdc/pilot.sdc").unlink()
    outcome = dft.run_dftcheck(root2, ec.read_config(root2).targets[0], _yosys(tmp_path))
    assert any("pilot.sdc is missing" in m for m in outcome.messages)
    assert "constraints/sdc/pilot.sdc" not in outcome.inputs


def test_run_dftcheck_yosys_and_netlist_failures(tmp_path):
    root = make_project(tmp_path / "chip")
    target = ec.read_config(root).targets[0]
    outcome = dft.run_dftcheck(root, target, _yosys(tmp_path, code=1))
    assert not outcome.ok and any("yosys exited 1" in m for m in outcome.messages)
    outcome = dft.run_dftcheck(root, target, _yosys(tmp_path, {"modules": {}}))
    assert any("no module tt_um_demo" in m for m in outcome.messages)
    box = _yosys(tmp_path)
    stub(
        tmp_path / "tools",
        "yosys",
        (tmp_path / "tools" / "yosys")
        .read_text()
        .split("\n", 1)[1]
        .replace("Path(words[1]).write_text(", "Path(words[1]).write_text('{' or "),
    )
    outcome = dft.run_dftcheck(root, target, box)
    assert any("not valid JSON" in m for m in outcome.messages)
    with pytest.raises(et.MissingTool):
        dft.run_dftcheck(root, target, et.toolbox({"PATH": ""}, None))


def test_yosys_script_reads_checks_and_writes_the_netlist():
    target = ec.Target("t", "top", ("a.sv",), language="systemverilog")
    assert dft.yosys_script(target, ("a.sv",), "/t/c.log", "/t/n.json").splitlines() == [
        "read_verilog -sv a.sv",
        "hierarchy -check -top top",
        "proc",
        "flatten",
        "tee -q -o /t/c.log check",
        "synth -flatten -top top -noabc",
        "write_json /t/n.json",
    ]


def test_fixture_source_is_kept_for_regeneration():
    assert shutil.which  # the fixture's Verilog and SDC sit beside the netlist
    assert (EDA / "dft_rules.v").read_text().startswith("module d (")
