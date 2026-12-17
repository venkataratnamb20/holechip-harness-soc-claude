"""Convolutions, per-channel requantisation and max pooling for the SCS-1 NPU.

Tensors are nested lists in HWC order (``x[h][w][c]``); standard convolution
weights are KRSC (``w[k][r][s][c]``: output channel, kernel row, kernel column,
input channel) and depthwise weights CRS (``w[c][r][s]``). Padding is zero for
convolutions (symmetric quantisation, zero point 0) and the INT8 minimum for
max pooling, so a padded position never wins.

The accumulator width is checked before any arithmetic, as in
:mod:`npu_golden.gemm`: production uses 32-bit accumulators, the pilot slice
24-bit (REQ-NUM-001). The fused layer :func:`conv_layer_i8` is the WL-14 pilot
operation: convolution, per-channel requantisation to INT8 and ReLU.
:func:`conv2d_u8i8` is YOLO11n's first layer on the scaler's UINT8 RGB image
(zero point 0, so padding reads 0): the array's UINT8 operand mode.

In the production array a weight-stationary column adds 32 products before its
partial sum leaves the array (21 bits for INT8 x INT8, 21 for UINT8 x INT8);
longer reductions are added in INT32 in the accumulator lanes. Integer
addition is exact, so the result equals the single sum computed here as long
as the INT32 check below holds.
"""

from __future__ import annotations

from collections.abc import Sequence

from npu_golden.gemm import required_acc_bits, required_acc_bits_mixed
from npu_golden.quant import int_range, requantize, saturate

Tensor3 = Sequence[Sequence[Sequence[int]]]
Tensor4 = Sequence[Sequence[Sequence[Sequence[int]]]]


def required_conv_acc_bits(r: int, s: int, c: int, a_bits: int = 8, b_bits: int = 8) -> int:
    """Return the signed accumulator width an ``r x s x c`` reduction needs.

    Args:
        r: Kernel rows.
        s: Kernel columns.
        c: Input channels reduced per output.
        a_bits: Activation width.
        b_bits: Weight width.

    Returns:
        The smallest signed width that holds the worst-case sum.
    """
    return required_acc_bits(r * s * c, a_bits, b_bits)


def _shape(x: Tensor3, name: str, bits: int = 8, signed: bool = True) -> tuple[int, int, int]:
    """Return ``(H, W, C)`` of a rectangular, non-empty tensor of ``bits``-bit values."""
    if not x or not x[0] or not x[0][0]:
        raise ValueError(f"{name} must be a non-empty H x W x C tensor")
    h, w, c = len(x), len(x[0]), len(x[0][0])
    if any(len(row) != w or any(len(px) != c for px in row) for row in x):
        raise ValueError(f"{name} must be a non-empty H x W x C tensor")
    low, high = int_range(bits, signed)
    bad = next((v for row in x for px in row for v in px if not low <= v <= high), None)
    if bad is not None:
        kind = "INT" if signed else "UINT"
        raise ValueError(f"{name} holds {bad}, outside {kind}{bits} ({low}..{high})")
    return h, w, c


def _check_geometry(stride: int, pad: int) -> None:
    """Raise ValueError for a stride below 1 or negative padding."""
    if stride < 1:
        raise ValueError("stride must be >= 1")
    if pad < 0:
        raise ValueError("pad must be >= 0")


def _out_size(size: int, kernel: int, stride: int, pad: int) -> int:
    """Output length of one spatial axis."""
    padded = size + 2 * pad
    if kernel > padded:
        raise ValueError("the kernel is larger than the padded input")
    return (padded - kernel) // stride + 1


def _at(x: Tensor3, i: int, j: int, channel: int, fill: int) -> int:
    """Read ``x[i][j][channel]``, or ``fill`` outside the tensor."""
    if 0 <= i < len(x) and 0 <= j < len(x[0]):
        return x[i][j][channel]
    return fill


def _kernel_shape(w: Tensor4) -> tuple[int, int, int, int]:
    """Return ``(K, R, S, C)`` of KRSC weights, checking INT8 values."""
    if not w:
        raise ValueError("w must hold at least one kernel")
    shapes = {_shape(kernel, "w") for kernel in w}
    if len(shapes) != 1:
        raise ValueError("every kernel must have the same shape")
    r, s, c = shapes.pop()
    return len(w), r, s, c


def _depthwise_kernel_shape(w: Tensor3) -> tuple[int, int]:
    """Return ``(R, S)`` of CRS depthwise weights, checking shape and INT8 values."""
    if not w or not w[0] or not w[0][0]:
        raise ValueError("w must be a non-empty C x R x S tensor")
    r, s = len(w[0]), len(w[0][0])
    if any(len(kernel) != r or any(len(row) != s for row in kernel) for kernel in w):
        raise ValueError("every kernel must have the same shape")
    low, high = int_range(8)
    bad = next((v for kernel in w for row in kernel for v in row if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"w holds {bad}, outside INT8 ({low}..{high})")
    return r, s


def _conv(
    x: Tensor3, w: Tensor4, stride: int, pad: int, acc_bits: int, a_bits: int, a_signed: bool
) -> list[list[list[int]]]:
    """Checked direct convolution shared by the signed and unsigned operand modes."""
    _check_geometry(stride, pad)
    h, wd, c = _shape(x, "x", a_bits, a_signed)
    k, r, s, wc = _kernel_shape(w)
    if wc != c:
        raise ValueError(f"input has {c} channels; the weights expect {wc}")
    needed = required_acc_bits_mixed(r * s * c, a_bits, 8, a_signed)
    if needed > acc_bits:
        raise OverflowError(f"{r} x {s} x {c} needs {needed} bits; the accumulator has {acc_bits}")
    ho, wo = _out_size(h, r, stride, pad), _out_size(wd, s, stride, pad)
    taps = [(a, b, ch) for a in range(r) for b in range(s) for ch in range(c)]
    out = []
    for oi in range(ho):
        row = []
        for oj in range(wo):
            top, left = oi * stride - pad, oj * stride - pad
            window = [_at(x, top + a, left + b, ch, 0) for a, b, ch in taps]
            row.append(
                [
                    sum(v * w[ko][a][b][ch] for v, (a, b, ch) in zip(window, taps, strict=True))
                    for ko in range(k)
                ]
            )
        out.append(row)
    return out


def conv2d_i8(
    x: Tensor3, w: Tensor4, stride: int = 1, pad: int = 0, acc_bits: int = 32, a_bits: int = 8
) -> list[list[list[int]]]:
    """Standard 2-D convolution of INT8 activations by INT8 weights.

    Args:
        x: ``H x W x C`` activations.
        w: ``K x R x S x C`` weights.
        stride: Step of the window on both axes.
        pad: Zero padding on every side.
        acc_bits: Accumulator width.
        a_bits: Activation width (8; 16 through :func:`conv2d_a16w8`).

    Returns:
        ``Ho x Wo x K`` exact accumulators.

    Raises:
        ValueError: For malformed tensors, a channel mismatch, a bad stride or
            padding, or a kernel larger than the padded input.
        OverflowError: When the accumulator is narrower than the reduction needs.
    """
    return _conv(x, w, stride, pad, acc_bits, a_bits, True)


def conv2d_u8i8(
    x: Tensor3, w: Tensor4, stride: int = 1, pad: int = 0, acc_bits: int = 32
) -> list[list[list[int]]]:
    """Convolution of UINT8 pixels by INT8 weights (the array's UINT8 operand mode).

    YOLO11n's layer 0 reads the 640 x 640 RGB image the ISP scaler writes as
    UINT8 (intensity / 255, zero point 0), so padding reads 0 and no offset
    correction is needed.

    Args:
        x: ``H x W x C`` UINT8 pixels.
        w: ``K x R x S x C`` INT8 weights.
        stride: Window step.
        pad: Zero padding.
        acc_bits: Accumulator width.

    Returns:
        ``Ho x Wo x K`` exact accumulators.

    Raises:
        ValueError: For pixels outside UINT8 or malformed tensors.
        OverflowError: When the accumulator is narrower than the reduction needs.
    """
    return _conv(x, w, stride, pad, acc_bits, 8, False)


def conv2d_a16w8(
    x: Tensor3, w: Tensor4, stride: int = 1, pad: int = 0, acc_bits: int = 40
) -> list[list[list[int]]]:
    """Convolution of INT16 activations by INT8 weights (layers widened for accuracy).

    The array computes it in two INT8 passes (the signed high byte and the
    unsigned low byte of each activation) and the post-processing unit adds
    them as ``high << 8 + low`` in a 40-bit register; the result is the exact
    product computed here.

    Args:
        x: ``H x W x C`` INT16 activations.
        w: ``K x R x S x C`` INT8 weights.
        stride: Window step.
        pad: Zero padding.
        acc_bits: Width of the combining register (40 bits).

    Returns:
        ``Ho x Wo x K`` exact accumulators.
    """
    return conv2d_i8(x, w, stride=stride, pad=pad, acc_bits=acc_bits, a_bits=16)


def conv2d_ref(x: Tensor3, w: Tensor4, stride: int = 1, pad: int = 0) -> list[list[list[float]]]:
    """Float reference of :func:`conv2d_i8` (exact for these sizes).

    Args:
        x: ``H x W x C`` activations.
        w: ``K x R x S x C`` weights.
        stride: Window step.
        pad: Zero padding.

    Returns:
        ``Ho x Wo x K`` floats.
    """
    h, wd, c = len(x), len(x[0]), len(x[0][0])
    r, s = len(w[0]), len(w[0][0])
    ho, wo = (h + 2 * pad - r) // stride + 1, (wd + 2 * pad - s) // stride + 1
    return [
        [
            [
                sum(
                    float(_at(x, oi * stride - pad + a, oj * stride - pad + b, ch, 0))
                    * float(kernel[a][b][ch])
                    for a in range(r)
                    for b in range(s)
                    for ch in range(c)
                )
                for kernel in w
            ]
            for oj in range(wo)
        ]
        for oi in range(ho)
    ]


def depthwise_conv2d_i8(
    x: Tensor3, w: Tensor3, stride: int = 1, pad: int = 0, acc_bits: int = 32
) -> list[list[list[int]]]:
    """Depthwise 2-D convolution: one ``R x S`` kernel per channel.

    Args:
        x: ``H x W x C`` activations.
        w: ``C x R x S`` weights.
        stride: Window step.
        pad: Zero padding.
        acc_bits: Accumulator width.

    Returns:
        ``Ho x Wo x C`` exact accumulators.

    Raises:
        ValueError: For malformed tensors, a channel mismatch, a bad stride or
            padding, or a kernel larger than the padded input.
        OverflowError: When the accumulator is narrower than the reduction needs.
    """
    _check_geometry(stride, pad)
    h, wd, c = _shape(x, "x")
    if len(w) != c:
        raise ValueError(f"input has {c} channels; the weights expect {len(w)}")
    r, s = _depthwise_kernel_shape(w)
    needed = required_conv_acc_bits(r, s, 1)
    if needed > acc_bits:
        raise OverflowError(f"{r} x {s} needs {needed} bits; the accumulator has {acc_bits}")
    ho, wo = _out_size(h, r, stride, pad), _out_size(wd, s, stride, pad)
    return [
        [
            [
                sum(
                    _at(x, oi * stride - pad + a, oj * stride - pad + b, ch, 0) * w[ch][a][b]
                    for a in range(r)
                    for b in range(s)
                )
                for ch in range(c)
            ]
            for oj in range(wo)
        ]
        for oi in range(ho)
    ]


def depthwise_conv2d_ref(
    x: Tensor3, w: Tensor3, stride: int = 1, pad: int = 0
) -> list[list[list[float]]]:
    """Float reference of :func:`depthwise_conv2d_i8`.

    Args:
        x: ``H x W x C`` activations.
        w: ``C x R x S`` weights.
        stride: Window step.
        pad: Zero padding.

    Returns:
        ``Ho x Wo x C`` floats.
    """
    h, wd, c = len(x), len(x[0]), len(x[0][0])
    r, s = len(w[0]), len(w[0][0])
    ho, wo = (h + 2 * pad - r) // stride + 1, (wd + 2 * pad - s) // stride + 1
    return [
        [
            [
                sum(
                    float(_at(x, oi * stride - pad + a, oj * stride - pad + b, ch, 0))
                    * float(w[ch][a][b])
                    for a in range(r)
                    for b in range(s)
                )
                for ch in range(c)
            ]
            for oj in range(wo)
        ]
        for oi in range(ho)
    ]


def requantize_per_channel(
    acc: Sequence[Sequence[Sequence[int]]],
    multipliers: Sequence[int],
    shifts: Sequence[int],
    relu: bool = False,
    bits: int = 8,
) -> list[list[list[int]]]:
    """Rescale accumulators to INT8 with one fixed-point factor per channel.

    Args:
        acc: ``H x W x K`` accumulators.
        multipliers: One mantissa per channel (from ``quantize_multiplier``).
        shifts: One right shift per channel.
        relu: Clamp negative results to zero.
        bits: Output width.

    Returns:
        ``H x W x K`` outputs: ``requantize`` per channel, then ReLU.

    Raises:
        ValueError: When the factor counts differ from the channel count.
    """
    channels = len(acc[0][0])
    if len(multipliers) != channels or len(shifts) != channels:
        raise ValueError(
            f"{channels} channels but {len(multipliers)} multipliers and {len(shifts)} shifts"
        )
    floor = 0 if relu else int_range(bits)[0]
    return [
        [
            [
                max(floor, requantize(v, multipliers[ch], shifts[ch], bits=bits))
                for ch, v in enumerate(px)
            ]
            for px in row
        ]
        for row in acc
    ]


def conv_layer_i8(
    x: Tensor3,
    w: Tensor4,
    multipliers: Sequence[int],
    shifts: Sequence[int],
    stride: int = 1,
    pad: int = 1,
    relu: bool = True,
    acc_bits: int = 24,
) -> list[list[list[int]]]:
    """The fused pilot layer: convolution, per-channel requantisation, ReLU.

    Args:
        x: ``H x W x C`` INT8 activations.
        w: ``K x R x S x C`` INT8 weights.
        multipliers: One requantisation mantissa per output channel.
        shifts: One right shift per output channel.
        stride: Window step.
        pad: Zero padding (1 keeps the size of a 3 x 3 layer).
        relu: Apply ReLU after requantisation.
        acc_bits: Accumulator width (24 bits on the pilot slice).

    Returns:
        ``Ho x Wo x K`` INT8 outputs.
    """
    acc = conv2d_i8(x, w, stride=stride, pad=pad, acc_bits=acc_bits)
    return requantize_per_channel(acc, multipliers, shifts, relu=relu)


def conv_layer_ref(
    x: Tensor3,
    w: Tensor4,
    reals: Sequence[float],
    stride: int = 1,
    pad: int = 1,
    relu: bool = True,
) -> list[list[list[float]]]:
    """Float reference of :func:`conv_layer_i8` with the real per-channel factors.

    Args:
        x: Activations.
        w: Weights.
        reals: Real rescale factor per output channel.
        stride: Window step.
        pad: Zero padding.
        relu: Clamp negatives to zero.

    Returns:
        Real outputs clipped to the INT8 range (not rounded).
    """
    acc = conv2d_ref(x, w, stride=stride, pad=pad)
    low = 0.0 if relu else -128.0
    return [
        [[min(max(v * reals[ch], low), 127.0) for ch, v in enumerate(px)] for px in row]
        for row in acc
    ]


def maxpool2d_i8(x: Tensor3, size: int, stride: int = 1, pad: int = 0) -> list[list[list[int]]]:
    """Max pooling over ``size x size`` windows, padded with the INT8 minimum.

    Args:
        x: ``H x W x C`` INT8 activations.
        size: Window size.
        stride: Window step.
        pad: Padding on every side (filled with -128, which never wins a window
            that holds a real value).

    Returns:
        ``Ho x Wo x C`` INT8 outputs.

    Raises:
        ValueError: For a window or stride below 1, negative padding or a
            malformed tensor.
    """
    if size < 1:
        raise ValueError("size must be >= 1")
    _check_geometry(stride, pad)
    h, wd, c = _shape(x, "x")
    fill = int_range(8)[0]
    ho, wo = _out_size(h, size, stride, pad), _out_size(wd, size, stride, pad)
    return [
        [
            [
                saturate(
                    max(
                        _at(x, oi * stride - pad + a, oj * stride - pad + b, ch, fill)
                        for a in range(size)
                        for b in range(size)
                    ),
                    8,
                )
                for ch in range(c)
            ]
            for oj in range(wo)
        ]
        for oi in range(ho)
    ]
