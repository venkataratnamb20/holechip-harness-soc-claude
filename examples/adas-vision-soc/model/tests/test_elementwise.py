"""Unit tests for npu_golden.elementwise: add, concat, arg-max, upsampling and Focus."""

from __future__ import annotations

import random
import unittest

from npu_golden import conv, elementwise, quant


def _tensor(h: int, w: int, c: int, rng: random.Random) -> list[list[list[int]]]:
    """A random H x W x C INT8 tensor."""
    return [[[rng.randint(-128, 127) for _ in range(c)] for _ in range(w)] for _ in range(h)]


def _kernel(kh: int, kw: int, c: int, k: int, rng: random.Random) -> list:
    """A random KH x KW x C x K INT8 kernel."""
    return [
        [[[rng.randint(-128, 127) for _ in range(k)] for _ in range(c)] for _ in range(kw)]
        for _ in range(kh)
    ]


class AddTest(unittest.TestCase):
    """Residual addition with two scales, one rounding and INT8 saturation."""

    def test_hand_example(self) -> None:
        """Unit ratios add exactly; halves round away from zero."""
        ma, mb, shift = elementwise.add_multipliers(1.0, 1.0)
        self.assertEqual((ma, mb, shift), (1 << 15, 1 << 15, 15))
        got = elementwise.add_i8([1, -3, 100], [2, -4, 100], ma, mb, shift)
        self.assertEqual(got, [3, -7, 127])
        half = elementwise.add_multipliers(0.5, 0.5)
        self.assertEqual(elementwise.add_i8([1, -1, 3], [0, 0, 0], *half), [1, -1, 2])

    def test_saturates_at_both_ends(self) -> None:
        """Sums beyond INT8 clamp to -128 and 127."""
        m = elementwise.add_multipliers(1.0, 1.0)
        self.assertEqual(elementwise.add_i8([-128, 127], [-128, 127], *m), [-128, 127])

    def test_multiplier_precision(self) -> None:
        """The larger multiplier keeps 15 or 16 bits; each is within half a step of its ratio."""
        rng = random.Random(5)
        for _ in range(200):
            ra, rb = rng.uniform(0.01, 30.0), rng.uniform(0.01, 30.0)
            ma, mb, shift = elementwise.add_multipliers(ra, rb)
            self.assertGreaterEqual(max(ma, mb), 1 << 14)
            self.assertLess(max(ma, mb), 1 << 16)
            self.assertLessEqual(abs(ma / 2**shift - ra), 2 ** -(shift + 1) + 1e-15)
            self.assertLessEqual(abs(mb / 2**shift - rb), 2 ** -(shift + 1) + 1e-15)

    def test_within_bound_of_the_reference(self) -> None:
        """Random adds stay within 0.51 LSB of the real-valued sum."""
        rng = random.Random(9)
        for _ in range(200):
            a = [rng.randint(-128, 127) for _ in range(16)]
            b = [rng.randint(-128, 127) for _ in range(16)]
            ra, rb = rng.uniform(0.25, 2.0), rng.uniform(0.25, 2.0)
            got = elementwise.add_i8(a, b, *elementwise.add_multipliers(ra, rb))
            ref = elementwise.add_ref(a, b, ra, rb)
            self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.51)

    def test_rejects_bad_operands(self) -> None:
        """Different lengths, values outside INT8, wide multipliers and shifts raise."""
        m = elementwise.add_multipliers(1.0, 1.0)
        with self.assertRaises(ValueError):
            elementwise.add_i8([1], [1, 2], *m)
        with self.assertRaises(ValueError):
            elementwise.add_i8([200], [1], *m)
        with self.assertRaises(ValueError):
            elementwise.add_i8([1], [1], 1 << 16, 1, 0)
        with self.assertRaises(ValueError):
            elementwise.add_i8([1], [1], 1, 1, 32)
        with self.assertRaises(ValueError):
            elementwise.add_multipliers(0.0, 1.0)


class ConcatTest(unittest.TestCase):
    """Channel concatenation with per-input requantisation."""

    def test_unit_ratio_passes_values_through(self) -> None:
        """A ratio of exactly 1 (2**30, shift 30) leaves every value unchanged."""
        rng = random.Random(2)
        a, b = _tensor(3, 2, 4, rng), _tensor(3, 2, 2, rng)
        m, s = quant.quantize_multiplier(1.0)
        self.assertEqual((m, s), (1 << 30, 30))
        out = elementwise.concat_i8(a, b, m, s, m, s)
        joined = [
            [pa + pb for pa, pb in zip(ra, rb, strict=True)] for ra, rb in zip(a, b, strict=True)
        ]
        self.assertEqual(out, joined)

    def test_requantises_each_input(self) -> None:
        """Each input is rescaled by its own factor before concatenation."""
        ma, sa = quant.quantize_multiplier(0.5)
        mb, sb = quant.quantize_multiplier(2.0)
        out = elementwise.concat_i8([[[10, -3]]], [[[50, 70]]], ma, sa, mb, sb)
        self.assertEqual(out, [[[5, -2, 100, 127]]])

    def test_rejects_mismatched_shapes(self) -> None:
        """Different heights or widths raise ValueError."""
        m, s = quant.quantize_multiplier(1.0)
        with self.assertRaises(ValueError):
            elementwise.concat_i8([[[1]]], [[[1]], [[1]]], m, s, m, s)
        with self.assertRaises(ValueError):
            elementwise.concat_i8([[[300]]], [[[1]]], m, s, m, s)


class ArgmaxTest(unittest.TestCase):
    """Index of the largest value per row, lowest index on a tie."""

    def test_hand_example_and_ties(self) -> None:
        """Ties resolve to the lowest index; a row of equal values gives 0."""
        self.assertEqual(elementwise.argmax_i8([[5, 7, 7, -3], [-128] * 4, [1]]), [1, 0, 0])

    def test_lane_head_shape(self) -> None:
        """72 rows of 201 grid cells give 72 indices below 201."""
        rng = random.Random(3)
        rows = [[rng.randint(-128, 127) for _ in range(201)] for _ in range(72)]
        out = elementwise.argmax_i8(rows)
        self.assertEqual(len(out), 72)
        self.assertEqual(out, [row.index(max(row)) for row in rows])

    def test_rejects_empty_input(self) -> None:
        """No rows, an empty row or a value outside INT8 raise ValueError."""
        for bad in ([], [[]], [[1000]]):
            with self.assertRaises(ValueError):
                elementwise.argmax_i8(bad)


class ResizeTest(unittest.TestCase):
    """Nearest-neighbour upsampling."""

    def test_doubles_each_pixel(self) -> None:
        """Factor 2 repeats every pixel in a 2 x 2 block."""
        out = elementwise.resize_nearest_i8([[[1], [2]], [[3], [4]]], 2)
        top, bottom = [[1], [1], [2], [2]], [[3], [3], [4], [4]]
        self.assertEqual(out, [top, top, bottom, bottom])

    def test_rejects_a_bad_factor(self) -> None:
        """A factor below 1 raises ValueError."""
        with self.assertRaises(ValueError):
            elementwise.resize_nearest_i8([[[1]]], 0)


class FocusTest(unittest.TestCase):
    """YOLOX's Focus stem runs as one 6 x 6 / 2 / 2 convolution."""

    def test_space_to_depth_order(self) -> None:
        """The four sub-images are stacked top-left, bottom-left, top-right, bottom-right."""
        x = [[[1], [2]], [[3], [4]]]
        self.assertEqual(elementwise.space_to_depth(x), [[[1, 3, 2, 4]]])

    def test_focus_equals_one_strided_convolution(self) -> None:
        """conv3x3(space_to_depth(x), pad 1) == conv6x6(x, stride 2, pad 2), bit exact."""
        rng = random.Random(11)
        for h, w in ((8, 8), (6, 10), (2, 2)):
            x = _tensor(h, w, 3, rng)
            w3 = _kernel(3, 3, 12, 4, rng)
            bias = [rng.randint(-1000, 1000) for _ in range(4)]
            focus = conv.conv2d_i8(elementwise.space_to_depth(x), w3, bias, stride=1, padding=1)
            single = conv.conv2d_i8(x, elementwise.focus_kernel(w3), bias, stride=2, padding=2)
            self.assertEqual(focus, single)

    def test_rejects_bad_shapes(self) -> None:
        """Odd sizes and kernels that are not 3 x 3 x 4C raise ValueError."""
        with self.assertRaises(ValueError):
            elementwise.space_to_depth([[[1]]])
        with self.assertRaises(ValueError):
            elementwise.focus_kernel([[[[1]]]])
        with self.assertRaises(ValueError):
            elementwise.focus_kernel([[[[1]] * 3] * 3] * 3)


if __name__ == "__main__":
    unittest.main()
