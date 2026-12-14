"""Unit and property tests for the pipe-table parser (npu_harness.tables)."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from npu_harness import tables

DOC = """# Title

Intro prose | with a pipe that is not a table.

| ID | Name |
| --- | :---: |
| A-1 | first |
| A-2 | second \\| escaped |

```markdown
| ID | Name |
| --- | --- |
| C-1 | in a fence |
```

<!--
| ID | Name |
| --- | --- |
| H-1 | in a comment |
-->

| Other | Header |
|-------|--------|
| x | y |

| ID | Name |
|:--|--:|
| A-3 | third |
"""


def test_split_row_trims_and_strips_outer_pipes():
    assert tables.split_row("| a |  b  | c |") == ("a", "b", "c")


def test_split_row_without_outer_pipes():
    assert tables.split_row("a | b") == ("a", "b")


def test_split_row_unescapes_pipes():
    assert tables.split_row(r"| a \| b | c |") == ("a | b", "c")


def test_split_row_keeps_other_backslashes():
    assert tables.split_row(r"| C:\path | x\y |") == (r"C:\path", r"x\y")


def test_split_row_empty_cells():
    assert tables.split_row("|  | x |") == ("", "x")


def test_is_alignment_row():
    assert tables.is_alignment_row(("---", ":--", "--:", ":-:"))
    assert not tables.is_alignment_row(("---", "abc"))
    assert not tables.is_alignment_row(())


def test_iter_tables_finds_tables_outside_fences_and_comments():
    found = tables.iter_tables(DOC)
    headers = [t.header for t in found]
    assert headers == [("ID", "Name"), ("Other", "Header"), ("ID", "Name")]
    assert found[0].rows == (("A-1", "first"), ("A-2", "second | escaped"))
    assert found[0].start_line == 5
    assert found[0].row_lines == (7, 8)


def test_find_tables_exact_header_concatenates():
    found = tables.find_tables(DOC, ("ID", "Name"))
    assert len(found) == 2
    assert tables.all_rows(found) == (
        ("A-1", "first"),
        ("A-2", "second | escaped"),
        ("A-3", "third"),
    )


def test_find_tables_header_is_case_sensitive():
    assert tables.find_tables(DOC, ("id", "name")) == ()


def test_find_tables_by_prefix():
    text = (
        "| Criterion | Weight | COMP-a | OURS |\n"
        "| --- | --- | --- | --- |\n"
        "| Perf | 1.0 | 5 | 6 |\n"
    )
    found = tables.find_tables_by_prefix(text, ("Criterion", "Weight"))
    assert len(found) == 1
    assert found[0].header == ("Criterion", "Weight", "COMP-a", "OURS")


def test_short_rows_are_padded_and_long_rows_truncated():
    text = "| A | B | C |\n| - | - | - |\n| 1 |\n| 1 | 2 | 3 | 4 |\n"
    (table,) = tables.iter_tables(text)
    assert table.rows == (("1", "", ""), ("1", "2", "3"))
    assert table.widths == (1, 4)


def test_header_without_alignment_row_is_not_a_table():
    assert tables.iter_tables("| A | B |\n| 1 | 2 |\n") == ()


def test_alignment_row_with_different_width_is_not_a_table():
    assert tables.iter_tables("| A | B |\n| --- |\n| 1 | 2 |\n") == ()


def test_table_ends_at_blank_line_and_non_pipe_line():
    text = "| A |\n| - |\n| 1 |\nplain text\n| 2 |\n"
    (table,) = tables.iter_tables(text)
    assert table.rows == (("1",),)


def test_tilde_fence_and_longer_fence_close():
    text = "~~~~\n| A |\n| - |\n| 1 |\n~~~\nstill fenced\n~~~~\n| B |\n| - |\n| 2 |\n"
    (table,) = tables.iter_tables(text)
    assert table.header == ("B",)


def test_single_line_html_comment_is_skipped():
    text = "<!-- note -->\n| A |\n| - |\n| 1 |\n"
    (table,) = tables.iter_tables(text)
    assert table.rows == (("1",),)


def test_table_inside_unclosed_comment_is_ignored():
    text = "<!--\n| A |\n| - |\n| 1 |\n"
    assert tables.iter_tables(text) == ()


def test_row_records_maps_header_to_cells():
    (table,) = tables.find_tables(DOC, ("Other", "Header"))
    records = tables.row_records(table)
    assert records[0]["Other"] == "x"
    assert records[0]["Header"] == "y"


def test_mask_ignored_lines_blanks_code_and_comments():
    masked = tables.mask_ignored_lines(DOC)
    assert len(masked) == len(DOC.splitlines())
    assert all("C-1" not in line and "H-1" not in line for line in masked)
    assert any("A-1" in line for line in masked)


def test_render_table_escapes_pipes():
    text = tables.render_table(("A", "B"), (("x|y", ""),))
    assert text.splitlines() == ["| A | B |", "| --- | --- |", "| x\\|y |  |"]


# --------------------------------------------------------------------------
# Property-based tests
# --------------------------------------------------------------------------

_CELL_CHARS = st.characters(
    blacklist_categories=("Cs", "Cc", "Zl", "Zp"),
    blacklist_characters="\r\n\x0b\x0c\x1c\x1d\x1e\x85",
)
_cell = st.text(_CELL_CHARS, max_size=12).map(str.strip)
_header_cell = _cell.filter(lambda c: c != "" and not set(c) <= set(":-"))


@st.composite
def _table(draw):
    width = draw(st.integers(min_value=1, max_value=5))
    header = tuple(draw(st.lists(_header_cell, min_size=width, max_size=width)))
    rows = draw(
        st.lists(
            st.lists(_cell, min_size=width, max_size=width).map(tuple),
            max_size=6,
        )
    )
    return header, tuple(rows)


def _round_trip_safe(cell: str) -> bool:
    """Cells ending in a backslash would escape the separator pipe."""
    return not cell.endswith("\\")


@given(_table())
def test_render_then_parse_round_trips(data):
    header, rows = data
    cells = header + tuple(c for row in rows for c in row)
    if not all(_round_trip_safe(c) for c in cells):
        return
    text = "Intro\n\n" + tables.render_table(header, rows) + "\nOutro\n"
    found = tables.find_tables(text, header)
    assert len(found) == 1
    assert found[0].rows == rows


@given(st.lists(_cell.filter(_round_trip_safe), min_size=1, max_size=6))
def test_split_row_inverts_render_row(cells):
    row = tuple(cells)
    assert tables.split_row(tables.render_row(row)) == row


# --------------------------------------------------------------------------
# Robustness (audit L9)
# --------------------------------------------------------------------------


def test_split_lines_only_on_newlines_and_strips_bom():
    text = "﻿| A |\r\n| - |\r\n| x y\x0cz |\n"
    assert tables.split_lines(text) == ("| A |", "| - |", "| x y\x0cz |")
    assert tables.split_lines("") == ()
    assert tables.split_lines("a\n\nb") == ("a", "", "b")


def test_bom_before_first_line_table_is_ignored():
    (table,) = tables.iter_tables("﻿| A |\n| - |\n| 1 |\n")
    assert table.header == ("A",)


def test_unicode_line_separators_stay_inside_a_cell():
    (table,) = tables.iter_tables("| A |\n| - |\n| x y |\n")
    assert table.rows == (("x y",),)


def test_four_space_indented_block_is_code():
    text = "Intro.\n\n    | A |\n    | - |\n    | 1 |\n\n| B |\n| - |\n| 2 |\n"
    (table,) = tables.iter_tables(text)
    assert table.header == ("B",)
    assert tables.mask_ignored_lines("\tTODO\n") == ("",)


def test_indented_list_continuation_is_not_code():
    text = "- item\n\n    continuation TODO\n"
    assert tables.mask_ignored_lines(text)[2] == "    continuation TODO"
    after_paragraph = "para\n    still para\n"
    assert tables.mask_ignored_lines(after_paragraph)[1] == "    still para"


@given(st.lists(st.text(_CELL_CHARS, max_size=10), max_size=8))
def test_split_lines_round_trips_newline_joined_text(parts):
    parts = [p.replace("\n", "").replace("\r", "").lstrip("﻿") for p in parts]
    text = "\n".join(parts)
    rebuilt = "\n".join(tables.split_lines(text)) + ("\n" if text.endswith("\n") else "")
    assert rebuilt == text
