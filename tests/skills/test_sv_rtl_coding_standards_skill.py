"""Conformance tests for the sv-rtl-coding-standards skill (phase3-contract §2, §4, §6, §9)."""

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
OUT = "docs/design/rtl-design.md"
SPEC = chk.SkillSpec(
    name="sv-rtl-coding-standards",
    commands=("npu-eda lint", "npu-eda synth", f"npu-trace validate {OUT}", "npu-gate check G5"),
    checks=("rtl_plan_valid", "lint_clean", "synth_fits", "registers_implemented"),
    paths=("rtl/**/*.sv", "rtl/**/*.v", "pilot/tt/src/**/*.v", "pilot/tt/src/**/*.sv"),
    links=(
        "https://veripool.org/guide/",
        "https://yosyshq.readthedocs.io/",
        "https://tinytapeout.com/",
    ),
    output=OUT,
    tables=("module", "ip", "op_impl", "signoff"),
    template="rtl-design.md",
    owner="rtl-designer",
    files=("templates/mac_lane.v", "references/language-subset.md"),
)
MODULES = chk.filled_rows(SPEC.template_text, "module")
IPS = chk.filled_rows(SPEC.template_text, "ip")
OPS = chk.filled_rows(SPEC.template_text, "op_impl")
SIGNOFF = chk.filled_rows(SPEC.template_text, "signoff")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS + chk.DOCUMENT_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_module_rows_follow_the_contract():
    names = [row["Module"] for row in MODULES]
    assert len(names) == len(set(names))
    for row in MODULES:
        assert re.fullmatch(r"[A-Za-z_][A-Za-z0-9_$]*", row["Module"]), row
        no_file = row["Status"] == "Deferred" and row["File"] == "—"
        assert no_file or re.fullmatch(r"(rtl|pilot/tt/src)/[\w./-]+\.s?v", row["File"]), row
        assert row["Target"] in ("pilot", "production", "both"), row
        assert row["Status"] in ("Implemented", "Deferred"), row
        if row["Status"] == "Deferred":
            assert row["Note"].strip() not in ("", "—"), row


def test_the_template_shows_a_deferred_production_block_without_a_file():
    """Finding P-06: a production-only block is listed, with File `—` and its reason."""
    deferred = [row for row in MODULES if row["Status"] == "Deferred"]
    assert [(row["File"], row["Target"]) for row in deferred] == [("—", "production")]
    template = SPEC.template_text
    assert "Every block of the architecture's Block table needs at least one row" in template
    skill = SPEC.skill_text
    assert "`—` only in a `Deferred` row" in skill
    assert "Every block of the Block table has at least one row" in skill


def test_the_template_declares_which_numerics_ops_the_judged_target_implements():
    """A block shared with the production die: its ops are Implemented or Deferred, one by one."""
    assert "### 2.1 Operations" in SPEC.template_text, "a subsection: no section is renumbered"
    built = {row["Block"] for row in MODULES if row["Status"] == "Implemented"}
    pairs = [(row["Op"], row["Block"]) for row in OPS]
    assert len(pairs) == len(set(pairs)) >= 3
    for row in OPS:
        assert row["Target"] in ("pilot", "production", "both"), row
        assert row["Status"] in ("Implemented", "Deferred"), row
        assert row["Block"] in built, row
        if row["Status"] == "Deferred":
            assert row["Note"].strip() not in ("", "—"), row
    statuses = {(row["Block"], row["Status"]) for row in OPS}
    shared = [block for block, status in statuses if status == "Deferred"]
    assert shared and all((block, "Implemented") in statuses for block in shared), (
        "the example shows one block with an op the pilot implements and one it defers"
    )
    skill = SPEC.skill_text
    assert "`golden_compared`" in skill and "Op implementation table" in skill
    assert "exactly one row" in skill and "G5-H16" in skill


def test_one_module_per_file_named_after_it():
    """Verilator -Wall flags DECLFILENAME when a file is not named after its module."""
    for row in MODULES:
        if row["File"] != "—":
            assert Path(row["File"]).stem == row["Module"], row


def test_every_block_of_the_s5_example_has_an_implemented_module():
    subblocks = chk.s5_rows(
        chk.s5_template("microarch-spec-writer", "microarch-spec.md"),
        "| Block | Sub-block | Function | Clock | Power domain | Req |",
    )
    blocks = {row["Block"] for row in subblocks}
    implemented = {row["Block"] for row in MODULES if row["Status"] == "Implemented"}
    assert blocks <= implemented, blocks - implemented


def test_ip_rows_follow_the_contract():
    for row in IPS:
        assert re.fullmatch(r"IP-\d{3,}", row["ID"]), row
        assert row["Source"].startswith("https://") or re.fullmatch(r"\[S\d+\]", row["Source"])
        assert row["Version"].strip() not in ("", "—"), row
        if row["License"] not in chk.PERMISSIVE:
            assert re.search(r"WAIV-\d{3,}", row["Note"]), row


def test_signoff_covers_rtl_for_g5():
    """rtl_plan_valid: rtl-designer and chief-architect rows covering rtl."""
    covering = {row["Role"] for row in SIGNOFF if "rtl" in chk.refs(row["Scope"])}
    assert {"rtl-designer", "chief-architect"} <= covering


@pytest.mark.parametrize(
    "needle",
    [
        "`default_nettype none",
        "DECLFILENAME",
        "tt_um_",
        "uio_oe",
        "rst_n",
        "latch",
        "`initial`",
        "`import`",
        "Verilog-2005",
        "Icarus",
        "Verilator",
        "Yosys",
        "one module per file",
        "regmap.py --emit-sv",
        "pilot/tt/src",
        "`Deferred`",
    ],
)
def test_skill_teaches_the_open_tool_rules(needle):
    assert needle in SPEC.skill_text, needle


def test_language_subset_reference_states_what_each_tool_accepts():
    text = (SPEC.folder / "references" / "language-subset.md").read_text(encoding="utf-8")
    for needle in ("Icarus", "Verilator", "Yosys", "package", "interface", "bind", "-g2012"):
        assert needle in text, needle
    assert "https://" in text


def test_module_template_shows_the_style():
    text = (SPEC.folder / "templates" / "mac_lane.v").read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line.strip() and not line.startswith("//")]
    assert lines[0] == "`default_nettype none"
    assert lines[-1] == "`default_nettype wire"
    assert "module mac_lane" in text and "negedge rst_n" in text
    assert "SPDX-License-Identifier" in text
    assert "initial" not in text
