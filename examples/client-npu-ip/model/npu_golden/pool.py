"""Max and average pooling of the POOL command (INT8, one channel per lane).

Each of the 64 lanes pools one channel of an ``H x W`` map with a square
``k x k`` window and a stride, without padding (the compiler pads in the DMA
when a model needs it). Max pooling is exact. Average pooling multiplies the
window sum by a reciprocal ``(m, s)`` from
:func:`npu_golden.quant.quantize_multiplier` of ``1 / k**2`` and rounds the
right shift to nearest, ties away from zero; its error against the real mean
is at most half an LSB plus ``|sum| * |m / 2**s - 1 / k**2|`` (below 1e-6 LSB
for windows up to 15 x 15).
"""

from __future__ import annotations

from collections.abc import Sequence

from npu_golden.quant import int_range, quantize_multiplier, requantize

Map = Sequence[Sequence[int]]


def _windows(x: Map, k: int, stride: int) -> list[list[list[int]]]:
    """Return the windows of each output position, row by row."""
    if not x or not x[0] or any(len(row) != len(x[0]) for row in x):
        raise ValueError("x must be a non-empty rectangular map")
    if k < 1 or stride < 1:
        raise ValueError("k and stride must be >= 1")
    h, w = len(x), len(x[0])
    if k > h or k > w:
        raise ValueError(f"a {k} x {k} window does not fit a {h} x {w} map")
    low, high = int_range(8)
    bad = next((v for row in x for v in row if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"x holds {bad}, outside INT8 ({low}..{high})")
    return [
        [
            [x[i + di][j + dj] for di in range(k) for dj in range(k)]
            for j in range(0, w - k + 1, stride)
        ]
        for i in range(0, h - k + 1, stride)
    ]


def maxpool2d_i8(x: Map, k: int, stride: int) -> list[list[int]]:
    """Max pooling.

    Args:
        x: ``H x W`` INT8 map of one channel.
        k: Window size.
        stride: Stride in both directions.

    Returns:
        The pooled INT8 map.

    Raises:
        ValueError: For a malformed map, a window that does not fit, or a
            value outside INT8.
    """
    return [[max(window) for window in row] for row in _windows(x, k, stride)]


def avgpool2d_i8(x: Map, k: int, stride: int) -> list[list[int]]:
    """Average pooling with a fixed-point reciprocal.

    Args:
        x: ``H x W`` INT8 map of one channel.
        k: Window size (1..15).
        stride: Stride in both directions.

    Returns:
        The pooled INT8 map.

    Raises:
        ValueError: As :func:`maxpool2d_i8`, or a window larger than 15.
    """
    if k > 15:
        raise ValueError("average pooling windows are at most 15 x 15")
    multiplier, shift = quantize_multiplier(1.0 / (k * k))
    return [
        [requantize(sum(window), multiplier, shift) for window in row]
        for row in _windows(x, k, stride)
    ]


def avgpool_ref(x: Map, k: int, stride: int) -> list[list[float]]:
    """Real mean of each window (the reference of :func:`avgpool2d_i8`)."""
    return [[sum(window) / (k * k) for window in row] for row in _windows(x, k, stride)]
