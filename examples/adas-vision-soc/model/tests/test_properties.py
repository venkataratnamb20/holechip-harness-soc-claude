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

from npu_golden import activation, conv, elementwise, gemm, quant, secded

INT8 = st.integers(min_value=-128, max_value=127)
INT4 = st.integers(min_value=-8, max_value=7)
INT32 = st.integers(min_value=-(2**31), max_value=2**31 - 1)
FACTORS = st.floats(min_value=1e-9, max_value=1e4, allow_nan=False, allow_infinity=False)
FAST = settings(max_examples=150, deadline=None)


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


class ConvProperties(unittest.TestCase):
    """Convolution exactness and the pilot layer's output range."""

    @FAST
    @given(data=st.data(), h=st.integers(1, 5), w=st.integers(1, 5), c=st.integers(1, 3))
    def test_conv_equals_the_reference(self, data: st.DataObject, h: int, w: int, c: int) -> None:
        """A 1 x 1 or 3 x 3 convolution with padding equals the float reference."""
        size = data.draw(st.sampled_from([1, 3]))
        k = data.draw(st.integers(1, 3))
        x = data.draw(
            st.lists(
                st.lists(st.lists(INT8, min_size=c, max_size=c), min_size=w, max_size=w),
                min_size=h,
                max_size=h,
            )
        )
        kern = data.draw(
            st.lists(
                st.lists(
                    st.lists(st.lists(INT8, min_size=k, max_size=k), min_size=c, max_size=c),
                    min_size=size,
                    max_size=size,
                ),
                min_size=size,
                max_size=size,
            )
        )
        pad = size // 2
        got = conv.conv2d_i8(x, kern, padding=pad)
        ref = conv.conv2d_ref(x, kern, padding=pad)
        self.assertEqual([[[float(v) for v in px] for px in row] for row in got], ref)


class SecdedProperties(unittest.TestCase):
    """Any single-bit error is corrected, any double-bit error detected."""

    @FAST
    @given(word=st.integers(0, 2**64 - 1), a=st.integers(0, 71), b=st.integers(0, 71))
    def test_single_and_double_errors(self, word: int, a: int, b: int) -> None:
        """One flip decodes to the word (status 1); two distinct flips report status 2."""
        code = secded.encode(word)
        self.assertEqual(secded.decode(code ^ (1 << a)), (word, 1))
        if a != b:
            self.assertEqual(secded.decode(code ^ (1 << a) ^ (1 << b))[1], 2)


class ActivationProperties(unittest.TestCase):
    """Lookup tables against their references."""

    @FAST
    @given(x=st.lists(INT8, min_size=1, max_size=32), frac=st.integers(0, 7))
    def test_sigmoid_within_half_an_lsb(self, x: list[int], frac: int) -> None:
        """The UINT8 sigmoid is within 0.5 LSB of the clipped reference."""
        got = activation.sigmoid_u8(x, frac)
        ref = activation.sigmoid_ref(x, frac)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.5)


def _tensors(h: int, w: int, c: int) -> st.SearchStrategy:
    """H x W x C INT8 tensors."""
    return st.lists(
        st.lists(st.lists(INT8, min_size=c, max_size=c), min_size=w, max_size=w),
        min_size=h,
        max_size=h,
    )


class ElementwiseProperties(unittest.TestCase):
    """Residual add, concatenation, arg-max, pooling and the Focus mapping."""

    @FAST
    @given(
        data=st.data(),
        n=st.integers(1, 16),
        ra=st.floats(0.25, 2.0),
        rb=st.floats(0.25, 2.0),
    )
    def test_add_within_bound(self, data: st.DataObject, n: int, ra: float, rb: float) -> None:
        """The residual add is within 0.51 LSB of the real sum, clipped to INT8."""
        a = data.draw(st.lists(INT8, min_size=n, max_size=n))
        b = data.draw(st.lists(INT8, min_size=n, max_size=n))
        got = elementwise.add_i8(a, b, *elementwise.add_multipliers(ra, rb))
        ref = elementwise.add_ref(a, b, ra, rb)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.51)

    @FAST
    @given(a=_tensors(2, 3, 2), b=_tensors(2, 3, 3))
    def test_concat_at_unit_ratio_is_exact(self, a: list, b: list) -> None:
        """Ratio 1 concatenates the values unchanged."""
        m, s = quant.quantize_multiplier(1.0)
        out = elementwise.concat_i8(a, b, m, s, m, s)
        joined = [
            [pa + pb for pa, pb in zip(ra, rb, strict=True)] for ra, rb in zip(a, b, strict=True)
        ]
        self.assertEqual(out, joined)

    @FAST
    @given(rows=st.lists(st.lists(INT8, min_size=1, max_size=40), min_size=1, max_size=4))
    def test_argmax_is_the_first_maximum(self, rows: list) -> None:
        """Each index points at the row's maximum and no earlier element equals it."""
        for row, index in zip(rows, elementwise.argmax_i8(rows), strict=True):
            self.assertEqual(row[index], max(row))
            self.assertNotIn(max(row), row[:index])

    @FAST
    @given(data=st.data(), size=st.sampled_from([2, 3, 5]), stride=st.integers(1, 2))
    def test_padded_maxpool_equals_the_reference(
        self, data: st.DataObject, size: int, stride: int
    ) -> None:
        """INT8-minimum padding gives the same maxima as -inf padding."""
        pad = data.draw(st.integers(0, size // 2))
        x = data.draw(_tensors(size + 1, size + 2, 2))
        got = conv.maxpool2d_i8(x, size, stride, pad)
        ref = conv.maxpool2d_ref(x, size, stride, pad)
        self.assertEqual([[[float(v) for v in px] for px in row] for row in got], ref)

    @FAST
    @given(
        x=_tensors(4, 4, 3),
        w=st.lists(
            st.lists(
                st.lists(st.lists(INT8, min_size=2, max_size=2), min_size=12, max_size=12),
                min_size=3,
                max_size=3,
            ),
            min_size=3,
            max_size=3,
        ),
    )
    def test_focus_is_one_strided_convolution(self, x: list, w: list) -> None:
        """Focus plus a 3 x 3 convolution equals the permuted 6 x 6 / 2 / 2 convolution."""
        focus = conv.conv2d_i8(elementwise.space_to_depth(x), w, stride=1, padding=1)
        single = conv.conv2d_i8(x, elementwise.focus_kernel(w), stride=2, padding=2)
        self.assertEqual(focus, single)
