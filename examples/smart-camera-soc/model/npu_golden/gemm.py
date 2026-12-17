"""Integer matrix products with checked accumulators.

The accumulator width is checked before any arithmetic: a dot product of
length ``K`` of ``a_bits`` x ``b_bits`` signed values needs
:func:`required_acc_bits` bits (:func:`required_acc_bits_mixed` when the left
operand is unsigned), and a product that could overflow the accumulator is
refused instead of wrapping. SCS-1 has no INT4 weights (ADR-0004).

* :func:`gemm_i8`: INT8 x INT8 into INT32 (C2PSA query-key products, the
  ResNet50 classifier, every pointwise layer seen as a matrix product).
* :func:`gemm_u16i8`: UINT16 probabilities x INT8 values (C2PSA
  attention-value product over 400 tokens). The array runs it as two UINT8
  passes, the high and the low byte of each probability (:func:`u16_passes`),
  each into INT32; the post-processing unit combines ``(high << 8) + low`` in
  its 40-bit register. The result is the exact product.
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


def required_acc_bits_mixed(k: int, a_bits: int, b_bits: int, a_signed: bool = True) -> int:
    """Return the signed accumulator width for a dot product with a possibly unsigned left operand.

    Args:
        k: Dot-product length.
        a_bits: Width of the left operand (activations, image pixels, probabilities).
        b_bits: Width of the signed right operand (weights, values).
        a_signed: Whether the left operand is signed.

    Returns:
        The smallest signed width holding ``k`` products of the largest
        magnitudes: ``(k * |a|max * |b|max).bit_length() + 1``.

    Raises:
        ValueError: When ``k`` is less than 1.
    """
    if k < 1:
        raise ValueError("k must be >= 1")
    a_max = (1 << (a_bits - 1)) if a_signed else (1 << a_bits) - 1
    return (k * a_max * (1 << (b_bits - 1))).bit_length() + 1


def _check_values(values: Sequence[int], bits: int, name: str, signed: bool = True) -> None:
    """Raise ValueError when a value does not fit an integer format."""
    low, high = int_range(bits, signed)
    bad = next((v for v in values if not low <= v <= high), None)
    if bad is not None:
        kind = "INT" if signed else "UINT"
        raise ValueError(f"{name} holds {bad}, outside {kind}{bits} ({low}..{high})")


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


def u16_passes(p: Matrix, v: Matrix) -> tuple[list[list[int]], list[list[int]]]:
    """Return the two UINT8 passes of a UINT16 x INT8 product.

    Args:
        p: ``M x K`` UINT16 matrix (probabilities in units of 1/65536).
        v: ``K x N`` INT8 matrix.

    Returns:
        ``(high, low)``: the products of the high bytes and of the low bytes
        of ``p`` with ``v``, each exact and within INT32 for ``K <= 2**15``.

    Raises:
        ValueError: For malformed matrices or values outside their formats.
        OverflowError: When a pass does not fit INT32.
    """
    k = _check_matrix(p, "p")
    n = _check_matrix(v, "v")
    if len(v) != k:
        raise ValueError(f"inner dimensions differ: {k} != {len(v)}")
    _check_values([x for row in p for x in row], 16, "p", signed=False)
    _check_values([x for row in v for x in row], 8, "v")
    needed = required_acc_bits_mixed(k, 8, 8, a_signed=False)
    if needed > 32:
        raise OverflowError(f"K = {k} needs {needed} bits per UINT8 pass; the array has 32")
    columns = [[row[j] for row in v] for j in range(n)]

    def product(rows: list[list[int]]) -> list[list[int]]:
        return [
            [sum(x * w for x, w in zip(row, col, strict=True)) for col in columns] for row in rows
        ]

    high = product([[x >> 8 for x in row] for row in p])
    low = product([[x & 0xFF for x in row] for row in p])
    return high, low


def gemm_u16i8(p: Matrix, v: Matrix, acc_bits: int = 40) -> list[list[int]]:
    """Multiply UINT16 probabilities by INT8 values (attention-value product).

    Args:
        p: ``M x K`` UINT16 probabilities.
        v: ``K x N`` INT8 values.
        acc_bits: Width of the combining register (40 bits in the
            post-processing unit).

    Returns:
        The exact ``M x N`` product ``(high << 8) + low`` of :func:`u16_passes`.

    Raises:
        ValueError: For malformed matrices or values outside their formats.
        OverflowError: When a pass exceeds INT32 or the combination exceeds
            ``acc_bits``.
    """
    k = _check_matrix(p, "p")
    needed = required_acc_bits_mixed(k, 16, 8, a_signed=False)
    if needed > acc_bits:
        raise OverflowError(f"K = {k} needs {needed} bits; the combining register has {acc_bits}")
    high, low = u16_passes(p, v)
    return [
        [(h << 8) + lo for h, lo in zip(hr, lr, strict=True)]
        for hr, lr in zip(high, low, strict=True)
    ]
