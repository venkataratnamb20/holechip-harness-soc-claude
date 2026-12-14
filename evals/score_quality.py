#!/usr/bin/env python3
"""Score an example project's product-research documents against a market quality bar.

Usage::

    python3 evals/score_quality.py examples/<name> [--json] [--write]

Inputs, all inside the example project:

* ``quality/quality-bar.toml``: what datasheets of this product class state,
  with typical ranges from market products (written by a research agent that
  never sees the example).
* ``quality/quality-review.md``: an independent reviewer's verdict per
  parameter (``in range``, ``scaled``, ``justified``, ``unjustified``,
  ``missing``, ``n/a``) and a 1-5 document rubric.

Components and weights (total 100):

==============  ======  ====================================================
Component       Weight  Measure
==============  ======  ====================================================
gates             20    G0-G2 automated checks passed (``score_phase1``)
completeness      20    bar parameters present in the target spec sheet
plausibility      25    reviewer verdicts: in range / scaled 1, justified
                        0.75, unjustified / missing 0; n/a excluded
depth             10    document expectations (table rows) met
evidence          10    numeric prose lines with an evidence tag or a trace ID
trace              5    MR -> PR -> REQ -> SPEC health
versioning        10    versioned documents, versioned gate records and
                        ``npu/<project>/<gate>`` git tags (mean of three)
==============  ======  ====================================================

Grades: 80 and above ``datasheet-grade``, 65 and above ``usable draft``,
below that ``needs work``.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from typing import Any, TextIO

_EVALS = Path(__file__).resolve().parent
sys.path[:0] = [] if str(_EVALS) in sys.path else [str(_EVALS)]

import score_phase1  # noqa: E402  (also puts lib/ on sys.path)

from npu_harness import ids, layout  # noqa: E402
from npu_harness.layout import HEADERS, SCORECARD_PREFIX  # noqa: E402
from npu_harness.tables import (  # noqa: E402
    Table,
    find_tables,
    find_tables_by_prefix,
    iter_tables,
    row_records,
)

WEIGHTS: Mapping[str, int] = {
    "gates": 20,
    "completeness": 20,
    "plausibility": 25,
    "depth": 10,
    "evidence": 10,
    "trace": 5,
    "versioning": 10,
}
GRADES = ("datasheet-grade", "usable draft", "needs work")
VERDICT_WEIGHTS: Mapping[str, float] = {
    "in range": 1.0,
    "scaled": 1.0,
    "justified": 0.75,
    "unjustified": 0.0,
    "missing": 0.0,
    "n/a": 0.0,
}
SCORED_GATES = ("G0", "G1", "G2")
CONTROL_HEADER = ("Document", "Version", "Status", "Date", "Owner")
HISTORY_HEADER = ("Version", "Date", "Author", "Change")
#: Table kinds whose header varies per project, matched by their leading cells.
PREFIX_KINDS: Mapping[str, tuple[str, ...]] = {"scorecard": SCORECARD_PREFIX}

# Order matters: "unjustified" must be tried before "justified".
_VERDICT_PATTERNS = (
    ("n/a", re.compile(r"^n/?a\b")),
    ("in range", re.compile(r"^in[\s-]*range")),
    ("unjustified", re.compile(r"^unjustified")),
    ("justified", re.compile(r"^justified")),
    ("scaled", re.compile(r"^scaled")),
    ("missing", re.compile(r"^missing")),
)


class QualityError(Exception):
    """Raised when the quality bar cannot be read."""


# -------------------------------------------------------------------- the bar


@dataclass(frozen=True)
class Reference:
    """A market product the bar is drawn from.

    Attributes:
        name: Product name.
        vendor: Vendor name.
        year: Year of release.
        datasheet: URL of the datasheet or product page.
    """

    name: str
    vendor: str
    year: int
    datasheet: str


@dataclass(frozen=True)
class Parameter:
    """A parameter that datasheets of the product class state.

    Attributes:
        category: Spec-sheet category.
        parameter: Parameter name.
        aliases: Words that identify the parameter in a spec-sheet row.
        why: Why datasheets state it.
        typical_min: Lower end of the market range (text).
        typical_max: Upper end of the market range (text).
        unit: Unit of the range.
        mvp_scalable: Whether an MVP may scale it.
    """

    category: str
    parameter: str
    aliases: tuple[str, ...]
    why: str
    typical_min: str
    typical_max: str
    unit: str
    mvp_scalable: bool

    @property
    def terms(self) -> tuple[str, ...]:
        """Lower-case search terms: the aliases, or the name when there are none."""
        return tuple(a.lower() for a in self.aliases) or (self.parameter.lower(),)


@dataclass(frozen=True)
class DocExpectation:
    """How deep one product-research document is expected to go.

    Attributes:
        path: Project-relative document path.
        table: Machine-table kind (a key of ``layout.HEADERS``).
        min_rows: Minimum body rows of that table.
        why: Reason for the expectation.
    """

    path: str
    table: str
    min_rows: int
    why: str


@dataclass(frozen=True)
class QualityBar:
    """The market quality bar for one example.

    Attributes:
        example: Example name.
        product_class: Product class.
        mvp_note: What an MVP must keep and may scale.
        references: Market products used.
        parameters: Datasheet parameters expected.
        documents: Document depth expectations.
    """

    example: str
    product_class: str
    mvp_note: str
    references: tuple[Reference, ...]
    parameters: tuple[Parameter, ...]
    documents: tuple[DocExpectation, ...]


def _reference(raw: Mapping[str, Any]) -> Reference:
    """Build a :class:`Reference` from one ``[[reference]]`` table."""
    return Reference(
        str(raw.get("name", "")),
        str(raw.get("vendor", "")),
        int(raw.get("year", 0)),
        str(raw.get("datasheet", "")),
    )


def _parameter(raw: Mapping[str, Any]) -> Parameter:
    """Build a :class:`Parameter` from one ``[[parameter]]`` table."""
    return Parameter(
        str(raw.get("category", "")),
        str(raw.get("parameter", "")),
        tuple(str(a) for a in raw.get("aliases", [])),
        str(raw.get("why", "")),
        str(raw.get("typical_min", "")),
        str(raw.get("typical_max", "")),
        str(raw.get("unit", "")),
        bool(raw.get("mvp_scalable", False)),
    )


def _document(raw: Mapping[str, Any]) -> DocExpectation:
    """Build a :class:`DocExpectation` from one ``[[document]]`` table."""
    return DocExpectation(
        str(raw.get("path", "")),
        str(raw.get("table", "")),
        int(raw.get("min_rows", 0)),
        str(raw.get("why", "")),
    )


def parse_bar(data: Mapping[str, Any]) -> QualityBar:
    """Build a :class:`QualityBar` from parsed TOML.

    Args:
        data: The TOML document as a mapping.

    Returns:
        The quality bar; missing optional fields become empty values.
    """
    meta = data.get("meta", {})
    return QualityBar(
        str(meta.get("example", "")),
        str(meta.get("class", "")),
        str(meta.get("mvp_note", "")),
        tuple(map(_reference, data.get("reference", []))),
        tuple(map(_parameter, data.get("parameter", []))),
        tuple(map(_document, data.get("document", []))),
    )


def load_bar(path: Path) -> QualityBar:
    """Read and parse a ``quality-bar.toml`` file.

    Args:
        path: Path of the bar.

    Returns:
        The parsed quality bar.

    Raises:
        QualityError: If the file is missing or is not valid TOML.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise QualityError(f"cannot read {path}: {exc.strerror or exc}") from exc
    try:
        return parse_bar(tomllib.loads(text))
    except tomllib.TOMLDecodeError as exc:
        raise QualityError(f"{path} is not valid TOML: {exc}") from exc


# --------------------------------------------------------------------- layout


def _state(project: Path) -> Mapping[str, Any]:
    """Return the project's state, or an empty mapping when unreadable."""
    try:
        data = json.loads((project / ".npu" / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def project_name(project: Path) -> str:
    """Return the project name from state, or the folder name.

    Args:
        project: Project root.

    Returns:
        The project name.
    """
    return str(_state(project).get("project") or project.name)


def spec_path(project: Path) -> Path:
    """Return the target spec sheet path for the project's layout.

    Args:
        project: Project root.

    Returns:
        The absolute path of ``target-spec-sheet.md``.
    """
    return project / layout.for_project(project).path("spec")


def _read(path: Path) -> str:
    """Read a text file, or return an empty string."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def spec_rows(project: Path) -> tuple[Mapping[str, str], ...]:
    """Return the spec-table rows of the project's target spec sheet.

    Args:
        project: Project root.

    Returns:
        One header-to-cell mapping per spec row.
    """
    text = _read(spec_path(project))
    return tuple(row for table in find_tables(text, HEADERS["spec"]) for row in row_records(table))


# --------------------------------------------------------------- completeness


_WORD = re.compile(r"[a-z]+|[0-9]+")


def _words(text: str) -> frozenset[str]:
    """Return the lower-case words of a text, letters split from digits."""
    return frozenset(_WORD.findall(text.lower()))


def _row_words(row: Mapping[str, str]) -> frozenset[str]:
    """Searchable words of a spec row: parameter, conditions and unit."""
    return _words(f"{row.get('Parameter', '')} {row.get('Conditions', '')} {row.get('Unit', '')}")


def _mentions(rows: Iterable[Mapping[str, str]], terms: Sequence[str]) -> bool:
    """Tell whether any row holds every word of any term, in any order."""
    wanted = [_words(term) for term in terms]
    return any(want and want <= _row_words(row) for row in rows for want in wanted)


def _alias_found(param: Parameter, rows: Sequence[Mapping[str, str]]) -> tuple[bool, bool]:
    """Return (found, found only outside the parameter's category) for one parameter."""
    same = [r for r in rows if r.get("Category", "").lower() == param.category.lower()]
    if _mentions(same, param.terms):
        return True, False
    found = _mentions(rows, param.terms)
    return found, found


def completeness(
    bar: QualityBar,
    rows: Sequence[Mapping[str, str]],
    verdicts: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Measure which bar parameters the spec sheet states.

    When the reviewer's verdicts cover the bar (one per parameter, in bar
    order), a parameter is present unless the reviewer marked it ``missing``:
    the reviewer mapped each parameter to its SPEC rows by reading them.
    Otherwise a parameter is present when all words of one of its aliases
    appear in a spec row (same category first, then any row).

    Args:
        bar: The quality bar.
        rows: Spec-table rows.
        verdicts: Normalised reviewer verdicts in bar order, if any.

    Returns:
        ``ratio``, ``present``, ``total``, ``missing``, ``method`` (``review``
        or ``aliases``), ``category_mismatch`` and ``disagreements`` between
        the reviewer and the alias match.
    """
    alias = [_alias_found(param, rows) for param in bar.parameters]
    by_review = verdicts is not None and len(verdicts) == len(bar.parameters)
    found = [v != "missing" for v in verdicts] if by_review and verdicts else [a for a, _ in alias]
    names = [param.parameter for param in bar.parameters]
    disagreements = (
        [
            f"{name}: aliases found a row, reviewer says missing"
            if hit
            else f"{name}: reviewer found a SPEC row, aliases did not"
            for name, (hit, _), present in zip(names, alias, found, strict=True)
            if hit != present
        ]
        if by_review
        else []
    )
    total = len(bar.parameters)
    present = sum(found)
    return {
        "ratio": present / total if total else 0.0,
        "present": present,
        "total": total,
        "missing": [name for name, ok in zip(names, found, strict=True) if not ok],
        "method": "review" if by_review else "aliases",
        "category_mismatch": [n for n, (_, other) in zip(names, alias, strict=True) if other],
        "disagreements": disagreements,
    }


# --------------------------------------------------------------- plausibility


def _plain(text: str) -> str:
    """Lower-case a cell and drop bold and italic markers."""
    return text.replace("*", "").replace("_", " ").strip().lower()


def normalise_verdict(raw: str) -> str:
    """Map a review verdict cell onto the review vocabulary.

    Args:
        raw: The cell text.

    Returns:
        A key of :data:`VERDICT_WEIGHTS`, or ``"other"``.
    """
    text = _plain(raw)
    return next((name for name, pattern in _VERDICT_PATTERNS if pattern.match(text)), "other")


def _verdict_cells(markdown: str) -> list[str]:
    """Return the Verdict cell of every row of every table that has one."""
    cells: list[str] = []
    for table in iter_tables(markdown):
        header = [_plain(h) for h in table.header]
        if "verdict" in header:
            at = header.index("verdict")
            cells.extend(row[at] for row in table.rows)
    return cells


def review_verdicts(markdown: str) -> tuple[str, ...]:
    """Return the reviewer's normalised verdicts in table order.

    Args:
        markdown: The ``quality-review.md`` text.

    Returns:
        One verdict per row of the verdict table.
    """
    return tuple(normalise_verdict(cell) for cell in _verdict_cells(markdown))


def plausibility(markdown: str) -> dict[str, Any]:
    """Score the reviewer's verdicts.

    Args:
        markdown: The ``quality-review.md`` text.

    Returns:
        ``ratio``, ``counts`` per verdict, ``scored`` rows and, when there is
        nothing to score, a ``note``.
    """
    verdicts = [normalise_verdict(cell) for cell in _verdict_cells(markdown)]
    counts = {name: verdicts.count(name) for name in (*VERDICT_WEIGHTS, "other")}
    scored = [v for v in verdicts if v != "n/a"]
    result: dict[str, Any] = {"counts": counts, "scored": len(scored)}
    if not scored:
        result.update(ratio=0.0, note="no verdict table in quality-review.md")
        return result
    result["ratio"] = sum(VERDICT_WEIGHTS.get(v, 0.0) for v in scored) / len(scored)
    return result


def _number(text: str) -> float | None:
    """Parse a plain number, or return None."""
    try:
        return float(text.strip())
    except ValueError:
        return None


def rubric_mean(markdown: str) -> float | None:
    """Average the numeric cells of the document rubric table.

    Args:
        markdown: The ``quality-review.md`` text.

    Returns:
        The mean score, or None when there is no rubric table.
    """
    values = [
        value
        for table in iter_tables(markdown)
        if table.header[:1] == ("Document",) and "Completeness" in table.header
        for row in table.rows
        for value in map(_number, row[1:])
        if value is not None
    ]
    return round(fmean(values), 2) if values else None


# ---------------------------------------------------------------------- depth


def _tables_of_kind(text: str, kind: str) -> tuple[Table, ...]:
    """Return the tables of one kind: exact header, or leading cells for the scorecard."""
    if kind in PREFIX_KINDS:
        return find_tables_by_prefix(text, PREFIX_KINDS[kind])
    return find_tables(text, HEADERS[kind])


def _depth_note(exp: DocExpectation, project: Path) -> str | None:
    """Return why one depth expectation is unmet, or None when it is met."""
    path = project / exp.path
    if exp.table not in HEADERS and exp.table not in PREFIX_KINDS:
        return f"{exp.path}: unknown table kind '{exp.table}'"
    if not path.is_file():
        return f"{exp.path}: missing file"
    rows = sum(len(t.rows) for t in _tables_of_kind(_read(path), exp.table))
    return (
        None
        if rows >= exp.min_rows
        else f"{exp.path}: {rows} {exp.table} rows, expected {exp.min_rows}"
    )


def depth(bar: QualityBar, project: Path) -> dict[str, Any]:
    """Check the document depth expectations.

    Args:
        bar: The quality bar.
        project: Project root.

    Returns:
        ``ratio``, ``met``, ``total`` and ``notes`` for unmet expectations.
    """
    notes = [note for exp in bar.documents if (note := _depth_note(exp, project))]
    total = len(bar.documents)
    met = total - len(notes)
    return {"ratio": met / total if total else 0.0, "met": met, "total": total, "notes": notes}


# ------------------------------------------------------------------- evidence

_EVIDENCE_TAG = re.compile(r"\[[SA]\d+\]")
# Text that contains digits but states no numeric claim.
_NON_CLAIMS = (
    # a document version cited after its path: `docs/.../srs.md` (0.2, frozen)
    re.compile(r"`[^`\n]*`[ \t]*\(\d+\.\d+[^)\n]*\)"),
    # standard designations: ISO 26262, ISO/SAE 21434, IEC 61508-2, IEEE 802.15.4
    re.compile(r"\b(?:ISO/SAE|ISO|IEC|IEEE|JESD)[ \t]*\d+(?:[-:.]\d+)*", re.IGNORECASE),
    # qualification grades: AEC-Q100 Grade 2
    re.compile(r"\bGrade[ \t]+\d\b"),
)


def strip_non_claims(text: str) -> str:
    """Remove standard names, qualification grades and version citations.

    Args:
        text: Markdown text.

    Returns:
        The text with those spans blanked; line breaks are kept.
    """
    for pattern in _NON_CLAIMS:
        text = pattern.sub(" ", text)
    return text


def evidence(project: Path) -> dict[str, Any]:
    """Measure how many numeric prose lines carry evidence.

    A prose line with a number is evidenced when it carries an ``[S#]`` or
    ``[A#]`` tag, or cites a trace ID (SPEC-, REQ-, ADR- …) whose row holds
    the evidence. Tables are checked by the validators, so only prose counts,
    as in ``score_phase1``; ``## Sources`` and ``## Assumptions`` are skipped.

    Args:
        project: Project root.

    Returns:
        ``ratio`` (evidenced / numeric lines; 0 when there are none),
        ``numeric_lines``, ``untraced_lines`` and up to ten ``examples``
        (``path:line``).
    """
    numeric = 0
    untraced: list[str] = []
    for rel in layout.for_project(project).documents():
        text = strip_non_claims(_read(project / rel))
        lines = text.splitlines()
        numeric += len(score_phase1.untagged_numbers(_EVIDENCE_TAG.sub(" ", text)))
        untraced.extend(
            f"{rel}:{number}"
            for number, _ in score_phase1.untagged_numbers(text)
            if not ids.find_ids(lines[number - 1])
        )
    return {
        "ratio": 1 - len(untraced) / numeric if numeric else 0.0,
        "numeric_lines": numeric,
        "untraced_lines": len(untraced),
        "examples": untraced[:10],
    }


# ----------------------------------------------------------------- versioning


def is_versioned(markdown: str) -> bool:
    """Tell whether a document has a control table matched by its revision history.

    Args:
        markdown: The document text.

    Returns:
        True when the control table's version appears in the revision history.
    """
    control = find_tables(markdown, CONTROL_HEADER)
    history = find_tables(markdown, HISTORY_HEADER)
    if not control or not control[0].rows or not history:
        return False
    version = control[0].rows[0][1].strip()
    return any(row[0].strip() == version for table in history for row in table.rows)


def _versioned_docs(project: Path) -> list[Path]:
    """Return the documents the project's layout requires to be versioned.

    Layout 1 has none, so its document part scores 0.
    """
    return [project / path for path in layout.for_project(project).versioned_documents()]


def _record(project: Path, gate: str) -> Mapping[str, Any]:
    """Return one gate record, or an empty mapping when unreadable."""
    try:
        data = json.loads((project / ".npu" / "gates" / f"{gate}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def gate_tags(project: Path) -> list[str]:
    """Return the ``npu/<project>/<gate>`` git tags visible from the project.

    Args:
        project: Project root.

    Returns:
        Tag names; empty when git fails or the folder is not in a repository.
    """
    try:
        done = subprocess.run(
            ["git", "tag", "--list", f"npu/{project_name(project)}/*"],
            cwd=project,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:  # pragma: no cover - git missing from PATH
        return []
    return (
        [line for line in done.stdout.splitlines() if line.strip()] if done.returncode == 0 else []
    )


def _ratio(good: int, total: int) -> float:
    """Return good / total, or 0 when total is 0."""
    return good / total if total else 0.0


def versioning(project: Path) -> dict[str, Any]:
    """Score document versioning, versioned gate records and gate tags.

    Args:
        project: Project root.

    Returns:
        ``ratio`` (mean of the three parts) and each part's counts.
    """
    docs = _versioned_docs(project)
    versioned = sum(is_versioned(_read(path)) for path in docs)
    records = [_record(project, gate) for gate in SCORED_GATES]
    good_records = sum(bool(r.get("doc_versions")) and bool(r.get("git")) for r in records)
    tags = gate_tags(project)
    found = sum(any(tag.endswith(f"/{gate}") for tag in tags) for gate in SCORED_GATES)
    parts = (
        _ratio(versioned, len(docs)),
        _ratio(good_records, len(SCORED_GATES)),
        _ratio(found, len(SCORED_GATES)),
    )
    return {
        "ratio": fmean(parts),
        "docs": {"versioned": versioned, "total": len(docs)},
        "records": {"versioned": good_records, "total": len(SCORED_GATES)},
        "tags": {"found": found, "names": tags},
    }


# ---------------------------------------------------------------------- score


def total(ratios: Mapping[str, float]) -> float:
    """Combine component ratios into the 0-100 score.

    Args:
        ratios: Component name to ratio (0-1).

    Returns:
        The weighted sum, rounded to two decimals.
    """
    return round(sum(WEIGHTS[name] * ratios[name] for name in WEIGHTS), 2)


def grade(score: float) -> str:
    """Return the grade band of a score.

    Args:
        score: Total score (0-100).

    Returns:
        One of :data:`GRADES`.
    """
    if score >= 80:
        return GRADES[0]
    return GRADES[1] if score >= 65 else GRADES[2]


def score_example(project: Path) -> dict[str, Any]:
    """Score one example project against its quality bar.

    Args:
        project: Example project root (holding ``quality/quality-bar.toml``).

    Returns:
        A JSON-ready result with ``score``, ``grade``, ``components`` and
        ``rubric_mean``.

    Raises:
        QualityError: If the bar cannot be read.
    """
    bar = load_bar(project / "quality" / "quality-bar.toml")
    review = _read(project / "quality" / "quality-review.md")
    components = {
        "gates": score_phase1.gate_results(project),
        "completeness": completeness(bar, spec_rows(project), review_verdicts(review)),
        "plausibility": plausibility(review),
        "depth": depth(bar, project),
        "evidence": evidence(project),
        "trace": score_phase1.trace_health(project),
        "versioning": versioning(project),
    }
    score = total({name: part["ratio"] for name, part in components.items()})
    return {
        "example": bar.example or project.name,
        "class": bar.product_class,
        "references": [r.name for r in bar.references],
        "score": score,
        "grade": grade(score),
        "rubric_mean": rubric_mean(review),
        "components": components,
    }


_LABELS = {
    "gates": "Gates",
    "completeness": "Datasheet completeness",
    "plausibility": "Plausibility",
    "depth": "Document depth",
    "evidence": "Evidence",
    "trace": "Traceability",
    "versioning": "Versioning",
}


def _bullets(title: str, items: Iterable[str]) -> list[str]:
    """Render a titled bullet list, or nothing when it is empty."""
    listed = list(items)
    return [f"**{title}:**", "", *(f"- {item}" for item in listed), ""] if listed else []


def render_markdown(result: Mapping[str, Any]) -> str:
    """Render a score result as markdown.

    Args:
        result: The output of :func:`score_example`.

    Returns:
        Markdown text.
    """
    parts = result["components"]
    rubric = result["rubric_mean"]
    rubric_text = f" · reviewer rubric {rubric:.2f} / 5" if rubric is not None else ""
    lines = [
        f"# Quality score: {result['example']}",
        "",
        f"{result['class']} · references: {', '.join(result['references']) or 'none'}",
        "",
        f"**{result['score']:.1f} / 100 ({result['grade']})**{rubric_text}",
        "",
        "| Component | Weight | Ratio | Points |",
        "| --- | --- | --- | --- |",
        *(
            f"| {_LABELS[name]} | {weight} | {parts[name]['ratio']:.2f} "
            f"| {weight * parts[name]['ratio']:.1f} |"
            for name, weight in WEIGHTS.items()
        ),
        "",
        *_bullets("Datasheet parameters missing", parts["completeness"]["missing"]),
        *_bullets("Document depth not met", parts["depth"]["notes"]),
        *_bullets("Failing gate checks", parts["gates"]["failing"]),
    ]
    return "\n".join(lines).rstrip() + "\n"


# ----------------------------------------------------------------------- main


def main(
    argv: Sequence[str] | None = None, stdout: TextIO | None = None, stderr: TextIO | None = None
) -> int:
    """Score an example from the command line.

    Args:
        argv: Arguments without the program name.
        stdout: Output stream (default ``sys.stdout``).
        stderr: Error stream (default ``sys.stderr``).

    Returns:
        0 on success, 2 when the quality bar cannot be read.
    """
    out, err = stdout or sys.stdout, stderr or sys.stderr
    parser = argparse.ArgumentParser(prog="score_quality", description=__doc__.splitlines()[0])
    parser.add_argument("project", type=Path, help="example project root")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    parser.add_argument("--write", action="store_true", help="save quality-score.json and .md")
    args = parser.parse_args(argv)
    try:
        result = score_example(args.project)
    except QualityError as exc:
        err.write(f"score_quality: {exc}\n")
        return 2
    as_json = json.dumps(result, indent=2) + "\n"
    if args.write:
        folder = args.project / "quality"
        (folder / "quality-score.json").write_text(as_json, encoding="utf-8")
        (folder / "quality-score.md").write_text(render_markdown(result), encoding="utf-8")
    out.write(as_json if args.json else render_markdown(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
