"""Unit tests for npu_golden.conv: convolutions, per-channel requantisation, pooling."""

from __future__ import annotations

import random
import unittest

from npu_golden import conv, quant, vectors

NINE = [[[1], [2], [3]], [[4], [5], [6]], [[7], [8], [9]]]  # 3 x 3 x 1, values 1..9
ONES_3X3 = [[[[1], [1], [1]], [[1], [1], [1]], [[1], [1], [1]]]]  # 1 x 3 x 3 x 1


def _random_tensor(rng: random.Random, *shape: int) -> list:
    """A nested list of INT8 values with the given shape."""
    if len(shape) == 1:
        return [rng.randint(-128, 127) for _ in range(shape[0])]
    return [_random_tensor(rng, *shape[1:]) for _ in range(shape[0])]


class Conv2dTest(unittest.TestCase):
    """Standard convolution in HWC layout with KRSC weights."""

    def test_valid_convolution_sums_the_window(self) -> None:
        """A 3 x 3 kernel of ones over 1..9 without padding gives 45."""
        self.assertEqual(conv.conv2d_i8(NINE, ONES_3X3), [[[45]]])

    def test_padding_and_stride(self) -> None:
        """Zero padding keeps the size; stride 2 keeps every other output."""
        same = conv.conv2d_i8(NINE, ONES_3X3, pad=1)
        self.assertEqual(same[1][1], [45])
        self.assertEqual(same[0][0], [12])
        strided = conv.conv2d_i8(NINE, ONES_3X3, stride=2, pad=1)
        self.assertEqual(strided, [[[12], [16]], [[24], [28]]])

    def test_channels_reduce_and_kernels_fan_out(self) -> None:
        """Input channels are summed; each output channel has its own kernel."""
        x = [[[2, -3]]]
        w = [[[[1, 1]]], [[[4, -1]]]]
        self.assertEqual(conv.conv2d_i8(x, w), [[[-1, 11]]])

    def test_accumulator_width_is_checked_first(self) -> None:
        """3 x 3 x 256 needs 27 bits: a 24-bit accumulator is refused."""
        x = [[[0] * 256 for _ in range(3)] for _ in range(3)]
        w = [[[[0] * 256 for _ in range(3)] for _ in range(3)]]
        with self.assertRaisesRegex(OverflowError, "needs 27 bits; the accumulator has 24"):
            conv.conv2d_i8(x, w, acc_bits=24)
        self.assertEqual(conv.conv2d_i8(x, w, acc_bits=32), [[[0]]])

    def test_pilot_reduction_fits_24_bits(self) -> None:
        """The WL-14 reduction 3 x 3 x 8 = 72 needs 22 bits."""
        self.assertEqual(conv.required_conv_acc_bits(3, 3, 8), 22)

    def test_float_reference_agrees(self) -> None:
        """The integer result equals the float reference on random data."""
        rng = random.Random(7)
        x = _random_tensor(rng, 5, 4, 3)
        w = _random_tensor(rng, 2, 3, 3, 3)
        got = conv.conv2d_i8(x, w, stride=1, pad=1)
        ref = conv.conv2d_ref(x, w, stride=1, pad=1)
        self.assertEqual([[[float(v) for v in px] for px in row] for row in got], ref)

    def test_rejects_bad_arguments(self) -> None:
        """Channel mismatch, bad stride, negative padding and non-INT8 values."""
        with self.assertRaisesRegex(ValueError, "input has 1 channels; the weights expect 2"):
            conv.conv2d_i8(NINE, [[[[1, 1]]]])
        with self.assertRaisesRegex(ValueError, "stride must be >= 1"):
            conv.conv2d_i8(NINE, ONES_3X3, stride=0)
        with self.assertRaisesRegex(ValueError, "pad must be >= 0"):
            conv.conv2d_i8(NINE, ONES_3X3, pad=-1)
        with self.assertRaisesRegex(ValueError, "x holds 128"):
            conv.conv2d_i8([[[128]]], [[[[1]]]])
        with self.assertRaisesRegex(ValueError, "the kernel is larger than the padded input"):
            conv.conv2d_i8([[[1]]], ONES_3X3)
        with self.assertRaisesRegex(ValueError, "x must be a non-empty H x W x C tensor"):
            conv.conv2d_i8([], ONES_3X3)


class Int16ActivationTest(unittest.TestCase):
    """INT16 activations by INT8 weights for the layers the compiler widens (REQ-NUM-002)."""

    def test_wide_activations_multiply_exactly(self) -> None:
        """1000 * 3 - 2000 * 4 = -5000; the INT8 entry point refuses 1000."""
        x, w = [[[1000, -2000]]], [[[[3, 4]]]]
        self.assertEqual(conv.conv2d_a16w8(x, w), [[[-5000]]])
        with self.assertRaisesRegex(ValueError, "x holds 1000"):
            conv.conv2d_i8(x, w)

    def test_accumulator_for_wide_layers(self) -> None:
        """3 x 3 x 256 at 16 x 8 bits needs 35 bits: 32 is refused, the 40-bit default fits."""
        x = [[[0] * 256 for _ in range(3)] for _ in range(3)]
        w = [[[[0] * 256 for _ in range(3)] for _ in range(3)]]
        with self.assertRaisesRegex(OverflowError, "needs 35 bits; the accumulator has 32"):
            conv.conv2d_a16w8(x, w, acc_bits=32)
        self.assertEqual(conv.conv2d_a16w8(x, w), [[[0]]])

    def test_matches_the_reference(self) -> None:
        """Random INT16 activations agree with the float reference."""
        rng = random.Random(21)
        x = [[[rng.randint(-32768, 32767) for _ in range(3)] for _ in range(4)] for _ in range(4)]
        w = _random_tensor(rng, 2, 3, 3, 3)
        got = conv.conv2d_a16w8(x, w, pad=1)
        self.assertEqual(
            [[[float(v) for v in px] for px in row] for row in got], conv.conv2d_ref(x, w, pad=1)
        )


class DepthwiseTest(unittest.TestCase):
    """Depthwise convolution: one kernel per channel, no reduction across channels."""

    def test_each_channel_has_its_own_kernel(self) -> None:
        """Channel 0 sums 1..9, channel 1 sums nine ones times 2."""
        x = [[[v, 1] for v in row] for row in ([1, 2, 3], [4, 5, 6], [7, 8, 9])]
        w = [[[1, 1, 1]] * 3, [[2, 2, 2]] * 3]
        self.assertEqual(conv.depthwise_conv2d_i8(x, w), [[[45, 18]]])

    def test_reference_and_errors(self) -> None:
        """Matches the float reference; the kernel count must equal the channels."""
        rng = random.Random(3)
        x = _random_tensor(rng, 4, 4, 2)
        w = _random_tensor(rng, 2, 3, 3)
        got = conv.depthwise_conv2d_i8(x, w, stride=2, pad=1)
        ref = conv.depthwise_conv2d_ref(x, w, stride=2, pad=1)
        self.assertEqual([[[float(v) for v in px] for px in row] for row in got], ref)
        with self.assertRaisesRegex(ValueError, "input has 2 channels; the weights expect 1"):
            conv.depthwise_conv2d_i8(x, w[:1])


class RequantizeTest(unittest.TestCase):
    """Per-channel requantisation with an optional ReLU."""

    def test_per_channel_factors_and_relu(self) -> None:
        """Channel 0 scales by 0.5, channel 1 by 0.25; ReLU clamps negatives."""
        m0, s0 = quant.quantize_multiplier(0.5)
        m1, s1 = quant.quantize_multiplier(0.25)
        acc = [[[100, -100]]]
        self.assertEqual(conv.requantize_per_channel(acc, [m0, m1], [s0, s1]), [[[50, -25]]])
        self.assertEqual(
            conv.requantize_per_channel(acc, [m0, m1], [s0, s1], relu=True), [[[50, 0]]]
        )

    def test_saturates_and_checks_lengths(self) -> None:
        """Large values clip to INT8; one factor per channel is required."""
        m, s = quant.quantize_multiplier(1.0)
        self.assertEqual(conv.requantize_per_channel([[[1000]]], [m], [s]), [[[127]]])
        with self.assertRaisesRegex(ValueError, "2 channels but 1 multipliers and 1 shifts"):
            conv.requantize_per_channel([[[1, 2]]], [m], [s])


class LayerTest(unittest.TestCase):
    """The fused layer: convolution, per-channel requantisation, ReLU (WL-14)."""

    def test_layer_is_the_composition(self) -> None:
        """conv_layer_i8 equals conv2d_i8 followed by requantize_per_channel."""
        rng = random.Random(11)
        x = _random_tensor(rng, 4, 4, 8)
        w = _random_tensor(rng, 16, 3, 3, 8)
        factors = [quant.quantize_multiplier(rng.uniform(1e-4, 1e-2)) for _ in range(16)]
        mults, shifts = [m for m, _ in factors], [s for _, s in factors]
        acc = conv.conv2d_i8(x, w, pad=1, acc_bits=24)
        expected = conv.requantize_per_channel(acc, mults, shifts, relu=True)
        self.assertEqual(conv.conv_layer_i8(x, w, mults, shifts), expected)

    def test_pilot_shape(self) -> None:
        """A 16 x 16 x 8 tile and 16 kernels of 3 x 3 x 8 give 16 x 16 x 16 non-negative bytes."""
        rng = random.Random(14)
        x = _random_tensor(rng, 16, 16, 8)
        w = _random_tensor(rng, 16, 3, 3, 8)
        m, s = quant.quantize_multiplier(1 / 512)
        out = conv.conv_layer_i8(x, w, [m] * 16, [s] * 16)
        self.assertEqual((len(out), len(out[0]), len(out[0][0])), (16, 16, 16))
        self.assertTrue(all(0 <= v <= 127 for row in out for px in row for v in px))

    def test_reference_is_within_half_an_lsb(self) -> None:
        """The float reference of the layer is within half an LSB (plus encoding error)."""
        rng = random.Random(5)
        x = _random_tensor(rng, 3, 3, 4)
        w = _random_tensor(rng, 4, 3, 3, 4)
        reals = [rng.uniform(1e-4, 1e-2) for _ in range(4)]
        factors = [quant.quantize_multiplier(r) for r in reals]
        out = conv.conv_layer_i8(x, w, [m for m, _ in factors], [s for _, s in factors])
        ref = conv.conv_layer_ref(x, w, reals)
        worst = max(
            abs(o - r)
            for orow, rrow in zip(out, ref, strict=True)
            for opx, rpx in zip(orow, rrow, strict=True)
            for o, r in zip(opx, rpx, strict=True)
        )
        self.assertLessEqual(worst, 0.5 + 1e-6)


class MaxPoolTest(unittest.TestCase):
    """Max pooling with minimum-value padding (SPPF uses 5 x 5, stride 1, pad 2)."""

    def test_windows(self) -> None:
        """2 x 2 windows at stride 1 keep the largest value of each."""
        self.assertEqual(conv.maxpool2d_i8(NINE, 2), [[[5], [6]], [[8], [9]]])

    def test_padding_never_wins(self) -> None:
        """SPPF-style 5 x 5 pooling keeps the size; padding is below every INT8 value."""
        out = conv.maxpool2d_i8(NINE, 5, stride=1, pad=2)
        self.assertEqual(out, [[[9]] * 3] * 3)
        self.assertEqual(conv.maxpool2d_i8([[[-128]]], 3, pad=1), [[[-128]]])

    def test_rejects_bad_arguments(self) -> None:
        """Window and stride must be at least 1."""
        with self.assertRaisesRegex(ValueError, "size must be >= 1"):
            conv.maxpool2d_i8(NINE, 0)
        with self.assertRaisesRegex(ValueError, "stride must be >= 1"):
            conv.maxpool2d_i8(NINE, 2, stride=0)



class FirstLayerTest(unittest.TestCase):
    """UINT8 image by INT8 weights: YOLO11n layer 0 on the 640 x 640 RGB input."""

    def test_unsigned_pixels_multiply_exactly(self) -> None:
        """Pixels up to 255 are not sign-extended."""
        x = [[[255, 0, 128]]]
        w = [[[[-128, 1, 2]]]]
        self.assertEqual(conv.conv2d_u8i8(x, w), [[[255 * -128 + 256]]])

    def test_zero_padding_is_zero_intensity(self) -> None:
        """Padding reads 0, the zero point of the image."""
        x = [[[200]]]
        w = [[[[1], [1], [1]], [[1], [1], [1]], [[1], [1], [1]]]]
        self.assertEqual(conv.conv2d_u8i8(x, w, pad=1), [[[200]]])

    def test_layer_zero_reduction_and_reference(self) -> None:
        """A 3 x 3 x 3 kernel reduces 27 terms (21 bits) and matches the reference."""
        rng = random.Random(4)
        x = [[[rng.randint(0, 255) for _ in range(3)] for _ in range(6)] for _ in range(6)]
        w = [_random_tensor(rng, 3, 3, 3) for _ in range(4)]
        got = conv.conv2d_u8i8(x, w, stride=2, pad=1)
        ref = conv.conv2d_ref(x, w, stride=2, pad=1)
        self.assertEqual(got, [[[int(v) for v in px] for px in row] for row in ref])
        self.assertEqual(conv.required_conv_acc_bits(3, 3, 3, 9), 21)

    def test_rejects_negative_or_wide_pixels(self) -> None:
        """Pixels must be UINT8."""
        with self.assertRaises(ValueError):
            conv.conv2d_u8i8([[[-1]]], [[[[1]]]])
        with self.assertRaises(ValueError):
            conv.conv2d_u8i8([[[256]]], [[[[1]]]])


class ProductionReductionTest(unittest.TestCase):
    """Convolution vectors reach the production reductions and state them (template version 4)."""

    def test_first_conv_vectors_reach_the_production_reductions(self) -> None:
        """conv2d_i8's first vectors reduce 3 x 3 x 512 = 4608 and 3 x 3 x 256 = 2304 terms."""
        case = next(c for c in vectors.CASES if c.name == "conv2d_i8")
        records, worst = vectors.generate(case, len(vectors.LONG_CONV) + 1, 1)
        stated = [case.reduction(r["in"]) for r in records]
        self.assertEqual(stated[: len(vectors.LONG_CONV)], list(vectors.LONG_CONV))
        self.assertEqual(vectors.max_reduction(case, records), max(vectors.LONG_CONV))
        self.assertEqual(worst, 0.0)

    def test_every_convolution_case_states_its_reduction(self) -> None:
        """Each case of a convolution function has a reduction function."""
        for case in vectors.CASES:
            if case.function.startswith("npu_golden.conv.") and "pool" not in case.name:
                self.assertIsNotNone(case.reduction, case.name)

    def test_the_longest_reduction_fits_int32(self) -> None:
        """3 x 3 x 512 INT8 products need 28 bits."""
        self.assertEqual(conv.required_conv_acc_bits(3, 3, 512), 28)


if __name__ == "__main__":
    unittest.main()
