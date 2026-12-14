"""npu-guard --hook answers Codex, Cursor and Antigravity in their own formats."""

from __future__ import annotations

import json

from npu_harness import cli_guard

FROZEN = "docs/requirements/srs.md"


def guard(run_cli, payload: dict):
    """Run the guard hook on a payload and return the result."""
    return run_cli(cli_guard.main, ["--hook"], stdin=json.dumps(payload))


def test_cursor_shell_command_on_project_state_is_denied(run_cli, good_project):
    """Cursor beforeShellExecution: deleting .npu/state.json is refused."""
    payload = {
        "hook_event_name": "beforeShellExecution",
        "command": "rm .npu/state.json",
        "cwd": str(good_project),
    }
    out = guard(run_cli, payload).json()
    assert out["permission"] == "deny"
    assert ".npu/state.json" in out["agent_message"]


def test_cursor_gate_decision_asks_the_user(run_cli, good_project):
    """Recording a gate decision needs a human in Cursor too."""
    payload = {
        "hook_event_name": "beforeShellExecution",
        "command": "npu-gate record G3 --decision pass",
        "cwd": str(good_project),
    }
    assert guard(run_cli, payload).json()["permission"] == "ask"


def test_cursor_allows_explicitly(run_cli, good_project, tmp_path):
    """An ordinary command, and any command outside an npu project, gets permission allow."""
    ordinary = {
        "hook_event_name": "beforeShellExecution",
        "command": "ls",
        "cwd": str(good_project),
    }
    assert guard(run_cli, ordinary).json() == {"permission": "allow"}
    outside = {"hook_event_name": "beforeShellExecution", "command": "ls", "cwd": str(tmp_path)}
    assert guard(run_cli, outside).json() == {"permission": "allow"}


def test_cursor_write_to_a_frozen_file_is_denied(run_cli, good_project):
    """Cursor preToolUse on Write: a frozen spec file is refused."""
    payload = {
        "hook_event_name": "preToolUse",
        "tool_name": "Write",
        "tool_input": {"file_path": str(good_project / FROZEN)},
        "cwd": str(good_project),
    }
    assert guard(run_cli, payload).json()["permission"] == "deny"


def test_antigravity_write_and_command_are_checked(run_cli, good_project):
    """write_file to a frozen file and run_command on project state are refused."""
    write = {
        "toolCall": {"name": "write_file", "args": {"Path": str(good_project / FROZEN)}},
        "cwd": str(good_project),
    }
    assert guard(run_cli, write).json()["decision"] == "deny"
    run = {
        "toolCall": {"name": "run_command", "args": {"CommandLine": "rm -f .npu/state.json"}},
        "cwd": str(good_project),
    }
    assert guard(run_cli, run).json()["decision"] == "deny"
    fine = {
        "toolCall": {"name": "run_command", "args": {"CommandLine": "ls"}},
        "cwd": str(good_project),
    }
    assert guard(run_cli, fine).json() == {"decision": "allow"}


def test_codex_apply_patch_on_a_frozen_file_is_denied(run_cli, good_project):
    """apply_patch names its files in the patch; a frozen one is refused."""
    patch = f"*** Begin Patch\n*** Update File: {FROZEN}\n@@\n-a\n+b\n*** End Patch"
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "apply_patch",
        "tool_input": {"command": patch},
        "cwd": str(good_project),
        "turn_id": "t1",
    }
    out = guard(run_cli, payload).json()["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"


def test_codex_gate_decision_is_denied_with_instructions(run_cli, good_project):
    """Codex cannot ask, so a gate decision is refused and the user is told to approve it."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "npu-gate record G3 --decision pass"},
        "cwd": str(good_project),
        "turn_id": "t1",
    }
    out = guard(run_cli, payload).json()["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"
    assert out["permissionDecisionReason"].startswith("Codex hooks cannot ask the user")
