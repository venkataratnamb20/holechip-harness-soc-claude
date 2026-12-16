"""Deterministic golden test vectors and the vector manifest.

``python -m npu_golden.vectors --out model/vectors`` writes one JSON-lines
file per golden function (``{"in": …, "out": …}`` per line) and
``manifest.toml`` (Phase 2 contract §5.5): for each function its operator,
dotted name, file, SHA-256, vector count, the worst error measured against the
float reference, the error bound the function promises, and the metric.
RTL, gate-level simulation and silicon tests replay these files bit for bit.

The bounds below are promises: GEMM, INT8 and INT16-activation convolution,
depthwise convolution and max pooling are exact (bound 0); table activations
are within half an output LSB by construction (bound 0.51); requantisation
and the fused pilot layer are
within half an LSB plus the multiplier encoding error (bound 0.51); softmax
measured 0.00390625 (exactly 1/256, from saturating probability one to 255)
against a bound of 0.0045. The measured worst cases on 20,000 random inputs
per function are recorded in docs/architecture-and-plan/architecture/numerics.md.
A run whose measured error exceeds a bound exits 1.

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

from npu_golden import activation, conv, gemm, quant, softmax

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
    """

    name: str
    op: str
    function: str
    metric: str
    bound: float
    build: Callable[[random.Random, int], Vector]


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
    """

    op: str
    function: str
    file: str
    sha256: str
    count: int
    max_error: float
    bound: float
    metric: str


def _i8(rng: random.Random, count: int) -> list[int]:
    """Return ``count`` random INT8 values."""
    return [rng.randint(-128, 127) for _ in range(count)]


def _worst(got: Sequence[float], ref: Sequence[float], scale: float = 1.0) -> float:
    """Return ``max |got * scale - ref|``."""
    return max(abs(g * scale - r) for g, r in zip(got, ref, strict=True))


def _gemm_case(rng: random.Random, _index: int) -> Vector:
    """INT8 x INT8 GEMM."""
    m, k, n = rng.randint(1, 4), rng.randint(1, 16), rng.randint(1, 4)
    a = [_i8(rng, k) for _ in range(m)]
    b = [_i8(rng, n) for _ in range(k)]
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


def _softmax_case(rng: random.Random, _index: int) -> Vector:
    """Integer softmax; error in probability units."""
    logits, frac_bits = _i8(rng, rng.randint(1, 32)), rng.randint(0, 7)
    out = softmax.softmax_i8(logits, frac_bits)
    error = _worst(out, softmax.softmax_ref(logits, frac_bits), 1 / 256)
    return {"logits": logits, "frac_bits": frac_bits}, out, error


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


def _conv_case(rng: random.Random, _index: int) -> Vector:
    """Standard convolution, 1 x 1 or 3 x 3, stride 1 or 2, 32-bit accumulators."""
    r = rng.choice((1, 3))
    stride, pad = rng.randint(1, 2), r // 2
    h, w, c, k = rng.randint(2, 6), rng.randint(2, 6), rng.randint(1, 8), rng.randint(1, 4)
    x, kern = _tensor(rng, h, w, c), _tensor(rng, k, r, r, c)
    out = conv.conv2d_i8(x, kern, stride=stride, pad=pad)
    error = _flat_error(out, conv.conv2d_ref(x, kern, stride=stride, pad=pad))
    return {"x": x, "w": kern, "stride": stride, "pad": pad, "acc_bits": 32}, out, error


def _conv_a16_case(rng: random.Random, _index: int) -> Vector:
    """INT16-activation convolution (two-pass INT8 in hardware), 40-bit combine."""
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
    Case("conv2d_i8", "conv2d", "npu_golden.conv.conv2d_i8", "abs", 0.0, _conv_case),
    Case(
        "conv2d_a16w8", "conv2d INT16", "npu_golden.conv.conv2d_a16w8", "abs", 0.0, _conv_a16_case
    ),
    Case(
        "depthwise_conv2d_i8",
        "depthwise conv2d",
        "npu_golden.conv.depthwise_conv2d_i8",
        "abs",
        0.0,
        _depthwise_case,
    ),
    Case("requantize", "requantize", "npu_golden.quant.requantize", "lsb", 0.51, _requantize_case),
    Case("conv_layer_i8", "conv layer", "npu_golden.conv.conv_layer_i8", "lsb", 0.51, _layer_case),
    Case("maxpool2d_i8", "max pool", "npu_golden.conv.maxpool2d_i8", "abs", 0.0, _maxpool_case),
    Case("softmax_i8", "softmax", "npu_golden.softmax.softmax_i8", "abs", 0.0045, _softmax_case),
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
