"""Unit tests for npu_golden.activation: SiLU and sigmoid lookup tables, ReLU."""

from __future__ import annotations

import unittest

from npu_golden import activation

ALL_INT8 = list(range(-128, 128))


class FunctionTest(unittest.TestCase):
    """The float functions the tables sample."""

    def test_silu_and_sigmoid_values(self) -> None:
        """SiLU(0) = 0, SiLU(1) = sigmoid(1); sigmoid(0) = 0.5."""
        self.assertEqual(activation.silu(0.0), 0.0)
        self.assertAlmostEqual(activation.silu(1.0), 0.7310585786300049)
        self.assertEqual(activation.sigmoid(0.0), 0.5)
        self.assertAlmostEqual(activation.sigmoid(1.0), 0.7310585786300049)


class SiluTableTest(unittest.TestCase):
    """256-entry INT8 SiLU table indexed by q + 128 (YOLOX-S activation)."""

    def test_table_shape(self) -> None:
        """256 entries; q = 0 maps to 0."""
        table = activation.silu_table()
        self.assertEqual(len(table), 256)
        self.assertEqual(table[128], 0)

    def test_lookup_values(self) -> None:
        """At 5 fractional bits: SiLU(1) = 0.731 is 23 output LSBs."""
        self.assertEqual(activation.silu_i8([0, 32]), [0, 23])

    def test_saturates(self) -> None:
        """An output beyond INT8 clips."""
        self.assertEqual(activation.silu_i8([127], in_frac_bits=0, out_frac_bits=7), [127])

    def test_within_half_an_lsb(self) -> None:
        """Every INT8 input is within 0.5 LSB of the clipped reference."""
        got = activation.silu_i8(ALL_INT8)
        ref = activation.silu_ref(ALL_INT8)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.5)

    def test_rejects_bad_inputs(self) -> None:
        """Inputs outside INT8 and fractional bits outside 0..7 raise ValueError."""
        with self.assertRaises(ValueError):
            activation.silu_i8([128])
        with self.assertRaises(ValueError):
            activation.silu_i8([0], in_frac_bits=8)
        with self.assertRaises(ValueError):
            activation.silu_ref([0], out_frac_bits=-1)


class SigmoidTableTest(unittest.TestCase):
    """256-entry sigmoid table with UINT8 probabilities in 1/256 (YOLOX-S head)."""

    def test_values(self) -> None:
        """sigmoid(0) = 128/256; large inputs saturate at 255 and 0."""
        self.assertEqual(activation.sigmoid_u8([0]), [128])
        self.assertEqual(activation.sigmoid_u8([127, -128], in_frac_bits=2), [255, 0])

    def test_monotonic_and_within_half_an_lsb(self) -> None:
        """The table never decreases and stays within 0.5 LSB of the clipped reference."""
        got = activation.sigmoid_u8(ALL_INT8)
        self.assertEqual(got, sorted(got))
        ref = activation.sigmoid_ref(ALL_INT8)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.5)

    def test_rejects_bad_inputs(self) -> None:
        """Inputs outside INT8 raise ValueError."""
        with self.assertRaises(ValueError):
            activation.sigmoid_u8([-129])


class ReluTest(unittest.TestCase):
    """Exact INT8 ReLU."""

    def test_values(self) -> None:
        """Negative inputs become zero; others pass unchanged."""
        self.assertEqual(activation.relu_i8([-128, -1, 0, 1, 127]), [0, 0, 0, 1, 127])

    def test_rejects_bad_inputs(self) -> None:
        """Inputs outside INT8 raise ValueError."""
        with self.assertRaises(ValueError):
            activation.relu_i8([300])


if __name__ == "__main__":
    unittest.main()
