"""Decrypt PDF files that open with an empty user password.

Many vendor datasheets are "encrypted" only to restrict printing or copying:
they open without a password, but every stream is RC4- or AES-encrypted.
This module implements the Standard security handler (ISO 32000-2 section
7.6.4) for revisions 2 to 6 with an empty user password, using hashlib and a
pure-Python AES, so no crypto package is needed. A file that needs a real
password, or uses another security handler, is refused with a clear error.
"""

from __future__ import annotations

import hashlib
import struct
from collections.abc import Callable, Mapping
from typing import Any

Decrypter = Callable[[int, int, bytes], bytes]

_PAD = bytes.fromhex("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A")


class PdfError(ValueError):
    """The PDF cannot be read: damaged, unsupported, or protected by a password."""


# ------------------------------------------------------------------ RC4


def rc4(key: bytes, data: bytes) -> bytes:
    """Encrypt or decrypt with RC4 (the operation is its own inverse).

    Args:
        key: 1 to 256 key bytes.
        data: The bytes to transform.

    Returns:
        The transformed bytes.
    """
    box = list(range(256))
    j = 0
    for i in range(256):
        j = (j + box[i] + key[i % len(key)]) & 0xFF
        box[i], box[j] = box[j], box[i]
    out = bytearray(len(data))
    i = j = 0
    for index, byte in enumerate(data):
        i = (i + 1) & 0xFF
        j = (j + box[i]) & 0xFF
        box[i], box[j] = box[j], box[i]
        out[index] = byte ^ box[(box[i] + box[j]) & 0xFF]
    return bytes(out)


# ------------------------------------------------------------------ AES (FIPS-197)


def _tables() -> tuple[list[int], list[int], list[list[int]], list[list[int]]]:
    """Build the S-boxes and the four encryption and decryption T-tables."""
    exp, log, x = [0] * 510, [0] * 256, 1
    for i in range(255):
        exp[i], log[x] = x, i
        x ^= ((x << 1) ^ (0x11B if x & 0x80 else 0)) & 0xFF  # multiply by the generator 3
    for i in range(255, 510):
        exp[i] = exp[i - 255]

    def mul(a: int, b: int) -> int:
        return exp[log[a] + log[b]] if a and b else 0

    sbox, inverse = [0] * 256, [0] * 256
    for value in range(256):
        inv = exp[255 - log[value]] if value else 0
        rotated = out = inv
        for _ in range(4):
            rotated = ((rotated << 1) | (rotated >> 7)) & 0xFF
            out ^= rotated
        sbox[value] = out ^ 0x63
        inverse[out ^ 0x63] = value
    enc0 = [(mul(2, s) << 24) | (s << 16) | (s << 8) | mul(3, s) for s in sbox]
    dec0 = [
        (mul(14, s) << 24) | (mul(9, s) << 16) | (mul(13, s) << 8) | mul(11, s) for s in inverse
    ]
    enc = [enc0] + [
        [((w >> (8 * n)) | (w << (32 - 8 * n))) & 0xFFFFFFFF for w in enc0] for n in (1, 2, 3)
    ]
    dec = [dec0] + [
        [((w >> (8 * n)) | (w << (32 - 8 * n))) & 0xFFFFFFFF for w in dec0] for n in (1, 2, 3)
    ]
    return sbox, inverse, enc, dec


_SBOX, _INV, (_TE0, _TE1, _TE2, _TE3), (_TD0, _TD1, _TD2, _TD3) = _tables()

KeySchedule = tuple[int, list[int], list[int]]


def _sub_word(word: int) -> int:
    """Apply the S-box to each byte of a word."""
    return (
        (_SBOX[word >> 24] << 24)
        | (_SBOX[(word >> 16) & 0xFF] << 16)
        | (_SBOX[(word >> 8) & 0xFF] << 8)
        | _SBOX[word & 0xFF]
    )


def _inv_mix(word: int) -> int:
    """InvMixColumns on one word (the S-box cancels the inverse S-box in the T-tables)."""
    return (
        _TD0[_SBOX[word >> 24]]
        ^ _TD1[_SBOX[(word >> 16) & 0xFF]]
        ^ _TD2[_SBOX[(word >> 8) & 0xFF]]
        ^ _TD3[_SBOX[word & 0xFF]]
    )


def expand_key(key: bytes) -> KeySchedule:
    """Expand a 16-, 24- or 32-byte AES key.

    Args:
        key: The key.

    Returns:
        (rounds, encryption round-key words, decryption round-key words).
    """
    nk = len(key) // 4
    rounds = nk + 6
    words = list(struct.unpack(f">{nk}I", key))
    rcon = 1
    for i in range(nk, 4 * (rounds + 1)):
        temp = words[i - 1]
        if i % nk == 0:
            temp = ((temp << 8) | (temp >> 24)) & 0xFFFFFFFF
            temp = _sub_word(temp) ^ (rcon << 24)
            rcon = ((rcon << 1) ^ (0x11B if rcon & 0x80 else 0)) & 0xFF
        elif nk > 6 and i % nk == 4:
            temp = _sub_word(temp)
        words.append(words[i - nk] ^ temp)
    decrypt = []
    for r in range(rounds + 1):
        chunk = words[4 * (rounds - r) : 4 * (rounds - r) + 4]
        if 0 < r < rounds:
            chunk = [_inv_mix(word) for word in chunk]
        decrypt.extend(chunk)
    return rounds, words, decrypt


def _encrypt_words(
    schedule: KeySchedule, s0: int, s1: int, s2: int, s3: int
) -> tuple[int, int, int, int]:
    """Encrypt one block held as four big-endian words."""
    rounds, rk, _ = schedule
    t0, t1, t2, t3 = _TE0, _TE1, _TE2, _TE3
    s0, s1, s2, s3 = s0 ^ rk[0], s1 ^ rk[1], s2 ^ rk[2], s3 ^ rk[3]
    for r in range(1, rounds):
        k = 4 * r
        s0, s1, s2, s3 = (
            t0[s0 >> 24] ^ t1[(s1 >> 16) & 0xFF] ^ t2[(s2 >> 8) & 0xFF] ^ t3[s3 & 0xFF] ^ rk[k],
            t0[s1 >> 24] ^ t1[(s2 >> 16) & 0xFF] ^ t2[(s3 >> 8) & 0xFF] ^ t3[s0 & 0xFF] ^ rk[k + 1],
            t0[s2 >> 24] ^ t1[(s3 >> 16) & 0xFF] ^ t2[(s0 >> 8) & 0xFF] ^ t3[s1 & 0xFF] ^ rk[k + 2],
            t0[s3 >> 24] ^ t1[(s0 >> 16) & 0xFF] ^ t2[(s1 >> 8) & 0xFF] ^ t3[s2 & 0xFF] ^ rk[k + 3],
        )
    k, sb = 4 * rounds, _SBOX

    def last(a: int, b: int, c: int, d: int, key: int) -> int:
        return (
            (sb[a >> 24] << 24)
            | (sb[(b >> 16) & 0xFF] << 16)
            | (sb[(c >> 8) & 0xFF] << 8)
            | sb[d & 0xFF]
        ) ^ key

    return (
        last(s0, s1, s2, s3, rk[k]),
        last(s1, s2, s3, s0, rk[k + 1]),
        last(s2, s3, s0, s1, rk[k + 2]),
        last(s3, s0, s1, s2, rk[k + 3]),
    )


def _decrypt_words(
    schedule: KeySchedule, s0: int, s1: int, s2: int, s3: int
) -> tuple[int, int, int, int]:
    """Decrypt one block held as four big-endian words (equivalent inverse cipher)."""
    rounds, _, dk = schedule
    t0, t1, t2, t3 = _TD0, _TD1, _TD2, _TD3
    s0, s1, s2, s3 = s0 ^ dk[0], s1 ^ dk[1], s2 ^ dk[2], s3 ^ dk[3]
    for r in range(1, rounds):
        k = 4 * r
        s0, s1, s2, s3 = (
            t0[s0 >> 24] ^ t1[(s3 >> 16) & 0xFF] ^ t2[(s2 >> 8) & 0xFF] ^ t3[s1 & 0xFF] ^ dk[k],
            t0[s1 >> 24] ^ t1[(s0 >> 16) & 0xFF] ^ t2[(s3 >> 8) & 0xFF] ^ t3[s2 & 0xFF] ^ dk[k + 1],
            t0[s2 >> 24] ^ t1[(s1 >> 16) & 0xFF] ^ t2[(s0 >> 8) & 0xFF] ^ t3[s3 & 0xFF] ^ dk[k + 2],
            t0[s3 >> 24] ^ t1[(s2 >> 16) & 0xFF] ^ t2[(s1 >> 8) & 0xFF] ^ t3[s0 & 0xFF] ^ dk[k + 3],
        )
    k, ib = 4 * rounds, _INV

    def last(a: int, b: int, c: int, d: int, key: int) -> int:
        return (
            (ib[a >> 24] << 24)
            | (ib[(b >> 16) & 0xFF] << 16)
            | (ib[(c >> 8) & 0xFF] << 8)
            | ib[d & 0xFF]
        ) ^ key

    return (
        last(s0, s3, s2, s1, dk[k]),
        last(s1, s0, s3, s2, dk[k + 1]),
        last(s2, s1, s0, s3, dk[k + 2]),
        last(s3, s2, s1, s0, dk[k + 3]),
    )


def encrypt_block(schedule: KeySchedule, block: bytes) -> bytes:
    """Encrypt one 16-byte block.

    Args:
        schedule: From :func:`expand_key`.
        block: 16 bytes.

    Returns:
        16 encrypted bytes.
    """
    return struct.pack(">4I", *_encrypt_words(schedule, *struct.unpack(">4I", block)))


def decrypt_block(schedule: KeySchedule, block: bytes) -> bytes:
    """Decrypt one 16-byte block.

    Args:
        schedule: From :func:`expand_key`.
        block: 16 bytes.

    Returns:
        16 decrypted bytes.
    """
    return struct.pack(">4I", *_decrypt_words(schedule, *struct.unpack(">4I", block)))


def cbc_encrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    """AES-CBC encryption without padding.

    Args:
        key: 16- or 32-byte key.
        iv: 16-byte initialisation vector.
        data: A multiple of 16 bytes.

    Returns:
        The ciphertext (same length).
    """
    schedule = expand_key(key)
    p0, p1, p2, p3 = struct.unpack(">4I", iv)
    out = bytearray()
    for w0, w1, w2, w3 in struct.iter_unpack(">4I", data):
        p0, p1, p2, p3 = _encrypt_words(schedule, w0 ^ p0, w1 ^ p1, w2 ^ p2, w3 ^ p3)
        out += struct.pack(">4I", p0, p1, p2, p3)
    return bytes(out)


def cbc_decrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    """AES-CBC decryption without removing padding.

    Args:
        key: 16- or 32-byte key.
        iv: 16-byte initialisation vector.
        data: A multiple of 16 bytes.

    Returns:
        The plaintext (same length).
    """
    schedule = expand_key(key)
    p0, p1, p2, p3 = struct.unpack(">4I", iv)
    out = bytearray()
    for w0, w1, w2, w3 in struct.iter_unpack(">4I", data):
        d0, d1, d2, d3 = _decrypt_words(schedule, w0, w1, w2, w3)
        out += struct.pack(">4I", d0 ^ p0, d1 ^ p1, d2 ^ p2, d3 ^ p3)
        p0, p1, p2, p3 = w0, w1, w2, w3
    return bytes(out)


def aes_stream(key: bytes, data: bytes) -> bytes:
    """Decrypt a PDF AES stream: a 16-byte IV, then CBC data with PKCS#7 padding.

    Args:
        key: The object key (AESV2) or file key (AESV3).
        data: IV plus ciphertext.

    Returns:
        The plaintext; a ragged tail is dropped and invalid padding is kept.
    """
    if len(data) < 32:
        return b""
    body = data[16 : 16 + (len(data) - 16) // 16 * 16]
    plain = cbc_decrypt(key, data[:16], body)
    pad = plain[-1]
    if 1 <= pad <= 16 and plain.endswith(bytes([pad]) * pad):
        return plain[:-pad]
    return plain


# ------------------------------------------------------------------ the Standard security handler


def _bytes(value: Any) -> bytes:
    """Return a string entry as bytes (missing entries become empty)."""
    return value if isinstance(value, bytes) else b""


def file_key(encrypt: Mapping[str, Any], file_id: bytes) -> bytes:
    """Compute the file key for revisions 2-4 and the empty user password (Algorithm 2).

    Args:
        encrypt: The encryption dictionary.
        file_id: The first element of the trailer's /ID.

    Returns:
        The file key (5 bytes for revision 2, Length/8 bytes otherwise).
    """
    revision = encrypt.get("R", 2)
    bits = encrypt.get("Length", 128 if revision >= 4 else 40)
    length = 5 if revision == 2 else max(5, min(16, bits if bits <= 16 else bits // 8))
    perms = (encrypt.get("P", 0) & 0xFFFFFFFF).to_bytes(4, "little")
    seed = _PAD + _bytes(encrypt.get("O"))[:32] + perms + file_id
    if revision >= 4 and encrypt.get("EncryptMetadata", True) is False:
        seed += b"\xff\xff\xff\xff"
    digest = hashlib.md5(seed).digest()
    if revision >= 3:
        for _ in range(50):
            digest = hashlib.md5(digest[:length]).digest()
    return digest[:length]


def user_entry(encrypt: Mapping[str, Any], key: bytes, file_id: bytes) -> bytes:
    """Compute the /U value for a file key (Algorithms 4 and 5).

    Args:
        encrypt: The encryption dictionary.
        key: The file key.
        file_id: The first element of the trailer's /ID.

    Returns:
        32 bytes for revision 2; the 16 significant bytes for revisions 3 and 4.
    """
    if encrypt.get("R", 2) == 2:
        return rc4(key, _PAD)
    value = rc4(key, hashlib.md5(_PAD + file_id).digest())
    for step in range(1, 20):
        value = rc4(bytes(byte ^ step for byte in key), value)
    return value


def hash_r6(password: bytes, salt: bytes, udata: bytes) -> bytes:
    """The revision 6 password hash (ISO 32000-2 Algorithm 2.B).

    Args:
        password: The UTF-8 password (empty here).
        salt: The 8-byte validation or key salt.
        udata: The 48-byte /U value for owner hashes, empty for user hashes.

    Returns:
        The 32-byte hash.
    """
    digest = hashlib.sha256(password + salt + udata).digest()
    rounds = 0
    while True:
        block = (password + digest + udata) * 64
        sealed = cbc_encrypt(digest[:16], digest[16:32], block)
        choice = int.from_bytes(sealed[:16], "big") % 3
        digest = (hashlib.sha256, hashlib.sha384, hashlib.sha512)[choice](sealed).digest()
        rounds += 1
        if rounds >= 64 and sealed[-1] <= rounds - 32:
            return digest[:32]


def _method(encrypt: Mapping[str, Any]) -> str:
    """Return the stream encryption method: ``rc4``, ``aes`` or ``none``."""
    if encrypt.get("V", 0) < 4:
        return "rc4"
    name = encrypt.get("StmF", "Identity")
    if name == "Identity":
        return "none"
    filters = encrypt.get("CF")
    crypt = filters.get(name, {}) if isinstance(filters, Mapping) else {}
    cfm = crypt.get("CFM", "None")
    methods = {"V2": "rc4", "AESV2": "aes", "AESV3": "aes", "None": "none"}
    if cfm not in methods:
        raise PdfError(f"crypt filter method {cfm} is not supported")
    return methods[cfm]


def _object_key(key: bytes, num: int, gen: int, aes: bool) -> bytes:
    """The per-object key for revisions 2-4 (Algorithm 1)."""
    seed = key + (num & 0xFFFFFF).to_bytes(3, "little") + (gen & 0xFFFF).to_bytes(2, "little")
    digest = hashlib.md5(seed + (b"sAlT" if aes else b"")).digest()
    return digest[: min(len(key) + 5, 16)]


def _aes256_key(encrypt: Mapping[str, Any], revision: int) -> bytes:
    """Recover the revision 5 or 6 file key from /UE for the empty user password."""
    entry = _bytes(encrypt.get("U"))[:48]
    validation, key_salt = entry[32:40], entry[40:48]
    if revision == 6:
        check, intermediate = hash_r6(b"", validation, b""), hash_r6(b"", key_salt, b"")
    else:
        check, intermediate = hashlib.sha256(validation).digest(), hashlib.sha256(key_salt).digest()
    if check != entry[:32]:
        raise PdfError("the PDF needs a password to open")
    return cbc_decrypt(intermediate, bytes(16), _bytes(encrypt.get("UE"))[:32])


def handler(encrypt: Mapping[str, Any], file_id: bytes) -> Decrypter:
    """Return a stream decrypter for a file that opens with the empty password.

    Args:
        encrypt: The trailer's /Encrypt dictionary.
        file_id: The first element of the trailer's /ID (empty if missing).

    Returns:
        A function (object number, generation, raw bytes) -> decrypted bytes.

    Raises:
        PdfError: Another security handler, an unknown revision or method, or
            a file that needs a password.
    """
    if encrypt.get("Filter") != "Standard":
        raise PdfError(
            f"encrypted with the {encrypt.get('Filter')} security handler, which is not supported"
        )
    revision = encrypt.get("R")
    if revision in (5, 6):
        key = _aes256_key(encrypt, revision)
        if _method(encrypt) == "none":
            return lambda num, gen, data: data
        return lambda num, gen, data: aes_stream(key, data)
    if revision not in (2, 3, 4):
        raise PdfError(f"encryption revision {revision} is not supported")
    method = _method(encrypt)
    key = file_key(encrypt, file_id)
    size = 32 if revision == 2 else 16
    if _bytes(encrypt.get("U"))[:size] != user_entry(encrypt, key, file_id)[:size]:
        raise PdfError("the PDF needs a password to open")
    if method == "none":
        return lambda num, gen, data: data
    if method == "aes":
        return lambda num, gen, data: aes_stream(_object_key(key, num, gen, True), data)
    return lambda num, gen, data: rc4(_object_key(key, num, gen, False), data)
