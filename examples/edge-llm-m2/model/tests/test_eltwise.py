"""Unit tests for npu_golden.eltwise: residual add and the SwiGLU gate multiply."""

from __future__ import annotations

import unittest

from npu_golden import activation, eltwise, quant, vectors


class EwaddTest(unittest.TestCase):
    """ewadd_i8 and its multipliers."""

    def test_unit_ratios_add(self) -> None:
        """With both ratios one the output is the saturated sum."""
        ma, mb = eltwise.ewadd_multipliers(1.0, 1.0)
        self.assertEqual((ma, mb), (32768, 32768))
        self.assertEqual(eltwise.ewadd_i8([1, 100, -100], [2, 100, -100], ma, mb), [3, 127, -128])

    def test_rounds_ties_away_from_zero(self) -> None:
        """Half ratios round 1 / 2 to 1 and -1 / 2 to -1."""
        ma, mb = eltwise.ewadd_multipliers(0.5, 0.0)
        self.assertEqual(eltwise.ewadd_i8([1, -1, 3], [0, 0, 0], ma, mb), [1, -1, 2])

    def test_within_the_bound_of_the_reference(self) -> None:
        """Rescaled sums stay within 0.51 LSB of real arithmetic."""
        a, b = list(range(-128, 128, 3)), list(range(127, -129, -3))
        ma, mb = eltwise.ewadd_multipliers(0.731, 1.377)
        got = eltwise.ewadd_i8(a, b, ma, mb)
        want = eltwise.ewadd_ref(a, b, 0.731, 1.377)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, want, strict=True)), 0.51)

    def test_rejects_bad_arguments(self) -> None:
        """Ratios outside [0, 2), lengths that differ, values or multipliers out of range."""
        with self.assertRaises(ValueError):
            eltwise.ewadd_multipliers(2.0, 1.0)
        with self.assertRaises(ValueError):
            eltwise.ewadd_i8([1], [1, 2], 1, 1)
        with self.assertRaises(ValueError):
            eltwise.ewadd_i8([200], [1], 1, 1)
        with self.assertRaises(ValueError):
            eltwise.ewadd_i8([1], [1], 1 << 16, 1)


class SwigluTest(unittest.TestCase):
    """swiglu_i8: the gated mode of the ACT command."""

    def test_is_the_silu_table_times_up_requantised(self) -> None:
        """Each output is requantize(silu_i8(gate) * up)."""
        gate, up = [-64, 0, 32, 127], [10, -50, 77, -128]
        m, s = quant.quantize_multiplier(1 / 64)
        silu = activation.silu_i8(gate, 5, 5)
        want = [quant.requantize(a * u, m, s) for a, u in zip(silu, up, strict=True)]
        self.assertEqual(eltwise.swiglu_i8(gate, up, m, s), want)

    def test_within_the_bound_of_the_reference(self) -> None:
        """The multiply and requantisation stay within 0.51 LSB."""
        gate, up = list(range(-128, 128)), list(range(127, -129, -1))
        real = 2.0**-7
        m, s = quant.quantize_multiplier(real)
        got = eltwise.swiglu_i8(gate, up, m, s)
        want = eltwise.swiglu_ref(gate, up, real)
        self.assertLessEqual(max(abs(g - r) for g, r in zip(got, want, strict=True)), 0.51)

    def test_rejects_bad_arguments(self) -> None:
        """Empty inputs, lengths that differ, values outside INT8."""
        for gate, up in (([], []), ([1], [1, 2]), ([1], [300])):
            with self.assertRaises(ValueError):
                eltwise.swiglu_i8(gate, up, 1 << 30, 30)


class ProductionSizeTest(unittest.TestCase):
    """The first vectors are a hidden-wide residual and an FFN-wide gate."""

    def test_first_vectors_have_production_widths(self) -> None:
        """EWADD at 3,072 (hidden), SwiGLU at 8,192 (FFN)."""
        for name, width in (("ewadd_i8", 3072), ("swiglu_i8", 8192)):
            case = next(c for c in vectors.CASES if c.name == name)
            records, worst = vectors.generate(case, 2, 1)
            first = records[0]["in"]
            self.assertEqual(len(first["a"] if "a" in first else first["gate"]), width, name)
            self.assertLessEqual(worst, case.bound, name)
