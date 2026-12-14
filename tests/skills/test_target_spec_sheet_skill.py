"""Conformance tests for the target-spec-sheet skill (contract §3, §4, §7, §9).

Besides the common checks, these pin the header block, the production and
pilot ID ranges, scope-consistent Req links into the SRS template, coverage
of every Must + Test requirement, the "no new numbers" rule, and the
non-NPU reference.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s3_skill_checks.py")
REPO = Path(__file__).resolve().parents[2]
TEMPLATES = {
    "srs": REPO / "skills" / "system-requirements-spec" / "templates" / "srs.md",
    "budget": REPO / "skills" / "ppa-budget" / "templates" / "ppa-budget.md",
    "power": REPO / "skills" / "power-state-spec" / "templates" / "power-states.md",
    "interfaces": REPO / "skills" / "interface-spec" / "templates" / "interfaces.md",
}
CATEGORIES = {
    "Compute",
    "Numerics",
    "Memory",
    "Interfaces",
    "Power",
    "Thermal",
    "Process",
    "Package",
    "Area",
    "Clock",
    "Software",
    "Security",
    "Reliability",
    "Debug",
    "Safety",
}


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
    name="target-spec-sheet",
    output="docs/product-research/requirements/target-spec-sheet.md",
    table="spec",
    template="target-spec-sheet.md",
    commands=(
        "npu-trace validate docs/product-research/requirements/target-spec-sheet.md",
        "npu-trace matrix --write",
        "npu-gate check G2",
    ),
)
SRS_ROWS = {row[0]: row for row in chk.rows(TEMPLATES["srs"].read_text(encoding="utf-8"), "srs")}


def section_rows(title: str) -> list[tuple[str, ...]]:
    """Spec rows inside one level-2 section of the template."""
    return chk.rows("\n".join(chk.section(SPEC.template_text, title)), "spec")


PRODUCTION = section_rows("3. Production target")
PILOT = section_rows("4. Pilot tile target")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_header_block_names_product_revision_date_and_target_status():
    head = SPEC.template_text.split("## 1.", 1)[0]
    for key in ("Product", "Revision", "Date"):
        assert f"**{key}:**" in head
    assert "**Status:** Target" in head


@pytest.mark.parametrize("row", PRODUCTION + PILOT, ids=lambda row: row[0])
def test_spec_row_rules(row):
    sid, category, _, low, typ, high, unit, _, req, basis, confidence = row
    assert re.fullmatch(r"SPEC-\d{3}", sid)
    assert category in CATEGORIES
    assert any(cell != "—" for cell in (low, typ, high))
    assert unit
    assert all(part.strip() in SRS_ROWS for part in req.split(","))
    assert re.search(r"\[[SA]\d+\]|\bWL-\d{2}\b|\bCOMP-[a-z0-9-]+", basis)
    assert confidence in ("High", "Medium", "Low")


def test_id_ranges_and_scope_match():
    assert PRODUCTION and PILOT
    for row in PRODUCTION:
        assert int(row[0][5:]) < 500
        scopes = {SRS_ROWS[r.strip()][1].split(" ", 1)[0] for r in row[8].split(",")}
        assert scopes <= {"[Prod]", "[Both]"}, row[0]
    for row in PILOT:
        assert int(row[0][5:]) >= 501
        scopes = {SRS_ROWS[r.strip()][1].split(" ", 1)[0] for r in row[8].split(",")}
        assert scopes <= {"[Pilot]", "[Both]"}, row[0]


def test_every_must_test_requirement_has_a_spec_row():
    covered = {r.strip() for row in PRODUCTION + PILOT for r in row[8].split(",")}
    must_test = {rid for rid, row in SRS_ROWS.items() if row[6] == "Must" and row[8] == "Test"}
    assert must_test <= covered, must_test - covered


def test_spec_numbers_come_from_other_s3_documents():
    others = "\n".join(path.read_text(encoding="utf-8") for path in TEMPLATES.values())
    tokens = set(re.findall(r"\d+(?:\.\d+)?", others))
    for row in PRODUCTION + PILOT:
        for cell in row[3:6]:
            number = re.match(r"(\d+(?:\.\d+)?)\s*\[", cell)
            if number:
                assert number.group(1) in tokens, (row[0], cell)


def test_template_has_diagram_comparison_and_open_items():
    text = SPEC.template_text
    assert "```mermaid" in text
    comparison = "\n".join(chk.section(text, "7. Comparison with top competitors"))
    assert "docs/product-research/competition/scorecard.md" in comparison
    assert "COMP-" in comparison and "OURS" in comparison
    assert "OI-01" in "\n".join(chk.section(text, "8. Open items"))


def test_header_keeps_the_datasheet_block_after_the_control_table():
    """phase1-update-1 §4: control table first, then Product/Revision/Date/Status: Target."""
    head = SPEC.template_text.split("## 1.", 1)[0]
    assert head.index("| Document | Version |") < head.index("**Product:**")
    assert "**Status:** Target" in head


def test_automotive_and_mvp_prompts():
    """Safety rows for the automotive profile; MVP-scaled rows marked and listed."""
    text = SPEC.skill_text
    for word in ("`Safety`", "ASIL", "AEC-Q100", "`automotive_requirements`", "declared scale"):
        assert word in text, word
    scaled = [row[0] for row in PRODUCTION + PILOT if "MVP-scaled" in row[7]]
    assert scaled
    listed = "\n".join(chk.section(SPEC.template_text, "6. MVP scale"))
    assert all(sid in listed for sid in scaled)


@pytest.mark.parametrize(("label", "table"), [("Production", PRODUCTION), ("Pilot", PILOT)])
def test_uncovered_categories_are_listed_not_forced(label, table):
    """Nvdla #18: a category a product does not have is named as n/a, not filled."""
    covered = {row[1] for row in table}
    listed = "\n".join(chk.section(SPEC.template_text, "5. Categories not covered"))
    for category in CATEGORIES - covered:
        assert re.search(rf"{label}[^\n]*\b{category}\b", listed), (label, category)


def test_template_has_average_power_retention_and_agility_rows():
    """Coral F-20 and opentitan #14: always-on average power and retained memory rows."""
    parameters = " ".join(row[2] for row in PRODUCTION)
    assert "average power" in parameters.lower()
    assert "retained" in parameters.lower()


def test_skill_prompts_for_rows_the_eval_runs_missed():
    """Coral F-20, nvdla #18/#19, gemmini F-12: prompts for commonly missed rows."""
    procedure = "\n".join(chk.section(SPEC.skill_text, "Procedure"))
    for word in (
        "always-on average power",
        "default",
        "maximum",
        "array geometry",
        "VLEN",
        "optional engines",
        "ISA",
        "address width",
        "retention",
        "headline",
        "n/a",
    ):
        assert word in procedure, word


def test_architecture_parameter_checklist():
    """Coral round 2: ISA string, VLEN and datapath widths reach SPEC rows."""
    procedure = "\n".join(chk.section(SPEC.skill_text, "Procedure"))
    for word in (
        "ISA string",
        "VLEN",
        "datapath widths",
        "pipeline depth",
        "supported precisions",
        "S1",
    ):
        assert word in procedure, word


def test_non_npu_reference_is_sourced_and_uses_spec_header():
    text = (SPEC.folder / "references" / "non-npu-socs.md").read_text(encoding="utf-8")
    for word in ("CoreMark", "PSA Certified", "FIPS 140-3", "SLEEPDEEP", "SWD", "kGE"):
        assert word in text, word
    rows = chk.rows(text, "spec")
    assert rows and all(row[1] in CATEGORIES for row in rows)
    assert chk.tags_used(text) <= chk.tags_defined(text)


def test_non_npu_reference_leads_with_success_criteria_and_covers_soft_ip():
    """Croc C-2: the brief's own success criteria come before benchmark scores."""
    text = (SPEC.folder / "references" / "non-npu-socs.md").read_text(encoding="utf-8")
    assert text.index("success criteria") < text.index("CoreMark")
    assert any("soft IP" in heading for heading in chk.level2(text))
