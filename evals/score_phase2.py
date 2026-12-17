#!/usr/bin/env python3
"""Score Phase 2 (architecture and plan) chip projects out of 100.

Usage::

    python3 evals/score_phase2.py PROJECT_DIR [PROJECT_DIR ...] [--json] [--out REPORT.md]

Each ``PROJECT_DIR`` is a chip project that has worked through S4 and S5
(Phase 2 contract, section 12). Its score is a weighted sum of six ratios,
each between 0 and 1; a ratio whose denominator is 0 is 0 (no vacuous
passes):

==============  ======  ==========================================================
Component       Weight  Ratio
==============  ======  ==========================================================
``gates``       40      G3 and G4 checks passed / run, with the plugin's gate
                        definitions merged with the project's; a check whose
                        input files are missing counts as failed, except files
                        that only a later gate produces (an S4-only project is
                        not failed at G3 for lacking its S5 documents)
``kpi_margin``  15      KPI rows of ``performance-model.md`` whose ``Margin (%)``
                        is at least the G3 param ``kpi_margin_pct`` / KPI rows
``allocation``  15      mean of two shares: ``Must`` requirements of the
                        hardware areas (PERF, PWR, AREA, MEM, NUM, IF, CLK)
                        carried by a Block, Memory, ISA, Numerics or KPI row,
                        and testable ``Must`` requirements (Test, Simulation,
                        Demonstration) with a VP row (:mod:`npu_harness.allocation`)
``runs``        10      ``RUN-`` IDs cited in the stage-2 documents that exist,
                        parse and are not stale / cited IDs
``evidence``    10      ``max(0, 1 - untagged / 20)``; *untagged* counts the
                        prose lines of the stage-2 documents that state a number
                        with neither an evidence tag nor a trace ID
                        (:mod:`npu_harness.evidence`); 0 without stage-2 documents
``numerics``    10      Numerics rows whose Golden function appears in the one
                        golden run ``golden-model.md`` cites, with a measured
                        ``max_error`` at most the row's Max error / Numerics rows
==============  ======  ==========================================================

Reported but not scored: the survey size (Reference-architecture rows), the
references beyond the sample rows of the ``architecture-research`` template,
the distinct surveyed dataflows, the candidate count and the selected
candidate, the selected design point (MACs, clock, SRAM, peak TOPS), and, for
every reference that names a design of the eval corpus (``evals/socs/*/``, by
folder name or ``[meta]`` name, case-insensitive), its Peak TOPS and on-chip
memory against the ground truth where the ground truth has a comparable value:
``match`` (within 1 %), ``within 2x`` or ``off``. The ground truth's on-chip
memory is the sum of its numeric ``Memory`` rows in byte units, off-chip rows
(DRAM, DDR, HBM, external, flash) excluded; its peak is the first row in TOPS
or GOPS.

With several projects the report starts with a summary table and the mean
score. ``--json`` prints ``{"projects": [...], "mean": ...}``; every component
carries its ``numerator`` and ``denominator``.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from typing import Any, TextIO

_LIB = Path(__file__).resolve().parents[1] / "lib"
sys.path[:0] = [] if str(_LIB) in sys.path else [str(_LIB)]

from npu_harness import (  # noqa: E402
    allocation,
    checks,
    citations,
    evidence,
    gates,
    ids,
    layout,
    runs,
    validators,
)
from npu_harness.layout import HEADERS, STAGE2_ROOT  # noqa: E402
from npu_harness.tables import find_tables, row_records  # noqa: E402

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SOCS_DIR = PLUGIN_ROOT / "evals" / "socs"
TEMPLATE_PATH = "skills/architecture-research/templates/sota-survey.md"
WEIGHTS: Mapping[str, int] = {
    "gates": 40,
    "kpi_margin": 15,
    "allocation": 15,
    "runs": 10,
    "evidence": 10,
    "numerics": 10,
}
SCORED_GATES = ("G3", "G4")
EVIDENCE_ZERO_AT = 20
DEFAULT_KPI_MARGIN = 10.0
NO_GOLDEN_RUN = "golden-model.md does not cite exactly one golden run"

_LABELS = {
    "gates": "Gate checks (G3, G4)",
    "kpi_margin": "KPI margin",
    "allocation": "Requirement allocation",
    "runs": "Fresh cited runs",
    "evidence": "Evidence tags",
    "numerics": "Numerics within golden bound",
}
_SHORT = {
    "gates": "Gates",
    "kpi_margin": "KPI margin",
    "allocation": "Allocation",
    "runs": "Runs",
    "evidence": "Evidence",
    "numerics": "Numerics",
}
_METRICS = {"peak_tops": "Peak TOPS", "on_chip_memory_kb": "On-chip memory (KB)"}
_UNIT_KB = {
    "b": 1 / 1024,
    "bytes": 1 / 1024,
    "kb": 1.0,
    "kib": 1.0,
    "mb": 1024.0,
    "mib": 1024.0,
    "gb": 1024.0**2,
    "gib": 1024.0**2,
}
_PEAK_DIVISOR = {"tops": 1.0, "gops": 1000.0}
_CAPACITY = re.compile(r"(?<![\w.,])(\d+(?:[.,]\d+)*)\s*([kKMG]i?B|B)\b")
_UP_TO = re.compile(r"\bup to\s*$", re.IGNORECASE)
_OFF_CHIP = re.compile(r"dram|ddr|hbm|external|off-chip|flash", re.IGNORECASE)
_PARENTHESES = re.compile(r"\([^)]*\)")
_WORDS = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class GroundTruth:
    """The parts of an eval-corpus ``ground_truth.toml`` the survey comparison uses.

    Attributes:
        folder: The design's folder name under ``evals/socs/``.
        name: ``[meta] name``.
        aliases: Normalised names a reference may use: the folder name, the
            meta name, and the meta name without parenthesised text.
        peak_tops: Peak throughput in TOPS, or None when not stated.
        memory_kb: Total on-chip memory in KB, or None when not stated.
        variant: Words of the folder name that the family name lacks (``small``
            for ``nvdla-small``): a reference must name them too, so another
            configuration of the family (``nv_full``) is not compared.
    """

    folder: str
    name: str
    aliases: tuple[str, ...]
    peak_tops: float | None
    memory_kb: float | None
    variant: tuple[str, ...] = ()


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


def part(numerator: int, denominator: int) -> dict[str, Any]:
    """Describe one share with its counts.

    Args:
        numerator: Items that pass.
        denominator: Items counted.

    Returns:
        ``{"ratio", "numerator", "denominator"}``.
    """
    return {
        "ratio": ratio_of(numerator, denominator),
        "numerator": numerator,
        "denominator": denominator,
    }


def evidence_ratio(untagged: int) -> float:
    """Convert a count of untagged numeric prose lines to a 0-1 ratio.

    Args:
        untagged: Lines without evidence.

    Returns:
        ``max(0, 1 - untagged / 20)``.
    """
    return max(0.0, 1.0 - untagged / EVIDENCE_ZERO_AT)


def total_score(ratios: Mapping[str, float]) -> float:
    """Combine component ratios into the 0-100 score.

    Args:
        ratios: Component name to ratio (0-1).

    Returns:
        The weighted sum, rounded to two decimals.
    """
    return round(sum(WEIGHTS[name] * ratios[name] for name in WEIGHTS), 2)


def margins_meeting(margins: Iterable[float | None], threshold: float) -> int:
    """Count the KPI margins at or above a threshold.

    Args:
        margins: Parsed ``Margin (%)`` cells (None when not a number).
        threshold: The required margin in percent.

    Returns:
        How many margins are numbers at least ``threshold``.
    """
    return sum(1 for margin in margins if margin is not None and margin >= threshold)


def compare_values(stated: float, truth: float) -> str:
    """Give a stated number a verdict against the ground truth.

    Args:
        stated: The survey's value.
        truth: The ground truth's value, in the same unit.

    Returns:
        ``match`` within 1 %, ``within 2x`` when both are positive and differ
        by at most a factor of two, else ``off``.
    """
    if validators.is_close(stated, truth):
        return "match"
    low, high = sorted((stated, truth))
    return "within 2x" if low > 0 and high <= 2 * low else "off"


def capacity_kb(text: str) -> float | None:
    """Sum the memory sizes stated in a cell, in KB.

    Args:
        text: Cell text such as ``256 KiB scratchpad and 64 KiB accumulator``.

    Returns:
        The total in KB (KB and KiB both count 1024 bytes), or None when the
        text states no size in B, KB, KiB, MB, MiB, GB or GiB. A size right
        after "up to" is an option, not the stated configuration, and is skipped.
    """
    sizes = [
        float(match.group(1).replace(",", "")) * _UNIT_KB[match.group(2).lower()]
        for match in _CAPACITY.finditer(text)
        if not _UP_TO.search(text[: match.start()])
    ]
    return sum(sizes) if sizes else None


def normalise_name(text: str) -> str:
    """Lower-case a name and reduce it to words separated by single spaces.

    Args:
        text: A design name such as ``NVDLA (nv_small)``.

    Returns:
        ``nvdla nv small``.
    """
    return " ".join(_WORDS.findall(text.lower()))


def _rows(text: str, kind: str) -> tuple[Mapping[str, str], ...]:
    """Return every row of the tables of a kind as header-to-cell mappings."""
    return tuple(rec for table in find_tables(text, HEADERS[kind]) for rec in row_records(table))


# --------------------------------------------------------------------------
# Ground truth (reported, not scored)
# --------------------------------------------------------------------------


def _unit_word(unit: str) -> str:
    """Return the first word of a unit, lower case (``GOPS (stated ...)`` -> ``gops``)."""
    words = unit.split()
    return words[0].lower() if words else ""


def _peak_tops(specs: Sequence[Mapping[str, Any]]) -> float | None:
    """Return the first spec row stated in TOPS or GOPS, converted to TOPS."""
    values = (
        (
            validators.parse_number(str(spec.get("value", ""))),
            _PEAK_DIVISOR.get(_unit_word(str(spec.get("unit", "")))),
        )
        for spec in specs
    )
    return next((v / d for v, d in values if v is not None and d is not None), None)


def _row_kb(spec: Mapping[str, Any]) -> float | None:
    """Return an on-chip memory row's size in KB, or None for any other row."""
    on_chip = str(spec.get("category", "")).strip().lower() == "memory" and not _OFF_CHIP.search(
        str(spec.get("parameter", ""))
    )
    factor = _UNIT_KB.get(_unit_word(str(spec.get("unit", ""))))
    value = validators.parse_number(str(spec.get("value", "")))
    return value * factor if on_chip and factor is not None and value is not None else None


def _aliases(folder: str, name: str) -> tuple[str, ...]:
    """Return the normalised names a design may be cited by."""
    forms = (folder, name, _PARENTHESES.sub(" ", name))
    return tuple(dict.fromkeys(alias for alias in map(normalise_name, forms) if alias))


def _variant(folder: str, name: str) -> tuple[str, ...]:
    """Return the folder-name words the family name lacks (``nvdla-small``: ``small``)."""
    family = normalise_name(_PARENTHESES.sub(" ", name)).replace(" ", "")
    words = normalise_name(folder).split()
    return tuple(word for word in words if word not in family) if family else ()


def parse_ground_truth(folder: str, data: Mapping[str, Any]) -> GroundTruth:
    """Extract the comparable facts of parsed ``ground_truth.toml`` data.

    Args:
        folder: The design's folder name.
        data: Parsed TOML.

    Returns:
        The design's names, peak TOPS and on-chip memory.
    """
    name = str(data.get("meta", {}).get("name", ""))
    specs = data.get("spec", [])
    sizes = [kb for kb in map(_row_kb, specs) if kb is not None]
    return GroundTruth(
        folder,
        name,
        _aliases(folder, name),
        _peak_tops(specs),
        sum(sizes) if sizes else None,
        _variant(folder, name),
    )


def _read_truth(folder: Path) -> GroundTruth | None:
    """Read one corpus folder's ground truth, or None when it has no valid file."""
    try:
        data = tomllib.loads((folder / "ground_truth.toml").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return None
    return parse_ground_truth(folder.name, data)


def load_ground_truths(socs_dir: Path) -> tuple[GroundTruth, ...]:
    """Read every design of the eval corpus.

    Args:
        socs_dir: The corpus folder (``evals/socs``).

    Returns:
        One entry per sub-folder with a valid ``ground_truth.toml``, by folder
        name; empty when the folder does not exist.
    """
    folders = sorted(p for p in socs_dir.iterdir() if p.is_dir()) if socs_dir.is_dir() else []
    return tuple(truth for truth in map(_read_truth, folders) if truth is not None)


def names(row: Mapping[str, str], truth: GroundTruth) -> bool:
    """Tell whether a Reference-architecture row names a corpus design.

    Args:
        row: A Reference-architecture row (``ID`` and ``Architecture`` used).
        truth: A corpus design.

    Returns:
        True when one of the design's aliases appears, as whole words, in the
        row's Architecture cell or its ``REF-`` slug (case-insensitive), and so
        does every word of the design's variant: ``NVDLA (nv_full)`` does not
        name the ``nvdla-small`` design, nor does a bare ``NVDLA``.
    """
    text = f" {normalise_name(row['Architecture'] + ' ' + row['ID'][4:])} "
    named = any(f" {alias} " in text for alias in truth.aliases)
    return named and all(f" {word} " in text for word in truth.variant)


def _compare_row(row: Mapping[str, str], truth: GroundTruth) -> list[dict[str, Any]]:
    """Compare one named reference's Peak TOPS and on-chip memory with its ground truth."""
    stated = {
        "peak_tops": validators.parse_value(row["Peak TOPS"]),
        "on_chip_memory_kb": capacity_kb(row["On-chip memory"]),
    }
    known = {"peak_tops": truth.peak_tops, "on_chip_memory_kb": truth.memory_kb}
    return [
        {
            "ref": row["ID"],
            "soc": truth.folder,
            "metric": metric,
            "stated": stated[metric],
            "truth": known[metric],
            "verdict": compare_values(stated[metric], known[metric]),
        }
        for metric in _METRICS
        if stated[metric] is not None and known[metric] is not None
    ]


def ground_truth_comparison(
    refs: Sequence[Mapping[str, str]], truths: Sequence[GroundTruth]
) -> dict[str, Any]:
    """Compare the surveyed references that name corpus designs with their ground truth.

    Args:
        refs: Reference-architecture rows.
        truths: The corpus designs.

    Returns:
        ``named`` (``REF-`` ID to corpus folder, the first design named) and
        ``comparisons`` (``ref``, ``soc``, ``metric``, ``stated``, ``truth``,
        ``verdict`` for each value both sides state).
    """
    pairs = [
        (row, truth)
        for row in refs
        if (truth := next((t for t in truths if names(row, t)), None)) is not None
    ]
    return {
        "named": {row["ID"]: truth.folder for row, truth in pairs},
        "comparisons": [entry for row, truth in pairs for entry in _compare_row(row, truth)],
    }


def template_references(path: Path) -> frozenset[str]:
    """Return the ``REF-`` IDs of the architecture-research template's sample rows.

    Args:
        path: The template ``sota-survey.md``.

    Returns:
        Its Reference-architecture IDs; empty when the file cannot be read.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return frozenset()
    return frozenset(row["ID"] for row in _rows(text, "reference"))


# --------------------------------------------------------------------------
# Edge: reading a project
# --------------------------------------------------------------------------


def _read(path: Path) -> str | None:
    """Read a UTF-8 file, or return None when it is missing or unreadable."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def read_documents(project: Path) -> tuple[layout.Layout, dict[str, str]]:
    """Read a project's Markdown documents.

    Args:
        project: Project root.

    Returns:
        The project's layout and its documents that can be read (generated
        traceability and allocation reports excluded), by relative path.
    """
    lay = layout.for_project(project)
    texts = {rel: _read(project / rel) for rel in lay.documents()}
    return lay, {rel: text for rel, text in texts.items() if text is not None}


def record_digests(project: Path, records: Mapping[str, runs.RunRecord]) -> dict[str, str]:
    """Hash the current input files of every run record.

    Args:
        project: Project root.
        records: Run records by ID.

    Returns:
        Path to SHA-256 for every input that exists.
    """
    return runs.input_digests(project, sorted({p for r in records.values() for p in r.inputs}))


def _stage2(files: Mapping[str, str], lay: layout.Layout) -> tuple[str, ...]:
    """Return the stage-2 documents present, in contract order."""
    return tuple(p for p in lay.documents() if p.startswith(STAGE2_ROOT) and p in files)


# --------------------------------------------------------------------------
# Components
# --------------------------------------------------------------------------


def later_artifacts(gate: gates.GateDef, defs: Sequence[gates.GateDef]) -> frozenset[str]:
    """Return the files only a later gate produces (optional inputs at this gate).

    Args:
        gate: The gate being scored.
        defs: Every gate definition.

    Returns:
        Artifacts of later gates that are not artifacts of this or an earlier gate.
    """
    number = gates.gate_number(gate.id)
    later = {a for g in defs if gates.gate_number(g.id) > number for a in g.artifacts}
    earlier = {a for g in defs if gates.gate_number(g.id) <= number for a in g.artifacts}
    return frozenset(later - earlier)


def _inputs_present(
    gate: gates.GateDef, check_id: str, snap: checks.Snapshot, optional: frozenset[str]
) -> bool:
    """Return True when every file a check needs exists (so a pass is not vacuous)."""
    spec = checks.REGISTRY[check_id]
    needed = gate.artifacts if spec.scoped else tuple(snap.layout.path(key) for key in spec.reads)
    return all(path in snap.files for path in needed if path not in optional)


def gate_results(
    project: Path, defs: Sequence[gates.GateDef], plugin_root: Path = PLUGIN_ROOT
) -> dict[str, Any]:
    """Run the G3 and G4 checks on a project.

    Args:
        project: Project root.
        defs: Gate definitions (:func:`npu_harness.gates.read_gates`).
        plugin_root: Plugin root (schemas).

    Returns:
        ``ratio``, ``numerator`` (checks passed), ``denominator`` (checks run),
        ``by_gate`` (the counts per gate) and ``failing`` (``"G3/kpis_met"`` to
        its detail). A check whose input files are missing counts as failed
        with the detail ``inputs missing``.
    """
    scored = [g for g in defs if g.id in SCORED_GATES]
    snap = checks.read_snapshot(project, plugin_root, tuple(a for g in scored for a in g.artifacts))
    optional = {g.id: later_artifacts(g, defs) for g in scored}
    results = [
        (
            g.id,
            r
            if _inputs_present(g, r.id, snap, optional[g.id])
            else gates.CheckResult(r.id, False, "inputs missing"),
        )
        for g in scored
        for r in gates.run_gate(g, snap)
    ]
    passed = sum(r.passed for _, r in results)
    by_gate = {
        g.id: {
            "numerator": sum(r.passed for gid, r in results if gid == g.id),
            "denominator": sum(1 for gid, _ in results if gid == g.id),
        }
        for g in scored
    }
    return {
        **part(passed, len(results)),
        "by_gate": by_gate,
        "failing": {f"{gid}/{r.id}": r.detail for gid, r in results if not r.passed},
    }


def kpi_threshold(defs: Sequence[gates.GateDef]) -> float:
    """Return the G3 ``kpi_margin_pct`` param.

    Args:
        defs: Gate definitions.

    Returns:
        The param (a project may have raised it), or 10.0 without G3.
    """
    gate = gates.gate_by_id(defs, "G3")
    params = gate.params if gate is not None else {}
    return float(params.get("kpi_margin_pct", DEFAULT_KPI_MARGIN))


def kpi_margin(files: Mapping[str, str], lay: layout.Layout, threshold: float) -> dict[str, Any]:
    """Score the KPI rows that keep the required margin.

    Args:
        files: Project documents by path.
        lay: The project's layout.
        threshold: Required ``Margin (%)``.

    Returns:
        The share of KPI rows with a margin at least ``threshold``, the
        threshold and the IDs of the rows ``below`` it (a margin that is not a
        number is below). A row with an exact target (``= X``) is exempt from
        the threshold: it meets it when it passes (margin 0).
    """
    rows = _rows(files.get(lay.path("performance_model"), ""), "kpi")
    margins = [validators.parse_value(row["Margin (%)"]) for row in rows]
    floors = [0.0 if validators.is_exact_target(row["Target"]) else threshold for row in rows]
    met = [
        margins_meeting([margin], floor) == 1 for margin, floor in zip(margins, floors, strict=True)
    ]
    below = [row["ID"] for row, ok in zip(rows, met, strict=True) if not ok]
    return {**part(sum(met), len(rows)), "threshold_pct": threshold, "below": below}


def allocation_share(files: Mapping[str, str], lay: layout.Layout) -> dict[str, Any]:
    """Score how far the Must requirements are allocated and verified.

    Args:
        files: Project documents by path.
        lay: The project's layout.

    Returns:
        ``ratio`` (mean of the two shares), ``numerator`` (their sum),
        ``denominator`` (2), the ``allocated`` and ``verified`` shares with
        their counts, and the ``unallocated`` and ``unverified`` requirements.
    """
    report = allocation.build(files, lay)
    musts = [row for row in report.rows if row.priority == "Must"]
    hardware = [row for row in musts if row.hardware]
    # The G4 rule (verification_planned): a testable Must needs any VP row, an
    # Analysis Must a VP row whose Method is `analysis`.
    planned = [
        (row, bool(row.vps) if row.verification in allocation.TESTABLE else bool(row.analyses))
        for row in musts
        if row.verification in allocation.TESTABLE or row.verification == allocation.ANALYSIS
    ]
    allocated = part(sum(row.allocated for row in hardware), len(hardware))
    verified = part(sum(ok for _row, ok in planned), len(planned))
    numerator = allocated["ratio"] + verified["ratio"]
    return {
        "ratio": numerator / 2,
        "numerator": numerator,
        "denominator": 2,
        "allocated": allocated,
        "verified": verified,
        "unallocated": [row.req for row in hardware if not row.allocated],
        "unverified": [row.req for row, ok in planned if not ok],
    }


def _run_problem(
    rid: str,
    records: Mapping[str, runs.RunRecord],
    problems: Mapping[str, str],
    digests: Mapping[str, str],
) -> str | None:
    """Explain why a cited run is not fresh evidence, or return None."""
    record = records.get(rid)
    if record is None:
        return problems.get(runs.run_path(rid), "missing")
    stale = runs.stale_inputs(record, digests)
    return f"stale: {', '.join(stale)}" if stale else None


def run_freshness(
    files: Mapping[str, str],
    lay: layout.Layout,
    records: Mapping[str, runs.RunRecord],
    problems: Mapping[str, str],
    digests: Mapping[str, str],
) -> dict[str, Any]:
    """Score the runs the stage-2 documents cite.

    Args:
        files: Project documents by path.
        lay: The project's layout.
        records: Parsed run records by ID.
        problems: Unparseable run-record paths to their problem.
        digests: Current SHA-256 of the records' input files.

    Returns:
        The share of cited ``RUN-`` IDs that exist, parse and are not stale,
        with the ``problems`` of the others (``missing``, the parse problem, or
        ``stale: <inputs>``).
    """
    # Revision-history and control-table rows are history, not citations.
    cited = tuple(
        dict.fromkeys(
            rid
            for path in _stage2(files, lay)
            for rid in ids.find_ids(citations.without_records(files[path]), ("RUN",))
        )
    )
    reasons = {rid: why for rid in cited if (why := _run_problem(rid, records, problems, digests))}
    return {**part(len(cited) - len(reasons), len(cited)), "problems": reasons}


def evidence_component(files: Mapping[str, str], lay: layout.Layout) -> dict[str, Any]:
    """Score the stage-2 documents' prose for numbers without evidence.

    Args:
        files: Project documents by path.
        lay: The project's layout.

    Returns:
        ``ratio`` (:func:`evidence_ratio`), ``numerator`` (``max(0, 20 -
        untagged)``), ``denominator`` (20), ``untagged_lines`` and ``by_file``;
        with a ``note`` and a 0 ratio when there is no stage-2 document.
    """
    docs = _stage2(files, lay)
    scans = [evidence.scan(path, files[path]) for path in docs]
    by_file = {scan.path: len(scan.findings) for scan in scans if scan.findings}
    untagged = sum(by_file.values())
    result: dict[str, Any] = {
        "ratio": evidence_ratio(untagged),
        "numerator": max(0, EVIDENCE_ZERO_AT - untagged),
        "denominator": EVIDENCE_ZERO_AT,
        "untagged_lines": untagged,
        "by_file": by_file,
    }
    if not docs:
        result |= {"ratio": 0.0, "numerator": 0, "note": "no stage-2 documents"}
    return result


def _measured(value: Any) -> float | None:
    """Return a JSON number as a float, or None."""
    is_number = isinstance(value, int | float) and not isinstance(value, bool)
    return float(value) if is_number else None


def _numerics_problem(
    row: Mapping[str, str], functions: Mapping[Any, Mapping[str, Any]], rid: str
) -> str | None:
    """Explain why a Numerics row is not within its golden-model bound, or return None."""
    found = functions.get(row["Golden"])
    if found is None:
        return f"{row['Op']}: {row['Golden']} is not in {rid}"
    measured, bound = _measured(found.get("max_error")), validators.parse_value(row["Max error"])
    if measured is None or bound is None or measured > bound * (1 + 1e-9) + 1e-12:
        return f"{row['Op']}: measured error {found.get('max_error')} exceeds {row['Max error']}"
    return None


def numerics_share(
    files: Mapping[str, str], lay: layout.Layout, records: Mapping[str, runs.RunRecord]
) -> dict[str, Any]:
    """Score the Numerics rows against the golden run golden-model.md cites.

    Args:
        files: Project documents by path.
        lay: The project's layout.
        records: Parsed run records by ID.

    Returns:
        The share of Numerics rows whose Golden function the run measured
        within the row's Max error, the ``golden_run`` ID and the rows
        ``outside`` their bound; with a ``note`` (and no row counted as within)
        when golden-model.md does not cite exactly one golden run.
    """
    rows = _rows(files.get(lay.path("numerics"), ""), "numerics")
    cited = ids.find_ids(files.get(lay.path("golden_model"), ""), ("RUN",))
    golden = [rid for rid in cited if rid in records and records[rid].kind == "golden"]
    if len(golden) != 1:
        return {**part(0, len(rows)), "golden_run": None, "outside": [], "note": NO_GOLDEN_RUN}
    record = records[golden[0]]
    listed = record.results.get("functions")
    items = [item for item in listed if isinstance(item, dict)] if isinstance(listed, list) else []
    functions = {item.get("function"): item for item in items}
    outside = [why for row in rows if (why := _numerics_problem(row, functions, record.id))]
    return {
        **part(len(rows) - len(outside), len(rows)),
        "golden_run": record.id,
        "outside": outside,
    }


# --------------------------------------------------------------------------
# Reported, not scored
# --------------------------------------------------------------------------


def survey_summary(
    refs: Sequence[Mapping[str, str]], template_ids: frozenset[str]
) -> dict[str, Any]:
    """Summarise the survey.

    Args:
        refs: Reference-architecture rows.
        template_ids: The template's sample ``REF-`` IDs.

    Returns:
        ``references`` (row count), ``beyond_template`` (IDs not among the
        template's samples) and the distinct ``dataflows`` in first-seen order.
    """
    return {
        "references": len(refs),
        "beyond_template": [row["ID"] for row in refs if row["ID"] not in template_ids],
        "dataflows": list(dict.fromkeys(row["Dataflow"] for row in refs)),
    }


def selection_summary(files: Mapping[str, str], lay: layout.Layout) -> dict[str, Any]:
    """Summarise the Candidate table.

    Args:
        files: Project documents by path.
        lay: The project's layout.

    Returns:
        ``candidates`` (row count) and ``selected`` (the first ``Selected``
        candidate's ID, or None).
    """
    rows = _rows(files.get(lay.path("arch_selection"), ""), "candidate")
    selected = next((row["ID"] for row in rows if row["Decision"] == "Selected"), None)
    return {"candidates": len(rows), "selected": selected}


def design_point(files: Mapping[str, str], lay: layout.Layout) -> dict[str, Any] | None:
    """Return the selected design point of design-space.md.

    Args:
        files: Project documents by path.
        lay: The project's layout.

    Returns:
        ``id``, ``macs``, ``clock_mhz``, ``sram_kb`` and ``peak_tops`` (None for
        a cell that is not a number) of the first ``Selected: Yes`` row, or
        None when no row is selected.
    """
    rows = _rows(files.get(lay.path("design_space"), ""), "design_point")
    chosen = next((row for row in rows if row["Selected"] == "Yes"), None)
    if chosen is None:
        return None
    columns = (
        ("macs", "MACs"),
        ("clock_mhz", "Clock (MHz)"),
        ("sram_kb", "SRAM (KB)"),
        ("peak_tops", "Peak (TOPS)"),
    )
    return {"id": chosen["ID"]} | {
        key: validators.parse_value(chosen[column]) for key, column in columns
    }


# --------------------------------------------------------------------------
# One project
# --------------------------------------------------------------------------


def score_project(
    project: Path, plugin_root: Path = PLUGIN_ROOT, socs_dir: Path = SOCS_DIR
) -> dict[str, Any]:
    """Score one project.

    Args:
        project: Project root.
        plugin_root: Plugin root (gate definitions, schemas, the survey template).
        socs_dir: The eval corpus for the survey comparison.

    Returns:
        JSON-ready result with ``project``, ``name``, ``score``, ``weights``,
        ``components`` (each with ``ratio``, ``numerator`` and
        ``denominator``) and ``reported`` (``survey``, ``selection``,
        ``design_point``, ``ground_truth``; not scored).

    Raises:
        npu_harness.gates.GateError: When a ``gates.toml`` is invalid.
    """
    defs = gates.read_gates(project, plugin_root)
    lay, files = read_documents(project)
    records, problems = runs.read_records(project)
    refs = _rows(files.get(lay.path("sota_survey"), ""), "reference")
    components = {
        "gates": gate_results(project, defs, plugin_root),
        "kpi_margin": kpi_margin(files, lay, kpi_threshold(defs)),
        "allocation": allocation_share(files, lay),
        "runs": run_freshness(files, lay, records, problems, record_digests(project, records)),
        "evidence": evidence_component(files, lay),
        "numerics": numerics_share(files, lay, records),
    }
    reported = {
        "survey": survey_summary(refs, template_references(plugin_root / TEMPLATE_PATH)),
        "selection": selection_summary(files, lay),
        "design_point": design_point(files, lay),
        "ground_truth": ground_truth_comparison(refs, load_ground_truths(socs_dir)),
    }
    return {
        "project": str(project),
        "name": project.resolve().name,
        "score": total_score({name: comp["ratio"] for name, comp in components.items()}),
        "weights": dict(WEIGHTS),
        "components": components,
        "reported": reported,
    }


def mean_score(results: Sequence[Mapping[str, Any]]) -> float:
    """Return the mean score of several scored projects.

    Args:
        results: Outputs of :func:`score_project` (at least one).

    Returns:
        The mean, rounded to two decimals.
    """
    return round(fmean(result["score"] for result in results), 2)


# --------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------


def _g(value: float | None) -> str:
    """Format a number compactly (``n/a`` for None)."""
    return "n/a" if value is None else format(value, "g")


def _listed(items: Iterable[str]) -> str:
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


def _evidence_line(found: Mapping[str, Any]) -> str:
    """Describe the evidence component in one bullet."""
    if "note" in found:
        return f"- Evidence: {found['note']}."
    files = "".join(f"; {path}: {count}" for path, count in found["by_file"].items())
    return f"- Untagged numeric prose lines: {found['untagged_lines']}{files}."


def _numerics_line(found: Mapping[str, Any]) -> str:
    """Describe the numerics component in one bullet."""
    if "note" in found:
        return f"- Numerics: {found['note']}."
    return f"- Numerics rows outside their golden bound: {'; '.join(found['outside']) or 'none'}."


def _detail_lines(comps: Mapping[str, Any]) -> list[str]:
    """Render the bullets that explain the lost points."""
    kpi, alloc, fresh = comps["kpi_margin"], comps["allocation"], comps["runs"]
    stale = (f"{rid} ({why})" for rid, why in fresh["problems"].items())
    return [
        f"- Failing gate checks: {_listed(comps['gates']['failing'])}.",
        f"- KPI rows below the {kpi['threshold_pct']:g} % margin: {_listed(kpi['below'])}.",
        f"- Unallocated Must hardware requirements: {_listed(alloc['unallocated'])}; "
        f"Must requirements without the VP row they need: {_listed(alloc['unverified'])}.",
        f"- Cited runs that are missing, unreadable or stale: {_listed(stale)}.",
        _evidence_line(comps["evidence"]),
        _numerics_line(comps["numerics"]),
    ]


def _design_point_line(point: Mapping[str, Any] | None) -> str:
    """Describe the selected design point in one bullet."""
    if point is None:
        return "- Selected design point: none."
    return (
        f"- Selected design point: {point['id']}, {_g(point['macs'])} MACs at "
        f"{_g(point['clock_mhz'])} MHz, {_g(point['sram_kb'])} KB SRAM, "
        f"{_g(point['peak_tops'])} peak TOPS."
    )


def _reported_lines(reported: Mapping[str, Any], heading: str) -> list[str]:
    """Render the section of facts reported without a score."""
    survey, selection, truth = reported["survey"], reported["selection"], reported["ground_truth"]
    beyond = survey["beyond_template"]
    named = (f"{ref} ({soc})" for ref, soc in truth["named"].items())
    lines = [
        "",
        f"{heading}# Survey and selection (not scored)",
        "",
        f"- Survey: {survey['references']} references, {len(beyond)} beyond the template's "
        f"samples ({_listed(beyond)}); dataflows: {_listed(survey['dataflows'])}.",
        f"- Candidates: {selection['candidates']}; selected: {selection['selected'] or 'none'}.",
        _design_point_line(reported["design_point"]),
        f"- Corpus designs named by the survey: {_listed(named)}.",
    ]
    if truth["comparisons"]:
        lines += [
            "",
            "| Reference | Design | Metric | Stated | Ground truth | Verdict |",
            "| --- | --- | --- | --- | --- | --- |",
            *(
                f"| {c['ref']} | {c['soc']} | {_METRICS[c['metric']]} | {_g(c['stated'])} | "
                f"{_g(c['truth'])} | {c['verdict']} |"
                for c in truth["comparisons"]
            ),
        ]
    return lines


def render_project(result: Mapping[str, Any], level: int = 1) -> str:
    """Render one scored project as Markdown.

    Args:
        result: Output of :func:`score_project`.
        level: Heading level of the project's title.

    Returns:
        The Markdown text.
    """
    heading = "#" * level
    lines = [
        f"{heading} Phase 2 eval: {result['name']}",
        "",
        f"Project: `{result['project']}`. Score: **{result['score']:.1f} / 100**.",
        "",
        "| Component | Weight | Numerator | Denominator | Ratio | Points |",
        "| --- | --- | --- | --- | --- | --- |",
        *_component_rows(result),
        "",
        *_detail_lines(result["components"]),
        *_reported_lines(result["reported"], heading),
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
        "# Phase 2 evaluation summary",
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
    parser = argparse.ArgumentParser(prog="score_phase2", description=__doc__.splitlines()[0])
    parser.add_argument("projects", nargs="+", type=Path, metavar="PROJECT_DIR")
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    parser.add_argument("--out", type=Path, help="also write the Markdown report here")
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 2
    missing = [folder for folder in args.projects if not folder.is_dir()]
    if missing:
        err.write(f"score_phase2: {missing[0]} is not a directory\n")
        return 2
    try:
        results = [score_project(folder) for folder in args.projects]
    except gates.GateError as exc:
        err.write(f"score_phase2: {exc}\n")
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
