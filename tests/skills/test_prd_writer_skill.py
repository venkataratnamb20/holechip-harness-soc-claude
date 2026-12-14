"""Conformance tests for the prd-writer skill (contract §4, §7, §9).

The common checks cover frontmatter, section order, size, CLI names and the
template's header, tags and validator result; the tests below pin the
PRD-specific rules: MR-only sources, one ``shall`` per row, the PRD sections
and the 29148 checklist.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s3_skill_checks.py")


def _load():
    """Load the shared S3 check helper once."""
    name = "npu_s3_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()
SPEC = chk.SkillSpec(
    name="prd-writer",
    output="docs/product-research/requirements/prd.md",
    table="prd",
    template="prd.md",
    commands=(
        "npu-trace validate docs/product-research/requirements/prd.md",
        "npu-trace matrix",
        "npu-gate check G2",
    ),
)
ROWS = chk.rows(SPEC.template_text, "prd")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


@pytest.mark.parametrize("row", ROWS, ids=lambda row: row[0])
def test_prd_row_rules(row):
    rid, requirement, source, priority, acceptance = row
    assert re.fullmatch(r"PR-\d{3}", rid)
    assert len(re.findall(r"\bshall\b", requirement)) == 1
    assert all(re.fullmatch(r"MR-\d{3}", part.strip()) for part in source.split(","))
    assert priority in ("Must", "Should", "Could")
    assert re.search(r"\d|>=|<=|[<>=±]|\bpass\b", acceptance)


def test_prd_ids_unique():
    ids = [row[0] for row in ROWS]
    assert len(ids) == len(set(ids))


def test_template_sections():
    headings = chk.level2(SPEC.template_text)
    for title in (
        "1. Product overview and scope",
        "2. Users and use cases",
        "3. Non-goals",
        "4. Product requirements",
        "5. Release criteria",
        "6. Requirement quality review",
        "7. Open issues",
    ):
        assert title in headings


def test_quality_reference_lists_29148_characteristics_with_sources():
    text = (SPEC.folder / "references" / "requirement-quality.md").read_text(encoding="utf-8")
    for name in (
        "Necessary",
        "Appropriate",
        "Unambiguous",
        "Complete",
        "Singular",
        "Feasible",
        "Verifiable",
        "Correct",
        "Conforming",
        "Consistent",
        "Comprehensible",
        "Able to be validated",
    ):
        assert f"| {name} |" in text or f"| {name} [S3] |" in text, name
    sources = "\n".join(chk.section(text, "Sources"))
    assert "29148" in sources and "arxiv.org" in sources and "incose.org" in sources
    assert chk.tags_used(text) <= chk.tags_defined(text)
