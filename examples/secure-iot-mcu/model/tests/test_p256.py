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


if __name__ == "__main__":
    unittest.main()
