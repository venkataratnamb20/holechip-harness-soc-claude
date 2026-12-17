"""Max and average pooling of INT8 feature maps (POOL, ``0x25``).

Layout ``x[c][h][w]``; square windows of ``kernel x kernel`` with a stride
and padding on every side. Padded positions are not values: max pooling
ignores them (YOLO11's SPPF pools 5 x 5 with padding 2) and average pooling
divides by the number of real values in the window (``count_include_pad``
false). A global average pool is ``kernel`` equal to the map size
(ResNet50's 7 x 7 head). Average pooling rounds the exact mean to nearest,
ties away from zero; the engine divides by a window count of at most 64 with
a reciprocal table and one correction step, which gives the same integer.
"""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

from npu_golden.conv import output_size
from npu_golden.quant import int_range, round_half_away

Tensor3 = Sequence[Sequence[Sequence[int]]]

#: Largest window the pooling unit's reciprocal table serves (8 x 8).
MAX_WINDOW = 64


def _windows(x: Tensor3, kernel: int, stride: int, padding: int) -> list[list[list[list[int]]]]:
    """Return the real values of every window, ``[c][oi][oj] -> values``."""
    if not x or not x[0] or not x[0][0]:
        raise ValueError("x must be non-empty")
    h, wd = len(x[0]), len(x[0][0])
    if any(len(plane) != h or any(len(row) != wd for row in plane) for plane in x):
        raise ValueError("every channel must be H x W")
    if padding >= kernel:
        raise ValueError("padding must be smaller than the kernel, so no window is empty")
    if kernel * kernel > MAX_WINDOW:
        raise ValueError(f"a {kernel} x {kernel} window exceeds {MAX_WINDOW} values")
    low, high = int_range(8)
    bad = next((v for plane in x for row in plane for v in row if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"x holds {bad}, outside INT8 ({low}..{high})")
    oh, ow = output_size(h, kernel, stride, padding), output_size(wd, kernel, stride, padding)
    return [
        [
            [
                [
                    plane[i][j]
                    for i in range(oi * stride - padding, oi * stride - padding + kernel)
                    for j in range(oj * stride - padding, oj * stride - padding + kernel)
                    if 0 <= i < h and 0 <= j < wd
                ]
                for oj in range(ow)
            ]
            for oi in range(oh)
        ]
        for plane in x
    ]


def maxpool2d_i8(x: Tensor3, kernel: int, stride: int = 1, padding: int = 0) -> list:
    """Max pooling (exact).

    Args:
        x: INT8 map ``[C][H][W]``.
        kernel: Window size.
        stride: Stride.
        padding: Padding on each side (ignored positions), below ``kernel``.

    Returns:
        INT8 ``[C][OH][OW]``.

    Raises:
        ValueError: For malformed input, values outside INT8 or a bad window.
    """
    return [
        [[max(w) for w in row] for row in plane] for plane in _windows(x, kernel, stride, padding)
    ]


def avgpool2d_i8(x: Tensor3, kernel: int, stride: int = 1, padding: int = 0) -> list:
    """Average pooling: the mean of the real values, rounded ties away from zero.

    Args:
        x: INT8 map ``[C][H][W]``.
        kernel: Window size (at most 8).
        stride: Stride.
        padding: Padding on each side (excluded from the count), below ``kernel``.

    Returns:
        INT8 ``[C][OH][OW]``.

    Raises:
        ValueError: For malformed input, values outside INT8 or a bad window.
    """
    return [
        [[round_half_away(Fraction(sum(w), len(w))) for w in row] for row in plane]
        for plane in _windows(x, kernel, stride, padding)
    ]


def avgpool2d_ref(x: Tensor3, kernel: int, stride: int = 1, padding: int = 0) -> list:
    """Float reference of :func:`avgpool2d_i8`.

    Args:
        x: INT8 map.
        kernel: Window size.
        stride: Stride.
        padding: Padding.

    Returns:
        Real means ``[C][OH][OW]``.
    """
    return [
        [[sum(float(v) for v in w) / len(w) for w in row] for row in plane]
        for plane in _windows(x, kernel, stride, padding)
    ]
