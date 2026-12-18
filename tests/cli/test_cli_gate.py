"""In-process tests for ``npu-gate`` (npu_harness.cli_gate)."""

from __future__ import annotations

import json
import shutil

import pytest

from npu_harness import cli_gate, cli_state
from npu_harness import state as st


@pytest.fixture
def fresh(tmp_path, run_cli, good_project_v2):
    """A newly initialised project (stage S0, layout 2) holding the good Phase 1 documents."""
    root = tmp_path / "fresh"
    root.mkdir()
    assert run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(root)]).code == 0
    for name in ("CLAUDE.md", "config", "docs"):
        source = good_project_v2 / name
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
    assert result.out.splitlines()[0] == "G1 Concept approval: 12/12 checks pass"
    assert "✓ mrd_differentiators: 3 differentiators" in result.out


def test_check_partial_and_json(run_cli, good_project):
    result = gate(run_cli, good_project, "check", "G1", "--partial", "S1", "--json")
    data = result.json()
    assert data["partial"] == "S1" and data["passed"] is True
    assert [c["id"] for c in data["checks"]][-1] == "no_placeholders"
    text = gate(run_cli, good_project, "check", "G1", "--partial", "S1")
    assert "(partial S1): 7/7" in text.out


def test_check_warns_while_an_earlier_gate_is_open(run_cli, fresh, good_project):
    early = gate(run_cli, fresh, "check", "G1")
    assert early.out.splitlines()[-1] == (
        "warning: G1 cannot be recorded as passed or waived until G0 is passed"
    )
    data = gate(run_cli, fresh, "check", "G1", "--json").json()
    assert data["warnings"] == ["G1 cannot be recorded as passed or waived until G0 is passed"]
    assert early.code == (0 if data["passed"] else 1)
    ready = gate(run_cli, good_project, "check", "G1", "--json").json()
    assert ready["warnings"] == []
    assert "\nwarning: " not in gate(run_cli, good_project, "check", "G1").out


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


def test_record_full_flow(run_cli, fresh, plugin_root, good_project_v2):
    refused = gate(run_cli, fresh, "record", "G1", "--decision", "pass", "--reviewer", "alice")
    assert refused.code == 1
    assert "G1 cannot pass before G0 passes" in refused.err
    (fresh / "docs" / "product-research" / "concept" / "ideation.md").unlink()
    g0 = gate(run_cli, fresh, "record", "G0", "--decision", "pass", "--reviewer", "alice")
    assert g0.code == 0, g0.err
    assert "G0 Kickoff: passed by alice." in g0.out
    record = json.loads((fresh / ".npu" / "gates" / "G0.json").read_text())
    assert record["decision"] == "pass" and record["decided_at"] == "2026-12-14T10:00:00Z"
    not_ready = gate(run_cli, fresh, "record", "G1", "--decision", "pass", "--reviewer", "bob")
    assert not_ready.code == 1
    assert "cannot pass G1: 2 checks fail" in not_ready.err
    concept = ("docs", "product-research", "concept")
    shutil.copy(good_project_v2.joinpath(*concept, "ideation.md"), fresh.joinpath(*concept))
    g1 = gate(run_cli, fresh, "record", "G1", "--decision", "pass", "--reviewer", "bob")
    assert g1.code == 0, g1.err
    assert "Frozen now: docs/product-research/concept/mrd.md" in g1.out
    state = st.read_state(fresh, plugin_root)
    assert state.stage == "S3"
    assert state.frozen == ("docs/product-research/concept/mrd.md",)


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
    checked = gate(run_cli, good_project, "check", "G6")
    assert checked.code == 1 and "G6 is not built in this plugin version" in checked.err
    recorded = gate(run_cli, good_project, "record", "G6", "--decision", "pass", "--reviewer", "a")
    assert recorded.code == 1 and "not built" in recorded.err


def test_record_pass_hashes_frozen_files(run_cli, fresh):
    gate(run_cli, fresh, "record", "G0", "--decision", "pass", "--reviewer", "a")
    result = gate(run_cli, fresh, "record", "G1", "--decision", "pass", "--reviewer", "a")
    assert result.code == 0, result.err
    record = json.loads((fresh / ".npu" / "gates" / "G1.json").read_text())
    mrd = "docs/product-research/concept/mrd.md"
    assert list(record["frozen_hashes"]) == [mrd]
    assert len(record["frozen_hashes"][mrd]) == 64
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
        cli_state.main, ["begin", "S0", "--command", "/soc:init", "--project-dir", str(tmp_path)]
    )
    assert stop(run_cli, tmp_path, stop_hook_active=True).out == ""
    bad = run_cli(cli_gate.main, ["exit-check", "--hook"], stdin="nope", cwd=str(tmp_path))
    assert bad.code == 0
    assert "malformed" in bad.err


def test_exit_check_hook_blocks_with_short_reason(run_cli, tmp_path):
    run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(tmp_path)])
    run_cli(
        cli_state.main, ["begin", "S0", "--command", "/soc:init", "--project-dir", str(tmp_path)]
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
        cli_state.main, ["begin", "S1", "--command", "/soc:concept", "--project-dir", str(fresh)]
    )
    assert stop(run_cli, fresh).out == ""
    (fresh / "docs" / "product-research" / "concept" / "mrd.md").unlink()
    reason = stop(run_cli, fresh).json()["reason"]
    assert "--partial S1" in reason
    assert "docs/product-research/concept/mrd.md" in reason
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
        cli_state.main, ["begin", "S0", "--command", "/soc:init", "--project-dir", str(tmp_path)]
    )
    busy = gate(run_cli, tmp_path, "exit-check")
    assert busy.code == 1 and "not finished" in busy.out


def test_blocking_reason_without_feeding_gate(good_project, plugin_root):
    from npu_harness import checks, gates

    state = st.begin(
        st.read_state(good_project, plugin_root), "S16", "/soc:release", "2026-12-14T10:00:00Z", ()
    )
    defs = gates.read_gates(good_project, plugin_root)[:3]
    snap = checks.read_snapshot(good_project, plugin_root)
    assert cli_gate.blocking_reason(state, defs, snap) is None


def test_exit_check_reason_without_missing_files(run_cli, tmp_path):
    run_cli(cli_state.main, ["init", "--project", "p", "--project-dir", str(tmp_path)])
    run_cli(
        cli_state.main, ["begin", "S0", "--command", "/soc:init", "--project-dir", str(tmp_path)]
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
    assert record["freeze"] == ["docs/product-research/concept/mrd.md"]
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
    (fresh / "config" / "gates.toml").write_text('[G0]\nmode = "review"\n')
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


# ---------------------------------------------------------------- update 1: versions, git, tags

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Tester",
    "GIT_AUTHOR_EMAIL": "tester@example.invalid",
    "GIT_COMMITTER_NAME": "Tester",
    "GIT_COMMITTER_EMAIL": "tester@example.invalid",
}


def git(root, *args):
    import subprocess

    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)
    return done.stdout.strip()


@pytest.fixture
def repo(fresh, monkeypatch):
    for key, value in GIT_ENV.items():
        monkeypatch.setenv(key, value)
    git(fresh, "init", "-q")
    git(fresh, "add", ".")
    git(fresh, "commit", "-q", "-m", "docs(product-research): approve for G1")
    return fresh


def record_json(root, gid):
    return json.loads((root / ".npu" / "gates" / f"{gid}.json").read_text())


def test_record_stores_versions_git_and_tags(run_cli, repo):
    head = git(repo, "rev-parse", "HEAD")
    g0 = gate(run_cli, repo, "record", "G0", "--decision", "pass", "--reviewer", "a")
    assert g0.code == 0, g0.err
    assert f"Tag: npu/p/G0 on {head[:12]}." in g0.out
    record = record_json(repo, "G0")
    assert record["git"] == {"commit": head, "dirty": False}
    # The risk register is versioned from G0 on (A5/I10/C4/N7); every versioned
    # document present is recorded (this fixture already holds all 17).
    assert record["tag"] == "npu/p/G0"
    assert record["doc_versions"]["docs/program/risk-register.md"] == "1.0"
    assert len(record["doc_versions"]) == 17
    assert git(repo, "cat-file", "-t", "npu/p/G0") == "tag"
    assert gate(run_cli, repo, "record", "G1", "--decision", "pass", "--reviewer", "a").code == 0
    g1 = record_json(repo, "G1")
    assert g1["doc_versions"]["docs/product-research/concept/mrd.md"] == "1.0"
    # Every versioned document present at the gate is listed, not only the stage's (I9).
    assert len(g1["doc_versions"]) == 17 and g1["tag"] == "npu/p/G1"
    assert g1["doc_versions"]["docs/product-research/requirements/srs.md"] == "1.0"


def test_record_warns_about_uncommitted_documents_and_honours_no_tag(run_cli, repo):
    mrd = repo / "docs" / "product-research" / "concept" / "mrd.md"
    mrd.write_text(mrd.read_text() + "\n")
    result = gate(
        run_cli, repo, "record", "G0", "--decision", "pass", "--reviewer", "a", "--no-tag"
    )
    assert result.code == 0
    assert "npu-gate record (p): warning: uncommitted changes in product-research documents" in (
        result.err
    )
    assert "docs/product-research/concept/mrd.md" in result.err
    record = record_json(repo, "G0")
    assert record["git"]["dirty"] is True and "tag" not in record
    assert git(repo, "tag", "--list") == ""


def test_reopened_gates_get_numbered_tags(run_cli, repo):
    gate(run_cli, repo, "record", "G0", "--decision", "pass", "--reviewer", "a")
    again = gate(
        run_cli,
        repo,
        "record",
        "G0",
        "--decision",
        "pass",
        "--reviewer",
        "a",
        "--reopen",
        "--notes",
        "re-run",
    )
    assert again.code == 0, again.err
    assert record_json(repo, "G0")["tag"] == "npu/p/G0-r1"


def test_failed_decisions_and_refused_tags(run_cli, repo):
    failed = gate(run_cli, repo, "record", "G0", "--decision", "fail", "--reviewer", "a")
    assert failed.code == 0
    assert "tag" not in record_json(repo, "G0") and "git" in record_json(repo, "G0")
    git(repo, "tag", "-a", "npu/p/G0", "-m", "taken")
    taken = gate(
        run_cli,
        repo,
        "record",
        "G0",
        "--decision",
        "pass",
        "--reviewer",
        "a",
        "--reopen",
        "--notes",
        "x",
    )
    assert taken.code == 0 and record_json(repo, "G0")["tag"] == "npu/p/G0-r1"


def test_record_without_git_keeps_no_git_fields(run_cli, fresh, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(fresh.parent))
    assert gate(run_cli, fresh, "record", "G0", "--decision", "pass", "--reviewer", "a").code == 0
    record = record_json(fresh, "G0")
    assert "git" not in record and "tag" not in record


def test_tag_creation_failure_is_a_warning(run_cli, repo, monkeypatch):
    from npu_harness import gitinfo

    monkeypatch.setattr(gitinfo, "create_tag", lambda *args, **kwargs: None)
    result = gate(run_cli, repo, "record", "G0", "--decision", "pass", "--reviewer", "a")
    assert result.code == 0
    assert "npu-gate record (p): warning: could not create tag npu/p/G0" in result.err
    assert "tag" not in record_json(repo, "G0")


def test_record_lists_the_files_to_commit_in_text_and_json(run_cli, repo):
    text = gate(run_cli, repo, "record", "G0", "--decision", "pass", "--reviewer", "a")
    assert text.out.splitlines()[0] == "p: G0 Kickoff: passed by a."
    assert "To commit: .npu/state.json, .npu/gates/G0.json" in text.out
    data = gate(
        run_cli,
        repo,
        "record",
        "G1",
        "--decision",
        "pass",
        "--reviewer",
        "a",
        "--json",
    ).json()
    head = git(repo, "rev-parse", "HEAD")
    assert data == {
        "project": "p",
        "gate": "G1",
        "name": "Concept approval",
        "decision": "pass",
        "status": "passed",
        "reviewer": "a",
        "mode": "auto",
        "record": ".npu/gates/G1.json",
        "stage": "S3",
        "git": {"commit": head, "dirty": False},
        "nested": False,
        "tag": "npu/p/G1",
        "reopened": [],
        "frozen": ["docs/product-research/concept/mrd.md"],
        "warnings": [],
        "to_commit": [".npu/state.json", ".npu/gates/G1.json"],
    }


def test_record_json_without_git(run_cli, fresh, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(fresh.parent))
    data = gate(
        run_cli, fresh, "record", "G0", "--decision", "fail", "--reviewer", "a", "--json"
    ).json()
    assert data["git"] is None and data["tag"] is None and data["status"] == "failed"
    assert data["to_commit"] == [".npu/state.json", ".npu/gates/G0.json"]


def test_record_keeps_an_unattended_reviewer_and_the_notes_as_given(run_cli, repo):
    notes = (
        'Unattended run (A10).\nHuman judgement: G1-H8 agreed; G1-H3 needs\n  a re-check, "later".'
    )
    result = gate(
        run_cli,
        repo,
        "record",
        "G0",
        "--decision",
        "pass",
        "--reviewer",
        "product-owner (unattended)",
        "--notes",
        notes,
    )
    assert result.code == 0, result.err
    record = record_json(repo, "G0")
    assert record["reviewer"] == "product-owner (unattended)" and record["notes"] == notes
    assert "passed by product-owner (unattended)." in result.out
    message = git(repo, "tag", "-l", "--format=%(contents)", "npu/p/G0")
    assert "by product-owner (unattended)" in message


@pytest.fixture
def nested(tmp_path, run_cli, good_project_v2, monkeypatch):
    """A plugin-like repo with the project in examples/demo/ and a later unrelated commit."""
    for key, value in GIT_ENV.items():
        monkeypatch.setenv(key, value)
    top = tmp_path / "plugin"
    project = top / "examples" / "demo"
    project.mkdir(parents=True)
    assert (
        run_cli(cli_state.main, ["init", "--project", "demo", "--project-dir", str(project)]).code
        == 0
    )
    for name in ("CLAUDE.md", "config", "docs"):
        source = good_project_v2 / name
        if source.is_dir():
            shutil.copytree(source, project / name)
        else:
            shutil.copy(source, project / name)
    (top / "README.md").write_text("plugin\n")
    git(top, "init", "-q")
    git(top, "add", ".")
    git(top, "commit", "-q", "-m", "docs(demo): approve for G0")
    touched = git(top, "rev-parse", "HEAD")
    (top / "other.md").write_text("another project's commit\n")
    git(top, "add", "other.md")
    git(top, "commit", "-q", "-m", "docs(other): unrelated")
    return top, project, touched


def test_a_nested_project_records_and_tags_its_own_latest_commit(run_cli, nested):
    top, project, touched = nested
    head = git(top, "rev-parse", "HEAD")
    (top / "other.md").write_text("uncommitted work elsewhere\n")
    result = gate(run_cli, project, "record", "G0", "--decision", "pass", "--reviewer", "a")
    assert result.code == 0, result.err
    record = record_json(project, "G0")
    assert record["git"] == {"commit": touched, "dirty": False}
    assert git(top, "rev-list", "-n", "1", "npu/demo/G0") == touched
    assert f"Tag: npu/demo/G0 on {touched[:12]}." in result.out
    assert "npu-gate record (demo): warning:" in result.err
    assert f"recorded and tagged {touched[:12]}" in result.err and head[:12] in result.err
    assert "examples/demo" in result.err
    data = gate(
        run_cli,
        project,
        "record",
        "G0",
        "--decision",
        "pass",
        "--reviewer",
        "a",
        "--reopen",
        "--notes",
        "again",
        "--json",
    ).json()
    assert data["nested"] is True and data["tag"] == "npu/demo/G0-r1"
    assert any("not HEAD" in w for w in data["warnings"])


def test_a_nested_project_at_head_needs_no_warning(run_cli, nested):
    top, project, _ = nested
    (project / "notes.md").write_text("touch the project\n")
    git(top, "add", ".")
    git(top, "commit", "-q", "-m", "docs(demo): notes")
    result = gate(run_cli, project, "record", "G0", "--decision", "pass", "--reviewer", "a")
    assert result.code == 0 and "not HEAD" not in result.err


def test_a_nested_project_never_committed_gets_no_commit_or_tag(run_cli, nested):
    top, project, _ = nested
    fresh = top / "examples" / "fresh"
    shutil.copytree(project, fresh, ignore=shutil.ignore_patterns(".git"))
    data = gate(
        run_cli, fresh, "record", "G0", "--decision", "pass", "--reviewer", "a", "--json"
    ).json()
    assert data["git"] is None and data["tag"] is None
    assert "git" not in record_json(fresh, "G0")
    assert any("no commit touches examples/fresh" in w for w in data["warnings"])


# ---------------------------------------------------------------- approve-docs (A4)

IDEATION = ("docs", "product-research", "concept", "ideation.md")


def draft(root, *parts, version="0.3"):
    """Turn an approved fixture document back into a draft at ``version``."""
    path = root.joinpath(*parts)
    text = path.read_text()
    text = text.replace("| 1.0 | Approved |", f"| {version} | Draft |", 1)
    lines = text.split("\n")
    last = max(i for i, line in enumerate(lines) if line.startswith("| 1.0 | 20"))
    lines.insert(last + 1, f"| {version} | 2026-12-11 | product-manager | Edited |")
    path.write_text("\n".join(lines))
    return path


def test_approve_docs_approves_drafts_and_skips_settled_documents(run_cli, fresh):
    path = draft(fresh, *IDEATION)
    before = {p: p.read_text() for p in (fresh / "docs").rglob("*.md")}
    dry = gate(run_cli, fresh, "approve-docs", "G1", "--dry-run", "--date", "2026-12-15")
    assert dry.code == 0, dry.err
    assert "would approve 1 documents" in dry.out
    assert {p: p.read_text() for p in (fresh / "docs").rglob("*.md")} == before
    result = gate(
        run_cli, fresh, "approve-docs", "G1", "--reviewer", "product-owner", "--date", "2026-12-15"
    )
    assert result.code == 0, result.err
    lines = result.out.splitlines()
    assert lines[0] == "p: G1 Concept approval: approved 1 documents (2026-12-15)."
    assert "  docs/product-research/concept/ideation.md: 0.3 Draft -> 1.0 Approved" in lines
    assert "Changed (not committed): docs/product-research/concept/ideation.md" in result.out
    assert "| 1.0 | Approved | 2026-12-15 |" in path.read_text()
    assert "| 1.0 | 2026-12-15 | product-owner | Approved for G1 |" in path.read_text()
    again = gate(run_cli, fresh, "approve-docs", "G1", "--json").json()
    assert again["changed"] == [] and again["files"] == []


def test_approve_docs_json_shape(run_cli, fresh):
    draft(fresh, "docs", "program", "risk-register.md", version="0.4")
    data = gate(run_cli, fresh, "approve-docs", "G0", "--json", "--date", "2026-12-15").json()
    assert data == {
        "project": "p",
        "gate": "G0",
        "dry_run": False,
        "date": "2026-12-15",
        "reviewer": None,
        "changed": [
            {
                "path": "docs/program/risk-register.md",
                "from": "0.4",
                "to": "1.0",
                "status_from": "Draft",
            }
        ],
        "skipped": [],
        "problems": [],
        "files": ["docs/program/risk-register.md"],
    }
    text = (fresh / "docs" / "program" / "risk-register.md").read_text()
    assert "| 1.0 | 2026-12-15 | program-manager | Approved for G0 |" in text


def test_approve_docs_g2_reapproves_concept_documents_changed_since_g1(run_cli, fresh):
    draft(fresh, *IDEATION, version="1.1")
    data = gate(run_cli, fresh, "approve-docs", "G2", "--json", "--date", "2026-12-15").json()
    assert [c["path"] for c in data["changed"]] == ["docs/product-research/concept/ideation.md"]
    assert data["changed"][0]["to"] == "2.0"


def test_approve_docs_refuses_problems_and_writes_nothing(run_cli, fresh):
    path = draft(fresh, *IDEATION)
    broken = fresh / "docs" / "product-research" / "concept" / "market-sizing.md"
    broken.write_text("# Market sizing\n\nNo control table.\n")
    result = gate(run_cli, fresh, "approve-docs", "G1")
    assert result.code == 1
    assert "market-sizing.md: no document control table" in result.err
    assert "| 0.3 | Draft |" in path.read_text()


def test_approve_docs_refuses_frozen_documents_without_an_eco(run_cli, good_project_v2):
    draft(good_project_v2, *IDEATION, version="1.1")
    result = gate(run_cli, good_project_v2, "approve-docs", "G2")
    assert result.code == 1 and "is frozen" in result.err


def test_approve_docs_usage_errors_and_other_gates(run_cli, fresh, good_project):
    assert gate(run_cli, fresh, "approve-docs", "G77").code == 2
    bad_date = gate(run_cli, fresh, "approve-docs", "G1", "--date", "2026-13-01")
    assert bad_date.code == 2 and "invalid date" in bad_date.err
    later = gate(run_cli, fresh, "approve-docs", "G6")
    assert later.code == 1 and "approve-docs covers G0, G1, G2, G3, G4 and G5, not G6" in later.err
    v1 = gate(run_cli, good_project, "approve-docs", "G1")
    assert v1.code == 0 and "layout 1" in v1.out


def test_approve_docs_never_commits(run_cli, repo):
    head = git(repo, "rev-parse", "HEAD")
    draft(repo, *IDEATION)
    assert gate(run_cli, repo, "approve-docs", "G1").code == 0
    assert git(repo, "rev-parse", "HEAD") == head
    assert "ideation.md" in git(repo, "status", "--porcelain")


def test_g0_records_the_risk_register_alone_when_it_is_the_only_document(run_cli, tmp_path):
    root = tmp_path / "solo"
    root.mkdir()
    assert run_cli(cli_state.main, ["init", "--project", "s", "--project-dir", str(root)]).code == 0
    (root / "CLAUDE.md").write_text("# s\n")
    (root / "config").mkdir()
    (root / "config" / "toolchain.lock").write_text(
        '[tools.python]\nfound = true\nversion = "3.12.3"\n\n[tools.git]\nfound = true\n'
    )
    (root / "docs" / "program").mkdir(parents=True)
    risks = (
        "# Risk register\n\n| Document | Version | Status | Date | Owner |\n"
        "| --- | --- | --- | --- | --- |\n| S-PRG-RISK | 0.1 | Draft | 2026-12-14 | pm |\n\n"
        "| ID | Risk | Likelihood | Impact | Owner | Mitigation | Trigger | Status |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "| RISK-001 | r | 1 | 1 | pm | m | t | Open |\n\n"
        "## Revision history\n\n| Version | Date | Author | Change |\n| --- | --- | --- | --- |\n"
        "| 0.1 | 2026-12-14 | pm | First draft |\n"
    )
    (root / "docs" / "program" / "risk-register.md").write_text(risks)
    check = gate(run_cli, root, "check", "G0")
    assert "✓ docs_versioned: 1 documents have a control table" in check.out
    assert gate(run_cli, root, "approve-docs", "G0", "--date", "2026-12-14").code == 0
    result = gate(run_cli, root, "record", "G0", "--decision", "pass", "--reviewer", "a")
    assert result.code == 0, result.err + check.out
    assert record_json(root, "G0")["doc_versions"] == {"docs/program/risk-register.md": "1.0"}
