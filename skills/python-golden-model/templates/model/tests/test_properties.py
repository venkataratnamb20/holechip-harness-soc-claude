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

from npu_golden import gemm, quant, softmax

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
