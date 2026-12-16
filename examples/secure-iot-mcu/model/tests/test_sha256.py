"""Unit tests for npu_golden.sha256 against hashlib, hmac and FIPS 180-4."""

from __future__ import annotations

import random
import unittest

from npu_golden import sha256


class ConstantsTest(unittest.TestCase):
    """Derived constants equal the first FIPS 180-4 values."""

    def test_first_and_last_constants(self) -> None:
        """K[0] = 428a2f98, K[63] = c67178f2, H0[0] = 6a09e667, H0[7] = 5be0cd19."""
        k, h0 = sha256.constants()
        self.assertEqual(len(k), 64)
        self.assertEqual((k[0], k[63]), (0x428A2F98, 0xC67178F2))
        self.assertEqual((h0[0], h0[7]), (0x6A09E667, 0x5BE0CD19))


class DigestTest(unittest.TestCase):
    """Digests and MACs."""

    def test_fips_180_abc(self) -> None:
        """The FIPS 180-4 example "abc"."""
        self.assertEqual(
            sha256.sha256(b"abc").hex(),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )

    def test_padding_boundaries_match_hashlib(self) -> None:
        """Lengths around the 55/56/64-byte padding boundaries."""
        rng = random.Random(180)
        for length in (0, 1, 55, 56, 57, 63, 64, 65, 119, 120, 128, 300):
            message = bytes(rng.randrange(256) for _ in range(length))
            self.assertEqual(sha256.sha256(message), sha256.sha256_ref(message), length)
            self.assertEqual(len(sha256.pad(message)) % 64, 0)

    def test_hmac_matches_the_standard_library(self) -> None:
        """Short, block-sized and long keys."""
        rng = random.Random(198)
        for key_len in (0, 20, 64, 65, 131):
            key = bytes(rng.randrange(256) for _ in range(key_len))
            message = bytes(rng.randrange(256) for _ in range(77))
            self.assertEqual(sha256.hmac_sha256(key, message), sha256.hmac_sha256_ref(key, message))

    def test_block_count_of_the_boot_image(self) -> None:
        """512 KB hashes in 8,193 compressions (8,192 data blocks and one padding block)."""
        self.assertEqual(sha256.blocks(512 * 1024), 8193)
        self.assertEqual(sha256.blocks(55), 1)
        self.assertEqual(sha256.blocks(56), 2)


if __name__ == "__main__":
    unittest.main()
