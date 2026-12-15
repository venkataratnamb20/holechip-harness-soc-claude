"""Extract the text of a PDF page by page, keeping lines and table columns.

This is the built-in engine behind ``npu-source text``: it needs only the
standard library, so it works where poppler or pypdf cannot be installed. It
runs each page's content stream (text operators, the graphics-state stack,
form XObjects), places every shown string on the page with its font widths,
then groups strings into lines and lines into the page:

* strings on one baseline (superscripts and subscripts included) form a line;
* a gap of about a quarter em becomes a space, a gap wider than an em becomes
  two or more spaces, so table columns stay apart;
* a large vertical gap becomes a blank line;
* text rotated by 90, 180 or 270 degrees (margin notes, axis labels) follows
  the page body; a page's /Rotate is applied first, so landscape pages read
  normally;
* fake-bold duplicates are dropped and ligatures become letters.

Pages without a text layer and fonts without Unicode mappings are reported as
warnings, so a reader knows when to check the rendered page instead.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from npu_harness import pdffonts
from npu_harness import pdfobjects as po
from npu_harness.pdfobjects import Keyword, PdfError, Stream

Matrix = tuple[float, float, float, float, float, float]
IDENTITY: Matrix = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
_ROTATIONS: dict[int, Matrix] = {
    0: IDENTITY,
    90: (0.0, -1.0, 1.0, 0.0, 0.0, 0.0),
    180: (-1.0, 0.0, 0.0, -1.0, 0.0, 0.0),
    270: (0.0, 1.0, -1.0, 0.0, 0.0, 0.0),
}
_MAX_DEPTH = 8
_WHITE = rb"[\x00\t\n\x0c\r ]"
_ID = re.compile(_WHITE + rb"ID" + _WHITE)
_EI = re.compile(_WHITE + rb"EI(?=" + _WHITE + rb"|$)")
_CLEAN = str.maketrans(
    {
        "ﬀ": "ff",
        "ﬁ": "fi",
        "ﬂ": "fl",
        "ﬃ": "ffi",
        "ﬄ": "ffl",
        "ﬅ": "st",
        "ﬆ": "st",
        " ": " ",
    }
)
_PAGE_ERRORS = (PdfError, ValueError, TypeError, KeyError, IndexError, RecursionError)


@dataclass(frozen=True)
class Span:
    """A shown string placed on the page, in the reading frame of its angle.

    Attributes:
        x0: Start of the string along the line.
        x1: End of the string along the line.
        y: Baseline (larger is higher on the page).
        size: Glyph height in points.
        text: The decoded text.
        angle: Text direction: 0, 90, 180 or 270 degrees.
    """

    x0: float
    x1: float
    y: float
    size: float
    text: str
    angle: int = 0


@dataclass(frozen=True)
class Extraction:
    """The text of every page, plus warnings about what could not be read."""

    pages: tuple[str, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class _Graphics:
    """The parts of the graphics state that text extraction needs."""

    ctm: Matrix = IDENTITY
    font: pdffonts.Font | None = None
    size: float = 0.0
    char_space: float = 0.0
    word_space: float = 0.0
    scale: float = 1.0
    leading: float = 0.0
    rise: float = 0.0


@dataclass
class _Run:
    """One content stream being executed."""

    doc: po.Document
    resources: Any
    fonts: dict[tuple[str, int], pdffonts.Font]
    spans: list[Span]
    counts: list[int]  # glyphs shown, glyphs without a Unicode mapping
    depth: int = 0
    gs: _Graphics = field(default_factory=_Graphics)
    stack: list[_Graphics] = field(default_factory=list)
    tm: Matrix = IDENTITY
    tlm: Matrix = IDENTITY


# ------------------------------------------------------------------ geometry


def mul(m: Matrix, n: Matrix) -> Matrix:
    """Multiply two affine matrices (``m`` applied first, then ``n``)."""
    a, b, c, d, e, f = m
    p, q, r, s, t, u = n
    return (
        a * p + b * r,
        a * q + b * s,
        c * p + d * r,
        c * q + d * s,
        e * p + f * r + t,
        e * q + f * s + u,
    )


def _frame(angle: int, x: float, y: float) -> tuple[float, float]:
    """Rotate a point so that text at ``angle`` runs left to right."""
    if angle == 90:
        return y, -x
    if angle == 180:
        return -x, -y
    if angle == 270:
        return -y, x
    return x, y


# ------------------------------------------------------------------ operators


def _num(value: Any) -> float:
    """An operand that must be a number."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise TypeError(f"expected a number, got {value!r}")
    return float(value)


def _matrix(values: Sequence[Any]) -> Matrix:
    """Six operands as a matrix."""
    if len(values) < 6:
        raise IndexError("a matrix needs six numbers")
    a, b, c, d, e, f = (_num(value) for value in values[:6])
    return (a, b, c, d, e, f)


def _font(run: _Run, name: Any) -> pdffonts.Font:
    """The font a /Name in the current resources refers to (cached per object)."""
    fonts = po.get(run.doc, run.resources, "Font")
    ref = fonts.get(name) if isinstance(fonts, dict) else None
    key = ("ref", ref.num) if isinstance(ref, po.Ref) else ("id", id(ref))
    if key not in run.fonts:
        run.fonts[key] = pdffonts.load_font(run.doc, po.resolve(run.doc, ref))
    return run.fonts[key]


def _add(run: _Run, start: Matrix, end: Matrix, text: str, font: pdffonts.Font) -> None:
    """Record a shown string, given its rendering matrices at its start and end."""
    a, b, c, d, x, y = start
    size = math.hypot(c, d) * font.size
    if size < 0.1:
        return
    angle = round(math.degrees(math.atan2(b, a)) / 90) % 4 * 90
    x0, base = _frame(angle, x, y)
    x1, _ = _frame(angle, end[4], end[5])
    run.spans.append(Span(min(x0, x1), max(x0, x1), base, size, text, angle))


def _show(run: _Run, data: Any) -> None:
    """Show a string: decode it, place it, and move the text matrix past it."""
    if not isinstance(data, bytes):
        raise TypeError("a shown string must be a string")
    gs = run.gs
    if gs.font is None:
        return
    decoded = pdffonts.decode(gs.font, data)
    run.counts[0] += decoded.count
    run.counts[1] += decoded.unknown
    render = (gs.size * gs.scale, 0.0, 0.0, gs.size, 0.0, gs.rise)
    start = mul(render, mul(run.tm, gs.ctm))
    advance = decoded.advance * gs.size + gs.char_space * decoded.count
    advance = (advance + gs.word_space * decoded.spaces) * gs.scale
    run.tm = mul((1.0, 0.0, 0.0, 1.0, advance, 0.0), run.tm)
    if decoded.text.strip():
        _add(run, start, mul(render, mul(run.tm, gs.ctm)), decoded.text, gs.font)


def _set(run: _Run, **changes: Any) -> None:
    """Change the graphics state."""
    run.gs = replace(run.gs, **changes)


def _move(run: _Run, tx: float, ty: float) -> None:
    """Start a new line offset from the start of the current one (Td)."""
    run.tlm = mul((1.0, 0.0, 0.0, 1.0, tx, ty), run.tlm)
    run.tm = run.tlm


def _op_tj_array(run: _Run, args: list[Any]) -> None:
    """TJ: strings and position adjustments in thousandths of an em."""
    for item in args[0]:
        if isinstance(item, bytes):
            _show(run, item)
        else:
            shift = -_num(item) / 1000 * run.gs.size * run.gs.scale
            run.tm = mul((1.0, 0.0, 0.0, 1.0, shift, 0.0), run.tm)


def _op_quote2(run: _Run, args: list[Any]) -> None:
    """The " operator: set word and character spacing, next line, show."""
    _set(run, word_space=_num(args[0]), char_space=_num(args[1]))
    _move(run, 0.0, -run.gs.leading)
    _show(run, args[2])


def _op_form(run: _Run, args: list[Any]) -> None:
    """Do: run a form XObject with its matrix and resources; ignore images."""
    xobjects = po.get(run.doc, run.resources, "XObject")
    stream = po.get(run.doc, xobjects, args[0])
    if not isinstance(stream, Stream) or stream.attrs.get("Subtype") != "Form":
        return
    content = po.stream_data(run.doc, stream)
    if content is None or run.depth >= _MAX_DEPTH:
        return
    matrix = po.get(run.doc, stream.attrs, "Matrix")
    matrix = _matrix(matrix) if isinstance(matrix, list) else IDENTITY
    resources = po.get(run.doc, stream.attrs, "Resources") or run.resources
    gs = replace(run.gs, ctm=mul(matrix, run.gs.ctm))
    child = _Run(run.doc, resources, run.fonts, run.spans, run.counts, run.depth + 1, gs)
    _execute(child, content)


def _op_restore(run: _Run, args: list[Any]) -> None:
    """Q: restore the graphics state (an unmatched Q is ignored)."""
    if run.stack:
        run.gs = run.stack.pop()


def _op_begin_text(run: _Run, args: list[Any]) -> None:
    """BT: reset the text matrices."""
    run.tm = run.tlm = IDENTITY


def _op_set_matrix(run: _Run, args: list[Any]) -> None:
    """Tm: set the text and line matrices."""
    run.tm = run.tlm = _matrix(args)


def _op_next_line_leading(run: _Run, args: list[Any]) -> None:
    """TD: move to the next line and set the leading to minus ty."""
    _set(run, leading=-_num(args[1]))
    _move(run, _num(args[0]), _num(args[1]))


def _op_quote(run: _Run, args: list[Any]) -> None:
    """The ' operator: next line, then show."""
    _move(run, 0.0, -run.gs.leading)
    _show(run, args[0])


_HANDLERS: dict[str, Callable[[_Run, list[Any]], None]] = {
    "q": lambda run, args: run.stack.append(run.gs),
    "Q": _op_restore,
    "cm": lambda run, args: _set(run, ctm=mul(_matrix(args), run.gs.ctm)),
    "BT": _op_begin_text,
    "Tf": lambda run, args: _set(run, font=_font(run, args[0]), size=_num(args[1])),
    "Tc": lambda run, args: _set(run, char_space=_num(args[0])),
    "Tw": lambda run, args: _set(run, word_space=_num(args[0])),
    "Tz": lambda run, args: _set(run, scale=_num(args[0]) / 100),
    "TL": lambda run, args: _set(run, leading=_num(args[0])),
    "Ts": lambda run, args: _set(run, rise=_num(args[0])),
    "Td": lambda run, args: _move(run, _num(args[0]), _num(args[1])),
    "TD": _op_next_line_leading,
    "Tm": _op_set_matrix,
    "T*": lambda run, args: _move(run, 0.0, -run.gs.leading),
    "Tj": lambda run, args: _show(run, args[0]),
    "'": _op_quote,
    '"': _op_quote2,
    "TJ": _op_tj_array,
    "Do": _op_form,
}


def _operations(content: bytes) -> Iterator[tuple[str, list[Any]]]:
    """Yield (operator, operands) from a content stream, skipping inline images."""
    operands: list[Any] = []
    pos = 0
    while True:
        try:
            value, pos = po.parse(content, pos)
        except PdfError:
            return
        if not isinstance(value, Keyword):
            operands.append(value)
            continue
        if value == "BI":
            data = _ID.search(content, pos)
            end = _EI.search(content, data.end()) if data else None
            if end is None:
                return
            pos, operands = end.end(), []
            continue
        yield value, operands
        operands = []


def _execute(run: _Run, content: bytes) -> None:
    """Run a content stream; an operator with bad operands is skipped."""
    for operator, operands in _operations(content):
        handler = _HANDLERS.get(operator)
        if handler is None:
            continue
        try:
            handler(run, operands)
        except (TypeError, ValueError, IndexError, ZeroDivisionError):
            continue


def page_spans(
    doc: po.Document, page: dict[str, Any], cache: dict[tuple[str, int], pdffonts.Font]
) -> tuple[list[Span], int, int]:
    """Run one page's content and return what it shows.

    Args:
        doc: The document.
        page: A page from :func:`npu_harness.pdfobjects.pages`.
        cache: Fonts already loaded, shared between the pages of a document.

    Returns:
        The spans, the number of glyphs shown and how many had no Unicode mapping.
    """
    rotate = po.get(doc, page, "Rotate") or 0
    turn = round(rotate / 90) % 4 * 90 if isinstance(rotate, int | float) else 0
    resources = po.get(doc, page, "Resources")
    run = _Run(doc, resources if isinstance(resources, dict) else {}, cache, [], [0, 0])
    run.gs = _Graphics(ctm=_ROTATIONS[turn])
    _execute(run, po.contents(doc, page))
    return run.spans, run.counts[0], run.counts[1]


# ------------------------------------------------------------------ layout


@dataclass
class _Row:
    """A line being built: its vertical band, the span it is anchored on, and its spans."""

    top: float
    bottom: float
    anchor: Span
    spans: list[Span]


def _fits(row: _Row, span: Span, top: float, bottom: float) -> bool:
    """Whether ``span`` belongs to ``row``.

    It must overlap the row's band by half its own height, and, if it sits on
    another baseline (a superscript, or a line above or below), it must not
    cover text already in the row: stacked lines never join one line.
    """
    overlap = min(top, row.top) - max(bottom, row.bottom)
    if overlap <= 0.5 * min(top - bottom, row.top - row.bottom):
        return False
    if abs(span.y - row.anchor.y) <= 0.2 * span.size:
        return True
    return not any(
        abs(other.y - span.y) > 0.2 * span.size
        and other.x0 < span.x1 - 0.5
        and span.x0 < other.x1 - 0.5
        for other in row.spans
    )


def _join(spans: list[Span]) -> str:
    """Join one line's spans left to right with word and column gaps."""
    parts: list[str] = []
    last: Span | None = None
    end = -math.inf
    for span in sorted(spans, key=lambda item: item.x0):
        if last is not None:
            width = max(last.x1 - last.x0, 0.1 * span.size)
            if span.text == last.text and abs(span.x0 - last.x0) < 0.3 * width:
                continue  # fake bold or a shadow: the same text drawn twice
            gap, size = span.x0 - end, max(span.size, last.size)
            spaced = parts[-1].endswith(" ") or span.text.startswith(" ")
            if gap > size:
                parts.append(" " * min(max(2, round(gap / (0.6 * size))), 8))
            elif gap > 0.15 * size and not spaced:
                parts.append(" ")
        parts.append(span.text)
        last, end = span, max(end, span.x1)
    return "".join(parts).translate(_CLEAN).strip()


def _lines(spans: list[Span]) -> list[str]:
    """Group spans of one angle into lines, top to bottom, with paragraph gaps."""
    rows: list[_Row] = []
    for span in sorted(spans, key=lambda item: (-item.y, item.x0)):
        top, bottom = span.y + 0.8 * span.size, span.y - 0.2 * span.size
        for row in reversed(rows[-6:]):
            if _fits(row, span, top, bottom):
                row.spans.append(span)
                if span.size > row.anchor.size:  # anchor the line on its largest text
                    row.top, row.bottom, row.anchor = top, bottom, span
                break
        else:
            rows.append(_Row(top, bottom, span, [span]))
    texts: list[str] = []
    previous: _Row | None = None
    previous_size = 0.0
    for row in rows:
        size = row.anchor.size
        if previous is not None and previous.bottom - row.top > 0.9 * max(size, previous_size):
            texts.append("")
        texts.append(_join(row.spans))
        previous, previous_size = row, size
    return texts


def layout(spans: Sequence[Span]) -> str:
    """Lay out a page's spans as text.

    Args:
        spans: From :func:`page_spans`.

    Returns:
        The page text: the upright body first, then text at 90, 180 and 270 degrees.
    """
    out: list[str] = []
    for angle in (0, 90, 180, 270):
        group = [span for span in spans if span.angle == angle]
        if group:
            out.extend(_lines(group))
    return "\n".join(out).strip("\n")


def page_ranges(numbers: Sequence[int]) -> str:
    """Write page numbers as ranges, for example ``1-3, 5``."""
    groups: list[list[int]] = []
    for number in numbers:
        if groups and number == groups[-1][-1] + 1:
            groups[-1].append(number)
        else:
            groups.append([number])
    return ", ".join(str(g[0]) if len(g) == 1 else f"{g[0]}-{g[-1]}" for g in groups)


def extract(data: bytes) -> Extraction:
    """Extract the text of every page of a PDF.

    Args:
        data: The PDF file.

    Returns:
        The text of each page and the warnings: pages that failed, pages with
        no text layer, and glyphs that have no Unicode mapping.

    Raises:
        PdfError: The data is not a PDF, or it needs a password.
    """
    doc = po.load(data)
    cache: dict[tuple[str, int], pdffonts.Font] = {}
    pages: list[str] = []
    failed: list[str] = []
    empty: list[int] = []
    unmapped: list[tuple[int, int, int]] = []
    for number, page in enumerate(po.pages(doc), start=1):
        try:
            spans, count, missing = page_spans(doc, page, cache)
        except _PAGE_ERRORS as error:
            failed.append(f"page {number} could not be read ({type(error).__name__}: {error})")
            pages.append("")
            continue
        text = layout(spans)
        pages.append(text)
        if missing >= 10 or missing > 0.05 * count:
            unmapped.append((number, count, missing))
        if not text:
            empty.append(number)
    warnings = list(failed)
    if empty:
        plural = "s" if len(empty) > 1 else ""
        warnings.append(
            f"no text layer on page{plural} {page_ranges(empty)}: scanned or drawn as images; "
            "read those pages from the rendered PDF"
        )
    if unmapped:
        numbers = [number for number, _, _ in unmapped]
        glyphs = sum(count for _, count, _ in unmapped)
        unknown = sum(missing for _, _, missing in unmapped)
        plural = "s" if len(numbers) > 1 else ""
        warnings.append(
            f"{unknown} of {glyphs} glyphs on page{plural} {page_ranges(numbers)} have no "
            "Unicode mapping (fonts without ToUnicode); they show as \ufffd: check those "
            "values against the rendered PDF"
        )
    return Extraction(tuple(pages), tuple(warnings))
