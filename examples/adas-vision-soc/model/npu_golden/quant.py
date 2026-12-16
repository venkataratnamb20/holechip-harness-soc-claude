"""Integer formats, exact rounding, quantisation and fixed-point requantisation.

Every function here is pure and bit-exact: rounding works on
:class:`fractions.Fraction` values, so the result never depends on float
rounding. Requantisation follows integer-only inference (Jacob et al., 2018):
a real rescale factor ``M`` is stored as a 31-bit integer mantissa ``m`` and a
right shift ``s`` with ``M ≈ m / 2**s``, and an INT32 accumulator is rescaled
as ``round(acc * m / 2**s)`` with ties away from zero, plus the output zero
point, saturated to the output format.
"""

from __future__ import annotations

import math
from fractions import Fraction

_MANTISSA_BITS = 31
_ROUNDING = ("even", "away")


def int_range(bits: int, signed: bool = True) -> tuple[int, int]:
    """Return the smallest and largest value of an integer format.

    Args:
        bits: Width in bits.
        signed: Two's complement when True, unsigned otherwise.

    Returns:
        ``(low, high)``, for example ``(-128, 127)`` for signed 8-bit.

    Raises:
        ValueError: For fewer than 2 bits (signed) or 1 bit (unsigned).
    """
    if signed:
        if bits < 2:
            raise ValueError("a signed format needs at least 2 bits")
        return -(1 << (bits - 1)), (1 << (bits - 1)) - 1
    if bits < 1:
        raise ValueError("an unsigned format needs at least 1 bit")
    return 0, (1 << bits) - 1


def saturate(value: int, bits: int, signed: bool = True) -> int:
    """Clamp an integer to a format's range.

    Args:
        value: Any integer.
        bits: Width of the format.
        signed: Signedness of the format.

    Returns:
        The nearest value inside the range.
    """
    low, high = int_range(bits, signed)
    return min(max(value, low), high)


def round_half_even(value: Fraction) -> int:
    """Round a fraction to the nearest integer, ties to the even neighbour.

    Args:
        value: Exact value.

    Returns:
        The rounded integer.
    """
    floor = math.floor(value)
    rest = value - floor
    if rest > Fraction(1, 2):
        return floor + 1
    if rest < Fraction(1, 2):
        return floor
    return floor if floor % 2 == 0 else floor + 1


def round_half_away(value: Fraction) -> int:
    """Round a fraction to the nearest integer, ties away from zero.

    Args:
        value: Exact value.

    Returns:
        The rounded integer.
    """
    magnitude = math.floor(abs(value) + Fraction(1, 2))
    return magnitude if value >= 0 else -magnitude


def quantize(
    x: float, scale: float, bits: int = 8, signed: bool = True, rounding: str = "even"
) -> int:
    """Quantise a real value symmetrically: ``saturate(round(x / scale))``.

    Args:
        x: Real value.
        scale: Real value of one least significant bit (> 0).
        bits: Output width.
        signed: Output signedness.
        rounding: ``"even"`` (ties to even) or ``"away"`` (ties away from zero).

    Returns:
        The integer code.

    Raises:
        ValueError: For a non-positive scale or an unknown rounding mode.
    """
    if not scale > 0:
        raise ValueError("scale must be > 0")
    if rounding not in _ROUNDING:
        raise ValueError(f"rounding must be one of: {', '.join(_ROUNDING)}")
    exact = Fraction(x) / Fraction(scale)
    code = round_half_even(exact) if rounding == "even" else round_half_away(exact)
    return saturate(code, bits, signed)


def dequantize(q: int, scale: float) -> float:
    """Return the real value of an integer code.

    Args:
        q: Integer code.
        scale: Real value of one least significant bit.

    Returns:
        ``q * scale``.
    """
    return q * scale


def quantize_multiplier(real: float) -> tuple[int, int]:
    """Encode a positive real factor as a 31-bit mantissa and a right shift.

    Args:
        real: Rescale factor, ``0 < real < 2**31``.

    Returns:
        ``(m, s)`` with ``2**30 <= m < 2**31``, ``s >= 0`` and
        ``|m / 2**s - real| <= real / 2**31``.

    Raises:
        ValueError: When ``real`` is outside ``(0, 2**31)``.
    """
    if not 0 < real < 2.0**_MANTISSA_BITS:
        raise ValueError("the factor must satisfy 0 < real < 2**31")
    fraction, exponent = math.frexp(real)
    mantissa = round_half_away(Fraction(fraction) * (1 << _MANTISSA_BITS))
    if mantissa == 1 << _MANTISSA_BITS:
        mantissa >>= 1
        exponent += 1
    return mantissa, _MANTISSA_BITS - exponent


def rounding_shift(value: int, shift: int) -> int:
    """Divide by ``2**shift`` and round to nearest, ties away from zero.

    Args:
        value: Integer to divide.
        shift: Non-negative power of two.

    Returns:
        The rounded quotient.

    Raises:
        ValueError: For a negative shift.
    """
    if shift < 0:
        raise ValueError("shift must be >= 0")
    if shift == 0:
        return value
    half = 1 << (shift - 1)
    if value >= 0:
        return (value + half) >> shift
    return -((-value + half) >> shift)


def requantize(
    acc: int,
    multiplier: int,
    shift: int,
    zero_point: int = 0,
    bits: int = 8,
    signed: bool = True,
) -> int:
    """Rescale an accumulator to an output format.

    Args:
        acc: Accumulator value (for example INT32).
        multiplier: Mantissa from :func:`quantize_multiplier`.
        shift: Right shift from :func:`quantize_multiplier`.
        zero_point: Output zero point added after rounding.
        bits: Output width.
        signed: Output signedness.

    Returns:
        ``saturate(round_half_away(acc * multiplier / 2**shift) + zero_point)``.
    """
    return saturate(rounding_shift(acc * multiplier, shift) + zero_point, bits, signed)
