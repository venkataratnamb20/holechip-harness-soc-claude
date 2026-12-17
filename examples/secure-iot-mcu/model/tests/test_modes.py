"""Unit tests for npu_golden.modes against NIST SP 800-38A and the GCM specification."""

from __future__ import annotations

import unittest

from npu_golden import modes

KEY128 = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
KEY256 = bytes.fromhex("603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dff4")
IV = bytes(range(16))
COUNTER = bytes.fromhex("f0f1f2f3f4f5f6f7f8f9fafbfcfdfeff")
PLAIN = bytes.fromhex(
    "6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e51"
    "30c81c46a35ce411e5fbc1191a0a52eff69f2445df4f9b17ad2b417be66c3710"
)


class Sp80038aTest(unittest.TestCase):
    """SP 800-38A appendix F known answers."""

    def test_cbc_aes128_f21(self) -> None:
        """F.2.1 CBC-AES128.Encrypt and F.2.2 Decrypt."""
        expected = bytes.fromhex(
            "7649abac8119b246cee98e9b12e9197d5086cb9b507219ee95db113a917678b2"
            "73bed6b8e3c1743b7116e69e222295163ff1caa1681fac09120eca307586e1a7"
        )
        self.assertEqual(modes.cbc_encrypt(KEY128, IV, PLAIN), expected)
        self.assertEqual(modes.cbc_decrypt(KEY128, IV, expected), PLAIN)
        self.assertEqual(modes.cbc_encrypt_ref(KEY128, IV, PLAIN), expected)

    def test_cbc_aes256_f25(self) -> None:
        """F.2.5 CBC-AES256.Encrypt."""
        expected = bytes.fromhex(
            "f58c4c04d6e5f1ba779eabfb5f7bfbd69cfc4e967edb808d679f777bc6702c7d"
            "39f23369a9d9bacfa530e26304231461b2eb05e2c39be9fcda6c19078c6a9d1b"
        )
        self.assertEqual(modes.cbc_encrypt(KEY256, IV, PLAIN), expected)

    def test_ctr_aes128_f51_and_aes256_f55(self) -> None:
        """F.5.1 CTR-AES128 and F.5.5 CTR-AES256; decryption is the same operation."""
        expected128 = bytes.fromhex(
            "874d6191b620e3261bef6864990db6ce9806f66b7970fdff8617187bb9fffdff"
            "5ae4df3edbd5d35e5b4f09020db03eab1e031dda2fbe03d1792170a0f3009cee"
        )
        expected256 = bytes.fromhex(
            "601ec313775789a5b7a7f504bbf3d228f443e3ca4d62b59aca84e990cacaf5c5"
            "2b0930daa23de94ce87017ba2d84988ddfc9c58db67aada613c2dd08457941a6"
        )
        self.assertEqual(modes.ctr_crypt(KEY128, COUNTER, PLAIN), expected128)
        self.assertEqual(modes.ctr_crypt(KEY128, COUNTER, expected128), PLAIN)
        self.assertEqual(modes.ctr_crypt(KEY256, COUNTER, PLAIN), expected256)

    def test_counter_widths_wrap_differently(self) -> None:
        """A 32-bit counter wraps inside its field; a 128-bit counter carries."""
        start = bytes(12) + b"\xff\xff\xff\xff"
        wide = modes.ctr_crypt(KEY128, start, bytes(32), 128)
        narrow = modes.ctr_crypt(KEY128, start, bytes(32), 32)
        self.assertEqual(wide[:16], narrow[:16])
        self.assertNotEqual(wide[16:], narrow[16:])
        self.assertEqual(narrow, modes.ctr_crypt_ref(KEY128, start, bytes(32), 32))

    def test_rejects_bad_arguments(self) -> None:
        """Short IVs, partial CBC blocks and unknown counter widths raise."""
        with self.assertRaises(ValueError):
            modes.cbc_encrypt(KEY128, IV[:8], PLAIN)
        with self.assertRaises(ValueError):
            modes.cbc_encrypt(KEY128, IV, PLAIN[:15])
        with self.assertRaises(ValueError):
            modes.cbc_decrypt(KEY128, IV, PLAIN[:15])
        with self.assertRaises(ValueError):
            modes.ctr_crypt(KEY128, COUNTER, PLAIN, 64)


class GcmTest(unittest.TestCase):
    """GCM specification test cases 1 to 4 (McGrew and Viega, used by NIST CAVP)."""

    key = bytes.fromhex("feffe9928665731c6d6a8f9467308308")
    iv = bytes.fromhex("cafebabefacedbaddecaf888")
    plain = bytes.fromhex(
        "d9313225f88406e5a55909c5aff5269a86a7a9531534f7da2e4c303d8a318a72"
        "1c3c0c95956809532fcf0e2449a6b525b16aedf5aa0de657ba637b391aafd255"
    )
    cipher = bytes.fromhex(
        "42831ec2217774244b7221b784d0d49ce3aa212f2c02a4e035c17e2329aca12e"
        "21d514b25466931c7d8f6a5aac84aa051ba30b396a0aac973d58e091473f5985"
    )

    def test_cases_1_and_2(self) -> None:
        """Zero key and IV: the empty message and one zero block."""
        self.assertEqual(
            modes.gcm_encrypt(bytes(16), bytes(12), b"", b"").hex(),
            "58e2fccefa7e3061367f1d57a4e7455a",
        )
        self.assertEqual(
            modes.gcm_encrypt(bytes(16), bytes(12), b"", bytes(16)).hex(),
            "0388dace60b6a392f328c2b971b2fe78ab6e47d42cec13bdf53a67b21257bddf",
        )

    def test_cases_3_and_4(self) -> None:
        """Four blocks without AAD; 60 bytes with 20 bytes of AAD."""
        self.assertEqual(
            modes.gcm_encrypt(self.key, self.iv, b"", self.plain),
            self.cipher + bytes.fromhex("4d5c2af327cd64a62cf35abd2ba6fab4"),
        )
        aad = bytes.fromhex("feedfacedeadbeeffeedfacedeadbeefabaddad2")
        sealed = modes.gcm_encrypt(self.key, self.iv, aad, self.plain[:60])
        self.assertEqual(sealed[:60], self.cipher[:60])
        self.assertEqual(sealed[60:].hex(), "5bc94fbc3221a5db94fae95ae7121a47")
        self.assertEqual(
            modes.gcm_decrypt(self.key, self.iv, aad, sealed[:60], sealed[60:]), self.plain[:60]
        )
        self.assertIsNone(modes.gcm_decrypt(self.key, self.iv, aad[1:], sealed[:60], sealed[60:]))
        self.assertEqual(modes.gcm_encrypt_ref(self.key, self.iv, aad, self.plain[:60]), sealed)

    def test_long_iv_and_short_tags(self) -> None:
        """A non-96-bit IV goes through GHASH; tags may be truncated to 12 bytes."""
        iv = bytes(range(60))
        full = modes.gcm_encrypt(self.key, iv, b"ab", self.plain[:20])
        self.assertEqual(full, modes.gcm_encrypt_ref(self.key, iv, b"ab", self.plain[:20]))
        short = modes.gcm_encrypt(self.key, iv, b"ab", self.plain[:20], tag_len=12)
        self.assertEqual(short, full[:-4])
        self.assertEqual(
            modes.gcm_decrypt(self.key, iv, b"ab", short[:20], short[20:]), self.plain[:20]
        )

    def test_gf128_against_the_polynomial_reference(self) -> None:
        """The bit-serial product equals the carry-less product modulo the polynomial."""
        for x, y in (
            (1 << 127, 3),
            (0x66E94BD4EF8A2C3B884CFA59CA342B2E, 0x0388DACE60B6A392F328C2B971B2FE78),
        ):
            self.assertEqual(modes.gf128_mul(x, y), modes._gf128_mul_ref(x, y))

    def test_rejects_bad_arguments(self) -> None:
        """Empty IVs and tag lengths outside 12 to 16 raise."""
        with self.assertRaises(ValueError):
            modes.gcm_encrypt(self.key, b"", b"", b"")
        with self.assertRaises(ValueError):
            modes.gcm_encrypt(self.key, self.iv, b"", b"", tag_len=8)
        with self.assertRaises(ValueError):
            modes.gcm_decrypt(self.key, self.iv, b"", b"", bytes(8))


if __name__ == "__main__":
    unittest.main()
