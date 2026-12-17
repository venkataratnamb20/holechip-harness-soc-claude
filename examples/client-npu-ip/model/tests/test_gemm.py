"""Unit tests for npu_golden.gemm: integer modes, 16-bit attention operands and FP16."""

from __future__ import annotations

import struct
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


class GemmW4A16Test(unittest.TestCase):
    """16-bit activations x packed INT4 weights (REQ-NUM-003), 48-bit read-out."""

    def test_matches_the_unpacked_product(self) -> None:
        """The W4A16 product equals the integer product with the unpacked weights."""
        a = [[32767, -32768, 1000], [-1, 2, -3]]
        weights = [[7, -8], [-8, 7], [1, 0]]
        packed = gemm.pack_int4([w for row in weights for w in row])
        expected = gemm.gemm_i8(a, weights, a_bits=16, b_bits=4)
        self.assertEqual(gemm.gemm_w4a16(a, packed, n=2), expected)
        first = [32767 * 7 + 32768 * 8 + 1000, -32767 * 8 - 32768 * 7]
        self.assertEqual(expected, [first, [-7 - 16 - 3, 8 + 14]])

    def test_the_longest_reduction_fits_the_read_out(self) -> None:
        """K = 8192 needs 33 bits: the 48-bit read-out holds it without a K split."""
        self.assertEqual(gemm.required_acc_bits(8192, 16, 4), 33)
        a = [[-32768] * 8192]
        packed = gemm.pack_int4([-8] * 8192)
        self.assertEqual(gemm.gemm_w4a16(a, packed, n=1), [[8192 * 262144]])

    def test_refuses_an_accumulator_that_is_too_narrow(self) -> None:
        """A 32-bit accumulator cannot hold K = 8192 of INT16 x INT4."""
        with self.assertRaisesRegex(OverflowError, "needs 33 bits"):
            gemm.gemm_w4a16([[1] * 8192], gemm.pack_int4([1] * 8192), n=1, acc_bits=32)

    def test_rejects_activations_outside_int16(self) -> None:
        """Activations are signed 16-bit."""
        with self.assertRaisesRegex(ValueError, "outside INT16"):
            gemm.gemm_w4a16([[32768]], gemm.pack_int4([1]), n=1)

    def test_rejects_a_bad_width(self) -> None:
        """The output width must be at least 1."""
        with self.assertRaisesRegex(ValueError, "n must be >= 1"):
            gemm.gemm_w4a16([[1]], bytes([1]), n=0)


class GroupedW4A16Test(unittest.TestCase):
    """Group-scaled INT4 weights: one 15-bit scale per 128 weights along K."""

    def test_applies_one_scale_per_group(self) -> None:
        """Two groups of two weights: each partial sum takes its group's scale."""
        a = [[1, 2, 3, 4]]
        weights = [[1], [-1], [2], [-2]]
        packed = gemm.pack_int4([w for row in weights for w in row])
        out = gemm.gemm_w4a16_grouped(a, packed, [[5], [7]], n=1, group=2)
        self.assertEqual(out, [[5 * (1 - 2) + 7 * (6 - 8)]])
        self.assertEqual(out, [[round(v) for v in gemm.grouped_ref(a, weights, [[5], [7]], 2)[0]]])

    def test_the_production_reduction_fits_48_bits(self) -> None:
        """K = 8192 in groups of 128 needs 47 bits; the worst case is exact."""
        self.assertEqual(gemm.grouped_acc_bits(8192), 47)
        a = [[-32768] * 8192]
        packed = gemm.pack_int4([-8] * 8192)
        scales = [[32767] for _ in range(64)]
        self.assertEqual(gemm.gemm_w4a16_grouped(a, packed, scales, n=1), [[8192 * 262144 * 32767]])

    def test_refuses_bad_scales_and_shapes(self) -> None:
        """Scales are 1..32767, one row per group; a narrow accumulator is refused."""
        packed = gemm.pack_int4([1, 1])
        with self.assertRaisesRegex(ValueError, "outside 1..32767"):
            gemm.gemm_w4a16_grouped([[1, 1]], packed, [[0]], n=1)
        with self.assertRaisesRegex(ValueError, "scales must be 1 x 1"):
            gemm.gemm_w4a16_grouped([[1, 1]], packed, [[1], [1]], n=1)
        with self.assertRaisesRegex(OverflowError, "the accumulator has 32"):
            gemm.gemm_w4a16_grouped(
                [[1] * 8192], gemm.pack_int4([1] * 8192), [[1]] * 64, 1, acc_bits=32
            )
        with self.assertRaisesRegex(ValueError, "group must be >= 1"):
            gemm.grouped_acc_bits(8, 0)
        with self.assertRaisesRegex(ValueError, "k must be >= 1"):
            gemm.grouped_acc_bits(0)


class GemmI16Test(unittest.TestCase):
    """16-bit attention operands in four byte passes."""

    def test_byte_passes_equal_the_exact_product(self) -> None:
        """Signed and unsigned operands at their extremes give the exact product."""
        a = [[-32768, 32767, -1, 255]]
        b = [[-32768, 1], [32767, -1], [-256, 300], [-1, -32768]]
        expected = [[sum(x * row[j] for x, row in zip(a[0], b, strict=True)) for j in range(2)]]
        self.assertEqual(gemm.gemm_i16(a, b), expected)
        probs = [[65535, 0, 256, 1]]
        expected_u = [
            [sum(x * row[j] for x, row in zip(probs[0], b, strict=True)) for j in range(2)]
        ]
        self.assertEqual(gemm.gemm_i16(probs, b, a_unsigned=True), expected_u)

    def test_refuses_out_of_range_operands(self) -> None:
        """INT16 queries, UINT16 probabilities and INT16 keys or values only."""
        with self.assertRaisesRegex(ValueError, "outside INT16"):
            gemm.gemm_i16([[65535]], [[1]])
        with self.assertRaisesRegex(ValueError, "outside UINT16"):
            gemm.gemm_i16([[-1]], [[1]], a_unsigned=True)
        with self.assertRaisesRegex(ValueError, "inner dimensions differ"):
            gemm.gemm_i16([[1, 2]], [[1]])
        with self.assertRaisesRegex(OverflowError, "the accumulator has 40"):
            gemm.gemm_i16([[1] * 1086], [[1]] * 1086, a_unsigned=True, acc_bits=40)


class GemmFp16Test(unittest.TestCase):
    """FP16 operands, binary32 accumulation in the fixed pair-and-column order."""

    @staticmethod
    def _f32(bits: int) -> float:
        return struct.unpack("<f", struct.pack("<I", bits))[0]

    def test_small_products_are_exact(self) -> None:
        """1.5 x 2 + 0.25 x 4 = 4 exactly."""
        h = gemm.f16_bits
        out = gemm.gemm_fp16([[h(1.5), h(0.25)]], [[h(2.0)], [h(4.0)]])
        self.assertEqual(self._f32(out[0][0]), 4.0)

    def test_the_summation_order_is_defined(self) -> None:
        """Pairs round first: (2**24 + 1) + (1 - 1) differs from left-to-right order."""
        h = gemm.f16_bits
        # Products 2048 * 8192 = 2**24, 1, 1, -1: pair sums f32(2**24 + 1) = 2**24 and 0.
        a = [[h(2048.0), h(1.0), h(1.0), h(-1.0)]]
        b = [[h(8192.0)], [h(1.0)], [h(1.0)], [h(1.0)]]
        self.assertEqual(self._f32(gemm.gemm_fp16(a, b)[0][0]), 2.0**24)
        self.assertLessEqual(
            gemm.fp16_dot_error(a[0], [r[0] for r in b], gemm.gemm_fp16(a, b)[0][0]), 2**-24
        )

    def test_tiles_add_in_the_read_out(self) -> None:
        """A 65-long reduction is one full tile plus a tail tile; ones sum to 65."""
        h = gemm.f16_bits
        out = gemm.gemm_fp16([[h(1.0)] * 65], [[h(1.0)]] * 65)
        self.assertEqual(self._f32(out[0][0]), 65.0)

    def test_refuses_non_finite_and_bad_patterns(self) -> None:
        """Infinities, NaNs and values beyond 16 bits are refused; overflow is reported."""
        with self.assertRaisesRegex(ValueError, "infinity or a NaN"):
            gemm.gemm_fp16([[0x7C00]], [[0x3C00]])
        with self.assertRaisesRegex(ValueError, "not a 16-bit pattern"):
            gemm.f16_value(0x10000)
        with self.assertRaisesRegex(ValueError, "inner dimensions differ"):
            gemm.gemm_fp16([[0x3C00, 0x3C00]], [[0x3C00]])
        self.assertEqual(gemm.fp16_dot_error([0], [0], 0), 0.0)

    def test_binary16_extremes_cannot_overflow_binary32(self) -> None:
        """65504**2 * 8192 is far below the binary32 maximum, so no FP16 GEMM overflows."""
        big = gemm.f16_bits(65504.0)
        out = gemm.gemm_fp16([[big] * 128], [[big]] * 128)
        self.assertLess(self._f32(out[0][0]), 3.4e38)


class ProductionSizeTest(unittest.TestCase):
    """GEMM vectors reach the production reduction lengths (template version 3)."""

    def test_vectors_include_production_reductions(self) -> None:
        """The first vectors of each GEMM case reduce over LONG_K, the rest over 1..16."""
        for name in ("gemm_i8", "gemm_w4a8", "gemm_w4a16", "gemm_w4a16_grouped"):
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

    def test_attention_vectors_reach_the_longest_context(self) -> None:
        """The 16-bit attention case starts with P.V over the longest context."""
        case = next(c for c in vectors.CASES if c.name == "gemm_i16")
        records, _ = vectors.generate(case, 2, 1)
        self.assertEqual([len(r["in"]["a"][0]) for r in records], list(vectors.ATTN_K))
        self.assertTrue(records[0]["in"]["a_unsigned"])
