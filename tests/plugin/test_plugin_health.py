"""Tests for the plugin self-check (scripts/plugin_health.py)."""

from __future__ import annotations

import io
import json
import stat
from pathlib import Path

import pytest

from scripts import plugin_health as ph

ROOT = Path(__file__).resolve().parents[2]

CAPABILITY = """---
name: {name}
description: Use when a test needs a capability skill.
paths:
  - docs/x.md
---

# Title

## Purpose
p
## Inputs
i
## Outputs
o
## Procedure
1. step
## Quality checks
q
## Pitfalls
x

See `${{CLAUDE_SKILL_DIR}}/templates/t.md`.
"""

COMMAND = """---
name: {name}
description: >-
  Use when the user runs /npu:{name}.
  Folded onto one line.
disable-model-invocation: true
argument-hint: "[notes]"
---

# /npu:{name}
"""

AGENT = """---
name: {name}
description: An agent.
model: {model}
skills: [cap, missing-skill]
tools: Read, Bash
---
Body
"""


def make_plugin(root: Path) -> Path:
    (root / ".claude-plugin").mkdir(parents=True)
    (root / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "npu"}))
    for name, template in (("cap", CAPABILITY), ("cmd", COMMAND)):
        (root / "skills" / name).mkdir(parents=True)
        (root / "skills" / name / "SKILL.md").write_text(template.format(name=name))
    (root / "skills" / "cap" / "templates").mkdir()
    (root / "skills" / "cap" / "templates" / "t.md").write_text("x")
    (root / "agents").mkdir()
    (root / "agents" / "lead.md").write_text(
        AGENT.format(name="lead", model="sonnet").replace(", missing-skill", "")
    )
    (root / "scripts" / "cli").mkdir(parents=True)
    tool = root / "scripts" / "cli" / "npu-state"
    tool.write_text("#!/bin/sh\n")
    tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
    (root / "hooks").mkdir()
    hooks = {
        "hooks": {
            "SessionStart": [
                {
                    "matcher": "startup",
                    "hooks": [
                        {
                            "type": "command",
                            "command": (
                                '"${CLAUDE_PLUGIN_ROOT}/scripts/cli/npu-state" context --hook'
                            ),
                        }
                    ],
                }
            ]
        }
    }
    (root / "hooks" / "hooks.json").write_text(json.dumps(hooks))
    return root


def levels(findings) -> list[tuple[str, str]]:
    return sorted((f.level, f.where) for f in findings)


# ---------------------------------------------------------------- frontmatter


def test_parse_frontmatter_scalars_lists_and_block_scalars():
    text = (
        "---\n"
        "name: x\n"
        'quoted: "a: b"\n'
        "single: 'c'\n"
        "inline: [a, 'b', \"c\"]\n"
        "empty_inline: []\n"
        "block:\n  - one\n  - two\n"
        "folded: >-\n  first\n  second\n"
        "literal: |\n  l1\n  l2\n"
        "flag: true\n"
        "# comment\n"
        "\n"
        "---\nbody line\n"
    )
    meta, body, error = ph.parse_frontmatter(text)
    assert error is None
    assert meta == {
        "name": "x",
        "quoted": "a: b",
        "single": "c",
        "inline": ["a", "b", "c"],
        "empty_inline": [],
        "block": ["one", "two"],
        "folded": "first second",
        "literal": "l1\nl2",
        "flag": "true",
    }
    assert body == "body line\n"


@pytest.mark.parametrize(
    ("text", "error"),
    [
        ("no frontmatter\n", "missing frontmatter"),
        ("---\nname: x\n", "unterminated frontmatter"),
        ("---\njust text\n---\n", "cannot parse frontmatter line 'just text'"),
    ],
)
def test_parse_frontmatter_errors(text, error):
    assert ph.parse_frontmatter(text)[2] == error


# ---------------------------------------------------------------- checks


def test_clean_plugin_has_no_findings(tmp_path):
    root = make_plugin(tmp_path / "plugin")
    assert ph.check_plugin(root) == ()


def test_manifest_problems(tmp_path):
    root = make_plugin(tmp_path / "p")
    (root / ".claude-plugin" / "plugin.json").write_text("{bad")
    assert levels(ph.check_manifest(root)) == [("error", ".claude-plugin/plugin.json")]
    (root / ".claude-plugin" / "plugin.json").write_text("{}")
    assert "name" in ph.check_manifest(root)[0].message
    (root / ".claude-plugin" / "plugin.json").unlink()
    assert "missing" in ph.check_manifest(root)[0].message


def test_skill_problems(tmp_path):
    root = make_plugin(tmp_path / "p")
    skill = root / "skills" / "cap" / "SKILL.md"
    text = CAPABILITY.format(name="other").replace("Use when", "Helps when")
    text = text.replace("## Pitfalls\nx\n", "") + "line\n" * 500
    text = text.replace("templates/t.md", "templates/gone.md")
    skill.write_text(text.replace("description: Helps", "description: " + "x" * 1100 + " Helps"))
    found = {f.message.split(":")[0]: f.level for f in ph.check_skills(root)}
    assert found == {
        "name 'other' does not match folder 'cap'": "error",
        "description should start with 'Use when'": "warning",
        "description is 1144 characters (max 1024)": "error",
        "body has 515 lines (max 499)": "error",
        "missing section '## Pitfalls'": "warning",
        "referenced file missing": "error",
    }


def test_skill_without_skill_md_or_frontmatter(tmp_path):
    root = make_plugin(tmp_path / "p")
    (root / "skills" / "empty").mkdir()
    (root / "skills" / "broken").mkdir()
    (root / "skills" / "broken" / "SKILL.md").write_text("no frontmatter")
    messages = sorted(f.message for f in ph.check_skills(root))
    assert messages == ["SKILL.md is missing", "missing frontmatter"]


def test_command_skill_needs_argument_hint_but_not_sections(tmp_path):
    root = make_plugin(tmp_path / "p")
    skill = root / "skills" / "cmd" / "SKILL.md"
    skill.write_text(skill.read_text().replace('argument-hint: "[notes]"\n', ""))
    (finding,) = ph.check_skills(root)
    assert finding.level == "warning"
    assert "argument-hint" in finding.message


def test_skill_names(tmp_path):
    root = make_plugin(tmp_path / "p")
    assert ph.skill_names(root) == {"cap", "cmd"}
    assert ph.skill_names(tmp_path / "nothing") == set()


def test_agent_problems(tmp_path):
    root = make_plugin(tmp_path / "p")
    (root / "agents" / "bad.md").write_text(AGENT.format(name="worse", model="gpt"))
    (root / "agents" / "nofront.md").write_text("plain")
    (root / "agents" / "nodesc.md").write_text(
        "---\nname: nodesc\nmodel: opus\nskills: npu:cap\n---\n"
    )
    messages = sorted(f"{f.level}:{f.message}" for f in ph.check_agents(root, ph.skill_names(root)))
    assert messages == [
        "error:description is missing",
        "error:missing frontmatter",
        "error:model 'gpt' must be one of opus, sonnet, haiku, inherit",
        "error:skill 'missing-skill' does not exist",
        "warning:name 'worse' does not match file name 'bad'",
    ]


def test_hook_problems(tmp_path):
    root = make_plugin(tmp_path / "p")
    hooks = json.loads((root / "hooks" / "hooks.json").read_text())
    hooks["hooks"]["Bogus"] = []
    hooks["hooks"]["Stop"] = [
        {
            "hooks": [
                {
                    "type": "command",
                    "command": "${CLAUDE_PLUGIN_ROOT}/scripts/cli/npu-gate exit-check",
                }
            ]
        },
        {"hooks": [{"type": "prompt", "prompt": "x"}]},
    ]
    (root / "hooks" / "hooks.json").write_text(json.dumps(hooks))
    (root / "scripts" / "cli" / "npu-state").chmod(0o644)
    messages = sorted(f.message for f in ph.check_hooks(root))
    assert messages == [
        "scripts/cli/npu-gate does not exist",
        "scripts/cli/npu-state is not executable",
        "unknown hook event 'Bogus'",
    ]


def test_hook_file_problems(tmp_path):
    root = make_plugin(tmp_path / "p")
    (root / "hooks" / "hooks.json").write_text("{nope")
    assert "not valid JSON" in ph.check_hooks(root)[0].message
    (root / "hooks" / "hooks.json").write_text("[]")
    assert "'hooks' object" in ph.check_hooks(root)[0].message
    (root / "hooks" / "hooks.json").unlink()
    assert ph.check_hooks(root) == ()


def test_claude_validate_runner(tmp_path):
    assert ph.claude_validate(tmp_path, lambda _name: None, lambda _argv: (0, "")) is None
    ok = ph.claude_validate(
        tmp_path, lambda _n: "/bin/claude", lambda _a: (0, "x\n√ Validation passed")
    )
    assert ok == ph.Finding("info", "claude plugin validate", "passed: √ Validation passed")
    bad = ph.claude_validate(tmp_path, lambda _n: "/bin/claude", lambda _a: (1, "✗ broken\n"))
    assert bad.level == "error" and "✗ broken" in bad.message


def test_run_command_handles_missing_binary():
    assert ph.run_command(["definitely-not-here-xyz"])[0] == 127
    code, out = ph.run_command(["python3", "-c", "print('hi')"])
    assert (code, out.strip()) == (0, "hi")


def test_render_report_and_main(tmp_path):
    root = make_plugin(tmp_path / "p")
    text = ph.render_report(root, (ph.Finding("warning", "a", "b"),))
    assert "0 errors, 1 warnings" in text
    out = io.StringIO()
    assert ph.main([str(root), "--no-claude"], out) == 0
    assert "0 errors" in out.getvalue()
    (root / "agents" / "bad.md").write_text("plain")
    out = io.StringIO()
    assert ph.main([str(root), "--no-claude", "--json"], out) == 1
    assert json.loads(out.getvalue())["errors"] == 1


def test_repository_plugin_is_healthy():
    findings = ph.check_plugin(ROOT)
    errors = [f for f in findings if f.level == "error"]
    assert errors == [], errors


def test_block_lists_ignore_trailing_blank_lines():
    meta, _, error = ph.parse_frontmatter("---\nitems:\n  - one\n\nnext: x\n---\n")
    assert error is None
    assert meta == {"items": ["one"], "next": "x"}


def test_main_runs_claude_validate_when_available(tmp_path, monkeypatch):
    root = make_plugin(tmp_path / "p")
    monkeypatch.setattr(ph.shutil, "which", lambda _name: None)
    out = io.StringIO()
    assert ph.main([str(root)], out) == 0
    monkeypatch.setattr(ph.shutil, "which", lambda _name: "/bin/claude")
    monkeypatch.setattr(ph, "run_command", lambda _argv: (0, "√ Validation passed"))
    out = io.StringIO()
    assert ph.main([str(root)], out) == 0
    assert "claude plugin validate: passed" in out.getvalue()


def test_a_top_level_bin_folder_is_an_error(tmp_path):
    """claude.ai and Cowork refuse the whole plugin when it has a top-level bin/."""
    root = make_plugin(tmp_path / "p")
    assert ph.check_layout(root) == ()
    (root / "bin").mkdir()
    (findings,) = ph.check_layout(root)
    assert findings.level == "error"
    assert findings.where == "bin/"
    assert "claude.ai" in findings.message
    assert findings in ph.check_plugin(root)
