"""Always-on audio front end of SIM-1 (BLK-afe, AFE.START): PDM decimation and MFCC.

In the Listening power state the application core is off, so the keyword
spotter's front end is hardware (SECUREIOTMCU-PR-POWER-STATES: "NPU running
WL-01 10 times per second from the PDM front end"):

* :func:`pdm_decimate`: 1-bit PDM at 800 kHz (the microphones' low-power
  clock range, which also keeps the clock pin's C V^2 f low) to 16-bit PCM at
  16 kHz: a 4th-order CIC decimating by 25, a gain shift, a 31-tap half-band
  FIR decimating by 2 and a first-order DC blocker.
* :func:`mfcc_frame`: one 30 ms frame (480 samples) to 10 MFCCs, the MLPerf
  Tiny keyword-spotting features: periodic Hann window, 512-point FFT,
  magnitude, 40 HTK-mel bands from 20 Hz to 4 kHz, ``ln(mel + 1e-6)`` and the
  scaled DCT-II of ``tf.signal.mfccs_from_log_mel_spectrograms``. The output is
  in Q8 (1/256); the INT8 model input is :func:`npu_golden.quant.requantize`
  of it.

Datapath: a Q20 Hann window leaving 8 fraction bits on each sample, a radix-2
decimation-in-time FFT on 34-bit values with Q20 twiddles (21 bits) rounding
each product half up, an integer square root, Q15 mel weights into a 56-bit
accumulator, a 257-entry log2 table with linear interpolation (Q12) and Q16
DCT coefficients. The window and twiddle widths were chosen by measurement:
with a Q15 window and Q15 twiddles their spectral leakage floor (about -96 dB
below a tone) put pure-tone frames 0.7 MFCC units from the reference; at Q20
the error is about 0.01.
Tables are built in floating point at import time; the datapath is integer.
The ``*_ref`` functions compute the same features in floating point.
"""

from __future__ import annotations

import cmath
import math
from collections.abc import Sequence
from fractions import Fraction
from functools import cache

#: MLPerf Tiny keyword-spotting feature settings (kws_util.py, get_dataset.py).
SAMPLE_RATE = 16000
FRAME = 480
HOP = 320
FFT_SIZE = 512
MEL_BANDS = 40
MFCC_COUNT = 10
MEL_LOW_HZ = 20.0
MEL_HIGH_HZ = 4000.0
LOG_FLOOR = 1e-6
#: Output fraction bits of :func:`mfcc_frame`.
MFCC_FRAC = 8

#: PDM decimator settings.
CIC_ORDER = 4
CIC_RATIO = 25
CIC_SHIFT = 4
HALFBAND_TAPS = 31
DC_SHIFT = 8

_WIN_Q = 20  # window table scale 2**20
_WIN_FRAC = 8  # fraction bits kept after windowing
_TWIDDLE = 20  # twiddle scale 2**20
_LOG_Q = 12  # log2 output fraction bits
_DCT_Q = 16  # DCT coefficient fraction bits
_SCALE_BITS = 15 + _WIN_FRAC + 15  # mel accumulator = 2**38 x the float mel energy


def _check_int16(samples: Sequence[int], name: str) -> None:
    """Raise ValueError when a sample does not fit INT16."""
    bad = next((s for s in samples if not -32768 <= s <= 32767), None)
    if bad is not None:
        raise ValueError(f"{name} holds {bad}, outside INT16")


# --------------------------------------------------------------- PDM decimation


@cache
def halfband_q15() -> tuple[int, ...]:
    """Q15 taps of the half-band FIR: a Hamming-windowed sinc cut at a quarter of 32 kHz."""
    mid = HALFBAND_TAPS // 2
    taps = []
    for n in range(HALFBAND_TAPS):
        k = n - mid
        ideal = 0.5 if k == 0 else math.sin(math.pi * k / 2) / (math.pi * k)
        window = 0.54 - 0.46 * math.cos(2 * math.pi * n / (HALFBAND_TAPS - 1))
        taps.append(round(ideal * window * 32768))
    return tuple(taps)


def _unpack(pdm: bytes, count: int) -> list[int]:
    """PDM bits, least significant bit of each byte first, as +1 / -1."""
    return [1 if pdm[i >> 3] >> (i & 7) & 1 else -1 for i in range(count)]


def pdm_decimate(pdm: bytes, count: int) -> list[int]:
    """Decimate a PDM bit stream to 16 kHz INT16 PCM (filters start from rest).

    Args:
        pdm: Packed PDM bits, least significant bit first.
        count: Number of bits to use, a multiple of 50 (``2 * CIC_RATIO``).

    Returns:
        ``count / 50`` PCM samples.

    Raises:
        ValueError: For a count that is not a multiple of 50 or longer than the data.
    """
    if count % (2 * CIC_RATIO) or count > 8 * len(pdm) or count < 0:
        raise ValueError("count must be a multiple of 2 * CIC_RATIO within the data")
    integ = [0] * CIC_ORDER
    combs = [0] * CIC_ORDER
    stage1 = []
    for index, bit in enumerate(_unpack(pdm, count)):
        value = bit
        for i in range(CIC_ORDER):
            integ[i] += value
            value = integ[i]
        if index % CIC_RATIO == CIC_RATIO - 1:
            for i in range(CIC_ORDER):
                value, combs[i] = value - combs[i], value
            stage1.append((value + (1 << (CIC_SHIFT - 1))) >> CIC_SHIFT)
    taps = halfband_q15()
    history = [0] * HALFBAND_TAPS
    state, previous, out = 0, 0, []
    for index, sample in enumerate(stage1):
        history = [sample, *history[:-1]]
        if index % 2:
            continue
        fir = (sum(t * h for t, h in zip(taps, history, strict=True)) + (1 << 14)) >> 15
        state = (
            state - ((state + (1 << (DC_SHIFT - 1))) >> DC_SHIFT) + ((fir - previous) << DC_SHIFT)
        )
        previous = fir
        out.append(min(max((state + (1 << (DC_SHIFT - 1))) >> DC_SHIFT, -32768), 32767))
    return out


def pdm_decimate_ref(pdm: bytes, count: int) -> list[Fraction]:
    """Exact rational reference of :func:`pdm_decimate` (no rounding, no saturation).

    Args:
        pdm: Packed PDM bits.
        count: Bits to use.

    Returns:
        The exact PCM values.
    """
    bits = _unpack(pdm, count)
    # A CIC filter of order N is the N-fold box filter of length R, then decimation.
    box = [Fraction(b) for b in bits]
    for _ in range(CIC_ORDER):
        acc, out = Fraction(0), []
        for i, v in enumerate(box):
            acc += v - (box[i - CIC_RATIO] if i >= CIC_RATIO else 0)
            out.append(acc)
        box = out
    stage1 = [box[i] / (1 << CIC_SHIFT) for i in range(CIC_RATIO - 1, len(box), CIC_RATIO)]
    taps = [Fraction(t, 32768) for t in halfband_q15()]
    a = 1 - Fraction(1, 1 << DC_SHIFT)
    y, previous, result = Fraction(0), Fraction(0), []
    for m in range(0, len(stage1), 2):
        fir = sum(
            (taps[k] * stage1[m - k] for k in range(HALFBAND_TAPS) if m - k >= 0), Fraction(0)
        )
        y = fir - previous + a * y
        previous = fir
        result.append(y)
    return result


# ------------------------------------------------------------------------ MFCC


def _hz_to_mel(hertz: float) -> float:
    """HTK mel scale as TensorFlow defines it: ``1127 ln(1 + f / 700)``."""
    return 1127.0 * math.log1p(hertz / 700.0)


@cache
def mel_weights() -> tuple[tuple[float, ...], ...]:
    """``tf.signal.linear_to_mel_weight_matrix(40, 257, 16000, 20, 4000)``, bins x bands."""
    bins = FFT_SIZE // 2 + 1
    nyquist = SAMPLE_RATE / 2
    lo, hi = _hz_to_mel(MEL_LOW_HZ), _hz_to_mel(MEL_HIGH_HZ)
    edges = [lo + (hi - lo) * i / (MEL_BANDS + 1) for i in range(MEL_BANDS + 2)]
    rows = [tuple(0.0 for _ in range(MEL_BANDS))]
    for k in range(1, bins):
        mel = _hz_to_mel(nyquist * k / (bins - 1))
        row = []
        for m in range(MEL_BANDS):
            low, centre, high = edges[m], edges[m + 1], edges[m + 2]
            rising = (mel - low) / (centre - low)
            falling = (high - mel) / (high - centre)
            row.append(max(0.0, min(rising, falling)))
        rows.append(tuple(row))
    return tuple(rows)


@cache
def _tables() -> tuple[
    tuple[int, ...],
    tuple[tuple[int, int], ...],
    tuple[tuple[tuple[int, int], ...], ...],
    tuple[int, ...],
    tuple[tuple[int, ...], ...],
]:
    """Integer tables: Q20 window, Q20 twiddles, sparse Q15 mel weights, log2 and DCT."""
    window = tuple(
        round((0.5 - 0.5 * math.cos(2 * math.pi * n / FRAME)) * (1 << _WIN_Q)) for n in range(FRAME)
    )
    twiddles = tuple(
        (
            round(math.cos(2 * math.pi * k / FFT_SIZE) * (1 << _TWIDDLE)),
            round(-math.sin(2 * math.pi * k / FFT_SIZE) * (1 << _TWIDDLE)),
        )
        for k in range(FFT_SIZE // 2)
    )
    weights = mel_weights()
    mel = tuple(
        tuple(
            (k, round(weights[k][m] * 32768))
            for k in range(len(weights))
            if round(weights[k][m] * 32768)
        )
        for m in range(MEL_BANDS)
    )
    log2 = tuple(round(math.log2(1 + i / 256) * (1 << _LOG_Q)) for i in range(257))
    scale = math.sqrt(2.0 / MEL_BANDS) * math.log(2.0)
    dct = tuple(
        tuple(
            round(scale * math.cos(math.pi * j * (m + 0.5) / MEL_BANDS) * (1 << _DCT_Q))
            for m in range(MEL_BANDS)
        )
        for j in range(MFCC_COUNT)
    )
    return window, twiddles, mel, log2, dct


def _fft(re: list[int], im: list[int], twiddles: Sequence[tuple[int, int]]) -> None:
    """In-place radix-2 decimation-in-time FFT with Q20 twiddles, products rounded half up."""
    n = len(re)
    bits = n.bit_length() - 1
    for i in range(n):
        j = int(f"{i:0{bits}b}"[::-1], 2)
        if j > i:
            re[i], re[j] = re[j], re[i]
            im[i], im[j] = im[j], im[i]
    half_round = 1 << (_TWIDDLE - 1)
    size = 2
    while size <= n:
        step = n // size
        for start in range(0, n, size):
            for k in range(size // 2):
                wr, wi = twiddles[k * step]
                top, bot = start + k, start + k + size // 2
                tr = (re[bot] * wr - im[bot] * wi + half_round) >> _TWIDDLE
                ti = (re[bot] * wi + im[bot] * wr + half_round) >> _TWIDDLE
                re[bot], im[bot] = re[top] - tr, im[top] - ti
                re[top], im[top] = re[top] + tr, im[top] + ti
        size *= 2


def log2_q12(value: int) -> int:
    """Base-2 logarithm of a positive integer in Q12 (table plus linear interpolation).

    Args:
        value: Integer >= 1.

    Returns:
        ``round-ish(log2(value) * 4096)``: the exponent plus the interpolated
        table entry of the 8 mantissa bits below the leading one, the next 8
        bits interpolating.

    Raises:
        ValueError: For a value below 1.
    """
    if value < 1:
        raise ValueError("log2 needs a value >= 1")
    table = _tables()[3]
    exponent = value.bit_length() - 1
    mantissa = (value << 16 >> exponent) & 0xFFFF  # 16 bits below the leading one
    index, frac = mantissa >> 8, mantissa & 0xFF
    step = table[index + 1] - table[index]
    return (exponent << _LOG_Q) + table[index] + ((step * frac + 128) >> 8)


def mfcc_frame(samples: Sequence[int]) -> list[int]:
    """MFCCs of one frame, in Q8, as the AFE computes them.

    Args:
        samples: 480 INT16 PCM samples (16 kHz).

    Returns:
        10 MFCCs times 256, rounded half up.

    Raises:
        ValueError: For a frame of the wrong length or samples outside INT16.
    """
    if len(samples) != FRAME:
        raise ValueError(f"a frame holds {FRAME} samples")
    _check_int16(samples, "samples")
    window, twiddles, mel, _, dct = _tables()
    shift = _WIN_Q - _WIN_FRAC
    re = [(s * w + (1 << (shift - 1))) >> shift for s, w in zip(samples, window, strict=True)]
    re += [0] * (FFT_SIZE - FRAME)
    im = [0] * FFT_SIZE
    _fft(re, im, twiddles)
    magnitude = [math.isqrt(re[k] * re[k] + im[k] * im[k]) for k in range(FFT_SIZE // 2 + 1)]
    floor = round(LOG_FLOOR * (1 << _SCALE_BITS))
    logs = [
        log2_q12(sum(magnitude[k] * w for k, w in band) + floor) - (_SCALE_BITS << _LOG_Q)
        for band in mel
    ]
    out_shift = _LOG_Q + _DCT_Q - MFCC_FRAC
    return [
        (sum(v * c for v, c in zip(logs, row, strict=True)) + (1 << (out_shift - 1))) >> out_shift
        for row in dct
    ]


def mfcc_frame_ref(samples: Sequence[int]) -> list[float]:
    """Floating-point MFCCs of one frame, as TensorFlow computes them from INT16 audio.

    Args:
        samples: 480 PCM samples.

    Returns:
        10 MFCCs.
    """
    x = [
        s / 32768.0 * (0.5 - 0.5 * math.cos(2 * math.pi * n / FRAME)) for n, s in enumerate(samples)
    ] + [0.0] * (FFT_SIZE - FRAME)
    spectrum = [
        abs(sum(v * cmath.exp(-2j * math.pi * k * n / FFT_SIZE) for n, v in enumerate(x) if v))
        for k in range(FFT_SIZE // 2 + 1)
    ]
    weights = mel_weights()
    logs = [
        math.log(sum(spectrum[k] * weights[k][m] for k in range(len(spectrum))) + LOG_FLOOR)
        for m in range(MEL_BANDS)
    ]
    scale = math.sqrt(2.0 / MEL_BANDS)
    return [
        scale * sum(v * math.cos(math.pi * j * (m + 0.5) / MEL_BANDS) for m, v in enumerate(logs))
        for j in range(MFCC_COUNT)
    ]
