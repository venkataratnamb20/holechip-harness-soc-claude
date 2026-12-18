"""Pin the result keys of every EDA run kind to edatools.ENGINE_VERSION (contract §5.1).

A change of any kind's ``results`` shape fails here until this table (and
contract §5.1) is updated with it. Removing or renaming a field, or changing
what one means, also needs a new ENGINE_VERSION, because the G5 checks would
misread the records of the older engine. A field that is only added does not:
the checks that read it treat a record without it as a record that does not
say (``synth`` ``modules``, added for finding P-12, is the first such field).
"""

from __future__ import annotations

from npu_harness import edadft, edalint, edasim, edasynth, edatools, tttile

SHAPES = {
    "1": {
        "lint": (
            {"findings", "errors", "warnings", "waived", "top"},
            {"tool", "rule", "severity", "file", "line", "message", "waived_by"},
        ),
        "sim": (
            {"tests", "passed", "failed", "skipped", "vectors", "simulator"},
            {"name", "status", "sim_time_ns", "seed"},
        ),
        "synth": (
            {
                "top",
                "cells",
                "total_cells",
                "flops",
                "latches",
                "blackboxes",
                "area_um2",
                "area_method",
                "tile_area_um2",
                "fill_pct",
                "fits",
                "modules",
            },
            {"module", "cells", "area_um2"},
        ),
        "dftcheck": (
            {"findings", "errors", "waived", "flops_by_clock"},
            {"rule", "severity", "object", "message", "waived_by"},
        ),
        "ttcheck": ({"errors", "pdk", "tiles", "top_module"}, None),
    }
}


def test_result_shapes_match_the_engine_version(tmp_path):
    shapes = SHAPES[edatools.ENGINE_VERSION]
    finding = edalint.raw("verilator", "WIDTH", "warning", "a.v", 1, "m")
    lint = edalint.lint_results("t", [finding])
    assert (set(lint), set(lint["findings"][0])) == shapes["lint"]
    test = {"name": "t.py::f", "status": "pass", "sim_time_ns": 1.0, "seed": 1}
    sim = edasim.sim_results([test], [], "icarus")
    assert (set(sim), set(sim["tests"][0])) == shapes["sim"]
    module = {"module": "t", "cells": 1, "area_um2": 1.0}
    synth = edasynth.synth_results("t", {}, 1.0, "estimate", 2.0, 40.0, [module])
    assert (set(synth), set(synth["modules"][0])) == shapes["synth"]
    dft = edadft.dft_results(edadft.apply_waivers([edadft.raw("latch", "q", "m")], ()), {})
    assert (set(dft), set(dft["findings"][0])) == shapes["dftcheck"]
    assert set(tttile.run_ttcheck(tmp_path, "sky130").results) == shapes["ttcheck"][0]
