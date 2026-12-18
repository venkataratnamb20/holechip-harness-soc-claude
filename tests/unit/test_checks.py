"""Unit tests for the gate check registry (npu_harness.checks)."""

from __future__ import annotations

import json

import pytest

from npu_harness import checks, layout, schema
from npu_harness.layout import STAGE2_ROOT, TRACEABILITY_PATH

G0 = (".npu/state.json", "CLAUDE.md", "config/toolchain.lock")
PHASE2_CHECKS = frozenset(
    {
        "sota_survey_valid",
        "selection_valid",
        "workload_analysis_valid",
        "roofline_valid",
        "design_space_valid",
        "kpis_met",
        "numerics_valid",
        "golden_model_verified",
        "golden_coverage",
        "isa_valid",
        "isa_numerics_mapped",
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
        # Added in 0.7.0 (tests/unit/test_checks_hardening.py tests them).
        "accuracy_evidenced",
        "isa_operands_complete",
        "isa_delivered",
        "adrs_decided",
        "issued_after_architecture",
    }
)
#: The G5 checks (Phase 3 contract §6); tests/unit/test_checks_phase3.py tests them.
PHASE3_CHECKS = frozenset(
    {
        "rtl_plan_valid",
        "ip_valid",
        "lint_clean",
        "waivers_valid",
        "cdc_reviewed",
        "sdc_valid",
        "registers_implemented",
        "tile_valid",
        "synth_fits",
        "tests_pass",
        "golden_compared",
        "dft_rules_clean",
        "dft_implemented",
        "eda_runs_intact",
    }
)
PHASE1_CHECKS = {
    cid: spec
    for cid, spec in checks.REGISTRY.items()
    if cid not in PHASE2_CHECKS and cid not in PHASE3_CHECKS
}


@pytest.fixture
def snap(good_project, plugin_root):
    return checks.read_snapshot(good_project, plugin_root)


def test_registry_has_every_contract_check():
    assert (
        set(checks.REGISTRY)
        == {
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
            "docs_versioned",
            "automotive_requirements",
        }
        | PHASE2_CHECKS
        | PHASE3_CHECKS
    )
    assert all(spec.id == cid for cid, spec in checks.REGISTRY.items())
    assert [cid for cid, spec in checks.REGISTRY.items() if spec.advisory] == [
        "business_case_refreshed"
    ]


def test_every_check_passes_on_the_good_fixture(snap):
    # The Phase 1 fixture has no stage-2 documents; tests/unit/test_checks_phase2.py
    # runs the Phase 2 checks on a built stage-2 project.
    for cid, spec in PHASE1_CHECKS.items():
        passed, detail = spec.func(snap, G0 if cid == "artifacts_exist" else tuple(snap.files))
        # The fixture's S2 refresh predates the brief-link rule: an advisory miss.
        assert passed or spec.advisory, f"{cid}: {detail}"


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
        "| MR-005 | Keep model", "| MR-005 | (EXAMPLE row) Keep model"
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


REFRESH = (
    "\n## S2 refresh\n\n"
    "- Refreshed from the [competitive brief](../competition/competitive-brief.md) [S2].\n"
    "- Weighted totals: COMP-hailo-10h 6.1, OURS 5.4 [S2].\n"
    "\n## Recommendation\n\nGo [S1].\n"
)


def _with_refresh(snap, section: str):
    path = "docs/business/business-case.md"
    head = snap.files[path].split("## S2 refresh")[0]
    return checks.with_files(snap, {path: head + section})


def test_business_case_refreshed_is_an_advisory_check(snap):
    spec = checks.REGISTRY["business_case_refreshed"]
    assert spec.advisory
    path = "docs/business/business-case.md"
    stale = checks.with_files(snap, {path: snap.files[path].replace("## S2 refresh", "## Later")})
    ok, detail = spec.func(stale, ())
    assert not ok and "no '## S2 refresh' section" in detail
    assert spec.func(checks.with_files(snap, {path: None}), ())[1] == f"{path} is missing"


def test_business_case_refreshed_needs_the_brief_link_and_the_weighted_totals(snap):
    ok, detail = checks.business_case_refreshed(_with_refresh(snap, REFRESH), ())
    assert ok and detail == (
        "business-case.md '## S2 refresh' cites competitive-brief.md and states 2 numbers"
    )
    heading_only = _with_refresh(snap, "\n## S2 refresh\n\nTo be refreshed after S2.\n")
    ok, detail = checks.business_case_refreshed(heading_only, ())
    assert not ok
    assert "does not cite competitive-brief.md or scorecard.md" in detail
    assert "states no number (give the weighted totals)" in detail
    numbers_only = REFRESH.replace("[competitive brief](../competition/competitive-brief.md)", "x")
    ok, detail = checks.business_case_refreshed(_with_refresh(snap, numbers_only), ())
    assert not ok and "does not cite" in detail and "states no number" not in detail
    later = REFRESH.replace("OURS 5.4 [S2]", "OURS") + "Totals 6.1 and 5.4 elsewhere.\n"
    ok, detail = checks.business_case_refreshed(
        _with_refresh(snap, later.replace("COMP-hailo-10h 6.1,", "")), ()
    )
    assert not ok and "states no number" in detail


@pytest.mark.parametrize(
    "cite",
    [
        "`docs/product-research/competition/competitive-brief.md`",
        "[scorecard](../competition/scorecard.md#weighted-totals)",
        "docs/competition/scorecard.md",
    ],
)
def test_business_case_refreshed_accepts_a_path_or_link(snap, cite):
    section = f"\n## S2 refresh\n\nFrom {cite}: OURS 5.4 against 6.1 [S2].\n"
    assert checks.business_case_refreshed(_with_refresh(snap, section), ())[0]


def test_business_case_refreshed_ignores_ids_dates_tags_and_stages_as_numbers(snap):
    section = (
        "\n## S2 refresh\n\nOn 2026-12-14 after S2 the brief "
        "`competitive-brief.md` [S2] adds RISK-012 and MR-019.\n"
    )
    ok, detail = checks.business_case_refreshed(_with_refresh(snap, section), ())
    assert not ok and "states no number" in detail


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


# ---------------------------------------------------------------- update 1: layout 2 checks


@pytest.fixture
def snap_v2(good_project_v2, plugin_root):
    return checks.read_snapshot(good_project_v2, plugin_root)


def test_layout2_snapshot_reads_product_research_paths(snap_v2):
    assert snap_v2.layout.version == 2
    assert "docs/product-research/concept/mrd.md" in snap_v2.files
    assert "docs/business/mrd.md" not in snap_v2.files
    for cid, spec in PHASE1_CHECKS.items():
        artifacts = G0 if cid == "artifacts_exist" else tuple(snap_v2.files)
        passed, detail = spec.func(snap_v2, artifacts)
        assert passed or spec.advisory, f"{cid}: {detail}"


def phase1_versioned(snap):
    """Return the versioned documents outside the stage-2 and stage-3 roots, in layout order."""
    later = (STAGE2_ROOT, *layout.STAGE3_ROOTS)
    return tuple(p for p in snap.layout.versioned_documents() if not p.startswith(later))


def test_docs_versioned(snap, snap_v2):
    assert checks.docs_versioned(snap, tuple(snap.files)) == (
        True,
        "layout 1: documents carry no control table",
    )
    docs = phase1_versioned(snap_v2)
    assert checks.docs_versioned(snap_v2, docs) == (
        True,
        f"{len(docs)} documents have a control table and revision history",
    )
    mrd = "docs/product-research/concept/mrd.md"
    broken = checks.with_files(
        snap_v2,
        {
            mrd: snap_v2.files[mrd].replace("| 1.0 | Approved |", "| one | Approved |"),
            "docs/product-research/concept/ideation.md": "# Ideation\n",
            docs[-1]: "# Risks\n",
            "docs/product-research/requirements/srs.md": "# SRS\n",
        },
    )
    ok, detail = checks.docs_versioned(broken, docs)
    assert not ok and "(+" in detail and "ideation.md: no document control table" in detail
    only_ideation = checks.docs_versioned(broken, (docs[0],))[1]
    assert "ideation.md" in only_ideation and "mrd.md" not in only_ideation


def test_docs_versioned_always_includes_the_risk_register(snap_v2):
    risks = snap_v2.layout.path("risk_register")
    g0 = (".npu/state.json", "CLAUDE.md", "config/toolchain.lock")
    assert checks.docs_versioned(snap_v2, g0) == (
        True,
        "1 documents have a control table and revision history",
    )
    broken = checks.with_files(snap_v2, {risks: "# Risks\n"})
    ok, detail = checks.docs_versioned(broken, g0)
    assert not ok and detail.startswith(f"{risks}: no document control table")
    without = checks.with_files(snap_v2, {risks: None})
    assert checks.docs_versioned(without, g0)[1].startswith("0 documents")
    mrd = "docs/product-research/concept/mrd.md"
    assert checks.docs_versioned(snap_v2, (mrd, risks))[1].startswith("2 documents")


def test_versioned_present_lists_every_versioned_document_on_disk(snap_v2, snap):
    present = checks.versioned_present(snap_v2)
    assert present == phase1_versioned(snap_v2)
    fewer = checks.with_files(snap_v2, {present[0]: None})
    assert checks.versioned_present(fewer) == present[1:]
    assert checks.versioned_present(snap) == ()


AUTO_SRS = (
    "| REQ-SAF-001 | [Prod] Safe state | The NPU shall enter a safe state within the FTTI. | "
    "ISO 26262 | MR-001 | requirements-engineer | Must | Safe state within 10 ms [A1] | "
    "Test | Draft |\n"
)


def automotive(snap_v2, srs_row="", spec_rows=""):
    state = json.loads(snap_v2.files[".npu/state.json"])
    state["automotive"] = True
    srs_path = "docs/product-research/requirements/srs.md"
    spec_path = "docs/product-research/requirements/target-spec-sheet.md"
    srs = snap_v2.files[srs_path]
    spec = snap_v2.files[spec_path]
    srs_lines = srs.split("\n")
    head = next(i for i, line in enumerate(srs_lines) if line.startswith("| REQ-"))
    srs_lines.insert(head, srs_row.rstrip("\n")) if srs_row else None
    spec_lines = spec.split("\n")
    first = next(i for i, line in enumerate(spec_lines) if line.startswith("| SPEC-"))
    for row in reversed(spec_rows.strip().split("\n") if spec_rows else []):
        spec_lines.insert(first, row)
    return checks.with_files(
        snap_v2,
        {
            ".npu/state.json": json.dumps(state),
            srs_path: "\n".join(srs_lines),
            spec_path: "\n".join(spec_lines),
        },
    )


SAFETY_ROWS = (
    "| SPEC-090 | Safety | Functional safety | — | ASIL-B | — | level | ISO 26262 | REQ-PERF-001 "
    "| [A1] | Medium |\n"
    "| SPEC-091 | Reliability | Temperature grade | — | AEC-Q100 Grade 2 | — | grade | -40 to "
    "105 C | REQ-PERF-001 | [A1] | Medium |"
)


def test_automotive_requirements(snap_v2):
    assert checks.automotive_requirements(snap_v2, ()) == (True, "automotive profile off")
    empty = automotive(snap_v2)
    ok, detail = checks.automotive_requirements(empty, ())
    assert not ok and "no REQ-SAF-NNN" in detail and "ASIL" in detail and "AEC-Q100" in detail
    full = automotive(snap_v2, AUTO_SRS, SAFETY_ROWS)
    assert checks.automotive_requirements(full, ()) == (
        True,
        "automotive profile: 1 REQ-SAF requirements; ASIL in SPEC-090; AEC-Q100 grade in SPEC-091",
    )
    missing = checks.with_files(full, {"docs/product-research/requirements/srs.md": None})
    assert checks.automotive_requirements(missing, ())[1].endswith("srs.md is missing")
