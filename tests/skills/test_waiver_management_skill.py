"""Conformance tests for the waiver-management skill (phase3-contract §2, §3, §4, §6)."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s6_skill_checks.py")


def _load():
    """Load the shared Phase 3 check helper once."""
    name = "npu_s6_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()
OUT = "docs/design/waivers.md"
SPEC = chk.SkillSpec(
    name="waiver-management",
    commands=(f"npu-trace validate {OUT}", "npu-eda lint", "npu-gate check G5"),
    checks=("waivers_valid", "lint_clean", "ip_valid", "dft_rules_clean", "sdc_valid"),
    links=("https://veripool.org/guide/",),
    output=OUT,
    tables=("waiver",),
    template="waivers.md",
    owner="rtl-designer",
)
ROWS = chk.filled_rows(SPEC.template_text, "waiver")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS + chk.DOCUMENT_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_rows_follow_the_contract():
    ids = [row["ID"] for row in ROWS]
    assert len(ids) == len(set(ids)) and all(re.fullmatch(r"WAIV-\d{3,}", i) for i in ids)
    for row in ROWS:
        assert row["Tool"] in chk.WAIVER_TOOLS, row
        assert row["Rule"].strip(), row
        assert re.fullmatch(r"[\w./*{}-]+(:\d+)?", row["Location"]), row
        assert row["Owner"] in chk.ROLES and row["Approver"] in chk.ROLES, row
        assert row["Owner"] != row["Approver"], row
        assert re.fullmatch(r"G\d+|\d{4}-\d{2}-\d{2}", row["Expiry"]), row
        assert row["Status"] in ("Proposed", "Approved", "Closed"), row
        assert len(row["Reason"].split()) >= 6, row  # a reason, not a word


def test_template_shows_every_status():
    assert {row["Status"] for row in ROWS} == {"Proposed", "Approved", "Closed"}


@pytest.mark.parametrize(
    "needle",
    [
        "Only `Approved` waivers waive findings",
        "Approver differs from Owner",
        "stale",
        "expiry",
        "`npu-gate check G5`",
        "WAIV-NNN",
        "`Closed`",
        "never delete",
        "`ip`",
        "`sdc`",
        "`gate`",
    ],
)
def test_skill_states_the_waiver_rules(needle):
    assert needle in SPEC.skill_text, needle
