#!/usr/bin/env python3
"""Score one Phase 1 eval run against a SoC's published ground truth.

Usage::

    python3 evals/score_phase1.py <run-dir> <soc-dir> [--json] [--out REPORT.md]

``<run-dir>`` is a mini chip project produced by following ``/npu:init``,
``/npu:concept``, ``/npu:compete`` and ``/npu:requirements`` for the blind
brief in ``<soc-dir>/brief.md``; ``<soc-dir>/ground_truth.toml`` holds the
published facts (contract section 12).

The total score runs from 0 to 100 and is a weighted sum of five ratios,
each between 0 and 1:

==========================  ======  ===========================================
Component                   Weight  Ratio
==========================  ======  ===========================================
``gates``                   25      checks passed / checks run, over G0, G1, G2;
                                    a check whose input files are missing
                                    counts as failed (no vacuous passes)
``category_coverage``       10      ground-truth spec categories that appear in
                                    the run's spec-sheet Category column
``accuracy``                40      (match + 0.5 x within 2x) / (rows - n/a -
                                    post-concept rows), from the ``Verdict``
                                    column of ``<run-dir>/comparison.md``; 0 with
                                    a note when that file is missing
``evidence``                10      ``max(0, 1 - defects / 20)``: a defect is a
                                    number in prose without an ``[S#]``/``[A#]``
                                    tag on the same line; 0 when the run has no
                                    Phase 1 document
``trace``                   15      mean of: no dangling references; share of
                                    MRs covered; share of SPEC rows that trace
                                    to a REQ; share of Must REQs carried by a
                                    SPEC row or verified other than by Test
==========================  ======  ===========================================

Accuracy verdicts are normalised as in ``evals/aggregate_phase1.py``: a cell
(bold and italics removed, case ignored) that starts with ``match``,
``within 2x`` (also ``within-2x`` or ``2×``), ``off``, ``missing``, ``n/a``
or ``post-concept`` is that verdict, anything else is ``other`` (scores 0).
Post-concept rows are rows with the ``post-concept`` verdict, plus rows whose
``GT parameter`` equals (trimmed, case ignored) the ``parameter`` of a
ground-truth ``[[spec]]`` row marked ``post_concept = true``.

The evidence heuristic reads the Phase 1 documents (the generated
traceability matrix excluded) and skips table rows, headings, fenced code,
HTML comments, ``## Sources`` and ``## Assumptions`` sections and
``Revision``/``Date``/``Version`` lines. In a counted line it ignores evidence
tags, IDs, dates, URLs, inline code, stage and gate names and list numbers;
a *number* is a digit run not glued to a preceding letter or digit, so
``INT8`` or ``Gen3`` are names while ``3.8B`` or ``15 W`` are numbers.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TextIO

_LIB = Path(__file__).resolve().parents[1] / "lib"
sys.path[:0] = [] if str(_LIB) in sys.path else [str(_LIB)]

from npu_harness import checks, gates, ids, layout, trace  # noqa: E402
from npu_harness.layout import HEADERS, SPEC_CATEGORIES  # noqa: E402
from npu_harness.tables import (  # noqa: E402
    all_rows,
    find_tables,
    iter_tables,
    mask_ignored_lines,
)

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
WEIGHTS: Mapping[str, int] = {
    "gates": 25,
    "category_coverage": 10,
    "accuracy": 40,
    "evidence": 10,
    "trace": 15,
}
SCORED_GATES = ("G0", "G1", "G2")
EVIDENCE_ZERO_AT = 20
SPEC_PATH = "docs/requirements/target-spec-sheet.md"

_LABELS = {
    "gates": "Gate checks (G0-G2)",
    "category_coverage": "Spec-category coverage",
    "accuracy": "Spec value accuracy",
    "evidence": "Evidence tags",
    "trace": "Trace matrix health",
}
_SKIP_SECTIONS = ("Sources", "Assumptions")
_META_LINE = re.compile(r"^[\s>*_|-]*(Revision|Rev|Date|Version)\b", re.IGNORECASE)
_HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_LIST_NUMBER = re.compile(r"^\s*\d+[.)]\s+")
_NOISE = (
    re.compile(r"`[^`]*`"),
    re.compile(r"https?://\S+"),
    re.compile(r"\[[SA]\d+\]"),
    re.compile(r"\b\d{4}-\d{2}-\d{2}(?:T[\d:]+Z?)?\b"),
    re.compile(r"\b[SG]\d{1,2}\b"),
)
_NUMBER = re.compile(r"(?<![A-Za-z0-9_.\-/])\d+(?:[.,]\d+)*")
VERDICTS = ("match", "within 2x", "off", "missing", "n/a", "post-concept", "other")
_VERDICT_PATTERNS = (
    ("n/a", re.compile(r"^n/?a\b")),
    ("within 2x", re.compile(r"^within[\s-]*2\s*[x×]")),
    ("match", re.compile(r"^match")),
    ("missing", re.compile(r"^missing")),
    ("off", re.compile(r"^off\b")),
    ("post-concept", re.compile(r"^post[\s_-]*concept")),
)


class ScoreError(Exception):
    """Raised for a missing or malformed ground-truth file."""


@dataclass(frozen=True)
class GroundTruth:
    """The parts of ``ground_truth.toml`` the scorer uses.

    Attributes:
        name: SoC name from ``[meta]``.
        kind: ``npu`` or ``soc``.
        categories: Distinct spec categories, normalised to the contract's
            spelling where possible, in first-seen order.
        post_concept: Parameters (trimmed, lower case) of rows marked
            ``post_concept = true``.
        rows: ``(category, parameter, post_concept)`` for every ``[[spec]]``
            row in file order; the parameter is trimmed and lower case.
    """

    name: str
    kind: str
    categories: tuple[str, ...]
    post_concept: tuple[str, ...] = ()
    rows: tuple[tuple[str, str, bool], ...] = ()


# --------------------------------------------------------------------------
# Ground truth
# --------------------------------------------------------------------------


def _normalise_category(raw: str) -> str:
    """Map a category to the contract's spelling (case-insensitive)."""
    lookup = {c.lower(): c for c in SPEC_CATEGORIES}
    return lookup.get(raw.strip().lower(), raw.strip())


def parse_ground_truth(data: Mapping[str, Any]) -> GroundTruth:
    """Extract the scorer's view of parsed ``ground_truth.toml`` data.

    Args:
        data: Parsed TOML.

    Returns:
        The ground truth summary.
    """
    meta = data.get("meta", {})
    specs = data.get("spec", [])
    categories = tuple(
        dict.fromkeys(_normalise_category(str(s.get("category", ""))) for s in specs)
    )
    rows = tuple(
        (
            _normalise_category(str(s.get("category", ""))),
            str(s.get("parameter", "")).strip().lower(),
            s.get("post_concept") is True,
        )
        for s in specs
    )
    post = tuple(parameter for _, parameter, is_post in rows if is_post)
    return GroundTruth(str(meta.get("name", "")), str(meta.get("kind", "")), categories, post, rows)


def load_ground_truth(soc_dir: Path) -> GroundTruth:
    """Read ``<soc-dir>/ground_truth.toml``.

    Args:
        soc_dir: The SoC's eval-corpus folder.

    Returns:
        The ground truth summary.

    Raises:
        ScoreError: When the file is missing or is not valid TOML.
    """
    path = soc_dir / "ground_truth.toml"
    try:
        return parse_ground_truth(tomllib.loads(path.read_text(encoding="utf-8")))
    except OSError as exc:
        raise ScoreError(f"cannot read {path}: {exc}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ScoreError(f"{path} is not valid TOML: {exc}") from exc


# --------------------------------------------------------------------------
# Evidence-tag heuristic
# --------------------------------------------------------------------------


def untagged_numbers_in_line(line: str) -> int:
    """Count numbers in one prose line that has no evidence tag.

    Args:
        line: A prose line.

    Returns:
        0 when the line carries an ``[S#]``/``[A#]`` tag, else the number
        of standalone numbers after removing IDs, dates, URLs, inline code,
        stage/gate names and a leading list number.
    """
    if ids.has_evidence_tag(line):
        return 0
    text = _LIST_NUMBER.sub("", line)
    for pattern in _NOISE:
        text = pattern.sub(" ", text)
    for found in ids.find_ids(text):
        text = text.replace(found, " ")
    return len(_NUMBER.findall(text))


def untagged_numbers(text: str) -> tuple[tuple[int, int], ...]:
    """Find prose lines with untagged numbers in one document.

    Args:
        text: Markdown document.

    Returns:
        ``(line number, count)`` for each defective line.
    """
    defects: list[tuple[int, int]] = []
    skipping = False
    for number, line in enumerate(mask_ignored_lines(text), start=1):
        heading = _HEADING.match(line)
        if heading:
            skipping = len(heading.group(1)) == 2 and heading.group(2) in _SKIP_SECTIONS
            continue
        stripped = line.strip()
        if skipping or stripped.startswith("|") or _META_LINE.match(line):
            continue
        count = untagged_numbers_in_line(stripped)
        if count:
            defects.append((number, count))
    return tuple(defects)


def evidence_defects(run_dir: Path) -> dict[str, int]:
    """Count untagged numbers per Phase 1 document of a run.

    Args:
        run_dir: The run's project root.

    Returns:
        Path to defect count, for documents with at least one defect.
    """
    found: dict[str, int] = {}
    for rel in layout.for_project(run_dir).documents():
        path = run_dir / rel
        if path.is_file():
            total = sum(count for _, count in untagged_numbers(path.read_text(encoding="utf-8")))
            if total:
                found[rel] = total
    return found


def phase1_document_count(run_dir: Path) -> int:
    """Count the Phase 1 documents a run holds.

    Args:
        run_dir: The run's project root.

    Returns:
        How many of the contract's Phase 1 Markdown documents (in the run's
        layout) exist.
    """
    return sum((run_dir / rel).is_file() for rel in layout.for_project(run_dir).documents())


def evidence_ratio(defects: int) -> float:
    """Convert a defect count to a 0-1 ratio.

    Args:
        defects: Untagged numbers in the run.

    Returns:
        ``max(0, 1 - defects / 20)``.
    """
    return max(0.0, 1.0 - defects / EVIDENCE_ZERO_AT)


# --------------------------------------------------------------------------
# Components
# --------------------------------------------------------------------------


def _inputs_present(gate: gates.GateDef, check_id: str, snap: checks.Snapshot) -> bool:
    """Return True when every file a check reads exists (so a pass is not vacuous)."""
    spec = checks.REGISTRY[check_id]
    needed = gate.artifacts if spec.scoped else tuple(snap.layout.path(key) for key in spec.reads)
    return all(path in snap.files for path in needed)


def gate_results(run_dir: Path, plugin_root: Path = PLUGIN_ROOT) -> dict[str, Any]:
    """Run the G0, G1 and G2 checks on a run.

    Args:
        run_dir: The run's project root.
        plugin_root: Plugin root (schemas and default gates).

    Returns:
        ``ratio``, ``passed``, ``total`` and ``failing`` (``"G1/mrd_valid"``).
        A check whose input files are missing counts as failed.
    """
    defs = [g for g in gates.read_gates(run_dir, plugin_root) if g.id in SCORED_GATES]
    snap = checks.read_snapshot(run_dir, plugin_root, tuple(a for g in defs for a in g.artifacts))
    results = [
        (
            g.id,
            r
            if _inputs_present(g, r.id, snap)
            else gates.CheckResult(r.id, False, "inputs missing"),
        )
        for g in defs
        for r in gates.run_gate(g, snap)
    ]
    passed = sum(r.passed for _, r in results)
    return {
        "ratio": passed / len(results) if results else 0.0,
        "passed": passed,
        "total": len(results),
        "failing": [f"{gid}/{r.id}" for gid, r in results if not r.passed],
    }


def spec_categories(run_dir: Path) -> tuple[str, ...]:
    """Return the distinct Category values of a run's target spec sheet.

    Args:
        run_dir: The run's project root.

    Returns:
        Categories in first-seen order (empty when the sheet is missing).
    """
    path = run_dir / SPEC_PATH
    if not path.is_file():
        return ()
    header = HEADERS["spec"]
    rows = all_rows(find_tables(path.read_text(encoding="utf-8"), header))
    column = header.index("Category")
    return tuple(dict.fromkeys(_normalise_category(row[column]) for row in rows))


def category_coverage(run_dir: Path, truth: GroundTruth) -> dict[str, Any]:
    """Compare spec-sheet categories with the ground truth's categories.

    Args:
        run_dir: The run's project root.
        truth: The ground truth.

    Returns:
        ``ratio``, ``covered`` and ``missing`` (ratio 1.0 when the ground
        truth lists no categories).
    """
    present = set(spec_categories(run_dir))
    covered = [c for c in truth.categories if c in present]
    missing = [c for c in truth.categories if c not in present]
    ratio = len(covered) / len(truth.categories) if truth.categories else 1.0
    return {"ratio": ratio, "covered": covered, "missing": missing}


def _share(good: int, total: int, empty: float) -> float:
    """Return ``good / total``, or ``empty`` when there is nothing to count."""
    return good / total if total else empty


def trace_health(run_dir: Path) -> dict[str, Any]:
    """Score the MR -> PR -> REQ -> SPEC trace of a run.

    Args:
        run_dir: The run's project root.

    Returns:
        ``ratio`` (mean of four sub-scores; 0 when no MRD, PRD, SRS or spec
        sheet rows exist) and the raw counts.
    """
    sources = trace.sources_for(layout.for_project(run_dir))
    docs = {
        s.path: (run_dir / s.path).read_text(encoding="utf-8")
        for s in sources
        if (run_dir / s.path).is_file()
    }
    report = trace.build_report(trace.collect_nodes(docs, sources))
    kinds = {k: [n for n in report.nodes if n.kind == k] for k in trace.KINDS}
    musts = [n for n in kinds["REQ"] if n.priority == "Must"]
    parts = (
        0.0 if report.dangling else 1.0,
        _share(len(kinds["MR"]) - len(report.uncovered), len(kinds["MR"]), 0.0),
        _share(len(kinds["SPEC"]) - len(report.orphan_specs), len(kinds["SPEC"]), 0.0),
        _share(len(musts) - len(report.untraced_must_reqs), len(musts), 1.0),
    )
    return {
        "ratio": sum(parts) / len(parts) if report.nodes else 0.0,
        "dangling": len(report.dangling),
        "uncovered_mrs": list(report.uncovered),
        "orphan_specs": list(report.orphan_specs),
        "untraced_must_reqs": list(report.untraced_must_reqs),
    }


def total_score(ratios: Mapping[str, float]) -> float:
    """Combine component ratios into the 0-100 score.

    Args:
        ratios: Component name to ratio (0-1).

    Returns:
        The weighted sum, rounded to two decimals.
    """
    return round(sum(WEIGHTS[name] * ratios[name] for name in WEIGHTS), 2)


def _plain(text: str) -> str:
    """Lower-case a cell and drop bold and italic markers."""
    return text.replace("*", "").replace("_", " ").strip().lower()


def normalise_verdict(raw: str) -> str:
    """Map a verdict cell onto a canonical verdict.

    Args:
        raw: The cell text, possibly bold or followed by a note.

    Returns:
        One of :data:`VERDICTS` (``"other"`` when nothing matches).
    """
    text = raw.replace("*", "").strip().lower()
    return next((name for name, pattern in _VERDICT_PATTERNS if pattern.match(text)), "other")


def _column(header: Sequence[str], names: Sequence[str]) -> int | None:
    """Return the index of the first header that matches one of ``names``."""
    found = [h for h in names if h in header]
    return header.index(found[0]) if found else None


def comparison_entries(markdown: str) -> tuple[tuple[str, str, str], ...]:
    """Return ``(GT category, GT parameter, verdict)`` for every Verdict-table row.

    Args:
        markdown: The ``comparison.md`` text.

    Returns:
        One triple per data row; category or parameter is ``""`` when the
        table has no such column. A table with a Verdict column but neither a
        (GT) parameter nor a (GT) category column, such as a summary
        ``| Verdict | Count |`` table, is not a comparison table and is skipped.
    """
    entries: list[tuple[str, str, str]] = []
    for table in iter_tables(markdown):
        header = [_plain(cell) for cell in table.header]
        if "verdict" not in header:
            continue
        verdict_at = header.index("verdict")
        cat_at = _column(header, ("gt category", "category"))
        param_at = _column(header, ("gt parameter", "parameter"))
        if cat_at is None and param_at is None:
            continue
        for row in table.rows:
            category = row[cat_at] if cat_at is not None else ""
            parameter = row[param_at] if param_at is not None else ""
            entries.append((category, parameter, normalise_verdict(row[verdict_at])))
    return tuple(entries)


def comparison_rows(markdown: str) -> tuple[tuple[str, str], ...]:
    """Return ``(GT parameter, verdict)`` for every row of every Verdict table.

    Args:
        markdown: The ``comparison.md`` text.

    Returns:
        One pair per data row; the parameter is ``""`` when the table has no
        ``GT parameter`` (or ``Parameter``) column.
    """
    return tuple((parameter, verdict) for _, parameter, verdict in comparison_entries(markdown))


def positions_align(
    entries: Sequence[tuple[str, str, str]], truth_rows: Sequence[tuple[str, str, bool]]
) -> bool:
    """Tell whether comparison rows map one-to-one, in order, onto ground truth.

    Runners list one comparison row per ground-truth row in file order but
    often reword the parameter. Equal length and an identical category
    sequence (case-insensitive) make the positional mapping safe.

    Args:
        entries: ``comparison_entries`` output.
        truth_rows: ``GroundTruth.rows``.

    Returns:
        True when rows may be matched by position.
    """
    return len(entries) == len(truth_rows) and all(
        _normalise_category(entry[0]).lower() == row[0].lower()
        for entry, row in zip(entries, truth_rows, strict=True)
    )


def accuracy(run_dir: Path, truth: GroundTruth) -> dict[str, Any]:
    """Score the spec values from the run's ``comparison.md``.

    Args:
        run_dir: The run's project root.
        truth: The ground truth (its ``post_concept`` parameters are excluded).

    Returns:
        ``ratio``, ``counts`` per verdict, ``scored_rows``, ``matching``
        (``"name"`` or ``"name+position"``: how post-concept rows were found)
        and, when the ratio cannot be computed, a ``note``.
    """
    path = run_dir / "comparison.md"
    if not path.is_file():
        return {"ratio": 0.0, "note": "comparison.md is missing", "counts": {}, "scored_rows": 0}
    entries = comparison_entries(path.read_text(encoding="utf-8"))
    post_names = set(truth.post_concept)
    by_position = positions_align(entries, truth.rows)
    post_flags = [row[2] for row in truth.rows] if by_position else [False] * len(entries)
    labelled = [
        "post-concept"
        if verdict != "n/a" and (param.strip().lower() in post_names or is_post)
        else verdict
        for (_, param, verdict), is_post in zip(entries, post_flags, strict=True)
    ]
    counts = {verdict: labelled.count(verdict) for verdict in VERDICTS}
    scored = len(labelled) - counts["n/a"] - counts["post-concept"]
    result: dict[str, Any] = {
        "counts": counts,
        "scored_rows": scored,
        "matching": "name+position" if by_position else "name",
    }
    if scored <= 0:
        return {"ratio": 0.0, "note": "no comparison rows to score"} | result
    return {"ratio": (counts["match"] + 0.5 * counts["within 2x"]) / scored} | result


def score_run(run_dir: Path, soc_dir: Path, plugin_root: Path = PLUGIN_ROOT) -> dict[str, Any]:
    """Score one run.

    Args:
        run_dir: The run's project root.
        soc_dir: The SoC's eval-corpus folder.
        plugin_root: Plugin root.

    Returns:
        JSON-ready result with ``score``, ``weights`` and ``components``.
    """
    truth = load_ground_truth(soc_dir)
    defects = evidence_defects(run_dir)
    total_defects = sum(defects.values())
    evidence: dict[str, Any] = {
        "ratio": evidence_ratio(total_defects),
        "defects": total_defects,
        "by_file": defects,
    }
    if not phase1_document_count(run_dir):
        evidence |= {"ratio": 0.0, "note": "no Phase 1 documents"}
    components = {
        "gates": gate_results(run_dir, plugin_root),
        "category_coverage": category_coverage(run_dir, truth),
        "accuracy": accuracy(run_dir, truth),
        "evidence": evidence,
        "trace": trace_health(run_dir),
    }
    return {
        "run": str(run_dir),
        "soc": truth.name,
        "kind": truth.kind,
        "score": total_score({k: v["ratio"] for k, v in components.items()}),
        "weights": dict(WEIGHTS),
        "components": components,
    }


def _accuracy_line(result: Mapping[str, Any]) -> str:
    """Describe the accuracy component in one bullet."""
    if "note" in result:
        return f"- Accuracy: {result['note']}."
    counts = result["counts"]
    return (
        f"- Accuracy: {counts['match']} match, {counts['within 2x']} within 2x "
        f"over {result['scored_rows']} scored rows."
    )


def render_markdown(result: Mapping[str, Any]) -> str:
    """Render a scored run as a Markdown summary.

    Args:
        result: Output of :func:`score_run`.

    Returns:
        The Markdown text.
    """
    comps = result["components"]
    lines = [
        f"# Phase 1 eval: {result['soc']}",
        "",
        f"Run: `{result['run']}`. Score: **{result['score']:.1f} / 100**.",
        "",
        "| Component | Weight | Ratio | Points |",
        "| --- | --- | --- | --- |",
    ]
    for name, weight in result["weights"].items():
        ratio = comps[name]["ratio"]
        lines.append(f"| {_LABELS[name]} | {weight} | {ratio:.2f} | {weight * ratio:.1f} |")
    gate = comps["gates"]
    cover = comps["category_coverage"]
    lines += [
        "",
        f"- Gate checks: {gate['passed']}/{gate['total']} pass.",
        f"- Failing checks: {', '.join(gate['failing']) or 'none'}.",
        f"- Covered categories: {', '.join(cover['covered']) or 'none'}.",
        f"- Missing categories: {', '.join(cover['missing']) or 'none'}.",
        _accuracy_line(comps["accuracy"]),
        f"- Untagged numbers: {comps['evidence']['defects']}"
        + "".join(f"; {path}: {n}" for path, n in comps["evidence"]["by_file"].items())
        + ".",
        f"- Trace: {comps['trace']['dangling']} dangling, "
        f"{len(comps['trace']['uncovered_mrs'])} uncovered MR, "
        f"{len(comps['trace']['orphan_specs'])} orphan SPEC.",
    ]
    return "\n".join(lines) + "\n"


def main(
    argv: Sequence[str] | None = None, stdout: TextIO | None = None, stderr: TextIO | None = None
) -> int:
    """Score a run from the command line.

    Args:
        argv: ``<run-dir> <soc-dir> [--json] [--out PATH]``.
        stdout: Output stream (``sys.stdout`` when None).
        stderr: Error stream (``sys.stderr`` when None).

    Returns:
        0 on success, 2 on a usage error or unreadable input.
    """
    out, err = stdout or sys.stdout, stderr or sys.stderr
    parser = argparse.ArgumentParser(prog="score_phase1", description=__doc__.splitlines()[0])
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("soc_dir", type=Path)
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    parser.add_argument("--out", type=Path, help="also write the Markdown summary here")
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 2
    for folder in (args.run_dir, args.soc_dir):
        if not folder.is_dir():
            err.write(f"score_phase1: {folder} is not a directory\n")
            return 2
    try:
        result = score_run(args.run_dir, args.soc_dir)
    except ScoreError as exc:
        err.write(f"score_phase1: {exc}\n")
        return 2
    markdown = render_markdown(result)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(markdown, encoding="utf-8")
    out.write(json.dumps(result, indent=2) + "\n" if args.json else markdown)
    return 0


if __name__ == "__main__":
    sys.exit(main())
