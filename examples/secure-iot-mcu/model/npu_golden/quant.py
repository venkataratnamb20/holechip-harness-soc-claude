"""Integer formats, exact rounding, quantisation and fixed-point requantisation.

Every function here is pure and bit-exact: rounding works on
:class:`fractions.Fraction` values or integer shifts, so the result never
depends on float rounding. Requantisation follows integer-only inference
(Jacob et al., 2018): a real rescale factor ``M`` is stored as a 31-bit integer
mantissa ``m`` and a right shift ``s`` with ``M ≈ m / 2**s``.

The NPU and the audio front end rescale exactly as TensorFlow Lite Micro's
default reference kernels do (``MultiplyByQuantizedMultiplier`` without
``TFLITE_SINGLE_ROUNDING``, and CMSIS-NN's ``arm_nn_requantize`` without
``CMSIS_NN_USE_SINGLE_ROUNDING``): gemmlowp's
``SaturatingRoundingDoublingHighMul`` (round to nearest, ties towards plus
infinity) followed by ``RoundingDivideByPOT`` (ties away from zero). The two
roundings make an INT8 model on SIM-1 bit-exact with the SDK's reference
runtime, whose published accuracies (91.6 % top-1, AUC 0.86) the requirements
rest on.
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


_INT32_MIN = -(1 << 31)
_INT32_MAX = (1 << 31) - 1


def _trunc_div(numerator: int, denominator: int) -> int:
    """Integer division truncating towards zero, as C and C++ divide."""
    quotient = abs(numerator) // abs(denominator)
    return quotient if (numerator >= 0) == (denominator > 0) else -quotient


def saturating_rounding_doubling_high_mul(a: int, b: int) -> int:
    """Gemmlowp's ``SaturatingRoundingDoublingHighMul`` on two INT32 values.

    Args:
        a: INT32 value.
        b: INT32 value.

    Returns:
        ``(a * b + nudge) / 2**31`` truncated towards zero, with ``nudge`` of
        ``2**30`` for a non-negative product and ``1 - 2**30`` otherwise (round
        to nearest, ties towards plus infinity); ``INT32_MAX`` for the single
        overflowing case ``a == b == INT32_MIN``.

    Raises:
        ValueError: When an operand does not fit INT32.
    """
    for value in (a, b):
        if not _INT32_MIN <= value <= _INT32_MAX:
            raise ValueError(f"{value} does not fit INT32")
    if a == b == _INT32_MIN:
        return _INT32_MAX
    product = a * b
    nudge = (1 << 30) if product >= 0 else 1 - (1 << 30)
    return _trunc_div(product + nudge, 1 << 31)


def rounding_divide_by_pot(value: int, exponent: int) -> int:
    """Gemmlowp's ``RoundingDivideByPOT``: ``value / 2**exponent``, ties away from zero.

    Args:
        value: INT32 value.
        exponent: Power of two, 0 to 31.

    Returns:
        ``(value >> exponent)`` plus one when the remainder exceeds the
        threshold ``(mask >> 1) + (value < 0)``.

    Raises:
        ValueError: For an exponent outside 0 to 31.
    """
    if not 0 <= exponent <= 31:
        raise ValueError("exponent must be in 0..31")
    mask = (1 << exponent) - 1
    remainder = value & mask
    threshold = (mask >> 1) + (1 if value < 0 else 0)
    return (value >> exponent) + (1 if remainder > threshold else 0)


def requantize(
    acc: int,
    multiplier: int,
    shift: int,
    zero_point: int = 0,
    bits: int = 8,
    signed: bool = True,
) -> int:
    """Rescale an INT32 accumulator to an output format, as TFLM's reference kernels do.

    The right shift ``s`` of :func:`quantize_multiplier` is TFLM's
    ``-shift`` plus 31, so a factor below one has ``s >= 31``. The NPU and the
    audio front end support factors in ``(0, 1)`` only (``31 <= s <= 62``);
    the compiler runs a layer with a factor of one or more on the CPU.

    Args:
        acc: Accumulator, INT32.
        multiplier: Mantissa from :func:`quantize_multiplier` (``2**30`` to ``2**31 - 1``).
        shift: Right shift from :func:`quantize_multiplier`, 31 to 62.
        zero_point: Output zero point added after rounding.
        bits: Output width.
        signed: Output signedness.

    Returns:
        ``saturate(RoundingDivideByPOT(SaturatingRoundingDoublingHighMul(acc,
        multiplier), shift - 31) + zero_point)``.

    Raises:
        ValueError: For an accumulator outside INT32, a mantissa outside
            ``[2**30, 2**31)`` or a shift outside 31 to 62.
    """
    if not (1 << 30) <= multiplier < (1 << 31):
        raise ValueError("multiplier must be in [2**30, 2**31)")
    if not 31 <= shift <= 62:
        raise ValueError("shift must be in 31..62 (a factor in (0, 1))")
    high = saturating_rounding_doubling_high_mul(acc, multiplier)
    return saturate(rounding_divide_by_pot(high, shift - 31) + zero_point, bits, signed)


def requantize_error_bound(shift: int) -> float:
    """Return the worst-case error of :func:`requantize` against the exact real value.

    The high multiply rounds to ``2**-(shift - 31)`` of an output LSB and the
    division rounds again, so the error is at most ``0.5 + 2**-(shift - 30)``
    output LSBs (0.5 when there is no division), plus the mantissa's relative
    error of ``2**-31`` on the rescaled value.

    Args:
        shift: Right shift from :func:`quantize_multiplier`, 31 to 62.

    Returns:
        The bound in output LSBs, before saturation.
    """
    right = shift - 31
    return 0.5 if right == 0 else 0.5 + 2.0 ** -(right + 1)
