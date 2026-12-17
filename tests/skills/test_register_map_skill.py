"""Conformance tests for the register-map skill (phase2-contract §2, §4.2, §9)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s5_skill_checks.py")
SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "register-map" / "scripts" / "regmap.py"


def _load(name: str, path: Path):
    """Load a helper or script module once."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load("npu_s5_skill_checks", HELPER)
rm = _load("npu_skill_regmap", SCRIPT)
OUT = chk.STAGE_DIR + "register-map.md"
SPEC = chk.SkillSpec(
    name="register-map",
    output=OUT,
    tables=("register", "signoff"),
    template="register-map.md",
    commands=(
        f"npu-trace validate {OUT}",
        "python3 ${CLAUDE_SKILL_DIR}/scripts/regmap.py --check",
        "python3 ${CLAUDE_SKILL_DIR}/scripts/regmap.py",
        "npu-gate check G4",
    ),
    owner="rtl-designer",
)
MICRO = chk.SkillSpec(
    "microarch-spec-writer",
    chk.STAGE_DIR + "microarch-spec.md",
    ("subblock",),
    "microarch-spec.md",
    (),
    "",
)


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_filled_template_passes_the_regmap_script_and_renders():
    report = rm.analyse(chk.s3.fill(SPEC.template_text))
    assert report.findings == ()
    files = rm.render_all(report, OUT)
    assert files and all(text.count("{") == text.count("}") for text in files.values())


def test_unfilled_template_fails_the_regmap_script():
    assert {f.rule for f in rm.analyse(SPEC.template_text).errors} == {"block"}


def test_auto_activates_on_rdl_files():
    paths = chk.s3.frontmatter(SPEC.skill_text)["paths"]
    assert '"**/*.rdl"' in paths


def test_register_blocks_exist_in_the_microarch_template():
    blocks = {row["Block"] for row in chk.filled_rows(MICRO, "subblock")}
    assert {row["Block"] for row in chk.filled_rows(SPEC, "register")} <= blocks


def test_skill_names_systemrdl_peakrdl_and_the_access_policies():
    text = SPEC.skill_text
    for needle in ("SystemRDL", "PeakRDL", "rtl/regs/", *rm.ACCESS):
        assert needle in text, needle
