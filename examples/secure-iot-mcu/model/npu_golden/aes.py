"""AES block cipher (FIPS 197) as the SIM-1 crypto engine and pilot core compute it.

The golden functions work on bytes the way a byte-serial datapath does: the
S-box is the multiplicative inverse in GF(2^8) followed by the affine
transform (no stored table), MixColumns uses ``xtime``, and the key schedule
expands 16- or 32-byte keys (AES-128 and AES-256, REQ-SEC-004; 24-byte keys
also work). Masking (REQ-SEC-004's first-order masking) changes the
implementation, not the result, so the masked engine must match these
functions bit for bit.

``encrypt_block_ref`` and ``decrypt_block_ref`` are an independent textbook
implementation with a table S-box found by search; they cross-check the
golden functions. FIPS 197 known-answer vectors pin both (tests).
"""

from __future__ import annotations

from functools import cache

_POLY = 0x11B
BLOCK = 16


def xtime(value: int) -> int:
    """Multiply by x in GF(2^8) modulo x^8 + x^4 + x^3 + x + 1.

    Args:
        value: A byte.

    Returns:
        The product, a byte.
    """
    value <<= 1
    return value ^ _POLY if value & 0x100 else value


def gf_mul(a: int, b: int) -> int:
    """Multiply two bytes in GF(2^8) by shift and add.

    Args:
        a: A byte.
        b: A byte.

    Returns:
        The product, a byte.
    """
    result = 0
    while b:
        if b & 1:
            result ^= a
        a = xtime(a)
        b >>= 1
    return result


def gf_inv(value: int) -> int:
    """Return the multiplicative inverse in GF(2^8), with 0 mapped to 0.

    Args:
        value: A byte.

    Returns:
        ``value ** 254``, the inverse for a non-zero byte.
    """
    result, power, exponent = 1, value, 254
    while exponent:
        if exponent & 1:
            result = gf_mul(result, power)
        power = gf_mul(power, power)
        exponent >>= 1
    return result if value else 0


def _rotl8(value: int, count: int) -> int:
    """Rotate a byte left."""
    return ((value << count) | (value >> (8 - count))) & 0xFF


def sbox(value: int) -> int:
    """AES S-box: inverse in GF(2^8), then the affine transform.

    Args:
        value: A byte.

    Returns:
        The substituted byte.
    """
    b = gf_inv(value)
    return b ^ _rotl8(b, 1) ^ _rotl8(b, 2) ^ _rotl8(b, 3) ^ _rotl8(b, 4) ^ 0x63


@cache
def _inv_sbox_table() -> tuple[int, ...]:
    """Inverse S-box, built once by inverting the S-box permutation."""
    table = [0] * 256
    for value in range(256):
        table[sbox(value)] = value
    return tuple(table)


def inv_sbox(value: int) -> int:
    """Inverse AES S-box.

    Args:
        value: A byte.

    Returns:
        The byte whose S-box image is ``value``.
    """
    return _inv_sbox_table()[value]


def expand_key(key: bytes) -> list[list[int]]:
    """Expand a cipher key into round keys.

    Args:
        key: 16, 24 or 32 bytes.

    Returns:
        ``Nr + 1`` round keys of 16 bytes each (``Nr`` = 10, 12 or 14).

    Raises:
        ValueError: For another key length.
    """
    if len(key) not in (16, 24, 32):
        raise ValueError("AES keys are 16, 24 or 32 bytes")
    nk = len(key) // 4
    rounds = nk + 6
    words = [list(key[4 * i : 4 * i + 4]) for i in range(nk)]
    rcon = 1
    for i in range(nk, 4 * (rounds + 1)):
        temp = list(words[i - 1])
        if i % nk == 0:
            temp = [sbox(b) for b in temp[1:] + temp[:1]]
            temp[0] ^= rcon
            rcon = xtime(rcon)
        elif nk > 6 and i % nk == 4:
            temp = [sbox(b) for b in temp]
        words.append([a ^ b for a, b in zip(words[i - nk], temp, strict=True)])
    return [sum(words[4 * r : 4 * r + 4], []) for r in range(rounds + 1)]


def _shift_rows(state: list[int], inverse: bool = False) -> list[int]:
    """Rotate row r of the column-major state by r columns (right when inverse)."""
    step = -1 if inverse else 1
    return [state[r + 4 * ((c + step * r) % 4)] for c in range(4) for r in range(4)]


def _mix_column(column: list[int], inverse: bool = False) -> list[int]:
    """MixColumns (or its inverse) on one column."""
    coeffs = (14, 11, 13, 9) if inverse else (2, 3, 1, 1)
    return [
        gf_mul(coeffs[0], column[r])
        ^ gf_mul(coeffs[1], column[(r + 1) % 4])
        ^ gf_mul(coeffs[2], column[(r + 2) % 4])
        ^ gf_mul(coeffs[3], column[(r + 3) % 4])
        for r in range(4)
    ]


def _mix_columns(state: list[int], inverse: bool = False) -> list[int]:
    """MixColumns over the four columns."""
    return sum((_mix_column(state[4 * c : 4 * c + 4], inverse) for c in range(4)), [])


def _add(state: list[int], round_key: list[int]) -> list[int]:
    """AddRoundKey."""
    return [a ^ b for a, b in zip(state, round_key, strict=True)]


def _check_block(block: bytes) -> list[int]:
    """Return a 16-byte block as a list, or raise ValueError."""
    if len(block) != BLOCK:
        raise ValueError("an AES block is 16 bytes")
    return list(block)


def encrypt_block(key: bytes, block: bytes) -> bytes:
    """Encrypt one block.

    Args:
        key: 16, 24 or 32 bytes.
        block: 16 bytes of plaintext.

    Returns:
        16 bytes of ciphertext.
    """
    keys = expand_key(key)
    state = _add(_check_block(block), keys[0])
    for round_key in keys[1:-1]:
        state = _add(_mix_columns(_shift_rows([sbox(b) for b in state])), round_key)
    return bytes(_add(_shift_rows([sbox(b) for b in state]), keys[-1]))


def decrypt_block(key: bytes, block: bytes) -> bytes:
    """Decrypt one block (the inverse cipher).

    Args:
        key: 16, 24 or 32 bytes.
        block: 16 bytes of ciphertext.

    Returns:
        16 bytes of plaintext.
    """
    keys = expand_key(key)
    state = _add(_check_block(block), keys[-1])
    for round_key in reversed(keys[1:-1]):
        state = [inv_sbox(b) for b in _shift_rows(state, inverse=True)]
        state = _mix_columns(_add(state, round_key), inverse=True)
    state = [inv_sbox(b) for b in _shift_rows(state, inverse=True)]
    return bytes(_add(state, keys[0]))


# --------------------------------------------------------------------------
# Independent reference: 4 x 4 state matrix, table S-box found by search
# --------------------------------------------------------------------------


@cache
def _ref_tables() -> tuple[tuple[int, ...], tuple[int, ...]]:
    """S-box and inverse S-box: inverse by exhaustive search, then the affine map."""
    forward = []
    for value in range(256):
        inv = next((c for c in range(1, 256) if gf_mul(value, c) == 1), 0)
        out = 0x63
        for bit in range(8):
            b = (inv >> bit) & 1
            for shift in (4, 5, 6, 7):
                b ^= (inv >> ((bit + shift) % 8)) & 1
            out ^= b << bit
        forward.append(out)
    backward = [0] * 256
    for value, image in enumerate(forward):
        backward[image] = value
    return tuple(forward), tuple(backward)


def _ref_rounds(key: bytes) -> list[list[list[int]]]:
    """Round keys as 4 x 4 matrices (row, column) from :func:`expand_key`'s bytes."""
    return [[[rk[r + 4 * c] for c in range(4)] for r in range(4)] for rk in expand_key(key)]


def _ref_matrix(block: bytes) -> list[list[int]]:
    """Block to a 4 x 4 state matrix, column-major input."""
    return [[block[r + 4 * c] for c in range(4)] for r in range(4)]


def _ref_bytes(state: list[list[int]]) -> bytes:
    """4 x 4 state matrix back to bytes."""
    return bytes(state[r][c] for c in range(4) for r in range(4))


def _ref_mix(state: list[list[int]], matrix: tuple[tuple[int, ...], ...]) -> list[list[int]]:
    """Multiply the state by a 4 x 4 GF(2^8) matrix."""
    out = [[0] * 4 for _ in range(4)]
    for c in range(4):
        for r in range(4):
            value = 0
            for k in range(4):
                value ^= gf_mul(matrix[r][k], state[k][c])
            out[r][c] = value
    return out


_MIX = ((2, 3, 1, 1), (1, 2, 3, 1), (1, 1, 2, 3), (3, 1, 1, 2))
_INV_MIX = ((14, 11, 13, 9), (9, 14, 11, 13), (13, 9, 14, 11), (11, 13, 9, 14))


def encrypt_block_ref(key: bytes, block: bytes) -> bytes:
    """Reference AES encryption on a 4 x 4 state matrix.

    Args:
        key: 16, 24 or 32 bytes.
        block: 16 bytes.

    Returns:
        16 bytes of ciphertext.
    """
    box = _ref_tables()[0]
    keys = _ref_rounds(key)
    state = [[_ref_matrix(block)[r][c] ^ keys[0][r][c] for c in range(4)] for r in range(4)]
    for index, round_key in enumerate(keys[1:], start=1):
        state = [[box[v] for v in row] for row in state]
        state = [row[r:] + row[:r] for r, row in enumerate(state)]
        if index < len(keys) - 1:
            state = _ref_mix(state, _MIX)
        state = [[state[r][c] ^ round_key[r][c] for c in range(4)] for r in range(4)]
    return _ref_bytes(state)


def decrypt_block_ref(key: bytes, block: bytes) -> bytes:
    """Reference AES decryption on a 4 x 4 state matrix.

    Args:
        key: 16, 24 or 32 bytes.
        block: 16 bytes.

    Returns:
        16 bytes of plaintext.
    """
    box = _ref_tables()[1]
    keys = _ref_rounds(key)
    last = len(keys) - 1
    state = [[_ref_matrix(block)[r][c] ^ keys[last][r][c] for c in range(4)] for r in range(4)]
    for index in range(last - 1, -1, -1):
        state = [row[-r:] + row[:-r] if r else row for r, row in enumerate(state)]
        state = [[box[v] for v in row] for row in state]
        state = [[state[r][c] ^ keys[index][r][c] for c in range(4)] for r in range(4)]
        if index > 0:
            state = _ref_mix(state, _INV_MIX)
    return _ref_bytes(state)
