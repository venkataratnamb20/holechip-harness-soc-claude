"""Unit tests for npu_golden.gemm: INT8 and packed INT4-weight matrix products."""

from __future__ import annotations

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


class GemmW4A8GroupedTest(unittest.TestCase):
    """INT8 activations x packed INT4 weights with a UINT8 scale per group of K (REQ-NUM-002)."""

    def test_hand_example(self) -> None:
        """Groups of two: (1 - 2) * 3 + (6 - 8) * 5 = -13."""
        packed = gemm.pack_int4([1, -1, 2, -2])
        result = gemm.gemm_w4a8_grouped([[1, 2, 3, 4]], packed, [[3], [5]], 1, group=2)
        self.assertEqual(result, [[-13]])

    def test_matches_the_scaled_reference(self) -> None:
        """The integer product equals the float reference of the same scaled sum."""
        a = [[-128, 127, 5, -7], [0, 1, -1, 2]]
        weights = [[-8, 7], [3, -2], [1, 0], [-5, 4]]
        scales = [[255, 1], [0, 17]]
        packed = gemm.pack_int4([w for row in weights for w in row])
        got = gemm.gemm_w4a8_grouped(a, packed, scales, 2, group=2)
        self.assertEqual(got, gemm.gemm_grouped_ref(a, weights, scales, 2))

    def test_group_accumulator_width(self) -> None:
        """One group of 32 needs 24 bits; K = 8192 in groups of 32 fits INT32 exactly."""
        self.assertEqual(gemm.required_group_acc_bits(32, 32), 24)
        self.assertEqual(gemm.required_group_acc_bits(8192, 32), 32)
        with self.assertRaisesRegex(ValueError, "multiple of the group"):
            gemm.required_group_acc_bits(33, 32)

    def test_rejects_bad_groups_and_scales(self) -> None:
        """K must divide into groups; scales must be groups x N UINT8 values."""
        with self.assertRaisesRegex(ValueError, "multiple of the group"):
            gemm.gemm_w4a8_grouped([[1, 1, 1]], gemm.pack_int4([1, 1, 1]), [[1]], 1, group=2)
        packed = gemm.pack_int4([1, 1])
        with self.assertRaisesRegex(ValueError, "scales must be 1 x 1"):
            gemm.gemm_w4a8_grouped([[1, 1]], packed, [[1], [1]], 1, group=2)
        with self.assertRaisesRegex(ValueError, "scales holds 256"):
            gemm.gemm_w4a8_grouped([[1, 1]], packed, [[256]], 1, group=2)
        with self.assertRaisesRegex(ValueError, "n must be >= 1"):
            gemm.gemm_w4a8_grouped([[1, 1]], packed, [[1]], 0, group=2)

    def test_accumulator_too_narrow(self) -> None:
        """A 20-bit accumulator cannot hold one scaled group of 32."""
        packed = gemm.pack_int4([1] * 32)
        with self.assertRaisesRegex(OverflowError, "needs 24 bits"):
            gemm.gemm_w4a8_grouped([[1] * 32], packed, [[1]], 1, group=32, acc_bits=20)


class GemmW4A8PilotTest(unittest.TestCase):
    """The pilot tile's W4A8 MAC with a 24-bit accumulator (REQ-NUM-008)."""

    def test_extremes_of_the_pilot_width(self) -> None:
        """K = 32 (the pilot FFN) at the extreme product fits 24 bits."""
        result = gemm.gemm_w4a8_pilot([[-128] * 32], gemm.pack_int4([-8] * 32), 1)
        self.assertEqual(result, [[32 * 1024]])

    def test_accumulator_is_24_bits(self) -> None:
        """K = 8192 needs 25 bits and is refused."""
        k = 8192
        with self.assertRaisesRegex(OverflowError, "the accumulator has 24"):
            gemm.gemm_w4a8_pilot([[1] * k], gemm.pack_int4([1] * k), 1)


class ProductionSizeTest(unittest.TestCase):
    """GEMM vectors reach the production reduction lengths (template version 3)."""

    def test_vectors_include_production_reductions(self) -> None:
        """The first vectors of each GEMM case reduce over LONG_K, the rest over 1..16."""
        for name in ("gemm_i8", "gemm_w4a8"):
            case = next(c for c in vectors.CASES if c.name == name)
            count = len(vectors.LONG_K) + 2
            records, worst = vectors.generate(case, count, 1)
            reductions = [len(r["in"]["a"][0]) for r in records]
            self.assertEqual(reductions[: len(vectors.LONG_K)], list(vectors.LONG_K), name)
            self.assertTrue(all(k <= 16 for k in reductions[len(vectors.LONG_K) :]), name)
            self.assertEqual(worst, 0.0, name)

    def test_the_longest_reduction_fits_the_accumulator(self) -> None:
        """INT32 holds an INT8 dot product of the longest production reduction."""
        self.assertLessEqual(gemm.required_acc_bits(max(vectors.LONG_K)), 32)

    def test_grouped_vectors_include_the_int32_edge(self) -> None:
        """Vector 0 is the worst case at K = 8,192: 2,139,095,040 fits INT32 exactly."""
        case = next(c for c in vectors.CASES if c.name == "gemm_w4a8_grouped")
        records, worst = vectors.generate(case, len(vectors.LONG_K) + 2, 1)
        reductions = [len(r["in"]["a"][0]) for r in records]
        self.assertEqual(reductions[: len(vectors.LONG_K) + 1], [8192, *vectors.LONG_K])
        self.assertEqual(records[0]["out"], [[8192 * 1024 * 255] * 2])
        self.assertLess(8192 * 1024 * 255, 2**31)
        self.assertEqual(worst, 0.0)


class GroupScaleTest(unittest.TestCase):
    """encode_group_scales: UINT8 group scales relative to the column's largest."""

    def test_largest_scale_is_255(self) -> None:
        """The column scale is max / 255 and the largest group encodes as 255."""
        codes, column = gemm.encode_group_scales([0.02, 0.01, 0.005])
        self.assertEqual(codes, [255, 128, 64])
        self.assertAlmostEqual(column, 0.02 / 255)

    def test_error_within_the_specified_spread(self) -> None:
        """A 16 x spread keeps every decoded scale within 3.2 %."""
        scales = [1.0 / 16 ** (i / 100) for i in range(101)]
        codes, column = gemm.encode_group_scales(scales)
        self.assertLessEqual(gemm.group_scale_error(scales, codes, column), 0.032)
        self.assertGreaterEqual(min(codes), 16)

    def test_rejects_bad_columns(self) -> None:
        """Empty columns, non-positive scales and spreads above 16 x."""
        for scales in ([], [0.0, 1.0], [1.0, 0.05]):
            with self.assertRaises(ValueError):
                gemm.encode_group_scales(scales)


class ProbabilityValueTest(unittest.TestCase):
    """gemm_pv_u16: UINT16 probabilities times INT8 values."""

    def test_two_byte_passes_are_exact(self) -> None:
        """256 x (high bytes @ V) + (low bytes @ V) equals the product."""
        p = [[40000, 20000, 5536], [1, 65535, 0]]
        v = [[-128, 127], [5, -6], [100, 1]]
        high, low = gemm.split_u16(p)
        hi = gemm.gemm_i8(high, v, a_bits=9)
        lo = gemm.gemm_i8(low, v, a_bits=9)
        want = [
            [256 * a + b for a, b in zip(r1, r2, strict=True)]
            for r1, r2 in zip(hi, lo, strict=True)
        ]
        self.assertEqual(gemm.gemm_pv_u16(p, v), want)

    def test_production_row_fits_int32(self) -> None:
        """A 4,096-long probability row summing to one needs 25 bits, not K worst cases."""
        p = [[16] * 4096]
        v = [[-128]] * 4096
        self.assertEqual(gemm.gemm_pv_u16(p, v), [[16 * 4096 * -128]])

    def test_accumulator_checked_on_the_row_sum(self) -> None:
        """A row that sums far above one does not fit a 24-bit accumulator."""
        with self.assertRaises(OverflowError):
            gemm.gemm_pv_u16([[65535] * 8], [[1]] * 8, acc_bits=24)

    def test_rejects_bad_inputs(self) -> None:
        """Values outside UINT16 or INT8 and mismatched shapes."""
        for p, v in (([[70000]], [[1]]), ([[-1]], [[1]]), ([[1]], [[200]]), ([[1, 2]], [[1]])):
            with self.assertRaises(ValueError):
                gemm.gemm_pv_u16(p, v)

    def test_vectors_reach_the_production_context(self) -> None:
        """The first two vectors reduce over 4,096 and 4,034 probabilities."""
        case = next(c for c in vectors.CASES if c.name == "gemm_pv_u16")
        records, worst = vectors.generate(case, 3, 1)
        self.assertEqual([len(r["in"]["p"][0]) for r in records[:2]], [4096, 4034])
        self.assertEqual(worst, 0.0)
