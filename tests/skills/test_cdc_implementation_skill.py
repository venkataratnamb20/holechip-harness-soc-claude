"""Conformance tests for the cdc-implementation skill (phase3-contract §2, §4 CDC review, §6)."""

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
OUT = "docs/design/cdc-review.md"
#: Synchronizer kind -> bundled RTL template.
LIBRARY = {
    "2-flop": "cdc_sync_2ff.v",
    "pulse": "cdc_pulse_sync.v",
    "handshake": "cdc_handshake.v",
    "async-fifo": "cdc_async_fifo.v",
}
SPEC = chk.SkillSpec(
    name="cdc-implementation",
    commands=(f"npu-trace validate {OUT}", "npu-eda lint", "npu-gate check G5"),
    checks=("cdc_reviewed", "sdc_valid"),
    paths=(),
    links=("https://yosyshq.readthedocs.io/projects/sby/",),
    output=OUT,
    tables=("cdc_review", "signoff"),
    template="cdc-review.md",
    owner="rtl-designer",
    files=tuple(f"templates/{name}" for name in (*LIBRARY.values(), "cdc_reset_sync.v")),
)
ROWS = chk.filled_rows(SPEC.template_text, "cdc_review")
S5_CDC = chk.s5_rows(
    chk.s5_template("clock-reset-cdc", "clock-reset.md"),
    "| From clock | To clock | Signal | Synchronizer | Block |",
)


@pytest.mark.parametrize("check", chk.COMMON_CHECKS + chk.DOCUMENT_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_every_s5_crossing_of_the_example_is_reviewed_with_the_same_values():
    key = ("From clock", "To clock", "Signal", "Synchronizer")
    planned = {tuple(row[k] for k in key) for row in S5_CDC}
    reviewed = {tuple(row[k] for k in key) for row in ROWS}
    assert planned and planned <= reviewed, planned - reviewed


def test_rows_follow_the_contract():
    for row in ROWS:
        assert row["Synchronizer"] in chk.SYNCHRONIZERS, row
        assert row["Status"] == "Reviewed" or re.fullmatch(r"WAIV-\d{3,}", row["Status"]), row
        assert re.fullmatch(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*)?", row["Instance"]), row


def test_signoff_has_the_rtl_designer_covering_cdc():
    rows = chk.filled_rows(SPEC.template_text, "signoff")
    assert any(r["Role"] == "rtl-designer" and "cdc" in chk.refs(r["Scope"]) for r in rows)


@pytest.mark.parametrize(("kind", "template"), sorted(LIBRARY.items()))
def test_skill_maps_each_synchronizer_to_its_rtl(kind, template):
    line = next(line for line in SPEC.skill_text.splitlines() if line.startswith(f"| `{kind}` |"))
    assert f"templates/{template}" in line, line


def test_library_modules_are_named_after_their_files():
    for name in (*LIBRARY.values(), "cdc_reset_sync.v"):
        text = (SPEC.folder / "templates" / name).read_text(encoding="utf-8")
        assert re.search(rf"^module {Path(name).stem}\b", text, re.M), name
        assert text.lstrip().startswith("// SPDX-License-Identifier: Apache-2.0"), name


@pytest.mark.parametrize(
    "needle",
    [
        "gray",
        "never",
        "parallel 2-flop",
        "set_clock_groups",
        "formal",
        "`Reviewed`",
        "`<module>.<instance>`",
        "reset synchronizer",
        "No mature open-source CDC tool",
    ],
)
def test_skill_states_the_review_rules(needle):
    assert needle in SPEC.skill_text, needle
