"""Conformance tests for the design-space-exploration skill (Phase 2 §4.1, §5.3, §5.4, §9)."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s4_skill_checks.py")


def _load():
    """Load the shared S4 check helper once."""
    name = "npu_s4_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()
SPACE = f"{chk.ARCH_DIR}/design-space.md"
MODEL = f"{chk.ARCH_DIR}/performance-model.md"
PATHS = (SPACE, MODEL, "perf/arch.toml", "perf/kpis.toml")
COMMANDS = (
    "npu-perf check",
    f"npu-trace validate {SPACE} {MODEL}",
    f"npu-trace evidence {chk.ARCH_DIR}",
    "npu-gate check G3",
)
SPACE_SPEC = chk.S4Skill(
    "design-space-exploration", PATHS, ("design_point",), COMMANDS, SPACE, "design-space.md"
)
KPI_SPEC = chk.S4Skill(
    "design-space-exploration", PATHS, ("kpi",), COMMANDS, MODEL, "performance-model.md"
)
TECH_KEYS = {
    "node",
    "source",
    "area_per_mac_um2",
    "area_per_kb_sram_um2",
    "area_fixed_mm2",
    "energy_per_op_pj",
    "energy_per_byte_dram_pj",
    "static_power_mw",
    "utilization",
}
POINT_KEYS = {"id", "dataflow", "macs", "clock_mhz", "sram_kb", "dram_gbps", "precision"}


@pytest.mark.parametrize("check", chk.SKILL_CHECKS, ids=chk.check_id)
def test_skill(check):
    chk.run_checks(SPACE_SPEC, check)


@pytest.mark.parametrize("spec", [SPACE_SPEC, KPI_SPEC], ids=["design-space", "performance-model"])
@pytest.mark.parametrize("check", chk.TEMPLATE_CHECKS, ids=chk.check_id)
def test_templates(spec, check):
    chk.run_checks(spec, check)


def test_arch_template_matches_contract():
    data = chk.load_toml("design-space-exploration", "arch.toml")
    assert set(data["tech"]) == TECH_KEYS
    assert {"metric", "workload", "goal", "constraint"} == set(data["objective"])
    for point in data["point"]:
        assert POINT_KEYS <= set(point) <= POINT_KEYS | {"ops_per_mac"}
    for constraint in data["objective"]["constraint"]:
        assert {"metric", "op", "value"} <= set(constraint)
    text = (SPACE_SPEC.folder / "templates" / "arch.toml").read_text(encoding="utf-8")
    for key in ("[sweep]", "dataflow = [", "macs = [", "dram_gbps = ["):
        assert key in text, key


def test_kpis_template_matches_contract():
    data = chk.load_toml("design-space-exploration", "kpis.toml")
    assert re.fullmatch(r"DP-\d{2,}", data["point"])
    for kpi in data["kpi"]:
        assert {"id", "name", "req", "metric", "target", "unit"} <= set(kpi)
        assert re.fullmatch(r"(>=|<=) \d+(\.\d+)?", kpi["target"]), kpi["target"]


def _points():
    return {row[0]: row for row in chk.rows(chk.fill(SPACE_SPEC.template_text), "design_point")}


def test_design_points_follow_the_contract_formulas():
    data = chk.load_toml("design-space-exploration", "arch.toml")
    tech = data["tech"]
    table = _points()
    assert set(table) == {p["id"] for p in data["point"]}
    for point in data["point"]:
        row = table[point["id"]]
        peak = point["macs"] * point.get("ops_per_mac", 2) * point["clock_mhz"] / 1e6
        area = (
            point["macs"] * tech["area_per_mac_um2"]
            + point["sram_kb"] * tech["area_per_kb_sram_um2"]
        ) / 1e6 + tech["area_fixed_mm2"]
        assert float(row[7]) == pytest.approx(peak, rel=0.01)
        assert float(row[8]) == pytest.approx(area, rel=0.01)
        assert int(row[2]) == point["macs"] and float(row[5]) == point["dram_gbps"]


def test_one_selected_point_of_at_least_three_and_kpis_use_it():
    table = _points()
    assert len(table) >= 3
    selected = [pid for pid, row in table.items() if row[10] == "Yes"]
    assert len(selected) == 1
    assert {row[10] for row in table.values()} <= {"Yes", "No"}
    assert chk.load_toml("design-space-exploration", "kpis.toml")["point"] == selected[0]


def test_kpi_margins_and_verdicts():
    rows = chk.rows(chk.fill(KPI_SPEC.template_text), "kpi")
    for row in rows:
        op, target = row[5].split()
        model, margin = float(row[6]), float(row[8])
        expected = (
            (model / float(target) - 1) * 100 if op == ">=" else (1 - model / float(target)) * 100
        )
        assert margin == pytest.approx(expected, abs=0.5), row
        assert row[9] == ("Pass" if margin >= 0 else "Fail")
    assert {"prefill", "decode"} <= {row[4] for row in rows}


def test_kpi_table_targets_equal_kpis_toml():
    toml = {k["id"]: k for k in chk.load_toml("design-space-exploration", "kpis.toml")["kpi"]}
    rows = chk.rows(chk.fill(KPI_SPEC.template_text), "kpi")
    assert {row[0] for row in rows} == set(toml)
    for row in rows:
        assert row[5] == toml[row[0]]["target"] and row[2] == toml[row[0]]["req"]


POINT_OVERRIDES = (
    "utilization",
    "area_per_mac_um2",
    "area_per_kb_sram_um2",
    "area_fixed_mm2",
    "extra_area_mm2",
    "energy_per_op_pj",
    "energy_per_byte_dram_pj",
    "static_power_mw",
    "weight_bits",
    "kv_bits",
)


def test_skill_describes_the_pilot_point_and_point_overrides():
    text = SPACE_SPEC.skill_text
    for needle in (
        "`Pilot`",
        "at most one",
        "perf/arch-pilot.toml",
        "perf/kpis-pilot.toml",
        "pilot-scope",
        "fractional",
        "4.5",
        *(f"`{key}`" for key in POINT_OVERRIDES),
    ):
        assert needle in text, needle


def test_skill_describes_exact_targets_and_kpi_numerics_isa_coverage():
    text = SPACE_SPEC.skill_text
    for needle in ("`= 16`", "0.5 %", "exempt", "Numerics", "ISA", "bit-exact", "contrived"):
        assert needle in text, needle


def test_skill_describes_phase_selectors_and_engines_without_area():
    """Round 2 defects R2-2 and R2-3: mode engines state 0 area; selectors may name a phase."""
    text = SPACE_SPEC.skill_text
    for needle in (
        "`WL-01:decode`",
        "`WL-01:prefill:FFN`",
        "prefill stays on the main array",
        "`area_per_mac_um2 = 0`",
        "token area",
    ):
        assert needle in text, needle


def test_skill_has_a_model_limitations_subsection():
    text = SPACE_SPEC.skill_text
    limits = text.split("### Model limitations", 1)[1].split("\n## ", 1)[0]
    for needle in (
        "roofline",
        "SRAM",
        "one compute engine",
        "average",
        "duty cycle",
        "latency",
        "npu-perf import --tool",
        "--input",
        "utilization",
        # Round 2 known limits (contract §5.3): base-rate roofline and peak,
        # no overlap with independent masters, one static power, byte staleness.
        "`peak_tops`",
        "cannot be a KPI",
        "independent masters",
        "One static power per point",
        "comment or whitespace",
    ):
        assert needle in limits, needle


def test_arch_template_comments_document_every_point_override():
    text = (SPACE_SPEC.folder / "templates" / "arch.toml").read_text(encoding="utf-8")
    comments = "\n".join(line for line in text.splitlines() if line.lstrip().startswith("#"))
    for key in POINT_OVERRIDES:
        assert f"# {key} = " in comments, key
    assert "perf/arch-pilot.toml" in comments and "Pilot" in comments
    assert "4.5" in comments


def test_kpis_template_comments_document_exact_targets_and_the_pilot_file():
    text = (SPACE_SPEC.folder / "templates" / "kpis.toml").read_text(encoding="utf-8")
    comments = "\n".join(line for line in text.splitlines() if line.lstrip().startswith("#"))
    assert '# target = "= 16"' in comments
    assert "perf/kpis-pilot.toml" in comments and "Numerics" in comments


def test_skill_names_sweep_kpi_import_and_tools():
    for needle in (
        "npu-perf sweep",
        "npu-perf kpi",
        "npu-perf import",
        "mcp__plugin_npu_perfmodel__kpi",
        "Timeloop",
        "SCALE-Sim",
        "LLMCompass",
        "ONNXim",
        "ZigZag",
        "kpi_margin_pct",
    ):
        assert needle in SPACE_SPEC.skill_text, needle
