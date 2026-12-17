"""AES block-cipher modes of the SIM-1 crypto engine (AES.CRYPT).

The masked AES datapath runs CBC and CTR (NIST SP 800-38A) and GCM (NIST
SP 800-38D) in hardware: the engine keeps the chaining value or the counter in
its IV registers and, for GCM, multiplies in GF(2^128) in its GHASH unit.
ECB is :func:`npu_golden.aes.encrypt_block`; CCM is sequenced by the secure
core from CBC-MAC and CTR passes (:mod:`npu_golden.ccm`).

The engine processes whole 16-byte blocks for CBC; CTR and GCM accept any
length (the last keystream block is truncated). The ``*_ref`` functions are
second implementations written from the standards' definitions (a bit-serial
GF(2^128) product, a counter kept as an integer) so a test can compare them.
"""

from __future__ import annotations

from npu_golden import aes

BLOCK = aes.BLOCK
#: GCM's reduction constant R = 11100001 || 0^120 (SP 800-38D section 6.3).
_R = 0xE1 << 120
_MASK128 = (1 << 128) - 1


def _xor(a: bytes, b: bytes) -> bytes:
    """Byte-wise XOR of two equally long strings."""
    return bytes(x ^ y for x, y in zip(a, b, strict=True))


def _blocks(data: bytes) -> list[bytes]:
    """Split data into 16-byte blocks; the last may be short."""
    return [data[i : i + BLOCK] for i in range(0, len(data), BLOCK)]


def _check_iv(iv: bytes) -> None:
    """Raise ValueError unless the IV or counter block is 16 bytes."""
    if len(iv) != BLOCK:
        raise ValueError("the IV or initial counter block must be 16 bytes")


def cbc_encrypt(key: bytes, iv: bytes, plaintext: bytes) -> bytes:
    """CBC encryption (SP 800-38A section 6.2), no padding.

    Args:
        key: 16- or 32-byte AES key.
        iv: 16-byte initialisation vector.
        plaintext: Whole blocks.

    Returns:
        The ciphertext, as long as the plaintext.

    Raises:
        ValueError: For a bad IV or a length that is not a multiple of 16.
    """
    _check_iv(iv)
    if len(plaintext) % BLOCK:
        raise ValueError("CBC takes whole 16-byte blocks")
    chain, out = iv, b""
    for block in _blocks(plaintext):
        chain = aes.encrypt_block(key, _xor(block, chain))
        out += chain
    return out


def cbc_decrypt(key: bytes, iv: bytes, ciphertext: bytes) -> bytes:
    """CBC decryption (SP 800-38A section 6.2), no padding.

    Args:
        key: 16- or 32-byte AES key.
        iv: 16-byte initialisation vector.
        ciphertext: Whole blocks.

    Returns:
        The plaintext.

    Raises:
        ValueError: For a bad IV or a length that is not a multiple of 16.
    """
    _check_iv(iv)
    if len(ciphertext) % BLOCK:
        raise ValueError("CBC takes whole 16-byte blocks")
    chain, out = iv, b""
    for block in _blocks(ciphertext):
        out += _xor(aes.decrypt_block(key, block), chain)
        chain = block
    return out


def _increment(counter: bytes, bits: int) -> bytes:
    """Add one to the low ``bits`` bits of a counter block, modulo 2**bits."""
    value = int.from_bytes(counter, "big")
    low = (value + 1) & ((1 << bits) - 1)
    return ((value >> bits << bits) | low).to_bytes(BLOCK, "big")


def ctr_crypt(key: bytes, counter: bytes, data: bytes, counter_bits: int = 128) -> bytes:
    """CTR encryption or decryption (SP 800-38A section 6.5).

    Args:
        key: 16- or 32-byte AES key.
        counter: 16-byte initial counter block.
        data: Any length; the last keystream block is truncated.
        counter_bits: Width of the incremented field at the low end of the
            block: 128 (the whole block) or 32 (GCM's ``inc32``).

    Returns:
        ``data`` XOR the keystream.

    Raises:
        ValueError: For a bad counter block or counter width.
    """
    _check_iv(counter)
    if counter_bits not in (32, 128):
        raise ValueError("counter_bits must be 32 or 128")
    out = b""
    for block in _blocks(data):
        out += _xor(block, aes.encrypt_block(key, counter)[: len(block)])
        counter = _increment(counter, counter_bits)
    return out


def gf128_mul(x: int, y: int) -> int:
    """Multiply two GF(2^128) elements in GCM's bit order (SP 800-38D algorithm 1).

    The hardware's GHASH unit computes the product 8 bits of ``y`` per cycle;
    this is the same function written one bit at a time.

    Args:
        x: 128-bit element (the block read as a big-endian integer).
        y: 128-bit element.

    Returns:
        ``x * y`` in GF(2^128) modulo ``x^128 + x^7 + x^2 + x + 1``.
    """
    z, v = 0, y
    for i in range(127, -1, -1):
        if x >> i & 1:
            z ^= v
        v = (v >> 1) ^ _R if v & 1 else v >> 1
    return z


def ghash(h: bytes, data: bytes) -> bytes:
    """GHASH_H over data whose length is a multiple of 16 (SP 800-38D algorithm 2).

    Args:
        h: The hash subkey ``CIPH_K(0^128)``.
        data: Whole blocks.

    Returns:
        The 16-byte hash.
    """
    key, y = int.from_bytes(h, "big"), 0
    for block in _blocks(data):
        y = gf128_mul(y ^ int.from_bytes(block, "big"), key)
    return y.to_bytes(BLOCK, "big")


def _pad16(data: bytes) -> bytes:
    """Zero-pad to a whole number of blocks."""
    return data + bytes(-len(data) % BLOCK)


def _j0(h: bytes, iv: bytes) -> bytes:
    """Pre-counter block J0 (SP 800-38D section 7.1, step 2)."""
    if not iv:
        raise ValueError("the GCM IV must not be empty")
    if len(iv) == 12:
        return iv + b"\x00\x00\x00\x01"
    return ghash(h, _pad16(iv) + bytes(8) + (8 * len(iv)).to_bytes(8, "big"))


def _gcm_tag(key: bytes, h: bytes, j0: bytes, aad: bytes, ciphertext: bytes) -> bytes:
    """GCM authentication tag over AAD and ciphertext."""
    lengths = (8 * len(aad)).to_bytes(8, "big") + (8 * len(ciphertext)).to_bytes(8, "big")
    s = ghash(h, _pad16(aad) + _pad16(ciphertext) + lengths)
    return _xor(aes.encrypt_block(key, j0), s)


def gcm_encrypt(key: bytes, iv: bytes, aad: bytes, plaintext: bytes, tag_len: int = 16) -> bytes:
    """GCM authenticated encryption (SP 800-38D algorithm 4).

    Args:
        key: 16- or 32-byte AES key.
        iv: Non-empty IV (12 bytes is the fast path).
        aad: Additional authenticated data.
        plaintext: Any length.
        tag_len: Tag bytes, 12 to 16.

    Returns:
        ``ciphertext || tag``.

    Raises:
        ValueError: For an empty IV or a tag length outside 12 to 16.
    """
    if not 12 <= tag_len <= 16:
        raise ValueError("tag_len must be 12 to 16 bytes")
    h = aes.encrypt_block(key, bytes(BLOCK))
    j0 = _j0(h, iv)
    ciphertext = ctr_crypt(key, _increment(j0, 32), plaintext, counter_bits=32)
    return ciphertext + _gcm_tag(key, h, j0, aad, ciphertext)[:tag_len]


def gcm_decrypt(key: bytes, iv: bytes, aad: bytes, ciphertext: bytes, tag: bytes) -> bytes | None:
    """GCM authenticated decryption (SP 800-38D algorithm 5).

    Args:
        key: 16- or 32-byte AES key.
        iv: The encryption IV.
        aad: Additional authenticated data.
        ciphertext: The ciphertext without its tag.
        tag: The received tag, 12 to 16 bytes.

    Returns:
        The plaintext, or None when the tag does not verify (the engine
        releases no plaintext then).

    Raises:
        ValueError: For an empty IV or a tag length outside 12 to 16.
    """
    if not 12 <= len(tag) <= 16:
        raise ValueError("the tag must be 12 to 16 bytes")
    h = aes.encrypt_block(key, bytes(BLOCK))
    j0 = _j0(h, iv)
    expected = _gcm_tag(key, h, j0, aad, ciphertext)[: len(tag)]
    diff = 0
    for a, b in zip(expected, tag, strict=True):
        diff |= a ^ b
    if diff:
        return None
    return ctr_crypt(key, _increment(j0, 32), ciphertext, counter_bits=32)


def _gf128_mul_ref(x: int, y: int) -> int:
    """Carry-less product reduced modulo the GCM polynomial, in reflected bit order."""

    def reflect(value: int) -> int:
        return int(f"{value:0128b}"[::-1], 2)

    a, b, product = reflect(x), reflect(y), 0
    for i in range(128):
        if b >> i & 1:
            product ^= a << i
    poly = (1 << 128) | 0x87
    for i in range(254, 127, -1):
        if product >> i & 1:
            product ^= poly << (i - 128)
    return reflect(product & _MASK128)


def gcm_encrypt_ref(
    key: bytes, iv: bytes, aad: bytes, plaintext: bytes, tag_len: int = 16
) -> bytes:
    """Second GCM implementation: integer counter, polynomial-basis GHASH.

    Args:
        key: AES key.
        iv: IV.
        aad: Additional authenticated data.
        plaintext: Plaintext.
        tag_len: Tag bytes.

    Returns:
        ``ciphertext || tag``.
    """
    hkey = int.from_bytes(aes.encrypt_block_ref(key, bytes(BLOCK)), "big")

    def gh(data: bytes) -> int:
        y = 0
        for i in range(0, len(data), BLOCK):
            y = _gf128_mul_ref(y ^ int.from_bytes(data[i : i + BLOCK], "big"), hkey)
        return y

    if len(iv) == 12:
        j0 = int.from_bytes(iv + b"\x00\x00\x00\x01", "big")
    else:
        j0 = gh(_pad16(iv) + bytes(8) + (8 * len(iv)).to_bytes(8, "big"))
    out = bytearray()
    for index in range(0, len(plaintext), BLOCK):
        ctr = (j0 & ~0xFFFFFFFF) | ((j0 + 1 + index // BLOCK) & 0xFFFFFFFF)
        stream = aes.encrypt_block_ref(key, ctr.to_bytes(BLOCK, "big"))
        out += bytes(p ^ s for p, s in zip(plaintext[index : index + BLOCK], stream, strict=False))
    ciphertext = bytes(out)
    lengths = (8 * len(aad)).to_bytes(8, "big") + (8 * len(ciphertext)).to_bytes(8, "big")
    s = gh(_pad16(aad) + _pad16(ciphertext) + lengths)
    first = aes.encrypt_block_ref(key, j0.to_bytes(BLOCK, "big"))
    tag = (int.from_bytes(first, "big") ^ s).to_bytes(BLOCK, "big")
    return ciphertext + tag[:tag_len]


def cbc_encrypt_ref(key: bytes, iv: bytes, plaintext: bytes) -> bytes:
    """Second CBC implementation on the reference cipher.

    Args:
        key: AES key.
        iv: IV.
        plaintext: Whole blocks.

    Returns:
        The ciphertext.
    """
    chain, out = iv, bytearray()
    for i in range(0, len(plaintext), BLOCK):
        chain = aes.encrypt_block_ref(
            key, bytes(a ^ b for a, b in zip(plaintext[i : i + 16], chain, strict=True))
        )
        out += chain
    return bytes(out)


def ctr_crypt_ref(key: bytes, counter: bytes, data: bytes, counter_bits: int = 128) -> bytes:
    """Second CTR implementation on the reference cipher with an integer counter.

    Args:
        key: AES key.
        counter: Initial counter block.
        data: Data.
        counter_bits: Incremented width.

    Returns:
        ``data`` XOR the keystream.
    """
    start = int.from_bytes(counter, "big")
    high, low_mask = start >> counter_bits << counter_bits, (1 << counter_bits) - 1
    out = bytearray()
    for index in range(0, len(data), BLOCK):
        value = high | ((start + index // BLOCK) & low_mask)
        stream = aes.encrypt_block_ref(key, value.to_bytes(BLOCK, "big"))
        out += bytes(d ^ s for d, s in zip(data[index : index + BLOCK], stream, strict=False))
    return bytes(out)
