"""Matrix products of the CN-4K array: integer modes and FP16.

Integer modes (exact):

* INT8 x INT8 (:func:`gemm_i8`) and packed INT4 weights by INT8 activations
  (:func:`gemm_w4a8`), INT32 accumulators;
* INT4 weights by 16-bit activations (W4A16, REQ-NUM-003) with per-channel
  scales (:func:`gemm_w4a16`) or with one 15-bit scale per group of 128
  weights along K (:func:`gemm_w4a16_grouped`, the language-model mode);
* 16-bit attention operands (:func:`gemm_i16`): INT16 queries by INT16 keys,
  and UINT16 probabilities by INT16 values, computed by the 9 x 9-bit PE
  multipliers in four byte passes.

The PEs accumulate one 64-deep K tile in INT32; the read-out stage of the
array adds the tiles (and applies the group scales) in a 48-bit accumulator,
so the integer modes refuse a product that needs more than 48 bits instead of
wrapping. The width is checked before any arithmetic: a dot product of length
``K`` of ``a_bits`` x ``b_bits`` signed values needs :func:`required_acc_bits`
bits. INT4 weights are packed two per byte, the first value in the low nibble.

FP16 mode (:func:`gemm_fp16`, REQ-NUM-004): IEEE binary16 operands as bit
patterns, products exact in binary32, and a fixed binary32 summation order
that the RTL reproduces (see the function).
"""

from __future__ import annotations

import math
import struct
from collections.abc import Sequence
from fractions import Fraction

from npu_golden.quant import int_range

Matrix = Sequence[Sequence[int]]

#: Width of the read-out accumulator that adds K tiles and group scales.
ACC48 = 48
#: K-tile depth: the 64 PE rows of the array.
K_TILE = 64
#: Weights per group scale in the group-scaled W4A16 mode.
GROUP = 128
_SCALE_MAX = (1 << 15) - 1


def required_acc_bits(k: int, a_bits: int = 8, b_bits: int = 8) -> int:
    """Return the signed accumulator width a length-K dot product needs.

    Args:
        k: Dot-product length (the inner dimension).
        a_bits: Width of the left operand.
        b_bits: Width of the right operand.

    Returns:
        The smallest signed width that holds ``k`` products of the most
        negative values, for example 16 bits for one INT8 x INT8 product.

    Raises:
        ValueError: When ``k`` is less than 1.
    """
    if k < 1:
        raise ValueError("k must be >= 1")
    worst = k << (a_bits + b_bits - 2)
    return worst.bit_length() + 1


def _check_values(values: Sequence[int], bits: int, name: str) -> None:
    """Raise ValueError when a value does not fit a signed format."""
    low, high = int_range(bits)
    bad = next((v for v in values if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"{name} holds {bad}, outside INT{bits} ({low}..{high})")


def _check_matrix(matrix: Matrix, name: str) -> int:
    """Return the column count of a rectangular, non-empty matrix."""
    if not matrix or not matrix[0] or any(len(row) != len(matrix[0]) for row in matrix):
        raise ValueError(f"{name} must be a non-empty matrix with rows of equal length")
    return len(matrix[0])


def gemm_i8(
    a: Matrix, b: Matrix, acc_bits: int = 32, a_bits: int = 8, b_bits: int = 8
) -> list[list[int]]:
    """Multiply an ``M x K`` by a ``K x N`` integer matrix.

    Args:
        a: Left operand (activations), ``a_bits`` signed values.
        b: Right operand (weights), ``b_bits`` signed values.
        acc_bits: Accumulator width.
        a_bits: Width of ``a``.
        b_bits: Width of ``b``.

    Returns:
        The exact ``M x N`` product.

    Raises:
        ValueError: For a malformed matrix, mismatched inner dimensions or an
            operand outside its format.
        OverflowError: When the accumulator is narrower than the product needs.
    """
    k = _check_matrix(a, "a")
    n = _check_matrix(b, "b")
    if len(b) != k:
        raise ValueError(f"inner dimensions differ: {k} != {len(b)}")
    _check_values([v for row in a for v in row], a_bits, "a")
    _check_values([v for row in b for v in row], b_bits, "b")
    needed = required_acc_bits(k, a_bits, b_bits)
    if needed > acc_bits:
        raise OverflowError(f"K = {k} needs {needed} bits; the accumulator has {acc_bits}")
    columns = [[row[j] for row in b] for j in range(n)]
    return [[sum(x * w for x, w in zip(row, col, strict=True)) for col in columns] for row in a]


def gemm_ref(a: Matrix, b: Matrix) -> list[list[float]]:
    """Float reference product (exact for integer inputs of this size).

    Args:
        a: Left operand.
        b: Right operand.

    Returns:
        The product computed in floating point.
    """
    columns = [[float(row[j]) for row in b] for j in range(len(b[0]))]
    return [
        [sum(float(x) * w for x, w in zip(row, col, strict=True)) for col in columns] for row in a
    ]


def pack_int4(values: Sequence[int]) -> bytes:
    """Pack signed 4-bit values two per byte, the first in the low nibble.

    Args:
        values: Values in ``-8..7``; an odd count is padded with zero.

    Returns:
        The packed bytes.

    Raises:
        ValueError: For a value outside ``-8..7``.
    """
    _check_values(values, 4, "values")
    nibbles = [v & 0xF for v in values] + ([0] if len(values) % 2 else [])
    return bytes(lo | (hi << 4) for lo, hi in zip(nibbles[::2], nibbles[1::2], strict=True))


def unpack_int4(data: bytes, count: int) -> list[int]:
    """Unpack ``count`` signed 4-bit values packed by :func:`pack_int4`.

    Args:
        data: Packed bytes.
        count: Number of values to return.

    Returns:
        The values in packing order.

    Raises:
        ValueError: When ``count`` exceeds two values per byte.
    """
    if count > 2 * len(data):
        raise ValueError(f"{count} values do not fit in {len(data)} bytes")
    nibbles = [n for byte in data for n in (byte & 0xF, byte >> 4)]
    return [n - 16 if n >= 8 else n for n in nibbles[:count]]


def gemm_w4a8(a: Matrix, packed_b: bytes, n: int, acc_bits: int = 32) -> list[list[int]]:
    """Multiply INT8 activations by packed INT4 weights.

    Args:
        a: ``M x K`` INT8 activations.
        packed_b: ``K x N`` INT4 weights, row-major, packed by :func:`pack_int4`.
        n: Output width ``N``.
        acc_bits: Accumulator width.

    Returns:
        The exact ``M x N`` product.

    Raises:
        ValueError: For ``n < 1`` or the errors of :func:`gemm_i8` and
            :func:`unpack_int4`.
        OverflowError: When the accumulator is too narrow.
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    k = _check_matrix(a, "a")
    flat = unpack_int4(packed_b, k * n)
    weights = [flat[row * n : (row + 1) * n] for row in range(k)]
    return gemm_i8(a, weights, acc_bits=acc_bits, b_bits=4)


def _unpacked(a: Matrix, packed_b: bytes, n: int) -> tuple[int, list[list[int]]]:
    """Return ``(K, K x N weights)`` of a packed INT4 operand."""
    if n < 1:
        raise ValueError("n must be >= 1")
    k = _check_matrix(a, "a")
    flat = unpack_int4(packed_b, k * n)
    return k, [flat[row * n : (row + 1) * n] for row in range(k)]


def gemm_w4a16(a: Matrix, packed_b: bytes, n: int, acc_bits: int = ACC48) -> list[list[int]]:
    """Multiply 16-bit activations by packed INT4 weights (per-channel scales).

    Each PE forms one INT16 x INT4 product per cycle from its 9 x 9-bit
    multiplier split in two (the signed high byte and the unsigned low byte
    of the activation, each by the 4-bit weight), so W4A16 runs at the INT8
    MAC rate. The K tiles add in the 48-bit read-out accumulator: K = 8192
    needs 33 bits, so the longest reduction of the workloads needs no split.

    Args:
        a: ``M x K`` signed 16-bit activations.
        packed_b: ``K x N`` INT4 weights, row-major, packed by :func:`pack_int4`.
        n: Output width ``N``.
        acc_bits: Accumulator width (48 in the CN-4K read-out stage).

    Returns:
        The exact ``M x N`` product.

    Raises:
        ValueError: For ``n < 1``, an activation outside INT16, or the errors
            of :func:`gemm_i8` and :func:`unpack_int4`.
        OverflowError: When the accumulator is too narrow for K.
    """
    _, weights = _unpacked(a, packed_b, n)
    return gemm_i8(a, weights, acc_bits=acc_bits, a_bits=16, b_bits=4)


def grouped_acc_bits(k: int, group: int = GROUP) -> int:
    """Return the accumulator width a group-scaled W4A16 dot product needs.

    Args:
        k: Dot-product length.
        group: Weights per scale.

    Returns:
        Bits of ``ceil(k / group)`` groups of a group partial sum (INT16 x
        INT4 over ``group`` terms) times a 15-bit unsigned scale.

    Raises:
        ValueError: For ``k`` or ``group`` below 1.
    """
    if group < 1:
        raise ValueError("group must be >= 1")
    if k < 1:
        raise ValueError("k must be >= 1")
    worst = math.ceil(k / group) * (min(k, group) << 18) * _SCALE_MAX
    return worst.bit_length() + 1


def gemm_w4a16_grouped(
    a: Matrix,
    packed_b: bytes,
    scales: Matrix,
    n: int,
    group: int = GROUP,
    acc_bits: int = ACC48,
) -> list[list[int]]:
    """Multiply 16-bit activations by group-scaled packed INT4 weights.

    The weight ``w[k][j]`` stands for ``w[k][j] * scales[k // group][j] /
    2**15`` times a per-channel scale that the requantisation multiplier
    holds. The PEs accumulate each group's partial sum exactly (two 64-deep K
    tiles per group of 128), and the read-out stage multiplies it by the
    group's 15-bit scale and adds it into the 48-bit accumulator:
    ``out[m][j] = sum_g scales[g][j] * sum_{k in g} a[m][k] * w[k][j]``.

    Args:
        a: ``M x K`` signed 16-bit activations.
        packed_b: ``K x N`` INT4 weights, row-major, packed by :func:`pack_int4`.
        scales: ``ceil(K / group) x N`` unsigned 15-bit scales (1..32767).
        n: Output width ``N``.
        group: Weights per scale along K.
        acc_bits: Accumulator width.

    Returns:
        The exact ``M x N`` result.

    Raises:
        ValueError: For a bad shape, an operand outside its format or a scale
            outside 1..32767.
        OverflowError: When ``acc_bits`` is narrower than the result needs.
    """
    k, weights = _unpacked(a, packed_b, n)
    groups = math.ceil(k / group)
    if len(scales) != groups or any(len(row) != n for row in scales):
        raise ValueError(f"scales must be {groups} x {n} for K = {k} and group {group}")
    bad = next((s for row in scales for s in row if not 1 <= s <= _SCALE_MAX), None)
    if bad is not None:
        raise ValueError(f"scales holds {bad}, outside 1..{_SCALE_MAX}")
    _check_values([v for row in a for v in row], 16, "a")
    needed = grouped_acc_bits(k, group)
    if needed > acc_bits:
        raise OverflowError(f"K = {k} needs {needed} bits; the accumulator has {acc_bits}")
    out = []
    for row in a:
        values = []
        for j in range(n):
            total = 0
            for g in range(groups):
                lo, hi = g * group, min(k, (g + 1) * group)
                partial = sum(row[t] * weights[t][j] for t in range(lo, hi))
                total += scales[g][j] * partial
            values.append(total)
        out.append(values)
    return out


def grouped_ref(
    a: Matrix, weights: Matrix, scales: Matrix, group: int = GROUP
) -> list[list[float]]:
    """Float reference of :func:`gemm_w4a16_grouped` with unpacked weights.

    Args:
        a: ``M x K`` activations.
        weights: ``K x N`` INT4 weights.
        scales: Group scales.
        group: Weights per scale.

    Returns:
        ``sum_k a[m][k] * w[k][j] * scales[k // group][j]`` in floating point.
    """
    n = len(weights[0])
    return [
        [
            sum(float(x) * weights[t][j] * scales[t // group][j] for t, x in enumerate(row))
            for j in range(n)
        ]
        for row in a
    ]


def _bytes_of(value: int, unsigned: bool) -> tuple[int, int]:
    """Split a 16-bit value into ``(high, low)``: high signed (or unsigned), low 0..255."""
    return (value >> 8) if not unsigned else (value >> 8) & 0xFF, value & 0xFF


def gemm_i16(
    a: Matrix, b: Matrix, a_unsigned: bool = False, acc_bits: int = ACC48
) -> list[list[int]]:
    """Multiply 16-bit attention operands in four byte passes.

    ``a`` is INT16 (queries) or, with ``a_unsigned``, UINT16 (softmax
    probabilities); ``b`` is INT16 (keys or values). Each operand splits into
    a high byte (signed for INT16) and an unsigned low byte; the 9 x 9-bit
    signed PE multipliers take signed and unsigned bytes alike, so the array
    computes ``hi*hi << 16``, ``hi*lo << 8``, ``lo*hi << 8`` and ``lo*lo`` as
    four INT32 tile passes (a quarter of the INT8 MAC rate), and the 48-bit
    read-out accumulator adds them shifted. The result equals the exact
    product.

    Args:
        a: ``M x K`` INT16 or UINT16 values.
        b: ``K x N`` INT16 values.
        a_unsigned: ``a`` is UINT16.
        acc_bits: Accumulator width.

    Returns:
        The exact ``M x N`` product.

    Raises:
        ValueError: For a malformed matrix, mismatched inner dimensions or an
            operand outside its format.
        OverflowError: When the accumulator is too narrow.
    """
    k = _check_matrix(a, "a")
    n = _check_matrix(b, "b")
    if len(b) != k:
        raise ValueError(f"inner dimensions differ: {k} != {len(b)}")
    flat_a = [v for row in a for v in row]
    if a_unsigned:
        low, high = int_range(16, signed=False)
        bad = next((v for v in flat_a if not low <= v <= high), None)
        if bad is not None:
            raise ValueError(f"a holds {bad}, outside UINT16 ({low}..{high})")
    else:
        _check_values(flat_a, 16, "a")
    _check_values([v for row in b for v in row], 16, "b")
    needed = required_acc_bits(k, 17 if a_unsigned else 16, 16)
    if needed > acc_bits:
        raise OverflowError(f"K = {k} needs {needed} bits; the accumulator has {acc_bits}")
    split_a = [[_bytes_of(v, a_unsigned) for v in row] for row in a]
    split_b = [[_bytes_of(v, False) for v in row] for row in b]
    out = [[0] * n for _ in a]
    for ia, shift_a in ((0, 8), (1, 0)):
        for ib, shift_b in ((0, 8), (1, 0)):
            for m, row in enumerate(split_a):
                for j in range(n):
                    tile = sum(row[t][ia] * split_b[t][j][ib] for t in range(k))
                    out[m][j] += tile << (shift_a + shift_b)
    return out


# --- FP16 -----------------------------------------------------------------


def _f32(value: float) -> float:
    """Round a double to binary32, ties to even.

    Double rounding through binary64 is innocuous for one addition of two
    binary32 values (53 >= 2 * 24 + 2), so ``_f32(x + y)`` is the correctly
    rounded binary32 sum.
    """
    result = struct.unpack("<f", struct.pack("<f", value))[0]
    if math.isinf(result):
        raise OverflowError("the binary32 accumulator overflowed")
    return result


def f16_value(bits: int) -> float:
    """Return the value of a finite binary16 bit pattern.

    Args:
        bits: ``0..0xFFFF``.

    Returns:
        The value.

    Raises:
        ValueError: For a pattern outside 16 bits, an infinity or a NaN.
    """
    if not 0 <= bits <= 0xFFFF:
        raise ValueError(f"{bits} is not a 16-bit pattern")
    value = struct.unpack("<e", struct.pack("<H", bits))[0]
    if not math.isfinite(value):
        raise ValueError(f"0x{bits:04x} is an infinity or a NaN")
    return value


def f16_bits(value: float) -> int:
    """Return the binary16 bit pattern nearest a float (ties to even)."""
    return struct.unpack("<H", struct.pack("<e", value))[0]


def f32_bits(value: float) -> int:
    """Return the binary32 bit pattern of a binary32 value."""
    return struct.unpack("<I", struct.pack("<f", value))[0]


def gemm_fp16(a: Matrix, b: Matrix) -> list[list[int]]:
    """Multiply binary16 matrices with binary32 accumulation in a fixed order.

    Two neighbouring PEs of a column share one binary16 multiplier pair and
    one binary32 adder, so FP16 runs at half the INT8 MAC rate. Products of
    two binary16 values are exact in binary32 (22 significand bits). Order,
    for each output: within each 64-deep K tile, the pair sum
    ``s_i = f32(p[2i] + p[2i+1])`` enters the column's running sum
    ``c = f32(c + s_i)`` from the top PE pair down (``c`` starts at +0); the
    read-out stage adds the tiles in K order, ``acc = f32(acc + c)`` from +0.
    An odd tail pairs its last product with +0.

    Args:
        a: ``M x K`` binary16 bit patterns.
        b: ``K x N`` binary16 bit patterns.

    Returns:
        ``M x N`` binary32 bit patterns.

    Raises:
        ValueError: For a malformed matrix, mismatched inner dimensions, or an
            infinity, NaN or non-16-bit pattern.
        OverflowError: When the binary32 accumulator overflows.
    """
    k = _check_matrix(a, "a")
    n = _check_matrix(b, "b")
    if len(b) != k:
        raise ValueError(f"inner dimensions differ: {k} != {len(b)}")
    av = [[f16_value(v) for v in row] for row in a]
    bv = [[f16_value(v) for v in row] for row in b]
    out = []
    for row in av:
        values = []
        for j in range(n):
            acc = 0.0
            for start in range(0, k, K_TILE):
                column = 0.0
                for t in range(start, min(start + K_TILE, k), 2):
                    first = row[t] * bv[t][j]
                    second = row[t + 1] * bv[t + 1][j] if t + 1 < min(start + K_TILE, k) else 0.0
                    column = _f32(column + _f32(first + second))
                acc = _f32(acc + column)
            values.append(f32_bits(acc))
        out.append(values)
    return out


def fp16_dot_error(a_row: Sequence[int], b_col: Sequence[int], out_bits: int) -> float:
    """Return the error of one FP16 dot product relative to its absolute sum.

    Args:
        a_row: Binary16 patterns of one row.
        b_col: Binary16 patterns of one column.
        out_bits: The binary32 pattern :func:`gemm_fp16` returned.

    Returns:
        ``|out - exact| / sum |a_k * b_k|`` (0 when every product is zero),
        the metric the FP16 Numerics row bounds.
    """
    exact = sum(
        (
            Fraction(f16_value(x)) * Fraction(f16_value(w))
            for x, w in zip(a_row, b_col, strict=True)
        ),
        Fraction(0),
    )
    scale = sum(
        (
            abs(Fraction(f16_value(x)) * Fraction(f16_value(w)))
            for x, w in zip(a_row, b_col, strict=True)
        ),
        Fraction(0),
    )
    got = Fraction(struct.unpack("<f", struct.pack("<I", out_bits))[0])
    return 0.0 if scale == 0 else float(abs(got - exact) / scale)
