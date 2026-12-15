"""Tests for PDF text extraction and layout (npu_harness.pdftext)."""

from __future__ import annotations

import re

import pytest

from npu_harness import pdfobjects as po
from npu_harness import pdftext as pt
from npu_harness.pdfobjects import Name, PdfError, Ref
from tests import pdfmake as pm
from tests.conftest import FIXTURES

PDFS = FIXTURES / "pdf"


def run(*contents: bytes, fonts=None, extra=None, page_attrs=None) -> pt.Extraction:
    """Extract the text of a document with one page per content stream."""
    doc = pm.page_doc(list(contents), fonts, extra=extra, page_attrs=page_attrs)
    return pt.extract(pm.write(doc))


def lines(content: bytes, **kwargs) -> list[str]:
    """The lines of a one-page document."""
    return run(content, **kwargs).pages[0].split("\n")


def spans(content: bytes) -> list[pt.Span]:
    """The spans of a one-page document."""
    pdf = po.load(pm.write(pm.page_doc([content])))
    return pt.page_spans(pdf, po.pages(pdf)[0], {})[0]


# ------------------------------------------------------------------ layout


def test_lines_columns_and_paragraph_gaps():
    """Same-baseline text joins into one line, wide gaps keep columns, big gaps add a blank line."""
    content = (
        b"BT /F1 10 Tf 1 0 0 1 72 700 Tm (Parameter) Tj 1 0 0 1 300 700 Tm (Value) Tj "
        b"1 0 0 1 72 688 Tm (Supply) Tj 1 0 0 1 300 688 Tm (3.3 V) Tj "
        b"1 0 0 1 72 640 Tm (Notes) Tj ET"
    )
    found = lines(content)
    assert re.fullmatch(r"Parameter {2,}Value", found[0])
    assert re.fullmatch(r"Supply {2,}3\.3 V", found[1])
    assert found[2:] == ["", "Notes"]


def test_tj_kerning_and_word_gaps():
    """Small TJ adjustments are kerning; large ones are word gaps."""
    content = b"BT /F1 10 Tf 72 700 Td [(Hel) -20 (lo) -300 (World)] TJ ET"
    assert lines(content) == ["Hello World"]


def test_line_operators():
    """Td, TD, T*, TL and the two quote operators each start a new line."""
    content = (
        b"BT /F1 10 Tf 12 TL 72 700 Td (one) Tj T* (two) Tj (three) ' "
        b'2 0 (four) " 0 -12 TD (five) Tj ET'
    )
    assert lines(content) == ["one", "two", "three", "four", "five"]


def test_advances_use_widths_scaling_and_spacing():
    """A span ends where its glyph widths, Tz, Tc and Tw put it."""
    (span,) = spans(b"BT /F1 10 Tf 50 Tz 1 Tc 1 0 0 1 72 700 Tm (ab) Tj ET")
    assert span.x1 - span.x0 == pytest.approx((1.112 * 10 + 2) * 0.5)
    (span,) = spans(b"BT /F1 10 Tf 3 Tw 72 700 Td (a b) Tj ET")
    assert span.x1 - span.x0 == pytest.approx((0.556 + 0.278 + 0.556) * 10 + 3)


def test_transforms_and_graphics_state():
    """The cm operator scales text; q and Q restore the matrix and font size."""
    content = (
        b"q 2 0 0 2 0 0 cm BT /F1 10 Tf 36 350 Td (Big) Tj ET Q "
        b"BT /F1 10 Tf 72 600 Td (Small) Tj ET"
    )
    assert [(span.text, span.size, span.x0) for span in spans(content)] == [
        ("Big", 20.0, 72.0),
        ("Small", 10.0, 72.0),
    ]
    assert lines(content) == ["Big", "", "Small"]


def test_rotated_text_comes_after_the_page_body_in_angle_order():
    """Text at 90, 180 and 270 degrees is laid out in its own frame after the body."""
    content = (
        b"BT /F1 10 Tf 72 700 Td (Body) Tj ET "
        b"BT /F1 8 Tf 0 1 -1 0 560 400 Tm (Side note) Tj ET "
        b"BT /F1 8 Tf -1 0 0 -1 300 50 Tm (Upside) Tj ET "
        b"BT /F1 8 Tf 0 -1 1 0 20 400 Tm (Down) Tj ET"
    )
    assert lines(content) == ["Body", "Side note", "Upside", "Down"]


def test_page_rotation_makes_rotated_text_upright():
    """On a page with /Rotate 90, text drawn at 90 degrees reads as normal lines, top to bottom."""
    content = (
        b"BT /F1 10 Tf 0 1 -1 0 100 72 Tm (First) Tj 0 1 -1 0 112 72 Tm (Second) Tj ET "
        b"BT /F1 10 Tf 1 0 0 1 72 700 Tm (Sideways) Tj ET"
    )
    assert lines(content, page_attrs=[{"Rotate": 450}]) == ["First", "Second", "Sideways"]


def test_superscripts_and_subscripts_stay_on_their_line():
    """A raised or lowered smaller run joins the line it belongs to."""
    content = (
        b"BT /F1 10 Tf 72 700 Td (V) Tj /F1 7 Tf -3 Ts (DD) Tj 0 Ts /F1 10 Tf ( range) Tj "
        b"0 -30 Td (mm) Tj /F1 6 Tf 4 Ts (2) Tj ET"
    )
    assert lines(content) == ["VDD range", "", "mm2"]


def test_a_superscript_seen_first_does_not_split_its_line():
    """When a raised run sorts first, the line re-anchors on the larger text that joins it."""
    content = (
        b"BT /F1 12 Tf 1 0 0 1 56.8 716.9 Tm (V) Tj /F1 9.6 Tf 1 0 0 1 65.45 715.8 Tm (DD) Tj "
        b"/F1 12 Tf 1 0 0 1 79.3 716.9 Tm ( = 3.3 V, area 4 mm) Tj "
        b"/F1 9.6 Tf 1 0 0 1 175.4 721.4 Tm (2) Tj ET"
    )
    assert lines(content) == ["VDD = 3.3 V, area 4 mm2"]


def test_stacked_small_lines_next_to_large_text_stay_apart():
    """A large label beside two tightly stacked small lines does not merge them into one line."""
    content = (
        b"BT /F1 9 Tf 1 0 0 1 200 703 Tm (Label) Tj "
        b"/F1 4 Tf 1 0 0 1 72 705 Tm (UPPER LINE) Tj 1 0 0 1 72 700.5 Tm (LOWER LINE) Tj ET"
    )
    assert [line.split()[:2] for line in lines(content)] == [["UPPER", "LINE"], ["LOWER", "LINE"]]


def test_fake_bold_duplicates_are_dropped():
    """The same text drawn again a fraction of a point away is shown once."""
    content = b"BT /F1 10 Tf 1 0 0 1 72 700 Tm (Bold) Tj 1 0 0 1 72.3 700 Tm (Bold) Tj ET"
    assert lines(content) == ["Bold"]


def test_doubled_letters_drawn_one_by_one_are_kept():
    """Two narrow identical glyphs side by side are letters, not a fake-bold duplicate."""
    content = (
        b"BT /F1 10 Tf 1 0 0 1 72 700 Tm (a) Tj 1 0 0 1 77.56 700 Tm (l) Tj "
        b"1 0 0 1 79.78 700 Tm (l) Tj ET"
    )
    assert lines(content) == ["all"]


def test_ligatures_and_no_break_spaces_are_normalised():
    """Ligature glyphs become letters and a no-break space becomes a space."""
    encoding = {"Differences": [1, Name("fi"), Name("nbspace")]}
    fonts = {"F1": {**pm.HELVETICA, "Encoding": encoding}}
    assert lines(b"BT /F1 10 Tf 72 700 Td (\\001eld\\002x) Tj ET", fonts=fonts) == ["field x"]


def test_layout_of_nothing_is_empty():
    """No spans give an empty page."""
    assert pt.layout([]) == ""


# ------------------------------------------------------------------ content streams


def test_form_xobjects_images_missing_names_and_recursion():
    """Forms are drawn with their matrix and resources; images, unknown names and loops are safe."""
    form = pm.StreamObj(
        {"Subtype": Name("Form"), "Matrix": [1, 0, 0, 1, 72, 500], "Resources": Ref(3, 0)},
        b"BT /F1 10 Tf 0 0 Td (In form) Tj ET",
    )
    loop = pm.StreamObj({"Subtype": Name("Form")}, b"BT /F1 10 Tf 72 300 Td (loop) Tj ET /Loop Do")
    image = pm.StreamObj({"Subtype": Name("Image"), "Filter": Name("DCTDecode")}, b"\xff\xd8")
    extra = {
        3: {
            "Font": {"F1": Ref(10, 0)},
            "XObject": {"Fm1": Ref(60, 0), "Loop": Ref(61, 0), "Im1": Ref(62, 0)},
        },
        60: form,
        61: loop,
        62: image,
    }
    found = lines(b"/Fm1 Do /Im1 Do /Missing Do /Loop Do", extra=extra)
    assert found == ["In form", "", "loop"]


def test_inline_images_are_skipped():
    """Binary inline-image data never reaches the text."""
    content = (
        b"BT /F1 10 Tf 72 700 Td (before) Tj ET BI /W 2 /H 2 /BPC 8 /CS /G ID "
        b"\x00\xff) (EI) Tj\x01\x02 EI BT /F1 10 Tf 72 688 Td (after) Tj ET"
    )
    assert lines(content) == ["before", "after"]
    assert lines(b"BT /F1 10 Tf 72 700 Td (cut) Tj ET BI /W 2 ID \x00\x01") == ["cut"]


def test_damaged_content_keeps_the_text_before_the_damage():
    """An unterminated string ends the page's content but keeps what came before."""
    assert lines(b"BT /F1 10 Tf 72 700 Td (kept) Tj (broken") == ["kept"]


def test_operands_of_the_wrong_type_are_skipped():
    """A short matrix, a non-number or a non-string operand skips that operator only."""
    content = b"BT /F1 10 Tf 1 0 0 cm (a) Tz 5 Tj 72 700 Td ( ) Tj (fine) Tj ET"
    assert lines(content) == ["fine"]


def test_bad_operands_unknown_fonts_and_text_without_a_font():
    """Operators with bad operands are skipped; an unknown font name uses a default font."""
    content = (
        b"Q BT Td 72 700 Td /F1 10 Tf (ok) Tj ET "
        b"BT /Nope 10 Tf 72 688 Td (default) Tj ET BT /F1 0 Tf 72 676 Td (sizeless) Tj ET"
    )
    assert lines(content) == ["ok", "default"]
    assert lines(b"BT 72 700 Td (no font yet) Tj ET") == [""]


def test_font_cache_is_shared_between_pages():
    """Each font object is loaded once per document."""
    pdf = po.load(pm.write(pm.page_doc([pm.text((72, 700, "a")), pm.text((72, 700, "b"))])))
    cache: dict = {}
    for page in po.pages(pdf):
        pt.page_spans(pdf, page, cache)
    assert list(cache) == [("ref", 10)]


# ------------------------------------------------------------------ documents and warnings


def test_pages_without_text_and_unmapped_glyphs_are_reported():
    """A page with no text layer and fonts without Unicode mappings produce warnings."""
    cid = {
        "Type": Name("Font"),
        "Subtype": Name("Type0"),
        "BaseFont": Name("X"),
        "Encoding": Name("Identity-H"),
        "DescendantFonts": [],
    }
    found = run(
        b"0 0 m 100 100 l S",
        b"BT /F2 10 Tf 72 700 Td <00010002000300040005> Tj ET",
        b"0 0 m 1 1 l S",
        b"0 0 m 2 2 l S",
        fonts={"F1": pm.HELVETICA, "F2": cid},
    )
    assert found.pages[0] == ""
    assert "no text layer on pages 1, 3-4" in found.warnings[0]
    assert "5 of 5 glyphs on page 2 have no Unicode mapping" in found.warnings[1]
    single = run(b"0 0 m 1 1 l S", pm.text((72, 700, "x")))
    assert "no text layer on page 1:" in single.warnings[0]


def test_a_few_unmapped_glyphs_in_a_long_document_are_reported_by_page():
    """Pages with many unmapped glyphs are named even when the document average is low."""
    cid = {
        "Type": Name("Font"),
        "Subtype": Name("Type0"),
        "Encoding": Name("Identity-H"),
        "DescendantFonts": [],
    }
    plain = pm.text(*[(72, 700 - 12 * i, "x" * 80) for i in range(40)])
    found = run(
        plain,
        b"BT /F2 10 Tf 72 700 Td <" + b"0001" * 12 + b"> Tj ET",
        plain + b" BT /F2 10 Tf 72 100 Td <0001> Tj ET",
        fonts={"F1": pm.HELVETICA, "F2": cid},
    )
    assert found.warnings == (
        "12 of 12 glyphs on page 2 have no Unicode mapping (fonts without ToUnicode); "
        "they show as \ufffd: check those values against the rendered PDF",
    )


def test_a_page_that_fails_is_reported_and_skipped(monkeypatch):
    """An error on one page does not lose the other pages."""
    original = pt.page_spans

    def flaky(doc, page, cache):
        if page["Contents"] == Ref(200, 0):
            raise ValueError("bad page")
        return original(doc, page, cache)

    monkeypatch.setattr(pt, "page_spans", flaky)
    found = run(pm.text((72, 700, "one")), pm.text((72, 700, "two")))
    assert found.pages == ("", "two")
    assert found.warnings == ("page 1 could not be read (ValueError: bad page)",)


def test_page_ranges_text():
    """Page lists are written as ranges."""
    assert pt.page_ranges([1, 2, 3, 5, 7, 8]) == "1-3, 5, 7-8"


def test_not_a_pdf_and_password_protected_files_raise():
    """extract() passes the reader's errors on."""
    with pytest.raises(PdfError):
        pt.extract(b"plain text")
    with pytest.raises(PdfError, match="password"):
        pt.extract((PDFS / "needs-password.pdf").read_bytes())


# ------------------------------------------------------------------ real producers


def test_reportlab_datasheet():
    """A reportlab file: standard fonts, a table, Symbol glyphs, a subscript, rotated text."""
    found = pt.extract((PDFS / "reportlab-datasheet.pdf").read_bytes())
    first = found.pages[0]
    assert re.search(r"Supply current {2,}13 {2,}18 {2,}mA", first)
    assert re.search(r"Parameter {2,}Min {2,}Typ {2,}Max {2,}Unit", first)
    assert "±1 °C" in first
    assert "Sleep current 5 μA" in first
    assert "● Low power ✓" in first
    assert "VDD range" in first
    assert first.endswith("Rev 1.2 preliminary")
    assert found.pages[1] == "Page two: register 0x24 = 0xA5"
    assert found.warnings == ()


def test_libreoffice_brief():
    """A LibreOffice file: embedded subset fonts with ToUnicode, symbols, CJK, a table."""
    text = pt.extract((PDFS / "libreoffice-brief.pdf").read_bytes()).pages[0]
    for expected in (
        "Field of view 55° × 35°, accuracy ±1.5 °C",
        "current 20 µA, resistance 10 kΩ.",
        "VDD = 3.3 V, area 4 mm2. Efficiency is fine.",
        "Δλ ≤ 2 nm, 中文 text.",
    ):
        assert expected in text
    assert re.search(r"Frame rate +0\.5 +4 +64 +Hz", text)


@pytest.mark.parametrize("name", ["rc4-40", "aes-128", "aes-256"])
def test_encrypted_files(name):
    """Encrypted files that open without a password extract like any other."""
    found = pt.extract((PDFS / f"{name}.pdf").read_bytes())
    assert found.pages == ("Encrypted datasheet: NETD 50 mK at 25 C\nSupply current 13 mA",)
