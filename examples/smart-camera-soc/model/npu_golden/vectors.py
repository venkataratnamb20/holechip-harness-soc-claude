"""Deterministic golden test vectors and the vector manifest.

``python -m npu_golden.vectors --out model/vectors`` writes one JSON-lines
file per golden function (``{"in": …, "out": …}`` per line) and
``manifest.toml`` (Phase 2 contract §5.5): for each function its operator,
dotted name, file, SHA-256, vector count, the worst error measured against the
float reference, the error bound the function promises, and the metric.
RTL, gate-level simulation and silicon tests replay these files bit for bit.

The bounds below are promises: GEMM (INT8 and UINT16 x INT8), every
convolution mode, depthwise convolution, max pooling and upsampling are exact
(bound 0); table activations are within half an output LSB by construction
(bound 0.51); requantisation, the fused pilot layer, the element-wise add and
multiply, concatenation and global average pooling are within half an LSB
plus the multiplier encoding error (bound 0.51); softmax measured 0.00390625
(exactly 1/256, from saturating probability one to 255) against a bound of
0.0045, and its UINT16 variant 1.52588e-5 (one LSB of 1/65536) against
1.75e-5. A run whose measured error exceeds a bound exits 1.

**Production sizes** (from ``perf/model.toml``, ``dims`` of the WL-01 and
WL-05 operators): the softmax over the C2PSA attention rows of 400 tokens
(:data:`LONG_ROWS`), the GEMM reductions of the ResNet50 classifier (2048)
and of the attention-value product (400) (:data:`LONG_K`), and the
convolution reductions 3 x 3 x 512 = 4608 (ResNet50) and 3 x 3 x 256 = 2304
(YOLO11n) (:data:`LONG_CONV`). The first vectors of each case use them; the
rest are short random shapes. The UINT8 softmax stops at 127 logits
(:func:`npu_golden.softmax.max_row_length`) and serves the 16-bin
distribution focal loss; the UINT16 case carries the attention rows.

**Row sums.** A case whose output rows are probabilities has a ``row_sum``
function and a stated ``sum_tolerance``; the manifest records the worst
measured row-sum error (``sum_error``) and the tolerance (``sum_tolerance``),
and a run whose row-sum error exceeds its tolerance exits 1. A per-element
absolute bound alone cannot see a row that loses its probability mass.

**Reductions.** A case whose dot products run over several input axes (a
convolution reduces over Cin x kh x kw terms) has a ``reduction(inputs)``
function; the manifest records the largest value over its vectors as
``reduction``, which ``npu-perf golden`` compares with the production
reduction ``perf/model.toml`` states (no single list length shows it).

Vectors are seeded per function (``random.Random(f"{seed}:{name}")``), so
adding a function never changes the others' files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from npu_golden import activation, conv, eltwise, gemm, quant, softmax

#: Production softmax rows: the C2PSA attention rows of 20 x 20 = 400 tokens (WL-01).
LONG_ROWS: tuple[int, ...] = (400,)
#: Production GEMM reductions K, longest first: the ResNet50 classifier (2048,
#: WL-05) and the C2PSA attention-value product over 400 tokens (WL-01).
LONG_K: tuple[int, ...] = (2048, 400)
#: Production convolution reductions Cin x kh x kw, longest first: 3 x 3 x 512
#: (ResNet50 layer4, WL-05) and 3 x 3 x 256 (YOLO11n P5, WL-01).
LONG_CONV: tuple[int, ...] = (4608, 2304)
DEFAULT_COUNT = 64
DEFAULT_SEED = 2026
DEFAULT_PREFIX = "model/vectors"
MANIFEST = "manifest.toml"

#: ``(inputs, output, error)`` of one vector.
Vector = tuple[dict[str, Any], Any, float]


@dataclass(frozen=True)
class Case:
    """One golden function and how to generate its vectors.

    Attributes:
        name: File stem, for example ``softmax_i8``.
        op: Operator name used in the numerics table.
        function: Dotted name of the golden function.
        metric: ``abs``, ``rel``, ``lsb`` or ``ulp``.
        bound: Error bound the function promises in that metric.
        build: ``(rng, index) -> (inputs, output, error)`` for one vector.
        row_sum: ``output -> |sum - 1|`` for an output row of probabilities,
            else None.
        sum_tolerance: The row-sum error the function promises (with ``row_sum``).
        reduction: ``inputs -> `` the length of the longest dot product one
            vector computes (Cin x kh x kw for a convolution), else None.
    """

    name: str
    op: str
    function: str
    metric: str
    bound: float
    build: Callable[[random.Random, int], Vector]
    row_sum: Callable[[Any], float] | None = None
    sum_tolerance: float | None = None
    reduction: Callable[[dict[str, Any]], int] | None = None


@dataclass(frozen=True)
class Entry:
    """One manifest row (contract §5.5).

    Attributes:
        op: Operator.
        function: Dotted function name.
        file: Project-relative path of the JSON-lines file.
        sha256: SHA-256 of that file.
        count: Number of vectors.
        max_error: Worst measured error.
        bound: Promised bound.
        metric: Error metric.
        sum_error: Worst row-sum error (row-wise probability outputs only).
        sum_tolerance: Promised row-sum tolerance (with ``sum_error``).
        reduction: Longest dot product over the vectors (cases with a
            ``reduction`` function only).
    """

    op: str
    function: str
    file: str
    sha256: str
    count: int
    max_error: float
    bound: float
    metric: str
    sum_error: float | None = None
    sum_tolerance: float | None = None
    reduction: int | None = None


def _i8(rng: random.Random, count: int) -> list[int]:
    """Return ``count`` random INT8 values."""
    return [rng.randint(-128, 127) for _ in range(count)]


def _worst(got: Sequence[float], ref: Sequence[float], scale: float = 1.0) -> float:
    """Return ``max |got * scale - ref|``."""
    return max(abs(g * scale - r) for g, r in zip(got, ref, strict=True))


def _gemm_shape(rng: random.Random, index: int) -> tuple[int, int, int]:
    """``(m, k, n)``: the first vectors one row by two columns at :data:`LONG_K`, then small."""
    if index < len(LONG_K):
        return 1, LONG_K[index], 2
    return rng.randint(1, 4), rng.randint(1, 16), rng.randint(1, 4)


def _gemm_case(rng: random.Random, index: int) -> Vector:
    """INT8 x INT8 GEMM."""
    m, k, n = _gemm_shape(rng, index)
    a = [_i8(rng, k) for _ in range(m)]
    b = [_i8(rng, n) for _ in range(k)]
    out = gemm.gemm_i8(a, b)
    ref = gemm.gemm_ref(a, b)
    error = max(_worst(o, r) for o, r in zip(out, ref, strict=True))
    return {"a": a, "b": b}, out, error


def _gemm_u16_case(rng: random.Random, index: int) -> Vector:
    """UINT16 probabilities x INT8 values (C2PSA attention-value product).

    Vector 0 is one softmax_i8_u16 row of LONG_ROWS[0] = 400 tokens times a
    400 x 2 value tile (the production shape); the rest are random UINT16
    rows, which also exercise the 40-bit combine at full scale.
    """
    if index == 0:
        k, n = LONG_ROWS[0], 2
        p = [softmax.softmax_i8_u16(_i8(rng, k), rng.randint(0, 7))]
    else:
        m, k, n = rng.randint(1, 3), rng.randint(1, 16), rng.randint(1, 4)
        p = [[rng.randint(0, 65535) for _ in range(k)] for _ in range(m)]
    v = [_i8(rng, n) for _ in range(k)]
    out = gemm.gemm_u16i8(p, v)
    ref = gemm.gemm_ref(p, v)
    error = max(_worst(o, r) for o, r in zip(out, ref, strict=True))
    return {"p": p, "v": v}, out, error


def _factor(rng: random.Random, low: float, high: float) -> tuple[float, int, int]:
    """A random real factor in ``[10**low, 10**high]`` and its fixed-point encoding."""
    real = 10 ** rng.uniform(low, high)
    multiplier, shift = quant.quantize_multiplier(real)
    return real, multiplier, shift


def _eltwise_add_case(rng: random.Random, _index: int) -> Vector:
    """Residual add with one factor per input; error in output LSBs."""
    n = rng.randint(1, 32)
    a, b = _i8(rng, n), _i8(rng, n)
    ra, ma, sa = _factor(rng, -1.5, 0.2)
    rb, mb, sb = _factor(rng, -1.5, 0.2)
    out = eltwise.add_i8(a, b, ma, sa, mb, sb)
    error = _worst(out, eltwise.add_ref(a, b, ra, rb))
    inputs = {"a": a, "b": b, "mult_a": ma, "shift_a": sa, "mult_b": mb, "shift_b": sb}
    return inputs, out, error


def _eltwise_mul_case(rng: random.Random, _index: int) -> Vector:
    """Element-wise product with one factor; error in output LSBs."""
    n = rng.randint(1, 32)
    a, b = _i8(rng, n), _i8(rng, n)
    real, m, s = _factor(rng, -4.0, -1.0)
    out = eltwise.mul_i8(a, b, m, s)
    return (
        {"a": a, "b": b, "multiplier": m, "shift": s},
        out,
        _worst(out, eltwise.mul_ref(a, b, real)),
    )


def _upsample_case(rng: random.Random, _index: int) -> Vector:
    """Nearest upsampling by two; exact."""
    x = _tensor(rng, rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 4))
    out = eltwise.upsample2x_i8(x)
    ref = [
        [[float(v) for v in x[i // 2][j // 2]] for j in range(len(out[0]))] for i in range(len(out))
    ]
    return {"x": x}, out, _flat_error(out, ref)


def _concat_case(rng: random.Random, _index: int) -> Vector:
    """Channel concatenation of two or three inputs, each rescaled to the output scale."""
    h, w = rng.randint(1, 4), rng.randint(1, 4)
    parts = [_tensor(rng, h, w, rng.randint(1, 4)) for _ in range(rng.randint(2, 3))]
    factors = [_factor(rng, -0.3, 0.3) for _ in parts]
    out = eltwise.concat_i8(parts, [f[1] for f in factors], [f[2] for f in factors])
    ref = [
        [
            [
                min(max(v * f[0], -128.0), 127.0)
                for t, f in zip(parts, factors, strict=True)
                for v in t[i][j]
            ]
            for j in range(w)
        ]
        for i in range(h)
    ]
    inputs = {
        "tensors": parts,
        "multipliers": [f[1] for f in factors],
        "shifts": [f[2] for f in factors],
    }
    return inputs, out, _flat_error(out, ref)


def _avgpool_case(rng: random.Random, index: int) -> Vector:
    """Global average pooling; vector 0 is ResNet50's 7 x 7 head over 64 channels."""
    h, w, c = (
        (7, 7, 64) if index == 0 else (rng.randint(1, 8), rng.randint(1, 8), rng.randint(1, 8))
    )
    x = _tensor(rng, h, w, c)
    real = 10 ** rng.uniform(-0.3, 0.3) / (h * w)
    m, s = quant.quantize_multiplier(real)
    out = eltwise.global_avgpool_i8(x, m, s)
    error = _worst(out, eltwise.global_avgpool_ref(x, real))
    return {"x": x, "multiplier": m, "shift": s, "acc_bits": 32}, out, error


def _requantize_case(rng: random.Random, _index: int) -> Vector:
    """INT32 accumulator to INT8 with a fixed-point multiplier.

    The accumulator is drawn so the rescaled value lands in about ±200, so
    most vectors exercise rounding rather than saturation.
    """
    real = 10 ** rng.uniform(-6.0, 0.0)
    limit = min(int(200 / real), 2**31 - 1)
    acc = rng.randint(-limit, limit)
    multiplier, shift = quant.quantize_multiplier(real)
    out = quant.requantize(acc, multiplier, shift)
    error = abs(out - min(max(acc * real, -128.0), 127.0))
    inputs = {"acc": acc, "multiplier": multiplier, "shift": shift, "real": real}
    return inputs, out, error


def _row_lengths(rng: random.Random, index: int, long: Sequence[int], short: int) -> int:
    """Return a row length: ``long[index]`` for the first vectors, else 1..``short``."""
    return long[index] if index < len(long) else rng.randint(1, short)


def _logits(rng: random.Random, index: int, long: Sequence[int], short: int) -> list[int]:
    """Logits of one vector: vector 0 a uniform row at the longest length, then random rows."""
    if index == 0:
        return [rng.randint(-128, 127)] * long[0]
    return _i8(rng, _row_lengths(rng, index - 1, long, short))


def _softmax_builder(
    function: Callable[..., list[int]], out_bits: int, long: Sequence[int], short: int
) -> Callable[[random.Random, int], Vector]:
    """Build a softmax case; error in probability units."""

    def build(rng: random.Random, index: int) -> Vector:
        logits, frac_bits = _logits(rng, index, long, short), rng.randint(0, 7)
        out = function(logits, frac_bits)
        error = _worst(out, softmax.softmax_ref(logits, frac_bits), 2.0**-out_bits)
        return {"logits": logits, "frac_bits": frac_bits}, out, error

    return build


def _row_sum(out_bits: int) -> Callable[[Any], float]:
    """Return the row-sum error of an output row of ``out_bits``-bit probabilities."""
    return lambda out: softmax.row_sum_error(out, out_bits)


_NARROW = (softmax.max_row_length(8),) * 2


def _activation_frac_case(
    lut: Callable[..., list[int]],
    ref: Callable[..., list[float]],
    in_frac: int,
    out_frac: int,
) -> Callable[[random.Random, int], Vector]:
    """Build a table-lookup case at given formats; vector 0 covers every INT8 input."""

    def build(rng: random.Random, index: int) -> Vector:
        x = list(range(-128, 128)) if index == 0 else _i8(rng, 16)
        out = lut(x, in_frac, out_frac)
        error = _worst(out, ref(x, in_frac, out_frac))
        return {"x": x, "in_frac_bits": in_frac, "out_frac_bits": out_frac}, out, error

    return build


def _tensor(rng: random.Random, *shape: int) -> list:
    """A nested list of random INT8 values with the given shape."""
    if len(shape) == 1:
        return _i8(rng, shape[0])
    return [_tensor(rng, *shape[1:]) for _ in range(shape[0])]


def _flat_error(got: list, ref: list) -> float:
    """Worst absolute difference between two nested HWC tensors."""
    return max(
        abs(g - r)
        for grow, rrow in zip(got, ref, strict=True)
        for gpx, rpx in zip(grow, rrow, strict=True)
        for g, r in zip(gpx, rpx, strict=True)
    )


def _conv_reduction(inputs: dict[str, Any]) -> int:
    """Cin x kh x kw of a standard convolution vector (KRSC weights)."""
    w = inputs["w"]
    return len(w[0]) * len(w[0][0]) * len(w[0][0][0])


def _depthwise_reduction(inputs: dict[str, Any]) -> int:
    """Reduction length kh x kw of a depthwise convolution vector (CRS weights)."""
    w = inputs["w"]
    return len(w[0]) * len(w[0][0])


def _conv_case(rng: random.Random, index: int) -> Vector:
    """Standard convolution, 32-bit accumulators; the first vectors at LONG_CONV.

    A production vector is a 3 x 3 x Cin input with 3 x 3 kernels and padding
    1 (3 x 3 outputs, each reducing ``LONG_CONV[index]`` = 9 x Cin terms) and two
    output channels; the rest are 1 x 1 or 3 x 3, stride 1 or 2, Cin up to 8.
    """
    if index < len(LONG_CONV):
        r, stride, pad, h, w, k = 3, 1, 1, 3, 3, 2
        c = LONG_CONV[index] // 9
    else:
        r = rng.choice((1, 3))
        stride, pad = rng.randint(1, 2), r // 2
        h, w, c, k = rng.randint(2, 6), rng.randint(2, 6), rng.randint(1, 8), rng.randint(1, 4)
    x, kern = _tensor(rng, h, w, c), _tensor(rng, k, r, r, c)
    out = conv.conv2d_i8(x, kern, stride=stride, pad=pad)
    error = _flat_error(out, conv.conv2d_ref(x, kern, stride=stride, pad=pad))
    return {"x": x, "w": kern, "stride": stride, "pad": pad, "acc_bits": 32}, out, error


def _conv_u8_case(rng: random.Random, index: int) -> Vector:
    """UINT8 image by INT8 weights (YOLO11n layer 0: 3 x 3 x 3, stride 2, 16 kernels).

    Vector 0 is an 8 x 8 RGB tile at the layer-0 shape; the rest are random.
    """
    if index == 0:
        h, w, c, k, stride = 8, 8, 3, 16, 2
    else:
        h, w, c, k, stride = (
            rng.randint(2, 6),
            rng.randint(2, 6),
            rng.randint(1, 4),
            rng.randint(1, 4),
            rng.randint(1, 2),
        )
    x = [[[rng.randint(0, 255) for _ in range(c)] for _ in range(w)] for _ in range(h)]
    kern = _tensor(rng, k, 3, 3, c)
    out = conv.conv2d_u8i8(x, kern, stride=stride, pad=1)
    error = _flat_error(out, conv.conv2d_ref(x, kern, stride=stride, pad=1))
    return {"x": x, "w": kern, "stride": stride, "pad": 1, "acc_bits": 32}, out, error


def _conv_a16_case(rng: random.Random, index: int) -> Vector:
    """INT16-activation convolution (two-pass INT8 in hardware), 40-bit combine.

    Vector 0 reduces 3 x 3 x 256 = 2304 INT16 x INT8 terms (35 bits), the
    widest INT16 layer of YOLO11n; the rest are small.
    """
    if index == 0:
        h, w, c, k = 3, 3, LONG_CONV[-1] // 9, 2
    else:
        h, w, c, k = rng.randint(2, 5), rng.randint(2, 5), rng.randint(1, 8), rng.randint(1, 4)
    x = [[[rng.randint(-32768, 32767) for _ in range(c)] for _ in range(w)] for _ in range(h)]
    kern = _tensor(rng, k, 3, 3, c)
    out = conv.conv2d_a16w8(x, kern, pad=1)
    error = _flat_error(out, conv.conv2d_ref(x, kern, pad=1))
    return {"x": x, "w": kern, "stride": 1, "pad": 1, "acc_bits": 40}, out, error


def _depthwise_case(rng: random.Random, _index: int) -> Vector:
    """Depthwise 3 x 3 convolution, stride 1 or 2."""
    stride = rng.randint(1, 2)
    h, w, c = rng.randint(3, 6), rng.randint(3, 6), rng.randint(1, 8)
    x, kern = _tensor(rng, h, w, c), _tensor(rng, c, 3, 3)
    out = conv.depthwise_conv2d_i8(x, kern, stride=stride, pad=1)
    error = _flat_error(out, conv.depthwise_conv2d_ref(x, kern, stride=stride, pad=1))
    return {"x": x, "w": kern, "stride": stride, "pad": 1, "acc_bits": 32}, out, error


def _layer_case(rng: random.Random, index: int) -> Vector:
    """The fused WL-14 layer; vector 0 is the full 16 x 16 x 8 to 16 x 16 x 16 pilot shape."""
    h, w, c, k = (16, 16, 8, 16) if index == 0 else (rng.randint(2, 5), rng.randint(2, 5), 8, 16)
    x, kern = _tensor(rng, h, w, c), _tensor(rng, k, 3, 3, c)
    reals = [10 ** rng.uniform(-3.5, -1.5) for _ in range(k)]
    factors = [quant.quantize_multiplier(real) for real in reals]
    mults, shifts = [m for m, _ in factors], [s for _, s in factors]
    out = conv.conv_layer_i8(x, kern, mults, shifts)
    error = _flat_error(out, conv.conv_layer_ref(x, kern, reals))
    inputs = {
        "x": x,
        "w": kern,
        "multipliers": mults,
        "shifts": shifts,
        "reals": reals,
        "stride": 1,
        "pad": 1,
        "relu": True,
        "acc_bits": 24,
    }
    return inputs, out, error


def _maxpool_case(rng: random.Random, _index: int) -> Vector:
    """Max pooling: SPPF's 5 x 5 at stride 1 or a 2 x 2 at stride 2."""
    size, stride, pad = rng.choice(((5, 1, 2), (2, 2, 0), (3, 1, 1)))
    x = _tensor(rng, rng.randint(2, 6), rng.randint(2, 6), rng.randint(1, 4))
    out = conv.maxpool2d_i8(x, size, stride=stride, pad=pad)
    h, w, c = len(x), len(x[0]), len(x[0][0])
    ref = [
        [
            [
                float(
                    max(
                        x[a][b][ch]
                        for a in range(i * stride - pad, i * stride - pad + size)
                        for b in range(j * stride - pad, j * stride - pad + size)
                        if 0 <= a < h and 0 <= b < w
                    )
                )
                for ch in range(c)
            ]
            for j in range(len(out[0]))
        ]
        for i in range(len(out))
    ]
    return {"x": x, "size": size, "stride": stride, "pad": pad}, out, _flat_error(out, ref)


CASES: tuple[Case, ...] = (
    Case("gemm_i8", "GEMM", "npu_golden.gemm.gemm_i8", "abs", 0.0, _gemm_case),
    Case(
        "gemm_u16i8", "GEMM UINT16 x INT8", "npu_golden.gemm.gemm_u16i8", "abs", 0.0, _gemm_u16_case
    ),
    Case(
        "conv2d_i8",
        "conv2d",
        "npu_golden.conv.conv2d_i8",
        "abs",
        0.0,
        _conv_case,
        reduction=_conv_reduction,
    ),
    Case(
        "conv2d_u8i8",
        "conv2d UINT8 image",
        "npu_golden.conv.conv2d_u8i8",
        "abs",
        0.0,
        _conv_u8_case,
        reduction=_conv_reduction,
    ),
    Case(
        "conv2d_a16w8",
        "conv2d INT16",
        "npu_golden.conv.conv2d_a16w8",
        "abs",
        0.0,
        _conv_a16_case,
        reduction=_conv_reduction,
    ),
    Case(
        "depthwise_conv2d_i8",
        "depthwise conv2d",
        "npu_golden.conv.depthwise_conv2d_i8",
        "abs",
        0.0,
        _depthwise_case,
        reduction=_depthwise_reduction,
    ),
    Case("requantize", "requantize", "npu_golden.quant.requantize", "lsb", 0.51, _requantize_case),
    Case(
        "conv_layer_i8",
        "conv layer",
        "npu_golden.conv.conv_layer_i8",
        "lsb",
        0.51,
        _layer_case,
        reduction=_conv_reduction,
    ),
    Case("maxpool2d_i8", "max pool", "npu_golden.conv.maxpool2d_i8", "abs", 0.0, _maxpool_case),
    Case(
        "softmax_i8",
        "softmax",
        "npu_golden.softmax.softmax_i8",
        "abs",
        0.0045,
        _softmax_builder(softmax.softmax_i8, 8, _NARROW, 32),
        _row_sum(8),
        softmax.row_sum_tolerance(softmax.max_row_length(8), 8),
    ),
    Case(
        "softmax_i8_u16",
        "softmax (long rows)",
        "npu_golden.softmax.softmax_i8_u16",
        "abs",
        1.75e-5,
        _softmax_builder(softmax.softmax_i8_u16, 16, LONG_ROWS, 64),
        _row_sum(16),
        softmax.row_sum_tolerance(max(LONG_ROWS), 16),
    ),
    Case(
        "silu_i8",
        "SiLU",
        "npu_golden.activation.silu_i8",
        "lsb",
        0.51,
        _activation_frac_case(activation.silu_i8, activation.silu_ref, 5, 5),
    ),
    Case(
        "hardswish_i8",
        "hardswish",
        "npu_golden.activation.hardswish_i8",
        "lsb",
        0.51,
        _activation_frac_case(activation.hardswish_i8, activation.hardswish_ref, 5, 5),
    ),
    Case(
        "sigmoid_i8",
        "sigmoid",
        "npu_golden.activation.sigmoid_i8",
        "lsb",
        0.51,
        _activation_frac_case(activation.sigmoid_i8, activation.sigmoid_ref, 5, 7),
    ),
    Case(
        "eltwise_add_i8",
        "element-wise add",
        "npu_golden.eltwise.add_i8",
        "lsb",
        0.51,
        _eltwise_add_case,
    ),
    Case(
        "eltwise_mul_i8",
        "element-wise multiply",
        "npu_golden.eltwise.mul_i8",
        "lsb",
        0.51,
        _eltwise_mul_case,
    ),
    Case(
        "upsample2x_i8", "upsample", "npu_golden.eltwise.upsample2x_i8", "abs", 0.0, _upsample_case
    ),
    Case("concat_i8", "concat", "npu_golden.eltwise.concat_i8", "lsb", 0.51, _concat_case),
    Case(
        "global_avgpool_i8",
        "global average pool",
        "npu_golden.eltwise.global_avgpool_i8",
        "lsb",
        0.51,
        _avgpool_case,
    ),
)


def generate(case: Case, count: int, seed: int) -> tuple[list[dict[str, Any]], float]:
    """Generate a function's vectors.

    Args:
        case: The function.
        count: Number of vectors.
        seed: Run seed; each function draws from ``Random(f"{seed}:{name}")``.

    Returns:
        ``(records, worst error)``; each record is ``{"in": …, "out": …}``.
    """
    rng = random.Random(f"{seed}:{case.name}")
    built = [case.build(rng, index) for index in range(count)]
    records = [{"in": inputs, "out": output} for inputs, output, _ in built]
    return records, max(error for _, _, error in built)


def row_sum_worst(case: Case, records: Sequence[dict[str, Any]]) -> float | None:
    """Return the worst row-sum error of a case's vectors.

    Args:
        case: The function.
        records: Its vectors (``{"in": …, "out": …}``).

    Returns:
        The largest ``|sum - 1|`` over the output rows, or None when the case
        has no row-sum check.
    """
    if case.row_sum is None:
        return None
    return max(case.row_sum(record["out"]) for record in records)


def max_reduction(case: Case, records: Sequence[dict[str, Any]]) -> int | None:
    """Return the longest dot product a case's vectors compute.

    Args:
        case: The function.
        records: Its vectors (``{"in": …, "out": …}``).

    Returns:
        The largest ``case.reduction(inputs)`` over the vectors, or None when
        the case has no reduction function.
    """
    if case.reduction is None:
        return None
    return max(case.reduction(record["in"]) for record in records)


def render_jsonl(records: Sequence[dict[str, Any]]) -> str:
    """Render records as canonical JSON lines (sorted keys, no spaces).

    Args:
        records: Vector records.

    Returns:
        One JSON object per line, ending with a newline.
    """
    return "".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in records)


def _toml_float(value: float) -> str:
    """Render a float for TOML, always with a decimal point or exponent."""
    return repr(float(round(value, 12)))


def render_manifest(entries: Sequence[Entry], seed: int, count: int) -> str:
    """Render ``manifest.toml``.

    Args:
        entries: Manifest rows.
        seed: The run seed (recorded in a comment).
        count: Vectors per function (recorded in a comment).

    Returns:
        The TOML text.
    """
    lines = [
        "# Golden-model test vectors: generated by `python -m npu_golden.vectors`; do not edit.",
        f"# seed = {seed}, count = {count} per function",
    ]
    for entry in entries:
        lines += [
            "",
            "[[vector]]",
            f"op = {json.dumps(entry.op)}",
            f"function = {json.dumps(entry.function)}",
            f"file = {json.dumps(entry.file)}",
            f"sha256 = {json.dumps(entry.sha256)}",
            f"count = {entry.count}",
            f"max_error = {_toml_float(entry.max_error)}",
            f"bound = {_toml_float(entry.bound)}",
            f"metric = {json.dumps(entry.metric)}",
        ]
        if entry.sum_error is not None and entry.sum_tolerance is not None:
            lines += [
                f"sum_error = {_toml_float(entry.sum_error)}",
                f"sum_tolerance = {_toml_float(entry.sum_tolerance)}",
            ]
        if entry.reduction is not None:
            lines.append(f"reduction = {entry.reduction}")
    return "\n".join(lines) + "\n"


def write_vectors(
    out_dir: Path,
    prefix: str = DEFAULT_PREFIX,
    count: int = DEFAULT_COUNT,
    seed: int = DEFAULT_SEED,
    cases: Sequence[Case] = CASES,
) -> tuple[Entry, ...]:
    """Write every function's vectors and the manifest.

    Args:
        out_dir: Folder to write into (created if needed).
        prefix: Project-relative folder written into the manifest's ``file``.
        count: Vectors per function.
        seed: Run seed.
        cases: Functions to generate.

    Returns:
        The manifest rows, in case order.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    entries: list[Entry] = []
    for case in cases:
        records, worst = generate(case, count, seed)
        data = render_jsonl(records).encode("utf-8")
        (out_dir / f"{case.name}.jsonl").write_bytes(data)
        entries.append(
            Entry(
                case.op,
                case.function,
                f"{prefix}/{case.name}.jsonl",
                hashlib.sha256(data).hexdigest(),
                count,
                worst,
                case.bound,
                case.metric,
                row_sum_worst(case, records),
                case.sum_tolerance,
                max_reduction(case, records),
            )
        )
    text = render_manifest(entries, seed, count)
    (out_dir / MANIFEST).write_text(text, encoding="utf-8")
    return tuple(entries)


def default_prefix(out: str) -> str:
    """Return the manifest prefix for an output folder.

    Args:
        out: The ``--out`` argument.

    Returns:
        A relative ``--out`` as a POSIX path without a trailing slash, else
        ``model/vectors``.
    """
    path = PurePosixPath(out.replace("\\", "/"))
    return DEFAULT_PREFIX if path.is_absolute() else str(path)


def _positive(text: str) -> int:
    """Parse a vector count of at least 1."""
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("count must be >= 1")
    return value


def main(argv: Sequence[str] | None = None, cases: Sequence[Case] = CASES) -> int:
    """Write the vectors and the manifest; report each function's error.

    Args:
        argv: Arguments (default: ``sys.argv[1:]``).
        cases: Functions to generate.

    Returns:
        0 when every function is within its bound, else 1.
    """
    parser = argparse.ArgumentParser(prog="python -m npu_golden.vectors", description=__doc__)
    parser.add_argument("--out", default=DEFAULT_PREFIX, help="output folder")
    parser.add_argument("--prefix", help="project-relative folder written into the manifest")
    parser.add_argument("--count", type=_positive, default=DEFAULT_COUNT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)
    prefix = args.prefix or default_prefix(args.out)
    entries = write_vectors(Path(args.out), prefix, args.count, args.seed, cases)
    failed = False
    for case, entry in zip(cases, entries, strict=True):
        print(
            f"{case.name}: {entry.count} vectors, max error {entry.max_error:.6g} "
            f"{entry.metric} (bound {entry.bound})"
        )
        if entry.max_error > entry.bound:
            failed = True
            print(
                f"error: {case.name}: max error {entry.max_error:.6g} exceeds its bound "
                f"{entry.bound}",
                file=sys.stderr,
            )
        if entry.sum_error is not None and entry.sum_tolerance is not None:
            print(
                f"{case.name}: row sum error {entry.sum_error:.6g} "
                f"(tolerance {entry.sum_tolerance:.6g})"
            )
            if entry.sum_error > entry.sum_tolerance:
                failed = True
                print(
                    f"error: {case.name}: row sum error {entry.sum_error:.6g} exceeds its "
                    f"tolerance {entry.sum_tolerance:.6g}",
                    file=sys.stderr,
                )
    print(f"wrote {Path(args.out) / MANIFEST}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
