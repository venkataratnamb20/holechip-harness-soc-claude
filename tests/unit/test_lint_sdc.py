"""Tests for hook 14 of npu-lint: SDC files against the Clock table (Phase 3 contract §11)."""

from __future__ import annotations

from pathlib import Path

from npu_harness import lint

CLOCKS = """| Clock | Source | Frequency (MHz) | Blocks | Req |
| --- | --- | --- | --- | --- |
| core_clk | PLL | 50 | BLK-a | — |
| aon_clk | RC | 0.032 | BLK-b | — |
"""
GOOD = """create_clock -name core_clk -period 20.0 [get_ports clk]
set_false_path -from [get_ports rst_n] ;# reason: asynchronous reset
"""
SDC = "constraints/sdc/pilot.sdc"
TABLE = lint.CLOCK_RESET


def test_sdc_files_are_linted():
    assert lint.kind_of(SDC) == lint.SDC
    assert lint.kind_of("constraints/sdc/sub/x.sdc") is None
    assert lint.kind_of("other/pilot.sdc") is None


def test_a_matching_sdc_is_clean():
    assert lint.sdc_problems(SDC, GOOD, CLOCKS) == ()
    assert lint.sdc_problems(SDC, GOOD, None) == ()


def test_sdc_problems_against_the_clock_table():
    text = (
        "create_clock -name core_clk -period 25 [get_ports clk]\n"
        "create_clock -name fast_clk -period 1\n"
        "create_clock -name broken\n"
        "set_max_delay 3 -to [get_ports x]\n"
        "set_input_delay 1 -clock core_clk [get_ports {a\n"
    )
    found = [p.render() for p in lint.sdc_problems(SDC, text, CLOCKS)]
    assert found == [
        f"{SDC}: [sdc] line 3: create_clock broken has no numeric -period",
        f"{SDC}: [sdc] line 5: unbalanced brackets or braces",
        f"{SDC}: [sdc] line 4: set_max_delay has no '# reason: ...' or '# WAIV-NNN' comment",
        f"{SDC}: [sdc] create_clock fast_clk is not a clock of the Clock table of {TABLE}",
        f"{SDC}: [sdc] create_clock broken is not a clock of the Clock table of {TABLE}",
        f"{SDC}: [sdc] core_clk: -period 25 ns but the Clock table's 50 MHz needs 20 ns (±0.5 %)",
    ]
    structural = [p.message for p in lint.sdc_problems(SDC, text, None)]
    assert len(structural) == 3


def test_lint_file_reads_the_clock_table(tmp_path: Path):
    root = tmp_path
    (root / "constraints/sdc").mkdir(parents=True)
    (root / SDC).write_text("create_clock -name core_clk -period 10\n", encoding="utf-8")
    tools = lint.Tools(lambda *a: None, lambda name: None, lambda name: False, "python3", {})
    assert lint.lint_file(root, SDC, tools) == ()
    table = root / lint.CLOCK_RESET
    table.parent.mkdir(parents=True)
    table.write_text(CLOCKS, encoding="utf-8")
    found = lint.lint_file(root, SDC, tools)
    assert [p.message for p in found] == [
        "core_clk: -period 10 ns but the Clock table's 50 MHz needs 20 ns (±0.5 %)"
    ]
    assert SDC in lint.find_lintable(root)


def test_clock_rows_without_a_usable_frequency_are_not_period_checked():
    table = CLOCKS + "| odd_clk | PLL | fast | BLK-c | — |\n| zero_clk | PLL | 0 | BLK-c | — |\n"
    text = "create_clock -name odd_clk -period 3\ncreate_clock -name zero_clk -period 3\n"
    assert lint.sdc_problems(SDC, text, table) == ()
