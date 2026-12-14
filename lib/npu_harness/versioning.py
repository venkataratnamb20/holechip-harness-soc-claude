"""Document versioning: the control table and revision history (update 1, section 4).

Every layout-2 product-research Markdown document (not the generated
traceability matrix) starts with its H1 title and then a one-row control
table::

    | Document | Version | Status | Date | Owner |
    | --- | --- | --- | --- | --- |
    | EDGELLM-PR-MRD | 1.0 | Approved | 2026-12-14 | product-manager |

and has a ``## Revision history`` section with the table
``| Version | Date | Author | Change |``: at least one row, and one row whose
Version equals the control table's. Versions are ``MAJOR.MINOR``: ``0.x``
while drafting, ``1.0`` at the first approval, the next major at each gate.

Everything here is pure: it works on document text.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

from npu_harness.tables import find_tables, mask_ignored_lines

CONTROL_HEADER: tuple[str, ...] = ("Document", "Version", "Status", "Date", "Owner")
REVISION_HEADER: tuple[str, ...] = ("Version", "Date", "Author", "Change")
STATUSES: tuple[str, ...] = ("Draft", "Review", "Approved", "Frozen")
REVISION_HEADING = "## Revision history"
_DOC_ID = re.compile(r"^[A-Z0-9]+(?:-[A-Z0-9]+)+$")
_VERSION = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)$")


@dataclass(frozen=True)
class Control:
    """The document control table's row.

    Attributes:
        document: Document ID such as ``EDGELLM-PR-MRD``.
        version: ``MAJOR.MINOR``.
        status: ``Draft``, ``Review``, ``Approved`` or ``Frozen``.
        date: ``YYYY-MM-DD``.
        owner: Subagent name or person.
    """

    document: str
    version: str
    status: str
    date: str
    owner: str


@dataclass(frozen=True)
class Revision:
    """One row of the revision history.

    Attributes:
        version: ``MAJOR.MINOR``.
        date: ``YYYY-MM-DD``.
        author: Who changed the document.
        change: What changed.
    """

    version: str
    date: str
    author: str
    change: str


def _is_date(text: str) -> bool:
    """Return True for a real calendar date written ``YYYY-MM-DD``."""
    try:
        return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", text)) and bool(dt.date.fromisoformat(text))
    except ValueError:
        return False


def control(text: str) -> Control | None:
    """Return the first control-table row of a document.

    Args:
        text: Markdown document.

    Returns:
        The row, or None when the document has no control table (tables in
        code blocks and comments do not count) or the table has no row.
    """
    tables = find_tables(text, CONTROL_HEADER)
    if not tables or not tables[0].rows:
        return None
    return Control(*tables[0].rows[0])


def revisions(text: str) -> tuple[Revision, ...]:
    """Return every revision-history row of a document.

    Args:
        text: Markdown document.

    Returns:
        The rows, in document order.
    """
    return tuple(
        Revision(*row) for table in find_tables(text, REVISION_HEADER) for row in table.rows
    )


def version_of(text: str) -> str | None:
    """Return a document's version from its control table.

    Args:
        text: Markdown document.

    Returns:
        The Version cell, or None without a control table.
    """
    found = control(text)
    return found.version if found else None


def parse_version(version: str) -> tuple[int, int] | None:
    """Parse a ``MAJOR.MINOR`` version.

    Args:
        version: Version text such as ``1.2``.

    Returns:
        ``(major, minor)``, or None for anything else (``01.2``, ``1``, ``v1.0``).
    """
    match = _VERSION.match(version.strip())
    return (int(match.group(1)), int(match.group(2))) if match else None


def next_major(version: str | None) -> str:
    """Return the version a document takes when a gate approves it.

    Args:
        version: Current ``MAJOR.MINOR``, or None for an unversioned document.

    Returns:
        ``1.0`` for a draft (major 0) or unversioned document, else the next
        major version.
    """
    match = _VERSION.match(version or "")
    major = int(match.group(1)) if match else 0
    return f"{max(major + 1, 1)}.0"


def _first_heading_line(text: str) -> int | None:
    """Return the 1-based line of the first ``##`` heading outside code blocks."""
    for number, line in enumerate(mask_ignored_lines(text), start=1):
        if line.startswith("## "):
            return number
    return None


def _control_problems(path: str, text: str) -> list[str]:
    """Check the control table's place, size and cells."""
    tables = find_tables(text, CONTROL_HEADER)
    if not tables:
        return [
            f"{path}: no document control table (| {' | '.join(CONTROL_HEADER)} |) after the title"
        ]
    table = tables[0]
    problems: list[str] = []
    heading = _first_heading_line(text)
    if heading is not None and heading < table.start_line:
        problems.append(f"{path}: the document control table must come right after the title")
    if len(table.rows) != 1:
        problems.append(f"{path}: the document control table needs exactly one row")
    if not table.rows:
        return problems
    row = Control(*table.rows[0])
    if not _DOC_ID.match(row.document):
        problems.append(f"{path}: Document '{row.document}' must look like EDGELLM-PR-MRD")
    if not _VERSION.match(row.version):
        problems.append(f"{path}: Version '{row.version}' must be MAJOR.MINOR such as 1.0")
    if row.status not in STATUSES:
        problems.append(f"{path}: Status '{row.status}' must be one of {', '.join(STATUSES)}")
    if not _is_date(row.date):
        problems.append(f"{path}: Date '{row.date}' must be a date YYYY-MM-DD")
    if not row.owner.strip():
        problems.append(f"{path}: Owner is empty")
    return problems


def _revision_problems(path: str, text: str, version: str | None) -> list[str]:
    """Check the revision-history section and its rows."""
    lines = (line.strip() for line in mask_ignored_lines(text))
    if REVISION_HEADING not in lines:
        return [f"{path}: no '{REVISION_HEADING}' section"]
    rows = revisions(text)
    if not rows:
        return [f"{path}: the revision history needs at least one row"]
    problems: list[str] = []
    for row in rows:
        if not _VERSION.match(row.version):
            problems.append(f"{path}: revision version '{row.version}' must be MAJOR.MINOR")
        if not _is_date(row.date):
            problems.append(f"{path}: revision {row.version} date '{row.date}' is not YYYY-MM-DD")
        if not row.author.strip() or not row.change.strip():
            problems.append(f"{path}: revision {row.version} needs an author and a change")
    if version is not None and all(row.version != version for row in rows):
        problems.append(f"{path}: no revision row for version {version}")
    return problems


def problems(path: str, text: str) -> tuple[str, ...]:
    """Check a document's control table and revision history.

    Args:
        path: Project-relative path, for messages.
        text: Markdown document.

    Returns:
        One message per problem; empty for a well-versioned document.
    """
    found = _control_problems(path, text)
    return tuple(found + _revision_problems(path, text, version_of(text)))
