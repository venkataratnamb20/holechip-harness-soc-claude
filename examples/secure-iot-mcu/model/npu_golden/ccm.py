"""AES-CCM (NIST SP 800-38C) as the SIM-1 crypto engine sequences it.

CCM is CBC-MAC over the formatted block B0, the encoded associated data and
the payload, plus CTR encryption of the payload and of the tag. The Bluetooth
LE link layer uses a 13-byte nonce, one header byte of associated data and a
4-byte MIC; a 251-byte payload then takes 18 CBC-MAC and 17 CTR block
operations (REQ-PERF-005, WL-09).

The golden functions call :func:`npu_golden.aes.encrypt_block`; the reference
:func:`ccm_encrypt_ref` repeats the construction on the independent reference
cipher. Associated data shorter than 2**16 - 2**8 bytes is supported.
"""

from __future__ import annotations

from collections.abc import Callable

from npu_golden import aes

Cipher = Callable[[bytes, bytes], bytes]
_MAX_AAD = (1 << 16) - (1 << 8)


def _check(nonce: bytes, aad: bytes, payload_len: int, tag_len: int) -> int:
    """Validate the parameters; return q, the length of the length field."""
    if not 7 <= len(nonce) <= 13:
        raise ValueError("the nonce is 7 to 13 bytes")
    if tag_len not in (4, 6, 8, 10, 12, 14, 16):
        raise ValueError("the tag is 4, 6, 8, 10, 12, 14 or 16 bytes")
    if len(aad) >= _MAX_AAD:
        raise ValueError("associated data of 2**16 - 2**8 bytes or more is not supported")
    q = 15 - len(nonce)
    if payload_len >= 1 << (8 * q):
        raise ValueError("the payload is too long for this nonce")
    return q


def _blocks(data: bytes) -> list[bytes]:
    """Split into 16-byte blocks, zero-padding the last one."""
    padded = data + bytes(-len(data) % aes.BLOCK)
    return [padded[i : i + aes.BLOCK] for i in range(0, len(padded), aes.BLOCK)]


def _xor(a: bytes, b: bytes) -> bytes:
    """XOR two byte strings over the shorter length."""
    return bytes(x ^ y for x, y in zip(a, b, strict=False))


def _mac(
    cipher: Cipher, key: bytes, nonce: bytes, aad: bytes, payload: bytes, tag_len: int
) -> bytes:
    """CBC-MAC of the formatted input; returns the full 16-byte last block."""
    q = 15 - len(nonce)
    flags = (0x40 if aad else 0) | (((tag_len - 2) // 2) << 3) | (q - 1)
    b0 = bytes([flags]) + nonce + len(payload).to_bytes(q, "big")
    blocks = [b0]
    if aad:
        blocks += _blocks(len(aad).to_bytes(2, "big") + aad)
    blocks += _blocks(payload) if payload else []
    y = bytes(aes.BLOCK)
    for block in blocks:
        y = cipher(key, _xor(y, block))
    return y


def _counter(nonce: bytes, index: int) -> bytes:
    """Counter block Ctr_i: flags q - 1, the nonce, the index in q bytes."""
    q = 15 - len(nonce)
    return bytes([q - 1]) + nonce + index.to_bytes(q, "big")


def _ctr(cipher: Cipher, key: bytes, nonce: bytes, data: bytes) -> bytes:
    """CTR keystream from counter 1, XORed onto the data."""
    stream = b"".join(cipher(key, _counter(nonce, i + 1)) for i in range(len(_blocks(data))))
    return _xor(data, stream) if data else b""


def _encrypt(
    cipher: Cipher, key: bytes, nonce: bytes, aad: bytes, payload: bytes, tag_len: int
) -> bytes:
    """Ciphertext followed by the encrypted tag."""
    _check(nonce, aad, len(payload), tag_len)
    tag = _mac(cipher, key, nonce, aad, payload, tag_len)[:tag_len]
    s0 = cipher(key, _counter(nonce, 0))
    return _ctr(cipher, key, nonce, payload) + _xor(tag, s0)


def ccm_encrypt(key: bytes, nonce: bytes, aad: bytes, payload: bytes, tag_len: int = 4) -> bytes:
    """Encrypt and authenticate.

    Args:
        key: AES key (16 or 32 bytes for SIM-1).
        nonce: 7 to 13 bytes (13 for Bluetooth LE).
        aad: Associated data, authenticated but not encrypted.
        payload: Plaintext.
        tag_len: MIC length in bytes (4 for Bluetooth LE).

    Returns:
        Ciphertext followed by the encrypted tag.

    Raises:
        ValueError: For parameters outside SP 800-38C or this model's limits.
    """
    return _encrypt(aes.encrypt_block, key, nonce, aad, payload, tag_len)


def ccm_decrypt(
    key: bytes, nonce: bytes, aad: bytes, data: bytes, tag_len: int = 4
) -> bytes | None:
    """Decrypt and verify.

    Args:
        key: AES key.
        nonce: The nonce used to encrypt.
        aad: The associated data used to encrypt.
        data: Ciphertext followed by the tag.
        tag_len: MIC length in bytes.

    Returns:
        The plaintext, or None when the tag does not verify.
    """
    if len(data) < tag_len:
        return None
    payload = _ctr(aes.encrypt_block, key, nonce, data[:-tag_len])
    expected = _encrypt(aes.encrypt_block, key, nonce, aad, payload, tag_len)
    return payload if expected[-tag_len:] == data[-tag_len:] else None


def ccm_encrypt_ref(
    key: bytes, nonce: bytes, aad: bytes, payload: bytes, tag_len: int = 4
) -> bytes:
    """Reference CCM on the independent reference cipher.

    Args:
        key: AES key.
        nonce: The nonce.
        aad: Associated data.
        payload: Plaintext.
        tag_len: MIC length in bytes.

    Returns:
        Ciphertext followed by the encrypted tag.
    """
    return _encrypt(aes.encrypt_block_ref, key, nonce, aad, payload, tag_len)


def block_operations(aad_len: int, payload_len: int) -> int:
    """Number of AES block operations of one CCM encryption.

    Args:
        aad_len: Associated-data bytes.
        payload_len: Payload bytes.

    Returns:
        CBC-MAC blocks (B0, encoded associated data, payload) plus CTR blocks
        (payload and the tag counter block).
    """
    aad_blocks = -(-(aad_len + 2) // aes.BLOCK) if aad_len else 0
    payload_blocks = -(-payload_len // aes.BLOCK)
    return (1 + aad_blocks + payload_blocks) + (payload_blocks + 1)
