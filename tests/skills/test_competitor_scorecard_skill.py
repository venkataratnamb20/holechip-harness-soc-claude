"""Behavioural tests for the competitor-scorecard skill files.

They pin the Phase 1 contract (sections 2, 4 and 9) for SKILL.md and its two
templates: frontmatter, section order, size, the Scorecard header rule, the
quality-check commands, the non-ML adaptation line, the brief's sections and
that every file the skill points to exists.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

SKILL = "competitor-scorecard"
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
BRIEF_SECTIONS = (
    "Landscape",
    "Positioning",
    "Threats",
    "KPI gaps vs OURS",
    "Recommended positioning",
    "Differentiators for the MRD",
    "Sources",
    "Assumptions",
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
    assert meta["paths"] == (
        "docs/product-research/competition/scorecard.md, "
        "docs/product-research/competition/competitive-brief.md"
    )


def test_sections_in_contract_order_and_size(skill_text):
    headings = re.findall(r"^## (.+)$", skill_text, flags=re.MULTILINE)
    assert [h for h in headings if h in SECTIONS] == list(SECTIONS)
    assert len(skill_text.splitlines()) < 500


def test_outputs_quality_checks_and_adaptation(skill_text):
    for path in (
        "docs/product-research/competition/scorecard.md",
        "docs/product-research/competition/competitive-brief.md",
    ):
        assert path in skill_text
    assert "| Criterion | Weight |" in skill_text
    assert "## Weighted totals" in skill_text
    assert "## Differentiators" in skill_text
    assert "quadrantChart" in skill_text
    assert "npu-trace validate docs/product-research/competition/scorecard.md" in skill_text
    assert "npu-gate check G1" in skill_text
    assert "scripts/scorecard.py" in skill_text
    assert "non-ML SoC" in skill_text
    for value in ("1.00", "0.85", "0.70"):
        assert value in skill_text


def test_every_referenced_skill_file_exists(skill_text):
    referenced = set(re.findall(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)", skill_text))
    assert referenced
    for relative in referenced:
        assert (DIR / relative).is_file(), relative


def test_scorecard_template_header_and_example_marking():
    text = (DIR / "templates" / "scorecard.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    start = lines.index(next(line for line in lines if line.startswith("| Criterion | Weight |")))
    header = lines[start]
    products = [cell.strip() for cell in header.strip("|").split("|")][2:]
    assert products[-1] == "OURS"
    assert all(re.fullmatch(r"COMP-[a-z0-9]+(?:-[a-z0-9]+)*", p) for p in products[:-1])
    body = lines[start + 2 :]
    rows = body[: next(i for i, line in enumerate(body) if not line.startswith("|"))]
    assert rows and all("(EXAMPLE)" in row for row in rows)
    assert "## Sources" in text and "## Assumptions" in text
    assert "soc plugin research" not in text


def test_criteria_sets_beyond_llm_are_documented(skill_text):
    method = (DIR / "references" / "scoring-method.md").read_text(encoding="utf-8")
    for name in ("LLM decoder", "Vision/CNN", "Always-on tiny ML", "MCU/root of trust"):
        assert name in method, name
        assert name.casefold() in skill_text.casefold(), name
    for criterion in ("CoreMark/MHz", "crypto throughput", "certification"):
        assert criterion.casefold() in method.casefold(), criterion
    assert "Embedded weight" in method
    assert "only the project's own" in skill_text.casefold()


def test_profile_column_naming_rule_is_stated(skill_text):
    template = (DIR / "templates" / "scorecard.md").read_text(encoding="utf-8")
    for text in (skill_text, template):
        assert "<Profile> weight" in text
        assert "Embedded weight" in text
        assert "Weight column stands for" in text


def test_brief_template_sections_in_order():
    text = (DIR / "templates" / "competitive-brief.md").read_text(encoding="utf-8")
    headings = re.findall(r"^## (.+)$", text, flags=re.MULTILINE)
    assert [h for h in headings if h in BRIEF_SECTIONS] == list(BRIEF_SECTIONS)
    assert "quadrantChart" in text
    differentiators = text.split("## Differentiators for the MRD", 1)[1].split("\n## ", 1)[0]
    bullets = re.findall(r"^- .*$", differentiators, flags=re.MULTILINE)
    assert len(bullets) >= 3 and all("EXAMPLE" in bullet for bullet in bullets)
    table_rows = [
        line
        for line in text.splitlines()
        if line.startswith("| ")
        and not line.startswith(
            (
                "| Criterion |",
                "| Threat |",
                "| KPI |",
                "| Gap |",
                "| Document |",
                "| Version |",
                "| {{DOC_PREFIX}}",
            )
        )
        and not line.startswith("| ---")
    ]
    assert table_rows and all("EXAMPLE" in row for row in table_rows)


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


def test_automotive_and_datacenter_sets_and_mvp_comparison(skill_text):
    method = (DIR / "references" / "scoring-method.md").read_text(encoding="utf-8")
    for term in ("Automotive ADAS", "ASIL", "AEC-Q100", "camera", "ISP", "TOPS/W", "Datacenter"):
        assert term in method, term
    assert "automotive" in skill_text and "MVP" in skill_text
    template = (DIR / "templates" / "scorecard.md").read_text(encoding="utf-8")
    assert "## MVP comparison" in template
    assert "| Criterion | MVP scaled | Normalised basis |" in template
    brief = (DIR / "templates" / "competitive-brief.md").read_text(encoding="utf-8")
    assert "deliberate MVP scaling" in brief


def _set_weights(text, heading):
    """Weight columns of the first table under a ``### <heading>`` criteria set."""
    block = text.split(f"### {heading}\n", 1)[1].split("\n### ", 1)[0]
    rows = [line for line in block.splitlines() if line.startswith("|")][2:]
    cells = [[c.strip() for c in row.strip().strip("|").split("|")] for row in rows]
    columns = len(cells[0]) - 1
    return [c[0] for c in cells], [[float(c[i + 1]) for c in cells] for i in range(columns)]


@pytest.mark.parametrize(
    ("heading", "needles"),
    [
        ("Edge LLM + vision module set", ("tokens/s", "frames/s")),
        (
            "Wireless MCU set",
            ("Radio current", "sensitivity", "TX power", "Security certification"),
        ),
        ("Camera SoC set", ("ISP", "encoder", "NPU", "power")),
    ],
)
def test_new_criteria_sets_have_weights_that_sum_to_one(heading, needles):
    """examples-findings E5, I4, C2: criteria sets for three more product classes."""
    text = (DIR / "references" / "scoring-method.md").read_text(encoding="utf-8")
    names, columns = _set_weights(text, heading)
    joined = " ".join(names)
    for needle in needles:
        assert needle in joined, needle
    for weights in columns:
        assert abs(sum(weights) - 1.0) < 1e-9, (heading, weights)


def test_skill_explains_ties_and_lower_is_better_axes(skill_text):
    procedure = skill_text.split("## Procedure", 1)[1].split("## Quality checks", 1)[0]
    assert "--x-lower-is-better" in procedure
    assert "neutral" in procedure and "published" in procedure
