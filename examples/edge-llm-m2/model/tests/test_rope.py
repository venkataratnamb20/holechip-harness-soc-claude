"""Unit tests for npu_golden.rope: rotary position embedding in fixed point."""

from __future__ import annotations

import unittest

from npu_golden import rope, vectors


class TableTest(unittest.TestCase):
    """The cos/sin table."""

    def test_position_zero_is_the_identity(self) -> None:
        """At position 0 every pair has cos 1 and sin 0 (Q14)."""
        table = rope.rope_table(8, 4)
        self.assertEqual(len(table), 4)
        self.assertEqual(table[0], ((16384, 0),) * 4)

    def test_rejects_bad_arguments(self) -> None:
        """Even head_dim >= 2, max_pos >= 1, frac_bits 1..15."""
        with self.assertRaisesRegex(ValueError, "head_dim must be even and >= 2"):
            rope.rope_table(3, 4)
        with self.assertRaisesRegex(ValueError, "max_pos must be >= 1"):
            rope.rope_table(4, 0)
        with self.assertRaisesRegex(ValueError, "frac_bits must be 1..15"):
            rope.rope_table(4, 4, frac_bits=16)


class RotateTest(unittest.TestCase):
    """Rotating interleaved pairs."""

    def test_identity_at_position_zero(self) -> None:
        """Position 0 leaves the vector unchanged."""
        table = rope.rope_table(4, 2)
        self.assertEqual(rope.rope_i8([5, -6, 7, -8], 0, table), [5, -6, 7, -8])

    def test_one_radian(self) -> None:
        """With head_dim 2 the angle is the position: (100, 0) at 1 rad."""
        table = rope.rope_table(2, 2)
        self.assertEqual(rope.rope_i8([100, 0], 1, table), [54, 84])

    def test_saturates(self) -> None:
        """127 * (sin 1 + cos 1) exceeds INT8."""
        table = rope.rope_table(2, 2)
        self.assertEqual(rope.rope_i8([127, 127], 1, table), [-38, 127])

    def test_close_to_the_reference(self) -> None:
        """Within half an LSB plus 0.01 of the real rotation."""
        table = rope.rope_table(8, 64)
        x = [127, -128, 3, 77, -50, 0, 90, -91]
        for pos in (0, 1, 5, 17, 63):
            got = rope.rope_i8(x, pos, table)
            ref = rope.rope_ref(x, pos)
            worst = max(abs(g - r) for g, r in zip(got, ref, strict=True))
            self.assertLessEqual(worst, 0.51, pos)

    def test_rejects_bad_arguments(self) -> None:
        """Length, position and INT8 range are checked."""
        table = rope.rope_table(4, 2)
        with self.assertRaisesRegex(ValueError, "x has 2 values; the table is for head_dim 4"):
            rope.rope_i8([1, 2], 0, table)
        with self.assertRaisesRegex(ValueError, "pos 2 is outside the table"):
            rope.rope_i8([1, 2, 3, 4], 2, table)
        with self.assertRaisesRegex(ValueError, "x holds 128"):
            rope.rope_i8([128, 0, 0, 0], 0, table)
        with self.assertRaisesRegex(ValueError, "head_dim must be even and >= 2"):
            rope.rope_ref([1, 2, 3], 0)


class ProductionSizeTest(unittest.TestCase):
    """RoPE vectors reach the production head dimensions (template version 3)."""

    def test_vectors_include_production_head_dims(self) -> None:
        """The first vectors use each of ROPE_DIMS, the rest the 3B head (ROPE_DIMS[0])."""
        case = next(c for c in vectors.CASES if c.name == "rope_i8")
        count = len(vectors.ROPE_DIMS) + 2
        records, worst = vectors.generate(case, count, 1)
        dims = [r["in"]["head_dim"] for r in records]
        self.assertEqual(dims[: len(vectors.ROPE_DIMS)], list(vectors.ROPE_DIMS))
        self.assertEqual(set(dims[len(vectors.ROPE_DIMS) :]), {vectors.ROPE_DIMS[0]})
        self.assertTrue(all(len(r["in"]["x"]) == r["in"]["head_dim"] for r in records))
        self.assertLessEqual(worst, case.bound)

    def test_vectors_span_the_production_context(self) -> None:
        """Positions reach into the 4,096-token context at the Llama 3.2 base of 500000."""
        case = next(c for c in vectors.CASES if c.name == "rope_i8")
        records, _ = vectors.generate(case, 32, 1)
        self.assertTrue(all(r["in"]["base"] == 500000.0 for r in records))
        self.assertGreater(max(r["in"]["pos"] for r in records), 2048)
