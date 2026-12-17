"""Tests for run records (Phase 2 contract section 5.1)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import runs

DIGEST = "a" * 64
OTHER = "b" * 64


def _record(**changes: object) -> runs.RunRecord:
    fields = {
        "kind": "sweep",
        "engine": "builtin",
        "engine_version": "1",
        "inputs": {"perf/arch.toml": DIGEST},
        "params": {"point": "DP-01"},
        "ok": True,
        "results": {"best": "DP-01"},
        "created": "2026-12-16T10:00:00Z",
    }
    fields.update(changes)
    return runs.new_record(**fields)  # type: ignore[arg-type]


# --------------------------------------------------------------------------
# IDs
# --------------------------------------------------------------------------

_inputs = st.dictionaries(
    st.text("abcdefgh/._", min_size=1, max_size=12),
    st.sampled_from([DIGEST, OTHER]),
    max_size=4,
)
_params = st.dictionaries(st.text("abc", min_size=1, max_size=4), st.integers(), max_size=3)


@given(kind=st.sampled_from(runs.KINDS), inputs=_inputs, params=_params)
def test_run_id_is_deterministic_and_well_formed(kind, inputs, params):
    first = runs.run_id(kind, "builtin", "1", inputs, params)
    assert first == runs.run_id(kind, "builtin", "1", dict(inputs), dict(params))
    assert runs.is_run_id(first)
    assert first.startswith("RUN-") and len(first) == 14


@given(inputs=_inputs, params=_params)
def test_run_id_changes_with_identity_fields(inputs, params):
    base = runs.run_id("sweep", "builtin", "1", inputs, params)
    assert base != runs.run_id("kpi", "builtin", "1", inputs, params)
    assert base != runs.run_id("sweep", "timeloop", "1", inputs, params)
    assert base != runs.run_id("sweep", "builtin", "2", inputs, params)
    assert base != runs.run_id("sweep", "builtin", "1", {**inputs, "zz": DIGEST}, params)


def test_run_id_matches_the_documented_hash():
    identity = {
        "engine": "builtin",
        "engine_version": "1",
        "inputs": {"perf/arch.toml": DIGEST},
        "kind": "sweep",
        "params": {},
    }
    text = json.dumps(identity, sort_keys=True, separators=(",", ":"))
    expected = "RUN-" + hashlib.sha256(text.encode()).hexdigest()[:10]
    assert runs.run_id("sweep", "builtin", "1", {"perf/arch.toml": DIGEST}, {}) == expected


def test_run_id_ignores_created_and_results():
    assert _record(created="2027-01-01T00:00:00Z").id == _record().id
    assert _record(results={"best": "DP-09"}, ok=False).id == _record().id


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("RUN-0123456789", True),
        ("RUN-abcdef0123", True),
        ("RUN-ABCDEF0123", False),
        ("RUN-012345678", False),
        ("RUN-01234567890", False),
        ("run-0123456789", False),
    ],
)
def test_is_run_id(text, expected):
    assert runs.is_run_id(text) is expected


def test_run_path():
    assert runs.run_path("RUN-0123456789") == "perf/runs/RUN-0123456789.json"
    with pytest.raises(runs.RunError, match="not a run ID"):
        runs.run_path("RUN-xyz")


def test_new_record_rejects_an_unknown_kind():
    with pytest.raises(runs.RunError, match="kind 'bogus' must be one of"):
        _record(kind="bogus")


# --------------------------------------------------------------------------
# Serialisation
# --------------------------------------------------------------------------


def test_record_round_trips_through_a_dict():
    record = _record()
    data = runs.record_to_dict(record)
    assert data["schema_version"] == runs.SCHEMA_VERSION
    assert list(data) == [
        "schema_version",
        "id",
        "kind",
        "engine",
        "engine_version",
        "created",
        "inputs",
        "params",
        "ok",
        "results",
    ]
    assert runs.record_from_dict(json.loads(json.dumps(data))) == record


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"schema_version": 2}, "schema_version must be 1"),
        ({"id": "RUN-zz"}, "id 'RUN-zz' is not a run ID"),
        ({"kind": "other"}, "kind 'other' must be one of"),
        ({"engine": ""}, "engine must be a non-empty string"),
        ({"engine_version": 1}, "engine_version must be a string"),
        ({"created": None}, "created must be a string"),
        ({"inputs": []}, "inputs must be an object"),
        ({"inputs": {"a": "short"}}, "inputs['a'] must be a SHA-256"),
        ({"params": []}, "params must be an object"),
        ({"ok": "yes"}, "ok must be true or false"),
        ({"results": []}, "results must be an object"),
        ({"id": "RUN-0000000000"}, "does not match its kind, engine, inputs and params"),
    ],
)
def test_record_from_dict_reports_the_first_problem(change, message):
    data = {**runs.record_to_dict(_record()), **change}
    with pytest.raises(runs.RunError, match=message.replace("[", r"\[").replace("]", r"\]")):
        runs.record_from_dict(data)


def test_record_from_dict_needs_an_object_with_every_field():
    with pytest.raises(runs.RunError, match="a run record must be a JSON object"):
        runs.record_from_dict([])
    data = runs.record_to_dict(_record())
    del data["results"]
    with pytest.raises(runs.RunError, match="missing field: results"):
        runs.record_from_dict(data)


# --------------------------------------------------------------------------
# Staleness
# --------------------------------------------------------------------------


def test_stale_inputs_lists_changed_and_missing_files():
    record = _record(inputs={"perf/arch.toml": DIGEST, "perf/model.toml": DIGEST})
    assert runs.stale_inputs(record, {"perf/arch.toml": DIGEST, "perf/model.toml": DIGEST}) == ()
    assert runs.stale_inputs(record, {"perf/arch.toml": OTHER, "perf/model.toml": DIGEST}) == (
        "perf/arch.toml",
    )
    assert runs.stale_inputs(record, {"perf/arch.toml": DIGEST}) == ("perf/model.toml",)


@given(inputs=_inputs)
def test_a_record_is_fresh_against_its_own_digests(inputs):
    record = _record(inputs=inputs)
    assert runs.stale_inputs(record, inputs) == ()


# --------------------------------------------------------------------------
# Snapshot parsing and file I/O
# --------------------------------------------------------------------------


def test_parse_records_keeps_valid_records_and_reports_the_rest():
    good = _record()
    files = {
        runs.run_path(good.id): json.dumps(runs.record_to_dict(good)),
        "perf/runs/RUN-1111111111.json": "{not json",
        "perf/runs/RUN-2222222222.json": json.dumps(runs.record_to_dict(_record(engine="x"))),
        "perf/runs/notes.json": "{}",
        "perf/model.toml": "",
    }
    records, problems = runs.parse_records(files)
    assert records == {good.id: good}
    assert set(problems) == {"perf/runs/RUN-1111111111.json", "perf/runs/RUN-2222222222.json"}
    assert "not valid JSON" in problems["perf/runs/RUN-1111111111.json"]
    assert "file name does not match its id" in problems["perf/runs/RUN-2222222222.json"]


def test_write_and_read_records(tmp_path: Path):
    record = _record()
    path = runs.write_record(tmp_path, record)
    assert path == tmp_path / runs.run_path(record.id)
    assert path.read_text(encoding="utf-8").endswith("}\n")
    (tmp_path / runs.RUN_DIR / "RUN-3333333333.json").write_text("[]", encoding="utf-8")
    (tmp_path / runs.RUN_DIR / "README.md").write_text("x", encoding="utf-8")
    assert runs.record_paths(tmp_path) == tuple(
        sorted((runs.run_path(record.id), "perf/runs/RUN-3333333333.json"))
    )
    records, problems = runs.read_records(tmp_path)
    assert records == {record.id: record}
    assert list(problems) == ["perf/runs/RUN-3333333333.json"]


def test_read_records_reports_an_unreadable_file(tmp_path: Path):
    bad = tmp_path / runs.RUN_DIR / "RUN-4444444444.json"
    bad.parent.mkdir(parents=True)
    bad.write_bytes(b"\xff\xfe")
    records, problems = runs.read_records(tmp_path)
    assert records == {}
    assert "unreadable" in problems["perf/runs/RUN-4444444444.json"]


def test_record_paths_without_a_run_folder(tmp_path: Path):
    assert runs.record_paths(tmp_path) == ()


# --------------------------------------------------------------------------
# Run stores: perf/runs (performance kinds) and eda/runs (EDA kinds)
# --------------------------------------------------------------------------


def test_each_kind_has_a_home_store():
    assert runs.RUN_DIRS == (runs.RUN_DIR, runs.EDA_RUN_DIR) == ("perf/runs", "eda/runs")
    assert runs.KINDS == runs.PERF_KINDS + runs.EDA_KINDS
    assert runs.EDA_KINDS == ("lint", "sim", "synth", "dftcheck", "ttcheck")
    assert {k: runs.store_of(k) for k in ("sweep", "import", "lint", "ttcheck")} == {
        "sweep": "perf/runs",
        "import": "perf/runs",
        "lint": "eda/runs",
        "ttcheck": "eda/runs",
    }
    with pytest.raises(runs.RunError, match="kind 'bogus' must be one of"):
        runs.store_of("bogus")


@given(kind=st.sampled_from(runs.EDA_KINDS), inputs=_inputs, params=_params)
def test_an_eda_record_round_trips_through_its_store(kind, inputs, params):
    record = _record(kind=kind, engine="npu-eda", inputs=inputs, params=params)
    rel = runs.run_path(record.id, runs.EDA_RUN_DIR)
    assert rel == f"eda/runs/{record.id}.json"
    files = {rel: json.dumps(runs.record_to_dict(record))}
    assert runs.parse_records(files, runs.EDA_RUN_DIR) == ({record.id: record}, {})
    # The performance store does not read files of the EDA store.
    assert runs.parse_records(files) == ({}, {})


def test_write_record_uses_the_home_store_of_its_kind(tmp_path: Path):
    lint = _record(kind="lint", engine="npu-eda", inputs={"rtl/a.sv": DIGEST})
    path = runs.write_record(tmp_path, lint)
    assert path == tmp_path / "eda" / "runs" / f"{lint.id}.json"
    imported = _record(kind="import", params={"tool": "tt-gds"})
    assert runs.write_record(tmp_path, imported, runs.EDA_RUN_DIR).parent == path.parent
    assert runs.record_paths(tmp_path) == ()
    assert runs.record_paths(tmp_path, runs.EDA_RUN_DIR) == tuple(
        sorted((f"eda/runs/{lint.id}.json", f"eda/runs/{imported.id}.json"))
    )
    records, problems = runs.read_records(tmp_path, runs.EDA_RUN_DIR)
    assert (records, problems) == ({lint.id: lint, imported.id: imported}, {})
    with pytest.raises(runs.RunError, match="kind 'lint' belongs in eda/runs/"):
        runs.write_record(tmp_path, lint, runs.RUN_DIR)


def test_a_record_in_the_wrong_store_is_a_problem():
    lint = _record(kind="lint")
    sweep = _record()
    files = {
        f"perf/runs/{lint.id}.json": json.dumps(runs.record_to_dict(lint)),
        f"eda/runs/{sweep.id}.json": json.dumps(runs.record_to_dict(sweep)),
    }
    assert runs.parse_records(files) == (
        {},
        {f"perf/runs/{lint.id}.json": "kind 'lint' belongs in eda/runs/"},
    )
    assert runs.parse_records(files, runs.EDA_RUN_DIR) == (
        {},
        {f"eda/runs/{sweep.id}.json": "kind 'sweep' belongs in perf/runs/"},
    )


def test_an_unknown_store_is_refused(tmp_path: Path):
    with pytest.raises(runs.RunError, match="'tmp/runs' is not a run store"):
        runs.run_path("RUN-0123456789", "tmp/runs")
    with pytest.raises(runs.RunError, match="not a run store"):
        runs.record_paths(tmp_path, "tmp/runs")


def test_input_digests_hash_existing_files_only(tmp_path: Path):
    (tmp_path / "perf").mkdir()
    (tmp_path / "perf" / "arch.toml").write_text("x = 1\n", encoding="utf-8")
    expected = hashlib.sha256(b"x = 1\n").hexdigest()
    assert runs.input_digests(tmp_path, ["perf/arch.toml", "perf/missing.toml"]) == {
        "perf/arch.toml": expected
    }
