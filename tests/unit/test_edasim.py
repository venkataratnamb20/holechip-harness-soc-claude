"""Tests for npu_harness.edasim: cocotb simulation runs and their JUnit results."""

from __future__ import annotations

import json
import os
import re
import subprocess
from xml.sax.saxutils import escape, quoteattr

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import edaconfig as ec
from npu_harness import edasim as es
from npu_harness import edatools as et
from tests.edakit import make_project, printing_stub, stub, write

# Captured from cocotb 2.1.0 with Icarus 14 on the sky130 template (one test added
# that fails and one that is skipped).
RESULTS = """\
<testsuites name="results">
  <testsuite name="all" package="all">
    <property name="random_seed" value="7" />
    <testcase name="test_project" classname="test" file="/ROOT/pilot/tt/test/test.py" lineno="9" time="0.0014" sim_time_ns="100000.0" ratio_time="69476627.4" />
    <testcase name="test_fails" classname="test" file="/ROOT/pilot/tt/test/test.py" lineno="43" time="0.0002" sim_time_ns="0.0" ratio_time="0.0">
      <failure error_type="AssertionError" error_msg="deliberate&#10;assert 1 == 2" />
    </testcase>
    <testcase name="test_skipped" classname="test" file="/ROOT/pilot/tt/test/test.py" lineno="48" time="0" sim_time_ns="0" ratio_time="0">
      <skipped />
    </testcase>
  </testsuite>
</testsuites>
"""  # noqa: E501


def test_parse_results_names_status_time_and_seed():
    tests = es.parse_results(RESULTS.replace("/ROOT", "/p"), "/p", "pilot/tt/test")
    assert tests == [
        {
            "name": "pilot/tt/test/test.py::test_project",
            "status": "pass",
            "sim_time_ns": 100000.0,
            "seed": 7,
        },
        {
            "name": "pilot/tt/test/test.py::test_fails",
            "status": "fail",
            "sim_time_ns": 0.0,
            "seed": 7,
        },
        {
            "name": "pilot/tt/test/test.py::test_skipped",
            "status": "skip",
            "sim_time_ns": 0.0,
            "seed": 7,
        },
    ]


def test_parse_results_without_file_attribute_or_seed_and_with_errors():
    text = (
        '<testsuites><testsuite><property name="other" value="1"/>'
        '<testcase name="t1" classname="tests.test_alu" />'
        '<testcase name="t2" classname="tests.test_alu" sim_time_ns="x"><error message="boom"/>'
        "</testcase></testsuite></testsuites>"
    )
    tests = es.parse_results(text, "/p", "tb/alu")
    name = "tb/alu/tests/test_alu.py"
    assert tests == [
        {"name": f"{name}::t1", "status": "pass", "sim_time_ns": 0.0, "seed": None},
        {"name": f"{name}::t2", "status": "fail", "sim_time_ns": 0.0, "seed": None},
    ]


def test_parse_results_keeps_files_outside_the_project_and_rejects_bad_xml():
    text = '<testsuite><testcase name="t" file="/elsewhere/t.py" /></testsuite>'
    assert es.parse_results(text, "/p", "tb")[0]["name"] == "/elsewhere/t.py::t"
    relative = '<testsuite><testcase name="t" file="sub/t.py" /></testsuite>'
    assert es.parse_results(relative, "/p", "tb")[0]["name"] == "tb/sub/t.py::t"
    with pytest.raises(es.SimError, match="results.xml is not valid XML"):
        es.parse_results("<testsuites>", "/p", "tb")


def test_sim_results_counts():
    tests = es.parse_results(RESULTS.replace("/ROOT", "/p"), "/p", "pilot/tt/test")
    results = es.sim_results(tests, ["model/vectors/a.jsonl"], "icarus")
    assert (results["passed"], results["failed"], results["skipped"]) == (1, 1, 1)
    assert results["vectors"] == ["model/vectors/a.jsonl"] and results["simulator"] == "icarus"
    assert set(results) == {"tests", "passed", "failed", "skipped", "vectors", "simulator"}


def test_vector_references_are_literal_paths():
    text = (
        'A = "model/vectors/softmax_i8.jsonl"\nB = Path("model/vectors/sub/gemm.jsonl")\n'
        "# model/vectors/old.jsonl in a comment counts too\n"
    )
    assert es.vector_refs(text) == (
        "model/vectors/softmax_i8.jsonl",
        "model/vectors/sub/gemm.jsonl",
        "model/vectors/old.jsonl",
    )


def test_test_filter_matches_the_function_after_the_module():
    assert es.test_filter("test_project") == "[.]test_project$"
    assert es.test_filter("pilot/tt/test/test.py::test_a.b") == "[.]test_a.b$"
    value = es.test_filter("pilot/tt/test/test.py::test_reset_state")
    assert re.search(value, "test.test_reset_state")
    assert not re.search(value, "test.test_reset_state_twice")
    assert not re.search(value, "test.xtest_reset_state")


def test_test_filter_survives_make_and_an_unquoted_shell_command_line(tmp_path):
    """The makefiles of cocotb put the filter on the simulator's command line unquoted."""
    value = es.test_filter("pilot/tt/test/test.py::test_reset_state")
    (tmp_path / "Makefile").write_text("all:\n\t@F=$(COCOTB_TEST_FILTER) MARK=1 env\n")
    done = subprocess.run(
        ["make", "-C", str(tmp_path)],
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, "COCOTB_TEST_FILTER": value},
    )
    lines = done.stdout.splitlines()
    assert f"F={value}" in lines and "MARK=1" in lines


def test_sim_files_skip_build_output(tmp_path):
    for rel in (
        "tb/Makefile",
        "tb/test_a.py",
        "tb/tb.sv",
        "tb/notes.txt",
        "tb/sim_build/x.v",
        "tb/__pycache__/a.py",
        "tb/.hidden/b.py",
        "tb/sub/helper.py",
        "tb/results.xml",
        "tb/tb.fst",
    ):
        write(tmp_path, rel, "")
    assert es.sim_files(tmp_path, "tb") == (
        "tb/Makefile",
        "tb/sub/helper.py",
        "tb/tb.sv",
        "tb/test_a.py",
    )
    assert es.sim_files(tmp_path, "missing") == ()


def _tools(tmp_path, results_by_dir, cocotb="2.1.0", sim="iverilog", make_code=0):
    """Stub make (writes results.xml per sim folder), cocotb-config and the simulator."""
    bin_dir = tmp_path / "tools"
    stub(
        bin_dir,
        "make",
        f"""\
results = {results_by_dir!r}
args = dict(a.split("=", 1) for a in argv if "=" in a)
Path(os.environ["MAKE_LOG"]).open("a").write(json.dumps({{
    "cwd": os.getcwd(), "args": args,
    "env": {{k: os.environ.get(k) for k in ("COCOTB_RANDOM_SEED", "RANDOM_SEED",
            "COCOTB_TEST_FILTER", "TESTCASE", "PYTHONDONTWRITEBYTECODE", "GATES", "PWD")}},
    "path0": os.environ["PATH"].split(os.pathsep)[0]}}) + "\\n")
text = results.get(Path.cwd().name)
if text is not None:
    Path(args["COCOTB_RESULTS_FILE"]).write_text(text.replace("/ROOT", os.environ["ROOT"]))
print("make output")
sys.exit({make_code})
""",
    )
    printing_stub(bin_dir, "cocotb-config", out=f"{cocotb}\n")
    printing_stub(bin_dir, sim, out=f"{sim} version 14.0\n")
    if sim == "iverilog":
        printing_stub(bin_dir, "vvp", out="vvp 14\n")
    return bin_dir


def _project(tmp_path):
    root = make_project(tmp_path / "chip")
    write(root, "pilot/tt/test/Makefile", "all:\n")
    write(
        root, "pilot/tt/test/test.py", 'VEC = "model/vectors/add.jsonl"\nX = "model/vectors/gone"\n'
    )
    write(root, "model/vectors/add.jsonl", '{"in": 1, "out": 2}\n')
    return root


def test_run_sim_runs_make_and_records_everything(tmp_path, monkeypatch):
    root = _project(tmp_path)
    log = tmp_path / "make.log"
    bin_dir = _tools(tmp_path, {"test": RESULTS})
    monkeypatch.setenv("MAKE_LOG", str(log))
    monkeypatch.setenv("ROOT", str(root))
    env = {"PATH": str(bin_dir), "MAKE_LOG": str(log), "ROOT": str(root), "GATES": "yes"}
    box = et.toolbox(env, None)
    target = ec.read_config(root).targets[0]
    outcome = es.run_sim(root, target, box, seed=7, test="test_project")
    call = __import__("json").loads(log.read_text())
    assert call["cwd"] == str(root / "pilot/tt/test")
    assert call["args"]["SIM"] == "icarus" and call["args"]["SIM_BUILD"].endswith("sim_build")
    assert call["env"]["COCOTB_RANDOM_SEED"] == "7" and call["env"]["RANDOM_SEED"] is None
    assert call["env"]["COCOTB_TEST_FILTER"] == "[.]test_project$"
    assert call["env"]["PYTHONDONTWRITEBYTECODE"] == "1" and call["env"]["GATES"] is None
    assert not outcome.ok and outcome.kind == "sim"
    assert outcome.results["failed"] == 1
    assert outcome.results["vectors"] == ["model/vectors/add.jsonl"]
    assert outcome.inputs == (
        "eda/config.toml",
        "pilot/tt/src/project.v",
        "pilot/tt/test/Makefile",
        "pilot/tt/test/test.py",
        "model/vectors/add.jsonl",
    )
    assert outcome.params == {
        "target": "pilot",
        "tool": "cocotb",
        "tool_version": "2.1.0",
        "simulator": "icarus",
        "simulator_version": "iverilog version 14.0",
        "seed": 7,
        "test": "test_project",
        "dirs": ["pilot/tt/test"],
        "set": [],
    }
    assert any("FAIL pilot/tt/test/test.py::test_fails" in line for line in outcome.messages)
    assert not (root / "pilot/tt/test/sim_build").exists()


def test_run_sim_passes_and_uses_cocotb_1_variables_with_verilator(tmp_path, monkeypatch):
    root = _project(tmp_path)
    passing = (
        RESULTS.split('    <testcase name="test_fails"')[0] + "  </testsuite>\n</testsuites>\n"
    )
    log = tmp_path / "make.log"
    bin_dir = _tools(tmp_path, {"test": passing}, cocotb="1.9.2", sim="verilator", make_code=2)
    env = {"PATH": str(bin_dir), "MAKE_LOG": str(log), "ROOT": str(root)}
    outcome = es.run_sim(
        root,
        ec.read_config(root).targets[0],
        et.toolbox(env, None),
        simulator="verilator",
        seed=3,
        test="t",
    )
    call = __import__("json").loads(log.read_text())
    assert call["args"]["SIM"] == "verilator"
    assert call["env"]["RANDOM_SEED"] == "3" and call["env"]["TESTCASE"] == "t"
    assert outcome.ok and outcome.results["passed"] == 1
    assert outcome.params["simulator_version"] == "verilator version 14.0"


def test_run_sim_without_results_fails_with_the_make_output(tmp_path):
    root = _project(tmp_path)
    log = tmp_path / "make.log"
    bin_dir = _tools(tmp_path, {}, make_code=2)
    env = {"PATH": str(bin_dir), "MAKE_LOG": str(log), "ROOT": str(root)}
    outcome = es.run_sim(root, ec.read_config(root).targets[0], et.toolbox(env, None))
    assert not outcome.ok and outcome.results["tests"] == []
    assert any("pilot/tt/test: make exited 2 without results.xml" in m for m in outcome.messages)
    assert any("make output" in m for m in outcome.messages)


# Captured from cocotb 2.1 with Icarus Verilog 14 (OSS CAD Suite): the last test of the run
# failed in the time step of a pin write, vvp crashed at exit and make deleted results.xml.
CRASH = """\
     0.00ns INFO     cocotb.regression                  running test.test_reset (1/2)
 50000.00ns INFO     cocotb.regression                  test.test_reset passed
 50000.00ns INFO     cocotb.regression                  running test.test_case (2/2)
110000.00ns WARNING  cocotb.task.Test test_case         first divergence: expected 50
                                                        assert False
                                                        Traceback (most recent call last):
                                                          File "/p/pilot/tt/test/test.py", line 21, in test_case
                                                            assert False, "first divergence: expected 50"
                                                        AssertionError: first divergence: expected 50
                                                        assert False
110000.00ns WARNING  cocotb.regression                  test.test_case failed
110000.00ns INFO     cocotb.regression                  ********************************************
                                                        ** TEST            STATUS  SIM TIME (ns)  **
                                                        ********************************************
                                                        ** test.test_reset  PASS       50000.00   **
                                                        ** test.test_case   FAIL       60000.00   **
                                                        ********************************************
                                                        ** TESTS=2 PASS=1 FAIL=1 SKIP=0  110000.00 **
                                                        ********************************************
make[1]: *** [/opt/cocotb_tools/makefiles/simulators/Makefile.icarus:66: results.xml] Segmentation fault
make[1]: *** Deleting file 'results.xml'
make[1]: Leaving directory '/p/pilot/tt/test'
make: *** [/opt/cocotb_tools/makefiles/Makefile.inc:17: sim] Error 2
"""  # noqa: E501


def test_a_crashed_simulator_still_says_what_its_tests_reported():
    """Finding P-11: without results.xml the run kept only the tail of the output."""
    report = es.failure_report(CRASH)
    assert report[0] == (
        "the simulator stopped after reporting 2 tests (1 passed, 1 failed): test.test_reset "
        "passed, test.test_case failed"
    )
    assert "AssertionError: first divergence: expected 50" in report
    assert any("Segmentation fault" in line for line in report)
    assert report[-2].startswith("the simulator crashed at exit: with Icarus and cocotb 2.1")
    assert "an awaited trigger" in report[-2] and "cocotb-testbench skill" in report[-2]
    assert report[-1].startswith("last lines of the output:\n")
    assert report[-1].endswith("Makefile.inc:17: sim] Error 2")
    assert report.count("AssertionError: first divergence: expected 50") == 1
    plain = es.failure_report("iverilog: syntax error\nmake: *** [sim] Error 1\n")
    assert plain == ["last lines of the output:\niverilog: syntax error\nmake: *** [sim] Error 1"]
    assert es.failure_report("") == []


def test_run_sim_reports_a_crash_with_the_first_divergence(tmp_path):
    root = _project(tmp_path)
    bin_dir = _tools(tmp_path, {}, make_code=2)
    stub(bin_dir, "make", f"sys.stdout.write({CRASH!r})\nsys.exit(2)\n")
    env = {"PATH": str(bin_dir), "ROOT": str(root)}
    outcome = es.run_sim(root, ec.read_config(root).targets[0], et.toolbox(env, None))
    assert not outcome.ok and outcome.results["tests"] == []
    text = "\n".join(outcome.messages)
    assert "pilot/tt/test: make exited 2 without results.xml" in text
    assert "test.test_case failed" in text
    assert "AssertionError: first divergence: expected 50" in text
    assert "the simulator crashed at exit" in text


def test_make_is_told_the_folder_it_runs_in(tmp_path):
    """The Tiny Tapeout Makefile finds its sources as `$(PWD)/../src`.

    A child process inherits the caller's PWD, not the folder it is started
    in, so a run from the repository root looked for `<root>/../src` (seen in
    the tt-examples workflow). make gets PWD as a shell would set it after
    `cd <sim folder>`.
    """
    root = _project(tmp_path)
    log = tmp_path / "make.log"
    bin_dir = _tools(tmp_path, {"test": RESULTS})
    env = {"PATH": str(bin_dir), "MAKE_LOG": str(log), "PWD": str(tmp_path / "elsewhere")}
    es.run_sim(root, ec.read_config(root).targets[0], et.toolbox(env, None))
    call = json.loads(log.read_text())
    assert call["env"]["PWD"] == call["cwd"] == str((root / "pilot/tt/test").resolve())


def test_make_variables_are_passed_and_recorded(tmp_path, monkeypatch):
    """Finding P-10: `npu-eda sim --set WAVES=1` reaches make and is a param of the run."""
    root = _project(tmp_path)
    log = tmp_path / "make.log"
    bin_dir = _tools(tmp_path, {"test": RESULTS})
    env = {"PATH": str(bin_dir), "MAKE_LOG": str(log), "ROOT": str(root)}
    target = ec.read_config(root).targets[0]
    outcome = es.run_sim(
        root, target, et.toolbox(env, None), variables=("WAVES=1", "PLUSARGS=+a=b +c")
    )
    call = json.loads(log.read_text())
    assert call["args"]["WAVES"] == "1" and call["args"]["PLUSARGS"] == "+a=b +c"
    assert call["args"]["SIM"] == "icarus", "npu-eda's own variables stay"
    assert outcome.params["set"] == ["WAVES=1", "PLUSARGS=+a=b +c"]
    plain = es.run_sim(root, target, et.toolbox(env, None))
    assert plain.params["set"] == []
    for bad, why in (
        ("WAVES", "must be NAME=VALUE"),
        ("1X=2", "must be NAME=VALUE"),
        ("A B=1", "must be NAME=VALUE"),
        ("X=a\nb", "must be NAME=VALUE"),
        ("SIM=verilator", "SIM is set by npu-eda (use --simulator)"),
        ("SIM_BUILD=x", "SIM_BUILD is set by npu-eda"),
        ("COCOTB_RESULTS_FILE=x", "COCOTB_RESULTS_FILE is set by npu-eda"),
        ("COCOTB_RANDOM_SEED=1", "COCOTB_RANDOM_SEED is set by npu-eda (use --seed)"),
        ("COCOTB_TEST_FILTER=x", "COCOTB_TEST_FILTER is set by npu-eda (use --test)"),
        ("GATES=yes", "GATES is not allowed: a sim run is evidence for the RTL of the target"),
    ):
        assert why in es.variable_problem(bad), bad
        with pytest.raises(es.SimError, match="--set"):
            es.run_sim(root, target, et.toolbox(env, None), variables=(bad,))
    assert es.variable_problem("WAVES=") is None and es.variable_problem("W_1=x=y") is None


def test_run_sim_with_nothing_passed_is_not_ok(tmp_path):
    root = _project(tmp_path)
    log = tmp_path / "make.log"
    skipped = (
        '<testsuites><testsuite><testcase name="t" classname="test"><skipped/></testcase>'
        "</testsuite></testsuites>"
    )
    bin_dir = _tools(tmp_path, {"test": skipped})
    env = {"PATH": str(bin_dir), "MAKE_LOG": str(log), "ROOT": str(root)}
    outcome = es.run_sim(root, ec.read_config(root).targets[0], et.toolbox(env, None))
    assert not outcome.ok and "no test passed" in outcome.messages[-1]


def test_run_sim_bad_xml_timeouts_and_a_make_that_cannot_start(tmp_path):
    root = _project(tmp_path)
    log = tmp_path / "make.log"
    bin_dir = _tools(tmp_path, {"test": "<broken"})
    env = {"PATH": str(bin_dir), "MAKE_LOG": str(log), "ROOT": str(root)}
    box = et.toolbox(env, None)
    target = ec.read_config(root).targets[0]
    outcome = es.run_sim(root, target, box)
    assert not outcome.ok and any("not valid XML" in m for m in outcome.messages)
    stub(bin_dir, "make", "import time\ntime.sleep(5)\n")
    outcome = es.run_sim(root, target, box, timeout=0.3)
    assert any("timed out after 0.3 s" in m for m in outcome.messages)
    (bin_dir / "make").write_text("#!/nonexistent/interpreter\n")
    outcome = es.run_sim(root, target, box)
    assert any("make could not start" in m for m in outcome.messages)


def test_run_sim_dir_option_and_missing_tools(tmp_path):
    root = _project(tmp_path)
    write(root, "tb/alu/Makefile", "")
    log = tmp_path / "make.log"
    bin_dir = _tools(
        tmp_path,
        {"alu": RESULTS.split('<testcase name="test_fails"')[0] + "</testsuite></testsuites>"},
    )
    env = {"PATH": str(bin_dir), "MAKE_LOG": str(log), "ROOT": str(root)}
    target = ec.read_config(root).targets[0]
    outcome = es.run_sim(root, target, et.toolbox(env, None), dirs=("tb/alu",))
    assert outcome.params["dirs"] == ["tb/alu"] and "tb/alu/Makefile" in outcome.inputs
    with pytest.raises(es.SimError, match="tb/none is not a folder"):
        es.run_sim(root, target, et.toolbox(env, None), dirs=("tb/none",))
    write(root, "tb/my alu/Makefile", "")
    with pytest.raises(es.SimError, match="sim folder 'tb/my alu' must not hold white space"):
        es.run_sim(root, target, et.toolbox(env, None), dirs=("tb/my alu",))
    no_dirs = ec.Target("t", "top", ("pilot/tt/src/*.v",))
    with pytest.raises(es.SimError, match="target t has no sim_dirs"):
        es.run_sim(root, no_dirs, et.toolbox(env, None))
    with pytest.raises(es.SimError, match="simulator must be icarus or verilator"):
        es.run_sim(root, target, et.toolbox(env, None), simulator="xcelium")
    (bin_dir / "vvp").unlink()
    with pytest.raises(et.MissingTool, match="vvp"):
        es.run_sim(root, target, et.toolbox(env, None))


def test_simulator_from_an_eda_folder_comes_first_on_path(tmp_path):
    root = _project(tmp_path)
    log = tmp_path / "make.log"
    suite = tmp_path / "suite"
    bin_dir = _tools(suite, {"test": RESULTS})
    (suite / "bin").symlink_to(bin_dir)
    system = tmp_path / "system"
    stub(system, "make", (bin_dir / "make").read_text().split("\n", 1)[1])
    env = {"PATH": str(system), "NPU_EDA_HOME": str(suite), "MAKE_LOG": str(log), "ROOT": str(root)}
    es.run_sim(root, ec.read_config(root).targets[0], et.toolbox(env, None))
    call = __import__("json").loads(log.read_text())
    assert call["path0"] == str(suite / "bin")


_NAMES = st.from_regex(r"[a-z_][a-z0-9_]{0,10}", fullmatch=True)


@given(
    st.lists(
        st.tuples(
            _NAMES, st.sampled_from(["pass", "fail", "skip"]), st.floats(0, 1e9, allow_nan=False)
        ),
        max_size=6,
    ),
    st.integers(0, 2**32 - 1),
)
def test_parse_results_reads_back_a_written_file(cases, seed):
    body = "".join(
        f'<testcase name={quoteattr(name)} classname="test" file="/p/tb/test.py" '
        f'sim_time_ns="{time!r}">'
        + {"pass": "", "fail": '<failure error_msg="x"/>', "skip": "<skipped/>"}[status]
        + "</testcase>"
        for name, status, time in cases
    )
    seed_xml = f'<property name="random_seed" value="{seed}"/>'
    text = f"<testsuites><testsuite>{seed_xml}{body}</testsuite></testsuites>"
    parsed = es.parse_results(text, "/p", "tb")
    assert parsed == [
        {"name": f"tb/test.py::{escape(name)}", "status": status, "sim_time_ns": time, "seed": seed}
        for name, status, time in cases
    ]
