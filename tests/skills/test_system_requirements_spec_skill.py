"""Conformance tests for the system-requirements-spec skill (contract §4, §7, §8, §9).

Besides the common checks, these pin the SRS template's scope marking
(``[Pilot]``, ``[Prod]``, ``[Both]`` with a matching subject), one ``shall``
per row, owners drawn from the default-owner table, coverage of all thirteen
areas, and the area-pattern reference.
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
    name="system-requirements-spec",
    output="docs/product-research/requirements/srs.md",
    table="srs",
    template="srs.md",
    commands=(
        "npu-trace validate docs/product-research/requirements/srs.md",
        "npu-trace matrix --write",
        "npu-gate check G2",
    ),
)
ROWS = chk.rows(SPEC.template_text, "srs")
AREAS = ("PERF", "PWR", "AREA", "MEM", "NUM", "IF", "SW", "SEC", "PKG", "REL", "DBG", "CLK", "PROC")
PHASE1_AGENTS = {
    "cad-engineer",
    "product-manager",
    "competitive-analyst",
    "requirements-engineer",
    "chief-architect",
    "program-manager",
    "gate-reviewer",
    "research-librarian",
}
DEFAULT_OWNER = {
    **dict.fromkeys(("PERF", "PWR", "AREA", "MEM", "NUM", "CLK", "SEC"), "chief-architect"),
    **dict.fromkeys(("IF", "DBG", "PKG", "REL"), "requirements-engineer"),
    "SW": "product-manager",
}
#: PROC is split by scope: the pilot PDK and flow versus the production node decision.
PROC_OWNER = {"[Pilot]": "cad-engineer", "[Prod]": "chief-architect", "[Both]": "chief-architect"}
SUBJECTS = {
    "[Pilot]": ("The pilot tile shall", "The pilot design shall"),
    "[Prod]": (
        "The production device shall",
        "The production die shall",
        "The production software stack shall",
    ),
    "[Both]": ("The device shall",),
}


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


@pytest.mark.parametrize("row", ROWS, ids=lambda row: row[0])
def test_srs_row_rules(row):
    rid, title, requirement, _, source, owner, priority, acceptance, verification, status = row
    area = re.fullmatch(r"REQ-([A-Z]+)-\d{3}", rid).group(1)
    assert area in AREAS
    scope = title.split(" ", 1)[0]
    assert scope in SUBJECTS, title
    assert requirement.startswith(SUBJECTS[scope]), requirement
    assert len(re.findall(r"\bshall\b", requirement)) == 1
    assert all(re.fullmatch(r"(PR|MR)-\d{3}", s.strip()) for s in source.split(","))
    assert owner in PHASE1_AGENTS
    assert owner == (PROC_OWNER[scope] if area == "PROC" else DEFAULT_OWNER[area])
    assert priority in ("Must", "Should", "Could")
    assert re.search(r"\d|>=|<=|[<>=±]|\bpass\b", acceptance)
    assert verification in ("Test", "Analysis", "Inspection", "Demonstration", "Simulation")
    assert status in ("Draft", "Proposed", "Approved", "Frozen")


def test_ids_unique_and_every_area_covered_in_both_scopes():
    ids = [row[0] for row in ROWS]
    assert len(ids) == len(set(ids))
    assert {rid.split("-")[1] for rid in ids} == set(AREAS)
    scopes = {row[1].split(" ", 1)[0] for row in ROWS}
    assert {"[Pilot]", "[Prod]"} <= scopes


def test_skill_documents_owner_defaults_and_change_control():
    text = SPEC.skill_text
    for owner in set(DEFAULT_OWNER.values()) | set(PROC_OWNER.values()):
        assert f"`{owner}`" in text
    for word in ("ECO", "npu-guard", "npu-gate record G2", "freeze glob"):
        assert word in text


def test_no_step_sets_rows_to_frozen():
    """Audit L13 and coral F-17: rows stay Approved; the freeze glob is the control."""
    for text in (SPEC.skill_text, SPEC.template_text):
        assert not re.search(r"set[^.\n]*rows?[^.\n]* to `?Frozen`?", text), text[:80]


def test_scope_tags_when_the_pilot_is_the_product():
    """Round-2 croc: without a separate production target, use [Both] (or omit)."""
    text = SPEC.skill_text
    assert "no separate production target" in text
    assert "`[Both]`" in text and "warning" in text


ARCH_PARAMETERS = (
    "ISA string",
    "VLEN",
    "datapath widths",
    "pipeline depth",
    "supported precisions",
)


def test_architecture_parameter_checklist_carries_s1_choices():
    """Coral round 2: ISA and VLEN chosen in S1 were lost before S3."""
    procedure = "\n".join(chk.section(SPEC.skill_text, "Procedure"))
    for word in (*ARCH_PARAMETERS, "S1"):
        assert word in procedure, word


AUTOMOTIVE = SPEC.folder / "references" / "automotive-safety.md"


def test_automotive_profile_is_covered_in_the_skill():
    """phase1-update-1 §5: SAF area, Safety spec rows and the G2 automotive check."""
    text = SPEC.skill_text
    for word in ("`automotive`", "REQ-SAF", "ASIL", "AEC-Q100", "`automotive_requirements`"):
        assert word in text, word
    assert "${CLAUDE_SKILL_DIR}/references/automotive-safety.md" in text


def test_automotive_reference_has_verified_thresholds_and_valid_rows():
    text = AUTOMOTIVE.read_text(encoding="utf-8")
    for fact in ("≥90%", "≥97%", "≥99%", "≥60%", "≥80%", "100 FIT", "10 FIT", "FTTI"):
        assert fact in text, fact
    for grade in (
        "-40 °C to +150 °C",
        "-40 °C to +125 °C",
        "-40 °C to +105 °C",
        "-40 °C to +85 °C",
    ):
        assert grade in text, grade
    assert "ISO/SAE 21434" in text and "safe state" in text
    saf = chk.rows(text, "srs")
    assert saf and all(row[0].startswith("REQ-SAF-") for row in saf)
    for row in saf:
        assert len(re.findall(r"\bshall\b", row[2])) == 1
        assert row[5] in PHASE1_AGENTS and row[6] in ("Must", "Should", "Could")
    safety = [row for row in chk.rows(text, "spec") if row[1] == "Safety"]
    assert any("ASIL" in " ".join(row) for row in safety)
    assert any("AEC-Q100" in " ".join(row) for row in safety)
    assert chk.tags_used(text) <= chk.tags_defined(text)


@pytest.mark.parametrize(
    "path",
    [
        "docs/product-research/requirements/srs.md",
        "docs/product-research/requirements/target-spec-sheet.md",
    ],
)
def test_automotive_example_rows_pass_the_shared_validator(path):
    """The SAF and Safety example rows obey the lib's SRS and spec table rules."""
    validators = pytest.importorskip("npu_harness.validators")
    text = chk.fill(AUTOMOTIVE.read_text(encoding="utf-8"))
    issues = validators.validate_document(path, text)
    # The reference is not a whole spec sheet, so its document header is not checked.
    errors = [i.render() for i in issues if i.severity == "error" and i.rule != "spec-header"]
    assert errors == []


def test_mvp_scaled_rows_are_marked_and_listed():
    """phase1-update-1 §8: reviewers judge MVP-scaled rows against the declared scale."""
    assert "declared scale" in SPEC.skill_text and "MVP" in SPEC.skill_text
    scaled = [row[0] for row in ROWS if "MVP-scaled" in row[3]]
    assert scaled
    listed = "\n".join(chk.section(SPEC.template_text, "3. MVP scale"))
    assert all(rid in listed for rid in scaled)


def test_crypto_agility_prompt():
    """Opentitan #4: ask which algorithms are required and which may change."""
    patterns = (SPEC.folder / "references" / "area-patterns.md").read_text(encoding="utf-8")
    for text in (SPEC.skill_text, patterns):
        assert "crypto-agility" in text
    assert "FIPS 205" in patterns and "FIPS 202" in patterns


def test_readability_runtime_and_licence_map_to_sw_and_proc():
    """Croc C-5: no new area; these requirements live under SW and PROC."""
    patterns = (SPEC.folder / "references" / "area-patterns.md").read_text(encoding="utf-8")
    for word in ("readability", "flow runtime", "licence"):
        assert word in patterns, word
    assert {"REQ-PROC-003", "REQ-SW-003"} <= {row[0] for row in ROWS}


def test_configurable_ip_and_headline_figure_patterns():
    """Nvdla #19 and gemmini F-12: configuration options and headline figures get REQ rows."""
    patterns = (SPEC.folder / "references" / "area-patterns.md").read_text(encoding="utf-8")
    assert "configuration option" in patterns.lower()
    procedure = "\n".join(chk.section(SPEC.skill_text, "Procedure"))
    assert "headline" in procedure and "configurable IP" in procedure


def test_area_patterns_cover_all_areas_with_pilot_and_production():
    text = (SPEC.folder / "references" / "area-patterns.md").read_text(encoding="utf-8")
    headings = chk.level2(text)
    for area in (*AREAS, "SAF"):
        assert any(h.startswith(f"{area}:") for h in headings), area
    assert text.count("| Topic | Pilot tile | Production | Verification |") == len(AREAS) + 1
    assert chk.tags_used(text) <= chk.tags_defined(text)
