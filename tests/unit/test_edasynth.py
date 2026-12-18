"""Tests for npu_harness.edasynth: Yosys quick synthesis, area and tile fit."""

from __future__ import annotations

import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import edaconfig as ec
from npu_harness import edasynth as sy
from npu_harness import edatools as et
from npu_harness import tttile as tt
from tests.edakit import CONFIG, make_project, stub, write

# Captured from Yosys 0.72 (synth -flatten; stat -json) on a small design.
GENERIC = {
    "creator": "Yosys 0.72+25",
    "modules": {},
    "design": {
        "num_cells": 13,
        "num_cells_by_type": {
            "$_AND_": 1,
            "$_DFF_P_": 4,
            "$_DLATCH_P_": 1,
            "$_NAND_": 1,
            "$_NOT_": 1,
            "$_XNOR_": 1,
            "$_XOR_": 2,
            "$scopeinfo": 1,
            "macro_x": 1,
        },
    },
}
MAPPED = {"design": {"area": 292.1184, "num_cells_by_type": {"sg13g2_inv_1": 1}}}


def test_cell_classes_cover_gates_flops_and_latches():
    assert sy.cell_classes("$_NOT_") == ("inv",)
    assert sy.cell_classes("$_ANDNOT_") == ("and2",)
    assert sy.cell_classes("$_DFF_PN0_") == ("dffr",)
    assert sy.cell_classes("$_DFFE_PP_") == ("dff", "mux2")
    assert sy.cell_classes("$_SDFFCE_PN0P_") == ("dff", "mux2", "and2")
    assert sy.cell_classes("$_DFFSRE_PPPP_") == ("dffsr", "mux2")
    assert sy.cell_classes("$_DLATCH_N_") == ("latch",)
    assert sy.cell_classes("$_DLATCH_PN0_") == ("latch", "and2")
    assert sy.cell_classes("$_MUX8_") == ("mux2",) * 7
    assert sy.cell_classes("$_FUNNY_") == ("mux2",)
    assert sy.cell_classes("macro_x") == ()


def test_counts_of_flops_latches_and_blackboxes():
    cells = sy.generic_cells(GENERIC)
    assert "$scopeinfo" not in cells and cells["$_DFF_P_"] == 4
    assert sy.flop_count(cells) == 4
    assert sy.latch_count(cells) == 1
    assert sy.blackboxes(cells) == ["macro_x"]
    assert sy.flop_count({"$adff": 2, "$_SDFF_PP0_": 1}) == 3
    assert sy.latch_count({"$_SR_NN_": 1, "$dlatch": 1}) == 2


def test_estimate_area_per_pdk():
    cells = {"$_NOT_": 2, "$_DFF_P_": 1, "macro_x": 3}
    assert sy.estimate_area(cells, "sky130A") == pytest.approx(2 * 3.7536 + 20.0192)
    assert sy.estimate_area(cells, "gf180") == pytest.approx(2 * 8.7808 + 63.6608)
    assert sy.estimate_area(cells, "ihp-sg13cmos5l") == pytest.approx(2 * 5.4432 + 48.9888)
    assert sy.estimate_area(cells, "tsmc16") is None
    for table in sy.CELL_AREAS.values():
        assert set(table) == set(sy.CLASSES)


def test_synth_results_with_tile_fit():
    cells = sy.generic_cells(GENERIC)
    results = sy.synth_results("top", cells, 1000.0, "estimate", 17954.72, 40.0)
    assert results == {
        "top": "top",
        "cells": cells,
        "total_cells": 12,
        "flops": 4,
        "latches": 1,
        "blackboxes": ["macro_x"],
        "area_um2": 1000.0,
        "area_method": "estimate",
        "tile_area_um2": 17954.72,
        "fill_pct": 5.5696,
        "fits": True,
        "modules": [],
    }
    full = sy.synth_results("top", cells, 11000.0, "estimate", 17954.72, 40.0)
    assert full["fits"] is False and full["fill_pct"] == 61.2652
    production = sy.synth_results("top", cells, 1000.0, "liberty", None, 40.0)
    assert (production["tile_area_um2"], production["fill_pct"], production["fits"]) == (
        None,
        None,
        None,
    )
    failed = sy.synth_results("top", {}, None, "estimate", 17954.72, 40.0)
    assert (failed["fill_pct"], failed["fits"]) == (None, None)


def test_script_for_estimate_and_liberty():
    target = ec.Target("pilot", "top", ("a.v",), ("inc dir",), ("X=1",), "systemverilog")
    script = sy.yosys_script(target, ("a.v", "my dir/b.v"), "/tmp/g.json", None, None)
    assert script.splitlines() == [
        'read_verilog -sv -DX=1 "-Iinc dir" a.v "my dir/b.v"',
        "synth -flatten -top top",
        "tee -q -o /tmp/g.json stat -json",
    ]
    mapped = sy.yosys_script(target, ("a.v",), "/tmp/g.json", "/tmp/m.json", "lib/x.lib")
    assert mapped.splitlines()[3:] == [
        "dfflibmap -liberty lib/x.lib",
        "abc -liberty lib/x.lib",
        "opt_clean",
        "tee -q -o /tmp/m.json stat -json -liberty lib/x.lib",
    ]
    verilog = ec.Target("p", "top", ("a.v",))
    assert sy.yosys_script(verilog, ("a.v",), "g", None, None).startswith("read_verilog a.v\n")


def _yosys(tmp_path, generic=GENERIC, mapped=MAPPED, code=0, err="Warning: Latch inferred\n"):
    bin_dir = tmp_path / "tools"
    stub(
        bin_dir,
        "yosys",
        f"""\
if argv == ["-V"]:
    print("Yosys 0.72+25 (git sha1 6655329b6)"); sys.exit(0)
script = Path(argv[argv.index("-s") + 1]).read_text()
Path(os.environ["YOSYS_LOG"]).write_text(script)
outs = [line.split()[3] for line in script.splitlines() if line.startswith("tee -q -o")]
docs = [{generic!r}, {mapped!r}]
for out, doc in zip(outs, docs):
    if doc is not None:
        Path(out).write_text(json.dumps(doc))
sys.stderr.write({err!r})
sys.exit({code})
""",
    )
    return bin_dir


def _pilot(tmp_path, tiles="1x1"):
    root = make_project(tmp_path / "chip")
    write(root, "pilot/tt/info.yaml", f'project:\n  tiles: "{tiles}"\nyaml_version: 6\n')
    return root


def test_run_synth_estimate_for_the_pilot_tile(tmp_path):
    root = _pilot(tmp_path)
    log = tmp_path / "script.ys"
    box = et.toolbox({"PATH": str(_yosys(tmp_path)), "YOSYS_LOG": str(log)}, None)
    target = ec.read_config(root).targets[0]
    outcome = sy.run_synth(root, target, box, headroom=40.0)
    assert "synth -flatten -top tt_um_demo" in log.read_text()
    assert not outcome.ok  # a latch and an undeclared blackbox
    results = outcome.results
    assert results["area_method"] == "estimate"
    assert results["tile_area_um2"] == tt.tile_area_um2("sky130A", "1x1")
    assert results["fits"] is True and results["latches"] == 1
    assert outcome.inputs == ("eda/config.toml", "pilot/tt/src/project.v", "pilot/tt/info.yaml")
    assert outcome.params == {
        "target": "pilot",
        "tool": "yosys",
        "tool_version": "Yosys 0.72+25 (git sha1 6655329b6)",
        "top": "tt_um_demo",
        "language": "verilog",
        "defines": [],
        "include_dirs": ["pilot/tt/src"],
        "pdk": "sky130A",
        "liberty": None,
        "macros": [],
        "tile_area_headroom_pct": 40.0,
    }
    assert any("1 latch" in m for m in outcome.messages)
    assert any("undeclared blackbox macro_x" in m for m in outcome.messages)
    assert any("Warning: Latch inferred" in m for m in outcome.messages)


def test_run_synth_with_liberty_and_declared_macros(tmp_path):
    clean = json.loads(json.dumps(GENERIC))
    del clean["design"]["num_cells_by_type"]["$_DLATCH_P_"]
    config = (
        CONFIG.replace('liberty = ""', 'liberty = "eda/lib/cells.lib"') + 'macros = ["macro_x"]\n'
    )
    root = make_project(tmp_path / "chip", config=config)
    write(root, "eda/lib/cells.lib", "library (x) {}\n")
    write(root, "pilot/tt/info.yaml", 'project:\n  tiles: "1x1"\n')
    log = tmp_path / "script.ys"
    box = et.toolbox({"PATH": str(_yosys(tmp_path, generic=clean)), "YOSYS_LOG": str(log)}, None)
    outcome = sy.run_synth(root, ec.read_config(root).targets[0], box, headroom=40.0)
    assert outcome.ok
    assert outcome.results["area_method"] == "liberty"
    assert outcome.results["area_um2"] == 292.1184
    assert "eda/lib/cells.lib" in outcome.inputs
    assert outcome.params["liberty"] == "eda/lib/cells.lib"
    override = sy.run_synth(
        root, ec.read_config(root).targets[0], box, headroom=40.0, liberty="eda/lib/cells.lib"
    )
    assert override.params["liberty"] == "eda/lib/cells.lib"


def test_run_synth_production_target_needs_no_tile(tmp_path):
    config = CONFIG.replace('name = "pilot"', 'name = "production"').replace(
        'pdk = "sky130A"', 'pdk = "gf180mcuD"'
    )
    clean = {"design": {"num_cells_by_type": {"$_NOT_": 1}}}
    root = make_project(tmp_path / "chip", config=config)
    log = tmp_path / "script.ys"
    box = et.toolbox({"PATH": str(_yosys(tmp_path, generic=clean)), "YOSYS_LOG": str(log)}, None)
    outcome = sy.run_synth(root, ec.read_config(root).targets[0], box)
    assert outcome.ok and outcome.results["fits"] is None
    assert outcome.results["area_um2"] == 8.7808
    assert "pilot/tt/info.yaml" not in outcome.inputs


def test_run_synth_pilot_tile_problems_fail_the_run(tmp_path):
    clean = {"design": {"num_cells_by_type": {"$_NOT_": 1}}}
    root = make_project(tmp_path / "chip")
    log = tmp_path / "script.ys"
    box = et.toolbox({"PATH": str(_yosys(tmp_path, generic=clean)), "YOSYS_LOG": str(log)}, None)
    target = ec.read_config(root).targets[0]
    outcome = sy.run_synth(root, target, box)
    assert not outcome.ok and any("pilot/tt/info.yaml is missing" in m for m in outcome.messages)
    write(root, "pilot/tt/info.yaml", "project: [\n")
    outcome = sy.run_synth(root, target, box)
    assert any("pilot/tt/info.yaml:" in m for m in outcome.messages)
    write(root, "pilot/tt/info.yaml", 'project:\n  tiles: "9x9"\n')
    outcome = sy.run_synth(root, target, box)
    assert any("tiles '9x9' is not a sky130A tile" in m for m in outcome.messages)
    write(root, "pilot/tt/info.yaml", "x: 1\n")
    outcome = sy.run_synth(root, target, box)
    assert any("tiles 'None' is not a sky130A tile" in m for m in outcome.messages)


def test_run_synth_failures(tmp_path):
    root = _pilot(tmp_path)
    log = tmp_path / "script.ys"
    env = {"YOSYS_LOG": str(log)}
    failing = _yosys(tmp_path, generic=None, code=1, err="ERROR: Module `\\foo' is not part\n")
    box = et.toolbox({**env, "PATH": str(failing)}, None)
    target = ec.read_config(root).targets[0]
    outcome = sy.run_synth(root, target, box)
    assert not outcome.ok and outcome.results["area_um2"] is None
    assert any("yosys exited 1" in m and "ERROR: Module" in m for m in outcome.messages)
    (failing / "yosys").write_text("#!/nonexistent/interpreter\n")
    outcome = sy.run_synth(root, target, box)
    assert any("yosys could not start" in m for m in outcome.messages)
    slow = stub(tmp_path / "slow", "yosys", "import time\ntime.sleep(5)\n")
    outcome = sy.run_synth(root, target, et.toolbox({"PATH": str(slow.parent)}, None), timeout=0.3)
    assert any("timed out" in m for m in outcome.messages)
    garbled = _yosys(tmp_path / "g", generic="not json")
    stub(
        garbled,
        "yosys",
        (garbled / "yosys")
        .read_text()
        .split("\n", 1)[1]
        .replace("Path(out).write_text(json.dumps(doc))", "Path(out).write_text('{')"),
    )
    outcome = sy.run_synth(root, target, et.toolbox({**env, "PATH": str(garbled)}, None))
    assert any("not valid JSON" in m for m in outcome.messages)


def test_run_synth_without_cell_areas_or_yosys(tmp_path):
    config = CONFIG.replace('pdk = "sky130A"', 'pdk = "tsmc16"').replace('"pilot"', '"prod"')
    root = make_project(tmp_path / "chip", config=config)
    box = et.toolbox({"PATH": str(_yosys(tmp_path)), "YOSYS_LOG": str(tmp_path / "l")}, None)
    with pytest.raises(sy.SynthError, match="no cell areas for PDK 'tsmc16'"):
        sy.run_synth(root, ec.read_config(root).targets[0], box)
    with pytest.raises(sy.SynthError, match="liberty eda/x.lib is missing"):
        sy.run_synth(root, ec.read_config(root).targets[0], box, liberty="eda/x.lib")
    write(root, "eda/my cells.lib", "")
    with pytest.raises(sy.SynthError, match="liberty 'eda/my cells.lib' must not hold white space"):
        sy.run_synth(root, ec.read_config(root).targets[0], box, liberty="eda/my cells.lib")
    with pytest.raises(et.MissingTool, match="yosys"):
        sy.run_synth(root, ec.read_config(root).targets[0], et.toolbox({"PATH": ""}, None))


def test_gate_headroom_reads_g5_or_defaults(tmp_path):
    plugin = tmp_path / "plugin"
    project = tmp_path / "project"
    project.mkdir()
    assert sy.gate_headroom(project, plugin) == 40.0
    write(
        plugin,
        "config/gates.toml",
        '[G5]\nname = "RTL freeze"\ncloses = "S8"\nnext_stage = "S9"\nmode = "auto"\n'
        "params = { tile_area_headroom_pct = 45.0 }\n",
    )
    assert sy.gate_headroom(project, plugin) == 45.0
    write(plugin, "config/gates.toml", '[G4]\nname = "x"\n')
    assert sy.gate_headroom(project, plugin) == 40.0


@given(
    st.dictionaries(
        st.sampled_from(
            ["$_NOT_", "$_AND_", "$_XOR_", "$_MUX_", "$_DFF_P_", "$_DFF_PN0_", "$_DLATCH_P_"]
        ),
        st.integers(0, 10_000),
    ),
    st.sampled_from(sorted(sy.CELL_AREAS)),
)
def test_estimate_is_additive_and_monotonic(cells, pdk):
    total = sy.estimate_area(cells, pdk)
    parts = sum(sy.estimate_area({kind: n}, pdk) for kind, n in cells.items())
    assert total == pytest.approx(parts)
    more = {**cells, "$_NOT_": cells.get("$_NOT_", 0) + 1}
    assert sy.estimate_area(more, pdk) > total


def test_run_synth_reports_a_tile_that_does_not_fit(tmp_path):
    root = _pilot(tmp_path)
    box = et.toolbox({"PATH": str(_yosys(tmp_path)), "YOSYS_LOG": str(tmp_path / "l")}, None)
    outcome = sy.run_synth(root, ec.read_config(root).targets[0], box, headroom=99.9)
    assert outcome.results["fits"] is False and not outcome.ok
    assert any("does not fit" in m and "at most 0.1 % may be used" in m for m in outcome.messages)
