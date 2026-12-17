"""Pin the result keys of every EDA run kind to edatools.ENGINE_VERSION (contract §5.1).

A change of any kind's ``results`` shape fails here until ENGINE_VERSION is
bumped and this table (and contract §5.1) updated with it.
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
            },
            None,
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
    synth = edasynth.synth_results("t", {}, 1.0, "estimate", 2.0, 40.0)
    assert set(synth) == shapes["synth"][0]
    dft = edadft.dft_results(edadft.apply_waivers([edadft.raw("latch", "q", "m")], ()), {})
    assert (set(dft), set(dft["findings"][0])) == shapes["dftcheck"]
    assert set(tttile.run_ttcheck(tmp_path, "sky130").results) == shapes["ttcheck"][0]
