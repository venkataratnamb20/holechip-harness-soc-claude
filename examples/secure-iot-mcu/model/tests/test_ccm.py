"""Unit tests for npu_golden.ccm: AES-CCM per NIST SP 800-38C."""

from __future__ import annotations

import random
import unittest

from npu_golden import ccm


class CcmTest(unittest.TestCase):
    """Encryption, verification, parameters and the WL-09 block count."""

    def test_sp800_38c_example_1(self) -> None:
        """SP 800-38C appendix C.1: 4-byte payload, 8-byte data, 4-byte tag."""
        key = bytes(range(0x40, 0x50))
        nonce = bytes(range(0x10, 0x17))
        aad = bytes(range(0x00, 0x08))
        payload = bytes(range(0x20, 0x24))
        out = ccm.ccm_encrypt(key, nonce, aad, payload, 4)
        self.assertEqual(out.hex(), "7162015b4dac255d")
        self.assertEqual(ccm.ccm_encrypt_ref(key, nonce, aad, payload, 4), out)
        self.assertEqual(ccm.ccm_decrypt(key, nonce, aad, out, 4), payload)

    def test_tampering_fails_verification(self) -> None:
        """A flipped ciphertext, tag or data bit is refused."""
        rng = random.Random(38)
        key, nonce = bytes(rng.randrange(256) for _ in range(16)), bytes(13)
        out = ccm.ccm_encrypt(key, nonce, b"\x02", bytes(251), 4)
        self.assertEqual(len(out), 255)
        for index in (0, 250, 254):
            bad = bytearray(out)
            bad[index] ^= 1
            self.assertIsNone(ccm.ccm_decrypt(key, nonce, b"\x02", bytes(bad), 4))
        self.assertIsNone(ccm.ccm_decrypt(key, nonce, b"\x03", out, 4))
        self.assertIsNone(ccm.ccm_decrypt(key, nonce, b"\x02", out[:3], 4))

    def test_empty_payload_and_data(self) -> None:
        """Authentication-only and data-free messages round-trip."""
        key = bytes(16)
        tag_only = ccm.ccm_encrypt(key, bytes(13), b"header", b"", 8)
        self.assertEqual(len(tag_only), 8)
        self.assertEqual(ccm.ccm_decrypt(key, bytes(13), b"header", tag_only, 8), b"")
        no_aad = ccm.ccm_encrypt(key, bytes(7), b"", b"payload", 16)
        self.assertEqual(ccm.ccm_decrypt(key, bytes(7), b"", no_aad, 16), b"payload")

    def test_block_operations_of_a_ble_packet(self) -> None:
        """A 251-byte payload with one header byte takes 18 + 17 = 35 blocks."""
        self.assertEqual(ccm.block_operations(1, 251), 35)
        self.assertEqual(ccm.block_operations(0, 0), 2)

    def test_rejects_bad_parameters(self) -> None:
        """Nonce, tag, data and payload limits."""
        key = bytes(16)
        with self.assertRaises(ValueError):
            ccm.ccm_encrypt(key, bytes(6), b"", b"x")
        with self.assertRaises(ValueError):
            ccm.ccm_encrypt(key, bytes(13), b"", b"x", 5)
        with self.assertRaises(ValueError):
            ccm.ccm_encrypt(key, bytes(13), bytes(65280), b"x")
        with self.assertRaises(ValueError):
            ccm.ccm_encrypt(key, bytes(13), b"", bytes(65536))


if __name__ == "__main__":
    unittest.main()
