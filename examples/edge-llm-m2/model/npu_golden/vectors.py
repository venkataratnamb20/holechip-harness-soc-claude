"""Deterministic golden test vectors and the vector manifest (edge-llm-m2).

``python -m npu_golden.vectors --out model/vectors`` writes one JSON-lines
file per golden function (``{"in": …, "out": …}`` per line) and
``manifest.toml`` (Phase 2 contract §5.5): for each function its operator,
dotted name, file, SHA-256, vector count, the worst error measured against the
float reference, the error bound the function promises, and the metric.
RTL, gate-level simulation and silicon tests replay these files bit for bit.

The bounds below are promises, set from worst cases measured on 20,000 to
50,000 random inputs per function with headroom: softmax 0.00390625 (exactly
1/256, from saturating probability one to 255) against 0.0045; its UINT16
variant 1.52588e-5 against 1.75e-5; the mass-preserving UINT16 variant the
SOFTMAX command computes 1.5607e-5 (1.02 LSB: two roundings of a running sum)
against 2.0e-5, also for the causal mask; RMSNorm 0.5000004 LSB, LayerNorm
0.49999 LSB, GELU and SiLU 0.5 LSB, requantisation 0.4997 LSB, the residual add
and the SwiGLU gate multiply 0.504 LSB and average pooling 0.5 LSB against
0.51; RoPE 0.5057 LSB against 0.52; the group-scale encoding 3.1 % against
3.2 % (for a 16 x spread of scales in a column); GEMM, the group-scaled and
pilot W4A8 products, convolution and max pooling are exact. A run whose
measured error exceeds a bound exits 1.

**Production sizes** (``perf/model.toml``, EDGELLMM2-AP-WORKLOAD-ANALYSIS).
Row-wise operators take their first vectors at :data:`LONG_ROWS`: the 4,096-token
context of REQ-MEM-005, the 4,034-token WL-08 context (3,906 + 128), the
3,072 and 2,048 hidden sizes of Llama 3.2 3B and 1B, and the 1,152-token mean
decode context of WL-01. GEMM takes its first vectors at :data:`LONG_K` (the
8,192-wide FFN and the 3,072-wide hidden reduction); the group-scaled W4A8
product also takes the worst-case operands at K = 8,192, where INT32 has no
headroom; convolution takes a 3 x 3 x 512 reduction (4,608 terms, YOLO11 and
ResNet50) and a depthwise 3 x 3 kernel; RoPE takes :data:`ROPE_DIMS` (128 and
64) at base 500000 over 4,096 positions. A softmax output width allows rows up
to :func:`npu_golden.softmax.max_row_length`, so the UINT8 case stops at 127
logits and the UINT16 cases carry the long rows.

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

#: Production row lengths, longest first: the 4,096-token context (REQ-MEM-005), the
#: 4,034-token WL-08 context, the 3,072 and 2,048 hidden sizes (Llama 3.2 3B and 1B)
#: and the 1,152-token mean decode context of WL-01.
LONG_ROWS: tuple[int, ...] = (4096, 4034, 3072, 2048, 1152)
#: Production GEMM reduction lengths K: the 8,192-wide FFN and the 3,072-wide hidden size.
LONG_K: tuple[int, ...] = (8192, 3072)
#: Production RoPE head dimensions: Llama 3.2 3B (128) and 1B (64); random vectors use 128.
ROPE_DIMS: tuple[int, ...] = (128, 64)
#: Production convolution: 3 x 3 over 512 input channels (YOLO11 and ResNet50), 4,608 terms.
LONG_CONV: tuple[int, int] = (512, 3)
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


#: Llama 3.2 RoPE: base 500000, positions up to the 4,096-token context (REQ-MEM-005).
_ROPE_POSITIONS, _ROPE_BASE = 4096, 500000.0


@cache
def _rope_table(head_dim: int) -> rope.RopeTable:
    """The RoPE table the vectors use for a head dimension (4,096 positions, base 500000)."""
    return rope.rope_table(head_dim, _ROPE_POSITIONS, base=_ROPE_BASE)


def _rope_case(rng: random.Random, index: int) -> Vector:
    """Fixed-point RoPE; error in output LSBs. The first vectors use each of ROPE_DIMS."""
    dim = ROPE_DIMS[index] if index < len(ROPE_DIMS) else ROPE_DIMS[0]
    x, pos = _i8(rng, dim), rng.randint(0, _ROPE_POSITIONS - 1)
    out = rope.rope_i8(x, pos, _rope_table(dim))
    error = _worst(out, rope.rope_ref(x, pos, base=_ROPE_BASE))
    inputs = {"x": x, "pos": pos, "head_dim": dim, "base": _ROPE_BASE, "frac_bits": 14}
    return inputs, out, error


def _grouped_case(rng: random.Random, index: int) -> Vector:
    """Group-scaled W4A8 product (REQ-NUM-002), groups of 32 with UINT8 scales.

    Vector 0 holds the worst-case operands at K = LONG_K[0] (every activation
    -128, every weight -8, every scale 255), the INT32 edge of the 8,192-long
    FFN reduction; the next vectors are random at each of LONG_K, then small.
    """
    group = 32
    if index <= len(LONG_K):
        m, k, n = 1, LONG_K[max(index - 1, 0)], 2
    else:
        m, k, n = rng.randint(1, 2), group * rng.randint(1, 3), rng.randint(1, 4)
    groups = k // group
    if index == 0:
        a = [[-128] * k]
        weights = [[-8] * n for _ in range(k)]
        scales = [[255] * n for _ in range(groups)]
    else:
        a = [_i8(rng, k) for _ in range(m)]
        weights = [[rng.randint(-8, 7) for _ in range(n)] for _ in range(k)]
        scales = [[rng.randint(1, 255) for _ in range(n)] for _ in range(groups)]
    packed = gemm.pack_int4([w for row in weights for w in row])
    out = gemm.gemm_w4a8_grouped(a, packed, scales, n, group=group)
    ref = gemm.gemm_grouped_ref(a, weights, scales, group)
    error = max(_worst(o, r) for o, r in zip(out, ref, strict=True))
    inputs = {"a": a, "b_packed": packed.hex(), "scales": scales, "n": n, "group": group}
    return inputs, out, error


def _pilot_case(rng: random.Random, _index: int) -> Vector:
    """The pilot tile's W4A8 product: up to 8 tokens, K and N up to 32, 24-bit accumulator."""
    m, k, n = rng.randint(1, 8), rng.randint(1, 32), rng.randint(1, 32)
    a = [_i8(rng, k) for _ in range(m)]
    weights = [[rng.randint(-8, 7) for _ in range(n)] for _ in range(k)]
    packed = gemm.pack_int4([w for row in weights for w in row])
    out = gemm.gemm_w4a8_pilot(a, packed, n)
    ref = gemm.gemm_ref(a, weights)
    error = max(_worst(o, r) for o, r in zip(out, ref, strict=True))
    return {"a": a, "b_packed": packed.hex(), "n": n, "acc_bits": 24}, out, error


def _pv_case(rng: random.Random, index: int) -> Vector:
    """Probability-value product: softmax rows at the production context, then short rows."""
    k = LONG_ROWS[index] if index < 2 else rng.randint(1, 64)
    m, n = (1, 2) if index < 2 else (rng.randint(1, 3), rng.randint(1, 4))
    p = [softmax.softmax_i8_u16_cum(_i8(rng, k), rng.randint(0, 7)) for _ in range(m)]
    v = [_i8(rng, n) for _ in range(k)]
    out = gemm.gemm_pv_u16(p, v)
    ref = gemm.gemm_ref(p, v)
    error = max(_worst(o, r) for o, r in zip(out, ref, strict=True))
    return {"p": p, "v": v}, out, error


def _scale_case(rng: random.Random, index: int) -> Vector:
    """UINT8 group-scale encoding of one output column; relative error of the decoded scales.

    Vector 0 is a K = 8,192 column (256 groups) at the full specified spread of
    GROUP_SCALE_RANGE; the others draw a spread up to it.
    """
    groups = LONG_K[0] // 32 if index == 0 else rng.randint(1, LONG_K[0] // 32)
    top = 10 ** rng.uniform(-4.0, -1.0)
    spread = float(gemm.GROUP_SCALE_RANGE) if index == 0 else rng.uniform(1.0, 16.0)
    scales = [top / spread ** rng.random() for _ in range(groups)]
    scales[0] = top
    if index == 0:
        scales[-1] = top / spread
    codes, column = gemm.encode_group_scales(scales)
    error = gemm.group_scale_error(scales, codes, column)
    return {"scales": scales}, {"codes": codes, "column_scale": column}, error


def _cum_logits(rng: random.Random, index: int) -> list[int]:
    """Logits for the mass-preserving softmax: two flat production rows, then random rows."""
    if index < 2:
        return [rng.randint(-128, 127)] * LONG_ROWS[index]
    return _i8(rng, _row_lengths(rng, index - 2, LONG_ROWS, 64))


def _cum_case(rng: random.Random, index: int) -> Vector:
    """Mass-preserving UINT16 softmax (the SOFTMAX command); error in probability units."""
    logits, frac_bits = _cum_logits(rng, index), rng.randint(0, 7)
    out = softmax.softmax_i8_u16_cum(logits, frac_bits)
    error = _worst(out, softmax.softmax_ref(logits, frac_bits), 2.0**-16)
    return {"logits": logits, "frac_bits": frac_bits, "lanes": softmax.SOFTMAX_LANES}, out, error


def _causal_case(rng: random.Random, index: int) -> Vector:
    """Causal mask: the last two query rows of a production context, then small blocks."""
    if index < 2:
        keys = LONG_ROWS[index]
        rows = 2
        offset = keys - rows
    else:
        keys = rng.randint(1, 48)
        rows = rng.randint(1, min(4, keys))
        offset = rng.randint(0, keys - rows)
    scores, frac_bits = [_i8(rng, keys) for _ in range(rows)], rng.randint(0, 7)
    out = softmax.softmax_causal_u16(scores, frac_bits, offset)
    ref = softmax.softmax_causal_ref(scores, frac_bits, offset)
    error = max(_worst(o, r, 2.0**-16) for o, r in zip(out, ref, strict=True))
    inputs = {"scores": scores, "frac_bits": frac_bits, "offset": offset}
    return inputs, out, error


def _causal_row_sum(out: Any) -> float:
    """Worst row-sum error of a block of masked probability rows."""
    return max(softmax.row_sum_error(row, 16) for row in out)


def _conv_case(rng: random.Random, index: int) -> Vector:
    """INT8 convolution: the production 3 x 3 x 512 reduction, a depthwise kernel, then small."""
    if index == 0:
        cin, h, wd, cout, k, stride, pad, groups = LONG_CONV[0], 3, 3, 2, LONG_CONV[1], 1, 0, 1
    elif index == 1:
        cin, h, wd, cout, k, stride, pad, groups = 8, 6, 6, 8, 3, 2, 1, 8
    else:
        groups = rng.choice((1, 1, 2))
        cin, cout = groups * rng.randint(1, 4), groups * rng.randint(1, 3)
        k = rng.choice((1, 3))
        stride, pad = rng.randint(1, 2), rng.randint(0, k // 2)
        h, wd = rng.randint(k, 6), rng.randint(k, 6)
    x = [[_i8(rng, wd) for _ in range(h)] for _ in range(cin)]
    w = [[[_i8(rng, k) for _ in range(k)] for _ in range(cin // groups)] for _ in range(cout)]
    out = conv.conv2d_i8(x, w, stride, pad, groups)
    ref = conv.conv2d_ref(x, w, stride, pad, groups)
    error = max(
        _worst(ro, rr)
        for po, pr in zip(out, ref, strict=True)
        for ro, rr in zip(po, pr, strict=True)
    )
    inputs = {"x": x, "w": w, "stride": stride, "padding": pad, "groups": groups}
    return inputs, out, error


def _conv_reduction(inputs: dict[str, Any]) -> int:
    """Cin / groups x kh x kw of one convolution vector."""
    return conv.conv_reduction(inputs["x"], inputs["w"], inputs["groups"])


def _ewadd_case(rng: random.Random, index: int) -> Vector:
    """Residual add with requantisation; vector 0 is a 3,072-wide hidden row. Error in LSBs."""
    n = LONG_ROWS[2] if index == 0 else rng.randint(1, 64)
    a, b = _i8(rng, n), _i8(rng, n)
    real_a, real_b = rng.uniform(0.25, 1.9), rng.uniform(0.25, 1.9)
    mult_a, mult_b = eltwise.ewadd_multipliers(real_a, real_b)
    out = eltwise.ewadd_i8(a, b, mult_a, mult_b)
    error = _worst(out, eltwise.ewadd_ref(a, b, real_a, real_b))
    inputs = {
        "a": a,
        "b": b,
        "mult_a": mult_a,
        "mult_b": mult_b,
        "shift": eltwise.EWADD_SHIFT,
        "real_a": real_a,
        "real_b": real_b,
    }
    return inputs, out, error


def _swiglu_case(rng: random.Random, index: int) -> Vector:
    """SwiGLU gate multiply; vector 0 is an 8,192-wide FFN row. Error in LSBs."""
    n = LONG_K[0] if index == 0 else rng.randint(1, 64)
    gate, up = _i8(rng, n), _i8(rng, n)
    real = 2 ** rng.uniform(-9.0, -5.0)
    multiplier, shift = quant.quantize_multiplier(real)
    out = eltwise.swiglu_i8(gate, up, multiplier, shift)
    error = _worst(out, eltwise.swiglu_ref(gate, up, real))
    inputs = {
        "gate": gate,
        "up": up,
        "multiplier": multiplier,
        "shift": shift,
        "real": real,
        "gate_frac_bits": 5,
    }
    return inputs, out, error


#: Pooling windows of the vision models: ResNet50's global 7 x 7 average, YOLO11's
#: SPPF 5 x 5 with padding 2, ResNet50's 3 x 3 stride-2 stem pool.
_POOL_SHAPES = ((4, 7, 7, 1, 0), (2, 8, 5, 1, 2), (2, 8, 3, 2, 1))


def _pool_inputs(rng: random.Random, index: int) -> tuple[list, int, int, int]:
    """``(x, kernel, stride, padding)``: the production windows first, then random ones."""
    if index < len(_POOL_SHAPES):
        c, h, k, stride, pad = _POOL_SHAPES[index]
    else:
        k = rng.randint(1, 4)
        c, h, stride, pad = (
            rng.randint(1, 3),
            rng.randint(k, 7),
            rng.randint(1, 2),
            rng.randint(0, k - 1),
        )
    return [[_i8(rng, h) for _ in range(h)] for _ in range(c)], k, stride, pad


def _max_ref(x: list, k: int, stride: int, pad: int) -> list:
    """Max pooling by explicit clipped index ranges (independent of the golden function)."""
    h = len(x[0])
    size = (h + 2 * pad - k) // stride + 1
    return [
        [
            [
                max(
                    plane[i][j]
                    for i in range(max(0, oi * stride - pad), min(h, oi * stride - pad + k))
                    for j in range(max(0, oj * stride - pad), min(h, oj * stride - pad + k))
                )
                for oj in range(size)
            ]
            for oi in range(size)
        ]
        for plane in x
    ]


def _pool_case(max_mode: bool) -> Callable[[random.Random, int], Vector]:
    """Build a max or average pooling case; error in LSBs."""

    def build(rng: random.Random, index: int) -> Vector:
        x, k, stride, pad = _pool_inputs(rng, index)
        if max_mode:
            out, ref = pool.maxpool2d_i8(x, k, stride, pad), _max_ref(x, k, stride, pad)
        else:
            out, ref = pool.avgpool2d_i8(x, k, stride, pad), pool.avgpool2d_ref(x, k, stride, pad)
        error = max(
            _worst(ro, rr)
            for po, pr in zip(out, ref, strict=True)
            for ro, rr in zip(po, pr, strict=True)
        )
        return {"x": x, "kernel": k, "stride": stride, "padding": pad}, out, error

    return build


CASES: tuple[Case, ...] = (
    Case("gemm_i8", "GEMM", "npu_golden.gemm.gemm_i8", "abs", 0.0, _gemm_case),
    Case("gemm_w4a8", "GEMM", "npu_golden.gemm.gemm_w4a8", "abs", 0.0, _w4a8_case),
    Case(
        "gemm_w4a8_grouped",
        "GEMM (W4A8 group 32)",
        "npu_golden.gemm.gemm_w4a8_grouped",
        "abs",
        0.0,
        _grouped_case,
    ),
    Case(
        "gemm_w4a8_pilot",
        "GEMM (pilot W4A8 24-bit)",
        "npu_golden.gemm.gemm_w4a8_pilot",
        "abs",
        0.0,
        _pilot_case,
    ),
    Case(
        "gemm_pv_u16",
        "GEMM (probability x value)",
        "npu_golden.gemm.gemm_pv_u16",
        "abs",
        0.0,
        _pv_case,
    ),
    Case(
        "group_scale_u8",
        "group-scale encoding",
        "npu_golden.gemm.encode_group_scales",
        "rel",
        0.032,
        _scale_case,
    ),
    Case(
        "conv2d_i8",
        "CONV",
        "npu_golden.conv.conv2d_i8",
        "abs",
        0.0,
        _conv_case,
        reduction=_conv_reduction,
    ),
    Case("requantize", "requantize", "npu_golden.quant.requantize", "lsb", 0.51, _requantize_case),
    Case(
        "softmax_i8",
        "softmax (short rows)",
        "npu_golden.softmax.softmax_i8",
        "abs",
        0.0045,
        _softmax_builder(softmax.softmax_i8, 8, _NARROW, 32),
        _row_sum(8),
        softmax.row_sum_tolerance(softmax.max_row_length(8), 8),
    ),
    Case(
        "softmax_i8_u16",
        "softmax (long rows, per-element rounding)",
        "npu_golden.softmax.softmax_i8_u16",
        "abs",
        1.75e-5,
        _softmax_builder(softmax.softmax_i8_u16, 16, LONG_ROWS, 64),
        _row_sum(16),
        softmax.row_sum_tolerance(max(LONG_ROWS), 16),
    ),
    Case(
        "softmax_i8_u16_cum",
        "softmax",
        "npu_golden.softmax.softmax_i8_u16_cum",
        "abs",
        2.0e-5,
        _cum_case,
        _row_sum(16),
        softmax.cumulative_sum_tolerance(max(LONG_ROWS)),
    ),
    Case(
        "softmax_causal_u16",
        "softmax (causal mask)",
        "npu_golden.softmax.softmax_causal_u16",
        "abs",
        2.0e-5,
        _causal_case,
        _causal_row_sum,
        softmax.cumulative_sum_tolerance(max(LONG_ROWS)),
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
    Case("swiglu_i8", "SwiGLU gate", "npu_golden.eltwise.swiglu_i8", "lsb", 0.51, _swiglu_case),
    Case("ewadd_i8", "EWADD", "npu_golden.eltwise.ewadd_i8", "lsb", 0.51, _ewadd_case),
    Case("maxpool2d_i8", "max pool", "npu_golden.pool.maxpool2d_i8", "abs", 0.0, _pool_case(True)),
    Case(
        "avgpool2d_i8",
        "average pool",
        "npu_golden.pool.avgpool2d_i8",
        "lsb",
        0.51,
        _pool_case(False),
    ),
    Case("rope_i8", "RoPE", "npu_golden.rope.rope_i8", "lsb", 0.52, _rope_case),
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
