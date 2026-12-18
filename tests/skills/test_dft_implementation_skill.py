"""Conformance tests for the dft-implementation skill (phase3-contract §2, §4, §5.1, §6)."""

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
OUT = "docs/design/dft-implementation.md"
SPEC = chk.SkillSpec(
    name="dft-implementation",
    commands=("npu-eda dftcheck", f"npu-trace validate {OUT}", "npu-gate check G5"),
    checks=("dft_rules_clean", "dft_implemented", "synth_fits"),
    links=("https://openroad.readthedocs.io/", "https://github.com/AUCOHL/Fault"),
    output=OUT,
    tables=("dft_impl", "signoff"),
    template="dft-implementation.md",
    owner="dft-engineer",
    files=("references/scan-ready-rules.md",),
)
ROWS = chk.filled_rows(SPEC.template_text, "dft_impl")
PLAN = chk.s5_rows(
    chk.s5_template("dft-architecture", "dft-plan.md"),
    "| Item | Approach | Target | Blocks | Req |",
)
RULES = (SPEC.folder / "references" / "scan-ready-rules.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS + chk.DOCUMENT_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_every_s5_dft_item_of_the_example_is_covered_with_the_same_text():
    """dft_implemented: the table covers every S5 DFT row, Item text unchanged."""
    assert {row["Item"] for row in PLAN} <= {row["Item"] for row in ROWS}


def test_rows_follow_the_contract():
    for row in ROWS:
        assert row["Status"] in ("Implemented", "Deferred", "Not applicable"), row
        if row["Status"] != "Implemented":
            assert row["Note"].strip() not in ("", "—"), row
        else:
            assert row["Implementation"].strip() not in ("", "—"), row


def test_signoff_has_the_dft_engineer_covering_the_implementation():
    rows = chk.filled_rows(SPEC.template_text, "signoff")
    assert any(
        r["Role"] == "dft-engineer" and "dft-implementation" in chk.refs(r["Scope"]) for r in rows
    )


@pytest.mark.parametrize(
    "rule",
    [
        "latch",
        "combinational loop",
        "undeclared clock",
        "asynchronous reset",
        "gated clock",
        "multi-driven",
        "undriven",
    ],
)
def test_reference_explains_each_dftcheck_rule_with_a_fix(rule):
    assert rule in RULES.lower(), rule


@pytest.mark.parametrize(
    "needle",
    [
        "test_mode",
        "scan",
        "JTAG",
        "Tiny Tapeout",
        "`Deferred`",
        "`Not applicable`",
        "ATPG",
        "G7",
        "security-architect",
        "lockout",
    ],
)
def test_skill_teaches_the_scan_ready_flow(needle):
    assert needle in SPEC.skill_text, needle


@pytest.mark.parametrize(
    "rule",
    [
        "latch",
        "comb-loop",
        "undeclared-clock",
        "async-reset",
        "gated-clock",
        "undriven",
        "multi-driven",
    ],
)
def test_reference_names_the_dftcheck_rules(rule):
    assert f"`{rule}`" in RULES, rule
    assert "copy the rule name from the finding" in RULES.lower()


def test_skills_say_that_production_die_items_of_all_blocks_need_a_row_too():
    """Finding P-15: an S5 row with Blocks `all` meets every pilot block at G5."""
    for text in (SPEC.skill_text, chk.SKILLS.joinpath("dft", "SKILL.md").read_text("utf-8")):
        assert "Blocks `all`" in text
        assert "production die" in text and "`Deferred`" in text
    assert "meets every judged block" in SPEC.skill_text
    contract = chk.contract_text()
    assert "(`all` meets every block)" in contract
    assert "no ranges" in contract, "character ranges in source globs: already in §5.2"


def test_scan_insertion_example_names_only_a_module():
    """The validator wants `<module>` or `<module>.<instance>` in Implementation."""
    row = next(row for row in ROWS if row["Item"] == "Scan insertion")
    assert row["Implementation"] == "nx1_reset_sync"
    for row in ROWS:
        cell = row["Implementation"]
        assert cell == "—" or all(
            re.fullmatch(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*)?", item) for item in chk.refs(cell)
        ), row
