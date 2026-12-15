"""Tests for the PDF extraction evaluation (evals/pdf_extraction.py)."""

from __future__ import annotations

import io
import json
from collections import Counter
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from evals import pdf_extraction as pe
from npu_harness.sources import Extracted, SourceError

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures" / "pdf"
DATASHEET = FIXTURES / "reportlab-datasheet.pdf"


def same(data: bytes) -> Extracted:
    """A reference that agrees with the built-in reader."""
    return pe.read(data)


def test_tokens_strip_punctuation_split_on_replacement_and_unify_micro():
    """Tokens lose surrounding punctuation; U+FFFD separates; micro sign is mu."""
    assert pe.tokens("0�2420, (VDD) 5 µA.") == Counter(
        {"0": 1, "2420": 1, "VDD": 1, "5": 1, "μA": 1}
    )
    assert pe.tokens(" ... ") == Counter()


def test_numeric_keeps_tokens_with_a_digit():
    """Number recall looks only at tokens holding a digit."""
    assert pe.numeric(Counter({"13": 2, "mA": 1, "V2": 1})) == Counter({"13": 2, "V2": 1})


@given(st.integers(0, 50), st.integers(0, 50))
def test_ratio_is_a_fraction_and_zero_for_nothing(part, extra):
    """A ratio lies in [0, 1] and is 0 when the whole is empty."""
    value = pe.ratio(part, part + extra)
    assert 0.0 <= value <= 1.0
    assert pe.ratio(part, 0) == 0.0


@given(st.lists(st.from_regex(r"[A-Za-z0-9]{1,6}", fullmatch=True), min_size=1, max_size=30))
def test_identical_texts_score_one(words):
    """When both engines give the same words, recall and precision are 1."""
    counts = pe.tokens(" ".join(words))
    recall, precision = pe.overlap(counts, counts)
    assert recall == precision == 1.0


def test_compare_a_real_pdf_against_a_matching_reference():
    """A file read the same way by both engines scores 1 and records its size and pages."""
    result = pe.compare(DATASHEET, reference=same, clock=iter([1.0, 1.25]).__next__)
    assert (result.name, result.pages, result.seconds) == (DATASHEET.name, 2, 0.25)
    assert result.recall == result.precision == result.number_recall == 1.0
    assert result.kilobytes == DATASHEET.stat().st_size // 1024
    assert (result.replaced, result.error) == (0, "")
    assert result.reference_tokens > 50


def test_compare_counts_missing_words_and_replacement_glyphs():
    """Words only the reference has lower recall; U+FFFD in our text is counted."""

    def reference(data: bytes) -> Extracted:
        return Extracted(("Supply current 13 mA 0x2420",), "pdftotext", ())

    def read(data: bytes) -> Extracted:
        return Extracted(("Supply current 13 mA 0�2420",), "builtin", ("a warning",))

    result = pe.compare(DATASHEET, read=read, reference=reference)
    assert result.recall == pytest.approx(4 / 5)
    assert result.precision == pytest.approx(4 / 6)
    assert result.number_recall == pytest.approx(1 / 2)
    assert (result.replaced, result.warnings) == (1, ("a warning",))


def test_compare_reports_an_engine_that_fails(tmp_path):
    """A file either engine cannot read is kept as an error row."""
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"not a pdf")
    result = pe.compare(broken, reference=same)
    assert result.error.startswith("cannot read the PDF")
    assert (result.recall, result.pages, result.reference_tokens) == (0.0, 0, 0)

    def refuses(data: bytes) -> Extracted:
        raise SourceError("pdftotext failed: boom")

    assert pe.compare(DATASHEET, reference=refuses).error == "reference: pdftotext failed: boom"


def test_default_engines_are_the_builtin_reader_and_pdftotext(monkeypatch):
    """read() asks for the built-in engine and reference() for pdftotext."""
    calls = []

    def extract_text(data, kind, engine):
        calls.append((data, kind, engine))
        return Extracted(("x",), engine, ())

    monkeypatch.setattr(pe.sources, "extract_text", extract_text)
    assert pe.read(b"%PDF").engine == "builtin"
    assert pe.reference(b"%PDF").engine == "pdftotext"
    assert calls == [(b"%PDF", "pdf", "builtin"), (b"%PDF", "pdf", "pdftotext")]


def test_corpus_finds_pdfs_once_each(tmp_path):
    """Identical copies count once; other files are ignored; the suffix ignores case."""
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "one.pdf").write_bytes(b"%PDF-1 one")
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "one-copy.pdf").write_bytes(b"%PDF-1 one")
    (tmp_path / "TWO.PDF").write_bytes(b"%PDF-1 two")
    (tmp_path / "notes.txt").write_text("x")
    assert [path.name for path in pe.corpus(tmp_path)] == ["TWO.PDF", "one.pdf"]


def result(name, tokens, recall, *, error="", seconds=1.0, warnings=(), pages=3):
    """A comparison row for summary and rendering tests."""
    return pe.Result(
        name=name,
        kilobytes=10,
        pages=pages,
        seconds=seconds,
        reference_tokens=tokens,
        recall=recall,
        precision=recall,
        number_recall=recall,
        replaced=2,
        warnings=warnings,
        error=error,
    )


def test_summary_averages_files_with_a_text_layer_and_lists_problems():
    """Means cover files whose reference has 50 tokens or more and that both engines read."""
    rows = [
        result("a.pdf", 1000, 1.0, seconds=0.5),
        result("b.pdf", 2000, 0.9, seconds=2.0, warnings=("glyphs",)),
        result("scan.pdf", 0, 0.0, warnings=("no text layer",)),
        result("bad.pdf", 0, 0.0, error="cannot read the PDF: x", pages=0),
    ]
    summary = pe.summarize(rows)
    assert summary["files"] == 4 and summary["measured"] == 2 and summary["pages"] == 9
    assert summary["recall"] == pytest.approx(0.95)
    assert summary["number_recall"] == pytest.approx(0.95)
    assert summary["slowest"] == {"name": "b.pdf", "seconds": 2.0}
    assert summary["warned"] == ["b.pdf", "scan.pdf"]
    assert summary["errors"] == ["bad.pdf"]
    assert summary["replaced"] == 8


def test_summary_of_nothing_is_zero():
    """An empty corpus gives zero means and no slowest file."""
    summary = pe.summarize([])
    assert (summary["recall"], summary["slowest"], summary["files"]) == (0.0, None, 0)


def test_render_writes_a_table_with_errors_and_warnings():
    """The Markdown report has the summary, one row per file and the warnings."""
    rows = [
        result("a.pdf", 1000, 0.987654, warnings=("1 of 9 glyphs on page 2 have no mapping",)),
        result("bad.pdf", 0, 0.0, error="cannot read the PDF: x", pages=0),
    ]
    text = pe.render(rows, pe.summarize(rows))
    assert "| File | KB | Pages | Seconds | Reference tokens |" in text
    assert "| a.pdf | 10 | 3 | 1.0 | 1000 | 0.988 | 0.988 | 0.988 | 2 |" in text
    assert "| bad.pdf | 10 | 0 | 1.0 | 0 | error | error | error | 2 |" in text
    assert "- a.pdf: 1 of 9 glyphs on page 2 have no mapping" in text
    assert "- bad.pdf: cannot read the PDF: x" in text
    assert "Mean token recall 0.988" in text
    clean = [result("a.pdf", 1000, 1.0)]
    assert "Warnings and errors" not in pe.render(clean, pe.summarize(clean))


def run_main(argv, monkeypatch, *, found="/usr/bin/pdftotext"):
    """Run main() with pdftotext present (or not) and a matching reference."""
    monkeypatch.setattr(pe.shutil, "which", lambda name: found)
    monkeypatch.setattr(pe, "reference", same)
    out, err = io.StringIO(), io.StringIO()
    return pe.main(argv, out, err), out.getvalue(), err.getvalue()


def test_main_writes_the_report_and_prints_it(tmp_path, monkeypatch):
    """main() reads the corpus, prints Markdown and writes --out."""
    report = tmp_path / "out" / "report.md"
    code, out, err = run_main([str(FIXTURES), "--out", str(report)], monkeypatch)
    assert (code, err) == (0, "")
    assert "reportlab-datasheet.pdf" in out
    assert report.read_text(encoding="utf-8") == out


def test_main_prints_json(monkeypatch):
    """--json prints the rows and the summary."""
    code, out, _ = run_main([str(FIXTURES), "--json"], monkeypatch)
    data = json.loads(out)
    assert code == 0 and data["summary"]["files"] == len(data["files"]) >= 2
    assert {"name", "recall", "warnings"} <= set(data["files"][0])


def test_main_needs_pdftotext_and_some_pdfs(tmp_path, monkeypatch):
    """Without the reference tool or without PDFs there is nothing to compare."""
    code, _, err = run_main([str(FIXTURES)], monkeypatch, found=None)
    assert code == 2 and "pdftotext" in err
    code, _, err = run_main([str(tmp_path)], monkeypatch)
    assert code == 2 and "no PDFs under" in err
