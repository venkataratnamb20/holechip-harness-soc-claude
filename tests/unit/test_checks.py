"""Unit tests for the gate check registry (npu_harness.checks)."""

from __future__ import annotations

import json

import pytest

from npu_harness import checks, schema
from npu_harness.layout import TRACEABILITY_PATH

G0 = (".npu/state.json", "CLAUDE.md", "config/toolchain.lock")


@pytest.fixture
def snap(good_project, plugin_root):
    return checks.read_snapshot(good_project, plugin_root)


def test_registry_has_every_contract_check():
    assert set(checks.REGISTRY) == {
        "artifacts_exist",
        "state_valid",
        "toolchain_lock",
        "ideas_valid",
        "workloads_valid",
        "mrd_valid",
        "mrd_differentiators",
        "competitors_valid",
        "scorecard_valid",
        "prd_valid",
        "srs_valid",
        "spec_valid",
        "budget_valid",
        "trace_complete",
        "frozen_intact",
        "no_placeholders",
        "business_case_refreshed",
    }
    assert all(spec.id == cid for cid, spec in checks.REGISTRY.items())
    assert [cid for cid, spec in checks.REGISTRY.items() if spec.advisory] == [
        "business_case_refreshed"
    ]


def test_every_check_passes_on_the_good_fixture(snap):
    for cid, spec in checks.REGISTRY.items():
        passed, detail = spec.func(snap, G0 if cid == "artifacts_exist" else tuple(snap.files))
        assert passed, f"{cid}: {detail}"


def test_read_snapshot_skips_unreadable_and_missing(tmp_path, plugin_root):
    (tmp_path / "CLAUDE.md").mkdir()
    snap = checks.read_snapshot(tmp_path, plugin_root, extra=("nope.md",))
    assert "CLAUDE.md" not in snap.files
    assert snap.state_schema["title"].startswith("npu project state")


def test_artifacts_exist(snap):
    ok, detail = checks.artifacts_exist(snap, G0)
    assert ok and "3 artifacts present" in detail
    empty = checks.with_files(snap, {"CLAUDE.md": "  \n"})
    ok, detail = checks.artifacts_exist(empty, G0 + ("docs/missing.md",))
    assert not ok
    assert "missing: docs/missing.md" in detail and "empty: CLAUDE.md" in detail
    assert checks.artifacts_exist(snap, ("docs/missing.md",)) == (False, "missing: docs/missing.md")
    assert checks.artifacts_exist(empty, ("CLAUDE.md",)) == (False, "empty: CLAUDE.md")


def test_state_valid_failures(snap):
    assert checks.state_valid(checks.with_files(snap, {".npu/state.json": None}), ())[0] is False
    bad_json = checks.with_files(snap, {".npu/state.json": "{"})
    assert "not valid JSON" in checks.state_valid(bad_json, ())[1]
    data = json.loads(snap.files[".npu/state.json"])
    data["stage"] = "S99"
    bad_schema = checks.with_files(snap, {".npu/state.json": json.dumps(data)})
    ok, detail = checks.state_valid(bad_schema, ())
    assert not ok and "S99" in detail


def test_toolchain_lock_check(snap):
    assert checks.toolchain_lock(snap, ())[0]
    missing = checks.with_files(snap, {"config/toolchain.lock": None})
    assert checks.toolchain_lock(missing, ()) == (
        False,
        "config/toolchain.lock is missing; run `npu-state doctor --write-lock`",
    )


def test_table_checks_report_missing_files_and_errors(snap):
    gone = checks.with_files(snap, {"docs/business/ideation.md": None})
    assert checks.ideas_valid(gone, ()) == (False, "docs/business/ideation.md is missing")
    broken = checks.with_files(
        snap,
        {
            "docs/business/ideation.md": snap.files["docs/business/ideation.md"].replace(
                "| Pursue |", "| Maybe |"
            ),
        },
    )
    ok, detail = checks.ideas_valid(broken, ())
    assert not ok
    assert detail.startswith("2 errors in docs/business/ideation.md")


def test_error_summary_truncates():
    issues = tuple(checks.validators.Issue("p.md", n, "r", f"m{n}") for n in range(6))
    text = checks.summarise("p.md", issues)
    assert text.startswith("6 errors in p.md")
    assert "(+3 more)" in text


def test_mrd_differentiators(snap):
    text = snap.files["docs/business/mrd.md"].split("## Differentiators")[0]
    ok, detail = checks.mrd_differentiators(
        checks.with_files(snap, {"docs/business/mrd.md": text}), ()
    )
    assert not ok and "0 bullet" in detail
    gone = checks.with_files(snap, {"docs/business/mrd.md": None})
    assert checks.mrd_differentiators(gone, ())[0] is False


def test_competitors_valid_includes_benchmarks(snap):
    bench = snap.files["docs/competition/benchmarks.md"].replace("| Medium |", "| Meh |", 1)
    ok, detail = checks.competitors_valid(
        checks.with_files(snap, {"docs/competition/benchmarks.md": bench}), ()
    )
    assert not ok and "benchmarks.md" in detail


def test_scorecard_valid_needs_weighted_totals(snap):
    text = snap.files["docs/competition/scorecard.md"].replace("## Weighted totals", "## Totals")
    ok, detail = checks.scorecard_valid(
        checks.with_files(snap, {"docs/competition/scorecard.md": text}), ()
    )
    assert not ok and "Weighted totals" in detail


def test_spec_valid_covers_satellite_tables(snap):
    text = snap.files["docs/requirements/interfaces.md"].replace("REQ-IF-001 |", "IF-1 |", 1)
    changed = checks.with_files(snap, {"docs/requirements/interfaces.md": text})
    ok, detail = checks.spec_valid(changed, ())
    assert not ok and "interfaces.md" in detail


def test_no_placeholders(snap):
    text = snap.files["docs/business/business-case.md"] + "\nRevenue: TBD\n"
    changed = checks.with_files(snap, {"docs/business/business-case.md": text})
    ok, detail = checks.no_placeholders(changed, ("docs/business/business-case.md", "CLAUDE.md"))
    assert not ok and "business-case.md" in detail
    assert checks.no_placeholders(snap, ("docs/business/business-case.md",)) == (
        True,
        "no placeholders or example rows in 1 documents",
    )


def test_trace_complete_failures(snap):
    stale = checks.with_files(snap, {"docs/requirements/traceability.md": "# old\n"})
    ok, detail = checks.trace_complete(stale, ())
    assert not ok and "stale" in detail
    missing = checks.with_files(snap, {"docs/requirements/traceability.md": None})
    assert "missing" in checks.trace_complete(missing, ())[1]
    srs = snap.files["docs/requirements/srs.md"].replace("| PR-003 |", "| PR-099 |")
    dangling = checks.with_files(snap, {"docs/requirements/srs.md": srs})
    ok, detail = checks.trace_complete(dangling, ())
    assert not ok and "REQ-IF-001 -> PR-099" in detail
    budget = snap.files["docs/requirements/ppa-budget.md"].replace("REQ-MEM-001", "REQ-PERF-777")
    ok, detail = checks.trace_complete(
        checks.with_files(snap, {"docs/requirements/ppa-budget.md": budget}), ()
    )
    assert not ok and "REQ-PERF-777" in detail


def test_trace_complete_reports_warnings_but_passes(snap):
    row = (
        "| MR-005 | Keep model weights confidential on the device | Edge devices | Could "
        "| IDEA-01 |"
    )
    extra = "| MR-006 | Extra | Edge devices | Could | IDEA-01 |"
    mrd = snap.files["docs/business/mrd.md"].replace(row, row + "\n" + extra)
    changed = checks.with_files(snap, {"docs/business/mrd.md": mrd})
    from npu_harness import trace

    report = checks.trace_report(changed.files)
    matrix = trace.render_matrix(report)
    changed = checks.with_files(changed, {"docs/requirements/traceability.md": matrix})
    ok, detail = checks.trace_complete(changed, ())
    assert ok
    assert "MR-006" in detail


def test_state_schema_is_loaded(snap):
    assert schema.validate({}, snap.state_schema) != ()
    assert TRACEABILITY_PATH in snap.files


def test_no_placeholders_flags_template_example_rows(snap):
    srs = snap.files["docs/requirements/srs.md"].replace(
        "| [Prod] Decode rate | The NPU shall", "| EXAMPLE: decode rate | The NPU shall"
    )
    mrd = snap.files["docs/business/mrd.md"].replace(
        "| MR-005 | Keep model", "| MR-005 | (example row) Keep model"
    )
    changed = checks.with_files(
        snap, {"docs/requirements/srs.md": srs, "docs/business/mrd.md": mrd}
    )
    paths = ("docs/requirements/srs.md", "docs/business/mrd.md")
    ok, detail = checks.no_placeholders(changed, paths)
    assert not ok
    assert "srs.md row REQ-PERF-001: template example row left in" in detail
    assert "mrd.md row MR-005: template example row left in" in detail


def test_no_placeholders_truncates_long_reports(snap):
    rows = "".join(f"| MR-{n:03d} | example | s | Must | [S1] |\n" for n in range(10, 16))
    text = "| ID | Need | Segment | Priority | Evidence |\n| - | - | - | - | - |\n" + rows
    changed = checks.with_files(snap, {"docs/business/mrd.md": text + "TODO\n"})
    ok, detail = checks.no_placeholders(changed, ("docs/business/mrd.md",))
    assert not ok
    assert detail.endswith("(+3 more)")
    assert "placeholder at docs/business/mrd.md:9" in detail


def test_budget_valid(snap):
    assert checks.budget_valid(snap, ()) == (True, "8 budget rows in 2 trees are consistent")
    path = "docs/requirements/ppa-budget.md"
    assert checks.budget_valid(checks.with_files(snap, {path: None}), ()) == (
        False,
        f"{path} is missing",
    )
    bad_req = snap.files[path].replace("| REQ-MEM-001 |", "| MEM-1 |", 1)
    ok, detail = checks.budget_valid(checks.with_files(snap, {path: bad_req}), ())
    assert not ok and "[refs]" in detail
    over = snap.files[path].replace(
        "| PCIe endpoint | Typical decode power (production) | 0.25 |",
        "| PCIe endpoint | Typical decode power (production) | 0.5 |",
    )
    ok, detail = checks.budget_valid(checks.with_files(snap, {path: over}), ())
    assert not ok
    assert detail.startswith(f"1 budget violations in {path}: children of 'NPU chip'")


# ---------------------------------------------------------------- fix round: unreadable files


def test_unreadable_files_are_reported_as_unreadable(good_project, plugin_root):
    (good_project / "docs" / "business" / "mrd.md").write_bytes(b"\xff\xfe broken")
    (good_project / "CLAUDE.md").unlink()
    (good_project / "CLAUDE.md").mkdir()
    snap = checks.read_snapshot(good_project, plugin_root)
    assert snap.unreadable["docs/business/mrd.md"] == "not valid UTF-8"
    assert snap.unreadable["CLAUDE.md"] == "is a directory"
    ok, detail = checks.artifacts_exist(snap, ("docs/business/mrd.md", "CLAUDE.md", "nope.md"))
    assert not ok
    assert detail == (
        "missing: nope.md; unreadable: docs/business/mrd.md (not valid UTF-8), "
        "CLAUDE.md (is a directory)"
    )
    assert checks.mrd_valid(snap, ()) == (
        False,
        "docs/business/mrd.md is unreadable: not valid UTF-8",
    )
    assert checks.mrd_differentiators(snap, ())[1] == (
        "docs/business/mrd.md is unreadable: not valid UTF-8"
    )


def test_unreadable_other_os_errors(good_project, plugin_root, monkeypatch):
    real = type(good_project).read_text

    def deny(self, *args, **kwargs):
        if self.name == "ideation.md":
            raise PermissionError("permission denied")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(type(good_project), "read_text", deny)
    snap = checks.read_snapshot(good_project, plugin_root)
    assert snap.unreadable["docs/business/ideation.md"] == "permission denied"


def test_state_lock_and_budget_report_unreadable(snap):
    broken = checks.Snapshot(
        snap.files,
        snap.state_schema,
        unreadable={
            ".npu/state.json": "not valid UTF-8",
            "config/toolchain.lock": "is a directory",
            "docs/requirements/ppa-budget.md": "not valid UTF-8",
        },
    )
    files = {k: v for k, v in snap.files.items() if k not in broken.unreadable}
    broken = checks.Snapshot(files, snap.state_schema, broken.unreadable)
    assert checks.state_valid(broken, ())[1] == ".npu/state.json is unreadable: not valid UTF-8"
    assert (
        checks.toolchain_lock(broken, ())[1]
        == "config/toolchain.lock is unreadable: is a directory"
    )
    assert "unreadable" in checks.budget_valid(broken, ())[1]


# ---------------------------------------------------------------- fix round: records


def test_state_valid_needs_matching_gate_records(snap):
    assert checks.state_valid(snap, ())[0]
    without = checks.with_files(snap, {".npu/gates/G1.json": None})
    assert checks.state_valid(without, ()) == (
        False,
        "G1 is passed but .npu/gates/G1.json is missing",
    )
    record = json.loads(snap.files[".npu/gates/G2.json"])
    record["decision"] = "fail"
    mismatch = checks.with_files(snap, {".npu/gates/G2.json": json.dumps(record)})
    assert checks.state_valid(mismatch, ()) == (
        False,
        "G2 is passed but .npu/gates/G2.json records decision 'fail'",
    )
    garbage = checks.with_files(snap, {".npu/gates/G0.json": "{oops"})
    assert checks.state_valid(garbage, ()) == (
        False,
        "G0 is passed but .npu/gates/G0.json is not a valid gate record",
    )


def test_frozen_intact(snap):
    ok, detail = checks.frozen_intact(snap, ())
    assert ok and detail.startswith("frozen files unchanged (")
    changed = checks.Snapshot(
        snap.files,
        snap.state_schema,
        snap.unreadable,
        dict(snap.digests) | {"docs/business/mrd.md": "0" * 64},
    )
    ok, detail = checks.frozen_intact(changed, ())
    assert not ok
    assert detail.startswith("docs/business/mrd.md changed since G1 was decided")
    state = json.loads(snap.files[".npu/state.json"])
    state["eco"] = [
        {"id": "ECO-001", "paths": ["docs/business/**"], "status": "open", "reason": "r"}
    ]
    covered = checks.with_files(changed, {".npu/state.json": json.dumps(state)})
    assert checks.frozen_intact(covered, ())[0]
    broken_state = checks.with_files(changed, {".npu/state.json": "{"})
    assert not checks.frozen_intact(broken_state, ())[0]


def test_frozen_intact_without_records(snap):
    files = {k: v for k, v in snap.files.items() if not k.startswith(".npu/gates/")}
    bare = checks.Snapshot(files, snap.state_schema)
    assert checks.frozen_intact(bare, ()) == (True, "nothing frozen yet")


def test_read_snapshot_hashes_recorded_files(good_project, plugin_root):
    snap = checks.read_snapshot(good_project, plugin_root)
    assert ".npu/gates/G2.json" in snap.files
    assert "docs/requirements/srs.md" in snap.digests


# ---------------------------------------------------------------- round 2: integrity


def test_frozen_intact_reports_files_added_under_a_frozen_glob(good_project, plugin_root):
    (good_project / "docs" / "requirements" / "extra.md").write_text("new\n")
    snap = checks.read_snapshot(good_project, plugin_root)
    assert "docs/requirements/extra.md" in snap.frozen_files
    ok, detail = checks.frozen_intact(snap, ())
    assert not ok
    assert detail.startswith(
        "docs/requirements/extra.md was added under a frozen path since G2 was decided"
    )


def test_frozen_intact_lists_at_most_five_problems(snap):
    files = tuple(f"docs/requirements/new{i}.md" for i in range(7))
    crowded = checks.Snapshot(
        snap.files, snap.state_schema, snap.unreadable, snap.digests, frozen_files=files
    )
    ok, detail = checks.frozen_intact(crowded, ())
    assert not ok and "(+2 more)" in detail


def test_state_valid_checks_the_record_digest(snap):
    record = json.loads(snap.files[".npu/gates/G2.json"])
    record["frozen_hashes"]["docs/requirements/srs.md"] = "0" * 64
    forged = checks.with_files(snap, {".npu/gates/G2.json": json.dumps(record)})
    ok, detail = checks.state_valid(forged, ())
    assert not ok
    assert detail.startswith("G2's record does not match the frozen-file digest in state.json")
    state = json.loads(snap.files[".npu/state.json"])
    del state["gates"]["G1"]["frozen_digest"]
    dropped = checks.with_files(snap, {".npu/state.json": json.dumps(state)})
    assert checks.state_valid(dropped, ())[1].startswith("G1's record does not match")


def test_state_valid_checks_records_against_their_schema(snap):
    record = json.loads(snap.files[".npu/gates/G1.json"])
    record["surprise"] = 1
    bad = checks.with_files(snap, {".npu/gates/G1.json": json.dumps(record)})
    ok, detail = checks.state_valid(bad, ())
    assert not ok and detail.startswith(".npu/gates/G1.json fails the gate-record schema")


def test_state_valid_without_a_record_schema_skips_record_validation(snap):
    loose = checks.Snapshot(snap.files, snap.state_schema, snap.unreadable, snap.digests)
    record = json.loads(snap.files[".npu/gates/G1.json"]) | {"surprise": 1}
    assert checks.state_valid(
        checks.with_files(loose, {".npu/gates/G1.json": json.dumps(record)}), ()
    )[0]


def test_integrity_problems_can_skip_gates(snap):
    without = checks.with_files(snap, {".npu/gates/G2.json": None})
    assert checks.integrity_problems(without) == ("G2 is passed but .npu/gates/G2.json is missing",)
    assert checks.integrity_problems(without, skip=("G2",)) == ()
    assert checks.integrity_problems(checks.with_files(snap, {".npu/state.json": "{"})) == ()


def test_older_records_without_freeze_or_digest_are_accepted(snap):
    state = json.loads(snap.files[".npu/state.json"])
    changes: dict[str, str | None] = {}
    for gid in ("G0", "G1", "G2"):
        state["gates"][gid].pop("frozen_digest", None)
        record = json.loads(snap.files[f".npu/gates/{gid}.json"])
        record.pop("freeze", None)
        record.pop("frozen_hashes", None)
        changes[f".npu/gates/{gid}.json"] = json.dumps(record)
    changes[".npu/state.json"] = json.dumps(state)
    old = checks.with_files(snap, changes)
    assert checks.state_valid(old, ())[0]


def test_business_case_refreshed_is_an_advisory_check(snap):
    spec = checks.REGISTRY["business_case_refreshed"]
    assert spec.func(snap, ()) == (True, "business-case.md has a '## S2 refresh' section")
    path = "docs/business/business-case.md"
    stale = checks.with_files(snap, {path: snap.files[path].replace("## S2 refresh", "## Later")})
    ok, detail = spec.func(stale, ())
    assert not ok and "no '## S2 refresh' section" in detail
    assert spec.func(checks.with_files(snap, {path: None}), ())[1] == f"{path} is missing"


def test_records_from_before_round_two_keep_passing(snap):
    state = json.loads(snap.files[".npu/state.json"])
    changes: dict[str, str | None] = {}
    for gid in ("G0", "G1", "G2"):
        state["gates"][gid].pop("frozen_digest", None)
        record = json.loads(snap.files[f".npu/gates/{gid}.json"])
        record.pop("freeze", None)
        changes[f".npu/gates/{gid}.json"] = json.dumps(record)
    changes[".npu/state.json"] = json.dumps(state)
    legacy = checks.with_files(snap, changes)
    assert checks.state_valid(legacy, ())[0]
    assert checks.frozen_intact(legacy, ())[0]
