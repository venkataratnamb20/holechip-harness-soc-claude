"""Unit tests for gate definitions, gate runs and decisions (npu_harness.gates)."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from npu_harness import checks, gates
from npu_harness import state as st
from npu_harness.gates import CheckResult, GateDef, GateError
from tests.conftest import PLUGIN_ROOT as ROOT

NOW = "2026-12-14T10:00:00Z"


@pytest.fixture
def defs(plugin_root, tmp_path):
    return gates.read_gates(tmp_path, plugin_root)


def test_default_gates_load_in_order(defs):
    assert [g.id for g in defs] == [f"G{n}" for n in range(13)]
    g1 = gates.gate_by_id(defs, "G1")
    assert g1.closes == "S2" and g1.next_stage == "S3" and g1.mode == "auto"
    assert "mrd_differentiators" in g1.checks
    assert g1.freeze == ("docs/business/mrd.md",)
    assert gates.gate_by_id(defs, "G12").next_stage == ""
    assert gates.gate_by_id(defs, "G42") is None


def write_project_gates(tmp_path, text):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "gates.toml").write_text(text)


def test_project_override_may_only_tighten(plugin_root, tmp_path):
    write_project_gates(
        tmp_path,
        '[G1]\nmode = "approve"\nartifacts = ["docs/extra.md"]\n\n'
        '[G0]\nchecks = ["artifacts_exist"]\nmode = "review"\n\n'
        '[G2]\nchecks = []\nfreeze = []\nname = "Spec freeze (project)"\n\n'
        '[G6]\nchecks = ["artifacts_exist"]\n',
    )
    defs = gates.read_gates(tmp_path, plugin_root)
    g0, g1, g2, g6 = (gates.gate_by_id(defs, g) for g in ("G0", "G1", "G2", "G6"))
    assert g1.mode == "approve"
    assert g1.artifacts[-1] == "docs/extra.md" and len(g1.artifacts) == 11
    assert g0.checks == ("artifacts_exist", "state_valid", "toolchain_lock", "docs_versioned")
    assert g0.mode == "review"
    assert "trace_complete" in g2.checks and g2.freeze == (
        "docs/requirements/**",
        "docs/business/**",
    )
    assert g2.name == "Spec freeze (project)"
    assert g6.checks == ("artifacts_exist",) and gates.is_built(g6)


def test_merge_keeps_invalid_project_values_for_the_parser():
    merged = gates.merge_gate_tables(
        {
            "G1": {
                "name": "n",
                "closes": "S2",
                "next_stage": "S3",
                "mode": "review",
                "checks": ["a"],
            }
        },
        {"G1": {"checks": "b", "mode": "lazy"}, "G13": {"name": "x"}, "G2": "oops"},
    )
    assert merged["G1"]["checks"] == "b" and merged["G1"]["mode"] == "lazy"
    assert merged["G13"] == {"name": "x"} and merged["G2"] == "oops"


@pytest.mark.parametrize("key", ["closes", "next_stage"])
def test_project_may_not_move_a_gate(plugin_root, tmp_path, key):
    write_project_gates(tmp_path, f'[G1]\n{key} = "S9"\n')
    with pytest.raises(GateError, match=f"may not change G1.{key}"):
        gates.read_gates(tmp_path, plugin_root)


def test_unknown_check_ids_fail_at_load(plugin_root, tmp_path):
    write_project_gates(tmp_path, '[G1]\nchecks = ["nonexistent_check"]\n')
    with pytest.raises(GateError, match="unknown check 'nonexistent_check'"):
        gates.read_gates(tmp_path, plugin_root)


def test_is_built(defs):
    assert gates.is_built(gates.gate_by_id(defs, "G2"))
    assert gates.is_built(gates.gate_by_id(defs, "G4"))
    assert gates.is_built(gates.gate_by_id(defs, "G5"))
    assert not gates.is_built(gates.gate_by_id(defs, "G6"))


def test_bad_project_override_raises(plugin_root, tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "gates.toml").write_text("[G1\n")
    with pytest.raises(GateError, match="gates.toml"):
        gates.read_gates(tmp_path, plugin_root)


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"X1": {}}, "gate ID"),
        ({"G1": "x"}, "table"),
        ({"G1": {"name": "n", "closes": "S2", "next_stage": "S3", "mode": "lazy"}}, "mode"),
        ({"G1": {"name": "n", "closes": "S99", "next_stage": "S3", "mode": "review"}}, "closes"),
        ({"G1": {"name": "n", "closes": "S2", "next_stage": "Sx", "mode": "review"}}, "next_stage"),
        ({"G1": {"closes": "S2", "next_stage": "S3", "mode": "review"}}, "name"),
        (
            {
                "G1": {
                    "name": "n",
                    "closes": "S2",
                    "next_stage": "S3",
                    "mode": "review",
                    "checks": "a",
                }
            },
            "checks",
        ),
    ],
)
def test_parse_gates_rejects_bad_definitions(data, message):
    with pytest.raises(GateError, match=message):
        gates.parse_gates(data)


def test_entry_gates(defs):
    assert gates.entry_gates("S0", defs) == ()
    assert gates.entry_gates("S1", defs) == ("G0",)
    assert gates.entry_gates("S2", defs) == ("G0",)
    assert gates.entry_gates("S3", defs) == ("G1",)
    assert gates.entry_gates("S4", defs) == ("G2",)
    assert gates.entry_gates("S12", defs) == ("G6", "G8")


def _state_files(**statuses):
    data = {"gates": {gid: {"status": status} for gid, status in statuses.items()}}
    return {checks.STATE_PATH: json.dumps(data)}


def test_unpassed_entry_gates(defs):
    g4 = gates.gate_by_id(defs, "G4")
    g3 = gates.gate_by_id(defs, "G3")
    assert gates.unpassed_entry_gates(g4, defs, _state_files(G3="open")) == ("G3",)
    assert gates.unpassed_entry_gates(g4, defs, _state_files(G3="failed")) == ("G3",)
    assert gates.unpassed_entry_gates(g4, defs, _state_files(G3="passed")) == ()
    assert gates.unpassed_entry_gates(g4, defs, _state_files(G3="waived")) == ()
    assert gates.unpassed_entry_gates(g3, defs, _state_files(G2="passed")) == ()
    g0 = gates.gate_by_id(defs, "G0")
    assert gates.unpassed_entry_gates(g0, defs, _state_files()) == ()
    # Without a readable state there is nothing to warn about (the checks report it).
    assert gates.unpassed_entry_gates(g4, defs, {}) == ()
    assert gates.unpassed_entry_gates(g4, defs, {checks.STATE_PATH: "{"}) == ()
    assert gates.unpassed_entry_gates(g4, defs, {checks.STATE_PATH: '{"gates": []}'}) == ("G3",)
    assert gates.unpassed_entry_gates(g4, defs, {checks.STATE_PATH: '{"gates": {"G3": 1}}'}) == (
        "G3",
    )


def test_entry_gate_warning_text():
    assert gates.entry_warning("G4", ("G3",)) == (
        "G4 cannot be recorded as passed or waived until G3 is passed"
    )
    assert gates.entry_warning("G12", ("G6", "G8")) == (
        "G12 cannot be recorded as passed or waived until G6 and G8 are passed"
    )


def test_feeding_gate(defs):
    assert gates.feeding_gate("S0", defs) == (gates.gate_by_id(defs, "G0"), None)
    assert gates.feeding_gate("S1", defs) == (gates.gate_by_id(defs, "G1"), "S1")
    assert gates.feeding_gate("S2", defs) == (gates.gate_by_id(defs, "G1"), None)
    assert gates.feeding_gate("S3", defs) == (gates.gate_by_id(defs, "G2"), None)
    assert gates.feeding_gate("S16", defs[:3]) is None


def test_run_gate_full_and_partial(defs, good_project, plugin_root):
    snap = checks.read_snapshot(good_project, plugin_root, gates.gate_by_id(defs, "G1").artifacts)
    g1 = gates.gate_by_id(defs, "G1")
    full = gates.run_gate(g1, snap)
    assert [r.id for r in full] == list(g1.checks)
    assert all(r.passed for r in full), full
    partial = gates.run_gate(g1, snap, partial="S1")
    assert [r.id for r in partial] == [
        "artifacts_exist",
        "docs_versioned",
        "ideas_valid",
        "workloads_valid",
        "mrd_valid",
        "mrd_differentiators",
        "no_placeholders",
    ]
    assert partial[0].detail == "6 artifacts present"


def test_run_gate_unknown_and_crashing_checks(good_project, plugin_root):
    snap = checks.read_snapshot(good_project, plugin_root)

    def boom(_snap, _artifacts):
        raise RuntimeError("kaput")

    registry = {"boom": checks.CheckSpec("boom", boom)}
    gate = GateDef("G9", "t", "S13", "S14", "review", (), ("boom", "nope"), ())
    results = gates.run_gate(gate, snap, registry=registry)
    assert results == (
        CheckResult("boom", False, "check crashed: RuntimeError: kaput"),
        CheckResult("nope", False, "unknown check 'nope'"),
    )


def test_missing_artifacts(defs):
    g1 = gates.gate_by_id(defs, "G1")
    files = {"docs/business/ideation.md": "x"}
    assert gates.missing_artifacts(g1, files)[0] == "docs/business/market-sizing.md"
    assert len(gates.missing_artifacts(g1, files)) == 9
    assert len(gates.missing_artifacts(g1, files, "S1")) == 5


def test_failing_lines_and_render():
    results = (CheckResult("a", True, "fine"), CheckResult("b", False, "broken"))
    assert gates.failing(results) == (CheckResult("b", False, "broken"),)
    assert gates.render_results(results) == ("✓ a: fine", "✗ b: broken")


def base_state() -> st.State:
    return st.new_state("p", "edge", "ihp-sg13g2", "open", (("G0", "review"), ("G1", "review")))


G1 = GateDef("G1", "Concept approval", "S2", "S3", "review", (), ("x",), ("docs/business/mrd.md",))
PASSING = (CheckResult("x", True, "ok"),)
FAILING = (CheckResult("x", False, "bad"),)


def test_apply_pass_freezes_and_moves_stage():
    state, record = gates.apply_decision(
        base_state(), G1, "pass", "alice", "review", "", PASSING, NOW
    )
    assert st.gate_state(state, "G1") == st.GateState("passed", "review", NOW, ".npu/gates/G1.json")
    assert state.frozen == ("docs/business/mrd.md",)
    assert state.stage == "S3"
    assert gates.record_to_dict(record) == {
        "gate": "G1",
        "decision": "pass",
        "mode": "review",
        "reviewer": "alice",
        "decided_at": NOW,
        "checks": [{"id": "x", "passed": True, "detail": "ok"}],
        "notes": "",
        "freeze": ["docs/business/mrd.md"],
        "frozen_hashes": {},
        "doc_versions": {},
    }


def test_apply_refused_before_earlier_gates_pass():
    with pytest.raises(GateError, match="before G0 passes"):
        gates.apply_decision(base_state(), G1, "pass", "a", "review", "", PASSING, NOW, ("G0",))
    with pytest.raises(GateError, match="before G0 passes"):
        gates.apply_decision(base_state(), G1, "waive", "a", "review", "n", FAILING, NOW, ("G0",))
    state, _ = gates.apply_decision(
        base_state(), G1, "fail", "a", "review", "", FAILING, NOW, ("G0",)
    )
    assert st.gate_state(state, "G1").status == "failed"


def test_apply_pass_refused_while_checks_fail():
    with pytest.raises(GateError, match="x: bad"):
        gates.apply_decision(base_state(), G1, "pass", "alice", "review", "", FAILING, NOW)


def test_apply_waive_needs_notes_and_freezes():
    with pytest.raises(GateError, match="notes"):
        gates.apply_decision(base_state(), G1, "waive", "alice", "review", " ", FAILING, NOW)
    state, record = gates.apply_decision(
        base_state(), G1, "waive", "alice", "review", "accepted risk", FAILING, NOW
    )
    assert st.gate_state(state, "G1").status == "waived"
    assert state.frozen == ("docs/business/mrd.md",)
    assert record.notes == "accepted risk"


def test_apply_fail_keeps_stage_and_freeze():
    start = st.set_stage(base_state(), "S2")
    state, _ = gates.apply_decision(start, G1, "fail", "bob", "review", "", FAILING, NOW)
    assert st.gate_state(state, "G1").status == "failed"
    assert state.frozen == ()
    assert state.stage == "S2"


def test_apply_rejects_bad_decision_mode_and_reviewer():
    with pytest.raises(GateError, match="decision"):
        gates.apply_decision(base_state(), G1, "maybe", "a", "review", "", PASSING, NOW)
    with pytest.raises(GateError, match="mode"):
        gates.apply_decision(base_state(), G1, "pass", "a", "lazy", "", PASSING, NOW)
    with pytest.raises(GateError, match="reviewer"):
        gates.apply_decision(base_state(), G1, "pass", " ", "review", "", PASSING, NOW)


def test_apply_pass_does_not_move_stage_backwards_or_to_empty():
    late = st.set_stage(base_state(), "S5")
    state, _ = gates.apply_decision(late, G1, "pass", "a", "review", "", PASSING, NOW)
    assert state.stage == "S5"
    last = GateDef("G12", "Production release", "S16", "", "approve", (), (), ())
    state, _ = gates.apply_decision(base_state(), last, "pass", "a", "approve", "", (), NOW)
    assert state.stage == "S0"


# ---------------------------------------------------------------- reopen and hashes


def test_redeciding_a_closed_gate_needs_reopen_and_notes():
    state, _ = gates.apply_decision(base_state(), G1, "pass", "a", "review", "", PASSING, NOW)
    with pytest.raises(GateError, match="already passed; re-deciding it needs --reopen --notes"):
        gates.apply_decision(state, G1, "fail", "a", "review", "", FAILING, NOW)
    with pytest.raises(GateError, match="--reopen needs --notes"):
        gates.apply_decision(state, G1, "fail", "a", "review", " ", FAILING, NOW, reopen=True)
    reopened, record = gates.apply_decision(
        state, G1, "fail", "a", "review", "late defect", FAILING, NOW, reopen=True
    )
    assert st.gate_state(reopened, "G1").status == "failed"
    assert record.reopened_from == "passed"
    assert gates.record_to_dict(record)["reopened_from"] == "passed"


def test_record_dict_carries_frozen_hashes():
    _, record = gates.apply_decision(base_state(), G1, "pass", "a", "review", "", PASSING, NOW)
    digest = "a" * 64
    data = gates.record_to_dict(gates.with_hashes(record, {"docs/business/mrd.md": digest}))
    assert data["frozen_hashes"] == {"docs/business/mrd.md": digest}
    assert "reopened_from" not in data
    from npu_harness import schema

    assert schema.validate(data, schema.load_schema("gate-record", ROOT)) == ()


# ---------------------------------------------------------------- round 2: modes, cascade, advisory


def test_a_weaker_mode_than_configured_needs_notes():
    with pytest.raises(GateError, match="weaker than G1's configured mode review"):
        gates.apply_decision(
            base_state(), G1, "pass", "a", "auto", "", PASSING, NOW, configured_mode="review"
        )
    state, record = gates.apply_decision(
        base_state(), G1, "pass", "a", "auto", "CI", PASSING, NOW, configured_mode="review"
    )
    assert record.mode == "auto" and st.gate_state(state, "G1").mode == "auto"
    stricter, _ = gates.apply_decision(
        base_state(), G1, "pass", "a", "approve", "", PASSING, NOW, configured_mode="review"
    )
    assert st.gate_state(stricter, "G1").mode == "approve"


def test_failed_decisions_freeze_nothing():
    _, record = gates.apply_decision(base_state(), G1, "fail", "a", "review", "", FAILING, NOW)
    assert record.freeze == () and gates.record_to_dict(record)["freeze"] == []


def three_gates() -> st.State:
    state = st.new_state(
        "p", "edge", "ihp-sg13g2", "open", (("G0", "review"), ("G1", "review"), ("G2", "review"))
    )
    passed = st.GateState("passed", "review", NOW, ".npu/gates/G0.json", "a" * 64)
    state = st.set_gate(state, "G0", passed)
    state = st.set_gate(state, "G1", st.GateState("waived", "review", NOW, ".npu/gates/G1.json"))
    return st.set_gate(state, "G2", st.GateState("failed", "review", NOW, ".npu/gates/G2.json"))


def test_later_decided_lists_closed_gates_after_one():
    state = three_gates()
    assert gates.later_decided(state, "G0") == (("G1", "waived"), ("G2", "failed"))
    assert gates.later_decided(state, "G2") == ()
    assert gates.gate_number("G12") == 12


def test_reopen_gates_resets_them_to_open():
    state = gates.reopen_gates(three_gates(), ("G1", "G2"))
    assert st.gate_state(state, "G1") == st.GateState("open", "review", None, None)
    assert st.gate_state(state, "G2").status == "open"
    assert st.gate_state(state, "G0").frozen_digest == "a" * 64


def test_advisory_checks_never_fail_a_gate(good_project, plugin_root):
    snap = checks.read_snapshot(good_project, plugin_root)
    registry = {
        "soft": checks.CheckSpec("soft", lambda s, a: (False, "needs a refresh"), advisory=True),
        "hard": checks.CheckSpec("hard", lambda s, a: (True, "fine")),
    }
    gate = GateDef("G9", "t", "S13", "S14", "review", (), ("soft", "hard"), ())
    results = gates.run_gate(gate, snap, registry=registry)
    assert results[0] == CheckResult("soft", True, "warning: needs a refresh")
    assert not gates.failing(results)


def test_every_built_gate_checks_state_integrity(defs):
    built = [gate for gate in defs if gates.is_built(gate)]
    assert [g.id for g in built] == ["G0", "G1", "G2", "G3", "G4", "G5"]
    assert all("state_valid" in gate.checks for gate in built)
    assert all("frozen_intact" in gate.checks for gate in built[1:])
    assert "business_case_refreshed" in gates.gate_by_id(defs, "G1").checks


# ---------------------------------------------------------------- update 1: modes and layout 2


def test_every_default_gate_decides_in_auto_mode(defs):
    assert {gate.mode for gate in defs} == {"auto"}


def test_layout2_gates_use_product_research_paths(plugin_root, tmp_path):
    from npu_harness import layout

    v2 = gates.read_gates(tmp_path, plugin_root, layout_version=2)
    g0, g1, g2 = v2[:3]
    lay = layout.layout_for(2)
    assert g0.artifacts == (".npu/state.json", "CLAUDE.md", "config/toolchain.lock")
    assert g1.freeze == ("docs/product-research/concept/mrd.md",)
    assert g2.freeze == ("docs/product-research/**",)
    assert all(path in {a.path for a in lay.artifacts} for path in g1.artifacts + g2.artifacts)
    assert set(g1.artifacts) == set(lay.stage_artifacts("S1") + lay.stage_artifacts("S2"))
    assert "docs_versioned" in g1.checks and "docs_versioned" in g2.checks
    assert "automotive_requirements" in g2.checks
    v1 = gates.read_gates(tmp_path, plugin_root)
    assert v1[1].freeze == ("docs/business/mrd.md",) and v1[1].checks == g1.checks


def test_read_gates_takes_the_layout_from_the_project_state(plugin_root, tmp_path):
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text('{"layout_version": 2}')
    assert gates.read_gates(tmp_path, plugin_root)[2].freeze == ("docs/product-research/**",)


def test_project_layout2_overrides_also_only_tighten(plugin_root, tmp_path):
    write_project_gates(
        tmp_path,
        '[G2.layout2]\nfreeze = ["docs/program/**"]\n\n[G1]\nartifacts = ["docs/x.md"]\n',
    )
    g1, g2 = gates.read_gates(tmp_path, plugin_root, layout_version=2)[1:3]
    assert g2.freeze == ("docs/product-research/**", "docs/program/**")
    assert g1.artifacts[-1] == "docs/x.md"


def test_select_layout_ignores_bad_layout_tables():
    data = {"G1": {"name": "n", "artifacts": ["a"], "layout2": "oops"}, "G2": "bad"}
    assert gates.select_layout(data, 2) == {"G1": {"name": "n", "artifacts": ["a"]}, "G2": "bad"}
    assert gates.select_layout(data, 1)["G1"] == {"name": "n", "artifacts": ["a"]}


def test_record_to_dict_writes_git_and_tag_only_when_known():
    _, record = gates.apply_decision(base_state(), G1, "pass", "a", "review", "", PASSING, NOW)
    full = replace(
        record,
        doc_versions={"docs/x.md": "1.0"},
        git={"commit": "a" * 40, "dirty": False},
        tag="npu/p/G1",
        reopened_from="failed",
    )
    data = gates.record_to_dict(full)
    assert data["doc_versions"] == {"docs/x.md": "1.0"} and data["tag"] == "npu/p/G1"
    assert data["git"] == {"commit": "a" * 40, "dirty": False}
    assert data["reopened_from"] == "failed"
    assert list(data)[-4:] == ["doc_versions", "reopened_from", "git", "tag"]


# ---------------------------------------------------------------- Phase 2: gate params


def test_g3_and_g4_are_defined_with_params(defs):
    g3, g4 = gates.gate_by_id(defs, "G3"), gates.gate_by_id(defs, "G4")
    assert (g3.closes, g3.next_stage, g4.closes, g4.next_stage) == ("S4", "S5", "S5", "S6")
    assert g3.params == {"kpi_margin_pct": 10.0, "min_references": 6, "min_candidates": 3}
    assert g4.params == {}
    assert g3.freeze == ("docs/architecture-and-plan/architecture/**", "perf/**", "model/**")
    assert g4.freeze == ("docs/architecture-and-plan/**", "constraints/upf/**", "rtl/regs/*.rdl")
    assert "sota_survey_valid" in g3.checks and "selection_valid" in g3.checks
    assert "verification_planned" in g4.checks
    assert gates.gate_by_id(defs, "G1").params == {}


def test_g3_and_g4_artifacts_are_layout_artifacts(plugin_root, tmp_path):
    from npu_harness import layout

    for version in (1, 2):
        lay = layout.layout_for(version)
        defs = gates.read_gates(tmp_path, plugin_root, layout_version=version)
        g3, g4 = defs[3], defs[4]
        paths = {a.path for a in lay.artifacts}
        assert set(g3.artifacts) <= paths and set(g4.artifacts) <= paths
        assert set(g3.artifacts) == set(lay.stage_artifacts("S4"))
        assert set(g4.artifacts) == {*lay.stage_artifacts("S5"), lay.allocation}
        # The SystemRDL generated from the register map freezes with it, in both layouts;
        # the register RTL S6 generates into rtl/regs/gen/ does not (G5 freezes it).
        assert "rtl/regs/*.rdl" in g4.freeze


def test_project_params_may_only_raise(plugin_root, tmp_path):
    write_project_gates(
        tmp_path,
        "[G3]\nparams = { kpi_margin_pct = 5.0, min_references = 10, extra = 2 }\n\n"
        "[G4]\nparams = { min_vps = 4 }\n",
    )
    g3, g4 = gates.read_gates(tmp_path, plugin_root)[3:5]
    assert g3.params == {
        "kpi_margin_pct": 10.0,
        "min_references": 10,
        "min_candidates": 3,
        "extra": 2,
    }
    assert g4.params == {"min_vps": 4}


@pytest.mark.parametrize(
    ("params", "message"),
    [
        ("[1]", "params must be a table"),
        ('{ a = "x" }', "params.a must be a number"),
        ("{ a = true }", "params.a must be a number"),
    ],
)
def test_params_must_be_a_table_of_numbers(plugin_root, tmp_path, params, message):
    write_project_gates(tmp_path, f"[G3]\nparams = {params}\n")
    with pytest.raises(GateError, match=message):
        gates.read_gates(tmp_path, plugin_root)


def test_merge_keeps_invalid_project_params_for_the_parser():
    base = {"G3": {"params": {"a": 1}}}
    assert gates.merge_gate_tables(base, {"G3": {"params": "x"}})["G3"]["params"] == "x"
    merged = gates.merge_gate_tables(base, {"G3": {"params": {"a": "y"}}})
    assert merged["G3"]["params"] == {"a": "y"}


def test_run_gate_hands_the_gate_params_to_the_checks(good_project, plugin_root):
    snap = checks.read_snapshot(good_project, plugin_root)
    seen = {}

    def spy(snapshot, _artifacts):
        seen.update(snapshot.params)
        return True, "ok"

    registry = {"spy": checks.CheckSpec("spy", spy)}
    gate = GateDef("G9", "t", "S13", "S14", "review", (), ("spy",), (), {"limit": 2.5})
    gates.run_gate(gate, snap, registry=registry)
    assert seen == {"limit": 2.5}
