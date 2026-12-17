"""In-process tests for ``npu-state`` (npu_harness.cli_state)."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from npu_harness import cli_common, cli_state
from npu_harness import state as st


def init(run_cli, root, *extra):
    return run_cli(
        cli_state.main, ["init", "--project", "demo", "--project-dir", str(root), *extra]
    )


def test_init_creates_state_and_refuses_overwrite(run_cli, tmp_path):
    result = init(run_cli, tmp_path)
    assert result.code == 0
    assert "Created" in result.out
    data = json.loads((tmp_path / ".npu" / "state.json").read_text())
    assert data["stage"] == "S0"
    assert list(data["gates"]) == [f"G{n}" for n in range(13)]
    assert data["gates"]["G8"]["mode"] == "auto"
    again = init(run_cli, tmp_path)
    assert again.code == 1
    assert "--force" in again.err
    assert init(run_cli, tmp_path, "--force", "--profile", "client").code == 0


def test_usage_errors_exit_2(run_cli, tmp_path):
    assert run_cli(cli_state.main, []).code == 2
    bad = run_cli(cli_state.main, ["init", "--project", "x", "--pdk", "nope"])
    assert bad.code == 2
    assert "invalid choice" in bad.err
    assert run_cli(cli_state.main, ["--help"]).code == 0


def test_project_dir_from_env(run_cli, tmp_path):
    result = run_cli(
        cli_state.main, ["init", "--project", "e"], env={"CLAUDE_PROJECT_DIR": str(tmp_path)}
    )
    assert result.code == 0
    assert (tmp_path / ".npu" / "state.json").is_file()


def test_show_text_and_json(run_cli, tmp_path):
    init(run_cli, tmp_path)
    shown = run_cli(cli_state.main, ["show", "--project-dir", str(tmp_path)])
    assert shown.code == 0
    assert "Stage: S0" in shown.out
    assert "G1 Concept approval: open (auto)" in shown.out
    assert "Active: none" in shown.out
    assert "Frozen: none" in shown.out
    as_json = run_cli(cli_state.main, ["show", "--json", "--project-dir", str(tmp_path)])
    assert as_json.json()["project"] == "demo"


def test_show_without_state_fails(run_cli, tmp_path):
    result = run_cli(cli_state.main, ["show", "--project-dir", str(tmp_path)])
    assert result.code == 1
    assert "npu-state init" in result.err


def test_show_with_broken_gates_toml_still_works(run_cli, tmp_path):
    init(run_cli, tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "gates.toml").write_text("[G1\n")
    result = run_cli(cli_state.main, ["show", "--project-dir", str(tmp_path)])
    assert result.code == 0
    assert "G1 : open" in result.out


def test_render_show_with_active_frozen_and_eco():
    state = st.new_state("p", "edge", "sky130", "open", (("G0", "review"),))
    state = st.set_gate(state, "G0", st.GateState("passed", "review", "2026-01-01T00:00:00Z", None))
    state = st.begin(state, "S1", "/npu:concept", "2026-01-02T00:00:00Z", ())
    state = st.add_frozen(state, ("docs/**",))
    state, _ = st.open_eco(state, ("docs/a.md",), "fix")
    text = cli_state.render_show(state, {"G0": "Kickoff"})
    assert "Active: /npu:concept (S1, since 2026-01-02T00:00:00Z)" in text
    assert "G0 Kickoff: passed (review, 2026-01-01T00:00:00Z)" in text
    assert "Frozen: docs/**" in text
    assert "Open ECOs: ECO-001 (docs/a.md): fix" in text


def test_begin_end_and_entry_gate_refusal(run_cli, tmp_path):
    init(run_cli, tmp_path)
    s0 = run_cli(
        cli_state.main, ["begin", "S0", "--command", "/npu:init", "--project-dir", str(tmp_path)]
    )
    assert s0.code == 0, s0.err
    assert st.read_state(tmp_path, cli_common.PLUGIN_ROOT).active.command == "/npu:init"
    busy = run_cli(
        cli_state.main, ["begin", "S1", "--command", "/npu:concept", "--project-dir", str(tmp_path)]
    )
    assert busy.code == 1 and "/npu:init (S0) is running" in busy.err
    ended = run_cli(cli_state.main, ["end", "--project-dir", str(tmp_path)])
    assert ended.code == 0
    assert ended.out == "Ended /npu:init (S0). No stage command is running now.\n"
    assert st.read_state(tmp_path, cli_common.PLUGIN_ROOT).active is None
    idle = run_cli(cli_state.main, ["end", "--project-dir", str(tmp_path)])
    assert (idle.code, idle.out) == (0, "No stage command was running.\n")
    refused = run_cli(
        cli_state.main, ["begin", "S1", "--command", "/npu:concept", "--project-dir", str(tmp_path)]
    )
    assert refused.code == 1
    assert "G0 (open)" in refused.err


@pytest.mark.parametrize("stage", ["S99", "s1", "X", ""])
def test_begin_bad_stage_is_a_usage_error(run_cli, tmp_path, stage):
    init(run_cli, tmp_path)
    result = run_cli(
        cli_state.main, ["begin", stage, "--command", "/npu:x", "--project-dir", str(tmp_path)]
    )
    assert result.code == 2


def test_context_plain_and_hook(run_cli, tmp_path):
    init(run_cli, tmp_path)
    plain = run_cli(cli_state.main, ["context", "--project-dir", str(tmp_path)])
    assert plain.code == 0
    assert "stage S0" in plain.out
    assert "Next gate: G0 Kickoff [auto]." in plain.out
    assert "Missing artifacts: CLAUDE.md, config/toolchain.lock" in plain.out
    payload = json.dumps({"hook_event_name": "SessionStart", "cwd": str(tmp_path)})
    hooked = run_cli(cli_state.main, ["context", "--hook"], stdin=payload)
    out = hooked.json()["hookSpecificOutput"]
    assert out["hookEventName"] == "SessionStart"
    assert "Failing checks:" in out["additionalContext"]
    assert out["watchPaths"][0].endswith(".npu/state.json")
    assert out["watchPaths"][1].endswith("config/gates.toml")
    assert len(out["additionalContext"]) <= 2000


def test_context_hook_silent_without_state_and_on_bad_input(run_cli, tmp_path):
    payload = json.dumps({"hook_event_name": "SessionStart", "cwd": str(tmp_path)})
    silent = run_cli(cli_state.main, ["context", "--hook"], stdin=payload)
    assert (silent.code, silent.out) == (0, "")
    broken = run_cli(cli_state.main, ["context", "--hook"], stdin="{nope", cwd=str(tmp_path))
    assert (broken.code, broken.out) == (0, "")
    assert "malformed" in broken.err


def test_context_hook_other_event_has_no_watch_paths(run_cli, tmp_path):
    init(run_cli, tmp_path)
    payload = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(tmp_path)})
    out = run_cli(cli_state.main, ["context", "--hook"], stdin=payload).json()
    assert "watchPaths" not in out["hookSpecificOutput"]


def test_context_hook_file_changed(run_cli, tmp_path):
    init(run_cli, tmp_path)
    changed = {
        "hook_event_name": "FileChanged",
        "cwd": str(tmp_path),
        "file_path": str(tmp_path / ".npu" / "state.json"),
        "event": "change",
    }
    result = run_cli(cli_state.main, ["context", "--hook"], stdin=json.dumps(changed))
    message = result.json()["systemMessage"]
    assert message.startswith("npu: .npu/state.json changed.")
    other = dict(changed, file_path=str(tmp_path / "elsewhere" / "state.json"))
    assert run_cli(cli_state.main, ["context", "--hook"], stdin=json.dumps(other)).out == ""
    no_path = dict(changed, file_path=None)
    assert run_cli(cli_state.main, ["context", "--hook"], stdin=json.dumps(no_path)).out == ""


def test_context_hook_reports_invalid_state(run_cli, tmp_path):
    init(run_cli, tmp_path)
    (tmp_path / ".npu" / "state.json").write_text('{"schema_version": 1}')
    payload = json.dumps({"hook_event_name": "SessionStart", "cwd": str(tmp_path)})
    out = run_cli(cli_state.main, ["context", "--hook"], stdin=payload).json()
    assert "invalid" in out["hookSpecificOutput"]["additionalContext"]


def test_context_hook_never_crashes(run_cli, tmp_path, monkeypatch):
    init(run_cli, tmp_path)

    def boom(*_args, **_kwargs):
        raise RuntimeError("disk on fire")

    monkeypatch.setattr(cli_state.checks, "read_snapshot", boom)
    payload = json.dumps({"hook_event_name": "SessionStart", "cwd": str(tmp_path)})
    result = run_cli(cli_state.main, ["context", "--hook"], stdin=payload)
    assert result.code == 0
    assert "disk on fire" in result.err


def test_context_after_phase_one_points_at_g3(good_project, run_cli):
    result = run_cli(cli_state.main, ["context", "--project-dir", str(good_project)])
    out = result.out
    assert "Next gate: G3 Architecture review [auto]." in out
    assert "complete; stage" not in out
    # Fifteen G3 artifacts are missing: the line names three and counts the rest.
    assert "Missing artifacts: docs/architecture-and-plan/architecture/sota-survey.md, " in out
    assert "and 12 more (npu-gate check G3 lists them)" in out
    # Frozen paths come before the gate detail, so truncation never drops them.
    frozen = out.index("Frozen (edit only with an ECO the user approves)")
    assert frozen < out.index("Next gate: G3")


def _pass_stage_two(root):
    path = root / ".npu" / "state.json"
    data = json.loads(path.read_text())
    for gid in ("G3", "G4"):
        data["gates"][gid] = dict(data["gates"]["G2"], record=f".npu/gates/{gid}.json")
    data["stage"] = "S6"
    path.write_text(json.dumps(data))


def test_context_after_stage_two(good_project, run_cli):
    _pass_stage_two(good_project)
    out = run_cli(cli_state.main, ["context", "--project-dir", str(good_project)]).out
    # Stage 3 is built: S6 work is judged at G5 in partial mode until S8 joins it.
    assert "Next gate: G5 RTL freeze [auto], checked with --partial S6." in out
    assert "Main stage 2" not in out


def test_context_lists_a_few_missing_artifacts_in_full(good_project, plugin_root):
    from npu_harness import checks, gates

    state = st.read_state(good_project, plugin_root)
    g3 = gates.gate_by_id(gates.read_gates(good_project, plugin_root), "G3")
    snap = checks.read_snapshot(good_project, plugin_root)
    few = replace(g3, artifacts=g3.artifacts[:4])
    text = cli_state.render_context(state, (few,), snap)
    assert "Missing artifacts: " + ", ".join(g3.artifacts[:4]) in text
    assert "more (npu-gate check" not in text


def test_render_context_no_gate_ahead_and_open_ecos(good_project, plugin_root):
    from npu_harness import checks, gates

    state = st.read_state(good_project, plugin_root)
    state, _ = st.open_eco(state, ("docs/requirements/srs.md",), "late fix")
    defs = gates.read_gates(good_project, plugin_root)[:3]
    snap = checks.read_snapshot(good_project, plugin_root)
    text = cli_state.render_context(state, defs, snap)
    assert "No open gate ahead of this stage." in text
    assert "Open ECOs: ECO-001" in text


def test_doctor_json_and_lock(run_cli, tmp_path):
    result = run_cli(
        cli_state.main, ["doctor", "--json", "--write-lock", "--project-dir", str(tmp_path)]
    )
    data = result.json()
    assert data["tools"][0]["name"] == "python"
    assert result.code == (0 if data["ok"] else 1)
    assert (tmp_path / "config" / "toolchain.lock").is_file()
    assert "wrote" in result.err


def test_doctor_text_fails_without_git(run_cli, tmp_path, monkeypatch):
    monkeypatch.setattr(cli_state.shutil, "which", lambda name: None)
    result = run_cli(cli_state.main, ["doctor", "--project-dir", str(tmp_path)])
    assert result.code == 1
    assert "✗ git: not found (required)" in result.out


def test_doctor_reports_optional_stage_two_tools(run_cli, tmp_path, monkeypatch):
    found = {"git": "/usr/bin/git", "python3": "/usr/bin/python3", "ruff": "/usr/bin/ruff"}
    monkeypatch.setattr(cli_state.shutil, "which", found.get)
    monkeypatch.setattr(cli_state.lint, "has_module", lambda name: name == "pytest")
    text = run_cli(cli_state.main, ["doctor", "--project-dir", str(tmp_path)])
    out = text.out
    assert "Stage 2 tools (optional, never in the lock):" in out
    assert "✓ ruff (/usr/bin/ruff): hook 8: lint the golden model" in out
    assert "✓ pytest (python module)" in out
    assert "! verilator: not found (optional, hook 7: HDL lint)" in out
    data = run_cli(
        cli_state.main, ["doctor", "--json", "--write-lock", "--project-dir", str(tmp_path)]
    ).json()
    stage2 = {tool["name"]: tool for tool in data["stage2"]}
    assert stage2["ruff"]["found"] is True and stage2["verilator"]["found"] is False
    # Optional tools never change the exit code or reach the lock.
    assert data["ok"] is (text.code == 0)
    assert "peakrdl" not in (tmp_path / "config" / "toolchain.lock").read_text()


def test_eco_open_close(run_cli, tmp_path):
    init(run_cli, tmp_path)
    opened = run_cli(
        cli_state.main,
        [
            "eco",
            "open",
            "--path",
            "docs/a.md",
            "--path",
            "docs/b.md",
            "--reason",
            "fix",
            "--project-dir",
            str(tmp_path),
        ],
    )
    assert opened.code == 0
    assert "ECO-001 open for docs/a.md, docs/b.md." in opened.out
    closed = run_cli(cli_state.main, ["eco", "close", "ECO-001", "--project-dir", str(tmp_path)])
    assert closed.code == 0
    missing = run_cli(cli_state.main, ["eco", "close", "ECO-007", "--project-dir", str(tmp_path)])
    assert missing.code == 1
    assert "ECO-007" in missing.err


# ---------------------------------------------------------------- fix round: init fields


def test_init_records_concept_fields(run_cli, tmp_path):
    result = init(
        run_cli,
        tmp_path,
        "--as-of",
        "2017-06-01",
        "--pilot",
        "fpga",
        "--business-model",
        "open-source",
        "--profile",
        "embedded",
        "--pdk",
        "none",
    )
    assert result.code == 0, result.err
    data = run_cli(cli_state.main, ["show", "--json", "--project-dir", str(tmp_path)]).json()
    assert (data["as_of"], data["pilot"], data["business_model"]) == (
        "2017-06-01",
        "fpga",
        "open-source",
    )
    text = run_cli(cli_state.main, ["show", "--project-dir", str(tmp_path)]).out
    assert "As of: 2017-06-01; pilot: fpga; business model: open-source" in text
    context = run_cli(cli_state.main, ["context", "--project-dir", str(tmp_path)]).out
    assert "as of 2017-06-01, pilot fpga, business model open-source" in context


def test_init_defaults_as_of_to_today(run_cli, tmp_path):
    init(run_cli, tmp_path)
    data = run_cli(cli_state.main, ["show", "--json", "--project-dir", str(tmp_path)]).json()
    assert (data["as_of"], data["pilot"], data["business_model"]) == (
        "2026-12-14",
        "open-shuttle",
        "commercial",
    )


@pytest.mark.parametrize(
    "extra",
    [
        ["--as-of", "2017-13-01"],
        ["--as-of", "June 2017"],
        ["--pilot", "asic"],
        ["--business-model", "charity"],
        ["--pdk", "tsmc7"],
    ],
)
def test_init_rejects_bad_values(run_cli, tmp_path, extra):
    result = init(run_cli, tmp_path, *extra)
    assert result.code == 2
    assert not (tmp_path / ".npu").exists()


@pytest.mark.parametrize("name", ["", "  ", "bad name", "-dash", "x" * 65])
def test_init_rejects_bad_project_names(run_cli, tmp_path, name):
    result = run_cli(cli_state.main, ["init", "--project", name, "--project-dir", str(tmp_path)])
    assert result.code == 2


def test_init_reports_os_errors_without_traceback(run_cli, tmp_path):
    (tmp_path / ".npu" / "state.json").mkdir(parents=True)
    result = init(run_cli, tmp_path)
    assert result.code == 1
    assert "npu-state init:" in result.err and "Traceback" not in result.err


def test_show_reports_unreadable_state(run_cli, tmp_path):
    init(run_cli, tmp_path)
    (tmp_path / ".npu" / "state.json").write_bytes(b"\xff\xfe")
    result = run_cli(cli_state.main, ["show", "--project-dir", str(tmp_path)])
    assert result.code == 1
    assert "cannot read" in result.err


def test_show_reports_old_states_with_defaults(run_cli, tmp_path):
    init(run_cli, tmp_path)
    path = tmp_path / ".npu" / "state.json"
    data = json.loads(path.read_text())
    for key in ("as_of", "pilot", "business_model"):
        data.pop(key)
    path.write_text(json.dumps(data))
    text = run_cli(cli_state.main, ["show", "--project-dir", str(tmp_path)]).out
    assert "As of: not set; pilot: open-shuttle; business model: commercial" in text


# ---------------------------------------------------------------- fix round: begin rules


def test_begin_refuses_closed_and_unbuilt_stages(run_cli, good_project):
    closed = run_cli(
        cli_state.main,
        ["begin", "S3", "--command", "/npu:requirements", "--project-dir", str(good_project)],
    )
    assert closed.code == 1 and "G2 has passed" in closed.err
    unbuilt = run_cli(
        cli_state.main,
        ["begin", "S9", "--command", "/npu:synth", "--project-dir", str(good_project)],
    )
    assert unbuilt.code == 1 and "S9 is not built" in unbuilt.err
    beyond = run_cli(
        cli_state.main,
        ["begin", "S16", "--command", "/npu:release", "--project-dir", str(good_project)],
    )
    assert beyond.code == 1 and "not built" in beyond.err


def test_begin_opens_stage_four_after_g2(run_cli, good_project):
    begun = run_cli(
        cli_state.main,
        ["begin", "S4", "--command", "/npu:architecture", "--project-dir", str(good_project)],
    )
    assert begun.code == 0, begun.err
    state = json.loads((good_project / ".npu" / "state.json").read_text())
    assert state["active"]["stage"] == "S4"


def test_begin_resumes_the_same_command(run_cli, tmp_path):
    init(run_cli, tmp_path)
    args = ["begin", "S0", "--command", "/npu:init", "--project-dir", str(tmp_path)]
    assert run_cli(cli_state.main, args).code == 0
    again = run_cli(cli_state.main, args)
    assert again.code == 0


# ---------------------------------------------------------------- fix round: ECO paths


def test_eco_open_normalises_paths_and_accepts_both_flags(run_cli, good_project):
    srs = good_project / "docs" / "requirements" / "srs.md"
    result = run_cli(
        cli_state.main,
        [
            "eco",
            "open",
            "--paths",
            "./docs/requirements/srs.md",
            str(good_project / "docs" / "requirements" / "prd.md"),
            "--path",
            "docs//business/mrd.md",
            "--reason",
            "late change",
            "--project-dir",
            str(good_project),
        ],
    )
    assert result.code == 0, result.err
    state = st.read_state(good_project, cli_common.PLUGIN_ROOT)
    assert state.eco[0].paths == (
        "docs/requirements/srs.md",
        "docs/requirements/prd.md",
        "docs/business/mrd.md",
    )
    assert srs.exists()


def test_eco_open_rejects_paths_outside_the_project(run_cli, good_project, tmp_path):
    result = run_cli(
        cli_state.main,
        [
            "eco",
            "open",
            "--paths",
            str(tmp_path / "elsewhere.md"),
            "--reason",
            "x",
            "--project-dir",
            str(good_project),
        ],
    )
    assert result.code == 1
    assert "outside the project" in result.err


def test_eco_close_rehashes_approved_changes(run_cli, good_project):
    from npu_harness import checks

    def intact():
        snap = checks.read_snapshot(good_project, cli_common.PLUGIN_ROOT)
        return checks.frozen_intact(snap, ())

    args = ["--project-dir", str(good_project)]
    opened = run_cli(
        cli_state.main,
        [
            "eco",
            "open",
            "--paths",
            "docs/requirements/srs.md",
            "docs/requirements/new.md",
            "--reason",
            "fix",
            *args,
        ],
    )
    assert opened.code == 0
    srs = good_project / "docs" / "requirements" / "srs.md"
    srs.write_text(srs.read_text() + "\nApproved change.\n")
    (good_project / "docs" / "requirements" / "new.md").write_text("# new\n")
    assert intact()[0]
    context = run_cli(cli_state.main, ["context", *args]).out
    assert "Frozen files changed" not in context
    assert run_cli(cli_state.main, ["eco", "close", "ECO-001", *args]).code == 0
    assert intact()[0], intact()
    record = json.loads((good_project / ".npu" / "gates" / "G2.json").read_text())
    assert "docs/requirements/srs.md" in record["frozen_hashes"]
    assert "docs/requirements/new.md" in record["frozen_hashes"]
    (good_project / "docs" / "requirements" / "later.md").write_text("# later\n")
    assert "later.md was added under a frozen path since G2" in intact()[1]
    (good_project / "docs" / "requirements" / "later.md").unlink()
    srs.write_text("tampered")
    assert not intact()[0]
    context = run_cli(cli_state.main, ["context", *args]).out
    assert "Frozen files changed without an ECO: docs/requirements/srs.md changed" in context


def test_context_when_the_next_gate_is_ready(run_cli, good_project):
    path = good_project / ".npu" / "state.json"
    data = json.loads(path.read_text())
    data["gates"]["G2"] = {"status": "open", "mode": "review", "decided_at": None, "record": None}
    data["stage"] = "S3"
    path.write_text(json.dumps(data))
    (good_project / ".npu" / "gates" / "G2.json").unlink()
    out = run_cli(cli_state.main, ["context", "--project-dir", str(good_project)]).out
    assert "Next gate: G2 Spec freeze [auto]." in out
    assert "All 11 checks pass; run /npu:gate G2 to decide." in out
    assert "Missing artifacts" not in out


def test_init_refuses_a_state_that_fails_its_schema(run_cli, tmp_path, monkeypatch):
    monkeypatch.setattr(cli_state.st, "validate_state_data", lambda data, root: ("$: broken",))
    result = init(run_cli, tmp_path)
    assert result.code == 1 and "fails its schema" in result.err
    assert not (tmp_path / ".npu" / "state.json").exists()


# ---------------------------------------------------------------- round 2: integrity, set, doctor


def state_cli(run_cli, root, *argv):
    return run_cli(cli_state.main, [*argv, "--project-dir", str(root)])


def test_begin_refuses_a_state_whose_records_are_missing(run_cli, tmp_path):
    init(run_cli, tmp_path)
    path = tmp_path / ".npu" / "state.json"
    data = json.loads(path.read_text())
    for gid in ("G0", "G1"):
        data["gates"][gid].update(
            status="passed", decided_at="2026-12-14T09:00:00Z", record=f".npu/gates/{gid}.json"
        )
    path.write_text(json.dumps(data))
    result = state_cli(run_cli, tmp_path, "begin", "S3", "--command", "/npu:requirements")
    assert result.code == 1
    assert "cannot begin S3: G0 is passed but .npu/gates/G0.json is missing" in result.err


def test_eco_close_keeps_the_record_digest_in_step(run_cli, good_project, plugin_root):
    from npu_harness import checks

    state_cli(
        run_cli, good_project, "eco", "open", "--paths", "docs/requirements/srs.md", "--reason", "r"
    )
    srs = good_project / "docs" / "requirements" / "srs.md"
    srs.write_text(srs.read_text() + "\n")
    assert state_cli(run_cli, good_project, "eco", "close", "ECO-001").code == 0
    snap = checks.read_snapshot(good_project, plugin_root)
    assert checks.state_valid(snap, ())[0], checks.state_valid(snap, ())
    assert checks.frozen_intact(snap, ())[0]


def test_set_amends_fixed_choices_and_logs_them(run_cli, tmp_path, plugin_root):
    init(run_cli, tmp_path)
    result = state_cli(
        run_cli, tmp_path, "set", "--pdk", "ihp-sg13g2", "--pilot", "fpga", "--as-of", "2026-11-30"
    )
    assert result.code == 0, result.err
    assert "pdk: sky130 -> ihp-sg13g2" in result.out
    state = st.read_state(tmp_path, plugin_root)
    assert (state.pdk, state.pilot, state.as_of) == ("ihp-sg13g2", "fpga", "2026-11-30")
    log = (tmp_path / ".npu" / "logs" / "state-changes.jsonl").read_text().splitlines()
    entry = json.loads(log[-1])
    assert entry["command"] == "set" and entry["at"] == "2026-12-14T10:00:00Z"
    assert entry["changes"]["pdk"] == ["sky130", "ihp-sg13g2"]
    same = state_cli(run_cli, tmp_path, "set", "--pdk", "ihp-sg13g2")
    assert same.code == 0 and "Nothing changed" in same.out
    assert len((tmp_path / ".npu" / "logs" / "state-changes.jsonl").read_text().splitlines()) == 1
    more = state_cli(
        run_cli, tmp_path, "set", "--profile", "client", "--business-model", "academic"
    )
    assert more.code == 0


def test_set_usage_and_refusal(run_cli, tmp_path, good_project):
    init(run_cli, tmp_path)
    assert state_cli(run_cli, tmp_path, "set").code == 2
    assert state_cli(run_cli, tmp_path, "set", "--pdk", "tsmc3").code == 2
    assert state_cli(run_cli, tmp_path, "set", "--as-of", "2026-13-01").code == 2
    closed = state_cli(run_cli, good_project, "set", "--pdk", "sky130")
    assert closed.code == 1 and "G1 is passed" in closed.err


def test_doctor_shows_the_tool_profile(run_cli, tmp_path, monkeypatch):
    monkeypatch.setattr(cli_state.shutil, "which", lambda name: None)
    plain = run_cli(cli_state.main, ["doctor", "--project-dir", str(tmp_path)])
    assert plain.out.splitlines()[0] == "Tool profile: asic-shuttle (pilot open-shuttle)"
    assert "! klayout: not found" in plain.out
    init(run_cli, tmp_path, "--pilot", "fpga")
    fpga = run_cli(cli_state.main, ["doctor", "--json", "--project-dir", str(tmp_path)])
    data = fpga.json()
    assert data["profile"] == "fpga" and data["pilot"] == "fpga"
    names = [tool["name"] for tool in data["tools"]]
    assert {"nextpnr-ecp5", "nextpnr-ice40", "openFPGALoader", "icepack"} <= set(names)
    assert "klayout" not in names
    override = run_cli(
        cli_state.main, ["doctor", "--pilot", "open-shuttle", "--project-dir", str(tmp_path)]
    )
    assert override.out.startswith("Tool profile: asic-shuttle (pilot open-shuttle)")


def test_doctor_with_a_corrupt_state_uses_the_default_pilot(run_cli, tmp_path, monkeypatch):
    monkeypatch.setattr(cli_state.shutil, "which", lambda name: None)
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text("{")
    result = run_cli(cli_state.main, ["doctor", "--project-dir", str(tmp_path)])
    assert result.out.startswith("Tool profile: asic-shuttle (pilot open-shuttle)")


def test_eco_close_rehashes_records_of_reopened_gates_without_a_digest(
    run_cli, good_project, plugin_root
):
    from npu_harness import checks, cli_gate

    reopen = ["record", "G1", "--decision", "fail", "--reviewer", "a", "--reopen", "--notes", "x"]
    args = ["--project-dir", str(good_project)]
    assert run_cli(cli_gate.main, [*reopen, "--cascade", *args]).code == 0
    state_cli(
        run_cli, good_project, "eco", "open", "--paths", "docs/requirements/srs.md", "--reason", "r"
    )
    srs = good_project / "docs" / "requirements" / "srs.md"
    srs.write_text(srs.read_text() + "\n")
    assert state_cli(run_cli, good_project, "eco", "close", "ECO-001").code == 0
    state = st.read_state(good_project, plugin_root)
    assert st.gate_state(state, "G2").frozen_digest is None
    assert checks.state_valid(checks.read_snapshot(good_project, plugin_root), ())[0]


# ---------------------------------------------------------------- update 1: decision fields


def test_init_defaults_follow_the_decisions(run_cli, tmp_path, plugin_root):
    assert init(run_cli, tmp_path).code == 0
    data = json.loads((tmp_path / ".npu" / "state.json").read_text())
    assert (data["profile"], data["pdk"], data["shuttle"]) == ("edge", "sky130", None)
    assert data["tile"] == {"mode": "estimate"}
    assert (data["tracker"], data["automotive"], data["ci"]) == ("markdown", False, "github")
    assert (data["eda_vendor"], data["layout_version"]) == ("undecided", 2)
    assert {gate["mode"] for gate in data["gates"].values()} == {"auto"}


def test_init_takes_every_decision_flag(run_cli, tmp_path, plugin_root):
    result = init(
        run_cli,
        tmp_path,
        "--segment",
        "client",
        "--pdk",
        "gf180mcu",
        "--shuttle",
        "wafer-space-gf180",
        "--tile",
        "2x2",
        "--slots",
        "2",
        "--tracker",
        "github",
        "--automotive",
        "on",
        "--ci",
        "none",
        "--eda-vendor",
        "synopsys",
    )
    assert result.code == 0, result.err
    state = st.read_state(tmp_path, plugin_root)
    assert (state.profile, state.pdk, state.shuttle) == ("client", "gf180mcu", "wafer-space-gf180")
    assert state.tile == st.Tile("fixed", tiles="2x2", slots=2)
    assert (state.tracker, state.automotive, state.ci, state.eda_vendor) == (
        "github",
        True,
        "none",
        "synopsys",
    )
    assert "Pilot: shuttle wafer-space-gf180; tile 2x2 tiles, 2 slots" in result.out


@pytest.mark.parametrize(
    "flags",
    [
        ("--tile", "5x5"),
        ("--tile", "0mm2"),
        ("--slots", "0"),
        ("--slots", "two"),
        ("--automotive", "maybe"),
        ("--tracker", "jira"),
        ("--shuttle", "has space"),
        ("--eda-vendor", "ansys"),
        ("--ci", "gitlab"),
    ],
)
def test_init_rejects_bad_decision_values(run_cli, tmp_path, flags):
    assert init(run_cli, tmp_path, *flags).code == 2


def test_show_and_context_expose_the_decisions(run_cli, tmp_path):
    init(run_cli, tmp_path, "--tile", "0.5mm2", "--automotive", "on")
    shown = state_cli(run_cli, tmp_path, "show").out
    assert (
        "Pilot: shuttle not chosen; tile 0.5 mm2; tracker markdown; automotive on; CI github; "
        "EDA vendor undecided; layout 2"
    ) in shown
    data = state_cli(run_cli, tmp_path, "show", "--json").json()
    assert data["tile"] == {"mode": "fixed", "area_mm2": 0.5} and data["automotive"] is True
    context = state_cli(run_cli, tmp_path, "context").out
    assert "PDK sky130, shuttle not chosen, tile 0.5 mm2" in context
    assert "EDA vendor undecided (ask the user which vendor they prefer)" in context


def test_set_changes_every_decision_while_g1_is_open(run_cli, tmp_path, plugin_root):
    init(run_cli, tmp_path, "--tile", "2x2", "--slots", "3")
    result = state_cli(
        run_cli,
        tmp_path,
        "set",
        "--segment",
        "datacenter",
        "--shuttle",
        "tinytapeout-sky130",
        "--tracker",
        "linear",
        "--automotive",
        "on",
        "--ci",
        "none",
        "--eda-vendor",
        "cadence",
    )
    assert result.code == 0, result.err
    assert "automotive: off -> on" in result.out
    assert "shuttle: none -> tinytapeout-sky130" in result.out
    assert state_cli(run_cli, tmp_path, "set", "--slots", "1").code == 0
    assert st.read_state(tmp_path, plugin_root).tile == st.Tile("fixed", tiles="2x2", slots=1)
    resized = state_cli(run_cli, tmp_path, "set", "--tile", "estimate")
    assert "tile: 2x2 tiles, 1 slot -> estimate, 1 slot" in resized.out
    entry = json.loads(
        (tmp_path / ".npu" / "logs" / "state-changes.jsonl").read_text().splitlines()[-1]
    )
    assert entry["changes"]["tile"] == [
        {"mode": "fixed", "tiles": "2x2", "slots": 1},
        {"mode": "estimate", "slots": 1},
    ]
    state = st.read_state(tmp_path, plugin_root)
    assert (state.profile, state.tracker, state.automotive, state.eda_vendor) == (
        "datacenter",
        "linear",
        True,
        "cadence",
    )


def test_context_with_a_chosen_eda_vendor(run_cli, tmp_path):
    init(run_cli, tmp_path, "--eda-vendor", "siemens")
    context = state_cli(run_cli, tmp_path, "context").out
    assert "EDA vendor siemens;" in context and "ask the user" not in context


# ---------------------------------------------------------------- tiles per PDK (A1/I11)


@pytest.mark.parametrize(
    ("pdk", "tile", "ok"),
    [
        ("gf180mcu", "3x4", True),
        ("gf180mcu", "4x4", True),
        ("gf180mcu", "6x2", False),
        ("gf180mcu", "8x2", False),
        ("sky130", "8x2", True),
        ("sky130", "4x4", False),
        ("ihp-sg13g2", "6x2", True),
        ("ihp-sg13g2", "3x4", True),
        ("sky130", "8x4", False),
        ("other", "8x2", True),
        ("none", "3x4", False),
        ("gf180mcu", "0.5mm2", True),
        ("gf180mcu", "estimate", True),
    ],
)
def test_init_checks_the_tile_against_the_pdk_shuttle(run_cli, tmp_path, pdk, tile, ok):
    result = init(run_cli, tmp_path, "--pdk", pdk, "--tile", tile)
    assert (result.code == 0) is ok, result.err
    if not ok:
        assert result.code == 2 and f"tile {tile} is not offered on {pdk}" in result.err
        assert not (tmp_path / ".npu" / "state.json").exists()


def test_set_checks_the_tile_against_the_new_or_current_pdk(run_cli, tmp_path, plugin_root):
    init(run_cli, tmp_path, "--pdk", "sky130", "--tile", "6x2")
    moved = state_cli(run_cli, tmp_path, "set", "--pdk", "gf180mcu")
    assert moved.code == 2
    assert "tile 6x2 is not offered on gf180mcu (Tiny Tapeout TTGF)" in moved.err
    assert "give --tile too" in moved.err
    assert st.read_state(tmp_path, plugin_root).pdk == "sky130"
    bad = state_cli(run_cli, tmp_path, "set", "--tile", "4x4")
    assert bad.code == 2 and "give --tile too" not in bad.err
    both = state_cli(run_cli, tmp_path, "set", "--pdk", "gf180mcu", "--tile", "4x4")
    assert both.code == 0, both.err
    assert st.read_state(tmp_path, plugin_root).tile == st.Tile("fixed", tiles="4x4")
    assert state_cli(run_cli, tmp_path, "set", "--tracker", "github").code == 0


def test_init_and_set_accept_ip_licensing(run_cli, tmp_path, plugin_root):
    assert init(run_cli, tmp_path, "--business-model", "ip-licensing").code == 0
    assert st.read_state(tmp_path, plugin_root).business_model == "ip-licensing"
    assert state_cli(run_cli, tmp_path, "set", "--business-model", "commercial").code == 0
    back = state_cli(run_cli, tmp_path, "set", "--business-model", "ip-licensing")
    assert back.code == 0 and "business_model: commercial -> ip-licensing" in back.out


def test_env_hook_puts_the_plugin_cli_on_path(run_cli, tmp_path):
    """SessionStart: npu-state env --hook appends the PATH line to CLAUDE_ENV_FILE."""
    env_file = tmp_path / "env.sh"
    env = {"CLAUDE_ENV_FILE": str(env_file), "CLAUDE_PLUGIN_ROOT": str(tmp_path / "plug")}
    result = run_cli(cli_state.main, ["env", "--hook"], env=env)
    assert result.code == 0
    assert result.out == ""
    assert f'export PATH="{tmp_path}/plug/scripts/cli:$PATH"' in env_file.read_text("utf-8")


def test_env_prints_the_path_line_for_other_shells(run_cli, tmp_path):
    """Without --hook it prints the line, for `eval "$(npu-state env)"`."""
    result = run_cli(cli_state.main, ["env"], env={"CLAUDE_PLUGIN_ROOT": str(tmp_path)})
    assert result.code == 0
    assert result.out == f'export PATH="{tmp_path}/scripts/cli:$PATH"\n'
