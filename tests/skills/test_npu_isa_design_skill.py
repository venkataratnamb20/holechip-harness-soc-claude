"""Conformance tests for the npu-isa-design skill (Phase 2 §4.1, §9)."""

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
OUTPUT = f"{chk.ARCH_DIR}/isa.md"
SPEC = chk.S4Skill(
    name="npu-isa-design",
    paths=(OUTPUT,),
    tables=("isa",),
    commands=(f"npu-trace validate {OUTPUT}", f"npu-trace evidence {OUTPUT}", "npu-gate check G3"),
    output=OUTPUT,
    template="isa.md",
    runs=False,
)
ARCH_SPEC = chk.SKILLS / "architecture-spec-writer" / "templates" / "architecture-spec.md"
NUMERICS = chk.SKILLS / "numerics-quantization" / "templates" / "numerics.md"


@pytest.mark.parametrize("check", chk.SKILL_CHECKS + chk.TEMPLATE_CHECKS, ids=chk.check_id)
def test_common(check):
    chk.run_checks(SPEC, check)


def test_opcodes_and_mnemonics_are_unique_and_well_formed():
    rows = chk.rows(chk.fill(SPEC.template_text), "isa")
    opcodes = [row[0] for row in rows]
    mnemonics = [row[1] for row in rows]
    assert len(set(opcodes)) == len(opcodes) and len(set(mnemonics)) == len(mnemonics)
    assert all(re.fullmatch(r"0x[0-9A-Fa-f]+", op) for op in opcodes)
    assert all(re.fullmatch(r"[A-Z][A-Z0-9_.]*", m) for m in mnemonics)


def test_every_block_is_defined_in_the_architecture_spec_template():
    blocks = {row[0] for row in chk.rows(chk.fill(ARCH_SPEC.read_text(encoding="utf-8")), "block")}
    used = {row[6] for row in chk.rows(chk.fill(SPEC.template_text), "isa")}
    assert used <= blocks, used - blocks


def test_every_numerics_op_is_a_row_of_the_numerics_template():
    from npu_harness.layout import HEADERS
    from npu_harness.tables import find_tables

    numerics = chk.fill(NUMERICS.read_text(encoding="utf-8"))
    ops = {row[0] for table in find_tables(numerics, HEADERS["numerics"]) for row in table.rows}
    named = {
        op.strip()
        for row in chk.rows(chk.fill(SPEC.template_text), "isa")
        for op in row[5].split(";")
        if op.strip() != "—"
    }
    assert named and named <= ops, named - ops


def test_skill_maps_operators_and_versions_the_contract():
    for needle in ("host fallback", "version", "Programming model", "Compiler mapping"):
        assert needle.lower() in (SPEC.skill_text + SPEC.template_text).lower(), needle


def test_functional_performance_requirements_go_in_isa_rows():
    text = SPEC.skill_text
    assert "`Must` `REQ-PERF-`" in text and "`kpis_met`" in text and "functional" in text


# ---------------------------------------------------------------- 0.7.0: operands


def test_template_operands_carry_every_parameter_of_the_template_golden_functions():
    """The filled templates and the template golden package pass ``isa_operands_complete``."""
    from types import MappingProxyType

    from npu_harness import checks

    model = chk.SKILLS / "python-golden-model" / "templates" / "model"
    files = {
        OUTPUT: chk.fill(SPEC.template_text),
        "docs/architecture-and-plan/architecture/numerics.md": chk.fill(
            NUMERICS.read_text(encoding="utf-8")
        ),
    }
    snap = checks.Snapshot(MappingProxyType(files), {})
    sources = {
        rel: (model / rel.removeprefix("model/")).read_text(encoding="utf-8")
        for rel in checks.golden_sources(files, snap.layout)
    }
    snap = checks.with_files(snap, sources)
    ok, detail = checks.isa_operands_complete(snap, ())
    assert ok, detail
    assert "5 data-transforming instructions" in detail and "11 parameters not carried" in detail
    silent = checks.with_files(snap, {OUTPUT: files[OUTPUT].replace("- NORM:", "- NORM")})
    ok, detail = checks.isa_operands_complete(silent, ())
    assert not ok and "NORM: the operands do not carry gamma_frac_bits" in detail


def test_skill_names_the_operand_rules():
    text = SPEC.skill_text
    for needle in (
        "`isa_operands_complete`",
        "## Operands not carried",
        "golden function",
        "load path",
        "width",
    ):
        assert needle in text, needle
