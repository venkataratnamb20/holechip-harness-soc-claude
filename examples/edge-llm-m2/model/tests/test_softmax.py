"""Unit tests for npu_golden.softmax: integer softmax with a base-2 exponent table."""

from __future__ import annotations

import math
import random
import unittest

from npu_golden import softmax, vectors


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

    def test_row_sum_stays_within_its_tolerance(self) -> None:
        """Probabilities of a row sum to one within (n / 2 + 1) output LSBs."""
        rng = random.Random(3)
        for n in (1, 5, 100, softmax.max_row_length(8)):
            logits = [rng.randint(-128, 127) for _ in range(n)]
            probs = softmax.softmax_i8(logits, 4)
            self.assertLessEqual(
                softmax.row_sum_error(probs, 8), softmax.row_sum_tolerance(n, 8), n
            )

    def test_rejects_rows_longer_than_the_output_allows(self) -> None:
        """A UINT8 row stops at 127 logits; longer rows need the UINT16 variant."""
        limit = softmax.max_row_length(8)
        self.assertEqual(len(softmax.softmax_i8([0] * limit)), limit)
        with self.assertRaisesRegex(ValueError, "128 logits .*127.*softmax_i8_u16"):
            softmax.softmax_i8([0] * (limit + 1))
        self.assertEqual(len(softmax.softmax_ref([0] * 4096)), 4096)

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


class LimitTest(unittest.TestCase):
    """Row-length limits and the row-sum tolerance."""

    def test_output_lsb_stays_below_half_of_one_over_the_row_length(self) -> None:
        """The longest row is the largest n with 2**-bits < 1 / (2 n)."""
        self.assertEqual(softmax.max_row_length(8), 127)
        self.assertEqual(softmax.max_row_length(16), 32767)
        for bits in (8, 16):
            n = softmax.max_row_length(bits)
            self.assertLess(2.0**-bits, 1 / (2 * n))
            self.assertGreaterEqual(2.0**-bits, 1 / (2 * (n + 1)))

    def test_row_sum_tolerance_and_error(self) -> None:
        """The tolerance is (n / 2 + 1) LSB; the error is |sum - 1| in probability units."""
        self.assertEqual(softmax.row_sum_tolerance(4096, 16), 2049 / 65536)
        self.assertEqual(softmax.row_sum_tolerance(127, 8), 64.5 / 256)
        self.assertEqual(softmax.row_sum_error([128, 128], 8), 0.0)
        self.assertEqual(softmax.row_sum_error([0] * 3, 16), 1.0)


class WideSoftmaxTest(unittest.TestCase):
    """softmax_i8_u16: UINT16 probabilities in 1/65536 steps for long rows."""

    def test_uniform_production_row_keeps_its_mass(self) -> None:
        """A uniform 4096-long row gives 16/65536 each, summing to exactly one."""
        probs = softmax.softmax_i8_u16([5] * 4096)
        self.assertEqual(set(probs), {16})
        self.assertEqual(softmax.row_sum_error(probs, 16), 0.0)

    def test_single_logit_saturates(self) -> None:
        """Probability one is 65536, which UINT16 saturates to 65535."""
        self.assertEqual(softmax.softmax_i8_u16([-7]), [65535])

    def test_two_logits_one_nat_apart(self) -> None:
        """A difference of 1.0 gives e/(e+1) within one LSB."""
        got = softmax.softmax_i8_u16([16, 0])
        ref = softmax.softmax_ref([16, 0])
        for g, r in zip(got, ref, strict=True):
            self.assertLessEqual(abs(g / 65536 - r), 1 / 65536)

    def test_long_random_rows_match_the_reference(self) -> None:
        """Production-length rows stay within the bound and keep the row sum."""
        bound = next(c.bound for c in vectors.CASES if c.name == "softmax_i8_u16")
        rng = random.Random(7)
        for n in (1152, 4096):
            for frac_bits in (0, 4, 7):
                logits = [rng.randint(-128, 127) for _ in range(n)]
                got = softmax.softmax_i8_u16(logits, frac_bits)
                ref = softmax.softmax_ref(logits, frac_bits)
                worst = max(abs(g / 65536 - r) for g, r in zip(got, ref, strict=True))
                self.assertLessEqual(worst, bound, (n, frac_bits))
                self.assertLessEqual(
                    softmax.row_sum_error(got, 16), softmax.row_sum_tolerance(n, 16)
                )

    def test_a_long_tail_of_small_probabilities_is_not_flushed(self) -> None:
        """4095 logits 11 nats below the maximum still carry their 6.8 % of the mass."""
        logits = [127] + [127 - 176] * 4095
        got = softmax.softmax_i8_u16(logits, 4)
        ref = softmax.softmax_ref(logits, 4)
        self.assertLess(abs(got[0] / 65536 - ref[0]), 2 / 65536)
        self.assertGreater(sum(got[1:]), 4000)

    def test_rejects_rows_longer_than_the_output_allows(self) -> None:
        """UINT16 stops at 32767 logits."""
        with self.assertRaisesRegex(ValueError, "32768 logits .*32767"):
            softmax.softmax_i8_u16([0] * 32768)

    def test_vectors_include_production_rows(self) -> None:
        """The first vectors use the production row lengths, the very first a uniform row."""
        case = next(c for c in vectors.CASES if c.name == "softmax_i8_u16")
        count = len(vectors.LONG_ROWS) + 2
        records, _ = vectors.generate(case, count, 1)
        lengths = [len(r["in"]["logits"]) for r in records]
        self.assertEqual(lengths[: count - 1], [vectors.LONG_ROWS[0], *vectors.LONG_ROWS])
        self.assertEqual(len(set(records[0]["in"]["logits"])), 1)
        self.assertEqual(max(lengths), max(vectors.LONG_ROWS))
        narrow = next(c for c in vectors.CASES if c.name == "softmax_i8")
        short = [len(r["in"]["logits"]) for r in vectors.generate(narrow, 3, 1)[0]]
        self.assertEqual(short[:2], [softmax.max_row_length(8)] * 2)


class CumulativeSoftmaxTest(unittest.TestCase):
    """softmax_i8_u16_cum: the SOFTMAX command's mass-preserving UINT16 output."""

    def test_flat_production_rows_keep_their_mass(self) -> None:
        """Flat rows that per-element rounding biases by up to 3 % stay within 0.1 %."""
        for n in (1152, 3971, 4034, 4096):
            plain = softmax.softmax_i8_u16([3] * n)
            cumulative = softmax.softmax_i8_u16_cum([3] * n)
            tolerance = softmax.cumulative_sum_tolerance(n)
            self.assertLessEqual(softmax.row_sum_error(cumulative, 16), tolerance, n)
            self.assertLessEqual(tolerance, 0.001)
            if n in (3971, 4034):
                self.assertGreater(softmax.row_sum_error(plain, 16), 0.01, n)

    def test_each_output_is_within_one_lsb(self) -> None:
        """Two roundings of a running sum keep every output within about one LSB."""
        rng = random.Random(11)
        for n in (2, 127, 1152, 4034):
            logits = [rng.randint(-128, 127) for _ in range(n)]
            probs = softmax.softmax_i8_u16_cum(logits, 4)
            ref = softmax.softmax_ref(logits, 4)
            worst = max(abs(p / 65536 - r) for p, r in zip(probs, ref, strict=True))
            self.assertLess(worst, 2.0e-5, n)

    def test_single_logit_saturates(self) -> None:
        """Probability one saturates to 65535, as the UINT16 variant does."""
        self.assertEqual(softmax.softmax_i8_u16_cum([7]), [65535])

    def test_one_lane_is_cumulative_rounding_of_the_whole_row(self) -> None:
        """With one lane the outputs sum to exactly one (65536) for any row longer than one."""
        probs = softmax.softmax_i8_u16_cum([1, 2, 3, 4, 5, 6], 4, lanes=1)
        self.assertEqual(sum(probs), 65536)

    def test_rejects_bad_arguments(self) -> None:
        """No lanes, an empty row or a row over 32767 logits."""
        with self.assertRaises(ValueError):
            softmax.softmax_i8_u16_cum([1], 4, lanes=0)
        with self.assertRaises(ValueError):
            softmax.softmax_i8_u16_cum([])
        with self.assertRaises(ValueError):
            softmax.softmax_i8_u16_cum([0] * 32768)

    def test_vectors_include_flat_and_random_production_rows(self) -> None:
        """The first vectors are flat 4,096 and 4,034 rows, then every LONG_ROWS length."""
        case = next(c for c in vectors.CASES if c.name == "softmax_i8_u16_cum")
        count = 2 + len(vectors.LONG_ROWS)
        records, worst = vectors.generate(case, count, 1)
        lengths = [len(r["in"]["logits"]) for r in records]
        self.assertEqual(lengths[:2], list(vectors.LONG_ROWS[:2]))
        self.assertEqual(lengths[2:], list(vectors.LONG_ROWS))
        self.assertEqual(len(set(records[1]["in"]["logits"])), 1)
        self.assertLessEqual(worst, case.bound)
        self.assertLessEqual(vectors.row_sum_worst(case, records), case.sum_tolerance)


class CausalMaskTest(unittest.TestCase):
    """softmax_causal_u16: the causal mask of attention."""

    def test_hand_example(self) -> None:
        """Query 0 sees one key; query 1 sees two keys of three."""
        out = softmax.softmax_causal_u16([[5, 9, 9], [0, 0, 9]], 4, offset=0)
        self.assertEqual(out[0], [65535, 0, 0])
        self.assertEqual(out[1][:2], [32768, 32768])
        self.assertEqual(out[1][2], 0)

    def test_offset_rows_see_the_cache(self) -> None:
        """At offset k the first row sees k + 1 keys, the last row every key."""
        scores = [[1, 2, 3, 4], [4, 3, 2, 1]]
        out = softmax.softmax_causal_u16(scores, 4, offset=2)
        self.assertEqual(out[0][3], 0)
        self.assertEqual(out[1], softmax.softmax_i8_u16_cum(scores[1], 4))

    def test_reference_masks_the_same_keys(self) -> None:
        """The float reference is zero where the integer mask is."""
        ref = softmax.softmax_causal_ref([[1, 2, 3], [3, 2, 1]], 4, offset=1)
        self.assertEqual(ref[0][2], 0.0)
        self.assertAlmostEqual(sum(ref[1]), 1.0)

    def test_rejects_bad_blocks(self) -> None:
        """Empty blocks, ragged rows and offsets past the keys."""
        with self.assertRaises(ValueError):
            softmax.softmax_causal_u16([])
        with self.assertRaises(ValueError):
            softmax.softmax_causal_u16([[1, 2], [1]])
        with self.assertRaises(ValueError):
            softmax.softmax_causal_u16([[1, 2], [1, 2]], offset=1)
        with self.assertRaises(ValueError):
            softmax.softmax_causal_u16([[1, 2]], offset=-1)

    def test_vectors_reach_the_production_context(self) -> None:
        """The first two vectors are the last query rows of 4,096- and 4,034-key contexts."""
        case = next(c for c in vectors.CASES if c.name == "softmax_causal_u16")
        records, worst = vectors.generate(case, 3, 1)
        self.assertEqual([len(r["in"]["scores"][0]) for r in records[:2]], [4096, 4034])
        self.assertEqual(records[0]["in"]["offset"], 4094)
        self.assertLessEqual(worst, case.bound)
