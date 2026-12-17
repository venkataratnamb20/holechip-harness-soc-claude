"""Publication and access dates in the source pack (backlog item 12).

``retrieved`` is each source's access date (written by ``npu-source fetch``
and ``add``). Two optional fields tell it apart from the as-of rule:
``published`` (the document's own date, ``--published``) and ``stage`` (the
project stage the source was recorded in, so its as-of date can be looked up).
Both are written only when set, so old manifests read and write unchanged.
"""

from __future__ import annotations

import datetime as dt

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import sources as so

ENTRY = so.Entry(
    name="ds",
    title="LIR-32 datasheet",
    url="https://www.vendor.example/ds.pdf",
    file="ds.pdf",
    sha256="ab" * 32,
    retrieved="2026-12-16",
)


def test_new_fields_default_empty_and_are_written_only_when_set(tmp_path):
    assert (ENTRY.published, ENTRY.stage) == ("", "")
    path = tmp_path / "sources.toml"
    so.write_manifest(path, [ENTRY])
    text = path.read_text(encoding="utf-8")
    assert "published" not in text and "stage" not in text
    dated = so.Entry(**{**ENTRY.__dict__, "published": "2025-06", "stage": "S4"})
    so.write_manifest(path, [dated, ENTRY])
    text = path.read_text(encoding="utf-8")
    assert 'published = "2025-06"' in text and 'stage = "S4"' in text
    assert so.read_manifest(path) == [dated, ENTRY]


def test_an_old_manifest_reads_without_the_new_fields(tmp_path):
    path = tmp_path / "sources.toml"
    path.write_text('[[source]]\nname = "a"\nurl = "u"\nretrieved = "2026-12-16"\n')
    (entry,) = so.read_manifest(path)
    assert (entry.published, entry.stage, entry.retrieved) == ("", "", "2026-12-16")


def test_the_citation_shows_the_publication_date_and_the_access_date():
    assert ", undated, " in so.citation(ENTRY, "s")
    dated = so.Entry(**{**ENTRY.__dict__, "published": "2025-06-01"})
    line = so.citation(dated, "s")
    assert '"LIR-32 datasheet", 2025-06-01, https://' in line
    assert "(accessed 2026-12-16;" in line


@pytest.mark.parametrize(
    ("published", "as_of", "after"),
    [
        ("2027", "2026-12-16", True),
        ("2026", "2026-12-16", False),
        ("2026-12", "2026-12-16", False),
        ("2026-12-17", "2026-12-16", True),
        ("2026-12-16", "2026-12-16", False),
        ("2025-01", "2026-12-16", False),
    ],
)
def test_published_after(published, as_of, after):
    assert so.published_after(published, as_of) is after


@given(
    published=st.dates(min_value=dt.date(2000, 1, 1), max_value=dt.date(2030, 12, 31)),
    as_of=st.dates(min_value=dt.date(2000, 1, 1), max_value=dt.date(2030, 12, 31)),
)
def test_published_after_agrees_with_dates_at_every_precision(published, as_of):
    full, ref = published.isoformat(), as_of.isoformat()
    assert so.published_after(full, ref) is (published > as_of)
    assert so.published_after(full[:4], ref) is (published.year > as_of.year)
    month = (published.year, published.month) > (as_of.year, as_of.month)
    assert so.published_after(full[:7], ref) is month


def entry(**changes) -> so.Entry:
    """The sample entry with some fields changed."""
    return so.Entry(**{**ENTRY.__dict__, **changes})


def test_date_notes_flag_later_publication_and_undated_late_access():
    entries = [
        entry(name="late", published="2027"),
        entry(name="undated"),
        entry(name="fine", published="2025"),
        entry(name="early", retrieved="2026-12-01"),
    ]
    notes = so.date_notes(entries, "2026-12-14", {})
    assert len(notes) == 2
    assert notes[0].startswith("late: published 2027, after the project's as_of 2026-12-14")
    assert notes[1].startswith(
        "undated: accessed 2026-12-16, after the project's as_of 2026-12-14, "
        "and no publication date is recorded"
    )
    assert "--published" in notes[1] and "npu-state as-of" in notes[1]


def test_date_notes_use_the_stage_date_of_each_source():
    pinned = entry(name="s4", stage="S4")
    other = entry(name="s2", stage="S2")
    notes = so.date_notes([pinned, other], "2026-12-14", {"S4": "2026-12-16"})
    assert len(notes) == 1 and notes[0].startswith("s2: accessed 2026-12-16, after the project")
    late = entry(name="s4", stage="S4", published="2026-12-17")
    (note,) = so.date_notes([late], "2026-12-14", {"S4": "2026-12-16"})
    assert "after the S4 as-of date 2026-12-16" in note


def test_date_notes_need_an_as_of_date():
    assert so.date_notes([entry(published="2030")], None, {}) == []
    assert so.date_notes([entry(stage="S4", published="2030")], None, {"S4": "2026-12-16"}) != []
