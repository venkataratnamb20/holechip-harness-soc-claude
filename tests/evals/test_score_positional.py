"""Tests for post-concept matching by row position in evals/score_phase1.py.

Eval runners write comparison.md with one row per ground-truth row, in the
ground truth's order, but they often reword the parameter names. When the
category sequence of the comparison table equals the ground truth's, the
scorer may map rows by position to find the post-concept rows.
"""

from __future__ import annotations

from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from evals import score_phase1 as sp

TRUTH = {
    "meta": {"name": "Demo", "kind": "npu"},
    "spec": [
        {"category": "Compute", "parameter": "MAC units", "post_concept": False},
        {"category": "Memory", "parameter": "Scratchpad size", "post_concept": True},
        {"category": "Clock", "parameter": "Clock target", "post_concept": False},
    ],
}

TABLE = """
| GT category | GT parameter | GT value | Our SPEC | Our value | Verdict | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| Compute | MACs (reworded) | 64 | SPEC-001 | 64 | match | same |
| Memory | On-chip buffer (reworded) | 256 KiB | SPEC-002 | 64 KiB | off | 4x |
| Clock | Frequency | 1 GHz | SPEC-003 | 1 GHz | match | same |
"""


def _run(tmp_path: Path, table: str) -> Path:
    """Write a run folder holding only comparison.md."""
    (tmp_path / "comparison.md").write_text(table, encoding="utf-8")
    return tmp_path


def test_ground_truth_keeps_rows_in_order() -> None:
    """The parsed ground truth exposes (category, parameter, post) per row."""
    truth = sp.parse_ground_truth(TRUTH)
    assert truth.rows == (
        ("Compute", "mac units", False),
        ("Memory", "scratchpad size", True),
        ("Clock", "clock target", False),
    )


def test_comparison_entries_include_the_category() -> None:
    """Entries carry category, parameter and verdict for each data row."""
    entries = sp.comparison_entries(TABLE)
    assert entries[1] == ("Memory", "On-chip buffer (reworded)", "off")


def test_comparison_rows_keeps_its_pair_shape() -> None:
    """The older (parameter, verdict) view still works for existing callers."""
    assert sp.comparison_rows(TABLE)[0] == ("MACs (reworded)", "match")


def test_positional_match_excludes_reworded_post_concept_row(tmp_path: Path) -> None:
    """A reworded post-concept row is excluded when the categories line up."""
    result = sp.accuracy(_run(tmp_path, TABLE), sp.parse_ground_truth(TRUTH))
    assert result["counts"]["post-concept"] == 1
    assert result["scored_rows"] == 2
    assert result["ratio"] == 1.0
    assert result["matching"] == "name+position"


def test_no_positional_match_when_categories_differ(tmp_path: Path) -> None:
    """If the category sequence differs, only exact names are used."""
    shuffled = TABLE.replace("| Memory | On-chip", "| Area | On-chip")
    result = sp.accuracy(_run(tmp_path, shuffled), sp.parse_ground_truth(TRUTH))
    assert result["counts"]["post-concept"] == 0
    assert result["matching"] == "name"


def test_no_positional_match_when_row_counts_differ(tmp_path: Path) -> None:
    """A table with a different number of rows falls back to names only."""
    short = "\n".join(TABLE.strip().splitlines()[:-1])
    result = sp.accuracy(_run(tmp_path, short), sp.parse_ground_truth(TRUTH))
    assert result["matching"] == "name"


def test_exact_name_still_excludes_without_positions(tmp_path: Path) -> None:
    """An exact parameter name is excluded even when positions do not line up."""
    table = (
        "| GT category | GT parameter | Verdict |\n| --- | --- | --- |\n"
        "| Memory | Scratchpad size | off |\n"
    )
    result = sp.accuracy(_run(tmp_path, table), sp.parse_ground_truth(TRUTH))
    assert result["counts"]["post-concept"] == 1
    assert result["scored_rows"] == 0


def test_na_rows_are_never_relabelled(tmp_path: Path) -> None:
    """An n/a verdict on a post-concept row stays n/a."""
    table = TABLE.replace("| 64 KiB | off | 4x |", "| — | n/a | not comparable |")
    result = sp.accuracy(_run(tmp_path, table), sp.parse_ground_truth(TRUTH))
    assert result["counts"]["n/a"] == 1
    assert result["counts"]["post-concept"] == 0


@given(st.lists(st.sampled_from(["Compute", "Memory", "Clock", "Power"]), min_size=1, max_size=8))
def test_positions_align_iff_categories_equal(categories: list[str]) -> None:
    """Alignment holds exactly when both category sequences are equal."""
    truth_rows = tuple((c, f"p{i}", False) for i, c in enumerate(categories))
    entries = tuple((c.lower(), f"x{i}", "match") for i, c in enumerate(categories))
    assert sp.positions_align(entries, truth_rows)
    assert not sp.positions_align(entries[:-1], truth_rows)
