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
    assert "interfaces.md row Debug (example row): template example row left in" in (
        g2["no_placeholders"].detail
    )
