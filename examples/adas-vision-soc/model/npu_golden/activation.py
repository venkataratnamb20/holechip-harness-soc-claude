"""SiLU and sigmoid as 256-entry lookup tables, and exact ReLU.

An INT8 input with ``in_frac_bits`` fractional bits has only 256 values, so
the hardware stores one output per input: entry ``q + 128`` holds the rounded
(ties to even), saturated function value. SiLU (YOLOX-S activations) has an
INT8 output with ``out_frac_bits`` fractional bits; sigmoid (YOLOX-S
objectness and class scores) has a UINT8 probability in units of 1/256. The
table is the specification; its error against the real function is at most
half an output LSB wherever the output is not saturated, and the references
here are clipped the same way. ReLU (lane and sign networks) is exact.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from fractions import Fraction
from functools import cache

from npu_golden.quant import int_range, round_half_even, saturate

Table = tuple[int, ...]

#: Sigmoid output scale: probability one is 256 (saturates to 255).
SIGMOID_ONE = 256


def silu(x: float) -> float:
    """SiLU (swish): ``x * sigmoid(x)``.

    Args:
        x: Real input.

    Returns:
        ``x / (1 + exp(-x))``.
    """
    return x / (1.0 + math.exp(-x))


def sigmoid(x: float) -> float:
    """Logistic sigmoid.

    Args:
        x: Real input.

    Returns:
        ``1 / (1 + exp(-x))``.
    """
    return 1.0 / (1.0 + math.exp(-x))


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
def _table(fn: Callable[[float], float], in_frac_bits: int, scale: int, signed: bool) -> Table:
    """Build the 256-entry table of ``fn`` (cached per function and format)."""
    step = 2.0**-in_frac_bits
    return tuple(
        saturate(round_half_even(Fraction(fn(q * step)) * scale), 8, signed)
        for q in range(-128, 128)
    )


def silu_table(in_frac_bits: int = 5, out_frac_bits: int = 5) -> Table:
    """Return the INT8 SiLU table.

    Args:
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        256 INT8 outputs, entry ``q + 128`` for input ``q``.

    Raises:
        ValueError: For fractional bits outside 0..7.
    """
    _check_frac(in_frac_bits, out_frac_bits)
    return _table(silu, in_frac_bits, 2**out_frac_bits, True)


def sigmoid_table(in_frac_bits: int = 4) -> Table:
    """Return the UINT8 sigmoid table (probability in 1/256).

    Args:
        in_frac_bits: Fractional bits of the input.

    Returns:
        256 UINT8 outputs, entry ``q + 128`` for input ``q``.

    Raises:
        ValueError: For fractional bits outside 0..7.
    """
    _check_frac(in_frac_bits, 0)
    return _table(sigmoid, in_frac_bits, SIGMOID_ONE, False)


def _lookup(table: Table, x: Sequence[int]) -> list[int]:
    """Apply a table to INT8 inputs."""
    _check_x(x)
    return [table[q + 128] for q in x]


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


def sigmoid_u8(x: Sequence[int], in_frac_bits: int = 4) -> list[int]:
    """Integer sigmoid by table lookup.

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.

    Returns:
        UINT8 probabilities in units of 1/256.

    Raises:
        ValueError: For an input outside INT8 or bad fractional bits.
    """
    return _lookup(sigmoid_table(in_frac_bits), x)


def relu_i8(x: Sequence[int]) -> list[int]:
    """Exact INT8 ReLU.

    Args:
        x: INT8 inputs.

    Returns:
        ``max(0, v)`` for every input.

    Raises:
        ValueError: For an input outside INT8.
    """
    _check_x(x)
    return [max(0, v) for v in x]


def silu_ref(x: Sequence[int], in_frac_bits: int = 5, out_frac_bits: int = 5) -> list[float]:
    """Float reference SiLU in output LSBs, clipped to INT8.

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.
        out_frac_bits: Fractional bits of the output.

    Returns:
        Real outputs (not rounded).
    """
    _check_frac(in_frac_bits, out_frac_bits)
    _check_x(x)
    step, scale = 2.0**-in_frac_bits, 2.0**out_frac_bits
    return [min(max(silu(q * step) * scale, -128.0), 127.0) for q in x]


def sigmoid_ref(x: Sequence[int], in_frac_bits: int = 4) -> list[float]:
    """Float reference sigmoid in 1/256 units, clipped to UINT8.

    Args:
        x: INT8 inputs.
        in_frac_bits: Fractional bits of the input.

    Returns:
        Real outputs (not rounded).
    """
    _check_frac(in_frac_bits, 0)
    _check_x(x)
    step = 2.0**-in_frac_bits
    return [min(max(sigmoid(q * step) * SIGMOID_ONE, 0.0), 255.0) for q in x]
