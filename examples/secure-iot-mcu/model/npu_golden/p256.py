"""NIST P-256 arithmetic as the SIM-1 big-number engine's firmware computes it.

Scalar multiplication uses Jacobian coordinates and a Montgomery ladder (one
addition and one doubling per key bit, whatever the bit), the structure the
secure subsystem's constant-time firmware follows (REQ-SEC-006). On top of
it: ECDH (WL-10, REQ-PERF-006), ECDSA signing with a given nonce and ECDSA
verification (secure boot, WL-08, REQ-SEC-001).

The curve constants are those of FIPS 186-4 / SP 800-186; the tests check
that the base point lies on the curve and that ``n * G`` is the point at
infinity, so a mistyped constant cannot pass. The ``*_ref`` functions are an
independent affine double-and-add implementation with one inversion per step.

Points are ``(x, y)`` tuples of integers; ``None`` is the point at infinity.
"""

from __future__ import annotations

P = 2**256 - 2**224 + 2**192 + 2**96 - 1
A = P - 3
B = 0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B
N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
G = (
    0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
    0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5,
)
BITS = 256

Point = tuple[int, int] | None
Jacobian = tuple[int, int, int]
_INFINITY: Jacobian = (1, 1, 0)


def on_curve(point: Point) -> bool:
    """Return True for an affine point on y^2 = x^3 - 3x + b (mod p).

    Args:
        point: An affine point or None.

    Returns:
        Whether the point lies on the curve (infinity does not count).
    """
    if point is None:
        return False
    x, y = point
    in_field = 0 <= x < P and 0 <= y < P
    return in_field and (y * y - (x * x * x + A * x + B)) % P == 0


def _double(pt: Jacobian) -> Jacobian:
    """Jacobian doubling for a = -3 (dbl-2001-b)."""
    x, y, z = pt
    if z == 0 or y == 0:
        return _INFINITY
    delta = z * z % P
    gamma = y * y % P
    beta = x * gamma % P
    alpha = 3 * (x - delta) * (x + delta) % P
    x3 = (alpha * alpha - 8 * beta) % P
    z3 = ((y + z) ** 2 - gamma - delta) % P
    y3 = (alpha * (4 * beta - x3) - 8 * gamma * gamma) % P
    return x3, y3, z3


def _add(p1: Jacobian, p2: Jacobian) -> Jacobian:
    """Jacobian addition (add-2007-bl), handling infinity and doubling."""
    if p1[2] == 0:
        return p2
    if p2[2] == 0:
        return p1
    x1, y1, z1 = p1
    x2, y2, z2 = p2
    z1z1, z2z2 = z1 * z1 % P, z2 * z2 % P
    u1, u2 = x1 * z2z2 % P, x2 * z1z1 % P
    s1, s2 = y1 * z2 * z2z2 % P, y2 * z1 * z1z1 % P
    if u1 == u2:
        return _double(p1) if s1 == s2 else _INFINITY
    h, r = (u2 - u1) % P, (s2 - s1) % P
    h2 = h * h % P
    h3 = h * h2 % P
    u1h2 = u1 * h2 % P
    x3 = (r * r - h3 - 2 * u1h2) % P
    y3 = (r * (u1h2 - x3) - s1 * h3) % P
    z3 = h * z1 * z2 % P
    return x3, y3, z3


def _to_affine(pt: Jacobian) -> Point:
    """Convert to affine coordinates with one inversion."""
    x, y, z = pt
    if z == 0:
        return None
    zinv = pow(z, P - 2, P)
    zinv2 = zinv * zinv % P
    return x * zinv2 % P, y * zinv2 * zinv % P


def scalar_mult(k: int, point: Point) -> Point:
    """Montgomery-ladder scalar multiplication.

    Args:
        k: Scalar, 0 <= k < 2**256.
        point: An affine point on the curve.

    Returns:
        ``k * point`` in affine coordinates, or None for infinity.

    Raises:
        ValueError: For a scalar out of range or a point off the curve.
    """
    if not 0 <= k < 1 << BITS:
        raise ValueError("the scalar must be in [0, 2**256)")
    if not on_curve(point):
        raise ValueError("the point is not on P-256")
    assert point is not None
    r0, r1 = _INFINITY, (point[0], point[1], 1)
    for bit in range(BITS - 1, -1, -1):
        if (k >> bit) & 1:
            r0, r1 = _add(r0, r1), _double(r1)
        else:
            r1, r0 = _add(r0, r1), _double(r0)
    return _to_affine(r0)


def public_key(private: int) -> Point:
    """Public key ``d * G``.

    Args:
        private: Private key, 1 <= d < n.

    Returns:
        The public point.

    Raises:
        ValueError: For a private key out of range.
    """
    if not 1 <= private < N:
        raise ValueError("the private key must be in [1, n)")
    return scalar_mult(private, G)


def ecdh(private: int, peer: Point) -> bytes:
    """ECDH shared secret: the x coordinate of ``d * Q``.

    Args:
        private: Own private key, 1 <= d < n.
        peer: The peer's public point (validated on the curve).

    Returns:
        32 bytes, big-endian.

    Raises:
        ValueError: For a key out of range, a point off the curve, or an
            infinite result.
    """
    if not 1 <= private < N:
        raise ValueError("the private key must be in [1, n)")
    shared = scalar_mult(private, peer)
    if shared is None:
        raise ValueError("the shared point is at infinity")
    return shared[0].to_bytes(32, "big")


def _digest_int(digest: bytes) -> int:
    """The leftmost 256 bits of a digest as an integer."""
    return int.from_bytes(digest[:32], "big")


def ecdsa_sign(private: int, digest: bytes, nonce: int) -> tuple[int, int]:
    """ECDSA signature with a given per-message nonce.

    Args:
        private: Private key, 1 <= d < n.
        digest: Message digest (SHA-256 output).
        nonce: Per-message secret k, 1 <= k < n.

    Returns:
        ``(r, s)``.

    Raises:
        ValueError: For a nonce out of range or a zero r or s.
    """
    if not 1 <= nonce < N:
        raise ValueError("the nonce must be in [1, n)")
    point = scalar_mult(nonce, G)
    assert point is not None
    r = point[0] % N
    s = pow(nonce, -1, N) * (_digest_int(digest) + r * private) % N
    if r == 0 or s == 0:
        raise ValueError("choose another nonce")
    return r, s


def ecdsa_verify(public: Point, digest: bytes, r: int, s: int) -> bool:
    """ECDSA verification (secure boot, REQ-SEC-001).

    Args:
        public: Signer's public point.
        digest: Message digest.
        r: Signature r.
        s: Signature s.

    Returns:
        True when the signature verifies.
    """
    if not (1 <= r < N and 1 <= s < N and on_curve(public)):
        return False
    w = pow(s, -1, N)
    u1, u2 = _digest_int(digest) * w % N, r * w % N
    a = scalar_mult(u1, G)
    b = scalar_mult(u2, public)
    ja = (a[0], a[1], 1) if a else _INFINITY
    jb = (b[0], b[1], 1) if b else _INFINITY
    total = _to_affine(_add(ja, jb))
    return total is not None and total[0] % N == r


# --------------------------------------------------------------------------
# Independent reference: affine double-and-add
# --------------------------------------------------------------------------


def _ref_add(p1: Point, p2: Point) -> Point:
    """Affine addition with a modular inverse."""
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    if p1[0] == p2[0] and (p1[1] + p2[1]) % P == 0:
        return None
    if p1 == p2:
        slope = (3 * p1[0] * p1[0] + A) * pow(2 * p1[1], -1, P) % P
    else:
        slope = (p2[1] - p1[1]) * pow(p2[0] - p1[0], -1, P) % P
    x3 = (slope * slope - p1[0] - p2[0]) % P
    return x3, (slope * (p1[0] - x3) - p1[1]) % P


def scalar_mult_ref(k: int, point: Point) -> Point:
    """Reference right-to-left double-and-add in affine coordinates.

    Args:
        k: Scalar.
        point: Affine point.

    Returns:
        ``k * point``.
    """
    result, addend = None, point
    while k:
        if k & 1:
            result = _ref_add(result, addend)
        addend = _ref_add(addend, addend)
        k >>= 1
    return result


def ecdh_ref(private: int, peer: Point) -> bytes:
    """Reference ECDH.

    Args:
        private: Private key.
        peer: Peer public point.

    Returns:
        32 bytes.
    """
    shared = scalar_mult_ref(private, peer)
    assert shared is not None
    return shared[0].to_bytes(32, "big")


def ecdsa_verify_ref(public: Point, digest: bytes, r: int, s: int) -> bool:
    """Reference ECDSA verification.

    Args:
        public: Public point.
        digest: Message digest.
        r: Signature r.
        s: Signature s.

    Returns:
        True when the signature verifies.
    """
    if not (1 <= r < N and 1 <= s < N):
        return False
    w = pow(s, -1, N)
    total = _ref_add(
        scalar_mult_ref(_digest_int(digest) * w % N, G), scalar_mult_ref(r * w % N, public)
    )
    return total is not None and total[0] % N == r
