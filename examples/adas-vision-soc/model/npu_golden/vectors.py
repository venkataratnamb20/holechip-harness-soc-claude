"""Deterministic golden test vectors and the vector manifest (AVS-1).

``python -m npu_golden.vectors --out model/vectors`` writes one JSON-lines
file per golden function (``{"in": …, "out": …}`` per line) and
``manifest.toml`` (Phase 2 contract §5.5): for each function its operator,
dotted name, file, SHA-256, vector count, the worst error measured against the
float reference, the error bound the function promises, and the metric.
RTL, gate-level simulation and silicon tests replay these files bit for bit.

The bounds below are promises, set from worst cases measured with seed 2026
(20,000 vectors per function; 2,000 for convolution and ReLU, 200 for the
pilot layer, that is 313,600 pilot outputs) with headroom: requantisation
measured 0.4999995 LSB, the pilot layer 0.4999959 LSB, SiLU 0.498977 LSB and
sigmoid 0.496979 LSB against a bound of 0.51; GEMM, convolution, max pooling,
ReLU and the SECDED decoder are exact (bound 0; for SECDED the error counts
decodes whose data or status differ from the injected fault's expectation).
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

from npu_golden import activation, conv, gemm, quant, secded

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


def _conv_case(rng: random.Random, _index: int) -> Vector:
    """Production convolution: 1 x 1 or 3 x 3, stride 1 or 2, INT32 accumulators."""
    size, stride = rng.choice((1, 3)), rng.choice((1, 2))
    h, w, c, k = rng.randint(3, 6), rng.randint(3, 6), rng.randint(1, 8), rng.randint(1, 4)
    x, kern = _tensor(rng, h, w, c), _kernel(rng, size, size, c, k)
    bias = [rng.randint(-(2**20), 2**20) for _ in range(k)]
    padding = size // 2
    out = conv.conv2d_i8(x, kern, bias, stride, padding, acc_bits=32)
    error = _worst(_flat(out), _flat(conv.conv2d_ref(x, kern, bias, stride, padding)))
    inputs = {"x": x, "w": kern, "bias": bias, "stride": stride, "padding": padding}
    return {**inputs, "acc_bits": 32}, out, error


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


def _maxpool_case(rng: random.Random, _index: int) -> Vector:
    """Exact 2 x 2, stride 2 max pooling."""
    x = _tensor(rng, 2 * rng.randint(1, 4), 2 * rng.randint(1, 4), rng.randint(1, 4))
    out = conv.maxpool2d_i8(x)
    ref = [
        [
            [
                float(max(x[2 * i + a][2 * j + b][ch] for a in (0, 1) for b in (0, 1)))
                for ch in range(len(x[0][0]))
            ]
            for j in range(len(x[0]) // 2)
        ]
        for i in range(len(x) // 2)
    ]
    return {"x": x, "size": 2, "stride": 2}, out, _worst(_flat(out), _flat(ref))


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
    Case("conv2d_i8", "convolution", "npu_golden.conv.conv2d_i8", "abs", 0.0, _conv_case),
    Case(
        "pilot_layer_i8",
        "convolution (pilot WL-12)",
        "npu_golden.conv.pilot_layer_i8",
        "lsb",
        0.51,
        _pilot_case,
    ),
    Case("maxpool2d_i8", "max pool", "npu_golden.conv.maxpool2d_i8", "abs", 0.0, _maxpool_case),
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
