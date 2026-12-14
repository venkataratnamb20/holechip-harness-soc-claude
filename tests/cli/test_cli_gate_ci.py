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
    assert "No open gate is built after G2" in result.out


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
    assert data["ok"] is True and data["layout_version"] == 2 and data["next_gate"] is None
    assert list(data["validation"]) == ["ok", "files", "errors", "warnings", "issues"]
    assert data["state_valid"]["passed"] is True
    g1 = data["decided_gates"][1]
    assert list(g1) == ["gate", "name", "status", "ok", "checks"]
    assert g1["gate"] == "G1" and g1["ok"] is True
    assert list(g1["checks"][0]) == ["id", "passed", "detail", "waived"]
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
