"""Integer RMSNorm and LayerNorm with INT8 inputs, INT8 gains and INT8 outputs.

Formats: ``x`` is INT8 (any common scale; normalisation removes it); ``gamma``
is INT8 with ``gamma_frac_bits`` fractional bits; the output is INT8 with
``out_frac_bits`` fractional bits; LayerNorm's ``beta`` is INT8 in output
LSBs. ``eps`` is an integer in units of one input LSB squared.

RMSNorm: ``rms * 2**16 = isqrt(((sum(x**2) + eps * n) << 32) // n)`` and
``y = round(x * gamma * 2**(16 + out_frac) / (rms_q16 << gamma_frac))``.
LayerNorm centres without division: ``c = n * x - sum(x)``, so
``n * sqrt(var + eps) = sqrt((sum(c**2) + eps * n**3) / n)``.
Rounding is to nearest with ties away from zero, then saturation. The sum of
squares needs ``n * 2**14`` < 2**31 for an INT32 datapath (n below 2**17);
LayerNorm's centred sum ``sum(c**2)`` grows as ``n**3 * 2**16`` and needs a
64-bit accumulator beyond n = 32.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from fractions import Fraction

from npu_golden.quant import int_range, round_half_away, saturate

_Q = 16


def _check(x: Sequence[int], named: dict[str, Sequence[int]], eps: int) -> None:
    """Raise ValueError for empty, mismatched or out-of-range vectors or eps < 1."""
    if not x:
        raise ValueError("normalisation needs at least one element")
    for name, values in named.items():
        if len(values) != len(x):
            raise ValueError(f"{name} has {len(values)} values, x has {len(x)}")
    if eps < 1:
        raise ValueError("eps must be >= 1")
    low, high = int_range(8)
    for name, values in {"x": x, **named}.items():
        bad = next((v for v in values if not low <= v <= high), None)
        if bad is not None:
            raise ValueError(f"{name} holds {bad}, outside INT8 ({low}..{high})")


def _scaled(
    values: Sequence[int], gamma: Sequence[int], denominator: int, gamma_frac: int, out_frac: int
) -> list[int]:
    """Return ``round(v * g * 2**(Q + out_frac) / (denominator << gamma_frac))`` per element."""
    den = denominator << gamma_frac
    return [
        round_half_away(Fraction((v * g) << (_Q + out_frac), den))
        for v, g in zip(values, gamma, strict=True)
    ]


def rmsnorm_i8(
    x: Sequence[int],
    gamma: Sequence[int],
    gamma_frac_bits: int = 6,
    out_frac_bits: int = 4,
    eps: int = 1,
) -> list[int]:
    """Integer RMSNorm.

    Args:
        x: INT8 input vector.
        gamma: INT8 gains, ``gamma_frac_bits`` fractional bits.
        gamma_frac_bits: Fractional bits of ``gamma``.
        out_frac_bits: Fractional bits of the output.
        eps: Stabiliser in input LSB squared (>= 1).

    Returns:
        The INT8 output.

    Raises:
        ValueError: For an empty, mismatched or out-of-range input, or eps < 1.
    """
    _check(x, {"gamma": gamma}, eps)
    n = len(x)
    rms_q = math.isqrt(((sum(v * v for v in x) + eps * n) << (2 * _Q)) // n)
    raw = _scaled(x, gamma, rms_q, gamma_frac_bits, out_frac_bits)
    return [saturate(v, 8) for v in raw]


def rmsnorm_ref(
    x: Sequence[int],
    gamma: Sequence[int],
    gamma_frac_bits: int = 6,
    out_frac_bits: int = 4,
    eps: int = 1,
) -> list[float]:
    """Float reference RMSNorm in output LSBs, clipped to the INT8 range.

    Args:
        x: INT8 input vector.
        gamma: INT8 gains.
        gamma_frac_bits: Fractional bits of ``gamma``.
        out_frac_bits: Fractional bits of the output.
        eps: Stabiliser in input LSB squared.

    Returns:
        The real outputs (not rounded).

    Raises:
        ValueError: As :func:`rmsnorm_i8`.
    """
    _check(x, {"gamma": gamma}, eps)
    n = len(x)
    rms = math.sqrt((sum(v * v for v in x) + eps * n) / n)
    scale = 2.0 ** (out_frac_bits - gamma_frac_bits)
    return [min(max(v * g * scale / rms, -128.0), 127.0) for v, g in zip(x, gamma, strict=True)]


def layernorm_i8(
    x: Sequence[int],
    gamma: Sequence[int],
    beta: Sequence[int],
    gamma_frac_bits: int = 6,
    out_frac_bits: int = 4,
    eps: int = 1,
) -> list[int]:
    """Integer LayerNorm.

    Args:
        x: INT8 input vector.
        gamma: INT8 gains, ``gamma_frac_bits`` fractional bits.
        beta: INT8 biases in output LSBs.
        gamma_frac_bits: Fractional bits of ``gamma``.
        out_frac_bits: Fractional bits of the output.
        eps: Stabiliser in input LSB squared (>= 1).

    Returns:
        The INT8 output.

    Raises:
        ValueError: For an empty, mismatched or out-of-range input, or eps < 1.
    """
    _check(x, {"gamma": gamma, "beta": beta}, eps)
    n = len(x)
    total = sum(x)
    centred = [n * v - total for v in x]
    spread = sum(c * c for c in centred) + eps * n**3
    std_q = math.isqrt((spread << (2 * _Q)) // n)
    raw = _scaled(centred, gamma, std_q, gamma_frac_bits, out_frac_bits)
    return [saturate(v + b, 8) for v, b in zip(raw, beta, strict=True)]


def layernorm_ref(
    x: Sequence[int],
    gamma: Sequence[int],
    beta: Sequence[int],
    gamma_frac_bits: int = 6,
    out_frac_bits: int = 4,
    eps: int = 1,
) -> list[float]:
    """Float reference LayerNorm in output LSBs, clipped to the INT8 range.

    Args:
        x: INT8 input vector.
        gamma: INT8 gains.
        beta: INT8 biases in output LSBs.
        gamma_frac_bits: Fractional bits of ``gamma``.
        out_frac_bits: Fractional bits of the output.
        eps: Stabiliser in input LSB squared.

    Returns:
        The real outputs (not rounded).

    Raises:
        ValueError: As :func:`layernorm_i8`.
    """
    _check(x, {"gamma": gamma, "beta": beta}, eps)
    n = len(x)
    mean = sum(x) / n
    std = math.sqrt(sum((v - mean) ** 2 for v in x) / n + eps)
    scale = 2.0 ** (out_frac_bits - gamma_frac_bits)
    return [
        min(max((v - mean) * g * scale / std + b, -128.0), 127.0)
        for v, g, b in zip(x, gamma, beta, strict=True)
    ]


# --- 16-bit RMSNorm (CN-4K W4A16 path) ----------------------------------------

#: Fraction bits of the reciprocal RMS in the 16-bit datapath (Q24 keeps its
#: rounding below 0.01 output LSB at the full INT16 range).
_Q16 = 24


def _check16(x: Sequence[int], gamma: Sequence[int], eps: int) -> None:
    """Raise ValueError for empty, mismatched or out-of-INT16 vectors or eps < 1."""
    if not x:
        raise ValueError("normalisation needs at least one element")
    if len(gamma) != len(x):
        raise ValueError(f"gamma has {len(gamma)} values, x has {len(x)}")
    if eps < 1:
        raise ValueError("eps must be >= 1")
    low, high = int_range(16)
    for name, values in (("x", x), ("gamma", gamma)):
        bad = next((v for v in values if not low <= v <= high), None)
        if bad is not None:
            raise ValueError(f"{name} holds {bad}, outside INT16 ({low}..{high})")


def rmsnorm_i16(
    x: Sequence[int],
    gamma: Sequence[int],
    gamma_frac_bits: int = 12,
    out_frac_bits: int = 10,
    eps: int = 1,
) -> list[int]:
    """Integer RMSNorm of an INT16 row with INT16 gains and INT16 output.

    Same method as :func:`rmsnorm_i8` with 24 fraction bits on the RMS. The
    sum of squares of a 3072-wide INT16 row needs 43 bits, so the 16-bit
    datapath accumulates it in 48 bits.

    Args:
        x: INT16 input vector (any common scale).
        gamma: INT16 gains with ``gamma_frac_bits`` fractional bits.
        gamma_frac_bits: Fractional bits of ``gamma``.
        out_frac_bits: Fractional bits of the output.
        eps: Stabiliser in input LSB squared (>= 1).

    Returns:
        The INT16 output.

    Raises:
        ValueError: For an empty, mismatched or out-of-range input, or eps < 1.
    """
    _check16(x, gamma, eps)
    n = len(x)
    rms_q = math.isqrt(((sum(v * v for v in x) + eps * n) << (2 * _Q16)) // n)
    den = rms_q << gamma_frac_bits
    return [
        saturate(round_half_away(Fraction((v * g) << (_Q16 + out_frac_bits), den)), 16)
        for v, g in zip(x, gamma, strict=True)
    ]


def rmsnorm_i16_ref(
    x: Sequence[int],
    gamma: Sequence[int],
    gamma_frac_bits: int = 12,
    out_frac_bits: int = 10,
    eps: int = 1,
) -> list[float]:
    """Float reference of :func:`rmsnorm_i16` in output LSBs, clipped to INT16.

    Args:
        x: INT16 input vector.
        gamma: INT16 gains.
        gamma_frac_bits: Fractional bits of ``gamma``.
        out_frac_bits: Fractional bits of the output.
        eps: Stabiliser in input LSB squared.

    Returns:
        The real outputs (not rounded).

    Raises:
        ValueError: As :func:`rmsnorm_i16`.
    """
    _check16(x, gamma, eps)
    n = len(x)
    rms = math.sqrt((sum(v * v for v in x) + eps * n) / n)
    scale = 2.0 ** (out_frac_bits - gamma_frac_bits)
    return [min(max(v * g * scale / rms, -32768.0), 32767.0) for v, g in zip(x, gamma, strict=True)]
