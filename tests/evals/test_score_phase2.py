"""Tests for the Phase 2 eval scorer (evals/score_phase2.py)."""

from __future__ import annotations

import io
import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from evals import score_phase2 as sp
from npu_harness import gates, runs
from tests import phase2kit, phase3kit

ROOT = Path(__file__).resolve().parents[2]
ARCH = phase2kit.ARCH
UARCH = phase2kit.UARCH
KPI_DOC = ARCH + "performance-model.md"
NUMERICS_DOC = ARCH + "numerics.md"
GOLDEN_DOC = ARCH + "golden-model.md"

GROUND_TRUTHS = {
    "gemmini": """
[meta]
name = "Gemmini (default config)"
kind = "npu"

[[spec]]
category = "Memory"
parameter = "Scratchpad capacity"
value = "256"
unit = "KiB"

[[spec]]
category = "memory"
parameter = "Accumulator SRAM capacity"
value = "64"
unit = "KiB"

[[spec]]
category = "Memory"
parameter = "DRAM bandwidth"
value = "1"
unit = "GB/s"

[[spec]]
category = "Memory"
parameter = "Scratchpad banks"
value = "4"
unit = "banks"

[[spec]]
category = "Compute"
parameter = "MACs"
value = "256"
unit = "MACs"
""",
    "coral-npu": """
[meta]
name = "Coral NPU (base design)"

[[spec]]
category = "Compute"
parameter = "Performance class"
value = "512"
unit = "GOPS (stated as 'the 512 GOPS range')"

[[spec]]
category = "Memory"
parameter = "ITCM"
value = "8"
unit = "KB"

[[spec]]
category = "Memory"
parameter = "DTCM"
value = "32"
unit = "KB"

[[spec]]
category = "Memory"
parameter = "Highmem option"
value = "up to 1 MB"
unit = "—"
""",
    "nvdla-small": """
[meta]
name = "NVDLA (nv_small)"

[[spec]]
category = "Memory"
parameter = "Convolution buffer"
value = "128"
unit = "KB"

[[spec]]
category = "Memory"
parameter = "External DRAM capacity"
value = "4"
unit = "GB"
""",
    "croc": """
[meta]
name = "Croc SoC (MLEM tapeout)"

[[spec]]
category = "Memory"
parameter = "On-chip SRAM"
value = "3 banks x 2048 words"
unit = "—"

[[spec]]
category = "Compute"
parameter = "Peak"
value = "2"
unit = "TOPS"
""",
}


# ---------------------------------------------------------------- fixtures


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    """The stage-2 project with G3 recorded: G4 judges S5 documents issued after G3."""
    root = phase2kit.build(tmp_path_factory.mktemp("p2score") / "kit")
    phase3kit.record_gate(root, "G3")
    return root


@pytest.fixture(scope="module")
def s4_only(tmp_path_factory):
    return phase2kit.build(tmp_path_factory.mktemp("p2score-s4") / "s4", s5=False)


@pytest.fixture(scope="module")
def socs(tmp_path_factory):
    root = tmp_path_factory.mktemp("socs")
    for name, text in GROUND_TRUTHS.items():
        (root / name).mkdir()
        (root / name / "ground_truth.toml").write_text(text, encoding="utf-8")
    (root / "broken").mkdir()
    (root / "broken" / "ground_truth.toml").write_text("[meta\n", encoding="utf-8")
    (root / "no-truth").mkdir()
    (root / "README.md").write_text("not a design\n", encoding="utf-8")
    return root


@pytest.fixture(scope="module")
def kit_result(kit, socs):
    return sp.score_project(kit, ROOT, socs)


@pytest.fixture(scope="module")
def kit_docs(kit):
    return sp.read_documents(kit)


@pytest.fixture
def kit_copy(kit, tmp_path):
    target = tmp_path / "kit"
    shutil.copytree(kit, target)
    return target


# ---------------------------------------------------------------- weights and pure helpers


def test_weights_sum_to_100():
    assert sp.WEIGHTS == {
        "gates": 40,
        "kpi_margin": 15,
        "allocation": 15,
        "runs": 10,
        "evidence": 10,
        "numerics": 10,
    }
    assert sum(sp.WEIGHTS.values()) == 100
    assert sp.SCORED_GATES == ("G3", "G4")


unit_ratio = st.floats(min_value=0, max_value=1)


@given(st.lists(unit_ratio, min_size=6, max_size=6))
def test_total_is_within_0_and_100(ratios):
    total = sp.total_score(dict(zip(sp.WEIGHTS, ratios, strict=True)))
    assert 0.0 <= total <= 100.0


@given(st.lists(unit_ratio, min_size=6, max_size=6), st.sampled_from(list(sp.WEIGHTS)), unit_ratio)
def test_total_is_monotonic_in_every_component(ratios, name, other):
    base = dict(zip(sp.WEIGHTS, ratios, strict=True))
    raised = {**base, name: max(base[name], other)}
    assert sp.total_score(raised) >= sp.total_score(base)


@given(st.integers(min_value=0, max_value=500))
def test_evidence_ratio_is_bounded_and_monotonic(untagged):
    ratio = sp.evidence_ratio(untagged)
    assert 0.0 <= ratio <= 1.0
    assert sp.evidence_ratio(untagged + 1) <= ratio
    assert sp.evidence_ratio(0) == 1.0 and sp.evidence_ratio(20) == 0.0


@given(st.integers(min_value=0, max_value=50), st.integers(min_value=0, max_value=50))
def test_ratio_of_is_a_share(first, second):
    good, total = min(first, second), max(first, second)
    assert 0.0 <= sp.ratio_of(good, total) <= 1.0
    assert sp.ratio_of(0, 0) == 0.0


@given(
    st.lists(st.one_of(st.none(), st.floats(min_value=-100, max_value=100))),
    st.floats(min_value=-100, max_value=100),
    st.floats(min_value=0, max_value=50),
)
def test_margins_meeting_falls_as_the_threshold_rises(margins, threshold, step):
    higher = sp.margins_meeting(margins, threshold + step)
    assert higher <= sp.margins_meeting(margins, threshold) <= len(margins)


@given(st.floats(min_value=1e-6, max_value=1e6), st.floats(min_value=1e-6, max_value=1e6))
def test_compare_values_is_symmetric(first, second):
    assert sp.compare_values(first, second) == sp.compare_values(second, first)


@pytest.mark.parametrize(
    ("stated", "truth", "verdict"),
    [
        (128, 128, "match"),
        (128, 128.5, "match"),
        (256, 320, "within 2x"),
        (0.5, 0.512, "within 2x"),
        (100, 250, "off"),
        (0, 1, "off"),
        (0, 0, "match"),
        (-1, 1, "off"),
    ],
)
def test_compare_values(stated, truth, verdict):
    assert sp.compare_values(stated, truth) == verdict


@given(
    st.integers(min_value=0, max_value=10**6),
    st.sampled_from([("KB", 1), ("KiB", 1), ("kB", 1), ("MB", 1024), ("MiB", 1024)]),
)
def test_capacity_kb_scales_units(number, unit):
    name, factor = unit
    assert sp.capacity_kb(f"{number} {name}") == number * factor


@pytest.mark.parametrize(
    ("cell", "kb"),
    [
        ("256 KB", 256.0),
        ("256 KiB scratchpad and 64 KiB accumulator", 320.0),
        ("9 MB", 9216.0),
        ("1.5 MiB", 1536.0),
        ("512 B", 0.5),
        ("1 GB", 1048576.0),
        ("1,024 KB", 1024.0),
        ("n/a", None),
        ("4 banks", None),
        ("8 KB ITCM and 32 KB DTCM by default, up to 1 MB each", 40.0),
        ("256 KB (Up to 2 MB)", 256.0),
        ("up to 1 MB", None),
    ],
)
def test_capacity_kb(cell, kb):
    assert sp.capacity_kb(cell) == kb


# ---------------------------------------------------------------- ground truth


def test_parse_ground_truth():
    truth = sp.parse_ground_truth(
        "tpu",
        {
            "meta": {"name": "Google TPU (v1)"},
            "spec": [
                {"category": "Compute", "parameter": "Peak", "value": "92", "unit": "TOPS"},
                {"category": "Compute", "parameter": "Peak again", "value": "1", "unit": "TOPS"},
                {"category": "Memory", "parameter": "Unified buffer", "value": "24", "unit": "MiB"},
                {"category": "Memory", "parameter": "Accumulators", "value": "4", "unit": "MiB"},
                {"category": "Memory", "parameter": "Registers", "value": "512", "unit": "B"},
                {"category": "Memory", "parameter": "Off-chip DDR3", "value": "8", "unit": "GiB"},
                {"category": "Memory", "parameter": "No unit", "value": "8"},
                {"category": "Memory", "parameter": "Text", "value": "a lot", "unit": "KB"},
            ],
        },
    )
    assert truth.folder == "tpu"
    assert truth.peak_tops == 92.0
    assert truth.memory_kb == 24 * 1024 + 4 * 1024 + 0.5
    assert truth.aliases == ("tpu", "google tpu v1", "google tpu")
    assert truth.variant == ()
    empty = sp.parse_ground_truth("x", {})
    assert (empty.peak_tops, empty.memory_kb, empty.aliases) == (None, None, ("x",))
    small = sp.parse_ground_truth("nvdla-small", {"meta": {"name": "NVDLA (nv_small)"}})
    assert small.variant == ("small",)
    earl = sp.parse_ground_truth(
        "opentitan-earlgrey", {"meta": {"name": "OpenTitan Earl Grey (discrete chip)"}}
    )
    assert earl.variant == ()


def test_load_ground_truths_skips_folders_without_a_valid_file(socs, tmp_path):
    found = sp.load_ground_truths(socs)
    assert [truth.folder for truth in found] == ["coral-npu", "croc", "gemmini", "nvdla-small"]
    coral, croc = found[0], found[1]
    assert coral.peak_tops == pytest.approx(0.512)
    assert coral.memory_kb == 40.0
    assert (croc.peak_tops, croc.memory_kb) == (2.0, None)
    assert sp.load_ground_truths(tmp_path / "missing") == ()


@pytest.mark.parametrize(
    ("architecture", "ref", "folder", "named"),
    [
        ("NVDLA nv_small", "REF-nv1", "nvdla-small", True),
        ("Something else", "REF-nvdla-small", "nvdla-small", True),
        ("NVDLA (nv_full configuration)", "REF-nvdla-full", "nvdla-small", False),
        ("NVDLA", "REF-nvdla", "nvdla-small", False),
        ("NVDLA, small configuration", "REF-nvdla-s", "nvdla-small", True),
        ("Croc SoC", "REF-x", "croc", True),
        ("Crocodile", "REF-crocodile", "croc", False),
        ("Gemmini-based array", "REF-y", "gemmini", True),
    ],
)
def test_names(socs, architecture, ref, folder, named):
    truth = next(t for t in sp.load_ground_truths(socs) if t.folder == folder)
    assert sp.names({"ID": ref, "Architecture": architecture}, truth) is named


# ---------------------------------------------------------------- the kit project


def test_kit_project_scores_full_marks(kit_result):
    comps = kit_result["components"]
    assert kit_result["score"] == 100.0
    assert kit_result["name"] == "kit"
    assert {name: (c["numerator"], c["denominator"]) for name, c in comps.items()} == {
        "gates": (39, 39),
        "kpi_margin": (4, 4),
        "allocation": (2, 2),
        "runs": (4, 4),
        "evidence": (20, 20),
        "numerics": (2, 2),
    }
    assert all(c["ratio"] == 1.0 for c in comps.values())
    assert comps["gates"]["by_gate"] == {
        "G3": {"numerator": 22, "denominator": 22},
        "G4": {"numerator": 17, "denominator": 17},
    }
    assert comps["gates"]["failing"] == {}
    assert comps["kpi_margin"]["threshold_pct"] == 10.0
    assert comps["allocation"]["allocated"] == {"ratio": 1.0, "numerator": 8, "denominator": 8}
    assert comps["allocation"]["verified"] == {"ratio": 1.0, "numerator": 9, "denominator": 9}
    assert comps["evidence"]["untagged_lines"] == 0
    assert runs.is_run_id(comps["numerics"]["golden_run"])
    assert kit_result["weights"] == dict(sp.WEIGHTS)


def test_kit_reports_survey_selection_and_design_point(kit_result):
    reported = kit_result["reported"]
    assert reported["survey"] == {
        "references": 6,
        "beyond_template": ["REF-hailo-10h", "REF-intel-npu4"],
        "dataflows": ["weight-stationary", "output-stationary", "vector", "other"],
    }
    assert reported["selection"] == {"candidates": 3, "selected": "CAND-02"}
    assert reported["design_point"] == {
        "id": "DP-02",
        "macs": 4608.0,
        "clock_mhz": 1000.0,
        "sram_kb": 4096.0,
        "peak_tops": 9.216,
    }


def test_kit_compares_named_references_with_ground_truth(kit_result):
    truth = kit_result["reported"]["ground_truth"]
    assert truth["named"] == {
        "REF-gemmini": "gemmini",
        "REF-nvdla-small": "nvdla-small",
        "REF-coral-npu": "coral-npu",
    }
    memory = "on_chip_memory_kb"
    assert truth["comparisons"] == [
        {
            "ref": "REF-gemmini",
            "soc": "gemmini",
            "metric": memory,
            "stated": 256.0,
            "truth": 320.0,
            "verdict": "within 2x",
        },
        {
            "ref": "REF-nvdla-small",
            "soc": "nvdla-small",
            "metric": memory,
            "stated": 128.0,
            "truth": 128.0,
            "verdict": "match",
        },
        {
            "ref": "REF-coral-npu",
            "soc": "coral-npu",
            "metric": "peak_tops",
            "stated": 0.5,
            "truth": pytest.approx(0.512),
            "verdict": "within 2x",
        },
        {
            "ref": "REF-coral-npu",
            "soc": "coral-npu",
            "metric": memory,
            "stated": 40.0,
            "truth": 40.0,
            "verdict": "match",
        },
    ]


def test_kit_against_the_real_corpus(kit):
    truth = sp.score_project(kit, ROOT)["reported"]["ground_truth"]
    assert truth["named"] == {
        "REF-gemmini": "gemmini",
        "REF-nvdla-small": "nvdla-small",
        "REF-vta": "vta",
        "REF-coral-npu": "coral-npu",
    }
    verdicts = {(c["ref"], c["metric"]): c["verdict"] for c in truth["comparisons"]}
    assert verdicts[("REF-nvdla-small", "on_chip_memory_kb")] == "match"
    assert verdicts[("REF-coral-npu", "peak_tops")] == "within 2x"


def test_template_references():
    found = sp.template_references(ROOT / sp.TEMPLATE_PATH)
    assert {"REF-gemmini", "REF-nvdla-small", "REF-vta", "REF-coral-npu"} <= found
    assert sp.template_references(ROOT / "missing.md") == frozenset()


# ---------------------------------------------------------------- gates


def test_later_artifacts_are_optional_inputs(kit):
    defs = gates.read_gates(kit, ROOT)
    optional = sp.later_artifacts(gates.gate_by_id(defs, "G3"), defs)
    assert UARCH + "verification-plan.md" in optional
    assert "constraints/upf/top.upf" in optional
    assert "docs/architecture-and-plan/allocation.md" not in optional
    # The stage-3 documents only G5 needs are optional inputs at G4.
    g5 = gates.gate_by_id(defs, "G5")
    assert sp.later_artifacts(gates.gate_by_id(defs, "G4"), defs) == frozenset(g5.artifacts)


def test_s4_only_project_needs_no_s5_files_for_g3(s4_only):
    defs = gates.read_gates(s4_only, ROOT)
    result = sp.gate_results(s4_only, defs, ROOT)
    assert result["by_gate"]["G3"] == {"numerator": 22, "denominator": 22}
    assert not any(key.startswith("G3/") for key in result["failing"])
    assert result["failing"]["G4/microarch_valid"] == "inputs missing"
    assert "G4/state_valid" not in result["failing"]


def test_s4_only_project_has_no_verified_share(s4_only):
    result = sp.score_project(s4_only, ROOT)
    allocation = result["components"]["allocation"]
    assert allocation["verified"] == {"ratio": 0.0, "numerator": 0, "denominator": 9}
    assert allocation["ratio"] == 0.5
    assert result["score"] < 100


def test_empty_project_scores_zero_without_vacuous_passes(tmp_path):
    result = sp.score_project(tmp_path, ROOT)
    comps = result["components"]
    assert result["score"] == 0.0
    assert (comps["gates"]["numerator"], comps["gates"]["denominator"]) == (0, 39)
    assert comps["evidence"]["note"] == "no stage-2 documents"
    assert comps["numerics"]["note"] == "golden-model.md does not cite exactly one golden run"
    assert (comps["runs"]["numerator"], comps["runs"]["denominator"]) == (0, 0)
    assert comps["allocation"]["ratio"] == 0.0
    reported = result["reported"]
    assert reported["design_point"] is None
    assert reported["selection"] == {"candidates": 0, "selected": None}
    assert reported["survey"] == {"references": 0, "beyond_template": [], "dataflows": []}
    assert reported["ground_truth"] == {"named": {}, "comparisons": []}


def test_kpi_threshold(kit):
    assert sp.kpi_threshold(gates.read_gates(kit, ROOT)) == 10.0
    assert sp.kpi_threshold(()) == sp.DEFAULT_KPI_MARGIN == 10.0


def test_project_may_raise_the_kpi_margin(kit_copy, socs):
    (kit_copy / "config" / "gates.toml").write_text(
        "[G3]\nparams = { kpi_margin_pct = 15.0 }\n", encoding="utf-8"
    )
    result = sp.score_project(kit_copy, ROOT, socs)
    kpi = result["components"]["kpi_margin"]
    assert (kpi["threshold_pct"], kpi["numerator"], kpi["denominator"]) == (15.0, 3, 4)
    assert kpi["below"] == ["KPI-04"]
    assert "G3/kpis_met" in result["components"]["gates"]["failing"]


# ---------------------------------------------------------------- components on edited documents


def test_kpi_margin(kit_docs):
    lay, files = kit_docs
    at_15 = sp.kpi_margin(files, lay, 15.0)
    assert (at_15["numerator"], at_15["denominator"], at_15["below"]) == (3, 4, ["KPI-04"])
    assert at_15["ratio"] == 0.75
    broken = {**files, KPI_DOC: files[KPI_DOC].replace("| 19.27 |", "| n/a |")}
    assert sp.kpi_margin(broken, lay, 10.0)["below"] == ["KPI-01"]
    exact = files[KPI_DOC].replace("| <= 2.5 | 2.2 | W | 12.00 |", "| = 2.2 | 2.2 | W | 0 |")
    scored = sp.kpi_margin({**files, KPI_DOC: exact}, lay, 15.0)
    assert (scored["numerator"], scored["below"]) == (4, [])
    failed = exact.replace("| = 2.2 | 2.2 | W | 0 | Pass |", "| = 2.2 | 2.4 | W | -9.091 | Fail |")
    assert sp.kpi_margin({**files, KPI_DOC: failed}, lay, 15.0)["below"] == ["KPI-04"]
    assert sp.kpi_margin({}, lay, 10.0) == {
        "ratio": 0.0,
        "numerator": 0,
        "denominator": 0,
        "threshold_pct": 10.0,
        "below": [],
    }


def test_allocation_share(kit_docs):
    lay, files = kit_docs
    plan = UARCH + "verification-plan.md"
    no_plan = sp.allocation_share({k: v for k, v in files.items() if k != plan}, lay)
    # Every Must needs a VP row: testable ones any row, Analysis ones an `analysis` row.
    assert no_plan["verified"] == {"ratio": 0.0, "numerator": 0, "denominator": 9}
    assert no_plan["unverified"] == [
        "REQ-PERF-001",
        "REQ-PERF-002",
        "REQ-CLK-001",
        "REQ-NUM-001",
        "REQ-MEM-001",
        "REQ-MEM-002",
        "REQ-PWR-001",
        "REQ-IF-001",
        "REQ-PROC-001",
    ]
    assert (no_plan["ratio"], no_plan["numerator"], no_plan["denominator"]) == (0.5, 1.0, 2)
    assert sp.allocation_share(files, lay)["verified"] == {
        "ratio": 1.0,
        "numerator": 9,
        "denominator": 9,
    }
    # A simulation row does not verify a requirement the SRS verifies by Analysis.
    simulated = {**files, plan: files[plan].replace("| analysis |", "| simulation |")}
    assert sp.allocation_share(simulated, lay)["unverified"] == [
        "REQ-PERF-002",
        "REQ-CLK-001",
        "REQ-MEM-002",
    ]
    bare = sp.allocation_share({k: v for k, v in files.items() if not k.startswith(ARCH)}, lay)
    assert bare["allocated"] == {"ratio": 0.0, "numerator": 0, "denominator": 8}
    assert len(bare["unallocated"]) == 8
    assert sp.allocation_share({}, lay)["ratio"] == 0.0


def test_run_freshness(kit, kit_docs):
    lay, files = kit_docs
    records, problems = runs.read_records(kit)
    digests = sp.record_digests(kit, records)
    fresh = sp.run_freshness(files, lay, records, problems, digests)
    assert (fresh["numerator"], fresh["denominator"], fresh["problems"]) == (4, 4, {})
    # A run named only in a revision-history row is history, not a citation.
    history = "\n| 0.9 | 2026-12-17 | me | superseded RUN-4444444444 |\n"
    noted = {**files, GOLDEN_DOC: files[GOLDEN_DOC].rstrip("\n") + history}
    assert sp.run_freshness(noted, lay, records, problems, digests)["denominator"] == 4
    kpi_run = next(rid for rid, record in records.items() if record.kind == "kpi")
    golden_run = next(rid for rid, record in records.items() if record.kind == "golden")
    cited = {**files, GOLDEN_DOC: files[GOLDEN_DOC] + "\nSee also RUN-0000000000.\n"}
    result = sp.run_freshness(
        cited,
        lay,
        {rid: record for rid, record in records.items() if rid != golden_run},
        {runs.run_path(golden_run): "not valid JSON: x"},
        {**digests, "perf/kpis.toml": "0" * 64},
    )
    assert (result["numerator"], result["denominator"]) == (2, 5)
    assert result["problems"] == {
        kpi_run: "stale: perf/kpis.toml",
        golden_run: "not valid JSON: x",
        "RUN-0000000000": "missing",
    }


def test_stale_run_lowers_the_runs_and_gate_components(kit_copy, socs):
    (kit_copy / "perf" / "kpis.toml").write_text(phase2kit.KPIS_TOML + "# edited\n")
    result = sp.score_project(kit_copy, ROOT, socs)
    fresh = result["components"]["runs"]
    assert (fresh["numerator"], fresh["denominator"]) == (3, 4)
    assert list(fresh["problems"].values()) == ["stale: perf/kpis.toml"]
    assert "G3/perf_runs_intact" in result["components"]["gates"]["failing"]
    assert result["score"] < 100


def test_evidence_counts_untagged_prose_lines_in_stage2_documents(kit_docs):
    lay, files = kit_docs
    doc = ARCH + "roofline.md"
    srs = lay.path("srs")
    prose = "\nThe array idles 30 % of the time and wastes 2 W.\n\nTagged 5 W [A1].\n"
    noisy = {**files, doc: files[doc] + prose, srs: files[srs] + "\nThe market grows 30 %.\n"}
    result = sp.evidence_component(noisy, lay)
    assert (result["untagged_lines"], result["numerator"], result["denominator"]) == (1, 19, 20)
    assert result["ratio"] == pytest.approx(0.95)
    assert result["by_file"] == {doc: 1}
    assert sp.evidence_component({}, lay) == {
        "ratio": 0.0,
        "numerator": 0,
        "denominator": 20,
        "untagged_lines": 0,
        "by_file": {},
        "note": "no stage-2 documents",
    }


def test_numerics_share(kit, kit_docs):
    lay, files = kit_docs
    records, _ = runs.read_records(kit)
    full = sp.numerics_share(files, lay, records)
    assert (full["numerator"], full["denominator"], full["outside"]) == (2, 2, [])
    golden = full["golden_run"]
    record = records[golden]
    functions = [dict(item) for item in record.results["functions"]]
    functions[0]["max_error"] = 0.005
    functions[1]["function"] = "npu_golden.gemm.other"
    measured = replace(record, results={**record.results, "functions": functions})
    edited = {**records, golden: measured}
    result = sp.numerics_share(files, lay, edited)
    assert result["numerator"] == 0 and result["ratio"] == 0.0
    assert result["outside"] == [
        f"GEMM: npu_golden.gemm.gemm_w4a8 is not in {golden}",
        "softmax: measured error 0.005 exceeds 0.004",
    ]
    functions[0]["max_error"] = "unknown"
    text = {**files, NUMERICS_DOC: files[NUMERICS_DOC].replace("| 0.004 |", "| n/a |")}
    unmeasured = {**records, golden: replace(record, results={"functions": functions[:1]})}
    assert sp.numerics_share(text, lay, unmeasured)["outside"][1] == (
        "softmax: measured error unknown exceeds n/a"
    )
    uncited = sp.numerics_share({**files, GOLDEN_DOC: "No run.\n"}, lay, records)
    assert (uncited["numerator"], uncited["denominator"], uncited["golden_run"]) == (0, 2, None)
    assert uncited["note"] == "golden-model.md does not cite exactly one golden run"


# ---------------------------------------------------------------- rendering and the command line


def test_render_project(kit_result):
    text = sp.render_project(kit_result)
    assert text.startswith("# Phase 2 eval: kit\n")
    assert "Score: **100.0 / 100**" in text
    assert "| Gate checks (G3, G4) | 40 | 39 | 39 | 1.00 | 40.0 |" in text
    assert "| Requirement allocation | 15 | 2 | 2 | 1.00 | 15.0 |" in text
    assert "- Failing gate checks: none." in text
    assert "- KPI rows below the 10 % margin: none." in text
    assert "- Untagged numeric prose lines: 0." in text
    assert "- Numerics rows outside their golden bound: none." in text
    assert "## Survey and selection (not scored)" in text
    assert (
        "- Survey: 6 references, 2 beyond the template's samples "
        "(REF-hailo-10h, REF-intel-npu4); dataflows: weight-stationary, output-stationary, "
        "vector, other."
    ) in text
    assert "- Candidates: 3; selected: CAND-02." in text
    assert (
        "- Selected design point: DP-02, 4608 MACs at 1000 MHz, 4096 KB SRAM, 9.216 peak TOPS."
    ) in text
    assert "| REF-nvdla-small | nvdla-small | On-chip memory (KB) | 128 | 128 | match |" in text
    assert "| REF-coral-npu | coral-npu | Peak TOPS | 0.5 | 0.512 | within 2x |" in text


def test_render_project_with_defects(tmp_path, kit_copy, socs):
    empty = sp.render_project(sp.score_project(tmp_path, ROOT))
    assert "- Selected design point: none." in empty
    assert "- Candidates: 0; selected: none." in empty
    assert "- Corpus designs named by the survey: none." in empty
    assert "- Evidence: no stage-2 documents." in empty
    assert "- Numerics: golden-model.md does not cite exactly one golden run." in empty
    assert "G3/artifacts_exist" in empty
    (kit_copy / "perf" / "kpis.toml").write_text(phase2kit.KPIS_TOML + "# edited\n")
    roof = kit_copy / ARCH / "roofline.md"
    roof.write_text(roof.read_text(encoding="utf-8") + "\nIdles 30 % of the time.\n")
    stale = sp.render_project(sp.score_project(kit_copy, ROOT, socs))
    assert "(stale: perf/kpis.toml)" in stale
    assert f"- Untagged numeric prose lines: 1; {ARCH}roofline.md: 1." in stale


def test_render_report_for_several_projects(kit_result, tmp_path):
    empty = sp.score_project(tmp_path, ROOT)
    text = sp.render_report([kit_result, empty])
    assert text.startswith("# Phase 2 evaluation summary\n")
    assert "| kit | 100.0 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |" in text
    assert "Mean score: 50.0 / 100." in text
    assert "## Phase 2 eval: kit" in text
    assert "### Survey and selection (not scored)" in text
    assert sp.render_report([kit_result]) == sp.render_project(kit_result)
    assert sp.mean_score([kit_result, empty]) == 50.0


def test_main_prints_json_and_writes_the_report(kit, tmp_path):
    out = io.StringIO()
    assert sp.main([str(kit), "--json"], out) == 0
    data = json.loads(out.getvalue())
    assert data["mean"] == 100.0
    assert data["projects"][0]["score"] == 100.0
    assert data["projects"][0]["components"]["runs"]["denominator"] == 4
    report = tmp_path / "reports" / "phase2.md"
    out = io.StringIO()
    assert sp.main([str(kit), str(kit), "--out", str(report)], out) == 0
    assert out.getvalue().startswith("# Phase 2 evaluation summary")
    assert report.read_text(encoding="utf-8") == out.getvalue()


def test_main_usage_errors(tmp_path, kit_copy):
    out, err = io.StringIO(), io.StringIO()
    assert sp.main([], out, err) == 2
    assert sp.main([str(tmp_path / "nope")], out, err) == 2
    assert "not a directory" in err.getvalue()
    (kit_copy / "config" / "gates.toml").write_text("[G3\n", encoding="utf-8")
    assert sp.main([str(kit_copy)], out, err) == 2
    assert "gates.toml" in err.getvalue()
    assert out.getvalue() == ""
