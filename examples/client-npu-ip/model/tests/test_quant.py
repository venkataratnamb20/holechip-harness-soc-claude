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

    def test_requantize_scales_offsets_and_saturates(self) -> None:
        """Acc * m / 2**shift, rounded, plus the zero point, saturated."""
        multiplier, shift = quant.quantize_multiplier(0.25)
        self.assertEqual(quant.requantize(10, multiplier, shift), 3)
        self.assertEqual(quant.requantize(-10, multiplier, shift), -3)
        self.assertEqual(quant.requantize(10, multiplier, shift, zero_point=100), 103)
        self.assertEqual(quant.requantize(10_000, multiplier, shift), 127)
        self.assertEqual(quant.requantize(-10, multiplier, shift, bits=8, signed=False), 0)


class RequantizeChannelsTest(unittest.TestCase):
    """Per-channel read-out of 48-bit accumulators to INT8 or INT16."""

    def test_each_channel_has_its_own_scale(self) -> None:
        """Channel scales of 1/4 and 1/2 round each value with its own pair."""
        (m1, s1), (m2, s2) = quant.quantize_multiplier(0.25), quant.quantize_multiplier(0.5)
        self.assertEqual(quant.requantize_channels([10, 10], [m1, m2], [s1, s2], bits=8), [3, 5])
        self.assertEqual(
            quant.requantize_channels([2**46, -(2**46)], [m1, m1], [s1 + 30, s1 + 30]),
            [16384, -16384],
        )
        self.assertEqual(quant.requantize_channels([2**40], [m1], [s1]), [32767])

    def test_rejects_bad_tables(self) -> None:
        """Lengths, the INT48 range, mantissas, shifts and widths are checked."""
        m, s = quant.quantize_multiplier(0.5)
        with self.assertRaisesRegex(ValueError, "one entry per channel"):
            quant.requantize_channels([1, 2], [m], [s])
        with self.assertRaisesRegex(ValueError, "bits must be 8 or 16"):
            quant.requantize_channels([1], [m], [s], bits=32)
        with self.assertRaisesRegex(ValueError, "outside INT48"):
            quant.requantize_channels([2**47], [m], [s])
        with self.assertRaisesRegex(ValueError, "every multiplier"):
            quant.requantize_channels([1], [1], [s])
        with self.assertRaisesRegex(ValueError, "every shift"):
            quant.requantize_channels([1], [m], [80])
