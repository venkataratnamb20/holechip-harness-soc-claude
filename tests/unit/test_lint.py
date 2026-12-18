"""Tests for npu_harness.lint: hooks 7, 8 and 10 (Phase 2 contract section 11)."""

from __future__ import annotations

import sys
import tempfile
import types
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from npu_harness import lint, rtlfiles

INTENT = "docs/architecture-and-plan/micro-architecture/power-intent.md"
HEADER = (
    "| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |"
)


def intent(*rows: str) -> str:
    return "\n".join(["# Power intent", "", HEADER, "| " + " | ".join(["---"] * 9) + " |", *rows])


AON = "| PD_AON | VDD | 1.8 | D0, D3 | No | — | — | BLK-ctrl | REQ-PWR-001 |"
MAC = "| PD_MAC | VDD_SW | 1.8 | D0 | Yes | clamp 0 | ret_regs | BLK-mac | REQ-PWR-002 |"


class Recorder:
    """A fake runner: records calls and replays canned results by program name."""

    def __init__(self, results: dict[str, lint.Done | None] | None = None) -> None:
        self.calls: list[tuple[tuple[str, ...], Path | None, dict[str, str], float]] = []
        self.results = results or {}

    def __call__(self, argv, cwd, env, timeout):
        self.calls.append((tuple(argv), cwd, dict(env), timeout))
        key = Path(argv[0]).name if argv[0] != sys.executable else "python"
        return self.results.get(key, lint.Done(0, ""))


def tools(runner=None, found=(), modules=(), env=None) -> lint.Tools:
    return lint.Tools(
        run=runner or Recorder(),
        which=lambda name: f"/usr/bin/{name}" if name in found else None,
        has_module=lambda name: name in modules,
        python=sys.executable,
        env=env or {"PATH": "/usr/bin", "PYTHONPATH": "/extra"},
    )


# --------------------------------------------------------------------------
# Classification
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("rel", "kind"),
    [
        ("rtl/top.sv", lint.HDL),
        ("rtl/pkg.svh", lint.HDL),
        ("rtl/old.v", lint.HDL),
        ("model/npu_golden/softmax.py", lint.GOLDEN),
        ("model/tests/test_softmax.py", lint.GOLDEN),
        ("constraints/upf/top.upf", lint.UPF),
        ("rtl/regs/ctrl.rdl", lint.RDL),
        ("perf/arch.toml", lint.PERF),
        ("perf/runs/RUN-0123456789.json", None),
        ("perf/sub/arch.toml", lint.PERF),
        ("perf/model-pilot.toml", lint.PERF),
        ("perf/runs/old.toml", None),
        ("docs/perf/arch.toml", None),
        ("scripts/tool.py", None),
        ("docs/notes.md", None),
        ("model/README.md", None),
    ],
)
def test_kind_of(rel, kind):
    assert lint.kind_of(rel) == kind


# --------------------------------------------------------------------------
# UPF (hook 10)
# --------------------------------------------------------------------------

UPF_OK = """# top power intent
create_power_domain PD_AON -include_scope
create_power_domain PD_MAC \\
    -elements {u_mac}
set_isolation iso_mac -domain PD_MAC -clamp_value 0
set_retention ret_mac -domain PD_MAC
"""


def test_upf_domains_join_continuations_and_skip_comments():
    text = UPF_OK + "# create_power_domain PD_GHOST\n"
    assert lint.upf_domains(text) == ("PD_AON", "PD_MAC")


def test_upf_matching_the_power_intent_is_clean():
    assert lint.upf_problems("constraints/upf/top.upf", UPF_OK, intent(AON, MAC)) == ()


def test_upf_without_power_intent_only_checks_duplicates():
    text = "create_power_domain PD_A\ncreate_power_domain PD_A\n"
    found = lint.upf_problems("x.upf", text, None)
    assert [p.message for p in found] == ["power domain PD_A is created more than once"]
    assert lint.upf_problems("x.upf", UPF_OK, None) == ()


def test_upf_reports_missing_extra_and_switchable_gaps():
    text = "create_power_domain PD_MAC\ncreate_power_domain PD_EXTRA\n"
    messages = [p.message for p in lint.upf_problems("t.upf", text, intent(AON, MAC))]
    assert messages == [
        f"power domain PD_AON of {INTENT} has no create_power_domain",
        f"create_power_domain PD_EXTRA is not in the Power-domain table of {INTENT}",
        "switchable power domain PD_MAC has no set_isolation -domain PD_MAC",
        "switchable power domain PD_MAC has no set_retention -domain PD_MAC",
    ]
    assert {p.tool for p in lint.upf_problems("t.upf", text, intent(AON, MAC))} == {"upf"}


def test_upf_with_an_intent_file_without_a_table_skips_the_cross_check():
    assert lint.upf_problems("t.upf", "create_power_domain PD_X\n", "# no table\n") == ()


def test_a_switchable_domain_that_retains_nothing_needs_no_retention():
    none = MAC.replace("| ret_regs |", "| none (state reloaded) |")
    text = UPF_OK.replace("set_retention ret_mac -domain PD_MAC\n", "")
    assert lint.upf_problems("constraints/upf/top.upf", text, intent(AON, none)) == ()
    no_iso = text.replace("set_isolation iso_mac -domain PD_MAC -clamp_value 0\n", "")
    assert [p.message for p in lint.upf_problems("t.upf", no_iso, intent(AON, none))] == [
        "switchable power domain PD_MAC has no set_isolation -domain PD_MAC"
    ]


def test_upf_commands_must_name_created_domains():
    text = UPF_OK + "set_isolation iso_x -domain PD_GHOST -clamp_value 0\n"
    expected = ["set_isolation names power domain PD_GHOST, which this file does not create"]
    assert [p.message for p in lint.upf_problems("x.upf", text, None)] == expected
    found = lint.upf_problems("constraints/upf/top.upf", text, intent(AON, MAC))
    assert [p.message for p in found] == expected


def test_the_pilot_upf_is_checked_on_its_own(tmp_path):
    make(tmp_path, INTENT, intent(AON, MAC))
    pilot = "create_power_domain PD_PILOT\ncreate_power_domain PD_PILOT\n"
    make(tmp_path, lint.PILOT_UPF, pilot + "set_isolation i -domain PD_X\n")
    assert [p.message for p in lint.lint_file(tmp_path, lint.PILOT_UPF, tools())] == [
        "power domain PD_PILOT is created more than once",
        "set_isolation names power domain PD_X, which this file does not create",
    ]
    make(tmp_path, lint.PILOT_UPF, "create_power_domain PD_PILOT -include_scope\n")
    assert lint.lint_file(tmp_path, lint.PILOT_UPF, tools()) == ()


# --------------------------------------------------------------------------
# RDL (hook 10)
# --------------------------------------------------------------------------


def test_rdl_balanced_with_addrmap_is_clean():
    text = 'addrmap ctrl { // a { in a comment\n reg { field {} en; } r; /* } */ "{"; };\n'
    assert lint.rdl_problems("rtl/regs/ctrl.rdl", text) == ()


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("addrmap a { reg { field {} f; } r; ", "1 unclosed '{'"),
        ("addrmap a { }; }", "'}' without a matching '{' on line 1"),
        ("regfile a { };", "no addrmap: a SystemRDL register map needs one"),
    ],
)
def test_rdl_problems(text, message):
    assert [p.message for p in lint.rdl_problems("r.rdl", text)] == [message]


@given(st.integers(min_value=0, max_value=8))
def test_rdl_nested_balanced_blocks_are_clean(depth):
    text = "addrmap top " + "{ reg " * depth + "{}" + " }" * depth + ";"
    assert lint.rdl_problems("r.rdl", text) == ()


# --------------------------------------------------------------------------
# perf/*.toml (hook 10)
# --------------------------------------------------------------------------

MODEL_OK = '[[workload]]\nid = "WL-01"\nkind = "decoder"\nsource = "[S1]"\n'
ARCH_OK = '[tech]\nsource = "[A1]"\n[objective]\nmetric = "area_mm2"\n[[point]]\nmacs = 64\n'
KPIS_OK = '[[kpi]]\nid = "KPI-01"\nmetric = "peak_tops"\ntarget = ">= 1"\n'


@pytest.mark.parametrize(
    ("rel", "text"),
    [
        ("perf/model.toml", MODEL_OK),
        ("perf/arch.toml", ARCH_OK),
        (
            "perf/arch.toml",
            '[tech]\nsource = "x"\n[objective]\nmetric = "m"\n[sweep]\nmacs = [1]\n',
        ),
        ("perf/kpis.toml", KPIS_OK),
        ("perf/kpis.toml", '[[kpi]]\nid = "KPI-02"\nmetric = "x"\ntarget = "≤ 2.5"\n'),
        ("perf/kpis.toml", '[[kpi]]\nid = "KPI-03"\nmetric = "macs"\ntarget = "= 16"\n'),
        ("perf/kpis.toml", '[[kpi]]\nid = "KPI-03"\nmetric = "macs"\ntarget = "== 16"\n'),
        (
            "perf/kpis.toml",
            '[[kpi]]\nid = "KPI-04"\nmetric = "power_w"\ntarget = "<= 2"\nplane = "supply"\n',
        ),
        ("perf/notes.toml", "a = 1\n"),
        ("perf/model-pilot.toml", MODEL_OK),
        ("perf/pilot/arch.toml", ARCH_OK),
        ("perf/pilot/kpis.toml", KPIS_OK),
    ],
)
def test_perf_inputs_that_pass_the_basic_rules(rel, text):
    assert lint.perf_problems(rel, text, None) == ()


@pytest.mark.parametrize(
    ("rel", "text", "message"),
    [
        ("perf/model-pilot.toml", '[[workload]]\nid = "W1"\nkind = "ops"\nsource = "s"\n', "id"),
        ("perf/arch-pilot.toml", '[objective]\nmetric = "m"\n[[point]]\nmacs = 1\n', "[tech]"),
        ("perf/pilot/kpis.toml", '[[kpi]]\nid = "K1"\nmetric = "m"\ntarget = ">= 1"\n', "id"),
    ],
)
def test_other_perf_files_get_the_rules_of_their_content(rel, text, message):
    found = lint.perf_problems(rel, text, None)
    assert found and message in found[0].message


@pytest.mark.parametrize(
    ("rel", "text", "message"),
    [
        ("perf/model.toml", "a = ", "not valid TOML"),
        ("perf/model.toml", "a = 1\n", "needs at least one [[workload]] table"),
        ("perf/model.toml", 'workload = "x"\n', "needs at least one [[workload]] table"),
        ("perf/model.toml", '[[workload]]\nid = "W1"\nkind = "decoder"\nsource = "s"\n', "id"),
        ("perf/model.toml", '[[workload]]\nid = "WL-01"\nkind = "cnn"\nsource = "s"\n', "kind"),
        ("perf/model.toml", '[[workload]]\nid = "WL-01"\nkind = "ops"\n', "source"),
        ("perf/arch.toml", '[objective]\nmetric = "m"\n[[point]]\nmacs = 1\n', "[tech]"),
        ("perf/arch.toml", '[tech]\nnode = "x"\n[objective]\nmetric = "m"\n[sweep]\n', "source"),
        ("perf/arch.toml", '[tech]\nsource = "s"\n[[point]]\nmacs = 1\n', "[objective]"),
        ("perf/arch.toml", '[tech]\nsource = "s"\n[objective]\ngoal = "max"\n', "metric"),
        ("perf/arch.toml", '[tech]\nsource = "s"\n[objective]\nmetric = "m"\n', "[[point]]"),
        ("perf/kpis.toml", 'point = "DP-01"\n', "needs at least one [[kpi]] table"),
        ("perf/kpis.toml", '[[kpi]]\nid = "K1"\nmetric = "m"\ntarget = ">= 1"\n', "id"),
        ("perf/kpis.toml", '[[kpi]]\nid = "KPI-01"\ntarget = ">= 1"\n', "metric"),
        ("perf/kpis.toml", '[[kpi]]\nid = "KPI-01"\nmetric = "m"\ntarget = "20"\n', "target"),
        (
            "perf/kpis.toml",
            '[[kpi]]\nid = "KPI-01"\nmetric = "energy_mj_per_token"\ntarget = "<= 2"\n',
            "kpi[0].plane is required for metric energy_mj_per_token (core or supply)",
        ),
        (
            "perf/kpis.toml",
            '[[kpi]]\nid = "KPI-01"\nmetric = "tops_per_w"\ntarget = ">= 2"\nplane = "pcb"\n',
            "kpi[0].plane 'pcb' must be core or supply",
        ),
    ],
)
def test_perf_inputs_with_problems(rel, text, message):
    found = lint.perf_problems(rel, text, None)
    assert found and message in found[0].message
    assert found[0].tool == "perf"


def test_perf_inputs_use_the_injected_checker_after_parsing():
    seen = []

    def checker(rel, text):
        seen.append(rel)
        return ("bad metric 'x'",)

    found = lint.perf_problems("perf/kpis.toml", 'point = "DP-01"\n', checker)
    assert [p.message for p in found] == ["bad metric 'x'"]
    assert seen == ["perf/kpis.toml"]
    assert lint.perf_problems("perf/kpis.toml", "x = ", checker)[0].message.startswith(
        "not valid TOML"
    )


def test_perf_checker_uses_perfinputs_lint_text_when_present(monkeypatch):
    module = types.ModuleType("npu_harness.perfinputs")
    module.lint_text = lambda rel, text: ("from perfinputs",)  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "npu_harness.perfinputs", module)
    checker = lint.perf_checker()
    assert checker is not None and checker("perf/a.toml", "") == ("from perfinputs",)


def test_perf_checker_is_none_without_lint_text(monkeypatch):
    monkeypatch.setitem(
        sys.modules, "npu_harness.perfinputs", types.ModuleType("npu_harness.perfinputs")
    )
    assert lint.perf_checker() is None
    monkeypatch.setitem(sys.modules, "npu_harness.perfinputs", None)
    assert lint.perf_checker() is None


# --------------------------------------------------------------------------
# Tool results
# --------------------------------------------------------------------------


def test_tool_problems():
    assert lint.tool_problems("a.sv", "verilator", lint.Done(0, "fine")) == ()
    assert lint.tool_problems("a.sv", "verilator", None) == ()
    timed = lint.tool_problems("a.sv", "verilator", lint.Done(-1, "", timed_out=True), 45)
    assert [p.message for p in timed] == ["timed out after 45 s"]
    output = "\n".join(f"line {n}" for n in range(30))
    head = lint.tool_problems("a.sv", "verilator", lint.Done(1, output))[0].message
    assert head.startswith("exit 1:\nline 0\n") and "line 11" in head and "line 12" not in head
    tail = lint.tool_problems("t.py", "pytest", lint.Done(1, output), tail=True)[0].message
    assert tail.endswith("line 29") and "line 17" not in tail
    assert lint.tool_problems("t.py", "pytest", lint.Done(5, "none"), ok_codes=(0, 5)) == ()
    assert lint.tool_problems("a.sv", "x", lint.Done(2, "  \n"))[0].message == "exit 2"


# --------------------------------------------------------------------------
# Golden-model tests (hook 8)
# --------------------------------------------------------------------------


def make(root: Path, rel: str, text: str = "x = 1\n") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_golden_tests(tmp_path):
    make(tmp_path, "model/tests/test_softmax.py")
    assert lint.golden_tests(tmp_path, "model/tests/test_softmax.py") == (
        "model/tests/test_softmax.py",
    )
    assert lint.golden_tests(tmp_path, "model/npu_golden/softmax.py") == (
        "model/tests/test_softmax.py",
    )
    assert lint.golden_tests(tmp_path, "model/npu_golden/gemm.py") == ()
    assert lint.golden_tests(tmp_path, "model/tests/conftest.py") == ()


def test_lint_golden_runs_ruff_then_pytest_without_caches(tmp_path):
    make(tmp_path, "model/npu_golden/softmax.py")
    make(tmp_path, "model/tests/test_softmax.py")
    runner = Recorder({"python": lint.Done(1, "FAILED test_softmax.py::test_sum")})
    found = lint.lint_file(
        tmp_path,
        "model/npu_golden/softmax.py",
        tools(runner, found=("ruff",), modules=("pytest",)),
    )
    ruff, pytest_call = runner.calls
    assert ruff[0] == ("/usr/bin/ruff", "check", str(tmp_path / "model/npu_golden/softmax.py"))
    assert ruff[1] == tmp_path
    argv, cwd, env, timeout = pytest_call
    assert argv[:6] == (sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider")
    assert argv[6] == str(tmp_path / "model/tests/test_softmax.py")
    assert cwd is None and timeout == lint.PYTEST_TIMEOUT
    assert env["PYTHONDONTWRITEBYTECODE"] == "1"
    assert env["PYTHONPATH"] == f"{tmp_path / 'model'}{lint.os.pathsep}/extra"
    assert [(p.tool, p.path) for p in found] == [("pytest", "model/npu_golden/softmax.py")]


def test_lint_golden_skips_missing_tools_and_no_tests(tmp_path):
    make(tmp_path, "model/npu_golden/gemm.py")
    runner = Recorder()
    assert lint.lint_file(tmp_path, "model/npu_golden/gemm.py", tools(runner)) == ()
    assert runner.calls == []
    make(tmp_path, "model/tests/test_gemm.py")
    no_pythonpath = tools(runner, modules=("pytest",), env={"PATH": "/usr/bin"})
    assert lint.lint_file(tmp_path, "model/npu_golden/gemm.py", no_pythonpath) == ()
    assert runner.calls[-1][2]["PYTHONPATH"] == str(tmp_path / "model")


def test_lint_golden_accepts_no_collected_tests(tmp_path):
    make(tmp_path, "model/tests/test_x.py")
    runner = Recorder({"python": lint.Done(5, "no tests ran")})
    assert (
        lint.lint_file(tmp_path, "model/tests/test_x.py", tools(runner, modules=("pytest",))) == ()
    )


# --------------------------------------------------------------------------
# HDL (hook 7) and dispatch
# --------------------------------------------------------------------------


def test_lint_hdl_runs_each_installed_linter(tmp_path):
    make(tmp_path, "tb/top.sv", "module top; endmodule\n")
    runner = Recorder(
        {
            "verilator": lint.Done(1, "%Warning-UNUSED: top.sv:3: x"),
            "verible-verilog-lint": lint.Done(-1, "", timed_out=True),
        }
    )
    found = lint.lint_file(
        tmp_path, "tb/top.sv", tools(runner, found=("verilator", "verible-verilog-lint"))
    )
    assert [call[0][:3] for call in runner.calls] == [
        ("/usr/bin/verilator", "--lint-only", "-Wall"),
        ("/usr/bin/verible-verilog-lint", str(tmp_path / "tb/top.sv")),
    ]
    assert [(p.tool, p.message.splitlines()[0]) for p in found] == [
        ("verilator", "exit 1:"),
        ("verible-verilog-lint", f"timed out after {lint.HDL_TIMEOUT} s"),
    ]


def test_lint_hdl_without_linters_is_silent(tmp_path):
    make(tmp_path, "tb/top.sv")
    assert lint.lint_file(tmp_path, "tb/top.sv", tools()) == ()


def test_lint_file_reads_upf_rdl_and_perf(tmp_path):
    make(tmp_path, INTENT, intent(AON))
    make(tmp_path, "constraints/upf/top.upf", "create_power_domain PD_X\n")
    make(tmp_path, "rtl/regs/a.rdl", "regfile a {};")
    make(tmp_path, "perf/kpis.toml", "x = 1\n")
    found = {
        rel: [p.tool for p in lint.lint_file(tmp_path, rel, tools(), perf=None)]
        for rel in ("constraints/upf/top.upf", "rtl/regs/a.rdl", "perf/kpis.toml")
    }
    assert found == {
        "constraints/upf/top.upf": ["upf", "upf"],
        "rtl/regs/a.rdl": ["rdl"],
        "perf/kpis.toml": ["perf"],
    }


def test_lint_file_ignores_other_missing_and_unreadable_files(tmp_path):
    make(tmp_path, "docs/a.md")
    assert lint.lint_file(tmp_path, "docs/a.md", tools()) == ()
    assert lint.lint_file(tmp_path, "rtl/regs/gone.rdl", tools()) == ()
    make(tmp_path, "rtl/regs/bad.rdl").write_bytes(b"\xff\xfe")
    found = lint.lint_file(tmp_path, "rtl/regs/bad.rdl", tools())
    assert [p.tool for p in found] == ["read"] and "not valid UTF-8" in found[0].message


def test_lint_file_upf_without_a_power_intent(tmp_path):
    make(tmp_path, "constraints/upf/top.upf", "create_power_domain PD_X\n")
    assert lint.lint_file(tmp_path, "constraints/upf/top.upf", tools()) == ()
    (tmp_path / INTENT).mkdir(parents=True)  # unreadable: a folder
    assert lint.lint_file(tmp_path, "constraints/upf/top.upf", tools()) == ()


def test_problem_render():
    assert lint.Problem("a.upf", "upf", "bad").render() == "a.upf: [upf] bad"


def test_lint_file_uses_the_default_perf_checker(tmp_path, monkeypatch):
    make(tmp_path, "perf/arch.toml", "x = 1\n")
    monkeypatch.setattr(lint, "perf_checker", lambda: lambda rel, text: ("injected",))
    found = lint.lint_file(tmp_path, "perf/arch.toml", tools())
    assert [p.message for p in found] == ["injected"]


# --------------------------------------------------------------------------
# Whole-project scan and the real runner
# --------------------------------------------------------------------------


def test_find_lintable_skips_python_hidden_and_cache_folders(tmp_path):
    for rel in (
        "rtl/top.sv",
        "constraints/upf/top.upf",
        "rtl/regs/a.rdl",
        "perf/arch.toml",
        "model/npu_golden/a.py",
        ".git/x.sv",
        "node_modules/y.sv",
        "rtl/__pycache__/z.v",
        "docs/a.md",
    ):
        make(tmp_path, rel)
    assert lint.find_lintable(tmp_path) == (
        "constraints/upf/top.upf",
        "perf/arch.toml",
        "rtl/regs/a.rdl",
        "rtl/top.sv",
    )


def test_find_lintable_skips_simulation_and_formal_work_output(tmp_path):
    """The gate's own rule (``rtlfiles.is_work_file``) decides what is work output."""
    kept = (
        "formal/mac_lane_formal.sv",
        "formal/props/mac_lane_props.sv",
        "pilot/tt/src/project.v",
        "pilot/tt/test/tb.v",
        "tb/gemm/tb_gemm.sv",
    )
    work = (
        "pilot/tt/test/sim_build/cocotb_iverilog_dump.v",
        "tb/gemm/sim_build/Vtop.v",
        "tb/gemm/sim_build/deep/er/x.sv",
        "sim_build/top.v",
        "formal/mac_lane_prove/src/mac_lane_formal.sv",
        "formal/mac_lane_cover/model/design.v",
        "formal/a_b/c.upf",
    )
    for rel in kept + work:
        make(tmp_path, rel)
    assert all(rtlfiles.is_work_file(rel) for rel in work)
    assert lint.find_lintable(tmp_path) == tuple(sorted(kept))


def test_find_lintable_picks_up_the_tiny_tapeout_tile_files(tmp_path):
    for rel in (
        "pilot/tt/info.yaml",
        "pilot/tt/docs/info.md",
        "pilot/tt/docs/other.md",
        "pilot/tt/test/sim_build/info.yaml",
        "docs/info.md",
        "info.yaml",
    ):
        make(tmp_path, rel)
    found = lint.find_lintable(tmp_path)
    assert found == ("pilot/tt/docs/info.md", "pilot/tt/info.yaml")
    assert {lint.kind_of(rel) for rel in found} == {"tile"}


_FOLDERS = st.sampled_from(
    [
        "rtl",
        "tb",
        "formal",
        "a_b",
        "props",
        "sim_build",
        "pilot",
        "tt",
        "docs",
        "src",
        "test",
        "perf",
        "runs",
        "constraints",
        "sdc",
        "model",
        ".git",
        "node_modules",
        "__pycache__",
    ]
)
_NAMES = st.sampled_from(
    [
        "top.sv",
        "pkg.svh",
        "old.v",
        "results.xml",
        "info.yaml",
        "info.md",
        "arch.toml",
        "pilot.sdc",
        "top.upf",
        "ctrl.rdl",
        "notes.md",
        "a.py",
    ]
)
_PATHS = st.builds(
    lambda folders, name: "/".join([*folders, name]), st.lists(_FOLDERS, max_size=4), _NAMES
)


@settings(max_examples=60, deadline=None)
@given(st.sets(_PATHS, max_size=12))
def test_find_lintable_is_the_linted_kinds_minus_hidden_cache_and_work_files(paths):
    """Property: the scan lists a file iff a scanned linter handles it and nothing hides it."""
    scanned = (lint.HDL, lint.UPF, lint.RDL, lint.PERF, lint.SDC, "tile")
    skipped = {"node_modules", "__pycache__"}
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for rel in paths:
            make(root, rel)
        expected = sorted(
            rel
            for rel in paths
            if lint.kind_of(rel) in scanned
            and not rtlfiles.is_work_file(rel)
            and not any(part.startswith(".") or part in skipped for part in rel.split("/")[:-1])
        )
        assert lint.find_lintable(root) == tuple(expected)


def test_run_command_captures_output_and_times_out(tmp_path):
    done = lint.run_command(
        [sys.executable, "-c", "import os; print(os.getcwd())"], tmp_path, {}, 30
    )
    assert done is not None and done.code == 0 and str(tmp_path) in done.output
    scratch = lint.run_command(
        [sys.executable, "-c", "import os, sys; print(os.getcwd()); sys.exit(3)"], None, {}, 30
    )
    assert scratch is not None and scratch.code == 3 and str(tmp_path) not in scratch.output
    slow = lint.run_command([sys.executable, "-c", "import time; time.sleep(5)"], None, {}, 0.2)
    assert slow is not None and slow.timed_out
    assert lint.run_command(["/definitely/not/a/tool"], None, {}, 5) is None


def test_real_tools():
    real = lint.real_tools({"PATH": "/usr/bin"})
    assert real.run is lint.run_command
    assert real.python == sys.executable
    assert real.has_module("json") and not real.has_module("definitely_not_a_module_xyz")
    assert real.which("definitely-not-a-binary-xyz") is None


def test_has_module_survives_malformed_names():
    assert lint.has_module("json")
    assert not lint.has_module("")
    assert not lint.has_module("definitely_missing_pkg_xyz.sub")


# --------------------------------------------------------------------------
# Hook payloads
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (
            {
                "hook_event_name": "PostToolUse",
                "tool_name": "Write",
                "tool_input": {"file_path": "/p/a.sv"},
            },
            ("claude", ("/p/a.sv",)),
        ),
        (
            {
                "hook_event_name": "PostToolUse",
                "turn_id": "t",
                "tool_name": "apply_patch",
                "tool_input": {
                    "command": "*** Begin Patch\n*** Add File: rtl/a.sv\n+x\n*** End Patch"
                },
            },
            ("codex", ("rtl/a.sv",)),
        ),
        (
            {
                "hook_event_name": "PostToolUse",
                "tool_name": "Bash",
                "tool_input": {"command": "ls"},
            },
            ("claude", ()),
        ),
        ({"hook_event_name": "afterFileEdit", "file_path": "/p/b.upf"}, ("cursor", ("/p/b.upf",))),
        ({"hook_event_name": "afterFileEdit"}, ("cursor", ())),
        (
            {
                "hook_event_name": "postToolUse",
                "tool_name": "Write",
                "tool_input": {"path": "c.rdl"},
            },
            ("cursor", ("c.rdl",)),
        ),
        ({"hook_event_name": "postToolUse", "tool_input": "x"}, ("cursor", ())),
        (
            {"toolCall": {"name": "write_file", "args": {"TargetFile": "/p/d.toml"}}},
            ("antigravity", ("/p/d.toml",)),
        ),
    ],
)
def test_hook_paths(payload, expected):
    assert lint.hook_paths(payload) == expected


def test_hook_reply_per_host():
    assert lint.json.loads(lint.hook_reply("cursor", "fix")) == {"additional_context": "fix"}
    for host in ("claude", "codex", "antigravity"):
        assert lint.json.loads(lint.hook_reply(host, "fix")) == {
            "decision": "block",
            "reason": "fix",
        }


# --------------------------------------------------------------------------
# Hook 12: evidence in subagent reports
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "line",
    [
        "Decode reaches 12.5 tokens/s [S3].",
        "Peak is 4 TOPS (https://example.com/brief.pdf).",
        "KPI margin is 14 % at REQ-PERF-001.",
        "Selected DP-03 with 256 MACs.",
        "Model run RUN-0123456789a gives 3.1 W.".replace("a gives", " gives"),
        "REF-gemmini uses a 16x16 array.",
        "TECH-02 saves 30 % of traffic.",
        "CAND-01 scores 7.4.",
        "VP-001 covers 100 % of the softmax unit.",
        "BLK-mac is 1.2 mm2.",
        "Numbers in docs/architecture-and-plan/architecture/roofline.md show 9 GOPS.",
        "`npu-gate check G3` reports 17 passed.",
    ],
)
def test_is_evidenced(line):
    assert lint.is_evidenced(line)


@pytest.mark.parametrize(
    "line",
    [
        "Decode reaches 12.5 tokens/s.",
        "Bandwidth is 8 GB/s and 3 TOPS/W.",
        "`ls -l` shows 3 files.",
    ],
)
def test_is_not_evidenced(line):
    assert not lint.is_evidenced(line)


def test_unevidenced_lines_skip_tables_headings_code_and_sources():
    report = "\n".join(
        [
            "## Result 2",
            "Decode reaches 12.5 tokens/s.",
            "Prefill takes 310 ms [A2].",
            "| Metric | Value |",
            "| --- | --- |",
            "| decode | 12.5 |",
            "```",
            "npu-perf kpi -> 99 rows",
            "```",
            "1. Checked S4 and G3 on 2026-12-16.",
            "## Sources",
            "- [S1] Vendor brief, 2024, 40 TOPS.",
        ]
    )
    found = lint.unevidenced_lines(report)
    assert [(f.line, f.count, f.text) for f in found] == [(2, 1, "Decode reaches 12.5 tokens/s.")]


@given(st.integers(min_value=0, max_value=10**6))
def test_a_tagged_number_line_is_always_evidenced(value):
    assert lint.unevidenced_lines(f"The array has {value} MACs [S1].\n") == ()


def test_last_assistant_text():
    lines = [
        lint.json.dumps({"type": "user", "message": {"role": "user", "content": "go"}}),
        lint.json.dumps(
            {
                "type": "assistant",
                "message": {"role": "assistant", "content": [{"type": "text", "text": "first"}]},
            }
        ),
        "{not json",
        lint.json.dumps([1, 2]),
        lint.json.dumps(
            {
                "type": "assistant",
                "message": {
                    "role": "assistant",
                    "content": [
                        {"type": "text", "text": "Report line 1"},
                        {"type": "tool_use", "name": "Bash"},
                        {"type": "text", "text": "Report line 2"},
                    ],
                },
            }
        ),
        lint.json.dumps(
            {
                "type": "assistant",
                "message": {"role": "assistant", "content": [{"type": "tool_use"}]},
            }
        ),
        lint.json.dumps({"type": "assistant", "message": "odd"}),
    ]
    assert lint.last_assistant_text("\n".join(lines)) == "Report line 1\nReport line 2"
    assert lint.last_assistant_text(lines[1]) == "first"
    plain = lint.json.dumps({"message": {"role": "assistant", "content": "plain text"}})
    assert lint.last_assistant_text(plain) == "plain text"
    blank = lint.json.dumps({"type": "assistant", "content": "   "})
    assert lint.last_assistant_text(blank) is None
    assert lint.last_assistant_text(lint.json.dumps({"type": "assistant", "content": 3})) is None
    assert lint.last_assistant_text("") is None


def test_last_assistant_text_skips_later_junk_and_user_lines():
    first = lint.json.dumps(
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [{"type": "text", "text": "ok"}]},
        }
    )
    user = lint.json.dumps({"type": "user", "message": {"role": "user", "content": "x"}})
    assert lint.last_assistant_text("\n".join([first, "{not json", "[1, 2]", user])) == "ok"
