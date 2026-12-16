#!/usr/bin/env python3
"""Architecture selection matrix: validate, total and render (Phase 2 contract §4.1).

Reads ``docs/architecture-and-plan/architecture/architecture-selection.md``:

* the **Selection matrix**, found by its header prefix
  ``| Selection criterion | Weight | Req |`` followed by one ``CAND-`` column
  per candidate; and
* the **Candidate table**
  ``| ID | Candidate | Based on | Techniques | Design points | Score | Decision | Rationale |``.

``check`` validates both tables: weights are numbers >= 0 summing to
1.00 +/- 0.01, every criterion cites ``REQ-`` IDs, scores are 0-10, every
candidate has a column and every column is a candidate, candidate IDs are
unique ``CAND-NN``, Based on cites ``REF-`` IDs, Techniques ``TECH-`` IDs or
``—``, Design points ``DP-`` IDs, each Score equals the candidate's weighted
total within 0.05, Decision is ``Selected``, ``Fallback`` or ``Rejected`` with
exactly one ``Selected`` holding the highest total (ties allowed), a rejected
candidate gives its reason, and at least ``--min-candidates`` candidates exist.
With ``--survey`` and ``--design-space`` it also checks that every ``REF-``,
``TECH-`` and ``DP-`` exists and that the selected candidate includes the
design point marked ``Yes`` in design-space.md. Template sample markers
(``EXAMPLE``) left in a table are problems.

``totals`` prints the ``## Weighted totals`` section (``--write`` puts it in
the file, replacing the old one, or right after the section that holds the
Selection matrix when there is none).

The weighted total of a candidate is the sum of weight x score over the
criteria divided by the sum of the weights, so a total stays on the 0-10
scale even when the weights miss 1.00 by the allowed tolerance.

Standard library only (Python >= 3.11). Pure functions do the work; ``main``
and ``_read`` are the only I/O.

Example:
    cd docs/architecture-and-plan/architecture
    python3 selection_matrix.py check architecture-selection.md \
        --survey sota-survey.md --design-space design-space.md
    python3 selection_matrix.py totals architecture-selection.md --write
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType

SELECTION_PREFIX: tuple[str, ...] = ("Selection criterion", "Weight", "Req")
CANDIDATE_HEADER: tuple[str, ...] = (
    "ID",
    "Candidate",
    "Based on",
    "Techniques",
    "Design points",
    "Score",
    "Decision",
    "Rationale",
)
REFERENCE_PREFIX: tuple[str, ...] = ("ID", "Architecture", "Organisation")
TECHNIQUE_PREFIX: tuple[str, ...] = ("ID", "Technique", "Category")
DESIGN_POINT_PREFIX: tuple[str, ...] = ("ID", "Dataflow", "MACs")
DECISIONS: tuple[str, ...] = ("Selected", "Fallback", "Rejected")
TOTALS_HEADING = "## Weighted totals"
SOURCES = "## Sources"
WEIGHT_TOLERANCE = 0.01
SCORE_TOLERANCE = 0.05
SCORE_MIN, SCORE_MAX = 0.0, 10.0
DEFAULT_MIN_CANDIDATES = 3

_AREAS = "PERF|PWR|AREA|MEM|NUM|IF|SW|SEC|PKG|REL|DBG|CLK|PROC|SAF"
_ID = MappingProxyType(
    {
        "CAND": re.compile(r"^CAND-\d{2,}$"),
        "REF": re.compile(r"^REF-[a-z0-9]+(?:-[a-z0-9]+)*$"),
        "TECH": re.compile(r"^TECH-\d{2,}$"),
        "DP": re.compile(r"^DP-\d{2,}$"),
        "REQ": re.compile(rf"^REQ-(?:{_AREAS})-\d{{3,}}$"),
    }
)
_EMPTY = frozenset({"", "—", "–", "-", "n/a", "N/A"})
_TAG = re.compile(r"\[[SA]\d+\]")
_ALIGN = re.compile(r"^:?-+:?$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_EXAMPLE = re.compile(r"(?<![\w])EXAMPLE(?![\w])")
_TIE = 1e-9


@dataclass(frozen=True)
class Problem:
    """One validation finding.

    Attributes:
        line: 1-based line in the file (0 for the whole file).
        rule: Short rule name.
        message: What is wrong and how to fix it.
    """

    line: int
    rule: str
    message: str

    def render(self, path: str) -> str:
        """Return ``path:line: error: [rule] message``."""
        return f"{path}:{self.line}: error: [{self.rule}] {self.message}"


@dataclass(frozen=True)
class Criterion:
    """One row of the Selection matrix.

    Attributes:
        name: Criterion text.
        weight: Parsed weight, or None when the cell is not a number.
        weight_cell: Raw weight cell.
        req: Raw Req cell.
        scores: Candidate ID to parsed score (None when not a number).
        cells: Candidate ID to raw score cell.
        line: 1-based line of the row.
    """

    name: str
    weight: float | None
    weight_cell: str
    req: str
    scores: Mapping[str, float | None]
    cells: Mapping[str, str]
    line: int


@dataclass(frozen=True)
class Matrix:
    """The Selection matrix.

    Attributes:
        candidates: Candidate columns, in header order.
        criteria: Rows, in order.
        line: 1-based line of the header.
    """

    candidates: tuple[str, ...]
    criteria: tuple[Criterion, ...]
    line: int


@dataclass(frozen=True)
class Candidate:
    """One row of the Candidate table.

    Attributes:
        id: ``CAND-NN``.
        name: Candidate name.
        based_on: ``REF-`` items of the Based-on cell.
        techniques: ``TECH-`` items (empty for ``—``).
        design_points: ``DP-`` items.
        score: Parsed Score, or None.
        decision: Decision cell.
        rationale: Rationale cell.
        line: 1-based line of the row.
        cells: The raw cells, for marker checks.
    """

    id: str
    name: str
    based_on: tuple[str, ...]
    techniques: tuple[str, ...]
    design_points: tuple[str, ...]
    score: float | None
    decision: str
    rationale: str
    line: int
    cells: tuple[str, ...]


@dataclass(frozen=True)
class Selection:
    """Both tables of one document.

    Attributes:
        matrix: The first Selection matrix, or None.
        candidates: Rows of every Candidate table, in order.
        candidate_line: Line of the first Candidate table header (0: none).
    """

    matrix: Matrix | None
    candidates: tuple[Candidate, ...]
    candidate_line: int = 0


# --------------------------------------------------------------------------
# Table parsing
# --------------------------------------------------------------------------

Row = tuple[str, ...]
RawTable = tuple[Row, tuple[tuple[Row, int], ...], int]


def split_row(line: str) -> Row:
    r"""Split a pipe-table row into trimmed cells (``\|`` is a literal pipe).

    Args:
        line: One table row.

    Returns:
        The cells without the outer pipes.
    """
    body = line.strip().replace("\\|", "\0")
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return tuple(cell.replace("\0", "|").strip() for cell in body.split("|"))


def masked_lines(text: str) -> tuple[str, ...]:
    """Return the lines with fenced code blocks blanked (line numbers kept).

    Args:
        text: Markdown text.

    Returns:
        One entry per line.
    """
    out: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        opening = _FENCE.match(line)
        if fence is None and opening:
            fence = opening.group(1)
            out.append("")
        elif fence is not None:
            stripped = line.strip()
            if stripped.startswith(fence) and set(stripped) == {fence[0]}:
                fence = None
            out.append("")
        else:
            out.append(line)
    return tuple(out)


def iter_tables(text: str) -> tuple[RawTable, ...]:
    """Find every pipe table: ``(header, ((row, line), ...), header line)``.

    Args:
        text: Markdown text.

    Returns:
        The tables in document order; rows are padded or cut to the header width.
    """
    lines = masked_lines(text)
    found: list[RawTable] = []
    index = 0
    while index < len(lines) - 1:
        line = lines[index]
        if "|" not in line:
            index += 1
            continue
        header = split_row(line)
        delimiter = split_row(lines[index + 1]) if "|" in lines[index + 1] else ()
        if len(delimiter) != len(header) or not all(_ALIGN.match(c) for c in delimiter):
            index += 1
            continue
        rows: list[tuple[Row, int]] = []
        cursor = index + 2
        while cursor < len(lines) and lines[cursor].strip() and "|" in lines[cursor]:
            cells = split_row(lines[cursor])
            rows.append(((cells + ("",) * len(header))[: len(header)], cursor + 1))
            cursor += 1
        found.append((header, tuple(rows), index + 1))
        index = cursor
    return tuple(found)


def _with_prefix(text: str, prefix: Row) -> tuple[RawTable, ...]:
    """Return the tables whose header starts with ``prefix``."""
    return tuple(t for t in iter_tables(text) if t[0][: len(prefix)] == prefix)


def parse_number(cell: str) -> float | None:
    """Parse a decimal number, ignoring evidence tags and thousands separators.

    Args:
        cell: Cell text such as ``"7.5"`` or ``"8 [A2]"``.

    Returns:
        The value, or None when the cell is not a finite number.
    """
    text = _TAG.sub("", cell).replace(",", "").strip()
    try:
        value = float(text)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def split_refs(cell: str) -> tuple[str, ...]:
    """Split a comma-separated reference cell; ``—``, ``-`` and ``n/a`` mean none.

    Args:
        cell: A Based-on, Techniques, Design-points or Req cell.

    Returns:
        The trimmed, non-empty items.
    """
    if cell.strip() in _EMPTY:
        return ()
    return tuple(item.strip() for item in cell.split(",") if item.strip())


def _matrix(table: RawTable) -> Matrix:
    """Build the Matrix of one Selection-matrix table."""
    header, rows, line = table
    columns = header[len(SELECTION_PREFIX) :]
    criteria = tuple(
        Criterion(
            row[0],
            parse_number(row[1]),
            row[1],
            row[2],
            MappingProxyType({c: parse_number(v) for c, v in zip(columns, row[3:], strict=True)}),
            MappingProxyType(dict(zip(columns, row[3:], strict=True))),
            number,
        )
        for row, number in rows
    )
    return Matrix(columns, criteria, line)


def _candidate(row: Row, line: int) -> Candidate:
    """Build one Candidate from a Candidate-table row."""
    return Candidate(
        row[0],
        row[1],
        split_refs(row[2]),
        split_refs(row[3]),
        split_refs(row[4]),
        parse_number(row[5]),
        row[6],
        row[7],
        line,
        row,
    )


def parse(text: str) -> Selection:
    """Parse the Selection matrix and the Candidate table of a document.

    Args:
        text: Markdown text.

    Returns:
        The first Selection matrix and every Candidate row.
    """
    matrices = _with_prefix(text, SELECTION_PREFIX)
    candidate_tables = tuple(t for t in iter_tables(text) if t[0] == CANDIDATE_HEADER)
    candidates = tuple(_candidate(row, line) for t in candidate_tables for row, line in t[1])
    first_line = candidate_tables[0][2] if candidate_tables else 0
    return Selection(_matrix(matrices[0]) if matrices else None, candidates, first_line)


def ids_in(text: str, prefix: Row) -> frozenset[str]:
    """Return the ID-column values of every table whose header starts with ``prefix``.

    Args:
        text: Markdown text.
        prefix: Leading header cells; the first must be ``ID``.

    Returns:
        The IDs.
    """
    return frozenset(row[0] for t in _with_prefix(text, prefix) for row, _ in t[1] if row[0])


def survey_ids(text: str) -> tuple[frozenset[str], frozenset[str]]:
    """Return the ``REF-`` and ``TECH-`` IDs defined in sota-survey.md.

    Args:
        text: The survey's text.

    Returns:
        ``(reference IDs, technique IDs)``.
    """
    return ids_in(text, REFERENCE_PREFIX), ids_in(text, TECHNIQUE_PREFIX)


def design_points(text: str) -> tuple[frozenset[str], str | None]:
    """Return the design-point IDs of design-space.md and the selected one.

    Args:
        text: The design-space document's text.

    Returns:
        ``(IDs, the ID whose Selected cell is Yes, or None)``.
    """
    tables = _with_prefix(text, DESIGN_POINT_PREFIX)
    rows = [row for t in tables for row, _ in t[1] if "Selected" in t[0]]
    column = tables[0][0].index("Selected") if rows else 0
    selected = next((row[0] for row in rows if row[column] == "Yes"), None)
    return ids_in(text, DESIGN_POINT_PREFIX), selected


# --------------------------------------------------------------------------
# Totals
# --------------------------------------------------------------------------


def weighted_totals(matrix: Matrix) -> dict[str, float]:
    """Return each candidate's weighted total on the 0-10 scale.

    The total is the sum of weight x score divided by the sum of the weights;
    rows whose weight is not a number, and scores that are not numbers, count
    as zero. With no positive weight every total is zero.

    Args:
        matrix: The Selection matrix.

    Returns:
        Candidate ID to total.
    """
    weights = [max(c.weight or 0.0, 0.0) for c in matrix.criteria]
    total_weight = sum(weights)
    if total_weight <= 0:
        return {cand: 0.0 for cand in matrix.candidates}
    return {
        cand: sum(
            w * (c.scores[cand] or 0.0) for w, c in zip(weights, matrix.criteria, strict=True)
        )
        / total_weight
        for cand in matrix.candidates
    }


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------


def _is(kind: str, text: str) -> bool:
    """Return True when ``text`` is an ID of ``kind``."""
    return bool(_ID[kind].match(text))


def _matrix_problems(matrix: Matrix, ids: tuple[str, ...]) -> list[Problem]:
    """Validate the Selection matrix's columns, weights, Req cells and scores."""
    problems: list[Problem] = []
    seen: set[str] = set()
    for column in matrix.candidates:
        if not _is("CAND", column) or column in seen or column not in ids:
            message = f"column '{column}' must be a CAND- ID of the Candidate table, used once"
            problems.append(Problem(matrix.line, "column", message))
        seen.add(column)
    for missing in (cid for cid in ids if cid not in matrix.candidates):
        problems.append(Problem(matrix.line, "column", f"candidate {missing} has no column"))
    for row in matrix.criteria:
        if row.weight is None or row.weight < 0:
            message = f"{row.name}: weight '{row.weight_cell}' must be a number >= 0"
            problems.append(Problem(row.line, "weight", message))
        reqs = split_refs(row.req)
        if not reqs or not all(_is("REQ", item) for item in reqs):
            message = f"{row.name}: Req '{row.req}' must be one or more REQ- IDs"
            problems.append(Problem(row.line, "req", message))
        for cand, score in row.scores.items():
            if score is None or not SCORE_MIN <= score <= SCORE_MAX:
                message = f"{row.name}: {cand} score '{row.cells[cand]}' must be a number 0-10"
                problems.append(Problem(row.line, "score", message))
    weights = [row.weight for row in matrix.criteria if row.weight is not None]
    if abs(sum(weights) - 1.0) > WEIGHT_TOLERANCE + 1e-9:
        message = f"weights sum to {sum(weights):.3f}; they must sum to 1.00 ± 0.01"
        problems.append(Problem(matrix.line, "weights-sum", message))
    return problems


def _refs_problem(cand: Candidate, items: tuple[str, ...], kind: str, rule: str) -> list[Problem]:
    """Report a reference cell that is empty (for required kinds) or holds other IDs."""
    if all(_is(kind, item) for item in items) and (items or kind == "TECH"):
        return []
    message = f"{cand.id}: {rule.replace('-', ' ')} must list {kind}- IDs"
    return [Problem(cand.line, rule, message)]


def _candidate_problems(cand: Candidate, seen: set[str]) -> list[Problem]:
    """Validate one Candidate row on its own."""
    problems: list[Problem] = []
    if not _is("CAND", cand.id):
        problems.append(Problem(cand.line, "bad-id", f"'{cand.id}' is not a CAND-NN ID"))
    elif cand.id in seen:
        problems.append(Problem(cand.line, "duplicate-id", f"{cand.id} is used more than once"))
    seen.add(cand.id)
    problems += _refs_problem(cand, cand.based_on, "REF", "based-on")
    problems += _refs_problem(cand, cand.techniques, "TECH", "techniques")
    problems += _refs_problem(cand, cand.design_points, "DP", "design-points")
    if cand.score is None:
        problems.append(Problem(cand.line, "score", f"{cand.id}: Score must be a number"))
    if cand.decision not in DECISIONS:
        message = f"{cand.id}: Decision '{cand.decision}' must be one of: {', '.join(DECISIONS)}"
        problems.append(Problem(cand.line, "decision", message))
    if cand.decision == "Rejected" and not cand.rationale.strip():
        message = f"{cand.id}: a rejected candidate names the criterion or KPI it misses"
        problems.append(Problem(cand.line, "rationale", message))
    return problems


def _decision_problems(sel: Selection, totals: Mapping[str, float]) -> list[Problem]:
    """Check Score against the totals and the single, best Selected candidate."""
    problems: list[Problem] = []
    for cand in sel.candidates:
        total = totals.get(cand.id)
        off = total is not None and cand.score is not None
        if off and abs(cand.score - total) > SCORE_TOLERANCE + 1e-9:
            message = f"{cand.id}: Score {cand.score:g} differs from the weighted total {total:.2f}"
            problems.append(Problem(cand.line, "total", message))
    selected = [c for c in sel.candidates if c.decision == "Selected"]
    if len(selected) != 1:
        message = f"exactly one candidate must be Selected; found {len(selected)}"
        problems.append(Problem(sel.candidate_line, "selected", message))
    elif totals:
        best = max(totals.values())
        chosen = selected[0]
        if totals.get(chosen.id, -1.0) < best - _TIE:
            message = f"{chosen.id} is Selected but another candidate has a higher weighted total"
            problems.append(Problem(chosen.line, "not-best", message))
    return problems


def _cross_problems(
    sel: Selection,
    known_refs: frozenset[str] | None,
    known_techs: frozenset[str] | None,
    known_points: frozenset[str] | None,
    selected_point: str | None,
) -> list[Problem]:
    """Check REF-, TECH- and DP- IDs against their defining documents."""
    problems: list[Problem] = []
    checks = (
        ("unknown-ref", known_refs, lambda c: c.based_on, "sota-survey.md"),
        ("unknown-tech", known_techs, lambda c: c.techniques, "sota-survey.md"),
        ("unknown-point", known_points, lambda c: c.design_points, "design-space.md"),
    )
    for rule, known, items_of, where in checks:
        if known is None:
            continue
        for cand in sel.candidates:
            for item in items_of(cand):
                if item not in known:
                    message = f"{cand.id}: {item} is not defined in {where}"
                    problems.append(Problem(cand.line, rule, message))
    chosen = [c for c in sel.candidates if c.decision == "Selected"]
    if selected_point is None or len(chosen) != 1:
        return problems
    if selected_point not in chosen[0].design_points:
        message = (
            f"{chosen[0].id} is Selected but its design points do not include {selected_point}, "
            "the design point selected in design-space.md"
        )
        problems.append(Problem(chosen[0].line, "selected-point", message))
    return problems


def _marker_problems(matrix: Matrix, candidates: tuple[Candidate, ...]) -> list[Problem]:
    """Report template sample markers left in either table."""
    rows: list[tuple[int, tuple[str, ...]]] = [(c.line, c.cells) for c in candidates]
    rows += [(r.line, (r.name, r.weight_cell, r.req, *r.cells.values())) for r in matrix.criteria]
    return [
        Problem(line, "template", "template EXAMPLE marker left in; replace the sample row")
        for line, cells in sorted(rows)
        if any(_EXAMPLE.search(cell) for cell in cells)
    ]


def _structure_problems(sel: Selection) -> list[Problem]:
    """Report a missing or empty Selection matrix or Candidate table."""
    problems: list[Problem] = []
    if sel.matrix is None:
        message = "no Selection matrix with header | Selection criterion | Weight | Req | CAND-… |"
        problems.append(Problem(0, "missing-table", message))
    if sel.candidate_line == 0:
        message = "no Candidate table with header | " + " | ".join(CANDIDATE_HEADER) + " |"
        problems.append(Problem(0, "missing-table", message))
    elif not sel.candidates:
        message = "the Candidate table has no rows"
        problems.append(Problem(sel.candidate_line, "empty-table", message))
    if sel.matrix is not None and not sel.matrix.criteria:
        message = "the Selection matrix has no rows"
        problems.append(Problem(sel.matrix.line, "empty-table", message))
    return problems


def validate(
    sel: Selection,
    min_candidates: int = DEFAULT_MIN_CANDIDATES,
    known_refs: frozenset[str] | None = None,
    known_techs: frozenset[str] | None = None,
    known_points: frozenset[str] | None = None,
    selected_point: str | None = None,
) -> tuple[Problem, ...]:
    """Validate a selection document.

    Args:
        sel: Parsed tables.
        min_candidates: Fewest candidates allowed (G3 param ``min_candidates``).
        known_refs: ``REF-`` IDs of sota-survey.md, or None to skip the check.
        known_techs: ``TECH-`` IDs of sota-survey.md, or None to skip.
        known_points: ``DP-`` IDs of design-space.md, or None to skip.
        selected_point: The ``Yes`` design point of design-space.md, or None.

    Returns:
        The problems, in a stable order; empty when the document is valid.
    """
    problems = _structure_problems(sel)
    if problems or sel.matrix is None:
        return tuple(problems)
    ids = tuple(c.id for c in sel.candidates)
    problems += _matrix_problems(sel.matrix, ids)
    seen: set[str] = set()
    for cand in sel.candidates:
        problems += _candidate_problems(cand, seen)
    if len(sel.candidates) < min_candidates:
        message = f"{len(sel.candidates)} candidates; compare at least {min_candidates}"
        problems.append(Problem(sel.candidate_line, "min-candidates", message))
    problems += _decision_problems(sel, weighted_totals(sel.matrix))
    problems += _cross_problems(sel, known_refs, known_techs, known_points, selected_point)
    problems += _marker_problems(sel.matrix, sel.candidates)
    return tuple(problems)


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------


def ranking(sel: Selection) -> tuple[tuple[str, float, str], ...]:
    """Rank candidates by weighted total, then ID.

    Args:
        sel: Parsed tables with a Selection matrix.

    Returns:
        ``(candidate, total, decision)`` per candidate, best first; the
        decision is ``—`` for a column without a Candidate row.
    """
    assert sel.matrix is not None
    totals = weighted_totals(sel.matrix)
    decisions = {c.id: c.decision for c in sel.candidates}
    order = sorted(totals, key=lambda cand: (-round(totals[cand], 9), cand))
    return tuple((cand, totals[cand], decisions.get(cand, "—")) for cand in order)


def render_totals(sel: Selection) -> str:
    """Render the ``## Weighted totals`` section.

    Args:
        sel: Parsed tables with a Selection matrix.

    Returns:
        The heading, a method sentence and the ranking table, ending with a newline.
    """
    lines = [
        TOTALS_HEADING,
        "",
        "Generated by `selection_matrix.py totals`: each candidate's weighted total is the sum of "
        "weight times score over the Selection matrix, divided by the sum of the weights, on the "
        "same zero-to-ten scale as the scores. The Score column of the Candidate table repeats it.",
        "",
        "| Rank | Candidate | Weighted total | Decision |",
        "| --- | --- | --- | --- |",
    ]
    for rank, (cand, total, decision) in enumerate(ranking(sel), start=1):
        lines.append(f"| {rank} | {cand} | {total:.2f} | {decision} |")
    return "\n".join(lines) + "\n"


def _level(line: str) -> int:
    """Return the heading level of a line (0 when it is not a heading)."""
    match = re.match(r"^(#{1,6})\s", line)
    return len(match.group(1)) if match else 0


def replace_section(text: str, heading: str, new_section: str, after_line: int = 0) -> str:
    """Replace a section, or insert it where it belongs, or append it.

    A missing section goes at the end of the section that holds ``after_line``
    (before the next heading of the same or a higher level); without
    ``after_line`` it goes before ``## Sources``; otherwise it is appended.

    Args:
        text: The document.
        heading: The section heading line, for example ``## Weighted totals``.
        new_section: The replacement, heading included.
        after_line: 1-based line the new section must follow (the Selection
            matrix header), or 0.

    Returns:
        The new document.
    """
    lines = text.splitlines(keepends=True)
    level = _level(heading)
    start = next((i for i, line in enumerate(lines) if line.rstrip() == heading), None)
    if start is None:
        if after_line:
            anchor = next(
                (i for i in range(after_line, len(lines)) if 0 < _level(lines[i]) <= level), None
            )
        else:
            anchor = next((i for i, line in enumerate(lines) if line.rstrip() == SOURCES), None)
        if anchor is None:
            joiner = "" if text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
            return text + joiner + new_section
        return "".join(lines[:anchor]) + new_section + "\n" + "".join(lines[anchor:])
    end = next(
        (i for i in range(start + 1, len(lines)) if 0 < _level(lines[i]) <= level), len(lines)
    )
    tail = "".join(lines[end:])
    return "".join(lines[:start]) + new_section + ("\n" + tail if tail else "")


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------


def _read(path: str) -> str:
    """Read a UTF-8 file."""
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="validate the Selection matrix and Candidate table")
    check.add_argument("file")
    check.add_argument("--survey", help="sota-survey.md, to check REF- and TECH- IDs")
    check.add_argument("--design-space", help="design-space.md, to check DP- IDs")
    check.add_argument("--min-candidates", type=int, default=DEFAULT_MIN_CANDIDATES)
    check.add_argument("--json", action="store_true")
    totals = sub.add_parser("totals", help="print or write the ## Weighted totals section")
    totals.add_argument("file")
    totals.add_argument("--write", action="store_true")
    totals.add_argument("--json", action="store_true")
    return parser


def _check(args: argparse.Namespace, text: str) -> int:
    """Run ``check``."""
    sel = parse(text)
    refs = techs = points = None
    selected = None
    if args.survey:
        refs, techs = survey_ids(_read(args.survey))
    if args.design_space:
        points, selected = design_points(_read(args.design_space))
    problems = validate(sel, args.min_candidates, refs, techs, points, selected)
    totals = weighted_totals(sel.matrix) if sel.matrix else {}
    if args.json:
        data = {
            "ok": not problems,
            "problems": [{"line": p.line, "rule": p.rule, "message": p.message} for p in problems],
            "totals": {cand: round(total, 4) for cand, total in totals.items()},
        }
        print(json.dumps(data, indent=2))
    else:
        for problem in problems:
            print(problem.render(args.file))
        print(f"{args.file}: {len(problems)} problems")
    return 1 if problems else 0


def _totals(args: argparse.Namespace, text: str) -> int:
    """Run ``totals``."""
    sel = parse(text)
    if sel.matrix is None:
        print(f"{args.file}:0: error: [missing-table] no Selection matrix", file=sys.stderr)
        return 1
    section = render_totals(sel)
    if args.write:
        with open(args.file, "w", encoding="utf-8") as handle:
            handle.write(replace_section(text, TOTALS_HEADING, section, sel.matrix.line))
        print(f"wrote {TOTALS_HEADING} to {args.file}")
    elif args.json:
        ranked = [
            {"candidate": cand, "total": round(total, 4), "decision": decision}
            for cand, total, decision in ranking(sel)
        ]
        print(json.dumps({"ranking": ranked}, indent=2))
    else:
        print(section, end="")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: Arguments without the program name (default: ``sys.argv[1:]``).

    Returns:
        0 when valid, 1 when problems were found, 2 for a usage error or a
        file that cannot be read.
    """
    args = _parser().parse_args(argv)
    try:
        text = _read(args.file)
        return _check(args, text) if args.command == "check" else _totals(args, text)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"selection_matrix.py: cannot read a file: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
