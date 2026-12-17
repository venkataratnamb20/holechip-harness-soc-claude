"""Integer softmax over INT8 logits with a base-2 exponent table.

Two output widths share one datapath:

* :func:`softmax_i8`: UINT8 probabilities in 1/256 steps, for rows of at most
  127 logits;
* :func:`softmax_i8_u16`: UINT16 probabilities in 1/65536 steps, for rows of
  at most 32767 logits (attention over long contexts).

Method (all integer):

1. ``d_i = max(q) - q_i >= 0`` (logits share the scale ``2**-frac_bits``).
2. ``exp(-d * s) = 2**(-d * s * log2 e)``. With ``log2 e`` in Q16,
   ``t = d * LOG2E_Q16`` is the exponent in units of ``2**-(frac_bits + 16)``;
   its integer part ``n`` becomes a right shift and its fraction indexes a
   257-entry table of ``2**(-k / 256)`` in Q16 with linear interpolation on
   the next 8 bits. The UINT16 variant keeps 14 more fraction bits of each
   exponential (Q30) before the shift, so a long tail of small
   probabilities is not flushed to zero; its row sum needs ``ceil(log2(n)) +
   31`` bits (43 bits at 4096 logits).
3. ``p_i = round(e_i * 2**bits / sum(e))`` (ties up), saturated to
   ``2**bits - 1``, so the outputs sum to about ``2**bits``.

**Row-length limit.** A row of ``n`` logits needs an output LSB below
``1 / (2 n)``: otherwise a uniform row rounds every probability to zero (a
uniform 4096-long row in UINT8 returns all zeros, while every element stays
"within" an absolute error bound of one LSB). :func:`max_row_length` gives the
limit of each width (127 for UINT8, 32767 for UINT16) and both functions
refuse longer rows. Choose the width from the longest sequence the
requirements name.

**Row sum.** Each output rounds by at most half an LSB and saturation takes
one more, so ``|sum(p) - 1| <= (n / 2 + 1) * 2**-bits``
(:func:`row_sum_tolerance`); the vectors record the worst measured row-sum
error against that tolerance, because a per-element absolute bound cannot see
a loss of probability mass.

The worst element error against the real softmax comes from the output
rounding (at most half an LSB) and from saturating probability one (at most
one LSB); the table error is about ``2**-17`` relative.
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
#: Extra fraction bits of the exponentials in the UINT16 variant (Q30).
_WIDE_EXTRA = 14
_NAMES = {8: "softmax_i8", 16: "softmax_i8_u16"}


def max_row_length(out_bits: int) -> int:
    """Return the longest row an output width supports.

    Args:
        out_bits: Output width in bits (8 or 16 here).

    Returns:
        The largest ``n`` with ``2**-out_bits < 1 / (2 n)``: 127 for UINT8,
        32767 for UINT16.
    """
    return (1 << (out_bits - 1)) - 1


def row_sum_tolerance(n: int, out_bits: int) -> float:
    """Return how far the probabilities of an ``n``-long row may sum from one.

    Args:
        n: Row length.
        out_bits: Output width in bits.

    Returns:
        ``(n / 2 + 1) * 2**-out_bits``: half an LSB of rounding per output and
        one LSB of saturation.
    """
    return (n / 2 + 1) / (1 << out_bits)


def row_sum_error(probs: Sequence[int], out_bits: int) -> float:
    """Return ``|sum(p) - 1|`` of one row of integer probabilities.

    Args:
        probs: Probabilities in units of ``2**-out_bits``.
        out_bits: Output width in bits.

    Returns:
        The row-sum error in probability units.
    """
    return abs(sum(probs) / (1 << out_bits) - 1)


def _check(logits: Sequence[int], frac_bits: int, out_bits: int | None = None) -> None:
    """Raise ValueError for an empty, out-of-range or too long input or bad frac_bits."""
    if not 0 <= frac_bits <= 7:
        raise ValueError("frac_bits must be 0..7")
    if not logits:
        raise ValueError("softmax needs at least one logit")
    low, high = int_range(8)
    bad = next((v for v in logits if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"logits holds {bad}, outside INT8 ({low}..{high})")
    if out_bits is not None and len(logits) > max_row_length(out_bits):
        hint = "use softmax_i8_u16" if out_bits == 8 else "split the row or widen the output"
        raise ValueError(
            f"a row of {len(logits)} logits is longer than {_NAMES[out_bits]} allows "
            f"({max_row_length(out_bits)}: the output LSB must stay below 1/(2 n)); {hint}"
        )


def _exp2_neg(t: int, total_frac: int, extra: int = 0) -> int:
    """Return ``2**(-t / 2**total_frac)`` in Q(16 + extra) for ``t >= 0``."""
    shift = t >> total_frac
    fraction = t & ((1 << total_frac) - 1)
    r16 = fraction >> (total_frac - _Q)
    index, low = r16 >> 8, r16 & 0xFF
    upper, lower = EXP2_LUT[index], EXP2_LUT[index + 1]
    value = upper - (((upper - lower) * low + 128) >> 8)
    return (value << extra) >> shift


def _softmax(logits: Sequence[int], frac_bits: int, out_bits: int, extra: int) -> list[int]:
    """Integer softmax with ``out_bits`` output bits and ``extra`` exponent bits."""
    _check(logits, frac_bits, out_bits)
    top = max(logits)
    exps = [_exp2_neg((top - q) * LOG2E_Q16, frac_bits + _Q, extra) for q in logits]
    total = sum(exps)
    one = 1 << out_bits
    return [min((e * 2 * one + total) // (2 * total), one - 1) for e in exps]


def softmax_i8(logits: Sequence[int], frac_bits: int = 4) -> list[int]:
    """Integer softmax with UINT8 output.

    Args:
        logits: INT8 logits with ``frac_bits`` fractional bits; at most 127.
        frac_bits: Fractional bits of the logits (scale ``2**-frac_bits``).

    Returns:
        UINT8 probabilities in units of 1/256 (probability one saturates to 255).

    Raises:
        ValueError: For an empty input, a value outside INT8, frac_bits
            outside 0..7, or more than 127 logits (use :func:`softmax_i8_u16`).
    """
    return _softmax(logits, frac_bits, 8, 0)


def softmax_i8_u16(logits: Sequence[int], frac_bits: int = 4) -> list[int]:
    """Integer softmax with UINT16 output, for long rows.

    Args:
        logits: INT8 logits with ``frac_bits`` fractional bits; at most 32767.
        frac_bits: Fractional bits of the logits (scale ``2**-frac_bits``).

    Returns:
        UINT16 probabilities in units of 1/65536 (probability one saturates
        to 65535).

    Raises:
        ValueError: For an empty input, a value outside INT8, frac_bits
            outside 0..7, or more than 32767 logits.
    """
    return _softmax(logits, frac_bits, 16, _WIDE_EXTRA)


def softmax_ref(logits: Sequence[int], frac_bits: int = 4) -> list[float]:
    """Float reference softmax of the dequantised logits (any row length).

    Args:
        logits: INT8 logits.
        frac_bits: Fractional bits of the logits.

    Returns:
        Real probabilities summing to 1.

    Raises:
        ValueError: For an empty input, a value outside INT8 or frac_bits
            outside 0..7.
    """
    _check(logits, frac_bits)
    scale = 2.0**-frac_bits
    top = max(logits)
    exps = [math.exp((q - top) * scale) for q in logits]
    total = sum(exps)
    return [e / total for e in exps]


# --- 16-bit logits with a causal valid length (CN-4K attention) --------------

#: Largest fractional width of INT16 logits.
MAX_FRAC_I16 = 12


def _check_i16(logits: Sequence[int], frac_bits: int, valid: int | None) -> int:
    """Validate INT16 logits and return the valid length."""
    if not 0 <= frac_bits <= MAX_FRAC_I16:
        raise ValueError(f"frac_bits must be 0..{MAX_FRAC_I16}")
    if not logits:
        raise ValueError("softmax needs at least one logit")
    low, high = int_range(16)
    bad = next((v for v in logits if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"logits holds {bad}, outside INT16 ({low}..{high})")
    n = len(logits) if valid is None else valid
    if not 1 <= n <= len(logits):
        raise ValueError(f"valid must be 1..{len(logits)}")
    return n


def softmax_i16_u16(
    logits: Sequence[int], frac_bits: int = 8, valid: int | None = None
) -> list[int]:
    """Integer softmax of INT16 logits with UINT16 output and a causal mask.

    The attention scores of the W4A16 path arrive as INT16 logits (the
    requantisation of ``Q.K^T`` folds the ``1/sqrt(head_dim)`` scale). The
    datapath is :func:`softmax_i8_u16`'s with a 16-bit subtractor: the
    exponent ``t = (max - q) * log2(e)`` shifts out to zero for differences
    beyond the Q30 range. Positions from ``valid`` on are masked (the causal
    mask of a query at position ``valid - 1``): they output 0 and take no
    part in the maximum or the sum.

    Args:
        logits: INT16 logits with ``frac_bits`` fractional bits; at most
            32767 of them.
        frac_bits: Fractional bits of the logits (0..12).
        valid: Number of leading positions kept (default: all).

    Returns:
        UINT16 probabilities in units of 1/65536; masked positions are 0.

    Raises:
        ValueError: For an empty input, a value outside INT16, frac_bits
            outside 0..12, a valid length outside 1..len, or more than 32767
            logits.
    """
    n = _check_i16(logits, frac_bits, valid)
    if len(logits) > max_row_length(16):
        raise ValueError(
            f"a row of {len(logits)} logits is longer than softmax_i16_u16 allows "
            f"({max_row_length(16)}: the output LSB must stay below 1/(2 n))"
        )
    kept = logits[:n]
    top = max(kept)
    exps = [_exp2_neg((top - q) * LOG2E_Q16, frac_bits + _Q, _WIDE_EXTRA) for q in kept]
    total = sum(exps)
    one = 1 << 16
    probs = [min((e * 2 * one + total) // (2 * total), one - 1) for e in exps]
    return probs + [0] * (len(logits) - n)


def softmax_i16_ref(
    logits: Sequence[int], frac_bits: int = 8, valid: int | None = None
) -> list[float]:
    """Float reference of :func:`softmax_i16_u16` (masked positions are 0).

    Args:
        logits: INT16 logits.
        frac_bits: Fractional bits of the logits.
        valid: Number of leading positions kept (default: all).

    Returns:
        Real probabilities of the kept positions, then zeros.

    Raises:
        ValueError: For the input errors of :func:`softmax_i16_u16` other
            than the row-length limit.
    """
    n = _check_i16(logits, frac_bits, valid)
    scale = 2.0**-frac_bits
    kept = logits[:n]
    top = max(kept)
    exps = [math.exp((q - top) * scale) for q in kept]
    total = sum(exps)
    return [e / total for e in exps] + [0.0] * (len(logits) - n)
