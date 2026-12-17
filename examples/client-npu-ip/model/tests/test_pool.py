"""Unit tests for npu_golden.pool: max and average pooling."""

from __future__ import annotations

import unittest

from npu_golden import pool

MAP = [[(r * 7 + c * 13) % 256 - 128 for c in range(7)] for r in range(7)]


class MaxPoolTest(unittest.TestCase):
    """Exact max pooling."""

    def test_resnet_stem_window(self) -> None:
        """A 3 x 3 window at stride 2 over 7 x 7 gives 3 x 3 window maxima."""
        out = pool.maxpool2d_i8(MAP, 3, 2)
        self.assertEqual(len(out), 3)
        self.assertEqual(out[0][0], max(MAP[i][j] for i in range(3) for j in range(3)))

    def test_rejects_bad_maps(self) -> None:
        """Ragged maps, oversize windows, bad strides and non-INT8 values are refused."""
        with self.assertRaisesRegex(ValueError, "rectangular"):
            pool.maxpool2d_i8([[1, 2], [3]], 1, 1)
        with self.assertRaisesRegex(ValueError, "does not fit"):
            pool.maxpool2d_i8([[1]], 2, 1)
        with self.assertRaisesRegex(ValueError, "k and stride"):
            pool.maxpool2d_i8([[1]], 1, 0)
        with self.assertRaisesRegex(ValueError, "outside INT8"):
            pool.maxpool2d_i8([[300]], 1, 1)


class AvgPoolTest(unittest.TestCase):
    """Average pooling with a fixed-point reciprocal."""

    def test_global_pool_within_half_an_lsb(self) -> None:
        """ResNet-50's 7 x 7 global average is within 0.5 LSB of the real mean."""
        (got,), (ref,) = pool.avgpool2d_i8(MAP, 7, 1), pool.avgpool_ref(MAP, 7, 1)
        self.assertLessEqual(abs(got[0] - ref[0]), 0.5)

    def test_rejects_large_windows(self) -> None:
        """Windows above 15 x 15 are refused."""
        with self.assertRaisesRegex(ValueError, "at most 15 x 15"):
            pool.avgpool2d_i8([[0] * 16] * 16, 16, 1)
