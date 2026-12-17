"""Tests for the engine-version-2 behaviour of npu-perf (contract §5.1, §5.4, §5.5, §7).

KPI failure reasons, the golden run's coverage warnings and ``--model``
option, and old (version 1) run records that still parse, render and are
checked for staleness.
"""

from __future__ import annotations

import json

import pytest

from npu_harness import goldenrun as gr
from npu_harness import perfmodel as pm
from npu_harness import runs
from npu_harness.tables import find_tables
from tests.cli.test_cli_perf import make_project, perf, record, run_of
from tests.unit.test_goldenrun import make_model
from tests.unit.test_perfmodel import ARCH_TEXT, KPI_TEXT


@pytest.fixture
def project(tmp_path):
    return make_project(tmp_path / "chip")


def test_kpi_reasons_are_printed_and_recorded(run_cli, project):
    unplaned = KPI_TEXT.replace('plane = "core"\n', "")
    (project / "perf" / "kpis.toml").write_text(unplaned)
    done = perf(run_cli, project, "kpi")
    assert done.code == 1
    assert "npu-perf kpi: KPI-02: plane is required for metric power_w: core or supply" in (
        done.err
    )
    rows = record(project, run_of(done.out)).results["rows"]
    assert [(row["plane"], row["reason"]) for row in rows] == [
        (None, None),
        (None, "plane is required for metric power_w: core or supply"),
        (None, None),
    ]
    planed = KPI_TEXT.replace('target = "<= 0.001"', 'target = "<= 1"')
    (project / "perf" / "kpis.toml").write_text(planed)
    done = perf(run_cli, project, "kpi")
    assert done.code == 0, done.err
    assert record(project, run_of(done.out)).results["rows"][1]["plane"] == "core"


def test_kpi_a_supply_kpi_on_a_defaulted_regulator_fails(run_cli, project):
    supply = KPI_TEXT.replace('target = "<= 0.001"', 'target = "<= 1"').replace(
        'plane = "core"', 'plane = "supply"'
    )
    (project / "perf" / "kpis.toml").write_text(supply)
    done = perf(run_cli, project, "kpi")
    assert done.code == 1
    assert "KPI-02: plane supply needs regulator_efficiency stated in [tech] or at DP-02" in (
        done.err
    )
    (table,) = find_tables(done.out, pm.KPI_HEADER)
    assert table.rows[1][9] == "Fail"


def test_golden_records_dimensions_warnings_and_the_workload_file(run_cli, project):
    make_model(project)
    done = perf(run_cli, project, "golden", "--timeout", "120")
    assert done.code == 0, done.out + done.err
    assert "| Op | Function | Vectors | Max dim | Max error | Bound | Metric |" in done.out
    assert "| double | npu_golden.ops.double | 1 | 0 | 0 | 0.5 | abs |" in done.out
    assert "Warnings:\n- model/ has no __template_version__" in done.out
    saved = record(project, run_of(done.out))
    assert saved.engine_version == pm.ENGINE_VERSION
    assert saved.params == {"model_dir": "model", "model": "perf/model.toml"}
    assert "perf/model.toml" in saved.inputs
    assert saved.results["warnings"][0].startswith("model/ has no __template_version__")
    assert saved.results["template_version"] is None


def test_golden_with_another_workload_file(run_cli, project):
    make_model(project)
    init = project / "model" / "npu_golden" / "__init__.py"
    init.write_text(f"__template_version__ = {gr.TEMPLATE_VERSION}\n")
    done = perf(run_cli, project, "golden", "--model", "perf/other.toml", "--timeout", "120")
    assert done.code == 0
    assert (
        "Warnings:\n- perf/other.toml is missing: golden vector sizes were not checked "
        "against production sizes"
    ) in done.out
    saved = record(project, run_of(done.out))
    assert saved.params["model"] == "perf/other.toml"
    assert "perf/model.toml" not in saved.inputs
    done = perf(run_cli, project, "golden", "--model", "../outside.toml")
    assert done.code == 1 and "is outside the project" in done.err


# --------------------------------------------------------------------------
# Old run records (engine version 1)
# --------------------------------------------------------------------------

V1_FUNCTIONS = [
    {
        "op": "double",
        "function": "npu_golden.ops.double",
        "vectors": 1,
        "max_error": 0.0,
        "bound": 0.5,
        "metric": "abs",
        "file": "model/vectors/double.jsonl",
    }
]
V1_KPI_ROWS = [
    {
        "id": "KPI-01",
        "kpi": "Decode throughput",
        "req": "REQ-PERF-001",
        "workload": "WL-01",
        "phase": "decode",
        "target": ">= 6000000",
        "model": 6644518.27,
        "unit": "tokens/s",
        "margin_pct": 10.74,
        "verdict": "Pass",
    }
]


def write_v1(project, kind, inputs, results):
    """Write a version-1 record over the given inputs, the way the old engine did."""
    digests = runs.input_digests(project, inputs)
    saved = runs.new_record(
        kind, "builtin", "1", digests, {}, True, results, "2026-12-01T10:00:00Z"
    )
    runs.write_record(project, saved)
    return saved.id


def test_version_1_records_parse_render_and_go_stale(run_cli, project):
    make_model(project)
    golden_inputs = ["model/vectors/manifest.toml", "model/vectors/double.jsonl"]
    tests = {"runner": "unittest", "passed": 1, "failed": 0, "errors": 0, "skipped": 0}
    golden = write_v1(project, "golden", golden_inputs, {"tests": tests, "functions": V1_FUNCTIONS})
    kpi = write_v1(
        project,
        "kpi",
        ["perf/model.toml", "perf/arch.toml", "perf/kpis.toml"],
        {"point": "DP-02", "rows": V1_KPI_ROWS},
    )
    shown = perf(run_cli, project, "show", golden)
    assert shown.code == 0
    assert "| double | npu_golden.ops.double | 1 | — | 0 | 0.5 | abs |" in shown.out
    assert "Warnings:" not in shown.out
    (table,) = find_tables(perf(run_cli, project, "show", kpi).out, pm.KPI_HEADER)
    assert table.rows[0][9] == "Pass"
    checked = json.loads(perf(run_cli, project, "check", golden, kpi, "--json").out)
    assert [r["status"] for r in checked["runs"]] == ["ok", "ok"]
    (project / "perf" / "kpis.toml").write_text(KPI_TEXT + "\n# changed\n")
    done = perf(run_cli, project, "check", golden, kpi)
    assert done.code == 1
    assert f"{kpi}: stale: perf/kpis.toml changed; re-run npu-perf kpi" in done.out
    listed = json.loads(perf(run_cli, project, "runs", "--json").out)["runs"]
    assert {r["id"] for r in listed} == {golden, kpi}


def test_golden_tables_show_a_stated_reduction():
    from npu_harness import cli_perf

    function = {**V1_FUNCTIONS[0], "op": "conv2d", "max_dim": 8, "reduction": 72}
    tests = {"runner": "unittest", "passed": 1, "failed": 0, "errors": 0, "skipped": 0}
    text = cli_perf.render_golden({"tests": tests, "functions": [function]}, True)
    assert "| conv2d | npu_golden.ops.double | 1 | 8 (reduction 72) | 0 | 0.5 | abs |" in text


# --------------------------------------------------------------------------
# Engines that share the main array (round 2 defect R2-2)
# --------------------------------------------------------------------------

#: An engine on DP-01 that is another mode of the main array: no MAC area of its own.
MODE_ENGINE = """precision = "INT8"
[[point.engine]]
name = "gemv"
macs = 4
area_per_mac_um2 = 0
extra_area_mm2 = {extra}
runs = ["{runs}"]
"""


def with_engine(project, extra: float = 0.0, runs: str = "softmax") -> None:
    """Give DP-01 of the project's perf/arch.toml the mode engine."""
    path = project / "perf" / "arch.toml"
    text = ARCH_TEXT.replace('precision = "INT8"\n', MODE_ENGINE.format(extra=extra, runs=runs), 1)
    path.write_text(text, encoding="utf-8")


def sweep_json(run_cli, project) -> dict:
    """Run ``npu-perf sweep --no-record --format json`` and return its results."""
    done = perf(run_cli, project, "sweep", "--no-record", "--format", "json")
    assert done.code == 0, done.err
    return json.loads(done.out)["results"]


def test_sweep_accepts_an_engine_with_no_area_per_mac(run_cli, project):
    plain = sweep_json(run_cli, project)["points"][0]
    with_engine(project)
    point = sweep_json(run_cli, project)["points"][0]
    gemv = point["engines"][1]
    assert (gemv["name"], gemv["area_mm2"]) == ("gemv", 0.0)
    assert point["area_mm2"] == plain["area_mm2"]
    with_engine(project, extra=0.25)
    point = sweep_json(run_cli, project)["points"][0]
    assert point["engines"][1]["area_mm2"] == 0.25
    assert point["area_mm2"] == pytest.approx(plain["area_mm2"] + 0.25)


# --------------------------------------------------------------------------
# Selectors by phase (round 2 defect R2-3)
# --------------------------------------------------------------------------


def test_sweep_runs_a_decoder_phase_on_its_own_engine(run_cli, project):
    with_engine(project, runs="WL-01:decode")
    roofline = sweep_json(run_cli, project)["roofline"]
    engines = {
        row["phase"]: {op["engine"] for op in row["operators"]}
        for row in roofline
        if row["point"] == "DP-01"
    }
    assert engines == {"prefill": {"main"}, "decode": {"gemv"}}
    shown = perf(run_cli, project, "sweep", "--no-record")
    assert shown.code == 0, shown.err


def test_sweep_refuses_a_phase_selector_that_matches_nothing(run_cli, project):
    with_engine(project, runs="WL-01:single")
    done = perf(run_cli, project, "sweep", "--no-record")
    assert done.code == 1
    assert (
        "npu-perf sweep: point DP-01 engine gemv: runs 'WL-01:single' matches no operator "
        "in perf/model.toml"
    ) in done.err


def test_sweep_refuses_a_phase_selector_on_two_engines(run_cli, project):
    with_engine(project, runs="WL-01:decode")
    path = project / "perf" / "arch.toml"
    twin = '[[point.engine]]\nname = "twin"\nmacs = 2\nruns = ["WL-01: decode"]\n'
    gemv = 'runs = ["WL-01:decode"]\n'
    path.write_text(path.read_text().replace(gemv, gemv + twin, 1))
    done = perf(run_cli, project, "sweep", "--no-record")
    assert done.code == 1
    assert "point[0].engine[1].runs 'WL-01: decode' is also run by engine 'gemv'" in done.err
