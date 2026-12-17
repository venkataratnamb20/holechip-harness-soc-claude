"""ID and evidence-tag patterns from the Phase 1 to Phase 3 contracts (section 3).

Every artifact ID has a fixed shape, for example ``MR-007``,
``REQ-PERF-003``, ``BLK-mac-array`` or ``RUN-3fa9c2d1e0``. Numbered IDs
accept more digits than the minimum so a project
can grow past ``MR-999``. Evidence tags are ``[S#]`` (a cited source) and
``[A#]`` (a stated assumption).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from types import MappingProxyType

#: System-requirement areas allowed in ``REQ-<AREA>-NNN`` (``SAF``: functional
#: safety, used by the automotive profile).
AREAS: tuple[str, ...] = (
    "PERF",
    "PWR",
    "AREA",
    "MEM",
    "NUM",
    "IF",
    "SW",
    "SEC",
    "PKG",
    "REL",
    "DBG",
    "CLK",
    "PROC",
    "SAF",
)

_AREA_ALT = "|".join(AREAS)

#: Pattern source for each ID kind, without anchors.
ID_PATTERNS: Mapping[str, str] = MappingProxyType(
    {
        "IDEA": r"IDEA-\d{2,}",
        "WL": r"WL-\d{2,}",
        "MR": r"MR-\d{3,}",
        "COMP": r"COMP-[a-z0-9]+(?:-[a-z0-9]+)*",
        "PR": r"PR-\d{3,}",
        "REQ": rf"REQ-(?:{_AREA_ALT})-\d{{3,}}",
        "SPEC": r"SPEC-\d{3,}",
        "RISK": r"RISK-\d{3,}",
        "ADR": r"ADR-\d{4,}",
        # Phase 2 (contract section 3): survey, selection, architecture and
        # micro-architecture.
        "REF": r"REF-[a-z0-9]+(?:-[a-z0-9]+)*",
        "TECH": r"TECH-\d{2,}",
        "CAND": r"CAND-\d{2,}",
        "BLK": r"BLK-[a-z0-9]+(?:-[a-z0-9]+)*",
        "DP": r"DP-\d{2,}",
        "KPI": r"KPI-\d{2,}",
        "VP": r"VP-\d{3,}",
        "RUN": r"RUN-[0-9a-f]{10}",
        # Phase 3 (contract section 3): integrated IP, waivers and tests.
        "IP": r"IP-\d{3,}",
        "WAIV": r"WAIV-\d{3,}",
        "TEST": r"TEST-\d{3,}",
    }
)

_FULL = MappingProxyType({kind: re.compile(rf"^{src}$") for kind, src in ID_PATTERNS.items()})
_SEARCH = MappingProxyType(
    {kind: re.compile(rf"(?<![\w-]){src}(?![\w-])") for kind, src in ID_PATTERNS.items()}
)
_ANY = re.compile(
    r"(?<![\w-])(?:" + "|".join(f"(?:{src})" for src in ID_PATTERNS.values()) + r")(?![\w-])"
)
_EVIDENCE = re.compile(r"\[[SA]\d+\]")
_SOURCE = re.compile(r"\[S\d+\]")


def is_id(kind: str, text: str) -> bool:
    """Return True when ``text`` is exactly an ID of the given kind.

    Args:
        kind: An ID kind such as ``"MR"`` or ``"REQ"``.
        text: Candidate ID text.

    Returns:
        Whether the whole text matches; False for an unknown kind.
    """
    pattern = _FULL.get(kind)
    return bool(pattern and pattern.match(text))


def kind_of(text: str) -> str | None:
    """Return the kind of an ID, or None when ``text`` is not an ID.

    Args:
        text: Candidate ID text.

    Returns:
        The matching kind, for example ``"SPEC"``.
    """
    return next((kind for kind, pattern in _FULL.items() if pattern.match(text)), None)


def find_ids(text: str, kinds: Iterable[str] | None = None) -> tuple[str, ...]:
    """Find IDs in free text, in order of first appearance, without duplicates.

    Args:
        text: Text to search, for example a ``Source`` cell.
        kinds: Restrict the search to these kinds; all kinds when None.

    Returns:
        The distinct IDs found.
    """
    if kinds is None:
        matches = _ANY.findall(text)
    else:
        wanted = tuple(kinds)
        spans = sorted(m.span() for kind in wanted for m in _SEARCH[kind].finditer(text))
        matches = [text[start:end] for start, end in spans]
    return tuple(dict.fromkeys(matches))


def split_refs(cell: str) -> tuple[str, ...]:
    """Split a comma-separated reference cell into trimmed, non-empty items.

    Args:
        cell: A ``Source`` or ``Req`` cell, for example ``"MR-001, PR-002"``.

    Returns:
        The items, in order.
    """
    return tuple(item.strip() for item in cell.split(",") if item.strip())


def evidence_tags(text: str) -> tuple[str, ...]:
    """Return the distinct ``[S#]``/``[A#]`` tags in ``text``, in order.

    Args:
        text: Any text.

    Returns:
        The tags found.
    """
    return tuple(dict.fromkeys(_EVIDENCE.findall(text)))


def has_source_tag(text: str) -> bool:
    """Return True when ``text`` cites a source with an ``[S#]`` tag.

    Args:
        text: Any text.

    Returns:
        Whether a source tag is present (assumption tags do not count).
    """
    return bool(_SOURCE.search(text))


def has_evidence_tag(text: str) -> bool:
    """Return True when ``text`` carries at least one ``[S#]`` or ``[A#]`` tag.

    Args:
        text: Any text.

    Returns:
        Whether an evidence tag is present.
    """
    return bool(_EVIDENCE.search(text))
