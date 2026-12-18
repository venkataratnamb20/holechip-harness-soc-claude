"""Tests for npu_harness.rtlfiles: the stage-3 files the G5 checks read."""

from __future__ import annotations

from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from npu_harness import rtlfiles, runs

CONFIG = """
[tools]
home = "/opt/oss-cad-suite"

[[target]]
name = "pilot"
top = "tt_um_acme_npu"
sources = ["pilot/tt/src/*.v", "rtl/common/*.sv"]
include_dirs = ["pilot/tt/src"]
defines = []
language = "verilog"
sdc = "constraints/sdc/pilot.sdc"
sim_dirs = ["pilot/tt/test"]
liberty = ""

[[target]]
name = "production"
top = "npu_top"
sources = ["rtl/**/*.sv"]
"""


def test_targets_read_the_target_tables():
    found, problems = rtlfiles.targets(CONFIG)
    assert problems == ()
    pilot = found["pilot"]
    assert pilot == rtlfiles.Target(
        name="pilot",
        top="tt_um_acme_npu",
        sources=("pilot/tt/src/*.v", "rtl/common/*.sv"),
        include_dirs=("pilot/tt/src",),
        sdc="constraints/sdc/pilot.sdc",
        sim_dirs=("pilot/tt/test",),
        language="verilog",
    )
    assert found["production"].sdc == "" and found["production"].sim_dirs == ()
    assert list(found) == ["pilot", "production"]


def test_targets_report_problems():
    """A file with any problem gives no target: the engines reject it too."""
    assert rtlfiles.targets("[[target]\n")[1][0].startswith("eda/config.toml is not valid TOML")
    none = ({}, ("eda/config.toml: needs at least one [[target]] table",))
    assert rtlfiles.targets("x = 1\n") == none
    assert rtlfiles.targets("target = 1\n") == none
    bad = """
[[target]]
top = "a"
sources = ["a.v"]
[[target]]
name = "p"
top = 3
sources = "x"
[[target]]
name = "p"
top = "b"
sources = ["../outside/*.v", "/abs/*.v"]
sim_dirs = [1]
"""
    found, problems = rtlfiles.targets(bad)
    assert found == {}
    assert problems == (
        "eda/config.toml: target 1: name is required",
        "eda/config.toml: target 2: top '3' must be a Verilog module name",
        "eda/config.toml: target 2: sources must be a non-empty list of strings",
        "eda/config.toml: target 3: sources '../outside/*.v' must stay inside the project "
        "(no '..')",
        "eda/config.toml: target 3: sources '/abs/*.v' must be project-relative, not absolute",
        "eda/config.toml: target 3: sim_dirs must be a list of strings",
        "eda/config.toml: target 3: name 'p' is used twice",
    )
    assert rtlfiles.config_problem("eda/config.toml is missing") == "eda/config.toml is missing"


@given(
    st.sampled_from(
        (
            "pilot/tt/test/sim_build/x.v",
            "sim_build/a.v",
            "pilot/tt/test/results.xml",
            "results.xml",
            "formal/host_if_prove/src/host_if.sv",
            "formal/a_b/model/design.il",
        )
    )
)
def test_work_files_are_never_design_inputs(path):
    assert rtlfiles.is_work_file(path)
    wide = rtlfiles.targets('[[target]]\nname = "w"\ntop = "t"\nsources = ["**"]\n')[0]["w"]
    assert rtlfiles.target_files(wide, [path, "rtl/a.sv"]) == ("rtl/a.sv",)


def test_design_files_are_not_work_files():
    for path in (
        "formal/host_if.sby",
        "formal/hostif/props.sv",
        "formal/a_b.sby",
        "rtl/sim_build.sv",
        "tb/results.xml.md",
    ):
        assert not rtlfiles.is_work_file(path), path


def test_target_files_match_the_globs_in_order():
    target = rtlfiles.targets(CONFIG)[0]["pilot"]
    paths = ["rtl/common/sync.sv", "pilot/tt/src/project.v", "pilot/tt/src/a.v", "docs/x.md"]
    assert rtlfiles.target_files(target, paths) == (
        "pilot/tt/src/a.v",
        "pilot/tt/src/project.v",
        "rtl/common/sync.sv",
    )
    assert rtlfiles.in_sim_dirs(target, "pilot/tt/test/test_a.py")
    assert not rtlfiles.in_sim_dirs(target, "pilot/tt/testx/test_a.py")


VERILOG = """
// module fake_in_comment (input x);
/* module also_fake (input y);
   endmodule */
`default_nettype none
module tt_um_acme_npu #(parameter W = 8) (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);
  wire unused = &{ena, 1'b0};
  host_if u_host (.clk(clk), .rst_n(rst_n));
  assign uo_out = "a // not a comment";
endmodule

module host_if (clk, rst_n, cmd);
  input clk, rst_n;
  output reg [3:0] cmd = 4'd0;
  async_fifo u_cmd_fifo ();
endmodule
"""


def test_declared_modules_skip_comments():
    assert rtlfiles.declared_modules(VERILOG) == ("tt_um_acme_npu", "host_if")
    assert rtlfiles.declared_modules("macromodule m; endmodule") == ("m",)


def test_ports_of_ansi_and_non_ansi_modules():
    assert rtlfiles.ports(VERILOG, "tt_um_acme_npu") == (
        ("input", "ui_in"),
        ("output", "uo_out"),
        ("input", "uio_in"),
        ("output", "uio_out"),
        ("output", "uio_oe"),
        ("input", "ena"),
        ("input", "clk"),
        ("input", "rst_n"),
    )
    assert rtlfiles.ports(VERILOG, "host_if") == (
        ("input", "clk"),
        ("input", "rst_n"),
        ("output", "cmd"),
    )
    assert rtlfiles.ports(VERILOG, "missing") == ()


def test_module_text_and_identifiers():
    body = rtlfiles.module_text(VERILOG, "host_if")
    assert body is not None and "u_cmd_fifo" in rtlfiles.identifiers(body)
    assert "fake_in_comment" not in rtlfiles.identifiers(VERILOG)
    assert rtlfiles.module_text(VERILOG, "nope") is None
    assert rtlfiles.module_text("module open_ended (input a);", "open_ended") is not None


def test_regs_header():
    line = (
        "// Generated by regmap.py from "
        "docs/architecture-and-plan/micro-architecture/register-map.md version 1.0 -- do not edit\n"
        "module host_if_regs;\n"
    )
    assert rtlfiles.regs_header(line) == (
        "docs/architecture-and-plan/micro-architecture/register-map.md",
        "1.0",
    )
    assert rtlfiles.regs_header("module x;\n") is None
    assert rtlfiles.regs_header("") is None


def test_design_paths_lists_what_the_g5_checks_read(tmp_path: Path):
    root = tmp_path
    files = {
        "pilot/tt/src/project.v": "module tt_um_acme_npu; endmodule\n",
        "rtl/common/sync.sv": "module sync; endmodule\n",
        "rtl/mac/mac.sv": "module mac; endmodule\n",
        "rtl/regs/gen/host_if_regs.sv": "// x\n",
        "rtl/common/sim_build/junk.sv": "",
        "pilot/tt/src/sim_build/junk.v": "",
        "constraints/sdc/pilot.sdc": "",
        "constraints/sdc/extra.sdc": "",
        "eda/config.toml": CONFIG,
        "docs/design/rtl-design.md": (
            "| Module | File | Block | Target | Status | Note |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            "| mac | rtl/mac/mac.sv | BLK-a | production | Implemented | — |\n"
            "| res | tb/results.xml | BLK-a | production | Implemented | — |\n"
            "| gone | ../escape.sv | BLK-a | production | Implemented | — |\n"
            "| later | — | BLK-b | production | Deferred | no RTL in this program |\n"
            "| never | n/a | BLK-c | production | Deferred | no RTL in this program |\n"
        ),
    }
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    record = runs.new_record("lint", "npu-eda", "1", {}, {"target": "pilot"}, True, {}, "t")
    runs.write_record(root, record)
    found = rtlfiles.design_paths(root, files)
    assert found == (
        "pilot/tt/src/project.v",
        "rtl/common/sync.sv",
        "constraints/sdc/pilot.sdc",
        "rtl/mac/mac.sv",
        "rtl/regs/gen/host_if_regs.sv",
        "constraints/sdc/extra.sdc",
        "pilot/tt/info.yaml",
        "pilot/tt/docs/info.md",
        f"eda/runs/{record.id}.json",
    )
    assert rtlfiles.design_paths(root, {}) == (
        "constraints/sdc/extra.sdc",
        "constraints/sdc/pilot.sdc",
        "rtl/regs/gen/host_if_regs.sv",
        "pilot/tt/info.yaml",
        "pilot/tt/docs/info.md",
        f"eda/runs/{record.id}.json",
    )


NAMES = st.from_regex(r"[a-z][a-z0-9_]{0,8}", fullmatch=True).filter(
    lambda name: name not in rtlfiles.KEYWORDS
)


@given(
    st.lists(
        st.tuples(st.sampled_from(("input", "output", "inout")), NAMES, st.integers(1, 16)),
        min_size=1,
        max_size=6,
        unique_by=lambda port: port[1],
    )
)
def test_rendered_port_lists_parse_back(declared):
    ansi = ",\n".join(f"  {d} wire {f'[{w - 1}:0] ' if w > 1 else ''}{n}" for d, n, w in declared)
    text = f"module top (\n{ansi}\n);\nendmodule\n"
    expected = tuple((d, n) for d, n, _ in declared)
    assert rtlfiles.ports(text, "top") == expected
    names = ", ".join(n for _, n, _ in declared)
    body = "".join(f"  {d} [{w}:0] {n};\n" for d, n, w in declared)
    old = f"module top ({names});\n{body}endmodule\n"
    assert rtlfiles.ports(old, "top") == expected
