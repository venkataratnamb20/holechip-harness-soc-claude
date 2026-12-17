"""Unit tests for npu_golden.eltwise: residual add and gated multiply."""

from __future__ import annotations

import unittest

from npu_golden import eltwise


class AddRequantTest(unittest.TestCase):
    """Residual add with one rescale per operand."""

    def test_rounds_and_saturates(self) -> None:
        """(3 * 3 + 1 * 1) / 4 = 2.5 rounds away from zero; large sums saturate."""
        self.assertEqual(eltwise.add_requant([3, -3], [1, -1], 3, 1, 2), [3, -3])
        self.assertEqual(eltwise.add_requant([32767], [32767], 65535, 65535, 0), [32767])
        self.assertEqual(eltwise.add_requant([127], [127], 2, 2, 0, bits=8), [127])

    def test_matches_the_exact_reference(self) -> None:
        """The error against the exact rational sum is at most half an LSB."""
        a, b = list(range(-1000, 1000, 37)), list(range(500, -1500, -37))
        got = eltwise.add_requant(a, b, 12345, 54321, 15)
        ref = eltwise.add_ref(a, b, 12345, 54321, 15)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.5)

    def test_rejects_bad_arguments(self) -> None:
        """Lengths, widths, operand ranges, multipliers and shifts are checked."""
        with self.assertRaisesRegex(ValueError, "equal length"):
            eltwise.add_requant([1], [1, 2], 1, 1, 0)
        with self.assertRaisesRegex(ValueError, "bits must be 8 or 16"):
            eltwise.add_requant([1], [1], 1, 1, 0, bits=4)
        with self.assertRaisesRegex(ValueError, "outside INT8"):
            eltwise.add_requant([200], [1], 1, 1, 0, bits=8)
        with self.assertRaisesRegex(ValueError, "multipliers must be"):
            eltwise.add_requant([1], [1], 0, 1, 0)
        with self.assertRaisesRegex(ValueError, "shift must be 0..47"):
            eltwise.add_ref([1], [1], 1, 1, 48)


class MulRequantTest(unittest.TestCase):
    """Gated multiply with one output rescale."""

    def test_rounds_and_saturates(self) -> None:
        """3 * 5 * 1 / 2 = 7.5 rounds to 8; -7.5 to -8; large products saturate."""
        self.assertEqual(eltwise.mul_requant([3, -3], [5, 5], 1, 1), [8, -8])
        self.assertEqual(eltwise.mul_requant([32767], [32767], 65535, 0), [32767])

    def test_matches_the_exact_reference(self) -> None:
        """The error against the exact rational product is at most half an LSB."""
        a = [(i * 997) % 64000 - 32000 for i in range(64)]
        b = [31000 - (i * 991) % 63000 for i in range(64)]
        got = eltwise.mul_requant(a, b, 40000, 40)
        ref = eltwise.mul_ref(a, b, 40000, 40)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.5)
