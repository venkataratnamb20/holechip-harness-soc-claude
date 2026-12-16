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
0.0045; RMSNorm 0.5000004 LSB, LayerNorm 0.49999 LSB, GELU and SiLU 0.5 LSB
and requantisation 0.4997 LSB against 0.51; RoPE 0.5057 LSB against 0.52;
GEMM is exact, including the edge-llm-m2 group-scaled W4A8 product (REQ-NUM-002)
and the pilot's 24-bit W4A8 product (REQ-NUM-008). RoPE vectors use the Llama 3.2 3B
head (128 wide, base 500000, 4096 positions). A run whose measured error exceeds a
bound exits 1.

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

from npu_golden import activation, gemm, norm, quant, rope, softmax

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


def _w4a8_case(rng: random.Random, _index: int) -> Vector:
    """INT8 activations x packed INT4 weights."""
    m, k, n = rng.randint(1, 4), rng.randint(1, 16), rng.randint(1, 4)
    a = [_i8(rng, k) for _ in range(m)]
    weights = [[rng.randint(-8, 7) for _ in range(n)] for _ in range(k)]
    packed = gemm.pack_int4([w for row in weights for w in row])
    out = gemm.gemm_w4a8(a, packed, n)
    ref = gemm.gemm_ref(a, weights)
    error = max(_worst(o, r) for o, r in zip(out, ref, strict=True))
    return {"a": a, "b_packed": packed.hex(), "n": n}, out, error


def _grouped_case(rng: random.Random, _index: int) -> Vector:
    """INT8 activations x packed INT4 weights with UINT8 scales per group of 32 (REQ-NUM-002)."""
    group, groups = 32, rng.randint(1, 3)
    m, k, n = rng.randint(1, 2), 32 * groups, rng.randint(1, 4)
    a = [_i8(rng, k) for _ in range(m)]
    weights = [[rng.randint(-8, 7) for _ in range(n)] for _ in range(k)]
    scales = [[rng.randint(0, 255) for _ in range(n)] for _ in range(groups)]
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


def _norm_inputs(rng: random.Random) -> tuple[list[int], list[int], list[int]]:
    """Random x, gamma and beta of one random length."""
    n = rng.randint(1, 64)
    return _i8(rng, n), _i8(rng, n), _i8(rng, n)


def _rmsnorm_case(rng: random.Random, _index: int) -> Vector:
    """Integer RMSNorm; error in output LSBs."""
    x, gamma, _ = _norm_inputs(rng)
    out = norm.rmsnorm_i8(x, gamma)
    error = _worst(out, norm.rmsnorm_ref(x, gamma))
    inputs = {"x": x, "gamma": gamma, "gamma_frac_bits": 6, "out_frac_bits": 4, "eps": 1}
    return inputs, out, error


def _layernorm_case(rng: random.Random, _index: int) -> Vector:
    """Integer LayerNorm; error in output LSBs."""
    x, gamma, beta = _norm_inputs(rng)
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


#: Llama 3.2 3B head: 128 wide, base 500000, positions up to the 4096-token context.
_ROPE_DIM, _ROPE_POSITIONS, _ROPE_BASE = 128, 4096, 500000.0


@cache
def _rope_table() -> rope.RopeTable:
    """The RoPE table the vectors use (head_dim 128, 4096 positions, base 500000)."""
    return rope.rope_table(_ROPE_DIM, _ROPE_POSITIONS, base=_ROPE_BASE)


def _rope_case(rng: random.Random, _index: int) -> Vector:
    """Fixed-point RoPE; error in output LSBs."""
    x, pos = _i8(rng, _ROPE_DIM), rng.randint(0, _ROPE_POSITIONS - 1)
    out = rope.rope_i8(x, pos, _rope_table())
    error = _worst(out, rope.rope_ref(x, pos, base=_ROPE_BASE))
    inputs = {"x": x, "pos": pos, "head_dim": _ROPE_DIM, "base": _ROPE_BASE, "frac_bits": 14}
    return inputs, out, error


CASES: tuple[Case, ...] = (
    Case("gemm_i8", "GEMM", "npu_golden.gemm.gemm_i8", "abs", 0.0, _gemm_case),
    Case("gemm_w4a8", "GEMM", "npu_golden.gemm.gemm_w4a8", "abs", 0.0, _w4a8_case),
    Case(
        "gemm_w4a8_grouped",
        "GEMM (W4A8, group 32)",
        "npu_golden.gemm.gemm_w4a8_grouped",
        "abs",
        0.0,
        _grouped_case,
    ),
    Case(
        "gemm_w4a8_pilot",
        "GEMM (pilot W4A8, 24-bit)",
        "npu_golden.gemm.gemm_w4a8_pilot",
        "abs",
        0.0,
        _pilot_case,
    ),
    Case("requantize", "requantize", "npu_golden.quant.requantize", "lsb", 0.51, _requantize_case),
    Case("softmax_i8", "softmax", "npu_golden.softmax.softmax_i8", "abs", 0.0045, _softmax_case),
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
