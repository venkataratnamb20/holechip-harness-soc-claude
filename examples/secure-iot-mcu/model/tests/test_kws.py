"""Unit tests for npu_golden.kws: the keyword decision of the Listening loop."""

from __future__ import annotations

import unittest

from npu_golden import kws


class DetectTest(unittest.TestCase):
    """Arg-max, threshold, class mask and M-of-N vote."""

    logits = [-5, 10, 90, 3, 90, -128, 0, 1, 2, 3, 4, 5]

    def test_ties_pick_the_lowest_index(self) -> None:
        """Two classes at 90: class 2 wins, as numpy.argmax and TFLM ArgMax choose."""
        out = kws.kws_detect(self.logits, 50, 1 << 2, 0, 1, 1)
        self.assertEqual((out["class"], out["score"], out["hit"], out["detect"]), (2, 90, 1, 1))

    def test_mask_and_threshold_veto(self) -> None:
        """A masked class or a logit under the threshold is no hit."""
        self.assertEqual(kws.kws_detect(self.logits, 50, 1 << 4, 0, 1, 1)["hit"], 0)
        self.assertEqual(kws.kws_detect(self.logits, 91, 0xFFF, 0, 1, 1)["hit"], 0)

    def test_two_of_three_vote(self) -> None:
        """The second hit within three inferences raises the wake request."""
        first = kws.kws_detect(self.logits, 50, 0xFFF, 0b000, 2, 3)
        self.assertEqual((first["history"], first["detect"]), (0b001, 0))
        miss = kws.kws_detect(self.logits, 100, 0xFFF, first["history"], 2, 3)
        self.assertEqual((miss["history"], miss["detect"]), (0b010, 0))
        again = kws.kws_detect(self.logits, 50, 0xFFF, miss["history"], 2, 3)
        self.assertEqual((again["history"], again["detect"]), (0b101, 1))
        aged = kws.kws_detect(self.logits, 100, 0xFFF, 0b100, 2, 3)
        self.assertEqual((aged["history"], aged["detect"]), (0b000, 0))
        for args in ((self.logits, 50, 0xFFF, 0b101, 2, 3), (self.logits, 0, 0xF, 3, 1, 4)):
            self.assertEqual(kws.kws_detect(*args), kws.kws_detect_ref(*args))

    def test_rejects_bad_arguments(self) -> None:
        """Out-of-range logits, windows and fields raise."""
        with self.assertRaises(ValueError):
            kws.kws_detect([], 0, 1, 0, 1, 1)
        with self.assertRaises(ValueError):
            kws.kws_detect([200], 0, 1, 0, 1, 1)
        with self.assertRaises(ValueError):
            kws.kws_detect([1], 0, 1, 0, 2, 1)
        with self.assertRaises(ValueError):
            kws.kws_detect([1], 0, 1, 0, 1, 17)
        with self.assertRaises(ValueError):
            kws.kws_detect([1], 0, -1, 0, 1, 1)


if __name__ == "__main__":
    unittest.main()
