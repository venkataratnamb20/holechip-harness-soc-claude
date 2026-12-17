"""Unit tests for npu_golden.gemm: INT8 and packed INT4-weight matrix products."""

from __future__ import annotations

import random
import unittest

from npu_golden import gemm, vectors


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


class Int4Test(unittest.TestCase):
    """Packing two signed 4-bit weights per byte."""

    def test_pack_low_nibble_first(self) -> None:
        """Value 1 then -1 packs to 0xF1; an odd count pads with zero."""
        self.assertEqual(gemm.pack_int4([1, -1]), bytes([0xF1]))
        self.assertEqual(gemm.pack_int4([-8, 7, 3]), bytes([0x78, 0x03]))

    def test_unpack_round_trip(self) -> None:
        """Unpacking returns the packed values."""
        values = [-8, -1, 0, 1, 7, 3, -5]
        self.assertEqual(gemm.unpack_int4(gemm.pack_int4(values), len(values)), values)

    def test_pack_rejects_out_of_range(self) -> None:
        """Only -8..7 fits a signed nibble."""
        with self.assertRaisesRegex(ValueError, "values holds 8"):
            gemm.pack_int4([8])

    def test_unpack_rejects_too_many_values(self) -> None:
        """A byte holds two values."""
        with self.assertRaisesRegex(ValueError, "3 values do not fit in 1 bytes"):
            gemm.unpack_int4(bytes([0]), 3)

    def test_w4a8_matches_the_unpacked_product(self) -> None:
        """The W4A8 product equals the INT8 product with the unpacked weights."""
        a = [[10, -20, 30], [1, 2, 3]]
        weights = [[1, -2], [3, -4], [7, -8]]
        packed = gemm.pack_int4([w for row in weights for w in row])
        self.assertEqual(gemm.gemm_w4a8(a, packed, n=2), gemm.gemm_i8(a, weights, b_bits=4))

    def test_w4a8_rejects_a_bad_width(self) -> None:
        """The output width must be at least 1."""
        with self.assertRaisesRegex(ValueError, "n must be >= 1"):
            gemm.gemm_w4a8([[1]], bytes([1]), n=0)


class ProductionSizeTest(unittest.TestCase):
    """GEMM vectors reach the production reduction lengths (template version 3)."""

    def test_vectors_include_production_reductions(self) -> None:
        """The first GEMM vectors reduce over LONG_K, the rest over 1..16."""
        case = next(c for c in vectors.CASES if c.name == "gemm_i8")
        count = len(vectors.LONG_K) + 2
        records, worst = vectors.generate(case, count, 1)
        reductions = [len(r["in"]["a"][0]) for r in records]
        self.assertEqual(reductions[: len(vectors.LONG_K)], list(vectors.LONG_K))
        self.assertTrue(all(k <= 16 for k in reductions[len(vectors.LONG_K) :]))
        self.assertEqual(worst, 0.0)

    def test_the_longest_reduction_fits_the_accumulator(self) -> None:
        """INT32 holds an INT8 dot product of the longest production reduction."""
        self.assertLessEqual(gemm.required_acc_bits(max(vectors.LONG_K)), 32)


class FoldedDotTest(unittest.TestCase):
    """Accumulation in 64-term passes, as the array and its accumulator buffer do."""

    def test_equals_the_direct_sum(self) -> None:
        """Folding never changes an exact integer sum."""
        rng = random.Random(21)
        for length in (1, 63, 64, 65, 1800, 4608):
            a = [rng.randint(-128, 127) for _ in range(length)]
            b = [rng.randint(-128, 127) for _ in range(length)]
            total, running = gemm.folded_dot_i8(a, b)
            self.assertEqual(total, gemm.gemm_i8([a], [[v] for v in b])[0][0])
            self.assertEqual(len(running), -(-length // 64))

    def test_worst_case_stays_inside_int32_at_every_pass(self) -> None:
        """4,608 products of -128 x -128 never leave INT32; 72 passes of 64 terms."""
        total, running = gemm.folded_dot_i8([-128] * 4608, [-128] * 4608)
        self.assertEqual(total, 4608 * 16384)
        self.assertEqual(len(running), 72)
        self.assertEqual(running, sorted(running))

    def test_a_narrow_accumulator_overflows(self) -> None:
        """A 24-bit accumulator overflows on the production worst case."""
        with self.assertRaises(OverflowError):
            gemm.folded_dot_i8([-128] * 4608, [-128] * 4608, acc_bits=24)

    def test_rejects_bad_operands(self) -> None:
        """Different lengths, an empty product, a zero fold or values outside INT8 raise."""
        for args in (([1], [1, 2]), ([], []), ([300], [1])):
            with self.assertRaises(ValueError):
                gemm.folded_dot_i8(*args)
        with self.assertRaises(ValueError):
            gemm.folded_dot_i8([1], [1], rows=0)
