"""Integration tests: the npu-lint launcher and the hooks that run it (hooks 7, 8, 10, 12)."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys

import pytest

from npu_harness import entry
from tests.hookrun import BIN, HOOKS, ROOT, clean_env, run_bin


def configured(event: str, group: int) -> list[str]:
    """Return the command of a hooks.json group, with the plugin root expanded."""
    command = HOOKS["hooks"][event][group]["hooks"][0]["command"]
    return shlex.split(command.replace("${CLAUDE_PLUGIN_ROOT}", str(ROOT)))


def run_configured(event: str, group: int, payload: dict, project):
    return subprocess.run(
        configured(event, group),
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=clean_env(project),
        cwd=ROOT,
        timeout=120,
        check=False,
    )


def test_launcher_is_executable_python():
    path = BIN / "npu-lint"
    assert os.access(path, os.X_OK)
    assert path.read_text().startswith("#!/usr/bin/env python3\n")
    assert run_bin("npu-lint", "--help").returncode == 0


def test_entry_point_loads_cli_lint(monkeypatch):
    calls = []
    monkeypatch.setattr(entry, "launch", lambda loader, *a: calls.append(loader().__module__) or 0)
    monkeypatch.setattr(sys, "argv", ["npu-lint", "--help"])
    assert entry.lint() == 0
    assert calls == ["npu_harness.cli_lint"]


def test_hooks_json_registers_npu_lint():
    assert configured("PostToolUse", 1)[-1] == "--hook"
    assert configured("PostToolUse", 1)[0].endswith("scripts/cli/npu-lint")
    assert HOOKS["hooks"]["PostToolUse"][1]["hooks"][0]["timeout"] == 120
    assert configured("SubagentStop", 0)[-1] == "--evidence-hook"
    assert HOOKS["hooks"]["SubagentStop"][0]["hooks"][0]["timeout"] == 30


@pytest.mark.parametrize("name", ["hooks/hooks.json", "hooks/codex-hooks.json"])
def test_hook_descriptions_cover_main_stage_3_and_hooks_13_to_15(name):
    """The description names what the npu-lint entry checks since Phase 3 (contract §11)."""
    description = json.loads((ROOT / name).read_text(encoding="utf-8"))["description"]
    assert "phases 1 and 2" not in description and "hooks 7, 8 and 10)" not in description
    for needle in (
        "RTL with its whole eda/config.toml target",
        "SDC",
        "Tiny Tapeout info.yaml and docs/info.md",
        "(npu-lint, hooks 7, 8, 10 and 13 to 15)",
    ):
        assert needle in description, needle


def test_claude_hooks_description_names_the_three_phases():
    assert HOOKS["description"].startswith("npu hooks (phases 1 to 3): ")


@pytest.mark.parametrize("name", ["hooks/cursor-hooks.json", ".antigravity-plugin/hooks.json"])
def test_hook_files_without_a_description_carry_no_stale_phase_text(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    assert "description" not in json.loads(text)
    assert "phases 1 and 2" not in text and "hooks 7, 8 and 10" not in text


@pytest.mark.parametrize(
    ("name", "needle"),
    [
        ("hooks/codex-hooks.json", '"${CLAUDE_PLUGIN_ROOT}/scripts/cli/npu-lint\\" --hook'),
        ("hooks/cursor-hooks.json", "./scripts/cli/npu-lint --hook"),
        (".antigravity-plugin/hooks.json", "npu-lint --hook"),
    ],
)
def test_other_tools_run_npu_lint(name, needle):
    assert needle in (ROOT / name).read_text(encoding="utf-8")


def test_codex_and_cursor_post_tool_entries():
    codex = json.loads((ROOT / "hooks" / "codex-hooks.json").read_text())["hooks"]
    assert codex["PostToolUse"][0]["matcher"] == "^apply_patch$"
    cursor = json.loads((ROOT / "hooks" / "cursor-hooks.json").read_text())["hooks"]
    assert cursor["postToolUse"] == [
        {"command": "./scripts/cli/npu-lint --hook", "matcher": "Write"}
    ]


def test_posttooluse_lint_hook_blocks_a_bad_register_map(good_project):
    target = good_project / "rtl" / "regs" / "ctrl.rdl"
    target.parent.mkdir(parents=True)
    target.write_text("regfile ctrl { reg { field {} en; } r; ", encoding="utf-8")
    payload = {
        "hook_event_name": "PostToolUse",
        "cwd": str(good_project),
        "tool_name": "Write",
        "tool_input": {"file_path": str(target)},
    }
    done = run_configured("PostToolUse", 1, payload, good_project)
    assert done.returncode == 0
    out = json.loads(done.stdout)
    assert out["decision"] == "block"
    assert "1 unclosed '{'" in out["reason"] and "no addrmap" in out["reason"]


def test_posttooluse_lint_hook_is_silent_outside_a_project(tmp_path):
    payload = {
        "hook_event_name": "PostToolUse",
        "cwd": str(tmp_path),
        "tool_name": "Write",
        "tool_input": {"file_path": str(tmp_path / "x.rdl")},
    }
    done = run_configured("PostToolUse", 1, payload, tmp_path)
    assert (done.returncode, done.stdout) == (0, "")


def test_subagentstop_hook_blocks_an_untagged_report(good_project):
    payload = {
        "hook_event_name": "SubagentStop",
        "cwd": str(good_project),
        "stop_hook_active": False,
        "agent_type": "npu:chief-architect",
        "last_assistant_message": "The selected array reaches 41 TOPS.",
    }
    done = run_configured("SubagentStop", 0, payload, good_project)
    assert done.returncode == 0
    out = json.loads(done.stdout)
    assert out["decision"] == "block" and "41 TOPS" in out["reason"]
    payload["stop_hook_active"] = True
    again = run_configured("SubagentStop", 0, payload, good_project)
    assert (again.returncode, again.stdout) == (0, "")
