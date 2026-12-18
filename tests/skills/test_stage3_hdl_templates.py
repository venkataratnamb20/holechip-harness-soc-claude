"""The HDL, cocotb and SymbiYosys templates of the Phase 3 skills work on the open tools.

Each test runs a real tool (Verilator, Yosys, Icarus, cocotb, SymbiYosys) on
the bundled templates and skips when the tool is missing. Tools are found the
way ``npu-eda`` finds them (phase3-contract §5.3): ``PATH``, then
``$NPU_EDA_HOME/bin``.
"""

from __future__ import annotations

import json
import os
import random
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SKILLS = REPO / "skills"
MAC = SKILLS / "sv-rtl-coding-standards" / "templates" / "mac_lane.v"
CDC = SKILLS / "cdc-implementation" / "templates"
CDC_FILES = sorted(CDC.glob("cdc_*.v"))
COCOTB = SKILLS / "cocotb-testbench" / "templates"
FORMAL = SKILLS / "formal-sva" / "templates"
VERILOG = [MAC, *CDC_FILES]


def tool(name: str) -> str | None:
    """Return the path of an EDA tool, or None (PATH, then $NPU_EDA_HOME/bin)."""
    found = shutil.which(name)
    if found:
        return found
    home = os.environ.get("NPU_EDA_HOME")
    candidate = Path(home, "bin", name) if home else None
    return str(candidate) if candidate and candidate.is_file() else None


def need(*names: str) -> dict[str, str]:
    """Return the tools' paths, or skip the test when one is missing."""
    paths = {name: tool(name) for name in names}
    missing = [name for name, path in paths.items() if path is None]
    if missing:
        pytest.skip(f"{', '.join(missing)} not found (PATH or $NPU_EDA_HOME/bin)")
    return paths


def tool_env(paths: dict[str, str]) -> dict[str, str]:
    """Environment whose PATH holds every tool found."""
    folders = dict.fromkeys(str(Path(p).parent) for p in paths.values())
    return {**os.environ, "PATH": os.pathsep.join([*folders, os.environ.get("PATH", "")])}


@pytest.mark.parametrize("path", VERILOG, ids=lambda p: p.name)
def test_template_is_lint_clean_under_verilator_wall(path):
    tools = need("verilator")
    result = subprocess.run(
        [tools["verilator"], "--lint-only", "-Wall", "--top-module", path.stem, str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("path", VERILOG, ids=lambda p: p.name)
def test_template_compiles_under_icarus(path, tmp_path):
    tools = need("iverilog")
    result = subprocess.run(
        [tools["iverilog"], "-g2012", "-o", str(tmp_path / "a.vvp"), "-s", path.stem, str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("path", VERILOG, ids=lambda p: p.name)
def test_template_synthesizes_without_latches_or_loops(path, tmp_path):
    tools = need("yosys")
    stat = tmp_path / "stat.txt"
    script = f"read_verilog -sv {path}; synth -top {path.stem} -flatten; check; tee -o {stat} stat"
    result = subprocess.run(
        [tools["yosys"], "-p", script], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout[-2000:]
    assert "Latch inferred" not in result.stdout
    assert "found logic loop" not in result.stdout
    assert "DLATCH" not in stat.read_text(encoding="utf-8")


def _dot(a: list[int], b: list[int]) -> int:
    """Golden dot product of two INT8 vectors (the template bench's reference)."""
    return sum(x * y for x, y in zip(a, b, strict=True))


def _bench(
    tmp_path: Path, corrupt: bool, env: dict[str, str] | None = None
) -> tuple[subprocess.CompletedProcess, Path]:
    """Lay out a small project with the mac_lane RTL, golden vectors and the bench; run it."""
    project = tmp_path / "proj"
    (project / "rtl" / "mac").mkdir(parents=True)
    (project / "tb" / "mac").mkdir(parents=True)
    (project / "model" / "vectors").mkdir(parents=True)
    shutil.copy(MAC, project / "rtl" / "mac" / "mac_lane.v")
    shutil.copy(COCOTB / "Makefile", project / "tb" / "mac" / "Makefile")
    shutil.copy(COCOTB / "test_mac_lane.py", project / "tb" / "mac" / "test_mac_lane.py")
    rng = random.Random(2026)
    lines = []
    for index in range(12):
        n = 1 + index % 5
        a = [rng.randint(-128, 127) for _ in range(n)]
        b = [rng.randint(-128, 127) for _ in range(n)]
        out = _dot(a, b) + (1 if corrupt and index == 7 else 0)
        lines.append(json.dumps({"in": {"a": a, "b": b}, "out": out}, separators=(",", ":")))
    (project / "model" / "vectors" / "dot_i8.jsonl").write_text("\n".join(lines) + "\n")
    tools = need("iverilog", "vvp", "cocotb-config")
    result = subprocess.run(
        ["make", "-s"],
        cwd=project / "tb" / "mac",
        env={**tool_env(tools), "WAVES": "0", **(env or {})},
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    return result, project / "tb" / "mac" / "results.xml"


def test_cocotb_bench_passes_bit_exact_against_the_golden_vectors(tmp_path):
    if shutil.which("make") is None:
        pytest.skip("make not found")
    result, results = _bench(tmp_path, corrupt=False)
    assert results.is_file(), result.stdout[-3000:] + result.stderr[-2000:]
    xml = results.read_text(encoding="utf-8")
    assert "<failure" not in xml and "<testcase" in xml, xml


def test_cocotb_bench_reports_the_first_divergence(tmp_path):
    if shutil.which("make") is None:
        pytest.skip("make not found")
    result, results = _bench(tmp_path, corrupt=True)
    xml = results.read_text(encoding="utf-8")
    assert "<failure" in xml
    log = result.stdout + result.stderr + xml
    assert "first divergence" in log and "line 8" in log, log[-3000:]


@pytest.mark.parametrize("corrupt", [False, True], ids=["passing", "failing"])
def test_cocotb_bench_keeps_its_results_when_the_last_test_ends_on_a_pin_write(tmp_path, corrupt):
    """Finding P-11: the bench must survive a last test that ends on a pin write.

    Icarus 14 with cocotb 2.1 crashes at exit when the last test of a run returns, or
    raises, with a pin write of its own still pending (no trigger awaited after the
    assignment). The golden test's ``dot()`` ends on two pin writes, so with the filter it
    is the last test: make then deleted results.xml, passing tests and the first-divergence
    message with it.
    """
    if shutil.which("make") is None:
        pytest.skip("make not found")
    only = {"COCOTB_TEST_FILTER": "test_dot_i8_golden_vectors"}
    result, results = _bench(tmp_path, corrupt=corrupt, env=only)
    log = result.stdout[-3000:] + result.stderr[-2000:]
    assert "Segmentation fault" not in log, log
    assert results.is_file(), log
    xml = results.read_text(encoding="utf-8")
    assert xml.count("<testcase") == 2 and xml.count("<skipped") == 1, "the other test is skipped"
    assert ("<failure" in xml) is corrupt, xml
    if corrupt:
        assert "first divergence" in xml and "line 8" in xml, xml


#: Dual-clock cocotb checks of the multi-bit CDC templates: words cross in order, none lost.
CDC_BENCH = """
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge


async def start(dut, src, dst):
    cocotb.start_soon(Clock(getattr(dut, src), 10, unit="ns").start())
    cocotb.start_soon(Clock(getattr(dut, dst), 17, unit="ns").start())


@cocotb.test()
async def test_fifo_order(dut):
    if not hasattr(dut, "wclk"):
        return
    await start(dut, "wclk", "rclk")
    dut.wrst_n.value = 0
    dut.rrst_n.value = 0
    dut.wr_en.value = 0
    dut.rd_en.value = 0
    dut.wdata.value = 0
    await ClockCycles(dut.rclk, 3)
    dut.wrst_n.value = 1
    dut.rrst_n.value = 1
    rng = random.Random(7)
    words = [rng.randrange(256) for _ in range(60)]
    got = []

    async def writer():
        index = 0
        while index < len(words):
            await FallingEdge(dut.wclk)
            go = rng.random() < 0.7 and dut.wfull.value == 0
            dut.wr_en.value = int(go)
            dut.wdata.value = words[index] if go else 0
            index += int(go)
        await FallingEdge(dut.wclk)
        dut.wr_en.value = 0

    cocotb.start_soon(writer())
    for _ in range(2000):
        await FallingEdge(dut.rclk)
        go = rng.random() < 0.6 and dut.rempty.value == 0
        if go:
            got.append(int(dut.rdata.value))
        dut.rd_en.value = int(go)
        if len(got) == len(words):
            break
    assert got == words


@cocotb.test()
async def test_handshake_words(dut):
    if not hasattr(dut, "clk_src"):
        return
    await start(dut, "clk_src", "clk_dst")
    dut.rst_src_n.value = 0
    dut.rst_dst_n.value = 0
    dut.src_valid.value = 0
    dut.src_data.value = 0
    await ClockCycles(dut.clk_dst, 3)
    dut.rst_src_n.value = 1
    dut.rst_dst_n.value = 1
    words = [0x5A, 0xC3, 0x00, 0xFF, 0x17]
    got = []

    async def sink():
        while True:
            await FallingEdge(dut.clk_dst)
            if dut.dst_valid.value == 1:
                got.append(int(dut.dst_data.value))

    cocotb.start_soon(sink())
    for word in words:
        while True:
            await FallingEdge(dut.clk_src)
            if dut.src_ready.value == 1:
                break
        dut.src_valid.value = 1
        dut.src_data.value = word
        await FallingEdge(dut.clk_src)
        dut.src_valid.value = 0
    await ClockCycles(dut.clk_dst, 20)
    assert got == words
"""


@pytest.mark.parametrize("top", ["cdc_async_fifo", "cdc_handshake"])
def test_cdc_template_moves_words_across_two_clocks(top, tmp_path):
    if shutil.which("make") is None:
        pytest.skip("make not found")
    tools = need("iverilog", "vvp", "cocotb-config")
    (tmp_path / "test_cdc.py").write_text(CDC_BENCH, encoding="utf-8")
    (tmp_path / "Makefile").write_text(
        "SIM ?= icarus\nTOPLEVEL_LANG ?= verilog\n"
        f"VERILOG_SOURCES += {CDC / (top + '.v')}\n"
        f"COCOTB_TOPLEVEL = {top}\nCOCOTB_TEST_MODULES = test_cdc\n"
        "include $(shell cocotb-config --makefiles)/Makefile.sim\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        ["make", "-s"],
        cwd=tmp_path,
        env={**tool_env(tools), "WAVES": "0"},
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    xml = (tmp_path / "results.xml").read_text(encoding="utf-8")
    assert "<failure" not in xml and xml.count("<testcase") == 2, result.stdout[-3000:]


def test_formal_template_proves_and_covers(tmp_path):
    tools = need("sby", "yosys", "yosys-smtbmc", "yosys-abc", "yices-smt2")
    work = tmp_path / "formal"
    work.mkdir()
    sby = (FORMAL / "mac_lane.sby").read_text(encoding="utf-8")
    sby = sby.replace("../rtl/mac/mac_lane.v", str(MAC))
    (work / "mac_lane.sby").write_text(sby, encoding="utf-8")
    shutil.copy(FORMAL / "mac_lane_formal.sv", work / "mac_lane_formal.sv")
    result = subprocess.run(
        [tools["sby"], "-f", "mac_lane.sby"],
        cwd=work,
        env=tool_env(tools),
        capture_output=True,
        text=True,
        check=False,
        timeout=600,
    )
    done = re.findall(r"DONE \((\w+), rc=\d+\)", result.stdout)
    assert done and set(done) == {"PASS"}, result.stdout[-3000:]
