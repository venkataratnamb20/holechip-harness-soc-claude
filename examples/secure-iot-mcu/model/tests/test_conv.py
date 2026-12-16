"""Unit tests for npu_golden.conv: depthwise convolution and the pointwise layer."""

from __future__ import annotations

import unittest

from npu_golden import conv, quant


class DepthwiseTest(unittest.TestCase):
    """3 x 3 depthwise convolution with same padding."""

    def test_identity_filter(self) -> None:
        """A centre-one filter returns the input."""
        x = [[[1, -2], [3, 4]], [[-5, 6], [7, -8]]]
        w = [[[0, 0], [0, 0], [0, 0]], [[0, 0], [1, 1], [0, 0]], [[0, 0], [0, 0], [0, 0]]]
        self.assertEqual(conv.depthwise_conv_i8(x, w), x)

    def test_hand_computed_sum(self) -> None:
        """An all-ones filter sums the neighbourhood, zero outside the image."""
        x = [[[1], [2]], [[3], [4]]]
        ones = [[[1]] * 3 for _ in range(3)]
        self.assertEqual(conv.depthwise_conv_i8(x, ones), [[[10], [10]], [[10], [10]]])

    def test_extremes_and_reference(self) -> None:
        """Extreme INT8 operands are exact and equal the float reference."""
        x = [[[-128, 127]] * 3 for _ in range(3)]
        w = [[[-128, -128]] * 3 for _ in range(3)]
        out = conv.depthwise_conv_i8(x, w)
        self.assertEqual(out[1][1], [9 * 16384, -9 * 16256])
        ref = conv.depthwise_conv_ref(x, w)
        self.assertEqual([[[float(v) for v in px] for px in row] for row in out], ref)

    def test_rejects_bad_inputs(self) -> None:
        """Even kernels, channel mismatches, ragged tensors and range errors raise."""
        x = [[[1, 2]]]
        with self.assertRaises(ValueError):
            conv.depthwise_conv_i8(x, [[[1, 1], [1, 1]], [[1, 1], [1, 1]]])
        with self.assertRaises(ValueError):
            conv.depthwise_conv_i8(x, [[[1]] * 3] * 3)
        with self.assertRaises(ValueError):
            conv.depthwise_conv_i8([[[1, 2], [3]]], [[[1, 1]] * 3] * 3)
        with self.assertRaises(ValueError):
            conv.depthwise_conv_i8([[[200, 2]]], [[[1, 1]] * 3] * 3)
        with self.assertRaises(ValueError):
            conv.depthwise_conv_i8([], [[[1]]])


class PointwiseTest(unittest.TestCase):
    """GEMM, bias, per-channel requantisation and ReLU (the WL-15 datapath)."""

    def test_hand_computed_layer(self) -> None:
        """Bias, a factor of 1/4 per channel, rounding half away and ReLU."""
        m, s = quant.quantize_multiplier(0.25)
        x = [[2, 3], [-4, 1]]
        w = [[1, -1], [2, 1]]
        out = conv.pointwise_layer_i8(x, w, [2, 0], [m, m], [s, s])
        # accumulators [[8, 1], [-2, 5]] + bias [2, 0] -> [[10, 1], [0, 5]] / 4
        self.assertEqual(out, [[3, 0], [0, 1]])

    def test_without_relu_keeps_negatives_and_saturates(self) -> None:
        """Without ReLU the output saturates at -128 and 127."""
        m, s = quant.quantize_multiplier(1.0)
        out = conv.pointwise_layer_i8([[127], [-128]], [[127]], [0], [m], [s], relu=False)
        self.assertEqual(out, [[127], [-128]])

    def test_matches_the_reference_within_half_an_lsb(self) -> None:
        """Each output is within 0.51 LSB of the clipped real value."""
        reals = [0.0013, 0.004]
        encoded = [quant.quantize_multiplier(r) for r in reals]
        x = [[100, -50, 7], [-128, 127, 0]]
        w = [[3, -9], [120, 45], [-128, 127]]
        bias = [500, -700]
        got = conv.pointwise_layer_i8(x, w, bias, [e[0] for e in encoded], [e[1] for e in encoded])
        ref = conv.pointwise_layer_ref(x, w, bias, reals)
        for row, rrow in zip(got, ref, strict=True):
            for value, real in zip(row, rrow, strict=True):
                self.assertLessEqual(abs(value - real), 0.51)

    def test_rejects_mismatched_channel_lists(self) -> None:
        """Per-channel lists must match the output channels; bias must fit INT32."""
        m, s = quant.quantize_multiplier(1.0)
        with self.assertRaises(ValueError):
            conv.pointwise_layer_i8([[1]], [[1, 1]], [0], [m], [s])
        with self.assertRaises(ValueError):
            conv.pointwise_layer_i8([[1]], [[1]], [2**31], [m], [s])


if __name__ == "__main__":
    unittest.main()
