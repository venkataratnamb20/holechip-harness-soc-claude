#!/usr/bin/env python3
"""Aggregate every Phase 1 eval run into one summary report.

Usage::

    python3 evals/aggregate_phase1.py --runs evals/runs/round2 [--socs evals/socs]
                                      [--out evals/reports/phase1/summary-round2.md] [--json]

Runs are grouped by evaluation round (``evals/runs/round1``, ``round2``, ...),
so ``--runs`` names the round to summarise.

For each run folder that has a matching SoC folder, the aggregator re-scores
the run with :mod:`score_phase1` (so the summary always reflects the current
plugin and documents), then reads three files the eval runner wrote:

* ``comparison.md``: the spec sheet against the published ground truth; the
  column headed ``Verdict`` is counted as match / within 2x / off / missing /
  n/a.
* ``findings.md``: plugin defects; severities are counted once per finding
  line (``Severity: high``) or table row (a cell that is exactly ``high``).
* ``rubric.toml``: one table per skill or command with 1–5 scores.

Missing or unreadable files count as empty, so a half-finished run still
appears in the report.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from statistics import fmean
from typing import Any, TextIO

_EVALS = Path(__file__).resolve().parent
if str(_EVALS) not in sys.path:
    sys.path.insert(0, str(_EVALS))

import score_phase1  # noqa: E402

VERDICTS = ("match", "within 2x", "off", "missing", "n/a")
SEVERITIES = ("high", "medium", "low")
RUBRIC_DIMENSIONS = ("clarity", "completeness", "correctness", "adaptability", "output_quality")

# Ordered so that "n/a" is tried before shorter words could match inside it.
_VERDICT_PATTERNS = (
    ("n/a", re.compile(r"^n/?a\b")),
    ("within 2x", re.compile(r"^within\s*2\s*[x×]")),
    ("match", re.compile(r"^match")),
    ("missing", re.compile(r"^missing")),
    ("off", re.compile(r"^off\b")),
)
_SEVERITY_IN_LINE = re.compile(r"severity\W*(high|medium|low)\b", re.IGNORECASE)
# A list item that opens with the level, e.g. "1. **High — CLI ...**" or "- Low: ...".
# The level must be followed by a separator, so "- High quality templates" is not a finding.
_LEVEL_LED_ITEM = re.compile(
    r"^\s*(?:\d+[.)]|[-*+])\s+(high|medium|low)\s*[—–:\-.,(]", re.IGNORECASE
)


# --------------------------------------------------------------------- parsing


def _cells(line: str) -> list[str]:
    """Split one markdown table row into trimmed cells.

    Args:
        line: A line that starts with ``|``.

    Returns:
        The cell texts without the outer pipes.
    """
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _is_rule(cells: Sequence[str]) -> bool:
    """Tell whether a row is the ``| --- |`` alignment rule."""
    return all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells if cell)


def _plain(text: str) -> str:
    """Lower-case a cell and drop bold and italic markers."""
    return text.replace("*", "").replace("_", " ").strip().lower()


def normalise_verdict(raw: str) -> str:
    """Map a verdict cell onto a canonical verdict.

    Args:
        raw: The cell text, possibly bold or followed by a note.

    Returns:
        One of :data:`VERDICTS`, or ``"other"`` when nothing matches.
    """
    text = _plain(raw)
    return next((name for name, pattern in _VERDICT_PATTERNS if pattern.match(text)), "other")


def verdict_counts(markdown: str) -> dict[str, int]:
    """Count verdicts in every table that has a ``Verdict`` column.

    Args:
        markdown: The comparison document.

    Returns:
        A count for each verdict in :data:`VERDICTS` plus ``"other"``.
    """
    counts = dict.fromkeys((*VERDICTS, "other"), 0)
    column: int | None = None
    in_table = False
    for line in markdown.splitlines():
        if not line.lstrip().startswith("|"):
            column, in_table = None, False
            continue
        cells = _cells(line)
        if not in_table:
            # First row of a table: remember where its Verdict column is.
            lowered = [_plain(cell) for cell in cells]
            column = lowered.index("verdict") if "verdict" in lowered else None
            in_table = True
            continue
        if column is None or _is_rule(cells) or column >= len(cells):
            continue
        counts[normalise_verdict(cells[column])] += 1
    return counts


def severity_counts(markdown: str) -> dict[str, int]:
    """Count finding severities, once per line or table row.

    Args:
        markdown: The findings document.

    Returns:
        A count for each level in :data:`SEVERITIES`.
    """
    counts = dict.fromkeys(SEVERITIES, 0)
    for line in markdown.splitlines():
        level = _row_severity(line) if line.lstrip().startswith("|") else _line_severity(line)
        if level:
            counts[level] += 1
    return counts


def _row_severity(line: str) -> str | None:
    """Return the severity named by a table cell, if any."""
    return next((cell for cell in map(_plain, _cells(line)) if cell in SEVERITIES), None)


def _line_severity(line: str) -> str | None:
    """Return the severity of a prose finding line, if it names one.

    A line counts when the level follows the word "severity" or when a list
    item opens with the level.
    """
    plain = line.replace("*", "")
    found = _SEVERITY_IN_LINE.search(plain) or _LEVEL_LED_ITEM.match(plain)
    return found.group(1).lower() if found else None


def rubric_scores(text: str) -> dict[str, dict[str, float]]:
    """Read the numeric rubric dimensions of every skill table.

    Args:
        text: The ``rubric.toml`` content.

    Returns:
        ``{skill: {dimension: score}}``; empty when the TOML is invalid.
    """
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return {}
    return {
        skill: {k: float(v) for k, v in table.items() if k in RUBRIC_DIMENSIONS and _number(v)}
        for skill, table in data.items()
        if isinstance(table, dict)
    }


def _number(value: Any) -> bool:
    """Tell whether a TOML value is a real number (bool excluded)."""
    return isinstance(value, int | float) and not isinstance(value, bool)


def mean_rubric(runs: Iterable[Mapping[str, Mapping[str, float]]]) -> dict[str, dict[str, float]]:
    """Average rubric scores per skill and dimension across runs.

    Args:
        runs: One ``{skill: {dimension: score}}`` mapping per run.

    Returns:
        ``{skill: {dimension: mean}}`` over the runs that scored it.
    """
    pooled: dict[str, dict[str, list[float]]] = {}
    for run in runs:
        for skill, dims in run.items():
            for dim, score in dims.items():
                pooled.setdefault(skill, {}).setdefault(dim, []).append(score)
    return {
        skill: {dim: round(fmean(values), 2) for dim, values in dims.items()}
        for skill, dims in pooled.items()
    }


# ------------------------------------------------------------------------ runs


def _read(path: Path) -> str:
    """Read a text file, or return an empty string when it is missing."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def summarise_run(run_dir: Path, soc_dir: Path) -> dict[str, Any]:
    """Score one run and gather its comparison, findings and rubric.

    Args:
        run_dir: The run's project root.
        soc_dir: The matching eval-corpus folder.

    Returns:
        A JSON-ready summary keyed by ``id``, ``score``, ``verdicts``,
        ``severity`` and ``rubric``.
    """
    return {
        "id": run_dir.name,
        "score": score_phase1.score_run(run_dir, soc_dir),
        "verdicts": verdict_counts(_read(run_dir / "comparison.md")),
        "severity": severity_counts(_read(run_dir / "findings.md")),
        "rubric": rubric_scores(_read(run_dir / "rubric.toml")),
    }


def collect(runs_dir: Path, socs_dir: Path) -> list[dict[str, Any]]:
    """Summarise every run folder that has a matching SoC folder.

    Args:
        runs_dir: Folder holding one sub-folder per run.
        socs_dir: Folder holding one sub-folder per SoC.

    Returns:
        Run summaries sorted by run id.
    """
    pairs = (
        (run, socs_dir / run.name)
        for run in sorted(runs_dir.iterdir())
        if run.is_dir() and (socs_dir / run.name / "ground_truth.toml").is_file()
    )
    return [summarise_run(run, soc) for run, soc in pairs]


# ---------------------------------------------------------------------- report


def _run_row(summary: Mapping[str, Any]) -> str:
    """Render one run as a row of the per-SoC table."""
    score = summary["score"]
    parts = score["components"]
    gates, cover = parts["gates"], parts["category_coverage"]
    verdicts, sev = summary["verdicts"], summary["severity"]
    accuracy = parts.get("accuracy")
    cells = [
        summary["id"],
        score["kind"],
        f"{score['score']:.1f}",
        f"{gates['passed']}/{gates['total']}",
        f"{cover['ratio']:.0%}",
        f"{accuracy['ratio']:.0%}" if accuracy else "—",
        str(parts["evidence"]["defects"]),
        f"{parts['trace']['ratio']:.2f}",
        " / ".join(str(verdicts[v]) for v in VERDICTS),
        " / ".join(str(sev[s]) for s in SEVERITIES),
    ]
    return "| " + " | ".join(cells) + " |"


def _overall(dims: Mapping[str, float]) -> float:
    """Mean of a skill's dimension scores (0 when it has none)."""
    return fmean(dims.values()) if dims else 0.0


def _rubric_rows(means: Mapping[str, Mapping[str, float]]) -> list[str]:
    """Render the per-skill rubric means, weakest skills first."""
    ordered = sorted(means.items(), key=lambda item: (_overall(item[1]), item[0]))
    rows = []
    for skill, dims in ordered:
        scores = [f"{dims[d]:.1f}" if d in dims else "—" for d in RUBRIC_DIMENSIONS]
        rows.append("| " + " | ".join([skill, *scores, f"{_overall(dims):.2f}"]) + " |")
    return rows


def _bullets(label_items: Iterable[tuple[str, Sequence[str]]]) -> list[str]:
    """Render ``- label: a, b`` bullets for the non-empty item lists."""
    lines = [f"- {label}: " + ", ".join(items) for label, items in label_items if items]
    return lines or ["None."]


def render_markdown(summaries: Sequence[Mapping[str, Any]]) -> str:
    """Render the summary report.

    Args:
        summaries: Run summaries from :func:`collect`.

    Returns:
        Markdown text.
    """
    lines = ["# Phase 1 evaluation summary", ""]
    if not summaries:
        return "\n".join([*lines, "No scored runs were found.", ""])
    components = [(s["id"], s["score"]["components"]) for s in summaries]
    lines += [
        "| Run | Kind | Score | Gate checks | Category coverage | Accuracy | Untagged numbers "
        "| Trace | Verdicts (match / 2x / off / missing / n/a) | Findings (H / M / L) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        *(_run_row(s) for s in summaries),
        "",
        f"Mean score: {fmean(s['score']['score'] for s in summaries):.1f} / 100.",
        "",
        "## Skill rubric",
        "",
        "Mean 1–5 scores across runs, weakest first.",
        "",
        "| Skill | " + " | ".join(RUBRIC_DIMENSIONS) + " | Overall |",
        "| --- |" + " --- |" * (len(RUBRIC_DIMENSIONS) + 1),
        *_rubric_rows(mean_rubric(s["rubric"] for s in summaries)),
        "",
        "## Failing gate checks",
        "",
        *_bullets((rid, c["gates"]["failing"]) for rid, c in components),
        "",
        "## Ground-truth categories missing from the spec sheet",
        "",
        *_bullets((rid, c["category_coverage"]["missing"]) for rid, c in components),
    ]
    return "\n".join([*lines, ""])


# ------------------------------------------------------------------------ main


def main(
    argv: Sequence[str] | None = None, stdout: TextIO | None = None, stderr: TextIO | None = None
) -> int:
    """Aggregate the runs from the command line.

    Args:
        argv: Arguments without the program name.
        stdout: Output stream (default ``sys.stdout``).
        stderr: Error stream (default ``sys.stderr``).

    Returns:
        0 on success, 2 on a usage error.
    """
    out, err = stdout or sys.stdout, stderr or sys.stderr
    parser = argparse.ArgumentParser(prog="aggregate_phase1", description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, required=True, help="one round: evals/runs/round2")
    parser.add_argument("--socs", type=Path, default=_EVALS / "socs")
    parser.add_argument("--out", type=Path, help="write the markdown report here")
    parser.add_argument("--json", action="store_true", help="print the summaries as JSON")
    args = parser.parse_args(argv)
    for folder in (args.runs, args.socs):
        if not folder.is_dir():
            err.write(f"aggregate_phase1: {folder} is not a directory\n")
            return 2
    summaries = collect(args.runs, args.socs)
    if args.json:
        out.write(json.dumps(summaries, indent=2) + "\n")
    elif args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(render_markdown(summaries), encoding="utf-8")
    else:
        out.write(render_markdown(summaries))
    return 0


if __name__ == "__main__":  # pragma: no cover - thin CLI entry point
    raise SystemExit(main())
