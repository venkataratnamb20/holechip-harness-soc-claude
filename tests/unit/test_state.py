"""Unit tests for project state (npu_harness.state)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import state as st_mod
from npu_harness.state import Active, Eco, GateState, State, StateError

ROOT = Path(__file__).resolve().parents[2]
NOW = "2026-12-14T10:00:00Z"
GATES = (("G0", "review"), ("G1", "review"), ("G2", "approve"))


def fresh() -> State:
    return st_mod.new_state("my-npu", "edge", "ihp-sg13g2", "open", GATES)


def test_new_state_defaults():
    state = fresh()
    assert state.stage == "S0"
    assert state.active is None
    assert [gid for gid, _ in state.gates] == ["G0", "G1", "G2"]
    assert st_mod.gate_state(state, "G2") == GateState("open", "approve", None, None)
    assert st_mod.gate_state(state, "G9") is None


def test_round_trip_and_schema_valid():
    state = st_mod.add_frozen(fresh(), ("docs/**",))
    state, _ = st_mod.open_eco(state, ("docs/a.md",), "fix")
    state = st_mod.begin(state, "S1", "/soc:concept", NOW, ())
    data = st_mod.state_to_dict(state)
    assert st_mod.state_from_dict(data) == state
    assert st_mod.validate_state_data(data, ROOT) == ()
    assert json.loads(json.dumps(data)) == data


def test_validate_state_data_reports_errors():
    data = st_mod.state_to_dict(fresh())
    data["stage"] = "S42"
    assert st_mod.validate_state_data(data, ROOT) != ()


def test_stage_index_and_later():
    assert st_mod.stage_index("S10") == 10
    assert st_mod.later_stage("S1", "S3") == "S3"
    assert st_mod.later_stage("S4", "S3") == "S4"
    with pytest.raises(StateError):
        st_mod.stage_index("X1")


def test_begin_requires_entry_gates():
    with pytest.raises(StateError, match="G0"):
        st_mod.begin(fresh(), "S1", "/soc:concept", NOW, ("G0",))
    passed = st_mod.set_gate(
        fresh(), "G0", GateState("passed", "review", NOW, ".npu/gates/G0.json")
    )
    begun = st_mod.begin(passed, "S1", "/soc:concept", NOW, ("G0",))
    assert begun.active == Active("S1", "/soc:concept", NOW)
    assert begun.stage == "S1"
    waived = st_mod.set_gate(fresh(), "G0", GateState("waived", "review", NOW, None))
    assert st_mod.begin(waived, "S2", "/soc:compete", NOW, ("G0",)).stage == "S2"


def test_begin_does_not_move_stage_backwards():
    state = st_mod.set_stage(fresh(), "S3")
    assert st_mod.begin(state, "S1", "/soc:concept", NOW, ()).stage == "S3"


def test_begin_rejects_bad_stage_and_command():
    with pytest.raises(StateError, match="stage"):
        st_mod.begin(fresh(), "S77", "/soc:concept", NOW, ())
    with pytest.raises(StateError, match="command"):
        st_mod.begin(fresh(), "S1", "concept", NOW, ())


def test_begin_unknown_required_gate_is_not_passed():
    with pytest.raises(StateError, match="G7"):
        st_mod.begin(fresh(), "S1", "/soc:concept", NOW, ("G7",))


def test_end_clears_active():
    begun = st_mod.begin(fresh(), "S0", "/soc:init", NOW, ())
    assert st_mod.end(begun).active is None


def test_set_gate_unknown_adds_it():
    state = st_mod.set_gate(fresh(), "G5", GateState("passed", "review", NOW, None))
    assert st_mod.gate_state(state, "G5").status == "passed"


def test_add_frozen_deduplicates_in_order():
    state = st_mod.add_frozen(fresh(), ("a/**", "b.md"))
    state = st_mod.add_frozen(state, ("b.md", "c.md"))
    assert state.frozen == ("a/**", "b.md", "c.md")


def test_eco_open_and_close():
    state, eco = st_mod.open_eco(fresh(), ("docs/requirements/srs.md",), "late change")
    assert eco == Eco("ECO-001", ("docs/requirements/srs.md",), "open", "late change")
    state, eco2 = st_mod.open_eco(state, ("x.md",), "another")
    assert eco2.id == "ECO-002"
    state = st_mod.close_eco(state, "ECO-001")
    assert [e.status for e in state.eco] == ["closed", "open"]
    with pytest.raises(StateError):
        st_mod.close_eco(state, "ECO-009")
    with pytest.raises(StateError):
        st_mod.open_eco(state, (), "no paths")
    with pytest.raises(StateError):
        st_mod.open_eco(state, ("x",), "  ")


def test_next_open_gate():
    assert st_mod.next_open_gate(fresh()) == "G0"
    state = fresh()
    for gid, _ in GATES:
        state = st_mod.set_gate(state, gid, GateState("passed", "review", NOW, None))
    assert st_mod.next_open_gate(state) is None


def test_init_read_write(tmp_path):
    path = st_mod.init_project(tmp_path, fresh(), force=False)
    assert path == tmp_path / ".npu" / "state.json"
    for sub in ("gates", "eco", "logs"):
        assert (tmp_path / ".npu" / sub).is_dir()
    assert st_mod.read_state(tmp_path, ROOT) == fresh()
    with pytest.raises(StateError, match="exists"):
        st_mod.init_project(tmp_path, fresh(), force=False)
    changed = st_mod.set_stage(fresh(), "S2")
    st_mod.init_project(tmp_path, changed, force=True)
    assert st_mod.read_state(tmp_path, ROOT).stage == "S2"
    assert not list((tmp_path / ".npu").glob("*.tmp"))


def test_read_state_errors(tmp_path):
    with pytest.raises(StateError, match="no .npu/state.json"):
        st_mod.read_state(tmp_path, ROOT)
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text("{nope")
    with pytest.raises(StateError, match="not valid JSON"):
        st_mod.read_state(tmp_path, ROOT)
    (tmp_path / ".npu" / "state.json").write_text('{"schema_version": 1}')
    with pytest.raises(StateError, match="schema"):
        st_mod.read_state(tmp_path, ROOT)


def test_has_state(tmp_path):
    assert not st_mod.has_state(tmp_path)
    st_mod.init_project(tmp_path, fresh(), force=False)
    assert st_mod.has_state(tmp_path)


def test_format_timestamp():
    import datetime as dt

    stamp = dt.datetime(2026, 12, 14, 10, 0, 0, 123, tzinfo=dt.UTC)
    assert st_mod.format_timestamp(stamp) == "2026-12-14T10:00:00Z"


@given(st.lists(st.sampled_from(["a/**", "b.md", "c/*.md", "d"]), max_size=8))
def test_add_frozen_is_idempotent(globs):
    once = st_mod.add_frozen(fresh(), tuple(globs))
    twice = st_mod.add_frozen(once, tuple(globs))
    assert once == twice
    assert len(set(once.frozen)) == len(once.frozen)


# ---------------------------------------------------------------- fix round: new fields


def test_new_fields_default_and_round_trip():
    state = fresh()
    assert (state.as_of, state.pilot, state.business_model) == (None, "open-shuttle", "commercial")
    custom = st_mod.new_state(
        "p",
        "embedded",
        "none",
        "open",
        GATES,
        as_of="2017-06-01",
        pilot="fpga",
        business_model="open-source",
    )
    data = st_mod.state_to_dict(custom)
    assert (data["as_of"], data["pilot"], data["business_model"]) == (
        "2017-06-01",
        "fpga",
        "open-source",
    )
    assert st_mod.state_from_dict(data) == custom
    assert st_mod.validate_state_data(data, ROOT) == ()


def test_old_state_files_without_new_fields_stay_valid():
    data = st_mod.state_to_dict(fresh())
    for key in ("as_of", "pilot", "business_model"):
        data.pop(key)
    assert st_mod.validate_state_data(data, ROOT) == ()
    state = st_mod.state_from_dict(data)
    assert (state.as_of, state.pilot, state.business_model) == (None, "open-shuttle", "commercial")


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("as_of", "17-06-01"),
        ("pilot", "asic"),
        ("business_model", "charity"),
        ("profile", "phone"),
        ("pdk", "tsmc7"),
    ],
)
def test_schema_rejects_bad_new_values(key, value):
    data = st_mod.state_to_dict(fresh())
    data[key] = value
    assert st_mod.validate_state_data(data, ROOT) != ()


@pytest.mark.parametrize(
    ("key", "value"), [("profile", "embedded"), ("pdk", "other"), ("pdk", "none")]
)
def test_schema_accepts_new_enum_values(key, value):
    data = st_mod.state_to_dict(fresh())
    data[key] = value
    assert st_mod.validate_state_data(data, ROOT) == ()


# ---------------------------------------------------------------- fix round: begin rules


def passed(state, gid):
    return st_mod.set_gate(state, gid, GateState("passed", "review", NOW, f".npu/gates/{gid}.json"))


def test_begin_refuses_unbuilt_stage():
    with pytest.raises(StateError, match="not built"):
        st_mod.begin(fresh(), "S4", "/soc:arch", NOW, (), built=False)


def test_begin_refuses_closed_stage():
    state = passed(passed(fresh(), "G0"), "G1")
    with pytest.raises(StateError, match="G1 has passed"):
        st_mod.begin(state, "S2", "/soc:compete", NOW, ("G0",), exit_gate="G1")
    assert (
        st_mod.begin(state, "S3", "/soc:requirements", NOW, ("G1",), exit_gate="G2").stage == "S3"
    )


def test_begin_refuses_while_another_command_runs_but_resumes_the_same():
    running = st_mod.begin(fresh(), "S0", "/soc:init", NOW, ())
    with pytest.raises(StateError, match="/soc:init .* is running"):
        st_mod.begin(running, "S0", "/soc:doctor", "2026-12-15T00:00:00Z", ())
    resumed = st_mod.begin(running, "S0", "/soc:init", "2026-12-15T00:00:00Z", ())
    assert resumed.active == Active("S0", "/soc:init", NOW)


# ---------------------------------------------------------------- round 2: digest and amend


def test_gate_frozen_digest_round_trips_and_is_omitted_when_unset():
    state = st_mod.new_state(
        "p", "edge", "ihp-sg13g2", "open", (("G0", "review"), ("G1", "review"))
    )
    digest = "f" * 64
    state = st_mod.set_gate(
        state, "G0", GateState("passed", "review", NOW, ".npu/gates/G0.json", digest)
    )
    data = st_mod.state_to_dict(state)
    assert data["gates"]["G0"]["frozen_digest"] == digest
    assert "frozen_digest" not in data["gates"]["G1"]
    assert st_mod.state_from_dict(data) == state


def test_amend_changes_fixed_choices_while_the_lock_gate_is_open():
    state = st_mod.new_state(
        "p", "edge", "ihp-sg13g2", "open", (("G0", "review"), ("G1", "review"))
    )
    new, changes = st_mod.amend(state, {"pdk": "sky130", "pilot": "fpga", "profile": "edge"})
    assert (new.pdk, new.pilot, new.profile) == ("sky130", "fpga", "edge")
    assert changes == {"pdk": ("ihp-sg13g2", "sky130"), "pilot": ("open-shuttle", "fpga")}
    same, nothing = st_mod.amend(new, {"pdk": "sky130"})
    assert same == new and nothing == {}


def test_amend_refuses_after_the_lock_gate_closes():
    state = st_mod.new_state(
        "p", "edge", "ihp-sg13g2", "open", (("G0", "review"), ("G1", "review"))
    )
    closed = st_mod.set_gate(state, "G1", GateState("waived", "review", NOW, ".npu/gates/G1.json"))
    with pytest.raises(StateError, match="G1 is waived"):
        st_mod.amend(closed, {"pdk": "sky130"})
    with pytest.raises(StateError, match="cannot amend 'project'"):
        st_mod.amend(state, {"project": "other"})
    with pytest.raises(StateError, match="'pdk' must be one of"):
        st_mod.amend(state, {"pdk": "tsmc3"})


# ---------------------------------------------------------------- update 1: decision fields

UPDATE1_KEYS = (
    "shuttle",
    "tile",
    "tracker",
    "automotive",
    "ci",
    "eda_vendor",
    "layout_version",
)


def test_update1_defaults_for_new_and_old_states():
    state = fresh()
    assert st_mod.DEFAULT_PDK == "sky130" and st_mod.PDKS[0] == "sky130"
    assert state.shuttle is None and state.tile == st_mod.Tile("estimate")
    assert (state.tracker, state.automotive, state.ci, state.eda_vendor) == (
        "markdown",
        False,
        "github",
        "undecided",
    )
    assert state.layout_version == 2
    data = st_mod.state_to_dict(state)
    assert data["tile"] == {"mode": "estimate"} and data["layout_version"] == 2
    for key in UPDATE1_KEYS:
        data.pop(key)
    assert st_mod.validate_state_data(data, ROOT) == ()
    old = st_mod.state_from_dict(data)
    assert old.layout_version == 1 and old.tile == st_mod.Tile("estimate")
    assert (old.tracker, old.automotive, old.ci, old.eda_vendor) == (
        "markdown",
        False,
        "github",
        "undecided",
    )


def test_update1_fields_round_trip():
    custom = st_mod.new_state(
        "p",
        "client",
        "gf180mcu",
        "open",
        GATES,
        shuttle="wafer-space-gf180",
        tile=st_mod.Tile("fixed", tiles="2x2", slots=2),
        tracker="linear",
        automotive=True,
        ci="none",
        eda_vendor="cadence",
        layout_version=1,
    )
    data = st_mod.state_to_dict(custom)
    assert data["tile"] == {"mode": "fixed", "tiles": "2x2", "slots": 2}
    assert data["automotive"] is True and data["shuttle"] == "wafer-space-gf180"
    assert st_mod.validate_state_data(data, ROOT) == ()
    assert st_mod.state_from_dict(data) == custom
    area = dataclasses.replace(custom, tile=st_mod.Tile("fixed", area_mm2=0.5))
    assert st_mod.state_to_dict(area)["tile"] == {"mode": "fixed", "area_mm2": 0.5}


@pytest.mark.parametrize(
    ("text", "tile"),
    [
        ("estimate", st_mod.Tile("estimate")),
        ("2x2", st_mod.Tile("fixed", tiles="2x2")),
        ("8x2", st_mod.Tile("fixed", tiles="8x2")),
        ("3x4", st_mod.Tile("fixed", tiles="3x4")),
        ("4x4", st_mod.Tile("fixed", tiles="4x4")),
        ("0.5mm2", st_mod.Tile("fixed", area_mm2=0.5)),
        ("3mm2", st_mod.Tile("fixed", area_mm2=3.0)),
    ],
)
def test_parse_tile(text, tile):
    assert st_mod.parse_tile(text) == tile


@pytest.mark.parametrize("text", ["5x5", "8x8", "big", "0mm2", "-1mm2", "", "2x2x2", "mm2"])
def test_parse_tile_rejects(text):
    with pytest.raises(ValueError, match="tile"):
        st_mod.parse_tile(text)


@pytest.mark.parametrize(
    ("tile", "described"),
    [
        (st_mod.Tile("estimate"), "estimate"),
        (st_mod.Tile("estimate", slots=2), "estimate, 2 slots"),
        (st_mod.Tile("fixed", tiles="2x2"), "2x2 tiles"),
        (st_mod.Tile("fixed", area_mm2=0.5, slots=1), "0.5 mm2, 1 slot"),
    ],
)
def test_describe_tile(tile, described):
    assert st_mod.describe_tile(tile) == described


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("tracker", "jira"),
        ("automotive", "yes"),
        ("ci", "gitlab"),
        ("eda_vendor", "ansys"),
        ("layout_version", 3),
        ("layout_version", True),
        ("shuttle", "has space"),
        ("tile", {"mode": "fixed"}),
        ("tile", {"mode": "fixed", "tiles": "2x2", "area_mm2": 1.0}),
        ("tile", {"mode": "estimate", "tiles": "2x2"}),
        ("tile", {"mode": "fixed", "tiles": "9x9"}),
        ("tile", {"mode": "estimate", "slots": 0}),
        ("tile", {"mode": "guess"}),
    ],
)
def test_schema_rejects_bad_update1_values(key, value):
    data = st_mod.state_to_dict(fresh())
    data[key] = value
    assert st_mod.validate_state_data(data, ROOT) != ()


def test_amend_update1_fields():
    state = fresh()
    new, changes = st_mod.amend(
        state,
        {
            "shuttle": "tinytapeout-sky130",
            "tile": st_mod.Tile("fixed", tiles="1x2"),
            "tracker": "github",
            "automotive": True,
            "ci": "none",
            "eda_vendor": "siemens",
        },
    )
    assert new.shuttle == "tinytapeout-sky130" and new.automotive is True
    assert changes["tile"] == (st_mod.Tile("estimate"), st_mod.Tile("fixed", tiles="1x2"))
    with pytest.raises(StateError, match="'automotive' must be one of"):
        st_mod.amend(state, {"automotive": "on"})
    with pytest.raises(StateError, match="'shuttle'"):
        st_mod.amend(state, {"shuttle": "a b"})
    with pytest.raises(StateError, match="cannot amend 'layout_version'"):
        st_mod.amend(state, {"layout_version": 1})
    with pytest.raises(StateError, match="'tile'"):
        st_mod.amend(state, {"tile": "2x2"})


def test_change_values_render_for_logs():
    assert st_mod.plain_value(st_mod.Tile("fixed", tiles="2x2")) == {
        "mode": "fixed",
        "tiles": "2x2",
    }
    assert st_mod.plain_value(True) is True and st_mod.plain_value(None) is None


@pytest.mark.parametrize(
    ("pdk", "tile", "problem"),
    [
        ("gf180mcu", st_mod.Tile("fixed", tiles="4x4"), None),
        ("gf180mcu", st_mod.Tile("fixed", tiles="8x2"), "tile 8x2 is not offered on gf180mcu"),
        ("sky130", st_mod.Tile("fixed", area_mm2=0.5), None),
        ("sky130", st_mod.Tile("estimate"), None),
    ],
)
def test_tile_pdk_problem(pdk, tile, problem):
    found = st_mod.tile_pdk_problem(pdk, tile)
    assert found is None if problem is None else found.startswith(problem)


def test_ip_licensing_is_a_business_model(plugin_root):
    state = st_mod.new_state("p", "client", "sky130", "open", (), business_model="ip-licensing")
    assert st_mod.validate_state_data(st_mod.state_to_dict(state), plugin_root) == ()
    assert st_mod.AMENDABLE["business_model"]("ip-licensing") is None
