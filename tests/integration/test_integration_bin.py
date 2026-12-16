"""Integration tests: run the ``scripts/cli/`` launchers as subprocesses with hook JSON.

These exercise the exact commands that ``hooks/hooks.json`` registers, with
``${CLAUDE_PLUGIN_ROOT}`` expanded the way Claude Code expands it.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.hookrun import BIN, HOOKS, ROOT, run_bin, run_hook


def test_launchers_are_executable_python():
    for name in ("npu-state", "npu-gate", "npu-guard", "npu-trace", "npu-source"):
        path = BIN / name
        assert os.access(path, os.X_OK)
        assert path.read_text().startswith("#!/usr/bin/env python3\n")
        assert run_bin(name, "--help").returncode == 0


def test_hooks_json_shape():
    assert set(HOOKS["hooks"]) == {
        "SessionStart",
        "PreToolUse",
        "PostToolUse",
        "SubagentStop",
        "Stop",
        "FileChanged",
    }
    assert HOOKS["hooks"]["SessionStart"][0]["matcher"] == "startup|resume|clear|compact"
    assert HOOKS["hooks"]["PreToolUse"][0]["matcher"] == "Write|Edit|NotebookEdit"
    assert HOOKS["hooks"]["PreToolUse"][1]["matcher"] == "Bash"
    assert HOOKS["hooks"]["PreToolUse"][1]["hooks"] == HOOKS["hooks"]["PreToolUse"][0]["hooks"]
    assert HOOKS["hooks"]["PostToolUse"][0]["matcher"] == "Write|Edit"
    assert HOOKS["hooks"]["PostToolUse"][1]["matcher"] == "Write|Edit"
    assert HOOKS["hooks"]["SubagentStop"][0]["matcher"] == "^npu:"
    assert "matcher" not in HOOKS["hooks"]["Stop"][0]
    assert HOOKS["hooks"]["FileChanged"][0]["matcher"] == "state.json|gates.toml"


EVENTS_WITH_SAMPLE = {
    "SessionStart": {"hook_event_name": "SessionStart", "source": "startup"},
    "PreToolUse": {
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "tool_input": {"file_path": "/tmp/x/docs/requirements/srs.md", "content": "x"},
    },
    "PostToolUse": {
        "hook_event_name": "PostToolUse",
        "tool_name": "Edit",
        "tool_input": {"file_path": "/tmp/x/docs/requirements/srs.md"},
    },
    "Stop": {"hook_event_name": "Stop", "stop_hook_active": False},
    "FileChanged": {"hook_event_name": "FileChanged", "file_path": "/tmp/x/.npu/state.json"},
}


@pytest.mark.parametrize("event", sorted(EVENTS_WITH_SAMPLE))
def test_every_hook_is_silent_outside_an_npu_project(event, tmp_path):
    payload = dict(EVENTS_WITH_SAMPLE[event], cwd=str(tmp_path))
    done = run_hook(event, payload, project=tmp_path)
    assert (done.returncode, done.stdout) == (0, "")


@pytest.mark.parametrize("event", sorted(EVENTS_WITH_SAMPLE))
@pytest.mark.parametrize("garbage", ["", "{not json", "[1, 2, 3]", "null"])
def test_every_hook_survives_malformed_input(event, garbage, good_project):
    done = run_hook(event, garbage, project=good_project)
    assert done.returncode == 0
    assert "Traceback" not in done.stderr


def test_pretooluse_denies_frozen_path(good_project):
    payload = {
        "hook_event_name": "PreToolUse",
        "cwd": str(good_project),
        "tool_name": "Edit",
        "tool_input": {"file_path": str(good_project / "docs" / "requirements" / "srs.md")},
    }
    done = run_hook("PreToolUse", payload, project=good_project)
    assert done.returncode == 0
    decision = json.loads(done.stdout)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"
    assert "ECO" in decision["permissionDecisionReason"]


def test_pretooluse_allows_paths_outside_project(good_project, tmp_path):
    payload = {
        "hook_event_name": "PreToolUse",
        "cwd": str(good_project),
        "tool_name": "Write",
        "tool_input": {"file_path": str(tmp_path / "notes.md")},
    }
    assert run_hook("PreToolUse", payload, project=good_project).stdout == ""


def test_stop_with_stop_hook_active_exits_quietly(bad_project):
    payload = {"hook_event_name": "Stop", "cwd": str(bad_project), "stop_hook_active": True}
    done = run_hook("Stop", payload, project=bad_project)
    assert (done.returncode, done.stdout) == (0, "")


def test_stop_blocks_unfinished_stage(bad_project):
    payload = {"hook_event_name": "Stop", "cwd": str(bad_project), "stop_hook_active": False}
    done = run_hook("Stop", payload, project=bad_project)
    data = json.loads(done.stdout)
    assert data["decision"] == "block"
    assert "/npu:requirements (S3)" in data["reason"]


def test_sessionstart_injects_context(good_project):
    payload = {"hook_event_name": "SessionStart", "cwd": str(good_project), "source": "resume"}
    out = json.loads(run_hook("SessionStart", payload, project=good_project).stdout)
    specific = out["hookSpecificOutput"]
    assert specific["hookEventName"] == "SessionStart"
    assert "stage S4" in specific["additionalContext"]
    assert all(Path(p).is_absolute() for p in specific["watchPaths"])


def test_sessionstart_puts_the_plugin_cli_on_path(tmp_path):
    """The first SessionStart hook puts scripts/cli on PATH, so bash then finds npu-gate."""
    env_file = tmp_path / "env.sh"
    payload = {"hook_event_name": "SessionStart", "cwd": str(tmp_path), "source": "startup"}
    done = run_hook(
        "SessionStart",
        payload,
        index=0,
        extra_env={"CLAUDE_ENV_FILE": str(env_file), "CLAUDE_PLUGIN_ROOT": str(ROOT)},
    )
    assert done.returncode == 0
    assert done.stdout == ""
    found = subprocess.run(
        ["bash", "-c", f". '{env_file}' && command -v npu-gate"],
        capture_output=True,
        text=True,
        env={"PATH": "/usr/bin:/bin"},
    )
    assert found.stdout.strip() == str(ROOT / "scripts" / "cli" / "npu-gate")


def test_filechanged_announces_state_change(good_project):
    payload = {
        "hook_event_name": "FileChanged",
        "cwd": str(good_project),
        "file_path": str(good_project / ".npu" / "state.json"),
        "event": "change",
    }
    out = json.loads(run_hook("FileChanged", payload, project=good_project).stdout)
    assert set(out) == {"systemMessage"}


def test_posttooluse_blocks_invalid_table(bad_project):
    payload = {
        "hook_event_name": "PostToolUse",
        "cwd": str(bad_project),
        "tool_name": "Write",
        "tool_input": {"file_path": str(bad_project / "docs" / "business" / "mrd.md")},
    }
    out = json.loads(run_hook("PostToolUse", payload, project=bad_project).stdout)
    assert out["decision"] == "block"
    assert "Priority" in out["reason"]


def test_project_dir_falls_back_to_payload_cwd(good_project):
    payload = {
        "hook_event_name": "PreToolUse",
        "cwd": str(good_project),
        "tool_input": {"file_path": str(good_project / "docs" / "business" / "mrd.md")},
    }
    done = run_bin("npu-guard", "--hook", stdin=json.dumps(payload))
    assert json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_cli_exit_codes(tmp_path, good_project):
    assert run_bin("npu-state", "show", project=tmp_path).returncode == 1
    assert run_bin("npu-state", "bogus").returncode == 2
    assert run_bin("npu-gate", "check", "G2", project=good_project).returncode == 0
    assert run_bin("npu-gate", "check", "G2", project=tmp_path).returncode == 1
    assert run_bin("npu-trace", "matrix", project=good_project).returncode == 0


# ---------------------------------------------------------------- fix round


def test_bash_hook_denies_sed_on_a_frozen_file(good_project):
    payload = {
        "hook_event_name": "PreToolUse",
        "cwd": str(good_project),
        "tool_name": "Bash",
        "tool_input": {"command": "sed -i 's/Must/Could/' docs/requirements/srs.md"},
    }
    done = run_hook("PreToolUse", payload, project=good_project)
    decision = json.loads(done.stdout)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"


def test_bash_hook_asks_before_a_gate_decision(good_project):
    payload = {
        "hook_event_name": "PreToolUse",
        "cwd": str(good_project),
        "tool_name": "Bash",
        "tool_input": {"command": "npu-gate record G2 --decision waive --notes x --reviewer me"},
    }
    done = run_hook("PreToolUse", payload, project=good_project)
    assert json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_broken_pipe_is_quiet(good_project):
    import subprocess

    done = subprocess.run(
        f"'{BIN / 'npu-trace'}' matrix --project-dir '{good_project}' | head -1",
        shell=True,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert done.stdout.startswith("# Traceability matrix")
    assert "Traceback" not in done.stderr and "BrokenPipe" not in done.stderr
    assert "Broken pipe" not in done.stderr


@pytest.mark.parametrize(
    "argv",
    [
        ("npu-state", "show"),
        ("npu-gate", "check", "G1"),
        ("npu-trace", "matrix"),
        ("npu-guard", "docs/business/mrd.md"),
    ],
)
@pytest.mark.parametrize("unbuffered", ["", "1"], ids=["buffered", "unbuffered"])
def test_closed_stdout_ends_every_cli_silently_with_141(argv, unbuffered, good_project):
    """Whether output is flushed as written or at exit, a closed stdout ends with 141."""
    import subprocess

    env = {key: value for key, value in os.environ.items() if key != "PYTHONUNBUFFERED"}
    env.update({"PYTHONUNBUFFERED": unbuffered} if unbuffered else {})
    proc = subprocess.Popen(
        [str(BIN / argv[0]), *argv[1:], "--project-dir", str(good_project)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    proc.stdout.close()
    err = proc.stderr.read()
    proc.stderr.close()
    assert proc.wait(timeout=60) == 141
    assert err == ""
