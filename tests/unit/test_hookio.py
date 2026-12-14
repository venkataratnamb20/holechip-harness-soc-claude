"""Tests for hook input parsing and output builders (npu_harness.hookio)."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from npu_harness import hookio


@pytest.mark.parametrize(
    ("raw", "payload", "error"),
    [
        ('{"cwd": "/p"}', {"cwd": "/p"}, None),
        ("", {}, "empty hook input"),
        ("   \n", {}, "empty hook input"),
        ("{bad json", {}, "malformed hook JSON"),
        ("[1, 2]", {}, "hook input is not a JSON object"),
    ],
)
def test_parse_hook_input(raw, payload, error):
    parsed, problem = hookio.parse_hook_input(raw)
    assert parsed == payload
    if error is None:
        assert problem is None
    else:
        assert problem is not None and problem.startswith(error)


def test_read_hook_input_from_stream_and_unreadable_stream():
    assert hookio.read_hook_input(io.StringIO('{"a": 1}')) == ({"a": 1}, None)

    class Broken(io.StringIO):
        def read(self, *args):
            raise OSError("closed")

    payload, problem = hookio.read_hook_input(Broken())
    assert payload == {}
    assert problem is not None and "closed" in problem


def test_tool_file_path():
    assert hookio.tool_file_path({"tool_input": {"file_path": "/p/a.md"}}) == "/p/a.md"
    assert hookio.tool_file_path({"tool_input": {"file_path": 3}}) is None
    assert hookio.tool_file_path({"tool_input": "x"}) is None
    assert hookio.tool_file_path({}) is None
    assert hookio.tool_file_path({"tool_input": {"notebook_path": "/p/n.ipynb"}}) == "/p/n.ipynb"
    both = {"tool_input": {"file_path": "/p/a.md", "notebook_path": "/p/n.ipynb"}}
    assert hookio.tool_file_path(both) == "/p/a.md"


def test_resolve_project_dir_precedence(tmp_path):
    env = {"CLAUDE_PROJECT_DIR": str(tmp_path / "env")}
    payload = {"cwd": str(tmp_path / "cwd")}
    assert hookio.resolve_project_dir("/explicit", env, payload, "/here") == Path("/explicit")
    assert hookio.resolve_project_dir(None, env, payload, "/here") == tmp_path / "env"
    assert hookio.resolve_project_dir(None, {}, payload, "/here") == tmp_path / "cwd"
    assert hookio.resolve_project_dir(None, {}, {"cwd": 5}, "/here") == Path("/here")
    assert hookio.resolve_project_dir(None, {"CLAUDE_PROJECT_DIR": ""}, {}, "/h") == Path("/h")


def test_output_builders():
    assert json.loads(hookio.context_output("SessionStart", "ctx", ("/p/a",))) == {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": "ctx",
            "watchPaths": ["/p/a"],
        }
    }
    assert json.loads(hookio.context_output("SessionStart", "ctx")) == {
        "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "ctx"}
    }
    assert json.loads(hookio.deny_output("no")) == {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "no",
        }
    }
    assert json.loads(hookio.block_output("fix")) == {"decision": "block", "reason": "fix"}
    assert json.loads(hookio.system_message_output("hi")) == {"systemMessage": "hi"}


def test_truncate():
    assert hookio.truncate("abc", 10) == "abc"
    cut = hookio.truncate("x" * 50, 20)
    assert len(cut) == 20
    assert cut.endswith("…")


def test_ask_output():
    assert json.loads(hookio.ask_output("needs a human")) == {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": "needs a human",
        }
    }
