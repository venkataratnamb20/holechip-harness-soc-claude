"""INT8 convolution layers of the SIM-1 NPU.

The 16 INT8 MAC lanes of the NPU (REQ-PERF-003) run every DS-CNN and
autoencoder layer with INT32 accumulators (REQ-NUM-001):

* :func:`depthwise_conv_i8`: a K x K depthwise convolution, stride 1, zero
  padding that keeps the height and width, one filter per channel;
* :func:`conv2d_i8`: a kh x kw convolution over Cin input channels with a
  stride and TensorFlow ``same`` or ``valid`` padding (NPU.CONV2D; the DS-CNN
  first layer is 10 x 4 over one channel with stride 2);
* :func:`pointwise_layer_i8`: a 1 x 1 convolution (a GEMM over positions),
  plus a per-channel INT32 bias, per-channel requantisation with a fixed-point
  multiplier and shift, and a ReLU clamp to INT8. It is the WL-15 layer the
  2x2 pilot proves bit-exact (REQ-PERF-007);
* :func:`avgpool_i8`: global average pooling of an INT8 map per channel,
  rounded as TensorFlow Lite Micro's reference ``AveragePool`` rounds
  (NPU.AVGPOOL).

The ``*_ref`` functions compute the same layers in floating point; they only
measure the integer datapath's error.
"""

from __future__ import annotations

from collections.abc import Sequence

from npu_golden import gemm, quant

#: A height x width x channels tensor of integers.
Tensor = Sequence[Sequence[Sequence[int]]]


def _check(values: Sequence[int], bits: int, name: str) -> None:
    """Raise ValueError when a value does not fit a signed format."""
    low, high = quant.int_range(bits)
    bad = next((v for v in values if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"{name} holds {bad}, outside INT{bits} ({low}..{high})")


def _shape(tensor: Tensor, name: str) -> tuple[int, int, int]:
    """Return (height, width, channels) of a non-empty rectangular tensor."""
    if not tensor or not tensor[0] or not tensor[0][0]:
        raise ValueError(f"{name} must be a non-empty height x width x channels tensor")
    h, w, c = len(tensor), len(tensor[0]), len(tensor[0][0])
    if any(len(row) != w or any(len(px) != c for px in row) for row in tensor):
        raise ValueError(f"{name} must be rectangular")
    return h, w, c


def depthwise_conv_i8(x: Tensor, weights: Tensor) -> list[list[list[int]]]:
    """Depthwise convolution with INT32 accumulators.

    Args:
        x: Activations, height x width x channels, INT8.
        weights: Filters, k x k x channels, INT8, k odd.

    Returns:
        The exact sums, height x width x channels (same size as ``x``).

    Raises:
        ValueError: For malformed tensors, an even kernel, a channel mismatch
            or an operand outside INT8.
    """
    h, w, c = _shape(x, "x")
    k, k2, wc = _shape(weights, "weights")
    if k != k2 or k % 2 == 0:
        raise ValueError("weights must be k x k with k odd")
    if wc != c:
        raise ValueError(f"channel counts differ: {c} != {wc}")
    _check([v for row in x for px in row for v in px], 8, "x")
    _check([v for row in weights for px in row for v in px], 8, "weights")
    pad = k // 2
    out = []
    for i in range(h):
        row = []
        for j in range(w):
            pixel = []
            for ch in range(c):
                acc = 0
                for di in range(k):
                    for dj in range(k):
                        ii, jj = i + di - pad, j + dj - pad
                        if 0 <= ii < h and 0 <= jj < w:
                            acc += x[ii][jj][ch] * weights[di][dj][ch]
                pixel.append(acc)
            row.append(pixel)
        out.append(row)
    return out


def depthwise_conv_ref(x: Tensor, weights: Tensor) -> list[list[list[float]]]:
    """Float reference of :func:`depthwise_conv_i8` (exact for these sizes).

    Args:
        x: Activations, height x width x channels.
        weights: Filters, k x k x channels.

    Returns:
        The sums in floating point.
    """
    h, w, c = len(x), len(x[0]), len(x[0][0])
    k = len(weights)
    pad = k // 2

    def at(i: int, j: int, ch: int) -> float:
        return float(x[i][j][ch]) if 0 <= i < h and 0 <= j < w else 0.0

    return [
        [
            [
                sum(
                    at(i + di - pad, j + dj - pad, ch) * float(weights[di][dj][ch])
                    for di in range(k)
                    for dj in range(k)
                )
                for ch in range(c)
            ]
            for j in range(w)
        ]
        for i in range(h)
    ]


def pointwise_layer_i8(
    x: Sequence[Sequence[int]],
    weights: Sequence[Sequence[int]],
    bias: Sequence[int],
    multipliers: Sequence[int],
    shifts: Sequence[int],
    relu: bool = True,
) -> list[list[int]]:
    """1 x 1 convolution with bias, per-channel requantisation and ReLU.

    Args:
        x: Activations, positions x input channels, INT8.
        weights: Input channels x output channels, INT8.
        bias: One INT32 bias per output channel, added to the accumulator.
        multipliers: Per-channel mantissas from :func:`quant.quantize_multiplier`.
        shifts: Per-channel right shifts from :func:`quant.quantize_multiplier`.
        relu: Clamp negative outputs to zero.

    Returns:
        INT8 outputs, positions x output channels.

    Raises:
        ValueError: When the per-channel lists do not match the output channels
            or a bias does not fit INT32.
    """
    acc = gemm.gemm_i8(x, weights)
    channels = len(weights[0])
    if not len(bias) == len(multipliers) == len(shifts) == channels:
        raise ValueError("bias, multipliers and shifts need one entry per output channel")
    _check(bias, 32, "bias")
    low = 0 if relu else quant.int_range(8)[0]
    return [
        [
            max(low, quant.requantize(value + b, m, s))
            for value, b, m, s in zip(row, bias, multipliers, shifts, strict=True)
        ]
        for row in acc
    ]


def pointwise_layer_ref(
    x: Sequence[Sequence[int]],
    weights: Sequence[Sequence[int]],
    bias: Sequence[int],
    reals: Sequence[float],
    relu: bool = True,
) -> list[list[float]]:
    """Float reference of :func:`pointwise_layer_i8`, clipped to the output range.

    Args:
        x: Activations, positions x input channels.
        weights: Input channels x output channels.
        bias: Per-channel bias.
        reals: Per-channel real rescale factors.
        relu: Clamp at zero instead of -128.

    Returns:
        The real-valued outputs, clipped to [0, 127] (ReLU) or [-128, 127].
    """
    low = 0.0 if relu else -128.0
    acc = gemm.gemm_ref(x, weights)
    return [
        [min(max((v + b) * r, low), 127.0) for v, b, r in zip(row, bias, reals, strict=True)]
        for row in acc
    ]


def _same_padding(size: int, kernel: int, stride: int) -> tuple[int, int]:
    """TensorFlow ``same`` padding: ``(output size, leading pad)`` along one axis."""
    out = -(-size // stride)
    total = max((out - 1) * stride + kernel - size, 0)
    return out, total // 2


def conv2d_i8(
    x: Tensor,
    weights: Sequence[Sequence[Sequence[Sequence[int]]]],
    stride: Sequence[int] = (1, 1),
    padding: str = "same",
) -> list[list[list[int]]]:
    """2-D convolution with INT32 accumulators (NPU.CONV2D).

    Args:
        x: Activations, height x width x Cin, INT8.
        weights: Filters, kh x kw x Cin x Cout, INT8.
        stride: ``(stride_h, stride_w)``, each >= 1.
        padding: ``"same"`` (TensorFlow: output ``ceil(size / stride)``,
            the smaller half of the padding first) or ``"valid"``.

    Returns:
        The exact sums, out_h x out_w x Cout. Each output reduces over
        ``kh * kw * Cin`` terms (fewer at a padded border).

    Raises:
        ValueError: For malformed tensors, a channel mismatch, a bad stride or
            padding, or an operand outside INT8.
    """
    h, w, c = _shape(x, "x")
    if not weights or not weights[0] or not weights[0][0] or not weights[0][0][0]:
        raise ValueError("weights must be a non-empty kh x kw x Cin x Cout tensor")
    kh, kw, wc, cout = len(weights), len(weights[0]), len(weights[0][0]), len(weights[0][0][0])
    if any(
        len(row) != kw or any(len(px) != wc or any(len(f) != cout for f in px) for px in row)
        for row in weights
    ):
        raise ValueError("weights must be rectangular")
    if wc != c:
        raise ValueError(f"channel counts differ: {c} != {wc}")
    sh, sw = stride
    if sh < 1 or sw < 1:
        raise ValueError("strides must be >= 1")
    if padding == "same":
        (oh, ph), (ow, pw) = _same_padding(h, kh, sh), _same_padding(w, kw, sw)
    elif padding == "valid":
        oh, ph, ow, pw = (h - kh) // sh + 1, 0, (w - kw) // sw + 1, 0
        if oh < 1 or ow < 1:
            raise ValueError("the kernel is larger than the input")
    else:
        raise ValueError("padding must be 'same' or 'valid'")
    _check([v for row in x for px in row for v in px], 8, "x")
    _check([v for row in weights for px in row for f in px for v in f], 8, "weights")
    out = []
    for i in range(oh):
        row_out = []
        for j in range(ow):
            acc = [0] * cout
            for di in range(kh):
                ii = i * sh + di - ph
                if not 0 <= ii < h:
                    continue
                for dj in range(kw):
                    jj = j * sw + dj - pw
                    if not 0 <= jj < w:
                        continue
                    for ci in range(c):
                        a = x[ii][jj][ci]
                        if a:
                            taps = weights[di][dj][ci]
                            for co in range(cout):
                                acc[co] += a * taps[co]
            row_out.append(acc)
        out.append(row_out)
    return out


def conv2d_ref(
    x: Tensor,
    weights: Sequence[Sequence[Sequence[Sequence[int]]]],
    stride: Sequence[int] = (1, 1),
    padding: str = "same",
) -> list[list[list[float]]]:
    """Float reference of :func:`conv2d_i8` (a direct, unoptimised loop).

    Args:
        x: Activations, height x width x Cin.
        weights: Filters, kh x kw x Cin x Cout.
        stride: ``(stride_h, stride_w)``.
        padding: ``"same"`` or ``"valid"``.

    Returns:
        The sums in floating point.
    """
    h, w, c = len(x), len(x[0]), len(x[0][0])
    kh, kw, cout = len(weights), len(weights[0]), len(weights[0][0][0])
    sh, sw = stride
    if padding == "same":
        (oh, ph), (ow, pw) = _same_padding(h, kh, sh), _same_padding(w, kw, sw)
    else:
        oh, ph, ow, pw = (h - kh) // sh + 1, 0, (w - kw) // sw + 1, 0

    def at(i: int, j: int, ci: int) -> float:
        return float(x[i][j][ci]) if 0 <= i < h and 0 <= j < w else 0.0

    return [
        [
            [
                sum(
                    at(i * sh + di - ph, j * sw + dj - pw, ci) * float(weights[di][dj][ci][co])
                    for di in range(kh)
                    for dj in range(kw)
                    for ci in range(c)
                )
                for co in range(cout)
            ]
            for j in range(ow)
        ]
        for i in range(oh)
    ]


def avgpool_i8(x: Tensor) -> list[int]:
    """Global average pooling of an INT8 map, one value per channel (NPU.AVGPOOL).

    TensorFlow Lite Micro's reference ``AveragePool`` for INT8 sums the window
    and divides with C++ integer division after adding half the count, which
    rounds half away from zero; the input and output share one scale and zero
    point, so no rescaling follows. The NPU divides by the window size with the
    same rounding.

    Args:
        x: Activations, height x width x channels, INT8.

    Returns:
        INT8 channel averages.

    Raises:
        ValueError: For a malformed tensor or a value outside INT8.
    """
    h, w, c = _shape(x, "x")
    _check([v for row in x for px in row for v in px], 8, "x")
    count = h * w
    out = []
    for ch in range(c):
        acc = sum(x[i][j][ch] for i in range(h) for j in range(w))
        half = count // 2
        value = (acc + half) // count if acc > 0 else -((-acc + half) // count)
        out.append(quant.saturate(value, 8))
    return out


def avgpool_ref(x: Tensor) -> list[float]:
    """Float reference of :func:`avgpool_i8`: the exact channel means.

    Args:
        x: Activations, height x width x channels.

    Returns:
        The real means.
    """
    h, w, c = len(x), len(x[0]), len(x[0][0])
    return [sum(x[i][j][ch] for i in range(h) for j in range(w)) / (h * w) for ch in range(c)]
