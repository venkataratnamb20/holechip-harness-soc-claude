"""Rotary position embedding (RoPE) in fixed point.

Pairs are interleaved: ``(x[2i], x[2i+1])`` is rotated by
``theta_i = pos * base**(-2i / head_dim)``. A design that rotates the two
halves instead (``x[i]`` with ``x[i + head_dim/2]``) permutes its inputs to
this order first. The table stores ``round(cos * 2**frac)`` and
``round(sin * 2**frac)`` (Q1.14 by default, ties to even); the rotation is

``y0 = round((x0 * c - x1 * s) / 2**frac)``, ``y1 = round((x0 * s + x1 * c) / 2**frac)``

with ties away from zero, saturated to INT8. The error against the real
rotation is at most half an LSB plus ``2 * 128 * 2**-(frac + 1)`` from the
table (0.0078 LSB at 14 fractional bits) where the output is not saturated.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from fractions import Fraction

from npu_golden.quant import int_range, round_half_even, rounding_shift, saturate

RopeTable = tuple[tuple[tuple[int, int], ...], ...]


def _check_dim(head_dim: int) -> None:
    """Raise ValueError for an odd or too small head dimension."""
    if head_dim < 2 or head_dim % 2:
        raise ValueError("head_dim must be even and >= 2")


def _check_x(x: Sequence[int]) -> None:
    """Raise ValueError for a value outside INT8."""
    low, high = int_range(8)
    bad = next((v for v in x if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"x holds {bad}, outside INT8 ({low}..{high})")


def _angle(pos: int, pair: int, head_dim: int, base: float) -> float:
    """Return the rotation angle of one pair at one position."""
    return pos * base ** (-2.0 * pair / head_dim)


def rope_table(
    head_dim: int, max_pos: int, base: float = 10000.0, frac_bits: int = 14
) -> RopeTable:
    """Build the fixed-point cos/sin table.

    Args:
        head_dim: Head dimension (even).
        max_pos: Number of positions.
        base: RoPE frequency base.
        frac_bits: Fractional bits of the table entries (1..15).

    Returns:
        ``table[pos][pair] = (cos_q, sin_q)``.

    Raises:
        ValueError: For an odd head_dim, max_pos < 1 or frac_bits outside 1..15.
    """
    _check_dim(head_dim)
    if max_pos < 1:
        raise ValueError("max_pos must be >= 1")
    if not 1 <= frac_bits <= 15:
        raise ValueError("frac_bits must be 1..15")
    one = 1 << frac_bits

    def entry(pos: int, pair: int) -> tuple[int, int]:
        angle = _angle(pos, pair, head_dim, base)
        return (
            round_half_even(Fraction(math.cos(angle)) * one),
            round_half_even(Fraction(math.sin(angle)) * one),
        )

    return tuple(tuple(entry(pos, pair) for pair in range(head_dim // 2)) for pos in range(max_pos))


def rope_i8(x: Sequence[int], pos: int, table: RopeTable, frac_bits: int = 14) -> list[int]:
    """Rotate one INT8 head vector.

    Args:
        x: INT8 vector of length ``head_dim``.
        pos: Token position (an index into the table).
        table: Table from :func:`rope_table` with the same ``frac_bits``.
        frac_bits: Fractional bits of the table.

    Returns:
        The rotated INT8 vector.

    Raises:
        ValueError: For a length that does not match the table, a position
            outside it, or a value outside INT8.
    """
    pairs = len(table[0])
    if len(x) != 2 * pairs:
        raise ValueError(f"x has {len(x)} values; the table is for head_dim {2 * pairs}")
    if not 0 <= pos < len(table):
        raise ValueError(f"pos {pos} is outside the table (0..{len(table) - 1})")
    _check_x(x)
    out: list[int] = []
    for (cos_q, sin_q), x0, x1 in zip(table[pos], x[0::2], x[1::2], strict=True):
        out.append(saturate(rounding_shift(x0 * cos_q - x1 * sin_q, frac_bits), 8))
        out.append(saturate(rounding_shift(x0 * sin_q + x1 * cos_q, frac_bits), 8))
    return out


def rope_ref(x: Sequence[int], pos: int, base: float = 10000.0) -> list[float]:
    """Float reference rotation, clipped to the INT8 range.

    Args:
        x: INT8 vector (its length is the head dimension).
        pos: Token position.
        base: RoPE frequency base.

    Returns:
        The real rotated values (not rounded).

    Raises:
        ValueError: For an odd length or a value outside INT8.
    """
    _check_dim(len(x))
    _check_x(x)
    out: list[float] = []
    for pair, (x0, x1) in enumerate(zip(x[0::2], x[1::2], strict=True)):
        angle = _angle(pos, pair, len(x), base)
        cos, sin = math.cos(angle), math.sin(angle)
        out.append(min(max(x0 * cos - x1 * sin, -128.0), 127.0))
        out.append(min(max(x0 * sin + x1 * cos, -128.0), 127.0))
    return out
