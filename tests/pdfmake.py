"""Build small PDF files for the PDF reader tests.

The helpers write real PDF syntax (objects, streams, object streams, xref
tables, trailers) so the reader is tested on bytes, not on Python objects.
"""

from __future__ import annotations

import zlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from npu_harness.pdfobjects import Name, Ref


@dataclass(frozen=True)
class Hex:
    """A hex string ``<...>``."""

    data: bytes


@dataclass(frozen=True)
class Raw:
    """Bytes written as they are."""

    data: bytes


@dataclass(frozen=True)
class StreamObj:
    """A stream object: its dictionary (without /Length) and its data."""

    attrs: Mapping[str, object]
    data: bytes
    length: object = None  # None: the true length; otherwise written as given


@dataclass
class Doc:
    """Objects by number plus the trailer dictionary."""

    objects: dict[int, object] = field(default_factory=dict)
    trailer: dict[str, object] = field(default_factory=dict)


def escape(data: bytes) -> bytes:
    """Return a literal string with parentheses and backslashes escaped."""
    body = data.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    return b"(" + body + b")"


def ser(value: object) -> bytes:
    """Serialise a Python value as PDF syntax."""
    if isinstance(value, Raw):
        return value.data
    if isinstance(value, Hex):
        return b"<" + value.data.hex().encode() + b">"
    if isinstance(value, Name):
        return b"/" + value.encode("latin-1")
    if isinstance(value, Ref):
        return b"%d %d R" % (value.num, value.gen)
    if value is True:
        return b"true"
    if value is False:
        return b"false"
    if value is None:
        return b"null"
    if isinstance(value, int):
        return b"%d" % value
    if isinstance(value, float):
        return repr(value).encode()
    if isinstance(value, bytes):
        return escape(value)
    if isinstance(value, str):
        return b"/" + value.encode("latin-1")
    if isinstance(value, Mapping):
        items = b" ".join(
            b"/" + key.encode("latin-1") + b" " + ser(val) for key, val in value.items()
        )
        return b"<< " + items + b" >>"
    if isinstance(value, Sequence):
        return b"[" + b" ".join(ser(item) for item in value) + b"]"
    raise TypeError(value)  # pragma: no cover - test helper misuse


def body(value: object) -> bytes:
    """Serialise an indirect object's body (a stream or any value)."""
    if isinstance(value, StreamObj):
        length = len(value.data) if value.length is None else value.length
        attrs = {**value.attrs, "Length": length}
        return ser(attrs) + b"\nstream\n" + value.data + b"\nendstream"
    return ser(value)


def write(doc: Doc, *, header: bytes = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n") -> bytes:
    """Write a whole file with a classic xref table and trailer."""
    out = bytearray(header)
    offsets = {}
    for num in sorted(doc.objects):
        offsets[num] = len(out)
        out += b"%d 0 obj\n" % num + body(doc.objects[num]) + b"\nendobj\n"
    start = len(out)
    size = max(doc.objects, default=0) + 1
    out += b"xref\n0 %d\n0000000000 65535 f \n" % size
    for num in range(1, size):
        out += b"%010d 00000 n \n" % offsets.get(num, 0)
    trailer = {"Size": size, **doc.trailer}
    out += b"trailer\n" + ser(trailer) + b"\nstartxref\n%d\n%%%%EOF\n" % start
    return bytes(out)


def flate(data: bytes) -> bytes:
    """Compress with zlib."""
    return zlib.compress(data)


def objstm(objects: Mapping[int, object]) -> StreamObj:
    """Pack objects into a compressed object stream."""
    bodies = [ser(value) for value in objects.values()]
    offsets, pos = [], 0
    for chunk in bodies:
        offsets.append(pos)
        pos += len(chunk) + 1
    pairs = zip(objects, offsets, strict=True)
    header = b" ".join(b"%d %d" % (num, off) for num, off in pairs) + b"\n"
    data = header + b"\n".join(bodies) + b"\n"
    attrs = {
        "Type": Name("ObjStm"),
        "N": len(bodies),
        "First": len(header),
        "Filter": Name("FlateDecode"),
    }
    return StreamObj(attrs, flate(data))


HELVETICA = {"Type": Name("Font"), "Subtype": Name("Type1"), "BaseFont": Name("Helvetica")}


def page_doc(
    contents: Sequence[bytes],
    fonts: Mapping[str, object] | None = None,
    *,
    compress: bool = False,
    extra: Mapping[int, object] | None = None,
    page_attrs: Sequence[Mapping[str, object]] | None = None,
) -> Doc:
    """A document with one page per content stream.

    Objects: 1 catalog, 2 pages, 3 the font resources dictionary, 10+ fonts,
    100+i page i, 200+i its content stream. ``extra`` adds or replaces objects.
    """
    fonts = {"F1": HELVETICA} if fonts is None else fonts
    doc = Doc(trailer={"Root": Ref(1, 0)})
    font_refs = {}
    for index, (name, font) in enumerate(fonts.items()):
        doc.objects[10 + index] = font
        font_refs[name] = Ref(10 + index, 0)
    doc.objects[3] = {"Font": font_refs}
    kids = []
    for index, content in enumerate(contents):
        attrs = {"Filter": Name("FlateDecode")} if compress else {}
        data = flate(content) if compress else content
        doc.objects[200 + index] = StreamObj(attrs, data)
        page = {"Type": Name("Page"), "Parent": Ref(2, 0), "Contents": Ref(200 + index, 0)}
        if page_attrs:
            page.update(page_attrs[index])
        doc.objects[100 + index] = page
        kids.append(Ref(100 + index, 0))
    doc.objects[2] = {
        "Type": Name("Pages"),
        "Kids": kids,
        "Count": len(kids),
        "Resources": Ref(3, 0),
        "MediaBox": [0, 0, 612, 792],
    }
    doc.objects[1] = {"Type": Name("Catalog"), "Pages": Ref(2, 0)}
    doc.objects.update(extra or {})
    return doc


def text(*lines: tuple[float, float, str], font: str = "F1", size: float = 10) -> bytes:
    """A content stream that shows each (x, y, text) line with one Tj."""
    parts = [b"BT"]
    for x, y, line in lines:
        shown = escape(line.encode("latin-1"))
        parts.append(b"/%s %g Tf 1 0 0 1 %g %g Tm %s Tj" % (font.encode(), size, x, y, shown))
    parts.append(b"ET")
    return b"\n".join(parts)
