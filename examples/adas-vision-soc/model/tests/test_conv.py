"""Unit tests for npu_golden.conv: INT8 convolution, max-pool and the pilot layer."""

from __future__ import annotations

import random
import unittest

from npu_golden import conv, quant


def _tensor(h: int, w: int, c: int, rng: random.Random) -> list[list[list[int]]]:
    """A random H x W x C INT8 tensor."""
    return [[[rng.randint(-128, 127) for _ in range(c)] for _ in range(w)] for _ in range(h)]


def _kernel(kh: int, kw: int, c: int, k: int, rng: random.Random) -> list:
    """A random KH x KW x C x K INT8 kernel."""
    return [
        [[[rng.randint(-128, 127) for _ in range(k)] for _ in range(c)] for _ in range(kw)]
        for _ in range(kh)
    ]


class AccumulatorWidthTest(unittest.TestCase):
    """Accumulator widths the convolutions need."""

    def test_pilot_and_production_widths(self) -> None:
        """A 3 x 3 x 3 window needs 20 bits; 3 x 3 x 512 needs 28 bits."""
        self.assertEqual(conv.required_conv_acc_bits(3, 3, 3), 20)
        self.assertEqual(conv.required_conv_acc_bits(3, 3, 512), 28)

    def test_bias_widens_the_need(self) -> None:
        """A bias at the INT32 limit needs one more bit than the products alone."""
        self.assertEqual(conv.required_conv_acc_bits(1, 1, 1, bias_bits=32), 33)


class Conv2dTest(unittest.TestCase):
    """Exact integer convolution in HWC layout."""

    def test_hand_example(self) -> None:
        """A 3 x 3 single-channel input and a 2 x 2 kernel of ones sum each window."""
        x = [[[1], [2], [3]], [[4], [5], [6]], [[7], [8], [9]]]
        w = [[[[1]], [[1]]], [[[1]], [[1]]]]
        self.assertEqual(conv.conv2d_i8(x, w), [[[12], [16]], [[24], [28]]])

    def test_bias_stride_and_padding(self) -> None:
        """Bias adds per output channel; stride 2 with padding 1 keeps the corners."""
        x = [[[1], [2]], [[3], [4]]]
        w = [[[[1, 2]]]]
        out = conv.conv2d_i8(x, w, bias=[10, -10], stride=1)
        self.assertEqual(out, [[[11, -8], [12, -6]], [[13, -4], [14, -2]]])
        padded = conv.conv2d_i8(x, [[[[1]]] * 3] * 3, stride=2, padding=1)
        self.assertEqual(padded, [[[1 + 2 + 3 + 4]]])

    def test_output_shape_of_the_pilot_tile(self) -> None:
        """A 16 x 16 x 3 tile with a 3 x 3 x 3 x 8 kernel gives 14 x 14 x 8."""
        rng = random.Random(1)
        out = conv.conv2d_i8(_tensor(16, 16, 3, rng), _kernel(3, 3, 3, 8, rng), acc_bits=24)
        self.assertEqual((len(out), len(out[0]), len(out[0][0])), (14, 14, 8))

    def test_matches_the_reference(self) -> None:
        """Random small layers equal the float reference exactly."""
        rng = random.Random(7)
        for _ in range(20):
            x = _tensor(5, 6, 3, rng)
            w = _kernel(3, 3, 3, 4, rng)
            bias = [rng.randint(-1000, 1000) for _ in range(4)]
            got = conv.conv2d_i8(x, w, bias, stride=1, padding=1)
            ref = conv.conv2d_ref(x, w, bias, stride=1, padding=1)
            flat = [v for row in got for px in row for v in px]
            flat_ref = [v for row in ref for px in row for v in px]
            self.assertEqual(flat, [int(v) for v in flat_ref])

    def test_rejects_a_narrow_accumulator(self) -> None:
        """A 3 x 3 x 512 window does not fit a 24-bit accumulator."""
        x = [[[0] * 512] * 3] * 3
        w = [[[[0]] * 512] * 3] * 3
        with self.assertRaises(OverflowError):
            conv.conv2d_i8(x, w, acc_bits=24)

    def test_rejects_bad_operands(self) -> None:
        """Values outside INT8, mismatched channels and bad geometry raise ValueError."""
        with self.assertRaises(ValueError):
            conv.conv2d_i8([[[200]]], [[[[1]]]])
        with self.assertRaises(ValueError):
            conv.conv2d_i8([[[1, 2]]], [[[[1]]]])
        with self.assertRaises(ValueError):
            conv.conv2d_i8([[[1]]], [[[[1]]]], stride=0)
        with self.assertRaises(ValueError):
            conv.conv2d_i8([[[1]]], [[[[1]]] * 2] * 2)
        with self.assertRaises(ValueError):
            conv.conv2d_i8([[[1]]], [[[[1]]]], bias=[1, 2])


class MaxPoolTest(unittest.TestCase):
    """Exact 2 x 2 max pooling."""

    def test_hand_example(self) -> None:
        """Each 2 x 2 window keeps its largest value per channel."""
        x = [[[1, -1], [2, -2]], [[3, -3], [4, -4]]]
        self.assertEqual(conv.maxpool2d_i8(x), [[[4, -1]]])

    def test_rejects_bad_geometry(self) -> None:
        """A window larger than the input or a zero stride raises ValueError."""
        with self.assertRaises(ValueError):
            conv.maxpool2d_i8([[[1]]], size=2)
        with self.assertRaises(ValueError):
            conv.maxpool2d_i8([[[1]]], size=1, stride=0)


class PilotLayerTest(unittest.TestCase):
    """WL-12: the sign CNN's first layer on the pilot tile, bit exact."""

    def test_composition(self) -> None:
        """The layer is a 24-bit convolution, requantisation to INT8 and ReLU."""
        rng = random.Random(3)
        x = _tensor(16, 16, 3, rng)
        w = _kernel(3, 3, 3, 8, rng)
        bias = [rng.randint(-5000, 5000) for _ in range(8)]
        multiplier, shift = quant.quantize_multiplier(0.002)
        out = conv.pilot_layer_i8(x, w, bias, multiplier, shift)
        acc = conv.conv2d_i8(x, w, bias, acc_bits=24)
        expected = [
            [[max(0, quant.requantize(v, multiplier, shift)) for v in px] for px in row]
            for row in acc
        ]
        self.assertEqual(out, expected)
        values = [v for row in out for px in row for v in px]
        self.assertEqual(min(values) >= 0, True)
        self.assertEqual(max(values) <= 127, True)

    def test_pilot_shape_is_enforced(self) -> None:
        """Only the 16 x 16 x 3 tile and the 3 x 3 x 3 x 8 kernel of WL-12 are accepted."""
        rng = random.Random(4)
        multiplier, shift = quant.quantize_multiplier(0.01)
        small, narrow = _tensor(8, 8, 3, rng), _kernel(3, 3, 3, 4, rng)
        with self.assertRaises(ValueError):
            conv.pilot_layer_i8(small, _kernel(3, 3, 3, 8, rng), [0] * 8, multiplier, shift)
        with self.assertRaises(ValueError):
            conv.pilot_layer_i8(_tensor(16, 16, 3, rng), narrow, [0] * 4, multiplier, shift)


if __name__ == "__main__":
    unittest.main()
