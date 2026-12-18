"""Integration tests with the real open-source tools (skipped when a tool is missing).

Run them with the OSS CAD Suite: ``NPU_EDA_HOME=/path/to/oss-cad-suite pytest
tests/integration/test_eda_real_tools.py``. They scaffold each vendored Tiny
Tapeout template, fill it, and run lint, cocotb simulation, quick synthesis,
the DFT rules and the tile checks through ``npu-eda``; and they check the
parsers against what the tools really print.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from npu_harness import cli_eda, lint
from npu_harness import ttyaml as ty
from tests.edakit import CONFIG, TOP_V, make_project, needs, real_env, write

PINOUT = {"ui[0]": "STEP", "uo[0]": "SUM BIT 0"}
PIN_DOC = """\
| Pin | Port | Block | Direction | Description |
| --- | --- | --- | --- | --- |
| ui_in[0] | step | BLK-ctrl | in | Step input |
| uo_out[0] | sum_bit_0 | BLK-ctrl | out | Sum bit 0 |
| clk | clk | BLK-ctrl | in | Tile clock |
"""
SDC = "create_clock -name clk -period 20 [get_ports clk]\n"


def eda(run_cli, root: Path, *argv: str):
    """Run npu-eda in-process with the real environment."""
    return run_cli(cli_eda.main, [*argv, "--project-dir", str(root)], env=real_env())


def record(done) -> dict:
    return json.loads(done.out)


def fill_tile(root: Path) -> None:
    """Fill the scaffolded template so the Tiny Tapeout checks pass."""
    info = root / "pilot/tt/info.yaml"
    text = info.read_text()
    for key, value in (("title", "Demo"), ("author", "Ada"), ("description", "Adds two bytes")):
        text = ty.set_value(text, ("project", key), value)
    for pin, value in PINOUT.items():
        text = ty.set_value(text, ("pinout", pin), value)
    info.write_text(text)
    write(root, "pilot/tt/docs/info.md", "## How it works\n\nAdds.\n\n## How to test\n\nAdd.\n")
    write(root, "docs/design/tile-integration.md", PIN_DOC)
    write(root, "constraints/sdc/pilot.sdc", SDC)


@needs("verilator", "iverilog", "vvp", "yosys", "cocotb-config")
@pytest.mark.parametrize("pdk", ["sky130", "ihp", "gf180"])
def test_the_vendored_template_passes_the_whole_flow(run_cli, tmp_path, pdk):
    root = tmp_path / pdk
    assert eda(run_cli, root, "tt", "init", "--pdk", pdk, "--name", "acme_demo").code == 0
    fill_tile(root)
    for command in ("lint", "sim", "synth", "dftcheck"):
        done = eda(run_cli, root, command, "--json")
        assert done.code == 0, (command, done.out, done.err)
    sim = record(eda(run_cli, root, "sim", "--json"))
    assert sim["results"]["tests"][0]["name"] == "pilot/tt/test/test.py::test_project"
    assert sim["results"]["passed"] == 1 and sim["params"]["simulator"] == "icarus"
    synth = record(eda(run_cli, root, "synth", "--json"))["results"]
    assert synth["fits"] is True and synth["area_method"] == "estimate" and synth["latches"] == 0
    check = eda(run_cli, root, "tt", "check", "--json")
    assert check.code == 0, check.out
    assert not list(root.rglob("__pycache__")) and not list(root.rglob("results.xml"))
    assert not list(root.rglob("sim_build"))


@needs("verilator")
def test_verilator_findings_and_waivers_on_a_real_design(run_cli, tmp_path):
    top = TOP_V.replace("  wire _unused = &{ena, uio_in, 1'b0};\n", "")
    root = make_project(tmp_path / "chip", top=top)
    done = eda(run_cli, root, "lint", "--json")
    findings = record(done)["results"]["findings"]
    rules = {f["rule"] for f in findings}
    assert done.code == 1 and {"DECLFILENAME", "UNUSEDSIGNAL"} <= rules
    assert all(f["file"] == "pilot/tt/src/project.v" for f in findings)
    write(
        root,
        "docs/design/waivers.md",
        "| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "| WAIV-001 | verilator | DECLFILENAME | pilot/tt/src/project.v | TT file name | "
        "rtl-designer | chief-architect | G7 | Approved |\n"
        "| WAIV-002 | verilator | UNUSEDSIGNAL | pilot/tt/src/project.v | Spare inputs | "
        "rtl-designer | chief-architect | G7 | Approved |\n",
    )
    done = eda(run_cli, root, "lint", "--json")
    assert done.code == 0 and record(done)["results"]["waived"] == len(findings)


@needs("yosys")
def test_synth_and_dft_count_flops_by_clock(run_cli, tmp_path):
    root = make_project(tmp_path / "chip")
    write(root, "pilot/tt/info.yaml", 'project:\n  tiles: "1x1"\n')
    synth = record(eda(run_cli, root, "synth", "--json"))["results"]
    assert synth["flops"] == 8 and synth["cells"]["$_DFF_PN0_"] == 8
    dft = record(eda(run_cli, root, "dftcheck", "--json"))["results"]
    assert dft["flops_by_clock"] == {"clk": 8} and dft["errors"] == 0


@needs("yosys")
def test_dft_rules_on_the_fixture_design_with_real_yosys(run_cli, tmp_path):
    fixtures = Path(__file__).resolve().parents[1] / "fixtures" / "eda"
    config = CONFIG.replace('"tt_um_demo"', '"d"').replace("pilot/tt/src/*.v", "rtl/d.v")
    root = make_project(tmp_path / "chip", config=config)
    write(root, "rtl/d.v", (fixtures / "dft_rules.v").read_text())
    write(root, "constraints/sdc/pilot.sdc", (fixtures / "dft_rules.sdc").read_text())
    dft = record(eda(run_cli, root, "dftcheck", "--json"))["results"]
    assert {(f["rule"], f["object"]) for f in dft["findings"]} >= {
        ("latch", "lat_q"),
        ("async-reset", "r2"),
        ("gated-clock", "gclk"),
        ("undeclared-clock", "clk2"),
        ("undriven", "nod"),
        ("multi-driven", "a[1]"),
    }
    assert any(f["rule"] == "comb-loop" for f in dft["findings"])
    assert dft["flops_by_clock"] == {"clk2": 1, "div_clk": 1, "sys": 8}


@needs("verilator")
def test_hook_13_lints_the_target_with_the_real_verilator(tmp_path):
    root = make_project(tmp_path / "chip")
    tools = lint.real_tools(real_env())
    found = lint.lint_file(root, "pilot/tt/src/project.v", tools)
    assert [p.message.split(": ", 1)[1] for p in found][:1] == [
        "warning DECLFILENAME Filename 'project' does not match MODULE name: 'tt_um_demo'"
    ]


HALF_V = """\
module half (
    input  wire a,
    output wire y
);
  wire spare;
  assign y = a;
endmodule
"""


@needs("verilator")
def test_hook_13_lints_two_files_of_a_target_with_one_real_verilator_run(tmp_path):
    instance = "  wire half_y;\n  half u_half (.a(ui_in[0]), .y(half_y));\n  wire _unused"
    root = make_project(tmp_path / "chip", top=TOP_V.replace("  wire _unused", instance))
    write(root, "pilot/tt/src/half.v", HALF_V)
    tools = lint.real_tools(real_env())
    runs = []
    counting = lint.Tools(
        lambda *args: runs.append(args[0]) or tools.run(*args),
        tools.which,
        tools.has_module,
        tools.python,
        tools.env,
    )
    rels = ["pilot/tt/src/half.v", "pilot/tt/src/project.v"]
    found = lint.lint_files(root, rels, counting)
    assert len(runs) == 1
    assert [p.render() for p in found] == [
        "pilot/tt/src/half.v: [verilator] pilot/tt/src/half.v:5: warning UNUSEDSIGNAL "
        "Signal is not driven, nor used: 'spare'",
        "pilot/tt/src/project.v: [verilator] pilot/tt/src/project.v:2: warning DECLFILENAME "
        "Filename 'project' does not match MODULE name: 'tt_um_demo'",
        "pilot/tt/src/project.v: [verilator] pilot/tt/src/project.v:19: warning UNUSEDSIGNAL "
        "Signal is not used: 'half_y'",
    ]
    one_by_one = [p for rel in rels for p in lint.lint_file(root, rel, tools)]
    assert list(found) == one_by_one


@needs("iverilog")
def test_hook_13_icarus_fallback_reports_a_syntax_error(tmp_path, monkeypatch):
    root = make_project(tmp_path / "chip", top="module tt_um_demo (input wire a)\nendmodule\n")
    tools = lint.real_tools(real_env())
    hidden = lint.Tools(
        tools.run,
        lambda name: None if name == "verilator" else tools.which(name),
        tools.has_module,
        tools.python,
        {"PATH": real_env()["PATH"], "NPU_EDA_HOME": real_env().get("NPU_EDA_HOME", "")},
    )
    monkeypatch.setattr(
        "npu_harness.edatools.locate",
        lambda name, env, home: (
            None
            if name == "verilator"
            else __import__("tests.edakit", fromlist=["real_tool"]).real_tool(name)
        ),
    )
    (problem,) = lint.lint_file(root, "pilot/tt/src/project.v", hidden)
    assert problem.tool == "iverilog" and "syntax error" in problem.message


# A Verilog-2005 top (``bit`` is an ordinary name there, a keyword in SystemVerilog) over
# a SystemVerilog block, as a tile is once ``regmap.py --emit-sv`` has written a register
# block beside it.
MIXED_TOP = TOP_V.replace(
    "  reg [7:0] count;\n"
    "  always @(posedge clk or negedge rst_n)\n"
    "    if (!rst_n) count <= 8'd0;\n"
    "    else count <= count + ui_in;\n"
    "  assign uo_out  = count;\n",
    "  wire [7:0] bit;\n  assign bit = ui_in;\n  sub u_sub (.clk(clk), .a(bit), .y(uo_out));\n",
).replace("&{ena, uio_in, 1'b0}", "&{ena, uio_in, rst_n, 1'b0}")
SUB_SV = """\
`default_nettype none
module sub (input logic clk, input logic [7:0] a, output logic [7:0] y);
  always_ff @(posedge clk) y <= a;
endmodule
"""
NOT_LISTED = (
    "module sub is declared in pilot/tt/src/sub.sv, which is not one of target pilot's sources: "
    'add it to `sources` in eda/config.toml (for example "pilot/tt/src/*.sv")'
)


def mixed_tile(root: Path, sources: str) -> Path:
    """A ``verilog`` target whose top instantiates a module of a ``.sv`` file."""
    config = CONFIG.replace('["pilot/tt/src/*.v"]', sources)
    make_project(root, config=config, top=MIXED_TOP)
    (root / "pilot/tt/src/project.v").rename(root / "pilot/tt/src/tt_um_demo.v")
    write(root, "pilot/tt/src/sub.sv", SUB_SV)
    write(root, "pilot/tt/info.yaml", 'project:\n  tiles: "1x1"\n')
    return root


@needs("verilator")
def test_lint_reports_the_module_verilator_finds_outside_the_sources(run_cli, tmp_path):
    root = mixed_tile(tmp_path / "chip", '["pilot/tt/src/*.v"]')
    done = eda(run_cli, root, "lint", "--json")
    data = record(done)
    assert done.code == 1 and data["ok"] is False
    assert data["results"]["findings"] == [
        {
            "tool": "npu",
            "rule": "not-in-sources",
            "severity": "error",
            "file": "pilot/tt/src/sub.sv",
            "line": 2,
            "message": NOT_LISTED,
            "waived_by": None,
        }
    ]
    assert "pilot/tt/src/sub.sv" in data["inputs"]
    tools = lint.real_tools(real_env())
    (problem,) = lint.lint_file(root, "pilot/tt/src/tt_um_demo.v", tools)
    assert problem.tool == "npu" and NOT_LISTED in problem.message


@needs("yosys")
def test_synth_and_dftcheck_name_the_file_a_missing_module_is_in(run_cli, tmp_path):
    root = mixed_tile(tmp_path / "chip", '["pilot/tt/src/*.v"]')
    for command in ("synth", "dftcheck"):
        done = eda(run_cli, root, command, "--no-record")
        assert done.code == 1 and NOT_LISTED in done.out, (command, done.out)
        assert "is not part of the design" in done.out


@needs("verilator", "yosys")
def test_a_verilog_target_with_a_systemverilog_file_passes_every_engine(run_cli, tmp_path):
    root = mixed_tile(tmp_path / "chip", '["pilot/tt/src/*.v", "pilot/tt/src/*.sv"]')
    linted = eda(run_cli, root, "lint", "--json")
    assert linted.code == 0, linted.out
    assert record(linted)["params"]["language"] == "verilog"
    synth = eda(run_cli, root, "synth", "--json")
    assert synth.code == 0 and record(synth)["results"]["flops"] == 8, synth.out
    results = record(synth)["results"]
    flops = {"module": "sub", "cells": 8, "area_um2": results["area_um2"]}
    assert results["modules"] == [flops, {**flops, "module": "tt_um_demo"}], (
        "per-module areas, each module with the instances below it (finding P-12)"
    )
    shown = eda(run_cli, root, "synth", "--no-record")
    assert "modules by area (each with the instances below it): sub 160.154 µm²" in shown.out
    dft = eda(run_cli, root, "dftcheck", "--json")
    assert dft.code == 0 and record(dft)["results"]["flops_by_clock"] == {"clk": 8}, dft.out
    tools = lint.real_tools(real_env())
    assert lint.lint_file(root, "pilot/tt/src/sub.sv", tools) == ()


@needs("iverilog")
def test_hook_13_icarus_reads_a_verilog_target_as_verilog_2005(tmp_path, monkeypatch):
    root = mixed_tile(tmp_path / "chip", '["pilot/tt/src/*.v"]')
    (root / "pilot/tt/src/sub.sv").unlink()
    sub_v = (
        "module sub (input wire clk, input wire [7:0] a, output reg [7:0] y);\n"
        "  always @(posedge clk) y <= a;\nendmodule\n"
    )
    write(root, "pilot/tt/src/sub.v", sub_v)
    tools = lint.real_tools(real_env())
    hidden = lint.Tools(
        tools.run,
        lambda name: None if name == "verilator" else tools.which(name),
        tools.has_module,
        tools.python,
        {"PATH": real_env()["PATH"], "NPU_EDA_HOME": real_env().get("NPU_EDA_HOME", "")},
    )
    monkeypatch.setattr(
        "npu_harness.edatools.locate",
        lambda name, env, home: (
            None
            if name == "verilator"
            else __import__("tests.edakit", fromlist=["real_tool"]).real_tool(name)
        ),
    )
    assert lint.lint_file(root, "pilot/tt/src/tt_um_demo.v", hidden) == ()
    write(root, "eda/config.toml", CONFIG.replace('"verilog"', '"systemverilog"'))
    found = lint.lint_file(root, "pilot/tt/src/tt_um_demo.v", hidden)
    assert found and "tt_um_demo.v:12: syntax error" in found[0].message


PENDING_WRITE = '''

@cocotb.test()
async def test_ends_on_a_pin_write(dut):
    """The last test of the run: it fails with a pin write still pending."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="us").start())
    await ClockCycles(dut.clk, 2)
    dut.ui_in.value = 1
    assert dut.uo_out.value == 99, "first divergence: expected 99"
'''


@needs("iverilog", "vvp", "cocotb-config")
def test_sim_reports_what_a_crashed_simulator_said(run_cli, tmp_path):
    """Finding P-11, reproduced: Icarus crashes at exit and make deletes results.xml."""
    root = tmp_path / "crash"
    assert eda(run_cli, root, "tt", "init", "--pdk", "sky130", "--name", "crash").code == 0
    test = root / "pilot/tt/test/test.py"
    test.write_text(test.read_text() + PENDING_WRITE)
    done = eda(run_cli, root, "sim", "--no-record")
    assert done.code == 1, done.out
    assert "pilot/tt/test: make exited 2 without results.xml" in done.out
    assert "the simulator stopped after reporting 2 tests (1 passed, 1 failed)" in done.out
    assert "test.test_ends_on_a_pin_write failed" in done.out
    assert "AssertionError: first divergence: expected 99" in done.out
    assert "the simulator crashed at exit" in done.out
    settled = PENDING_WRITE.replace(
        '    assert dut.uo_out.value == 99, "first divergence: expected 99"\n',
        "    try:\n"
        '        assert dut.uo_out.value == 99, "first divergence: expected 99"\n'
        "    finally:\n"
        "        await ClockCycles(dut.clk, 1)\n",
    )
    test.write_text(test.read_text().replace(PENDING_WRITE, settled))
    done = eda(run_cli, root, "sim", "--no-record")
    assert done.code == 1 and "without results.xml" not in done.out, done.out
    assert "FAIL pilot/tt/test/test.py::test_ends_on_a_pin_write" in done.out
    assert "sim: 1 passed, 1 failed" in done.out


@needs("iverilog", "vvp", "cocotb-config")
def test_sim_set_switches_the_tile_waveform_on(run_cli, tmp_path):
    """Finding P-10: the project's copy of tb.v dumps only when asked, as the skill says."""
    root = tmp_path / "waves"
    assert eda(run_cli, root, "tt", "init", "--pdk", "sky130", "--name", "waves").code == 0
    bench = root / "pilot/tt/test/tb.v"
    dump = '    $dumpfile("tb.fst");\n    $dumpvars(0, tb);\n'
    assert dump in bench.read_text()
    guarded = '    if ($test$plusargs("waves")) begin\n  ' + dump.replace("\n    ", "\n      ")
    bench.write_text(bench.read_text().replace(dump, guarded + "    end\n"))
    makefile = root / "pilot/tt/test/Makefile"
    switch = "ifeq ($(WAVES),1)\nPLUSARGS += +waves\nendif\n\n# include cocotb's make rules"
    makefile.write_text(makefile.read_text().replace("# include cocotb's make rules", switch))
    done = eda(run_cli, root, "sim", "--json")
    assert done.code == 0 and record(done)["params"]["set"] == [], done.out
    assert not (root / "pilot/tt/test/tb.fst").exists()
    done = eda(run_cli, root, "sim", "--set", "WAVES=1", "--json")
    assert done.code == 0 and record(done)["params"]["set"] == ["WAVES=1"], done.out
    assert (root / "pilot/tt/test/tb.fst").stat().st_size > 0


@needs("verilator", "cocotb-config")
def test_cocotb_on_verilator(run_cli, tmp_path):
    root = tmp_path / "v"
    assert eda(run_cli, root, "tt", "init", "--pdk", "sky130", "--name", "vdemo").code == 0
    failing = eda(run_cli, root, "sim", "--simulator", "verilator", "--no-record")
    assert failing.code == 1 and "NEEDTIMINGOPT" in failing.out  # the template's tb.v has #1
    makefile = root / "pilot/tt/test/Makefile"
    makefile.write_text(
        makefile.read_text().replace(
            "# include cocotb's make rules",
            "ifeq ($(SIM),verilator)\nCOMPILE_ARGS += --timing\nendif\n\n"
            "# include cocotb's make rules",
        )
    )
    done = eda(run_cli, root, "sim", "--simulator", "verilator", "--seed", "5", "--json")
    assert done.code == 0, done.err
    results = record(done)["results"]
    assert results["simulator"] == "verilator" and results["tests"][0]["seed"] == 5
