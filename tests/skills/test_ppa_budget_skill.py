"""Conformance tests for the ppa-budget skill (contract §4, §7, §9).

Besides the common checks, these pin that the skill names its roll-up
script, that the template has pilot and production trees for every quantity,
and that every Req in the budget template exists in the SRS template.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s3_skill_checks.py")
REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "skills" / "ppa-budget" / "scripts" / "budget_rollup.py"
SRS_TEMPLATE = REPO / "skills" / "system-requirements-spec" / "templates" / "srs.md"


def _load(name: str, path: Path):
    """Load a module from a file once."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load("npu_s3_skill_checks", HELPER)
br = _load("npu_skill_budget_rollup_skill", SCRIPT)
OUTPUT = "docs/product-research/requirements/ppa-budget.md"
SPEC = chk.SkillSpec(
    name="ppa-budget",
    output=OUTPUT,
    table="budget",
    template="ppa-budget.md",
    commands=(
        f'python3 "${{CLAUDE_SKILL_DIR}}/scripts/budget_rollup.py" {OUTPUT}',
        f"npu-trace validate {OUTPUT}",
        "npu-trace matrix --write",
        "npu-gate check G2",
    ),
)


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_template_budgets_close_against_srs_template_strictly():
    known = br.read_req_ids(SRS_TEMPLATE.read_text(encoding="utf-8"))
    report = br.analyse(SPEC.template_text, known_reqs=known, strict=True)
    assert report.findings == ()


def test_template_has_pilot_and_production_trees():
    metrics = {row.metric for row in br.analyse(SPEC.template_text).rows}
    assert all(m.endswith(("(pilot)", "(production)")) for m in metrics)
    quantities = {m.rsplit(" (", 1)[0] for m in metrics}
    assert {"Power", "Area"} <= quantities
    for quantity in ("Power", "Area"):
        assert f"{quantity} (pilot)" in metrics and f"{quantity} (production)" in metrics


def test_skill_explains_checker_rules_and_additive_metrics():
    text = SPEC.skill_text
    rules = ("rollup", "margin", "duplicate", "parent", "root", "unit", "cycle", "req", "tag")
    for rule in (*rules, "metric"):
        assert f"`{rule}`" in text
    assert "--strict" in text and "--srs" in text
    assert "do not add" in text


def test_skill_describes_g2_budget_valid_correctly():
    """Audit L12: G2's budget_valid does run the roll-up."""
    quality = "\n".join(chk.section(SPEC.skill_text, "Quality checks"))
    assert "`budget_valid`" in quality
    assert "does not run the roll-up" not in SPEC.skill_text


def test_production_and_pilot_trees_are_conditional():
    """V-14 and C-3: no forced production tree for IP; no pilot tree without a pilot."""
    text = SPEC.skill_text
    assert "`business_model`" in text and "`pilot`" in text
    assert "optional" in text


def test_skill_asks_for_pdk_anchors_as_of_the_concept_date():
    """C-3: anchor SRAM, IO and logic density in cited PDK data."""
    procedure = "\n".join(chk.section(SPEC.skill_text, "Procedure"))
    for word in ("SRAM macro", "IO cell", "standard-cell density", "`as_of`", "kGE"):
        assert word in procedure, word
    assert "4. Technology anchors" in chk.level2(SPEC.template_text)


def test_template_has_transition_latency_trees():
    """Coral round 2: power-states.md reads entry and exit latencies from the budget."""
    metrics = {row.metric for row in br.analyse(SPEC.template_text).rows}
    for state in ("D0-idle", "D3hot-retention", "D3cold-off"):
        for edge in ("entry", "exit"):
            assert f"{state} {edge} latency (production)" in metrics, (state, edge)
    text = SPEC.skill_text
    assert "Transition latency" in text and "wake path" in text


def test_tile_fit_steps_follow_the_state():
    """phase1-update-1 §7: fixed tile area is the pilot root; estimate mode suggests tiles."""
    procedure = "\n".join(chk.section(SPEC.skill_text, "Procedure"))
    for word in ("`tile`", "fixed", "estimate", "slots", "ADR", "pdk-anchors.md", "`budget_valid`"):
        assert word in procedure, word


def test_pilot_area_root_equals_the_fixed_tile_area():
    """The template's pilot area root equals the tile area its tile-fit note states."""
    pilot = "\n".join(chk.section(SPEC.template_text, "2. Pilot tile budgets"))
    number = r"(\d+(?:\.\d+)?)"
    width, height, area = re.search(rf"{number} × {number} µm = {number} µm²", pilot).groups()
    assert abs(float(width) * float(height) - float(area)) < 0.01
    roots = [r for r in br.analyse(SPEC.template_text).rows if r.metric == "Area (pilot)"]
    root = next(r for r in roots if r.parent is None)
    assert root.budget == float(area)


def test_roots_cite_the_req_and_relist_the_source():
    """F-18: tags are file-local, so the budget re-lists its sources."""
    assert "same tag" not in SPEC.skill_text
    assert "re-list" in SPEC.skill_text
