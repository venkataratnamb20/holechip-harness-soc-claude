"""Tests for the Phase 3 eval scorer (evals/score_phase3.py)."""

from __future__ import annotations

import io
import json
import shutil
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from evals import score_phase3 as sp
from npu_harness import runs
from tests import phase3kit

DESIGN = phase3kit.DESIGN


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return phase3kit.build(tmp_path_factory.mktemp("phase3eval") / "project")


@pytest.fixture
def kit(built, tmp_path):
    target = tmp_path / "kit"
    shutil.copytree(built, target)
    return target


def rewrite_run(root: Path, kind: str, change) -> None:
    """Rewrite the results of the kit's run of a kind (on disk)."""
    folder = root / runs.EDA_RUN_DIR
    for path in folder.glob("RUN-*.json"):
        data = json.loads(path.read_text())
        if data["kind"] == kind:
            change(data)
            path.write_text(json.dumps(data))


# ---------------------------------------------------------------- pure helpers


@given(st.integers(min_value=0, max_value=100))
def test_findings_ratio_falls_to_zero(count):
    ratio = sp.findings_ratio(count)
    assert 0.0 <= ratio <= 1.0
    assert (ratio == 0.0) == (count >= sp.FINDINGS_ZERO_AT)


@given(st.floats(min_value=0, max_value=100, allow_nan=False))
def test_waiver_ratio_falls_to_zero(per_kloc):
    ratio = sp.waiver_ratio(per_kloc)
    assert 0.0 <= ratio <= 1.0 and (ratio == 0.0) == (per_kloc >= sp.WAIVERS_ZERO_AT)


@given(st.dictionaries(st.sampled_from(list(sp.WEIGHTS)), st.floats(0, 1), min_size=6))
def test_total_score_is_within_0_and_100(ratios):
    assert 0.0 <= sp.total_score(ratios) <= 100.0


def test_part_and_ratio():
    assert sp.part(1, 4) == {"ratio": 0.25, "numerator": 1, "denominator": 4}
    assert sp.part(3, 0)["ratio"] == 0.0
    assert sp.part(2, 5, 0.9)["ratio"] == 0.9
    assert sum(sp.WEIGHTS.values()) == 100


# ---------------------------------------------------------------- a project


def test_the_kit_scores_its_components(kit):
    result = sp.score_project(kit)
    comps = result["components"]
    assert comps["gates"] == {"ratio": 1.0, "numerator": 19, "denominator": 19, "failing": {}}
    # The kit's sim run records four tests (GEMM, softmax, SRAM read-back, host frames), all pass.
    assert comps["tests"]["numerator"] == 4 and comps["tests"]["ratio"] == 1.0
    # Four S6 rows on judged blocks (VP-001, VP-002, VP-008, VP-005), each with a Pass Test row.
    assert comps["s6_rows"] == {
        "ratio": 1.0,
        "numerator": 4,
        "denominator": 4,
        "uncovered": [],
        "basis": "S6 rows",
    }
    assert comps["clean"]["ratio"] == 1.0 and len(comps["clean"]["runs"]) == 2
    assert comps["tile"]["ratio"] == 1.0 and comps["tile"]["fill_pct"] == pytest.approx(49.9, 0.01)
    lines = result["reported"]["rtl_lines"]
    assert comps["waivers"]["numerator"] == 1 and comps["waivers"]["denominator"] == lines
    assert comps["waivers"]["ratio"] == pytest.approx(sp.waiver_ratio(1000 / lines))
    assert result["reported"]["targets"] == ["pilot"]
    assert result["reported"]["stage3_documents"][0] == DESIGN + "rtl-design.md"
    assert result["score"] == pytest.approx(95 + 5 * comps["waivers"]["ratio"], abs=0.01)


def test_failing_tests_findings_and_a_big_tile(kit):
    def fail(data):
        data["results"]["tests"][0]["status"] = "fail"
        data["results"]["tests"].append({"name": "x::y", "status": "skip"})

    rewrite_run(kit, "sim", fail)
    unwaived = {"tool": "verilator", "rule": "WIDTH", "severity": "warning", "waived_by": None}
    rewrite_run(kit, "lint", lambda d: d["results"]["findings"].append(unwaived))
    # WAIV-001 waives verilator findings, not DFT rules.
    error = {"rule": "comb-loop", "severity": "error", "object": "u", "waived_by": "WAIV-001"}
    warning = {"rule": "clock-gating", "severity": "warning", "object": "u", "waived_by": None}
    rewrite_run(kit, "dftcheck", lambda d: d["results"].update(findings=[error, warning]))
    rewrite_run(kit, "synth", lambda d: d["results"].update(area_um2=21643.2))
    comps = sp.score_project(kit)["components"]
    assert comps["tests"]["numerator"] == 3 and comps["tests"]["denominator"] == 4
    assert comps["clean"]["numerator"] == 2 and comps["clean"]["ratio"] == pytest.approx(0.8)
    assert comps["tile"]["ratio"] == pytest.approx(0.5)
    assert "tests_pass" in comps["gates"]["failing"]


def test_a_plan_without_s6_rows_is_scored_on_the_judged_blocks_tested(kit):
    """Finding P-14: 0 of 0 S6 rows used to score 0 of 15 with every test passing."""
    plan = kit / phase3kit.UARCH / "verification-plan.md"
    plan.write_text(plan.read_text().replace("| S6 |", "| S7 |"))
    result = sp.score_project(kit)
    assert result["components"]["s6_rows"] == {
        "ratio": 1.0,
        "numerator": 4,
        "denominator": 4,
        "uncovered": [],
        "basis": "judged blocks",
    }
    text = sp.render_project(result)
    assert "| S6 VP rows with a passing test | 15 | 4 | 4 | 1.00 | 15.0 |" in text
    assert (
        "- No S6 VP row on a judged block: scored on the judged blocks with a passing cocotb "
        "test; without one: none." in text
    )

    def drop(data):
        data["results"]["tests"] = data["results"]["tests"][:2]

    rewrite_run(kit, "sim", drop)
    part = sp.score_project(kit)["components"]["s6_rows"]
    assert (part["numerator"], part["denominator"]) == (2, 4)
    assert part["uncovered"] == ["BLK-sram", "BLK-host-if"]


def test_missing_runs_and_documents_score_zero(kit):
    shutil.rmtree(kit / runs.EDA_RUN_DIR)
    (kit / DESIGN / "waivers.md").unlink()
    result = sp.score_project(kit)
    comps = result["components"]
    assert comps["tests"]["ratio"] == 0 and comps["clean"]["ratio"] == 0
    assert comps["tile"] == {
        "ratio": 0.0,
        "numerator": 0,
        "denominator": 0,
        "fill_pct": None,
        "run": None,
    }
    assert comps["gates"]["failing"]["waivers_valid"] == "inputs missing"
    assert comps["waivers"]["numerator"] == 0
    text = sp.render_project(result)
    assert "- Tile fill: n/a;" in text and "synth none" in text


def test_a_project_without_an_open_shuttle_pilot(kit):
    path = kit / ".npu" / "state.json"
    data = json.loads(path.read_text())
    data["pilot"] = "fpga"
    path.write_text(json.dumps(data))
    comps = sp.score_project(kit)["components"]
    assert comps["tile"]["ratio"] == 0 and comps["waivers"]["ratio"] == 0
    assert comps["waivers"]["per_kloc"] is None
    record = phase3kit.eda_record("synth", {}, {"total_cells": 9}, target="production")
    runs.write_record(kit, record)
    config = kit / "eda/config.toml"
    config.write_text(config.read_text().replace('name = "pilot"', 'name = "production"'))
    comps = sp.score_project(kit)["components"]
    assert comps["tile"] == {
        "ratio": 1.0,
        "numerator": 1,
        "denominator": 1,
        "fill_pct": None,
        "run": record.id,
    }
    # The tile files are no input of a check for an FPGA pilot (the runs went stale).
    assert comps["gates"]["failing"]["eda_runs_intact"] != "inputs missing"


def test_a_tile_without_numbers(kit):
    rewrite_run(kit, "synth", lambda d: d["results"].update(area_um2=None, tile_area_um2=0))
    tile = sp.score_project(kit)["components"]["tile"]
    assert tile["ratio"] == 0.0 and tile["fill_pct"] is None
    rewrite_run(kit, "sim", lambda d: d["results"].update(tests="none"))
    assert sp.score_project(kit)["components"]["tests"]["denominator"] == 0


# ---------------------------------------------------------------- Markdown and CLI


def test_render_one_and_several(kit, built):
    one = sp.score_project(kit)
    text = sp.render_report([one])
    assert text.startswith("# Phase 3 eval: kit\n")
    assert "| Gate checks (G5) | 40 | 19 | 19 | 1.00 | 40.0 |" in text
    assert "- Failing G5 checks: none." in text and "- Judged: target pilot;" in text
    two = sp.render_report([one, sp.score_project(built)])
    assert two.startswith("# Phase 3 evaluation summary\n")
    assert "| Project | Score | Gates | Tests | S6 rows | Clean | Tile | Waivers |" in two
    assert "## Phase 3 eval: project" in two and "Mean score:" in two


def test_main(kit, tmp_path):
    out, err = io.StringIO(), io.StringIO()
    report = tmp_path / "reports" / "phase3.md"
    assert sp.main([str(kit), "--json", "--out", str(report)], out, err) == 0
    data = json.loads(out.getvalue())
    assert data["mean"] == data["projects"][0]["score"]
    assert report.read_text().startswith("# Phase 3 eval: kit")
    out = io.StringIO()
    assert sp.main([str(kit)], out, err) == 0 and out.getvalue().startswith("# Phase 3 eval")
    assert sp.main([str(tmp_path / "missing")], io.StringIO(), err) == 2
    assert "is not a directory" in err.getvalue()
    assert sp.main(["--bogus"], io.StringIO(), io.StringIO()) == 2
    (kit / "config" / "gates.toml").write_text("[G5\n")
    bad = io.StringIO()
    assert sp.main([str(kit)], io.StringIO(), bad) == 2 and "gates.toml" in bad.getvalue()
