"""Deterministic golden test vectors and the vector manifest.

``python -m npu_golden.vectors --out model/vectors`` writes one JSON-lines
file per golden function (``{"in": …, "out": …}`` per line) and
``manifest.toml`` (Phase 2 contract §5.5): for each function its operator,
dotted name, file, SHA-256, vector count, the worst error measured against the
reference, the error bound the function promises, the metric and, for a
convolution, the longest reduction its vectors compute. RTL, gate-level
simulation and silicon tests replay these files bit for bit.

SIM-1 datapaths: the NPU (GEMM, convolution, depthwise and pointwise layers,
requantisation, average pooling, keyword detection), the always-on audio
front end (PDM decimation, MFCC), and the secure subsystem (AES and its CBC,
CTR, GCM and CCM modes, SHA-256, HMAC-SHA-256, P-256 ECDH and ECDSA, the TRNG
health tests). Every crypto, integer-convolution and decision function is
exact (bound 0). The bounds of the others are promises:

* ``requantize``: TFLM's two roundings give at most ``0.5 + 2**-(s - 30)``
  output LSBs (:func:`npu_golden.quant.requantize_error_bound`), 0.75 for the
  smallest right shift; bound 0.76 LSB.
* ``pointwise_layer_i8``: per-channel factors of 10**-3.5 to 10**-2 (right
  shifts of 6 or more) give at most 0.5078 LSB; bound 0.51 LSB.
* ``pdm_decimate``: the rounding after the CIC (0.5 LSB through FIR taps
  summing to 1.1) and after the FIR (0.5), both doubled by the DC blocker, plus
  its state and output rounding, bound the error by 3.1 LSB; bound 3.2 LSB.
* ``mfcc_frame``: measured against TensorFlow's floating-point MFCC from the
  same INT16 frames (levels from -70 dBFS to full scale, and silence); bound
  in MFCC units (``abs``), set from the measurement with headroom.

**Production sizes** (template version 4). The first vectors of each case use
the shapes ``perf/model.toml`` states: GEMM reductions :data:`LONG_K` (WL-04's
640-input layer, the 128-wide layers), the WL-01 first convolution (49 x 10 x 1
input, 10 x 4 x 64 filters, stride 2, reduction 40), the 25 x 5 x 64 depthwise
and pointwise layers (reductions 9 and 64; WL-15 is the pointwise layer), the
25 x 5 x 64 average pool, a 30 ms frame, a 251-byte packet. Convolution cases
state ``reduction(inputs)`` (Cin x kh x kw, kh x kw for depthwise) and the
manifest records the largest. Crypto cases start with the NIST known answers.

Vectors are seeded per function (``random.Random(f"{seed}:{name}")``), so
adding a function never changes the others' files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from npu_golden import aes, afe, ccm, conv, gemm, kws, modes, p256, quant, sha256, trng

#: Production GEMM reduction lengths K, longest first: WL-04's 640-input
#: layer and its 128-wide layers (``perf/model.toml`` dims ``gemm``).
LONG_K: tuple[int, ...] = (640, 128)
#: WL-01's first convolution: input height x width x Cin, kernel, stride.
FIRST_CONV = ((49, 10, 1), (10, 4, 64), (2, 2))
#: WL-01 activation map after the first layer: positions 25 x 5, 64 channels.
DSCNN_MAP = (25, 5, 64)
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
        row_sum: ``output -> |sum - 1|`` for an output row of probabilities,
            else None (SIM-1 has no probability output).
        sum_tolerance: The row-sum error the function promises (with ``row_sum``).
        reduction: ``inputs -> `` the length of the longest dot product one
            vector computes (Cin x kh x kw for a convolution), else None.
        production: How many leading vectors are production-size or known
            answers (``small`` generation skips them).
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
    production: int = 0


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


def _bytes(rng: random.Random, count: int) -> bytes:
    """Return ``count`` random bytes drawn from ``rng``."""
    return bytes(rng.randrange(256) for _ in range(count))


def _worst(got: Sequence[float], ref: Sequence[float], scale: float = 1.0) -> float:
    """Return ``max |got * scale - ref|`` (0 for empty sequences)."""
    return max((abs(g * scale - r) for g, r in zip(got, ref, strict=True)), default=0.0)


def _byte_error(got: bytes | None, ref: bytes | None) -> float:
    """Largest byte difference between two equally long byte strings (256 on a mismatch)."""
    if got is None or ref is None:
        return 0.0 if got is ref else 256.0
    if len(got) != len(ref):
        return 256.0
    return _worst(list(got), list(ref))


def _tensor(rng: random.Random, h: int, w: int, c: int) -> list[list[list[int]]]:
    """A random INT8 height x width x channels tensor."""
    return [[_i8(rng, c) for _ in range(w)] for _ in range(h)]


def _map_error(out: Sequence[Sequence[Sequence[int]]], ref: Sequence[Any]) -> float:
    """Largest difference between two height x width x channels maps."""
    return max(
        _worst(px, rp)
        for row, rrow in zip(out, ref, strict=True)
        for px, rp in zip(row, rrow, strict=True)
    )


# ---------------------------------------------------------------- NPU cases


def _gemm_shape(rng: random.Random, index: int) -> tuple[int, int, int]:
    """``(m, k, n)``: one row by two columns at each :data:`LONG_K`, then small."""
    if index < len(LONG_K) + 1:
        return 1, LONG_K[min(index, len(LONG_K) - 1)], 2
    return rng.randint(1, 4), rng.randint(1, 16), rng.randint(1, 4)


def _gemm_case(rng: random.Random, index: int) -> Vector:
    """INT8 x INT8 GEMM; vector 2 is the all -128 extreme at K = 640 (24-bit sums)."""
    m, k, n = _gemm_shape(rng, index)
    if index == len(LONG_K):
        m, k, n = 1, LONG_K[0], 2
        a, b = [[-128] * k], [[-128, -128] for _ in range(k)]
    else:
        a = [_i8(rng, k) for _ in range(m)]
        b = [_i8(rng, n) for _ in range(k)]
    out = gemm.gemm_i8(a, b)
    ref = gemm.gemm_ref(a, b)
    error = max(_worst(o, r) for o, r in zip(out, ref, strict=True))
    return {"a": a, "b": b}, out, error


def _requantize_case(rng: random.Random, index: int) -> Vector:
    """INT32 accumulator to INT8 through TFLM's two roundings.

    Vector 0 is a 24-bit accumulator (the largest a K = 640 layer reaches) with
    a DS-CNN-like factor; then factors of 10**-6 to just below 1 with
    accumulators that land the result in about ±200, so most vectors exercise
    rounding rather than saturation.
    """
    if index == 0:
        acc, real = -10_485_760, 1.2e-5
    else:
        real = min(10 ** rng.uniform(-6.0, 0.0), 0.999)
        limit = min(int(200 / real), 2**31 - 1)
        acc = rng.randint(-limit, limit)
    multiplier, shift = quant.quantize_multiplier(real)
    out = quant.requantize(acc, multiplier, shift)
    error = abs(out - min(max(acc * real, -128.0), 127.0))
    inputs = {"acc": acc, "multiplier": multiplier, "shift": shift, "real": real}
    return inputs, out, error


def _conv2d_case(rng: random.Random, index: int) -> Vector:
    """2-D convolution; vector 0 is the WL-01 first layer at production size."""
    if index == 0:
        (h, w, c), (kh, kw, cout), stride = FIRST_CONV
        padding = "same"
    else:
        h, w, c = rng.randint(1, 6), rng.randint(1, 6), rng.randint(1, 3)
        kh, kw, cout = rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 4)
        stride = (rng.randint(1, 2), rng.randint(1, 2))
        padding = "same" if rng.random() < 0.7 or kh > h or kw > w else "valid"
    x = _tensor(rng, h, w, c)
    weights = [[[_i8(rng, cout) for _ in range(c)] for _ in range(kw)] for _ in range(kh)]
    out = conv.conv2d_i8(x, weights, stride, padding)
    error = _map_error(out, conv.conv2d_ref(x, weights, stride, padding))
    inputs = {"x": x, "weights": weights, "stride": list(stride), "padding": padding}
    return inputs, out, error


def _conv2d_reduction(inputs: dict[str, Any]) -> int:
    """Cin x kh x kw of a :func:`npu_golden.conv.conv2d_i8` vector."""
    weights = inputs["weights"]
    return len(weights) * len(weights[0]) * len(weights[0][0])


def _depthwise_case(rng: random.Random, index: int) -> Vector:
    """3 x 3 depthwise convolution, same padding; vector 0 is a 25 x 5 x 64 DS-CNN layer."""
    h, w, c = DSCNN_MAP if index == 0 else (rng.randint(1, 5), rng.randint(1, 5), rng.randint(1, 4))
    x = _tensor(rng, h, w, c)
    weights = [[_i8(rng, c) for _ in range(3)] for _ in range(3)]
    out = conv.depthwise_conv_i8(x, weights)
    error = _map_error(out, conv.depthwise_conv_ref(x, weights))
    return {"x": x, "weights": weights}, out, error


def _depthwise_reduction(inputs: dict[str, Any]) -> int:
    """Kh x kw of a depthwise vector."""
    return len(inputs["weights"]) * len(inputs["weights"][0])


def _pointwise_case(rng: random.Random, index: int) -> Vector:
    """Pointwise layer: GEMM, bias, per-channel requantise, ReLU.

    Vector 0 is the WL-15 layer (125 positions, 64 to 64 channels), the
    production pointwise layer of WL-01. Per-channel factors are drawn so
    outputs land inside INT8 for most vectors; the error is against the real
    value clipped to [0, 127].
    """
    if index == 0:
        positions, cin, cout = DSCNN_MAP[0] * DSCNN_MAP[1], DSCNN_MAP[2], DSCNN_MAP[2]
    else:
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


def _pointwise_reduction(inputs: dict[str, Any]) -> int:
    """Cin (1 x 1 kernel) of a pointwise vector."""
    return len(inputs["weights"])


def _avgpool_case(rng: random.Random, index: int) -> Vector:
    """Global average pool; vector 0 is the 25 x 5 x 64 DS-CNN pool, vector 1 its extremes."""
    if index < 2:
        h, w, c = DSCNN_MAP
        x = _tensor(rng, h, w, c)
        if index == 1:
            # Sums at both INT8 extremes and exact halves (ties round away from zero).
            x = [[[127 if ch % 2 else -128 for ch in range(c)] for _ in range(w)] for _ in range(h)]
            x[0][0] = [126 if ch % 2 else -127 for ch in range(c)]
    else:
        x = _tensor(rng, rng.randint(1, 6), rng.randint(1, 6), rng.randint(1, 8))
    out = conv.avgpool_i8(x)
    ref = conv.avgpool_ref(x)
    return {"x": x}, out, _worst(out, ref)


def _kws_case(rng: random.Random, index: int) -> Vector:
    """Keyword decision on 12 logits (the DS-CNN classes), with a vote history."""
    classes = 12
    logits = _i8(rng, classes)
    if index % 4 == 0:
        logits[rng.randrange(classes)] = rng.randint(60, 127)
    inputs = {
        "logits": logits,
        "threshold": rng.randint(-20, 100),
        "class_mask": rng.randrange(1 << classes),
        "history": rng.randrange(1 << 16),
        "hits_required": 0,
        "window": rng.randint(1, kws.MAX_WINDOW),
    }
    inputs["hits_required"] = rng.randint(1, inputs["window"])
    inputs["history"] &= (1 << inputs["window"]) - 1
    out = kws.kws_detect(**inputs)
    error = 0.0 if out == kws.kws_detect_ref(**inputs) else 1.0
    return inputs, out, error


# ---------------------------------------------------------------- AFE cases


def _sigma_delta(signal: Sequence[float]) -> bytes:
    """Second-order sigma-delta modulator (test stimulus only), packed LSB first."""
    i1 = i2 = 0.0
    out = bytearray((len(signal) + 7) // 8)
    for index, x in enumerate(signal):
        y = 1.0 if i2 >= 0 else -1.0
        i1 += x - y
        i2 += i1 - y
        if y > 0:
            out[index >> 3] |= 1 << (index & 7)
    return bytes(out)


def _pdm_case(rng: random.Random, index: int) -> Vector:
    """PDM of 8 ms of tones plus a DC offset (128 PCM samples, 6,400 bits at 800 kHz)."""
    count = 2 * afe.CIC_RATIO * 128
    rate = afe.SAMPLE_RATE * 2 * afe.CIC_RATIO
    tones = [(rng.uniform(60, 7000), rng.uniform(0.0, 0.25)) for _ in range(2)]
    offset = rng.uniform(-0.1, 0.1)
    signal = [
        offset + sum(a * math.sin(2 * math.pi * f * n / rate) for f, a in tones)
        for n in range(count)
    ]
    pdm = _sigma_delta(signal)
    out = afe.pdm_decimate(pdm, count)
    ref = [float(v) for v in afe.pdm_decimate_ref(pdm, count)]
    ref = [min(max(v, -32768.0), 32767.0) for v in ref]
    return {"pdm": pdm.hex(), "count": count}, out, _worst(out, ref)


def _frame(rng: random.Random, index: int) -> list[int]:
    """A 30 ms test frame: silence, a full-scale square wave, then tones and noise.

    Levels run from about -70 dBFS to full scale.
    """
    if index == 0:
        return [0] * afe.FRAME
    if index == 1:
        return [32767 if (n // 40) % 2 else -32768 for n in range(afe.FRAME)]
    level = 10 ** rng.uniform(-3.5, -0.05)
    tones = [(rng.uniform(80, 4000), rng.uniform(0.2, 1.0), rng.uniform(0, 6.3)) for _ in range(3)]
    noise = rng.uniform(0.0, 0.3)
    return [
        max(
            -32768,
            min(
                32767,
                round(
                    32767
                    * level
                    * (
                        sum(
                            a * math.sin(2 * math.pi * f * n / afe.SAMPLE_RATE + p)
                            for f, a, p in tones
                        )
                        / 3
                        + noise * rng.gauss(0.0, 1.0)
                    )
                ),
            ),
        )
        for n in range(afe.FRAME)
    ]


def _mfcc_case(rng: random.Random, index: int) -> Vector:
    """MFCCs of one frame against TensorFlow's floating-point definition."""
    samples = _frame(rng, index)
    out = afe.mfcc_frame(samples)
    ref = afe.mfcc_frame_ref(samples)
    return {"samples": samples}, out, _worst(out, ref, 1.0 / (1 << afe.MFCC_FRAC))


# --------------------------------------------------------------- crypto cases

#: FIPS 197 appendix B: the first vector of each AES case.
_FIPS197_KEY = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
_FIPS197_PLAIN = bytes.fromhex("3243f6a8885a308d313198a2e0370734")
#: NIST SP 800-38A appendix F: key, IV, initial counter and four plaintext blocks.
_SP38A_KEY = _FIPS197_KEY
_SP38A_IV = bytes(range(16))
_SP38A_CTR = bytes.fromhex("f0f1f2f3f4f5f6f7f8f9fafbfcfdfeff")
_SP38A_PLAIN = bytes.fromhex(
    "6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e51"
    "30c81c46a35ce411e5fbc1191a0a52eff69f2445df4f9b17ad2b417be66c3710"
)
#: GCM specification test case 4 (McGrew and Viega; NIST's GCM validation set).
_GCM_KEY = bytes.fromhex("feffe9928665731c6d6a8f9467308308")
_GCM_IV = bytes.fromhex("cafebabefacedbaddecaf888")
_GCM_AAD = bytes.fromhex("feedfacedeadbeeffeedfacedeadbeefabaddad2")
_GCM_PLAIN = bytes.fromhex(
    "d9313225f88406e5a55909c5aff5269a86a7a9531534f7da2e4c303d8a318a72"
    "1c3c0c95956809532fcf0e2449a6b525b16aedf5aa0de657ba637b39"
)
#: NIST SP 800-38C appendix C example 1.
_CCM_KEY = bytes.fromhex("404142434445464748494a4b4c4d4e4f")
_CCM_NONCE = bytes.fromhex("10111213141516")
_CCM_AAD = bytes.fromhex("0001020304050607")
_CCM_PLAIN = bytes.fromhex("20212223")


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


def _mode_inputs(rng: random.Random, index: int, whole: bool) -> tuple[bytes, bytes, bytes]:
    """Vector 0: SP 800-38A appendix F (IV for CBC, counter for CTR); then random."""
    if index == 0:
        return _SP38A_KEY, (_SP38A_IV if whole else _SP38A_CTR), _SP38A_PLAIN
    size = 16 * rng.randint(1, 16) if whole else rng.randint(0, 251)
    return _bytes(rng, rng.choice((16, 32))), _bytes(rng, 16), _bytes(rng, size)


def _cbc_encrypt_case(rng: random.Random, index: int) -> Vector:
    """CBC encryption of whole blocks."""
    key, iv, data = _mode_inputs(rng, index, True)
    out = modes.cbc_encrypt(key, iv, data)
    error = _byte_error(out, modes.cbc_encrypt_ref(key, iv, data))
    return {"key": key.hex(), "iv": iv.hex(), "plaintext": data.hex()}, out.hex(), error


def _cbc_decrypt_case(rng: random.Random, index: int) -> Vector:
    """CBC decryption: the reference is the plaintext the vector was made from."""
    key, iv, data = _mode_inputs(rng, index, True)
    ciphertext = modes.cbc_encrypt_ref(key, iv, data)
    out = modes.cbc_decrypt(key, iv, ciphertext)
    return (
        {"key": key.hex(), "iv": iv.hex(), "ciphertext": ciphertext.hex()},
        out.hex(),
        _byte_error(out, data),
    )


def _ctr_case(rng: random.Random, index: int) -> Vector:
    """CTR with a 128-bit counter (vector 0, SP 800-38A F.5.1) or a 32-bit one."""
    key, counter, data = _mode_inputs(rng, index, False)
    bits = 128 if index == 0 or rng.random() < 0.5 else 32
    out = modes.ctr_crypt(key, counter, data, bits)
    error = _byte_error(out, modes.ctr_crypt_ref(key, counter, data, bits))
    inputs = {"key": key.hex(), "counter": counter.hex(), "data": data.hex(), "counter_bits": bits}
    return inputs, out.hex(), error


def _gcm_inputs(rng: random.Random, index: int) -> tuple[bytes, bytes, bytes, bytes]:
    """Vector 0: GCM test case 4; vector 1: a 251-byte packet; then random sizes and IVs."""
    if index == 0:
        return _GCM_KEY, _GCM_IV, _GCM_AAD, _GCM_PLAIN
    size = 251 if index == 1 else rng.randint(0, 96)
    iv = _bytes(rng, 12 if index == 1 or rng.random() < 0.75 else rng.randint(1, 64))
    return _bytes(rng, rng.choice((16, 32))), iv, _bytes(rng, rng.randint(0, 40)), _bytes(rng, size)


def _gcm_encrypt_case(rng: random.Random, index: int) -> Vector:
    """GCM encryption with a 16-byte tag."""
    key, iv, aad, data = _gcm_inputs(rng, index)
    out = modes.gcm_encrypt(key, iv, aad, data)
    error = _byte_error(out, modes.gcm_encrypt_ref(key, iv, aad, data))
    inputs = {"key": key.hex(), "iv": iv.hex(), "aad": aad.hex(), "plaintext": data.hex()}
    return inputs, out.hex(), error


def _gcm_decrypt_case(rng: random.Random, index: int) -> Vector:
    """GCM decryption; every third vector carries a corrupted tag and must return None."""
    key, iv, aad, data = _gcm_inputs(rng, index)
    sealed = modes.gcm_encrypt_ref(key, iv, aad, data)
    ciphertext, tag = sealed[:-16], sealed[-16:]
    expected: bytes | None = data
    if index % 3 == 2:
        tag = bytes([tag[0] ^ 0x80]) + tag[1:]
        expected = None
    out = modes.gcm_decrypt(key, iv, aad, ciphertext, tag)
    inputs = {
        "key": key.hex(),
        "iv": iv.hex(),
        "aad": aad.hex(),
        "ciphertext": ciphertext.hex(),
        "tag": tag.hex(),
    }
    return inputs, None if out is None else out.hex(), _byte_error(out, expected)


def _ccm_inputs(rng: random.Random, index: int) -> tuple[bytes, bytes, bytes, bytes, int]:
    """Vector 0: SP 800-38C example 1; vector 1: a 251-byte Bluetooth LE packet; then random."""
    if index == 0:
        return _CCM_KEY, _CCM_NONCE, _CCM_AAD, _CCM_PLAIN, 4
    key, nonce, aad = _bytes(rng, 16), _bytes(rng, 13), _bytes(rng, 1)
    return key, nonce, aad, _bytes(rng, 251 if index == 1 else rng.randint(0, 64)), 4


def _ccm_case(rng: random.Random, index: int) -> Vector:
    """CCM encryption (vector 1 is the WL-09 packet)."""
    key, nonce, aad, payload, tag_len = _ccm_inputs(rng, index)
    out = ccm.ccm_encrypt(key, nonce, aad, payload, tag_len)
    error = _byte_error(out, ccm.ccm_encrypt_ref(key, nonce, aad, payload, tag_len))
    inputs = {
        "key": key.hex(),
        "nonce": nonce.hex(),
        "aad": aad.hex(),
        "payload": payload.hex(),
        "tag_len": tag_len,
    }
    return inputs, out.hex(), error


def _ccm_decrypt_case(rng: random.Random, index: int) -> Vector:
    """CCM decryption and tag check; every third vector is tampered and must return None."""
    key, nonce, aad, payload, tag_len = _ccm_inputs(rng, index)
    sealed = bytearray(ccm.ccm_encrypt_ref(key, nonce, aad, payload, tag_len))
    expected: bytes | None = payload
    if index % 3 == 2:
        sealed[-1] ^= 0x01
        expected = None
    out = ccm.ccm_decrypt(key, nonce, aad, bytes(sealed), tag_len)
    inputs = {
        "key": key.hex(),
        "nonce": nonce.hex(),
        "aad": aad.hex(),
        "sealed": bytes(sealed).hex(),
        "tag_len": tag_len,
    }
    return inputs, None if out is None else out.hex(), _byte_error(out, expected)


def _sha256_case(rng: random.Random, index: int) -> Vector:
    """SHA-256 of a random message of 0 to 200 bytes (vector 0: 1 KiB, a boot-image chunk)."""
    message = _bytes(rng, 1024 if index == 0 else rng.randint(0, 200))
    out = sha256.sha256(message)
    error = _byte_error(out, sha256.sha256_ref(message))
    return {"message": message.hex()}, out.hex(), error


def _hmac_case(rng: random.Random, _index: int) -> Vector:
    """HMAC-SHA-256 with keys of 0 to 80 bytes."""
    key, message = _bytes(rng, rng.randint(0, 80)), _bytes(rng, rng.randint(0, 120))
    out = sha256.hmac_sha256(key, message)
    error = _byte_error(out, sha256.hmac_sha256_ref(key, message))
    return {"key": key.hex(), "message": message.hex()}, out.hex(), error


#: NIST CAVS ECC CDH primitive test, P-256 COUNT 0: peer point, private key, shared Z.
_CDH_PEER = (
    0x700C48F77F56584C5CC632CA65640DB91B6BACCE3A4DF6B42CE7CC838833D287,
    0xDB71E509E3FD9B060DDB20BA5C51DCC5948D46FBF640DFE0441782CAB85FA4AC,
)
_CDH_PRIVATE = 0x7D7DC5F71EB29DDAF80D6214632EEAE03D9058AF1FB6D22ED80BADB62BC1A534
#: RFC 6979 appendix A.2.5, P-256 with SHA-256, message "sample".
_RFC6979_PRIVATE = 0xC9AFA9D845BA75166B5C215767B1D6934E50C3DB36E89B127B8A622B120F6721
_RFC6979_NONCE = 0xA6E3C57DD01ABE90086538398355DD4C3B17AA873382B0F24D6129493D8AAD60


def _scalar(rng: random.Random) -> int:
    """A random scalar in [1, n)."""
    return rng.randrange(1, p256.N)


def _ecdh_case(rng: random.Random, index: int) -> Vector:
    """ECDH on P-256; vector 0 is the NIST CAVS CDH primitive COUNT 0."""
    if index == 0:
        own, peer = _CDH_PRIVATE, _CDH_PEER
    else:
        own = _scalar(rng)
        point = p256.public_key(_scalar(rng))
        assert point is not None
        peer = point
    out = p256.ecdh(own, peer)
    error = _byte_error(out, p256.ecdh_ref(own, peer))
    inputs = {"private": f"{own:064x}", "peer_x": f"{peer[0]:064x}", "peer_y": f"{peer[1]:064x}"}
    return inputs, out.hex(), error


def _ecdsa_case(rng: random.Random, index: int) -> Vector:
    """ECDSA P-256 verification; odd vectors carry a tampered digest."""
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


def _ecdsa_sign_case(rng: random.Random, index: int) -> Vector:
    """ECDSA P-256 signing with an explicit nonce (vector 0: RFC 6979 A.2.5, "sample").

    The reference is verification by the independent affine implementation:
    a signature that does not verify counts as an error of 1.
    """
    if index == 0:
        private, nonce = _RFC6979_PRIVATE, _RFC6979_NONCE
        digest = sha256.sha256(b"sample")
    else:
        private, nonce = _scalar(rng), _scalar(rng)
        digest = sha256.sha256(_bytes(rng, 32))
    r, s = p256.ecdsa_sign(private, digest, nonce)
    public = p256.public_key(private)
    assert public is not None
    error = 0.0 if p256.ecdsa_verify_ref(public, digest, r, s) else 1.0
    inputs = {"private": f"{private:064x}", "digest": digest.hex(), "nonce": f"{nonce:064x}"}
    return inputs, [f"{r:064x}", f"{s:064x}"], error


def _trng_case(rng: random.Random, index: int) -> Vector:
    """Health tests on 1,024 4-bit symbols; some vectors are stuck or biased to fail."""
    symbols = [rng.randrange(16) for _ in range(1024)]
    if index % 4 == 1:
        start = rng.randrange(900)
        symbols[start : start + 20] = [symbols[start]] * 20
    elif index % 4 == 2:
        symbols = [symbols[0] if rng.random() < 0.5 else s for s in symbols]
    inputs = {
        "samples": symbols,
        "rct_cut": trng.rct_cutoff(3.0),
        "apt_window": 512,
        "apt_cut": 100,
    }
    out = trng.health_tests(**inputs)
    error = 0.0 if out == trng.health_tests_ref(**inputs) else 1.0
    return inputs, out, error


CASES: tuple[Case, ...] = (
    Case("gemm_i8", "GEMM", "npu_golden.gemm.gemm_i8", "abs", 0.0, _gemm_case, production=3),
    Case(
        "requantize",
        "requantize",
        "npu_golden.quant.requantize",
        "lsb",
        0.76,
        _requantize_case,
        production=1,
    ),
    Case(
        "conv2d_i8",
        "convolution",
        "npu_golden.conv.conv2d_i8",
        "abs",
        0.0,
        _conv2d_case,
        reduction=_conv2d_reduction,
        production=1,
    ),
    Case(
        "depthwise_conv_i8",
        "depthwise convolution",
        "npu_golden.conv.depthwise_conv_i8",
        "abs",
        0.0,
        _depthwise_case,
        reduction=_depthwise_reduction,
        production=1,
    ),
    Case(
        "pointwise_layer_i8",
        "pointwise convolution layer",
        "npu_golden.conv.pointwise_layer_i8",
        "lsb",
        0.51,
        _pointwise_case,
        reduction=_pointwise_reduction,
        production=1,
    ),
    Case(
        "avgpool_i8",
        "average pooling",
        "npu_golden.conv.avgpool_i8",
        "lsb",
        0.5,
        _avgpool_case,
        production=2,
    ),
    Case("kws_detect", "keyword detection", "npu_golden.kws.kws_detect", "abs", 0.0, _kws_case),
    Case("pdm_decimate", "PDM decimation", "npu_golden.afe.pdm_decimate", "lsb", 3.2, _pdm_case),
    Case("mfcc_frame", "MFCC", "npu_golden.afe.mfcc_frame", "abs", 0.02, _mfcc_case, production=2),
    Case(
        "aes_encrypt",
        "AES encrypt",
        "npu_golden.aes.encrypt_block",
        "abs",
        0.0,
        _aes_encrypt_case,
        production=1,
    ),
    Case(
        "aes_decrypt",
        "AES decrypt",
        "npu_golden.aes.decrypt_block",
        "abs",
        0.0,
        _aes_decrypt_case,
        production=1,
    ),
    Case(
        "cbc_encrypt",
        "AES-CBC encrypt",
        "npu_golden.modes.cbc_encrypt",
        "abs",
        0.0,
        _cbc_encrypt_case,
        production=1,
    ),
    Case(
        "cbc_decrypt",
        "AES-CBC decrypt",
        "npu_golden.modes.cbc_decrypt",
        "abs",
        0.0,
        _cbc_decrypt_case,
        production=1,
    ),
    Case("ctr_crypt", "AES-CTR", "npu_golden.modes.ctr_crypt", "abs", 0.0, _ctr_case, production=1),
    Case(
        "gcm_encrypt",
        "AES-GCM encrypt",
        "npu_golden.modes.gcm_encrypt",
        "abs",
        0.0,
        _gcm_encrypt_case,
        production=2,
    ),
    Case(
        "gcm_decrypt",
        "AES-GCM decrypt",
        "npu_golden.modes.gcm_decrypt",
        "abs",
        0.0,
        _gcm_decrypt_case,
        production=2,
    ),
    Case(
        "ccm_encrypt",
        "AES-CCM encrypt",
        "npu_golden.ccm.ccm_encrypt",
        "abs",
        0.0,
        _ccm_case,
        production=2,
    ),
    Case(
        "ccm_decrypt",
        "AES-CCM decrypt",
        "npu_golden.ccm.ccm_decrypt",
        "abs",
        0.0,
        _ccm_decrypt_case,
        production=2,
    ),
    Case("sha256", "SHA-256", "npu_golden.sha256.sha256", "abs", 0.0, _sha256_case, production=1),
    Case("hmac_sha256", "HMAC-SHA-256", "npu_golden.sha256.hmac_sha256", "abs", 0.0, _hmac_case),
    Case("ecdh_p256", "ECDH P-256", "npu_golden.p256.ecdh", "abs", 0.0, _ecdh_case, production=1),
    Case(
        "ecdsa_verify_p256",
        "ECDSA P-256 verify",
        "npu_golden.p256.ecdsa_verify",
        "abs",
        0.0,
        _ecdsa_case,
    ),
    Case(
        "ecdsa_sign_p256",
        "ECDSA P-256 sign",
        "npu_golden.p256.ecdsa_sign",
        "abs",
        0.0,
        _ecdsa_sign_case,
        production=1,
    ),
    Case(
        "trng_health", "TRNG health tests", "npu_golden.trng.health_tests", "abs", 0.0, _trng_case
    ),
)


def generate(
    case: Case, count: int, seed: int, small: bool = False
) -> tuple[list[dict[str, Any]], float]:
    """Generate a function's vectors.

    Args:
        case: The function.
        count: Number of vectors.
        seed: Run seed; each function draws from ``Random(f"{seed}:{name}")``.
        small: Skip the case's leading production-size and known-answer
            vectors (fast unit tests of the generator only).

    Returns:
        ``(records, worst error)``; each record is ``{"in": …, "out": …}``.
    """
    rng = random.Random(f"{seed}:{case.name}")
    start = case.production if small else 0
    built = [case.build(rng, index) for index in range(start, start + count)]
    records = [{"in": inputs, "out": output} for inputs, output, _ in built]
    return records, max(error for _, _, error in built)


def row_sum_worst(case: Case, records: Sequence[dict[str, Any]]) -> float | None:
    """Return the worst row-sum error of a case's vectors (None without a row-sum check).

    Args:
        case: The function.
        records: Its vectors.

    Returns:
        The largest ``|sum - 1|`` over the output rows, or None.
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
    small: bool = False,
) -> tuple[Entry, ...]:
    """Write every function's vectors and the manifest.

    Args:
        out_dir: Folder to write into (created if needed).
        prefix: Project-relative folder written into the manifest's ``file``.
        count: Vectors per function.
        seed: Run seed.
        cases: Functions to generate.
        small: Skip the production-size vectors (unit tests only).

    Returns:
        The manifest rows, in case order.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    entries: list[Entry] = []
    for case in cases:
        records, worst = generate(case, count, seed, small)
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
    parser.add_argument("--small", action="store_true", help="skip production-size vectors")
    args = parser.parse_args(argv)
    prefix = args.prefix or default_prefix(args.out)
    entries = write_vectors(Path(args.out), prefix, args.count, args.seed, cases, args.small)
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
