"""GELU and SiLU as 256-entry INT8 lookup tables.

An INT8 input with ``in_frac_bits`` fractional bits has only 256 values, so
the hardware stores one output per input: entry ``q + 128`` holds
``saturate(round(f(q * 2**-in_frac) * 2**out_frac))`` (ties to even). The
table is the specification; its error against the real function is at most
half an output LSB wherever the output is not saturated, and the reference
here is clipped the same way.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from fractions import Fraction
from functools import cache

from npu_golden.quant import int_range, round_half_even, saturate

Table = tuple[int, ...]


def gelu(x: float) -> float:
    """Exact GELU: ``x * Phi(x)`` with the normal CDF from ``erf``.

    Args:
        x: Real input.

    Returns:
        ``0.5 * x * (1 + erf(x / sqrt(2)))``.
    """
    return 0.5 * x * (1.0 + math.erf(x / math.sqrt(2.0)))


def silu(x: float) -> float:
    """SiLU (swish): ``x * sigmoid(x)``.

    Args:
        x: Real input.

    Returns:
        ``x / (1 + exp(-x))``.
    """
    return x / (1.0 + math.exp(-x))


def _check_frac(in_frac_bits: int, out_frac_bits: int) -> None:
    """Raise ValueError for fractional bits outside 0..7."""
    for name, value in (("in_frac_bits", in_frac_bits), ("out_frac_bits", out_frac_bits)):
        if not 0 <= value <= 7:
            raise ValueError(f"{name} must be 0..7")


def _check_x(x: Sequence[int]) -> None:
    """Raise ValueError for an input outside INT8."""
    low, high = int_range(8)
    bad = next((v for v in x if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"x holds {bad}, outside INT8 ({low}..{high})")


@cache
def _table(fn: Callable[[float], float], in_frac_bits: int, out_frac_bits: int) -> Table:
    """Build the 256-entry table of ``fn`` (cached per function and format)."""
    scale_in = 2.0**-in_frac_bits
    return tuple(
        saturate(round_half_even(Fraction(fn(q * scale_in)) * 2**out_frac_bits), 8)
        for q in range(-128, 128)
    )


def gelu_table(in_frac_bits: int = 5, out_frac_bits: int = 5) -> Table:
    """Return the GELU table.

    Args:
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        256 INT8 entries, indexed by ``q + 128``.

    Raises:
        ValueError: For fractional bits outside 0..7.
    """
    _check_frac(in_frac_bits, out_frac_bits)
    return _table(gelu, in_frac_bits, out_frac_bits)


def silu_table(in_frac_bits: int = 5, out_frac_bits: int = 5) -> Table:
    """Return the SiLU table.

    Args:
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        256 INT8 entries, indexed by ``q + 128``.

    Raises:
        ValueError: For fractional bits outside 0..7.
    """
    _check_frac(in_frac_bits, out_frac_bits)
    return _table(silu, in_frac_bits, out_frac_bits)


def _lookup(table: Table, x: Sequence[int]) -> list[int]:
    """Apply a table to INT8 inputs."""
    _check_x(x)
    return [table[q + 128] for q in x]


def gelu_i8(x: Sequence[int], in_frac_bits: int = 5, out_frac_bits: int = 5) -> list[int]:
    """Integer GELU by table lookup.

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        INT8 outputs.

    Raises:
        ValueError: For an input outside INT8 or bad fractional bits.
    """
    return _lookup(gelu_table(in_frac_bits, out_frac_bits), x)


def silu_i8(x: Sequence[int], in_frac_bits: int = 5, out_frac_bits: int = 5) -> list[int]:
    """Integer SiLU by table lookup.

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        INT8 outputs.

    Raises:
        ValueError: For an input outside INT8 or bad fractional bits.
    """
    return _lookup(silu_table(in_frac_bits, out_frac_bits), x)


def _reference(
    fn: Callable[[float], float], x: Sequence[int], in_frac_bits: int, out_frac_bits: int
) -> list[float]:
    """Real outputs in output LSBs, clipped to the INT8 range."""
    _check_frac(in_frac_bits, out_frac_bits)
    _check_x(x)
    scale_in, scale_out = 2.0**-in_frac_bits, 2.0**out_frac_bits
    return [min(max(fn(q * scale_in) * scale_out, -128.0), 127.0) for q in x]


def gelu_ref(x: Sequence[int], in_frac_bits: int = 5, out_frac_bits: int = 5) -> list[float]:
    """Float reference GELU in output LSBs, clipped to INT8.

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        Real outputs (not rounded).
    """
    return _reference(gelu, x, in_frac_bits, out_frac_bits)


def silu_ref(x: Sequence[int], in_frac_bits: int = 5, out_frac_bits: int = 5) -> list[float]:
    """Float reference SiLU in output LSBs, clipped to INT8.

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        Real outputs (not rounded).
    """
    return _reference(silu, x, in_frac_bits, out_frac_bits)


# --- Sigmoid and tanh tables (GRU gates of WL-08) ------------------------------


def sigmoid(x: float) -> float:
    """Logistic sigmoid ``1 / (1 + exp(-x))``, without overflow for large ``|x|``."""
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    e = math.exp(x)
    return e / (1.0 + e)


def sigmoid_i8(x: Sequence[int], in_frac_bits: int = 4, out_frac_bits: int = 7) -> list[int]:
    """Integer sigmoid by a 256-entry table (output Q0.7 by default).

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        INT8 outputs (1.0 saturates to 127).

    Raises:
        ValueError: For an input outside INT8 or bad fractional bits.
    """
    _check_frac(in_frac_bits, out_frac_bits)
    return _lookup(_table(sigmoid, in_frac_bits, out_frac_bits), x)


def tanh_i8(x: Sequence[int], in_frac_bits: int = 4, out_frac_bits: int = 7) -> list[int]:
    """Integer tanh by a 256-entry table (output Q0.7 by default).

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        INT8 outputs (1.0 saturates to 127).

    Raises:
        ValueError: For an input outside INT8 or bad fractional bits.
    """
    _check_frac(in_frac_bits, out_frac_bits)
    return _lookup(_table(math.tanh, in_frac_bits, out_frac_bits), x)


def sigmoid_ref(x: Sequence[int], in_frac_bits: int = 4, out_frac_bits: int = 7) -> list[float]:
    """Float reference sigmoid in output LSBs, clipped to INT8."""
    return _reference(sigmoid, x, in_frac_bits, out_frac_bits)


def tanh_ref(x: Sequence[int], in_frac_bits: int = 4, out_frac_bits: int = 7) -> list[float]:
    """Float reference tanh in output LSBs, clipped to INT8."""
    return _reference(math.tanh, x, in_frac_bits, out_frac_bits)


# --- 16-bit SiLU (CN-4K W4A16 path) by an interpolated table --------------------

#: Input and output fractional bits of the 16-bit activations (Q5.10).
FRAC_I16 = 10
#: The table spans [-16, 16) in steps of 1/16: 512 segments, 513 entries.
_SEG_BITS = 4
_SPAN = 16
#: Extra fraction bits of the table entries over the output format.
_EXTRA = 6
_LOW_EDGE = -_SPAN << FRAC_I16
_HIGH_EDGE = _SPAN << FRAC_I16
_STEP_SHIFT = FRAC_I16 - _SEG_BITS


@cache
def silu_i16_table() -> Table:
    """Return the 513-entry SiLU breakpoint table in Q.16 (output LSBs x 2**6).

    Entry ``i`` is ``round(silu(-16 + i / 16) * 2**16)``, ties to even.
    """
    count = (2 * _SPAN << _SEG_BITS) + 1
    return tuple(
        round_half_even(Fraction(silu(-_SPAN + i / (1 << _SEG_BITS))) * (1 << (FRAC_I16 + _EXTRA)))
        for i in range(count)
    )


def silu_i16(x: Sequence[int]) -> list[int]:
    """Integer SiLU of INT16 inputs (Q5.10 in and out) by linear interpolation.

    Inside ``[-16, 16)`` the input selects one of 512 segments (its top 9
    bits above the 6-bit position) and interpolates linearly between two Q.16
    table entries: ``y = T[i] + (((T[i+1] - T[i]) * f + 32) >> 6)``; the
    result is rounded to Q5.10 (half away from zero). Below -16 the output is
    0 (``|silu| < 2e-6``); from 16 on it is the input (``x - silu(x) < 2e-6``).

    Args:
        x: INT16 inputs in Q5.10.

    Returns:
        INT16 outputs in Q5.10.

    Raises:
        ValueError: For an input outside INT16.
    """
    low, high = int_range(16)
    bad = next((v for v in x if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"x holds {bad}, outside INT16 ({low}..{high})")
    table = silu_i16_table()
    out = []
    for v in x:
        if v < _LOW_EDGE:
            out.append(0)
        elif v >= _HIGH_EDGE:
            out.append(v)
        else:
            u = v - _LOW_EDGE
            i, f = u >> _STEP_SHIFT, u & ((1 << _STEP_SHIFT) - 1)
            y = table[i] + (
                ((table[i + 1] - table[i]) * f + (1 << (_STEP_SHIFT - 1))) >> _STEP_SHIFT
            )
            half = 1 << (_EXTRA - 1)
            out.append(saturate((y + half) >> _EXTRA if y >= 0 else -((-y + half) >> _EXTRA), 16))
    return out


def silu_i16_ref(x: Sequence[int]) -> list[float]:
    """Float reference of :func:`silu_i16` in output LSBs, clipped to INT16."""
    scale = 2.0**-FRAC_I16
    return [min(max(silu(v * scale) / scale, -32768.0), 32767.0) for v in x]
