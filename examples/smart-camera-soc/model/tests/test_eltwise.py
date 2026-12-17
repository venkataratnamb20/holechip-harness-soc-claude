"""Unit tests for npu_golden.eltwise: the vector unit's element-wise and layout operators."""

from __future__ import annotations

import random
import unittest
from fractions import Fraction

from npu_golden import eltwise, quant


def _factor(real: float) -> tuple[int, int]:
    """Return the ``(multiplier, shift)`` encoding of a real factor."""
    return quant.quantize_multiplier(real)


class AddTest(unittest.TestCase):
    """Residual add with one requantisation factor per input (YOLO11 bottleneck shortcuts)."""

    def test_equal_scales_add_exactly(self) -> None:
        """With both factors 0.5 the result is the rounded mean."""
        ma, sa = _factor(0.5)
        self.assertEqual(eltwise.add_i8([10, -10, 3], [20, -20, 0], ma, sa, ma, sa), [15, -15, 2])

    def test_one_rounding_of_the_exact_sum(self) -> None:
        """The two scaled inputs are added before one rounding, ties away from zero."""
        ma, sa = _factor(0.25)
        mb, sb = _factor(0.75)
        got = eltwise.add_i8([1, -1], [1, -1], ma, sa, mb, sb)
        self.assertEqual(got, [1, -1])
        # 0.25 + 0.75 * 2 = 1.75 -> 2 (one rounding), not round(0.25) + round(1.5) = 0 + 2.
        self.assertEqual(eltwise.add_i8([1], [2], ma, sa, mb, sb), [2])

    def test_saturates_to_int8(self) -> None:
        """Large sums clamp to -128..127."""
        m, s = _factor(1.0)
        self.assertEqual(eltwise.add_i8([127, -128], [127, -128], m, s, m, s), [127, -128])

    def test_matches_the_reference_within_half_an_lsb(self) -> None:
        """Against the real factors the error stays within 0.51 LSB."""
        rng = random.Random(3)
        for _ in range(200):
            ra, rb = 10 ** rng.uniform(-2, 0), 10 ** rng.uniform(-2, 0)
            a, b = (
                [rng.randint(-128, 127) for _ in range(8)],
                [rng.randint(-128, 127) for _ in range(8)],
            )
            got = eltwise.add_i8(a, b, *_factor(ra), *_factor(rb))
            ref = eltwise.add_ref(a, b, ra, rb)
            self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.51)

    def test_rejects_bad_inputs(self) -> None:
        """Length mismatch and values outside INT8 raise ValueError."""
        m, s = _factor(1.0)
        with self.assertRaises(ValueError):
            eltwise.add_i8([1, 2], [1], m, s, m, s)
        with self.assertRaises(ValueError):
            eltwise.add_i8([200], [1], m, s, m, s)


class MulTest(unittest.TestCase):
    """Element-wise multiply with requantisation (squeeze-and-excitation scaling)."""

    def test_product_is_rescaled_once(self) -> None:
        """``round(a * b * real)``: 12 * 10 / 64 = 1.875 -> 2."""
        m, s = _factor(1 / 64)
        self.assertEqual(eltwise.mul_i8([12, -12], [10, 10], m, s), [2, -2])

    def test_saturates(self) -> None:
        """127 * 127 at factor 1 saturates."""
        m, s = _factor(1.0)
        self.assertEqual(eltwise.mul_i8([127, -128], [127, 127], m, s), [127, -128])

    def test_reference_and_errors(self) -> None:
        """Within half an LSB of the real product; bad inputs raise."""
        rng = random.Random(5)
        for _ in range(200):
            real = 10 ** rng.uniform(-4, -1)
            a, b = (
                [rng.randint(-128, 127) for _ in range(6)],
                [rng.randint(-128, 127) for _ in range(6)],
            )
            got = eltwise.mul_i8(a, b, *_factor(real))
            ref = eltwise.mul_ref(a, b, real)
            self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.51)
        with self.assertRaises(ValueError):
            eltwise.mul_i8([1], [1, 2], *_factor(1.0))


class LayoutTest(unittest.TestCase):
    """Nearest upsampling by two and channel concatenation (YOLO11 neck)."""

    def test_upsample_repeats_each_pixel_twice_on_both_axes(self) -> None:
        """A 1 x 2 x 1 tensor becomes 2 x 4 x 1."""
        x = [[[1], [2]]]
        self.assertEqual(eltwise.upsample2x_i8(x), [[[1], [1], [2], [2]], [[1], [1], [2], [2]]])

    def test_upsample_rejects_an_empty_tensor(self) -> None:
        """An empty tensor raises ValueError."""
        with self.assertRaises(ValueError):
            eltwise.upsample2x_i8([])

    def test_concat_stacks_channels_after_requantisation(self) -> None:
        """Each input is rescaled to the output scale, then channels are appended."""
        one = _factor(1.0)
        half = _factor(0.5)
        a = [[[10, 20]]]
        b = [[[7]]]
        got = eltwise.concat_i8([a, b], [one[0], half[0]], [one[1], half[1]])
        self.assertEqual(got, [[[10, 20, 4]]])

    def test_concat_rejects_mismatched_shapes(self) -> None:
        """Spatial sizes must agree and factor counts must match the inputs."""
        one = _factor(1.0)
        with self.assertRaises(ValueError):
            eltwise.concat_i8([[[[1]]], [[[1]], [[2]]]], [one[0]] * 2, [one[1]] * 2)
        with self.assertRaises(ValueError):
            eltwise.concat_i8([[[[1]]]], [one[0]] * 2, [one[1]] * 2)


class AveragePoolTest(unittest.TestCase):
    """Global average pooling (ResNet50 head, squeeze-and-excitation)."""

    def test_mean_of_each_channel(self) -> None:
        """A 2 x 2 x 2 tensor: channel means 2.5 -> 3 and -2.5 -> -3 at factor 1/4."""
        x = [[[1, -1], [2, -2]], [[3, -3], [4, -4]]]
        m, s = _factor(1 / 4)
        self.assertEqual(eltwise.global_avgpool_i8(x, m, s), [3, -3])

    def test_sum_is_exact_before_one_rounding(self) -> None:
        """The channel sum is formed exactly in INT32 and rounded once."""
        rng = random.Random(9)
        x = [[[rng.randint(-128, 127) for _ in range(3)] for _ in range(7)] for _ in range(7)]
        real = 1 / 49
        m, s = _factor(real)
        got = eltwise.global_avgpool_i8(x, m, s)
        sums = [sum(x[i][j][c] for i in range(7) for j in range(7)) for c in range(3)]
        exact = [quant.saturate(quant.round_half_away(Fraction(v * m, 1 << s)), 8) for v in sums]
        self.assertEqual(got, exact)
        ref = eltwise.global_avgpool_ref(x, real)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.51)

    def test_accumulator_width_is_checked(self) -> None:
        """A sum wider than the accumulator is refused before any arithmetic."""
        with self.assertRaises(OverflowError):
            eltwise.global_avgpool_i8([[[1], [2]], [[3], [4]]], *_factor(1.0), acc_bits=8)


if __name__ == "__main__":
    unittest.main()
