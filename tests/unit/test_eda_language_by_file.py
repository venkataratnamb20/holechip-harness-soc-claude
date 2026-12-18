"""Each engine reads a source file in the mode its extension needs (finding P-05).

``.sv`` and ``.svh`` files are SystemVerilog whatever the target says; a
``.v`` file is read in the target's ``language``. A module the tool reads
from a file that is not one of the target's sources is an ``npu``
``not-in-sources`` error no waiver covers.
"""

from __future__ import annotations

import json
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from npu_harness import edaconfig as ec
from npu_harness import edadft as dft
from npu_harness import edahook as eh
from npu_harness import edalint as el
from npu_harness import edasynth as sy
from npu_harness import edatools as et
from npu_harness import lint
from npu_harness import waivers as wv
from tests.edakit import CONFIG, TOP_V, make_project, stub, write
from tests.unit.test_edahook import Runner, tools

SUB_SV = """\
`default_nettype none
module sub (input logic clk, input logic [7:0] a, output logic [7:0] y);
  always_ff @(posedge clk) y <= a;
endmodule
"""
MISSING = (
    "ERROR: Module `\\sub' referenced in module `\\tt_um_demo' in cell `\\u_sub' "
    "is not part of the design.\n"
)
WAIVERS = (
    "| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |\n"
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
    "| WAIV-001 | npu | not-in-sources | pilot/tt/src/* | no | rtl-designer | "
    "chief-architect | G7 | Approved |\n"
)


def verilator(tmp_path, reads=None, out="", code=0):
    """A toolbox whose Verilator prints ``out`` and writes the files it read to ``--Mdir``."""
    body = f"""\
        if argv == ["--version"]:
            print("Verilator 5.055"); sys.exit(0)
        Path("argv.json").write_text(json.dumps(argv))
        reads = {reads!r}
        if reads is not None:
            mdir = Path(argv[argv.index("--Mdir") + 1])
            mdir.joinpath("Vtop__ver.d").write_text(
                "/dev/null " + str(mdir) + "/Vtop__ver.d  : /opt/bin/verilator_bin "
                + " ".join(reads) + " \\n"
            )
        sys.stderr.write({out!r})
        sys.exit({code})
        """
    stub(tmp_path / "tools", "verilator", body)
    return et.toolbox({"PATH": str(tmp_path / "tools")}, None)


def pilot(root: Path) -> ec.Target:
    return ec.read_config(root).targets[0]


# --------------------------------------------------------------------------
# The language of one file
# --------------------------------------------------------------------------


def test_a_file_is_read_in_the_language_of_its_extension():
    assert ec.file_language("pilot/tt/src/hostif_regs.sv", "verilog") == "systemverilog"
    assert ec.file_language("rtl/inc/defs.svh", "verilog") == "systemverilog"
    assert ec.file_language("pilot/tt/src/top.v", "verilog") == "verilog"
    assert ec.file_language("pilot/tt/src/top.v", "systemverilog") == "systemverilog"
    assert ec.file_language("rtl/inc/defs.vh", "verilog") == "verilog"


def test_verilator_reads_v_files_as_verilog_only_in_a_verilog_target():
    verilog = ec.Target("pilot", "top", ("a.v",))
    argv = el.verilator_argv("/bin/verilator", verilog, ("a.v", "b.sv"))
    assert argv[4:7] == ["--top-module", "top", "+1364-2005ext+v"]
    assert argv[-2:] == ["a.v", "b.sv"] and "--Mdir" not in argv
    sv = ec.Target("pilot", "top", ("a.v",), language="systemverilog")
    assert "+1364-2005ext+v" not in el.verilator_argv("/bin/verilator", sv, ("a.v",))
    with_deps = el.verilator_argv("/bin/verilator", sv, ("a.v",), "/tmp/m")
    assert with_deps[-4:] == ["--MMD", "--Mdir", "/tmp/m", "a.v"]


_NAMES = st.lists(
    st.tuples(st.sampled_from("abcdefgh"), st.sampled_from((".v", ".sv", ".svh"))),
    min_size=1,
    max_size=8,
    unique=True,
).map(lambda items: tuple(f"src/{stem}{suffix}" for stem, suffix in items))


@given(_NAMES, st.sampled_from(ec.LANGUAGES))
def test_yosys_reads_every_source_once_in_order_in_its_own_mode(sources, language):
    target = ec.Target("pilot", "top", ("src/*",), ("inc",), ("W=8",), language)
    commands = sy.read_commands(target, sources)
    seen = []
    for command in commands:
        words = command.split()
        assert words[0] == "read_verilog" and "-DW=8" in words and "-Iinc" in words
        files = [word for word in words[1:] if not word.startswith("-")]
        assert files
        for file in files:
            wanted = ec.file_language(file, language) == "systemverilog"
            assert ("-sv" in words) is wanted, command
        seen += files
    assert tuple(seen) == sources
    modes = ["-sv" in command.split() for command in commands]
    assert all(a != b for a, b in zip(modes, modes[1:], strict=False))


def test_yosys_scripts_read_a_mixed_target_file_by_file():
    target = ec.Target("pilot", "top", ("src/*",), ("inc dir",), ("X=1",))
    sources = ("src/top.v", "src/regs.sv", "src/alu.v", "my dir/b.v")
    script = sy.yosys_script(target, sources, "/tmp/g.json", None, None)
    assert script.splitlines()[:3] == [
        'read_verilog -DX=1 "-Iinc dir" src/top.v',
        'read_verilog -sv -DX=1 "-Iinc dir" src/regs.sv',
        'read_verilog -DX=1 "-Iinc dir" src/alu.v "my dir/b.v"',
    ]
    checked = dft.yosys_script(target, sources[:2], "/t/c.log", "/t/n.json").splitlines()
    assert checked[:3] == [
        'read_verilog -DX=1 "-Iinc dir" src/top.v',
        'read_verilog -sv -DX=1 "-Iinc dir" src/regs.sv',
        "hierarchy -check -top top",
    ]


# --------------------------------------------------------------------------
# The files Verilator read
# --------------------------------------------------------------------------


def test_files_read_come_from_the_dependency_file(tmp_path):
    root = tmp_path / "my chip"
    mdir = tmp_path / "m"
    mdir.mkdir()
    assert el.files_read(mdir, root) is None
    escaped = str(root).replace(" ", "\\ ")
    (mdir / "Vtop__ver.d").write_text(
        f"/dev/null {mdir}/Vtop__ver.d  : /opt/libexec/verilator_bin /opt/share/verilated_std.sv "
        f"pilot/tt/src/sub.sv \\\n pilot/tt/src/project.v {escaped}/rtl/alu.v "
        "pilot/tt/src/sub.sv \n"
    )
    assert el.files_read(mdir, root) == (
        "pilot/tt/src/sub.sv",
        "pilot/tt/src/project.v",
        "rtl/alu.v",
    )
    (mdir / "Vtop__ver.d").write_text("no rule here\n")
    assert el.files_read(mdir, root) == ()


def test_a_module_read_from_outside_the_sources_is_a_finding(tmp_path):
    root = make_project(tmp_path / "chip")
    write(root, "pilot/tt/src/sub.sv", SUB_SV)
    write(root, "pilot/tt/src/defs.vh", "`define W 8\n")
    write(root, "lib/pair.v", "module one; endmodule\nmodule two; endmodule\n")
    target = pilot(root)
    read = ("pilot/tt/src/project.v", "pilot/tt/src/sub.sv", "pilot/tt/src/defs.vh", "lib/pair.v")
    found = el.outside_findings(root, target, ("pilot/tt/src/project.v",), (*read, "gone.v"))
    assert [(f["tool"], f["rule"], f["severity"], f["file"], f["line"]) for f in found] == [
        ("npu", "not-in-sources", "error", "pilot/tt/src/sub.sv", 2),
        ("npu", "not-in-sources", "error", "lib/pair.v", 1),
    ]
    assert found[0]["waived_by"] is None
    assert found[0]["message"] == (
        "module sub is declared in pilot/tt/src/sub.sv, which is not one of target pilot's "
        'sources: add it to `sources` in eda/config.toml (for example "pilot/tt/src/*.sv")'
    )
    assert found[1]["message"].startswith("modules one, two are declared in lib/pair.v, which")
    assert el.outside_findings(root, target, read, read) == []


# --------------------------------------------------------------------------
# npu-eda lint
# --------------------------------------------------------------------------


def test_lint_fails_on_a_module_verilator_found_through_the_include_folder(tmp_path):
    root = make_project(tmp_path / "chip")
    write(root, "pilot/tt/src/sub.sv", SUB_SV)
    write(root, wv.WAIVERS_PATH, WAIVERS)
    box = verilator(tmp_path, reads=("pilot/tt/src/project.v", "pilot/tt/src/sub.sv"))
    outcome = el.run_lint(root, pilot(root), box)
    (finding,) = outcome.results["findings"]
    assert (finding["tool"], finding["rule"], finding["severity"]) == (
        "npu",
        "not-in-sources",
        "error",
    )
    assert finding["waived_by"] is None, "no waiver covers a file set smaller than the design"
    assert not outcome.ok and outcome.results["errors"] == 1 and outcome.results["waived"] == 0
    assert "pilot/tt/src/sub.sv" in outcome.inputs
    hint = 'add it to `sources` in eda/config.toml (for example "pilot/tt/src/*.sv")'
    assert any(hint in message for message in outcome.messages)
    argv = json.loads((root / "argv.json").read_text())
    assert "+1364-2005ext+v" in argv and "--MMD" in argv


def test_lint_passes_when_the_sv_file_is_a_source_of_a_verilog_target(tmp_path):
    config = CONFIG.replace('["pilot/tt/src/*.v"]', '["pilot/tt/src/*.v", "pilot/tt/src/*.sv"]')
    root = make_project(tmp_path / "chip", config=config)
    write(root, "pilot/tt/src/sub.sv", SUB_SV)
    box = verilator(tmp_path, reads=("pilot/tt/src/project.v", "pilot/tt/src/sub.sv"))
    outcome = el.run_lint(root, pilot(root), box)
    assert outcome.ok and outcome.results["findings"] == []
    assert outcome.params["language"] == "verilog"
    assert outcome.params["flags"] == ["--lint-only", "-Wall", "-Wno-fatal"]


def test_lint_flags_an_included_file_that_declares_a_module_even_when_verilator_fails(tmp_path):
    root = make_project(tmp_path / "chip", top='`include "sub.sv"\n' + TOP_V)
    write(root, "pilot/tt/src/sub.sv", SUB_SV)
    out = "%Error: pilot/tt/src/project.v:3:1: syntax error\n"
    outcome = el.run_lint(root, pilot(root), verilator(tmp_path, out=out, code=1))
    assert [(f["tool"], f["rule"]) for f in outcome.results["findings"]] == [
        ("verilator", "error"),
        ("npu", "not-in-sources"),
    ]
    assert outcome.inputs.count("pilot/tt/src/sub.sv") == 1


def test_lint_without_a_dependency_file_cannot_tell_what_was_read(tmp_path):
    root = make_project(tmp_path / "chip")
    outcome = el.run_lint(root, pilot(root), verilator(tmp_path, reads=None))
    (finding,) = outcome.results["findings"]
    assert (finding["tool"], finding["rule"], finding["severity"]) == (
        "verilator",
        "tool-error",
        "error",
    )
    assert "wrote no dependency file" in finding["message"] and not outcome.ok


# --------------------------------------------------------------------------
# npu-eda synth and dftcheck
# --------------------------------------------------------------------------


def yosys(tmp_path, err, code=1):
    stub(
        tmp_path / "tools",
        "yosys",
        f"""\
        if argv == ["-V"]:
            print("Yosys 0.72"); sys.exit(0)
        sys.stderr.write({err!r})
        sys.exit({code})
        """,
    )
    return et.toolbox({"PATH": str(tmp_path / "tools")}, None)


def test_a_missing_module_names_the_file_outside_the_sources(tmp_path):
    root = make_project(tmp_path / "chip")
    write(root, "pilot/tt/src/sub.sv", SUB_SV)
    write(root, "pilot/tt/info.yaml", 'project:\n  tiles: "1x1"\n')
    noise = "".join(f"Warning: w{n}\n" for n in range(30))
    box = yosys(tmp_path, noise + MISSING)
    wanted = (
        "module sub is declared in pilot/tt/src/sub.sv, which is not one of target pilot's "
        'sources: add it to `sources` in eda/config.toml (for example "pilot/tt/src/*.sv")'
    )
    synth = sy.run_synth(root, pilot(root), box)
    assert not synth.ok and wanted in synth.messages
    assert any("is not part of the design" in m for m in synth.messages)
    checked = dft.run_dftcheck(root, pilot(root), box)
    assert not checked.ok and wanted in checked.messages


def test_a_missing_module_no_project_file_declares_is_named_too(tmp_path):
    root = make_project(tmp_path / "chip")
    write(root, "pilot/tt/src/other.sv", "module other; endmodule\n")
    write(root, "pilot/tt/src/sim_build/sub.v", "module sub; endmodule\n")
    target = pilot(root)
    sources = ec.expand_sources(root, target)
    assert sy.missing_module_notes(root, target, sources, MISSING) == [
        "module sub is not declared by any source of target pilot: add its file to "
        "`sources` in eda/config.toml"
    ]
    assert sy.missing_module_notes(root, target, sources, "ERROR: syntax error\n") == []
    declared = MISSING.replace("\\sub'", "\\tt_um_demo'")
    assert sy.missing_module_notes(root, target, sources, declared) == []


# --------------------------------------------------------------------------
# Hook 13
# --------------------------------------------------------------------------


def hook_project(tmp_path):
    root = make_project(tmp_path / "chip")
    write(root, "pilot/tt/src/sub.sv", SUB_SV)
    return root


def test_hook_13_reads_v_as_verilog_and_reports_a_module_from_outside(tmp_path):
    root = hook_project(tmp_path)

    def run(argv, cwd, env, timeout):
        mdir = Path(argv[argv.index("--Mdir") + 1])
        (mdir / "Vtop__ver.d").write_text("x : pilot/tt/src/project.v pilot/tt/src/sub.sv\n")
        calls.append(list(argv))
        return lint.Done(0, "")

    calls: list[list[str]] = []
    env_tools = lint.Tools(run, lambda name: f"/bin/{name}", lambda name: False, "python3", {})
    (problem,) = lint.lint_file(root, "pilot/tt/src/project.v", env_tools)
    assert "+1364-2005ext+v" in calls[0]
    assert problem.path == "pilot/tt/src/sub.sv" and problem.tool == "npu"
    assert "error not-in-sources module sub is declared in pilot/tt/src/sub.sv" in problem.message


def test_hook_13_without_a_dependency_file_reports_only_what_the_tool_printed(tmp_path):
    root = hook_project(tmp_path)
    runner = Runner({"verilator": lint.Done(0, "")})
    assert lint.lint_file(root, "pilot/tt/src/project.v", tools(runner, {"verilator"})) == ()
    assert "--Mdir" in runner.calls[0][0]


def test_hook_13_icarus_parses_verilog_2005_unless_a_file_is_systemverilog(tmp_path):
    root = hook_project(tmp_path)
    runner = Runner({"iverilog": lint.Done(0, "")})
    lint.lint_file(root, "pilot/tt/src/project.v", tools(runner, {"iverilog"}))
    assert runner.calls[-1][0][1] == "-g2005"
    mixed = CONFIG.replace('["pilot/tt/src/*.v"]', '["pilot/tt/src/*.v", "pilot/tt/src/*.sv"]')
    write(root, "eda/config.toml", mixed)
    lint.lint_file(root, "pilot/tt/src/project.v", tools(runner, {"iverilog"}))
    assert runner.calls[-1][0][1] == "-g2012"
    write(root, "eda/config.toml", CONFIG.replace('"verilog"', '"systemverilog"'))
    lint.lint_file(root, "pilot/tt/src/project.v", tools(runner, {"iverilog"}))
    assert runner.calls[-1][0][1] == "-g2012"
    write(root, "rtl/extra/fifo.v", "module fifo; endmodule\n")
    lint.lint_file(root, "rtl/extra/fifo.v", tools(runner, {"iverilog"}))
    assert runner.calls[-1][0][1] == "-g2012", "a file no target holds keeps the wide parse"
    assert eh.icarus_generation(None, ("a.v",)) == "-g2012"
