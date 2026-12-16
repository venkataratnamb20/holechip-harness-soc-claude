"""Integer matrix products: INT8 x INT8 and packed INT4 weights, INT32 accumulators.

Packed INT4 weights multiply INT8 activations (W4A8) or 16-bit activations
(W4A16, the CN-4K mode for 4-bit language models, REQ-NUM-003).

The accumulator width is checked before any arithmetic: a dot product of
length ``K`` of ``a_bits`` x ``b_bits`` signed values needs
:func:`required_acc_bits` bits, and a product that could overflow the
accumulator is refused instead of wrapping. INT4 weights are packed two per
byte, the first value in the low nibble.
"""

from __future__ import annotations

from collections.abc import Sequence

from npu_golden.quant import int_range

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


def gemm_w4a16(a: Matrix, packed_b: bytes, n: int, acc_bits: int = 32) -> list[list[int]]:
    """Multiply 16-bit activations by packed INT4 weights.

    An INT32 accumulator holds a dot product of up to K = 4096 worst-case
    INT16 x INT4 products; a longer K (the FFN down-projection of WL-01 has
    K = 8192) is refused, because the hardware runs it as two K passes whose
    partial sums the requantisation stage adds.

    Args:
        a: ``M x K`` signed 16-bit activations.
        packed_b: ``K x N`` INT4 weights, row-major, packed by :func:`pack_int4`.
        n: Output width ``N``.
        acc_bits: Accumulator width.

    Returns:
        The exact ``M x N`` product.

    Raises:
        ValueError: For ``n < 1``, an activation outside INT16, or the errors
            of :func:`gemm_i8` and :func:`unpack_int4`.
        OverflowError: When the accumulator is too narrow for K.
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    k = _check_matrix(a, "a")
    flat = unpack_int4(packed_b, k * n)
    weights = [flat[row * n : (row + 1) * n] for row in range(k)]
    return gemm_i8(a, weights, acc_bits=acc_bits, a_bits=16, b_bits=4)
