"""Unit tests for npu_golden.p256: curve constants, ECDH and ECDSA."""

from __future__ import annotations

import random
import unittest

from npu_golden import p256, sha256


class CurveTest(unittest.TestCase):
    """The constants define P-256: G on the curve, n * G at infinity."""

    def test_base_point_and_order(self) -> None:
        """G is on the curve, (n - 1) * G = -G and n * G is the point at infinity."""
        self.assertTrue(p256.on_curve(p256.G))
        minus_g = (p256.G[0], (-p256.G[1]) % p256.P)
        self.assertEqual(p256.scalar_mult(p256.N - 1, p256.G), minus_g)
        self.assertIsNone(p256.scalar_mult_ref(p256.N, p256.G))
        self.assertIsNone(p256.scalar_mult(p256.N, p256.G))

    def test_small_multiples_agree_with_the_reference(self) -> None:
        """Ladder and affine double-and-add agree for 0 to 20 and random scalars."""
        rng = random.Random(256)
        scalars = list(range(21)) + [rng.randrange(p256.N) for _ in range(5)]
        for k in scalars:
            self.assertEqual(p256.scalar_mult(k, p256.G), p256.scalar_mult_ref(k, p256.G), k)

    def test_rejects_bad_scalars_and_points(self) -> None:
        """Out-of-range scalars, points off the curve and infinity raise."""
        with self.assertRaises(ValueError):
            p256.scalar_mult(-1, p256.G)
        with self.assertRaises(ValueError):
            p256.scalar_mult(1, (p256.G[0], p256.G[1] + 1))
        with self.assertRaises(ValueError):
            p256.scalar_mult(1, None)
        with self.assertRaises(ValueError):
            p256.public_key(0)


class EcdhTest(unittest.TestCase):
    """Key agreement (WL-10)."""

    def test_shared_secret_is_symmetric(self) -> None:
        """d_a * Q_b == d_b * Q_a, and both equal the reference."""
        rng = random.Random(5903)
        a, b = rng.randrange(1, p256.N), rng.randrange(1, p256.N)
        qa, qb = p256.public_key(a), p256.public_key(b)
        self.assertEqual(p256.ecdh(a, qb), p256.ecdh(b, qa))
        self.assertEqual(p256.ecdh(a, qb), p256.ecdh_ref(a, qb))

    def test_rejects_bad_private_keys(self) -> None:
        """A private key of zero or n raises."""
        with self.assertRaises(ValueError):
            p256.ecdh(0, p256.G)
        with self.assertRaises(ValueError):
            p256.ecdh(p256.N, p256.G)


class EcdsaTest(unittest.TestCase):
    """Signing and verification (secure boot, WL-08)."""

    def test_sign_then_verify(self) -> None:
        """A signature verifies; a changed digest, r or s does not."""
        rng = random.Random(1864)
        d = rng.randrange(1, p256.N)
        q = p256.public_key(d)
        digest = sha256.sha256(b"SIM-1 application image")
        r, s = p256.ecdsa_sign(d, digest, rng.randrange(1, p256.N))
        self.assertTrue(p256.ecdsa_verify(q, digest, r, s))
        self.assertTrue(p256.ecdsa_verify_ref(q, digest, r, s))
        tampered = bytes([digest[0] ^ 0x80]) + digest[1:]
        self.assertFalse(p256.ecdsa_verify(q, tampered, r, s))
        self.assertFalse(p256.ecdsa_verify(q, digest, r, s % (p256.N - 1) + 1))
        self.assertFalse(p256.ecdsa_verify(q, digest, 0, s))
        self.assertFalse(p256.ecdsa_verify_ref(q, digest, r, 0))

    def test_rejects_a_bad_nonce(self) -> None:
        """A nonce outside [1, n) raises."""
        with self.assertRaises(ValueError):
            p256.ecdsa_sign(1, bytes(32), 0)


class StandardVectorTest(unittest.TestCase):
    """Known answers from outside this project: NIST CAVS ECC CDH and RFC 6979."""

    def test_cavs_cdh_p256_count0(self) -> None:
        """NIST CAVS ECC CDH primitive, P-256 COUNT 0: QIUT and Z."""
        private = 0x7D7DC5F71EB29DDAF80D6214632EEAE03D9058AF1FB6D22ED80BADB62BC1A534
        peer = (
            0x700C48F77F56584C5CC632CA65640DB91B6BACCE3A4DF6B42CE7CC838833D287,
            0xDB71E509E3FD9B060DDB20BA5C51DCC5948D46FBF640DFE0441782CAB85FA4AC,
        )
        self.assertEqual(
            p256.public_key(private),
            (
                0xEAD218590119E8876B29146FF89CA61770C4EDBBF97D38CE385ED281D8A6B230,
                0x28AF61281FD35E2FA7002523ACC85A429CB06EE6648325389F59EDFCE1405141,
            ),
        )
        self.assertEqual(
            p256.ecdh(private, peer).hex(),
            "46fc62106420ff012e54a434fbdd2d25ccc5852060561e68040dd7778997bd7b",
        )

    def test_rfc6979_p256_sha256_sample(self) -> None:
        """RFC 6979 A.2.5: the deterministic signature of "sample" signs and verifies."""
        private = 0xC9AFA9D845BA75166B5C215767B1D6934E50C3DB36E89B127B8A622B120F6721
        nonce = 0xA6E3C57DD01ABE90086538398355DD4C3B17AA873382B0F24D6129493D8AAD60
        digest = sha256.sha256(b"sample")
        r, s = p256.ecdsa_sign(private, digest, nonce)
        self.assertEqual(r, 0xEFD48B2AACB6A8FD1140DD9CD45E81D69D2C877B56AAF991C34D0EA84EAF3716)
        self.assertEqual(s, 0xF7CB1C942D657C41D436C7A1B6E29F65F3E900DBB9AFF4064DC4AB2F843ACDA8)
        public = p256.public_key(private)
        assert public is not None
        self.assertTrue(p256.ecdsa_verify(public, digest, r, s))
        self.assertTrue(p256.ecdsa_verify_ref(public, digest, r, s))


if __name__ == "__main__":
    unittest.main()
