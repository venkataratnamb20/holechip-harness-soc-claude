"""Conformance tests for the low-power-upf skill (phase2-contract §2, §4.2, §9)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
HELPER = Path(__file__).with_name("_s5_skill_checks.py")
SCRIPT = REPO / "skills" / "low-power-upf" / "scripts" / "upf_draft.py"


def _load(name: str, path: Path):
    """Load a helper or script module once."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load("npu_s5_skill_checks", HELPER)
up = _load("npu_skill_upf_draft", SCRIPT)
OUT = chk.STAGE_DIR + "power-intent.md"
SPEC = chk.SkillSpec(
    name="low-power-upf",
    output=OUT,
    tables=("power_domain",),
    template="power-intent.md",
    commands=(
        f"npu-trace validate {OUT}",
        "python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py --check",
        "python3 ${CLAUDE_SKILL_DIR}/scripts/upf_draft.py",
        "npu-gate check G4",
    ),
    owner="rtl-designer",
)
STATES_TEMPLATE = REPO / "skills" / "power-state-spec" / "templates" / "power-states.md"


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_filled_template_passes_the_script_and_declares_every_domain():
    report = up.analyse(chk.s3.fill(SPEC.template_text))
    assert report.findings == ()
    upf = up.render_upf(report, OUT)
    assert up.declared_domains(upf) == tuple(d.name for d in report.domains)
    assert any(d.switchable for d in report.domains)
    for domain in (d for d in report.domains if d.switchable):
        assert f"set_isolation iso_{domain.name} -domain {domain.name}" in upf
        assert f"set_retention ret_{domain.name} -domain {domain.name}" in upf


def test_states_exist_in_the_power_state_template():
    known = {
        chk.s3.fill(row[0])
        for row in chk.s3.rows(STATES_TEMPLATE.read_text(encoding="utf-8"), "power_state")
    }
    for row in chk.filled_rows(SPEC, "power_domain"):
        assert set(chk.refs(row["States"])) <= known, row


def test_auto_activates_on_upf_files_and_names_ieee_1801():
    assert '"**/*.upf"' in chk.s3.frontmatter(SPEC.skill_text)["paths"]
    for needle in ("IEEE 1801", "constraints/upf/top.upf", "create_power_domain", "set_isolation"):
        assert needle in SPEC.skill_text, needle


def test_skill_covers_retention_none_and_the_pilot_die():
    text = SPEC.skill_text
    for needle in (
        "Retention `none`",
        "no `set_retention`",
        "production die",
        "constraints/upf/pilot.upf",
        "linted, not gated",
        "--out constraints/upf/pilot.upf",
        "## 4. Pilot die",
    ):
        assert needle in text, needle
    assert "## 4. Pilot die" in SPEC.template_text
