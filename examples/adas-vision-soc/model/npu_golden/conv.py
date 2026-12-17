"""INT8 convolution, max and average pooling and the WL-12 pilot layer, bit exact.

Tensors are nested lists in HWC order (``x[row][col][channel]``); kernels are
``w[kh][kw][in_channel][out_channel]``. The convolution sums exactly; the
accumulator width is a design-time check (``OverflowError`` when the worst
case of the window plus the bias does not fit), so the hardware's two's
complement accumulator and this model agree on every in-range result.
Production layers use 32-bit accumulators (REQ-NUM-001) and reduce up to
Cin x kh x kw = 3 x 3 x 512 = 4,608 terms in 64-term passes
(:func:`npu_golden.gemm.folded_dot_i8`); the pilot layer uses 24 bits
(REQ-NUM-005). Max pooling pads with the INT8 minimum, which equals
PyTorch's -inf padding; average pooling requantises the exact window sum.
"""

from __future__ import annotations

from collections.abc import Sequence

from npu_golden.gemm import required_acc_bits
from npu_golden.quant import int_range, requantize

Tensor = Sequence[Sequence[Sequence[int]]]
Kernel = Sequence[Sequence[Sequence[Sequence[int]]]]

#: WL-12 geometry: a 16 x 16 x 3 tile, 3 x 3 kernels, 8 output channels.
PILOT_TILE = (16, 16, 3)
PILOT_KERNEL = (3, 3, 3, 8)
PILOT_ACC_BITS = 24


def required_conv_acc_bits(kh: int, kw: int, c: int, bias_bits: int = 0) -> int:
    """Return the signed accumulator width one convolution window needs.

    Args:
        kh: Kernel height.
        kw: Kernel width.
        c: Input channels.
        bias_bits: Width of the bias added to the sum (0: no bias).

    Returns:
        The products' width from :func:`npu_golden.gemm.required_acc_bits`,
        plus one bit when a bias of ``bias_bits`` could reach the same size.
    """
    products = required_acc_bits(kh * kw * c)
    return max(products, bias_bits) + 1 if bias_bits else products


def _shape(x: Tensor) -> tuple[int, int, int]:
    """Return (H, W, C) of a rectangular, non-empty tensor."""
    if not x or not x[0] or not x[0][0]:
        raise ValueError("x must be a non-empty H x W x C tensor")
    h, w, c = len(x), len(x[0]), len(x[0][0])
    if any(len(row) != w or any(len(px) != c for px in row) for row in x):
        raise ValueError("x must be rectangular")
    return h, w, c


def _check_int8(values: Sequence[int], name: str) -> None:
    """Raise ValueError when a value is outside INT8."""
    low, high = int_range(8)
    bad = next((v for v in values if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"{name} holds {bad}, outside INT8 ({low}..{high})")


def _kernel_shape(w: Kernel) -> tuple[int, int, int, int]:
    """Return (KH, KW, C, K) of a rectangular kernel."""
    if not w or not w[0] or not w[0][0] or not w[0][0][0]:
        raise ValueError("w must be a non-empty KH x KW x C x K kernel")
    kh, kw, c, k = len(w), len(w[0]), len(w[0][0]), len(w[0][0][0])
    rows_ok = all(len(r) == kw and all(len(t) == c for t in r) for r in w)
    if not rows_ok or any(len(t) != k for r in w for col in r for t in col):
        raise ValueError("w must be rectangular")
    return kh, kw, c, k


def _out_size(size: int, kernel: int, stride: int, padding: int) -> int:
    """Return the output size of one spatial dimension."""
    if stride < 1 or padding < 0:
        raise ValueError("stride must be >= 1 and padding >= 0")
    out = (size + 2 * padding - kernel) // stride + 1
    if out < 1:
        raise ValueError("the kernel is larger than the padded input")
    return out


def conv2d_i8(
    x: Tensor,
    w: Kernel,
    bias: Sequence[int] | None = None,
    stride: int = 1,
    padding: int = 0,
    acc_bits: int = 32,
    pad_value: int = 0,
) -> list[list[list[int]]]:
    """Convolve an INT8 tensor with an INT8 kernel into exact accumulators.

    ``pad_value`` is the INT8 code of a padded position: 0 for symmetric
    activations, or the tensor's zero point for asymmetric ones (for example
    -128 for a post-ReLU tensor mapped onto the whole INT8 range), whose
    ``-zero_point x sum(w)`` term the compiler folds into the bias.

    Args:
        x: Input, H x W x C, INT8.
        w: Kernel, KH x KW x C x K, INT8.
        bias: K integer biases added to the sums (default zero).
        stride: Stride in both dimensions.
        padding: Padding on every side.
        acc_bits: Accumulator width.
        pad_value: INT8 value of the padded positions.

    Returns:
        OH x OW x K accumulators.

    Raises:
        ValueError: For malformed shapes, values outside INT8, a bias of the
            wrong length or outside the accumulator, or bad geometry.
        OverflowError: When the window's worst case does not fit ``acc_bits``.
    """
    h, wd, c = _shape(x)
    kh, kw, kc, k = _kernel_shape(w)
    if kc != c:
        raise ValueError(f"input has {c} channels, kernel expects {kc}")
    _check_int8([v for row in x for px in row for v in px], "x")
    _check_int8([v for r in w for col in r for t in col for v in t], "w")
    _check_int8([pad_value], "pad_value")
    biases = list(bias) if bias is not None else [0] * k
    if len(biases) != k:
        raise ValueError(f"bias has {len(biases)} values, kernel has {k} outputs")
    needed = required_conv_acc_bits(kh, kw, c)
    if needed > acc_bits:
        raise OverflowError(f"a {kh}x{kw}x{c} window needs {needed} bits; accumulator {acc_bits}")
    low, high = int_range(acc_bits)
    oh, ow = _out_size(h, kh, stride, padding), _out_size(wd, kw, stride, padding)
    out = []
    for oy in range(oh):
        row = []
        for ox in range(ow):
            sums = list(biases)
            for dy in range(kh):
                iy = oy * stride + dy - padding
                for dx in range(kw):
                    ix = ox * stride + dx - padding
                    inside = 0 <= iy < h and 0 <= ix < wd
                    if not inside and pad_value == 0:
                        continue
                    pixel = x[iy][ix] if inside else [pad_value] * c
                    for ci, xv in enumerate(pixel):
                        taps = w[dy][dx][ci]
                        for ko in range(k):
                            sums[ko] += xv * taps[ko]
            bad = next((s for s in sums if not low <= s <= high), None)
            if bad is not None:
                raise ValueError(f"sum {bad} with its bias does not fit INT{acc_bits}")
            row.append(sums)
        out.append(row)
    return out


def conv2d_ref(
    x: Tensor,
    w: Kernel,
    bias: Sequence[int] | None = None,
    stride: int = 1,
    padding: int = 0,
) -> list[list[list[float]]]:
    """Float reference convolution (exact for integer inputs of this size).

    Args:
        x: Input, H x W x C.
        w: Kernel, KH x KW x C x K.
        bias: K biases (default zero).
        stride: Stride.
        padding: Zero padding.

    Returns:
        OH x OW x K sums in floating point.
    """
    h, wd, _ = _shape(x)
    kh, kw, _, k = _kernel_shape(w)
    biases = [float(b) for b in bias] if bias is not None else [0.0] * k
    oh, ow = _out_size(h, kh, stride, padding), _out_size(wd, kw, stride, padding)
    out = []
    for oy in range(oh):
        row = []
        for ox in range(ow):
            sums = list(biases)
            for dy in range(kh):
                for dx in range(kw):
                    iy, ix = oy * stride + dy - padding, ox * stride + dx - padding
                    if 0 <= iy < h and 0 <= ix < wd:
                        for ci, xv in enumerate(x[iy][ix]):
                            for ko in range(k):
                                sums[ko] += float(xv) * float(w[dy][dx][ci][ko])
            row.append(sums)
        out.append(row)
    return out


#: Value of a padded position in max pooling: the INT8 minimum, which equals
#: PyTorch's implicit -inf padding because every window keeps at least one
#: real element (padding at most half the window).
POOL_PAD = -128


def _check_pool(size: int, stride: int, padding: int) -> None:
    """Raise ValueError for a pooling window PyTorch would refuse."""
    if size < 1 or stride < 1:
        raise ValueError("size and stride must be >= 1")
    if not 0 <= padding <= size // 2:
        raise ValueError("padding must be 0 .. size // 2")


def maxpool2d_i8(
    x: Tensor, size: int = 2, stride: int = 2, padding: int = 0
) -> list[list[list[int]]]:
    """Max pooling per channel (exact), with padding by :data:`POOL_PAD`.

    Covers ResNet's 3 x 3 / 2 / 1 stem pool, YOLOX's SPP pools (5, 9 and 13
    with stride 1 and padding 2, 4 and 6) and the sign CNN's 2 x 2 / 2 pool.

    Args:
        x: Input, H x W x C, INT8.
        size: Window size.
        stride: Stride.
        padding: Padding on every side, at most ``size // 2``.

    Returns:
        OH x OW x C maxima.

    Raises:
        ValueError: For a malformed tensor, values outside INT8 or bad geometry.
    """
    h, wd, c = _shape(x)
    _check_int8([v for row in x for px in row for v in px], "x")
    _check_pool(size, stride, padding)
    oh, ow = _out_size(h, size, stride, padding), _out_size(wd, size, stride, padding)

    def at(iy: int, ix: int, ch: int) -> int:
        """Return an input value, or the pad value outside the input."""
        return x[iy][ix][ch] if 0 <= iy < h and 0 <= ix < wd else POOL_PAD

    return [
        [
            [
                max(
                    at(oy * stride + dy - padding, ox * stride + dx - padding, ch)
                    for dy in range(size)
                    for dx in range(size)
                )
                for ch in range(c)
            ]
            for ox in range(ow)
        ]
        for oy in range(oh)
    ]


def maxpool2d_ref(
    x: Tensor, size: int = 2, stride: int = 2, padding: int = 0
) -> list[list[list[float]]]:
    """Float reference max pooling with -inf padding (PyTorch ``MaxPool2d``).

    Args:
        x: Input, H x W x C.
        size: Window size.
        stride: Stride.
        padding: Padding on every side.

    Returns:
        OH x OW x C maxima over the real elements of each window.
    """
    h, wd, c = _shape(x)
    oh, ow = _out_size(h, size, stride, padding), _out_size(wd, size, stride, padding)
    out = []
    for oy in range(oh):
        row = []
        for ox in range(ow):
            ys = [oy * stride + d - padding for d in range(size)]
            xs = [ox * stride + d - padding for d in range(size)]
            inside = [(iy, ix) for iy in ys for ix in xs if 0 <= iy < h and 0 <= ix < wd]
            row.append([float(max(x[iy][ix][ch] for iy, ix in inside)) for ch in range(c)])
        out.append(row)
    return out


def avgpool2d_i8(
    x: Tensor, size: int, stride: int, multiplier: int, shift: int
) -> list[list[list[int]]]:
    """Average pooling: the exact window sum requantised to INT8.

    The multiplier encodes ``(input scale / output scale) / size**2``
    (``quant.quantize_multiplier``), so one requantisation divides and
    rescales; ResNet50-v1.5's global pool is a 7 x 7 window with stride 7.

    Args:
        x: Input, H x W x C, INT8.
        size: Window size (no padding).
        stride: Stride.
        multiplier: Requantisation mantissa.
        shift: Requantisation shift.

    Returns:
        OH x OW x C averages in INT8.

    Raises:
        ValueError: For a malformed tensor, values outside INT8 or bad geometry.
    """
    h, wd, c = _shape(x)
    _check_int8([v for row in x for px in row for v in px], "x")
    _check_pool(size, stride, 0)
    oh, ow = _out_size(h, size, stride, 0), _out_size(wd, size, stride, 0)
    return [
        [
            [
                requantize(
                    sum(
                        x[oy * stride + dy][ox * stride + dx][ch]
                        for dy in range(size)
                        for dx in range(size)
                    ),
                    multiplier,
                    shift,
                )
                for ch in range(c)
            ]
            for ox in range(ow)
        ]
        for oy in range(oh)
    ]


def avgpool2d_ref(x: Tensor, size: int, stride: int, ratio: float) -> list[list[list[float]]]:
    """Float reference average pooling, rescaled by ``ratio`` and clipped to INT8.

    Args:
        x: Input, H x W x C.
        size: Window size.
        stride: Stride.
        ratio: Input scale over output scale.

    Returns:
        OH x OW x C clipped real averages.
    """
    h, wd, c = _shape(x)
    oh, ow = _out_size(h, size, stride, 0), _out_size(wd, size, stride, 0)
    area = size * size
    return [
        [
            [
                min(
                    max(
                        ratio
                        * sum(
                            x[oy * stride + dy][ox * stride + dx][ch]
                            for dy in range(size)
                            for dx in range(size)
                        )
                        / area,
                        -128.0,
                    ),
                    127.0,
                )
                for ch in range(c)
            ]
            for ox in range(ow)
        ]
        for oy in range(oh)
    ]


def pilot_layer_i8(
    x: Tensor, w: Kernel, bias: Sequence[int], multiplier: int, shift: int
) -> list[list[list[int]]]:
    """WL-12: the sign CNN's first layer exactly as the pilot tile computes it.

    A 3 x 3 convolution of a 16 x 16 x 3 INT8 tile into 8 channels with
    24-bit accumulators, requantised to INT8 (31-bit multiplier, rounding
    shift, ties away from zero) and passed through ReLU.

    Args:
        x: 16 x 16 x 3 INT8 tile.
        w: 3 x 3 x 3 x 8 INT8 kernel.
        bias: 8 biases.
        multiplier: Requantisation mantissa (``quant.quantize_multiplier``).
        shift: Requantisation right shift.

    Returns:
        14 x 14 x 8 outputs in 0..127.

    Raises:
        ValueError: For any other geometry or out-of-range values.
    """
    if _shape(x) != PILOT_TILE or _kernel_shape(w) != PILOT_KERNEL:
        raise ValueError("the pilot layer takes a 16 x 16 x 3 tile and a 3 x 3 x 3 x 8 kernel")
    acc = conv2d_i8(x, w, bias, acc_bits=PILOT_ACC_BITS)
    return [[[max(0, requantize(v, multiplier, shift)) for v in px] for px in row] for row in acc]
