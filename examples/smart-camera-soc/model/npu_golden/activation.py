"""SiLU, hardswish and sigmoid as 256-entry INT8 lookup tables.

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

#: Default fractional bits of the sigmoid output: probabilities in [0, 1).
SIGMOID_OUT_FRAC = 7


def hardswish(x: float) -> float:
    """Hardswish (MobileNetV3): ``x * relu6(x + 3) / 6``.

    Args:
        x: Real input.

    Returns:
        0 below -3, ``x`` above 3, the quadratic in between.
    """
    return x * min(max(x + 3.0, 0.0), 6.0) / 6.0


def sigmoid(x: float) -> float:
    """Logistic sigmoid ``1 / (1 + exp(-x))``, written to avoid overflow.

    Args:
        x: Real input.

    Returns:
        A value in ``(0, 1)``.
    """
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    z = math.exp(x)
    return z / (1.0 + z)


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


def hardswish_table(in_frac_bits: int = 5, out_frac_bits: int = 5) -> Table:
    """Return the hardswish table.

    Args:
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        256 INT8 entries, indexed by ``q + 128``.

    Raises:
        ValueError: For fractional bits outside 0..7.
    """
    _check_frac(in_frac_bits, out_frac_bits)
    return _table(hardswish, in_frac_bits, out_frac_bits)


def sigmoid_table(in_frac_bits: int = 5, out_frac_bits: int = SIGMOID_OUT_FRAC) -> Table:
    """Return the sigmoid table (probability outputs, 7 fractional bits by default).

    Args:
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        256 INT8 entries, indexed by ``q + 128``; one half maps to 64.

    Raises:
        ValueError: For fractional bits outside 0..7.
    """
    _check_frac(in_frac_bits, out_frac_bits)
    return _table(sigmoid, in_frac_bits, out_frac_bits)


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


def hardswish_i8(x: Sequence[int], in_frac_bits: int = 5, out_frac_bits: int = 5) -> list[int]:
    """Integer hardswish by table lookup.

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        INT8 outputs.

    Raises:
        ValueError: For an input outside INT8 or bad fractional bits.
    """
    return _lookup(hardswish_table(in_frac_bits, out_frac_bits), x)


def sigmoid_i8(
    x: Sequence[int], in_frac_bits: int = 5, out_frac_bits: int = SIGMOID_OUT_FRAC
) -> list[int]:
    """Integer sigmoid by table lookup.

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        INT8 outputs (``round(sigmoid * 2**out_frac_bits)``, saturated at 127).

    Raises:
        ValueError: For an input outside INT8 or bad fractional bits.
    """
    return _lookup(sigmoid_table(in_frac_bits, out_frac_bits), x)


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


def hardswish_ref(x: Sequence[int], in_frac_bits: int = 5, out_frac_bits: int = 5) -> list[float]:
    """Float reference hardswish in output LSBs, clipped to INT8.

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        Real outputs (not rounded).
    """
    return _reference(hardswish, x, in_frac_bits, out_frac_bits)


def sigmoid_ref(
    x: Sequence[int], in_frac_bits: int = 5, out_frac_bits: int = SIGMOID_OUT_FRAC
) -> list[float]:
    """Float reference sigmoid in output LSBs, clipped to INT8.

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        Real outputs (not rounded).
    """
    return _reference(sigmoid, x, in_frac_bits, out_frac_bits)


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
