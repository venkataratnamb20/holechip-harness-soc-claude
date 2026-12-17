"""Fixture contract tests: the good project passes everything, the bad one fails as documented.

The fixtures double as reference examples for skill authors, so these tests
pin what each one demonstrates.
"""

from __future__ import annotations

import pytest

from npu_harness import checks, gates, layout, schema, validators
from npu_harness.layout import HEADERS
from npu_harness.tables import find_tables, row_records
from tests.conftest import FIXTURES, PLUGIN_ROOT

GOOD = FIXTURES / "phase1_good"
BAD = FIXTURES / "phase1_bad"


def results(project, gate_id):
    defs = gates.read_gates(project, PLUGIN_ROOT)
    gate = gates.gate_by_id(defs, gate_id)
    snap = checks.read_snapshot(project, PLUGIN_ROOT, gate.artifacts)
    return {r.id: r for r in gates.run_gate(gate, snap)}


@pytest.mark.parametrize("gate_id", ["G0", "G1", "G2"])
def test_good_fixture_passes_every_gate(gate_id):
    failed = [r for r in results(GOOD, gate_id).values() if not r.passed]
    assert failed == []


def test_good_fixture_documents_validate_cleanly():
    for rel in layout.phase1_documents():
        text = (GOOD / rel).read_text(encoding="utf-8")
        assert validators.validate_document(rel, text) == (), rel


@pytest.mark.parametrize(
    ("path", "kind", "schema_name"),
    [
        ("docs/requirements/srs.md", "srs", "requirement"),
        ("docs/requirements/target-spec-sheet.md", "spec", "spec-row"),
        ("docs/competition/competitors.md", "competitor", "competitor-row"),
    ],
)
def test_good_fixture_rows_match_row_schemas(path, kind, schema_name):
    row_schema = schema.load_schema(schema_name, PLUGIN_ROOT)
    tables = find_tables((GOOD / path).read_text(encoding="utf-8"), HEADERS[kind])
    records = [dict(r) for t in tables for r in row_records(t)]
    assert records
    for record in records:
        assert schema.validate(record, row_schema) == (), record


def test_bad_fixture_rows_fail_row_schemas():
    row_schema = schema.load_schema("requirement", PLUGIN_ROOT)
    tables = find_tables((BAD / "docs/requirements/srs.md").read_text(), HEADERS["srs"])
    failing = [
        r["ID"] for t in tables for r in row_records(t) if schema.validate(dict(r), row_schema)
    ]
    # The duplicate REQ-PERF-001 row is schema-valid: duplicates and dangling
    # references are caught by the validators and the trace, not the row schema.
    assert failing == ["REQ-PERF-001", "REQ-PWR-001", "REQ-FOO-001"]


@pytest.mark.parametrize(
    ("gate_id", "expected_failures"),
    [
        ("G0", {"state_valid", "toolchain_lock"}),
        (
            "G1",
            {
                "artifacts_exist",
                "state_valid",
                "ideas_valid",
                "workloads_valid",
                "mrd_valid",
                "mrd_differentiators",
                "competitors_valid",
                "scorecard_valid",
                "no_placeholders",
            },
        ),
        (
            "G2",
            {
                "state_valid",
                "prd_valid",
                "srs_valid",
                "spec_valid",
                "budget_valid",
                "trace_complete",
                "no_placeholders",
            },
        ),
    ],
)
def test_bad_fixture_fails_the_documented_checks(gate_id, expected_failures):
    failed = {cid for cid, r in results(BAD, gate_id).items() if not r.passed}
    assert failed == expected_failures


def test_bad_fixture_shows_budget_and_example_defects():
    g2 = results(BAD, "G2")
    assert "children of 'NPU chip'" in g2["budget_valid"].detail
    assert "parent 'NPU' has no row" in g2["budget_valid"].detail
    assert "interfaces.md row Debug (EXAMPLE row): template example row left in" in (
        g2["no_placeholders"].detail
    )


# ---------------------------------------------------------------- update 1: layout-2 fixtures

GOOD_V2 = FIXTURES / "phase1_good_v2"
BAD_V2 = FIXTURES / "phase1_bad_v2"
V2 = layout.layout_for(2)


@pytest.mark.parametrize("gate_id", ["G0", "G1", "G2"])
def test_good_v2_fixture_passes_every_gate(gate_id):
    assert [r for r in results(GOOD_V2, gate_id).values() if not r.passed] == []


def test_good_v2_documents_are_the_v1_documents_plus_versioning():
    for v1_path, v2_path in zip(layout.ARTIFACTS, V2.artifacts, strict=True):
        later = ("S4", "S5", "S6", "S7", "S8")  # stage-2 and stage-3 documents
        if v2_path.path not in V2.versioned_documents() or v2_path.stage in later:
            continue
        text = (GOOD_V2 / v2_path.path).read_text(encoding="utf-8")
        assert validators.validate_document(v2_path.path, text) == (), v2_path.path
        assert validators.versioning_issues(v2_path.path, text) == (), v2_path.path
        assert (GOOD / v1_path.path).is_file()


def test_good_v2_records_hold_versions_and_digests():
    import json

    from npu_harness import integrity

    state = json.loads((GOOD_V2 / ".npu" / "state.json").read_text())
    assert state["layout_version"] == 2
    for gid in ("G0", "G1", "G2"):
        record = json.loads((GOOD_V2 / ".npu" / "gates" / f"{gid}.json").read_text())
        assert state["gates"][gid]["frozen_digest"] == integrity.record_digest(record)
    g2 = json.loads((GOOD_V2 / ".npu" / "gates" / "G2.json").read_text())
    assert set(g2["doc_versions"]) == {
        path for path in V2.stage_artifacts("S3") if path in V2.versioned_documents()
    }


@pytest.mark.parametrize(
    ("gate_id", "extra"),
    [("G0", set()), ("G1", {"docs_versioned"}), ("G2", {"docs_versioned"})],
)
def test_bad_v2_fixture_fails_like_v1_plus_versioning(gate_id, extra):
    v1 = {cid for cid, r in results(BAD, gate_id).items() if not r.passed}
    v2 = {cid for cid, r in results(BAD_V2, gate_id).items() if not r.passed}
    assert v2 == v1 | extra
    if extra:
        detail = results(BAD_V2, gate_id)["docs_versioned"].detail
        assert ("ideation.md" if gate_id == "G1" else "srs.md") in detail
