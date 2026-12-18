# SPDX-License-Identifier: Apache-2.0
"""Block bench for mac_lane: bit-exact against the golden model's vectors (cocotb 2.x).

Template of the soc plugin's cocotb-testbench skill. Copy it to tb/<block>/test_<block>.py,
rename the DUT signals and the vector file, and keep four rules:

1. Name every vector file by its whole project-relative path in one string literal
   ("model/vectors/<file>.jsonl"): ``npu-eda sim`` records the files named this way in
   ``results.vectors``, which the G5 check ``golden_compared`` reads.
2. Compare with the golden model's output, never with a value computed in the test.
3. On a mismatch, stop at the first divergence and say where it is.
4. Declare every test with ``@bench_test``, not ``@cocotb.test()``: a test must not end in
   the time step of a pin write (see :func:`bench_test`).

Test-table row: | TEST-NNN | tb/mac/test_mac_lane.py::test_dot_i8_golden_vectors | VP-NNN |
BLK-mac-array | cocotb | Pass |
"""

from __future__ import annotations

import functools
import json
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, Timer
from cocotb.utils import get_sim_time


def project_file(rel: str) -> Path:
    """Find a project file from this test: in the project, or in a CI copy of a tile.

    Args:
        rel: Project-relative path such as ``model/vectors/dot_i8.jsonl``.

    Returns:
        The file's path.
    """
    for folder in Path(__file__).resolve().parents:
        if (folder / rel).is_file():
            return folder / rel
    raise FileNotFoundError(rel)


DOT_VECTORS = project_file("model/vectors/dot_i8.jsonl")
CLOCK_NS = 20  # clk_core 50 MHz (Clock table of clock-reset.md)


def load(path: Path) -> list[dict]:
    """Read a JSON-lines vector file: one ``{"in": {...}, "out": ...}`` object per line."""
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def divergence(path: Path, line: int, vector: dict, expected: object, got: object) -> str:
    """The first-divergence message (bit-exact-compare skill)."""
    rel = path.as_posix().split("/model/vectors/", 1)[-1]
    return (
        f"first divergence: model/vectors/{rel} line {line}: expected {expected}, got {got}; "
        f"inputs {json.dumps(vector['in'], separators=(',', ':'))}; "
        f"sim time {get_sim_time(unit='ns'):.0f} ns; seed {cocotb.RANDOM_SEED}"
    )


def bench_test(function):
    """Declare a cocotb test that starts the clock and never ends on a pending pin write.

    A value assigned to a pin (``dut.x.value = 1``) is applied by the simulator only once
    the test awaits a trigger. With cocotb 2.1 and Icarus Verilog 14 the simulator crashes
    at exit (``Segmentation fault``) when the last test of a run returns, or raises, with
    such a write still pending: no trigger awaited after the assignment. cocotb's makefile
    then deletes results.xml, so every result of the run is lost, the passing tests and the
    first-divergence message with them. ``dot()`` below ends on two pin writes, and an
    assertion right after it raises in the same time step, so without this wrapper
    ``npu-eda sim --test test_dot_i8_golden_vectors`` crashes whether the test passes or not.

    The wrapper awaits one simulator time step after the test body, pass or fail: any
    awaited trigger applies the pending writes. The test keeps its function's name, the
    name results.xml and the Test table use.
    """

    @cocotb.test()
    @functools.wraps(function)
    async def wrapper(dut):
        cocotb.start_soon(Clock(dut.clk, CLOCK_NS, unit="ns").start())
        try:
            await function(dut)
        finally:
            await Timer(1, unit="step")

    return wrapper


async def reset(dut) -> None:
    """Hold reset for five cycles with every input low, then release it."""
    dut.rst_n.value = 0
    dut.in_valid.value = 0
    dut.in_last.value = 0
    dut.a.value = 0
    dut.b.value = 0
    await ClockCycles(dut.clk, 5)
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1


async def dot(dut, a: list[int], b: list[int]) -> tuple[int, bool]:
    """Drive one dot product (inputs change on the falling edge) and read the result.

    Returns:
        The signed accumulator and whether ``out_valid`` was high.
    """
    for index, (x, y) in enumerate(zip(a, b, strict=True)):
        await FallingEdge(dut.clk)
        dut.in_valid.value = 1
        dut.in_last.value = int(index == len(a) - 1)
        dut.a.value = x & 0xFF  # two's complement on the 8-bit port
        dut.b.value = y & 0xFF
    await FallingEdge(dut.clk)  # the rising edge in between took the last term
    dut.in_valid.value = 0
    dut.in_last.value = 0
    return dut.acc.value.to_signed(), dut.out_valid.value == 1


@bench_test
async def test_dot_i8_golden_vectors(dut):
    """Every dot_i8 golden vector, bit-exact."""
    await reset(dut)
    vectors = load(DOT_VECTORS)
    assert vectors, f"{DOT_VECTORS} holds no vectors"
    for line, vector in enumerate(vectors, start=1):
        got, valid = await dot(dut, vector["in"]["a"], vector["in"]["b"])
        if not valid or got != vector["out"]:
            shown = got if valid else "no out_valid pulse"
            raise AssertionError(divergence(DOT_VECTORS, line, vector, vector["out"], shown))
    dut._log.info("%d vectors of %s bit-exact", len(vectors), DOT_VECTORS.name)


@bench_test
async def test_reset_clears_the_outputs(dut):
    """After reset the lane reports nothing (VP row: reset values)."""
    await reset(dut)
    await FallingEdge(dut.clk)
    assert dut.out_valid.value == 0
    assert dut.acc.value.to_signed() == 0
