"""Integer softmax over INT8 logits with a base-2 exponent table, UINT8 output.

Method (all integer):

1. ``d_i = max(q) - q_i >= 0`` (logits share the scale ``2**-frac_bits``).
2. ``exp(-d * s) = 2**(-d * s * log2 e)``. With ``log2 e`` in Q16,
   ``t = d * LOG2E_Q16`` is the exponent in units of ``2**-(frac_bits + 16)``;
   its integer part ``n`` becomes a right shift and its fraction indexes a
   257-entry table of ``2**(-k / 256)`` in Q16 with linear interpolation on
   the next 8 bits.
3. ``p_i = round(e_i * 256 / sum(e))`` (ties up), saturated to 255, so the
   outputs sum to about 256.

The worst error against the real softmax comes from the output rounding (at
most half an LSB, ``2**-9``) and from saturating probability 1 to 255/256
(at most one LSB, ``2**-8``); the table error is about ``2**-17``.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from npu_golden.quant import int_range

#: log2(e) in Q16.
LOG2E_Q16 = round(math.log2(math.e) * 65536)
#: ``2**(-k / 256)`` in Q16 for k = 0..256 (257 entries, for interpolation).
EXP2_LUT: tuple[int, ...] = tuple(round(2.0 ** (-k / 256) * 65536) for k in range(257))

_Q = 16
_OUT_ONE = 256
_OUT_MAX = 255


def _check(logits: Sequence[int], frac_bits: int) -> None:
    """Raise ValueError for an empty or out-of-range input or bad frac_bits."""
    if not 0 <= frac_bits <= 7:
        raise ValueError("frac_bits must be 0..7")
    if not logits:
        raise ValueError("softmax needs at least one logit")
    low, high = int_range(8)
    bad = next((v for v in logits if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"logits holds {bad}, outside INT8 ({low}..{high})")


def _exp2_neg(t: int, total_frac: int) -> int:
    """Return ``2**(-t / 2**total_frac)`` in Q16 for ``t >= 0``."""
    shift = t >> total_frac
    fraction = t & ((1 << total_frac) - 1)
    r16 = fraction >> (total_frac - _Q)
    index, low = r16 >> 8, r16 & 0xFF
    upper, lower = EXP2_LUT[index], EXP2_LUT[index + 1]
    value = upper - (((upper - lower) * low + 128) >> 8)
    return value >> shift


def softmax_i8(logits: Sequence[int], frac_bits: int = 4) -> list[int]:
    """Integer softmax.

    Args:
        logits: INT8 logits with ``frac_bits`` fractional bits.
        frac_bits: Fractional bits of the logits (scale ``2**-frac_bits``).

    Returns:
        UINT8 probabilities in units of 1/256 (probability one saturates to 255).

    Raises:
        ValueError: For an empty input, a value outside INT8 or frac_bits
            outside 0..7.
    """
    _check(logits, frac_bits)
    top = max(logits)
    exps = [_exp2_neg((top - q) * LOG2E_Q16, frac_bits + _Q) for q in logits]
    total = sum(exps)
    return [min((e * 2 * _OUT_ONE + total) // (2 * total), _OUT_MAX) for e in exps]


def softmax_ref(logits: Sequence[int], frac_bits: int = 4) -> list[float]:
    """Float reference softmax of the dequantised logits.

    Args:
        logits: INT8 logits.
        frac_bits: Fractional bits of the logits.

    Returns:
        Real probabilities summing to 1.

    Raises:
        ValueError: As :func:`softmax_i8`.
    """
    _check(logits, frac_bits)
    scale = 2.0**-frac_bits
    top = max(logits)
    exps = [math.exp((q - top) * scale) for q in logits]
    total = sum(exps)
    return [e / total for e in exps]
