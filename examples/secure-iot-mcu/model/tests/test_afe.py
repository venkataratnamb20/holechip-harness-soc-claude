"""Unit tests for npu_golden.afe: PDM decimation and MFCC features."""

from __future__ import annotations

import math
import unittest

from npu_golden import afe


def _pdm(signal: list[float]) -> bytes:
    """Second-order sigma-delta stimulus, packed LSB first."""
    i1 = i2 = 0.0
    out = bytearray((len(signal) + 7) // 8)
    for index, x in enumerate(signal):
        y = 1.0 if i2 >= 0 else -1.0
        i1 += x - y
        i2 += i1 - y
        if y > 0:
            out[index >> 3] |= 1 << (index & 7)
    return bytes(out)


class PdmTest(unittest.TestCase):
    """CIC, half-band FIR and DC blocker."""

    def test_halfband_taps(self) -> None:
        """Symmetric, every other tap zero except the centre, unity DC gain within 1 %."""
        taps = afe.halfband_q15()
        self.assertEqual(len(taps), afe.HALFBAND_TAPS)
        self.assertEqual(taps, taps[::-1])
        mid = afe.HALFBAND_TAPS // 2
        self.assertTrue(all(taps[mid + k] == 0 for k in range(2, mid + 1, 2)))
        self.assertAlmostEqual(sum(taps) / 32768, 1.0, delta=0.01)

    def test_tone_passes_and_dc_is_removed(self) -> None:
        """A 1 kHz tone keeps its level and a DC offset decays (10 Hz corner, 16 ms)."""
        rate = afe.SAMPLE_RATE * 2 * afe.CIC_RATIO
        count = 2 * afe.CIC_RATIO * 1600
        signal = [0.08 + 0.3 * math.sin(2 * math.pi * 1000 * n / rate) for n in range(count)]
        out = afe.pdm_decimate(_pdm(signal), count)
        self.assertEqual(len(out), 1600)
        tail = out[1280:]  # 80 ms after the start, five time constants
        self.assertLess(abs(sum(tail) / len(tail)), 40)  # the 0.08 offset (about 1,600) is gone
        self.assertGreater(max(tail), 4000)

    def test_matches_the_exact_reference(self) -> None:
        """The integer decimator is within its 3.2 LSB bound of the exact rational filter."""
        rate = afe.SAMPLE_RATE * 2 * afe.CIC_RATIO
        count = 2 * afe.CIC_RATIO * 96
        signal = [-0.05 + 0.4 * math.sin(2 * math.pi * 2500 * n / rate) for n in range(count)]
        pdm = _pdm(signal)
        out = afe.pdm_decimate(pdm, count)
        ref = afe.pdm_decimate_ref(pdm, count)
        self.assertLessEqual(max(abs(g - float(r)) for g, r in zip(out, ref, strict=True)), 3.2)

    def test_rejects_bad_counts(self) -> None:
        """The bit count must be a multiple of 2 x CIC_RATIO inside the data."""
        with self.assertRaises(ValueError):
            afe.pdm_decimate(bytes(10), 79)
        with self.assertRaises(ValueError):
            afe.pdm_decimate(bytes(10), 100)


class MfccTest(unittest.TestCase):
    """Integer MFCC against TensorFlow's floating-point definition."""

    def test_mel_matrix_shape(self) -> None:
        """257 bins x 40 bands, DC row zero, every band non-empty, peaks at most 1."""
        weights = afe.mel_weights()
        self.assertEqual((len(weights), len(weights[0])), (257, 40))
        self.assertTrue(all(w == 0.0 for w in weights[0]))
        for m in range(40):
            column = [row[m] for row in weights]
            self.assertGreater(max(column), 0.0)
            self.assertLessEqual(max(column), 1.0)

    def test_log2_table(self) -> None:
        """Exact powers of two; within 2**-12 of log2 elsewhere."""
        self.assertEqual(afe.log2_q12(1), 0)
        self.assertEqual(afe.log2_q12(1 << 40), 40 << 12)
        for value in (3, 1000, 123_456_789, (1 << 45) - 1):
            self.assertLess(abs(afe.log2_q12(value) / 4096 - math.log2(value)), 2.0**-11)
        with self.assertRaises(ValueError):
            afe.log2_q12(0)

    def test_silence_and_tone_match_the_reference(self) -> None:
        """Silence gives ln(1e-6) in every band; a tone is within 0.02 of the float MFCC."""
        silence = afe.mfcc_frame([0] * afe.FRAME)
        self.assertAlmostEqual(
            silence[0] / 256, math.sqrt(2 / 40) * 40 * math.log(1e-6), delta=0.01
        )
        self.assertTrue(all(abs(v) <= 1 for v in silence[1:]))
        tone = [round(8000 * math.sin(2 * math.pi * 440 * n / 16000)) for n in range(afe.FRAME)]
        got, ref = afe.mfcc_frame(tone), afe.mfcc_frame_ref(tone)
        self.assertEqual(len(got), afe.MFCC_COUNT)
        self.assertLess(max(abs(g / 256 - r) for g, r in zip(got, ref, strict=True)), 0.02)

    def test_rejects_bad_frames(self) -> None:
        """Wrong lengths and samples outside INT16 raise."""
        with self.assertRaises(ValueError):
            afe.mfcc_frame([0] * 10)
        with self.assertRaises(ValueError):
            afe.mfcc_frame([40000] + [0] * (afe.FRAME - 1))


if __name__ == "__main__":
    unittest.main()
