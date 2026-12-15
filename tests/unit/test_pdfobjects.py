"""Tests for the PDF object reader (npu_harness.pdfobjects)."""

from __future__ import annotations

import base64
import zlib

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import pdfobjects as po
from npu_harness.pdfobjects import Keyword, Name, PdfError, Ref, Stream
from tests import pdfmake as pm

# ------------------------------------------------------------------ lexer


@pytest.mark.parametrize(
    ("source", "value"),
    [
        (b"  42 ", 42),
        (b"-17", -17),
        (b"+3", 3),
        (b"3.25", 3.25),
        (b"-.5", -0.5),
        (b"true", True),
        (b"false", False),
        (b"null", None),
        (b"12 0 R", Ref(12, 0)),
        (b"/Font#20Name", Name("Font Name")),
        (b"/", Name("")),
        (b"<48 65 6C6C6F>", b"Hello"),
        (b"<414>", b"A@"),
        (b"(a(b)c\\)\\n\\101\\\n d)", b"a(b)c)\nA d"),
        (b"(x\\\r\ny\\\rz)", b"xyz"),
        (b"(\\t\\b\\f\\r\\(\\q)", b"\t\b\f\r(q"),
        (b"% a comment\n 7", 7),
        (b"BT", Keyword("BT")),
        (b"T*", Keyword("T*")),
        (b")", Keyword(")")),
    ],
)
def test_parse_values(source, value):
    """Every PDF value type parses to its Python form."""
    assert po.parse(source)[0] == value


def test_parse_returns_the_end_position():
    """The position after the value is returned, so values can be read in turn."""
    value, end = po.parse(b"1 0 R 5")
    assert (value, end) == (Ref(1, 0), 5)
    assert po.parse(b"1 0 R 5", end) == (5, 7)


def test_arrays_and_dicts_nest():
    """Arrays and dictionaries hold any values, including references."""
    source = b"<< /Type /Page /Kids [1 0 R 2 0 R] /Box [0 0 612 792] /D << /N null >> >>"
    value = po.parse(source)[0]
    assert value == {
        "Type": "Page",
        "Kids": [Ref(1, 0), Ref(2, 0)],
        "Box": [0, 0, 612, 792],
        "D": {"N": None},
    }
    assert isinstance(value["Type"], Name)


def test_a_dict_key_that_is_not_a_name_is_skipped():
    """Broken dictionaries keep their good entries."""
    assert po.parse(b"<< 5 /A /B 1 >>")[0] == {"A": "B"}


@pytest.mark.parametrize("source", [b"", b"   ", b"(abc", b"[1 2", b"<< /A 1", b"(abc\\", b"<414"])
def test_truncated_input_raises(source):
    """Running out of data is a PdfError, never an IndexError."""
    with pytest.raises(PdfError):
        po.parse(source)


@given(st.binary(max_size=60))
def test_literal_strings_round_trip(data):
    """Any bytes survive escaping into a literal string and parsing back."""
    assert po.parse(pm.escape(data))[0] == data


@given(st.binary(max_size=40))
def test_hex_strings_round_trip(data):
    """Any bytes survive a hex string."""
    assert po.parse(pm.ser(pm.Hex(data)))[0] == data


@given(st.text(alphabet=st.characters(min_codepoint=33, max_codepoint=255), max_size=20))
def test_names_round_trip_with_hash_escapes(name):
    """Any name survives #xx escaping of every byte."""
    escaped = b"/" + b"".join(b"#%02x" % byte for byte in name.encode("latin-1"))
    assert po.parse(escaped)[0] == name


@given(st.integers(min_value=-(10**12), max_value=10**12))
def test_integers_round_trip(number):
    """Integers keep their value."""
    assert po.parse(b"%d" % number)[0] == number


# ------------------------------------------------------------------ filters


def test_flate_and_its_damaged_forms():
    """FlateDecode reads zlib data, truncated data and raw deflate data."""
    data = b"BT /F1 10 Tf (Hello) Tj ET" * 20
    packed = zlib.compress(data)
    assert po.flate(packed) == data
    assert po.flate(packed[:-4]) == data  # checksum lost
    raw = zlib.compressobj(wbits=-15)
    assert po.flate(raw.compress(data) + raw.flush()) == data
    assert po.flate(b"not compressed at all") == b""
    packer = zlib.compressobj()
    first = packer.compress(data) + packer.flush(zlib.Z_FULL_FLUSH)
    assert po.flate(first + b"\xff\xff\xff\xff") == data  # damaged after a full flush


def test_salvage_reads_undamaged_data_to_the_end():
    """The byte-by-byte fallback returns everything when nothing is damaged."""
    assert po._salvage(zlib.compress(b"abc"), zlib.MAX_WBITS) == b"abc"


def test_ascii85_rejects_bad_characters():
    """Characters outside the ASCII85 alphabet give empty data, not an exception."""
    assert po.ascii85(b"abc{~>") == b""


def test_ascii_hex():
    """ASCIIHexDecode ignores whitespace, stops at '>' and pads an odd digit."""
    assert po.ascii_hex(b"48 65\n6C6C6F>junk") == b"Hello"
    assert po.ascii_hex(b"414") == b"A@"


@given(st.binary(max_size=80))
def test_ascii85_round_trip(data):
    """ASCII85Decode reverses base64.a85encode, with or without the markers."""
    encoded = base64.a85encode(data)
    assert po.ascii85(encoded + b"~>") == data
    assert po.ascii85(b"<~" + encoded + b"~>") == data


def test_ascii85_z_and_whitespace():
    """A 'z' is four zero bytes; whitespace is ignored."""
    encoded = base64.a85encode(b"Hello Wo")
    assert po.ascii85(b"z\n " + encoded[:4] + b" \r\n" + encoded[4:] + b"~>") == b"\0\0\0\0Hello Wo"


def pack_codes(codes: list[int], width: int = 9) -> bytes:
    """Pack LZW codes of a fixed width, most significant bit first."""
    bits = "".join(format(code, f"0{width}b") for code in codes)
    bits += "0" * (-len(bits) % 8)
    return bytes(int(bits[i : i + 8], 2) for i in range(0, len(bits), 8))


def lzw_encode(data: bytes, early: int = 1) -> bytes:
    """Encode with the PDF LZW variant (the test's reference encoder)."""
    table = {bytes([i]): i for i in range(256)}
    next_code, width, bits, nbits, out = 258, 9, 0, 0, bytearray()

    def emit(code):
        nonlocal bits, nbits
        bits = (bits << width) | code
        nbits += width
        while nbits >= 8:
            nbits -= 8
            out.append((bits >> nbits) & 0xFF)

    emit(256)
    word = b""
    for byte in data:
        candidate = word + bytes([byte])
        if candidate in table:
            word = candidate
            continue
        emit(table[word])
        table[candidate] = next_code
        next_code += 1
        if next_code + early > (1 << width) and width < 12:
            width += 1
        if next_code >= 4094:
            emit(256)
            table = {bytes([i]): i for i in range(256)}
            next_code, width = 258, 9
        word = bytes([byte])
    if word:
        emit(table[word])
    emit(257)
    if nbits:
        out.append((bits << (8 - nbits)) & 0xFF)
    return bytes(out)


@given(st.binary(max_size=3000), st.sampled_from([0, 1]))
def test_lzw_round_trip(data, early):
    """LZWDecode reverses the reference encoder, for both EarlyChange values."""
    assert po.lzw(lzw_encode(data, early), early) == data


def test_lzw_resets_its_table_on_long_input():
    """Long input fills the 12-bit table, so the encoder clears it; decoding still matches."""
    import random

    data = random.Random(1).randbytes(12000)
    assert po.lzw(lzw_encode(data), 1) == data


def test_lzw_stops_at_a_bad_code_or_the_end_of_data():
    """A code beyond the table ends the stream; so does running out of bits."""
    assert po.lzw(pack_codes([256, 65, 400]), 1) == b"A"
    assert po.lzw(pack_codes([65, 66]), 1) == b"AB"


def test_lzw_code_not_yet_in_the_table():
    """The KwKwK case (a code the decoder has not added yet) decodes correctly."""
    assert po.lzw(lzw_encode(b"aaaaaaa"), 1) == b"aaaaaaa"


def run_length_encode(data: bytes) -> bytes:
    """Encode with RunLengthDecode's scheme (literal runs only, plus one repeat)."""
    out = bytearray()
    for start in range(0, len(data), 100):
        chunk = data[start : start + 100]
        out += bytes([len(chunk) - 1]) + chunk
    return bytes(out) + b"\xfd*" + b"\x80"


@given(st.binary(max_size=500))
def test_run_length(data):
    """RunLengthDecode expands literal and repeated runs and stops at 128."""
    assert po.run_length(run_length_encode(data) + b"\x00junk") == data + b"****"


def test_run_length_without_an_end_marker():
    """Data that ends without the 128 marker keeps what it decoded."""
    assert po.run_length(b"\x00a") == b"a"


def png_encode(rows: list[bytes], kind: int, bpp: int) -> bytes:
    """Apply one PNG filter type to every row (the test's reference encoder)."""
    out, prior = bytearray(), bytes(len(rows[0]))
    for row in rows:
        encoded = bytearray()
        for i, byte in enumerate(row):
            left = row[i - bpp] if i >= bpp else 0
            up = prior[i]
            corner = prior[i - bpp] if i >= bpp else 0
            if kind == 0:
                guess = 0
            elif kind == 1:
                guess = left
            elif kind == 2:
                guess = up
            elif kind == 3:
                guess = (left + up) // 2
            else:
                p = left + up - corner
                pa, pb, pc = abs(p - left), abs(p - up), abs(p - corner)
                guess = left if pa <= pb and pa <= pc else up if pb <= pc else corner
            encoded.append((byte - guess) & 0xFF)
        out += bytes([kind]) + encoded
        prior = row
    return bytes(out)


@given(
    st.integers(min_value=1, max_value=4).flatmap(
        lambda cols: st.lists(
            st.binary(min_size=cols * 3, max_size=cols * 3), min_size=1, max_size=6
        )
    ),
    st.integers(min_value=0, max_value=4),
)
def test_png_predictors(rows, kind):
    """Every PNG predictor (None, Sub, Up, Average, Paeth) is undone."""
    columns = len(rows[0]) // 3
    parms = {"Predictor": 12, "Colors": 3, "Columns": columns}
    assert po.predict(png_encode(rows, kind, 3), parms) == b"".join(rows)


def test_tiff_predictor_and_no_predictor():
    """TIFF predictor 2 adds the left sample; predictor 1 changes nothing."""
    tiff = po.predict(bytes([1, 1, 1, 5, 1, 1]), {"Predictor": 2, "Columns": 3})
    assert tiff == bytes([1, 2, 3, 5, 6, 7])
    assert po.predict(b"abc", {"Predictor": 1}) == b"abc"
    assert po.predict(b"abc", None) == b"abc"


def test_png_predictor_with_an_unknown_row_type_copies_the_row():
    """An unknown PNG filter byte leaves the row as it is."""
    assert po.predict(bytes([9, 1, 2]), {"Predictor": 15, "Columns": 2}) == bytes([1, 2])


# ------------------------------------------------------------------ documents


def test_load_finds_pages_in_order_with_inherited_resources():
    """Pages come from the page tree in order and inherit Resources and MediaBox."""
    doc = pm.page_doc([pm.text((72, 700, "one")), pm.text((72, 700, "two"))])
    pdf = po.load(pm.write(doc))
    pages = po.pages(pdf)
    assert len(pages) == 2
    assert po.resolve(pdf, pages[0]["Resources"])["Font"]["F1"] == Ref(10, 0)
    assert pages[1]["MediaBox"] == [0, 0, 612, 792]
    assert po.contents(pdf, pages[1]) == pm.text((72, 700, "two"))


def test_nested_page_trees_and_rotation_inherit():
    """An intermediate Pages node passes Rotate down; a cycle is ignored."""
    doc = pm.page_doc([b"a", b"b"])
    doc.objects[2]["Kids"] = [Ref(5, 0)]
    kids = [Ref(100, 0), Ref(101, 0), Ref(2, 0), 7]
    doc.objects[5] = {"Type": Name("Pages"), "Kids": kids, "Rotate": 90}
    pdf = po.load(pm.write(doc))
    pages = po.pages(pdf)
    assert [page["Rotate"] for page in pages] == [90, 90]


def test_compressed_contents_and_content_arrays():
    """Contents may be compressed and may be an array of streams."""
    doc = pm.page_doc([b"BT", b"ET"], compress=True)
    doc.objects[100]["Contents"] = [Ref(200, 0), Ref(201, 0), Ref(999, 0)]
    pdf = po.load(pm.write(doc))
    assert po.contents(pdf, po.pages(pdf)[0]) == b"BT\nET"
    assert po.contents(pdf, {"Contents": None}) == b""


def test_object_streams_and_xref_streams():
    """Objects packed in an object stream are found; an xref stream can be the trailer."""
    doc = pm.page_doc([pm.text((72, 700, "packed"))])
    packed = {num: doc.objects.pop(num) for num in (1, 2, 3, 100)}
    doc.objects[50] = pm.objstm(packed)
    doc.objects[51] = pm.StreamObj({"Type": Name("XRef"), "Root": Ref(1, 0), "Size": 300}, b"")
    raw = pm.write(doc).replace(b"trailer", b"%ailer")  # only the xref stream names the root
    pdf = po.load(raw)
    assert pdf.trailer["Root"] == Ref(1, 0)
    assert len(po.pages(pdf)) == 1


def test_a_broken_object_stream_is_skipped():
    """An object stream that does not decode or parse adds nothing."""
    doc = pm.page_doc([b"x"])
    doc.objects[50] = pm.StreamObj({"Type": Name("ObjStm"), "N": 2, "First": 4}, b"1 0 (")
    doc.objects[51] = pm.StreamObj({"Type": Name("ObjStm"), "Filter": Name("DCTDecode")}, b"")
    pdf = po.load(pm.write(doc))
    assert len(po.pages(pdf)) == 1


def test_a_later_definition_replaces_an_earlier_one():
    """Incremental updates: the last definition of an object number wins."""
    raw = pm.write(pm.page_doc([b"old"]))
    update = b"200 0 obj\n<< /Length 3 >>\nstream\nnew\nendstream\nendobj\n"
    pdf = po.load(raw + update)
    assert po.contents(pdf, po.pages(pdf)[0]) == b"new"


def test_stream_lengths_that_are_references_or_wrong():
    """A /Length reference is followed; a wrong length falls back to endstream."""
    doc = pm.page_doc([b"exact data"])
    doc.objects[200] = pm.StreamObj({}, b"exact data", length=Ref(60, 0))
    doc.objects[60] = 10
    pdf = po.load(pm.write(doc))
    assert po.contents(pdf, po.pages(pdf)[0]) == b"exact data"
    doc.objects[60] = 999
    pdf = po.load(pm.write(doc))
    assert po.contents(pdf, po.pages(pdf)[0]) == b"exact data"
    doc.objects[200] = pm.StreamObj({}, b"crlf", length=Ref(61, 0))
    raw = pm.write(doc).replace(b"crlf\nendstream", b"crlf\r\nendstream")
    pdf = po.load(raw)
    assert po.contents(pdf, po.pages(pdf)[0]) == b"crlf"
    raw = pm.write(doc).replace(b"crlf\nendstream", b"crlf\rendstream")
    assert po.contents(po.load(raw), po.pages(po.load(raw))[0]) == b"crlf"


def test_a_stream_without_endstream_runs_to_the_end_of_the_file():
    """A truncated file keeps the data it has."""
    raw = b"%PDF-1.4\n1 0 obj\n<< /Length 50 >>\nstream\r\nshort"
    pdf = po.load(raw)
    assert pdf.objects[1].raw == b"short"


def test_a_stream_glued_to_endstream_and_a_cut_trailer():
    """A wrong length with no line end before endstream, and a cut trailer, are tolerated."""
    raw = b"%PDF-1.4\n1 0 obj\n<< /Length 99 >>\nstream\ndataendstream\nendobj\n"
    raw += b"trailer\n<< /Root 1 0 R"
    pdf = po.load(raw)
    assert pdf.objects[1].raw == b"data"
    assert pdf.trailer == {}


def test_a_direct_object_wins_over_an_object_stream_copy():
    """When a number is defined directly and in an object stream, the direct one is kept."""
    doc = pm.page_doc([b"direct"])
    doc.objects[50] = pm.objstm({200: {"Fake": True}})
    pdf = po.load(pm.write(doc))
    assert po.contents(pdf, po.pages(pdf)[0]) == b"direct"


def test_without_a_root_every_page_object_is_used():
    """A file whose trailer is lost still yields its pages, by object number."""
    raw = pm.write(pm.page_doc([b"p1", b"p2"])).replace(b"/Root", b"/Lost")
    pdf = po.load(raw)
    pages = po.pages(pdf)
    assert [po.contents(pdf, page) for page in pages] == [b"p1", b"p2"]
    assert pages[0]["MediaBox"] == [0, 0, 612, 792]  # inherited through /Parent


def test_broken_objects_are_skipped():
    """An object that does not parse is skipped; the rest of the file still loads."""
    raw = pm.write(pm.page_doc([b"ok"]))
    pdf = po.load(b"%PDF-1.4\n9 0 obj\n(never closed\n" + raw[9:])
    assert len(po.pages(pdf)) == 1


def test_not_a_pdf():
    """Bytes without any object are rejected."""
    with pytest.raises(PdfError, match="no PDF objects"):
        po.load(b"<html>not a pdf</html>")


def test_resolve_follows_chains_and_stops_at_loops():
    """References resolve through chains; missing objects and loops give None."""
    doc = pm.page_doc([b"x"], extra={70: Ref(71, 0), 71: 5, 72: Ref(73, 0), 73: Ref(72, 0)})
    pdf = po.load(pm.write(doc))
    assert po.resolve(pdf, Ref(70, 0)) == 5
    assert po.resolve(pdf, Ref(999, 0)) is None
    assert po.resolve(pdf, Ref(72, 0)) is None
    assert po.get(pdf, {"A": Ref(71, 0)}, "A") == 5
    assert po.get(pdf, {}, "A", "default") == "default"
    assert po.get(pdf, "not a dict", "A") is None


def test_stream_data_applies_filter_chains_and_skips_images():
    """Filters apply in order with their parameters; image filters give None."""
    data = b"hello world"
    pdf = po.load(pm.write(pm.page_doc([b"x"])))
    parms = [None, {"Predictor": 1}]
    chain = Stream(
        {"Filter": [Name("ASCIIHexDecode"), Name("FlateDecode")], "DecodeParms": parms},
        zlib.compress(data).hex().encode(),
    )
    assert po.stream_data(pdf, chain) == data
    assert po.stream_data(pdf, Stream({"Filter": Name("DCTDecode")}, b"\xff\xd8")) is None
    assert po.stream_data(pdf, Stream({"Filter": Name("Crypt")}, b"same")) == b"same"
    a85 = Stream(
        {"Filter": Name("A85"), "DecodeParms": {"Predictor": 1}}, base64.a85encode(data) + b"~>"
    )
    assert po.stream_data(pdf, a85) == data
    assert po.stream_data(pdf, Stream({"Filter": Name("RL")}, b"\x01ab\x80")) == b"ab"
    lzw = Stream({"Filter": Name("LZW"), "DecodeParms": {"EarlyChange": 0}}, lzw_encode(data, 0))
    assert po.stream_data(pdf, lzw) == data
    assert po.stream_data(pdf, Stream({"Filter": Name("AHx")}, b"41>")) == b"A"
    assert po.stream_data(pdf, Stream({"Filter": Name("Fl")}, zlib.compress(data))) == data
    assert po.stream_data(pdf, "not a stream") is None


def test_streams_are_decrypted_before_filters():
    """When the document has a decrypter, stream data passes through it first."""
    pdf = po.load(pm.write(pm.page_doc([b"x"])))
    pdf = po.Document(pdf.objects, pdf.trailer, lambda num, gen, raw: raw[::-1])
    assert po.stream_data(pdf, Stream({}, b"cba", 7, 0)) == b"abc"
    xref = Stream({"Type": Name("XRef")}, b"plain", 8, 0)
    assert po.stream_data(pdf, xref) == b"plain"


def test_encrypted_documents_use_the_security_handler(monkeypatch):
    """load() asks pdfcrypt for a decrypter when the trailer has /Encrypt."""
    seen = {}

    def handler(encrypt, file_id):
        seen["args"] = (encrypt, file_id)
        return lambda num, gen, raw: raw

    monkeypatch.setattr(po.pdfcrypt, "handler", handler)
    doc = pm.page_doc([b"x"])
    doc.objects[40] = {"Filter": Name("Standard")}
    doc.trailer.update({"Encrypt": Ref(40, 0), "ID": [pm.Hex(b"\x01\x02"), pm.Hex(b"\x03")]})
    pdf = po.load(pm.write(doc))
    assert seen["args"] == ({"Filter": "Standard"}, b"\x01\x02")
    assert pdf.decrypt is not None
    doc.trailer["ID"] = "missing"
    po.load(pm.write(doc))
    assert seen["args"][1] == b""
