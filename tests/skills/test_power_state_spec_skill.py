"""Conformance tests for the power-state-spec skill (contract §4, §7, §9).

Besides the common checks, these pin that every non-active state has entry
and exit latencies and a wake source, that the production and pilot sets are
both present, and that the host-mapping reference covers PCIe, S0ix/LTR and
microcontroller sleep modes with sources.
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
    name="power-state-spec",
    output="docs/product-research/requirements/power-states.md",
    table="power_state",
    template="power-states.md",
    commands=(
        "npu-trace validate docs/product-research/requirements/power-states.md",
        "npu-trace matrix --write",
        "npu-gate check G2",
    ),
)
ROWS = chk.rows(SPEC.template_text, "power_state")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


@pytest.mark.parametrize("row", ROWS, ids=lambda row: row[0])
def test_non_active_states_have_latency_and_wake(row):
    state, _, power, unit, entry, exit_, wake, req = row
    assert unit in ("mW", "µW")
    assert power.split()[0].replace(".", "", 1).isdigit()
    assert all(part.strip().startswith("REQ-") for part in req.split(","))
    if not chk.fill(state).startswith(("D0-active", "Active")):
        assert entry != "—" and exit_ != "—" and wake != "—", state


def test_state_names_unique_and_both_scopes_present():
    names = [chk.fill(row[0]) for row in ROWS]
    assert len(names) == len(set(names))
    assert any("pilot" in name for name in names)
    assert any(name.startswith("D3cold") for name in names)


def test_template_has_mapping_transitions_average_power_and_dvfs():
    headings = chk.level2(SPEC.template_text)
    for title in (
        "3. Host mapping",
        "4. Transitions",
        "5. Duty-cycle average power",
        "6. DVFS operating points",
    ):
        assert title in headings


@pytest.mark.parametrize(
    "row", [r for r in ROWS if re.search(r"retain|retention", r[1], re.I)], ids=lambda r: r[0]
)
def test_retention_states_state_the_retained_size(row):
    """Opentitan finding 14: a retention state says how much memory it keeps."""
    assert re.search(r"\d+(?:\.\d+)? (?:bits|B|KB|KiB|MB|MiB) \[[SA]\d+\]", row[1]), row[1]


BUDGET_TEMPLATE = SPEC.folder.parent / "ppa-budget" / "templates" / "ppa-budget.md"


def budget_roots() -> dict[str, str]:
    """Metric to root Budget cell, read from the ppa-budget template."""
    rows = chk.rows(chk.fill(BUDGET_TEMPLATE.read_text(encoding="utf-8")), "budget")
    return {row[1]: row[2] for row in rows if row[5] == "—"}


@pytest.mark.parametrize(
    "row",
    [r for r in ROWS if "pilot" not in r[0] and not chk.fill(r[0]).startswith("D0-active")],
    ids=lambda r: r[0],
)
def test_production_latencies_come_from_the_budget_trees(row):
    """Coral round 2: entry and exit latency equal the budget's transition-latency roots."""
    state = chk.fill(row[0])
    roots = budget_roots()
    for edge, cell in (("entry", row[4]), ("exit", row[5])):
        metric = f"{state} {edge} latency (production)"
        assert metric in roots, metric
        value = re.search(r"\d+(?:\.\d+)?", cell).group(0)
        assert re.match(rf"{value}\b", roots[metric]), (metric, cell, roots[metric])
        assert "µs" in cell


def test_skill_takes_budget_as_input_and_asks_for_retention_size_and_average_power():
    inputs = "\n".join(chk.section(SPEC.skill_text, "Inputs"))
    assert "docs/product-research/requirements/ppa-budget.md" in inputs
    procedure = "\n".join(chk.section(SPEC.skill_text, "Procedure"))
    assert "retention" in procedure and "size" in procedure
    assert "always-on" in procedure and "duty cycle" in procedure


def test_reference_covers_host_styles_with_sources():
    text = (SPEC.folder / "references" / "host-power-mapping.md").read_text(encoding="utf-8")
    for word in ("D3hot", "D3cold", "L1.2", "LTR", "S0ix", "SLEEPDEEP", "rst_n"):
        assert word in text, word
    assert chk.tags_used(text) <= chk.tags_defined(text)
