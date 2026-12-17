"""Deterministic golden test vectors and the vector manifest (AVS-1).

``python -m npu_golden.vectors --out model/vectors`` writes one JSON-lines
file per golden function (``{"in": …, "out": …}`` per line) and
``manifest.toml`` (Phase 2 contract §5.5): for each function its operator,
dotted name, file, SHA-256, vector count, the worst error measured against the
float reference, the error bound the function promises, the metric and, for a
convolution, the longest reduction its vectors compute.
RTL, gate-level simulation and silicon tests replay these files bit for bit.

**Production sizes.** The first vectors of each case use the production
shapes of ``perf/model.toml`` and the layer tables of
``perf/mapping/ws_mapping.py``: GEMM reduces over :data:`LONG_K` (the lane
head's 2,048 and 1,800, ResNet50-v1.5's 2,048), the convolution over
:data:`CONV_SHAPES` (3 x 3 x 512 = 4,608 terms with every operand at -128, the
worst case of the INT32 accumulator; 3 x 3 x 256; 1 x 1 x 2048; the Focus stem
as a 6 x 6 / 2 / 2 convolution; ResNet's 7 x 7 / 2 / 3 stem), max pooling over
:data:`POOL_SHAPES` (ResNet's padded 3 x 3 / 2 / 1, YOLOX's SPP 5, 9 and 13
at stride 1, the sign CNN's 2 x 2 / 2), average pooling over ResNet50-v1.5's
global 7 x 7 window, arg-max over the lane head's 72 rows of 201 cells and
the sign classifier's 43 classes. The rest are random small shapes.

**Reductions.** A case whose dot products run over several input axes (a
convolution reduces over Cin x kh x kw terms) has a ``reduction(inputs)``
function; the manifest records the largest value over its vectors as
``reduction``, which ``npu-perf golden`` compares with the production
reduction ``perf/model.toml`` states (no single list length shows it).

The bounds are promises, set from worst cases measured with seed 2026 on
20,000 vectors per rounding function (2,000 for average pooling, 200 for the
pilot layer) with headroom: requantisation 0.4999995 LSB, the pilot layer
0.4999959, SiLU 0.498977, sigmoid 0.496979, the residual add 0.502309,
concatenation 0.4999983 and average pooling 0.4999842 against bounds of 0.51.
The residual add's derivation agrees: half an LSB of rounding plus the
rounding of its two 16-bit multipliers, at most (128 + 128) x 2**-16 = 0.0039
LSB when the larger ratio is below 2. GEMM, convolution, max pooling, ReLU,
arg-max, upsampling and the SECDED decoder are exact (bound 0; for SECDED the
error counts decodes whose data or status differ from the injected fault's
expectation). A run whose measured error exceeds a bound exits 1.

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

from npu_golden import activation, conv, elementwise, gemm, quant, secded

#: Production GEMM reduction lengths K, longest first: the lane head's
#: Linear(2048, 14472) and ResNet50-v1.5's classifier, then Linear(1800, 2048).
LONG_K: tuple[int, ...] = (2048, 1800)
#: Production convolution shapes, longest reduction first:
#: (kernel, input channels, stride, padding, input height and width).
CONV_SHAPES: tuple[tuple[int, int, int, int, int], ...] = (
    (3, 512, 1, 0, 3),
    (3, 256, 1, 0, 3),
    (1, 2048, 1, 0, 1),
    (6, 3, 2, 2, 8),
    (7, 3, 2, 3, 9),
)
#: Production max-pool windows: (size, stride, padding, input height and width, channels).
POOL_SHAPES: tuple[tuple[int, int, int, int, int], ...] = (
    (3, 2, 1, 9, 4),
    (5, 1, 2, 20, 2),
    (9, 1, 4, 20, 2),
    (13, 1, 6, 20, 2),
    (2, 2, 0, 8, 4),
)
#: Production arg-max shapes (rows, columns): the lane head and the sign classifier.
ARGMAX_SHAPES: tuple[tuple[int, int], ...] = ((72, 201), (1, 43))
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
        name: File stem, for example ``silu_i8``.
        op: Operator name used in the numerics table.
        function: Dotted name of the golden function.
        metric: ``abs``, ``rel``, ``lsb`` or ``ulp``.
        bound: Error bound the function promises in that metric.
        build: ``(rng, index) -> (inputs, output, error)`` for one vector.
        reduction: ``inputs -> `` the length of the longest dot product one
            vector computes (Cin x kh x kw for a convolution), else None.
    """

    name: str
    op: str
    function: str
    metric: str
    bound: float
    build: Callable[[random.Random, int], Vector]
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
    """INT8 x INT8 GEMM; vector 0 is the worst case (every operand -128)."""
    m, k, n = _gemm_shape(rng, index)
    if index == 0:
        a, b = [[-128] * k for _ in range(m)], [[-128] * n for _ in range(k)]
    else:
        a, b = [_i8(rng, k) for _ in range(m)], [_i8(rng, n) for _ in range(k)]
    out = gemm.gemm_i8(a, b)
    ref = gemm.gemm_ref(a, b)
    error = max(_worst(o, r) for o, r in zip(out, ref, strict=True))
    return {"a": a, "b": b}, out, error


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


def _activation_case(
    lut: Callable[..., list[int]], ref: Callable[..., list[float]], **fmt: int
) -> Callable[[random.Random, int], Vector]:
    """Build a table-lookup case; vector 0 covers every INT8 input."""

    def build(rng: random.Random, index: int) -> Vector:
        x = list(range(-128, 128)) if index == 0 else _i8(rng, 16)
        out = lut(x, **fmt)
        error = _worst(out, ref(x, **fmt))
        return {"x": x, **fmt}, out, error

    return build


def _relu_case(rng: random.Random, index: int) -> Vector:
    """Exact ReLU; vector 0 covers every INT8 input."""
    x = list(range(-128, 128)) if index == 0 else _i8(rng, 16)
    out = activation.relu_i8(x)
    error = _worst(out, [max(0.0, float(v)) for v in x])
    return {"x": x}, out, error


def _tensor(rng: random.Random, h: int, w: int, c: int) -> list[list[list[int]]]:
    """A random H x W x C INT8 tensor."""
    return [[_i8(rng, c) for _ in range(w)] for _ in range(h)]


def _kernel(rng: random.Random, kh: int, kw: int, c: int, k: int) -> list:
    """A random KH x KW x C x K INT8 kernel."""
    return [[[_i8(rng, k) for _ in range(c)] for _ in range(kw)] for _ in range(kh)]


def _flat(t: Any) -> list[float]:
    """Flatten an H x W x C tensor."""
    return [float(v) for row in t for px in row for v in px]


def _conv_reduction(inputs: dict[str, Any]) -> int:
    """Cin x kh x kw of a convolution vector."""
    return len(inputs["x"][0][0]) * len(inputs["w"]) * len(inputs["w"][0])


def _conv_case(rng: random.Random, index: int) -> Vector:
    """Convolution with INT32 accumulators; the first vectors are :data:`CONV_SHAPES`.

    Vector 0 is the 3 x 3 x 512 worst case: every input and weight is -128,
    so each of its 4,608 products is +16,384 and the sum reaches 75,497,472
    plus the bias.
    """
    if index < len(CONV_SHAPES):
        size, c, stride, padding, hw = CONV_SHAPES[index]
        k = 2
        if index == 0:
            x = [[[-128] * c for _ in range(hw)] for _ in range(hw)]
            kern = [[[[-128] * k for _ in range(c)] for _ in range(size)] for _ in range(size)]
        else:
            x, kern = _tensor(rng, hw, hw, c), _kernel(rng, size, size, c, k)
    else:
        size, stride = rng.choice((1, 3)), rng.choice((1, 2))
        h, w, c, k = rng.randint(3, 6), rng.randint(3, 6), rng.randint(1, 8), rng.randint(1, 4)
        x, kern = _tensor(rng, h, w, c), _kernel(rng, size, size, c, k)
        padding = size // 2
    pad_value = rng.choice((0, -128)) if index >= len(CONV_SHAPES) else 0
    bias = [rng.randint(-(2**20), 2**20) for _ in range(k)]
    out = conv.conv2d_i8(x, kern, bias, stride, padding, acc_bits=32, pad_value=pad_value)
    ref = conv.conv2d_ref(_pad(x, padding, pad_value), kern, bias, stride, 0)
    error = _worst(_flat(out), _flat(ref))
    inputs = {"x": x, "w": kern, "bias": bias, "stride": stride, "padding": padding}
    return {**inputs, "acc_bits": 32, "pad_value": pad_value}, out, error


def _pad(x: Any, padding: int, value: int) -> list[list[list[int]]]:
    """Surround an H x W x C tensor with ``padding`` rows and columns of ``value``."""
    c = len(x[0][0])
    width = len(x[0]) + 2 * padding
    edge = [[value] * c for _ in range(width)]
    side = [[value] * c] * padding
    rows = [side + [list(px) for px in row] + side for row in x]
    return [edge] * padding + rows + [edge] * padding


def _pilot_case(rng: random.Random, _index: int) -> Vector:
    """WL-12 pilot layer; error in output LSBs against real rescaling and ReLU."""
    x, kern = _tensor(rng, 16, 16, 3), _kernel(rng, 3, 3, 3, 8)
    bias = [rng.randint(-5000, 5000) for _ in range(8)]
    real = 10 ** rng.uniform(-3.5, -2.0)
    multiplier, shift = quant.quantize_multiplier(real)
    out = conv.pilot_layer_i8(x, kern, bias, multiplier, shift)
    acc = conv.conv2d_ref(x, kern, bias)
    ref = [min(max(v * real, 0.0), 127.0) for v in _flat(acc)]
    error = _worst(_flat(out), ref)
    inputs = {"x": x, "w": kern, "bias": bias, "multiplier": multiplier, "shift": shift}
    return {**inputs, "real": real}, out, error


def _maxpool_case(rng: random.Random, index: int) -> Vector:
    """Exact max pooling with padding; the first vectors are :data:`POOL_SHAPES`."""
    if index < len(POOL_SHAPES):
        size, stride, padding, hw, c = POOL_SHAPES[index]
        x = _tensor(rng, hw, hw, c)
    else:
        size = rng.choice((2, 3, 5))
        stride, padding = rng.choice((1, 2)), rng.randint(0, size // 2)
        x = _tensor(rng, rng.randint(size, 8), rng.randint(size, 8), rng.randint(1, 4))
    out = conv.maxpool2d_i8(x, size, stride, padding)
    error = _worst(_flat(out), _flat(conv.maxpool2d_ref(x, size, stride, padding)))
    return {"x": x, "size": size, "stride": stride, "padding": padding}, out, error


def _avgpool_case(rng: random.Random, index: int) -> Vector:
    """Average pooling; vector 0 is ResNet50-v1.5's global 7 x 7 pool."""
    if index == 0:
        size, stride, x = 7, 7, _tensor(rng, 7, 7, 64)
    else:
        size = rng.choice((2, 3))
        stride = rng.choice((1, size))
        x = _tensor(rng, rng.randint(size, 6), rng.randint(size, 6), rng.randint(1, 4))
    ratio = rng.uniform(0.25, 2.0)
    multiplier, shift = quant.quantize_multiplier(ratio / (size * size))
    out = conv.avgpool2d_i8(x, size, stride, multiplier, shift)
    error = _worst(_flat(out), _flat(conv.avgpool2d_ref(x, size, stride, ratio)))
    inputs = {"x": x, "size": size, "stride": stride, "multiplier": multiplier, "shift": shift}
    return {**inputs, "ratio": ratio}, out, error


def _add_case(rng: random.Random, index: int) -> Vector:
    """Residual add; vector 0 pairs the INT8 extremes at unit ratios (saturation)."""
    if index == 0:
        edges = (-128, -1, 0, 1, 127)
        a = [p for p in edges for _ in edges]
        b = [q for _ in edges for q in edges]
        ratio_a = ratio_b = 1.0
    else:
        a, b = _i8(rng, 64), _i8(rng, 64)
        ratio_a, ratio_b = rng.uniform(0.25, 2.0), rng.uniform(0.25, 2.0)
    ma, mb, shift = elementwise.add_multipliers(ratio_a, ratio_b)
    out = elementwise.add_i8(a, b, ma, mb, shift)
    error = _worst(out, elementwise.add_ref(a, b, ratio_a, ratio_b))
    inputs = {"a": a, "b": b, "multiplier_a": ma, "multiplier_b": mb, "shift": shift}
    return {**inputs, "ratio_a": ratio_a, "ratio_b": ratio_b}, out, error


def _concat_case(rng: random.Random, index: int) -> Vector:
    """Requantising concatenation; vector 0 passes both inputs through at ratio 1."""
    h, w = rng.randint(1, 4), rng.randint(1, 4)
    a, b = _tensor(rng, h, w, rng.randint(1, 8)), _tensor(rng, h, w, rng.randint(1, 8))
    ratio_a, ratio_b = 1.0, 1.0
    if index:
        ratio_a, ratio_b = rng.uniform(0.25, 2.0), rng.uniform(0.25, 2.0)
    ma, sa = quant.quantize_multiplier(ratio_a)
    mb, sb = quant.quantize_multiplier(ratio_b)
    out = elementwise.concat_i8(a, b, ma, sa, mb, sb)
    ref = [
        [
            [min(max(v * ratio_a, -128.0), 127.0) for v in pa]
            + [min(max(v * ratio_b, -128.0), 127.0) for v in pb]
            for pa, pb in zip(ra, rb, strict=True)
        ]
        for ra, rb in zip(a, b, strict=True)
    ]
    inputs = {"a": a, "b": b, "multiplier_a": ma, "shift_a": sa, "multiplier_b": mb, "shift_b": sb}
    return {**inputs, "ratio_a": ratio_a, "ratio_b": ratio_b}, out, _worst(_flat(out), _flat(ref))


def _argmax_case(rng: random.Random, index: int) -> Vector:
    """Arg-max per row; the first vectors are :data:`ARGMAX_SHAPES`, the next has ties."""
    if index < len(ARGMAX_SHAPES):
        rows, cols = ARGMAX_SHAPES[index]
        x = [_i8(rng, cols) for _ in range(rows)]
    elif index == len(ARGMAX_SHAPES):
        x = [[5, 7, 7, -3], [-128, -128, -128, -128], [127, 0, 127, 127]]
    else:
        cols = rng.randint(1, 32)
        x = [_i8(rng, cols) for _ in range(rng.randint(1, 4))]
    out = elementwise.argmax_i8(x)
    ref = [float(row.index(max(row))) for row in x]
    return {"x": x}, out, _worst(out, ref)


def _resize_case(rng: random.Random, index: int) -> Vector:
    """Nearest upsampling; vector 0 is YOLOX's 2x step at 20 x 20 (4 channels)."""
    if index == 0:
        factor, x = 2, _tensor(rng, 20, 20, 4)
    else:
        factor = rng.choice((2, 4))
        x = _tensor(rng, rng.randint(1, 5), rng.randint(1, 5), rng.randint(1, 4))
    out = elementwise.resize_nearest_i8(x, factor)
    h, w = len(x), len(x[0])
    ref = [[x[i // factor][j // factor] for j in range(w * factor)] for i in range(h * factor)]
    return {"x": x, "factor": factor}, out, _worst(_flat(out), _flat(ref))


def _secded_case(rng: random.Random, index: int) -> Vector:
    """SECDED decode of a codeword with 0, 1 or 2 injected bit flips."""
    data = rng.getrandbits(64)
    flips = rng.sample(range(72), index % 3)
    code = secded.encode(data)
    for bit in flips:
        code ^= 1 << bit
    got, status = secded.decode(code)
    expected = (secded.OK, secded.CORRECTED, secded.UNCORRECTABLE)[len(flips)]
    wrong = status != expected or (len(flips) < 2 and got != data)
    inputs = {"data": data, "flips": sorted(flips), "code": code}
    return inputs, {"data": got, "status": status}, float(wrong)


CASES: tuple[Case, ...] = (
    Case("gemm_i8", "GEMM", "npu_golden.gemm.gemm_i8", "abs", 0.0, _gemm_case),
    Case("requantize", "requantize", "npu_golden.quant.requantize", "lsb", 0.51, _requantize_case),
    Case(
        "conv2d_i8",
        "convolution",
        "npu_golden.conv.conv2d_i8",
        "abs",
        0.0,
        _conv_case,
        _conv_reduction,
    ),
    Case(
        "pilot_layer_i8",
        "convolution (pilot WL-12)",
        "npu_golden.conv.pilot_layer_i8",
        "lsb",
        0.51,
        _pilot_case,
        _conv_reduction,
    ),
    Case("maxpool2d_i8", "max pool", "npu_golden.conv.maxpool2d_i8", "abs", 0.0, _maxpool_case),
    Case(
        "avgpool2d_i8", "average pool", "npu_golden.conv.avgpool2d_i8", "lsb", 0.51, _avgpool_case
    ),
    Case("add_i8", "residual add", "npu_golden.elementwise.add_i8", "lsb", 0.51, _add_case),
    Case(
        "concat_i8",
        "concatenation",
        "npu_golden.elementwise.concat_i8",
        "lsb",
        0.51,
        _concat_case,
    ),
    Case("argmax_i8", "arg-max", "npu_golden.elementwise.argmax_i8", "abs", 0.0, _argmax_case),
    Case(
        "resize_nearest_i8",
        "nearest upsample",
        "npu_golden.elementwise.resize_nearest_i8",
        "abs",
        0.0,
        _resize_case,
    ),
    Case("relu_i8", "ReLU", "npu_golden.activation.relu_i8", "abs", 0.0, _relu_case),
    Case(
        "silu_i8",
        "SiLU",
        "npu_golden.activation.silu_i8",
        "lsb",
        0.51,
        _activation_case(activation.silu_i8, activation.silu_ref, in_frac_bits=5, out_frac_bits=5),
    ),
    Case(
        "sigmoid_u8",
        "sigmoid",
        "npu_golden.activation.sigmoid_u8",
        "lsb",
        0.51,
        _activation_case(activation.sigmoid_u8, activation.sigmoid_ref, in_frac_bits=4),
    ),
    Case("secded_decode", "SECDED (72,64)", "npu_golden.secded.decode", "abs", 0.0, _secded_case),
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
    print(f"wrote {Path(args.out) / MANIFEST}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
