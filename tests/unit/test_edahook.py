"""Tests for hooks 13 and 15 (npu_harness.edahook, dispatched by npu_harness.lint)."""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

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


# --------------------------------------------------------------------------
# Several files in one invocation: each target is linted once
# --------------------------------------------------------------------------

PRODUCTION = (
    '\n[[target]]\nname = "production"\ntop = "npu_top"\nsources = ["rtl/*.sv"]\n'
    'include_dirs = ["rtl/inc"]\n'
)
PILOT_FILES = ("pilot/tt/src/alu.v", "pilot/tt/src/project.v")
PRODUCTION_FILES = ("rtl/core.sv", "rtl/inc/defs.svh", "rtl/top.sv")
LONERS = ("rtl/extra/fifo.sv", "rtl/extra/sync.sv")
RTL_FILES = (*PILOT_FILES, *PRODUCTION_FILES, *LONERS)


def two_targets(tmp_path):
    """A project with a pilot and a production target and two files no target holds."""
    root = project(tmp_path)
    write(root, "eda/config.toml", CONFIG + PRODUCTION)
    write(root, "rtl/top.sv", '`include "defs.svh"\nmodule npu_top; endmodule\n')
    write(root, "rtl/core.sv", "module core; endmodule\n")
    write(root, "rtl/inc/defs.svh", "")
    for rel in LONERS:
        write(root, rel, "module m; endmodule\n")
    return root


class ByTarget:
    """A fake Verilator: replays the lines of ``out`` about the files of its command line.

    A file counts when it is an argument or lies in an ``-I`` include folder.
    """

    def __init__(self, out):
        self.out = out
        self.calls = []

    def __call__(self, argv, cwd, env, timeout):
        self.calls.append(list(argv))
        named = {arg for arg in argv if "/" in arg and not arg.startswith("-")}
        folders = {arg[2:] for arg in argv if arg.startswith("-I")}
        files = {line: line.split(": ", 1)[1].split(":")[0] for line in self.out.splitlines()}
        lines = [
            line
            for line, file in files.items()
            if file in named or file.rsplit("/", 1)[0] in folders
        ]
        return lint.Done(1 if lines else 0, "\n".join(lines))


def test_several_files_of_one_target_run_verilator_once(tmp_path):
    root = project(tmp_path)
    write(root, "pilot/tt/src/mul.v", "module mul; endmodule\n")
    write(
        root,
        wv.WAIVERS_PATH,
        "| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "| WAIV-001 | verilator | DECLFILENAME | pilot/tt/src/* | TT | a | b | G7 | Approved |\n",
    )
    out = (
        "%Warning-DECLFILENAME: pilot/tt/src/project.v:2:8: Filename 'project'\n"
        "%Warning-WIDTH: pilot/tt/src/alu.v:3:1: narrow\n"
        "%Warning-UNUSEDSIGNAL: pilot/tt/src/project.v:12:14: Signal is not used: 'w'\n"
        "%Warning-WIDTH: pilot/tt/src/mul.v:1:1: not asked for\n"
        "%Error: pilot/tt/src/mul.v:4:1: syntax error\n"
        "%Error: Exiting due to 1 error(s)\n"
    )
    runner = Runner({"verilator": lint.Done(1, out)})
    rels = ["pilot/tt/src/project.v", "pilot/tt/src/alu.v"]
    found = lint.lint_files(root, rels, tools(runner, {"verilator"}))
    assert len(runner.calls) == 1
    argv, cwd = runner.calls[0]
    assert cwd == root and argv[:6] == [
        "/bin/verilator",
        "--lint-only",
        "-Wall",
        "-Wno-fatal",
        "--top-module",
        "tt_um_demo",
    ]
    assert [p.render() for p in found] == [
        "pilot/tt/src/project.v: [verilator] pilot/tt/src/project.v:12: warning UNUSEDSIGNAL "
        "Signal is not used: 'w'",
        "pilot/tt/src/mul.v: [verilator] pilot/tt/src/mul.v:4: error error syntax error",
        "pilot/tt/src/alu.v: [verilator] pilot/tt/src/alu.v:3: warning WIDTH narrow",
    ]


def test_each_target_and_each_unheld_file_gets_one_run_in_the_order_asked(tmp_path):
    root = two_targets(tmp_path)
    write(root, "rtl/regs/a.rdl", "regfile a { };\n")
    out = "\n".join(f"%Warning-W: {rel}:1:1: in {rel}" for rel in RTL_FILES)
    runner = ByTarget(out)
    asked = [
        "rtl/top.sv",
        "pilot/tt/src/project.v",
        "rtl/extra/fifo.sv",
        "rtl/regs/a.rdl",
        "rtl/inc/defs.svh",
        "pilot/tt/src/alu.v",
        "rtl/extra/sync.sv",
        "rtl/top.sv",  # asked twice: linted once
        "rtl/gone.sv",  # not on disk: skipped, as lint_file does
        "docs/notes.md",
    ]
    found = lint.lint_files(root, asked, tools(runner, {"verilator"}))
    tops = [argv[5] if argv[4] == "--top-module" else argv[-1] for argv in runner.calls]
    assert tops == ["npu_top", "tt_um_demo", "rtl/extra/fifo.sv", "rtl/extra/sync.sv"]
    assert [(p.path, p.tool) for p in found] == [
        ("rtl/top.sv", "verilator"),
        ("pilot/tt/src/project.v", "verilator"),
        ("rtl/extra/fifo.sv", "verilator"),
        ("rtl/regs/a.rdl", "rdl"),
        ("rtl/inc/defs.svh", "verilator"),
        ("pilot/tt/src/alu.v", "verilator"),
        ("rtl/extra/sync.sv", "verilator"),
    ]


def test_a_failed_run_of_a_shared_target_is_one_problem(tmp_path):
    root = project(tmp_path)
    rels = list(PILOT_FILES)
    late = Runner({"verilator": lint.Done(-1, "", timed_out=True)})
    (problem,) = lint.lint_files(root, rels, tools(late, {"verilator"}))
    assert problem.path == rels[0] and "timed out after 45 s" in problem.message
    crash = Runner({"verilator": lint.Done(134, "boom\n")})
    (problem,) = lint.lint_files(root, rels, tools(crash, {"verilator"}))
    assert problem.path == rels[0] and "exited 134" in problem.message
    gone = Runner({})
    (problem,) = lint.lint_files(root, rels, tools(gone, {"verilator"}))
    assert problem.path == rels[0] and "could not start" in problem.message
    assert [len(r.calls) for r in (late, crash, gone)] == [1, 1, 1]


def test_icarus_parses_a_shared_target_once(tmp_path):
    root = project(tmp_path)
    rels = list(PILOT_FILES)
    out = "pilot/tt/src/alu.v:2: syntax error\npilot/tt/src/defs.vh:1: error: bad\nI give up.\n"
    runner = Runner({"iverilog": lint.Done(2, out)})
    found = lint.lint_files(root, rels, tools(runner, {"iverilog"}))
    assert len(runner.calls) == 1
    assert [(p.path, p.message) for p in found] == [
        ("pilot/tt/src/alu.v", "pilot/tt/src/alu.v:2: syntax error"),
        ("pilot/tt/src/defs.vh", "pilot/tt/src/defs.vh:1: error: bad"),
    ]
    quiet = Runner({"iverilog": lint.Done(1, "")})
    (problem,) = lint.lint_files(root, rels, tools(quiet, {"iverilog"}))
    assert (problem.path, problem.message) == (rels[0], "iverilog exited 1")
    assert len(quiet.calls) == 1
    nothing = Runner({})
    assert lint.lint_files(root, rels, tools(nothing)) == ()
    assert nothing.calls == []


@pytest.mark.parametrize(
    "config",
    [
        "broken",
        CONFIG.replace('"pilot/tt/src/*.v"', '"pilot/tt/none/*.v"') + PRODUCTION,
        CONFIG + PRODUCTION,
    ],
    ids=["unreadable", "a-pattern-matches-nothing", "two-targets"],
)
def test_shared_lookup_finds_the_holder_the_single_file_lookup_finds(tmp_path, config):
    """One read of the configuration places every file as ``holder`` places it alone."""
    root = two_targets(tmp_path)
    (root / "eda/config.toml").write_text(config)
    assert eh.holders(root, RTL_FILES) == {rel: eh.holder(root, rel) for rel in RTL_FILES}


def test_no_rtl_and_one_rtl_file_take_the_single_file_path(tmp_path, monkeypatch):
    root = two_targets(tmp_path)
    monkeypatch.setattr(eh, "lint_rtl_files", lambda *a: pytest.fail("shared path used"))
    runner = ByTarget("%Warning-W: rtl/top.sv:1:1: x\n%Error: rtl/core.sv:2:1: y")
    found = lint.lint_files(root, ["rtl/top.sv", "docs/notes.md"], tools(runner, {"verilator"}))
    assert found == lint.lint_file(root, "rtl/top.sv", tools(runner, {"verilator"}))
    assert len(found) == 2 and len(runner.calls) == 2
    assert lint.lint_files(root, [], tools(runner, {"verilator"})) == ()


@pytest.fixture(scope="module")
def shared_project(tmp_path_factory):
    return two_targets(tmp_path_factory.mktemp("shared"))


_FINDINGS = st.lists(
    st.tuples(
        st.sampled_from(["Warning-WIDTH", "Warning-UNUSED", "Error"]),
        st.sampled_from(RTL_FILES),
        st.integers(min_value=1, max_value=9),
    ),
    max_size=8,
    unique=True,
)


@settings(max_examples=60, deadline=None)
@given(st.lists(st.sampled_from(RTL_FILES), min_size=1, unique=True), _FINDINGS)
def test_shared_lint_reports_what_the_single_file_lint_reports_with_one_run_per_target(
    shared_project, rels, findings
):
    """Property: same problems as file-by-file linting, each once, one run per target."""
    out = "\n".join(f"%{level}: {file}:{line}:1: m{line}" for level, file, line in findings)
    shared, single = ByTarget(out), ByTarget(out)
    found = lint.lint_files(shared_project, rels, tools(shared, {"verilator"}))
    one_by_one = [
        p for rel in rels for p in lint.lint_file(shared_project, rel, tools(single, {"verilator"}))
    ]
    assert set(found) == set(one_by_one)
    assert len(found) == len(set(found))
    held = {eh.holder(shared_project, rel)[0] for rel in rels}
    targets = {target.name for target in held if target is not None}
    assert len(shared.calls) == len(targets) + len([rel for rel in rels if rel in LONERS])
    assert len(single.calls) == len(rels)
    own = [p for p in found if p.path in rels]
    assert [p.path for p in own] == sorted((p.path for p in own), key=rels.index)
