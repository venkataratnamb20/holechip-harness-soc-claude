"""Unit tests for npu_golden.secded: the (72,64) Hsiao SECDED code of the buffers."""

from __future__ import annotations

import itertools
import random
import unittest

from npu_golden import secded


class ColumnTest(unittest.TestCase):
    """The parity-check matrix."""

    def test_columns_are_distinct_and_odd(self) -> None:
        """72 distinct non-zero columns of odd weight; the last eight are the identity."""
        columns = secded.columns()
        self.assertEqual(len(columns), 72)
        self.assertEqual(len(set(columns)), 72)
        self.assertTrue(all(bin(c).count("1") % 2 == 1 for c in columns))
        self.assertEqual(columns[64:], tuple(1 << i for i in range(8)))


class CodeTest(unittest.TestCase):
    """Encode and decode."""

    def setUp(self) -> None:
        """Random 64-bit words."""
        rng = random.Random(11)
        self.words = [0, (1 << 64) - 1] + [rng.getrandbits(64) for _ in range(30)]

    def test_round_trip(self) -> None:
        """An unchanged codeword decodes to its data with status 0."""
        for word in self.words:
            self.assertEqual(secded.decode(secded.encode(word)), (word, 0))

    def test_every_single_flip_is_corrected(self) -> None:
        """Each of the 72 single-bit errors is corrected with status 1."""
        for word in self.words[:4]:
            code = secded.encode(word)
            for bit in range(72):
                self.assertEqual(secded.decode(code ^ (1 << bit)), (word, 1))

    def test_every_double_flip_is_detected(self) -> None:
        """Each of the 2556 double-bit errors is flagged uncorrectable with status 2."""
        code = secded.encode(self.words[2])
        for a, b in itertools.combinations(range(72), 2):
            self.assertEqual(secded.decode(code ^ (1 << a) ^ (1 << b))[1], 2)

    def test_rejects_out_of_range_words(self) -> None:
        """Data wider than 64 bits or a codeword wider than 72 bits raise ValueError."""
        with self.assertRaises(ValueError):
            secded.encode(1 << 64)
        with self.assertRaises(ValueError):
            secded.encode(-1)
        with self.assertRaises(ValueError):
            secded.decode(1 << 72)


if __name__ == "__main__":
    unittest.main()
