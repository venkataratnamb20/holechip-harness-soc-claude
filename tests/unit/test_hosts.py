"""Tests for hook payloads and replies across agent hosts (npu_harness.hosts)."""

from __future__ import annotations

import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import hookio, hosts

CLAUDE_BASH = {
    "hook_event_name": "PreToolUse",
    "tool_name": "Bash",
    "tool_input": {"command": "ls"},
}
CODEX_BASH = {**CLAUDE_BASH, "turn_id": "t1", "model": "gpt"}
PATCH = """*** Begin Patch
*** Update File: docs/a.md
@@
-x
+y
*** Add File: b.md
+z
*** Delete File: c.md
*** Update File: d.md
*** Move to: e.md
*** End Patch"""
CODEX_PATCH = {
    "hook_event_name": "PreToolUse",
    "tool_name": "apply_patch",
    "tool_input": {"command": PATCH},
}
CURSOR_SHELL = {"hook_event_name": "beforeShellExecution", "command": "ls", "cwd": "/p"}
CURSOR_WRITE = {
    "hook_event_name": "preToolUse",
    "tool_name": "Write",
    "tool_input": {"file_path": "x.md"},
}
AGY_RUN = {"toolCall": {"name": "run_command", "args": {"CommandLine": "ls"}}, "cwd": "/p"}


@pytest.mark.parametrize(
    ("payload", "host"),
    [
        (CLAUDE_BASH, "claude"),
        (CODEX_BASH, "codex"),
        (CODEX_PATCH, "codex"),
        (CURSOR_SHELL, "cursor"),
        (CURSOR_WRITE, "cursor"),
        (AGY_RUN, "antigravity"),
        ({}, "claude"),
    ],
)
def test_detect_reads_the_payload_shape(payload, host):
    """Each tool's hook payload has a shape of its own."""
    assert hosts.detect(payload) == host


def test_claude_and_codex_shell_calls_carry_the_command():
    """Claude Code and Codex both send Bash with tool_input.command."""
    assert hosts.normalise(CLAUDE_BASH) == hosts.ToolCall("claude", "ls", ())
    assert hosts.normalise(CODEX_BASH) == hosts.ToolCall("codex", "ls", ())


@pytest.mark.parametrize(
    ("tool_input", "paths"),
    [({"file_path": "a.md"}, ("a.md",)), ({"notebook_path": "n.ipynb"}, ("n.ipynb",)), ({}, ())],
)
def test_claude_file_tools_carry_their_path(tool_input, paths):
    """Write, Edit and NotebookEdit name the file they change."""
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": tool_input}
    assert hosts.normalise(payload).paths == paths


def test_codex_apply_patch_names_every_file_it_touches():
    """Added, updated, deleted and moved-to files are all checked, and no command runs."""
    call = hosts.normalise(CODEX_PATCH)
    assert call == hosts.ToolCall("codex", None, ("docs/a.md", "b.md", "c.md", "d.md", "e.md"))


@given(
    st.lists(
        st.text(alphabet="abc-_/.", min_size=1, max_size=10).filter(lambda s: s.strip()),
        min_size=1,
        max_size=5,
    )
)
def test_patch_paths_round_trip(names):
    """Whatever the file names, every header in a patch is found, in order."""
    lines = ["*** Begin Patch", *(f"*** Update File: {n}" for n in names), "*** End Patch"]
    assert hosts.patch_paths("\n".join(lines)) == tuple(n.strip() for n in names)


@pytest.mark.parametrize(
    ("payload", "call"),
    [
        (CURSOR_SHELL, hosts.ToolCall("cursor", "ls", ())),
        (CURSOR_WRITE, hosts.ToolCall("cursor", None, ("x.md",))),
        (
            {"hook_event_name": "preToolUse", "tool_name": "Delete", "tool_input": {"path": "y"}},
            hosts.ToolCall("cursor", None, ("y",)),
        ),
        (
            {
                "hook_event_name": "preToolUse",
                "tool_name": "Write",
                "tool_input": {"target_file": "z"},
            },
            hosts.ToolCall("cursor", None, ("z",)),
        ),
        (
            {
                "hook_event_name": "preToolUse",
                "tool_name": "Shell",
                "tool_input": {"command": "pwd"},
            },
            hosts.ToolCall("cursor", "pwd", ()),
        ),
        (
            {"hook_event_name": "preToolUse", "tool_name": "Read"},
            hosts.ToolCall("cursor", None, ()),
        ),
    ],
)
def test_cursor_calls(payload, call):
    """Cursor sends shell commands flat and file tools under tool_input."""
    assert hosts.normalise(payload) == call


@pytest.mark.parametrize(
    ("tool", "args", "call"),
    [
        ("run_command", {"CommandLine": "ls"}, hosts.ToolCall("antigravity", "ls", ())),
        ("write_file", {"Path": "a", "Content": "x"}, hosts.ToolCall("antigravity", None, ("a",))),
        ("edit_file", {"Path": "b"}, hosts.ToolCall("antigravity", None, ("b",))),
        ("write_to_file", {"TargetFile": "c"}, hosts.ToolCall("antigravity", None, ("c",))),
        ("replace_file_content", {"TargetFile": "d"}, hosts.ToolCall("antigravity", None, ("d",))),
        ("read_file", {"Path": "e"}, hosts.ToolCall("antigravity", None, ())),
        ("run_command", "not a dict", hosts.ToolCall("antigravity", None, ())),
    ],
)
def test_antigravity_calls(tool, args, call):
    """Antigravity sends toolCall.name and camel-cased args."""
    assert hosts.normalise({"toolCall": {"name": tool, "args": args}}) == call


def test_claude_replies_are_the_existing_hook_outputs():
    """Claude Code keeps its permissionDecision replies; allowing prints nothing."""
    assert hosts.reply("claude", ("deny", "r")) == hookio.deny_output("r")
    assert hosts.reply("claude", ("ask", "r")) == hookio.ask_output("r")
    assert hosts.reply("claude", None) == ""


def test_codex_cannot_ask_so_an_ask_becomes_a_deny_with_instructions():
    """Codex ignores 'ask'; a gate decision must not slip through, so it is denied."""
    assert hosts.reply("codex", ("deny", "r")) == hookio.deny_output("r")
    out = json.loads(hosts.reply("codex", ("ask", "needs approval")))["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"
    assert out["permissionDecisionReason"].startswith("Codex hooks cannot ask the user")
    assert out["permissionDecisionReason"].endswith("needs approval")
    assert hosts.reply("codex", None) == ""


def test_cursor_replies_always_carry_a_permission():
    """Cursor blocks on empty output from a permission hook, so allow is explicit."""
    assert json.loads(hosts.reply("cursor", None)) == {"permission": "allow"}
    assert json.loads(hosts.reply("cursor", ("deny", "r"))) == {
        "permission": "deny",
        "user_message": "r",
        "agent_message": "r",
    }
    assert json.loads(hosts.reply("cursor", ("ask", "r")))["permission"] == "ask"


def test_antigravity_replies_always_carry_a_decision():
    """Antigravity requires a decision field."""
    assert json.loads(hosts.reply("antigravity", None)) == {"decision": "allow"}
    deny = json.loads(hosts.reply("antigravity", ("deny", "r")))
    assert deny == {"decision": "deny", "reason": "r"}
    ask = json.loads(hosts.reply("antigravity", ("ask", "r")))
    assert ask == {"decision": "ask", "reason": "r"}
