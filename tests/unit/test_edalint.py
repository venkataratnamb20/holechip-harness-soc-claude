"""Tests for npu_harness.edalint: Verilator (and Verible) lint runs with waivers."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from npu_harness import edaconfig as ec
from npu_harness import edalint as el
from npu_harness import edatools as et
from npu_harness import waivers as wv
from tests.edakit import make_project, stub, write

# Captured from Verilator 5.055 (--lint-only -Wall -Wno-fatal).
VERILATOR_OUT = """\
%Warning-DECLFILENAME: pilot/tt/src/project.v:2:8: Filename 'project' does not match MODULE name: 'tt_um_demo'
    2 | module tt_um_demo (
      |        ^~~~~~~~~~
                       ... For warning description see https://verilator.org/warn/DECLFILENAME?v=5.055
                       ... Use "/* verilator lint_off DECLFILENAME */" and lint_on around source to disable this message.
%Warning-UNUSEDSIGNAL: /PROJECT/pilot/tt/src/project.v:12:14: Signal is not driven, nor used: 'w'
                     : ... note: In instance 'tt_um_demo'
%Error: pilot/tt/src/project.v:20:3: syntax error, unexpected assign, expecting ';'
%Error-PINNOTFOUND: pilot/tt/src/project.v:21:5: Pin not found: 'x'
%Warning-DEPRECATED: Option --no-trace-top is deprecated
%Error: Exiting due to 2 error(s)
- V e r i l a t i o n   R e p o r t: Verilator 5.055 devel rev v5.054-650-g33beccb5b (mod)
"""  # noqa: E501

# verible-verilog-lint output format.
VERIBLE_OUT = """\
pilot/tt/src/project.v:9:3: Explicitly define a storage type for every parameter. [Style: constraints] [explicit-parameter-storage-type]
pilot/tt/src/project.v:30:1-5: syntax error at token "endx"
not a finding line
"""  # noqa: E501


def test_parse_verilator_findings_and_locations():
    findings = el.parse_verilator(VERILATOR_OUT.replace("/PROJECT", "/root/chip"), "/root/chip")
    assert findings == [
        el.raw(
            "verilator",
            "DECLFILENAME",
            "warning",
            "pilot/tt/src/project.v",
            2,
            "Filename 'project' does not match MODULE name: 'tt_um_demo'",
        ),
        el.raw(
            "verilator",
            "UNUSEDSIGNAL",
            "warning",
            "pilot/tt/src/project.v",
            12,
            "Signal is not driven, nor used: 'w'",
        ),
        el.raw(
            "verilator",
            "error",
            "error",
            "pilot/tt/src/project.v",
            20,
            "syntax error, unexpected assign, expecting ';'",
        ),
        el.raw(
            "verilator", "PINNOTFOUND", "error", "pilot/tt/src/project.v", 21, "Pin not found: 'x'"
        ),
        el.raw("verilator", "DEPRECATED", "warning", "", 0, "Option --no-trace-top is deprecated"),
    ]


def test_parse_verilator_keeps_paths_outside_the_project():
    (finding,) = el.parse_verilator("%Warning-WIDTH: /lib/cells.v:3:1: x\n", "/root/chip")
    assert finding["file"] == "/lib/cells.v"


def test_parse_verible_findings():
    assert el.parse_verible(VERIBLE_OUT, "/root/chip") == [
        el.raw(
            "verible",
            "explicit-parameter-storage-type",
            "warning",
            "pilot/tt/src/project.v",
            9,
            "Explicitly define a storage type for every parameter. [Style: constraints]",
        ),
        el.raw(
            "verible",
            "syntax-error",
            "error",
            "pilot/tt/src/project.v",
            30,
            'syntax error at token "endx"',
        ),
    ]


def test_apply_waivers_and_counts():
    waivers = (
        wv.Waiver(
            "WAIV-001",
            "verilator",
            "DECLFILENAME",
            "pilot/tt/src/project.v",
            "r",
            "o",
            "a",
            "G7",
            "Approved",
            1,
        ),
    )
    findings = el.apply_waivers(
        el.parse_verilator(VERILATOR_OUT.replace("/PROJECT", "/x"), "/x"), waivers
    )
    assert findings[0]["waived_by"] == "WAIV-001"
    assert all(f["waived_by"] is None for f in findings[1:])
    results = el.lint_results("tt_um_demo", findings)
    assert (results["errors"], results["warnings"], results["waived"]) == (2, 2, 1)
    assert results["top"] == "tt_um_demo"
    assert [f["line"] for f in results["findings"]] == [0, 2, 12, 20, 21]
    assert set(results) == {"findings", "errors", "warnings", "waived", "top"}


def test_verilator_argv():
    target = ec.Target("pilot", "top", ("a.v",), ("inc",), ("SIM", "W=8"))
    assert el.verilator_argv("/bin/verilator", target, ("a.v", "b.v")) == [
        "/bin/verilator",
        "--lint-only",
        "-Wall",
        "-Wno-fatal",
        "--top-module",
        "top",
        "+1364-2005ext+v",
        "-Iinc",
        "-DSIM",
        "-DW=8",
        "a.v",
        "b.v",
    ]


def test_tool_failures_become_findings():
    crash = et.Completed(139, "", "Segmentation fault\nmore\n")
    (finding,) = el.failure_findings("verilator", crash, [], 60)
    assert finding["rule"] == "tool-error" and "exited 139" in finding["message"]
    assert "Segmentation fault" in finding["message"]
    late = et.Completed(-1, "", "", timed_out=True)
    (finding,) = el.failure_findings("verilator", late, [], 60)
    assert finding["rule"] == "timeout" and "60 s" in finding["message"]
    quiet = et.Completed(1, "", "")
    (finding,) = el.failure_findings("verible", quiet, [], 60)
    assert finding["message"] == "verible exited 1"
    found = [el.raw("verilator", "WIDTH", "warning", "a.v", 1, "m")]
    assert el.failure_findings("verilator", et.Completed(1, "", ""), found, 60) == []
    assert el.failure_findings("verilator", et.Completed(0, "", ""), [], 60) == []


def _box(tmp_path, verilator_out, code=0, verible_out=None, version="Verilator 5.055"):
    bin_dir = tmp_path / "tools"
    stub(
        bin_dir,
        "verilator",
        f"""\
if argv == ["--version"]:
    print({version!r}); sys.exit(0)
Path("argv.json").write_text(json.dumps(argv))
sources = [arg for arg in argv if arg.endswith((".v", ".sv"))]
mdir = Path(argv[argv.index("--Mdir") + 1])
(mdir / "Vtop__ver.d").write_text(f"{{mdir}}/Vtop__ver.d : " + " ".join(sources) + "\\n")
sys.stderr.write({verilator_out!r})
sys.exit({code})
""",
    )
    if verible_out is not None:
        stub(
            bin_dir,
            "verible-verilog-lint",
            f"print('v0.0-3946' if argv == ['--version'] else {verible_out!r}, end='')\n"
            "sys.exit(0 if argv == ['--version'] else 1)\n",
        )
    return et.toolbox({"PATH": str(bin_dir)}, None)


def test_run_lint_records_inputs_params_and_results(tmp_path):
    root = make_project(tmp_path / "chip")
    write(root, "pilot/tt/src/defs.vh", "")
    (root / "pilot/tt/src/project.v").write_text(
        '`include "defs.vh"\n' + (root / "pilot/tt/src/project.v").read_text()
    )
    write(
        root,
        wv.WAIVERS_PATH,
        "| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "| WAIV-001 | verilator | DECLFILENAME | pilot/tt/src/project.v | TT | rtl-designer | "
        "chief-architect | G7 | Approved |\n",
    )
    out = "%Warning-DECLFILENAME: pilot/tt/src/project.v:2:8: Filename 'project'\n"
    box = _box(tmp_path, out)
    target = ec.read_config(root).targets[0]
    outcome = el.run_lint(root, target, box)
    assert outcome.kind == "lint" and outcome.ok
    assert outcome.inputs == (
        "eda/config.toml",
        "pilot/tt/src/project.v",
        "pilot/tt/src/defs.vh",
        "docs/design/waivers.md",
    )
    assert outcome.params == {
        "target": "pilot",
        "tool": "verilator",
        "tool_version": "Verilator 5.055",
        "top": "tt_um_demo",
        "language": "verilog",
        "defines": [],
        "include_dirs": ["pilot/tt/src"],
        "flags": ["--lint-only", "-Wall", "-Wno-fatal"],
        "verible_version": None,
    }
    assert outcome.results["waived"] == 1 and outcome.results["findings"][0]["waived_by"]
    assert "lint: 0 errors, 0 warnings, 1 waived" in outcome.messages[-1]


def test_run_lint_with_verible_and_unwaived_findings(tmp_path):
    root = make_project(tmp_path / "chip")
    out = "%Warning-UNUSEDSIGNAL: pilot/tt/src/project.v:12:14: Signal is not used: 'w'\n"
    box = _box(tmp_path, out, verible_out=VERIBLE_OUT)
    outcome = el.run_lint(root, ec.read_config(root).targets[0], box)
    assert not outcome.ok
    assert outcome.params["verible_version"] == "v0.0-3946"
    assert {f["tool"] for f in outcome.results["findings"]} == {"verilator", "verible"}
    assert outcome.results["errors"] == 1 and outcome.results["warnings"] == 2
    assert any(
        "pilot/tt/src/project.v:12: warning [verilator UNUSEDSIGNAL]" in m for m in outcome.messages
    )


def test_run_lint_reports_a_crashed_tool(tmp_path):
    root = make_project(tmp_path / "chip")
    box = _box(tmp_path, "internal error\n", code=134)
    outcome = el.run_lint(root, ec.read_config(root).targets[0], box)
    (finding,) = outcome.results["findings"]
    assert finding["rule"] == "tool-error" and not outcome.ok


def test_run_lint_needs_verilator(tmp_path):
    root = make_project(tmp_path / "chip")
    box = et.toolbox({"PATH": str(tmp_path / "none")}, None)
    try:
        el.run_lint(root, ec.read_config(root).targets[0], box)
    except et.MissingTool as error:
        assert error.tool == "verilator"
    else:  # pragma: no cover - the assertion above must run
        raise AssertionError("MissingTool expected")


def test_run_lint_where_verilator_cannot_start(tmp_path):
    root = make_project(tmp_path / "chip")
    bin_dir = tmp_path / "tools"
    bin_dir.mkdir()
    exe = bin_dir / "verilator"
    exe.write_text("#!/nonexistent/interpreter\n")
    exe.chmod(0o755)
    outcome = el.run_lint(
        root, ec.read_config(root).targets[0], et.toolbox({"PATH": str(bin_dir)}, None)
    )
    (finding,) = outcome.results["findings"]
    assert finding["rule"] == "tool-error" and "could not start" in finding["message"]


_RULES = st.from_regex(r"[A-Z][A-Z0-9_]{1,12}", fullmatch=True)
_FILES = st.from_regex(r"[a-z][a-z0-9_/]{0,15}\.s?v", fullmatch=True)
_TEXT = st.text(
    alphabet=st.characters(blacklist_categories=("Cs", "Cc")), min_size=1, max_size=40
).filter(lambda text: text.strip() == text)


_ITEMS = st.tuples(
    st.sampled_from(["Warning", "Error"]),
    _RULES,
    _FILES,
    st.integers(1, 9999),
    st.integers(1, 200),
    _TEXT,
)


@given(st.lists(_ITEMS, max_size=6))
def test_parse_verilator_reads_back_what_it_wrote(items):
    text = "".join(
        f"%{level}-{rule}: {file}:{line}:{col}: {message}\n    {line} | code\n"
        for level, rule, file, line, col, message in items
    )
    parsed = el.parse_verilator(text, "/root")
    assert [(f["severity"], f["rule"], f["file"], f["line"], f["message"]) for f in parsed] == [
        (level.lower(), rule, file, line, message) for level, rule, file, line, _, message in items
    ]
