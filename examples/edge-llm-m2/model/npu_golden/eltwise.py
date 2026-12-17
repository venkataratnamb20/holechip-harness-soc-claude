"""Element-wise operations of the nonlinear engines: residual add and the SwiGLU gate.

* :func:`ewadd_i8` is the EWADD command (``0x24``): two INT8 tensors with
  their own scales added into an INT8 output scale. Each input is rescaled by
  an unsigned 16-bit multiplier with a shared right shift, the two products
  are added exactly and the sum is rounded (ties away from zero) and
  saturated once.
* :func:`swiglu_i8` is the gated mode of the ACT command (``0x22``):
  ``silu(gate) * up`` for the SwiGLU feed-forward block. The gate goes
  through the SiLU table (:func:`npu_golden.activation.silu_i8`), the
  INT8 x INT8 product is exact (INT16), and the requantiser
  (:func:`npu_golden.quant.requantize`) scales it into the output format.

Both are integer-only; the float references measure the arithmetic error of
each step against real arithmetic on the same integer inputs.
"""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

from npu_golden.activation import silu_i8
from npu_golden.quant import int_range, requantize, round_half_away, rounding_shift, saturate

#: Right shift shared by the two EWADD multipliers; a multiplier is
#: ``round(real * 2**EWADD_SHIFT)`` in UINT16, so each input scale ratio is below 2.
EWADD_SHIFT = 15


def _check_i8(values: Sequence[int], name: str) -> None:
    """Raise ValueError when a value is outside INT8."""
    low, high = int_range(8)
    bad = next((v for v in values if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"{name} holds {bad}, outside INT8 ({low}..{high})")


def ewadd_multipliers(real_a: float, real_b: float) -> tuple[int, int]:
    """Encode the two input-to-output scale ratios of EWADD.

    Args:
        real_a: ``scale_a / scale_out``, ``0 <= real_a < 2``.
        real_b: ``scale_b / scale_out``, ``0 <= real_b < 2``.

    Returns:
        ``(m_a, m_b)``: ``round_half_away(real * 2**EWADD_SHIFT)``, each a UINT16.

    Raises:
        ValueError: For a ratio outside ``[0, 2)``.
    """
    if not (0 <= real_a < 2 and 0 <= real_b < 2):
        raise ValueError("each scale ratio must satisfy 0 <= ratio < 2")

    def encode(real: float) -> int:
        return min(round_half_away(Fraction(real) * (1 << EWADD_SHIFT)), (1 << 16) - 1)

    return encode(real_a), encode(real_b)


def ewadd_i8(a: Sequence[int], b: Sequence[int], mult_a: int, mult_b: int) -> list[int]:
    """Residual add with requantisation.

    Args:
        a: INT8 tensor.
        b: INT8 tensor of the same length.
        mult_a: UINT16 multiplier of ``a`` (:func:`ewadd_multipliers`).
        mult_b: UINT16 multiplier of ``b``.

    Returns:
        ``saturate(round_half_away((a * mult_a + b * mult_b) / 2**EWADD_SHIFT))``
        per element, INT8.

    Raises:
        ValueError: For an empty input, lengths that differ, values outside
            INT8 or multipliers outside UINT16.
    """
    if not a or len(a) != len(b):
        raise ValueError("a and b must be non-empty and of the same length")
    _check_i8(a, "a")
    _check_i8(b, "b")
    if not (0 <= mult_a < 1 << 16 and 0 <= mult_b < 1 << 16):
        raise ValueError("the multipliers must be UINT16")
    return [
        saturate(rounding_shift(x * mult_a + y * mult_b, EWADD_SHIFT), 8)
        for x, y in zip(a, b, strict=True)
    ]


def ewadd_ref(a: Sequence[int], b: Sequence[int], real_a: float, real_b: float) -> list[float]:
    """Float reference of EWADD: ``a * real_a + b * real_b`` clipped to INT8.

    Args:
        a: INT8 tensor.
        b: INT8 tensor.
        real_a: Scale ratio of ``a``.
        real_b: Scale ratio of ``b``.

    Returns:
        The real sum in output LSBs, clipped to ``[-128, 127]``.
    """
    return [min(max(x * real_a + y * real_b, -128.0), 127.0) for x, y in zip(a, b, strict=True)]


def swiglu_i8(
    gate: Sequence[int],
    up: Sequence[int],
    multiplier: int,
    shift: int,
    gate_frac_bits: int = 5,
) -> list[int]:
    """SwiGLU gate multiply: ``requantize(silu_i8(gate) * up)``.

    Args:
        gate: INT8 gate projection with ``gate_frac_bits`` fractional bits.
        up: INT8 up projection, same length.
        multiplier: Requantiser mantissa (:func:`npu_golden.quant.quantize_multiplier`
            of ``2**-gate_frac_bits * scale_up / scale_out``).
        shift: Requantiser shift.
        gate_frac_bits: Fractional bits of the gate and of the SiLU output.

    Returns:
        INT8 outputs.

    Raises:
        ValueError: For an empty input, lengths that differ or values outside INT8.
    """
    if not gate or len(gate) != len(up):
        raise ValueError("gate and up must be non-empty and of the same length")
    _check_i8(up, "up")
    activated = silu_i8(gate, gate_frac_bits, gate_frac_bits)
    return [requantize(s * u, multiplier, shift) for s, u in zip(activated, up, strict=True)]


def swiglu_ref(
    gate: Sequence[int], up: Sequence[int], real: float, gate_frac_bits: int = 5
) -> list[float]:
    """Reference of the gate multiply on the SiLU table's integer output.

    The SiLU table's own error is the SiLU row of the numerics table; this
    reference isolates the multiply and requantisation step.

    Args:
        gate: INT8 gate.
        up: INT8 up projection.
        real: The requantiser's real factor.
        gate_frac_bits: Fractional bits of the gate.

    Returns:
        ``silu_i8(gate) * up * real`` clipped to INT8, in output LSBs.
    """
    activated = silu_i8(gate, gate_frac_bits, gate_frac_bits)
    return [min(max(s * u * real, -128.0), 127.0) for s, u in zip(activated, up, strict=True)]
