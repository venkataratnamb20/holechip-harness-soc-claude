"""The untagged-number lint: numbers in prose without an evidence tag.

The contract (section 4) asks every number in a Phase 1 document to carry an
``[S#]`` (cited source) or ``[A#]`` (stated assumption) tag. Tables are
checked by the validators; this module checks prose, one line at a time, with
the heuristic the evaluation scripts use (``evals/score_phase1.py``
``untagged_numbers`` and ``evals/score_quality.py`` ``strip_non_claims`` and
``evidence``), ported here so a project can lint itself
(``npu-trace evidence``):

* Text that holds digits but states no numeric claim is removed first:
  standard names (ISO 26262, IEC 61508-2, ISO/SAE 21434, IEEE 802.15.4,
  JESD 22), qualification grades ("Grade 2"), a document version cited
  after a code-span path (`` `docs/.../srs.md` (0.2, frozen)``) and
  cross-references, which name a place and state no quantity: ``section 3``,
  ``§4.2``, ``step 5``, ``row 12``, ``line 340``, ``Table 2``, ``Figure 7``
  (any case; ``subsection`` too), and in the plural a list or a range of
  them (``sections 3 and 4``, ``steps 2 to 5``, ``rows 3-5``). Only the
  number that directly follows the word is a reference: "section 3 lists 14
  blocks" still states 14, "step 2 and 5 tokens/s" still states 5, and "3
  rows" is a count. An operand or a count given as a named value is written
  as code (`` `lane count 0` ``, `` `lanes = 0` ``): inline code is never
  counted, so no further rule is needed for it.
* In each prose line (not tables, headings, code, comments, ``## Sources``,
  ``## Assumptions`` or metadata lines such as ``Version: 0.2``) the numbers
  left after removing inline code, URLs, evidence tags, dates, stage and gate
  names (``S2``, ``G1``), trace IDs and a leading list number are counted.
* A line with an evidence tag is evidenced. So is a line that cites a trace ID
  (``SPEC-``, ``REQ-``, ``PR-``, ``MR-``, ``ADR-``, ``RISK-``, ``WL-``,
  ``COMP-``, ``BM-`` …): the cited row carries the evidence.

Everything here is pure; findings are warnings.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from npu_harness import citations
from npu_harness.tables import mask_ignored_lines
from npu_harness.validators import Issue

#: The number of a cross-reference: ``3``, ``4.2``, ``7a``.
_REF = r"\d+(?:\.\d+)*[a-z]?\b"
#: The places a cross-reference names.
_PLACE = r"(?:sub)?section|step|row|line|table|figure"
#: Text that contains digits but states no numeric claim.
NON_CLAIMS: tuple[re.Pattern[str], ...] = (
    # a document version cited after its path: `docs/.../srs.md` (0.2, frozen)
    re.compile(r"`[^`\n]*`[ \t]*\(\d+\.\d+[^)\n]*\)"),
    # standard designations: ISO 26262, ISO/SAE 21434, IEC 61508-2, IEEE 802.15.4
    re.compile(r"\b(?:ISO/SAE|ISO|IEC|IEEE|JESD)[ \t]*\d+(?:[-:.]\d+)*", re.IGNORECASE),
    # qualification grades: AEC-Q100 Grade 2
    re.compile(r"\bGrade[ \t]+\d\b"),
    # several places at once: sections 3 and 4, steps 2 to 5, rows 3-5, lines 10, 12 and 14
    re.compile(
        rf"\b(?:{_PLACE})s[ \t]+{_REF}(?:[ \t]*(?:,|-|–|and|to|or)[ \t]*{_REF})*", re.IGNORECASE
    ),
    # one place: section 3, §4.2, step 5, row 12, line 340, Table 2, Figure 7a
    re.compile(rf"(?:\b(?:{_PLACE})[ \t]+|§[ \t]*){_REF}", re.IGNORECASE),
)
_SKIP_SECTIONS = ("Sources", "Assumptions")
_META_LINE = re.compile(r"^[\s>*_|-]*(Revision|Rev|Date|Version)\b", re.IGNORECASE)
_HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_LIST_NUMBER = re.compile(r"^\s*\d+[.)]\s+")
_TAG = re.compile(r"\[[SA]\d+\]")
_NOISE = (
    re.compile(r"`[^`]*`"),
    re.compile(r"https?://\S+"),
    _TAG,
    re.compile(r"\b\d{4}-\d{2}-\d{2}(?:T[\d:]+Z?)?\b"),
    re.compile(r"\b[SG]\d{1,2}\b"),
)
_NUMBER = re.compile(r"(?<![A-Za-z0-9_.\-/])\d+(?:[.,]\d+)*")
_EXCERPT = 120


@dataclass(frozen=True)
class Finding:
    """A prose line with numbers but no evidence.

    Attributes:
        line: 1-based line number.
        count: Untagged numbers on the line.
        text: The line as written (trimmed).
    """

    line: int
    count: int
    text: str


@dataclass(frozen=True)
class DocEvidence:
    """The evidence lint of one document.

    Attributes:
        path: Project-relative path.
        numeric_lines: Prose lines that state at least one number.
        findings: Those lines with neither an evidence tag nor a trace ID.
    """

    path: str
    numeric_lines: int
    findings: tuple[Finding, ...]


def strip_non_claims(text: str) -> str:
    """Remove standard names, qualification grades and version citations.

    Args:
        text: Markdown text.

    Returns:
        The text with those spans blanked; line breaks are kept.
    """
    for pattern in NON_CLAIMS:
        text = pattern.sub(" ", text)
    return text


def _without_noise(line: str) -> str:
    """Remove a list number, code, URLs, tags, dates, stage names and trace IDs."""
    text = _LIST_NUMBER.sub("", line)
    for pattern in _NOISE:
        text = pattern.sub(" ", text)
    return citations.ANY_ID.sub(" ", text)


def count_numbers(text: str) -> int:
    """Count the numeric claims in a text, tagged or not.

    Args:
        text: One or more lines.

    Returns:
        Numbers left after removing non-claims, a leading list number, code,
        URLs, evidence tags, dates, stage and gate names, and trace IDs.
    """
    return sum(
        len(_NUMBER.findall(_without_noise(line))) for line in strip_non_claims(text).splitlines()
    )


def untagged_numbers_in_line(line: str) -> int:
    """Count numbers in one prose line that has no evidence tag.

    Args:
        line: A prose line.

    Returns:
        0 when the line carries an ``[S#]``/``[A#]`` tag, else the number of
        standalone numbers after removing trace IDs, dates, URLs, inline code,
        stage/gate names and a leading list number.
    """
    return 0 if _TAG.search(line) else len(_NUMBER.findall(_without_noise(line)))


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


def scan(path: str, text: str) -> DocEvidence:
    """Lint one document for numbers without evidence.

    Args:
        path: Project-relative path, kept in the result.
        text: Markdown document.

    Returns:
        How many prose lines state numbers, and which of them carry neither
        an evidence tag nor a trace ID.
    """
    stripped = strip_non_claims(text)
    lines = stripped.splitlines()
    original = text.splitlines()
    numeric = len(untagged_numbers(_TAG.sub(" ", stripped)))
    findings = tuple(
        Finding(number, count, original[number - 1].strip())
        for number, count in untagged_numbers(stripped)
        if not citations.ANY_ID.search(lines[number - 1])
    )
    return DocEvidence(path, numeric, findings)


def _shorten(text: str) -> str:
    """Shorten a line for a message."""
    return text if len(text) <= _EXCERPT else text[: _EXCERPT - 3].rstrip() + "..."


def issues(result: DocEvidence) -> tuple[Issue, ...]:
    """Turn a document's findings into ``evidence`` warnings.

    Args:
        result: From :func:`scan`.

    Returns:
        One warning per line with untagged numbers.
    """
    return tuple(
        Issue(
            result.path,
            found.line,
            "evidence",
            f"{found.count} untagged number{'s' if found.count != 1 else ''}: "
            f"{_shorten(found.text)}",
            "warning",
        )
        for found in result.findings
    )
