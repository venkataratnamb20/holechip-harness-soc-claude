"""Tests for the Phase 3 state rules: design sub-stages S6 to S8 (Phase 3 contract §6)."""

from __future__ import annotations

import dataclasses

import pytest

from npu_harness import gates, schema
from npu_harness import state as st
from npu_harness.state import GateState, StateError

NOW = "2026-12-17T09:00:00Z"
LATER = "2026-12-17T11:00:00Z"
GATE_IDS = tuple(f"G{n}" for n in range(13))


def at_stage_three() -> st.State:
    """A state with G0 to G4 passed (stage S6)."""
    state = st.new_state("p", "edge", "sky130", "open", ((g, "auto") for g in GATE_IDS))
    for gid in GATE_IDS[:5]:
        state = st.set_gate(state, gid, GateState("passed", "auto", NOW, f".npu/gates/{gid}.json"))
    return st.set_stage(state, "S6")


def begin(state, stage, command, now=NOW):
    return st.begin(
        state, stage, command, now, ("G4",), exit_gate="G5", after=st.prerequisite(stage)
    )


def test_design_stages_and_prerequisites():
    assert st.DESIGN_STAGES == ("S6", "S7", "S8")
    assert st.prerequisite("S7") == st.prerequisite("S8") == "S6"
    assert st.prerequisite("S6") is None and st.prerequisite("S3") is None
    assert st.concurrent("S6", "S8") and st.concurrent("S7", "S7")
    assert not st.concurrent("S5", "S6")


def test_s7_and_s8_need_s6_begun():
    state = at_stage_three()
    for stage, command in (("S7", "/soc:verify"), ("S8", "/soc:dft")):
        with pytest.raises(StateError, match=f"{stage} cannot start before S6 has begun"):
            begin(state, stage, command)
    started = begin(state, "S6", "/soc:rtl")
    assert started.begun == (("S6", NOW),)
    assert begin(started, "S7", "/soc:verify").active.stage == "S7"


def test_design_commands_may_run_together():
    state = begin(at_stage_three(), "S6", "/soc:rtl")
    verify = begin(state, "S7", "/soc:verify", LATER)
    assert verify.active == st.Active("S7", "/soc:verify", LATER)
    assert verify.begun == (("S6", NOW), ("S7", LATER))
    assert verify.stage == "S7"
    dft = begin(verify, "S8", "/soc:dft", LATER)
    back = begin(dft, "S6", "/soc:rtl", "2026-12-17T12:00:00Z")
    # A running design stage resumes with its start; the stage never moves back.
    assert back.active == st.Active("S6", "/soc:rtl", NOW)
    assert back.begun == (("S6", NOW), ("S7", LATER), ("S8", LATER)) and back.stage == "S8"
    ended = st.end(back, "S6")
    again = begin(ended, "S6", "/soc:rtl", "2026-12-18T00:00:00Z")
    assert again.active.started_at == "2026-12-18T00:00:00Z"


def test_other_stages_still_refuse_a_second_command():
    state = begin(at_stage_three(), "S6", "/soc:rtl")
    with pytest.raises(StateError, match="/soc:rtl \\(S6\\) is running"):
        st.begin(state, "S5", "/soc:uarch", NOW, ())
    other = st.begin(st.set_stage(at_stage_three(), "S5"), "S5", "/soc:uarch", NOW, ("G3",))
    with pytest.raises(StateError, match="/soc:uarch \\(S5\\) is running"):
        begin(other, "S6", "/soc:rtl")
    assert other.begun == ()


def test_begun_round_trips_and_validates(plugin_root):
    state = begin(begin(at_stage_three(), "S6", "/soc:rtl"), "S8", "/soc:dft", LATER)
    data = st.state_to_dict(state)
    assert data["begun"] == {"S6": NOW, "S8": LATER}
    assert list(data).index("begun") == list(data).index("active") + 1
    assert st.validate_state_data(data, plugin_root) == ()
    assert st.state_from_dict(data) == state
    assert "begun" not in st.state_to_dict(at_stage_three())
    bad = {**data, "begun": {"S6": "yesterday"}}
    assert st.validate_state_data(bad, plugin_root)
    assert schema.validate(
        {**data, "begun": {"S99": NOW}}, schema.load_schema("state", plugin_root)
    )


def test_feeding_gate_and_stage_built(plugin_root, tmp_path):
    defs = gates.read_gates(tmp_path, plugin_root)
    fed = {stage: gates.feeding_gate(stage, defs) for stage in ("S1", "S5", "S6", "S7", "S8")}
    assert {stage: (g.id, p) for stage, (g, p) in fed.items()} == {
        "S1": ("G1", "S1"),
        "S5": ("G4", None),
        "S6": ("G5", "S6"),
        "S7": ("G6", None),
        "S8": ("G5", None),
    }
    assert gates.feeding_gate("S16", defs)[0].id == "G12"
    assert gates.feeding_gate("S16", defs[:12]) is None
    assert [s for s in st.STAGES if gates.stage_built(s, defs)] == [f"S{n}" for n in range(9)]
    assert gates.judging_gate("S7", defs).id == "G5"
    assert gates.judging_gate("S6", defs).id == "G5"
    assert gates.judging_gate("S9", defs) is None


def test_running_design_stages_and_end_by_stage(plugin_root):
    state = begin(at_stage_three(), "S6", "/soc:rtl")
    state = begin(state, "S7", "/soc:verify", LATER)
    assert [r.stage for r in state.running] == ["S6", "S7"]
    with pytest.raises(StateError, match="several design stages are running: S6 \\(/soc:rtl\\)"):
        st.end(state)
    with pytest.raises(StateError, match="S8 is not running"):
        st.end(state, "S8")
    left = st.end(state, "S7")
    assert left.active == st.Active("S6", "/soc:rtl", NOW) and [r.stage for r in left.running] == [
        "S6"
    ]
    other = st.end(state, "S6")
    assert other.active.stage == "S7" and [r.stage for r in other.running] == ["S7"]
    assert st.end(left) == dataclasses.replace(left, active=None, running=())
    data = st.state_to_dict(state)
    assert [r["stage"] for r in data["running"]] == ["S6", "S7"]
    assert st.validate_state_data(data, plugin_root) == ()
    assert st.state_from_dict(data) == state
    assert "running" not in st.state_to_dict(left.__class__(**{**left.__dict__, "running": ()}))


def test_resuming_a_running_design_stage_keeps_its_start():
    state = begin(at_stage_three(), "S6", "/soc:rtl")
    state = begin(state, "S8", "/soc:dft", LATER)
    back = begin(state, "S6", "/soc:rtl", "2026-12-18T00:00:00Z")
    assert back.active == st.Active("S6", "/soc:rtl", NOW)
    assert [r.stage for r in back.running] == ["S8", "S6"]


def test_end_of_a_non_design_stage():
    state = st.begin(st.set_stage(at_stage_three(), "S5"), "S5", "/soc:uarch", NOW, ("G3",))
    assert st.end(state, "S5").active is None and st.end(state).active is None
    assert st.end(at_stage_three()).active is None
