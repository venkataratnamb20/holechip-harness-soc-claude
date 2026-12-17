"""Unit tests for npu_golden.activation: GELU and SiLU lookup tables."""

from __future__ import annotations

import unittest

from npu_golden import activation, vectors

ALL_INT8 = list(range(-128, 128))


class FunctionTest(unittest.TestCase):
    """The float functions the tables sample."""

    def test_gelu_and_silu_values(self) -> None:
        """Zero maps to zero; large inputs pass through; GELU(1) = Phi(1)."""
        self.assertEqual(activation.gelu(0.0), 0.0)
        self.assertEqual(activation.silu(0.0), 0.0)
        self.assertAlmostEqual(activation.gelu(1.0), 0.8413447460685429)
        self.assertAlmostEqual(activation.silu(1.0), 0.7310585786300049)
        self.assertAlmostEqual(activation.gelu(10.0), 10.0)


class TableTest(unittest.TestCase):
    """256-entry INT8 tables indexed by q + 128."""

    def test_table_shape(self) -> None:
        """256 entries; q = 0 maps to 0."""
        table = activation.gelu_table()
        self.assertEqual(len(table), 256)
        self.assertEqual(table[128], 0)

    def test_lookup_values(self) -> None:
        """At 5 fractional bits: GELU(±1) and SiLU(1) rounded to output LSBs."""
        self.assertEqual(activation.gelu_i8([0, 32, -32]), [0, 27, -5])
        self.assertEqual(activation.silu_i8([32]), [23])

    def test_saturates(self) -> None:
        """An output beyond INT8 clips."""
        self.assertEqual(activation.gelu_i8([127], in_frac_bits=0, out_frac_bits=7), [127])

    def test_within_half_an_lsb_everywhere(self) -> None:
        """Every INT8 input is within half an LSB of the clipped real value."""
        for frac_in, frac_out in ((5, 5), (3, 6), (0, 7), (7, 0)):
            for lut, ref in (
                (activation.gelu_i8, activation.gelu_ref),
                (activation.silu_i8, activation.silu_ref),
            ):
                got = lut(ALL_INT8, frac_in, frac_out)
                real = ref(ALL_INT8, frac_in, frac_out)
                worst = max(abs(g - r) for g, r in zip(got, real, strict=True))
                self.assertLessEqual(worst, 0.5 + 1e-9, (lut.__name__, frac_in, frac_out))

    def test_rejects_bad_arguments(self) -> None:
        """Fractional bits must be 0..7 and inputs INT8."""
        with self.assertRaisesRegex(ValueError, "in_frac_bits must be 0..7"):
            activation.gelu_table(in_frac_bits=8)
        with self.assertRaisesRegex(ValueError, "out_frac_bits must be 0..7"):
            activation.silu_table(out_frac_bits=-1)
        with self.assertRaisesRegex(ValueError, "x holds 128"):
            activation.gelu_i8([128])
        with self.assertRaisesRegex(ValueError, "x holds -129"):
            activation.silu_ref([-129])


class VectorCaseTest(unittest.TestCase):
    """The activation vector cases of npu_golden.vectors."""

    def test_activation_vectors_start_exhaustive(self) -> None:
        """The first GELU and SiLU vectors cover all 256 INT8 inputs."""
        for name in ("gelu_i8", "silu_i8", "sigmoid_i8", "tanh_i8"):
            case = next(c for c in vectors.CASES if c.name == name)
            records, _ = vectors.generate(case, 2, 1)
            self.assertEqual(records[0]["in"]["x"], ALL_INT8, name)


class GateTablesTest(unittest.TestCase):
    """Sigmoid and tanh tables (Q3.4 in, Q0.7 out)."""

    def test_known_points(self) -> None:
        """sigmoid(0) = 0.5, tanh(0) = 0; +1.0 saturates to 127, -1.0 fits as -128."""
        self.assertEqual(activation.sigmoid_i8([0, 127, -128]), [64, 127, 0])
        self.assertEqual(activation.tanh_i8([0, 127, -128]), [0, 127, -128])
        self.assertAlmostEqual(activation.sigmoid(-800.0), 0.0)
        self.assertAlmostEqual(activation.sigmoid_ref([0])[0], 64.0)
        self.assertAlmostEqual(activation.tanh_ref([0])[0], 0.0)

    def test_rejects_bad_formats(self) -> None:
        """Fractional bits are 0..7."""
        with self.assertRaisesRegex(ValueError, "out_frac_bits must be 0..7"):
            activation.tanh_i8([0], 4, 8)
        with self.assertRaisesRegex(ValueError, "in_frac_bits must be 0..7"):
            activation.sigmoid_i8([0], 9, 7)


class Silu16Test(unittest.TestCase):
    """16-bit SiLU by an interpolated 513-entry table (Q5.10)."""

    def test_whole_range_within_the_bound(self) -> None:
        """Every INT16 input in steps of 7 is within 0.8 LSB of the real SiLU."""
        x = list(range(-32768, 32768, 7))
        got, ref = activation.silu_i16(x), activation.silu_i16_ref(x)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, ref, strict=True)), 0.8)

    def test_edges(self) -> None:
        """Below -16 the output is 0, from 16 on it is the input, and silu(0) = 0."""
        self.assertEqual(
            activation.silu_i16([-32768, -16385, 0, 16384, 32767]), [0, 0, 0, 16384, 32767]
        )
        self.assertEqual(len(activation.silu_i16_table()), 513)

    def test_rejects_values_outside_int16(self) -> None:
        """Inputs are INT16."""
        with self.assertRaisesRegex(ValueError, "outside INT16"):
            activation.silu_i16([32768])
