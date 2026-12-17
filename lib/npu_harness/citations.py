"""Trace IDs cited anywhere in a document, and those no project document defines.

The trace check (:mod:`npu_harness.trace`) reads the ``Source`` and ``Req``
cells of the MRD, PRD, SRS and spec sheet. A document can also cite an ID in
prose ("see SPEC-517") or in any other table; if that ID does not exist, every
gate still passed (review finding R1). This module finds such citations:

* :func:`cited` lists every trace ID in a document, with its line, outside
  code blocks and HTML comments (inline code spans count: they cite too).
* :func:`defined` collects the IDs each defining document holds: the ``ID``
  column of its machine table, the ``ADR-NNNN`` of each file under
  ``docs/decisions/`` and the ``RUN-`` ID of each record under ``perf/runs/``
  or ``eda/runs/`` (a run is defined when either store holds it).
* :func:`dangling` keeps the citations whose kind has a defining document in
  the project and whose ID that document does not hold. Kinds whose document
  does not exist yet (for example ``REQ-`` before the SRS is written) are not
  reported.

Two kinds of mention are not citations of a missing ID:

* **History.** The rows of the document control table and of the
  revision-history table (:func:`record_lines`) record what earlier versions
  used, so an ID there may name a run that was deleted or went stale, or a
  block, KPI or row that was merged or removed since. They are history, not
  references: :func:`without_records` blanks those rows for the run-based
  gate checks (``perf_runs_intact`` and the golden-run lookups) and the
  block check of ``arch_spec_valid``, and :func:`dangling` reports no ID on
  them.
* **Retired IDs.** An ID is retired in prose, on the line that names it, with
  the word ``retired`` or ``withdrawn`` (any case): "KPI-02 is retired". Every
  ID on such a line (:func:`retired_lines`) is exempt from :func:`dangling`;
  the same ID cited on another line still dangles.

``npu-trace validate`` reports them as ``dangling-reference`` warnings; they
never fail a gate. Everything here is pure.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from npu_harness import ids, versioning
from npu_harness.layout import HEADERS, Layout
from npu_harness.tables import find_tables, iter_tables, mask_ignored_lines, split_lines

#: Folder of the decision records (``ADR-NNNN-<slug>.md``).
DECISIONS_DIR = "docs/decisions"

#: Every citable ID kind: the contract's IDs plus benchmark rows (``BM-NN``).
PATTERNS: Mapping[str, str] = MappingProxyType({**ids.ID_PATTERNS, "BM": r"BM-\d{2,}"})

#: ``(kind, artifact key, table kind)``: where each kind's IDs are defined.
DEFINING: tuple[tuple[str, str, str], ...] = (
    ("IDEA", "ideation", "idea"),
    ("WL", "workloads", "workload"),
    ("MR", "mrd", "mrd"),
    ("COMP", "competitors", "competitor"),
    ("BM", "benchmarks", "benchmark"),
    ("PR", "prd", "prd"),
    ("REQ", "srs", "srs"),
    ("SPEC", "spec", "spec"),
    ("RISK", "risk_register", "risk"),
    # Phase 2 (contract §3)
    ("REF", "sota_survey", "reference"),
    ("TECH", "sota_survey", "technique"),
    ("CAND", "arch_selection", "candidate"),
    ("DP", "design_space", "design_point"),
    ("KPI", "performance_model", "kpi"),
    ("BLK", "arch_spec", "block"),
    ("VP", "verification_plan", "vp"),
    # Phase 3 (contract §3)
    ("IP", "rtl_design", "ip"),
    ("WAIV", "waivers", "waiver"),
    ("TEST", "verification_status", "test"),
)
#: Folder of the performance-model run records (``RUN-<10 hex>.json``).
RUNS_DIR = "perf/runs"
#: Folder of the EDA run records (Phase 3 contract §5.1).
EDA_RUNS_DIR = "eda/runs"

#: Any citable ID as a whole word.
ANY_ID = re.compile(
    r"(?<![\w-])(?:" + "|".join(f"(?:{p})" for p in PATTERNS.values()) + r")(?![\w-])"
)
#: The SPEC numbering scheme ("SPEC-001 to SPEC-499", "SPEC-501 to SPEC-999", as the
#: spec-sheet template states it) names ranges, not rows. Any other range cites both bounds.
_SCHEME = re.compile(
    r"(?<![\w-])`?SPEC-(?:001`?[ \t]*(?:to|through|\u2013|-|\.\.)[ \t]*`?SPEC-499"
    r"|501`?[ \t]*(?:to|through|\u2013|-|\.\.)[ \t]*`?SPEC-999)`?(?![\w-])"
)
_FULL = tuple((kind, re.compile(rf"^{pattern}$")) for kind, pattern in PATTERNS.items())
#: A word that retires every ID on its line (Phase 1 contract §4 "Cited IDs").
RETIRED = re.compile(r"(?<![\w-])(?:retired|withdrawn)(?![\w-])", re.IGNORECASE)
#: Headers of the tables that record a document's history, not its evidence.
RECORD_HEADERS: tuple[tuple[str, ...], ...] = (
    versioning.CONTROL_HEADER,
    versioning.REVISION_HEADER,
)
_ADR_FILE = re.compile(r"^(ADR-\d{4,})(?:-[^/]*)?\.md$")
_RUN_FILE = re.compile(r"^(RUN-[0-9a-f]{10})\.json$")

#: Kind to ``(where its IDs are defined, the IDs defined there)``.
Known = Mapping[str, tuple[str, frozenset[str]]]


@dataclass(frozen=True)
class Citation:
    """One trace ID cited in a document.

    Attributes:
        ref: The ID, for example ``SPEC-517``.
        kind: Its kind, for example ``SPEC``.
        line: 1-based line of the citation.
    """

    ref: str
    kind: str
    line: int


def kind_of(ref: str) -> str:
    """Return the kind of a citable ID.

    Args:
        ref: An ID found by :func:`cited`.

    Returns:
        Its kind (``BM`` for benchmark rows).
    """
    return next(kind for kind, pattern in _FULL if pattern.match(ref))


def cited(text: str) -> tuple[Citation, ...]:
    """Find every trace ID cited in a document.

    Args:
        text: Markdown document.

    Returns:
        The citations in document order, each ID once per line; code blocks
        and HTML comments are skipped, and so is the statement of the SPEC
        numbering scheme ("SPEC-001 to SPEC-499", "SPEC-501 to SPEC-999").
        Any other range ("SPEC-501 to SPEC-517") cites both of its bounds.
    """
    return tuple(
        Citation(ref, kind_of(ref), number)
        for number, line in enumerate(mask_ignored_lines(text), start=1)
        for ref in dict.fromkeys(ANY_ID.findall(_SCHEME.sub(" ", line)))
    )


def record_lines(text: str) -> frozenset[int]:
    """Return the lines of a document's control table and revision-history table.

    Args:
        text: Markdown document.

    Returns:
        The 1-based lines (header, delimiter and body rows) of every table whose
        header is the document control table's or the revision history's;
        tables inside code blocks or HTML comments do not count.
    """
    return frozenset(
        line
        for table in iter_tables(text)
        if table.header in RECORD_HEADERS
        for line in range(table.start_line, max((table.start_line + 1, *table.row_lines)) + 1)
    )


def without_records(text: str) -> str:
    """Blank the control-table and revision-history rows of a document.

    Args:
        text: Markdown document.

    Returns:
        The document with the lines of :func:`record_lines` emptied, so line
        numbers are kept; what is left are the document's citations.
    """
    history = record_lines(text)
    return "".join(
        ("" if number in history else line) + "\n"
        for number, line in enumerate(split_lines(text), start=1)
    )


def retired_lines(text: str) -> frozenset[int]:
    """Return the lines that retire the IDs they name.

    Args:
        text: Markdown document.

    Returns:
        The 1-based lines, outside code blocks and HTML comments, that hold the
        word ``retired`` or ``withdrawn`` (any case).
    """
    return frozenset(
        number
        for number, line in enumerate(mask_ignored_lines(text), start=1)
        if RETIRED.search(line)
    )


def adr_ids(names: Iterable[str]) -> frozenset[str]:
    """Return the decision-record IDs named by files in ``docs/decisions/``.

    Args:
        names: File names (not paths), for example ``ADR-0002-pilot-pdk.md``.

    Returns:
        The ``ADR-NNNN`` IDs of the Markdown files named that way.
    """
    return frozenset(m.group(1) for m in map(_ADR_FILE.match, names) if m)


def run_ids(names: Iterable[str]) -> frozenset[str]:
    """Return the run IDs named by files in ``perf/runs/``.

    Args:
        names: File names (not paths), for example ``RUN-3fa9c2d1e0.json``.

    Returns:
        The ``RUN-`` IDs of the record files named that way.
    """
    return frozenset(m.group(1) for m in map(_RUN_FILE.match, names) if m)


def defined(
    docs: Mapping[str, str],
    lay: Layout,
    adr_names: Iterable[str],
    run_names: Iterable[str] | None = None,
    eda_run_names: Iterable[str] | None = None,
) -> Known:
    """Collect the IDs the project defines, per kind.

    Args:
        docs: Project-relative path to text of the documents read.
        lay: The project's document layout.
        adr_names: File names in ``docs/decisions/`` (empty when the folder is
            missing).
        run_names: File names in ``perf/runs/``; None when the folder does not
            exist.
        eda_run_names: File names in ``eda/runs/``; None when the folder does
            not exist. Run IDs are checked when either store exists.

    Returns:
        For each kind whose defining document is in ``docs`` (always for
        ``ADR``, and for ``RUN`` when a run store exists): where its IDs are
        defined and the IDs of its machine table's ``ID`` column. A run is
        defined in ``perf/runs``, ``eda/runs`` or ``perf/runs or eda/runs``
        (the stores that exist).
    """
    known: dict[str, tuple[str, frozenset[str]]] = {}
    for kind, key, table in DEFINING:
        path = lay.path(key)
        if path in docs:
            rows = (row for found in find_tables(docs[path], HEADERS[table]) for row in found.rows)
            known[kind] = (path, frozenset(row[0] for row in rows))
    known["ADR"] = (DECISIONS_DIR, adr_ids(adr_names))
    stores = [
        (folder, names)
        for folder, names in ((RUNS_DIR, run_names), (EDA_RUNS_DIR, eda_run_names))
        if names is not None
    ]
    if stores:
        found = frozenset().union(*(run_ids(names) for _, names in stores))
        known["RUN"] = (" or ".join(folder for folder, _ in stores), found)
    return MappingProxyType(known)


def run_files(ref: str, where_runs: str) -> str:
    """Name the record files that would define a run ID.

    Args:
        ref: A ``RUN-`` ID.
        where_runs: Where runs are defined (``known["RUN"][0]`` of
            :func:`defined`), for example ``perf/runs or eda/runs``.

    Returns:
        For example ``perf/runs/RUN-0123456789.json or eda/runs/RUN-0123456789.json``.
    """
    return " or ".join(f"{folder}/{ref}.json" for folder in where_runs.split(" or "))


def where(known: Known, kind: str) -> str:
    """Return where IDs of a kind are defined.

    Args:
        known: From :func:`defined`.
        kind: An ID kind present in ``known``.

    Returns:
        The defining document, ``docs/decisions`` for ADRs, or the run stores
        (``perf/runs``, ``eda/runs`` or both) for runs.
    """
    return known[kind][0]


def dangling(text: str, known: Known) -> tuple[Citation, ...]:
    """Find citations of IDs that no project document defines.

    Args:
        text: Markdown document.
        known: From :func:`defined`.

    Returns:
        The citations whose kind is in ``known`` and whose ID is not, except
        those on a line that retires its IDs (:func:`retired_lines`) and those
        in the control or revision-history table (:func:`record_lines`), which
        are history and may name deleted runs or removed rows.
    """
    exempt = retired_lines(text) | record_lines(text)
    return tuple(
        found
        for found in cited(text)
        if found.kind in known
        and found.ref not in known[found.kind][1]
        and found.line not in exempt
    )
