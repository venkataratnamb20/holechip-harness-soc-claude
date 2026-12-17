"""Unit tests for npu_golden.norm: integer RMSNorm and LayerNorm."""

from __future__ import annotations

import unittest

from npu_golden import norm


class RmsNormTest(unittest.TestCase):
    """Integer RMSNorm."""

    def test_hand_example(self) -> None:
        """Inputs of ±16 with unit gain give ±16 at 4 output fractional bits."""
        self.assertEqual(norm.rmsnorm_i8([16, -16, 16, -16], [64] * 4), [16, -16, 16, -16])

    def test_saturates(self) -> None:
        """A large normalised value clips to INT8."""
        out = norm.rmsnorm_i8([127, 0, 0, 0], [127] * 4, out_frac_bits=7)
        self.assertEqual(out, [127, 0, 0, 0])

    def test_close_to_the_reference(self) -> None:
        """Within half an LSB plus 0.01 of the real result."""
        cases = (
            ([3, -7, 100, -128, 0, 55], [64, 32, 90, 127, -64, 1]),
            ([1, 1, 1, 1], [64, 64, 64, 64]),
            ([-128] * 8, [-128] * 8),
        )
        for x, gamma in cases:
            got = norm.rmsnorm_i8(x, gamma)
            ref = norm.rmsnorm_ref(x, gamma)
            worst = max(abs(g - r) for g, r in zip(got, ref, strict=True))
            self.assertLessEqual(worst, 0.51, (x, gamma))

    def test_rejects_bad_arguments(self) -> None:
        """Non-empty INT8 vectors of equal length and eps >= 1."""
        with self.assertRaisesRegex(ValueError, "at least one element"):
            norm.rmsnorm_i8([], [])
        with self.assertRaisesRegex(ValueError, "gamma has 1 values, x has 2"):
            norm.rmsnorm_i8([1, 2], [1])
        with self.assertRaisesRegex(ValueError, "eps must be >= 1"):
            norm.rmsnorm_i8([1], [1], eps=0)
        with self.assertRaisesRegex(ValueError, "x holds 200"):
            norm.rmsnorm_ref([200], [1])


class LayerNormTest(unittest.TestCase):
    """Integer LayerNorm."""

    def test_hand_example(self) -> None:
        """Inputs 1..4 (variance 1.25, eps 1) give ±16 and ±5.33, plus beta."""
        out = norm.layernorm_i8([1, 2, 3, 4], [64] * 4, [0, 0, 0, 10])
        self.assertEqual(out, [-16, -5, 5, 26])

    def test_constant_input_returns_beta(self) -> None:
        """Zero variance leaves only the bias."""
        self.assertEqual(norm.layernorm_i8([9, 9, 9], [64] * 3, [1, -2, 3]), [1, -2, 3])

    def test_close_to_the_reference(self) -> None:
        """Within half an LSB plus 0.01 of the real result."""
        cases = (
            ([3, -7, 100, -128, 0, 55], [64, 32, 90, 127, -64, 1], [0, 5, -5, 10, 0, 1]),
            ([127, -128, 127, -128], [127] * 4, [127, -128, 0, 0]),
        )
        for x, gamma, beta in cases:
            got = norm.layernorm_i8(x, gamma, beta)
            ref = norm.layernorm_ref(x, gamma, beta)
            worst = max(abs(g - r) for g, r in zip(got, ref, strict=True))
            self.assertLessEqual(worst, 0.51, (x, gamma, beta))

    def test_rejects_bad_arguments(self) -> None:
        """The bias vector must match the input length too."""
        with self.assertRaisesRegex(ValueError, "beta has 1 values, x has 2"):
            norm.layernorm_i8([1, 2], [1, 1], [0])
        with self.assertRaisesRegex(ValueError, "beta has 1 values, x has 2"):
            norm.layernorm_ref([1, 2], [1, 1], [0])


class RmsNorm16Test(unittest.TestCase):
    """16-bit RMSNorm of the W4A16 path."""

    def test_constant_row_normalises_to_the_gain(self) -> None:
        """A constant row has RMS equal to its value: the output is gamma in Q10."""
        out = norm.rmsnorm_i16([1000] * 3072, [4096] * 3072, eps=1)
        self.assertTrue(all(v == 1024 for v in out))

    def test_within_half_an_lsb_of_the_reference(self) -> None:
        """A production-width row is within 0.51 LSB of the real RMSNorm."""
        x = [((i * 7919) % 20001) - 10000 for i in range(3072)]
        gamma = [((i * 104729) % 16384) - 8192 for i in range(3072)]
        got, ref = norm.rmsnorm_i16(x, gamma), norm.rmsnorm_i16_ref(x, gamma)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.51)

    def test_rejects_bad_inputs(self) -> None:
        """INT16 values, matching lengths and eps >= 1."""
        with self.assertRaisesRegex(ValueError, "outside INT16"):
            norm.rmsnorm_i16([40000], [1])
        with self.assertRaisesRegex(ValueError, "gamma has 1 values, x has 2"):
            norm.rmsnorm_i16_ref([1, 2], [1])
        with self.assertRaisesRegex(ValueError, "eps must be >= 1"):
            norm.rmsnorm_i16([1], [1], eps=0)
        with self.assertRaisesRegex(ValueError, "at least one element"):
            norm.rmsnorm_i16([], [])
