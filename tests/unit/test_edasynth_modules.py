"""Per-module area of a quick synthesis (finding P-12): ``results.modules`` of a ``synth`` run."""

from __future__ import annotations

import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import cli_eda, runs
from npu_harness import edaconfig as ec
from npu_harness import edasynth as sy
from npu_harness import edatools as et
from tests.edakit import CONFIG, make_project, stub, write

PAR = "$paramod\\par\\W=s32'00000000000000000000000000001000"
# Captured from Yosys 0.72 (synth -top top; stat -json) on a four-module design:
# top holds one mid and one parameterised par; mid holds two leaf instances.
HIER = {
    "creator": "Yosys 0.72",
    "modules": {
        "\\top": {"num_cells": 4, "num_cells_by_type": {"$_AND_": 4, PAR: 1, "mid": 1}},
        PAR: {"num_cells": 16, "num_cells_by_type": {"$_DFF_P_": 8, "$_NOT_": 8}},
        "\\mid": {"num_cells": 4, "num_cells_by_type": {"$_XOR_": 4, "leaf": 2}},
        "\\leaf": {
            "num_cells": 10,
            "num_cells_by_type": {
                "$_DFF_P_": 4,
                "$_NAND_": 1,
                "$_NOT_": 1,
                "$_OR_": 1,
                "$_XNOR_": 2,
                "$_XOR_": 1,
                "$scopeinfo": 3,
            },
        },
    },
    "design": {"num_cells": 44},
}
# The same design after dfflibmap and abc with a five-cell liberty file; Yosys reported
# area 480 for top, 296 for mid, 160 for par and 120 for leaf.
MAPPED_HIER = {
    "modules": {
        "\\top": {"area": 480.0, "num_cells_by_type": {"INV": 4, "NAND2": 4, PAR: 1, "mid": 1}},
        PAR: {"area": 160.0, "num_cells_by_type": {"DFF": 8, "INV": 8}},
        "\\mid": {
            "area": 296.0,
            "num_cells_by_type": {"INV": 4, "NAND2": 4, "NOR2": 8, "leaf": 2},
        },
        "\\leaf": {
            "area": 120.0,
            "num_cells_by_type": {"DFF": 4, "INV": 4, "NAND2": 4, "NOR2": 6},
        },
    }
}
LIBERTY = """\
library(mini) {
  /* cell(GHOST) { area: 99; } */
  cell(INV) { area: 2; pin(A) { direction: input; } pin(Y) { direction: output; } }
  cell ( "NAND2" ) { area : 4.0 ; pin(A) { direction: input; } }
  cell(NOR2) { area: 4; }
  cell(DFF) { area: 1.8e1; ff(IQ, IQN) { clocked_on: C; next_state: D; } }
  cell(NOAREA) { pin(A) { direction: input; } }
}
"""


def estimate(cells: dict[str, int]) -> float:
    return sy.estimate_area(cells, "sky130A")


def test_module_areas_include_the_instances_below_each_module():
    leaf = estimate(
        {"$_DFF_P_": 4, "$_NAND_": 1, "$_NOT_": 1, "$_OR_": 1, "$_XNOR_": 2, "$_XOR_": 1}
    )
    par = estimate({"$_DFF_P_": 8, "$_NOT_": 8})
    mid = estimate({"$_XOR_": 4}) + 2 * leaf
    top = estimate({"$_AND_": 4}) + mid + par
    modules = sy.module_areas(HIER, "top", sy.estimate_cell_area("sky130A"))
    assert modules == [
        {"module": "top", "cells": 44, "area_um2": round(top, 4)},
        {"module": "mid", "cells": 24, "area_um2": round(mid, 4)},
        {"module": PAR, "cells": 16, "area_um2": round(par, 4)},
        {"module": "leaf", "cells": 10, "area_um2": round(leaf, 4)},
    ]


def test_module_areas_from_a_liberty_file_match_what_yosys_reports():
    areas = sy.liberty_areas(LIBERTY)
    assert areas == {"INV": 2.0, "NAND2": 4.0, "NOR2": 4.0, "DFF": 18.0}
    modules = sy.module_areas(MAPPED_HIER, "top", sy.liberty_cell_area(areas))
    assert [(m["module"], m["area_um2"]) for m in modules] == [
        ("top", 480.0),
        ("mid", 296.0),
        (PAR, 160.0),
        ("leaf", 120.0),
    ]
    macro = json.loads(json.dumps(MAPPED_HIER))
    macro["modules"]["\\leaf"]["num_cells_by_type"]["NOAREA"] = 1
    by_name = {m["module"]: m for m in sy.module_areas(macro, "top", sy.liberty_cell_area(areas))}
    assert by_name["leaf"] == {"module": "leaf", "cells": 19, "area_um2": 120.0}, (
        "a cell without a liberty area counts 0, as in Yosys's own area"
    )


def test_module_areas_of_odd_statistics():
    area_of = sy.estimate_cell_area("sky130A")
    assert sy.module_areas({}, "top", area_of) == []
    assert sy.module_areas({"modules": []}, "top", area_of) == []
    assert sy.module_areas(HIER, "absent", area_of) == []
    other = {"modules": {"\\top": {"num_cells_by_type": {"$_NOT_": 2}}, "\\unused": {}}}
    assert sy.module_areas(other, "top", area_of) == [
        {"module": "top", "cells": 2, "area_um2": 7.5072}
    ]
    blackbox = {"modules": {"\\top": {"num_cells_by_type": {"sram_macro": 1, "$_NOT_": 1}}}}
    assert sy.module_areas(blackbox, "top", area_of) == [
        {"module": "top", "cells": 2, "area_um2": 3.7536}
    ], "a blackbox is a cell of area 0, as in the flat estimate"
    tie = {"modules": {"\\top": {"num_cells_by_type": {"b": 1, "a": 1}}, "\\a": {}, "\\b": {}}}
    assert [m["module"] for m in sy.module_areas(tie, "top", area_of)] == ["a", "b", "top"]


_OWN = st.integers(0, 50)


@given(st.lists(st.tuples(_OWN, st.lists(st.integers(0, 3), max_size=4)), min_size=1, max_size=6))
def test_a_module_holds_its_own_cells_and_those_of_every_instance_below(spec):
    """Compare with a flattening that walks every instance one by one."""
    names = [f"m{index}" for index in range(len(spec))]
    stat = {"modules": {}}
    for index, (own, counts) in enumerate(spec):
        kids = {names[index + 1 + k]: n for k, n in enumerate(counts) if index + 1 + k < len(spec)}
        cells = {"$_NOT_": own, **{kid: n for kid, n in kids.items() if n}}
        stat["modules"]["\\" + names[index]] = {"num_cells_by_type": cells}

    def walk(name: str) -> int:
        cells = stat["modules"]["\\" + name]["num_cells_by_type"]
        below = sum(walk(kid) for kid, n in cells.items() if kid != "$_NOT_" for _ in range(n))
        return cells["$_NOT_"] + below

    modules = sy.module_areas(stat, "m0", sy.estimate_cell_area("sky130A"))
    by_name = {m["module"]: m for m in modules}
    assert by_name["m0"]["cells"] == walk("m0")
    assert all(m["cells"] == walk(m["module"]) for m in modules)
    assert all(m["area_um2"] == pytest.approx(m["cells"] * 3.7536, abs=1e-3) for m in modules)
    areas = [m["area_um2"] for m in modules]
    assert areas == sorted(areas, reverse=True)


def test_largest_modules_line():
    modules = sy.module_areas(HIER, "top", sy.estimate_cell_area("sky130A"))
    line = sy.modules_line("top", modules)
    assert line.startswith("modules by area (each with the instances below it): mid ")
    assert "µm² (24 cells), " in line and line.index("mid") < line.index("leaf")
    assert sy.modules_line("top", modules[:1]) == ""
    assert sy.modules_line("top", []) == ""


# --------------------------------------------------------------------------
# The script and the run
# --------------------------------------------------------------------------


def test_the_script_keeps_the_hierarchy_in_a_second_pass():
    target = ec.Target("pilot", "top", ("a.v",))
    lines = sy.yosys_script(target, ("a.v",), "/t/g.json", None, None, "/t/h.json").splitlines()
    assert lines == [
        "read_verilog a.v",
        "design -save npu_read",
        "synth -flatten -top top",
        "tee -q -o /t/g.json stat -json",
        "design -load npu_read",
        "synth -top top",
        "tee -q -o /t/h.json stat -json",
    ]
    mapped = sy.yosys_script(target, ("a.v",), "/t/g.json", "/t/m.json", "x.lib", "/t/h.json")
    assert mapped.splitlines()[4:] == [
        "dfflibmap -liberty x.lib",
        "abc -liberty x.lib",
        "opt_clean",
        "tee -q -o /t/m.json stat -json -liberty x.lib",
        "design -load npu_read",
        "synth -top top",
        "dfflibmap -liberty x.lib",
        "abc -liberty x.lib",
        "opt_clean",
        "tee -q -o /t/h.json stat -json -liberty x.lib",
    ]
    assert "design -save" not in sy.yosys_script(target, ("a.v",), "/t/g.json", None, None)


def yosys(tmp_path, flat, hier, mapped=None):
    """A Yosys that writes each statistics file the script asks for, by its name."""
    docs = {"generic.json": flat, "mapped.json": mapped, "modules.json": hier}
    stub(
        tmp_path / "tools",
        "yosys",
        f"""\
        if argv == ["-V"]:
            print("Yosys 0.72"); sys.exit(0)
        script = Path(argv[argv.index("-s") + 1]).read_text()
        docs = {docs!r}
        for line in script.splitlines():
            if line.startswith("tee -q -o"):
                out = Path(line.split()[3])
                if docs.get(out.name) is not None:
                    out.write_text(json.dumps(docs[out.name]))
        """,
    )
    return et.toolbox({"PATH": str(tmp_path / "tools")}, None)


FLAT = {"design": {"num_cells_by_type": {"$_AND_": 4, "$_DFF_P_": 16, "$_NOT_": 10}}}


def pilot(tmp_path, config=CONFIG):
    root = make_project(tmp_path / "chip", config=config.replace('"tt_um_demo"', '"top"'))
    write(root, "pilot/tt/info.yaml", 'project:\n  tiles: "1x1"\n')
    return root


def test_run_synth_records_the_modules_without_touching_the_flat_numbers(tmp_path):
    root = pilot(tmp_path)
    target = ec.read_config(root).targets[0]
    outcome = sy.run_synth(root, target, yosys(tmp_path, FLAT, HIER))
    results = outcome.results
    assert outcome.ok and results["total_cells"] == 30
    assert results["area_um2"] == round(estimate(FLAT["design"]["num_cells_by_type"]), 4)
    assert [m["module"] for m in results["modules"]] == ["top", "mid", PAR, "leaf"]
    assert set(results["modules"][0]) == {"module", "cells", "area_um2"}
    assert any(m.startswith("modules by area") and "mid " in m for m in outcome.messages)
    record = runs.new_record(
        "synth", et.ENGINE, et.ENGINE_VERSION, {}, outcome.params, True, results, "t"
    )
    shown = cli_eda.render(record)
    assert "| Module | Cells | Area (µm²) |" in shown and "| mid | 24 |" in shown


def test_run_synth_without_module_statistics_still_judges_the_tile(tmp_path):
    root = pilot(tmp_path)
    target = ec.read_config(root).targets[0]
    outcome = sy.run_synth(root, target, yosys(tmp_path, FLAT, None))
    assert outcome.ok and outcome.results["modules"] == []
    assert "no per-module statistics: yosys stat output is not valid JSON" in " ".join(
        outcome.messages
    )
    before = {key: value for key, value in outcome.results.items() if key != "modules"}
    old = runs.new_record("synth", et.ENGINE, "1", {}, {}, True, before, "t")
    assert "| Module |" not in cli_eda.render(old), "a run recorded before the field existed"
    assert sy.liberty_areas("library(empty) { }") == {}


def test_run_synth_with_a_liberty_file_reads_its_cell_areas(tmp_path):
    config = CONFIG.replace('liberty = ""', 'liberty = "eda/lib/mini.lib"')
    root = pilot(tmp_path, config)
    write(root, "eda/lib/mini.lib", LIBERTY)
    mapped = {"design": {"area": 468.0, "num_cells_by_type": {"INV": 21}}}
    box = yosys(tmp_path, FLAT, MAPPED_HIER, mapped)
    outcome = sy.run_synth(root, ec.read_config(root).targets[0], box)
    assert outcome.results["area_um2"] == 468.0 and outcome.results["area_method"] == "liberty"
    assert [(m["module"], m["area_um2"]) for m in outcome.results["modules"]][:2] == [
        ("top", 480.0),
        ("mid", 296.0),
    ]
