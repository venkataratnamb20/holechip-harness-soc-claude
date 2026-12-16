"""Unit tests for npu_golden.softmax: integer softmax with a base-2 exponent table."""

from __future__ import annotations

import math
import unittest

from npu_golden import softmax


class TableTest(unittest.TestCase):
    """The exponent table and constants."""

    def test_exp2_table_ends(self) -> None:
        """257 entries from 2**0 to 2**-1 in Q16, strictly decreasing."""
        self.assertEqual(len(softmax.EXP2_LUT), 257)
        self.assertEqual(softmax.EXP2_LUT[0], 65536)
        self.assertEqual(softmax.EXP2_LUT[-1], 32768)
        table = softmax.EXP2_LUT
        self.assertTrue(all(a > b for a, b in zip(table, table[1:], strict=False)))

    def test_log2e_constant(self) -> None:
        """The log2(e) constant is stored in Q16."""
        self.assertEqual(softmax.LOG2E_Q16, round(math.log2(math.e) * 65536))


class SoftmaxTest(unittest.TestCase):
    """Integer softmax results."""

    def test_equal_logits_share_the_mass(self) -> None:
        """Four equal logits each get a quarter of 256."""
        self.assertEqual(softmax.softmax_i8([3, 3, 3, 3]), [64, 64, 64, 64])

    def test_single_logit_saturates(self) -> None:
        """Probability one is 256, which UINT8 saturates to 255."""
        self.assertEqual(softmax.softmax_i8([-7]), [255])

    def test_two_logits_one_nat_apart(self) -> None:
        """A difference of 1.0 (16 LSB at 4 fractional bits) gives e/(e+1)."""
        self.assertEqual(softmax.softmax_i8([16, 0]), [187, 69])

    def test_far_logits_underflow_to_zero(self) -> None:
        """A logit 255 LSB below the maximum contributes nothing."""
        self.assertEqual(softmax.softmax_i8([127, -128], frac_bits=0), [255, 0])

    def test_close_to_the_float_reference(self) -> None:
        """Every output is within 1/256 of the real probability."""
        cases = ([10, -3, 25, 7, 7, -100], [0, 1, 2, 3, 4, 5, 6, 7], [-128, 127, 0, 64])
        for logits in cases:
            for frac_bits in (0, 3, 4, 7):
                got = softmax.softmax_i8(logits, frac_bits)
                ref = softmax.softmax_ref(logits, frac_bits)
                worst = max(abs(g / 256 - r) for g, r in zip(got, ref, strict=True))
                self.assertLessEqual(worst, 1 / 256, (logits, frac_bits))

    def test_reference_sums_to_one(self) -> None:
        """The float reference is a probability distribution."""
        self.assertAlmostEqual(sum(softmax.softmax_ref([5, -5, 0, 100])), 1.0)

    def test_rejects_bad_arguments(self) -> None:
        """Logits must be a non-empty INT8 vector and frac_bits 0..7."""
        with self.assertRaisesRegex(ValueError, "at least one logit"):
            softmax.softmax_i8([])
        with self.assertRaisesRegex(ValueError, "logits holds 128"):
            softmax.softmax_i8([128])
        with self.assertRaisesRegex(ValueError, "frac_bits must be 0..7"):
            softmax.softmax_i8([1], frac_bits=8)
        with self.assertRaisesRegex(ValueError, "frac_bits must be 0..7"):
            softmax.softmax_ref([1], frac_bits=-1)
