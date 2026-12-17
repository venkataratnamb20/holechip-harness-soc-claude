"""Integer matrix products: INT8 x INT8 and packed INT4 weights, INT32 accumulators.

The accumulator width is checked before any arithmetic: a dot product of
length ``K`` of ``a_bits`` x ``b_bits`` signed values needs
:func:`required_acc_bits` bits, and a product that could overflow the
accumulator is refused instead of wrapping. INT4 weights are packed two per
byte, the first value in the low nibble.
"""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

from npu_golden.quant import int_range, round_half_away

Matrix = Sequence[Sequence[int]]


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


#: Accumulator width of the pilot tile's W4A8 MAC slice (REQ-NUM-008).
PILOT_ACC_BITS = 24
#: Width of a group scale: unsigned 8-bit (the per-column real scale is applied at requantisation).
GROUP_SCALE_BITS = 8


def required_group_acc_bits(
    k: int, group: int, scale_bits: int = GROUP_SCALE_BITS, a_bits: int = 8, b_bits: int = 4
) -> int:
    """Return the signed accumulator width of a group-scaled dot product.

    Each group of ``group`` products is summed, multiplied by its unsigned
    ``scale_bits`` scale and added to the accumulator.

    Args:
        k: Dot-product length, a multiple of ``group``.
        group: Group size along K.
        scale_bits: Width of the unsigned group scale.
        a_bits: Width of the activations.
        b_bits: Width of the weights.

    Returns:
        The smallest signed width that holds the worst case, all products at
        the most negative values and every scale at its maximum.

    Raises:
        ValueError: When ``k`` or ``group`` is less than 1 or ``k`` is not a
            multiple of ``group``.
    """
    if group < 1 or k < 1 or k % group:
        raise ValueError(f"k = {k} must be a positive multiple of the group {group}")
    worst = (k << (a_bits + b_bits - 2)) * ((1 << scale_bits) - 1)
    return worst.bit_length() + 1


def gemm_w4a8_grouped(
    a: Matrix,
    packed_b: bytes,
    scales: Matrix,
    n: int,
    group: int = 32,
    acc_bits: int = 32,
) -> list[list[int]]:
    """Multiply INT8 activations by packed INT4 weights with a scale per group of K.

    ``out[i][j] = sum_g scales[g][j] * sum_{k in group g} a[i][k] * w[k][j]``,
    the 4-bit group-wise format of REQ-NUM-002 (group size 32 by default).

    Args:
        a: ``M x K`` INT8 activations.
        packed_b: ``K x N`` INT4 weights, row-major, packed by :func:`pack_int4`.
        scales: ``(K / group) x N`` unsigned 8-bit group scales.
        n: Output width ``N``.
        group: Group size along K.
        acc_bits: Accumulator width.

    Returns:
        The exact ``M x N`` scaled product.

    Raises:
        ValueError: For ``n < 1``, K not a multiple of the group, scales of the
            wrong shape or outside UINT8, or the errors of :func:`gemm_i8`.
        OverflowError: When the accumulator is narrower than the product needs.
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    k = _check_matrix(a, "a")
    if k % group:
        raise ValueError(f"K = {k} is not a multiple of the group {group}")
    groups = k // group
    if len(scales) != groups or any(len(row) != n for row in scales):
        raise ValueError(f"scales must be {groups} x {n} (groups x N)")
    low, high = int_range(GROUP_SCALE_BITS, signed=False)
    bad = next((s for row in scales for s in row if not low <= s <= high), None)
    if bad is not None:
        raise ValueError(f"scales holds {bad}, outside UINT{GROUP_SCALE_BITS} ({low}..{high})")
    needed = required_group_acc_bits(k, group)
    if needed > acc_bits:
        raise OverflowError(f"K = {k} needs {needed} bits; the accumulator has {acc_bits}")
    flat = unpack_int4(packed_b, k * n)
    weights = [flat[row * n : (row + 1) * n] for row in range(k)]
    out = [[0] * n for _ in a]
    for g in range(groups):
        rows = slice(g * group, (g + 1) * group)
        partial = gemm_i8([row[rows] for row in a], weights[rows], b_bits=4)
        for i, prow in enumerate(partial):
            for j, value in enumerate(prow):
                out[i][j] += value * scales[g][j]
    return out


def gemm_grouped_ref(a: Matrix, weights: Matrix, scales: Matrix, group: int) -> list[list[float]]:
    """Float reference of the group-scaled product.

    Args:
        a: ``M x K`` activations.
        weights: ``K x N`` weights (unpacked).
        scales: ``(K / group) x N`` group scales.
        group: Group size along K.

    Returns:
        The scaled product computed in floating point.
    """
    n = len(weights[0])
    return [
        [
            sum(float(row[k]) * weights[k][j] * scales[k // group][j] for k in range(len(row)))
            for j in range(n)
        ]
        for row in a
    ]


def gemm_w4a8_pilot(a: Matrix, packed_b: bytes, n: int) -> list[list[int]]:
    """The pilot tile's W4A8 product with its 24-bit accumulator (REQ-NUM-008).

    Args:
        a: ``M x K`` INT8 activations.
        packed_b: ``K x N`` INT4 weights packed by :func:`pack_int4`.
        n: Output width ``N``.

    Returns:
        The exact ``M x N`` product.

    Raises:
        ValueError: As :func:`gemm_w4a8`.
        OverflowError: When K needs more than 24 accumulator bits.
    """
    return gemm_w4a8(a, packed_b, n, acc_bits=PILOT_ACC_BITS)


#: Largest spread of group scales within one output column that the UINT8
#: encoding is specified for: ``max / min <= GROUP_SCALE_RANGE`` keeps every code
#: at 16 or more, so each decoded scale is within 3.2 % of the released one.
GROUP_SCALE_RANGE = 16


def encode_group_scales(scales: Sequence[float]) -> tuple[list[int], float]:
    """Encode one output column's group scales as UINT8 factors of a column scale.

    The compiler keeps the released model's per-group scales ``s_g`` (BF16) of
    one output column as ``q_g = round_half_away(255 * s_g / max(s))`` and
    folds ``max(s) / 255`` into the column's requantisation multiplier; the
    datapath multiplies each group's partial sum by ``q_g``
    (:func:`gemm_w4a8_grouped`).

    Args:
        scales: Positive group scales of one output column.

    Returns:
        ``(codes, column_scale)`` with ``codes`` in ``1..255``.

    Raises:
        ValueError: For an empty column, a scale that is not positive, or a
            spread above :data:`GROUP_SCALE_RANGE`.
    """
    if not scales or min(scales) <= 0:
        raise ValueError("a column needs at least one group scale, all positive")
    top = max(scales)
    if top / min(scales) > GROUP_SCALE_RANGE:
        raise ValueError(
            f"group scales spread {top / min(scales):.3g} x; the encoding is specified "
            f"for at most {GROUP_SCALE_RANGE} x"
        )
    codes = [round_half_away(Fraction(s) * 255 / Fraction(top)) for s in scales]
    return codes, top / 255


def group_scale_error(scales: Sequence[float], codes: Sequence[int], column: float) -> float:
    """Return the worst relative error of the decoded group scales.

    Args:
        scales: Released group scales.
        codes: Their UINT8 codes.
        column: The column scale.

    Returns:
        ``max |q_g * column - s_g| / s_g``.
    """
    return max(abs(q * column - s) / s for s, q in zip(scales, codes, strict=True))


def gemm_pv_u16(p: Matrix, v: Matrix, acc_bits: int = 32) -> list[list[int]]:
    """Probability-value product: UINT16 probability rows times INT8 values, exact.

    The SOFTMAX command writes UINT16 probabilities (``2**-16`` steps) and the
    array multiplies them by the INT8 value rows of the KV cache. The array's
    activation port takes an unsigned-byte mode, so a GEMM with ``afmt`` UINT16
    runs as two passes, high byte then low byte:
    ``P @ V = 256 * (P_hi @ V) + P_lo @ V``, which is exact. Because a row of
    probabilities sums to about ``2**16``, ``|sum_k p_k v_k| <= sum(p) * 128``,
    and the accumulator width is checked against each row's actual sum, not
    against ``K`` worst-case products.

    Args:
        p: ``M x K`` UINT16 probabilities.
        v: ``K x N`` INT8 values.
        acc_bits: Accumulator width.

    Returns:
        The exact ``M x N`` product.

    Raises:
        ValueError: For a malformed matrix, mismatched inner dimensions or
            values outside UINT16 or INT8.
        OverflowError: When a row's sum times 128 does not fit the accumulator.
    """
    k = _check_matrix(p, "p")
    n = _check_matrix(v, "v")
    if len(v) != k:
        raise ValueError(f"inner dimensions differ: {k} != {len(v)}")
    low, high = int_range(16, signed=False)
    bad = next((x for row in p for x in row if not low <= x <= high), None)
    if bad is not None:
        raise ValueError(f"p holds {bad}, outside UINT16 ({low}..{high})")
    _check_values([x for row in v for x in row], 8, "v")
    needed = (max(sum(row) for row in p) << 7).bit_length() + 1
    if needed > acc_bits:
        raise OverflowError(f"a row sum needs {needed} bits; the accumulator has {acc_bits}")
    columns = [[row[j] for row in v] for j in range(n)]
    return [[sum(a * b for a, b in zip(row, col, strict=True)) for col in columns] for row in p]


def split_u16(p: Matrix) -> tuple[list[list[int]], list[list[int]]]:
    """Split UINT16 probabilities into the high and low bytes the two array passes use.

    Args:
        p: UINT16 matrix.

    Returns:
        ``(high, low)`` with ``p = 256 * high + low`` element by element.
    """
    return [[x >> 8 for x in row] for row in p], [[x & 0xFF for x in row] for row in p]
