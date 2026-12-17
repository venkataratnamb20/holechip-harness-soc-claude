"""Unit tests for npu_golden.trng: SP 800-90B continuous health tests."""

from __future__ import annotations

import unittest

from npu_golden import trng


class HealthTest(unittest.TestCase):
    """Repetition Count Test and Adaptive Proportion Test."""

    def test_cutoff_formula(self) -> None:
        """C = 1 + ceil(20 / H): H = 3 gives 8, H = 1 gives 21."""
        self.assertEqual(trng.rct_cutoff(3.0), 8)
        self.assertEqual(trng.rct_cutoff(1.0), 21)
        with self.assertRaises(ValueError):
            trng.rct_cutoff(0.0)

    def test_run_trips_the_rct_at_its_cutoff(self) -> None:
        """Seven repeats pass a cutoff of 8; the eighth fails at its index."""
        ok = trng.health_tests([1, 2] + [5] * 7 + [3], 8, 4, 4)
        self.assertEqual((ok["rct_fail"], ok["rct_max"]), (0, 7))
        bad = trng.health_tests([1, 2] + [5] * 8, 8, 16, 16)
        self.assertEqual((bad["rct_fail"], bad["first_fail"]), (1, 9))

    def test_apt_counts_the_first_sample_per_window(self) -> None:
        """The window restarts every W samples; the count includes the first sample."""
        samples = [7, 1, 7, 2, 7, 3, 7, 4] + [9, 7, 7, 1]
        out = trng.health_tests(samples, 20, 8, 4)
        self.assertEqual((out["apt_fail"], out["first_fail"], out["apt_max"]), (1, 6, 4))
        self.assertEqual(out, trng.health_tests_ref(samples, 20, 8, 4))
        self.assertEqual(trng.health_tests(samples, 20, 8, 5)["apt_fail"], 0)

    def test_rejects_bad_arguments(self) -> None:
        """Cutoffs out of range and negative samples raise."""
        with self.assertRaises(ValueError):
            trng.health_tests([1], 1, 8, 4)
        with self.assertRaises(ValueError):
            trng.health_tests([1], 8, 8, 9)
        with self.assertRaises(ValueError):
            trng.health_tests([-1], 8, 8, 4)


if __name__ == "__main__":
    unittest.main()
