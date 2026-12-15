"""Turn the strings a PDF page shows into Unicode text, with glyph widths.

A content stream shows byte strings in a font; what those bytes mean depends
on the font: a one-byte encoding (StandardEncoding, WinAnsi, MacRoman, Symbol,
with /Differences glyph names) for simple fonts, or a CMap for composite
(Type0) fonts, and above all on the font's /ToUnicode CMap when it has one.
The widths tell :mod:`npu_harness.pdftext` where each string ends, so it can
tell a word gap from a column gap.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from npu_harness import pdfobjects as po
from npu_harness.pdfobjects import Keyword, Name, PdfError, Stream

_RANGE_CAP = 65536


@dataclass(frozen=True)
class CMap:
    """What a CMap stream defines: codespace ranges, code->text and code->CID maps."""

    ranges: tuple[tuple[bytes, bytes], ...] = ()
    text: dict[bytes, str] = field(default_factory=dict)
    cids: dict[bytes, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Decoded:
    """One shown string, decoded.

    Attributes:
        text: The Unicode text (unmapped glyphs are dropped or U+FFFD).
        advance: Sum of glyph widths in text-space units (1 = the font size).
        count: Number of glyphs (character spacing applies to each).
        spaces: Number of one-byte code-32 glyphs (word spacing applies to each).
        unknown: Number of glyphs with no Unicode mapping.
    """

    text: str
    advance: float
    count: int
    spaces: int
    unknown: int


@dataclass(frozen=True)
class Font:
    """A font ready to decode strings.

    Simple fonts use the 256-entry ``table`` and ``advances``; composite fonts
    split strings by ``ranges`` and use ``to_unicode``, ``cids`` and ``widths``,
    or a Python ``codec`` for a predefined CJK CMap without ToUnicode.
    ``dingbats`` marks a picture font (Wingdings, Webdings) whose unmapped
    glyphs are bullets and arrows, so they are not counted as unknown.
    """

    name: str = ""
    composite: bool = False
    table: tuple[str, ...] = ()
    advances: tuple[float, ...] = ()
    ranges: tuple[tuple[bytes, bytes], ...] = ()
    to_unicode: Mapping[bytes, str] = field(default_factory=dict)
    cids: Mapping[bytes, int] = field(default_factory=dict)
    widths: Mapping[int, float] = field(default_factory=dict)
    default_width: float = 1.0
    codec: str | None = None
    size: float = 1.0
    dingbats: bool = False


# ------------------------------------------------------------------ glyph names

_ACCENTS = {
    "acute": "́",
    "grave": "̀",
    "circumflex": "̂",
    "tilde": "̃",
    "dieresis": "̈",
    "ring": "̊",
    "cedilla": "̧",
    "caron": "̌",
    "macron": "̄",
    "breve": "̆",
    "dotaccent": "̇",
    "ogonek": "̨",
    "hungarumlaut": "̋",
}
_DIGITS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
_GREEK = (
    "alpha",
    "beta",
    "gamma",
    "delta",
    "epsilon",
    "zeta",
    "eta",
    "theta",
    "iota",
    "kappa",
    "lambda",
    "mu",
    "nu",
    "xi",
    "omicron",
    "pi",
    "rho",
    "sigma",
    "tau",
    "upsilon",
    "phi",
    "chi",
    "psi",
    "omega",
)
_NAMED = {
    "space": " ", "exclam": "!", "quotedbl": '"', "numbersign": "#", "dollar": "$",
    "percent": "%", "ampersand": "&", "quotesingle": "'", "quoteright": "’",
    "parenleft": "(", "parenright": ")", "asterisk": "*", "plus": "+", "comma": ",",
    "hyphen": "-", "period": ".", "slash": "/", "colon": ":", "semicolon": ";", "less": "<",
    "equal": "=", "greater": ">", "question": "?", "at": "@", "bracketleft": "[",
    "backslash": "\\", "bracketright": "]", "asciicircum": "^", "underscore": "_",
    "grave": "`", "quoteleft": "‘", "braceleft": "{", "bar": "|", "braceright": "}",
    "asciitilde": "~", "exclamdown": "¡", "cent": "¢", "sterling": "£",
    "currency": "¤", "yen": "¥", "brokenbar": "¦", "section": "§",
    "dieresis": "¨", "copyright": "©", "ordfeminine": "ª",
    "guillemotleft": "«", "logicalnot": "¬", "registered": "®",
    "macron": "¯", "degree": "°", "plusminus": "±", "twosuperior": "²",
    "threesuperior": "³", "acute": "´", "mu": "µ", "micro": "µ",
    "paragraph": "¶", "periodcentered": "·", "middot": "·", "cedilla": "¸",
    "onesuperior": "¹", "ordmasculine": "º", "guillemotright": "»",
    "onequarter": "¼", "onehalf": "½", "threequarters": "¾",
    "questiondown": "¿", "multiply": "×", "divide": "÷", "AE": "Æ",
    "ae": "æ", "Oslash": "Ø", "oslash": "ø", "germandbls": "ß",
    "Eth": "Ð", "eth": "ð", "Thorn": "Þ", "thorn": "þ", "OE": "Œ",
    "oe": "œ", "Lslash": "Ł", "lslash": "ł", "dotlessi": "ı",
    "bullet": "•", "endash": "–", "emdash": "—", "quotedblleft": "“",
    "quotedblright": "”", "quotesinglbase": "‚", "quotedblbase": "„",
    "guilsinglleft": "‹", "guilsinglright": "›", "ellipsis": "…",
    "dagger": "†", "daggerdbl": "‡", "perthousand": "‰", "trademark": "™",
    "fraction": "⁄", "florin": "ƒ", "Euro": "€", "euro": "€",
    "circumflex": "ˆ", "tilde": "˜", "ring": "˚", "caron": "ˇ",
    "breve": "˘", "dotaccent": "˙", "hungarumlaut": "˝", "ogonek": "˛",
    "fi": "ﬁ", "fl": "ﬂ", "ff": "ﬀ", "ffi": "ﬃ", "ffl": "ﬄ",
    "minus": "−", "lessequal": "≤", "greaterequal": "≥", "notequal": "≠",
    "approxequal": "≈", "equivalence": "≡", "infinity": "∞",
    "partialdiff": "∂", "summation": "∑", "product": "∏", "radical": "√",
    "integral": "∫", "proportional": "∝", "Ohm": "Ω", "arrowright": "→",
    "arrowleft": "←", "arrowup": "↑", "arrowdown": "↓", "arrowboth": "↔",
    "nbspace": " ", "nonbreakingspace": " ", "sfthyphen": "­",
    "theta1": "ϑ", "phi1": "ϕ", "omega1": "ϖ", "sigma1": "ς",
}  # fmt: skip


def _glyph_table() -> dict[str, str]:
    """Build the glyph-name table: named glyphs, digits and Greek letters."""
    table = dict(_NAMED)
    table.update({name: str(index) for index, name in enumerate(_DIGITS)})
    for name in _GREEK:
        letter = "LAMDA" if name == "lambda" else name.upper()
        table.setdefault(name, unicodedata.lookup(f"GREEK SMALL LETTER {letter}"))
        table[name.capitalize()] = unicodedata.lookup(f"GREEK CAPITAL LETTER {letter}")
    return table


_GLYPHS = _glyph_table()
_UNI = re.compile(r"uni((?:[0-9A-Fa-f]{4})+)")
_U = re.compile(r"u([0-9A-Fa-f]{4,6})")


def glyph_text(name: str) -> str | None:
    """Return the text a glyph name stands for (Adobe Glyph List conventions).

    Args:
        name: A glyph name such as ``mu``, ``uni2264``, ``f_i`` or ``one.sc``.

    Returns:
        The text, or None for names that carry no meaning (``g17``, ``cid42``).
    """
    base = name.split(".", 1)[0]
    if not base:
        return None
    if "_" in base:
        parts = [glyph_text(part) for part in base.split("_")]
        return "".join(parts) if all(parts) else None
    if len(base) == 1 and base.isascii() and base.isalpha():
        return base
    if base in _GLYPHS:
        return _GLYPHS[base]
    match = _UNI.fullmatch(base) or _U.fullmatch(base)
    if match:
        digits = match.group(1)
        size = 4 if match.re is _UNI else len(digits)
        return "".join(chr(int(digits[i : i + size], 16)) for i in range(0, len(digits), size))
    for accent, mark in _ACCENTS.items():
        if base.endswith(accent) and len(base) == len(accent) + 1:
            composed = unicodedata.normalize("NFC", base[0] + mark)
            return composed if len(composed) == 1 else None
    return None


# ------------------------------------------------------------------ one-byte encodings


def _charset(codec: str) -> tuple[str, ...]:
    """A 256-entry table from a Python codec; controls are blank, gaps are Latin-1."""
    table = []
    for code in range(256):
        try:
            char = bytes([code]).decode(codec)
        except UnicodeDecodeError:
            char = chr(code)
        table.append("" if code < 32 or code == 127 else char)
    return tuple(table)


def _standard() -> tuple[str, ...]:
    """Adobe StandardEncoding."""
    table = ["" if code < 32 or code > 126 else chr(code) for code in range(256)]
    table[0x27], table[0x60] = "’", "‘"
    high = (
        "a1¡ a2¢ a3£ a4⁄ a5¥ a6ƒ a7§ a8¤ a9' aa“ "
        "ab« ac‹ ad› aeﬁ afﬂ b1– b2† b3‡ b4· "
        "b6¶ b7• b8‚ b9„ ba” bb» bc… bd‰ bf¿ "
        "c1` c2´ c3ˆ c4˜ c5¯ c6˘ c7˙ c8¨ ca˚ "
        "cb¸ cd˝ ce˛ cfˇ d0— e1Æ e3ª e8Ł e9Ø "
        "eaŒ ebº f1æ f5ı f8ł f9ø faœ fbß"
    )
    for entry in high.split():
        table[int(entry[:2], 16)] = entry[2:]
    return tuple(table)


def _symbol() -> tuple[str, ...]:
    """The Symbol font's built-in encoding (Greek letters and math signs)."""
    table = ["" if code < 32 or code > 126 else chr(code) for code in range(256)]
    upper = "ΑΒΧΔΕΦΓΗΙϑΚΛΜ"
    upper += "ΝΟΠΘΡΣΤΥςΩΞΨΖ"
    lower = "αβχδεφγηιϕκλμ"
    lower += "νοπθρστυϖωξψζ"
    for index in range(26):
        table[0x41 + index], table[0x61 + index] = upper[index], lower[index]
    signs = (
        "22∀ 24∃ 27∋ 2a∗ 2d− 40≅ 5c∴ 5e⊥ 7e∼ "
        "a0€ a1ϒ a2′ a3≤ a4⁄ a5∞ a6ƒ a7♣ a8♦ "
        "a9♥ aa♠ ab↔ ac← ad↑ ae→ af↓ b0° b1± "
        "b2″ b3≥ b4× b5∝ b6∂ b7• b8÷ b9≠ ba≡ "
        "bb≈ bc… c0ℵ c4⊗ c5⊕ c6∅ c7∩ c8∪ c9⊃ "
        "ca⊇ cb⊄ cc⊂ cd⊆ ce∈ cf∉ d0∠ d1∇ d2® "
        "d3© d4™ d5∏ d6√ d7⋅ d8¬ d9∧ da∨ db⇔ "
        "dc⇐ dd⇑ de⇒ df⇓ e0◊ e1〈 e5∑ f1〉 f2∫"
    )
    for entry in signs.split():
        table[int(entry[:2], 16)] = entry[2:]
    return tuple(table)


def _dingbats() -> tuple[str, ...]:
    """The ZapfDingbats font's built-in encoding (Unicode dingbats block)."""
    table = [""] * 256
    table[0x20] = " "
    for code in range(0x21, 0x7F):
        table[code] = chr(0x2700 + code - 0x20)
    blocks = ((0xA1, 0xA7, 0x2761), (0xAC, 0xB5, 0x2460), (0xB6, 0xD4, 0x2776))
    for first, last, start in blocks + ((0xD8, 0xEF, 0x2798), (0xF1, 0xFE, 0x27B1)):
        for code in range(first, last + 1):
            table[code] = chr(start + code - first)
    exceptions = (
        "25\u260e 2a\u261b 2b\u261e 48\u2605 6c\u25cf 6e\u25a0 73\u25b2 74\u25bc "
        "75\u25c6 77\u25d7 a8\u2663 a9\u2666 aa\u2665 ab\u2660 d5\u2192 d6\u2194 d7\u2195"
    )
    for entry in exceptions.split():
        table[int(entry[:2], 16)] = entry[2:]
    return tuple(table)


_ENCODINGS = {
    "StandardEncoding": _standard(),
    "WinAnsiEncoding": _charset("cp1252"),
    "MacRomanEncoding": _charset("mac_roman"),
    "Symbol": _symbol(),
    "ZapfDingbats": _dingbats(),
}

# Helvetica widths (thousandths) for codes 32-126 under StandardEncoding.
_HELVETICA_WIDTHS = (
    278,
    278,
    355,
    556,
    556,
    889,
    667,
    222,
    333,
    333,
    389,
    584,
    278,
    333,
    278,
    278,
    556,
    556,
    556,
    556,
    556,
    556,
    556,
    556,
    556,
    556,
    278,
    278,
    584,
    584,
    584,
    556,
    1015,
    667,
    667,
    722,
    722,
    667,
    611,
    778,
    722,
    278,
    500,
    667,
    556,
    833,
    722,
    778,
    667,
    778,
    722,
    667,
    611,
    722,
    667,
    944,
    667,
    667,
    611,
    278,
    278,
    278,
    469,
    556,
    222,
    556,
    556,
    500,
    556,
    556,
    278,
    556,
    556,
    222,
    222,
    500,
    222,
    833,
    556,
    556,
    556,
    556,
    333,
    500,
    278,
    556,
    500,
    722,
    500,
    500,
    500,
    334,
    260,
    334,
    584,
)
_HELVETICA = dict(enumerate(_HELVETICA_WIDTHS, start=32))


def _standard_width(name: str, code: int) -> float:
    """Width of a glyph in a font that gives no width for it."""
    if "Courier" in name:
        return 0.6
    if any(family in name for family in ("Helvetica", "Arial", "Times", "Symbol")):
        return _HELVETICA.get(code, 556) / 1000
    return 0.5


# ------------------------------------------------------------------ CMaps


def _dst_text(dst: Any) -> str | None:
    """The text of a bfchar or bfrange destination (UTF-16BE bytes or a glyph name)."""
    if isinstance(dst, Name):
        return glyph_text(dst)
    if not isinstance(dst, bytes):
        return None
    if len(dst) == 1:
        return chr(dst[0])
    return dst.decode("utf-16-be", "replace")


def _bfrange(lo: Any, hi: Any, dst: Any, text: dict[bytes, str]) -> None:
    """Add one bfrange entry to ``text``."""
    if not (isinstance(lo, bytes) and isinstance(hi, bytes)):
        return
    first, last = int.from_bytes(lo, "big"), int.from_bytes(hi, "big")
    count = max(0, min(last - first + 1, _RANGE_CAP))
    size = len(lo)
    if isinstance(dst, list):
        for offset, item in enumerate(dst[:count]):
            value = _dst_text(item)
            if value is not None:
                text[(first + offset).to_bytes(size, "big")] = value
        return
    if not isinstance(dst, bytes):
        return
    base = int.from_bytes(dst, "big")
    for offset in range(count):
        value = base + offset
        raw = value.to_bytes(max(len(dst), (value.bit_length() + 7) // 8), "big")
        text[(first + offset).to_bytes(size, "big")] = _dst_text(raw)


def _cidrange(lo: Any, hi: Any, cid: Any, cids: dict[bytes, int]) -> None:
    """Add one cidrange (or cidchar, with lo == hi) entry to ``cids``."""
    if isinstance(lo, bytes) and isinstance(hi, bytes) and isinstance(cid, int):
        first, last = int.from_bytes(lo, "big"), int.from_bytes(hi, "big")
        for offset in range(max(0, min(last - first + 1, _RANGE_CAP))):
            cids[(first + offset).to_bytes(len(lo), "big")] = cid + offset


def _finish(word: str, tokens: list[Any], ranges: list, text: dict, cids: dict) -> None:
    """Apply the entries collected before an ``end...`` keyword."""
    pairs = list(zip(tokens[0::2], tokens[1::2], strict=False))
    triples = list(zip(tokens[0::3], tokens[1::3], tokens[2::3], strict=False))
    if word == "endcodespacerange":
        ranges.extend(
            (lo, hi) for lo, hi in pairs if isinstance(lo, bytes) and isinstance(hi, bytes)
        )
    elif word == "endbfchar":
        for src, dst in pairs:
            value = _dst_text(dst)
            if isinstance(src, bytes) and value is not None:
                text[src] = value
    elif word == "endbfrange":
        for lo, hi, dst in triples:
            _bfrange(lo, hi, dst, text)
    elif word == "endcidrange":
        for lo, hi, cid in triples:
            _cidrange(lo, hi, cid, cids)
    elif word == "endcidchar":
        for src, cid in pairs:
            _cidrange(src, src, cid, cids)


def parse_cmap(data: bytes) -> CMap:
    """Read a CMap stream (ToUnicode or an embedded encoding CMap).

    Args:
        data: The decoded stream.

    Returns:
        Its codespace ranges, code-to-text map and code-to-CID map. A
        damaged CMap keeps what was read before the damage.
    """
    ranges: list[tuple[bytes, bytes]] = []
    text: dict[bytes, str] = {}
    cids: dict[bytes, int] = {}
    tokens: list[Any] = []
    section, pos = "", 0
    try:
        while True:
            value, pos = po.parse(data, pos)
            if not isinstance(value, Keyword):
                tokens.append(value)
                continue
            if value.startswith("begin"):
                section = value[5:]
            elif value.startswith("end"):
                _finish(value, tokens, ranges, text, cids)
                section = ""
            tokens = []
    except PdfError:
        if section:  # cut off inside a section: keep its complete entries
            _finish("end" + section, tokens, ranges, text, cids)
        return CMap(tuple(ranges), text, cids)


# ------------------------------------------------------------------ fonts


def _cmap_of(doc: po.Document, value: Any) -> CMap:
    """Parse a CMap stream, or return an empty CMap for anything else."""
    data = po.stream_data(doc, value) if isinstance(value, Stream) else None
    return parse_cmap(data) if data else CMap()


def _differences(doc: po.Document, table: list[str], diffs: Any) -> None:
    """Apply a /Differences array to a 256-entry table."""
    code = 0
    for item in diffs if isinstance(diffs, list) else []:
        item = po.resolve(doc, item)
        if isinstance(item, int):
            code = item
        elif isinstance(item, Name):
            text = glyph_text(item)
            if text and 0 <= code < 256:
                table[code] = text
            code += 1


def _base_table(doc: po.Document, attrs: dict[str, Any], name: str, encoding: Any) -> list[str]:
    """Choose the base one-byte encoding of a simple font."""
    base = encoding if isinstance(encoding, Name) else po.get(doc, encoding, "BaseEncoding")
    if base in _ENCODINGS:
        return list(_ENCODINGS[base])
    if "Symbol" in name:
        return list(_ENCODINGS["Symbol"])
    if "Dingbats" in name:
        return list(_ENCODINGS["ZapfDingbats"])
    if attrs.get("Subtype") == "TrueType":  # what viewers assume, symbolic flag or not
        return list(_ENCODINGS["WinAnsiEncoding"])
    return list(_ENCODINGS["StandardEncoding"])


def _advances(
    doc: po.Document, attrs: dict[str, Any], name: str, scale: float
) -> tuple[float, ...]:
    """Width of each of the 256 codes of a simple font, in text-space units."""
    first = po.get(doc, attrs, "FirstChar") or 0
    widths = po.get(doc, attrs, "Widths") or []
    missing = po.get(doc, po.get(doc, attrs, "FontDescriptor"), "MissingWidth")
    advances = []
    for code in range(256):
        index = code - first
        width = po.resolve(doc, widths[index]) if 0 <= index < len(widths) else None
        if isinstance(width, int | float):
            advances.append(width * scale)
        elif isinstance(missing, int | float) and missing > 0:
            advances.append(missing * scale)
        else:
            advances.append(_standard_width(name, code))
    return tuple(advances)


def _simple(doc: po.Document, attrs: dict[str, Any], name: str, to_unicode: CMap) -> Font:
    """Load a simple (one-byte) font: Type1, TrueType, Type3, MMType1."""
    encoding = po.get(doc, attrs, "Encoding")
    table = _base_table(doc, attrs, name, encoding)
    if isinstance(encoding, dict):
        _differences(doc, table, po.get(doc, encoding, "Differences"))
    for key, text in to_unicode.text.items():
        code = int.from_bytes(key, "big")
        if code < 256:
            table[code] = text
    scale, size = 0.001, 1.0
    matrix = po.get(doc, attrs, "FontMatrix")
    if attrs.get("Subtype") == "Type3" and isinstance(matrix, list) and len(matrix) >= 4:
        scale = abs(matrix[0])
        size = _type3_size(doc, attrs, scale)
    return Font(name, False, tuple(table), _advances(doc, attrs, name, scale), size=size)


def _type3_size(doc: po.Document, attrs: dict[str, Any], scale: float) -> float:
    """Estimate how large a Type3 font's glyphs are, relative to the font size.

    Type3 glyph units are arbitrary (bitmap fonts from TeX use pixels), so the
    font matrix alone does not say how tall the text is. An average glyph is
    about half an em wide, so the mean width gives the scale.
    """
    widths = [po.resolve(doc, item) for item in po.get(doc, attrs, "Widths") or []]
    sizes = [width * scale for width in widths if isinstance(width, int | float) and width > 0]
    if not sizes:
        return 1.0
    return min(max(sum(sizes) / len(sizes) / 0.5, 0.05), 20.0)


def _cid_widths(doc: po.Document, items: Any) -> dict[int, float]:
    """Read a CIDFont /W array (``c [w ...]`` and ``c1 c2 w`` forms)."""
    widths: dict[int, float] = {}
    items = [po.resolve(doc, item) for item in items] if isinstance(items, list) else []
    index = 0
    while index + 1 < len(items) and isinstance(items[index], int):
        first, second = items[index], items[index + 1]
        if isinstance(second, list):
            for offset, width in enumerate(po.resolve(doc, item) for item in second):
                if isinstance(width, int | float):
                    widths[first + offset] = width * 0.001
            index += 2
        elif index + 2 < len(items) and isinstance(items[index + 2], int | float):
            for cid in range(first, min(second, first + _RANGE_CAP) + 1):
                widths[cid] = items[index + 2] * 0.001
            index += 3
        else:
            break
    return widths


_CODECS = (
    ("UCS2", "utf-16-be"),
    ("UTF16", "utf-16-be"),
    ("RKSJ", "cp932"),
    ("GBK", "gbk"),
    ("GB", "gb2312"),
    ("HKscs", "big5hkscs"),
    ("B5", "big5"),
    ("ETen", "big5"),
    ("KSC", "cp949"),
    ("UHC", "cp949"),
    ("EUC", "euc_jp"),
)


def _codec(cmap_name: str) -> str | None:
    """The Python codec for a predefined CJK CMap name, if any."""
    return next((codec for key, codec in _CODECS if key in cmap_name), None)


def _composite(doc: po.Document, attrs: dict[str, Any], name: str, to_unicode: CMap) -> Font:
    """Load a composite (Type0) font."""
    encoding = po.get(doc, attrs, "Encoding")
    embedded = _cmap_of(doc, encoding)
    descendants = po.get(doc, attrs, "DescendantFonts")
    child = po.resolve(doc, descendants[0]) if isinstance(descendants, list) and descendants else {}
    default = po.get(doc, child, "DW", 1000)
    ranges = embedded.ranges or to_unicode.ranges or ((b"\x00\x00", b"\xff\xff"),)
    codec = None if to_unicode.text else _codec(encoding if isinstance(encoding, Name) else "")
    return Font(
        name=name,
        composite=True,
        ranges=tuple(sorted(ranges, key=lambda pair: len(pair[0]))),
        to_unicode=to_unicode.text,
        cids=embedded.cids,
        widths=_cid_widths(doc, po.get(doc, child, "W")),
        default_width=(default if isinstance(default, int | float) else 1000) * 0.001,
        codec=codec,
    )


_DEFAULT = Font("", False, _ENCODINGS["StandardEncoding"], (0.5,) * 256)


def load_font(doc: po.Document, attrs: Any) -> Font:
    """Load a font dictionary.

    Args:
        doc: The document.
        attrs: The font dictionary (anything else gives a default Latin font).

    Returns:
        The font.
    """
    if not isinstance(attrs, dict):
        return _DEFAULT
    name = str(po.get(doc, attrs, "BaseFont") or "")
    to_unicode = _cmap_of(doc, po.get(doc, attrs, "ToUnicode"))
    if attrs.get("Subtype") == "Type0":
        loaded = _composite(doc, attrs, name, to_unicode)
    else:
        loaded = _simple(doc, attrs, name, to_unicode)
    return replace(loaded, dingbats=_is_dingbats(name))


def _is_dingbats(name: str) -> bool:
    """Whether a BaseFont (subset prefix and style ignored) is a Wingdings or Webdings face."""
    family = name.rpartition("+")[2].lower()
    return family.startswith(("wingdings", "webdings"))


def _in_range(lo: bytes, chunk: bytes, hi: bytes) -> bool:
    """Whether every byte of ``chunk`` lies between the bytes of ``lo`` and ``hi``."""
    return len(chunk) == len(lo) and all(a <= b <= c for a, b, c in zip(lo, chunk, hi, strict=True))


def _codes(font: Font, data: bytes) -> list[bytes]:
    """Split a composite font's string into codes by its codespace ranges."""
    sizes = {len(lo) for lo, _ in font.ranges}
    if len(sizes) == 1:
        size = sizes.pop()
        return [data[i : i + size] for i in range(0, len(data), size)]
    codes, pos = [], 0
    while pos < len(data):
        code = next(
            (
                data[pos : pos + len(lo)]
                for lo, hi in font.ranges
                if _in_range(lo, data[pos : pos + len(lo)], hi)
            ),
            data[pos : pos + 1],
        )
        codes.append(code)
        pos += len(code)
    return codes


def decode(font: Font, data: bytes) -> Decoded:
    """Decode one shown string.

    Args:
        font: From :func:`load_font`.
        data: The string operand of Tj, TJ, ' or ".

    Returns:
        Its text, width sum and glyph counts.
    """
    counted = not font.dingbats
    if not font.composite:
        parts = [font.table[code] or "\ufffd" for code in data]
        advance = sum(font.advances[code] for code in data)
        missing = sum(not font.table[code] for code in data)
        return Decoded("".join(parts), advance, len(data), data.count(32), missing * counted)
    if font.codec:
        text = data.decode(font.codec, "replace")
        spaces = 0 if font.codec == "utf-16-be" else text.count(" ")
        advance = len(text) * font.default_width
        return Decoded(text, advance, len(text), spaces, text.count("\ufffd") * counted)
    parts, advance, spaces, unknown = [], 0.0, 0, 0
    codes = _codes(font, data)
    for code in codes:
        text = font.to_unicode.get(code)
        if text is None:
            text, unknown = "�", unknown + 1
        parts.append(text)
        cid = font.cids.get(code, int.from_bytes(code, "big"))
        advance += font.widths.get(cid, font.default_width)
        spaces += code == b" "
    return Decoded("".join(parts), advance, len(codes), spaces, unknown * counted)
