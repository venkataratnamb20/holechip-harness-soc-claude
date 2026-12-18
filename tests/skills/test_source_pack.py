"""The source pack: skills and agents download datasheets and read them with npu-source."""

from __future__ import annotations

import re

from tests.conftest import PLUGIN_ROOT

SKILLS = PLUGIN_ROOT / "skills"
AGENTS = PLUGIN_ROOT / "agents"
GUIDE = SKILLS / "datasheet-mining" / "references" / "source-pack.md"


def read(path):
    return path.read_text(encoding="utf-8")


def test_the_guide_covers_download_refusal_reading_and_citing():
    """The source-pack guide says how to fetch, what to do when refused, how to read and cite."""
    text = read(GUIDE)
    for needle in (
        "npu-source fetch",
        "npu-source add",
        "npu-source text",
        "npu-source find",
        "npu-source check",
        "docs/research/sources/",
        "Never install",
        "no text layer",
        "no Unicode mapping",
        "p. ",
        "High",
    ):
        assert needle in text, needle
    assert re.search(r"20\d\d-\d\d-\d\d", text) and "https://" in text


def test_datasheet_mining_uses_the_source_pack():
    """The mining skill downloads primary sources with npu-source and cites pages for High."""
    text = read(SKILLS / "datasheet-mining" / "SKILL.md")
    assert "${CLAUDE_SKILL_DIR}/references/source-pack.md" in text
    for needle in ("npu-source fetch", "npu-source text", "npu-source find", "npu-source check"):
        assert needle in text, needle
    high = next(line for line in text.splitlines() if line.startswith("| High |"))
    assert "page" in high


def test_compete_and_research_brief_the_source_pack():
    """Both commands tell their subagent to build the source pack, and may check it."""
    for name in ("compete", "research"):
        text = read(SKILLS / name / "SKILL.md")
        assert "source pack" in text and "npu-source" in text, name
    assert "Bash(npu-source check *)" in read(SKILLS / "compete" / "SKILL.md")


def test_agents_read_pdfs_with_npu_source_and_never_install_tools():
    """The analyst and the librarian use npu-source and never install software to read a file."""
    for name in ("competitive-analyst", "research-librarian"):
        text = read(AGENTS / f"{name}.md")
        assert "npu-source" in text and "never install" in text.lower(), name


def test_project_templates_keep_sources_out_of_git_and_explain_them():
    """New projects ignore the downloaded files but commit the manifest, and say how to use them."""
    templates = SKILLS / "harness-setup" / "templates"
    ignore = read(templates / "gitignore")
    assert "docs/research/sources/*" in ignore
    assert "!docs/research/sources/sources.toml" in ignore
    for name in ("CLAUDE.md", "AGENTS.md"):
        text = read(templates / name)
        assert "npu-source" in text and "docs/research/sources/" in text, name


def test_tool_rules_list_the_fifth_cli():
    """The rule file for other tools and the repository AGENTS.md name npu-source."""
    assert "npu-source" in read(PLUGIN_ROOT / "rules" / "npu-harness.mdc")
    assert "npu-source" in read(PLUGIN_ROOT / "AGENTS.md")


# ------------------------------------------------------- /soc:sources and pdf-reading

MCP_NAME = re.compile(r"mcp__plugin_npu_sources__([a-z_]+)")


def frontmatter(path):
    """The frontmatter of a skill or agent, parsed by the plugin's own checker."""
    from scripts.plugin_health import parse_frontmatter

    meta, body, error = parse_frontmatter(read(path))
    assert error is None, error
    return meta, body


def test_sources_command_builds_and_checks_the_pack():
    """/soc:sources is user-invoked, takes subcommands and may run npu-source and its MCP tools."""
    meta, body = frontmatter(SKILLS / "sources" / "SKILL.md")
    assert meta["name"] == "sources" and str(meta["disable-model-invocation"]).lower() == "true"
    assert meta["description"].startswith("Use when the user runs /soc:sources")
    for word in ("fetch", "add", "find", "check"):
        assert word in meta["argument-hint"]
    allowed = meta["allowed-tools"]
    wanted = ("Bash(npu-source *)", "mcp__plugin_npu_sources__fetch", "Bash(npu-state show *)")
    for needle in wanted:
        assert needle in allowed, needle
    phrases = ("source-pack.md", "refused", "npu-source add", "npu-source check", "never install")
    for needle in phrases:
        assert needle in body.lower() or needle in body, needle


def test_pdf_reading_skill_reads_without_installing_and_cites_pages():
    """The capability skill uses the MCP tools or the CLI, heeds warnings and cites pages."""
    meta, body = frontmatter(SKILLS / "pdf-reading" / "SKILL.md")
    assert meta["name"] == "pdf-reading" and meta["description"].startswith("Use when")
    assert "disable-model-invocation" not in meta
    for heading in ("Purpose", "Inputs", "Outputs", "Procedure", "Quality checks", "Pitfalls"):
        assert f"## {heading}" in body, heading
    for needle in (
        "mcp__plugin_npu_sources__read",
        "mcp__plugin_npu_sources__find",
        "npu-source text",
        "npu-source find",
        "project_dir",
        "�",
        "no text layer",
        "p. ",
        "Never install",
    ):
        assert needle in body, needle


def test_researchers_preload_pdf_reading():
    """The analyst and the librarian load the pdf-reading skill."""
    for name in ("competitive-analyst", "research-librarian"):
        meta, _ = frontmatter(AGENTS / f"{name}.md")
        assert "pdf-reading" in meta["skills"], name


def test_every_mcp_tool_named_in_the_plugin_exists():
    """Skills, agents and rules name only tools the source-pack server offers."""
    from npu_harness.mcp_source import TOOLS

    files = [*SKILLS.glob("*/SKILL.md"), *SKILLS.glob("*/references/*.md"), *AGENTS.glob("*.md")]
    files += [PLUGIN_ROOT / "rules" / "npu-harness.mdc", PLUGIN_ROOT / "README.md"]
    named = {match for path in files for match in MCP_NAME.findall(read(path))}
    assert named and named <= set(TOOLS), named - set(TOOLS)


PERF_NAME = re.compile(r"mcp__plugin_npu_perfmodel__([a-z_]+)")


def test_every_perfmodel_tool_named_in_the_plugin_exists():
    """Skills, agents, rules and the README name only tools the perfmodel server offers."""
    from npu_harness.mcp_perf import TOOLS

    files = [*SKILLS.glob("*/SKILL.md"), *SKILLS.glob("*/references/*.md"), *AGENTS.glob("*.md")]
    files += [PLUGIN_ROOT / "rules" / "npu-harness.mdc", PLUGIN_ROOT / "README.md"]
    named = {match for path in files for match in PERF_NAME.findall(read(path))}
    assert named <= set(TOOLS), named - set(TOOLS)
