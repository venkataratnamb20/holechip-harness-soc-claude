"""INT8 2-D convolution with zero padding, stride and groups, INT32 accumulators.

The CONV command (``0x12``) tiles a convolution onto the MAC array; this
function defines its integer result bit for bit before requantisation (the
write-back is :func:`npu_golden.quant.requantize`). Layout: input
``x[c][h][w]``, weights ``w[k][c_per_group][kh][kw]``, output
``y[k][oh][ow]``; channel ``k`` reads the ``Cin / groups`` input channels of
its group, so ``groups = Cin`` is a depthwise convolution (YOLO11's detect
head) and ``groups = 1`` an ordinary one. Padding adds zeros (activations
are symmetric, zero point 0). The reduction of one output is
``Cin / groups x kh x kw`` terms, and the accumulator width is checked
against it before any arithmetic, as for GEMM.
"""

from __future__ import annotations

from collections.abc import Sequence

from npu_golden.gemm import required_acc_bits
from npu_golden.quant import int_range

Tensor3 = Sequence[Sequence[Sequence[int]]]
Tensor4 = Sequence[Sequence[Sequence[Sequence[int]]]]


def output_size(size: int, kernel: int, stride: int, padding: int) -> int:
    """Return one output dimension of a convolution or pooling window.

    Args:
        size: Input dimension.
        kernel: Window size.
        stride: Step between windows (at least 1).
        padding: Zeros added on each side (at least 0).

    Returns:
        ``(size + 2 * padding - kernel) // stride + 1``.

    Raises:
        ValueError: For a non-positive stride, a negative padding or a window
            larger than the padded input.
    """
    if stride < 1 or padding < 0 or kernel < 1:
        raise ValueError("kernel and stride must be >= 1 and padding >= 0")
    if kernel > size + 2 * padding:
        raise ValueError(f"a {kernel}-wide window does not fit {size} + 2 x {padding}")
    return (size + 2 * padding - kernel) // stride + 1


def conv_reduction(x: Tensor3, w: Tensor4, groups: int = 1) -> int:
    """Return the length of one output's dot product: ``Cin / groups x kh x kw``.

    Args:
        x: Input ``[Cin][H][W]``.
        w: Weights ``[Cout][Cin / groups][kh][kw]``.
        groups: Channel groups.

    Returns:
        The reduction length.
    """
    return (len(x) // groups) * len(w[0][0]) * len(w[0][0][0])


def _check(x: Tensor3, w: Tensor4, groups: int) -> tuple[int, int, int, int, int, int]:
    """Validate shapes and ranges; return ``(cin, h, wd, cout, kh, kw)``."""
    if not x or not x[0] or not x[0][0] or not w or not w[0] or not w[0][0] or not w[0][0][0]:
        raise ValueError("x and w must be non-empty")
    cin, h, wd = len(x), len(x[0]), len(x[0][0])
    cout, cpg, kh, kw = len(w), len(w[0]), len(w[0][0]), len(w[0][0][0])
    if groups < 1 or cin % groups or cout % groups:
        raise ValueError(f"groups {groups} must divide Cin {cin} and Cout {cout}")
    if cpg != cin // groups:
        raise ValueError(f"weights hold {cpg} channels per group; Cin / groups is {cin // groups}")
    if any(len(plane) != h or any(len(row) != wd for row in plane) for plane in x):
        raise ValueError("every input channel must be H x W")
    if any(
        len(k) != cpg or any(len(p) != kh or any(len(r) != kw for r in p) for p in k) for k in w
    ):
        raise ValueError("every weight kernel must be (Cin / groups) x kh x kw")
    low, high = int_range(8)
    for name, values in (
        ("x", [v for plane in x for row in plane for v in row]),
        ("w", [v for k in w for p in k for r in p for v in r]),
    ):
        bad = next((v for v in values if not low <= v <= high), None)
        if bad is not None:
            raise ValueError(f"{name} holds {bad}, outside INT8 ({low}..{high})")
    return cin, h, wd, cout, kh, kw


def conv2d_i8(
    x: Tensor3,
    w: Tensor4,
    stride: int = 1,
    padding: int = 0,
    groups: int = 1,
    acc_bits: int = 32,
) -> list[list[list[int]]]:
    """Exact INT8 convolution into wide accumulators.

    Args:
        x: INT8 input ``[Cin][H][W]``.
        w: INT8 weights ``[Cout][Cin / groups][kh][kw]``.
        stride: Stride in both dimensions.
        padding: Zero padding on every side.
        groups: Channel groups (``Cin`` for a depthwise convolution).
        acc_bits: Accumulator width.

    Returns:
        The exact ``[Cout][OH][OW]`` sums.

    Raises:
        ValueError: For malformed shapes, values outside INT8 or a bad
            stride, padding or group count.
        OverflowError: When the reduction needs more than ``acc_bits`` bits.
    """
    cin, h, wd, cout, kh, kw = _check(x, w, groups)
    oh, ow = output_size(h, kh, stride, padding), output_size(wd, kw, stride, padding)
    needed = required_acc_bits(conv_reduction(x, w, groups))
    if needed > acc_bits:
        raise OverflowError(f"the reduction needs {needed} bits; the accumulator has {acc_bits}")
    cpg, kpg = cin // groups, cout // groups

    def pixel(c: int, i: int, j: int) -> int:
        inside = 0 <= i < h and 0 <= j < wd
        return x[c][i][j] if inside else 0

    out = []
    for k in range(cout):
        first = (k // kpg) * cpg
        plane = []
        for oi in range(oh):
            row = []
            for oj in range(ow):
                top, left = oi * stride - padding, oj * stride - padding
                row.append(
                    sum(
                        w[k][c][a][b] * pixel(first + c, top + a, left + b)
                        for c in range(cpg)
                        for a in range(kh)
                        for b in range(kw)
                    )
                )
            plane.append(row)
        out.append(plane)
    return out


def conv2d_ref(
    x: Tensor3, w: Tensor4, stride: int = 1, padding: int = 0, groups: int = 1
) -> list[list[list[float]]]:
    """Float reference of :func:`conv2d_i8` (no accumulator limit).

    Args:
        x: Input ``[Cin][H][W]``.
        w: Weights ``[Cout][Cin / groups][kh][kw]``.
        stride: Stride.
        padding: Zero padding.
        groups: Channel groups.

    Returns:
        The convolution computed in floating point on an explicitly padded copy
        of the input (an independent formulation of the same sum).
    """
    h, wd = len(x[0]), len(x[0][0])
    padded = [
        [[0.0] * (wd + 2 * padding) for _ in range(padding)]
        + [[0.0] * padding + [float(v) for v in row] + [0.0] * padding for row in plane]
        + [[0.0] * (wd + 2 * padding) for _ in range(padding)]
        for plane in x
    ]
    cout, cpg, kh, kw = len(w), len(w[0]), len(w[0][0]), len(w[0][0][0])
    oh = (h + 2 * padding - kh) // stride + 1
    ow = (wd + 2 * padding - kw) // stride + 1
    kpg = cout // groups
    return [
        [
            [
                sum(
                    float(w[k][c][a][b])
                    * padded[(k // kpg) * cpg + c][oi * stride + a][oj * stride + b]
                    for c in range(cpg)
                    for a in range(kh)
                    for b in range(kw)
                )
                for oj in range(ow)
            ]
            for oi in range(oh)
        ]
        for k in range(cout)
    ]
