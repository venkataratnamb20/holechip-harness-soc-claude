"""Property-based tests of the golden model (need the hypothesis package).

Without hypothesis the whole module is skipped, so ``unittest discover`` and
plain pytest still pass; install it as a development dependency of the chip
project to run these.
"""

from __future__ import annotations

import math
import unittest
from fractions import Fraction

try:
    from hypothesis import given, settings
    from hypothesis import strategies as st
except ImportError as exc:
    raise unittest.SkipTest("hypothesis is not installed") from exc

from npu_golden import aes, ccm, gemm, quant, sha256

INT8 = st.integers(min_value=-128, max_value=127)
INT32 = st.integers(min_value=-(2**31), max_value=2**31 - 1)
FACTORS = st.floats(min_value=1e-9, max_value=1e4, allow_nan=False, allow_infinity=False)
#: Requantisation factors the NPU supports: (0, 1).
SUB_ONE = st.floats(min_value=1e-9, max_value=0.9999, allow_nan=False, allow_infinity=False)
FAST = settings(max_examples=150, deadline=None)


class QuantProperties(unittest.TestCase):
    """Saturation, multiplier encoding and requantisation."""

    @FAST
    @given(value=st.integers(), bits=st.integers(min_value=2, max_value=40), signed=st.booleans())
    def test_saturate_stays_in_range(self, value: int, bits: int, signed: bool) -> None:
        """The result is inside the range and equals the input when it fits."""
        low, high = quant.int_range(bits, signed)
        result = quant.saturate(value, bits, signed)
        self.assertTrue(low <= result <= high)
        if low <= value <= high:
            self.assertEqual(result, value)

    @FAST
    @given(real=FACTORS)
    def test_multiplier_is_close(self, real: float) -> None:
        """The encoded factor m / 2**s is within 2**-31 (relative) of the real one."""
        multiplier, shift = quant.quantize_multiplier(real)
        error = abs(Fraction(multiplier, 2**shift) - Fraction(real))
        self.assertLessEqual(error, Fraction(real) / 2**31)

    @FAST
    @given(acc=INT32, real=SUB_ONE, zero_point=st.integers(-20, 20))
    def test_requantize_matches_two_exact_roundings(
        self, acc: int, real: float, zero_point: int
    ) -> None:
        """The result equals round-half-up to 2**-(s-31), then round-half-away, plus the zero point.

        This rational formulation of gemmlowp's two steps is written without
        the C truncation and masks the golden function uses.
        """
        multiplier, shift = quant.quantize_multiplier(real)
        first = math.floor(Fraction(acc * multiplier, 2**31) + Fraction(1, 2))
        exact = quant.round_half_away(Fraction(first, 2 ** (shift - 31))) + zero_point
        got = quant.requantize(acc, multiplier, shift, zero_point=zero_point)
        self.assertEqual(got, quant.saturate(exact, 8))

    @FAST
    @given(acc=st.integers(-(2**24), 2**24), real=SUB_ONE)
    def test_requantize_error_is_bounded(self, acc: int, real: float) -> None:
        """Before saturation the error is within requantize_error_bound plus the mantissa error."""
        multiplier, shift = quant.quantize_multiplier(real)
        got = quant.requantize(acc, multiplier, shift, bits=32)
        error = abs(got - Fraction(acc) * Fraction(real))
        slack = Fraction(abs(acc)) * Fraction(real) / 2**30
        self.assertLessEqual(error, Fraction(quant.requantize_error_bound(shift)) + slack)


class GemmProperties(unittest.TestCase):
    """GEMM exactness."""

    @FAST
    @given(
        data=st.data(),
        m=st.integers(1, 3),
        k=st.integers(1, 8),
        n=st.integers(1, 3),
    )
    def test_gemm_equals_the_reference(self, data: st.DataObject, m: int, k: int, n: int) -> None:
        """Integer GEMM equals the float reference for INT8 operands."""
        a = data.draw(st.lists(st.lists(INT8, min_size=k, max_size=k), min_size=m, max_size=m))
        b = data.draw(st.lists(st.lists(INT8, min_size=n, max_size=n), min_size=k, max_size=k))
        got = gemm.gemm_i8(a, b)
        self.assertEqual([[float(v) for v in row] for row in got], gemm.gemm_ref(a, b))


class CryptoProperties(unittest.TestCase):
    """Round trips and agreement with the references."""

    @FAST
    @given(
        key=st.binary(min_size=16, max_size=16) | st.binary(min_size=32, max_size=32),
        block=st.binary(min_size=16, max_size=16),
    )
    def test_aes_round_trip(self, key: bytes, block: bytes) -> None:
        """Decrypt inverts encrypt and both equal the reference cipher."""
        cipher = aes.encrypt_block(key, block)
        self.assertEqual(cipher, aes.encrypt_block_ref(key, block))
        self.assertEqual(aes.decrypt_block(key, cipher), block)

    @FAST
    @given(
        key=st.binary(min_size=16, max_size=16),
        nonce=st.binary(min_size=13, max_size=13),
        aad=st.binary(max_size=4),
        payload=st.binary(max_size=80),
    )
    def test_ccm_round_trip(self, key: bytes, nonce: bytes, aad: bytes, payload: bytes) -> None:
        """CCM decryption returns the payload; the length grows by the tag."""
        out = ccm.ccm_encrypt(key, nonce, aad, payload, 4)
        self.assertEqual(len(out), len(payload) + 4)
        self.assertEqual(ccm.ccm_decrypt(key, nonce, aad, out, 4), payload)

    @FAST
    @given(message=st.binary(max_size=300), key=st.binary(max_size=100))
    def test_sha256_and_hmac_match_the_standard_library(self, message: bytes, key: bytes) -> None:
        """Digest and MAC equal hashlib and hmac."""
        self.assertEqual(sha256.sha256(message), sha256.sha256_ref(message))
        self.assertEqual(sha256.hmac_sha256(key, message), sha256.hmac_sha256_ref(key, message))
