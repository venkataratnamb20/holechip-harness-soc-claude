"""Behavioural tests for the benchmark-normalization skill files.

They pin the Phase 1 contract (sections 2, 4 and 9) for SKILL.md, its
template and its references: frontmatter, section order, size, the exact
Benchmark header, the quality-check commands, the non-ML adaptation line,
and that every file the skill points to exists.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

SKILL = "benchmark-normalization"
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
    "| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized "
    "| Normalized unit | Source | Confidence |"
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
    assert meta["paths"] == "docs/product-research/competition/benchmarks.md"


def test_sections_in_contract_order_and_size(skill_text):
    headings = re.findall(r"^## (.+)$", skill_text, flags=re.MULTILINE)
    assert [h for h in headings if h in SECTIONS] == list(SECTIONS)
    assert len(skill_text.splitlines()) < 500


def test_outputs_quality_checks_and_adaptation(skill_text):
    assert "docs/product-research/competition/benchmarks.md" in skill_text
    assert HEADER in skill_text
    assert "npu-trace validate docs/product-research/competition/benchmarks.md" in skill_text
    assert "npu-gate check G1" in skill_text
    assert "scripts/normalize.py" in skill_text
    assert "non-ML SoC" in skill_text
    for scenario in ("SingleStream", "Offline", "Server"):
        assert scenario in skill_text
    for metric in ("tokens/J", "TTFT", "TOPS/W", "inferences/s/W", "utilisation"):
        assert metric in skill_text


def test_every_referenced_skill_file_exists(skill_text):
    referenced = set(re.findall(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)", skill_text))
    assert referenced
    for relative in referenced:
        assert (DIR / relative).is_file(), relative


def test_template_has_header_sections_and_marked_examples():
    text = (DIR / "templates" / "benchmarks.md").read_text(encoding="utf-8")
    assert HEADER in text
    assert "## Sources" in text and "## Assumptions" in text
    rows = [line for line in text.splitlines() if line.startswith("| BM-")]
    assert rows and all("EXAMPLE" in row for row in rows)


def test_skill_covers_non_llm_suites_baselines_and_as_of(skill_text):
    for phrase in ("MLPerf Tiny", "BASELINE", "speedup", "Streaming", "as_of", "frames/s"):
        assert phrase in skill_text, phrase
    suites = (DIR / "references" / "mlperf-suites.md").read_text(encoding="utf-8")
    for phrase in ("MLPerf Tiny", "keyword spotting", "visual wake", "ResNet50", "YOLO11l"):
        assert phrase.casefold() in suites.casefold(), phrase
    metrics = (DIR / "references" / "metrics.md").read_text(encoding="utf-8")
    for phrase in ("uJ/inference", "CoreMark/MHz", "speedup", "frames/s"):
        assert phrase in metrics, phrase


def test_plugin_files_are_referenced_through_the_plugin_root():
    plugin_paths = re.compile(r"docs/dev/|docs/PLAN\.md|docs/research/competition/")
    for path in [DIR / "SKILL.md", *DIR.glob("references/*.md"), *DIR.glob("templates/*.md")]:
        text = path.read_text(encoding="utf-8")
        for match in plugin_paths.finditer(text):
            assert text[: match.start()].endswith("${CLAUDE_PLUGIN_ROOT}/"), path.name
        assert "soc plugin plan" not in text, path.name


def test_references_are_dated_and_cite_sources():
    for path in (DIR / "references").glob("*.md"):
        text = path.read_text(encoding="utf-8")
        assert re.search(r"20\d\d-\d\d-\d\d", text), path.name
        assert "https://" in text, path.name


# --- update 1: layout v2 and document versioning ----------------------------------------

V1_PATHS = re.compile(r"(?<![\w-])docs/(?:competition|business|requirements)/")
CONTROL_HEADER = "| Document | Version | Status | Date | Owner |"
HISTORY_HEADER = "| Version | Date | Author | Change |"


def skill_files():
    """Every markdown file of the skill."""
    return [DIR / "SKILL.md", *DIR.glob("references/*.md"), *DIR.glob("templates/*.md")]


def test_only_layout_v2_paths_are_used():
    for path in skill_files():
        assert not V1_PATHS.search(path.read_text(encoding="utf-8")), path.name


def test_templates_carry_control_table_and_revision_history():
    for path in DIR.glob("templates/*.md"):
        lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        assert lines[0].startswith("# "), path.name
        assert lines[1] == CONTROL_HEADER, path.name
        assert lines[3].startswith("| {{DOC_PREFIX}}-PR-"), path.name
        tail = lines[lines.index("## Revision history") :]
        assert tail[1] == HISTORY_HEADER and all(line.startswith("|") for line in tail[1:])
        assert "EXAMPLE" in tail[3], path.name


def test_skill_says_to_fill_and_bump_the_version(skill_text):
    for phrase in ("document control table", "## Revision history", "0.1", "bump"):
        assert phrase in skill_text, phrase


def test_skill_covers_vision_units_scaling_and_the_undated_marker(skill_text):
    """examples-findings C11, E11, E8: pixel rates, model-size scaling, undated pages."""
    for needle in ("pixel-rate", "MP/s", "streams", "scale", "3B-equivalent", "undated"):
        assert needle in skill_text, needle
    metrics = (DIR / "references" / "metrics.md").read_text(encoding="utf-8")
    for needle in ("Pixel rate", "Encoder throughput", "Model-size scaling", "MP/s/W"):
        assert needle in metrics, needle
