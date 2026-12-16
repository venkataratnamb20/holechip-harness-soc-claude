"""Deterministic golden test vectors and the vector manifest.

``python -m npu_golden.vectors --out model/vectors`` writes one JSON-lines
file per golden function (``{"in": …, "out": …}`` per line) and
``manifest.toml`` (Phase 2 contract §5.5): for each function its operator,
dotted name, file, SHA-256, vector count, the worst error measured against the
reference, the error bound the function promises, and the metric.
RTL, gate-level simulation and silicon tests replay these files bit for bit.

SIM-1 datapaths: the NPU's INT8 GEMM, depthwise convolution and pointwise
layer (requantisation and ReLU), and the secure subsystem's AES, AES-CCM,
SHA-256, HMAC-SHA-256, P-256 ECDH and ECDSA verification. Every function is
exact (bound 0, metric ``abs``) except requantisation and the pointwise layer,
whose INT8 output is within half an LSB of the real value plus the 2**-31
relative error of the fixed-point multiplier: measured 0.499998 LSB
(requantize, 50,000 inputs) and 0.499989 LSB (pointwise layer, 20,000
inputs) on 2026-12-16 against a bound of 0.51 LSB. Byte strings and
256-bit integers are written as hexadecimal strings. A run whose measured
error exceeds a bound exits 1.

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

from npu_golden import aes, ccm, conv, gemm, p256, quant, sha256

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
        name: File stem, for example ``aes_encrypt``.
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


def _bytes(rng: random.Random, count: int) -> bytes:
    """Return ``count`` random bytes drawn from ``rng``."""
    return bytes(rng.randrange(256) for _ in range(count))


def _worst(got: Sequence[float], ref: Sequence[float], scale: float = 1.0) -> float:
    """Return ``max |got * scale - ref|`` (0 for empty sequences)."""
    return max((abs(g * scale - r) for g, r in zip(got, ref, strict=True)), default=0.0)


def _byte_error(got: bytes, ref: bytes) -> float:
    """Largest byte difference between two equally long byte strings."""
    if len(got) != len(ref):
        return 256.0
    return _worst(list(got), list(ref))


def _gemm_case(rng: random.Random, _index: int) -> Vector:
    """INT8 x INT8 GEMM (the NPU's 16 MAC lanes)."""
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


def _depthwise_case(rng: random.Random, _index: int) -> Vector:
    """3 x 3 depthwise convolution with same padding (DS-CNN layers)."""
    h, w, c = rng.randint(1, 5), rng.randint(1, 5), rng.randint(1, 4)
    x = [[_i8(rng, c) for _ in range(w)] for _ in range(h)]
    weights = [[_i8(rng, c) for _ in range(3)] for _ in range(3)]
    out = conv.depthwise_conv_i8(x, weights)
    ref = conv.depthwise_conv_ref(x, weights)
    error = max(
        _worst(px, rp)
        for row, rrow in zip(out, ref, strict=True)
        for px, rp in zip(row, rrow, strict=True)
    )
    return {"x": x, "weights": weights}, out, error


def _pointwise_case(rng: random.Random, _index: int) -> Vector:
    """WL-15 style pointwise layer: GEMM, bias, per-channel requantise, ReLU.

    Per-channel factors are drawn so outputs land inside INT8 for most
    vectors; the error is against the real value clipped to [0, 127].
    """
    positions, cin, cout = rng.randint(1, 6), rng.randint(1, 16), rng.randint(1, 6)
    x = [_i8(rng, cin) for _ in range(positions)]
    weights = [_i8(rng, cout) for _ in range(cin)]
    bias = [rng.randint(-4096, 4096) for _ in range(cout)]
    reals = [10 ** rng.uniform(-3.5, -2.0) for _ in range(cout)]
    encoded = [quant.quantize_multiplier(r) for r in reals]
    multipliers, shifts = [m for m, _ in encoded], [s for _, s in encoded]
    out = conv.pointwise_layer_i8(x, weights, bias, multipliers, shifts)
    ref = conv.pointwise_layer_ref(x, weights, bias, reals)
    error = max(_worst(o, r) for o, r in zip(out, ref, strict=True))
    inputs = {
        "x": x,
        "weights": weights,
        "bias": bias,
        "multipliers": multipliers,
        "shifts": shifts,
        "relu": True,
    }
    return inputs, out, error


#: FIPS 197 appendix B: the first vector of each AES case.
_FIPS197_KEY = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
_FIPS197_PLAIN = bytes.fromhex("3243f6a8885a308d313198a2e0370734")


def _aes_inputs(rng: random.Random, index: int) -> tuple[bytes, bytes]:
    """Vector 0 is the FIPS 197 example; then random AES-128 and AES-256 keys."""
    if index == 0:
        return _FIPS197_KEY, _FIPS197_PLAIN
    return _bytes(rng, rng.choice((16, 32))), _bytes(rng, 16)


def _aes_encrypt_case(rng: random.Random, index: int) -> Vector:
    """AES block encryption."""
    key, block = _aes_inputs(rng, index)
    out = aes.encrypt_block(key, block)
    error = _byte_error(out, aes.encrypt_block_ref(key, block))
    return {"key": key.hex(), "block": block.hex()}, out.hex(), error


def _aes_decrypt_case(rng: random.Random, index: int) -> Vector:
    """AES block decryption."""
    key, block = _aes_inputs(rng, index)
    out = aes.decrypt_block(key, block)
    error = _byte_error(out, aes.decrypt_block_ref(key, block))
    return {"key": key.hex(), "block": block.hex()}, out.hex(), error


def _ccm_case(rng: random.Random, index: int) -> Vector:
    """Bluetooth LE style CCM: 13-byte nonce, 1-byte header, 4-byte MIC.

    Vector 0 is a full 251-byte payload, the WL-09 packet.
    """
    key, nonce, aad = _bytes(rng, 16), _bytes(rng, 13), _bytes(rng, 1)
    payload = _bytes(rng, 251 if index == 0 else rng.randint(0, 64))
    out = ccm.ccm_encrypt(key, nonce, aad, payload, 4)
    error = _byte_error(out, ccm.ccm_encrypt_ref(key, nonce, aad, payload, 4))
    inputs = {
        "key": key.hex(),
        "nonce": nonce.hex(),
        "aad": aad.hex(),
        "payload": payload.hex(),
        "tag_len": 4,
    }
    return inputs, out.hex(), error


def _sha256_case(rng: random.Random, _index: int) -> Vector:
    """SHA-256 of a random message of 0 to 200 bytes."""
    message = _bytes(rng, rng.randint(0, 200))
    out = sha256.sha256(message)
    error = _byte_error(out, sha256.sha256_ref(message))
    return {"message": message.hex()}, out.hex(), error


def _hmac_case(rng: random.Random, _index: int) -> Vector:
    """HMAC-SHA-256 with keys of 0 to 80 bytes."""
    key, message = _bytes(rng, rng.randint(0, 80)), _bytes(rng, rng.randint(0, 120))
    out = sha256.hmac_sha256(key, message)
    error = _byte_error(out, sha256.hmac_sha256_ref(key, message))
    return {"key": key.hex(), "message": message.hex()}, out.hex(), error


def _scalar(rng: random.Random) -> int:
    """A random scalar in [1, n)."""
    return rng.randrange(1, p256.N)


def _ecdh_case(rng: random.Random, _index: int) -> Vector:
    """ECDH on P-256 with random key pairs."""
    own, peer_key = _scalar(rng), _scalar(rng)
    peer = p256.public_key(peer_key)
    assert peer is not None
    out = p256.ecdh(own, peer)
    error = _byte_error(out, p256.ecdh_ref(own, peer))
    inputs = {"private": f"{own:064x}", "peer_x": f"{peer[0]:064x}", "peer_y": f"{peer[1]:064x}"}
    return inputs, out.hex(), error


def _ecdsa_case(rng: random.Random, index: int) -> Vector:
    """ECDSA P-256 verification; odd vectors carry a tampered signature."""
    private = _scalar(rng)
    public = p256.public_key(private)
    assert public is not None
    digest = sha256.sha256(_bytes(rng, 32))
    r, s = p256.ecdsa_sign(private, digest, _scalar(rng))
    if index % 2:
        digest = bytes([digest[0] ^ 1]) + digest[1:]
    out = p256.ecdsa_verify(public, digest, r, s)
    error = abs(int(out) - int(p256.ecdsa_verify_ref(public, digest, r, s)))
    inputs = {
        "public_x": f"{public[0]:064x}",
        "public_y": f"{public[1]:064x}",
        "digest": digest.hex(),
        "r": f"{r:064x}",
        "s": f"{s:064x}",
    }
    return inputs, out, float(error)


CASES: tuple[Case, ...] = (
    Case("gemm_i8", "GEMM", "npu_golden.gemm.gemm_i8", "abs", 0.0, _gemm_case),
    Case("requantize", "requantize", "npu_golden.quant.requantize", "lsb", 0.51, _requantize_case),
    Case(
        "depthwise_conv_i8",
        "depthwise convolution",
        "npu_golden.conv.depthwise_conv_i8",
        "abs",
        0.0,
        _depthwise_case,
    ),
    Case(
        "pointwise_layer_i8",
        "pointwise layer",
        "npu_golden.conv.pointwise_layer_i8",
        "lsb",
        0.51,
        _pointwise_case,
    ),
    Case(
        "aes_encrypt", "AES encrypt", "npu_golden.aes.encrypt_block", "abs", 0.0, _aes_encrypt_case
    ),
    Case(
        "aes_decrypt", "AES decrypt", "npu_golden.aes.decrypt_block", "abs", 0.0, _aes_decrypt_case
    ),
    Case("ccm_encrypt", "AES-CCM", "npu_golden.ccm.ccm_encrypt", "abs", 0.0, _ccm_case),
    Case("sha256", "SHA-256", "npu_golden.sha256.sha256", "abs", 0.0, _sha256_case),
    Case("hmac_sha256", "HMAC-SHA-256", "npu_golden.sha256.hmac_sha256", "abs", 0.0, _hmac_case),
    Case("ecdh_p256", "ECDH P-256", "npu_golden.p256.ecdh", "abs", 0.0, _ecdh_case),
    Case(
        "ecdsa_verify_p256",
        "ECDSA P-256 verify",
        "npu_golden.p256.ecdsa_verify",
        "abs",
        0.0,
        _ecdsa_case,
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
