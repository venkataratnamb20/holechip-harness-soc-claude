"""Convolutions as the CN-4K array runs them (INT8, INT32 accumulators).

* :func:`conv2d_i8`: the CONV command lowers a dense convolution to a GEMM.
  The array controller reads the input map from SRAM in im2col order (one
  row per output pixel, ``kh x kw x Cin`` values, zero for padded positions)
  and the weights as a ``(kh x kw x Cin) x Cout`` matrix, so the result is
  :func:`npu_golden.gemm.gemm_i8` of those two matrices. Its reduction is
  ``Cin x kh x kw`` (4608 for ResNet-50's 3 x 3 x 512 layers).
* :func:`depthwise_conv2d_i8`: depthwise layers (MobileNet-style) run on the
  64 multiply-accumulate lanes of the ELTWISE engine, one channel per lane;
  the reduction is ``kh x kw``.

Layouts: input ``x[h][w][c]``, dense weights ``w[i][j][c][o]``, depthwise
weights ``w[i][j][c]``; output ``y[h][w][o]`` (or ``[c]``). Padding is zero
on all four sides; stride is the same in both directions.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from npu_golden.gemm import gemm_i8, gemm_ref
from npu_golden.quant import int_range

Tensor = Sequence[Any]


def _shape(x: Tensor) -> tuple[int, int, int]:
    """Return ``(H, W, C)`` of a rectangular non-empty map."""
    if not x or not x[0] or not x[0][0]:
        raise ValueError("x must be a non-empty H x W x C tensor")
    h, w, c = len(x), len(x[0]), len(x[0][0])
    if any(len(row) != w or any(len(px) != c for px in row) for row in x):
        raise ValueError("x must be rectangular")
    return h, w, c


def _out_size(size: int, k: int, stride: int, pad: int) -> int:
    """Return an output dimension, refusing a window that does not fit."""
    if stride < 1 or pad < 0:
        raise ValueError("stride must be >= 1 and pad >= 0")
    span = size + 2 * pad - k
    if span < 0:
        raise ValueError(f"a {k}-wide window does not fit {size} + 2 x {pad}")
    return span // stride + 1


def im2col(x: Tensor, kh: int, kw: int, stride: int = 1, pad: int = 0) -> list[list[int]]:
    """Return the im2col matrix: one row of ``kh x kw x C`` values per output pixel.

    Args:
        x: ``H x W x C`` INT8 input.
        kh: Window height.
        kw: Window width.
        stride: Stride.
        pad: Zero padding on each side.

    Returns:
        ``(Hout x Wout) x (kh x kw x C)`` rows in output raster order; within a
        row the order is window row, window column, channel.

    Raises:
        ValueError: For a malformed input or a window that does not fit.
    """
    h, w, c = _shape(x)
    ho, wo = _out_size(h, kh, stride, pad), _out_size(w, kw, stride, pad)
    rows = []
    for oy in range(ho):
        for ox in range(wo):
            row = []
            for i in range(kh):
                for j in range(kw):
                    y, z = oy * stride + i - pad, ox * stride + j - pad
                    inside = 0 <= y < h and 0 <= z < w
                    row.extend(x[y][z] if inside else [0] * c)
            rows.append(row)
    return rows


def _dense_weights(weights: Tensor, c: int) -> tuple[int, int, int, list[list[int]]]:
    """Return ``(kh, kw, Cout, matrix)`` of dense weights ``w[i][j][c][o]``."""
    kh, kw = len(weights), len(weights[0])
    if any(len(row) != kw for row in weights) or any(len(px) != c for row in weights for px in row):
        raise ValueError(f"weights must be kh x kw x {c} x Cout")
    cout = len(weights[0][0][0])
    matrix = [list(weights[i][j][ch]) for i in range(kh) for j in range(kw) for ch in range(c)]
    if any(len(r) != cout for r in matrix):
        raise ValueError("every weight vector must have Cout values")
    return kh, kw, cout, matrix


def _reshape(flat: list[list[Any]], wo: int) -> list[list[list[Any]]]:
    """Fold output rows back into ``Hout x Wout x Cout``."""
    return [flat[r : r + wo] for r in range(0, len(flat), wo)]


def conv2d_i8(x: Tensor, weights: Tensor, stride: int = 1, pad: int = 0) -> list[list[list[int]]]:
    """Dense INT8 convolution as im2col and an INT8 GEMM.

    Args:
        x: ``H x W x Cin`` INT8 input.
        weights: ``kh x kw x Cin x Cout`` INT8 weights.
        stride: Stride.
        pad: Zero padding on each side.

    Returns:
        ``Hout x Wout x Cout`` exact INT32 sums.

    Raises:
        ValueError: For malformed operands or values outside INT8.
        OverflowError: When ``Cin x kh x kw`` overflows the INT32 accumulator.
    """
    h, w, c = _shape(x)
    kh, kw, _, matrix = _dense_weights(weights, c)
    wo = _out_size(w, kw, stride, pad)
    return _reshape(gemm_i8(im2col(x, kh, kw, stride, pad), matrix), wo)


def conv2d_ref(
    x: Tensor, weights: Tensor, stride: int = 1, pad: int = 0
) -> list[list[list[float]]]:
    """Float reference of :func:`conv2d_i8` (exact for these integer sizes)."""
    h, w, c = _shape(x)
    kh, kw, _, matrix = _dense_weights(weights, c)
    return _reshape(gemm_ref(im2col(x, kh, kw, stride, pad), matrix), _out_size(w, kw, stride, pad))


def depthwise_conv2d_i8(
    x: Tensor, weights: Tensor, stride: int = 1, pad: int = 0
) -> list[list[list[int]]]:
    """Depthwise INT8 convolution on the ELTWISE multiply-accumulate lanes.

    Args:
        x: ``H x W x C`` INT8 input.
        weights: ``kh x kw x C`` INT8 weights (one filter per channel).
        stride: Stride.
        pad: Zero padding on each side.

    Returns:
        ``Hout x Wout x C`` exact sums (at most 22 bits for a 3 x 3 window).

    Raises:
        ValueError: For malformed operands or values outside INT8.
    """
    h, w, c = _shape(x)
    kh, kw = len(weights), len(weights[0])
    if any(len(row) != kw or any(len(px) != c for px in row) for row in weights):
        raise ValueError(f"weights must be kh x kw x {c}")
    low, high = int_range(8)
    values = [v for row in x for px in row for v in px] + [
        v for row in weights for px in row for v in px
    ]
    bad = next((v for v in values if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"an operand holds {bad}, outside INT8 ({low}..{high})")
    wo = _out_size(w, kw, stride, pad)
    taps = [weights[i][j] for i in range(kh) for j in range(kw)]
    flat = []
    for row in im2col(x, kh, kw, stride, pad):
        windows = [row[t * c : (t + 1) * c] for t in range(kh * kw)]
        flat.append(
            [
                sum(win[ch] * tap[ch] for win, tap in zip(windows, taps, strict=True))
                for ch in range(c)
            ]
        )
    return _reshape(flat, wo)
