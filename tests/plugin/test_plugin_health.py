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
  Use when the user runs /soc:{name}.
  Folded onto one line.
disable-model-invocation: true
argument-hint: "[notes]"
---

# /soc:{name}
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
    (root / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "soc"}))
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
        "---\nname: nodesc\nmodel: opus\nskills: soc:cap\n---\n"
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


ADAPTERS = {
    ".codex-plugin/plugin.json": {
        "name": "soc",
        "version": "1.0.0",
        "skills": "./skills/",
        "hooks": "./hooks/codex-hooks.json",
    },
    ".cursor-plugin/plugin.json": {
        "name": "soc",
        "version": "1.0.0",
        "skills": "./skills/",
        "agents": "./agents/",
        "rules": "./rules/",
        "hooks": "./hooks/cursor-hooks.json",
    },
    ".antigravity-plugin/plugin.json": {"name": "soc", "version": "1.0.0"},
    ".agents/plugins/marketplace.json": {
        "name": "holechip",
        "plugins": [
            {"name": "soc", "version": "1.0.0", "source": {"source": "local", "path": "./"}}
        ],
    },
}


def with_adapters(root):
    """Add a manifest for every other tool, matching the Claude manifest's version."""
    manifest = root / ".claude-plugin" / "plugin.json"
    manifest.write_text(json.dumps({"name": "soc", "version": "1.0.0"}))
    for rel, data in ADAPTERS.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(json.dumps(data))
    (root / "rules").mkdir()
    for name in ("codex-hooks.json", "cursor-hooks.json"):
        (root / "hooks" / name).write_text(json.dumps({"hooks": {}}))
    return root


def test_adapters_that_match_pass(tmp_path):
    """Manifests with the plugin's name, version and existing paths give no findings."""
    root = with_adapters(make_plugin(tmp_path / "p"))
    assert ph.check_adapters(root) == ()


def test_adapters_are_optional(tmp_path):
    """A Claude-only plugin has no other manifests and that is fine."""
    assert ph.check_adapters(make_plugin(tmp_path / "p")) == ()


def test_adapter_problems_are_errors(tmp_path):
    """Bad JSON, a wrong name or version, and a missing path are each reported."""
    root = with_adapters(make_plugin(tmp_path / "p"))
    (root / ".antigravity-plugin" / "plugin.json").write_text("{bad")
    codex = dict(ADAPTERS[".codex-plugin/plugin.json"], version="0.9.0")
    (root / ".codex-plugin" / "plugin.json").write_text(json.dumps(codex))
    cursor = dict(ADAPTERS[".cursor-plugin/plugin.json"], name="other", rules="./missing/")
    (root / ".cursor-plugin" / "plugin.json").write_text(json.dumps(cursor))
    market = json.loads(json.dumps(ADAPTERS[".agents/plugins/marketplace.json"]))
    market["plugins"][0]["version"] = "2.0.0"
    (root / ".agents" / "plugins" / "marketplace.json").write_text(json.dumps(market))
    found = sorted((f.where, f.message) for f in ph.check_adapters(root))
    assert all(f.level == "error" for f in ph.check_adapters(root))
    assert found == [
        (".agents/plugins/marketplace.json", "plugin 'soc' has version 2.0.0, expected 1.0.0"),
        (".antigravity-plugin/plugin.json", found[1][1]),
        (
            ".codex-plugin/plugin.json",
            "version 0.9.0 differs from .claude-plugin/plugin.json (1.0.0)",
        ),
        (".cursor-plugin/plugin.json", "./missing/ does not exist"),
        (".cursor-plugin/plugin.json", "name 'other' differs from 'soc'"),
    ]
    assert found[1][1].startswith("not valid JSON")


def test_package_versions_must_match_the_manifest(tmp_path):
    """pyproject.toml and npu_harness.__version__ follow the plugin version."""
    root = make_plugin(tmp_path / "p")
    (root / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "soc", "version": "1.0.0"})
    )
    (root / "pyproject.toml").write_text('[project]\nname = "x"\nversion = "1.0.0"\n')
    (root / "lib" / "npu_harness").mkdir(parents=True)
    init = root / "lib" / "npu_harness" / "__init__.py"
    init.write_text('__version__ = "1.0.0"\n')
    assert ph.check_versions(root) == ()
    init.write_text('__version__ = "0.1.0"\n')
    (root / "pyproject.toml").write_text('[project]\nversion = "1.1.0"\n')
    assert sorted(f.message for f in ph.check_versions(root)) == [
        "version 0.1.0 differs from .claude-plugin/plugin.json (1.0.0)",
        "version 1.1.0 differs from .claude-plugin/plugin.json (1.0.0)",
    ]


def test_the_real_plugin_is_consistent_across_tools():
    """This repository's manifests all agree."""
    root = Path(ph.__file__).resolve().parents[1]
    assert ph.check_adapters(root) == ()
    assert ph.check_versions(root) == ()


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("[]", "must be a JSON object"),
        ('{"plugins": [{"name": "other"}]}', "lists no plugin named 'soc'"),
    ],
)
def test_marketplace_must_list_the_plugin(tmp_path, content, message):
    """A marketplace that is not an object, or lists other plugins only, is an error."""
    root = with_adapters(make_plugin(tmp_path / "p"))
    (root / ".agents" / "plugins" / "marketplace.json").write_text(content)
    assert [f.message for f in ph.check_adapters(root)] == [message]


def test_adapter_manifest_must_be_an_object(tmp_path):
    """A manifest holding a JSON list is reported."""
    root = with_adapters(make_plugin(tmp_path / "p"))
    (root / ".antigravity-plugin" / "plugin.json").write_text("[]")
    assert [f.message for f in ph.check_adapters(root)] == ["must be a JSON object"]


# ---------------------------------------------------------------- MCP servers

CLAUDE_MCP = {
    "mcpServers": {
        "sources": {
            "type": "stdio",
            "command": "${CLAUDE_PLUGIN_ROOT}/scripts/cli/npu-state",
            "args": ["mcp"],
        }
    }
}
PATH_MCP = {"mcpServers": {"sources": {"command": "npu-state", "args": ["mcp"]}}}


def with_mcp(root):
    """Add a Claude .mcp.json and a Codex MCP file named by the Codex manifest."""
    with_adapters(root)
    (root / ".mcp.json").write_text(json.dumps(CLAUDE_MCP))
    codex = dict(ADAPTERS[".codex-plugin/plugin.json"], mcpServers="./.codex-plugin/mcp.json")
    (root / ".codex-plugin" / "plugin.json").write_text(json.dumps(codex))
    (root / ".codex-plugin" / "mcp.json").write_text(json.dumps(PATH_MCP))
    return root


def test_mcp_configs_that_point_at_real_launchers_pass(tmp_path):
    """A .mcp.json using a bundled launcher and a manifest-named file give no findings."""
    root = with_mcp(make_plugin(tmp_path / "p"))
    assert ph.mcp_files(root) == [".mcp.json", ".codex-plugin/mcp.json"]
    assert ph.check_mcp(root) == ()
    assert ph.check_adapters(root) == ()


def test_a_plugin_without_mcp_servers_is_fine(tmp_path):
    """MCP servers are optional."""
    assert ph.check_mcp(make_plugin(tmp_path / "p")) == ()


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("{bad", "not valid JSON"),
        ("[]", "needs an 'mcpServers' object"),
        ('{"mcpServers": []}', "needs an 'mcpServers' object"),
        ('{"mcpServers": {"s": "npu-state"}}', "server 's' needs a command or a url"),
        ('{"mcpServers": {"s": {"command": ""}}}', "server 's' needs a command or a url"),
        (
            '{"mcpServers": {"s": {"command": "npu-state", "args": "mcp"}}}',
            "server 's': args must be a list of strings",
        ),
        (
            '{"mcpServers": {"s": {"command": "${CLAUDE_PLUGIN_ROOT}/scripts/cli/npu-gone"}}}',
            "server 's': scripts/cli/npu-gone does not exist",
        ),
        (
            '{"mcpServers": {"s": {"command": "x", "args": ["${CLAUDE_PLUGIN_ROOT}/bin/y"]}}}',
            "server 's': bin/y does not exist",
        ),
    ],
)
def test_mcp_problems_are_errors(tmp_path, content, message):
    """Each broken MCP config is reported against its file."""
    root = make_plugin(tmp_path / "p")
    (root / ".mcp.json").write_text(content)
    (finding,) = ph.check_mcp(root)
    assert (finding.level, finding.where) == ("error", ".mcp.json")
    assert finding.message.startswith(message)
    assert finding in ph.check_plugin(root)


def test_remote_servers_need_only_a_url(tmp_path):
    """A server reached by URL has no command to check."""
    root = make_plugin(tmp_path / "p")
    (root / ".mcp.json").write_text(
        '{"mcpServers": {"docs": {"type": "http", "url": "https://x"}}}'
    )
    assert ph.check_mcp(root) == ()


def test_manifests_that_do_not_name_an_mcp_file_add_none(tmp_path):
    """Inline maps, missing files and unreadable manifests add no MCP files to check."""
    root = with_adapters(make_plugin(tmp_path / "p"))
    cursor = dict(ADAPTERS[".cursor-plugin/plugin.json"], mcpServers={"s": {"command": "x"}})
    (root / ".cursor-plugin" / "plugin.json").write_text(json.dumps(cursor))
    codex = dict(ADAPTERS[".codex-plugin/plugin.json"], mcpServers="./missing.json")
    (root / ".codex-plugin" / "plugin.json").write_text(json.dumps(codex))
    (root / ".claude-plugin" / "plugin.json").write_text("[]")
    assert ph.mcp_files(root) == []
    assert ".codex-plugin/plugin.json" in {f.where for f in ph.check_adapters(root)}


def test_the_real_plugin_serves_the_source_pack_to_every_tool():
    """Claude Code, Codex and Cursor each get the npu-source MCP server."""
    root = Path(ph.__file__).resolve().parents[1]
    assert ph.mcp_files(root) == [".mcp.json", ".codex-plugin/mcp.json", ".cursor-plugin/mcp.json"]
    assert ph.check_mcp(root) == ()
    for rel in ph.mcp_files(root):
        server = json.loads((root / rel).read_text())["mcpServers"]["sources"]
        assert server["command"].endswith("npu-source") and server["args"] == ["mcp"]
