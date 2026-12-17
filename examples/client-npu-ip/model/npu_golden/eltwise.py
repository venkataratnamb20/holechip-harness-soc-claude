"""Element-wise residual add and gated multiply of the ELTWISE command.

Both operations rescale integer operands to the output scale with integer
multipliers and one rounding right shift (ties away from zero), then saturate:

* residual add: ``y = sat(round((a * m_a + b * m_b) / 2**shift))``; the
  compiler sets ``m_a / 2**shift`` and ``m_b / 2**shift`` to the ratios of
  the input scales to the output scale;
* gated multiply (SwiGLU's ``silu(gate) * up``, GRU gates):
  ``y = sat(round(a * b * m / 2**shift))``.

Multipliers are unsigned 16-bit (1..65535) and shifts 0..47, so a lane needs a
16 x 16 multiplier for the operands and a 32 x 16 one for the scale; the sum
of the add fits 34 bits. The only error against the exact rational result is
the final rounding, at most half an output LSB where the output does not
saturate. Outputs are INT8 or INT16.
"""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

from npu_golden.quant import int_range, rounding_shift, saturate

_MULT_MAX = (1 << 16) - 1
_SHIFT_MAX = 47


def _check(a: Sequence[int], b: Sequence[int], bits: int, mults: Sequence[int], shift: int) -> None:
    """Raise ValueError for mismatched lengths, bad formats, multipliers or shifts."""
    if not a or len(a) != len(b):
        raise ValueError("a and b must be non-empty and of equal length")
    if bits not in (8, 16):
        raise ValueError("bits must be 8 or 16")
    low, high = int_range(bits)
    for name, values in (("a", a), ("b", b)):
        bad = next((v for v in values if not low <= v <= high), None)
        if bad is not None:
            raise ValueError(f"{name} holds {bad}, outside INT{bits} ({low}..{high})")
    if any(not 1 <= m <= _MULT_MAX for m in mults):
        raise ValueError(f"multipliers must be 1..{_MULT_MAX}")
    if not 0 <= shift <= _SHIFT_MAX:
        raise ValueError(f"shift must be 0..{_SHIFT_MAX}")


def add_requant(
    a: Sequence[int], b: Sequence[int], mult_a: int, mult_b: int, shift: int, bits: int = 16
) -> list[int]:
    """Residual add of two rescaled operands.

    Args:
        a: First operand (INT8 or INT16).
        b: Second operand, same format and length.
        mult_a: Unsigned 16-bit multiplier of ``a``.
        mult_b: Unsigned 16-bit multiplier of ``b``.
        shift: Right shift after the sum (0..47).
        bits: Operand and output width, 8 or 16.

    Returns:
        ``sat(round((a * mult_a + b * mult_b) / 2**shift))`` per element.

    Raises:
        ValueError: For mismatched lengths, an operand outside its format, a
            multiplier outside 1..65535 or a shift outside 0..47.
    """
    _check(a, b, bits, (mult_a, mult_b), shift)
    return [
        saturate(rounding_shift(x * mult_a + y * mult_b, shift), bits)
        for x, y in zip(a, b, strict=True)
    ]


def mul_requant(
    a: Sequence[int], b: Sequence[int], mult: int, shift: int, bits: int = 16
) -> list[int]:
    """Gated multiply of two operands with one output rescale.

    Args:
        a: First operand (INT8 or INT16), for example ``silu(gate)``.
        b: Second operand, same format and length, for example ``up``.
        mult: Unsigned 16-bit multiplier.
        shift: Right shift (0..47).
        bits: Operand and output width, 8 or 16.

    Returns:
        ``sat(round(a * b * mult / 2**shift))`` per element.

    Raises:
        ValueError: For mismatched lengths, an operand outside its format, a
            multiplier outside 1..65535 or a shift outside 0..47.
    """
    _check(a, b, bits, (mult,), shift)
    return [saturate(rounding_shift(x * y * mult, shift), bits) for x, y in zip(a, b, strict=True)]


def _clip(value: Fraction, bits: int) -> float:
    """Clip an exact value to the signed range of ``bits``."""
    low, high = int_range(bits)
    return float(min(max(value, Fraction(low)), Fraction(high)))


def add_ref(
    a: Sequence[int], b: Sequence[int], mult_a: int, mult_b: int, shift: int, bits: int = 16
) -> list[float]:
    """Exact rational reference of :func:`add_requant`, clipped to the output range."""
    _check(a, b, bits, (mult_a, mult_b), shift)
    return [
        _clip(Fraction(x * mult_a + y * mult_b, 1 << shift), bits)
        for x, y in zip(a, b, strict=True)
    ]


def mul_ref(
    a: Sequence[int], b: Sequence[int], mult: int, shift: int, bits: int = 16
) -> list[float]:
    """Exact rational reference of :func:`mul_requant`, clipped to the output range."""
    _check(a, b, bits, (mult,), shift)
    return [_clip(Fraction(x * y * mult, 1 << shift), bits) for x, y in zip(a, b, strict=True)]
