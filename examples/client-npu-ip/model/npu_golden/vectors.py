"""Deterministic golden test vectors and the vector manifest.

``python -m npu_golden.vectors --out model/vectors`` writes one JSON-lines
file per golden function (``{"in": …, "out": …}`` per line) and
``manifest.toml`` (Phase 2 contract §5.5): for each function its operator,
dotted name, file, SHA-256, vector count, the worst error measured against the
float reference, the error bound the function promises, and the metric.
RTL, gate-level simulation and silicon tests replay these files bit for bit.

The bounds below are promises, set from worst cases measured on 20,000 to
50,000 random inputs per function with headroom: softmax measured 0.00390625
(exactly 1/256, from saturating probability one to 255) against a bound of
0.0045, and its UINT16 variant 1.52588e-5 (one LSB of 1/65536, the same
saturation) against 1.75e-5; RMSNorm 0.5000004 LSB, LayerNorm 0.49999 LSB,
GELU and SiLU 0.5 LSB and requantisation 0.4997 LSB against 0.51; RoPE
0.5057 LSB against 0.52; GEMM is exact. A run whose measured error exceeds a
bound exits 1.

CN-4K additions, measured on 3,000 vectors each (seed 7) before the bounds
were fixed: every integer GEMM mode, the convolutions and max pooling exact;
INT16 softmax 1.52588e-5 against 1.75e-5; INT16 RMSNorm 0.49999, per-channel
requantisation 0.49997, residual add 0.5, gated multiply 0.49999, average
pooling 0.5, sigmoid 0.4985, tanh 0.4961 and INT16 RoPE 0.500007 LSB against
0.51; INT16 SiLU 0.7516 LSB (a sweep of every 16th input) against 0.8 (0.25
interpolation, 0.5 rounding); FP16 3.5e-7 of the absolute dot product against
the deterministic worst case of its summation order, 2.52e-4 at K = 8192.

**Production sizes.** Row-wise operators (softmax, the norms) take their first
vectors at :data:`LONG_ROWS`, the longest sequence and hidden size the
requirements name, and the rest at random short lengths; the GEMM cases take
their first vectors at the production reduction lengths :data:`LONG_K` (the
largest of ``hidden`` and ``ffn``), and RoPE at the production head
dimensions :data:`ROPE_DIMS`. Set all three from ``perf/model.toml``: the
warnings of ``npu-perf golden`` name each size the vectors do not reach. A
softmax output width allows rows up to
:func:`npu_golden.softmax.max_row_length`, so the UINT8 case stops at 127
logits and the UINT16 case carries the long rows.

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
from functools import cache
from pathlib import Path, PurePosixPath
from typing import Any

from npu_golden import activation, conv, eltwise, gemm, norm, pool, quant, rope, softmax

#: Production row lengths from perf/model.toml: the hidden size of WL-01 to
#: WL-03 (3072, the norms) and the longest attention row, WL-03's 830 prompt
#: tokens plus 256 generated (1086, softmax), longest first.
LONG_ROWS: tuple[int, ...] = (3072, 1086)
#: Production GEMM reduction lengths K from perf/model.toml: the FFN width
#: (8192, the down-projection) and the hidden size (3072), longest first.
LONG_K: tuple[int, ...] = (8192, 3072)
#: Production RoPE head dimension of WL-01 to WL-03 (perf/model.toml).
ROPE_DIMS: tuple[int, ...] = (128,)
#: Longest convolution reduction (Cin x kh x kw) of WL-11, ResNet-50's
#: 3 x 3 x 512 layers, as stated in perf/model.toml ``dims``.
LONG_CONV: tuple[int, int, int] = (3, 3, 512)
#: Attention reductions of the 16-bit path: head_dim (Q.K^T) and the longest
#: context (P.V), longest first.
ATTN_K: tuple[int, ...] = (1086, 128)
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


def _w4a8_case(rng: random.Random, index: int) -> Vector:
    """INT8 activations x packed INT4 weights."""
    m, k, n = _gemm_shape(rng, index)
    a = [_i8(rng, k) for _ in range(m)]
    weights = [[rng.randint(-8, 7) for _ in range(n)] for _ in range(k)]
    packed = gemm.pack_int4([w for row in weights for w in row])
    out = gemm.gemm_w4a8(a, packed, n)
    ref = gemm.gemm_ref(a, weights)
    error = max(_worst(o, r) for o, r in zip(out, ref, strict=True))
    return {"a": a, "b_packed": packed.hex(), "n": n}, out, error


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


def _norm_inputs(rng: random.Random, index: int) -> tuple[list[int], list[int], list[int]]:
    """Random x, gamma and beta: production lengths first, then random short lengths."""
    n = _row_lengths(rng, index, LONG_ROWS, 64)
    return _i8(rng, n), _i8(rng, n), _i8(rng, n)


def _rmsnorm_case(rng: random.Random, index: int) -> Vector:
    """Integer RMSNorm; error in output LSBs."""
    x, gamma, _ = _norm_inputs(rng, index)
    out = norm.rmsnorm_i8(x, gamma)
    error = _worst(out, norm.rmsnorm_ref(x, gamma))
    inputs = {"x": x, "gamma": gamma, "gamma_frac_bits": 6, "out_frac_bits": 4, "eps": 1}
    return inputs, out, error


def _layernorm_case(rng: random.Random, index: int) -> Vector:
    """Integer LayerNorm; error in output LSBs."""
    x, gamma, beta = _norm_inputs(rng, index)
    out = norm.layernorm_i8(x, gamma, beta)
    error = _worst(out, norm.layernorm_ref(x, gamma, beta))
    inputs = {
        "x": x,
        "gamma": gamma,
        "beta": beta,
        "gamma_frac_bits": 6,
        "out_frac_bits": 4,
        "eps": 1,
    }
    return inputs, out, error


def _activation_case(
    lut: Callable[..., list[int]], ref: Callable[..., list[float]]
) -> Callable[[random.Random, int], Vector]:
    """Build a table-lookup case; vector 0 covers every INT8 input."""

    def build(rng: random.Random, index: int) -> Vector:
        x = list(range(-128, 128)) if index == 0 else _i8(rng, 16)
        out = lut(x, 5, 5)
        error = _worst(out, ref(x, 5, 5))
        return {"x": x, "in_frac_bits": 5, "out_frac_bits": 5}, out, error

    return build


_ROPE_POSITIONS = 128


@cache
def _rope_table(head_dim: int) -> rope.RopeTable:
    """The RoPE table the vectors use for a head dimension (128 positions)."""
    return rope.rope_table(head_dim, _ROPE_POSITIONS)


def _rope_case(rng: random.Random, index: int) -> Vector:
    """Fixed-point RoPE; error in output LSBs. The first vectors use each of ROPE_DIMS."""
    dim = ROPE_DIMS[min(index, len(ROPE_DIMS) - 1)]
    x, pos = _i8(rng, dim), rng.randint(0, _ROPE_POSITIONS - 1)
    out = rope.rope_i8(x, pos, _rope_table(dim))
    error = _worst(out, rope.rope_ref(x, pos))
    inputs = {"x": x, "pos": pos, "head_dim": dim, "base": 10000.0, "frac_bits": 14}
    return inputs, out, error


# --- CN-4K cases: the W4A16 language-model path, attention, FP16, convolutions,
# --- per-channel requantisation, element-wise and pooling operations ----------

#: FP16 bound (rel to sum |a_k * b_k|): (K / 2 + ceil(K / 64)) binary32 roundings
#: at K = 8192, the deterministic worst case of the summation order.
FP16_BOUND = 2.52e-4
#: SiLU (INT16) bound in output LSBs: interpolation 0.25, table and step
#: rounding 0.02, output rounding 0.5, plus headroom.
SILU16_BOUND = 0.8


def _i16(rng: random.Random, count: int) -> list[int]:
    """Return ``count`` random INT16 values."""
    return [rng.randint(-32768, 32767) for _ in range(count)]


def _gemm_error(out: Sequence[Sequence[int]], ref: Sequence[Sequence[float]]) -> float:
    """Worst element error of a product against its reference."""
    return max(_worst(o, r) for o, r in zip(out, ref, strict=True))


def _w4a16_case(rng: random.Random, index: int) -> Vector:
    """INT16 activations x packed INT4 weights, 48-bit accumulation."""
    m, k, n = _gemm_shape(rng, index)
    a = [_i16(rng, k) for _ in range(m)]
    weights = [[rng.randint(-8, 7) for _ in range(n)] for _ in range(k)]
    packed = gemm.pack_int4([w for row in weights for w in row])
    out = gemm.gemm_w4a16(a, packed, n)
    return (
        {"a": a, "b_packed": packed.hex(), "n": n},
        out,
        _gemm_error(out, gemm.gemm_ref(a, weights)),
    )


def _w4a16_grouped_case(rng: random.Random, index: int) -> Vector:
    """INT16 activations x INT4 weights with a 15-bit scale per group of 128."""
    m, k, n = _gemm_shape(rng, index)
    a = [_i16(rng, k) for _ in range(m)]
    weights = [[rng.randint(-8, 7) for _ in range(n)] for _ in range(k)]
    groups = -(-k // gemm.GROUP)
    scales = [[rng.randint(1, 32767) for _ in range(n)] for _ in range(groups)]
    packed = gemm.pack_int4([w for row in weights for w in row])
    out = gemm.gemm_w4a16_grouped(a, packed, scales, n)
    error = _gemm_error(out, gemm.grouped_ref(a, weights, scales))
    inputs = {"a": a, "b_packed": packed.hex(), "scales": scales, "n": n, "group": gemm.GROUP}
    return inputs, out, error


def _gemm_i16_case(rng: random.Random, index: int) -> Vector:
    """16-bit attention products.

    Vector 0 is P.V over the longest context (UINT16 x INT16), vector 1 Q.K^T
    over head_dim (INT16 x INT16), then small.
    """
    if index < len(ATTN_K):
        m, k, n = 1, ATTN_K[index], 2
        unsigned = index == 0
    else:
        m, k, n = rng.randint(1, 4), rng.randint(1, 16), rng.randint(1, 4)
        unsigned = rng.random() < 0.5
    a = [[rng.randint(0, 65535) for _ in range(k)] if unsigned else _i16(rng, k) for _ in range(m)]
    b = [_i16(rng, n) for _ in range(k)]
    out = gemm.gemm_i16(a, b, unsigned)
    return {"a": a, "b": b, "a_unsigned": unsigned}, out, _gemm_error(out, gemm.gemm_ref(a, b))


def _f16_row(rng: random.Random, count: int, spread: int) -> list[int]:
    """``count`` finite binary16 patterns of values up to about 2**spread."""
    return [
        gemm.f16_bits(rng.uniform(-1.0, 1.0) * 2.0 ** rng.randint(-spread, spread))
        for _ in range(count)
    ]


def _gemm_fp16_case(rng: random.Random, index: int) -> Vector:
    """FP16 x FP16 with binary32 accumulation; vector 0 reduces over the hidden size."""
    if index == 0:
        m, k, n = 1, LONG_K[-1], 2
    else:
        m, k, n = rng.randint(1, 3), rng.randint(1, 130), rng.randint(1, 3)
    a = [_f16_row(rng, k, 6) for _ in range(m)]
    b = [_f16_row(rng, n, 6) for _ in range(k)]
    out = gemm.gemm_fp16(a, b)
    error = max(
        gemm.fp16_dot_error(row, [b[t][j] for t in range(k)], out[i][j])
        for i, row in enumerate(a)
        for j in range(n)
    )
    return {"a": a, "b": b}, out, error


def _conv_reduction(inputs: dict[str, Any]) -> int:
    """Cin x kh x kw of a dense convolution vector."""
    w = inputs["w"]
    return len(w) * len(w[0]) * len(w[0][0])


def _conv_case(rng: random.Random, index: int) -> Vector:
    """Dense convolution; vector 0 at ResNet-50's longest reduction (3 x 3 x 512)."""
    if index == 0:
        (kh, kw, cin), h, wd, cout, stride, pad = LONG_CONV, 3, 3, 2, 1, 0
    else:
        kh = kw = rng.choice((1, 3))
        cin, cout = rng.randint(1, 8), rng.randint(1, 4)
        h, wd, stride, pad = (
            rng.randint(3, 6),
            rng.randint(3, 6),
            rng.randint(1, 2),
            rng.randint(0, 1),
        )
    x = [[_i8(rng, cin) for _ in range(wd)] for _ in range(h)]
    w = [[[_i8(rng, cout) for _ in range(cin)] for _ in range(kw)] for _ in range(kh)]
    out = conv.conv2d_i8(x, w, stride, pad)
    ref = conv.conv2d_ref(x, w, stride, pad)
    error = max(
        _worst(o, r)
        for orow, rrow in zip(out, ref, strict=True)
        for o, r in zip(orow, rrow, strict=True)
    )
    return {"x": x, "w": w, "stride": stride, "pad": pad}, out, error


def _dwconv_reduction(inputs: dict[str, Any]) -> int:
    """Kernel kh x kw of a depthwise convolution vector."""
    return len(inputs["w"]) * len(inputs["w"][0])


def _dwconv_case(rng: random.Random, index: int) -> Vector:
    """Depthwise 3 x 3 (or 5 x 5) convolution over up to 64 channels."""
    k = 3 if index == 0 else rng.choice((3, 5))
    c = 64 if index == 0 else rng.randint(1, 8)
    h, wd, stride, pad = (
        rng.randint(k, k + 3),
        rng.randint(k, k + 3),
        rng.randint(1, 2),
        rng.randint(0, 1),
    )
    x = [[_i8(rng, c) for _ in range(wd)] for _ in range(h)]
    w = [[_i8(rng, c) for _ in range(k)] for _ in range(k)]
    out = conv.depthwise_conv2d_i8(x, w, stride, pad)
    ref = _dwconv_ref(x, w, stride, pad)
    error = max(
        _worst(op, rp)
        for orow, rrow in zip(out, ref, strict=True)
        for op, rp in zip(orow, rrow, strict=True)
    )
    return {"x": x, "w": w, "stride": stride, "pad": pad}, out, error


def _dwconv_ref(x: list[Any], w: list[Any], stride: int, pad: int) -> list[list[list[float]]]:
    """Direct float depthwise convolution, independent of im2col."""
    h, wd, c, k = len(x), len(x[0]), len(x[0][0]), len(w)
    ho, wo = (h + 2 * pad - k) // stride + 1, (wd + 2 * pad - k) // stride + 1
    out = []
    for oy in range(ho):
        row = []
        for ox in range(wo):
            px = []
            for ch in range(c):
                total = 0.0
                for i in range(k):
                    for j in range(k):
                        y, z = oy * stride + i - pad, ox * stride + j - pad
                        if 0 <= y < h and 0 <= z < wd:
                            total += float(x[y][z][ch]) * w[i][j][ch]
                px.append(total)
            row.append(px)
        out.append(row)
    return out


def _requantize_channels_case(rng: random.Random, index: int) -> Vector:
    """48-bit accumulators to INT16 (even vectors) or INT8 with per-channel scales."""
    n = 64 if index == 0 else rng.randint(1, 8)
    bits = 16 if index % 2 == 0 else 8
    top = 30000 if bits == 16 else 200
    reals = [10 ** rng.uniform(-9.0, -1.0) for _ in range(n)]
    pairs = [quant.quantize_multiplier(r) for r in reals]
    acc = [rng.randint(-min(int(top / r), 2**47 - 1), min(int(top / r), 2**47 - 1)) for r in reals]
    out = quant.requantize_channels(acc, [p[0] for p in pairs], [p[1] for p in pairs], 0, bits)
    low, high = quant.int_range(bits)
    error = max(
        abs(o - min(max(v * r, float(low)), float(high)))
        for o, v, r in zip(out, acc, reals, strict=True)
    )
    inputs = {
        "acc": acc,
        "multipliers": [p[0] for p in pairs],
        "shifts": [p[1] for p in pairs],
        "bits": bits,
    }
    return inputs, out, error


def _softmax16_case(rng: random.Random, index: int) -> Vector:
    """INT16 logits with a causal valid length; vector 0 a uniform row at LONG_ROWS[0]."""
    frac = rng.randint(4, 12)
    if index == 0:
        logits = [rng.randint(-32768, 32767)] * LONG_ROWS[0]
        valid = len(logits)
    else:
        n = _row_lengths(rng, index - 1, LONG_ROWS, 64)
        spread = rng.choice((0.5, 2.0, 6.0))
        logits = [quant.saturate(round(rng.gauss(0.0, spread) * 2**frac), 16) for _ in range(n)]
        valid = n if index == 1 or rng.random() < 0.5 else rng.randint(1, n)
    out = softmax.softmax_i16_u16(logits, frac, valid)
    error = _worst(out, softmax.softmax_i16_ref(logits, frac, valid), 2.0**-16)
    return {"logits": logits, "frac_bits": frac, "valid": valid}, out, error


def _rmsnorm16_case(rng: random.Random, index: int) -> Vector:
    """16-bit RMSNorm at the production hidden size first; error in output LSBs."""
    n = _row_lengths(rng, index, LONG_ROWS, 64)
    spread = rng.choice((64, 1024, 8192))
    x = [quant.saturate(round(rng.gauss(0.0, spread)), 16) for _ in range(n)]
    gamma = [rng.randint(-16384, 16384) for _ in range(n)]
    out = norm.rmsnorm_i16(x, gamma)
    error = _worst(out, norm.rmsnorm_i16_ref(x, gamma))
    return (
        {"x": x, "gamma": gamma, "gamma_frac_bits": 12, "out_frac_bits": 10, "eps": 1},
        out,
        error,
    )


def _silu16_case(rng: random.Random, index: int) -> Vector:
    """16-bit SiLU: vector 0 sweeps the whole INT16 range in steps of 16."""
    x = list(range(-32768, 32768, 16)) if index == 0 else _i16(rng, 64)
    out = activation.silu_i16(x)
    return {"x": x}, out, _worst(out, activation.silu_i16_ref(x))


def _table_case(
    lut: Callable[..., list[int]], ref: Callable[..., list[float]], in_frac: int, out_frac: int
) -> Callable[[random.Random, int], Vector]:
    """Build a table-lookup case with given formats; vector 0 covers every INT8 input."""

    def build(rng: random.Random, index: int) -> Vector:
        x = list(range(-128, 128)) if index == 0 else _i8(rng, 16)
        out = lut(x, in_frac, out_frac)
        error = _worst(out, ref(x, in_frac, out_frac))
        return {"x": x, "in_frac_bits": in_frac, "out_frac_bits": out_frac}, out, error

    return build


#: Positions of the 16-bit RoPE table: the longest context of the workloads.
_ROPE16_POSITIONS = LONG_ROWS[-1]


@cache
def _rope16_table(head_dim: int) -> rope.RopeTable:
    """The Q2.30 table of the 16-bit RoPE vectors."""
    return rope.rope_table16(head_dim, _ROPE16_POSITIONS)


def _rope16_case(rng: random.Random, index: int) -> Vector:
    """16-bit RoPE at the production head dimension; vector 0 at the last position."""
    dim = ROPE_DIMS[0]
    pos = _ROPE16_POSITIONS - 1 if index == 0 else rng.randint(0, _ROPE16_POSITIONS - 1)
    x = _i16(rng, dim)
    out = rope.rope_i16(x, pos, _rope16_table(dim))
    error = _worst(out, rope.rope_i16_ref(x, pos))
    return (
        {"x": x, "pos": pos, "head_dim": dim, "base": 10000.0, "frac_bits": rope.FRAC_I16},
        out,
        error,
    )


def _add_case(rng: random.Random, index: int) -> Vector:
    """Residual add; INT16 on even vectors, INT8 on odd ones."""
    bits = 16 if index % 2 == 0 else 8
    n = LONG_ROWS[0] if index == 0 else rng.randint(1, 64)
    low, high = quant.int_range(bits)
    a = [rng.randint(low, high) for _ in range(n)]
    b = [rng.randint(low, high) for _ in range(n)]
    shift = rng.randint(13, 16)
    top = min((1 << shift) - 1, (1 << 16) - 1)
    ma, mb = rng.randint(1 << (shift - 2), top), rng.randint(1 << (shift - 2), top)
    out = eltwise.add_requant(a, b, ma, mb, shift, bits)
    error = _worst(out, eltwise.add_ref(a, b, ma, mb, shift, bits))
    return {"a": a, "b": b, "mult_a": ma, "mult_b": mb, "shift": shift, "bits": bits}, out, error


def _mul_case(rng: random.Random, index: int) -> Vector:
    """Gated multiply; INT16 on even vectors (SwiGLU at the FFN width first), INT8 on odd."""
    bits = 16 if index % 2 == 0 else 8
    n = LONG_K[0] if index == 0 else rng.randint(1, 64)
    low, high = quant.int_range(bits)
    a = [rng.randint(low, high) for _ in range(n)]
    b = [rng.randint(low, high) for _ in range(n)]
    shift = (bits - 1) + rng.randint(14, 16)
    mult = rng.randint(1 << 14, (1 << 16) - 1)
    out = eltwise.mul_requant(a, b, mult, shift, bits)
    error = _worst(out, eltwise.mul_ref(a, b, mult, shift, bits))
    return {"a": a, "b": b, "mult": mult, "shift": shift, "bits": bits}, out, error


def _pool_map(rng: random.Random, index: int) -> tuple[list[list[int]], int, int]:
    """Vector 0: ResNet-50's 7 x 7 map; then small maps, window and stride."""
    if index == 0:
        return [_i8(rng, 7) for _ in range(7)], 7, 1
    k = rng.randint(1, 4)
    h, w = rng.randint(k, k + 4), rng.randint(k, k + 4)
    return [_i8(rng, w) for _ in range(h)], k, rng.randint(1, 2)


def _maxpool_case(rng: random.Random, index: int) -> Vector:
    """Max pooling (exact)."""
    x, k, stride = _pool_map(rng, index)
    if index == 0:
        k, stride = 3, 2
    out = pool.maxpool2d_i8(x, k, stride)
    ref = [
        [
            float(max(x[i + di][j + dj] for di in range(k) for dj in range(k)))
            for j in range(0, len(x[0]) - k + 1, stride)
        ]
        for i in range(0, len(x) - k + 1, stride)
    ]
    error = max(_worst(o, r) for o, r in zip(out, ref, strict=True))
    return {"x": x, "k": k, "stride": stride}, out, error


def _avgpool_case(rng: random.Random, index: int) -> Vector:
    """Average pooling; vector 0 the 7 x 7 global pool of ResNet-50."""
    x, k, stride = _pool_map(rng, index)
    out = pool.avgpool2d_i8(x, k, stride)
    ref = pool.avgpool_ref(x, k, stride)
    error = max(_worst(o, r) for o, r in zip(out, ref, strict=True))
    return {"x": x, "k": k, "stride": stride}, out, error


CASES: tuple[Case, ...] = (
    Case("gemm_i8", "GEMM (INT8)", "npu_golden.gemm.gemm_i8", "abs", 0.0, _gemm_case),
    Case("gemm_w4a8", "GEMM (W4A8)", "npu_golden.gemm.gemm_w4a8", "abs", 0.0, _w4a8_case),
    Case("requantize", "requantize", "npu_golden.quant.requantize", "lsb", 0.51, _requantize_case),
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
    Case("rmsnorm_i8", "RMSNorm", "npu_golden.norm.rmsnorm_i8", "lsb", 0.51, _rmsnorm_case),
    Case("layernorm_i8", "LayerNorm", "npu_golden.norm.layernorm_i8", "lsb", 0.51, _layernorm_case),
    Case(
        "gelu_i8",
        "GELU",
        "npu_golden.activation.gelu_i8",
        "lsb",
        0.51,
        _activation_case(activation.gelu_i8, activation.gelu_ref),
    ),
    Case(
        "silu_i8",
        "SiLU",
        "npu_golden.activation.silu_i8",
        "lsb",
        0.51,
        _activation_case(activation.silu_i8, activation.silu_ref),
    ),
    Case("rope_i8", "RoPE", "npu_golden.rope.rope_i8", "lsb", 0.52, _rope_case),
    Case("gemm_w4a16", "GEMM (W4A16)", "npu_golden.gemm.gemm_w4a16", "abs", 0.0, _w4a16_case),
    Case(
        "gemm_w4a16_grouped",
        "GEMM (W4A16 g128)",
        "npu_golden.gemm.gemm_w4a16_grouped",
        "abs",
        0.0,
        _w4a16_grouped_case,
    ),
    Case("gemm_i16", "GEMM (INT16)", "npu_golden.gemm.gemm_i16", "abs", 0.0, _gemm_i16_case),
    Case(
        "gemm_fp16", "GEMM (FP16)", "npu_golden.gemm.gemm_fp16", "rel", FP16_BOUND, _gemm_fp16_case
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
        "depthwise_conv2d_i8",
        "depthwise conv",
        "npu_golden.conv.depthwise_conv2d_i8",
        "abs",
        0.0,
        _dwconv_case,
        reduction=_dwconv_reduction,
    ),
    Case(
        "requantize_channels",
        "requantize (per channel)",
        "npu_golden.quant.requantize_channels",
        "lsb",
        0.51,
        _requantize_channels_case,
    ),
    Case(
        "softmax_i16_u16",
        "softmax (INT16 masked)",
        "npu_golden.softmax.softmax_i16_u16",
        "abs",
        1.75e-5,
        _softmax16_case,
        _row_sum(16),
        softmax.row_sum_tolerance(max(LONG_ROWS), 16),
    ),
    Case(
        "rmsnorm_i16",
        "RMSNorm (INT16)",
        "npu_golden.norm.rmsnorm_i16",
        "lsb",
        0.51,
        _rmsnorm16_case,
    ),
    Case(
        "silu_i16",
        "SiLU (INT16)",
        "npu_golden.activation.silu_i16",
        "lsb",
        SILU16_BOUND,
        _silu16_case,
    ),
    Case(
        "sigmoid_i8",
        "sigmoid",
        "npu_golden.activation.sigmoid_i8",
        "lsb",
        0.51,
        _table_case(activation.sigmoid_i8, activation.sigmoid_ref, 4, 7),
    ),
    Case(
        "tanh_i8",
        "tanh",
        "npu_golden.activation.tanh_i8",
        "lsb",
        0.51,
        _table_case(activation.tanh_i8, activation.tanh_ref, 4, 7),
    ),
    Case("rope_i16", "RoPE (INT16)", "npu_golden.rope.rope_i16", "lsb", 0.51, _rope16_case),
    Case("add_requant", "residual add", "npu_golden.eltwise.add_requant", "lsb", 0.51, _add_case),
    Case("mul_requant", "gated multiply", "npu_golden.eltwise.mul_requant", "lsb", 0.51, _mul_case),
    Case("maxpool2d_i8", "max pool", "npu_golden.pool.maxpool2d_i8", "abs", 0.0, _maxpool_case),
    Case(
        "avgpool2d_i8", "average pool", "npu_golden.pool.avgpool2d_i8", "lsb", 0.51, _avgpool_case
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
