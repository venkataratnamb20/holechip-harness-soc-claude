"""Unit tests for the G3 and G4 checks (npu_harness.checks, Phase 2 contract §6).

Every check runs on a complete stage-2 project built by :mod:`tests.phase2kit`;
each failure branch is one edit of that project's snapshot.
"""

from __future__ import annotations

import json
from dataclasses import replace
from types import MappingProxyType

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import allocation, checks, gates, layout, perfmodel, runs
from tests import phase2kit
from tests.conftest import PLUGIN_ROOT

PARAMS = {"kpi_margin_pct": 10.0, "min_references": 6, "min_candidates": 3}
STATE = ".npu/state.json"


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    return phase2kit.build(tmp_path_factory.mktemp("phase2") / "project")


@pytest.fixture(scope="module")
def snap(kit):
    base = checks.read_snapshot(kit, PLUGIN_ROOT)
    return replace(base, params=MappingProxyType(PARAMS))


# ---------------------------------------------------------------- helpers


def path(snap, key):
    return snap.layout.path(key)


def edit(snap, key, old, new, count=1):
    """Replace text in one artifact (the text must be there)."""
    rel = path(snap, key)
    text = snap.files[rel]
    assert old in text, (key, old)
    return checks.with_files(snap, {rel: text.replace(old, new, count)})


def drop_lines(snap, key, *starts):
    """Remove the lines of an artifact that start with any of ``starts``."""
    rel = path(snap, key)
    lines = snap.files[rel].splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith(starts)]
    assert len(kept) < len(lines), (key, starts)
    return checks.with_files(snap, {rel: "".join(kept)})


def state(snap, **changes):
    """Change fields of the project state."""
    data = json.loads(snap.files[STATE])
    data.update(changes)
    return checks.with_files(snap, {STATE: json.dumps(data)})


def run_id(snap, kind):
    """Return the ID of the kit's run of a kind."""
    records = runs.parse_records(snap.files)[0]
    return next(rid for rid, record in records.items() if record.kind == kind)


def results(snap, kind, change):
    """Rewrite the results of the kit's run of a kind (the ID does not cover results)."""
    rid = run_id(snap, kind)
    rel = runs.run_path(rid)
    data = json.loads(snap.files[rel])
    change(data)
    return checks.with_files(snap, {rel: json.dumps(data)})


def item(data, key, **match):
    """Return the result object of ``data['results'][key]`` matching the fields."""
    found = data["results"][key]
    return next(i for i in found if all(i.get(k) == v for k, v in match.items()))


def stale(snap, rel):
    """Pretend an input file changed since the runs."""
    return replace(snap, inputs=MappingProxyType({**snap.inputs, rel: "0" * 64}))


def check(cid, snap):
    return checks.REGISTRY[cid].func(snap, ())


def failing(cid, snap, *parts):
    """Assert a check fails and its detail holds every part."""
    ok, detail = check(cid, snap)
    assert not ok, detail
    for part in parts:
        assert part in detail, (part, detail)
    return detail


# ---------------------------------------------------------------- the whole project


PHASE2 = (
    "sota_survey_valid",
    "selection_valid",
    "workload_analysis_valid",
    "roofline_valid",
    "design_space_valid",
    "kpis_met",
    "numerics_valid",
    "golden_model_verified",
    "golden_coverage",
    "isa_valid",
    "isa_numerics_mapped",
    "arch_spec_valid",
    "perf_runs_intact",
    "allocation_complete",
    "microarch_valid",
    "regmap_valid",
    "clocks_valid",
    "power_intent_valid",
    "block_budget_valid",
    "verification_planned",
    "dft_plan_valid",
    "pd_plan_valid",
)


@pytest.mark.parametrize("cid", PHASE2)
def test_every_phase_two_check_passes_on_the_built_project(cid, snap):
    ok, detail = check(cid, snap)
    assert ok, detail


def test_g3_and_g4_pass_through_the_gate_runner(kit):
    snapshot = checks.read_snapshot(kit, PLUGIN_ROOT)
    defs = gates.read_gates(kit, PLUGIN_ROOT)
    # G3 is open in the kit, so its S5 documents are a pre-draft: G4 says so (0.7.0).
    for gid, expected in (("G3", []), ("G4", ["issued_after_architecture"])):
        gate = gates.gate_by_id(defs, gid)
        found = gates.run_gate(gate, snapshot, None)
        failed = [r.id for r in gates.failing(found)]
        assert failed == expected, [(r.id, r.detail) for r in found]


def test_success_details(snap):
    assert check("sota_survey_valid", snap)[1] == (
        "6 references (4 dataflows), 3 techniques, 4 S2 competitors covered, every source listed"
    )
    assert check("selection_valid", snap)[1] == "3 candidates scored; CAND-02 selected at DP-02"
    assert check("kpis_met", snap)[1] == "4 KPIs pass at DP-02 with margin >= 10 %"
    assert check("pd_plan_valid", snap)[1] == "die 2.5 mm2 holds the block areas"
    assert check("perf_runs_intact", snap)[1] == "4 cited runs present and fresh"
    assert "warning" not in check("allocation_complete", snap)[1]


# ---------------------------------------------------------------- shared failure shapes


MISSING = (
    ("sota_survey_valid", "sota_survey"),
    ("selection_valid", "arch_selection"),
    ("workload_analysis_valid", "workload_analysis"),
    ("roofline_valid", "roofline"),
    ("design_space_valid", "design_space"),
    ("kpis_met", "performance_model"),
    ("numerics_valid", "numerics"),
    ("golden_model_verified", "golden_model"),
    ("golden_coverage", "golden_model"),
    ("golden_coverage", "perf_model"),
    ("isa_valid", "isa"),
    ("isa_numerics_mapped", "isa"),
    ("isa_numerics_mapped", "numerics"),
    ("isa_numerics_mapped", "golden_model"),
    ("arch_spec_valid", "arch_spec"),
    ("allocation_complete", "srs"),
    ("microarch_valid", "microarch_spec"),
    ("regmap_valid", "register_map"),
    ("clocks_valid", "clock_reset"),
    ("power_intent_valid", "power_intent"),
    ("block_budget_valid", "block_budget"),
    ("verification_planned", "verification_plan"),
    ("dft_plan_valid", "dft_plan"),
    ("pd_plan_valid", "pd_plan"),
)


@pytest.mark.parametrize(("cid", "key"), MISSING)
def test_a_missing_document_fails_its_check(cid, key, snap):
    absent = checks.with_files(snap, {path(snap, key): None})
    assert check(cid, absent) == (False, f"{path(snap, key)} is missing")


BROKEN = (
    ("sota_survey_valid", "sota_survey", "| UC Berkeley | 2021 |", "| UC Berkeley | soon |"),
    ("selection_valid", "arch_selection", "| 8.4 | Selected |", "| 8.4 | Chosen |"),
    ("workload_analysis_valid", "workload_analysis", "| total | 3600 |", "| total | lots |"),
    ("roofline_valid", "roofline", "| memory |", "| memroy |"),
    ("design_space_valid", "design_space", "| Yes |", "| Maybe |"),
    ("kpis_met", "performance_model", "| Pass |", "| Passed |"),
    ("numerics_valid", "numerics", "| lsb |", "| bits |"),
    ("isa_valid", "isa", "| 0x01 |", "| one |"),
    ("isa_numerics_mapped", "isa", "| 0x01 |", "| one |"),
    ("isa_numerics_mapped", "numerics", "| lsb |", "| bits |"),
    (
        "arch_spec_valid",
        "arch_spec",
        "| BLK-softmax | Softmax unit |",
        "| softmax | Softmax unit |",
    ),
    ("microarch_valid", "microarch_spec", "| act_in | in |", "| act_in | sideways |"),
    ("regmap_valid", "register_map", "| 0x04 |", "| 0x02 |"),
    ("clocks_valid", "clock_reset", "| async-fifo |", "| magic |"),
    ("power_intent_valid", "power_intent", "| Yes |", "| Perhaps |"),
    ("block_budget_valid", "block_budget", "| 0.6 | mm2 |", "| big | mm2 |"),
    ("verification_planned", "verification_plan", "| inspection |", "| prayer |"),
    ("dft_plan_valid", "dft_plan", "| all |", "| everything |"),
    ("pd_plan_valid", "pd_plan", "| [A1] |", "| guess |"),
)


@pytest.mark.parametrize(("cid", "key", "old", "new"), BROKEN)
def test_table_errors_fail_the_check_with_a_summary(cid, key, old, new, snap):
    failing(cid, edit(snap, key, old, new), f"errors in {path(snap, key)}")


# ---------------------------------------------------------------- G3: survey and selection


def test_survey_needs_enough_references(snap):
    raised = replace(snap, params=MappingProxyType({**PARAMS, "min_references": 7}))
    failing("sota_survey_valid", raised, "6 reference architectures; survey at least 7")
    unset = replace(snap, params=MappingProxyType({}))
    assert check("sota_survey_valid", unset)[0]


def test_survey_references_may_not_postdate_as_of(snap):
    early = state(snap, as_of="2024-06-01")
    failing(
        "sota_survey_valid",
        early,
        "references dated after as_of 2024-06-01: REF-coral-npu, REF-hailo-10h",
    )
    assert check("sota_survey_valid", state(snap, as_of=None))[0]


def test_survey_techniques_cite_defined_references(snap):
    bad = edit(snap, "sota_survey", "| [S6] | REF-intel-npu4 |", "| [S6] | REF-eyeriss |")
    failing("sota_survey_valid", bad, "techniques cite undefined references: REF-eyeriss")


def test_survey_sources_are_listed(snap):
    unlisted = drop_lines(snap, "sota_survey", "- [S6]", "- [S2]")
    failing("sota_survey_valid", unlisted, "not listed under '## Sources': [S2], [S6]")
    text = snap.files[path(snap, "sota_survey")]
    no_section = checks.with_files(
        snap, {path(snap, "sota_survey"): text.replace("## Sources", "## Bibliography")}
    )
    failing("sota_survey_valid", no_section, "[S1], [S2], [S3], [S4], [S5], [S6]")


def test_survey_covers_every_s2_competitor(snap):
    ok, detail = check("sota_survey_valid", snap)
    assert ok and "4 S2 competitors covered" in detail
    gone = drop_lines(snap, "sota_survey", "- COMP-nxp-ara240", "- COMP-deepx-dx-m1")
    failing(
        "sota_survey_valid",
        gone,
        "S2 competitors not covered",
        "COMP-nxp-ara240, COMP-deepx-dx-m1",
        "'## Competitor coverage'",
    )


def test_a_ref_row_covers_its_competitor(snap):
    moved = edit(snap, "sota_survey", "| [S5], COMP-hailo-10h |", "| [S5] |")
    failing("sota_survey_valid", moved, "not covered", "COMP-hailo-10h")
    in_text = edit(moved, "sota_survey", "| dataflow fabric |", "| COMP-hailo-10h fabric |")
    assert check("sota_survey_valid", in_text)[0]


def test_a_coverage_entry_needs_a_note(snap):
    bare = edit(
        snap,
        "sota_survey",
        "- COMP-nxp-ara240: gap; the S2 sources give module figures only, no architecture "
        "disclosure.",
        "- COMP-nxp-ara240 [S1]",
    )
    failing("sota_survey_valid", bare, "without a note", "COMP-nxp-ara240")


def test_coverage_outside_the_section_does_not_count(snap):
    text = snap.files[path(snap, "sota_survey")]
    renamed = checks.with_files(
        snap,
        {path(snap, "sota_survey"): text.replace("## Competitor coverage", "## Other notes")},
    )
    failing("sota_survey_valid", renamed, "COMP-nxp-ara240, COMP-deepx-dx-m1, COMP-coral-edge-tpu")


def test_no_competitor_table_needs_no_coverage(snap):
    rel = path(snap, "competitors")
    without = checks.with_files(snap, {rel: None})
    ok, detail = check("sota_survey_valid", without)
    assert ok and "0 S2 competitors covered" in detail


def test_unpinned_survey_urls_are_a_warning(snap):
    pack = phase2kit.SOURCE_PACK
    assert check("sota_survey_valid", snap)[1].endswith("every source listed")
    unpinned = checks.with_files(snap, {pack: None})
    ok, detail = check("sota_survey_valid", unpinned)
    assert ok
    assert "warning: REF rows resting only on unpinned URLs" in detail
    assert "REF-gemmini, REF-nvdla-small, REF-vta, REF-coral-npu, REF-hailo-10h" in detail
    assert "npu-source" in detail
    broken = checks.with_files(snap, {pack: "[[source\n"})
    assert "REF-gemmini" in check("sota_survey_valid", broken)[1]
    odd = checks.with_files(snap, {pack: 'source = "x"\n'})
    assert "REF-gemmini" in check("sota_survey_valid", odd)[1]


def test_a_source_pack_name_in_the_sources_list_pins_it(snap):
    pack = 'name = "gemmini-configs"\n'
    named = checks.with_files(snap, {phase2kit.SOURCE_PACK: f"[[source]]\n{pack}\n[[source]]\n"})
    named = edit(
        named,
        "sota_survey",
        "- [S1] Source 1, https://example.org/1",
        "- [S1] Gemmini configuration, source pack `gemmini-configs`,\n"
        "  https://example.org/1, retrieved 2026-12-16",
    )
    detail = check("sota_survey_valid", named)[1]
    assert "REF-gemmini" not in detail
    assert "REF-nvdla-small" in detail


def test_a_bare_url_source_cell_needs_a_pinned_entry(snap):
    bare = edit(snap, "sota_survey", "| [S2] | High |", "| https://example.org/9. | High |")
    detail = check("sota_survey_valid", bare)[1]
    assert "unpinned URLs: REF-nvdla-small" in detail
    pinned = edit(snap, "sota_survey", "| [S2] | High |", "| https://example.org/2 | High |")
    assert "warning" not in check("sota_survey_valid", pinned)[1]
    plain = edit(snap, "sota_survey", "| [S2] | High |", "| [S7] | High |")
    plain = edit(plain, "sota_survey", "- [S6]", "- [S7] Project file srs.md\n- [S6]")
    assert "warning" not in check("sota_survey_valid", plain)[1]


def test_selection_needs_enough_candidates(snap):
    raised = replace(snap, params=MappingProxyType({**PARAMS, "min_candidates": 4}))
    failing("selection_valid", raised, "3 candidates; compare at least 4")


def test_selection_ids_must_be_defined(snap):
    bad = edit(snap, "arch_selection", "| REF-vta |", "| REF-eyeriss |")
    bad = edit(bad, "arch_selection", "| TECH-02 | DP-01 |", "| TECH-09 | DP-01 |")
    bad = edit(bad, "arch_selection", "| DP-03 | 7.5 |", "| DP-07 | 7.5 |")
    bad = edit(bad, "arch_selection", "| REQ-PWR-001 |", "| REQ-PWR-404 |")
    failing(
        "selection_valid",
        bad,
        "undefined REQ- IDs: REQ-PWR-404",
        "undefined REF- IDs: REF-eyeriss",
        "undefined TECH- IDs: TECH-09 (+1 more)",
    )
    point = edit(snap, "arch_selection", "| DP-03 | 7.5 |", "| DP-07 | 7.5 |")
    failing("selection_valid", point, "undefined DP- IDs: DP-07")


def test_the_selected_candidate_holds_the_selected_point(snap):
    moved = edit(snap, "arch_selection", "| DP-02 | 8.4 |", "| DP-01 | 8.4 |")
    failing(
        "selection_valid",
        moved,
        "the selected candidate CAND-02 does not include the selected design point DP-02",
    )
    # With no point selected, design_space_valid reports it (as selection_matrix.py does).
    none = edit(snap, "design_space", "| Yes |", "| No |")
    assert check("selection_valid", none) == (True, "3 candidates scored; CAND-02 selected")


# ---------------------------------------------------------------- G3: workloads and runs


def test_operator_rows_cite_fresh_runs_of_the_right_kind(snap):
    workload, sweep = run_id(snap, "workload"), run_id(snap, "sweep")
    failing(
        "workload_analysis_valid",
        stale(snap, "perf/model.toml"),
        f"{workload} is stale: perf/model.toml changed since the run",
    )
    wrong = edit(snap, "workload_analysis", workload, sweep, count=-1)
    failing("workload_analysis_valid", wrong, f"{sweep} is a sweep run, not a workload run")
    gone = edit(snap, "workload_analysis", workload, "RUN-ffffffffff", count=-1)
    failing(
        "workload_analysis_valid", gone, "RUN-ffffffffff: perf/runs/RUN-ffffffffff.json is missing"
    )


def test_operator_rows_agree_with_the_run(snap):
    workload = run_id(snap, "workload")
    other = edit(snap, "workload_analysis", "| decode | FFN |", "| decode | Attention |")
    failing("workload_analysis_valid", other, f"{workload} has no matching result")
    # 6 GOP over 3000 MB keeps the intensity at 2, so only the run disagrees.
    differ = edit(snap, "workload_analysis", "| FFN | 5 | 2500 |", "| FFN | 6 | 3000 |")
    failing(
        "workload_analysis_valid",
        differ,
        "WL-01 decode FFN: GOP '6' but the run has 5.0",
        "MB '3000' but the run has 2500.0",
    )


def test_an_edited_run_record_is_reported(snap):
    workload = run_id(snap, "workload")
    rel = runs.run_path(workload)
    data = json.loads(snap.files[rel])
    data["kind"] = "kpi"
    edited = checks.with_files(snap, {rel: json.dumps(data)})
    failing("workload_analysis_valid", edited, f"{workload}: id {workload} does not match")


def test_malformed_run_results_match_nothing(snap):
    def scramble(data):
        data["results"]["rows"] = "not a list"

    failing(
        "workload_analysis_valid",
        results(snap, "workload", scramble),
        "has no matching result",
    )


def test_every_catalogue_workload_is_modelled_or_explained(snap):
    text = snap.files[path(snap, "workload_analysis")]
    cut = (
        text[: text.index("## Not modelled")]
        + "## Revision history"
        + text.split("## Revision history")[1]
    )
    unexplained = checks.with_files(snap, {path(snap, "workload_analysis"): cut})
    failing("workload_analysis_valid", unexplained, "without rows or a '## Not modelled' reason")


def test_decoders_need_prefill_and_decode(snap):
    one_phase = drop_lines(snap, "workload_analysis", "| WL-01 | prefill |")
    failing(
        "workload_analysis_valid",
        one_phase,
        "decoder workloads need prefill and decode rows: WL-01",
    )
    model = path(snap, "perf_model")
    declared = checks.with_files(
        snap,
        {model: snap.files[model].replace('kind = "encoder"', 'kind = "decoder"')},
    )
    # "- WL-03: ... reused from WL-02" explains WL-03 only, not WL-02.
    failing("workload_analysis_valid", declared, "need prefill and decode rows: WL-02")
    for broken in ("not [toml", "workload = 3\n"):
        assert check("workload_analysis_valid", checks.with_files(snap, {model: broken}))[0]


# ---------------------------------------------------------------- G3: roofline and points


def test_roofline_points_exist_and_agree_with_the_sweep(snap):
    moved = edit(snap, "roofline", "| DP-02 | WL-01 | decode |", "| DP-09 | WL-01 | decode |")
    failing("roofline_valid", moved, "DP-09 is not a design point in design-space.md")

    def change(data):
        row = item(data, "roofline", phase="decode")
        row["attainable_gops"], row["bound"] = 70.0, "compute"

    failing(
        "roofline_valid",
        results(snap, "sweep", change),
        "Attainable GOPS '68' but the run has 70.0",
        "Bound 'memory' but the run has 'compute'",
    )


def test_roofline_bound_follows_the_utilisation(snap):
    def tiny(data):
        data["results"]["utilization"] = 0.001

    failing(
        "roofline_valid",
        results(snap, "sweep", tiny),
        "DP-02 WL-01 decode: Bound must be compute (Intensity x DRAM 68 vs Peak x utilisation",
    )

    def at_ridge(data):
        data["results"]["utilization"] = 68 / 9216

    assert check("roofline_valid", results(snap, "sweep", at_ridge))[0]

    def unknown(data):
        del data["results"]["utilization"]

    assert check("roofline_valid", results(snap, "sweep", unknown))[0]


def test_roofline_bound_uses_each_point_utilisation(snap):
    def tiny_at_the_point(data):
        item(data, "points", id="DP-02")["utilization"] = 0.001

    failing(
        "roofline_valid",
        results(snap, "sweep", tiny_at_the_point),
        "DP-02 WL-01 decode: Bound must be compute "
        "(Intensity x DRAM 68 vs Peak x utilisation 9.216)",
    )

    def tiny_elsewhere(data):
        item(data, "points", id="DP-01")["utilization"] = 0.001
        item(data, "points", id="DP-02")["utilization"] = 0.7
        data["results"]["utilization"] = 0.001

    assert check("roofline_valid", results(snap, "sweep", tiny_elsewhere))[0]
    assert checks._point_utilization(None, "DP-02") is None


def test_design_points_agree_with_the_sweep(snap):
    def change(data):
        point = item(data, "points", id="DP-01")
        point["dataflow"], point["macs"] = "output-stationary", 1024

    failing(
        "design_space_valid",
        results(snap, "sweep", change),
        "DP-01: Dataflow 'weight-stationary' but the run has 'output-stationary'",
        "DP-01: MACs '2048' but the run has 1024",
    )


def test_the_selected_point_must_be_feasible(snap):
    sweep = run_id(snap, "sweep")

    def infeasible(data):
        item(data, "points", id="DP-02")["feasible"] = False

    failing(
        "design_space_valid",
        results(snap, "sweep", infeasible),
        f"the selected point DP-02 is not feasible in {sweep}",
    )
    gone = edit(snap, "design_space", f"| Yes | {sweep} |", "| Yes | RUN-ffffffffff |")
    detail = failing("design_space_valid", gone, "RUN-ffffffffff")
    assert "not feasible" not in detail


def feasible_dp03(data):
    item(data, "points", id="DP-03")["feasible"] = True


def with_pilot(snap, feasible=True):
    """Mark DP-03 as the pilot point (feasible in the sweep run unless told otherwise)."""
    marked = edit(snap, "design_space", "| 3.5 | No |", "| 3.5 | Pilot |")
    return results(marked, "sweep", feasible_dp03) if feasible else marked


def test_the_pilot_point_must_be_feasible(snap):
    sweep = run_id(snap, "sweep")
    failing(
        "design_space_valid",
        with_pilot(snap, feasible=False),
        f"the pilot point DP-03 is not feasible in {sweep}",
    )
    ok, detail = check("design_space_valid", with_pilot(snap))
    assert ok and detail == "3 design points agree with their runs; DP-02 selected; pilot DP-03"
    assert checks._pilot_point(with_pilot(snap)) == "DP-03"
    assert checks._pilot_point(snap) is None
    # The selected candidate still has to hold the Yes point, not the pilot.
    assert check("selection_valid", with_pilot(snap))[0]


def test_a_cell_left_blank_matches_a_missing_run_value():
    assert (
        checks._mismatches({"Power (W)": "—"}, {"power_w": None}, (("Power (W)", "power_w"),)) == []
    )
    assert checks._mismatches({"MACs": "x"}, {"macs": 8}, (("MACs", "macs"),)) == [
        "MACs 'x' but the run has 8"
    ]
    assert checks._numeric(True) is None and checks._numeric(3) == 3.0


# ---------------------------------------------------------------- G3: KPIs


def test_kpis_agree_with_a_run_at_the_selected_point(snap):
    kpi = run_id(snap, "kpi")

    def elsewhere(data):
        data["results"]["point"] = "DP-03"

    failing(
        "kpis_met", results(snap, "kpi", elsewhere), f"{kpi} models DP-03, not the selected point"
    )

    def lower(data):
        item(data, "rows", id="KPI-04")["model"] = 2.4

    failing("kpis_met", results(snap, "kpi", lower), "KPI-04: Model '2.2' but the run has 2.4")
    sweep = run_id(snap, "sweep")
    wrong = edit(snap, "performance_model", kpi, sweep, count=-1)
    detail = failing("kpis_met", wrong, f"{sweep} is a sweep run, not a kpi run")
    assert "models" not in detail


def test_the_kpi_table_shows_every_row_of_the_runs_it_cites(snap):
    kpi = run_id(snap, "kpi")
    dropped = drop_lines(snap, "performance_model", "| KPI-04 |", "| KPI-02 |")
    failing(
        "kpis_met",
        dropped,
        f"{kpi} has rows the KPI table leaves out: KPI-02, KPI-04",
    )

    def extra(data):
        data["results"]["rows"].append({**item(data, "rows", id="KPI-04"), "id": "KPI-52"})

    failing(
        "kpis_met", results(snap, "kpi", extra), f"{kpi} has rows the KPI table leaves out: KPI-52"
    )
    # A run that is not a kpi run is reported by the run agreement, not here.
    sweep = run_id(snap, "sweep")
    detail = failing("kpis_met", edit(snap, "performance_model", kpi, sweep, count=-1), sweep)
    assert "leaves out" not in detail


def test_kpis_need_pass_with_margin(snap):
    raised = replace(snap, params=MappingProxyType({**PARAMS, "kpi_margin_pct": 13}))
    failing(
        "kpis_met",
        raised,
        "KPI-04 Decode power: Pass with margin 12.00 % (needs Pass and >= 13 %)",
    )


PERF_INPUTS = ("perf/model.toml", "perf/arch.toml", "perf/kpis.toml")
PILOT_KPI = {
    "id": "KPI-05",
    "kpi": "Pilot MAC count",
    "req": "REQ-PERF-002",
    "workload": None,
    "phase": None,
    "target": "= 8192",
    "model": 8192.0,
    "unit": "MACs",
    "margin_pct": 0.0,
    "verdict": "Pass",
}


def add_kpi_run(snap, point, row):
    """Add a fresh kpi run at a point and a KPI-table row citing it."""
    inputs = {rel: snap.inputs[rel] for rel in PERF_INPUTS}
    record = runs.new_record(
        "kpi",
        perfmodel.ENGINE,
        perfmodel.ENGINE_VERSION,
        inputs,
        {"point": point},
        True,
        {"point": point, "rows": [row]},
        phase2kit.CREATED,
    )
    rel = path(snap, "performance_model")
    margin = f"{row['margin_pct']:g}"
    cells = (row["id"], row["kpi"], row["req"], "—", "—", row["target"], f"{row['model']:g}")
    line = "| " + " | ".join((*cells, row["unit"], margin, row["verdict"], record.id)) + " |\n"
    text = snap.files[rel]
    anchor = text.index("\n", text.index("| KPI-04 |")) + 1
    return checks.with_files(
        snap,
        {
            runs.run_path(record.id): json.dumps(runs.record_to_dict(record)),
            rel: text[:anchor] + line + text[anchor:],
        },
    ), record.id


def test_kpi_rows_may_cite_a_run_at_the_pilot_point(snap):
    piloted, rid = add_kpi_run(with_pilot(snap), "DP-03", PILOT_KPI)
    ok, detail = check("kpis_met", piloted)
    assert ok, detail
    assert detail == "5 KPIs pass at DP-02 and the pilot DP-03 with margin >= 10 % (1 exact)"
    unmarked, rid = add_kpi_run(snap, "DP-03", PILOT_KPI)
    failing("kpis_met", unmarked, f"{rid} models DP-03, not the selected point DP-02")
    elsewhere, rid = add_kpi_run(with_pilot(snap), "DP-01", PILOT_KPI)
    failing(
        "kpis_met",
        elsewhere,
        f"{rid} models DP-01, not the selected point DP-02 or the pilot point DP-03",
    )


def test_exact_targets_are_exempt_from_the_margin_but_must_pass(snap):
    missed = {**PILOT_KPI, "model": 8000.0, "margin_pct": -2.34375, "verdict": "Fail"}
    failed, _ = add_kpi_run(with_pilot(snap), "DP-03", missed)
    failing("kpis_met", failed, "KPI-05 Pilot MAC count: Fail with margin -2.34375 %")
    raised = replace(snap, params=MappingProxyType({**PARAMS, "kpi_margin_pct": 13}))
    exact, _ = add_kpi_run(with_pilot(raised), "DP-03", PILOT_KPI)
    detail = failing("kpis_met", exact, "KPI-04 Decode power: Pass with margin 12.00 %")
    assert "KPI-05" not in detail


def test_must_performance_requirements_need_a_kpi(snap):
    cut = edit(snap, "performance_model", "| REQ-PERF-002, REQ-CLK-001 |", "| REQ-CLK-001 |")
    failing(
        "kpis_met",
        cut,
        "Must performance requirements verified by Analysis or Simulation without a KPI, "
        "Numerics or ISA row: REQ-PERF-002",
    )
    numerics = edit(
        cut,
        "numerics",
        "| npu_golden.gemm.gemm_w4a8 | REQ-NUM-001 |",
        "| npu_golden.gemm.gemm_w4a8 | REQ-NUM-001, REQ-PERF-002 |",
    )
    assert check("kpis_met", numerics)[0]
    isa = edit(cut, "isa", "| BLK-softmax | — |", "| BLK-softmax | REQ-PERF-002 |")
    assert check("kpis_met", isa)[0]


def test_only_a_kpi_that_measures_performance_covers_a_performance_requirement(snap):
    # KPI-02 cites REQ-PERF-002; stated in watts it measures power, not performance.
    watts = edit(snap, "performance_model", "| 9.216 | TOPS |", "| 9.216 | W |")
    failing(
        "kpis_met",
        watts,
        "without a KPI, Numerics or ISA row: REQ-PERF-002",
    )


@pytest.mark.parametrize(
    ("method", "needs_kpi"),
    [("Analysis", True), ("Simulation", True), ("Test", False), ("Inspection", False)],
)
def test_only_analysed_or_simulated_performance_musts_need_a_kpi(snap, method, needs_kpi):
    cut = edit(snap, "performance_model", "| REQ-PERF-002, REQ-CLK-001 |", "| REQ-CLK-001 |")
    srs_cell = "| >= 8 TOPS at the nominal clock | Analysis |"
    changed = edit(cut, "srs", srs_cell, srs_cell.replace("Analysis", method))
    ok, detail = check("kpis_met", changed)
    assert ok is not needs_kpi, detail


CORE_CLOCK = "| SPEC-009 | Clock | Core clock | — | 1.0 | — | GHz |"


def spec_row(sid, parameter, low, typ, high, unit, req):
    """Return a target-spec-sheet row."""
    cells = (sid, "Compute", parameter, low, typ, high, unit, "—", req, "[A1]", "Medium")
    return "| " + " | ".join(cells) + " |"


def add_spec(snap, *rows):
    """Add rows after the core-clock row of the target spec sheet."""
    text = snap.files[path(snap, "spec")]
    start = text.index(CORE_CLOCK)
    anchor = text.index("\n", start) + 1
    rel = path(snap, "spec")
    return checks.with_files(
        snap, {rel: text[:anchor] + "".join(r + "\n" for r in rows) + text[anchor:]}
    )


def test_the_selected_point_runs_at_the_frozen_clock(snap):
    # SPEC-009 freezes the core clock (REQ-CLK-001, carried by BLK-mac-array of the ISA).
    slower = edit(snap, "spec", CORE_CLOCK, CORE_CLOCK.replace("| 1.0 |", "| 0.9 |"))
    failing(
        "kpis_met",
        slower,
        "DP-02 is clocked at 1000 MHz, above the frozen SPEC-009 (Core clock, 900 MHz)",
        "judge the KPIs at the specified operating point",
    )
    # Typ first, then Max, then Min; the table's four-digit rounding is allowed.
    ranged = edit(
        snap, "spec", CORE_CLOCK, "| SPEC-009 | Clock | Core clock | 900 | — | 1000 | MHz |"
    )
    assert check("kpis_met", ranged)[0]
    floor = edit(
        snap, "spec", CORE_CLOCK, "| SPEC-009 | Clock | Core clock | 1.1 | Yes | — | GHz |"
    )
    assert check("kpis_met", floor)[0]
    rounded = edit(
        snap, "spec", CORE_CLOCK, "| SPEC-009 | Clock | Core clock | — | 999.6 | — | MHz |"
    )
    assert check("kpis_met", rounded)[0]
    worded = edit(snap, "spec", CORE_CLOCK, "| SPEC-009 | Clock | Core clock | — | PLL | — | MHz |")
    assert check("kpis_met", worded)[0]


def test_the_selected_point_has_at_most_the_frozen_mac_count(snap):
    fewer = add_spec(
        snap, spec_row("SPEC-014", "MAC array", "—", "4,096 [A1]", "—", "INT8 MACs", "REQ-PERF-002")
    )
    failing("kpis_met", fewer, "DP-02 has 4608 MACs, above the frozen SPEC-014 (MAC array, 4096)")
    same = add_spec(
        snap, spec_row("SPEC-014", "MAC array", "—", "4608", "—", "MACs/cycle", "REQ-PERF-002")
    )
    assert check("kpis_met", same)[0]


def test_only_spec_rows_the_engine_serves_bind_the_point(snap):
    rows = (
        # A requirement no ISA block carries: a board crystal, not the engine's clock.
        spec_row("SPEC-015", "Reference crystal", "—", "25", "—", "MHz", "REQ-DBG-001"),
        # Other units and malformed IDs are not operating-point values.
        spec_row("SPEC-016", "Peak", "—", "1", "—", "TOPS", "REQ-PERF-002"),
        spec_row("SPEC-0x7", "Odd", "—", "1", "—", "MHz", "REQ-PERF-002"),
        # A pilot row binds the pilot point only.
        spec_row("SPEC-501", "Pilot MAC slice", "—", "4096", "—", "MACs", "REQ-PERF-002"),
    )
    extra = add_spec(snap, *rows)
    assert check("kpis_met", extra)[0]
    piloted = with_pilot(extra)
    failing(
        "kpis_met",
        piloted,
        "DP-03 has 8192 MACs, above the frozen SPEC-501 (Pilot MAC slice, 4096)",
    )
    unserved = checks.with_files(extra, {path(snap, "isa"): None})
    assert check("kpis_met", with_pilot(unserved))[0]


def at_point(snap, point, **cells):
    """Change cells of a design-point row (Clock (MHz) as clock, MACs as macs)."""
    rel = path(snap, "design_space")
    line = next(x for x in snap.files[rel].splitlines() if x.startswith(f"| {point} |"))
    cells_of = line.split(" | ")
    for column, value in cells.items():
        cells_of[{"macs": 2, "clock": 3}[column]] = value
    return edit(snap, "design_space", line, " | ".join(cells_of))


def operating_point(snap):
    return checks._operating_point_problems(snap)


def test_an_interface_clock_never_binds_the_point(snap):
    # Smart-camera P1: a 10 MHz SPI host link on an ISA block bound the 50 MHz pilot point.
    spi = spec_row(
        "SPEC-510", "Slice host link", "—", "SPI mode 0 slave", "10", "MHz", "REQ-IF-001"
    )
    pilot_clock = spec_row("SPEC-506", "Pilot clock", "—", "1000", "—", "MHz", "REQ-CLK-001")
    piloted = with_pilot(add_spec(snap, spi.replace("| Compute |", "| Interfaces |"), pilot_clock))
    assert operating_point(piloted) == []
    assert check("kpis_met", piloted)[0]
    # Alone, or in the Clock category with only interface requirements, it never binds.
    alone = with_pilot(add_spec(snap, spi.replace("| Compute |", "| Interfaces |")))
    assert operating_point(alone) == []
    clocked = with_pilot(add_spec(snap, spi.replace("| Compute |", "| Clock |")))
    assert operating_point(clocked) == []
    # The pilot clock itself still binds the pilot point.
    slow = with_pilot(add_spec(snap, pilot_clock.replace("| 1000 |", "| 50 |")))
    assert operating_point(slow) == [
        "DP-03 is clocked at 1000 MHz, above the frozen SPEC-506 (Pilot clock, 50 MHz): judge "
        "the KPIs at the specified operating point, or raise SPEC-506 by ECO"
    ]


def test_only_the_engine_clock_binds_among_the_clocks_of_its_blocks(snap):
    # A reference clock on the engine's block is slower than the engine; it does not bind.
    reference = spec_row("SPEC-017", "Reference clock", "—", "25", "—", "MHz", "REQ-CLK-001")
    referenced = add_spec(snap, reference.replace("| Compute |", "| Clock |"))
    assert operating_point(referenced) == []
    # The engine clock (the fastest) still binds.
    slower = edit(referenced, "spec", CORE_CLOCK, CORE_CLOCK.replace("| 1.0 |", "| 0.9 |"))
    assert [p.split(" (")[0] for p in operating_point(slower)] == [
        "DP-02 is clocked at 1000 MHz, above the frozen SPEC-009"
    ]
    # A faster clock of a block without a data-transforming command (DMA only) does not hide it.
    pcie = spec_row("SPEC-018", "PCIe controller clock", "—", "2.5", "—", "GHz", "REQ-MEM-002")
    hidden = add_spec(referenced, pcie.replace("| Compute |", "| Clock |"))
    hidden = edit(hidden, "spec", CORE_CLOCK, CORE_CLOCK.replace("| 1.0 |", "| 0.9 |"))
    assert [p.split(" (")[0] for p in operating_point(hidden)] == [
        "DP-02 is clocked at 1000 MHz, above the frozen SPEC-009"
    ]
    # Without the engine's own clock row, the fastest clock of any ISA block binds.
    no_core = drop_lines(add_spec(snap, pcie.replace("| 2.5 |", "| 0.5 |")), "spec", CORE_CLOCK)
    assert [p.split(" (")[0] for p in operating_point(no_core)] == [
        "DP-02 is clocked at 1000 MHz, above the frozen SPEC-018"
    ]


def test_the_true_operating_point_catches_of_0_6_0_still_fail(snap):
    # client-npu-ip: DP-01 at 1400 MHz against SPEC-070 Core clock, Min 1.25 GHz, with a
    # faster interface clock beside it.
    link = spec_row("SPEC-016", "Host link clock", "—", "2", "—", "GHz", "REQ-IF-001")
    client = add_spec(snap, link.replace("| Compute |", "| Interfaces |"))
    client = edit(
        client, "spec", CORE_CLOCK, "| SPEC-009 | Clock | Core clock | 1.25 | — | — | GHz |"
    )
    failing(
        "kpis_met",
        at_point(client, "DP-02", clock="1400"),
        "DP-02 is clocked at 1400 MHz, above the frozen SPEC-009 (Core clock, 1250 MHz)",
    )
    # smart-camera-soc: DP-02 at 600 MHz against SPEC-101 NPU clock, Min 500 MHz, while the
    # application core's 1 GHz clock sits on a block the ISA does not use.
    core = spec_row("SPEC-100", "Application core clock", "1.0", "—", "—", "GHz", "REQ-DBG-001")
    smart = add_spec(snap, core.replace("| Compute |", "| Clock |"))
    smart = edit(smart, "spec", CORE_CLOCK, "| SPEC-009 | Clock | NPU clock | 500 | — | — | MHz |")
    failing(
        "kpis_met",
        at_point(smart, "DP-02", clock="600"),
        "DP-02 is clocked at 600 MHz, above the frozen SPEC-009 (NPU clock, 500 MHz)",
    )
    # edge-llm-m2: DP-02 with 6144 MACs against SPEC-003, 5120 MACs.
    array = spec_row(
        "SPEC-003", "MAC array size", "—", "5120", "—", "MACs", "REQ-PERF-001, REQ-CLK-001"
    )
    failing(
        "kpis_met",
        at_point(add_spec(snap, array), "DP-02", macs="6144"),
        "DP-02 has 6144 MACs, above the frozen SPEC-003 (MAC array size, 5120)",
    )


DIE_ROOT = "| NPU die | Area (production) | 30 | mm2 | 10% | — | REQ-PROC-001 |"
AREA_KPI = {
    "id": "KPI-05",
    "kpi": "Die area",
    "req": "REQ-PROC-001",
    "workload": None,
    "phase": None,
    "target": "<= 30",
    "model": 18.0,
    "unit": "mm2",
    "margin_pct": 40.0,
    "verdict": "Pass",
}


def with_die_root(snap):
    """Add a production die-area root (REQ-PROC-001) to the S3 PPA budget."""
    s3 = snap.files[phase2kit.PPA].replace(
        phase2kit.AREA_ROOT, phase2kit.AREA_ROOT + "\n" + DIE_ROOT
    )
    return checks.with_files(snap, {phase2kit.PPA: s3})


def test_an_area_kpi_on_the_die_requirement_says_it_is_die_area(snap):
    cell, _ = add_kpi_run(with_die_root(snap), "DP-02", AREA_KPI)
    failing(
        "kpis_met",
        cell,
        "KPI-05 Die area: compares a cell-area model (Unit 'mm2') with the die-area "
        "requirement REQ-PROC-001",
    )
    die, _ = add_kpi_run(with_die_root(snap), "DP-02", {**AREA_KPI, "unit": "mm2 die"})
    assert check("kpis_met", die)[0]
    # Without a production area root there is no die requirement to misread.
    plain, _ = add_kpi_run(snap, "DP-02", AREA_KPI)
    assert check("kpis_met", plain)[0]


def test_kpis_cover_both_decoder_phases(snap):
    def unmodelled(data):
        data["results"]["rows"].remove(item(data, "rows", id="KPI-03"))

    no_prefill = drop_lines(results(snap, "kpi", unmodelled), "performance_model", "| KPI-03 |")
    detail = failing("kpis_met", no_prefill, "no KPI row for the prefill phase")
    assert "leaves out" not in detail
    without_analysis = checks.with_files(no_prefill, {path(snap, "workload_analysis"): None})
    assert check("kpis_met", without_analysis)[0]


# ---------------------------------------------------------------- G3: numerics and golden model


def test_numerics_need_exactly_one_golden_run(snap):
    golden = run_id(snap, "golden")
    none = edit(snap, "golden_model", golden, "the golden run")
    failing("numerics_valid", none, "must cite exactly one golden run (cites none; 0 golden)")
    failing("golden_model_verified", none, "run `npu-perf golden`")
    sweep = run_id(snap, "sweep")
    two = edit(snap, "golden_model", golden, f"{golden} and {sweep}")
    assert check("numerics_valid", two)[0]


def test_numerics_rows_match_the_golden_run(snap):
    golden = run_id(snap, "golden")
    other = edit(snap, "numerics", "npu_golden.gemm.gemm_w4a8", "npu_golden.gemm.other")
    failing("numerics_valid", other, f"GEMM: npu_golden.gemm.other is not in golden run {golden}")

    def change(data):
        softmax = item(data, "functions", op="softmax")
        softmax["max_error"] = 0.005
        item(data, "functions", op="GEMM")["metric"] = "abs"

    failing(
        "numerics_valid",
        results(snap, "golden", change),
        "softmax: measured error 0.005 exceeds 0.004",
        "GEMM: metric lsb but the run measured abs",
    )


def test_the_golden_run_is_fresh_and_passed(snap):
    golden = run_id(snap, "golden")
    failing(
        "golden_model_verified",
        stale(snap, "model/tests/test_softmax.py"),
        f"{golden} is stale: model/tests/test_softmax.py changed",
    )
    rel = runs.run_path(golden)
    data = json.loads(snap.files[rel])
    data["ok"] = False
    failed = checks.with_files(snap, {rel: json.dumps(data)})
    failing("golden_model_verified", failed, f"golden run {golden} failed: ")


MANIFEST = "model/vectors/manifest.toml"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("not [toml", f"{MANIFEST} is not valid TOML"),
        ("vector = 1\n", f"{MANIFEST} has no [[vector]] entries"),
        ('[[vector]]\nop = "x"\n', "vector 1: missing function, file, sha256"),
    ],
)
def test_manifest_shape(snap, text, expected):
    failing("golden_model_verified", checks.with_files(snap, {MANIFEST: text}), expected)


def test_manifest_entries_match_files_and_bounds(snap):
    text = snap.files[MANIFEST]
    first = text.index('sha256 = "') + len('sha256 = "')
    text = text[:first] + "0" * 64 + text[first + 64 :]
    text = text.replace("max_error = 0.003", "max_error = 0.009").replace('"lsb"', '"bits"')
    failing(
        "golden_model_verified",
        checks.with_files(snap, {MANIFEST: text}),
        "npu_golden.softmax.softmax_i8: model/vectors/softmax_i8.jsonl is missing or its SHA-256",
        "npu_golden.softmax.softmax_i8: max_error 0.009 exceeds bound 0.004",
        "npu_golden.gemm.gemm_w4a8: metric 'bits' is not one of abs, rel, lsb, ulp",
    )


def test_manifest_row_sums_stay_within_their_tolerance(snap):
    text = snap.files[MANIFEST]
    assert phase2kit.SUMS in text
    assert check("golden_model_verified", snap)[0]
    beyond = text.replace("sum_error = 0.01", "sum_error = 0.3", 1)
    failing(
        "golden_model_verified",
        checks.with_files(snap, {MANIFEST: beyond}),
        "row-sum error 0.3 exceeds tolerance 0.03",
    )


def test_golden_vectors_reach_the_production_sizes(snap):
    golden = run_id(snap, "golden")
    ok, detail = check("golden_coverage", snap)
    assert ok, detail
    assert detail == (
        f"golden run {golden} reaches the production sizes of perf/model.toml "
        "(gemm 8192, norm 3072, rope 128, softmax 640); 1 probability output checks its row sums"
    )

    def short(data):
        item(data, "functions", op="softmax")["max_dim"] = 32
        del item(data, "functions", op="GEMM")["max_dim"]

    failing(
        "golden_coverage",
        results(snap, "golden", short),
        "softmax: the golden vectors reach 32, but perf/model.toml needs a row length "
        "(the longest context) of 640 (npu_golden.softmax.softmax_i8)",
        "gemm: the golden vectors reach 0, but perf/model.toml needs a reduction length K",
    )

    def unsummed(data):
        softmax = item(data, "functions", op="softmax")
        del softmax["sum_error"], softmax["sum_tolerance"]

    failing(
        "golden_coverage",
        results(snap, "golden", unsummed),
        "probability outputs without a row-sum check (sum_error and sum_tolerance in the "
        "manifest): npu_golden.softmax.softmax_i8",
    )


def test_golden_coverage_needs_conv_reductions(snap):
    """A list length cannot stand in for a convolution's reduction (Cin x kh x kw)."""
    ops = '[[workload]]\nid = "WL-03"\nkind = "ops"\nphase = "single"\nsource = "[A1]"\n'
    ops += '[[workload.op]]\nname = "conv"\ngop = 1.0\nmb = 1.0\ndims = { conv = 4608 }\n'
    conv = {
        "op": "conv2d",
        "function": "npu_golden.conv.conv2d",
        "vectors": 4,
        "max_error": 0.0,
        "bound": 0.0,
        "metric": "abs",
        "file": "model/vectors/conv2d.jsonl",
        "max_dim": 4608,
    }

    def add(entry):
        return lambda data: data["results"]["functions"].append(entry)

    with_ops = checks.with_files(snap, {"perf/model.toml": ops})
    failing(
        "golden_coverage",
        results(with_ops, "golden", add(conv)),
        "convolutions without a stated reduction (Cin x kh x kw in the manifest), so their "
        "vectors' reach is unknown: npu_golden.conv.conv2d",
    )
    stated = results(with_ops, "golden", add({**conv, "reduction": 4608}))
    ok, detail = check("golden_coverage", stated)
    assert ok, detail
    # Without a conv production dimension there is nothing to reach.
    ok, detail = check("golden_coverage", results(snap, "golden", add(conv)))
    assert ok, detail


def test_golden_coverage_needs_a_readable_workload_file(snap):
    model = "perf/model.toml"
    broken = checks.with_files(snap, {model: "not [toml"})
    failing("golden_coverage", broken, "perf/model.toml is not valid TOML")
    invalid = checks.with_files(snap, {model: '[[workload]]\nid = "WL-01"\nkind = "decoder"\n'})
    failing("golden_coverage", invalid, "perf/model.toml is invalid: ")
    ops = '[[workload]]\nid = "WL-03"\nkind = "ops"\nphase = "single"\nsource = "[A1]"\n'
    ops += '[[workload.op]]\nname = "conv"\ngop = 1.0\nmb = 1.0\n'
    ok, detail = check("golden_coverage", checks.with_files(snap, {model: ops}))
    assert ok and "reaches the production sizes of perf/model.toml (none stated)" in detail
    golden = run_id(snap, "golden")
    unsited = edit(snap, "golden_model", golden, "the golden run")
    failing("golden_coverage", unsited, "must cite exactly one golden run")


def test_a_run_of_an_older_engine_is_not_evidence(snap):
    sweep = run_id(snap, "sweep")
    current = runs.parse_records(snap.files)[0][sweep]

    def recorded_by(version, engine=perfmodel.ENGINE):
        """Re-record the sweep run with another engine and cite it instead."""
        record = runs.new_record(
            "sweep",
            engine,
            version,
            dict(current.inputs),
            dict(current.params),
            True,
            dict(current.results),
            phase2kit.CREATED,
        )
        moved = {runs.run_path(record.id): json.dumps(runs.record_to_dict(record))}
        for key in ("design_space", "roofline"):
            moved[path(snap, key)] = snap.files[path(snap, key)].replace(sweep, record.id)
        return checks.with_files(snap, moved), record.id

    old, rid = recorded_by("1")
    message = f"{rid} was recorded by engine version 1; re-run with engine version "
    failing("perf_runs_intact", old, message + perfmodel.ENGINE_VERSION)
    failing("design_space_valid", old, message)
    beta, rid = recorded_by("beta")
    failing("perf_runs_intact", beta, f"{rid} was recorded by engine version beta")
    assert check("perf_runs_intact", recorded_by("99")[0])[0]
    # An imported run carries its tool's own version.
    assert check("perf_runs_intact", recorded_by("external", engine="timeloop")[0])[0]


def test_input_paths_tolerate_a_broken_manifest():
    assert checks._input_paths({MANIFEST: "not [toml"}, layout.LAYOUTS[2]) == ()
    assert checks._input_paths({MANIFEST: "vector = 3\n"}, layout.LAYOUTS[2]) == ()


# ---------------------------------------------------------------- G3: ISA, spec, runs, allocation


def test_isa_blocks_are_defined(snap):
    bad = edit(snap, "isa", "| BLK-softmax |", "| BLK-dma |")
    failing("isa_valid", bad, "SOFTMAX: BLK-dma is not in the Block table")
    failing("arch_spec_valid", bad, f"{path(snap, 'isa')} cites undefined blocks: BLK-dma")


def test_isa_rows_map_to_numerics_rows_with_measured_golden_functions(snap):
    golden = run_id(snap, "golden")
    ok, detail = check("isa_numerics_mapped", snap)
    assert ok, detail
    assert detail == (
        f"2 data-transforming instructions map to Numerics rows measured in {golden}; "
        "1 control, DMA or synchronisation"
    )
    unknown = edit(snap, "isa", "| Row softmax | softmax |", "| Row softmax | exp |")
    failing("isa_numerics_mapped", unknown, "SOFTMAX: no Numerics row 'exp'")
    unmeasured = edit(snap, "numerics", "npu_golden.gemm.gemm_w4a8", "npu_golden.gemm.other")
    failing(
        "isa_numerics_mapped",
        unmeasured,
        f"GEMM: Numerics row 'GEMM' names npu_golden.gemm.other, which {golden} does not measure",
    )
    both = edit(snap, "isa", "| Row softmax | softmax |", "| Row softmax | softmax; GEMM |")
    assert check("isa_numerics_mapped", both)[0]
    listed = edit(snap, "isa", "| Row softmax | softmax |", "| Row softmax | softmax, mask |")
    failing("isa_numerics_mapped", listed, "SOFTMAX: no Numerics row 'mask'")
    # An op whose name holds a comma matches as a whole first.
    comma = edit(snap, "numerics", "| GEMM | INT4 |", "| GEMM, W4A8 | INT4 |")
    comma = edit(comma, "isa", "| Matrix multiply | GEMM |", "| Matrix multiply | GEMM, W4A8 |")
    assert check("isa_numerics_mapped", comma)[0]
    none = edit(snap, "golden_model", golden, "the golden run")
    failing("isa_numerics_mapped", none, "must cite exactly one golden run")


OPS = ("GEMM (W4A8, group 32)", "softmax", "GEMM", "RMSNorm, INT16")


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("GEMM (W4A8, group 32)", ("GEMM (W4A8, group 32)",)),
        ("gemm  (w4a8, GROUP 32)", ("GEMM (W4A8, group 32)",)),
        ("GEMM (W4A8, group 32); softmax", ("GEMM (W4A8, group 32)", "softmax")),
        ("softmax, GEMM (W4A8, group 32), GEMM", ("softmax", "GEMM (W4A8, group 32)", "GEMM")),
        ("RMSNorm, INT16, Softmax", ("RMSNorm, INT16", "softmax")),
        ("softmax, exp", ("softmax", "exp")),
        ("GEMM (W4A8, group 64)", ("GEMM (W4A8", "group 64)")),
        ("—", ()),
        ("n/a", ()),
    ],
)
def test_numerics_cells_match_whole_ops_before_splitting_on_commas(cell, expected):
    assert checks.numerics_ops(cell, OPS) == expected


_NAME = st.text(alphabet="ABCDEFGHIJ", min_size=1, max_size=4)
#: A comma part no plain op can equal, so a list of ops reads back one way only.
_SUFFIX = st.integers(min_value=1, max_value=999).map(str)


@given(
    st.lists(st.tuples(_NAME, st.one_of(st.none(), _SUFFIX)), min_size=1, max_size=5),
    st.sampled_from([", ", "; ", ","]),
)
def test_a_list_of_known_ops_reads_back_whatever_commas_they_hold(parts, separator):
    ops = tuple(dict.fromkeys(f"{name}, {suffix}" if suffix else name for name, suffix in parts))
    assert checks.numerics_ops(separator.join(ops), ops) == ops


def test_isa_rows_may_name_an_op_with_a_comma_among_several(snap):
    comma = edit(snap, "numerics", "| GEMM | INT4 |", "| GEMM (W4A8, group 32) | INT4 |")
    listed = edit(
        comma,
        "isa",
        "| Row softmax | softmax |",
        "| Row softmax | softmax; gemm (w4a8, group 32) |",
    )
    listed = edit(
        listed,
        "isa",
        "| Matrix multiply | GEMM |",
        "| Matrix multiply | GEMM (W4A8, group 32), softmax |",
    )
    ok, detail = check("isa_numerics_mapped", listed)
    assert ok, detail


def test_partition_states_are_s3_power_states(snap):
    turbo = edit(
        snap, "arch_spec", "| BLK-mac-array | Active |", "| BLK-mac-array | Active, Turbo |"
    )
    failing(
        "arch_spec_valid",
        turbo,
        "Partition 'GEMM': Turbo is not a state of the S3 power-state table",
    )
    without = checks.with_files(snap, {path(snap, "power_states"): None})
    assert check("arch_spec_valid", without) == (False, f"{path(snap, 'power_states')} is missing")


def test_blocks_named_in_the_history_need_not_exist(snap):
    merged = FIRST_DRAFT[:-2] + "; BLK-dma merged into BLK-host-if |"
    history = edit(snap, "arch_spec", FIRST_DRAFT, merged)
    assert check("arch_spec_valid", history)[0]
    body = edit(
        snap,
        "arch_spec",
        "The selected design point",
        "| A | B |\n| --- | --- |\n| BLK-dma | x |\n\nThe selected design point",
    )
    failing("arch_spec_valid", body, f"{path(snap, 'arch_spec')} cites undefined blocks: BLK-dma")


def test_the_spec_names_the_selected_point(snap):
    unnamed = edit(snap, "arch_spec", "The selected design point is DP-02.", "See the DSE.")
    failing("arch_spec_valid", unnamed, "must name the selected design point (DP-02)")
    none = edit(snap, "design_space", "| Yes |", "| No |")
    failing("arch_spec_valid", none, "(none selected)")


def test_perf_runs_intact(snap):
    golden = path(snap, "golden_model")
    cited = checks.with_files(snap, {golden: snap.files[golden] + "\nSee RUN-ffffffffff.\n"})
    failing("perf_runs_intact", cited, "RUN-ffffffffff: perf/runs/RUN-ffffffffff.json is missing")
    kpi = run_id(snap, "kpi")
    pending = edit(snap, "performance_model", kpi, "pending", count=-1)
    assert check("perf_runs_intact", pending) == (True, "3 cited runs present and fresh")


FIRST_DRAFT = "| 0.1 | 2026-12-16 | chief-architect | First draft |"


def test_the_revision_history_is_not_evidence(snap):
    # A history row may name a deleted run and a stale one; neither is a citation.
    gone = "| 0.1 | 2026-12-16 | chief-architect | First draft with RUN-ffffffffff |"
    deleted = edit(snap, "roofline", FIRST_DRAFT, gone)
    assert check("perf_runs_intact", deleted) == (True, "4 cited runs present and fresh")
    sweep = run_id(snap, "sweep")
    stale_sweep = stale(snap, "perf/arch.toml")
    history_only = edit(
        edit(stale_sweep, "design_space", sweep, "pending", count=-1),
        "roofline",
        f"| {sweep} |",
        "| RUN-0000000000 |",
        count=-1,
    )
    history_only = edit(history_only, "roofline", FIRST_DRAFT, FIRST_DRAFT[:-2] + f", {sweep} |")
    detail = failing("perf_runs_intact", history_only, "RUN-0000000000")
    assert sweep not in detail
    # The control table is history too; the same ID in prose is a citation.
    control = "| Draft | 2026-12-16 | chief-architect |"
    in_control = edit(snap, "roofline", control, control[:-2] + " (RUN-ffffffffff) |")
    assert check("perf_runs_intact", in_control)[0]
    prose = edit(snap, "roofline", FIRST_DRAFT, FIRST_DRAFT + "\n\nNow RUN-ffffffffff.")
    failing("perf_runs_intact", prose, "RUN-ffffffffff: perf/runs/RUN-ffffffffff.json is missing")


def test_a_superseded_golden_run_in_the_history_is_not_cited(snap):
    golden = run_id(snap, "golden")
    data = json.loads(snap.files[runs.run_path(golden)])
    older = runs.new_record(
        "golden",
        perfmodel.ENGINE,
        perfmodel.ENGINE_VERSION,
        {"model/x.py": "0" * 64},
        {},
        True,
        data["results"],
        phase2kit.CREATED,
    )
    added = checks.with_files(
        snap, {runs.run_path(older.id): json.dumps(runs.record_to_dict(older))}
    )
    old_row = FIRST_DRAFT[:-2] + f", golden run {older.id} |"
    history = edit(added, "golden_model", FIRST_DRAFT, old_row)
    for cid in (
        "golden_model_verified",
        "numerics_valid",
        "golden_coverage",
        "isa_numerics_mapped",
    ):
        ok, detail = check(cid, history)
        assert ok, (cid, detail)
    assert check("perf_runs_intact", history)[0]
    # Cited in prose, the older run is a second golden citation.
    prose = edit(added, "golden_model", FIRST_DRAFT, FIRST_DRAFT + f"\n\nAlso {older.id}.")
    failing("numerics_valid", prose, "must cite exactly one golden run", "2 golden")


def test_allocation_report_is_written_and_current(snap):
    rel = snap.layout.allocation
    failing(
        "allocation_complete",
        checks.with_files(snap, {rel: None}),
        f"{rel} is missing; run `npu-trace allocation --write`",
    )
    stale_text = checks.with_files(snap, {rel: snap.files[rel] + "| extra |\n"})
    failing("allocation_complete", stale_text, f"{rel} is stale")
    unallocated = edit(snap, "arch_spec", "| REQ-MEM-001 |", "| — |", count=-1)
    failing("allocation_complete", unallocated, "not carried by a block, KPI or numerics row")


def test_allocation_complete_leaves_verification_coverage_to_g4(snap):
    gap = edit(
        snap,
        "verification_plan",
        "| REQ-MEM-001 | inspection |",
        "| REQ-PROC-001 | inspection |",
    )
    report = allocation.build(gap.files, gap.layout)
    assert report.unverified, "the edit must leave a testable Must requirement without a VP row"
    gap = checks.with_files(gap, {gap.layout.allocation: allocation.render(report)})
    ok, detail = check("allocation_complete", gap)
    assert ok, detail
    failing("verification_planned", gap, "testable Must requirements without a VP row")


def test_allocation_scope_and_warning(snap):
    s4 = checks.with_files(snap, {path(snap, "verification_plan"): None})
    s4 = checks.with_files(
        s4, {s4.layout.allocation: allocation.render(allocation.build(s4.files, s4.layout))}
    )
    ok, detail = check("allocation_complete", s4)
    assert ok and " requirements allocated; " in detail
    assert "warning: not yet carried: REQ-PROC-001" in detail
    carried = edit(snap, "verification_plan", "| REQ-MEM-001 | inspection |", "| x |")
    carried = edit(
        snap,
        "verification_plan",
        "| REQ-MEM-001 | inspection |",
        "| REQ-MEM-001, REQ-PROC-001, REQ-SW-001, REQ-DBG-001 | inspection |",
    )
    report = allocation.build(carried.files, carried.layout)
    carried = checks.with_files(carried, {carried.layout.allocation: allocation.render(report)})
    ok, detail = check("allocation_complete", carried)
    assert ok, detail
    assert ("warning" in detail) is bool(report.unallocated_other)


# ---------------------------------------------------------------- G4: micro-architecture


def test_every_block_has_sub_blocks_and_ports(snap):
    cut = drop_lines(snap, "microarch_spec", "| BLK-softmax |")
    failing("microarch_valid", cut, "BLK-softmax has no sub-block row", "BLK-softmax has no port")


def test_sub_blocks_and_ports_use_known_clocks_domains_and_blocks(snap):
    bad = edit(
        snap,
        "microarch_spec",
        "| core_clk | PD_CORE | REQ-PERF-001 |",
        "| fast_clk | PD_X | REQ-PERF-001 |",
    )
    bad = edit(
        bad,
        "microarch_spec",
        "| valid/ready | core_clk | BLK-sram.rd_data | Activations |",
        "| valid/ready | fast_clk | BLK-sram.rd_data | Activations |",
    )
    bad = edit(bad, "microarch_spec", "| BLK-sram | banks |", "| BLK-dma | banks |")
    failing(
        "microarch_valid",
        bad,
        "BLK-mac-array PE grid: clock fast_clk is not in the Clock table",
        "BLK-mac-array PE grid: domain PD_X is not in the Power-domain table",
    )
    ports = edit(
        snap,
        "microarch_spec",
        "| valid/ready | core_clk | BLK-sram.rd_data | Activations |",
        "| valid/ready | fast_clk | BLK-sram.rd_data | Activations |",
    )
    failing(
        "microarch_valid", ports, "BLK-mac-array.act_in: clock fast_clk is not in the Clock table"
    )
    stray = edit(snap, "microarch_spec", "| BLK-sram | banks |", "| BLK-dma | banks |")
    failing("microarch_valid", stray, "BLK-sram has no sub-block row", "undefined blocks: BLK-dma")


CMD_IN = "| BLK-mac-array | cmd_in | in | 64 | AXI | core_clk | BLK-host-if.cmd_out |"
CMD_OUT = "| BLK-host-if | cmd_out | out | 64 | AXI | core_clk | BLK-mac-array.cmd_in |"


def test_every_inter_block_port_has_a_counterpart(snap):
    stray = edit(snap, "microarch_spec", CMD_IN, CMD_IN.replace("host-if.cmd_out", "host-if.cmd"))
    failing(
        "microarch_valid",
        stray,
        "BLK-mac-array.cmd_in: counterpart BLK-host-if.cmd is not in the Port table",
        "BLK-host-if.cmd_out: BLK-mac-array.cmd_in does not name BLK-host-if.cmd_out as its Peer",
    )
    pin = edit(snap, "microarch_spec", CMD_OUT, CMD_OUT.replace("BLK-mac-array.cmd_in", "external"))
    failing(
        "microarch_valid",
        pin,
        "BLK-mac-array.cmd_in: BLK-host-if.cmd_out does not name BLK-mac-array.cmd_in as its Peer",
    )


def test_connected_ports_agree_in_width_and_direction(snap):
    narrow = edit(snap, "microarch_spec", CMD_IN, CMD_IN.replace("| 64 |", "| 32 |"))
    failing(
        "microarch_valid",
        narrow,
        "BLK-mac-array.cmd_in is 32 bits wide but BLK-host-if.cmd_out is 64 bits",
    )
    # BLK-sram.rd_data (256) feeds two 128-bit inputs: a concatenation; 192 is neither.
    odd = edit(snap, "microarch_spec", "| rd_data | out | 256 |", "| rd_data | out | 192 |")
    failing(
        "microarch_valid",
        odd,
        "BLK-mac-array.act_in is 128 bits wide but BLK-sram.rd_data is 192 bits",
    )
    # A broadcast: every counterpart as wide as the port.
    shared = edit(snap, "microarch_spec", "| rd_data | out | 256 |", "| rd_data | out | 128 |")
    assert check("microarch_valid", shared)[0]
    both_out = edit(snap, "microarch_spec", CMD_IN, CMD_IN.replace("| in |", "| out |"))
    failing(
        "microarch_valid",
        both_out,
        "BLK-mac-array.cmd_in (out) cannot connect to BLK-host-if.cmd_out (out)",
    )
    bus = edit(snap, "microarch_spec", CMD_IN, CMD_IN.replace("| in |", "| inout |"))
    bus = edit(bus, "microarch_spec", CMD_OUT, CMD_OUT.replace("| out |", "| inout |"))
    assert check("microarch_valid", bus)[0]


CMD_OUT = "| BLK-host-if | cmd_out | out | 64 | AXI | core_clk | BLK-mac-array.cmd_in |"
CMD_IN = "| BLK-mac-array | cmd_in | in | 64 | AXI | core_clk | BLK-host-if.cmd_out |"


def test_a_bus_port_is_one_row_in_its_request_direction(snap):
    # cmd_out (manager, out) and cmd_in (subordinate, in) are one AXI bus: the response
    # runs back on the same pair, so the pair's direction and width cover it.
    assert check("microarch_valid", snap)[0]
    both_managers = edit(snap, "microarch_spec", CMD_IN, CMD_IN.replace("| in |", "| out |"))
    failing("microarch_valid", both_managers, "cannot connect to")
    narrow = edit(snap, "microarch_spec", CMD_IN, CMD_IN.replace("| 64 |", "| 32 |"))
    failing("microarch_valid", narrow, "cmd_in is 32 bits wide but BLK-host-if.cmd_out is 64 bits")
    # A response narrower than the request is its own port pair, checked the same way.
    rows = (
        "| BLK-mac-array | cmd_rsp | out | 32 | AXI | core_clk | BLK-host-if.cmd_rsp | Response |\n"
        "| BLK-host-if | cmd_rsp | in | 64 | AXI | core_clk | BLK-mac-array.cmd_rsp | Response |\n"
    )
    response = edit(snap, "microarch_spec", CMD_OUT, rows + CMD_OUT)
    failing("microarch_valid", response, "BLK-mac-array.cmd_rsp is 32 bits wide")
    matched = edit(snap, "microarch_spec", CMD_OUT, rows.replace("| 64 |", "| 32 |") + CMD_OUT)
    assert check("microarch_valid", matched)[0]


def test_the_micro_architecture_and_register_map_are_signed_off(snap):
    unsigned = drop_lines(snap, "microarch_spec", "| chief-architect |")
    rel = path(snap, "microarch_spec")
    failing(
        "microarch_valid",
        unsigned,
        f"{rel} has no dated sign-off by chief-architect (micro-architecture), "
        "chief-architect (ports)",
    )
    partial = edit(
        snap,
        "microarch_spec",
        "| rtl-designer | micro-architecture, ports |",
        "| rtl-designer | micro-architecture |",
    )
    failing("microarch_valid", partial, "sign-off by rtl-designer (ports)")
    registers = drop_lines(snap, "register_map", "| compiler-engineer |")
    failing(
        "regmap_valid",
        registers,
        f"{path(snap, 'register_map')} has no dated sign-off by compiler-engineer (registers)",
    )


def test_s4_and_s5_review_scopes_do_not_replace_the_g4_sign_offs(snap):
    review = "| chief-architect | architecture, isa, clocks, pd | 2026-12-17 | Reviewed |"
    signoff = phase2kit.table("signoff", []).splitlines()
    record = "\n".join([*signoff, review]) + "\n"
    # A review record in an S4 document validates and changes no G3 check.
    reviewed = edit(
        snap, "arch_spec", "The selected design point", record + "\nThe selected design point"
    )
    assert check("arch_spec_valid", reviewed)[0]
    # The G4 requirements stay micro-architecture, ports and registers.
    other = edit(
        snap,
        "microarch_spec",
        "| chief-architect | micro-architecture, ports |",
        "| chief-architect | architecture, clocks |",
    )
    failing("microarch_valid", other, "sign-off by chief-architect (micro-architecture)")


def test_connected_ports_on_different_clocks_need_a_cdc_row(snap):
    slow = edit(snap, "microarch_spec", CMD_OUT, CMD_OUT.replace("core_clk", "pcie_clk"))
    # The ports are an AXI bus: its response has a row of its own (0.7.0).
    slow = edit(
        slow,
        "clock_reset",
        "| pcie_clk | core_clk | cmd |",
        "| core_clk | pcie_clk | rsp | async-fifo | BLK-mac-array |\n| pcie_clk | core_clk | cmd |",
    )
    ok, detail = check("clocks_valid", slow)
    assert ok, detail
    gap = drop_lines(slow, "clock_reset", "| pcie_clk | core_clk | cmd |")
    failing(
        "clocks_valid",
        gap,
        "BLK-host-if.cmd_out on pcie_clk drives BLK-mac-array.cmd_in on core_clk without a CDC "
        "row from pcie_clk to core_clk in BLK-host-if or BLK-mac-array",
    )
    backwards = edit(
        slow, "clock_reset", "| pcie_clk | core_clk | cmd |", "| core_clk | pcie_clk | cmd |"
    )
    failing("clocks_valid", backwards, "without a CDC row from pcie_clk to core_clk")
    # Two inout ports may be synchronised in either direction (a pad, a two-wire bus)...
    out = CMD_OUT.replace("core_clk", "pcie_clk")
    pads = edit(backwards, "microarch_spec", CMD_IN, CMD_IN.replace("| in |", "| inout |"))
    pads = edit(pads, "microarch_spec", out, out.replace("| out |", "| inout |"))
    pads = edit(pads, "microarch_spec", "| AXI | core_clk |", "| pads | core_clk |")
    pads = edit(pads, "microarch_spec", "| AXI | pcie_clk |", "| pads | pcie_clk |")
    assert check("clocks_valid", pads)[0]
    # ... but a memory-mapped bus needs both of its directions.
    bus = edit(backwards, "microarch_spec", CMD_IN, CMD_IN.replace("| in |", "| inout |"))
    bus = edit(bus, "microarch_spec", out, out.replace("| out |", "| inout |"))
    failing("clocks_valid", bus, "return path", "from pcie_clk to core_clk")
    loose = edit(gap, "microarch_spec", CMD_IN, CMD_IN.replace("core_clk", "async"))
    detail = check("clocks_valid", loose)[1]
    assert "drives" not in detail
    # A counterpart missing from the Port table is microarch_valid's finding.
    out = CMD_OUT.replace("core_clk", "pcie_clk")
    stray = edit(gap, "microarch_spec", out, out.replace("cmd_in", "cmd"))
    stray = edit(stray, "microarch_spec", CMD_IN, CMD_IN.replace("cmd_out", "cmd"))
    assert "drives" not in check("clocks_valid", stray)[1]


def test_registers_belong_to_defined_blocks(snap):
    bad = edit(snap, "register_map", "| BLK-mac-array | CFG |", "| BLK-dma | CFG |")
    failing("regmap_valid", bad, "registers of undefined blocks: BLK-dma")


def test_clock_and_reset_references(snap):
    bad = edit(snap, "clock_reset", "| pad | core_clk |", "| pad | fast_clk |")
    failing("clocks_valid", bad, "reset rst_n: clock fast_clk is not in the Clock table")
    cdc = edit(snap, "clock_reset", "| pcie_clk | core_clk | cmd |", "| usb_clk | core_clk | cmd |")
    failing("clocks_valid", cdc, "CDC cmd: usb_clk is not in the Clock table")
    blocks = edit(
        snap,
        "clock_reset",
        "| PCIe refclk | 250 | BLK-host-if |",
        "| PCIe refclk | 250 | BLK-dma |",
    )
    failing("clocks_valid", blocks, "undefined blocks: BLK-dma")


def test_an_asynchronous_pin_input_is_listed_as_a_crossing(snap):
    # The wake pin (Clock async) is synchronised into core_clk in BLK-host-if.
    row = "| async | core_clk | wake | 2-flop | BLK-host-if |\n"
    pinned = edit(
        snap, "clock_reset", "| pcie_clk | core_clk | cmd |", row + "| pcie_clk | core_clk | cmd |"
    )
    ok, detail = check("clocks_valid", pinned)
    assert ok and detail.endswith("3 crossings cover every port and asynchronous input"), detail
    # The To clock is still a clock of the Clock table.
    into = edit(pinned, "clock_reset", "| async | core_clk | wake |", "| async | fast_clk | wake |")
    failing("clocks_valid", into, "CDC wake: fast_clk is not in the Clock table")
    failing(
        "clocks_valid",
        edit(pinned, "clock_reset", "| core_clk | wake |", "| async | wake |"),
        "cdc",
    )


def test_ports_on_a_foreign_clock_need_a_cdc_row(snap):
    gap = drop_lines(snap, "clock_reset", "| pcie_clk | core_clk | cmd |")
    failing(
        "clocks_valid",
        gap,
        "BLK-host-if.cmd_out on core_clk crosses from pcie_clk without a CDC row",
    )
    # A block without sub-blocks has no clock of its own: its ports are not checked.
    lone = drop_lines(snap, "microarch_spec", "| BLK-host-if | PCIe EP |")
    assert check("clocks_valid", drop_lines(lone, "clock_reset", "| pcie_clk | core_clk |"))[0]


# ---------------------------------------------------------------- G4: power intent


def test_upf_commands_join_continuations_and_skip_comments():
    text = "# c\ncreate_power_domain PD \\\n  -elements {a}\r\n\nset_isolation iso\n"
    assert checks.upf_commands(text) == (
        ("create_power_domain", "PD", "-elements", "{a}"),
        ("set_isolation", "iso"),
    )
    assert checks._domain_of(("set_isolation", "iso", "-domain")) is None
    assert checks._domain_of(("set_retention", "r", "-domain", "PD")) == "PD"


def test_power_domains_match_states_and_the_upf(snap):
    states = edit(snap, "power_intent", "| Active, Idle | Yes |", "| Active, Turbo | Yes |")
    failing("power_intent_valid", states, "PD_CORE: states not in the power-state table: Turbo")
    upf = path(snap, "upf")
    stripped = "\n".join(
        line
        for line in snap.files[upf].splitlines()
        if not line.startswith(("create_power_domain PD_AON", "set_isolation", "set_retention"))
    )
    detail = failing(
        "power_intent_valid",
        checks.with_files(snap, {upf: stripped}),
        f"PD_AON: no create_power_domain PD_AON in {upf}",
        f"PD_CORE is switchable but {upf} has no set_isolation -domain PD_CORE",
    )
    assert "set_retention" not in detail  # PD_CORE retains nothing (Retention none)
    blocks = edit(snap, "power_intent", "| BLK-host-if | — |", "| BLK-dma | — |")
    failing("power_intent_valid", blocks, "undefined blocks: BLK-dma")


def test_a_partition_function_runs_on_a_powered_block(snap):
    retained = edit(
        snap, "arch_spec", "| BLK-mac-array | Active |", "| BLK-mac-array | Active, Retention |"
    )
    failing(
        "power_intent_valid",
        retained,
        "'GEMM' runs on BLK-mac-array in Retention, but PD_CORE is not powered in Retention",
    )
    # Host functions and functions on a block that is in no domain are not judged here.
    hosted = edit(snap, "arch_spec", "| Host | — | — |", "| Host | — | Off |")
    assert check("power_intent_valid", hosted)[0]


def test_a_block_sits_in_exactly_one_power_domain(snap):
    split = edit(
        snap,
        "power_intent",
        "| BLK-sram | REQ-PWR-002 |",
        "| BLK-sram, BLK-mac-array | REQ-PWR-002 |",
    )
    failing(
        "power_intent_valid",
        split,
        "BLK-mac-array is split across power domains PD_CORE, PD_MEM: give each domain its "
        "own block",
    )
    moved = edit(snap, "power_intent", "| BLK-host-if | — |", "| BLK-softmax | — |")
    failing(
        "power_intent_valid",
        moved,
        "BLK-softmax is split across power domains PD_CORE, PD_AON",
        "BLK-host-if is in no power domain",
    )
    sub = edit(snap, "microarch_spec", "| core_clk | PD_MEM |", "| core_clk | PD_CORE |")
    failing(
        "power_intent_valid",
        sub,
        "BLK-sram sub-block 'banks' is in PD_CORE, but the Power-domain table puts BLK-sram "
        "in PD_MEM",
    )
    # A sub-block in an unknown domain is microarch_valid's finding, not a split.
    unknown = edit(snap, "microarch_spec", "| core_clk | PD_MEM |", "| core_clk | PD_X |")
    assert check("power_intent_valid", unknown)[0]
    without = checks.with_files(snap, {path(snap, "microarch_spec"): None})
    assert check("power_intent_valid", without)[0]


PILOT_TABLE = (
    "\n## 4. Pilot die\n\n"
    "| Pilot domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention "
    "| Blocks | Req |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
    "| PD_PILOT | VDD_P | 1.8 | Active | No | — | — | BLK-mac-array | — |\n"
)
PILOT_SUB = "| BLK-mac-array | pilot tile | 4x4 slice | core_clk | PD_PILOT | — |"


def with_pilot_die(snap, table=PILOT_TABLE, sub=PILOT_SUB):
    """Add a pilot-die power table and a pilot sub-block of BLK-mac-array."""
    rel = path(snap, "power_intent")
    piloted = checks.with_files(
        snap, {rel: snap.files[rel].replace("\n## Revision", table + "\n## Revision")}
    )
    return edit(
        piloted, "microarch_spec", "| BLK-softmax | exp LUT |", sub + "\n| BLK-softmax | exp LUT |"
    )


def test_a_pilot_die_table_places_pilot_sub_blocks(snap):
    piloted = with_pilot_die(snap)
    for cid in ("power_intent_valid", "microarch_valid"):
        ok, detail = check(cid, piloted)
        assert ok, (cid, detail)
    twice = with_pilot_die(
        snap,
        table=PILOT_TABLE
        + "| PD_PILOT2 | VDD_P | 1.8 | Active | No | — | — | BLK-mac-array | — |\n",
    )
    failing(
        "power_intent_valid",
        twice,
        "BLK-mac-array is split across power domains PD_PILOT, PD_PILOT2",
    )
    turbo = with_pilot_die(snap, table=PILOT_TABLE.replace("| 1.8 | Active |", "| 1.8 | Turbo |"))
    failing(
        "power_intent_valid",
        turbo,
        "PD_PILOT: states not in the power-state table: Turbo",
    )
    stray = with_pilot_die(
        snap, table=PILOT_TABLE.replace("| BLK-mac-array | — |", "| BLK-dma | — |")
    )
    failing(
        "power_intent_valid",
        stray,
        "undefined blocks: BLK-dma",
        "BLK-mac-array sub-block 'pilot tile' is in PD_PILOT, but the pilot-die table does not "
        "place BLK-mac-array",
    )


def test_a_function_runs_where_its_die_powers_its_block(snap):
    # PD_PILOT knows no Retention state, so only the production domain is judged there.
    retained = edit(
        with_pilot_die(snap),
        "arch_spec",
        "| BLK-mac-array | Active |",
        "| BLK-mac-array | Active, Idle |",
    )
    assert check("power_intent_valid", retained)[0]
    # No domain of the block is powered in Off: every one of them is reported.
    off = edit(
        with_pilot_die(snap), "arch_spec", "| BLK-mac-array | Active |", "| BLK-mac-array | Off |"
    )
    failing(
        "power_intent_valid",
        off,
        "'GEMM' runs on BLK-mac-array in Off, but PD_CORE is not powered in Off",
        "'GEMM' runs on BLK-mac-array in Off, but PD_PILOT is not powered in Off",
    )


def test_a_no_isolation_strategy_does_not_isolate_a_switchable_domain(snap):
    upf = path(snap, "upf")
    exception = "set_isolation iso_core -domain PD_CORE -clamp_value 0"
    only = snap.files[upf].replace(
        exception, "set_isolation iso_pins -domain PD_CORE -no_isolation"
    )
    failing(
        "power_intent_valid",
        checks.with_files(snap, {upf: only}),
        f"PD_CORE is switchable but {upf} has no set_isolation -domain PD_CORE",
    )
    both = snap.files[upf].replace(
        exception, exception + "\nset_isolation iso_pins -domain PD_CORE -no_isolation"
    )
    assert check("power_intent_valid", checks.with_files(snap, {upf: both}))[0]


def test_only_a_domain_that_retains_state_needs_a_retention_strategy(snap):
    upf = path(snap, "upf")
    text = snap.files[upf].replace("set_retention ret_core -domain PD_CORE\n", "")
    no_strategy = checks.with_files(snap, {upf: text})
    assert check("power_intent_valid", no_strategy)[0]
    for retention in ("None (state reloaded by firmware)", "none"):
        reason = edit(
            no_strategy, "power_intent", "| clamp 0 | none |", f"| clamp 0 | {retention} |"
        )
        assert check("power_intent_valid", reason)[0], retention
    retains = edit(no_strategy, "power_intent", "| clamp 0 | none |", "| clamp 0 | SRAM bank 0 |")
    failing(
        "power_intent_valid",
        retains,
        f"PD_CORE is switchable but {upf} has no set_retention -domain PD_CORE",
    )
    nonesuch = edit(no_strategy, "power_intent", "| clamp 0 | none |", "| clamp 0 | nonessential |")
    failing("power_intent_valid", nonesuch, "set_retention -domain PD_CORE")


@pytest.mark.parametrize(
    "retention",
    ["sram: 64 KiB bank in its retention mode", "SRAM: bank 0", "  sram : bank 0 and 1"],
)
def test_an_sram_retention_mode_needs_no_retention_strategy(snap, retention):
    upf = path(snap, "upf")
    text = snap.files[upf].replace("set_retention ret_core -domain PD_CORE\n", "")
    no_strategy = checks.with_files(snap, {upf: text})
    sram = edit(no_strategy, "power_intent", "| clamp 0 | none |", f"| clamp 0 | {retention} |")
    ok, detail = check("power_intent_valid", sram)
    assert ok, detail


@pytest.mark.parametrize(
    ("cell", "flops"),
    [
        ("none", False),
        ("None (state reloaded by firmware)", False),
        ("sram: bank 0 in retention", False),
        ("SRAM : bank 0", False),
        ("SRAM bank 0", True),
        ("sramless flops: CSR file", True),
        ("CSR file and DMA pointers", True),
        ("nonessential", True),
    ],
)
def test_which_retention_cells_need_a_retention_strategy(cell, flops):
    assert checks.needs_retention_strategy(cell) is flops


# ---------------------------------------------------------------- G4: block budget


def test_block_budget_roots_tie_to_the_s3_budget(snap):
    renamed = edit(snap, "block_budget", "Pilot tile", "Die tile", count=-1)
    failing(
        "block_budget_valid",
        renamed,
        "root 'Die tile' (Area (pilot)) is not a row of the S3 PPA budget",
    )
    units = edit(snap, "block_budget", "| mm2 |", "| um2 |", count=-1)
    failing("block_budget_valid", units, "root 'Pilot tile' (Area (pilot)): unit um2 differs")
    over = edit(
        snap,
        "block_budget",
        "| Pilot tile | Area (pilot) | 1.5 |",
        "| Pilot tile | Area (pilot) | 1.6 |",
    )
    failing(
        "block_budget_valid", over, "root 'Pilot tile' (Area (pilot)) 1.6 exceeds the S3 budget 1.5"
    )


def test_every_block_has_an_area_row(snap):
    cut = drop_lines(snap, "block_budget", "| BLK-host-if |")
    failing(
        "block_budget_valid",
        cut,
        "blocks without an 'Area (pilot)' or 'Area (production)' row: BLK-host-if",
    )
    assert check("block_budget_valid", state(snap, pilot="none"))[0]


def test_a_production_area_row_is_enough_in_a_shuttle_project(snap):
    root = "| NPU die | Area (production) | 30 | mm2 | 10% | — | REQ-PROC-001 |"
    s3 = snap.files[phase2kit.PPA].replace(phase2kit.AREA_ROOT, phase2kit.AREA_ROOT + "\n" + root)
    moved = edit(
        checks.with_files(snap, {phase2kit.PPA: s3}),
        "block_budget",
        "| BLK-host-if | Area (pilot) | 0.2 | mm2 | — | Pilot tile |",
        "| BLK-host-if | Area (production) | 0.2 | mm2 | — | NPU die |",
    )
    moved = edit(moved, "block_budget", "| Pilot tile |", root + "\n| Pilot tile |")
    # A production-only block has no pilot leaf, so no pilot cell count either.
    moved = drop_lines(moved, "block_budget", "| BLK-host-if | 1000 |")
    ok, detail = check("block_budget_valid", moved)
    assert ok, detail


POWER_TREE = (
    "| NPU chip | Typical decode power (production) | 2.5 | W | 10% | — | REQ-PWR-001 |\n"
    "| BLK-mac-array | Typical decode power (production) | 1.0 | W | — | NPU chip | REQ-PWR-001 |\n"
    "| BLK-sram | Typical decode power (production) | 0.3 | W | — | NPU chip | REQ-PWR-001 |\n"
    "| off-chip: LPDDR4X devices | Typical decode power (production) | 0.5 | W | — | NPU chip "
    "| REQ-PWR-001 |\n"
    "| off-chip: regulator losses | Typical decode power (production) | 0.2 | W | — | NPU chip "
    "| REQ-PWR-001 |\n"
)


def with_power_tree(snap, tree=POWER_TREE):
    """Replace the kit's decode-power tree under the S3 'NPU chip' root with another."""
    rel = path(snap, "block_budget")
    lines = snap.files[rel].splitlines(keepends=True)
    kept = [line for line in lines if "Typical decode power" not in line]
    assert len(kept) < len(lines)
    bare = checks.with_files(snap, {rel: "".join(kept)})
    return edit(bare, "block_budget", "| Pilot tile |", tree + "| Pilot tile |")


def test_off_chip_leaves_sum_into_their_root(snap):
    ok, detail = check("block_budget_valid", with_power_tree(snap))
    assert ok, detail
    bare = with_power_tree(snap, POWER_TREE.replace("off-chip: regulator losses", "off-chip"))
    assert check("block_budget_valid", bare)[0]
    heavy = with_power_tree(snap, POWER_TREE.replace("| 0.5 | W |", "| 1.0 | W |"))
    failing(
        "block_budget_valid", heavy, "children of 'NPU chip' (Typical decode power (production))"
    )
    # Every block still needs its area row; an off-chip row is not a block.
    cut = drop_lines(with_power_tree(snap), "block_budget", "| BLK-host-if |")
    failing("block_budget_valid", cut, "without an 'Area (pilot)' or 'Area (production)' row")


@pytest.mark.parametrize("name", ["IO ring", "BLK-dsp", "offchip DRAM", "off-chip:"])
def test_a_budget_child_names_a_block_or_an_off_chip_item(snap, name):
    odd = with_power_tree(snap, POWER_TREE.replace("off-chip: regulator losses", name))
    failing(
        "block_budget_valid",
        odd,
        "rows that name neither a block of the Block table nor an off-chip item "
        f"('off-chip: <what>'): {name}",
    )


def test_off_chip_area_is_not_placed_on_the_die(snap):
    tight = edit(snap, "pd_plan", "| Die area | 2.5 |", "| Die area | 2.2 |")
    assert check("pd_plan_valid", tight)[0]  # 1.3 mm2 of blocks in 2.2 x 60 % = 1.32 mm2
    pads = (
        "| off-chip: bond keep-out | Area (pilot) | 0.05 | mm2 | — | Pilot tile | REQ-PROC-001 |\n"
    )
    padded = edit(tight, "block_budget", "| BLK-mac-array |", pads + "| BLK-mac-array |")
    assert check("block_budget_valid", padded)[0]
    ok, detail = check("pd_plan_valid", padded)
    assert ok, detail
    softmax = "| BLK-softmax | Area (pilot) | 0.1 |"
    larger = edit(tight, "block_budget", softmax, softmax.replace("0.1", "0.15"))
    failing("pd_plan_valid", larger, "block areas sum to 1.35 mm2 > die 2.2 mm2 x 60 % = 1.32 mm2")


# ---------------------------------------------------------------- G4: verification, DFT, PD


def test_verification_plan_coverage(snap):
    cut = drop_lines(snap, "verification_plan", "| VP-005 |")
    failing(
        "verification_planned",
        cut,
        "testable Must requirements without a VP row: REQ-IF-001",
        "blocks without a VP row: BLK-host-if",
    )
    stray = edit(
        snap,
        "verification_plan",
        "| BLK-sram | REQ-MEM-001 |",
        "| BLK-dma | REQ-MEM-001, REQ-MEM-404 |",
    )
    failing(
        "verification_planned",
        stray,
        "undefined blocks: BLK-dma",
        "requirements not in the SRS: REQ-MEM-404",
    )


def test_inspection_and_demonstration_musts_need_a_vp_row(snap):
    cut = drop_lines(snap, "verification_plan", "| VP-006 |")
    failing(
        "verification_planned",
        cut,
        "testable Must requirements without a VP row: REQ-PROC-001",
    )
    srs_cell = "| pass: shuttle accepts the GDS | Inspection |"
    for method in ("Demonstration", "Test", "Simulation"):
        changed = edit(cut, "srs", srs_cell, srs_cell.replace("Inspection", method))
        failing("verification_planned", changed, "REQ-PROC-001")
    analysed = edit(cut, "srs", srs_cell, srs_cell.replace("Inspection", "Analysis"))
    failing(
        "verification_planned",
        analysed,
        "Must requirements verified by Analysis without an analysis VP row: REQ-PROC-001",
    )
    row = "| VP-009 | Process | BLK-mac-array | REQ-PROC-001 | analysis | pass: DRC clean | S13 |"
    reviewed = edit(analysed, "verification_plan", "| VP-007 |", row + "\n| VP-007 |")
    assert check("verification_planned", reviewed)[0]


def test_an_analysis_must_needs_an_analysis_method_vp_row(snap):
    # VP-007 carries the kit's three Analysis Musts; as a simulation it no longer does.
    simulated = edit(
        snap, "verification_plan", "| analysis | pass: STA", "| simulation | pass: STA"
    )
    failing(
        "verification_planned",
        simulated,
        "Must requirements verified by Analysis without an analysis VP row: "
        "REQ-PERF-002, REQ-CLK-001, REQ-MEM-002",
    )


def test_dft_plan_for_a_shuttle_pilot(snap):
    no_jtag = drop_lines(snap, "dft_plan", "| JTAG |")
    failing("dft_plan_valid", no_jtag, "a open-shuttle pilot needs a JTAG row")
    assert check("dft_plan_valid", state(no_jtag, pilot="production"))[0]
    stray = edit(snap, "dft_plan", "| BLK-host-if | REQ-DBG-001 |", "| BLK-dma | REQ-DBG-001 |")
    failing("dft_plan_valid", stray, "undefined blocks: BLK-dma")
    deferred = edit(
        snap,
        "dft_plan",
        "| JTAG | IEEE 1149.1 TAP | pass: IDCODE reads back |",
        "| JTAG | Deferred to the production die (no TAP pins on the tile) | n/a |",
    )
    assert check("dft_plan_valid", deferred)[0]
    vague = edit(snap, "dft_plan", "| pass: IDCODE reads back |", "| n/a |")
    failing("dft_plan_valid", vague, "[measurable]")
    assert check("dft_plan_valid", checks.with_files(stray, {path(snap, "arch_spec"): None}))[0]


def test_pd_plan_items(snap):
    failing("pd_plan_valid", drop_lines(snap, "pd_plan", "| Clock |"), "no 'Clock' row")
    unit = edit(snap, "pd_plan", "| 60 | % |", "| 60 | pct |")
    failing("pd_plan_valid", unit, "'Utilisation' must be a number in %")


def test_pd_plan_die_holds_the_block_areas(snap):
    small = edit(snap, "pd_plan", "| Die area | 2.5 |", "| Die area | 2 |")
    failing("pd_plan_valid", small, "block areas sum to 1.3 mm2 > die 2 mm2 x 60 % = 1.2 mm2")
    fixed = state(snap, tile={"mode": "fixed", "area_mm2": 2.0})
    failing("pd_plan_valid", fixed, "die area 2.5 mm2 exceeds the fixed tile's 2 mm2")
    shuttle = state(snap, tile={"mode": "fixed", "tiles": "1x1"})
    failing("pd_plan_valid", shuttle, "exceeds the fixed tile's 0.03132 mm2")
    unknown = state(snap, tile={"mode": "fixed", "tiles": "9x9"})
    assert check("pd_plan_valid", unknown)[0]


PRODUCTION_BUDGET = (
    "| NPU die | Area (production) | 30 | mm2 | 10% | — | REQ-PROC-001 |\n"
    "| BLK-mac-array | Area (production) | 12 | mm2 | — | NPU die | REQ-PROC-001 |\n"
    "| BLK-sram | Area (production) | 6 | mm2 | — | NPU die | REQ-PROC-001 |\n"
)
PRODUCTION_PD = (
    "| Die area (production) | 25 | mm2 | [A3] |\n| Utilisation (production) | 80 | % | [A3] |\n"
)


def with_production_area(snap, pd=PRODUCTION_PD):
    """Add production area rows to the S3 budget, the block budget and the PD plan."""
    s3 = with_die_root(snap)
    budget = edit(s3, "block_budget", "| Pilot tile |", PRODUCTION_BUDGET + "| Pilot tile |")
    return edit(budget, "pd_plan", "| Clock |", pd + "| Clock |") if pd else budget


def test_the_production_die_fits_its_blocks_and_the_frozen_die_area(snap):
    fitted = with_production_area(snap)
    ok, detail = check("pd_plan_valid", fitted)
    assert ok, detail
    assert detail == "die 2.5 mm2 holds the block areas; production die 25 mm2 holds its blocks"
    missing = with_production_area(snap, pd="")
    failing(
        "pd_plan_valid",
        missing,
        "no 'Die area (production)' row",
        "no 'Utilisation (production)' row",
    )
    crowded = with_production_area(snap, pd=PRODUCTION_PD.replace("| 80 |", "| 70 |"))
    failing(
        "pd_plan_valid",
        crowded,
        "production block areas sum to 18 mm2 > production die 25 mm2 x 70 % = 17.5 mm2",
    )
    large = with_production_area(snap, pd=PRODUCTION_PD.replace("| 25 |", "| 31 |"))
    failing(
        "pd_plan_valid",
        large,
        "production die area 31 mm2 exceeds the S3 'Area (production)' budget 30 mm2 (NPU die)",
    )
    worded = with_production_area(snap, pd=PRODUCTION_PD.replace("| 80 | % |", "| 80 | pct |"))
    failing("pd_plan_valid", worded, "'Utilisation (production)' must be a number in %")


def test_pd_items_match_exactly_whatever_their_order(snap):
    # An unmarked production row first: matched by substring it would be the pilot die.
    unmarked = "| Production die area | 25 | mm2 | [A3] |\n| Pilot clock note | 1 | MHz | [A3] |\n"
    first = edit(snap, "pd_plan", "| Die area | 2.5 |", unmarked + "| Die area | 2.5 |")
    ok, detail = check("pd_plan_valid", first)
    assert ok and detail.startswith("die 2.5 mm2 holds"), detail
    # Case and spacing aside, the Item is the name.
    spaced = edit(snap, "pd_plan", "| Die area | 2.5 |", "|  DIE   area | 2.5 |")
    spaced = edit(spaced, "pd_plan", "| Utilisation |", "| utilization |")
    assert check("pd_plan_valid", spaced)[0]
    # A suffixed or reworded item is not the required one.
    pilot = edit(snap, "pd_plan", "| Die area | 2.5 |", "| Die area (pilot) | 2.5 |")
    failing("pd_plan_valid", pilot, "no 'Die area' row")
    # Two rows of one required item are ambiguous.
    twice = edit(snap, "pd_plan", "| Clock |", "| clock | 500 | MHz | [A1] |\n| Clock |")
    failing("pd_plan_valid", twice, "2 'Clock' rows; keep one")
    both = edit(
        snap, "pd_plan", "| Utilisation |", "| Utilization | 50 | % | [A1] |\n| Utilisation |"
    )
    failing("pd_plan_valid", both, "2 'Utilisation' rows; keep one")


def test_production_pd_items_match_exactly(snap):
    twice = with_production_area(
        snap, pd=PRODUCTION_PD + "| die area (Production) | 26 | mm2 | [A3] |\n"
    )
    failing("pd_plan_valid", twice, "2 'Die area (production)' rows; keep one")
    reworded = with_production_area(
        snap, pd=PRODUCTION_PD.replace("Die area (production)", "Production die area")
    )
    failing("pd_plan_valid", reworded, "no 'Die area (production)' row")
    # Without a shuttle the required rows name the production die, marked or not.
    marked = edit(
        state(with_die_root(snap), pilot="none"),
        "pd_plan",
        "| Die area | 2.5 |",
        "| Die area (production) | 2.5 |",
    )
    assert check("pd_plan_valid", marked)[0]
    both = edit(marked, "pd_plan", "| Clock |", "| Die area | 2.5 | mm2 | [A1] |\n| Clock |")
    failing("pd_plan_valid", both, "2 'Die area' rows; keep one")


def test_without_a_shuttle_the_pd_die_is_the_production_die(snap):
    production = state(with_die_root(snap), pilot="none")
    assert check("pd_plan_valid", production)[0]
    large = edit(production, "pd_plan", "| Die area | 2.5 |", "| Die area | 32 |")
    failing("pd_plan_valid", large, "production die area 32 mm2 exceeds the S3 'Area (production)'")
    s3 = production.files[phase2kit.PPA].replace("| 30 | mm2 | 10% |", "| 30 | cm2 | 10% |")
    unknown_unit = checks.with_files(large, {phase2kit.PPA: s3})
    assert check("pd_plan_valid", unknown_unit)[0]


def test_area_units_convert_to_mm2(snap):
    budget = phase2kit.table(
        "budget",
        [
            ("Pilot tile", "Area (pilot)", "1.5", "mm2", "10%", "—", "REQ-PROC-001"),
            ("BLK-a", "Area (pilot)", "200000", "um2", "—", "Pilot tile", "REQ-PROC-001"),
            ("BLK-b", "Area (pilot)", "1", "cm2", "—", "Pilot tile", "REQ-PROC-001"),
        ],
    )
    assert checks._area_fit(snap, budget, 2.5, 60) == ["BLK-b: area unit 'cm2' is not mm2 or um2"]
    assert checks._area_mm2("2", "µm²") == pytest.approx(2e-6)
    assert checks._area_mm2("n/a", "mm2") is None
    assert checks._tile_limit("ihp-sg13g2", {"mode": "estimate"}) is None
    assert checks._tile_limit("ihp-sg13g2", "fixed") is None
