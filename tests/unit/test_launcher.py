"""Tests for the old-Python guard used by the scripts/cli/ launchers (npu_harness.launcher)."""

from __future__ import annotations

import io
import json

from npu_harness import launcher


def run(version, argv, stdin=""):
    out, err = io.StringIO(), io.StringIO()
    code = launcher.check_python(version, argv, io.StringIO(stdin), out, err)
    return code, out.getvalue(), err.getvalue()


def test_new_python_passes_through():
    assert run((3, 11, 0), ["--hook"]) == (None, "", "")
    assert run((3, 13, 1), ["show"]) == (None, "", "")


def test_old_python_session_start_hook_warns_the_user():
    code, out, err = run((3, 9, 6), ["context", "--hook"], '{"hook_event_name": "SessionStart"}')
    assert code == 0 and err == ""
    message = json.loads(out)["systemMessage"]
    assert "hooks are inactive" in message and "3.9" in message


def test_old_python_other_hooks_exit_quietly():
    assert run((3, 9, 6), ["--hook"], '{"hook_event_name": "PreToolUse"}') == (0, "", "")
    assert run((3, 8, 0), ["--hook"], "not json") == (0, "", "")
    assert run((3, 8, 0), ["--hook"], "[1]") == (0, "", "")


def test_old_python_cli_mode_fails_with_a_message():
    code, out, err = run((3, 10, 12), ["show"])
    assert code == 1 and out == ""
    assert "needs Python >= 3.11" in err and "3.10" in err
