"""Property-based tests of the golden model (need the hypothesis package).

Without hypothesis the whole module is skipped, so ``unittest discover`` and
plain pytest still pass; install it as a development dependency of the chip
project to run these.
"""

from __future__ import annotations

import unittest
from fractions import Fraction

try:
    from hypothesis import given, settings
    from hypothesis import strategies as st
except ImportError as exc:
    raise unittest.SkipTest("hypothesis is not installed") from exc

from npu_golden import activation, eltwise, gemm, quant, softmax

INT8 = st.integers(min_value=-128, max_value=127)
INT4 = st.integers(min_value=-8, max_value=7)
INT32 = st.integers(min_value=-(2**31), max_value=2**31 - 1)
FACTORS = st.floats(min_value=1e-9, max_value=1e4, allow_nan=False, allow_infinity=False)
# database=None: no .hypothesis/ example folder wherever the tests run from.
FAST = settings(max_examples=150, deadline=None, database=None)


class QuantProperties(unittest.TestCase):
    """Saturation, multiplier encoding and requantisation."""

    @FAST
    @given(value=st.integers(), bits=st.integers(min_value=2, max_value=40), signed=st.booleans())
    def test_saturate_stays_in_range(self, value: int, bits: int, signed: bool) -> None:
        """The result is inside the range and equals the input when it fits."""
        low, high = quant.int_range(bits, signed)
        result = quant.saturate(value, bits, signed)
        self.assertTrue(low <= result <= high)
        if low <= value <= high:
            self.assertEqual(result, value)

    @FAST
    @given(real=FACTORS)
    def test_multiplier_is_close(self, real: float) -> None:
        """The encoded factor m / 2**s is within 2**-31 (relative) of the real one."""
        multiplier, shift = quant.quantize_multiplier(real)
        error = abs(Fraction(multiplier, 2**shift) - Fraction(real))
        self.assertLessEqual(error, Fraction(real) / 2**31)

    @FAST
    @given(acc=INT32, real=FACTORS, zero_point=st.integers(-20, 20))
    def test_requantize_matches_exact_rounding(
        self, acc: int, real: float, zero_point: int
    ) -> None:
        """The result equals exact rational rounding, ties away, plus the zero point."""
        multiplier, shift = quant.quantize_multiplier(real)
        exact = quant.round_half_away(Fraction(acc * multiplier, 2**shift)) + zero_point
        got = quant.requantize(acc, multiplier, shift, zero_point=zero_point)
        self.assertEqual(got, quant.saturate(exact, 8))


class GemmProperties(unittest.TestCase):
    """INT4 packing and GEMM exactness."""

    @FAST
    @given(values=st.lists(INT4, max_size=33))
    def test_int4_round_trip(self, values: list[int]) -> None:
        """Unpacking the packed values returns them."""
        self.assertEqual(gemm.unpack_int4(gemm.pack_int4(values), len(values)), values)

    @FAST
    @given(
        data=st.data(),
        m=st.integers(1, 3),
        k=st.integers(1, 8),
        n=st.integers(1, 3),
    )
    def test_gemm_equals_the_reference(self, data: st.DataObject, m: int, k: int, n: int) -> None:
        """Integer GEMM equals the float reference for INT8 operands."""
        a = data.draw(st.lists(st.lists(INT8, min_size=k, max_size=k), min_size=m, max_size=m))
        b = data.draw(st.lists(st.lists(INT8, min_size=n, max_size=n), min_size=k, max_size=k))
        got = gemm.gemm_i8(a, b)
        self.assertEqual([[float(v) for v in row] for row in got], gemm.gemm_ref(a, b))


class SoftmaxProperties(unittest.TestCase):
    """Range, ordering and total mass of the integer softmax."""

    @FAST
    @given(logits=st.lists(INT8, min_size=1, max_size=40), frac_bits=st.integers(0, 7))
    def test_range_order_and_sum(self, logits: list[int], frac_bits: int) -> None:
        """UINT8 outputs, ordered like the logits, summing to 256 within rounding."""
        probs = softmax.softmax_i8(logits, frac_bits)
        self.assertTrue(all(0 <= p <= 255 for p in probs))
        pairs = sorted(zip(logits, probs, strict=True))
        self.assertTrue(all(a[1] <= b[1] for a, b in zip(pairs, pairs[1:], strict=False)))
        self.assertLessEqual(abs(sum(probs) - 256), len(logits) / 2 + 1)

    @FAST
    @given(logits=st.lists(INT8, min_size=1, max_size=300), frac_bits=st.integers(0, 7))
    def test_wide_range_order_and_row_sum(self, logits: list[int], frac_bits: int) -> None:
        """UINT16 outputs, ordered like the logits, row sum within its tolerance."""
        probs = softmax.softmax_i8_u16(logits, frac_bits)
        self.assertTrue(all(0 <= p <= 65535 for p in probs))
        pairs = sorted(zip(logits, probs, strict=True))
        self.assertTrue(all(a[1] <= b[1] for a, b in zip(pairs, pairs[1:], strict=False)))
        tolerance = softmax.row_sum_tolerance(len(logits), 16)
        self.assertLessEqual(softmax.row_sum_error(probs, 16), tolerance)


INT16 = st.integers(min_value=-32768, max_value=32767)


class Cn4kProperties(unittest.TestCase):
    """Properties of the CN-4K additions: 16-bit paths and the byte-pass GEMM."""

    @FAST
    @given(
        a=st.lists(INT16, min_size=1, max_size=40),
        b=st.lists(INT16, min_size=1, max_size=40),
        unsigned=st.booleans(),
    )
    def test_byte_passes_are_exact(self, a: list[int], b: list[int], unsigned: bool) -> None:
        """Four byte passes equal the exact dot product for INT16 and UINT16 rows."""
        k = min(len(a), len(b))
        row = [v & 0xFFFF for v in a[:k]] if unsigned else a[:k]
        col = [[v] for v in b[:k]]
        expected = sum(x * w[0] for x, w in zip(row, col, strict=True))
        self.assertEqual(gemm.gemm_i16([row], col, unsigned), [[expected]])

    @FAST
    @given(
        logits=st.lists(INT16, min_size=1, max_size=300),
        frac_bits=st.integers(0, 12),
        cut=st.integers(0, 299),
    )
    def test_masked_softmax_row_sum(self, logits: list[int], frac_bits: int, cut: int) -> None:
        """Kept probabilities sum to one within tolerance; masked ones are zero."""
        valid = 1 + cut % len(logits)
        probs = softmax.softmax_i16_u16(logits, frac_bits, valid)
        self.assertTrue(all(p == 0 for p in probs[valid:]))
        self.assertLessEqual(softmax.row_sum_error(probs, 16), softmax.row_sum_tolerance(valid, 16))

    @FAST
    @given(x=st.lists(INT16, min_size=1, max_size=64))
    def test_silu16_within_its_bound(self, x: list[int]) -> None:
        """Every 16-bit SiLU output is within 0.8 LSB of the real function."""
        got, ref = activation.silu_i16(x), activation.silu_i16_ref(x)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.8)

    @FAST
    @given(a=st.lists(INT16, min_size=1, max_size=32), b=st.lists(INT16, min_size=1, max_size=32))
    def test_eltwise_within_half_an_lsb(self, a: list[int], b: list[int]) -> None:
        """Residual add and gated multiply round to nearest and stay in INT16."""
        k = min(len(a), len(b))
        got = eltwise.add_requant(a[:k], b[:k], 30000, 20000, 15)
        ref = eltwise.add_ref(a[:k], b[:k], 30000, 20000, 15)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.5)
        prod = eltwise.mul_requant(a[:k], b[:k], 50000, 40)
        self.assertTrue(all(-32768 <= v <= 32767 for v in prod))
