"""In-process tests for ``npu-gate`` (npu_harness.cli_gate)."""

from __future__ import annotations

import json
import shutil

import pytest

from npu_harness import cli_gate, cli_state
from npu_harness import state as st


@pytest.fixture
def fresh(tmp_path, run_cli, good_project):
    """A newly initialised project (stage S0) holding the good Phase 1 documents."""
    root = tmp_path / "fresh"
    root.mkdir()
    assert run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(root)]).code == 0
    for name in ("CLAUDE.md", "config", "docs"):
        source = good_project / name
        if source.is_dir():
            shutil.copytree(source, root / name)
        else:
            shutil.copy(source, root / name)
    return root


def gate(run_cli, root, *argv, **kwargs):
    return run_cli(cli_gate.main, [*argv, "--project-dir", str(root)], **kwargs)


def test_check_passes_and_prints_lines(run_cli, good_project):
    result = gate(run_cli, good_project, "check", "G1")
    assert result.code == 0, result.out
    assert result.out.splitlines()[0] == "G1 Concept approval: 11/11 checks pass"
    assert "✓ mrd_differentiators: 3 differentiators" in result.out


def test_check_partial_and_json(run_cli, good_project):
    result = gate(run_cli, good_project, "check", "G1", "--partial", "S1", "--json")
    data = result.json()
    assert data["partial"] == "S1" and data["passed"] is True
    assert [c["id"] for c in data["checks"]][-1] == "no_placeholders"
    text = gate(run_cli, good_project, "check", "G1", "--partial", "S1")
    assert "(partial S1): 6/6" in text.out


def test_check_failures_and_usage_errors(run_cli, tmp_path):
    failed = gate(run_cli, tmp_path, "check", "G2")
    assert failed.code == 1
    assert "✗ artifacts_exist" in failed.out
    unknown = gate(run_cli, tmp_path, "check", "G77")
    assert unknown.code == 2
    assert "unknown gate" in unknown.err
    bad_partial = gate(run_cli, tmp_path, "check", "G1", "--partial", "S77")
    assert bad_partial.code == 2
    assert run_cli(cli_gate.main, ["check"]).code == 2


def test_record_full_flow(run_cli, fresh, plugin_root, good_project):
    refused = gate(run_cli, fresh, "record", "G1", "--decision", "pass", "--reviewer", "alice")
    assert refused.code == 1
    assert "G1 cannot pass before G0 passes" in refused.err
    (fresh / "docs" / "business" / "ideation.md").unlink()
    g0 = gate(run_cli, fresh, "record", "G0", "--decision", "pass", "--reviewer", "alice")
    assert g0.code == 0, g0.err
    assert "G0 Kickoff: passed by alice." in g0.out
    record = json.loads((fresh / ".npu" / "gates" / "G0.json").read_text())
    assert record["decision"] == "pass" and record["decided_at"] == "2026-12-14T10:00:00Z"
    not_ready = gate(run_cli, fresh, "record", "G1", "--decision", "pass", "--reviewer", "bob")
    assert not_ready.code == 1
    assert "cannot pass G1: 2 checks fail" in not_ready.err
    shutil.copy(good_project / "docs" / "business" / "ideation.md", fresh / "docs" / "business")
    g1 = gate(run_cli, fresh, "record", "G1", "--decision", "pass", "--reviewer", "bob")
    assert g1.code == 0, g1.err
    assert "Frozen now: docs/business/mrd.md" in g1.out
    state = st.read_state(fresh, plugin_root)
    assert state.stage == "S3"
    assert state.frozen == ("docs/business/mrd.md",)


def test_record_fail_and_waive(run_cli, tmp_path, plugin_root):
    assert (
        run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(tmp_path)]).code
        == 0
    )
    failed = gate(run_cli, tmp_path, "record", "G0", "--decision", "fail", "--reviewer", "a")
    assert failed.code == 0
    assert st.gate_state(st.read_state(tmp_path, plugin_root), "G0").status == "failed"
    no_notes = gate(run_cli, tmp_path, "record", "G0", "--decision", "waive", "--reviewer", "a")
    assert no_notes.code == 1 and "--notes" in no_notes.err
    not_reopened = gate(
        run_cli, tmp_path, "record", "G0", "--decision", "waive", "--reviewer", "a", "--notes", "x"
    )
    assert not_reopened.code == 1 and "--reopen" in not_reopened.err
    waived = gate(
        run_cli,
        tmp_path,
        "record",
        "G0",
        "--decision",
        "waive",
        "--reviewer",
        "a",
        "--mode",
        "approve",
        "--reopen",
        "--notes",
        "lab tools later",
    )
    assert waived.code == 0
    state = st.read_state(tmp_path, plugin_root)
    assert st.gate_state(state, "G0").mode == "approve"
    assert state.stage == "S1"


def test_record_needs_state_and_known_gate(run_cli, tmp_path):
    missing = gate(run_cli, tmp_path, "record", "G0", "--decision", "fail", "--reviewer", "a")
    assert missing.code == 1
    assert (
        run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(tmp_path)]).code
        == 0
    )
    unknown = gate(run_cli, tmp_path, "record", "G99", "--decision", "fail", "--reviewer", "a")
    assert unknown.code == 2


def test_unknown_check_in_project_gates_is_refused(run_cli, tmp_path):
    assert (
        run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(tmp_path)]).code
        == 0
    )
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "gates.toml").write_text('[G0]\nchecks = ["Bad-Check"]\n')
    result = gate(run_cli, tmp_path, "record", "G0", "--decision", "fail", "--reviewer", "a")
    assert result.code == 1
    assert "unknown check 'Bad-Check'" in result.err


def test_record_rejects_record_that_fails_schema(tmp_path, plugin_root):
    import io as io_module

    from npu_harness.cli_common import Io

    assert (
        cli_state.main(
            ["init", "--project", "p", "--project-dir", str(tmp_path)],
            Io(
                io_module.StringIO(),
                io_module.StringIO(),
                io_module.StringIO(),
                {},
                "/",
                lambda: "2026-12-14T10:00:00Z",
                plugin_root,
            ),
        )
        == 0
    )
    err = io_module.StringIO()
    bad_clock = Io(
        io_module.StringIO(), io_module.StringIO(), err, {}, "/", lambda: "yesterday", plugin_root
    )
    code = cli_gate.main(
        ["record", "G0", "--decision", "fail", "--reviewer", "a", "--project-dir", str(tmp_path)],
        bad_clock,
    )
    assert code == 1
    assert "schema" in err.getvalue()
    assert not (tmp_path / ".npu" / "gates" / "G0.json").exists()


def test_unbuilt_gates_are_refused(run_cli, good_project):
    checked = gate(run_cli, good_project, "check", "G3")
    assert checked.code == 1 and "G3 is not built in this plugin version" in checked.err
    recorded = gate(run_cli, good_project, "record", "G3", "--decision", "pass", "--reviewer", "a")
    assert recorded.code == 1 and "not built" in recorded.err


def test_record_pass_hashes_frozen_files(run_cli, fresh):
    gate(run_cli, fresh, "record", "G0", "--decision", "pass", "--reviewer", "a")
    result = gate(run_cli, fresh, "record", "G1", "--decision", "pass", "--reviewer", "a")
    assert result.code == 0, result.err
    record = json.loads((fresh / ".npu" / "gates" / "G1.json").read_text())
    assert list(record["frozen_hashes"]) == ["docs/business/mrd.md"]
    assert len(record["frozen_hashes"]["docs/business/mrd.md"]) == 64
    g0 = json.loads((fresh / ".npu" / "gates" / "G0.json").read_text())
    assert g0["frozen_hashes"] == {}


def test_reopen_needs_notes(run_cli, fresh):
    gate(run_cli, fresh, "record", "G0", "--decision", "pass", "--reviewer", "a")
    bare = gate(run_cli, fresh, "record", "G0", "--decision", "fail", "--reviewer", "a", "--reopen")
    assert bare.code == 1 and "--reopen needs --notes" in bare.err
    done = gate(
        run_cli,
        fresh,
        "record",
        "G0",
        "--decision",
        "fail",
        "--reviewer",
        "a",
        "--reopen",
        "--notes",
        "lock was wrong",
    )
    assert done.code == 0
    record = json.loads((fresh / ".npu" / "gates" / "G0.json").read_text())
    assert record["reopened_from"] == "passed"


def test_check_reports_unreadable_state_without_traceback(run_cli, tmp_path):
    assert (
        run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(tmp_path)]).code
        == 0
    )
    (tmp_path / ".npu" / "state.json").write_bytes(b"\xff\xfe")
    record = gate(run_cli, tmp_path, "record", "G0", "--decision", "fail", "--reviewer", "a")
    assert record.code == 1 and "cannot read" in record.err


# ---------------------------------------------------------------- exit-check


def stop(run_cli, root, **payload):
    data = {"hook_event_name": "Stop", "cwd": str(root), "stop_hook_active": False, **payload}
    return run_cli(cli_gate.main, ["exit-check", "--hook"], stdin=json.dumps(data))


def test_exit_check_hook_silent_cases(run_cli, tmp_path):
    assert stop(run_cli, tmp_path).out == ""
    assert (
        run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(tmp_path)]).code
        == 0
    )
    assert stop(run_cli, tmp_path).out == ""
    run_cli(
        cli_state.main, ["begin", "S0", "--command", "/npu:init", "--project-dir", str(tmp_path)]
    )
    assert stop(run_cli, tmp_path, stop_hook_active=True).out == ""
    bad = run_cli(cli_gate.main, ["exit-check", "--hook"], stdin="nope", cwd=str(tmp_path))
    assert bad.code == 0
    assert "malformed" in bad.err


def test_exit_check_hook_blocks_with_short_reason(run_cli, tmp_path):
    run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(tmp_path)])
    run_cli(
        cli_state.main, ["begin", "S0", "--command", "/npu:init", "--project-dir", str(tmp_path)]
    )
    result = stop(run_cli, tmp_path)
    assert result.code == 0
    data = result.json()
    assert data["decision"] == "block"
    assert "npu-gate check G0" in data["reason"]
    assert "artifacts_exist, toolchain_lock" in data["reason"]
    assert "Missing: CLAUDE.md, config/toolchain.lock." in data["reason"]
    assert len(data["reason"]) <= 600


def test_exit_check_hook_partial_s1(run_cli, fresh):
    gate(run_cli, fresh, "record", "G0", "--decision", "pass", "--reviewer", "a")
    run_cli(
        cli_state.main, ["begin", "S1", "--command", "/npu:concept", "--project-dir", str(fresh)]
    )
    assert stop(run_cli, fresh).out == ""
    (fresh / "docs" / "business" / "mrd.md").unlink()
    reason = stop(run_cli, fresh).json()["reason"]
    assert "--partial S1" in reason
    assert "docs/business/mrd.md" in reason
    assert "competitors" not in reason


def test_exit_check_hook_never_crashes(run_cli, tmp_path):
    run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(tmp_path)])
    (tmp_path / ".npu" / "state.json").write_text("{broken")
    result = stop(run_cli, tmp_path)
    assert result.code == 0
    assert "StateError" in result.err


def test_exit_check_manual(run_cli, tmp_path, good_project):
    run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(tmp_path)])
    idle = gate(run_cli, tmp_path, "exit-check")
    assert idle.code == 0 and "Nothing blocks" in idle.out
    run_cli(
        cli_state.main, ["begin", "S0", "--command", "/npu:init", "--project-dir", str(tmp_path)]
    )
    busy = gate(run_cli, tmp_path, "exit-check")
    assert busy.code == 1 and "not finished" in busy.out


def test_blocking_reason_without_feeding_gate(good_project, plugin_root):
    from npu_harness import checks, gates

    state = st.begin(
        st.read_state(good_project, plugin_root), "S16", "/npu:release", "2026-12-14T10:00:00Z", ()
    )
    defs = gates.read_gates(good_project, plugin_root)[:3]
    snap = checks.read_snapshot(good_project, plugin_root)
    assert cli_gate.blocking_reason(state, defs, snap) is None


def test_exit_check_reason_without_missing_files(run_cli, tmp_path):
    run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(tmp_path)])
    run_cli(
        cli_state.main, ["begin", "S0", "--command", "/npu:init", "--project-dir", str(tmp_path)]
    )
    (tmp_path / "CLAUDE.md").write_text("# p\n")
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "toolchain.lock").write_text("broken = [\n")
    reason = stop(run_cli, tmp_path).json()["reason"]
    assert "toolchain_lock" in reason
    assert "Missing:" not in reason


# ---------------------------------------------------------------- round 2: integrity


def test_record_stores_freeze_and_a_digest_in_state(run_cli, fresh, plugin_root):
    from npu_harness import integrity

    gate(run_cli, fresh, "record", "G0", "--decision", "pass", "--reviewer", "a")
    assert gate(run_cli, fresh, "record", "G1", "--decision", "pass", "--reviewer", "a").code == 0
    record = json.loads((fresh / ".npu" / "gates" / "G1.json").read_text())
    assert record["freeze"] == ["docs/business/mrd.md"]
    state = json.loads((fresh / ".npu" / "state.json").read_text())
    assert state["gates"]["G1"]["frozen_digest"] == integrity.record_digest(record)
    assert state["gates"]["G0"]["frozen_digest"] == integrity.record_digest({})


def hand_edit(root, **statuses):
    path = root / ".npu" / "state.json"
    data = json.loads(path.read_text())
    for gid, status in statuses.items():
        data["gates"][gid].update(
            status=status, decided_at="2026-12-14T09:00:00Z", record=f".npu/gates/{gid}.json"
        )
    data["stage"] = "S3"
    path.write_text(json.dumps(data))


def test_a_hand_edited_state_without_records_cannot_pass_g2(run_cli, fresh):
    hand_edit(fresh, G0="passed", G1="passed")
    result = gate(run_cli, fresh, "record", "G2", "--decision", "pass", "--reviewer", "a")
    assert result.code == 1
    assert "cannot record G2: G0 is passed but .npu/gates/G0.json is missing" in result.err
    waived = gate(
        run_cli, fresh, "record", "G2", "--decision", "waive", "--reviewer", "a", "--notes", "x"
    )
    assert waived.code == 1 and "cannot record G2" in waived.err
    assert not (fresh / ".npu" / "gates" / "G2.json").exists()
    check = gate(run_cli, fresh, "check", "G2")
    assert "✗ state_valid: G0 is passed but .npu/gates/G0.json is missing" in check.out


def test_a_gate_whose_own_record_is_missing_can_be_re_decided(run_cli, good_project):
    (good_project / ".npu" / "gates" / "G2.json").unlink()
    result = gate(
        run_cli,
        good_project,
        "record",
        "G2",
        "--decision",
        "pass",
        "--reviewer",
        "a",
        "--reopen",
        "--notes",
        "restore the lost record",
    )
    assert result.code == 0, result.err
    assert (good_project / ".npu" / "gates" / "G2.json").is_file()
    assert gate(run_cli, good_project, "check", "G2").code == 0


def test_reopening_an_earlier_gate_needs_cascade(run_cli, good_project, plugin_root):
    argv = ("record", "G1", "--decision", "fail", "--reviewer", "a", "--reopen", "--notes", "redo")
    refused = gate(run_cli, good_project, *argv)
    assert refused.code == 1
    assert "G1 has later decisions that rest on it: G2 (passed)" in refused.err
    assert "--cascade" in refused.err
    done = gate(run_cli, good_project, *argv, "--cascade")
    assert done.code == 0, done.err
    assert "Reopened by --cascade: G2 (was passed)." in done.out
    state = st.read_state(good_project, plugin_root)
    assert st.gate_state(state, "G1").status == "failed"
    assert st.gate_state(state, "G2") == st.GateState("open", "review", None, None)


def test_a_weaker_mode_needs_notes(run_cli, fresh):
    weak = gate(
        run_cli, fresh, "record", "G0", "--decision", "pass", "--reviewer", "a", "--mode", "auto"
    )
    assert weak.code == 1 and "weaker than G0's configured mode review" in weak.err
    noted = gate(
        run_cli,
        fresh,
        "record",
        "G0",
        "--decision",
        "pass",
        "--reviewer",
        "a",
        "--mode",
        "auto",
        "--notes",
        "CI smoke project",
    )
    assert noted.code == 0, noted.err
