"""Requirements trace graph: MR -> PR -> REQ -> SPEC (contract section 3).

The chain runs upward: a SPEC row's ``Req`` cell names REQ IDs, a REQ's
``Source`` names PR or MR IDs, and a PR's ``Source`` names MR IDs. This module
builds the graph from the four documents, finds dangling references, MRs that
no PR or REQ covers, SPEC rows that trace to no REQ, and ``Must`` REQs that no
SPEC row carries (a warning when their verification is ``Test``), and renders
the deterministic traceability matrix (``traceability.md`` of the layout).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from npu_harness import ids
from npu_harness.layout import HEADERS, LAYOUTS, Layout
from npu_harness.tables import find_tables

MRD_PATH = LAYOUTS[1].path("mrd")
PRD_PATH = LAYOUTS[1].path("prd")
SRS_PATH = LAYOUTS[1].path("srs")
SPEC_PATH = LAYOUTS[1].path("spec")

_DASH = "—"

#: Node kinds, in trace order.
KINDS: tuple[str, ...] = ("MR", "PR", "REQ", "SPEC")


@dataclass(frozen=True)
class Node:
    """One traced item.

    Attributes:
        id: The item ID, for example ``REQ-PERF-001``.
        kind: ``MR``, ``PR``, ``REQ`` or ``SPEC``.
        refs: Upward references found in its Source or Req cell.
        priority: ``Must``/``Should``/``Could`` (empty for SPEC rows).
        verification: Verification method (REQ only, else empty).
        path: Defining document.
        line: 1-based line of the row.
    """

    id: str
    kind: str
    refs: tuple[str, ...]
    priority: str
    verification: str
    path: str
    line: int


@dataclass(frozen=True)
class Dangling:
    """A reference to an ID that no document defines.

    Attributes:
        source: ID of the referencing node.
        ref: The missing ID.
        path: Document of the referencing row.
        line: Line of the referencing row.
    """

    source: str
    ref: str
    path: str
    line: int


@dataclass(frozen=True)
class TraceIndex:
    """Reverse links built once per report, so lookups take constant time.

    Attributes:
        prs_by_mr: MR ID to the PRs whose Source names it, in document order.
        reqs_by_ref: MR or PR ID to the REQs whose Source names it.
        specs_by_req: REQ ID to the SPEC rows whose Req names it.
        position: Node ID to its index in the report's node order.
    """

    prs_by_mr: Mapping[str, tuple[str, ...]]
    reqs_by_ref: Mapping[str, tuple[str, ...]]
    specs_by_req: Mapping[str, tuple[str, ...]]
    position: Mapping[str, int]


def _reverse(nodes: tuple[Node, ...], kind: str) -> dict[str, tuple[str, ...]]:
    """Map each referenced ID to the IDs of ``kind`` nodes that reference it."""
    found: dict[str, list[str]] = {}
    for node in nodes:
        if node.kind == kind:
            for ref in node.refs:
                found.setdefault(ref, []).append(node.id)
    return {ref: tuple(dict.fromkeys(ids_)) for ref, ids_ in found.items()}


def build_index(nodes: tuple[Node, ...]) -> TraceIndex:
    """Build the reverse-link index of a node set.

    Args:
        nodes: Nodes from :func:`collect_nodes`.

    Returns:
        The index.
    """
    return TraceIndex(
        _reverse(nodes, "PR"),
        _reverse(nodes, "REQ"),
        _reverse(nodes, "SPEC"),
        {node.id: number for number, node in enumerate(nodes)},
    )


@dataclass(frozen=True)
class TraceReport:
    """The analysed trace graph.

    Attributes:
        nodes: All nodes, in MR, PR, REQ, SPEC order.
        dangling: References that do not resolve.
        uncovered: MR IDs that no PR or REQ references.
        uncovered_must: The subset of ``uncovered`` with priority ``Must``.
        orphan_specs: SPEC IDs without a resolving REQ reference.
        untraced_must_reqs: ``Must`` REQs with ``Test`` verification that no
            SPEC row carries (warning only).
        index: Reverse links (see :class:`TraceIndex`).
    """

    nodes: tuple[Node, ...]
    dangling: tuple[Dangling, ...]
    uncovered: tuple[str, ...]
    uncovered_must: tuple[str, ...]
    orphan_specs: tuple[str, ...]
    untraced_must_reqs: tuple[str, ...]
    index: TraceIndex = field(compare=False)

    @property
    def ok(self) -> bool:
        """True when there are no dangling references and no uncovered Must MR."""
        return not self.dangling and not self.uncovered_must


@dataclass(frozen=True)
class NodeSource:
    """Where one node kind is defined and which column holds its upward refs.

    Attributes:
        kind: Node kind (``MR``, ``PR``, ``REQ`` or ``SPEC``).
        path: Defining document.
        table: Machine-table kind in that document.
        ref_col: Column with upward references, or None for MR rows.
        ref_kinds: ID kinds that column may reference.
    """

    kind: str
    path: str
    table: str
    ref_col: str | None
    ref_kinds: tuple[str, ...]


def sources_for(lay: Layout) -> tuple[NodeSource, ...]:
    """Return where each node kind is defined in a document layout.

    Args:
        lay: The project's layout.

    Returns:
        The MR, PR, REQ and SPEC sources.
    """
    return (
        NodeSource("MR", lay.path("mrd"), "mrd", None, ()),
        NodeSource("PR", lay.path("prd"), "prd", "Source", ("MR",)),
        NodeSource("REQ", lay.path("srs"), "srs", "Source", ("PR", "MR")),
        NodeSource("SPEC", lay.path("spec"), "spec", "Req", ("REQ",)),
    )


#: Layout-1 sources (kept for callers written before layout 2).
SOURCES: tuple[NodeSource, ...] = sources_for(LAYOUTS[1])


def _nodes_from(source: NodeSource, text: str) -> tuple[Node, ...]:
    """Extract the nodes of one kind from one document."""
    header = HEADERS[source.table]
    nodes = []
    for found in find_tables(text, header):
        for row, line in zip(found.rows, found.row_lines, strict=True):
            cells = dict(zip(header, row, strict=True))
            if not ids.is_id(source.kind, cells["ID"]):
                continue
            refs = ids.find_ids(cells[source.ref_col], source.ref_kinds) if source.ref_col else ()
            priority = cells.get("Priority", "")
            verification = cells.get("Verification", "")
            nodes.append(
                Node(cells["ID"], source.kind, refs, priority, verification, source.path, line)
            )
    return tuple(nodes)


def collect_nodes(
    docs: Mapping[str, str], sources: tuple[NodeSource, ...] = SOURCES
) -> tuple[Node, ...]:
    """Build trace nodes from the MRD, PRD, SRS and spec-sheet texts.

    Rows whose ID is malformed are skipped (the validators report them); for a
    duplicated ID the first row wins.

    Args:
        docs: Project-relative path to document text; missing documents are
            simply absent from the mapping.
        sources: Where each kind is defined (:func:`sources_for`); layout 1
            by default.

    Returns:
        The nodes, in MR, PR, REQ, SPEC order.
    """
    nodes: list[Node] = []
    seen: set[str] = set()
    for source in sources:
        if source.path not in docs:
            continue
        for node in _nodes_from(source, docs[source.path]):
            if node.id not in seen:
                seen.add(node.id)
                nodes.append(node)
    return tuple(nodes)


def _of_kind(nodes: tuple[Node, ...], kind: str) -> tuple[Node, ...]:
    """Return the nodes of one kind."""
    return tuple(node for node in nodes if node.kind == kind)


def build_report(nodes: tuple[Node, ...]) -> TraceReport:
    """Analyse the trace graph.

    Args:
        nodes: Nodes from :func:`collect_nodes`.

    Returns:
        The report.
    """
    defined = {node.id for node in nodes}
    dangling = tuple(
        Dangling(node.id, ref, node.path, node.line)
        for node in nodes
        for ref in node.refs
        if ref not in defined
    )
    referenced = {ref for node in nodes if node.kind in ("PR", "REQ") for ref in node.refs}
    mrs = _of_kind(nodes, "MR")
    uncovered = tuple(mr.id for mr in mrs if mr.id not in referenced)
    uncovered_must = tuple(mr.id for mr in mrs if mr.id in uncovered and mr.priority == "Must")
    specs = _of_kind(nodes, "SPEC")
    orphans = tuple(s.id for s in specs if not any(ref in defined for ref in s.refs))
    in_spec = {ref for spec in specs for ref in spec.refs}
    untraced = tuple(
        req.id
        for req in _of_kind(nodes, "REQ")
        if req.priority == "Must" and req.verification == "Test" and req.id not in in_spec
    )
    index = build_index(nodes)
    return TraceReport(nodes, dangling, uncovered, uncovered_must, orphans, untraced, index)


def prs_for(report: TraceReport, mr: str) -> tuple[str, ...]:
    """Return the PRs that reference an MR.

    Args:
        report: The trace report.
        mr: An MR ID.

    Returns:
        PR IDs, in document order.
    """
    return report.index.prs_by_mr.get(mr, ())


def reqs_for(report: TraceReport, mr: str) -> tuple[str, ...]:
    """Return the REQs that trace to an MR directly or through a PR.

    Args:
        report: The trace report.
        mr: An MR ID.

    Returns:
        REQ IDs, in document order.
    """
    found = {
        req
        for target in (mr, *prs_for(report, mr))
        for req in report.index.reqs_by_ref.get(target, ())
    }
    return tuple(sorted(found, key=report.index.position.__getitem__))


def specs_for(report: TraceReport, req: str) -> tuple[str, ...]:
    """Return the SPEC rows that carry a REQ.

    Args:
        report: The trace report.
        req: A REQ ID.

    Returns:
        SPEC IDs, in document order.
    """
    return report.index.specs_by_req.get(req, ())


def _join(items: tuple[str, ...]) -> str:
    """Join IDs for a table cell, or an em dash when there are none."""
    return ", ".join(items) if items else _DASH


def _chain(report: TraceReport, mr: Node) -> dict[str, Any]:
    """Return the downstream chain of one MR."""
    reqs = reqs_for(report, mr.id)
    specs = tuple(dict.fromkeys(s for req in reqs for s in specs_for(report, req)))
    return {
        "mr": mr.id,
        "priority": mr.priority,
        "pr": list(prs_for(report, mr.id)),
        "req": list(reqs),
        "spec": list(specs),
    }


def issue_lines(report: TraceReport) -> tuple[str, ...]:
    """Describe every trace problem, one line each.

    Args:
        report: The trace report.

    Returns:
        Error lines first (dangling, uncovered Must MRs), then warnings.
    """
    lines = [
        f"dangling reference: {d.source} -> {d.ref} ({d.path}:{d.line})" for d in report.dangling
    ]
    lines += [f"uncovered Must MR: {mr}" for mr in report.uncovered_must]
    others = tuple(mr for mr in report.uncovered if mr not in report.uncovered_must)
    lines += [f"warning: uncovered Should/Could MR: {mr}" for mr in others]
    lines += [f"orphan SPEC row (no resolving REQ): {spec}" for spec in report.orphan_specs]
    lines += [
        f"warning: Must REQ verified by Test has no SPEC row: {req}"
        for req in report.untraced_must_reqs
    ]
    return tuple(lines)


def render_matrix(report: TraceReport) -> str:
    """Render ``docs/requirements/traceability.md``.

    The output depends only on IDs, priorities, verification methods and
    links, so it changes only when the trace changes.

    Args:
        report: The trace report.

    Returns:
        The Markdown document.
    """
    counts = {kind: len(_of_kind(report.nodes, kind)) for kind in KINDS}
    lines = [
        "# Traceability matrix",
        "",
        "Generated by `npu-trace matrix --write`. Do not edit by hand; regenerate after "
        "changing the MRD, PRD, SRS or target spec sheet.",
        "",
        "## Summary",
        "",
        "| Item | Count |",
        "| --- | --- |",
        *(f"| {kind} | {count} |" for kind, count in counts.items()),
        f"| Dangling references | {len(report.dangling)} |",
        f"| Uncovered MR | {len(report.uncovered)} |",
        f"| Orphan SPEC rows | {len(report.orphan_specs)} |",
        "",
        "## MR to PR to REQ to SPEC",
        "",
        "| MR | Priority | PR | REQ | SPEC |",
        "| --- | --- | --- | --- | --- |",
    ]
    for mr in _of_kind(report.nodes, "MR"):
        chain = _chain(report, mr)
        cells = (
            chain["mr"],
            chain["priority"],
            *(_join(tuple(chain[k])) for k in ("pr", "req", "spec")),
        )
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "",
        "## REQ to SPEC",
        "",
        "| REQ | Priority | Verification | Source | SPEC |",
        "| --- | --- | --- | --- | --- |",
    ]
    for req in _of_kind(report.nodes, "REQ"):
        cells = (
            req.id,
            req.priority,
            req.verification,
            _join(req.refs),
            _join(specs_for(report, req.id)),
        )
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "## Issues", ""]
    lines += [f"- {line}" for line in _summary_issues(report)] or ["No issues."]
    return "\n".join(lines) + "\n"


def _summary_issues(report: TraceReport) -> tuple[str, ...]:
    """Return the grouped issue bullets for the rendered matrix."""
    others = tuple(mr for mr in report.uncovered if mr not in report.uncovered_must)
    groups = (
        ("Dangling references", tuple(f"{d.source} -> {d.ref}" for d in report.dangling)),
        ("Uncovered MR (Must)", report.uncovered_must),
        ("Uncovered MR (Should/Could)", others),
        ("Orphan SPEC rows", report.orphan_specs),
        ("Must REQ verified by Test without a SPEC row", report.untraced_must_reqs),
    )
    return tuple(f"{title}: {', '.join(items)}" for title, items in groups if items)


def matrix_is_current(existing: str, report: TraceReport) -> bool:
    """Return True when a written matrix matches the current trace.

    Args:
        existing: Text of the traceability document on disk.
        report: The current trace report.

    Returns:
        Whether a regeneration would change nothing (trailing whitespace aside).
    """
    return existing.rstrip() == render_matrix(report).rstrip()


def report_to_dict(report: TraceReport) -> dict[str, Any]:
    """Convert a report to JSON-ready data.

    Args:
        report: The trace report.

    Returns:
        A dict with ``ok``, ``counts``, ``chains`` and the issue lists.
    """
    return {
        "ok": report.ok,
        "counts": {k: len(_of_kind(report.nodes, k)) for k in KINDS},
        "chains": [_chain(report, mr) for mr in _of_kind(report.nodes, "MR")],
        "dangling": [
            {"source": d.source, "ref": d.ref, "path": d.path, "line": d.line}
            for d in report.dangling
        ],
        "uncovered": list(report.uncovered),
        "uncovered_must": list(report.uncovered_must),
        "orphan_specs": list(report.orphan_specs),
        "untraced_must_reqs": list(report.untraced_must_reqs),
    }
