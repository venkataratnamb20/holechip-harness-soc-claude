"""Unit tests for the G3 and G4 checks (npu_harness.checks, Phase 2 contract §6).

Every check runs on a complete stage-2 project built by :mod:`tests.phase2kit`;
each failure branch is one edit of that project's snapshot.
"""

from __future__ import annotations

import json
from dataclasses import replace
from types import MappingProxyType

import pytest

from npu_harness import allocation, checks, gates, layout, runs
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
    "isa_valid",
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
    for gid in ("G3", "G4"):
        gate = gates.gate_by_id(defs, gid)
        found = gates.run_gate(gate, snapshot, None)
        assert gates.failing(found) == (), [(r.id, r.detail) for r in found]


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
    ("isa_valid", "isa"),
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
        "builtin",
        "1",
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


def test_kpis_cover_both_decoder_phases(snap):
    no_prefill = drop_lines(snap, "performance_model", "| KPI-03 |")
    failing("kpis_met", no_prefill, "no KPI row for the prefill phase")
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
    anchor = 'metric = "abs"\n'
    assert anchor in text
    within = text.replace(anchor, anchor + "sum_error = 0.01\nsum_tolerance = 0.03\n", 1)
    assert check("golden_model_verified", checks.with_files(snap, {MANIFEST: within}))[0]
    beyond = text.replace(anchor, anchor + "sum_error = 0.3\nsum_tolerance = 0.03\n", 1)
    failing(
        "golden_model_verified",
        checks.with_files(snap, {MANIFEST: beyond}),
        "row-sum error 0.3 exceeds tolerance 0.03",
    )


def test_input_paths_tolerate_a_broken_manifest():
    assert checks._input_paths({MANIFEST: "not [toml"}, layout.LAYOUTS[2]) == ()
    assert checks._input_paths({MANIFEST: "vector = 3\n"}, layout.LAYOUTS[2]) == ()


# ---------------------------------------------------------------- G3: ISA, spec, runs, allocation


def test_isa_blocks_are_defined(snap):
    bad = edit(snap, "isa", "| BLK-softmax |", "| BLK-dma |")
    failing("isa_valid", bad, "SOFTMAX: BLK-dma is not in the Block table")
    failing("arch_spec_valid", bad, f"{path(snap, 'isa')} cites undefined blocks: BLK-dma")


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
        "| valid/ready | core_clk | Activations |",
        "| valid/ready | fast_clk | Activations |",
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
        "| valid/ready | core_clk | Activations |",
        "| valid/ready | fast_clk | Activations |",
    )
    failing(
        "microarch_valid", ports, "BLK-mac-array.act_in: clock fast_clk is not in the Clock table"
    )
    stray = edit(snap, "microarch_spec", "| BLK-sram | banks |", "| BLK-dma | banks |")
    failing("microarch_valid", stray, "BLK-sram has no sub-block row", "undefined blocks: BLK-dma")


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
    ok, detail = check("block_budget_valid", moved)
    assert ok, detail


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
    assert check("verification_planned", analysed)[0]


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
