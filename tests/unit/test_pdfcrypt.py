"""Tests for PDF decryption with an empty user password (npu_harness.pdfcrypt)."""

from __future__ import annotations

import hashlib
import os

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import pdfcrypt as pc
from npu_harness.pdfcrypt import PdfError
from tests.conftest import FIXTURES

PDFS = FIXTURES / "pdf"


def test_rc4_known_vector_and_symmetry():
    """RC4 matches the classic test vector and decrypts what it encrypts."""
    assert pc.rc4(b"Key", b"Plaintext").hex() == "bbf316e8d940af0ad3"
    assert pc.rc4(b"Key", pc.rc4(b"Key", b"Plaintext")) == b"Plaintext"


@pytest.mark.parametrize(
    ("key", "cipher"),
    [
        ("000102030405060708090a0b0c0d0e0f", "69c4e0d86a7b0430d8cdb78070b4c55a"),
        (
            "000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f",
            "8ea2b7ca516745bfeafc49904b496089",
        ),
    ],
)
def test_aes_fips_197_vectors(key, cipher):
    """AES-128 and AES-256 match the FIPS-197 appendix C vectors both ways."""
    plain = bytes.fromhex("00112233445566778899aabbccddeeff")
    rounds = pc.expand_key(bytes.fromhex(key))
    assert pc.encrypt_block(rounds, plain).hex() == cipher
    assert pc.decrypt_block(rounds, bytes.fromhex(cipher)) == plain


@given(
    st.sampled_from([16, 32]).flatmap(lambda n: st.binary(min_size=n, max_size=n)),
    st.binary(min_size=16, max_size=16),
    st.binary(max_size=100),
)
def test_cbc_round_trip(key, iv, data):
    """CBC with PKCS#7 padding decrypts what it encrypts (IV first, as PDF stores it)."""
    padded = data + bytes([16 - len(data) % 16]) * (16 - len(data) % 16)
    sealed = iv + pc.cbc_encrypt(key, iv, padded)
    assert pc.aes_stream(key, sealed) == data
    assert pc.cbc_decrypt(key, iv, sealed[16:]) == padded


def test_aes_stream_edge_cases():
    """Short data gives nothing; bad padding keeps the bytes; a ragged tail is dropped."""
    key, iv = bytes(16), bytes(16)
    assert pc.aes_stream(key, b"short") == b""
    block = pc.cbc_encrypt(key, iv, b"A" * 16)
    assert pc.aes_stream(key, iv + block) == b"A" * 16  # 0x41 is not valid padding
    assert pc.aes_stream(key, iv + block + b"xyz") == b"A" * 16


# ------------------------------------------------------------------ handlers


def owner_entry() -> bytes:
    """Any 32-byte /O value (the user-password path only hashes it)."""
    return hashlib.sha256(b"owner").digest()


def r4_encrypt(revision: int, bits: int, *, cfm: str | None = None, metadata: bool = True) -> dict:
    """An encryption dictionary for revisions 2-4 with an empty user password."""
    encrypt = {
        "Filter": "Standard",
        "R": revision,
        "V": 4 if cfm else 2,
        "Length": bits,
        "O": owner_entry(),
        "P": -44,
    }
    if cfm:
        encrypt["CF"] = {"StdCF": {"CFM": cfm}}
        encrypt["StmF"] = "StdCF"
    if not metadata:
        encrypt["EncryptMetadata"] = False
    key = pc.file_key(encrypt, b"file-id")
    encrypt["U"] = pc.user_entry(encrypt, key, b"file-id") + bytes(16)
    return encrypt


@pytest.mark.parametrize(
    ("revision", "bits", "cfm", "metadata"),
    [(2, 40, None, True), (3, 128, None, True), (4, 128, "V2", False), (4, 128, "AESV2", True)],
)
def test_revisions_2_to_4_decrypt_per_object(revision, bits, cfm, metadata):
    """The per-object key (MD5 of file key, object number and generation) decrypts streams."""
    encrypt = r4_encrypt(revision, bits, cfm=cfm, metadata=metadata)
    decrypt = pc.handler(encrypt, b"file-id")
    key = pc.file_key(encrypt, b"file-id")
    aes = cfm == "AESV2"
    salt = b"sAlT" if aes else b""
    obj_key = hashlib.md5(key + (7).to_bytes(3, "little") + (0).to_bytes(2, "little") + salt)
    obj_key = obj_key.digest()[: min(len(key) + 5, 16)]
    if aes:
        iv = bytes(range(16))
        sealed = iv + pc.cbc_encrypt(obj_key, iv, b"BT (hi) Tj ET" + b"\x03" * 3)
    else:
        sealed = pc.rc4(obj_key, b"BT (hi) Tj ET")
    assert decrypt(7, 0, sealed) == b"BT (hi) Tj ET"


def test_identity_crypt_filter_leaves_streams_alone():
    """/StmF /Identity (or a crypt filter of method None) means streams are not encrypted."""
    encrypt = r4_encrypt(4, 128, cfm="V2")
    encrypt["StmF"] = "Identity"
    assert pc.handler(encrypt, b"file-id")(3, 0, b"plain") == b"plain"
    encrypt["StmF"] = "StdCF"
    encrypt["CF"] = {"StdCF": {"CFM": "None"}}
    assert pc.handler(encrypt, b"file-id")(3, 0, b"plain") == b"plain"


def test_wrong_password_and_unsupported_handlers():
    """A user password, another security handler or an unknown method is a clear error."""
    encrypt = r4_encrypt(3, 128)
    encrypt["U"] = bytes(32)
    with pytest.raises(PdfError, match="password"):
        pc.handler(encrypt, b"file-id")
    with pytest.raises(PdfError, match="security handler"):
        pc.handler({"Filter": "Adobe.PubSec"}, b"")
    with pytest.raises(PdfError, match="revision 7"):
        pc.handler({"Filter": "Standard", "R": 7}, b"")
    weird = r4_encrypt(4, 128, cfm="AESV2")
    weird["CF"] = {"StdCF": {"CFM": "Rot13"}}
    with pytest.raises(PdfError, match="Rot13"):
        pc.handler(weird, b"file-id")
    r2 = r4_encrypt(2, 40)
    r2["U"] = bytes(32)
    with pytest.raises(PdfError, match="password"):
        pc.handler(r2, b"file-id")


def r6_encrypt(revision: int) -> tuple[dict, bytes]:
    """An AES-256 dictionary (revision 5 or 6) with an empty user password, and its file key."""
    file_key = bytes(range(32))
    validation, key_salt = b"v" * 8, b"k" * 8
    if revision == 6:
        check = pc.hash_r6(b"", validation, b"")
        intermediate = pc.hash_r6(b"", key_salt, b"")
    else:
        check = hashlib.sha256(validation).digest()
        intermediate = hashlib.sha256(key_salt).digest()
    encrypt = {
        "Filter": "Standard",
        "V": 5,
        "R": revision,
        "U": check + validation + key_salt,
        "UE": pc.cbc_encrypt(intermediate, bytes(16), file_key),
        "CF": {"StdCF": {"CFM": "AESV3"}},
        "StmF": "StdCF",
    }
    return encrypt, file_key


@pytest.mark.parametrize("revision", [5, 6])
def test_aes_256_revisions(revision):
    """Revisions 5 and 6 recover the file key from /UE and decrypt with it directly."""
    encrypt, file_key = r6_encrypt(revision)
    iv = os.urandom(16)
    sealed = iv + pc.cbc_encrypt(file_key, iv, b"0123456789abcdef" + b"\x10" * 16)
    assert pc.handler(encrypt, b"")(9, 0, sealed) == b"0123456789abcdef"
    encrypt["StmF"] = "Identity"
    assert pc.handler(encrypt, b"")(9, 0, b"clear") == b"clear"
    encrypt["U"] = bytes(48)
    with pytest.raises(PdfError, match="password"):
        pc.handler(encrypt, b"")


@pytest.mark.parametrize("name", ["rc4-40", "rc4-128", "aes-128", "aes-256", "aes-256-r5"])
def test_real_files_written_by_qpdf(name):
    """Files encrypted by qpdf (every method it writes) open with the empty password."""
    from npu_harness import pdfobjects as po

    doc = po.load((PDFS / f"{name}.pdf").read_bytes())
    (page,) = po.pages(doc)
    assert b"NETD 50 mK" in po.contents(doc, page)


def test_a_real_file_that_needs_a_password():
    """A file with a user password is refused with a message that says so."""
    from npu_harness import pdfobjects as po

    with pytest.raises(PdfError, match="password"):
        po.load((PDFS / "needs-password.pdf").read_bytes())
