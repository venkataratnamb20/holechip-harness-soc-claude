"""Element-wise, layout and pooling operators of the SCS-1 vector unit.

These are the ``ELTWISE`` and ``POOL`` descriptor modes (isa.md):

* :func:`add_i8`: residual add of two INT8 tensors with their own scales
  (YOLO11 bottleneck shortcuts, the C2PSA residuals, ResNet50 blocks). Each
  input carries a fixed-point factor ``(multiplier, shift)`` to the output
  scale; the vector unit aligns both products to the larger shift, adds them
  in 64 bits and rounds once (ties away from zero), then saturates to INT8.
* :func:`mul_i8`: element-wise product with one factor (squeeze-and-excitation
  channel scaling of WL-03).
* :func:`upsample2x_i8`: nearest-neighbour upsampling by two (YOLO11 neck);
  pure data movement, exact.
* :func:`concat_i8`: channel concatenation; each input is requantised to the
  output scale with :func:`npu_golden.quant.requantize` (a factor of exactly
  one copies it unchanged).
* :func:`global_avgpool_i8`: global average pooling; the channel sum is
  formed exactly (checked against the accumulator width) and rounded once by
  a factor that folds ``1 / (H x W)`` and the scale change.

Tensors are nested lists in HWC order. The float references give the error of
each operator against real arithmetic (at most half an output LSB plus the
``2**-31`` relative error of the multiplier encoding).
"""

from __future__ import annotations

from collections.abc import Sequence

from npu_golden.gemm import required_acc_bits_mixed
from npu_golden.quant import int_range, requantize, rounding_shift, saturate

Tensor3 = Sequence[Sequence[Sequence[int]]]


def _check(values: Sequence[int], name: str) -> None:
    """Raise ValueError for a value outside INT8."""
    low, high = int_range(8)
    bad = next((v for v in values if not low <= v <= high), None)
    if bad is not None:
        raise ValueError(f"{name} holds {bad}, outside INT8 ({low}..{high})")


def _pair(a: Sequence[int], b: Sequence[int]) -> None:
    """Raise ValueError unless two INT8 vectors have the same length."""
    if len(a) != len(b):
        raise ValueError(f"inputs differ in length: {len(a)} != {len(b)}")
    _check(a, "a")
    _check(b, "b")


def add_i8(
    a: Sequence[int],
    b: Sequence[int],
    mult_a: int,
    shift_a: int,
    mult_b: int,
    shift_b: int,
) -> list[int]:
    """Add two INT8 vectors, each rescaled to the output scale, with one rounding.

    Args:
        a: First INT8 input.
        b: Second INT8 input.
        mult_a: Mantissa of ``a``'s factor (``quantize_multiplier``).
        shift_a: Right shift of ``a``'s factor.
        mult_b: Mantissa of ``b``'s factor.
        shift_b: Right shift of ``b``'s factor.

    Returns:
        ``saturate(round_half_away(a * Ma / 2**sa + b * Mb / 2**sb))`` per element.

    Raises:
        ValueError: For inputs of different length or outside INT8.
    """
    _pair(a, b)
    shift = max(shift_a, shift_b)
    return [
        saturate(
            rounding_shift(
                (x * mult_a << (shift - shift_a)) + (y * mult_b << (shift - shift_b)), shift
            ),
            8,
        )
        for x, y in zip(a, b, strict=True)
    ]


def add_ref(a: Sequence[int], b: Sequence[int], real_a: float, real_b: float) -> list[float]:
    """Float reference of :func:`add_i8`, clipped to the INT8 range.

    Args:
        a: First input.
        b: Second input.
        real_a: Real factor of ``a``.
        real_b: Real factor of ``b``.

    Returns:
        ``clip(a * real_a + b * real_b)`` per element.
    """
    return [min(max(x * real_a + y * real_b, -128.0), 127.0) for x, y in zip(a, b, strict=True)]


def mul_i8(a: Sequence[int], b: Sequence[int], multiplier: int, shift: int) -> list[int]:
    """Multiply two INT8 vectors element-wise and rescale the 16-bit product.

    Args:
        a: First INT8 input.
        b: Second INT8 input.
        multiplier: Mantissa of the output factor.
        shift: Right shift of the output factor.

    Returns:
        ``requantize(a * b, multiplier, shift)`` per element.

    Raises:
        ValueError: For inputs of different length or outside INT8.
    """
    _pair(a, b)
    return [requantize(x * y, multiplier, shift) for x, y in zip(a, b, strict=True)]


def mul_ref(a: Sequence[int], b: Sequence[int], real: float) -> list[float]:
    """Float reference of :func:`mul_i8`, clipped to the INT8 range.

    Args:
        a: First input.
        b: Second input.
        real: Real output factor.

    Returns:
        ``clip(a * b * real)`` per element.
    """
    return [min(max(x * y * real, -128.0), 127.0) for x, y in zip(a, b, strict=True)]


def _hwc(x: Tensor3, name: str) -> tuple[int, int, int]:
    """Return ``(H, W, C)`` of a rectangular, non-empty INT8 tensor."""
    if not x or not x[0] or not x[0][0]:
        raise ValueError(f"{name} must be a non-empty H x W x C tensor")
    h, w, c = len(x), len(x[0]), len(x[0][0])
    if any(len(row) != w or any(len(px) != c for px in row) for row in x):
        raise ValueError(f"{name} must be a non-empty H x W x C tensor")
    _check([v for row in x for px in row for v in px], name)
    return h, w, c


def upsample2x_i8(x: Tensor3) -> list[list[list[int]]]:
    """Nearest-neighbour upsampling by two on both spatial axes.

    Args:
        x: ``H x W x C`` INT8 tensor.

    Returns:
        ``2H x 2W x C`` tensor; output ``(i, j)`` copies input ``(i // 2, j // 2)``.

    Raises:
        ValueError: For an empty or malformed tensor.
    """
    _hwc(x, "x")
    return [[list(x[i // 2][j // 2]) for j in range(2 * len(x[0]))] for i in range(2 * len(x))]


def concat_i8(
    tensors: Sequence[Tensor3], multipliers: Sequence[int], shifts: Sequence[int]
) -> list[list[list[int]]]:
    """Concatenate tensors along channels after rescaling each to the output scale.

    Args:
        tensors: INT8 ``H x W x C_i`` tensors with equal ``H`` and ``W``.
        multipliers: One factor mantissa per input.
        shifts: One factor shift per input.

    Returns:
        ``H x W x sum(C_i)`` INT8 tensor.

    Raises:
        ValueError: For mismatched sizes or factor counts, or malformed inputs.
    """
    if not tensors or len(multipliers) != len(tensors) or len(shifts) != len(tensors):
        raise ValueError("give one multiplier and one shift per input tensor")
    shapes = [_hwc(t, f"tensors[{i}]") for i, t in enumerate(tensors)]
    if len({(h, w) for h, w, _ in shapes}) != 1:
        raise ValueError("every input must have the same height and width")
    h, w = shapes[0][0], shapes[0][1]
    return [
        [
            [
                requantize(v, m, s)
                for t, m, s in zip(tensors, multipliers, shifts, strict=True)
                for v in t[i][j]
            ]
            for j in range(w)
        ]
        for i in range(h)
    ]


def global_avgpool_i8(x: Tensor3, multiplier: int, shift: int, acc_bits: int = 32) -> list[int]:
    """Average every channel over all positions with one rounding.

    Args:
        x: ``H x W x C`` INT8 tensor.
        multiplier: Mantissa of ``scale_in / (H * W * scale_out)``.
        shift: Right shift of that factor.
        acc_bits: Width of the channel-sum register.

    Returns:
        ``C`` INT8 values: ``requantize(sum over H x W, multiplier, shift)``.

    Raises:
        ValueError: For an empty or malformed tensor.
        OverflowError: When the channel sum may not fit ``acc_bits``.
    """
    h, w, c = _hwc(x, "x")
    needed = required_acc_bits_mixed(h * w, 8, 1)
    if needed > acc_bits:
        raise OverflowError(f"a {h} x {w} sum needs {needed} bits; the register has {acc_bits}")
    sums = [sum(x[i][j][ch] for i in range(h) for j in range(w)) for ch in range(c)]
    return [requantize(v, multiplier, shift) for v in sums]


def global_avgpool_ref(x: Tensor3, real: float) -> list[float]:
    """Float reference of :func:`global_avgpool_i8` (``real`` folds 1 / (H x W)).

    Args:
        x: ``H x W x C`` tensor.
        real: Real factor applied to each channel sum.

    Returns:
        ``clip(sum * real)`` per channel.
    """
    c = len(x[0][0])
    return [
        min(max(sum(px[ch] for row in x for px in row) * real, -128.0), 127.0) for ch in range(c)
    ]
