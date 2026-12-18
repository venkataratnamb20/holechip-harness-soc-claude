"""Conformance tests for the cocotb-testbench skill (phase3-contract §2, §4 Test, §5.1, §6)."""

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
OUT = "docs/verification/verification-status.md"
SPEC = chk.SkillSpec(
    name="cocotb-testbench",
    commands=("npu-eda sim", f"npu-trace validate {OUT}", "npu-gate check G5"),
    checks=("tests_pass", "golden_compared"),
    paths=("tb/**/*.py", "pilot/tt/test/**/*.py"),
    links=("https://docs.cocotb.org/", "https://tinytapeout.com/"),
    output=OUT,
    tables=("test", "signoff"),
    template="verification-status.md",
    owner="dv-engineer",
    files=("templates/Makefile", "templates/test_mac_lane.py"),
)
ROWS = chk.filled_rows(SPEC.template_text, "test")
VP = chk.s5_rows(
    chk.s5_template("verification-plan", "verification-plan.md"),
    "| ID | Feature | Block | Req | Method | Coverage goal | Stage |",
)
TEST_PY = (SPEC.folder / "templates" / "test_mac_lane.py").read_text(encoding="utf-8")
MAKEFILE = (SPEC.folder / "templates" / "Makefile").read_text(encoding="utf-8")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS + chk.DOCUMENT_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_rows_follow_the_contract():
    ids = [row["ID"] for row in ROWS]
    assert len(ids) == len(set(ids)) and all(re.fullmatch(r"TEST-\d{3,}", i) for i in ids)
    for row in ROWS:
        assert row["Kind"] in ("cocotb", "formal", "lint", "synth", "inspection", "analysis")
        assert row["Status"] in ("Pass", "Fail", "Planned"), row
        if row["Kind"] == "cocotb":
            assert re.fullmatch(r"(tb/[\w-]+|pilot/tt/test)/test_?\w*\.py::\w+", row["Test"])
        if row["Kind"] == "formal":
            assert re.fullmatch(r"formal/[\w-]+\.sby", row["Test"]), row


def test_vp_cells_name_rows_of_the_s5_example():
    planned = {row["ID"] for row in VP}
    for row in ROWS:
        assert set(chk.refs(row["VP"])) <= planned, row


def test_every_s6_vp_row_of_the_example_has_a_passing_test():
    """tests_pass: every VP row with Stage S6 has at least one Pass Test row."""
    passing = {vp for row in ROWS if row["Status"] == "Pass" for vp in chk.refs(row["VP"])}
    s6 = {row["ID"] for row in VP if row["Stage"] == "S6"}
    assert s6 and s6 <= passing, s6 - passing


def test_the_host_interface_tile_test_passes_its_s6_row():
    """0.7.0: the S5 example stages VP-003 in S6, so its tile test is Pass, not Planned."""
    row = next(row for row in ROWS if row["Test"] == "pilot/tt/test/test.py::test_spi_frames")
    assert (row["VP"], row["Block"], row["Kind"], row["Status"]) == (
        "VP-003",
        "BLK-host-if",
        "cocotb",
        "Pass",
    )
    assert next(vp for vp in VP if vp["ID"] == "VP-003")["Stage"] == "S6"
    # Every block the S5 example stages in S6 has a Pass row of one of its S6 rows.
    staged = {vp["Block"] for vp in VP if vp["Stage"] == "S6"}
    assert staged == {row["Block"] for row in ROWS if row["Status"] == "Pass"}


def test_signoff_has_the_dv_engineer_covering_tests():
    rows = chk.filled_rows(SPEC.template_text, "signoff")
    assert any(r["Role"] == "dv-engineer" and "tests" in chk.refs(r["Scope"]) for r in rows)


def test_test_template_reads_vectors_by_a_literal_project_path():
    assert re.search(r'"model/vectors/[\w-]+\.jsonl"', TEST_PY)


def test_test_template_uses_the_cocotb_2_api():
    assert "@cocotb.test()" in TEST_PY and 'unit="ns"' in TEST_PY
    for old in ("units=", ".integer", "BinaryValue", "cocotb.fork", ".signed_integer"):
        assert old not in TEST_PY, old


def test_template_tests_never_end_on_a_pending_pin_write():
    """Finding P-11: Icarus 14 with cocotb 2.1 crashes at exit after such a test."""
    assert "def bench_test(function):" in TEST_PY
    assert 'await Timer(1, unit="step")' in TEST_PY and "finally:" in TEST_PY
    assert TEST_PY.count("\n@bench_test\n") == 2
    assert "\n@cocotb.test()" not in TEST_PY, "tests are declared through the wrapper"
    assert TEST_PY.count("\n    @cocotb.test()\n") == 1, "only inside the wrapper"
    skill = SPEC.skill_text
    for needle in (
        "`bench_test`",
        "the last test of a run",
        "a pin write still pending",
        "Segmentation fault",
        "deletes `results.xml`",
        "cocotb 2.1",
        "Icarus Verilog 14",
    ):
        assert needle in skill, needle


def test_skill_keeps_waveform_dumping_off_by_default():
    """Finding P-10: a bench that dumps every signal on every run is slow for long tests."""
    assert re.search(r"^WAVES \?= 0$", MAKEFILE, re.M)
    skill = SPEC.skill_text
    for needle in (
        "npu-eda sim --target pilot --set WAVES=1",
        '$test$plusargs("waves")',
        "PLUSARGS += +waves",
        "your copy `pilot/tt/test/tb.v`",
    ):
        assert needle in skill, needle
    assert "exits 0 even when a test fails" not in skill + MAKEFILE


def test_makefile_uses_cocotb_2_variables():
    assert "COCOTB_TOPLEVEL" in MAKEFILE and "COCOTB_TEST_MODULES" in MAKEFILE
    assert not re.search(r"^(TOPLEVEL|MODULE)\s*\??=", MAKEFILE, re.M)
    assert "cocotb-config --makefiles" in MAKEFILE


@pytest.mark.parametrize(
    "needle",
    [
        "results.xml",
        "cocotb_tools.check_results",
        "COCOTB_RANDOM_SEED",
        "GATES=yes",
        "`sim_dirs`",
        "path::function",
        "`Pass`",
        "`Planned`",
        "Icarus",
        "SIM=verilator",
        "model/vectors/",
        "eda/config.toml",
    ],
)
def test_skill_teaches_the_bench_rules(needle):
    assert needle in SPEC.skill_text, needle
