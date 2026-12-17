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

from npu_golden import conv, eltwise, gemm, pool, quant, softmax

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


UINT8 = st.integers(min_value=0, max_value=255)


class GroupedGemmProperties(unittest.TestCase):
    """The group-scaled W4A8 product (REQ-NUM-002) and the pilot product (REQ-NUM-008)."""

    @FAST
    @given(data=st.data(), m=st.integers(1, 2), groups=st.integers(1, 3), n=st.integers(1, 3))
    def test_grouped_equals_the_reference(
        self, data: st.DataObject, m: int, groups: int, n: int
    ) -> None:
        """The integer group-scaled product equals its float reference."""
        k = 32 * groups
        a = data.draw(st.lists(st.lists(INT8, min_size=k, max_size=k), min_size=m, max_size=m))
        w = data.draw(st.lists(st.lists(INT4, min_size=n, max_size=n), min_size=k, max_size=k))
        s = data.draw(
            st.lists(st.lists(UINT8, min_size=n, max_size=n), min_size=groups, max_size=groups)
        )
        packed = gemm.pack_int4([v for row in w for v in row])
        got = gemm.gemm_w4a8_grouped(a, packed, s, n)
        self.assertEqual(
            [[float(v) for v in row] for row in got], gemm.gemm_grouped_ref(a, w, s, 32)
        )

    @FAST
    @given(data=st.data(), groups=st.integers(1, 3), n=st.integers(1, 3))
    def test_unit_scales_reduce_to_w4a8(self, data: st.DataObject, groups: int, n: int) -> None:
        """With every group scale at 1 the grouped product is the plain W4A8 product."""
        k = 32 * groups
        a = [data.draw(st.lists(INT8, min_size=k, max_size=k))]
        packed = gemm.pack_int4(data.draw(st.lists(INT4, min_size=k * n, max_size=k * n)))
        ones = [[1] * n for _ in range(groups)]
        self.assertEqual(gemm.gemm_w4a8_grouped(a, packed, ones, n), gemm.gemm_w4a8(a, packed, n))

    @FAST
    @given(data=st.data(), k=st.integers(1, 32), n=st.integers(1, 32))
    def test_pilot_equals_the_wide_product(self, data: st.DataObject, k: int, n: int) -> None:
        """Inside the pilot's sizes the 24-bit product equals the 32-bit one."""
        a = [data.draw(st.lists(INT8, min_size=k, max_size=k))]
        packed = gemm.pack_int4(data.draw(st.lists(INT4, min_size=k * n, max_size=k * n)))
        self.assertEqual(gemm.gemm_w4a8_pilot(a, packed, n), gemm.gemm_w4a8(a, packed, n))


class CumulativeSoftmaxProperties(unittest.TestCase):
    """The mass-preserving UINT16 softmax of the SOFTMAX command and its causal mask."""

    @FAST
    @given(
        logits=st.lists(INT8, min_size=1, max_size=400),
        frac_bits=st.integers(0, 7),
        lanes=st.integers(1, 16),
    )
    def test_each_lane_keeps_its_mass(self, logits: list[int], frac_bits: int, lanes: int) -> None:
        """UINT16 outputs about one LSB from the real values; the row sum in tolerance."""
        probs = softmax.softmax_i8_u16_cum(logits, frac_bits, lanes)
        self.assertTrue(all(0 <= p <= 65535 for p in probs))
        ref = softmax.softmax_ref(logits, frac_bits)
        self.assertLessEqual(max(abs(p / 65536 - r) for p, r in zip(probs, ref, strict=True)), 2e-5)
        tolerance = softmax.cumulative_sum_tolerance(len(logits), lanes)
        self.assertLessEqual(softmax.row_sum_error(probs, 16), tolerance)

    @FAST
    @given(data=st.data(), keys=st.integers(1, 40), rows=st.integers(1, 4))
    def test_the_mask_zeroes_every_future_key(
        self, data: st.DataObject, keys: int, rows: int
    ) -> None:
        """Row r sees keys 0..offset + r; every later probability is exactly zero."""
        rows = min(rows, keys)
        offset = data.draw(st.integers(0, keys - rows))
        scores = data.draw(
            st.lists(st.lists(INT8, min_size=keys, max_size=keys), min_size=rows, max_size=rows)
        )
        out = softmax.softmax_causal_u16(scores, 4, offset)
        for r, row in enumerate(out):
            visible = offset + r + 1
            self.assertEqual(row[visible:], [0] * (keys - visible))
            self.assertEqual(row[:visible], softmax.softmax_i8_u16_cum(scores[r][:visible], 4))


class ConvProperties(unittest.TestCase):
    """INT8 convolution against its float reference."""

    @FAST
    @given(
        data=st.data(),
        groups=st.integers(1, 2),
        k=st.sampled_from((1, 3)),
        stride=st.integers(1, 2),
    )
    def test_conv_equals_the_reference(
        self, data: st.DataObject, groups: int, k: int, stride: int
    ) -> None:
        """The exact integer convolution equals the float sum on a padded copy."""
        cin, cout = groups * data.draw(st.integers(1, 3)), groups * data.draw(st.integers(1, 2))
        h, pad = data.draw(st.integers(k, 5)), data.draw(st.integers(0, k // 2))
        row = st.lists(INT8, min_size=h, max_size=h)
        x = [[data.draw(row) for _ in range(h)] for _ in range(cin)]
        w = [
            [[data.draw(st.lists(INT8, min_size=k, max_size=k)) for _ in range(k)]]
            * (cin // groups)
            for _ in range(cout)
        ]
        got = conv.conv2d_i8(x, w, stride, pad, groups)
        want = conv.conv2d_ref(x, w, stride, pad, groups)
        self.assertEqual([[[float(v) for v in r] for r in p] for p in got], want)


class EltwiseProperties(unittest.TestCase):
    """Residual add and the SwiGLU gate multiply."""

    @FAST
    @given(
        a=st.lists(INT8, min_size=1, max_size=32),
        real_a=st.floats(0.0, 1.99),
        real_b=st.floats(0.0, 1.99),
    )
    def test_ewadd_within_its_bound(self, a: list[int], real_a: float, real_b: float) -> None:
        """EWADD of a tensor with itself is within 0.51 LSB of the real sum."""
        mult_a, mult_b = eltwise.ewadd_multipliers(real_a, real_b)
        got = eltwise.ewadd_i8(a, a, mult_a, mult_b)
        want = eltwise.ewadd_ref(a, a, real_a, real_b)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, want, strict=True)), 0.51)

    @FAST
    @given(
        gate=st.lists(INT8, min_size=1, max_size=32),
        data=st.data(),
        exponent=st.floats(-9.0, -5.0),
    )
    def test_swiglu_within_its_bound(
        self, gate: list[int], data: st.DataObject, exponent: float
    ) -> None:
        """The gate multiply is within 0.51 LSB of the exact product of its inputs."""
        up = data.draw(st.lists(INT8, min_size=len(gate), max_size=len(gate)))
        real = 2.0**exponent
        multiplier, shift = quant.quantize_multiplier(real)
        got = eltwise.swiglu_i8(gate, up, multiplier, shift)
        want = eltwise.swiglu_ref(gate, up, real)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, want, strict=True)), 0.51)


class PoolProperties(unittest.TestCase):
    """Max and average pooling."""

    @FAST
    @given(data=st.data(), k=st.integers(1, 4), stride=st.integers(1, 2))
    def test_average_lies_between_min_and_max(
        self, data: st.DataObject, k: int, stride: int
    ) -> None:
        """Every average is within half an LSB of the real mean and never above the max."""
        h, pad = data.draw(st.integers(k, 6)), data.draw(st.integers(0, k - 1))
        x = [[data.draw(st.lists(INT8, min_size=h, max_size=h)) for _ in range(h)]]
        avg = pool.avgpool2d_i8(x, k, stride, pad)
        top = pool.maxpool2d_i8(x, k, stride, pad)
        ref = pool.avgpool2d_ref(x, k, stride, pad)
        for a_row, t_row, r_row in zip(avg[0], top[0], ref[0], strict=True):
            for a, t, r in zip(a_row, t_row, r_row, strict=True):
                self.assertLessEqual(a, t)
                self.assertLessEqual(abs(a - r), 0.5)
