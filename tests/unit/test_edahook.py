"""Tests for hooks 13 and 15 (npu_harness.edahook, dispatched by npu_harness.lint)."""

from __future__ import annotations

from npu_harness import edahook as eh
from npu_harness import lint
from npu_harness import waivers as wv
from tests.edakit import CONFIG, TOP_V, printing_stub, write
from tests.unit.test_tttile import INFO, INFO_MD


class Runner:
    """Records calls and answers with canned outputs by program name."""

    def __init__(self, outputs):
        self.outputs = outputs
        self.calls = []

    def __call__(self, argv, cwd, env, timeout):
        self.calls.append((list(argv), cwd))
        return self.outputs.get(argv[0].rsplit("/", 1)[-1])


def tools(runner, found=(), env=None):
    return lint.Tools(
        runner,
        lambda name: f"/bin/{name}" if name in found else None,
        lambda name: False,
        "python3",
        env or {},
    )


def project(tmp_path):
    root = tmp_path / "chip"
    write(root, "eda/config.toml", CONFIG)
    write(root, "pilot/tt/src/project.v", TOP_V)
    write(root, "pilot/tt/src/alu.v", "module alu; endmodule\n")
    write(root, "pilot/tt/src/defs.vh", "")
    (root / "pilot/tt/src/project.v").write_text('`include "defs.vh"\n' + TOP_V)
    return root


def test_classification():
    for rel in (
        "rtl/core/alu.sv",
        "rtl/a.v",
        "rtl/x/defs.svh",
        "pilot/tt/src/project.v",
        "pilot/tt/src/sub/x.sv",
    ):
        assert eh.is_rtl(rel), rel
    for rel in ("tb/alu/tb.sv", "rtl/notes.md", "pilot/tt/test/tb.v", "pilot/tt/src/x.svh"):
        assert not eh.is_rtl(rel), rel
    assert eh.is_tile_file("pilot/tt/info.yaml") and eh.is_tile_file("pilot/tt/docs/info.md")
    assert not eh.is_tile_file("pilot/tt/docs/other.md")
    assert lint.kind_of("pilot/tt/info.yaml") == eh.TILE
    assert lint.kind_of("rtl/a.sv") == lint.HDL


def test_rtl_lint_of_the_target_holding_the_file_with_waivers(tmp_path):
    root = project(tmp_path)
    write(
        root,
        wv.WAIVERS_PATH,
        "| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "| WAIV-001 | verilator | DECLFILENAME | pilot/tt/src/* | TT | a | b | G7 | Approved |\n",
    )
    out = (
        "%Warning-DECLFILENAME: pilot/tt/src/project.v:2:8: Filename 'project'\n"
        "%Warning-UNUSEDSIGNAL: pilot/tt/src/project.v:12:14: Signal is not used: 'w'\n"
        "%Warning-WIDTH: pilot/tt/src/alu.v:3:1: elsewhere\n"
        "%Error: pilot/tt/src/alu.v:4:1: syntax error\n"
    )
    runner = Runner({"verilator": lint.Done(1, out)})
    found = lint.lint_file(root, "pilot/tt/src/project.v", tools(runner, {"verilator"}))
    argv, cwd = runner.calls[0]
    assert cwd == root and argv[:6] == [
        "/bin/verilator",
        "--lint-only",
        "-Wall",
        "-Wno-fatal",
        "--top-module",
        "tt_um_demo",
    ]
    assert "pilot/tt/src/alu.v" in argv and "pilot/tt/src/project.v" in argv
    assert [p.render() for p in found] == [
        "pilot/tt/src/project.v: [verilator] pilot/tt/src/project.v:12: warning UNUSEDSIGNAL "
        "Signal is not used: 'w'",
        "pilot/tt/src/alu.v: [verilator] pilot/tt/src/alu.v:4: error error syntax error",
    ]


def test_an_included_header_lints_its_target(tmp_path):
    root = project(tmp_path)
    production = (
        '\n[[target]]\nname = "production"\ntop = "npu_top"\nsources = ["rtl/*.sv"]\n'
        'include_dirs = ["rtl/inc"]\n'
    )
    write(root, "eda/config.toml", CONFIG + production)
    write(root, "rtl/top.sv", '`include "defs.svh"\nmodule npu_top; endmodule\n')
    write(root, "rtl/inc/defs.svh", "")
    runner = Runner({"verilator": lint.Done(0, "")})
    assert lint.lint_file(root, "rtl/inc/defs.svh", tools(runner, {"verilator"})) == ()
    assert runner.calls[0][0][5] == "npu_top" and "-Irtl/inc" in runner.calls[0][0]


def test_a_file_no_target_holds_is_linted_alone(tmp_path):
    root = project(tmp_path)
    write(root, "rtl/extra/fifo.sv", "module fifo; endmodule\n")
    runner = Runner({"verilator": lint.Done(0, "%Warning-UNUSED: rtl/extra/fifo.sv:1:1: x\n")})
    found = lint.lint_file(root, "rtl/extra/fifo.sv", tools(runner, {"verilator"}))
    assert runner.calls[0][0] == [
        "/bin/verilator",
        "--lint-only",
        "-Wall",
        "-Wno-fatal",
        "rtl/extra/fifo.sv",
    ]
    assert len(found) == 1
    (root / "eda/config.toml").write_text("broken")
    lint.lint_file(root, "rtl/extra/fifo.sv", tools(runner, {"verilator"}))
    assert runner.calls[-1][0][-1] == "rtl/extra/fifo.sv"
    write(root, "eda/config.toml", CONFIG.replace('"pilot/tt/src/*.v"', '"pilot/tt/none/*.v"'))
    lint.lint_file(root, "rtl/extra/fifo.sv", tools(runner, {"verilator"}))
    assert runner.calls[-1][0][-1] == "rtl/extra/fifo.sv"


def test_verilator_timeouts_and_crashes(tmp_path):
    root = project(tmp_path)
    late = Runner({"verilator": lint.Done(-1, "", timed_out=True)})
    (problem,) = lint.lint_file(root, "pilot/tt/src/project.v", tools(late, {"verilator"}))
    assert "timed out after 45 s" in problem.message
    crash = Runner({"verilator": lint.Done(134, "boom\n")})
    (problem,) = lint.lint_file(root, "pilot/tt/src/project.v", tools(crash, {"verilator"}))
    assert "exited 134" in problem.message
    gone = Runner({})
    (problem,) = lint.lint_file(root, "pilot/tt/src/project.v", tools(gone, {"verilator"}))
    assert "could not start" in problem.message


def test_icarus_parse_when_verilator_is_missing(tmp_path):
    root = project(tmp_path)
    out = "pilot/tt/src/alu.v:2: syntax error\npilot/tt/src/alu.v:2: error: bad\nI give up.\n"
    runner = Runner({"iverilog": lint.Done(2, out)})
    found = lint.lint_file(root, "pilot/tt/src/alu.v", tools(runner, {"iverilog"}))
    argv = runner.calls[0][0]
    assert argv[:4] == ["/bin/iverilog", "-g2012", "-t", "null"]
    assert "-stt_um_demo" in argv and "-Ipilot/tt/src" in argv
    assert [p.message for p in found] == [
        "pilot/tt/src/alu.v:2: syntax error",
        "pilot/tt/src/alu.v:2: error: bad",
    ]
    quiet = Runner({"iverilog": lint.Done(1, "")})
    (problem,) = lint.lint_file(root, "pilot/tt/src/alu.v", tools(quiet, {"iverilog"}))
    assert problem.message == "iverilog exited 1"
    clean = Runner({"iverilog": lint.Done(0, "")})
    assert lint.lint_file(root, "pilot/tt/src/alu.v", tools(clean, {"iverilog"})) == ()


def test_tools_from_the_eda_folders_and_none_at_all(tmp_path):
    root = project(tmp_path)
    printing_stub(tmp_path / "suite" / "bin", "verilator")
    runner = Runner({"verilator": lint.Done(0, "")})
    env = {"NPU_EDA_HOME": str(tmp_path / "suite")}
    assert lint.lint_file(root, "pilot/tt/src/project.v", tools(runner, (), env)) == ()
    assert runner.calls[0][0][0] == str(tmp_path / "suite" / "bin" / "verilator")
    nothing = Runner({})
    assert lint.lint_file(root, "pilot/tt/src/project.v", tools(nothing)) == ()
    assert nothing.calls == []


def test_tile_files_get_the_rules_that_need_no_other_file(tmp_path):
    root = tmp_path / "chip"
    write(root, "pilot/tt/info.yaml", INFO.replace('author: "Ada"', 'author: ""'))
    write(root, "pilot/tt/docs/info.md", INFO_MD)
    runner = Runner({})
    found = lint.lint_file(root, "pilot/tt/info.yaml", tools(runner))
    assert [p.render() for p in found] == [
        "pilot/tt/info.yaml: [tt] Project author cannot be empty"
    ]
    assert lint.lint_file(root, "pilot/tt/docs/info.md", tools(runner)) == ()
    (root / "pilot/tt/docs/info.md").write_bytes(b"\xff")
    (problem,) = lint.lint_file(root, "pilot/tt/docs/info.md", tools(runner))
    assert problem.tool == "read"
    assert lint.lint_file(root, "pilot/tt/missing.md", tools(runner)) == ()


def test_icarus_on_a_file_no_target_holds(tmp_path):
    root = project(tmp_path)
    write(root, "rtl/lone.v", "module lone; endmodule\n")
    runner = Runner({"iverilog": lint.Done(0, "")})
    assert lint.lint_file(root, "rtl/lone.v", tools(runner, {"iverilog"})) == ()
    assert runner.calls[0][0] == ["/bin/iverilog", "-g2012", "-t", "null", "rtl/lone.v"]
