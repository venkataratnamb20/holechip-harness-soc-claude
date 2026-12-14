"""Behavioural tests for the datasheet-mining skill files.

They pin the Phase 1 contract (sections 2, 4 and 9) for SKILL.md, its
template and its references: frontmatter, section order, size, the exact
Competitor header, the quality-check commands, the non-ML adaptation line,
and that every file the skill points to exists.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

SKILL = "datasheet-mining"
DIR = Path(__file__).resolve().parents[2] / "skills" / SKILL
SECTIONS = (
    "Purpose",
    "Inputs",
    "Outputs",
    "Procedure",
    "Quality checks",
    "Pitfalls",
    "References",
)
HEADER = (
    "| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W "
    "| Memory | Interfaces | Software | Source | Confidence |"
)


def frontmatter(text):
    """Return the top-level ``key: value`` pairs of the YAML frontmatter."""
    block = text.split("---\n", 2)[1]
    pairs = (line.split(":", 1) for line in block.splitlines() if re.match(r"^[a-z-]+:", line))
    return {key.strip(): value.strip().strip('"') for key, value in pairs}


@pytest.fixture(scope="module")
def skill_text():
    return (DIR / "SKILL.md").read_text(encoding="utf-8")


def test_frontmatter_follows_contract(skill_text):
    meta = frontmatter(skill_text)
    assert meta["name"] == SKILL
    assert meta["description"].startswith("Use when")
    assert len(meta["description"]) <= 1024
    assert meta["paths"] == "docs/competition/competitors.md"
    assert meta["context"] == "fork"


def test_sections_in_contract_order_and_size(skill_text):
    headings = re.findall(r"^## (.+)$", skill_text, flags=re.MULTILINE)
    assert [h for h in headings if h in SECTIONS] == list(SECTIONS)
    assert len(skill_text.splitlines()) < 500


def test_outputs_quality_checks_and_adaptation(skill_text):
    assert "docs/competition/competitors.md" in skill_text
    assert HEADER in skill_text
    assert "npu-trace validate docs/competition/competitors.md" in skill_text
    assert "npu-gate check G1" in skill_text
    assert "scripts/competitors.py" in skill_text
    assert "non-ML SoC" in skill_text
    for level in ("High", "Medium", "Low"):
        assert f"| {level} |" in skill_text


def test_every_referenced_skill_file_exists(skill_text):
    referenced = set(re.findall(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)", skill_text))
    assert referenced, "the skill should point at its templates, references and scripts"
    for relative in referenced:
        assert (DIR / relative).is_file(), relative


def test_template_has_header_sections_and_marked_examples():
    text = (DIR / "templates" / "competitors.md").read_text(encoding="utf-8")
    assert HEADER in text
    assert "## Sources" in text and "## Assumptions" in text
    rows = [line for line in text.splitlines() if line.startswith("| COMP-")]
    assert rows and all("EXAMPLE" in row for row in rows)


#: Open-source designs the eval harness uses as blind targets (evals/socs/).
EVAL_TARGETS = ("Coral", "NVDLA", "Gemmini", "VTA", "OpenTitan", "Croc")


def test_open_ip_is_kept_out_of_the_seed_list():
    seed = (DIR / "references" / "seed-landscape.md").read_text(encoding="utf-8")
    assert not [name for name in EVAL_TARGETS if name.casefold() in seed.casefold()]
    open_ip = (DIR / "references" / "open-ip-landscape.md").read_text(encoding="utf-8")
    assert all(name.casefold() in open_ip.casefold() for name in EVAL_TARGETS)


def test_open_ip_file_is_skipped_in_blind_evaluations_with_a_fallback(skill_text):
    for line in (ln for ln in skill_text.splitlines() if "open-ip-landscape.md" in ln):
        if line.startswith("- Long guidance"):
            continue
        assert "skip it in blind evaluations" in line, line
        assert "${CLAUDE_PLUGIN_ROOT}/evals/socs/README.md" in line, line
    assert "without it" in skill_text.casefold()
    finding = (DIR / "references" / "finding-competitors.md").read_text(encoding="utf-8")
    assert "skip it in blind evaluations" in finding


def test_skill_names_open_ip_file_as_mode_budget_and_fork_wording(skill_text):
    assert "references/open-ip-landscape.md" in skill_text
    assert "open-source IP" in skill_text
    assert "as_of" in skill_text and "npu-state show --json" in skill_text
    assert "budget" in skill_text
    assert "does not see the conversation" not in skill_text
    assert "cannot see the conversation" not in skill_text


def test_plugin_files_are_referenced_through_the_plugin_root():
    plugin_paths = re.compile(r"docs/dev/|docs/PLAN\.md|docs/research/competition/")
    for path in [DIR / "SKILL.md", *DIR.glob("references/*.md"), *DIR.glob("templates/*.md")]:
        text = path.read_text(encoding="utf-8")
        for match in plugin_paths.finditer(text):
            assert text[: match.start()].endswith("${CLAUDE_PLUGIN_ROOT}/"), path.name


def test_references_are_dated_and_cite_sources():
    for path in (DIR / "references").glob("*.md"):
        text = path.read_text(encoding="utf-8")
        assert re.search(r"20\d\d-\d\d-\d\d", text), path.name
        assert "https://" in text, path.name
