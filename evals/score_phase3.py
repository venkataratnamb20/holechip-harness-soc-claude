#!/usr/bin/env python3
"""Score Phase 3 (design: S6 RTL, S7 verification, S8 DFT) chip projects out of 100.

Usage::

    python3 evals/score_phase3.py PROJECT_DIR [PROJECT_DIR ...] [--json] [--out REPORT.md]

Each ``PROJECT_DIR`` is a chip project that has worked through main stage 3
(Phase 3 contract §12). Its score is a weighted sum of six ratios, each between
0 and 1; a ratio whose denominator is 0 is 0 (no vacuous passes). G5 judges the
``pilot`` target and the pilot blocks of an open-shuttle pilot, else the
``production`` target and every block (:mod:`npu_harness.designchecks`); every
component below reads the latest fresh ``npu-eda`` run of each kind and judged
target.

============  ======  ===========================================================
Component     Weight  Ratio
============  ======  ===========================================================
``gates``     40      G5 checks passed / run, with the plugin's gate definitions
                      merged with the project's; a check whose stage-3 input
                      files are missing counts as failed
``tests``     15      tests that pass / tests run, in the judged targets' sim
                      runs
``s6_rows``   15      VP rows with Stage ``S6`` on a judged block that have a
                      ``Pass`` test row / such VP rows; when the plan has no
                      such row: judged blocks with a ``Pass`` cocotb test the
                      latest fresh sim run passed / judged blocks
``clean``     15      ``max(0, 1 - unwaived / 10)``; *unwaived* counts the lint
                      findings and DFT-rule errors without an ``Approved``
                      waiver; 0 without a lint or dftcheck run
``tile``      10      open-shuttle pilot: ``min(1, limit / area)`` of the
                      synthesis run, where *limit* is the tile area less the
                      ``tile_area_headroom_pct`` headroom; other projects: 1
                      with a synthesis run of the production target; 0 without
                      a run
``waivers``   5       ``max(0, 1 - per_kloc / 20)``; *per_kloc* is the
                      ``Approved`` waivers per thousand non-blank lines of the
                      judged targets' RTL; 0 without RTL
============  ======  ===========================================================

Reported but not scored: the judged target and blocks, the tile fill, the RTL
line count and the run IDs read.

With several projects the report starts with a summary table and the mean
score. ``--json`` prints ``{"projects": [...], "mean": ...}``; every component
carries its ``numerator`` and ``denominator``.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from statistics import fmean
from types import MappingProxyType
from typing import Any, TextIO

_LIB = Path(__file__).resolve().parents[1] / "lib"
sys.path[:0] = [] if str(_LIB) in sys.path else [str(_LIB)]

from npu_harness import checks, designchecks, gates, ids, layout, rtlfiles, runs  # noqa: E402
from npu_harness.layout import PILOT_TARGET  # noqa: E402

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
WEIGHTS: Mapping[str, int] = {
    "gates": 40,
    "tests": 15,
    "s6_rows": 15,
    "clean": 15,
    "tile": 10,
    "waivers": 5,
}
SCORED_GATE = "G5"
FINDINGS_ZERO_AT = 10
WAIVERS_ZERO_AT = 20.0
_LABELS = {
    "gates": "Gate checks (G5)",
    "tests": "Tests passing",
    "s6_rows": "S6 VP rows with a passing test",
    "clean": "Unwaived lint and DFT findings",
    "tile": "Tile fit",
    "waivers": "Waivers per thousand RTL lines",
}
_SHORT = {
    "gates": "Gates",
    "tests": "Tests",
    "s6_rows": "S6 rows",
    "clean": "Clean",
    "tile": "Tile",
    "waivers": "Waivers",
}


# --------------------------------------------------------------------------
# Pure helpers
# --------------------------------------------------------------------------


def ratio_of(numerator: float, denominator: float) -> float:
    """Return a share, 0 when there is nothing to count.

    Args:
        numerator: Items that pass.
        denominator: Items counted.

    Returns:
        ``numerator / denominator``, or 0.0 when the denominator is 0.
    """
    return numerator / denominator if denominator else 0.0


def part(numerator: float, denominator: float, ratio: float | None = None) -> dict[str, Any]:
    """Describe one component with its counts.

    Args:
        numerator: Items that pass (or the count the ratio is derived from).
        denominator: Items counted.
        ratio: The ratio when it is not ``numerator / denominator``.

    Returns:
        ``{"ratio", "numerator", "denominator"}``.
    """
    found = ratio_of(numerator, denominator) if ratio is None else ratio
    return {"ratio": found, "numerator": numerator, "denominator": denominator}


def findings_ratio(unwaived: int) -> float:
    """Convert a count of unwaived findings to a 0-1 ratio.

    Args:
        unwaived: Lint findings and DFT errors without an Approved waiver.

    Returns:
        ``max(0, 1 - unwaived / 10)``.
    """
    return max(0.0, 1.0 - unwaived / FINDINGS_ZERO_AT)


def waiver_ratio(per_kloc: float) -> float:
    """Convert a waiver density to a 0-1 ratio.

    Args:
        per_kloc: Approved waivers per thousand RTL lines.

    Returns:
        ``max(0, 1 - per_kloc / 20)``.
    """
    return max(0.0, 1.0 - per_kloc / WAIVERS_ZERO_AT)


def total_score(ratios: Mapping[str, float]) -> float:
    """Combine component ratios into the 0-100 score.

    Args:
        ratios: Component name to ratio (0-1).

    Returns:
        The weighted sum, rounded to two decimals.
    """
    return round(sum(WEIGHTS[name] * ratios[name] for name in WEIGHTS), 2)


def mean_score(results: Sequence[Mapping[str, Any]]) -> float:
    """Return the mean score of several scored projects.

    Args:
        results: Outputs of :func:`score_project` (at least one).

    Returns:
        The mean, rounded to two decimals.
    """
    return round(fmean(result["score"] for result in results), 2)


# --------------------------------------------------------------------------
# Components (on a gate snapshot)
# --------------------------------------------------------------------------


def _inputs_present(gate: gates.GateDef, check_id: str, snap: checks.Snapshot) -> bool:
    """Return True when every stage-3 file a check needs exists (so a pass is not vacuous)."""
    spec = checks.REGISTRY[check_id]
    needed = gate.artifacts if spec.scoped else tuple(snap.layout.path(k) for k in spec.reads)
    # The tile files are inputs only for an open-shuttle pilot.
    return all(path in snap.files for path in checks.required_artifacts(needed, snap.files))


def gate_results(gate: gates.GateDef, snap: checks.Snapshot) -> dict[str, Any]:
    """Run the G5 checks.

    Args:
        gate: The G5 definition.
        snap: The project's snapshot.

    Returns:
        ``ratio``, ``numerator`` (checks passed), ``denominator`` (checks run)
        and ``failing`` (check ID to detail); a check whose inputs are missing
        counts as failed with the detail ``inputs missing``.
    """
    results = [
        r if _inputs_present(gate, r.id, snap) else gates.CheckResult(r.id, False, "inputs missing")
        for r in gates.run_gate(gate, snap)
    ]
    return {
        **part(sum(r.passed for r in results), len(results)),
        "failing": {r.id: r.detail for r in results if not r.passed},
    }


def _latest(snap: checks.Snapshot, kind: str) -> list[runs.RunRecord]:
    """Return the latest fresh run of a kind for each judged target that has one."""
    found = (designchecks.latest_run(snap, kind, t) for t in designchecks.judged_targets(snap))
    return [record for record in found if record is not None]


def _statuses(record: runs.RunRecord) -> list[str]:
    """Return the statuses of a sim run's tests."""
    tests = record.results.get("tests")
    return (
        [str(t.get("status")) for t in tests if isinstance(t, dict)]
        if isinstance(tests, list)
        else []
    )


def test_share(snap: checks.Snapshot) -> dict[str, Any]:
    """Score the tests that pass in the judged targets' sim runs.

    Args:
        snap: The project's snapshot.

    Returns:
        The component, with ``runs`` (the sim run IDs read).
    """
    latest = _latest(snap, "sim")
    statuses = [status for record in latest for status in _statuses(record)]
    ran = [s for s in statuses if s in ("pass", "fail")]
    return {**part(ran.count("pass"), len(ran)), "runs": [r.id for r in latest]}


def s6_share(snap: checks.Snapshot) -> dict[str, Any]:
    """Score the S6 VP rows of judged blocks that have a passing test.

    A plan written before Phase 3 may hold no ``S6`` row on a judged block.
    The component is then scored on what G5 ``tests_pass`` asks of every
    judged block instead: a ``Pass`` cocotb test that the latest fresh sim
    run passed (:func:`npu_harness.designchecks.tested_blocks`).

    Args:
        snap: The project's snapshot.

    Returns:
        The component, with ``basis`` (``S6 rows`` or ``judged blocks``) and
        ``uncovered`` (the VP IDs without a ``Pass`` test, or the judged
        blocks without a passing cocotb test).
    """
    plan = snap.files.get(snap.layout.path("verification_plan"), "")
    status = snap.files.get(snap.layout.path("verification_status"), "")
    judged = designchecks.judged_blocks(snap)
    rows = [r for r in checks._rows_of(plan, "vp") if r["Stage"] == "S6" and r["Block"] in judged]
    if not rows:
        tested = designchecks.tested_blocks(snap)
        untested = [block for block in judged if block not in tested]
        share = part(len(judged) - len(untested), len(judged))
        return {**share, "uncovered": untested, "basis": "judged blocks"}
    passing = {
        vp
        for row in checks._rows_of(status, "test")
        if row["Status"] == "Pass"
        for vp in ids.find_ids(row["VP"], ("VP",))
    }
    uncovered = [r["ID"] for r in rows if r["ID"] not in passing]
    share = part(len(rows) - len(uncovered), len(rows))
    return {**share, "uncovered": uncovered, "basis": "S6 rows"}


def clean_share(snap: checks.Snapshot) -> dict[str, Any]:
    """Score the unwaived lint findings and DFT-rule errors.

    Args:
        snap: The project's snapshot.

    Returns:
        The component (numerator: unwaived findings; denominator: runs read),
        with ``runs``.
    """
    lint, dft = _latest(snap, "lint"), _latest(snap, "dftcheck")

    def unwaived(records: list[runs.RunRecord], errors_only: bool) -> int:
        found = (designchecks.unwaived(snap, r, errors_only)[0] for r in records)
        return sum(len(left or []) for left in found)

    count = unwaived(lint, False) + unwaived(dft, True)
    read = [r.id for r in (*lint, *dft)]
    ratio = findings_ratio(count) if read else 0.0
    return {**part(count, len(read), ratio), "runs": read}


def tile_share(snap: checks.Snapshot, headroom: float) -> dict[str, Any]:
    """Score the quick-synthesis fit.

    Args:
        snap: The project's snapshot.
        headroom: The G5 ``tile_area_headroom_pct`` param.

    Returns:
        The component (numerator: area in µm²; denominator: the usable tile
        area), with ``fill_pct`` (None without a tile) and ``run``.
    """
    targets = designchecks.judged_targets(snap)
    record = designchecks.latest_run(snap, "synth", targets[0])
    if record is None:
        return {**part(0, 0), "fill_pct": None, "run": None}
    if targets[0] != PILOT_TARGET:
        return {**part(1, 1), "fill_pct": None, "run": record.id}
    area = checks._numeric(record.results.get("area_um2")) or 0.0
    tile = checks._numeric(record.results.get("tile_area_um2")) or 0.0
    limit = tile * (1 - headroom / 100)
    ratio = min(1.0, limit / area) if area > 0 and limit > 0 else 0.0
    fill = 100 * area / tile if tile > 0 else None
    return {**part(area, limit, ratio), "fill_pct": fill, "run": record.id}


def _rtl_lines(snap: checks.Snapshot) -> int:
    """Count the non-blank lines of the judged targets' sources."""
    config = rtlfiles.targets(snap.files.get(rtlfiles.EDA_CONFIG, ""))[0]
    judged = [config[name] for name in designchecks.judged_targets(snap) if name in config]
    paths = {path for t in judged for path in rtlfiles.target_files(t, snap.files)}
    return sum(1 for path in paths for line in snap.files[path].splitlines() if line.strip())


def waiver_share(snap: checks.Snapshot) -> dict[str, Any]:
    """Score the Approved waivers per thousand RTL lines.

    Args:
        snap: The project's snapshot.

    Returns:
        The component (numerator: Approved waivers; denominator: RTL lines),
        with ``per_kloc``.
    """
    lines = _rtl_lines(snap)
    count = len(designchecks.approved_waivers(snap))
    per_kloc = 1000 * count / lines if lines else None
    ratio = waiver_ratio(per_kloc) if per_kloc is not None else 0.0
    return {**part(count, lines, ratio), "per_kloc": per_kloc}


# --------------------------------------------------------------------------
# A project
# --------------------------------------------------------------------------


def score_project(project: Path, plugin_root: Path = PLUGIN_ROOT) -> dict[str, Any]:
    """Score one project.

    Args:
        project: Project root.
        plugin_root: Plugin root (gate definitions, schemas).

    Returns:
        JSON-ready result with ``project``, ``name``, ``score``, ``weights``,
        ``components`` (each with ``ratio``, ``numerator`` and
        ``denominator``) and ``reported`` (``targets``, ``blocks``; not scored).

    Raises:
        npu_harness.gates.GateError: When a ``gates.toml`` is invalid.
    """
    defs = gates.read_gates(project, plugin_root)
    gate = gates.gate_by_id(defs, SCORED_GATE)
    snap = checks.read_snapshot(project, plugin_root, gate.artifacts)
    snap = replace(snap, params=MappingProxyType(dict(gate.params)))
    headroom = gate.params.get("tile_area_headroom_pct", designchecks.DEFAULT_HEADROOM_PCT)
    components = {
        "gates": gate_results(gate, snap),
        "tests": test_share(snap),
        "s6_rows": s6_share(snap),
        "clean": clean_share(snap),
        "tile": tile_share(snap, headroom),
        "waivers": waiver_share(snap),
    }
    return {
        "project": str(project),
        "name": project.resolve().name,
        "score": total_score({name: comp["ratio"] for name, comp in components.items()}),
        "weights": dict(WEIGHTS),
        "components": components,
        "reported": {
            "targets": list(designchecks.judged_targets(snap)),
            "blocks": list(designchecks.judged_blocks(snap)),
            "rtl_lines": _rtl_lines(snap),
            "layout_version": snap.layout.version,
            "stage3_documents": [
                p
                for p in snap.layout.documents()
                if p.startswith(layout.STAGE3_ROOTS) and p in snap.files
            ],
        },
    }


# --------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------


def _g(value: float | None) -> str:
    """Format a number compactly (``n/a`` for None)."""
    return "n/a" if value is None else format(value, "g")


def _listed(items: Sequence[str]) -> str:
    """Join items with commas, or say ``none``."""
    return ", ".join(items) or "none"


def _component_rows(result: Mapping[str, Any]) -> list[str]:
    """Render one table row per component."""
    comps = result["components"]
    return [
        f"| {_LABELS[name]} | {weight} | {_g(comps[name]['numerator'])} | "
        f"{_g(comps[name]['denominator'])} | {comps[name]['ratio']:.2f} | "
        f"{weight * comps[name]['ratio']:.1f} |"
        for name, weight in result["weights"].items()
    ]


def _detail_lines(result: Mapping[str, Any]) -> list[str]:
    """Render the bullets that explain the lost points and the facts reported."""
    comps, reported = result["components"], result["reported"]
    failing = (f"{cid} ({detail})" for cid, detail in comps["gates"]["failing"].items())
    fill = comps["tile"]["fill_pct"]
    uncovered = _listed(comps["s6_rows"]["uncovered"])
    s6 = (
        f"- S6 VP rows without a passing test: {uncovered}."
        if comps["s6_rows"]["basis"] == "S6 rows"
        else "- No S6 VP row on a judged block: scored on the judged blocks with a passing "
        f"cocotb test; without one: {uncovered}."
    )
    return [
        f"- Failing G5 checks: {_listed(list(failing))}.",
        s6,
        f"- Runs read: sim {_listed(comps['tests']['runs'])}; lint and DFT "
        f"{_listed(comps['clean']['runs'])}; synth {comps['tile']['run'] or 'none'}.",
        f"- Tile fill: {'n/a' if fill is None else f'{fill:.1f} %'}; waivers per thousand RTL "
        f"lines: {_g(comps['waivers']['per_kloc'])}.",
        f"- Judged: target {_listed(reported['targets'])}; blocks {_listed(reported['blocks'])}; "
        f"{reported['rtl_lines']} RTL lines.",
    ]


def render_project(result: Mapping[str, Any], level: int = 1) -> str:
    """Render one scored project as Markdown.

    Args:
        result: Output of :func:`score_project`.
        level: Heading level of the project's title.

    Returns:
        The Markdown text.
    """
    lines = [
        f"{'#' * level} Phase 3 eval: {result['name']}",
        "",
        f"Project: `{result['project']}`. Score: **{result['score']:.1f} / 100**.",
        "",
        "| Component | Weight | Numerator | Denominator | Ratio | Points |",
        "| --- | --- | --- | --- | --- | --- |",
        *_component_rows(result),
        "",
        *_detail_lines(result),
    ]
    return "\n".join(lines) + "\n"


def render_report(results: Sequence[Mapping[str, Any]]) -> str:
    """Render one or more scored projects.

    Args:
        results: Outputs of :func:`score_project` (at least one).

    Returns:
        The project's report for one project; for several, a summary table
        with the mean score followed by each project's report.
    """
    if len(results) == 1:
        return render_project(results[0])
    rows = [
        f"| {r['name']} | {r['score']:.1f} | "
        + " | ".join(f"{r['components'][name]['ratio']:.2f}" for name in WEIGHTS)
        + " |"
        for r in results
    ]
    lines = [
        "# Phase 3 evaluation summary",
        "",
        "| Project | Score | " + " | ".join(_SHORT[name] for name in WEIGHTS) + " |",
        "| " + " | ".join(["---"] * (len(WEIGHTS) + 2)) + " |",
        *rows,
        "",
        f"Mean score: {mean_score(results):.1f} / 100.",
        "",
    ]
    return "\n".join(lines) + "\n" + "\n".join(render_project(r, 2) for r in results)


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------


def main(
    argv: Sequence[str] | None = None, stdout: TextIO | None = None, stderr: TextIO | None = None
) -> int:
    """Score projects from the command line.

    Args:
        argv: ``PROJECT_DIR [PROJECT_DIR ...] [--json] [--out PATH]``.
        stdout: Output stream (``sys.stdout`` when None).
        stderr: Error stream (``sys.stderr`` when None).

    Returns:
        0 on success, 2 on a usage error, a missing folder or an invalid
        ``gates.toml``.
    """
    out, err = stdout or sys.stdout, stderr or sys.stderr
    parser = argparse.ArgumentParser(prog="score_phase3", description=__doc__.splitlines()[0])
    parser.add_argument("projects", nargs="+", type=Path, metavar="PROJECT_DIR")
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    parser.add_argument("--out", type=Path, help="also write the Markdown report here")
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 2
    missing = [folder for folder in args.projects if not folder.is_dir()]
    if missing:
        err.write(f"score_phase3: {missing[0]} is not a directory\n")
        return 2
    try:
        results = [score_project(folder) for folder in args.projects]
    except gates.GateError as exc:
        err.write(f"score_phase3: {exc}\n")
        return 2
    markdown = render_report(results)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(markdown, encoding="utf-8")
    data = {"projects": results, "mean": mean_score(results)}
    out.write(json.dumps(data, indent=2) + "\n" if args.json else markdown)
    return 0


if __name__ == "__main__":
    sys.exit(main())
