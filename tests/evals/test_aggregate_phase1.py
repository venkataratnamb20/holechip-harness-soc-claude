"""Tests for the Phase 1 eval aggregator (evals/aggregate_phase1.py)."""

from __future__ import annotations

import io
import json
import shutil
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from evals import aggregate_phase1 as ag

ROOT = Path(__file__).resolve().parents[2]
GOOD = ROOT / "tests" / "fixtures" / "phase1_good"

COMPARISON = """# Comparison

| GT category | GT parameter | GT value | Our SPEC | Our value | Verdict | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| Compute | MACs | 64 | SPEC-001 | 64 | **Match** | same |
| Clock | Clock | 1 GHz | SPEC-002 | 600 MHz | within 2x | lower |
| Area | Area | 1 mm2 | — | — | missing | not specified |
| Power | Power | 1 W | SPEC-003 | 10 W | Off (10x) | too high |
| Debug | JTAG | yes | — | — | n/a | not in scope |
"""

RUBRIC = """
[product-ideation]
clarity = 4
completeness = 5
correctness = 4
adaptability = 3
output_quality = 4
comment = "good"

[concept]
clarity = 2
completeness = 3
correctness = 3
adaptability = 2
output_quality = 3
"""

FINDINGS = """# Findings

1. **Severity: high** — the spec template header is wrong.
2. Severity: Medium. Unclear step.

| # | Severity | Component | Finding |
| --- | --- | --- | --- |
| 3 | low | skill | typo |
| 4 | **High** | CLI | crash |

## Worked well
- High quality templates (not a finding line).
"""

GROUND_TRUTH = """
[meta]
name = "Demo NPU"
kind = "npu"

[[spec]]
category = "Compute"
parameter = "MACs"
value = "64"
unit = "MACs"
source = "https://example.org"
"""


@pytest.fixture
def layout(tmp_path: Path) -> tuple[Path, Path]:
    """Build an evals tree with one scored run and its SoC folder."""
    runs, socs = tmp_path / "runs", tmp_path / "socs"
    run = runs / "demo"
    shutil.copytree(GOOD, run)
    (run / "comparison.md").write_text(COMPARISON, encoding="utf-8")
    (run / "rubric.toml").write_text(RUBRIC, encoding="utf-8")
    (run / "findings.md").write_text(FINDINGS, encoding="utf-8")
    (socs / "demo").mkdir(parents=True)
    (socs / "demo" / "ground_truth.toml").write_text(GROUND_TRUTH, encoding="utf-8")
    (runs / "orphan").mkdir()  # a run without a SoC folder is skipped
    return runs, socs


# ---------------------------------------------------------------- verdicts


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Match", "match"),
        ("**Match**", "match"),
        ("within 2x", "within 2x"),
        ("Within 2× (lower)", "within 2x"),
        ("missing", "missing"),
        ("Off (10x)", "off"),
        ("n/a", "n/a"),
        ("N/A — out of scope", "n/a"),
        ("partial", "other"),
        ("", "other"),
    ],
)
def test_normalise_verdict(raw: str, expected: str) -> None:
    """Verdict cells map onto the five canonical verdicts or 'other'."""
    assert ag.normalise_verdict(raw) == expected


@given(
    verdict=st.sampled_from(["match", "within 2x", "off", "missing", "n/a"]),
    upper=st.booleans(),
    bold=st.booleans(),
    tail=st.sampled_from(["", " (see note)", " — reason"]),
)
def test_normalise_verdict_ignores_case_bold_and_tail(
    verdict: str, upper: bool, bold: bool, tail: str
) -> None:
    """Case, bold markers and trailing notes never change the verdict."""
    text = verdict.upper() if upper else verdict
    text = f"**{text}**" if bold else text
    assert ag.normalise_verdict(text + tail) == verdict


def test_verdict_counts_reads_the_verdict_column() -> None:
    """Counts come from the column headed 'Verdict', in every row."""
    counts = ag.verdict_counts(COMPARISON)
    assert counts == {"match": 1, "within 2x": 1, "off": 1, "missing": 1, "n/a": 1, "other": 0}


def test_verdict_counts_without_a_verdict_table() -> None:
    """A file with no verdict column yields all zeros."""
    assert sum(ag.verdict_counts("no table here").values()) == 0


# ---------------------------------------------------------------- findings


def test_severity_counts_lines_and_tables() -> None:
    """Severity is counted once per finding line or table row."""
    assert ag.severity_counts(FINDINGS) == {"high": 2, "medium": 1, "low": 1}


def test_severity_counts_list_items_led_by_level() -> None:
    """Numbered or bulleted findings that open with the level are counted."""
    text = (
        "1. **High — CLI, skill — no soft-IP path.** details\n"
        "2. **Medium — skill — no as-of date.**\n"
        "- Low: typo in template\n"
        "3. **Info — recognition.** not a severity we count\n"
        "Plain prose mentioning high quality is ignored.\n"
    )
    assert ag.severity_counts(text) == {"high": 1, "medium": 1, "low": 1}


def test_severity_counts_empty() -> None:
    """No findings means zero everywhere."""
    assert ag.severity_counts("") == {"high": 0, "medium": 0, "low": 0}


# ---------------------------------------------------------------- rubric


def test_rubric_scores_keeps_numeric_dimensions_only() -> None:
    """Comments and unknown keys are dropped; numbers are kept per skill."""
    scores = ag.rubric_scores(RUBRIC)
    assert scores["product-ideation"]["clarity"] == 4
    assert "comment" not in scores["product-ideation"]
    assert scores["concept"]["adaptability"] == 2


def test_rubric_scores_invalid_toml_is_empty() -> None:
    """Broken TOML gives no scores rather than an exception."""
    assert ag.rubric_scores("[unclosed") == {}


def test_mean_rubric_across_runs() -> None:
    """Per-skill means average every run that scored the skill."""
    merged = ag.mean_rubric([{"a": {"clarity": 4}}, {"a": {"clarity": 2}, "b": {"clarity": 5}}])
    assert merged == {"a": {"clarity": 3.0}, "b": {"clarity": 5.0}}


@given(st.lists(st.integers(min_value=1, max_value=5), min_size=1, max_size=8))
def test_mean_rubric_is_bounded(values: list[int]) -> None:
    """A mean of 1–5 scores stays within 1–5."""
    merged = ag.mean_rubric([{"s": {"clarity": v}} for v in values])
    assert 1 <= merged["s"]["clarity"] <= 5


# ---------------------------------------------------------------- runs


def test_summarise_run_combines_all_sources(layout: tuple[Path, Path]) -> None:
    """A run summary has the score, verdicts, severities and rubric."""
    runs, socs = layout
    summary = ag.summarise_run(runs / "demo", socs / "demo")
    assert summary["id"] == "demo"
    assert 0 <= summary["score"]["score"] <= 100
    assert summary["verdicts"]["match"] == 1
    assert summary["severity"]["high"] == 2
    assert summary["rubric"]["concept"]["clarity"] == 2


def test_summarise_run_tolerates_missing_files(layout: tuple[Path, Path]) -> None:
    """Missing comparison, rubric and findings files count as empty."""
    runs, socs = layout
    for name in ("comparison.md", "rubric.toml", "findings.md"):
        (runs / "demo" / name).unlink()
    summary = ag.summarise_run(runs / "demo", socs / "demo")
    assert sum(summary["verdicts"].values()) == 0
    assert summary["rubric"] == {}


def test_collect_skips_runs_without_a_soc(layout: tuple[Path, Path]) -> None:
    """Only runs with a matching SoC folder are summarised."""
    runs, socs = layout
    assert [s["id"] for s in ag.collect(runs, socs)] == ["demo"]


def test_render_markdown_has_the_report_sections(layout: tuple[Path, Path]) -> None:
    """The report shows the per-SoC table, rubric means and failing checks."""
    runs, socs = layout
    text = ag.render_markdown(ag.collect(runs, socs))
    assert "| demo |" in text
    assert "## Skill rubric" in text
    assert "## Failing gate checks" in text


def _synthetic(accuracy: dict | None) -> dict:
    """Build a minimal run summary, optionally with an accuracy component."""
    components = {
        "gates": {"ratio": 1.0, "passed": 18, "total": 18, "failing": []},
        "category_coverage": {"ratio": 1.0, "covered": [], "missing": []},
        "evidence": {"ratio": 1.0, "defects": 0, "by_file": {}},
        "trace": {"ratio": 1.0},
    }
    if accuracy is not None:
        components["accuracy"] = accuracy
    return {
        "id": "synthetic",
        "score": {"kind": "npu", "score": 80.0, "components": components},
        "verdicts": dict.fromkeys((*ag.VERDICTS, "other"), 0),
        "severity": dict.fromkeys(ag.SEVERITIES, 0),
        "rubric": {},
    }


def test_render_markdown_shows_accuracy_when_scored() -> None:
    """The accuracy column shows the scorer's ratio as a percentage."""
    text = ag.render_markdown([_synthetic({"ratio": 0.625})])
    assert "| Accuracy |" in text
    assert "| 62% |" in text or "| 63% |" in text


def test_render_markdown_marks_missing_accuracy() -> None:
    """Runs scored before the accuracy component show a dash."""
    text = ag.render_markdown([_synthetic(None)])
    assert "| — |" in text


def test_render_markdown_with_no_runs() -> None:
    """An empty collection still renders a valid report."""
    assert "No scored runs" in ag.render_markdown([])


# ---------------------------------------------------------------- main


def test_main_writes_markdown(layout: tuple[Path, Path], tmp_path: Path) -> None:
    """--out writes the markdown report and exits 0."""
    runs, socs = layout
    out = tmp_path / "report.md"
    argv = ["--runs", str(runs), "--socs", str(socs), "--out", str(out)]
    assert ag.main(argv, stdout=io.StringIO()) == 0
    assert "| demo |" in out.read_text(encoding="utf-8")


def test_main_prints_json(layout: tuple[Path, Path]) -> None:
    """--json prints the summaries as JSON."""
    runs, socs = layout
    buffer = io.StringIO()
    assert ag.main(["--runs", str(runs), "--socs", str(socs), "--json"], stdout=buffer) == 0
    assert json.loads(buffer.getvalue())[0]["id"] == "demo"


def test_main_prints_markdown_by_default(layout: tuple[Path, Path]) -> None:
    """Without --out or --json the report goes to stdout."""
    runs, socs = layout
    buffer = io.StringIO()
    assert ag.main(["--runs", str(runs), "--socs", str(socs)], stdout=buffer) == 0
    assert buffer.getvalue().startswith("# Phase 1 evaluation summary")


@pytest.mark.parametrize("already_on_path", [False, True])
def test_module_adds_evals_folder_to_sys_path(
    monkeypatch: pytest.MonkeyPatch, already_on_path: bool
) -> None:
    """Loading the aggregator leaves evals/ on sys.path exactly once."""
    import importlib.util
    import sys

    evals = str(ROOT / "evals")
    base = [p for p in sys.path if p != evals]
    monkeypatch.setattr(sys, "path", [evals, *base] if already_on_path else base)
    spec = importlib.util.spec_from_file_location("agg_reload", ROOT / "evals/aggregate_phase1.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "agg_reload", module)
    spec.loader.exec_module(module)
    assert sys.path.count(evals) == 1
    assert callable(module.collect)


def test_main_requires_runs_folder() -> None:
    """--runs has no default: runs are grouped by round, so the caller names one."""
    with pytest.raises(SystemExit) as raised:
        ag.main([], stdout=io.StringIO(), stderr=io.StringIO())
    assert raised.value.code == 2


def test_main_rejects_missing_folder(tmp_path: Path) -> None:
    """A runs folder that does not exist is a usage error."""
    err = io.StringIO()
    code = ag.main(["--runs", str(tmp_path / "nope"), "--socs", str(tmp_path)], stderr=err)
    assert code == 2
    assert "not a directory" in err.getvalue()
