"""Unit tests for npu_golden.aes against the FIPS 197 known-answer vectors."""

from __future__ import annotations

import random
import unittest

from npu_golden import aes

# FIPS 197 appendix B (AES-128) and appendix C.1 and C.3 (AES-128, AES-256).
KATS = (
    (
        "2b7e151628aed2a6abf7158809cf4f3c",
        "3243f6a8885a308d313198a2e0370734",
        "3925841d02dc09fbdc118597196a0b32",
    ),
    (
        "000102030405060708090a0b0c0d0e0f",
        "00112233445566778899aabbccddeeff",
        "69c4e0d86a7b0430d8cdb78070b4c55a",
    ),
    (
        "000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f",
        "00112233445566778899aabbccddeeff",
        "8ea2b7ca516745bfeafc49904b496089",
    ),
)


class FieldTest(unittest.TestCase):
    """GF(2^8) arithmetic and the S-box."""

    def test_xtime_and_multiply(self) -> None:
        """FIPS 197 section 4.2 examples: {57} x {83} = {c1}, xtime({57}) = {ae}."""
        self.assertEqual(aes.xtime(0x57), 0xAE)
        self.assertEqual(aes.gf_mul(0x57, 0x83), 0xC1)

    def test_inverse(self) -> None:
        """Every non-zero byte times its inverse is one; zero maps to zero."""
        self.assertEqual(aes.gf_inv(0), 0)
        self.assertTrue(all(aes.gf_mul(v, aes.gf_inv(v)) == 1 for v in range(1, 256)))

    def test_sbox_is_a_permutation_with_known_values(self) -> None:
        """S(00) = 63, S(53) = ed, and the inverse S-box undoes it."""
        self.assertEqual(aes.sbox(0x00), 0x63)
        self.assertEqual(aes.sbox(0x53), 0xED)
        self.assertEqual(sorted(aes.sbox(v) for v in range(256)), list(range(256)))
        self.assertTrue(all(aes.inv_sbox(aes.sbox(v)) == v for v in range(256)))


class CipherTest(unittest.TestCase):
    """Encryption, decryption and the key schedule."""

    def test_known_answers(self) -> None:
        """Golden and reference ciphers reproduce the FIPS 197 vectors both ways."""
        for key, plain, cipher in KATS:
            k, p, c = bytes.fromhex(key), bytes.fromhex(plain), bytes.fromhex(cipher)
            self.assertEqual(aes.encrypt_block(k, p), c)
            self.assertEqual(aes.decrypt_block(k, c), p)
            self.assertEqual(aes.encrypt_block_ref(k, p), c)
            self.assertEqual(aes.decrypt_block_ref(k, c), p)

    def test_key_schedule_lengths(self) -> None:
        """10, 12 and 14 rounds for 16-, 24- and 32-byte keys."""
        for size, rounds in ((16, 10), (24, 12), (32, 14)):
            self.assertEqual(len(aes.expand_key(bytes(size))), rounds + 1)
        last = aes.expand_key(bytes.fromhex(KATS[0][0]))[-1]
        self.assertEqual(bytes(last).hex(), "d014f9a8c9ee2589e13f0cc8b6630ca6")

    def test_random_round_trips_agree_with_the_reference(self) -> None:
        """Random keys and blocks: golden equals reference, decrypt inverts encrypt."""
        rng = random.Random(197)
        for _ in range(20):
            key = bytes(rng.randrange(256) for _ in range(rng.choice((16, 24, 32))))
            block = bytes(rng.randrange(256) for _ in range(16))
            cipher = aes.encrypt_block(key, block)
            self.assertEqual(cipher, aes.encrypt_block_ref(key, block))
            self.assertEqual(aes.decrypt_block(key, cipher), block)

    def test_rejects_bad_lengths(self) -> None:
        """Keys of other lengths and blocks of other sizes raise."""
        with self.assertRaises(ValueError):
            aes.expand_key(bytes(15))
        with self.assertRaises(ValueError):
            aes.encrypt_block(bytes(16), bytes(15))


if __name__ == "__main__":
    unittest.main()
