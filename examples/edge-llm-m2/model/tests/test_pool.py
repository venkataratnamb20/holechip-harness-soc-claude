"""Unit tests for npu_golden.pool: max and average pooling."""

from __future__ import annotations

import unittest

from npu_golden import pool, vectors


class PoolTest(unittest.TestCase):
    """Windows, padding and rounding."""

    def test_max_ignores_padding(self) -> None:
        """A padded 3 x 3 max over a negative map never returns a padded zero."""
        x = [[[-5, -6], [-7, -8]]]
        self.assertEqual(pool.maxpool2d_i8(x, 3, 1, 1), [[[-5, -5], [-5, -5]]])

    def test_average_counts_real_values_only(self) -> None:
        """Padded positions are excluded from the count (count_include_pad false)."""
        x = [[[4, 8], [12, 16]]]
        self.assertEqual(pool.avgpool2d_i8(x, 2, 1, 1), [[[4, 6, 8], [8, 10, 12], [12, 14, 16]]])

    def test_average_rounds_ties_away_from_zero(self) -> None:
        """Means of 1.5 and -1.5 round to 2 and -2."""
        self.assertEqual(pool.avgpool2d_i8([[[1, 2]]], 1, 1, 0), [[[1, 2]]])
        self.assertEqual(pool.avgpool2d_i8([[[1, 2], [1, 2]]], 2), [[[2]]])
        self.assertEqual(pool.avgpool2d_i8([[[-1, -2], [-1, -2]]], 2), [[[-2]]])

    def test_global_average_of_a_7x7_map(self) -> None:
        """ResNet50's head: one value per channel, within half an LSB of the real mean."""
        x = [[[(i * 7 + j) % 255 - 128 for j in range(7)] for i in range(7)]]
        got, ref = pool.avgpool2d_i8(x, 7), pool.avgpool2d_ref(x, 7)
        self.assertLessEqual(abs(got[0][0][0] - ref[0][0][0]), 0.5)

    def test_rejects_bad_inputs(self) -> None:
        """Empty or ragged maps, padding as wide as the kernel, huge windows, bad values."""
        for x, k, pad in (
            ([], 1, 0),
            ([[[1, 2], [3]]], 1, 0),
            ([[[1, 2], [3, 4]]], 2, 2),
            ([[[1] * 9 for _ in range(9)]], 9, 0),
            ([[[300]]], 1, 0),
        ):
            with self.assertRaises(ValueError):
                pool.avgpool2d_i8(x, k, 1, pad)


class ProductionSizeTest(unittest.TestCase):
    """The first vectors are the vision models' windows."""

    def test_first_vectors_are_the_production_windows(self) -> None:
        """Global 7 x 7, SPPF 5 x 5 padding 2, stem 3 x 3 stride 2."""
        for name in ("maxpool2d_i8", "avgpool2d_i8"):
            case = next(c for c in vectors.CASES if c.name == name)
            records, worst = vectors.generate(case, 3, 1)
            shapes = [(r["in"]["kernel"], r["in"]["stride"], r["in"]["padding"]) for r in records]
            self.assertEqual(shapes, [(7, 1, 0), (5, 1, 2), (3, 2, 1)], name)
            self.assertLessEqual(worst, case.bound, name)
