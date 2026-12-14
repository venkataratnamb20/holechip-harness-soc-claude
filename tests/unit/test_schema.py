"""Tests for the stdlib JSON Schema subset validator and the shipped schemas."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import schema

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    ("type_name", "good", "bad"),
    [
        ("string", "x", 1),
        ("integer", 3, 3.5),
        ("integer", 3, True),
        ("number", 3.5, "3"),
        ("number", 2, False),
        ("boolean", True, 1),
        ("null", None, 0),
        ("object", {}, []),
        ("array", [], {}),
    ],
)
def test_types(type_name, good, bad):
    sch = {"type": type_name}
    assert schema.validate(good, sch) == ()
    assert schema.validate(bad, sch) != ()


def test_type_list_and_unknown_type():
    assert schema.validate(None, {"type": ["string", "null"]}) == ()
    assert schema.validate(1, {"type": ["string", "null"]}) == ("$: expected string or null",)
    assert schema.validate(1, {"type": "decimal"}) == ("$: expected decimal",)


def test_object_keywords():
    sch = {
        "type": "object",
        "required": ["a"],
        "properties": {"a": {"type": "integer"}},
        "patternProperties": {"^x-": {"type": "string"}},
        "additionalProperties": False,
    }
    assert schema.validate({"a": 1, "x-y": "z"}, sch) == ()
    errors = schema.validate({"x-y": 2, "b": 1}, sch)
    assert errors == (
        "$: missing required property 'a'",
        "$.x-y: expected string",
        "$: unexpected property 'b'",
    )


def test_additional_properties_default_allows_unknown_keys():
    assert schema.validate({"zzz": 1}, {"type": "object", "properties": {"a": {}}}) == ()


def test_additional_properties_schema():
    sch = {"type": "object", "additionalProperties": {"type": "integer"}}
    assert schema.validate({"a": 1}, sch) == ()
    assert schema.validate({"a": "1"}, sch) == ("$.a: expected integer",)


def test_array_keywords():
    sch = {"type": "array", "items": {"type": "string"}, "minItems": 1}
    assert schema.validate(["a"], sch) == ()
    assert schema.validate([], sch) == ("$: expected at least 1 items",)
    assert schema.validate(["a", 2], sch) == ("$[1]: expected string",)


def test_scalar_keywords():
    assert schema.validate("b", {"enum": ["a", "b"]}) == ()
    assert schema.validate("c", {"enum": ["a", "b"]}) == ("$: 'c' is not one of ['a', 'b']",)
    assert schema.validate(1, {"const": 1}) == ()
    assert schema.validate(2, {"const": 1}) == ("$: expected 1",)
    assert schema.validate("S12", {"pattern": "^S[0-9]+$"}) == ()
    assert schema.validate("X", {"pattern": "^S[0-9]+$"}) == ("$: 'X' does not match ^S[0-9]+$",)
    assert schema.validate(5, {"minimum": 1, "maximum": 5}) == ()
    assert schema.validate(0, {"minimum": 1}) == ("$: 0 is below the minimum 1",)
    assert schema.validate(6, {"maximum": 5}) == ("$: 6 is above the maximum 5",)
    assert schema.validate("", {"minLength": 1}) == ("$: expected at least 1 characters",)


def test_keywords_skip_wrong_types():
    assert schema.validate(5, {"pattern": "x", "properties": {}, "items": {}, "minLength": 2}) == ()


def test_local_refs():
    sch = {
        "$defs": {"n": {"type": "integer"}},
        "type": "object",
        "properties": {"a": {"$ref": "#/$defs/n"}},
    }
    assert schema.validate({"a": 1}, sch) == ()
    assert schema.validate({"a": "x"}, sch) == ("$.a: expected integer",)


def test_unsupported_ref_raises():
    with pytest.raises(schema.SchemaError):
        schema.validate(1, {"$ref": "http://example.com/s.json"})


def test_load_schema_and_shipped_schemas_are_valid_json():
    for name in ("state", "gate-record", "requirement", "spec-row", "competitor-row"):
        loaded = schema.load_schema(name, ROOT)
        assert loaded["$schema"] == "https://json-schema.org/draft/2020-12/schema"
        assert json.dumps(loaded)


def test_state_schema_accepts_contract_example():
    example = {
        "schema_version": 1,
        "project": "my-npu",
        "profile": "edge",
        "pdk": "ihp-sg13g2",
        "flow": "open",
        "stage": "S1",
        "active": None,
        "gates": {
            "G0": {
                "status": "passed",
                "mode": "review",
                "decided_at": "2026-12-14T10:00:00Z",
                "record": ".npu/gates/G0.json",
            },
            "G1": {"status": "open", "mode": "review", "decided_at": None, "record": None},
        },
        "frozen": [],
        "eco": [
            {
                "id": "ECO-001",
                "paths": ["docs/requirements/srs.md"],
                "status": "open",
                "reason": "x",
            }
        ],
    }
    state_schema = schema.load_schema("state", ROOT)
    assert schema.validate(example, state_schema) == ()
    example["stage"] = "S99"
    example["gates"]["G13"] = example["gates"]["G1"]
    assert len(schema.validate(example, state_schema)) == 2


def test_gate_record_schema():
    record = {
        "gate": "G1",
        "decision": "pass",
        "mode": "review",
        "reviewer": "alice",
        "decided_at": "2026-12-14T10:00:00Z",
        "checks": [{"id": "artifacts_exist", "passed": True, "detail": "ok"}],
        "notes": "",
    }
    sch = schema.load_schema("gate-record", ROOT)
    assert schema.validate(record, sch) == ()
    record["decision"] = "maybe"
    assert schema.validate(record, sch) != ()


@given(st.recursive(st.none() | st.booleans() | st.integers() | st.text(), lambda c: st.lists(c)))
def test_empty_schema_accepts_everything(value):
    assert schema.validate(value, {}) == ()
