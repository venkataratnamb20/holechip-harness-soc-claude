"""In-process tests for ``npu-gate ci`` (update 1, section 6)."""

from __future__ import annotations

import json

from npu_harness import cli_gate, cli_state


def ci(run_cli, root, *argv, env=None):
    return run_cli(cli_gate.main, ["ci", *argv, "--project-dir", str(root)], env=env or {})


def test_ci_passes_a_healthy_project_and_reports_the_next_gate(run_cli, good_project_v2):
    result = ci(run_cli, good_project_v2)
    assert result.code == 0, result.out
    assert result.out.startswith("# npu product research CI: hole-n1\n\n**Result: passed**")
    assert "| Validate documents | ✓ | 17 files, 0 errors, 0 warnings |" in result.out
    assert "| G2 Spec freeze (passed) | ✓ | 11/11 checks pass |" in result.out
    # docs_versioned joined G0 after this record was written: run, reported as new.
    assert (
        "| G0 Kickoff (passed) | ✓ | 3/3 checks pass; new since the decision (advisory): "
        "docs_versioned ✓ |"
    ) in result.out
    # G3 is built from Phase 2 on: the open gate is reported for information only.
    assert "| Next: G3 Architecture review (open, information only) | ✗ | 5/19 checks pass" in (
        result.out
    )


def test_ci_json_shape(run_cli, good_project_v2):
    data = ci(run_cli, good_project_v2, "--json").json()
    assert list(data) == [
        "ok",
        "project",
        "layout_version",
        "validation",
        "state_valid",
        "decided_gates",
        "next_gate",
        "summary_file",
    ]
    assert data["ok"] is True and data["layout_version"] == 2
    assert data["next_gate"]["gate"] == "G3" and data["next_gate"]["ok"] is False
    assert list(data["validation"]) == ["ok", "files", "errors", "warnings", "issues"]
    assert data["state_valid"]["passed"] is True
    g1 = data["decided_gates"][1]
    assert list(g1) == ["gate", "name", "status", "ok", "checks"]
    assert g1["gate"] == "G1" and g1["ok"] is True
    assert list(g1["checks"][0]) == ["id", "passed", "detail", "waived", "new", "retired"]
    assert data["summary_file"] is None


def test_ci_fails_on_drift_in_frozen_files_and_writes_the_summary(
    run_cli, good_project_v2, tmp_path
):
    mrd = good_project_v2 / "docs" / "product-research" / "concept" / "mrd.md"
    mrd.write_text(mrd.read_text() + "\nA late edit.\n")
    summary = tmp_path / "summary.md"
    summary.write_text("earlier step\n")
    result = ci(run_cli, good_project_v2, "--summary", str(summary), "--json")
    data = result.json()
    assert result.code == 1 and data["ok"] is False
    failing = [c["id"] for g in data["decided_gates"] for c in g["checks"] if not c["passed"]]
    assert "frozen_intact" in failing
    text = summary.read_text()
    assert text.startswith("earlier step\n# npu product research CI")
    assert "frozen_intact" in text and "**Result: failed**" in text
    assert data["summary_file"] == str(summary)


def test_ci_uses_the_github_step_summary(run_cli, good_project_v2, tmp_path):
    summary = tmp_path / "step.md"
    result = ci(run_cli, good_project_v2, env={"GITHUB_STEP_SUMMARY": str(summary)})
    assert result.code == 0
    assert "**Result: passed**" in summary.read_text()


def test_ci_on_a_defective_project(run_cli, bad_project_v2):
    data = ci(run_cli, bad_project_v2, "--json").json()
    assert data["ok"] is False
    assert data["validation"]["errors"] > 0 and data["validation"]["warnings"] > 0
    assert data["state_valid"]["passed"] is False
    statuses = {g["gate"]: g["status"] for g in data["decided_gates"]}
    assert statuses == {"G0": "waived", "G1": "waived"}
    assert data["next_gate"]["gate"] == "G2" and data["next_gate"]["ok"] is False
    text = ci(run_cli, bad_project_v2).out
    assert "## Problems" in text and "(open, information only)" in text


def test_ci_tolerates_failures_a_waiver_accepted(run_cli, good_project_v2, plugin_root):
    from npu_harness import checks, integrity

    record_path = good_project_v2 / ".npu" / "gates" / "G1.json"
    record = json.loads(record_path.read_text())
    record["decision"] = "waive"
    record["notes"] = "accepted: scorecard rework later"
    for check in record["checks"]:
        if check["id"] == "scorecard_valid":
            check["passed"] = False
    record_path.write_text(json.dumps(record, indent=2))
    state_path = good_project_v2 / ".npu" / "state.json"
    state = json.loads(state_path.read_text())
    state["gates"]["G1"]["status"] = "waived"
    state["gates"]["G1"]["frozen_digest"] = integrity.record_digest(record)
    state_path.write_text(json.dumps(state))
    scorecard = good_project_v2 / "docs" / "product-research" / "competition" / "scorecard.md"
    scorecard.write_text(scorecard.read_text().replace("## Weighted totals", "## Totals"))
    for gid in ("G2",):
        path = good_project_v2 / ".npu" / "gates" / f"{gid}.json"
        g2 = json.loads(path.read_text())
        g2["frozen_hashes"][str(scorecard.relative_to(good_project_v2))] = integrity.file_digest(
            scorecard
        )
        path.write_text(json.dumps(g2, indent=2))
        state["gates"][gid]["frozen_digest"] = integrity.record_digest(g2)
    state_path.write_text(json.dumps(state))
    assert checks.state_valid(checks.read_snapshot(good_project_v2, plugin_root), ())[0]
    data = ci(run_cli, good_project_v2, "--json").json()
    g1 = next(g for g in data["decided_gates"] if g["gate"] == "G1")
    scorecard_check = next(c for c in g1["checks"] if c["id"] == "scorecard_valid")
    assert scorecard_check == {**scorecard_check, "passed": False, "waived": True}
    assert g1["ok"] is True
    assert "waived at the decision" in ci(run_cli, good_project_v2).out


def test_ci_reports_an_unreadable_state(run_cli, tmp_path):
    result = ci(run_cli, tmp_path)
    assert result.code == 1 and "npu-state init" in result.err


def test_ci_on_a_fresh_project_runs_the_next_gate_for_information(run_cli, tmp_path):
    assert (
        run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(tmp_path)]).code
        == 0
    )
    data = ci(run_cli, tmp_path, "--json").json()
    assert data["decided_gates"] == [] and data["next_gate"]["gate"] == "G0"
    assert data["ok"] is True
    assert data["validation"]["files"] == 0


# ---------------------------------------------------------------- recorded checks (plugin upgrades)


def edit_record(root, gid, change):
    path = root / ".npu" / "gates" / f"{gid}.json"
    record = json.loads(path.read_text())
    change(record)
    path.write_text(json.dumps(record, indent=2))


def test_ci_reruns_the_recorded_checks_and_reports_new_ones_as_advisory(run_cli, good_project_v2):
    edit_record(
        good_project_v2,
        "G0",
        lambda r: r.update(checks=[c for c in r["checks"] if c["id"] != "toolchain_lock"]),
    )
    (good_project_v2 / "config" / "toolchain.lock").write_text("[tools]\n")
    result = ci(run_cli, good_project_v2, "--json")
    data = result.json()
    assert result.code == 0 and data["ok"] is True
    g0 = data["decided_gates"][0]
    assert [c["id"] for c in g0["checks"]] == [
        "artifacts_exist",
        "state_valid",
        "toolchain_lock",
        "docs_versioned",
    ]
    lock = g0["checks"][2]
    assert lock["passed"] is False and lock["new"] is True and lock["waived"] is False
    assert g0["ok"] is True
    text = ci(run_cli, good_project_v2).out
    assert "new since the decision (advisory): toolchain_lock ✗, docs_versioned ✓" in text
    assert "## Advisory (does not fail CI)" in text and "G0 toolchain_lock" in text


def test_ci_fails_when_a_recorded_check_fails(run_cli, good_project_v2):
    (good_project_v2 / "config" / "toolchain.lock").write_text("[tools]\n")
    data = ci(run_cli, good_project_v2, "--json").json()
    lock = next(c for c in data["decided_gates"][0]["checks"] if c["id"] == "toolchain_lock")
    assert lock["new"] is False and lock["passed"] is False and data["ok"] is False


def test_ci_reports_retired_checks_without_failing(run_cli, good_project_v2):
    edit_record(
        good_project_v2,
        "G1",
        lambda r: r["checks"].append({"id": "old_check", "passed": True, "detail": "x"}),
    )
    data = ci(run_cli, good_project_v2, "--json").json()
    assert data["ok"] is True
    g1 = data["decided_gates"][1]
    retired = next(c for c in g1["checks"] if c["id"] == "old_check")
    assert retired["retired"] is True and retired["new"] is False
    assert "retired (not in this plugin version): old_check" in ci(run_cli, good_project_v2).out


def test_ci_without_a_record_runs_every_current_check(run_cli, good_project_v2):
    (good_project_v2 / ".npu" / "gates" / "G2.json").unlink()
    data = ci(run_cli, good_project_v2, "--json").json()
    g2 = data["decided_gates"][2]
    assert data["ok"] is False and data["state_valid"]["passed"] is False
    assert len(g2["checks"]) == 11 and not any(c["new"] for c in g2["checks"])


def test_recorded_checks_reads_ids_in_record_order():
    from npu_harness import ci as ci_module

    record = {"checks": [{"id": "b"}, {"id": "a"}, "junk", {"id": "b"}, {"passed": True}]}
    assert ci_module.recorded_checks(record) == ("b", "a")
    assert ci_module.recorded_checks({}) is None
    assert ci_module.recorded_checks({"checks": "x"}) is None


def _drop_integrity(record):
    record["checks"] = [
        c for c in record["checks"] if c["id"] not in ("frozen_intact", "state_valid")
    ]


def test_integrity_checks_stay_required_when_an_older_record_omits_them(run_cli, good_project_v2):
    for gid in ("G1", "G2"):
        edit_record(good_project_v2, gid, _drop_integrity)
    clean = ci(run_cli, good_project_v2, "--json").json()
    assert clean["ok"] is True
    for gate in clean["decided_gates"][1:]:
        integrity = [c for c in gate["checks"] if c["id"] in ("frozen_intact", "state_valid")]
        assert [c["id"] for c in integrity] == ["state_valid", "frozen_intact"]
        assert not any(c["new"] for c in integrity)
    mrd = good_project_v2 / "docs" / "product-research" / "concept" / "mrd.md"
    mrd.write_text(mrd.read_text() + "\nA late edit.\n")
    result = ci(run_cli, good_project_v2, "--json")
    data = result.json()
    assert result.code == 1 and data["ok"] is False
    frozen = [c for g in data["decided_gates"] for c in g["checks"] if c["id"] == "frozen_intact"]
    assert frozen and all(not c["passed"] and not c["new"] for c in frozen)
    text = ci(run_cli, good_project_v2).out
    assert "failing: frozen_intact" in text and "## Problems" in text


def test_summary_when_every_built_gate_is_decided():
    from npu_harness import ci as ci_module

    g4 = ci_module.GateRun("G4", "Micro-architecture review", "passed", True, ())
    report = ci_module.CiReport("p", 2, (), (), (True, "ok"), (g4,), None)
    assert "| Next gate | — | No open gate is built after G4 |" in ci_module.render_summary(report)
    empty = ci_module.CiReport("p", 2, (), (), (True, "ok"), (), None)
    text = ci_module.render_summary(empty)
    assert "No open gate is built after the decided gates" in text
