"""Read the object layer of a PDF file with the standard library only.

Datasheets and references arrive as PDFs, and the tools that read PDFs
(poppler, pypdf) are often missing or cannot be installed. This module reads
what text extraction needs: the values (numbers, strings, names, arrays,
dictionaries, references), streams and their filters, object streams, the
trailer and the page tree. :mod:`npu_harness.pdftext` builds on it.

The reader scans the file for ``N G obj`` markers instead of trusting the
cross-reference table, so damaged or incrementally updated files still load;
the last definition of an object number wins. Encrypted files are decrypted
through :mod:`npu_harness.pdfcrypt` when they open with an empty password.
"""

from __future__ import annotations

import base64
import re
import zlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from npu_harness import pdfcrypt
from npu_harness.pdfcrypt import PdfError

__all__ = [
    "Document",
    "Keyword",
    "Name",
    "PdfError",
    "Ref",
    "Stream",
    "contents",
    "get",
    "load",
    "pages",
    "parse",
    "resolve",
    "stream_data",
]

Decrypter = Callable[[int, int, bytes], bytes]

_WHITE = rb"\x00\t\n\x0c\r "
_DELIMS = rb"()<>\[\]{}/%"
_SKIP = re.compile(rb"(?:[" + _WHITE + rb"]+|%[^\r\n]*)*")
_NUMBER = re.compile(rb"[+-]?(?:\d+\.?\d*|\.\d+)")
_REGULAR = re.compile(rb"[^" + _WHITE + _DELIMS + rb"]+")
_NAME = re.compile(rb"/([^" + _WHITE + _DELIMS + rb"]*)")
_NAME_ESCAPE = re.compile(rb"#([0-9A-Fa-f]{2})")
_REF_TAIL = re.compile(
    rb"[" + _WHITE + rb"]+(\d+)[" + _WHITE + rb"]+R(?![^" + _WHITE + _DELIMS + rb"])"
)
_PLAIN = re.compile(rb"[^\\()]+")
_OCTAL = re.compile(rb"[0-7]{1,3}")
_OBJ = re.compile(
    rb"(?<![0-9])(\d{1,10})["
    + _WHITE
    + rb"]+(\d{1,5})["
    + _WHITE
    + rb"]+obj(?![^"
    + _WHITE
    + _DELIMS
    + rb"])"
)
_STREAM = re.compile(rb"[" + _WHITE + rb"]*stream(?:\r\n|\n|\r)?")
_ENDSTREAM = re.compile(rb"[" + _WHITE + rb"]*endstream")
_TRAILER = re.compile(rb"trailer[" + _WHITE + rb"]*<<")
_ESCAPES = {
    ord("n"): b"\n",
    ord("r"): b"\r",
    ord("t"): b"\t",
    ord("b"): b"\b",
    ord("f"): b"\f",
}
_INHERITED = ("Resources", "MediaBox", "CropBox", "Rotate")
_MAX_HOPS = 16


class Name(str):
    """A PDF name such as ``/Font`` (stored without the slash)."""

    __slots__ = ()


class Keyword(str):
    """A bare word: a content-stream operator or a keyword such as ``obj``."""

    __slots__ = ()


@dataclass(frozen=True)
class Ref:
    """An indirect reference ``num gen R``."""

    num: int
    gen: int


@dataclass(frozen=True)
class Stream:
    """A stream object: its dictionary, its raw (undecoded) data and its object ID."""

    attrs: dict[str, Any]
    raw: bytes
    num: int = 0
    gen: int = 0


@dataclass(frozen=True)
class Document:
    """A loaded file: objects by number, the merged trailer and the decrypter."""

    objects: Mapping[int, Any]
    trailer: Mapping[str, Any]
    decrypt: Decrypter | None = None


# ------------------------------------------------------------------ lexer


def _literal(data: bytes, pos: int) -> tuple[bytes, int]:
    """Read a literal string whose opening parenthesis is just before ``pos``."""
    out = bytearray()
    depth, size = 1, len(data)
    while pos < size:
        plain = _PLAIN.match(data, pos)
        if plain:
            out += plain.group(0)
            pos = plain.end()
            continue
        char = data[pos]
        if char == 0x5C:  # backslash
            pos += 1
            if pos >= size:
                break
            pos = _escape(data, pos, out)
        elif char == 0x28:
            depth += 1
            out.append(char)
            pos += 1
        else:  # closing parenthesis
            depth -= 1
            pos += 1
            if depth == 0:
                return bytes(out), pos
            out.append(char)
    raise PdfError("unterminated string")


def _escape(data: bytes, pos: int, out: bytearray) -> int:
    """Append one escape sequence (the byte after a backslash at ``pos``)."""
    char = data[pos]
    if char in _ESCAPES:
        out += _ESCAPES[char]
        return pos + 1
    octal = _OCTAL.match(data, pos)
    if octal:
        out.append(int(octal.group(0), 8) & 0xFF)
        return octal.end()
    if char == 0x0D:  # backslash-CR(LF): a line continuation
        return pos + 2 if data[pos + 1 : pos + 2] == b"\n" else pos + 1
    if char == 0x0A:
        return pos + 1
    out.append(char)  # \( \) \\ and unknown escapes keep the character
    return pos + 1


def _hexstring(data: bytes, pos: int) -> tuple[bytes, int]:
    """Read a hex string whose ``<`` is just before ``pos``."""
    end = data.find(b">", pos)
    if end < 0:
        raise PdfError("unterminated hex string")
    return ascii_hex(data[pos:end]), end + 1


def _array(data: bytes, pos: int) -> tuple[list[Any], int]:
    """Read an array whose ``[`` is just before ``pos``."""
    items = []
    while True:
        pos = _SKIP.match(data, pos).end()
        if pos >= len(data):
            raise PdfError("unterminated array")
        if data[pos] == 0x5D:
            return items, pos + 1
        value, pos = parse(data, pos)
        items.append(value)


def _dict(data: bytes, pos: int) -> tuple[dict[str, Any], int]:
    """Read a dictionary whose ``<<`` is just before ``pos``."""
    items: dict[str, Any] = {}
    while True:
        pos = _SKIP.match(data, pos).end()
        if pos >= len(data):
            raise PdfError("unterminated dictionary")
        if data.startswith(b">>", pos):
            return items, pos + 2
        key, pos = parse(data, pos)
        if not isinstance(key, Name):
            continue
        value, pos = parse(data, pos)
        items[key] = value


def _name(raw: bytes) -> Name:
    """Decode a name's ``#xx`` escapes."""
    decoded = _NAME_ESCAPE.sub(lambda m: bytes([int(m.group(1), 16)]), raw)
    return Name(decoded.decode("latin-1"))


def parse(data: bytes, pos: int = 0) -> tuple[Any, int]:
    """Read one value from ``data`` at ``pos``.

    Args:
        data: PDF bytes.
        pos: Where to start; whitespace and comments are skipped first.

    Returns:
        The value and the position just after it. Numbers become int or
        float, strings bytes, names :class:`Name`, ``n g R`` a :class:`Ref`,
        bare words a :class:`Keyword` (``true``, ``false`` and ``null`` become
        True, False and None).

    Raises:
        PdfError: The data ends inside a value.
    """
    pos = _SKIP.match(data, pos).end()
    if pos >= len(data):
        raise PdfError("unexpected end of data")
    char = data[pos]
    if char == 0x2F:  # /
        match = _NAME.match(data, pos)
        return _name(match.group(1)), match.end()
    if char == 0x28:  # (
        return _literal(data, pos + 1)
    if char == 0x3C:  # <
        if data.startswith(b"<<", pos):
            return _dict(data, pos + 2)
        return _hexstring(data, pos + 1)
    if char == 0x5B:  # [
        return _array(data, pos + 1)
    number = _NUMBER.match(data, pos)
    if number:
        return _number(data, number)
    word = _REGULAR.match(data, pos)
    if word:
        text = word.group(0)
        constants = {b"true": True, b"false": False, b"null": None}
        if text in constants:
            return constants[text], word.end()
        return Keyword(text.decode("latin-1")), word.end()
    return Keyword(chr(char)), pos + 1  # a stray delimiter such as ")" or "]"


def _number(data: bytes, match: re.Match[bytes]) -> tuple[Any, int]:
    """Turn a number match into int, float or a following ``g R`` reference."""
    text, end = match.group(0), match.end()
    if b"." in text:
        return float(text), end
    tail = _REF_TAIL.match(data, end)
    if tail:
        return Ref(int(text), int(tail.group(1))), tail.end()
    return int(text), end


# ------------------------------------------------------------------ filters


def _salvage(data: bytes, wbits: int) -> bytes:
    """Decompress byte by byte and keep everything before the first damaged byte."""
    out = bytearray()
    unpacker = zlib.decompressobj(wbits)
    for index in range(len(data)):
        try:
            out += unpacker.decompress(data[index : index + 1])
        except zlib.error:
            break
    return bytes(out)


def flate(data: bytes) -> bytes:
    """FlateDecode: zlib data, or raw deflate data, keeping what decodes before damage.

    Args:
        data: Compressed bytes.

    Returns:
        The decompressed bytes (empty when nothing decodes).
    """
    for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
        unpacker = zlib.decompressobj(wbits)
        try:
            return unpacker.decompress(data)
        except zlib.error:
            salvaged = _salvage(data, wbits)
            if salvaged:
                return salvaged
    return b""


def ascii_hex(data: bytes) -> bytes:
    """ASCIIHexDecode: hex digits up to ``>``, an odd last digit padded with 0."""
    digits = bytes(byte for byte in data.split(b">", 1)[0] if chr(byte) in "0123456789abcdefABCDEF")
    if len(digits) % 2:
        digits += b"0"
    return bytes.fromhex(digits.decode("ascii"))


def ascii85(data: bytes) -> bytes:
    """ASCII85Decode, with or without the ``<~`` and ``~>`` markers."""
    data = data.strip()
    if data.startswith(b"<~"):
        data = data[2:]
    data = data.split(b"~>", 1)[0]
    try:
        return base64.a85decode(data, ignorechars=b" \t\n\r\x0b\x0c\x00")
    except ValueError:
        return b""


def lzw(data: bytes, early: int = 1) -> bytes:
    """LZWDecode with 9- to 12-bit codes.

    Args:
        data: Encoded bytes.
        early: The EarlyChange parameter (1 by default, as in PDF).

    Returns:
        The decoded bytes, up to the end-of-data code, a bad code or the end of input.
    """
    out = bytearray()
    table = [bytes([i]) for i in range(256)] + [b"", b""]
    width, buffer, nbits, pos, prev = 9, 0, 0, 0, b""
    while True:
        while nbits < width and pos < len(data):
            buffer = (buffer << 8) | data[pos]
            pos += 1
            nbits += 8
        if nbits < width:
            break
        nbits -= width
        code = (buffer >> nbits) & ((1 << width) - 1)
        buffer &= (1 << nbits) - 1
        if code == 256:
            del table[258:]
            width, prev = 9, b""
            continue
        if code == 257:
            break
        if code < len(table):
            entry = table[code]
            if prev:
                table.append(prev + entry[:1])
        elif code == len(table) and prev:
            entry = prev + prev[:1]
            table.append(entry)
        else:
            break
        out += entry
        prev = entry
        if len(table) + early >= (1 << width) and width < 12:
            width += 1
    return bytes(out)


def run_length(data: bytes) -> bytes:
    """RunLengthDecode: literal runs (0-127), repeats (129-255), end at 128."""
    out, pos = bytearray(), 0
    while pos < len(data):
        length = data[pos]
        if length == 128:
            break
        if length < 128:
            out += data[pos + 1 : pos + 2 + length]
            pos += length + 2
        else:
            out += data[pos + 1 : pos + 2] * (257 - length)
            pos += 2
    return bytes(out)


def _paeth(left: int, up: int, corner: int) -> int:
    """The PNG Paeth predictor."""
    guess = left + up - corner
    pa, pb, pc = abs(guess - left), abs(guess - up), abs(guess - corner)
    if pa <= pb and pa <= pc:
        return left
    return up if pb <= pc else corner


def _png_row(kind: int, row: bytearray, prior: bytes, bpp: int) -> None:
    """Undo one PNG filter type on a row, in place."""
    for i in range(len(row)):
        left = row[i - bpp] if i >= bpp else 0
        up = prior[i] if i < len(prior) else 0
        if kind == 1:
            row[i] = (row[i] + left) & 0xFF
        elif kind == 2:
            row[i] = (row[i] + up) & 0xFF
        elif kind == 3:
            row[i] = (row[i] + (left + up) // 2) & 0xFF
        elif kind == 4:
            corner = prior[i - bpp] if i >= bpp and i - bpp < len(prior) else 0
            row[i] = (row[i] + _paeth(left, up, corner)) & 0xFF


def predict(data: bytes, parms: Mapping[str, Any] | None) -> bytes:
    """Undo a TIFF (2) or PNG (10-15) predictor named in DecodeParms.

    Args:
        data: Data after decompression.
        parms: The filter's DecodeParms dictionary, or None.

    Returns:
        The original data (unchanged when there is no predictor).
    """
    parms = parms if isinstance(parms, Mapping) else {}
    kind = parms.get("Predictor", 1)
    if not isinstance(kind, int) or kind < 2:
        return data
    colors = parms.get("Colors", 1)
    bits = parms.get("BitsPerComponent", 8)
    columns = parms.get("Columns", 1)
    bpp = max(1, colors * bits // 8)
    rowlen = (colors * bits * columns + 7) // 8
    out = bytearray()
    if kind == 2:
        for start in range(0, len(data), rowlen):
            row = bytearray(data[start : start + rowlen])
            for i in range(bpp, len(row)):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
            out += row
        return bytes(out)
    prior = b""
    for start in range(0, len(data), rowlen + 1):
        row = bytearray(data[start + 1 : start + 1 + rowlen])
        _png_row(data[start], row, prior, bpp)
        out += row
        prior = bytes(row)
    return bytes(out)


_FILTERS = {
    "FlateDecode": "flate",
    "Fl": "flate",
    "LZWDecode": "lzw",
    "LZW": "lzw",
    "ASCIIHexDecode": "hex",
    "AHx": "hex",
    "ASCII85Decode": "a85",
    "A85": "a85",
    "RunLengthDecode": "rl",
    "RL": "rl",
    "Crypt": "none",
}


def _apply(kind: str, data: bytes, parms: Mapping[str, Any] | None) -> bytes:
    """Apply one known filter."""
    if kind == "flate":
        return predict(flate(data), parms)
    if kind == "lzw":
        early = parms.get("EarlyChange", 1) if isinstance(parms, Mapping) else 1
        return predict(lzw(data, early), parms)
    if kind == "hex":
        return ascii_hex(data)
    if kind == "a85":
        return ascii85(data)
    if kind == "rl":
        return run_length(data)
    return data


def stream_data(doc: Document, stream: Any) -> bytes | None:
    """Return a stream's decrypted, decoded data.

    Args:
        doc: The document (for references and the decrypter).
        stream: A :class:`Stream`.

    Returns:
        The decoded bytes, or None for a non-stream or an image filter
        (DCT, JPX, JBIG2, CCITT) that text extraction does not need.
    """
    if not isinstance(stream, Stream):
        return None
    data = stream.raw
    if doc.decrypt is not None and stream.attrs.get("Type") != "XRef":
        data = doc.decrypt(stream.num, stream.gen, data)
    filters = resolve(doc, stream.attrs.get("Filter"))
    parms = resolve(doc, stream.attrs.get("DecodeParms"))
    filters = filters if isinstance(filters, list) else [filters] if filters else []
    parms = parms if isinstance(parms, list) else [parms] * len(filters)
    for index, name in enumerate(filters):
        kind = _FILTERS.get(resolve(doc, name))
        if kind is None:
            return None
        data = _apply(kind, data, resolve(doc, parms[index]) if index < len(parms) else None)
    return data


# ------------------------------------------------------------------ documents


def resolve(doc: Document, value: Any) -> Any:
    """Follow references to a direct value.

    Args:
        doc: The document.
        value: Any value; a :class:`Ref` is followed.

    Returns:
        The value; None for a missing object or a reference loop.
    """
    for _ in range(_MAX_HOPS):
        if not isinstance(value, Ref):
            return value
        value = doc.objects.get(value.num)
    return None


def get(doc: Document, mapping: Any, key: str, default: Any = None) -> Any:
    """Return ``mapping[key]`` resolved, or ``default`` when the key is absent.

    Args:
        doc: The document.
        mapping: A dictionary (anything else gives None).
        key: The key, without the slash.
        default: Returned when the key is missing.

    Returns:
        The resolved value.
    """
    if not isinstance(mapping, dict):
        return None
    if key not in mapping:
        return default
    return resolve(doc, mapping[key])


def _stream_end(data: bytes, start: int, length: Any) -> tuple[bytes, int]:
    """Return a stream's raw data and the position after ``endstream``."""
    if isinstance(length, int) and length >= 0:
        end = _ENDSTREAM.match(data, start + length)
        if end:
            return data[start : start + length], end.end()
    marker = data.find(b"endstream", start)
    if marker < 0:
        return data[start:], len(data)
    raw = data[start:marker]
    for eol in (b"\r\n", b"\n", b"\r"):
        if raw.endswith(eol):
            raw = raw[: -len(eol)]
            break
    return raw, marker + 9


@dataclass
class _Scan:
    """What one pass over the file finds."""

    objects: dict[int, Any]
    loose: dict[int, int]  # stream number -> data start, for /Length references
    xrefs: list[tuple[int, dict[str, Any]]]


def _scan(data: bytes) -> _Scan:
    """Find every ``N G obj`` in file order, skipping over stream data."""
    found = _Scan({}, {}, [])
    pos = 0
    while match := _OBJ.search(data, pos):
        num, gen = int(match.group(1)), int(match.group(2))
        try:
            value, end = parse(data, match.end())
        except PdfError:
            pos = match.end()
            continue
        stream = _STREAM.match(data, end) if isinstance(value, dict) else None
        if stream and data[end : stream.end()].strip().startswith(b"stream"):
            length = value.get("Length")
            raw, end = _stream_end(data, stream.end(), length)
            if isinstance(length, Ref):
                found.loose[num] = stream.end()
            value = Stream(value, raw, num, gen)
            if value.attrs.get("Type") == "XRef":
                found.xrefs.append((match.start(), value.attrs))
        found.objects[num] = value
        pos = end
    return found


def _fix_lengths(data: bytes, found: _Scan) -> None:
    """Re-cut streams whose /Length is a reference, now that it can be resolved."""
    probe = Document(found.objects, {})
    for num, start in found.loose.items():
        stream = found.objects[num]
        length = resolve(probe, stream.attrs.get("Length"))
        raw, _ = _stream_end(data, start, length)
        found.objects[num] = Stream(stream.attrs, raw, stream.num, stream.gen)


def _trailer(data: bytes, found: _Scan) -> dict[str, Any]:
    """Merge every trailer dictionary and xref-stream dictionary in file order."""
    candidates = list(found.xrefs)
    for match in _TRAILER.finditer(data):
        try:
            value, _ = parse(data, match.end() - 2)
        except PdfError:
            continue
        candidates.append((match.start(), value))
    merged: dict[str, Any] = {}
    for _, value in sorted(candidates, key=lambda item: item[0]):
        merged.update(value)
    return merged


def _object_streams(doc: Document) -> dict[int, Any]:
    """Return the objects stored in object streams that are not defined directly."""
    extra: dict[int, Any] = {}
    for value in list(doc.objects.values()):
        if not (isinstance(value, Stream) and value.attrs.get("Type") == "ObjStm"):
            continue
        data = stream_data(doc, value)
        if data is None:
            continue
        try:
            count = resolve(doc, value.attrs.get("N"))
            first = resolve(doc, value.attrs.get("First"))
            numbers, pos = [], 0
            for _ in range(2 * count):
                number, pos = parse(data, pos)
                numbers.append(number)
            for index in range(0, len(numbers), 2):
                num, offset = numbers[index], numbers[index + 1]
                if num not in doc.objects:
                    extra[num] = parse(data, first + offset)[0]
        except (PdfError, TypeError):
            continue
    return extra


def load(data: bytes) -> Document:
    """Load a PDF file.

    Args:
        data: The whole file.

    Returns:
        The document: objects (direct and from object streams), the merged
        trailer, and a decrypter when the file is encrypted.

    Raises:
        PdfError: The data holds no PDF objects, or the file is encrypted
            in a way that needs a password or is not supported.
    """
    found = _scan(data)
    if not found.objects:
        raise PdfError("no PDF objects found (not a PDF file?)")
    _fix_lengths(data, found)
    trailer = _trailer(data, found)
    doc = Document(found.objects, trailer)
    encrypt = resolve(doc, trailer.get("Encrypt"))
    if isinstance(encrypt, dict):
        ids = resolve(doc, trailer.get("ID"))
        first_id = resolve(doc, ids[0]) if isinstance(ids, list) and ids else b""
        doc = Document(found.objects, trailer, pdfcrypt.handler(encrypt, first_id))
    found.objects.update(_object_streams(doc))
    return doc


def _walk(
    doc: Document, node: dict[str, Any], inherited: dict[str, Any], out: list, seen: set
) -> None:
    """Collect leaf pages under a page-tree node, passing inherited attributes down."""
    attrs = {**inherited, **{key: node[key] for key in _INHERITED if key in node}}
    kids = resolve(doc, node.get("Kids"))
    if not isinstance(kids, list):
        out.append({**attrs, **node})
        return
    for kid in kids:
        if isinstance(kid, Ref):
            if kid.num in seen:
                continue
            seen.add(kid.num)
        child = resolve(doc, kid)
        if isinstance(child, dict):
            _walk(doc, child, attrs, out, seen)


def _parents(doc: Document, page: dict[str, Any]) -> dict[str, Any]:
    """Collect inherited attributes by following /Parent links up the tree."""
    inherited: dict[str, Any] = {}
    node, seen = resolve(doc, page.get("Parent")), set()
    while isinstance(node, dict) and id(node) not in seen:
        seen.add(id(node))
        for key in _INHERITED:
            if key in node:
                inherited.setdefault(key, node[key])
        node = resolve(doc, node.get("Parent"))
    return {**inherited, **page}


def pages(doc: Document) -> list[dict[str, Any]]:
    """Return the pages in reading order.

    Args:
        doc: The document.

    Returns:
        One dictionary per page with inherited Resources, MediaBox, CropBox
        and Rotate filled in. Without a usable page tree, every object of
        type /Page is returned in object-number order.
    """
    root = resolve(doc, doc.trailer.get("Root"))
    tree = get(doc, root, "Pages")
    found: list[dict[str, Any]] = []
    if isinstance(tree, dict):
        _walk(doc, tree, {}, found, set())
    if found:
        return found
    leaves = [
        (num, obj)
        for num, obj in doc.objects.items()
        if isinstance(obj, dict) and obj.get("Type") == "Page"
    ]
    return [_parents(doc, obj) for _, obj in sorted(leaves, key=lambda item: item[0])]


def contents(doc: Document, page: Mapping[str, Any]) -> bytes:
    """Return a page's content streams, decoded and joined with newlines.

    Args:
        doc: The document.
        page: A page from :func:`pages`.

    Returns:
        The content bytes (empty when the page has none).
    """
    value = resolve(doc, page.get("Contents"))
    items = value if isinstance(value, list) else [value]
    chunks = [stream_data(doc, resolve(doc, item)) for item in items]
    return b"\n".join(chunk for chunk in chunks if chunk is not None)
