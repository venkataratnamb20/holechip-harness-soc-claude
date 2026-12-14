"""Tests for the Phase 1 eval scorer (evals/score_phase1.py)."""

from __future__ import annotations

import io
import json
import shutil
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from evals import score_phase1 as sp

ROOT = Path(__file__).resolve().parents[2]
GOOD = ROOT / "tests" / "fixtures" / "phase1_good"
BAD = ROOT / "tests" / "fixtures" / "phase1_bad"

GROUND_TRUTH = """
[meta]
name = "Test NPU"
kind = "npu"

[[spec]]
category = "Compute"
parameter = "MACs"
value = "64"
unit = "MACs"
source = "https://example.com"

[[spec]]
category = "memory"
parameter = "SRAM"
value = "128"
unit = "KB"
source = "https://example.com"

[[spec]]
category = "Thermal"
parameter = "Tj max"
value = "105"
unit = "C"
source = "https://example.com"

[[spec]]
category = "Process"
parameter = " Shipping Node "
value = "7 nm"
unit = "—"
source = "https://example.com"
post_concept = true
post_concept_note = "decided after the concept date"
"""

COMPARISON = """# Comparison

| GT category | GT parameter | GT value + unit | Our SPEC row | Our value | **Verdict** | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| Compute | MACs | 64 | SPEC-001 | 64 | **match** | derived |
| Memory | SRAM | 128 KB | SPEC-004 | 4 MB | off | too big |
| Thermal | Tj max | 105 C | — | — | missing | not asked |
| Compute | Clock | 1 GHz | SPEC-009 | 600 MHz | within 2x | close |
| Compute | Lanes | 4 | SPEC-006 | 4 | within-2x (rounded) | close |
| Process | Shipping node | 7 nm | SPEC-010 | 130 nm | off | could not know |
| Area | Die | 5 mm2 | — | — | n/a | brief gives it away |
| Debug | JTAG | yes | SPEC-013 | yes | post-concept | later decision |
| Debug | Trace | yes | — | — | ??? | unclear |

| Note | Text |
| --- | --- |
| x | y |
"""


@pytest.fixture
def run_dir(tmp_path):
    run = tmp_path / "run"
    shutil.copytree(GOOD, run)
    (run / "comparison.md").write_text(COMPARISON)
    return run


@pytest.fixture
def soc_dir(tmp_path):
    soc = tmp_path / "test-npu"
    soc.mkdir()
    (soc / "ground_truth.toml").write_text(GROUND_TRUTH)
    return soc


@pytest.mark.parametrize(
    ("line", "count"),
    [
        ("The market is 50 M units [A1].", 0),
        ("The market is 50 M units and grows 30 % a year.", 2),
        ("Uses INT8 and LPDDR4X on SG13G2 with PCIe Gen3 x4.", 0),
        ("Phi-4-mini has 3.8B parameters.", 1),
        ("See MR-001, REQ-PERF-002 and SPEC-010 in S3 before G2.", 0),
        ("Dated 2026-12-14, see https://example.com/v2/page1.", 0),
        ("Run `npu-gate check G1 --partial S1` with 3 retries.", 1),
        ("Costs 1,000 USD or 2.5 k.", 2),
    ],
)
def test_untagged_numbers_in_line(line, count):
    assert sp.untagged_numbers_in_line(line) == count


def test_untagged_numbers_skips_tables_headings_code_and_source_sections():
    text = (
        "# Title 2026\n"
        "\n"
        "Revenue grows 20 % a year.\n"
        "\n"
        "| A | B |\n| - | - |\n| 1 | 2 |\n"
        "\n"
        "```\nx = 42\n```\n"
        "**Revision:** 0.3\n"
        "**Date:** 2026-12-14\n"
        "1. First step has no numbers.\n"
        "\n"
        "## Sources\n\n- [S1] Report 2025, page 7.\n\n"
        "## Assumptions\n\n- [A1] 10 units.\n\n"
        "## Notes\n\nAnother 5 things.\n"
    )
    defects = sp.untagged_numbers(text)
    assert [line for line, _ in defects] == [3, 26]
    assert sum(count for _, count in defects) == 2


def test_evidence_defects_over_run(tmp_path):
    assert sp.evidence_defects(GOOD) == {}
    bad = sp.evidence_defects(BAD)
    assert bad["docs/business/market-sizing.md"] == 2
    assert bad["docs/business/business-case.md"] == 3


def test_load_ground_truth(soc_dir, tmp_path):
    truth = sp.load_ground_truth(soc_dir)
    assert truth.name == "Test NPU"
    assert truth.categories == ("Compute", "Memory", "Thermal", "Process")
    assert truth.post_concept == ("shipping node",)
    with pytest.raises(sp.ScoreError):
        sp.load_ground_truth(tmp_path / "missing")
    (tmp_path / "broken").mkdir()
    (tmp_path / "broken" / "ground_truth.toml").write_text("[meta\n")
    with pytest.raises(sp.ScoreError):
        sp.load_ground_truth(tmp_path / "broken")
    (tmp_path / "empty").mkdir()
    (tmp_path / "empty" / "ground_truth.toml").write_text('[meta]\nname = "x"\n')
    assert sp.load_ground_truth(tmp_path / "empty").categories == ()


def test_category_coverage(soc_dir):
    truth = sp.load_ground_truth(soc_dir)
    coverage = sp.category_coverage(GOOD, truth)
    assert coverage["covered"] == ["Compute", "Memory", "Process"]
    assert coverage["missing"] == ["Thermal"]
    assert coverage["ratio"] == pytest.approx(3 / 4)
    assert sp.category_coverage(GOOD, sp.GroundTruth("x", "npu", (), ()))["ratio"] == 1.0
    assert sp.category_coverage(BAD.parent, truth)["ratio"] == 0.0


def test_gate_results_and_trace_health():
    gates = sp.gate_results(GOOD, ROOT)
    assert gates["total"] == gates["passed"] > 0
    assert gates["ratio"] == 1.0
    bad = sp.gate_results(BAD, ROOT)
    assert bad["ratio"] < 0.5
    assert "G1/mrd_valid" in bad["failing"]
    assert sp.trace_health(GOOD)["ratio"] == 1.0
    unhealthy = sp.trace_health(BAD)
    assert 0 <= unhealthy["ratio"] < 1
    assert unhealthy["dangling"] >= 1


def test_trace_health_with_no_documents(tmp_path):
    health = sp.trace_health(tmp_path)
    assert health["ratio"] == 0.0


def test_score_run_good_and_bad(soc_dir, run_dir):
    good = sp.score_run(run_dir, soc_dir, ROOT)
    accuracy = (1 + 0.5 * 2) / (9 - 1 - 2)
    assert good["components"]["accuracy"]["ratio"] == pytest.approx(accuracy)
    assert good["score"] == pytest.approx(25 + 10 * 3 / 4 + 40 * accuracy + 10 + 15, abs=0.01)
    assert good["soc"] == "Test NPU"
    bad = sp.score_run(BAD, soc_dir, ROOT)
    assert bad["score"] < good["score"]
    assert set(bad["components"]) == {"gates", "category_coverage", "accuracy", "evidence", "trace"}
    assert bad["components"]["accuracy"] == {
        "ratio": 0.0,
        "note": "comparison.md is missing",
        "counts": {},
        "scored_rows": 0,
    }


@given(st.integers(min_value=0, max_value=500))
def test_evidence_ratio_is_bounded_and_monotonic(defects):
    ratio = sp.evidence_ratio(defects)
    assert 0.0 <= ratio <= 1.0
    assert sp.evidence_ratio(defects + 1) <= ratio


@given(st.lists(st.floats(min_value=0, max_value=1), min_size=5, max_size=5))
def test_total_is_within_0_and_100(ratios):
    total = sp.total_score(dict(zip(sp.WEIGHTS, ratios, strict=True)))
    assert 0.0 <= total <= 100.0


def test_weights_sum_to_100():
    assert sum(sp.WEIGHTS.values()) == 100
    assert sp.WEIGHTS == {
        "gates": 25,
        "category_coverage": 10,
        "accuracy": 40,
        "evidence": 10,
        "trace": 15,
    }


@pytest.mark.parametrize(
    ("raw", "verdict"),
    [
        ("match", "match"),
        ("**Match** (exact)", "match"),
        ("within 2x", "within 2x"),
        ("Within 2×", "within 2x"),
        ("within-2x", "within 2x"),
        ("off", "off"),
        ("missing", "missing"),
        ("n/a", "n/a"),
        ("NA", "n/a"),
        ("post-concept", "post-concept"),
        ("post_concept", "post-concept"),
        ("offset", "other"),
        ("wrong", "other"),
    ],
)
def test_normalise_verdict(raw, verdict):
    assert sp.normalise_verdict(raw) == verdict


def test_accuracy_counts(run_dir, soc_dir):
    truth = sp.load_ground_truth(soc_dir)
    result = sp.accuracy(run_dir, truth)
    assert result["counts"] == {
        "match": 1,
        "within 2x": 2,
        "off": 1,
        "missing": 1,
        "n/a": 1,
        "post-concept": 2,
        "other": 1,
    }
    assert result["scored_rows"] == 6
    assert "note" not in result


def test_accuracy_without_scored_rows(tmp_path, soc_dir):
    (tmp_path / "comparison.md").write_text("| Parameter | Verdict |\n| --- | --- |\n| x | n/a |\n")
    result = sp.accuracy(tmp_path, sp.load_ground_truth(soc_dir))
    assert result["ratio"] == 0.0 and result["note"] == "no comparison rows to score"
    (tmp_path / "comparison.md").write_text("no table here\n")
    assert sp.accuracy(tmp_path, sp.load_ground_truth(soc_dir))["scored_rows"] == 0


def test_empty_run_scores_zero_without_vacuous_passes(tmp_path, soc_dir):
    result = sp.score_run(tmp_path, soc_dir, ROOT)
    components = result["components"]
    assert components["evidence"]["ratio"] == 0.0
    assert components["evidence"]["note"] == "no Phase 1 documents"
    assert components["gates"]["passed"] == 0
    assert result["score"] == 0.0


def test_gate_results_count_checks_with_missing_inputs_as_failed(good_project):
    (good_project / "docs" / "business" / "business-case.md").unlink()
    gates = sp.gate_results(good_project, ROOT)
    assert "G1/no_placeholders" in gates["failing"]
    assert "G1/artifacts_exist" in gates["failing"]


def test_render_markdown(soc_dir, run_dir):
    text = sp.render_markdown(sp.score_run(BAD, soc_dir, ROOT))
    assert text.startswith("# Phase 1 eval: Test NPU")
    assert "| Gate checks (G0-G2) | 25 |" in text
    assert "| Spec value accuracy | 40 |" in text
    assert "Accuracy: comparison.md is missing." in text
    good = sp.render_markdown(sp.score_run(run_dir, soc_dir, ROOT))
    assert "Accuracy: 1 match, 2 within 2x over 6 scored rows." in good
    assert "Missing categories: Thermal" in text or "Missing categories:" in text
    assert "Failing checks:" in text


def test_main_outputs(soc_dir, tmp_path, run_dir):
    out = io.StringIO()
    assert sp.main([str(run_dir), str(soc_dir), "--json"], out) == 0
    assert json.loads(out.getvalue())["score"] == pytest.approx(70.83, abs=0.01)
    out = io.StringIO()
    report = tmp_path / "reports" / "good.md"
    assert sp.main([str(GOOD), str(soc_dir), "--out", str(report)], out) == 0
    assert out.getvalue().startswith("# Phase 1 eval")
    assert report.read_text() == out.getvalue()
    err = io.StringIO()
    assert sp.main([str(tmp_path / "nope"), str(soc_dir)], out, err) == 2
    assert "not a directory" in err.getvalue()
    assert sp.main([str(GOOD), str(tmp_path / "nope")], out, err) == 2
    assert sp.main([], out, err) == 2


def test_main_reports_a_missing_ground_truth(tmp_path, run_dir):
    empty_soc = tmp_path / "empty-soc"
    empty_soc.mkdir()
    out, err = io.StringIO(), io.StringIO()
    assert sp.main([str(run_dir), str(empty_soc)], out, err) == 2
    assert "cannot read" in err.getvalue()


def test_accuracy_ignores_verdict_tables_without_a_parameter_or_category(tmp_path, soc_dir):
    table = (
        "| GT parameter | Verdict |\n| --- | --- |\n| MACs | match |\n\n"
        "## Counts\n\n| Verdict | Count |\n| --- | --- |\n| match | 1 |\n| off | 0 |\n\n"
        "| GT category | Verdict |\n| --- | --- |\n| Memory | off |\n"
    )
    (tmp_path / "comparison.md").write_text(table)
    assert sp.comparison_entries(table) == (("", "MACs", "match"), ("Memory", "", "off"))
    result = sp.accuracy(tmp_path, sp.load_ground_truth(soc_dir))
    assert result["scored_rows"] == 2


def test_layout2_runs_score_like_layout1():
    v2 = GOOD.parent / "phase1_good_v2"
    gates = sp.gate_results(v2, ROOT)
    assert gates["ratio"] == 1.0 and gates["total"] == 3 + 12 + 11
    assert sp.trace_health(v2)["ratio"] == 1.0
    assert sp.phase1_document_count(v2) == sp.phase1_document_count(GOOD) == 17
    assert sp.evidence_defects(v2) == {}
