"""SHA-256 and HMAC-SHA-256 (FIPS 180-4, FIPS 198-1) as the SIM-1 hash engine computes them.

The engine works on 32-bit words: a 64-word message schedule and 64 rounds of
the compression function per 512-bit block (REQ-SEC-005). The round constants
and the initial hash value are derived here from the first primes with exact
integer roots, as FIPS 180-4 defines them, so no constant is typed by hand.

The references are Python's ``hashlib`` and ``hmac`` modules.
"""

from __future__ import annotations

import hashlib
import hmac
from functools import cache

_MASK = 0xFFFFFFFF
BLOCK = 64


def _primes(count: int) -> list[int]:
    """The first ``count`` primes."""
    found: list[int] = []
    candidate = 2
    while len(found) < count:
        if all(candidate % p for p in found if p * p <= candidate):
            found.append(candidate)
        candidate += 1
    return found


def _icbrt(value: int) -> int:
    """Integer cube root (floor) by bisection."""
    low, high = 0, 1 << (value.bit_length() // 3 + 1)
    while low < high:
        mid = (low + high + 1) // 2
        if mid**3 <= value:
            low = mid
        else:
            high = mid - 1
    return low


def _isqrt(value: int) -> int:
    """Integer square root (floor) by Newton's method."""
    if value < 2:
        return value
    x = 1 << ((value.bit_length() + 1) // 2)
    while True:
        y = (x + value // x) // 2
        if y >= x:
            return x
        x = y


@cache
def constants() -> tuple[tuple[int, ...], tuple[int, ...]]:
    """Round constants K and initial hash value H0.

    Returns:
        ``(K, H0)``: the first 32 bits of the fractional parts of the cube roots
        of the first 64 primes, and of the square roots of the first 8 primes.
    """
    primes = _primes(64)
    k = tuple(_icbrt(p << 96) & _MASK for p in primes)
    h0 = tuple(_isqrt(p << 64) & _MASK for p in primes[:8])
    return k, h0


def _rotr(value: int, count: int) -> int:
    """Rotate a 32-bit word right."""
    return ((value >> count) | (value << (32 - count))) & _MASK


def pad(message: bytes) -> bytes:
    """Append the 1 bit, zeros and the 64-bit length (FIPS 180-4 section 5.1.1).

    Args:
        message: Any bytes.

    Returns:
        A multiple of 64 bytes.
    """
    length = len(message) * 8
    padded = message + b"\x80" + bytes(-(len(message) + 9) % BLOCK)
    return padded + length.to_bytes(8, "big")


def compress(state: tuple[int, ...], block: bytes) -> tuple[int, ...]:
    """One SHA-256 compression: message schedule and 64 rounds.

    Args:
        state: Eight 32-bit words.
        block: 64 bytes.

    Returns:
        The next eight state words.
    """
    k = constants()[0]
    w = [int.from_bytes(block[4 * i : 4 * i + 4], "big") for i in range(16)]
    for t in range(16, 64):
        s0 = _rotr(w[t - 15], 7) ^ _rotr(w[t - 15], 18) ^ (w[t - 15] >> 3)
        s1 = _rotr(w[t - 2], 17) ^ _rotr(w[t - 2], 19) ^ (w[t - 2] >> 10)
        w.append((w[t - 16] + s0 + w[t - 7] + s1) & _MASK)
    a, b, c, d, e, f, g, h = state
    for t in range(64):
        big_s1 = _rotr(e, 6) ^ _rotr(e, 11) ^ _rotr(e, 25)
        choose = (e & f) ^ (~e & g)
        t1 = (h + big_s1 + choose + k[t] + w[t]) & _MASK
        big_s0 = _rotr(a, 2) ^ _rotr(a, 13) ^ _rotr(a, 22)
        majority = (a & b) ^ (a & c) ^ (b & c)
        t2 = (big_s0 + majority) & _MASK
        a, b, c, d, e, f, g, h = (t1 + t2) & _MASK, a, b, c, (d + t1) & _MASK, e, f, g
    return tuple((x + y) & _MASK for x, y in zip(state, (a, b, c, d, e, f, g, h), strict=True))


def sha256(message: bytes) -> bytes:
    """SHA-256 digest.

    Args:
        message: Any bytes.

    Returns:
        32 bytes.
    """
    state = constants()[1]
    padded = pad(message)
    for i in range(0, len(padded), BLOCK):
        state = compress(state, padded[i : i + BLOCK])
    return b"".join(word.to_bytes(4, "big") for word in state)


def hmac_sha256(key: bytes, message: bytes) -> bytes:
    """HMAC-SHA-256 (FIPS 198-1).

    Args:
        key: Any length; keys longer than 64 bytes are hashed first.
        message: Any bytes.

    Returns:
        32 bytes.
    """
    if len(key) > BLOCK:
        key = sha256(key)
    key = key + bytes(BLOCK - len(key))
    inner = sha256(bytes(b ^ 0x36 for b in key) + message)
    return sha256(bytes(b ^ 0x5C for b in key) + inner)


def blocks(length: int) -> int:
    """Compression calls for a message of ``length`` bytes.

    Args:
        length: Message bytes.

    Returns:
        Number of 64-byte blocks after padding.
    """
    return (length + 9 + BLOCK - 1) // BLOCK


def sha256_ref(message: bytes) -> bytes:
    """Reference digest from ``hashlib``.

    Args:
        message: Any bytes.

    Returns:
        32 bytes.
    """
    return hashlib.sha256(message).digest()


def hmac_sha256_ref(key: bytes, message: bytes) -> bytes:
    """Reference HMAC from the ``hmac`` module.

    Args:
        key: Any bytes.
        message: Any bytes.

    Returns:
        32 bytes.
    """
    return hmac.new(key, message, hashlib.sha256).digest()
