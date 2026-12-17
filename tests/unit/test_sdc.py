"""Tests for the SDC reader (npu_harness.sdc, Phase 3 contract §6 ``sdc_valid`` and hook 14)."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from npu_harness import sdc

PILOT = """\
# Pilot tile constraints
create_clock -name core_clk -period 20.000 [get_ports clk]
create_clock -name pcie_clk -period 4.0
set_input_delay 2.0 -clock core_clk [get_ports {ui_in[*] uio_in[*]}]
set_input_delay -clock core_clk -max 1.5 [get_ports ena]
set_output_delay 2.0 -clock core_clk [get_ports {uo_out[*] uio_out[*] uio_oe[*]}]
set_false_path -from [get_ports rst_n] ;# reason: asynchronous reset, synchronised in RTL
# reason: the command FIFO is a gray-coded async FIFO
set_max_delay 4.0 -from [get_clocks pcie_clk] \\
    -to [get_clocks core_clk]
set_multicycle_path 2 -setup -from [get_pins u_mac/acc_reg*/Q] # WAIV-003
set_clock_groups -asynchronous -group {core_clk} -group {pcie_clk}
"""


def test_parse_clocks_delays_and_exceptions():
    found = sdc.parse(PILOT)
    assert found.problems == ()
    assert [(c.name, c.period, c.ports, c.line) for c in found.clocks] == [
        ("core_clk", 20.0, ("clk",), 2),
        ("pcie_clk", 4.0, (), 3),
    ]
    assert [(d.kind, d.clock, d.value, d.ports) for d in found.delays] == [
        ("input", "core_clk", 2.0, ("ui_in[*]", "uio_in[*]")),
        ("input", "core_clk", 1.5, ("ena",)),
        ("output", "core_clk", 2.0, ("uo_out[*]", "uio_out[*]", "uio_oe[*]")),
    ]
    assert [(e.command, e.line, e.reason, e.waivers) for e in found.exceptions] == [
        ("set_false_path", 7, "asynchronous reset, synchronised in RTL", ()),
        ("set_max_delay", 9, "the command FIFO is a gray-coded async FIFO", ()),
        ("set_multicycle_path", 11, "", ("WAIV-003",)),
    ]
    assert [g.line for g in found.clock_groups] == [12]
    assert [c.name for c in found.commands][:2] == ["create_clock", "create_clock"]
    assert found.commands[0].text.startswith("create_clock -name core_clk")


def test_exceptions_without_a_reason_or_waiver():
    text = (
        "set_false_path -to [get_ports uo_out[0]]\n"
        "# a comment that gives no reason\n"
        "set_max_delay 3 -to [get_ports x] ;# just a note\n"
        "\n"
        "# reason: kept for later\n"
        "\n"
        "set_multicycle_path 2 -from a\n"
    )
    found = sdc.parse(text)
    assert [(e.command, e.justified) for e in found.exceptions] == [
        ("set_false_path", False),
        ("set_max_delay", False),
        ("set_multicycle_path", False),
    ]
    assert sdc.unjustified(found) == (
        "line 1: set_false_path has no '# reason: ...' or '# WAIV-NNN' comment",
        "line 3: set_max_delay has no '# reason: ...' or '# WAIV-NNN' comment",
        "line 7: set_multicycle_path has no '# reason: ...' or '# WAIV-NNN' comment",
    )
    assert sdc.unjustified(sdc.parse(PILOT)) == ()


def test_reason_must_say_something():
    found = sdc.parse("set_false_path -from a ;# reason:\nset_false_path -from b # REASON: x\n")
    assert [e.justified for e in found.exceptions] == [False, True]


def test_clock_without_name_takes_its_port_and_problems_are_reported():
    found = sdc.parse(
        "create_clock -period 10 [get_ports clk_in]\n"
        "create_clock -name lost\n"
        "create_clock -period fast -name bad [get_ports b]\n"
        "create_clock -period 5\n"
    )
    assert [(c.name, c.period) for c in found.clocks] == [
        ("clk_in", 10.0),
        ("lost", None),
        ("bad", None),
        (None, 5.0),
    ]
    assert found.problems == (
        "line 2: create_clock lost has no numeric -period",
        "line 3: create_clock bad has no numeric -period",
        "line 4: create_clock has no -name and no source port",
    )


def test_unbalanced_brackets_are_a_problem():
    found = sdc.parse("create_clock -name c -period 1 [get_ports {clk\n")
    assert found.problems == ("line 1: unbalanced brackets or braces",)
    assert sdc.parse('set_input_delay 1 -clock c [get_ports "a b"]\n').delays[0].ports == (
        "a",
        "b",
    )


def test_semicolons_split_commands_and_hash_inside_braces_is_text():
    found = sdc.parse("create_clock -name a -period 2 ; create_clock -name {b#1} -period 3\n")
    assert [(c.name, c.line) for c in found.clocks] == [("a", 1), ("b#1", 1)]
    assert sdc.parse("   # only a comment\n\n").commands == ()


def test_delay_options_and_objects():
    found = sdc.parse(
        "set_input_delay -clock [get_clocks core_clk] -add_delay -min 0.5 [get_ports a]\n"
        "set_output_delay -reference_pin [get_pins x/CK] 1 [all_outputs]\n"
        "set_input_delay -quiet 1 b\n"
    )
    assert [(d.clock, d.value, d.ports) for d in found.delays] == [
        ("core_clk", 0.5, ("a",)),
        (None, 1.0, ("*",)),
        (None, 1.0, ("b",)),
    ]


def test_clock_problems_against_the_clock_table():
    found = sdc.parse(PILOT)
    assert sdc.clock_problems(found, {"core_clk": 50.0, "pcie_clk": 250.0}) == ()
    assert sdc.clock_problems(found, {"core_clk": 50.4, "aon_clk": 0.032}) == (
        "core_clk: -period 20 ns but the Clock table's 50.4 MHz needs 19.84 ns (±0.5 %)",
        "aon_clk (0.032 MHz) has no create_clock -name aon_clk",
    )
    # Within 0.5 %.
    assert sdc.clock_problems(found, {"core_clk": 50.2}) == ()
    assert sdc.unknown_clocks(found, {"core_clk"}) == ("pcie_clk",)


def test_port_matching():
    assert sdc.port_matches("ui_in[*]", "ui_in")
    assert sdc.port_matches("ui_in[3]", "ui_in")
    assert sdc.port_matches("ui_*", "ui_in")
    assert sdc.port_matches("*", "clk")
    assert not sdc.port_matches("uo_out", "ui_in")
    assert sdc.covered(sdc.parse(PILOT), "input") == ("ui_in[*]", "uio_in[*]", "ena")
    assert sdc.covered(sdc.parse(PILOT), "output")[0] == "uo_out[*]"
    assert sdc.clock_ports(sdc.parse(PILOT)) == ("clk",)


def test_period_ns():
    assert sdc.period_ns(50.0) == 20.0
    assert sdc.period_ns(1000.0) == 1.0


@given(
    st.from_regex(r"[a-z][a-z0-9_]{0,10}", fullmatch=True),
    st.floats(min_value=0.01, max_value=1000.0, allow_nan=False),
)
def test_a_rendered_clock_parses_back(name, mhz):
    period = sdc.period_ns(mhz)
    text = f"create_clock -name {name} -period {period:.6f} [get_ports {name}]\n"
    found = sdc.parse(text)
    assert found.problems == ()
    assert found.clocks[0].name == name and found.clocks[0].ports == (name,)
    assert sdc.clock_problems(found, {name: mhz}) == ()


@given(st.from_regex(r"[A-Za-z_][A-Za-z0-9_]{0,12}", fullmatch=True), st.integers(0, 31))
def test_an_indexed_pattern_covers_its_bus(port, bit):
    assert sdc.port_matches(f"{port}[{bit}]", port)
    assert sdc.port_matches(port, port)
    assert not sdc.port_matches(port + "x", port)


def test_quoted_words_hide_separators_and_trailing_spaces_are_ignored():
    found = sdc.parse(
        'set_false_path -comment "a;b #c" -from [get_ports x ] ;# reason: test pins\n'
    )
    assert found.exceptions[0].reason == "test pins"
    assert found.commands[0].words == ("-comment", '"a;b #c"', "-from", "[get_ports x ]")
    assert sdc.parse("create_clock -name c -period 1 [get_ports clk ]\n").clocks[0].ports == (
        "clk",
    )


def test_a_clock_without_a_period_is_reported_against_the_table():
    found = sdc.parse("create_clock -name c\n")
    assert sdc.clock_problems(found, {"c": 10.0}) == ("c: create_clock has no numeric -period",)
