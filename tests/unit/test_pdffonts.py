"""Tests for PDF font decoding (npu_harness.pdffonts)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import pdffonts as pf
from npu_harness import pdfobjects as po
from npu_harness.pdfobjects import Name, Ref
from tests import pdfmake as pm


def font(attrs: dict, extra: dict | None = None):
    """Load ``attrs`` as font object 10 of a one-page document."""
    doc = pm.page_doc([b""], {"F1": attrs}, extra=extra)
    pdf = po.load(pm.write(doc))
    return pf.load_font(pdf, po.resolve(pdf, Ref(10, 0)))


def simple(**attrs) -> dict:
    """A Type1 font dictionary."""
    return {"Type": Name("Font"), "Subtype": Name("Type1"), **attrs}


def cmap(body: bytes) -> pm.StreamObj:
    """A ToUnicode or encoding CMap stream."""
    head = b"/CIDInit /ProcSet findresource begin\nbegincmap\n"
    return pm.StreamObj({}, head + body + b"\nendcmap\nend")


# ------------------------------------------------------------------ glyph names


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("A", "A"),
        ("seven", "7"),
        ("mu", "µ"),
        ("Omega", "Ω"),
        ("degree", "°"),
        ("plusminus", "±"),
        ("uni2264", "≤"),
        ("uni00410042", "AB"),
        ("u1F600", "\U0001f600"),
        ("f_i", "fi"),
        ("one.sc", "1"),
        ("aacute", "á"),
        ("Adieresis", "Ä"),
        ("ccedilla", "ç"),
        ("g17", None),
        ("cid1234", None),
        ("", None),
        ("uniZZZZ", None),
        ("xcaron", None),
    ],
)
def test_glyph_names(name, text):
    """Standard, uniXXXX, uXXXX, ligature and accented glyph names map to text."""
    assert pf.glyph_text(name) == text


# ------------------------------------------------------------------ simple fonts


def test_standard_encoding_and_helvetica_widths():
    """A standard font without /Encoding uses StandardEncoding and the Helvetica widths."""
    helvetica = font(simple(BaseFont=Name("Helvetica")))
    decoded = pf.decode(helvetica, b"It's A")
    assert decoded.text == "It’s A"
    assert decoded.count == 6
    assert decoded.spaces == 1
    assert decoded.advance == pytest.approx((278 + 278 + 222 + 500 + 278 + 667) / 1000)
    assert pf.decode(helvetica, b"\xae\xd0").text == "ﬁ—"


def test_courier_and_unknown_fonts_have_fixed_default_widths():
    """Courier is monospaced at 600; an unknown font without widths uses 500."""
    courier = font(simple(BaseFont=Name("Courier-Bold")))
    assert pf.decode(courier, b"ab").advance == pytest.approx(1.2)
    assert pf.decode(font(simple(BaseFont=Name("Mystery"))), b"ab").advance == pytest.approx(1.0)


def test_winansi_and_macroman_encodings():
    """WinAnsi and MacRoman map their high codes."""
    win = font(simple(BaseFont=Name("Arial"), Encoding=Name("WinAnsiEncoding")))
    assert pf.decode(win, b"\xb1\xb0\xb5\x80\x81").text == "±°µ€\u0081"
    mac = font(simple(BaseFont=Name("Arial"), Encoding=Name("MacRomanEncoding")))
    assert pf.decode(mac, b"\xa1").text == "°"


def test_differences_override_the_base_encoding():
    """/Differences names replace codes; an unknown glyph name falls back to the base encoding."""
    diffs = [32, Name("space"), 65, Name("Omega"), Name("mu"), Name("g17"), 7, Name("bullet")]
    encoding = {
        "Type": Name("Encoding"),
        "BaseEncoding": Name("WinAnsiEncoding"),
        "Differences": diffs,
    }
    differs = font(simple(BaseFont=Name("Custom"), Encoding=Ref(40, 0)), {40: encoding})
    assert pf.decode(differs, b" ABC\x07").text == " ΩµC•"


def test_codes_without_a_mapping_show_as_a_replacement_character_and_count():
    """A code with no character is shown as U+FFFD, never dropped, and counted."""
    decoded = pf.decode(font(simple(BaseFont=Name("Custom"))), b"a\x01b")
    assert (decoded.text, decoded.unknown) == ("a\ufffdb", 1)


@pytest.mark.parametrize(
    "base", ["Wingdings", "CXOYBI+Wingdings-Regular", "Webdings", "ABCDEF+Wingdings3"]
)
def test_dingbat_fonts_show_unmapped_glyphs_but_do_not_count_them(base):
    """Bullets and arrows from a dingbat font never carry values, so they raise no warning."""
    simple_font = font(simple(Subtype=Name("TrueType"), BaseFont=Name(base)))
    assert simple_font.dingbats
    decoded = pf.decode(simple_font, b"\x01")
    assert (decoded.text, decoded.unknown) == ("\ufffd", 0)
    composite = font(
        {
            "Type": Name("Font"),
            "Subtype": Name("Type0"),
            "BaseFont": Name(base),
            "Encoding": Name("Identity-H"),
            "DescendantFonts": [],
        }
    )
    decoded = pf.decode(composite, b"\x00\x01")
    assert (decoded.text, decoded.unknown) == ("\ufffd", 0)


def test_text_fonts_are_not_dingbats():
    """A text or math font is not a dingbat font, even when it is symbolic."""
    for base in ("Helvetica", "ABCDEF+CambriaMath", "Symbol", "ZapfDingbats"):
        assert not font(simple(BaseFont=Name(base))).dingbats, base


def test_symbol_font():
    """The Symbol font maps Latin letters to Greek and its high codes to math symbols."""
    symbol = font(simple(BaseFont=Name("Symbol")))
    assert pf.decode(symbol, b"mW\xb1\xb0\xa3").text == "μΩ±°≤"


def test_zapf_dingbats():
    """ZapfDingbats codes map to the dingbats block, with its exceptions."""
    dingbats = font(simple(BaseFont=Name("ZapfDingbats")))
    text = pf.decode(dingbats, b"!3lnu\xa8\xac\xb6\xd5\xf1 ").text
    assert text == "\u2701\u2713\u25cf\u25a0\u25c6\u2663\u2460\u2776\u2192\u27b1 "


def test_widths_firstchar_missingwidth_and_type3_matrix():
    """Widths start at FirstChar; MissingWidth covers the rest; Type3 widths use FontMatrix."""
    descriptor = {"Type": Name("FontDescriptor"), "MissingWidth": 250}
    attrs = simple(BaseFont=Name("X"), FirstChar=65, Widths=[600, 700], FontDescriptor=Ref(41, 0))
    sized = font(attrs, {41: descriptor})
    assert pf.decode(sized, b"ABC").advance == pytest.approx(1.55)
    type3 = font(
        {
            "Type": Name("Font"),
            "Subtype": Name("Type3"),
            "FontMatrix": [0.01, 0, 0, 0.01, 0, 0],
            "FirstChar": 65,
            "Widths": [50],
            "Encoding": {"Differences": [65, Name("A")]},
        }
    )
    decoded = pf.decode(type3, b"A")
    assert (decoded.text, decoded.advance) == ("A", pytest.approx(0.5))
    assert type3.size == pytest.approx(1.0)  # an average glyph of half an em: normal size
    pixels = font(
        {"Subtype": Name("Type3"), "FontMatrix": [0.001, 0, 0, 0.001, 0, 0], "Widths": [5000]}
    )
    assert pixels.size == pytest.approx(10.0)  # glyphs ten times larger than the matrix says
    blank = font({"Subtype": Name("Type3"), "FontMatrix": [0.001, 0, 0, 0.001, 0, 0]})
    assert blank.size == 1.0


def test_truetype_fonts_and_odd_differences():
    """A TrueType font without /Encoding uses WinAnsi, symbolic or not."""
    descriptor = {"Type": Name("FontDescriptor"), "Flags": 4}
    symbolic = font(
        {"Subtype": Name("TrueType"), "BaseFont": Name("Wingish"), "FontDescriptor": Ref(41, 0)},
        {41: descriptor},
    )
    assert pf.decode(symbolic, b"\x95A").text == "\u2022A"
    plain = font({"Subtype": Name("TrueType"), "BaseFont": Name("Verdana")})
    assert pf.decode(plain, b"\x80").text == "\u20ac"
    odd = font(simple(BaseFont=Name("X"), Encoding={"Differences": [65, b"junk", Name("B")]}))
    assert pf.decode(odd, b"A").text == "B"


def test_wide_tounicode_codes_on_a_simple_font_are_ignored():
    """A ToUnicode code above 255 cannot apply to a one-byte font."""
    to_unicode = cmap(b"1 beginbfchar\n<0141> <0042>\n<0041> <0043>\nendbfchar")
    loaded = font(simple(BaseFont=Name("X"), ToUnicode=Ref(42, 0)), {42: to_unicode})
    assert pf.decode(loaded, b"A").text == "C"


def test_broken_cid_width_arrays_stop_safely():
    """/W arrays with a stray number, a bad start or a bad width keep what is valid."""
    for items, expected in (([1, 2], {}), (["x", 1], {}), ([1, [500, "x"]], {1: 0.5})):
        assert pf._cid_widths(po.load(pm.write(pm.page_doc([b""]))), items) == expected


def test_tounicode_overrides_the_encoding_of_a_simple_font():
    """A ToUnicode map wins over the encoding, including multi-character results."""
    to_unicode = cmap(b"1 beginbfchar\n<41> <03A9>\n<42> <006600660069>\nendbfchar")
    mapped = font(simple(BaseFont=Name("Helvetica"), ToUnicode=Ref(42, 0)), {42: to_unicode})
    assert pf.decode(mapped, b"ABC").text == "ΩffiC"


# ------------------------------------------------------------------ composite fonts


def type0(encoding: object = None, **descendant) -> tuple[dict, dict]:
    """A Type0 font with one CIDFontType2 descendant (object 43) and ToUnicode 42."""
    child = {
        "Type": Name("Font"),
        "Subtype": Name("CIDFontType2"),
        "BaseFont": Name("ABC+Arial"),
        **descendant,
    }
    parent = {
        "Type": Name("Font"),
        "Subtype": Name("Type0"),
        "BaseFont": Name("ABC+Arial"),
        "Encoding": Name("Identity-H") if encoding is None else encoding,
        "DescendantFonts": [Ref(43, 0)],
        "ToUnicode": Ref(42, 0),
    }
    return parent, child


def test_identity_h_with_tounicode_ranges_and_cid_widths():
    """Two-byte codes, bfrange with increments and arrays, and /W widths in both forms."""
    attrs, child = type0(DW=1000, W=[3, [250, 300], 10, 12, 400])
    body = (
        b"1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n"
        b"2 beginbfrange\n<0003> <0004> <0041>\n<000A> <000C> [<0061> <0062> <00660069>]\n"
        b"endbfrange\n1 beginbfrange\n<00FF> <0101> <00FE>\nendbfrange"
    )
    loaded = font(attrs, {42: cmap(body), 43: child})
    decoded = pf.decode(loaded, bytes.fromhex("0003 0004 000A 000B 000C 0020 0100"))
    assert decoded.text == "ABabfi�ÿ"
    assert decoded.unknown == 1
    assert decoded.spaces == 0  # word spacing applies to one-byte code 32 only
    assert decoded.advance == pytest.approx(0.25 + 0.3 + 0.4 * 3 + 1.0 + 1.0)


def test_codespace_with_one_and_two_byte_codes():
    """Variable-length codespaces split the string by range; stray bytes become one-byte codes."""
    attrs, child = type0()
    body = (
        b"2 begincodespacerange\n<00> <7F>\n<8140> <9FFC>\nendcodespacerange\n"
        b"2 beginbfchar\n<41> <0041>\n<8140> <3000>\nendbfchar"
    )
    loaded = font(attrs, {42: cmap(body), 43: child})
    assert pf.decode(loaded, b"A\x81\x40A\xff").text == "A　A�"


def test_embedded_encoding_cmap_gives_cids_for_widths():
    """An embedded /Encoding CMap maps codes to CIDs, which select the widths."""
    encoding = cmap(
        b"1 begincodespacerange\n<00> <FF>\nendcodespacerange\n"
        b"1 begincidrange\n<41> <42> 100\nendcidrange\n1 begincidchar\n<43> 200\nendcidchar"
    )
    attrs, child = type0(encoding=Ref(44, 0), DW=500, W=[100, [800, 900], 200, [700]])
    loaded = font(attrs, {42: cmap(b""), 43: child, 44: encoding})
    decoded = pf.decode(loaded, b"ABC ")
    assert decoded.advance == pytest.approx(0.8 + 0.9 + 0.7 + 0.5)
    assert decoded.spaces == 1


@pytest.mark.parametrize(
    ("cmap_name", "data", "text"),
    [
        ("UniGB-UCS2-H", "4e2d6587", "中文"),
        ("90ms-RKSJ-H", "93fa967b", "日本"),
        ("GBK-EUC-H", "d6d0", "中"),
        ("Identity-H", "0041", "�"),
    ],
)
def test_predefined_cmaps_without_tounicode(cmap_name, data, text):
    """Without ToUnicode, UCS-2 and legacy CJK CMaps decode through their character sets."""
    attrs, child = type0(encoding=Name(cmap_name))
    del attrs["ToUnicode"]
    loaded = font(attrs, {43: child})
    assert pf.decode(loaded, bytes.fromhex(data)).text == text


def test_a_type0_font_without_descendants_still_decodes():
    """A broken composite font falls back to default widths."""
    attrs, _ = type0()
    attrs["DescendantFonts"] = []
    loaded = font(attrs, {42: cmap(b"1 beginbfchar\n<0041> <0041>\nendbfchar")})
    decoded = pf.decode(loaded, b"\x00\x41")
    assert (decoded.text, decoded.advance) == ("A", 1.0)


def test_missing_font_dictionary():
    """Something that is not a font dictionary gives a usable default font."""
    pdf = po.load(pm.write(pm.page_doc([b""])))
    fallback = pf.load_font(pdf, None)
    assert pf.decode(fallback, b"Hi").text == "Hi"


# ------------------------------------------------------------------ CMaps


def test_cmap_names_as_destinations_and_odd_entries():
    """A bfchar destination may be a glyph name; one-byte and broken entries are tolerated."""
    parsed = pf.parse_cmap(
        b"3 beginbfchar\n<01> /bullet\n<02> <41>\n<03> 5\nendbfchar\n"
        b"1 beginbfrange\n<10> <0F> <0041>\nendbfrange\n1 beginbfrange\n<20> <21> /x\nendbfrange"
    )
    assert parsed.text == {b"\x01": "•", b"\x02": "A"}


def test_cmap_ranges_are_capped():
    """A huge bfrange is cut to 65,536 codes instead of exhausting memory."""
    parsed = pf.parse_cmap(b"1 beginbfrange\n<000000> <FFFFFF> <0041>\nendbfrange")
    assert len(parsed.text) == 65536


def test_cmap_entries_of_the_wrong_type_are_skipped():
    """Non-string codes, non-text destinations and non-integer CIDs are ignored."""
    parsed = pf.parse_cmap(
        b"1 beginbfrange\n5 6 <0041>\n<01> <02> [<0041> 7]\nendbfrange\n"
        b"1 begincidrange\n5 6 7\nendcidrange\n1 begincodespacerange\n<00> 5\nendcodespacerange"
    )
    assert parsed.text == {b"\x01": "A"}
    assert (parsed.cids, parsed.ranges) == ({}, ())


def test_a_truncated_cmap_keeps_what_it_read():
    """A CMap cut off mid-entry keeps the earlier entries."""
    parsed = pf.parse_cmap(b"2 beginbfchar\n<41> <0042>\n<42> <00")
    assert parsed.text == {b"A": "B"}


@given(
    st.text(alphabet=st.characters(min_codepoint=32, max_codepoint=0xD7FF), min_size=1, max_size=4)
)
def test_utf16_destinations_round_trip(text):
    """Any text written as a UTF-16BE bfchar destination comes back."""
    dst = text.encode("utf-16-be").hex().encode()
    parsed = pf.parse_cmap(b"1 beginbfchar\n<01> <" + dst + b">\nendbfchar")
    assert parsed.text[b"\x01"] == text
