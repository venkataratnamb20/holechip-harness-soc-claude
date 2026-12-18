# SPDX-FileCopyrightText: © 2024 Tiny Tapeout
# SPDX-License-Identifier: Apache-2.0
"""Tile test of the SIM-1 pilot (tt_um_secure_iot_mcu), through the Tiny Tapeout pins only.

The tests drive the byte protocol of docs/design/tile-integration.md and compare the tile's
output bytes with the golden model's vectors, bit for bit. Nothing inside the tile is probed,
so the same file runs on the hardened netlist in the gate-level test.

Vector files are named by their whole project path in one string literal: ``npu-eda sim``
records the files named this way, and the G5 check ``golden_compared`` reads that record.
"""

from __future__ import annotations

import functools
import json
import random
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge
from cocotb.utils import get_sim_time


def project_file(rel: str) -> Path:
    """Find a project file from this test: in the project, or in a CI copy of the tile.

    Args:
        rel: Project-relative path such as ``model/vectors/aes_encrypt.jsonl``.

    Returns:
        The file's path.
    """
    for folder in Path(__file__).resolve().parents:
        if (folder / rel).is_file():
            return folder / rel
    raise FileNotFoundError(rel)


POINTWISE_VECTORS = project_file("model/vectors/pointwise_layer_i8.jsonl")
AES_VECTORS = project_file("model/vectors/aes_encrypt.jsonl")
REQUANTIZE_VECTORS = project_file("model/vectors/requantize.jsonl")
GEMM_VECTORS = project_file("model/vectors/gemm_i8.jsonl")

CLOCK_NS = 40  # clk_pilot, 25 MHz (Clock table of clock-reset.md)

# Opcodes of isa.md.
LOADW, MAC, AES, TEST = 0x60, 0x61, 0x62, 0x63
# Read-out selects of the TESTSEL register.
SEL_ACC, SEL_AES, SEL_BUF = 0, 1, 2

# uio pins (tile-integration.md).
IN_VALID, IN_READY, OUT_VALID, OUT_READY = 0x01, 0x02, 0x04, 0x08
ST_IDLE, ST_DONE, ST_TEST, TEST_MODE = 0x10, 0x20, 0x40, 0x80
UIO_OE = 0x76

PAIRS = 16  # weight and activation pairs in the 32-byte buffer
LANES = 4


def load(path: Path) -> list[dict]:
    """Read a JSON-lines vector file: one ``{"in": {...}, "out": ...}`` object per line."""
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def divergence(path: Path, line: int, where: str, expected: object, got: object, note: str) -> str:
    """The first-divergence message (bit-exact-compare skill)."""
    return (
        f"first divergence: model/vectors/{path.name} line {line}, {where}: "
        f"expected {expected}, got {got}; {note}; "
        f"sim time {get_sim_time(unit='ns'):.0f} ns; seed {cocotb.RANDOM_SEED}"
    )


class Host:
    """The host side of the pin protocol: what the demo board's microcontroller does.

    A byte moves on a rising clock edge where valid and ready are both high. The host changes
    its pins after a falling edge and samples the tile's pins there, so nothing races a flop.
    Every method returns just after a falling edge.
    """

    def __init__(self, dut, stall: random.Random | None = None):
        """Take the testbench and, for the back-pressure test, a seeded random source."""
        self.dut = dut
        self.stall = stall  # when set: random idle cycles before bytes (back-pressure test)
        self.uio = 0

    def _drive(self, set_bits: int = 0, clear_bits: int = 0) -> None:
        value = (self.uio | set_bits) & ~clear_bits
        if value != self.uio:
            self.uio = value
            self.dut.uio_in.value = value

    def pins(self) -> int:
        """The tile's uio outputs."""
        return self.dut.uio_out.value.to_unsigned()

    async def reset(self, test_mode: bool = False) -> None:
        """Hold reset for five cycles with every input driven, then release it."""
        self.uio = TEST_MODE if test_mode else 0
        self.dut.ena.value = 1
        self.dut.ui_in.value = 0
        self.dut.uio_in.value = self.uio
        self.dut.rst_n.value = 0
        await ClockCycles(self.dut.clk, 5)
        await FallingEdge(self.dut.clk)
        self.dut.rst_n.value = 1
        # Two cycles for the reset synchronizer, four for the tile to clear its lanes.
        await ClockCycles(self.dut.clk, 8)
        await FallingEdge(self.dut.clk)

    async def _until(self, mask: int) -> None:
        """Wait, on falling edges, until a uio output is high."""
        while not self.pins() & mask:
            await FallingEdge(self.dut.clk)

    async def _idle(self) -> None:
        if self.stall is not None and self.stall.random() < 0.3:
            for _ in range(self.stall.randint(1, 3)):
                await FallingEdge(self.dut.clk)

    async def put(self, data) -> None:
        """Send bytes to the tile."""
        for byte in data:
            await self._idle()
            self.dut.ui_in.value = byte & 0xFF
            self._drive(set_bits=IN_VALID)
            await self._until(IN_READY)
            await FallingEdge(self.dut.clk)  # the rising edge in between took the byte
            if self.stall is not None:
                self._drive(clear_bits=IN_VALID)
        self._drive(clear_bits=IN_VALID)

    async def get(self, count: int) -> list[int]:
        """Take bytes from the tile."""
        got: list[int] = []
        while len(got) < count:
            await self._idle()
            self._drive(set_bits=OUT_READY)
            await self._until(OUT_VALID)
            got.append(self.dut.uo_out.value.to_unsigned())
            await FallingEdge(self.dut.clk)  # the rising edge in between took the byte
            if self.stall is not None:
                self._drive(clear_bits=OUT_READY)
        self._drive(clear_bits=OUT_READY)
        return got

    async def done(self) -> int:
        """Wait until the tile is idle again and return its uio outputs."""
        await self._until(ST_IDLE)
        return self.pins()

    async def finish(self) -> None:
        """End a test: the tile is idle, offers nothing, and no pin write is left pending.

        A test that returns in the time step of its last pin write crashes Icarus at exit
        (cocotb 2.1 with Icarus 14), so every test ends here, two clock cycles later.
        """
        pins = await self.done()
        assert not pins & (OUT_VALID | ST_TEST), f"pins {pins:#04x} at the end of the test"
        await ClockCycles(self.dut.clk, 2)

    # ---------------------------------------------------------------- commands (isa.md)

    async def loadw(self, data) -> None:
        """PILOT.LOADW: byte count, bytes."""
        await self.put([LOADW, len(data), *data])

    async def mac(self, lanes: int, multiplier: int = 1 << 30, shift: int = 31) -> list[int]:
        """PILOT.MAC: lane count, multiplier (least significant byte first), shift."""
        await self.put([MAC, lanes, *multiplier.to_bytes(4, "little"), shift])
        return await self.get(lanes)

    async def aes(self, key: bytes, block: bytes) -> bytes:
        """PILOT.AES: 16 key bytes, 16 block bytes; 16 ciphertext bytes back."""
        await self.put([AES, *key, *block])
        return bytes(await self.get(16))

    async def test(self, select: int, count: int) -> list[int]:
        """PILOT.TEST: read-out select; the selected bytes back."""
        await self.put([TEST, select])
        return await self.get(count)

    async def accumulate(
        self,
        lane_terms: list[list[tuple[int, int]]],
        lanes: int = 0,
        multiplier: int = 1 << 30,
        shift: int = 31,
    ) -> list[int]:
        """Add each lane's (weight, activation) products to its accumulator.

        The terms go through the 32-byte buffer four per lane at a time: pair p of a load
        belongs to lane p modulo 4. Every load is followed by one PILOT.MAC, which adds the
        buffer's products: with lane count 0, which keeps the sums, for every load but the
        last, and with ``lanes`` for the last one. Returns the result bytes of the last step.
        """
        depth = max(len(terms) for terms in lane_terms)
        per_load = PAIRS // LANES
        starts = list(range(0, depth, per_load)) or [0]
        result: list[int] = []
        for start in starts:
            data: list[int] = []
            for index in range(start, min(start + per_load, depth)):
                for lane in range(LANES):
                    terms = lane_terms[lane] if lane < len(lane_terms) else []
                    data += terms[index] if index < len(terms) else (0, 0)
            while data and data[-1] == 0:
                data.pop()  # PILOT.LOADW fills the rest of the buffer with zeros
            await self.loadw(data)
            if start == starts[-1]:
                result = await self.mac(lanes, multiplier, shift)
            else:
                await self.mac(0)
        return result

    async def clear(self) -> None:
        """Clear the four accumulators: a requantised step on an empty buffer."""
        await self.loadw([])
        await self.mac(LANES)


def int8_terms(value: int) -> list[tuple[int, int]]:
    """Write an integer as a sum of INT8 x INT8 products.

    PILOT.MAC has no bias operand, so the host adds an INT32 bias (or builds any accumulator
    value) as extra products: 127 * q terms, then 1 * r.
    """
    sign = 1 if value >= 0 else -1
    rest = abs(value)
    terms: list[tuple[int, int]] = []
    while rest >= 127:
        factor = min(rest // 127, 127)
        terms.append((127, sign * factor))
        rest -= 127 * factor
    if rest:
        terms.append((1, sign * rest))
    return terms


def tile_test(function):
    """Declare a cocotb test that starts the clock and never ends in the step of a pin write.

    cocotb 2.1 with Icarus 14 crashes at exit when a test returns, or fails, in the time step
    of its last pin write; cocotb's makefile then deletes results.xml and the failure message
    is lost. Two clock cycles after the test body, pass or fail, avoid that.
    """

    @cocotb.test()
    @functools.wraps(function)
    async def wrapper(dut):
        cocotb.start_soon(Clock(dut.clk, CLOCK_NS, unit="ns").start())
        try:
            await function(dut)
        finally:
            await ClockCycles(dut.clk, 2)

    return wrapper


async def start(dut, stall: random.Random | None = None, test_mode: bool = False) -> Host:
    """Reset the tile and return its host."""
    host = Host(dut, stall)
    await host.reset(test_mode)
    return host


async def pointwise(host: Host, line: int, vector: dict, positions=None, channels=None) -> int:
    """Run one pointwise_layer_i8 vector through the tile and compare every output.

    Lanes are positions: up to four positions of one output channel share the channel's
    weights, bias, multiplier and shift. Returns the number of outputs compared.
    """
    inputs, expected = vector["in"], vector["out"]
    assert inputs["relu"], "the pilot always applies ReLU"
    x, weights = inputs["x"], inputs["weights"]
    compared = 0
    for channel in channels if channels is not None else range(len(weights[0])):
        bias = int8_terms(inputs["bias"][channel])
        column = [row[channel] for row in weights]
        rows = list(positions if positions is not None else range(len(x)))
        for first in range(0, len(rows), LANES):
            group = rows[first : first + LANES]
            got = await host.accumulate(
                [[*zip(column, x[p], strict=True), *bias] for p in group],
                len(group),
                inputs["multipliers"][channel],
                inputs["shifts"][channel],
            )
            for position, value in zip(group, got, strict=True):
                if value != expected[position][channel]:
                    note = (
                        f"bias {inputs['bias'][channel]}, multiplier "
                        f"{inputs['multipliers'][channel]}, shift {inputs['shifts'][channel]}, "
                        f"{len(column)} input channels"
                    )
                    where = f"position {position}, channel {channel}"
                    raise AssertionError(
                        divergence(
                            POINTWISE_VECTORS, line, where, expected[position][channel], value, note
                        )
                    )
                compared += 1
    return compared


@tile_test
async def test_reset_state(dut):
    """After reset the tile is idle: STATUS reads 0x1 on the pins and nothing is offered."""
    host = await start(dut)
    assert dut.uio_oe.value.to_unsigned() == UIO_OE
    pins = host.pins()
    assert pins & ST_IDLE and not pins & (ST_DONE | ST_TEST), f"STATUS pins {pins:#04x}"
    assert pins & IN_READY and not pins & OUT_VALID, f"handshake pins {pins:#04x}"
    assert not pins & ~UIO_OE & 0xFF, "an input pin is driven"
    await host.finish()


@tile_test
async def test_pointwise_layer_vectors(dut):
    """VP-041: every pointwise_layer_i8 vector after the first, bit-exact through the pins."""
    host = await start(dut)
    vectors = load(POINTWISE_VECTORS)
    assert len(vectors) > 1, f"{POINTWISE_VECTORS} holds no vectors"
    compared = 0
    for line, vector in enumerate(vectors[1:], start=2):
        compared += await pointwise(host, line, vector)
    dut._log.info("%d vectors, %d outputs bit-exact", len(vectors) - 1, compared)
    await host.finish()


@tile_test
async def test_pointwise_wl15_layer(dut):
    """VP-041: the first vector, the WL-15 layer (125 positions, 64 to 64 channels)."""
    host = await start(dut)
    vector = load(POINTWISE_VECTORS)[0]
    started = get_sim_time(unit="ns")
    compared = await pointwise(host, 1, vector)
    assert compared == len(vector["out"]) * len(vector["out"][0])
    cycles = (get_sim_time(unit="ns") - started) / CLOCK_NS
    dut._log.info("WL-15 layer: %d outputs bit-exact in %.0f clock cycles", compared, cycles)
    await host.finish()


@tile_test
async def test_aes128_vectors(dut):
    """VP-043: every AES-128 vector of aes_encrypt, bit-exact through the pins."""
    host = await start(dut)
    vectors = load(AES_VECTORS)
    compared = 0
    for line, vector in enumerate(vectors, start=1):
        key = bytes.fromhex(vector["in"]["key"])
        if len(key) != 16:
            continue  # the pilot core is AES-128 only (isa.md, PILOT.AES)
        got = await host.aes(key, bytes.fromhex(vector["in"]["block"]))
        if got.hex() != vector["out"]:
            note = f"inputs {json.dumps(vector['in'], separators=(',', ':'))}"
            raise AssertionError(
                divergence(AES_VECTORS, line, "ciphertext", vector["out"], got.hex(), note)
            )
        compared += 1
    assert compared, f"{AES_VECTORS} holds no AES-128 vector"
    dut._log.info("%d AES-128 vectors bit-exact", compared)
    await host.finish()


@tile_test
async def test_requantize_vectors(dut):
    """Requantisation corners: every requantize vector on lane 0, then ReLU.

    The accumulator is built from INT8 products. The tile clamps at zero (ReLU), so a negative
    golden output must read 0; every other output must equal the golden value.
    """
    host = await start(dut)
    vectors = load(REQUANTIZE_VECTORS)
    assert vectors, f"{REQUANTIZE_VECTORS} holds no vectors"
    for line, vector in enumerate(vectors, start=1):
        inputs = vector["in"]
        terms = int8_terms(inputs["acc"])
        (got,) = await host.accumulate([terms], 1, inputs["multiplier"], inputs["shift"])
        expected = max(vector["out"], 0)
        if got != expected:
            note = f"golden output {vector['out']} before ReLU; inputs {json.dumps(inputs)}"
            raise AssertionError(
                divergence(REQUANTIZE_VECTORS, line, "lane 0", expected, got, note)
            )
    dut._log.info("%d requantize vectors bit-exact after ReLU", len(vectors))
    await host.finish()


@tile_test
async def test_requantize_corners(dut):
    """Directed corners of the two roundings, the saturation and ReLU, worked by hand.

    high = floor((acc * m + 2^30) / 2^31); the result is high shifted right by s - 31 with
    ties away from zero, then clamped to 0..127 (numerics.md). With m = 2^30 the factor is
    2^(30 - s); with m = 2^31 - 1 and s = 31 it is just under one.
    """
    host = await start(dut)
    half, one = 1 << 30, (1 << 31) - 1
    corners = [
        (15, half, 31, 8),  # 7.5: the high multiply rounds the tie up
        (1, half, 31, 1),  # 0.5 rounds to 1
        (3, half, 32, 1),  # high 2, then 2 / 2 = 1
        (5, half, 32, 2),  # 1.25: high 3, then 1.5 rounds to 2 (the double rounding of TFLM)
        (6, half, 33, 1),  # 0.75: high 3, then 0.75 rounds to 1
        (10, half, 33, 1),  # 1.25: high 5, then 1.25 rounds to 1
        (127, one, 31, 127),  # the largest value that is not clamped
        (128, one, 31, 127),  # saturation
        (300, one, 31, 127),
        (-15, half, 31, 0),  # ReLU
        (-5, half, 32, 0),
        (0, half, 31, 0),
        (1 << 20, half, 51, 1),  # 2^20 * 2^-21 = 0.5: the shift rounds the tie away from zero
        ((1 << 20) - 2, half, 51, 0),  # just under one half
    ]
    for acc, multiplier, shift, expected in corners:
        (got,) = await host.accumulate([int8_terms(acc)], 1, multiplier, shift)
        assert got == expected, (
            f"requantize({acc}, {multiplier}, {shift}): expected {expected}, got {got}"
        )
    await host.finish()


@tile_test
async def test_accumulator_readout_gemm_vectors(dut):
    """REQ-DBG-002: the INT32 accumulators read in test mode equal the gemm_i8 vectors."""
    host = await start(dut)
    vectors = load(GEMM_VECTORS)
    assert vectors, f"{GEMM_VECTORS} holds no vectors"
    compared = 0
    for line, vector in enumerate(vectors, start=1):
        a, b, expected = vector["in"]["a"], vector["in"]["b"], vector["out"]
        cells = [(row, col) for col in range(len(b[0])) for row in range(len(a))]
        for first in range(0, len(cells), LANES):
            group = cells[first : first + LANES]
            await host.accumulate(
                [[*zip((w[col] for w in b), a[row], strict=True)] for row, col in group]
            )
            data = await host.test(SEL_ACC, 4 * LANES)
            pins = await host.done()
            assert pins & ST_DONE and not pins & ST_TEST, f"STATUS pins {pins:#04x}"
            for lane, (row, col) in enumerate(group):
                got = int.from_bytes(bytes(data[4 * lane : 4 * lane + 4]), "little", signed=True)
                if got != expected[row][col]:
                    note = f"{len(b)} terms, accumulator of lane {lane}"
                    where = f"row {row}, column {col}"
                    raise AssertionError(
                        divergence(GEMM_VECTORS, line, where, expected[row][col], got, note)
                    )
                compared += 1
            await host.clear()
    dut._log.info("%d vectors, %d accumulators bit-exact", len(vectors), compared)
    await host.finish()


@tile_test
async def test_buffer_march_and_state_readout(dut):
    """DFT plan: march the 32-byte buffer through PILOT.LOADW and PILOT.TEST; read the AES state."""
    host = await start(dut)
    walking = [1 << (index % 8) for index in range(32)]
    patterns = [[0x00] * 32, [0xFF] * 32, [0x55] * 32, [0xAA] * 32, walking]
    patterns.append([~value & 0xFF for value in walking])
    patterns.append(list(range(1, 33)))
    for pattern in patterns:
        await host.loadw(pattern)
        assert await host.test(SEL_BUF, 32) == pattern, "buffer read-out differs from the load"
        # The read-out leaves the buffer as it was: a second read gives the same bytes.
        assert await host.test(SEL_BUF, 32) == pattern, "the read-out changed the buffer"
    # A short load is followed by zeros; a count above 32 loads 32 bytes.
    await host.loadw([0xA5, 0x5A, 0xC3])
    assert await host.test(SEL_BUF, 32) == [0xA5, 0x5A, 0xC3] + [0] * 29
    await host.put([LOADW, 40, *range(100, 132)])
    assert await host.test(SEL_BUF, 32) == list(range(100, 132))
    # The AES state after an encryption is the ciphertext; reading it twice changes nothing.
    vector = load(AES_VECTORS)[0]
    key, block = bytes.fromhex(vector["in"]["key"]), bytes.fromhex(vector["in"]["block"])
    assert (await host.aes(key, block)).hex() == vector["out"]
    for _ in range(2):
        state = bytes(await host.test(SEL_AES, 16))
        assert state.hex() == vector["out"], f"AES state read-out {state.hex()}"
    await host.finish()


@tile_test
async def test_command_corners(dut):
    """Status pins, unknown opcodes, kept sums, and commands mixed between the two blocks."""
    host = await start(dut)
    # A byte that is not an opcode is ignored: the tile stays idle and reports nothing done.
    await host.put([0x00, 0x5F, 0x64, 0xFF])
    pins = await host.done()
    assert not pins & (ST_DONE | ST_TEST | OUT_VALID), f"pins {pins:#04x}"
    # PILOT.LOADW finishes and sets DONE.
    await host.loadw([3, 5])
    pins = await host.done()
    assert pins & ST_DONE and not pins & ST_TEST, f"pins {pins:#04x}"
    # Lane count 0 keeps the sums: 3 * 5 three times, read in test mode on lane 0.
    for _ in range(3):
        await host.mac(0)
    data = await host.test(SEL_ACC, 4 * LANES)
    assert data == [45] + [0] * 15, f"accumulators {data}"
    # An AES block in between leaves the accumulators alone.
    vector = load(AES_VECTORS)[0]
    key, block = bytes.fromhex(vector["in"]["key"]), bytes.fromhex(vector["in"]["block"])
    assert (await host.aes(key, block)).hex() == vector["out"]
    assert await host.test(SEL_ACC, 4 * LANES) == data
    # A requantised step adds the buffer once more (60), halves it (multiplier 2^30, shift 31)
    # and clears all four lanes.
    assert await host.mac(1) == [30], "requantised lane 0"
    assert await host.test(SEL_ACC, 4 * LANES) == [0] * 16, "accumulators after the step"
    # Reset in the middle of a command returns the tile to idle, and the AES state, which
    # then holds block bytes XOR key bytes, reads as zeros until an encryption has finished.
    await host.put([AES, *key, *block[:9]])
    await host.reset()
    pins = host.pins()
    assert pins & ST_IDLE and not pins & (ST_DONE | ST_TEST | OUT_VALID), f"pins {pins:#04x}"
    assert await host.test(SEL_AES, 16) == [0] * 16, "AES state readable after an aborted load"
    assert (await host.aes(key, block)).hex() == vector["out"]
    assert bytes(await host.test(SEL_AES, 16)).hex() == vector["out"]
    # The datasheet example (pilot/tt/docs/info.md): 3 * 5 halved is 7.5, which rounds to 8.
    await host.loadw([3, 5])
    assert await host.mac(1) == [8], "datasheet example"
    await host.finish()


@tile_test
async def test_handshake_stalls(dut):
    """The results do not depend on when the host offers or takes a byte (random stalls)."""
    host = await start(dut, stall=random.Random(cocotb.RANDOM_SEED))
    vectors = load(POINTWISE_VECTORS)
    for line in (2, 3, 4):
        await pointwise(host, line, vectors[line - 1])
    await pointwise(host, 1, vectors[0], positions=range(5), channels=range(2))
    compared = 0
    for line, vector in enumerate(load(AES_VECTORS), start=1):
        key = bytes.fromhex(vector["in"]["key"])
        if len(key) != 16 or compared == 4:
            continue
        got = await host.aes(key, bytes.fromhex(vector["in"]["block"]))
        if got.hex() != vector["out"]:
            note = f"inputs {json.dumps(vector['in'], separators=(',', ':'))}"
            raise AssertionError(
                divergence(AES_VECTORS, line, "ciphertext", vector["out"], got.hex(), note)
            )
        compared += 1
    await host.finish()


@tile_test
async def test_reset_release_and_test_mode(dut):
    """The reset is released two clock cycles after the pin; the test-mode pin bypasses that.

    A PILOT.TEST opcode is offered on the first rising edge after rst_n goes high and then
    withdrawn. In normal use the reset synchronizer still holds the tile in reset, so the
    byte is not taken; with the test-mode pin high the pin resets the tile directly, the
    byte is taken and STATUS.TEST rises while the tile waits for the select byte.
    """
    host = Host(dut)
    for test_mode in (False, True):
        mode = TEST_MODE if test_mode else 0
        dut.ena.value = 1
        dut.ui_in.value = TEST
        dut.uio_in.value = mode | IN_VALID
        dut.rst_n.value = 0
        await ClockCycles(dut.clk, 5)
        await FallingEdge(dut.clk)
        pins = host.pins()
        assert pins & ST_IDLE and not pins & (ST_DONE | ST_TEST | OUT_VALID), f"pins {pins:#04x}"
        dut.rst_n.value = 1
        await FallingEdge(dut.clk)  # the first rising edge after the release
        dut.uio_in.value = mode
        await ClockCycles(dut.clk, 6)
        await FallingEdge(dut.clk)
        taken = bool(host.pins() & ST_TEST)
        assert taken == test_mode, f"test_mode {test_mode}: byte taken {taken}"
    # The tile works with the test-mode pin high.
    await host.reset(test_mode=True)
    vector = load(AES_VECTORS)[0]
    key, block = bytes.fromhex(vector["in"]["key"]), bytes.fromhex(vector["in"]["block"])
    assert (await host.aes(key, block)).hex() == vector["out"]
    await host.finish()
