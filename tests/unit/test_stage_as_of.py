"""Tests for the per-stage as-of date in the project state (backlog item 12).

The project's ``as_of`` is fixed at ``npu-state init``. A live project whose
S4 research runs days later records the stage's own as-of date in
``stage_as_of``; :func:`npu_harness.state.as_of_for` returns the date a stage
uses (its own when recorded, else the project's), and
:func:`npu_harness.state.as_of_for_data` does the same for raw ``state.json``
data as the gate checks read it. Old state files without the field stay valid.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st_

from npu_harness import state as st
from npu_harness.state import StateError

REPO = Path(__file__).resolve().parents[2]
GATES = tuple((f"G{n}", "auto") for n in range(13))


def base(as_of: str | None = "2026-12-01") -> st.State:
    """A fresh state with the given project as-of date."""
    return st.new_state("demo", "edge", "sky130", "open", GATES, as_of=as_of)


def passed(state: st.State, gate: str) -> st.State:
    """Mark a gate passed."""
    return st.set_gate(state, gate, st.GateState("passed", "auto", "2026-12-02T00:00:00Z", None))


# ------------------------------------------------------------------ the field


def test_a_new_state_has_no_stage_dates_and_writes_no_key():
    state = base()
    assert state.stage_as_of == ()
    assert "stage_as_of" not in st.state_to_dict(state)


def test_old_state_files_stay_valid_and_read_no_stage_dates():
    data = json.loads((REPO / "tests/fixtures/phase1_good_v2/.npu/state.json").read_text())
    assert "stage_as_of" not in data
    assert st.validate_state_data(data, REPO) == ()
    assert st.state_from_dict(data).stage_as_of == ()


def test_stage_dates_round_trip_in_stage_order_after_as_of():
    state = st.set_stage_as_of(base(), "S5", "2026-12-10", today="2026-12-14")
    state = st.set_stage_as_of(state, "S4", "2026-12-08", today="2026-12-14")
    assert state.stage_as_of == (("S4", "2026-12-08"), ("S5", "2026-12-10"))
    data = st.state_to_dict(state)
    keys = list(data)
    assert keys[keys.index("as_of") + 1] == "stage_as_of"
    assert data["stage_as_of"] == {"S4": "2026-12-08", "S5": "2026-12-10"}
    assert st.validate_state_data(data, REPO) == ()
    assert st.state_from_dict(json.loads(json.dumps(data))) == state


@pytest.mark.parametrize(
    "value",
    [
        {"S17": "2026-12-01"},
        {"G4": "2026-12-01"},
        {"S4": "2026-13-01"},
        {"S4": "16 Dec 2026"},
        {"S4": None},
        ["S4", "2026-12-01"],
    ],
)
def test_schema_rejects_bad_stage_dates(value):
    data = st.state_to_dict(base())
    data["stage_as_of"] = value
    assert st.validate_state_data(data, REPO) != ()


# ------------------------------------------------------------------ setting it


def test_set_replaces_and_clears():
    state = st.set_stage_as_of(base(), "S4", "2026-12-08", today="2026-12-14")
    state = st.set_stage_as_of(state, "S4", "2026-12-09", today="2026-12-14")
    assert state.stage_as_of == (("S4", "2026-12-09"),)
    assert st.set_stage_as_of(state, "S4", None, today="2026-12-14").stage_as_of == ()


@pytest.mark.parametrize(
    ("stage", "date", "needle"),
    [
        ("S4", "2026-11-30", "before the project's as_of 2026-12-01"),
        ("S4", "2026-12-15", "after today (2026-12-14)"),
        ("S4", "15/12/2026", "YYYY-MM-DD"),
        ("S4", "2026-02-30", "YYYY-MM-DD"),
        ("S99", "2026-12-08", "unknown stage"),
    ],
)
def test_set_refuses_bad_dates_and_stages(stage, date, needle):
    with pytest.raises(StateError, match=re.escape(needle)):
        st.set_stage_as_of(base(), stage, date, today="2026-12-14")


def test_set_without_a_project_as_of_only_bounds_by_today():
    state = st.set_stage_as_of(base(as_of=None), "S4", "2020-01-01", today="2026-12-14")
    assert st.as_of_for(state, "S4") == "2020-01-01"


def test_set_refuses_a_closed_stage():
    state = passed(base(), "G3")
    with pytest.raises(StateError, match="S4 is closed: its exit gate G3 has passed"):
        st.set_stage_as_of(state, "S4", "2026-12-08", today="2026-12-14", exit_gate="G3")
    open_gate = st.set_stage_as_of(base(), "S4", "2026-12-08", today="2026-12-14", exit_gate="G3")
    assert open_gate.stage_as_of == (("S4", "2026-12-08"),)


# ------------------------------------------------------------------ the helpers


def test_as_of_for_prefers_the_stage_date():
    state = st.set_stage_as_of(base(), "S4", "2026-12-08", today="2026-12-14")
    assert st.as_of_for(state, "S4") == "2026-12-08"
    assert st.as_of_for(state, "S5") == "2026-12-01"
    assert st.as_of_for(base(as_of=None), "S4") is None


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ({"as_of": "2026-12-01", "stage_as_of": {"S4": "2026-12-08"}}, "2026-12-08"),
        ({"as_of": "2026-12-01", "stage_as_of": {"S5": "2026-12-08"}}, "2026-12-01"),
        ({"as_of": "2026-12-01"}, "2026-12-01"),
        ({"as_of": "2026-12-01", "stage_as_of": ["S4"]}, "2026-12-01"),
        ({"as_of": "2026-12-01", "stage_as_of": {"S4": 7}}, "2026-12-01"),
        ({"as_of": "2026-12-01", "stage_as_of": {"S4": ""}}, "2026-12-01"),
        ({"as_of": None}, None),
        ({"as_of": 2026}, None),
        ({}, None),
    ],
)
def test_as_of_for_data_tolerates_any_state_data(data, expected):
    assert st.as_of_for_data(data, "S4") == expected


_dates = st_.dates(min_value=dt.date(2026, 12, 1), max_value=dt.date(2026, 12, 14))


@given(chosen=st_.dictionaries(st_.sampled_from([f"S{n}" for n in range(17)]), _dates, max_size=6))
def test_any_recorded_dates_round_trip_and_win(chosen):
    state = base()
    for stage, date in chosen.items():
        state = st.set_stage_as_of(state, stage, date.isoformat(), today="2026-12-14")
    data = st.state_to_dict(state)
    assert st.validate_state_data(data, REPO) == ()
    again = st.state_from_dict(data)
    assert again == state
    for number in range(17):
        stage = f"S{number}"
        expected = chosen[stage].isoformat() if stage in chosen else "2026-12-01"
        assert st.as_of_for(again, stage) == expected == st.as_of_for_data(data, stage)
    assert [s for s, _ in state.stage_as_of] == sorted(chosen, key=st.stage_index)


def test_amend_cannot_touch_stage_dates():
    with pytest.raises(StateError, match="cannot amend 'stage_as_of'"):
        st.amend(base(), {"stage_as_of": (("S4", "2026-12-08"),)})
