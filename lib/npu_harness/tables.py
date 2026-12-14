r"""GitHub pipe-table parser for the Phase 1 machine tables.

A *machine table* is a GitHub-flavoured Markdown pipe table whose header row
matches one of the exact headers in the Phase 1 contract (section 4). This
module finds every table in a document, ignoring tables inside fenced code
blocks and HTML comment blocks, and returns them as immutable ``Table`` values.

Parsing follows the GFM table rules that matter here:

* a table is a header row, then a delimiter (alignment) row with the same
  number of cells, then body rows until a blank line or a line without a pipe;
* leading and trailing pipes are optional and cell text is trimmed;
* ``\|`` is an escaped, literal pipe;
* short body rows are padded with empty cells and long ones are truncated.

Example:
    >>> doc = "| ID | Name |\n| --- | --- |\n| A-1 | x |\n"
    >>> find_tables(doc, ("ID", "Name"))[0].rows
    (('A-1', 'x'),)
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

_ALIGN_CELL = re.compile(r"^:?-+:?$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_COMMENT_START = re.compile(r"^ {0,3}<!--")
_LIST_ITEM = re.compile(r"^ {0,3}(?:[-*+]|\d+[.)])\s")


@dataclass(frozen=True)
class Table:
    """One pipe table found in a document.

    Attributes:
        header: Trimmed header cells, in column order.
        rows: Body rows, each normalised to ``len(header)`` cells.
        start_line: 1-based line number of the header row.
        row_lines: 1-based line number of each body row.
        widths: Raw cell count of each body row before padding or truncation.
    """

    header: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    start_line: int
    row_lines: tuple[int, ...]
    widths: tuple[int, ...]


def split_row(line: str) -> tuple[str, ...]:
    r"""Split one table row into trimmed cells.

    Args:
        line: A Markdown table row, with or without outer pipes.

    Returns:
        The cells, with ``\|`` unescaped to ``|`` and whitespace trimmed.
    """
    body = line.strip()
    cells: list[str] = []
    current: list[str] = []
    index = 0
    while index < len(body):
        char = body[index]
        if char == "\\" and index + 1 < len(body) and body[index + 1] == "|":
            current.append("|")
            index += 2
            continue
        if char == "|":
            cells.append("".join(current))
            current = []
        else:
            current.append(char)
        index += 1
    cells.append("".join(current))
    # An outer pipe leaves an empty first or last fragment; drop it.
    if body.startswith("|"):
        cells = cells[1:]
    if body.endswith("|") and not body.endswith("\\|") and cells:
        cells = cells[:-1]
    return tuple(cell.strip() for cell in cells)


def is_alignment_row(cells: tuple[str, ...]) -> bool:
    """Return True when every cell is a GFM delimiter cell such as ``:---:``.

    Args:
        cells: Cells from :func:`split_row`.

    Returns:
        Whether the row is a header/body delimiter row.
    """
    return bool(cells) and all(_ALIGN_CELL.match(cell) for cell in cells)


def _has_pipe(line: str) -> bool:
    """Return True when a line contains an unescaped pipe."""
    return "|" in line.replace("\\|", "")


def split_lines(text: str) -> tuple[str, ...]:
    r"""Split a document into lines the way Markdown does.

    Only ``\n`` and ``\r\n`` end a line (``str.splitlines`` would also split on
    form feeds and Unicode separators inside a cell). A leading byte-order mark
    is removed, and a final newline does not create an extra empty line.

    Args:
        text: The full document.

    Returns:
        The lines, without line endings.
    """
    body = text.removeprefix("\ufeff")
    if not body:
        return ()
    lines = body.split("\n")
    if body.endswith("\n"):
        lines.pop()
    return tuple(line.removesuffix("\r") for line in lines)


def _is_indented(line: str) -> bool:
    """Return True for a line indented by four spaces or a tab."""
    return line.startswith(("    ", "\t"))


def mask_ignored_lines(text: str) -> tuple[str, ...]:
    """Return the document lines with code blocks and HTML comments blanked.

    Line numbers are preserved: an ignored line becomes an empty string.

    * Fences open with three or more backticks or tildes and close with the
      same character repeated at least as many times.
    * An indented code block starts with a line indented by four spaces (or a
      tab) after a blank line, unless the last text line was a list item or a
      list continuation; it runs while lines stay indented or blank.
    * Comment blocks open on a line starting with ``<!--`` and close on the
      first line containing ``-->``.

    Args:
        text: The full Markdown document.

    Returns:
        One entry per line of ``text`` (see :func:`split_lines`).
    """
    masked: list[str] = []
    fence: str | None = None
    in_comment = False
    in_code = False
    previous_blank = True
    in_list = False
    for line in split_lines(text):
        blank = not line.strip()
        if in_code and (blank or _is_indented(line)):
            masked.append("")
            continue
        in_code = False
        if fence is None and not in_comment and _is_indented(line):
            if previous_blank and not in_list:
                in_code = True
                masked.append("")
                continue
        elif not blank:
            in_list = bool(_LIST_ITEM.match(line))
        previous_blank = blank
        if fence is not None:
            stripped = line.strip()
            if stripped.startswith(fence) and set(stripped) == {fence[0]}:
                fence = None
            masked.append("")
            continue
        if in_comment:
            in_comment = "-->" not in line
            masked.append("")
            continue
        opening = _FENCE.match(line)
        if opening:
            fence = opening.group(1)
            masked.append("")
            continue
        if _COMMENT_START.match(line):
            in_comment = "-->" not in line[line.index("<!--") + 4 :]
            masked.append("")
            continue
        masked.append(line)
    return tuple(masked)


def _normalise(cells: tuple[str, ...], width: int) -> tuple[str, ...]:
    """Pad with empty cells or truncate so the row has ``width`` cells."""
    return (cells + ("",) * width)[:width]


def iter_tables(text: str) -> tuple[Table, ...]:
    """Find every pipe table in a document.

    Args:
        text: The full Markdown document.

    Returns:
        The tables in document order. Tables in fenced code blocks or HTML
        comment blocks are not returned.
    """
    lines = mask_ignored_lines(text)
    found: list[Table] = []
    index = 0
    while index < len(lines) - 1:
        line = lines[index]
        if not line.strip() or not _has_pipe(line):
            index += 1
            continue
        header = split_row(line)
        delimiter = split_row(lines[index + 1]) if _has_pipe(lines[index + 1]) else ()
        if not is_alignment_row(delimiter) or len(delimiter) != len(header):
            index += 1
            continue
        rows: list[tuple[str, ...]] = []
        row_lines: list[int] = []
        widths: list[int] = []
        cursor = index + 2
        while cursor < len(lines) and lines[cursor].strip() and _has_pipe(lines[cursor]):
            cells = split_row(lines[cursor])
            rows.append(_normalise(cells, len(header)))
            row_lines.append(cursor + 1)
            widths.append(len(cells))
            cursor += 1
        found.append(Table(header, tuple(rows), index + 1, tuple(row_lines), tuple(widths)))
        index = cursor
    return tuple(found)


def find_tables(text: str, header: tuple[str, ...]) -> tuple[Table, ...]:
    """Return the tables whose header matches ``header`` exactly.

    Args:
        text: The full Markdown document.
        header: The exact, case-sensitive header cells.

    Returns:
        Matching tables in document order.
    """
    return tuple(table for table in iter_tables(text) if table.header == header)


def find_tables_by_prefix(text: str, prefix: tuple[str, ...]) -> tuple[Table, ...]:
    """Return the tables whose header starts with ``prefix``.

    Args:
        text: The full Markdown document.
        prefix: The exact leading header cells (for example the scorecard's
            ``("Criterion", "Weight")``).

    Returns:
        Matching tables in document order.
    """
    size = len(prefix)
    return tuple(table for table in iter_tables(text) if table.header[:size] == prefix)


def all_rows(found: Iterable[Table]) -> tuple[tuple[str, ...], ...]:
    """Concatenate the body rows of several tables.

    Args:
        found: Tables, usually from :func:`find_tables`.

    Returns:
        Every body row, in order.
    """
    return tuple(row for table in found for row in table.rows)


def row_records(table: Table) -> tuple[Mapping[str, str], ...]:
    """Return each body row as a read-only header-to-cell mapping.

    Args:
        table: A parsed table.

    Returns:
        One immutable mapping per body row.
    """
    return tuple(MappingProxyType(dict(zip(table.header, row, strict=True))) for row in table.rows)


def render_row(cells: tuple[str, ...]) -> str:
    """Render one row, escaping literal pipes.

    Args:
        cells: Cell texts.

    Returns:
        The Markdown row, for example ``| a | b |``.
    """
    return "| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |"


def render_table(header: tuple[str, ...], rows: Iterable[tuple[str, ...]]) -> str:
    """Render a complete pipe table.

    Args:
        header: Header cells.
        rows: Body rows, each with ``len(header)`` cells.

    Returns:
        The table as Markdown, ending with a newline.
    """
    lines = [render_row(header), render_row(tuple("---" for _ in header))]
    lines.extend(render_row(row) for row in rows)
    return "\n".join(lines) + "\n"
