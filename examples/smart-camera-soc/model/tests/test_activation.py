"""Unit tests for npu_golden.activation: SiLU, hardswish and sigmoid lookup tables."""

from __future__ import annotations

import unittest

from npu_golden import activation

ALL_INT8 = list(range(-128, 128))


class FunctionTest(unittest.TestCase):
    """The float functions the tables sample."""

    def test_silu_values(self) -> None:
        """SiLU(0) = 0 and SiLU(1) = sigmoid(1)."""
        self.assertEqual(activation.silu(0.0), 0.0)
        self.assertAlmostEqual(activation.silu(1.0), 0.7310585786300049)

    def test_hardswish_values(self) -> None:
        """Hardswish is x * relu6(x + 3) / 6: zero below -3, identity above 3."""
        self.assertEqual(activation.hardswish(0.0), 0.0)
        self.assertAlmostEqual(activation.hardswish(1.0), 2.0 / 3.0)
        self.assertEqual(activation.hardswish(-3.0), 0.0)
        self.assertEqual(activation.hardswish(-5.0), 0.0)
        self.assertEqual(activation.hardswish(3.0), 3.0)
        self.assertEqual(activation.hardswish(4.0), 4.0)

    def test_sigmoid_values(self) -> None:
        """sigmoid(0) = 0.5; large inputs approach 1."""
        self.assertEqual(activation.sigmoid(0.0), 0.5)
        self.assertAlmostEqual(activation.sigmoid(1.0), 0.7310585786300049)
        self.assertGreater(activation.sigmoid(20.0), 0.999)


class TableTest(unittest.TestCase):
    """256-entry INT8 tables indexed by q + 128."""

    def test_table_shape(self) -> None:
        """256 entries; q = 0 maps to 0 for SiLU and hardswish, to one half for sigmoid."""
        self.assertEqual(len(activation.silu_table()), 256)
        self.assertEqual(activation.silu_table()[128], 0)
        self.assertEqual(activation.hardswish_table()[128], 0)
        self.assertEqual(activation.sigmoid_table()[128], 64)

    def test_lookup_values(self) -> None:
        """At 5 fractional bits in and out (sigmoid: 7 out), values rounded to output LSBs."""
        self.assertEqual(activation.silu_i8([32]), [23])
        self.assertEqual(activation.hardswish_i8([0, 32, -32, 96, -96]), [0, 21, -11, 96, 0])
        self.assertEqual(activation.sigmoid_i8([0, 32, -32]), [64, 94, 34])

    def test_saturates(self) -> None:
        """An output beyond INT8 clips: sigmoid(127) * 128 rounds to 128."""
        self.assertEqual(activation.sigmoid_i8([127], in_frac_bits=0), [127])
        self.assertEqual(activation.silu_i8([127], in_frac_bits=0, out_frac_bits=7), [127])

    def test_within_half_an_lsb_everywhere(self) -> None:
        """Every INT8 input is within half an LSB of the clipped real value."""
        for frac_in, frac_out in ((5, 5), (3, 6), (0, 7), (7, 0), (5, 7)):
            for lut, ref in (
                (activation.silu_i8, activation.silu_ref),
                (activation.hardswish_i8, activation.hardswish_ref),
                (activation.sigmoid_i8, activation.sigmoid_ref),
            ):
                got = lut(ALL_INT8, frac_in, frac_out)
                real = ref(ALL_INT8, frac_in, frac_out)
                worst = max(abs(g - r) for g, r in zip(got, real, strict=True))
                self.assertLessEqual(worst, 0.5 + 1e-9, (lut.__name__, frac_in, frac_out))

    def test_rejects_bad_arguments(self) -> None:
        """Fractional bits must be 0..7 and inputs INT8."""
        with self.assertRaisesRegex(ValueError, "in_frac_bits must be 0..7"):
            activation.hardswish_table(in_frac_bits=8)
        with self.assertRaisesRegex(ValueError, "out_frac_bits must be 0..7"):
            activation.silu_table(out_frac_bits=-1)
        with self.assertRaisesRegex(ValueError, "x holds 128"):
            activation.sigmoid_i8([128])
        with self.assertRaisesRegex(ValueError, "x holds -129"):
            activation.silu_ref([-129])


if __name__ == "__main__":
    unittest.main()
