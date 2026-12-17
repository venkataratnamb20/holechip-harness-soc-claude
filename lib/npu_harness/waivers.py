"""The Waiver table of ``docs/design/waivers.md`` and matching findings to it (contract §4).

```text
| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |
```

A finding of a tool (``{tool, rule, file, line}``; a DFT finding also has an
``object``, the hierarchical net or cell name) is waived by the first waiver
whose Status is ``Approved`` and whose Tool and Rule equal the finding's (case
aside) and whose Location matches:

* ``path``: the finding's file, any line;
* ``path:line``: the finding's file and line;
* a glob (``*``, ``?`` or ``[...]``, matched with :func:`fnmatch.fnmatchcase`,
  where ``*`` also crosses ``/``): the finding's file, or its object.

An exact Location equal to the object name also matches. Backticks around the
Location are ignored. ``Proposed`` and ``Closed`` waivers waive nothing; the
G5 ``waivers_valid`` check judges the table's other rules (owner, approver,
expiry). Everything here is pure except :func:`read_waivers`.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path

from npu_harness.tables import find_tables

#: The waiver register, project-relative (same path in both layouts).
WAIVERS_PATH = "docs/design/waivers.md"
#: The exact Waiver table header.
HEADER: tuple[str, ...] = (
    "ID",
    "Tool",
    "Rule",
    "Location",
    "Reason",
    "Owner",
    "Approver",
    "Expiry",
    "Status",
)
#: Tools a waiver may name.
TOOLS: tuple[str, ...] = ("verilator", "verible", "yosys", "sdc", "cdc", "dft", "tt", "ip", "gate")
APPROVED = "Approved"

_LINE = re.compile(r"^(.+):(\d+)$")
_GLOB = re.compile(r"[*?\[]")


@dataclass(frozen=True)
class Waiver:
    """One row of the Waiver table.

    Attributes:
        id: ``WAIV-NNN``.
        tool: The tool whose finding it waives.
        rule: The tool's rule name.
        location: ``path``, ``path:line`` or a glob.
        reason: Why the finding is acceptable.
        owner: Who asked for it.
        approver: Who approved it.
        expiry: A gate ID or an ISO date.
        status: ``Proposed``, ``Approved`` or ``Closed``.
        line: 1-based line of the row in the document.
    """

    id: str
    tool: str
    rule: str
    location: str
    reason: str
    owner: str
    approver: str
    expiry: str
    status: str
    line: int

    @property
    def approved(self) -> bool:
        """Whether the waiver waives findings."""
        return self.status == APPROVED


def parse_waivers(text: str) -> tuple[Waiver, ...]:
    """Read every Waiver table row of a document.

    Args:
        text: Markdown text of ``waivers.md``.

    Returns:
        The waivers, in document order (none without a table).
    """
    found = []
    for table in find_tables(text, HEADER):
        for cells, line in zip(table.rows, table.row_lines, strict=True):
            ident, tool, rule, location, *rest = cells
            found.append(Waiver(ident, tool, rule, location.strip("`").strip(), *rest, line=line))
    return tuple(found)


def location_matches(location: str, file: str, line: int, obj: str = "") -> bool:
    """Check a Location cell against a finding's place.

    Args:
        location: ``path``, ``path:line`` or a glob (backticks ignored).
        file: The finding's project-relative file ("" when unknown).
        line: The finding's line (0 when unknown).
        obj: The finding's object name, for DFT findings.

    Returns:
        Whether the location covers the finding.
    """
    pattern = location.strip().strip("`").strip()
    if not pattern:
        return False
    if _GLOB.search(pattern):
        return fnmatchcase(file, pattern) or (bool(obj) and fnmatchcase(obj, pattern))
    at_line = _LINE.match(pattern)
    if at_line:
        return at_line.group(1) == file and int(at_line.group(2)) == line
    return pattern in (file, obj)


def waiver_for(
    waivers: Sequence[Waiver], tool: str, rule: str, file: str, line: int, obj: str = ""
) -> str | None:
    """Return the ID of the first approved waiver covering a finding.

    Args:
        waivers: The Waiver table.
        tool: The finding's tool.
        rule: The finding's rule.
        file: The finding's project-relative file.
        line: The finding's line.
        obj: The finding's object name (DFT findings).

    Returns:
        ``WAIV-NNN``, or None when no approved waiver covers it.
    """
    return next(
        (
            waiver.id
            for waiver in waivers
            if waiver.approved
            and waiver.tool.strip().lower() == tool.lower()
            and waiver.rule.strip().lower() == rule.lower()
            and location_matches(waiver.location, file, line, obj)
        ),
        None,
    )


def read_waivers(root: Path) -> tuple[str | None, tuple[Waiver, ...]]:
    """Read the project's waiver register.

    Args:
        root: Project root.

    Returns:
        ``(path, waivers)``: the project-relative path when the file exists
        (a run input), else None; an unreadable file has no waivers.
    """
    path = root / WAIVERS_PATH
    if not path.is_file():
        return None, ()
    try:
        return WAIVERS_PATH, parse_waivers(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return WAIVERS_PATH, ()
