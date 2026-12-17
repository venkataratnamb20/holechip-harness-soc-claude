"""Element-wise and reshaping operators of the AVS-1 vector DSP, bit exact.

Tensors are nested lists in HWC order (``x[row][col][channel]``), INT8 unless
stated. The vector DSP (BLK-cnn-vector) runs these between the array's
layers; their descriptors are ``ADD``, ``CONCAT``, ``ARGMAX`` and ``RESIZE``
(ADASVISIONSOC-AP-ISA).

* :func:`add_i8` is the residual addition of two tensors with their own
  scales: each input is multiplied by a 16-bit unsigned multiplier, the two
  products are summed exactly and one rounding right shift (ties away from
  zero) and INT8 saturation give the output. :func:`add_multipliers` encodes
  the two real scale ratios.
* :func:`concat_i8` concatenates two tensors along the channel axis, each
  requantised to the output scale with :func:`npu_golden.quant.requantize`
  (31-bit multiplier and shift); a ratio of exactly 1 passes values through.
* :func:`argmax_i8` returns the index of the largest value of each row, the
  lowest index on a tie.
* :func:`resize_nearest_i8` is nearest-neighbour upsampling by an integer
  factor.
* :func:`space_to_depth` and :func:`focus_kernel` are the compiler's mapping
  of YOLOX's Focus stem: a space-to-depth step followed by a 3 x 3 convolution
  with padding 1 equals one 6 x 6 convolution with stride 2 and padding 2 on
  the original image, with the kernel taps permuted, so the engine runs the
  stem as an ordinary ``CONV`` descriptor and no data is reshaped.
"""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

from npu_golden.quant import int_range, requantize, round_half_away, saturate

Tensor = Sequence[Sequence[Sequence[int]]]
Kernel = Sequence[Sequence[Sequence[Sequence[int]]]]

#: Width of the ADD multipliers (unsigned).
ADD_MULTIPLIER_BITS = 16
#: Largest ADD shift: products and their sum stay inside INT32.
ADD_MAX_SHIFT = 31
#: YOLOX Focus order of the four sub-images, as (row offset, column offset):
#: top left, bottom left, top right, bottom right (``torch.cat`` order).
FOCUS_ORDER = ((0, 0), (1, 0), (0, 1), (1, 1))


def _check_int8(values: Sequence[int], name: str) -> None:
    """Raise ValueError when a value is outside INT8."""
    low, high = int_range(8)
    bad = next((v for v in values if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"{name} holds {bad}, outside INT8 ({low}..{high})")


def _shape(x: Tensor, name: str = "x") -> tuple[int, int, int]:
    """Return (H, W, C) of a rectangular, non-empty tensor."""
    if not x or not x[0] or not x[0][0]:
        raise ValueError(f"{name} must be a non-empty H x W x C tensor")
    h, w, c = len(x), len(x[0]), len(x[0][0])
    if any(len(row) != w or any(len(px) != c for px in row) for row in x):
        raise ValueError(f"{name} must be rectangular")
    return h, w, c


def _flat(x: Tensor) -> list[int]:
    """Flatten an H x W x C tensor."""
    return [v for row in x for px in row for v in px]


def add_multipliers(ratio_a: float, ratio_b: float) -> tuple[int, int, int]:
    """Encode two real scale ratios for :func:`add_i8`.

    Args:
        ratio_a: Input-a scale over output scale, ``0 < ratio_a < 2**15``.
        ratio_b: Input-b scale over output scale, same range.

    Returns:
        ``(ma, mb, shift)``: the largest shift (at most :data:`ADD_MAX_SHIFT`)
        that keeps both rounded multipliers below ``2**16``, so the larger
        multiplier keeps 15 or 16 significant bits.

    Raises:
        ValueError: For a ratio outside the range.
    """
    limit = 1 << ADD_MULTIPLIER_BITS
    if not (0 < ratio_a < limit / 2 and 0 < ratio_b < limit / 2):
        raise ValueError("ratios must satisfy 0 < ratio < 2**15")
    largest = Fraction(max(ratio_a, ratio_b))
    shift = ADD_MAX_SHIFT
    while shift > 0 and round_half_away(largest * (1 << shift)) >= limit:
        shift -= 1
    ma = round_half_away(Fraction(ratio_a) * (1 << shift))
    mb = round_half_away(Fraction(ratio_b) * (1 << shift))
    return ma, mb, shift


def add_i8(
    a: Sequence[int], b: Sequence[int], multiplier_a: int, multiplier_b: int, shift: int
) -> list[int]:
    """Add two INT8 vectors with their own scales: ``sat8(round((a*ma + b*mb) / 2**shift))``.

    Args:
        a: First input (INT8).
        b: Second input (INT8), as long as ``a``.
        multiplier_a: Unsigned multiplier of ``a``, below ``2**16``.
        multiplier_b: Unsigned multiplier of ``b``, below ``2**16``.
        shift: Right shift, 0 to :data:`ADD_MAX_SHIFT`.

    Returns:
        INT8 sums, rounded half away from zero and saturated.

    Raises:
        ValueError: For different lengths, values outside INT8, or a
            multiplier or shift out of range.
    """
    if len(a) != len(b):
        raise ValueError(f"inputs have {len(a)} and {len(b)} elements")
    _check_int8(a, "a")
    _check_int8(b, "b")
    limit = 1 << ADD_MULTIPLIER_BITS
    if not (0 <= multiplier_a < limit and 0 <= multiplier_b < limit):
        raise ValueError("multipliers must be unsigned 16-bit values")
    if not 0 <= shift <= ADD_MAX_SHIFT:
        raise ValueError(f"shift must be 0..{ADD_MAX_SHIFT}")
    out = []
    for x, y in zip(a, b, strict=True):
        exact = Fraction(x * multiplier_a + y * multiplier_b, 1 << shift)
        out.append(saturate(round_half_away(exact), 8))
    return out


def add_ref(a: Sequence[int], b: Sequence[int], ratio_a: float, ratio_b: float) -> list[float]:
    """Float reference of the residual add, clipped to INT8.

    Args:
        a: First input.
        b: Second input.
        ratio_a: Real scale ratio of ``a``.
        ratio_b: Real scale ratio of ``b``.

    Returns:
        ``clip(a * ratio_a + b * ratio_b, -128, 127)`` per element.
    """
    return [min(max(x * ratio_a + y * ratio_b, -128.0), 127.0) for x, y in zip(a, b, strict=True)]


def concat_i8(
    a: Tensor, b: Tensor, multiplier_a: int, shift_a: int, multiplier_b: int, shift_b: int
) -> list[list[list[int]]]:
    """Concatenate two INT8 tensors along channels, each requantised to the output scale.

    Args:
        a: First input, H x W x Ca.
        b: Second input, H x W x Cb.
        multiplier_a: Requantisation mantissa of ``a`` (``quant.quantize_multiplier``).
        shift_a: Requantisation shift of ``a``.
        multiplier_b: Requantisation mantissa of ``b``.
        shift_b: Requantisation shift of ``b``.

    Returns:
        H x W x (Ca + Cb): ``a``'s requantised channels, then ``b``'s.

    Raises:
        ValueError: For malformed tensors, different H or W, or values outside INT8.
    """
    ha, wa, _ = _shape(a, "a")
    hb, wb, _ = _shape(b, "b")
    if (ha, wa) != (hb, wb):
        raise ValueError(f"inputs are {ha} x {wa} and {hb} x {wb}")
    _check_int8(_flat(a), "a")
    _check_int8(_flat(b), "b")
    return [
        [
            [requantize(v, multiplier_a, shift_a) for v in pa]
            + [requantize(v, multiplier_b, shift_b) for v in pb]
            for pa, pb in zip(ra, rb, strict=True)
        ]
        for ra, rb in zip(a, b, strict=True)
    ]


def argmax_i8(rows: Sequence[Sequence[int]]) -> list[int]:
    """Return the index of the largest INT8 value of each row (lowest index on a tie).

    Args:
        rows: One or more non-empty rows of INT8 values.

    Returns:
        One index per row.

    Raises:
        ValueError: For no rows, an empty row or values outside INT8.
    """
    if not rows or any(not row for row in rows):
        raise ValueError("argmax needs one or more non-empty rows")
    out = []
    for row in rows:
        _check_int8(row, "row")
        best = 0
        for index, value in enumerate(row):
            if value > row[best]:
                best = index
        out.append(best)
    return out


def resize_nearest_i8(x: Tensor, factor: int) -> list[list[list[int]]]:
    """Nearest-neighbour upsampling by an integer factor (exact).

    Args:
        x: Input, H x W x C, INT8.
        factor: Upsampling factor in both dimensions (>= 1).

    Returns:
        (H * factor) x (W * factor) x C with ``out[i][j] = x[i // factor][j // factor]``.

    Raises:
        ValueError: For a malformed tensor, values outside INT8 or a factor below 1.
    """
    h, w, _ = _shape(x)
    if factor < 1:
        raise ValueError("factor must be >= 1")
    _check_int8(_flat(x), "x")
    rows, cols = range(h * factor), range(w * factor)
    return [[list(x[i // factor][j // factor]) for j in cols] for i in rows]


def space_to_depth(x: Tensor) -> list[list[list[int]]]:
    """YOLOX Focus: fold every 2 x 2 block into channels, in :data:`FOCUS_ORDER`.

    Args:
        x: Input, H x W x C with even H and W.

    Returns:
        (H / 2) x (W / 2) x 4C; channel ``q * C + c`` holds sub-image ``q`` of
        :data:`FOCUS_ORDER`, channel ``c``.

    Raises:
        ValueError: For a malformed tensor or an odd H or W.
    """
    h, w, _ = _shape(x)
    if h % 2 or w % 2:
        raise ValueError("space-to-depth needs an even height and width")
    return [
        [
            [v for dy, dx in FOCUS_ORDER for v in x[2 * i + dy][2 * j + dx]]
            for j in range(w // 2)
        ]
        for i in range(h // 2)
    ]


def focus_kernel(w3: Kernel) -> list[list[list[list[int]]]]:
    """Return the 6 x 6 kernel that runs Focus plus a 3 x 3 convolution as one convolution.

    ``conv2d(space_to_depth(x), w3, stride=1, padding=1)`` equals
    ``conv2d(x, focus_kernel(w3), stride=2, padding=2)`` for every input with
    an even height and width: tap ``(ky, kx)`` of the 6 x 6 kernel is tap
    ``(ky // 2, kx // 2)`` of ``w3`` on the sub-image ``(ky % 2, kx % 2)``.

    Args:
        w3: 3 x 3 x 4C x K kernel of the convolution after Focus.

    Returns:
        6 x 6 x C x K kernel.

    Raises:
        ValueError: For a kernel that is not 3 x 3 or whose input channels are
            not a multiple of 4.
    """
    if len(w3) != 3 or any(len(row) != 3 for row in w3) or not w3[0][0]:
        raise ValueError("focus_kernel takes a 3 x 3 x 4C x K kernel")
    channels = len(w3[0][0])
    if channels % 4:
        raise ValueError("the kernel's input channels must be a multiple of 4")
    c = channels // 4
    return [
        [
            [
                list(w3[ky // 2][kx // 2][FOCUS_ORDER.index((ky % 2, kx % 2)) * c + ch])
                for ch in range(c)
            ]
            for kx in range(6)
        ]
        for ky in range(6)
    ]
