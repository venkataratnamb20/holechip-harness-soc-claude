"""Tests for the multi-tool installer (scripts/install.py)."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from scripts import install

ROOT = Path(__file__).resolve().parents[2]
SKILL = """---
name: concept
description: Use when x.
disable-model-invocation: true
---

Run `python3 ${CLAUDE_SKILL_DIR}/scripts/a.py` from ${CLAUDE_PLUGIN_ROOT}.

!`npu-state show`
"""


def make_plugin(root: Path) -> Path:
    """A minimal plugin with two skills, the rule and the Cursor hooks."""
    for name in ("concept", "gate"):
        (root / "skills" / name / "scripts").mkdir(parents=True)
        (root / "skills" / name / "SKILL.md").write_text(SKILL.replace("concept", name))
        (root / "skills" / name / "scripts" / "a.py").write_text("print(1)\n")
    (root / "rules").mkdir()
    rule = "---\nalwaysApply: true\n---\nRead <plugin root>/agents/x.md.\n"
    (root / "rules" / "npu-harness.mdc").write_text(rule)
    return root


# ------------------------------------------------------------------ rendering


def test_render_skill_replaces_placeholders_and_prefixes_the_name(tmp_path):
    """Copies for other tools get real paths and an npu- name."""
    text = install.render_skill(SKILL, tmp_path / "soc-concept", tmp_path / "plugin")
    assert "name: soc-concept\n" in text
    assert f"python3 {tmp_path}/soc-concept/scripts/a.py" in text
    assert f"from {tmp_path}/plugin." in text
    assert "${CLAUDE" not in text
    assert "Run `npu-state show` and read its output before going on." in text
    assert "!`" not in text


def test_render_skill_keeps_a_name_that_is_already_prefixed(tmp_path):
    """Rendering twice does not stack prefixes."""
    once = install.render_skill(SKILL, tmp_path, tmp_path)
    assert install.render_skill(once, tmp_path, tmp_path).count("name: soc-concept") == 1


@given(st.from_regex(r"[a-z][a-z0-9-]{0,20}", fullmatch=True))
def test_prefixed_names(name):
    """Every skill name gets exactly one npu- prefix."""
    assert install.prefixed(name) == ("soc-" + name.removeprefix("soc-"))
    assert install.prefixed(install.prefixed(name)) == install.prefixed(name)


# ------------------------------------------------------------------ copying


def test_copy_skills_renders_every_skill(tmp_path):
    """Each skill folder is copied whole under its npu- name, with SKILL.md rendered."""
    plugin = make_plugin(tmp_path / "plugin")
    dest = tmp_path / "project" / ".cursor" / "skills"
    copied = install.copy_skills(plugin, dest)
    assert [p.name for p in copied] == ["soc-concept", "soc-gate"]
    text = (dest / "soc-gate" / "SKILL.md").read_text()
    assert "name: soc-gate" in text
    assert str(dest / "soc-gate" / "scripts" / "a.py") in text
    assert (dest / "soc-gate" / "scripts" / "a.py").read_text() == "print(1)\n"


def test_copy_skills_twice_updates_in_place(tmp_path):
    """A second install overwrites the rendered copies."""
    plugin = make_plugin(tmp_path / "plugin")
    dest = tmp_path / "skills"
    install.copy_skills(plugin, dest)
    updated = SKILL.replace("concept", "gate") + "new\n"
    (plugin / "skills" / "gate" / "SKILL.md").write_text(updated)
    install.copy_skills(plugin, dest)
    assert (dest / "soc-gate" / "SKILL.md").read_text().endswith("new\n")


# ------------------------------------------------------------------ cursor hooks


def test_merge_cursor_hooks_adds_the_guard_once():
    """The guard is added for shell commands and file writes, keeping other hooks."""
    existing = {"version": 1, "hooks": {"beforeShellExecution": [{"command": "./mine.sh"}]}}
    merged = install.merge_cursor_hooks(existing, "/p/scripts/cli/npu-guard --hook")
    shell = merged["hooks"]["beforeShellExecution"]
    assert shell == [{"command": "./mine.sh"}, {"command": "/p/scripts/cli/npu-guard --hook"}]
    assert merged["hooks"]["preToolUse"] == [
        {"command": "/p/scripts/cli/npu-guard --hook", "matcher": "Write|Delete"}
    ]
    assert install.merge_cursor_hooks(merged, "/p/scripts/cli/npu-guard --hook") == merged


def test_merge_cursor_hooks_starts_a_new_file():
    """No existing hooks.json: a version-1 file is created."""
    merged = install.merge_cursor_hooks(None, "g --hook")
    assert merged["version"] == 1
    assert set(merged["hooks"]) == {"beforeShellExecution", "preToolUse"}


# ------------------------------------------------------------------ plans


def found(*tools):
    """A `which` that finds only the named tools."""
    return lambda name: f"/usr/bin/{name}" if name in tools else None


def describe(actions):
    """Short text for each planned action."""
    return [install.describe(action) for action in actions]


def plan(target, scope, project, home, which, cli=False, root=ROOT):
    """Plan an install with a fixed plugin root."""
    return install.plan(target, scope, project, home, root, which, cli=cli)


def test_claude_plan_uses_the_cli_when_present(tmp_path):
    """With `claude` on PATH, the marketplace is added and the plugin installed."""
    assert describe(plan("claude", "user", tmp_path, tmp_path, found("claude"))) == [
        f"run: claude plugin marketplace add {install.REPO}",
        "run: claude plugin install soc@holechip",
    ]


def test_claude_plan_without_the_cli_explains_the_app_route(tmp_path):
    """Without `claude`, the user is told the commands and the claude.ai route."""
    (note,) = describe(plan("claude", "user", tmp_path, tmp_path, found()))
    assert note.startswith("note: ")
    assert "/plugin marketplace add" in note
    assert "Add marketplace" in note


def test_codex_plan(tmp_path):
    """Codex adds the marketplace; the plugin is then installed from Codex's plugin list."""
    with_cli = describe(plan("codex", "user", tmp_path, tmp_path, found("codex")))
    assert with_cli[0] == f"run: codex plugin marketplace add {install.REPO}"
    assert "soc" in with_cli[1]
    without = describe(plan("codex", "user", tmp_path, tmp_path, found()))
    assert without[0].startswith("note: ")


def test_antigravity_plan_prefers_agy(tmp_path):
    """With `agy`, the plugin installs natively; without it, skills are copied."""
    native = describe(plan("antigravity", "user", tmp_path, tmp_path, found("agy")))
    assert native == [f"run: agy plugin install https://github.com/{install.REPO}"]
    project = tmp_path / "chip"
    copied = describe(plan("antigravity", "project", project, tmp_path, found()))
    assert copied == [f"copy skills to {project / '.agents' / 'skills'}"]
    home = describe(plan("antigravity", "user", project, tmp_path, found()))
    assert home == [f"copy skills to {tmp_path / '.gemini' / 'config' / 'skills'}"]


def test_cursor_plan_copies_skills_rule_and_hooks(tmp_path):
    """Cursor gets rendered skills, the rule and the guard hook in the project."""
    project = tmp_path / "chip"
    rule = ROOT / "rules" / "npu-harness.mdc"
    assert describe(plan("cursor", "project", project, tmp_path, found())) == [
        f"copy skills to {project / '.cursor' / 'skills'}",
        f"copy {rule} to {project / '.cursor' / 'rules' / 'npu-harness.mdc'}",
        f"merge the npu guard into {project / '.cursor' / 'hooks.json'}",
    ]
    user = describe(plan("cursor", "user", project, tmp_path, found()))
    assert user == [
        f"copy skills to {tmp_path / '.cursor' / 'skills'}",
        f"merge the npu guard into {tmp_path / '.cursor' / 'hooks.json'}",
    ]


def test_every_plan_can_install_the_clis_first(tmp_path):
    """With cli=True, the eight commands are installed before anything else."""
    actions = describe(plan("cursor", "project", tmp_path, tmp_path, found(), cli=True))
    assert actions[0] == "run: " + " ".join(install.cli_command(ROOT, found()))


def test_cli_command_prefers_pipx(monkeypatch):
    """With pipx the CLIs get their own environment; pip is the fallback."""
    assert install.cli_command(ROOT, found("pipx")) == ("pipx", "install", "--force", str(ROOT))
    monkeypatch.setattr(install.sys, "prefix", "/venv")
    monkeypatch.setattr(install.sys, "base_prefix", "/usr")
    assert install.cli_command(ROOT, found()) == (install.PYTHON, "-m", "pip", "install", str(ROOT))
    monkeypatch.setattr(install.sys, "prefix", "/usr")
    pip = install.cli_command(ROOT, found())
    assert pip == (install.PYTHON, "-m", "pip", "install", "--user", str(ROOT))


def test_all_targets_plan_each_tool_once(tmp_path):
    """--target all plans the CLIs once, then every tool."""
    actions = describe(plan("all", "project", tmp_path, tmp_path, found(), cli=True))
    assert sum(a.startswith(f"run: {install.PYTHON} -m pip") for a in actions) == 1
    assert actions[1].startswith("note: ")
    assert len(actions) == 1 + 1 + 1 + 3 + 1


# ------------------------------------------------------------------ applying


def test_apply_runs_copies_and_merges(tmp_path):
    """Applying a Cursor plan writes the files and runs nothing it was not asked to."""
    plugin = make_plugin(tmp_path / "plugin")
    project = tmp_path / "chip"
    ran = []
    actions = plan("cursor", "project", project, tmp_path, found(), cli=True, root=plugin)
    out = io.StringIO()
    assert install.apply(actions, lambda argv: ran.append(argv) or 0, out) == 0
    assert ran == [list(install.cli_command(plugin, found()))]
    assert (project / ".cursor" / "skills" / "soc-gate" / "SKILL.md").is_file()
    rule = (project / ".cursor" / "rules" / "npu-harness.mdc").read_text()
    assert f"Read {plugin}/agents/x.md." in rule
    hooks = json.loads((project / ".cursor" / "hooks.json").read_text())
    command = hooks["hooks"]["beforeShellExecution"][0]["command"]
    assert command == f"{plugin / 'scripts' / 'cli' / 'npu-guard'} --hook"
    assert "copy skills" in out.getvalue()


def test_apply_stops_on_a_failing_command():
    """A failing command ends the install with its exit code."""
    actions = [install.Run(("false",)), install.Note("never shown")]
    out = io.StringIO()
    assert install.apply(actions, lambda argv: 3, out) == 3
    assert "never shown" not in out.getvalue()


def test_dry_run_prints_without_doing_anything(tmp_path, capsys):
    """--dry-run lists the plan and changes nothing."""
    project = tmp_path / "chip"
    code = install.main(
        ["--target", "cursor", "--project-dir", str(project), "--dry-run", "--no-cli"],
        which=found(),
        run=lambda argv: pytest.fail("must not run"),
    )
    assert code == 0
    assert "copy skills to" in capsys.readouterr().out
    assert not project.exists()


def test_main_installs_for_real(tmp_path):
    """Without --dry-run the plan is applied."""
    project = tmp_path / "chip"
    argv = ["--target", "antigravity", "--scope", "project", "--project-dir", str(project)]
    code = install.main([*argv, "--no-cli"], which=found(), run=lambda argv: 0)
    assert code == 0
    assert (project / ".agents" / "skills" / "soc-init" / "SKILL.md").is_file()


def test_main_defaults_to_the_real_environment(monkeypatch):
    """Without injected helpers main uses shutil.which and subprocess."""
    monkeypatch.setattr(install.shutil, "which", lambda name: None)
    calls = []
    monkeypatch.setattr(install.subprocess, "call", lambda argv: calls.append(argv) or 0)
    assert install.main(["--target", "claude"]) == 0
    assert calls == [list(install.cli_command(ROOT, lambda name: None))]


def test_render_skill_turns_dynamic_commands_into_instructions(tmp_path):
    """A `!` command with an echo fallback becomes one plain instruction."""
    text = '   !`npu-state show || echo "failed - run init"`\n'
    assert install.render_skill(text, tmp_path, tmp_path) == (
        "   Run `npu-state show` and read its output before going on.\n"
    )


def test_apply_reports_a_failing_command():
    """The failing command's exit code is printed."""
    out = io.StringIO()
    install.apply([install.Run(("x",))], lambda argv: 2, out)
    assert "failed with exit code 2" in out.getvalue()


def test_describe_rejects_anything_else():
    """Only the five action types can be planned."""
    with pytest.raises(TypeError, match="not an install action"):
        install.describe("rm -rf /")
