"""Unit tests for npu_golden.gemm: INT8 matrix products with checked accumulators."""

from __future__ import annotations

import unittest

from npu_golden import gemm, softmax, vectors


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


class MixedWidthTest(unittest.TestCase):
    """Accumulator widths for unsigned activations (UINT8 image, UINT16 probabilities)."""

    def test_unsigned_operand_widths(self) -> None:
        """255 x (-128) needs 16 bits signed; 400 of them 25; UINT16 rows of 400 need 33."""
        self.assertEqual(gemm.required_acc_bits_mixed(1, 8, 8, a_signed=False), 16)
        self.assertEqual(gemm.required_acc_bits_mixed(400, 8, 8, a_signed=False), 25)
        self.assertEqual(gemm.required_acc_bits_mixed(400, 16, 8, a_signed=False), 33)
        self.assertEqual(gemm.required_acc_bits_mixed(4, 8, 8), gemm.required_acc_bits(4))

    def test_rejects_an_empty_dot_product(self) -> None:
        """K must be at least 1."""
        with self.assertRaises(ValueError):
            gemm.required_acc_bits_mixed(0, 8, 8, a_signed=False)


class AttentionValueTest(unittest.TestCase):
    """UINT16 probabilities times INT8 values in two UINT8 passes (C2PSA, 400 tokens)."""

    def test_two_passes_equal_the_exact_product(self) -> None:
        """High-byte and low-byte passes combine to the exact product."""
        p = [[65535, 0, 256], [1, 2, 3]]
        v = [[-128, 127], [5, -5], [1, 1]]
        self.assertEqual(gemm.gemm_u16i8(p, v), gemm.gemm_ref(p, v))
        hi, lo = gemm.u16_passes(p, v)
        self.assertEqual(
            [
                [(h << 8) + low for h, low in zip(hr, lr, strict=True)]
                for hr, lr in zip(hi, lo, strict=True)
            ],
            gemm.gemm_u16i8(p, v),
        )

    def test_each_pass_fits_int32_and_the_combine_40_bits(self) -> None:
        """At K = 400 each UINT8 pass needs 25 bits and the combine 33, within 32 and 40."""
        p = [[65535] * 400]
        v = [[-128] for _ in range(400)]
        self.assertEqual(gemm.gemm_u16i8(p, v), [[65535 * -128 * 400]])
        with self.assertRaises(OverflowError):
            gemm.gemm_u16i8(p, v, acc_bits=32)

    def test_probability_rows_from_the_softmax(self) -> None:
        """A softmax_i8_u16 row times a value column equals the exact weighted sum."""
        logits = list(range(-100, 100, 1))[:200] * 2
        probs = softmax.softmax_i8_u16(logits, 4)
        values = [[(i * 37) % 256 - 128] for i in range(len(probs))]
        got = gemm.gemm_u16i8([probs], values)
        self.assertEqual(got, [[sum(p * w[0] for p, w in zip(probs, values, strict=True))]])

    def test_rejects_values_outside_uint16(self) -> None:
        """Negative or 17-bit probabilities raise ValueError."""
        with self.assertRaises(ValueError):
            gemm.gemm_u16i8([[-1]], [[1]])
        with self.assertRaises(ValueError):
            gemm.gemm_u16i8([[65536]], [[1]])


class ProductionSizeTest(unittest.TestCase):
    """GEMM vectors reach the production reduction lengths (template version 3)."""

    def test_vectors_include_production_reductions(self) -> None:
        """The first vectors of gemm_i8 reduce over LONG_K; gemm_u16i8 over the attention rows."""
        case = next(c for c in vectors.CASES if c.name == "gemm_i8")
        count = len(vectors.LONG_K) + 2
        records, worst = vectors.generate(case, count, 1)
        reductions = [len(r["in"]["a"][0]) for r in records]
        self.assertEqual(reductions[: len(vectors.LONG_K)], list(vectors.LONG_K))
        self.assertTrue(all(k <= 16 for k in reductions[len(vectors.LONG_K) :]))
        self.assertEqual(worst, 0.0)
        wide = next(c for c in vectors.CASES if c.name == "gemm_u16i8")
        records, worst = vectors.generate(wide, 2, 1)
        self.assertEqual(len(records[0]["in"]["p"][0]), max(vectors.LONG_ROWS))
        self.assertEqual(worst, 0.0)

    def test_the_longest_reduction_fits_the_accumulator(self) -> None:
        """INT32 holds an INT8 dot product of the longest production reduction."""
        self.assertLessEqual(gemm.required_acc_bits(max(vectors.LONG_K)), 32)


if __name__ == "__main__":
    unittest.main()
