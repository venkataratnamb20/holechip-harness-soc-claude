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

from npu_golden import activation, gemm, norm, quant, rope, softmax

#: Production row lengths: the longest sequence (softmax) and hidden size (norm)
#: the requirements name, longest first. Replace them with the project's own.
LONG_ROWS: tuple[int, ...] = (4096, 2048, 1152)
#: Production GEMM reduction lengths K: the largest of hidden and ffn the
#: workloads name, longest first. Replace them with the project's own.
LONG_K: tuple[int, ...] = (8192, 2048)
#: Production RoPE head dimensions (even), largest first; the random vectors
#: use the last one.
ROPE_DIMS: tuple[int, ...] = (128, 64)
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


CASES: tuple[Case, ...] = (
    Case("gemm_i8", "GEMM", "npu_golden.gemm.gemm_i8", "abs", 0.0, _gemm_case),
    Case("gemm_w4a8", "GEMM", "npu_golden.gemm.gemm_w4a8", "abs", 0.0, _w4a8_case),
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
