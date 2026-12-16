"""Unit tests for npu_golden.gemm: INT8 matrix products with checked accumulators."""

from __future__ import annotations

import unittest

from npu_golden import gemm


class AccumulatorWidthTest(unittest.TestCase):
    """Bits an accumulator needs for a dot product of length K."""

    def test_known_widths(self) -> None:
        """(-128) * (-128) needs 16 bits; each doubling of K adds about one bit."""
        self.assertEqual(gemm.required_acc_bits(1), 16)
        self.assertEqual(gemm.required_acc_bits(2), 17)
        self.assertEqual(gemm.required_acc_bits(4096), 28)
        self.assertEqual(gemm.required_acc_bits(4096, 8, 4), 24)

    def test_rejects_an_empty_dot_product(self) -> None:
        """K must be at least 1."""
        with self.assertRaisesRegex(ValueError, "k must be >= 1"):
            gemm.required_acc_bits(0)


class GemmI8Test(unittest.TestCase):
    """INT8 x INT8 -> INT32."""

    def test_small_product(self) -> None:
        """A 2x3 by 3x2 product equals the hand result."""
        a = [[1, -2, 3], [-128, 127, 0]]
        b = [[1, 0], [0, -1], [2, 1]]
        self.assertEqual(gemm.gemm_i8(a, b), [[7, 5], [-128, -127]])

    def test_extremes_fit_in_int32(self) -> None:
        """K = 4096 with every product at the maximum fits a 32-bit accumulator."""
        a = [[-128] * 4096]
        b = [[-128] for _ in range(4096)]
        self.assertEqual(gemm.gemm_i8(a, b), [[4096 * 16384]])

    def test_accumulator_too_narrow(self) -> None:
        """A 16-bit accumulator cannot hold a K = 2 dot product."""
        with self.assertRaisesRegex(OverflowError, "needs 17 bits"):
            gemm.gemm_i8([[1, 1]], [[1], [1]], acc_bits=16)

    def test_rejects_values_out_of_range(self) -> None:
        """Operands must fit their formats."""
        with self.assertRaisesRegex(ValueError, "a holds 128"):
            gemm.gemm_i8([[128]], [[1]])
        with self.assertRaisesRegex(ValueError, "b holds -9"):
            gemm.gemm_i8([[1]], [[-9]], b_bits=4)

    def test_rejects_bad_shapes(self) -> None:
        """Rows must be equal and inner dimensions must match."""
        with self.assertRaisesRegex(ValueError, "a must be a non-empty matrix"):
            gemm.gemm_i8([], [[1]])
        with self.assertRaisesRegex(ValueError, "a must be a non-empty matrix"):
            gemm.gemm_i8([[1, 2], [3]], [[1], [1]])
        with self.assertRaisesRegex(ValueError, "b must be a non-empty matrix"):
            gemm.gemm_i8([[1]], [[]])
        with self.assertRaisesRegex(ValueError, "inner dimensions differ: 2 != 1"):
            gemm.gemm_i8([[1, 2]], [[1]])

    def test_float_reference_agrees(self) -> None:
        """The float reference gives the same numbers for small integers."""
        a = [[3, -4], [5, 6]]
        b = [[1, 2], [-3, 4]]
        expected = [[float(v) for v in row] for row in gemm.gemm_i8(a, b)]
        self.assertEqual(gemm.gemm_ref(a, b), expected)
