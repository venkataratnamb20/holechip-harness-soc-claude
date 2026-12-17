"""Unit tests for npu_golden.quant: ranges, rounding, quantisation and requantisation."""

from __future__ import annotations

import unittest
from fractions import Fraction

from npu_golden import quant


class IntRangeTest(unittest.TestCase):
    """Integer ranges of signed and unsigned formats."""

    def test_common_formats(self) -> None:
        """INT4, INT8, UINT8 and INT32 have their usual limits."""
        self.assertEqual(quant.int_range(4), (-8, 7))
        self.assertEqual(quant.int_range(8), (-128, 127))
        self.assertEqual(quant.int_range(8, signed=False), (0, 255))
        self.assertEqual(quant.int_range(32), (-(2**31), 2**31 - 1))

    def test_rejects_too_few_bits(self) -> None:
        """A signed format needs two bits and an unsigned one bit."""
        with self.assertRaisesRegex(ValueError, "at least 2 bits"):
            quant.int_range(1)
        with self.assertRaisesRegex(ValueError, "at least 1 bit"):
            quant.int_range(0, signed=False)


class SaturateTest(unittest.TestCase):
    """Clamping to a format's range."""

    def test_clamps_both_ends(self) -> None:
        """Values beyond the range stick to its ends; values inside pass."""
        self.assertEqual(quant.saturate(300, 8), 127)
        self.assertEqual(quant.saturate(-300, 8), -128)
        self.assertEqual(quant.saturate(5, 8), 5)
        self.assertEqual(quant.saturate(-1, 8, signed=False), 0)


class RoundingTest(unittest.TestCase):
    """Exact rounding of fractions."""

    def test_half_even(self) -> None:
        """Ties go to the even neighbour; other values to the nearest."""
        cases = {
            Fraction(5, 2): 2,
            Fraction(7, 2): 4,
            Fraction(-5, 2): -2,
            Fraction(-7, 2): -4,
            Fraction(26, 10): 3,
            Fraction(24, 10): 2,
            Fraction(-26, 10): -3,
            Fraction(3): 3,
        }
        for value, expected in cases.items():
            self.assertEqual(quant.round_half_even(value), expected, value)

    def test_half_away(self) -> None:
        """Ties go away from zero; other values to the nearest."""
        cases = {
            Fraction(5, 2): 3,
            Fraction(-5, 2): -3,
            Fraction(24, 10): 2,
            Fraction(-24, 10): -2,
            Fraction(0): 0,
        }
        for value, expected in cases.items():
            self.assertEqual(quant.round_half_away(value), expected, value)


class QuantizeTest(unittest.TestCase):
    """Float to integer and back."""

    def test_quantize_rounds_and_saturates(self) -> None:
        """Scale, round with the chosen mode, then saturate."""
        self.assertEqual(quant.quantize(1.25, 0.5), 2)
        self.assertEqual(quant.quantize(1.25, 0.5, rounding="away"), 3)
        self.assertEqual(quant.quantize(0.26, 0.1), 3)
        self.assertEqual(quant.quantize(1000.0, 0.5), 127)
        self.assertEqual(quant.quantize(-0.5, 0.25, bits=4), -2)
        self.assertEqual(quant.quantize(3.0, 1.0, bits=8, signed=False), 3)

    def test_quantize_rejects_bad_arguments(self) -> None:
        """The scale must be positive and the rounding mode known."""
        with self.assertRaisesRegex(ValueError, "scale must be > 0"):
            quant.quantize(1.0, 0.0)
        with self.assertRaisesRegex(ValueError, "rounding must be"):
            quant.quantize(1.0, 1.0, rounding="up")

    def test_dequantize(self) -> None:
        """Integer times scale."""
        self.assertEqual(quant.dequantize(-3, 0.5), -1.5)


class MultiplierTest(unittest.TestCase):
    """Fixed-point encoding of a real rescale factor."""

    def test_encodes_with_a_31_bit_mantissa(self) -> None:
        """The encoded factor m / 2**shift is within 2**-31 (relative) of the real one."""
        for real in (0.5, 0.75, 0.0123, 1.0, 3.5, 1e-6):
            multiplier, shift = quant.quantize_multiplier(real)
            self.assertGreaterEqual(multiplier, 2**30)
            self.assertLess(multiplier, 2**31)
            self.assertGreaterEqual(shift, 0)
            approx = Fraction(multiplier, 2**shift)
            self.assertLessEqual(abs(approx - Fraction(real)), Fraction(real) / 2**31)

    def test_rounding_up_to_the_next_power_of_two(self) -> None:
        """A mantissa that rounds to 2**31 moves to the next exponent."""
        real = 1.0 - 2.0**-40
        self.assertEqual(quant.quantize_multiplier(real), (2**30, 30))

    def test_rejects_out_of_range_factors(self) -> None:
        """Only 0 < real < 2**31 can be encoded."""
        for bad in (0.0, -1.0, 2.0**31):
            with self.assertRaisesRegex(ValueError, "0 < real < 2"):
                quant.quantize_multiplier(bad)


class RequantizeTest(unittest.TestCase):
    """Integer rescaling of accumulators."""

    def test_rounding_shift_rounds_half_away(self) -> None:
        """Division by a power of two with ties away from zero."""
        self.assertEqual(quant.rounding_shift(5, 1), 3)
        self.assertEqual(quant.rounding_shift(-5, 1), -3)
        self.assertEqual(quant.rounding_shift(4, 2), 1)
        self.assertEqual(quant.rounding_shift(-6, 2), -2)
        self.assertEqual(quant.rounding_shift(7, 0), 7)
        with self.assertRaisesRegex(ValueError, "shift must be >= 0"):
            quant.rounding_shift(1, -1)

    def test_gemmlowp_high_multiply(self) -> None:
        """SaturatingRoundingDoublingHighMul: ties towards plus infinity, one overflow case."""
        srdhm = quant.saturating_rounding_doubling_high_mul
        self.assertEqual(srdhm(1, 1 << 30), 1)  # +0.5 -> 1
        self.assertEqual(srdhm(-1, 1 << 30), 0)  # -0.5 -> 0
        self.assertEqual(srdhm(-3, 1 << 30), -1)  # -1.5 -> -1
        self.assertEqual(srdhm(1 << 30, 1 << 30), 1 << 29)
        self.assertEqual(srdhm(-(2**31), -(2**31)), 2**31 - 1)
        with self.assertRaisesRegex(ValueError, "INT32"):
            srdhm(2**31, 1)

    def test_gemmlowp_divide_by_power_of_two(self) -> None:
        """RoundingDivideByPOT: ties away from zero."""
        rdbpot = quant.rounding_divide_by_pot
        self.assertEqual(rdbpot(3, 1), 2)
        self.assertEqual(rdbpot(-3, 1), -2)
        self.assertEqual(rdbpot(-2, 1), -1)
        self.assertEqual(rdbpot(5, 2), 1)
        self.assertEqual(rdbpot(-6, 2), -2)
        self.assertEqual(rdbpot(7, 0), 7)
        with self.assertRaisesRegex(ValueError, "exponent"):
            rdbpot(1, 32)

    def test_two_roundings_differ_from_one(self) -> None:
        """A factor of 1/4 rounds 1 to 1 (TFLM) where one rounding gives 0.

        1/4 is 1/2 after the high multiply's rounding to halves, and the shift
        rounds that away from zero: the 0.75 LSB worst case at a right shift of 1.
        """
        multiplier, shift = quant.quantize_multiplier(0.25)
        self.assertEqual(quant.requantize(1, multiplier, shift), 1)
        self.assertEqual(quant.rounding_shift(multiplier, shift), 0)
        self.assertEqual(quant.requantize_error_bound(shift), 0.75)
        self.assertEqual(quant.requantize_error_bound(31), 0.5)
        self.assertAlmostEqual(quant.requantize_error_bound(40), 0.5 + 2**-10)

    def test_requantize_rejects_unsupported_factors(self) -> None:
        """Factors of one or more, and bad mantissas, are refused (CPU fallback)."""
        with self.assertRaisesRegex(ValueError, "shift"):
            quant.requantize(1, *quant.quantize_multiplier(1.0))
        with self.assertRaisesRegex(ValueError, "multiplier"):
            quant.requantize(1, 5, 31)

    def test_requantize_scales_offsets_and_saturates(self) -> None:
        """Acc * m / 2**shift, rounded, plus the zero point, saturated."""
        multiplier, shift = quant.quantize_multiplier(0.25)
        self.assertEqual(quant.requantize(10, multiplier, shift), 3)
        self.assertEqual(quant.requantize(-10, multiplier, shift), -3)
        self.assertEqual(quant.requantize(10, multiplier, shift, zero_point=100), 103)
        self.assertEqual(quant.requantize(10_000, multiplier, shift), 127)
        self.assertEqual(quant.requantize(-10, multiplier, shift, bits=8, signed=False), 0)
