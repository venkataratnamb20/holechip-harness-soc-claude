"""(72,64) Hsiao SECDED code of the AVS-1 buffers (pilot WL-13, production SRAM).

The parity-check matrix has 72 distinct odd-weight columns: the 56 weight-3
bytes in ascending order and the first 8 weight-5 bytes in ascending order for
the data bits 0..63, then the identity for the check bits 64..71. A single-bit
error gives the syndrome of its column (odd weight) and is corrected; a
double-bit error gives a non-zero even-weight syndrome and is flagged. The bit
order and the matrix are the hardware contract (REQ-MEM-005, REQ-SAF-018).
"""

from __future__ import annotations

from functools import cache

DATA_BITS = 64
CODE_BITS = 72
#: Decode status: no error, corrected single error, uncorrectable error.
OK, CORRECTED, UNCORRECTABLE = 0, 1, 2


@cache
def columns() -> tuple[int, ...]:
    """Return the 72 parity-check columns as 8-bit syndromes.

    Returns:
        Columns of data bits 0..63, then check bits 64..71.
    """
    weight3 = [v for v in range(256) if bin(v).count("1") == 3]
    weight5 = [v for v in range(256) if bin(v).count("1") == 5]
    data = tuple(weight3 + weight5[: DATA_BITS - len(weight3)])
    return data + tuple(1 << i for i in range(8))


def _syndrome(code: int) -> int:
    """XOR of the columns of the set bits of a codeword."""
    syndrome = 0
    for bit, column in enumerate(columns()):
        if code >> bit & 1:
            syndrome ^= column
    return syndrome


def encode(data: int) -> int:
    """Encode 64 data bits into a 72-bit codeword.

    Args:
        data: Unsigned 64-bit word.

    Returns:
        The codeword: data in bits 0..63, check bits in 64..71.

    Raises:
        ValueError: When ``data`` is outside 0 .. 2**64 - 1.
    """
    if not 0 <= data < 1 << DATA_BITS:
        raise ValueError("data must be an unsigned 64-bit word")
    return data | _syndrome(data) << DATA_BITS


def decode(code: int) -> tuple[int, int]:
    """Check and correct a 72-bit codeword.

    Args:
        code: Unsigned 72-bit codeword.

    Returns:
        ``(data, status)`` with status :data:`OK`, :data:`CORRECTED` or
        :data:`UNCORRECTABLE` (data then returned uncorrected).

    Raises:
        ValueError: When ``code`` is outside 0 .. 2**72 - 1.
    """
    if not 0 <= code < 1 << CODE_BITS:
        raise ValueError("code must be an unsigned 72-bit word")
    syndrome = _syndrome(code)
    data = code & ((1 << DATA_BITS) - 1)
    if syndrome == 0:
        return data, OK
    if bin(syndrome).count("1") % 2 == 1 and syndrome in columns():
        corrected = code ^ (1 << columns().index(syndrome))
        return corrected & ((1 << DATA_BITS) - 1), CORRECTED
    return data, UNCORRECTABLE
