"""Frozen-file integrity: hash frozen files at a gate and detect later edits.

When a gate passes or is waived, ``npu-gate record`` stores the SHA-256 of
every existing file matched by the gate's freeze globs in the gate record
(``frozen_hashes``). The ``frozen_intact`` check and the session context then
compare those hashes with the files on disk, so a frozen file changed by any
route (an editor, a Bash ``sed -i`` the guard did not catch, a teammate)
shows up unless an open ECO lists it. Closing an ECO re-hashes the paths it
covered, so approved changes do not trip the check.

The record also keeps the gate's freeze globs (``freeze``), so its
``frozen_hashes`` keys are a manifest: a *new* file under a frozen glob is
reported too (:func:`added`). ``state.json`` stores a digest of each record's
``freeze`` and ``frozen_hashes`` (:func:`record_digest`), and ``state_valid``
checks that they agree, so editing a record's hashes by hand shows up. This
is tamper evidence for mistakes and shortcuts, not a security boundary: whoever
can write both files can make them agree.

The I/O helpers (:func:`file_digest`, :func:`matching_files`,
:func:`digests`) are small; the rest is pure.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from npu_harness.guard import eco_cover, frozen_match, glob_match, static_prefix

_RECORD = re.compile(r"^\.npu/gates/(G\d+)\.json$")
#: Folders never walked: version control, project state and tool caches (the
#: golden model's test runs write ``__pycache__`` and friends under ``model/``).
_SKIP_DIRS = frozenset(
    {".git", ".npu", "__pycache__", ".pytest_cache", ".hypothesis", ".ruff_cache"}
)
_CHUNK = 1 << 16


def file_digest(path: Path) -> str | None:
    """Return the SHA-256 hex digest of a file.

    Args:
        path: File path.

    Returns:
        The digest, or None when the file is missing or unreadable.
    """
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(_CHUNK), b""):
                digest.update(chunk)
    except OSError:
        return None
    return digest.hexdigest()


def matching_files(root: Path, globs: Iterable[str]) -> tuple[str, ...]:
    """List the files under ``root`` that match any glob.

    Only the static prefix of each glob is walked; ``.git``, ``.npu`` and tool
    caches (``__pycache__``, ``.pytest_cache``, ``.hypothesis``, ``.ruff_cache``)
    are never entered.

    Args:
        root: Project root.
        globs: Project-relative globs.

    Returns:
        Sorted, de-duplicated project-relative POSIX paths.
    """
    patterns = tuple(globs)
    found: set[str] = set()
    for start in {static_prefix(glob) for glob in patterns}:
        base = root / start if start else root
        if base.is_file():
            found.add(start)
            continue
        for folder, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in _SKIP_DIRS]
            rel_folder = Path(folder).relative_to(root).as_posix()
            for name in files:
                found.add(name if rel_folder == "." else f"{rel_folder}/{name}")
    return tuple(sorted(p for p in found if any(glob_match(g, p) for g in patterns)))


def in_skipped_dir(path: str) -> bool:
    """Tell whether a path lies in a folder :func:`matching_files` never enters.

    Args:
        path: A project-relative POSIX path.

    Returns:
        Whether one of its folders is ``.git``, ``.npu`` or a tool cache.
    """
    return not _SKIP_DIRS.isdisjoint(path.split("/")[:-1])


def digests(root: Path, rels: Iterable[str]) -> dict[str, str]:
    """Hash project files.

    Args:
        root: Project root.
        rels: Project-relative paths.

    Returns:
        Path to digest, for the files that exist and can be read.
    """
    pairs = ((rel, file_digest(root / rel)) for rel in rels)
    return {rel: digest for rel, digest in pairs if digest is not None}


def parse_records(files: Mapping[str, str]) -> dict[str, dict[str, Any]]:
    """Parse the gate records found among snapshot files.

    Args:
        files: Project-relative path to text; record paths look like
            ``.npu/gates/G1.json``.

    Returns:
        Gate ID to record data; unparseable records are left out (the
        ``state_valid`` check reports them).
    """
    records: dict[str, dict[str, Any]] = {}
    for path, text in files.items():
        match = _RECORD.match(path)
        if not match:
            continue
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            records[match.group(1)] = data
    return records


def tampered(
    records: Mapping[str, Mapping[str, Any]],
    current: Mapping[str, str],
    ecos: Iterable[Mapping[str, Any]],
) -> tuple[str, ...]:
    """Find frozen files that changed or vanished without an open ECO.

    Args:
        records: Gate ID to record data (``frozen_hashes`` is optional).
        current: Path to the digest of the file on disk now (absent when the
            file is missing or unreadable).
        ecos: ECO entries from ``state.json``.

    Returns:
        One message per problem, in gate then path order.
    """
    open_ecos = tuple(ecos)
    problems: list[str] = []
    for gid in sorted(records, key=lambda g: int(g[1:])):
        hashes = records[gid].get("frozen_hashes") or {}
        for path in sorted(hashes):
            now = current.get(path)
            if now == hashes[path] or eco_cover(path, open_ecos):
                continue
            what = "vanished" if now is None else "changed"
            problems.append(f"{path} {what} since {gid} was decided")
    return tuple(problems)


def rehash(
    hashes: Mapping[str, str],
    eco_paths: Iterable[str],
    freeze_globs: Iterable[str],
    current: Mapping[str, str],
) -> dict[str, str]:
    """Update a record's hashes for the paths an ECO covered.

    Args:
        hashes: The record's ``frozen_hashes``.
        eco_paths: Paths or globs the closing ECO listed.
        freeze_globs: The gate's freeze globs (new files must match them).
        current: Path to digest for files on disk now.

    Returns:
        New hashes: covered paths take their current digest, covered paths
        that vanished are dropped, and new covered files under the freeze
        globs are added.
    """
    covers = tuple(eco_paths)
    globs = tuple(freeze_globs)
    updated = dict(hashes)
    touched = {p for p in hashes if frozen_match(p, covers)}
    touched |= {p for p in current if frozen_match(p, covers) and frozen_match(p, globs)}
    for path in touched:
        if path in current:
            updated[path] = current[path]
        else:
            updated.pop(path, None)
    return dict(sorted(updated.items()))


def record_digest(record: Mapping[str, Any]) -> str:
    """Return the SHA-256 that ``state.json`` keeps for a gate record.

    Args:
        record: Gate record data.

    Returns:
        The digest of the record's ``freeze`` list and ``frozen_hashes`` map,
        serialised canonically (sorted keys, no spaces); other fields such as
        notes do not count.
    """
    payload = {
        "freeze": list(record.get("freeze") or []),
        "frozen_hashes": dict(record.get("frozen_hashes") or {}),
    }
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def freezes(record: Mapping[str, Any]) -> bool:
    """Return True when a record froze something (it has freeze globs or hashes)."""
    return bool(record.get("freeze")) or bool(record.get("frozen_hashes"))


def _record_globs(record: Mapping[str, Any], fallback: tuple[str, ...]) -> tuple[str, ...]:
    """Return a record's freeze globs, or ``fallback`` for a record written before them."""
    return tuple(record["freeze"]) if "freeze" in record else fallback


def _gate_order(records: Mapping[str, Any]) -> list[str]:
    """Return gate IDs in numeric order."""
    return sorted(records, key=lambda gid: int(gid[1:]))


def freeze_globs(
    records: Mapping[str, Mapping[str, Any]], fallback: Iterable[str]
) -> tuple[str, ...]:
    """Return every glob frozen by the records, in gate order.

    Args:
        records: Gate ID to record data.
        fallback: Globs for records that predate the ``freeze`` field (the
            state's ``frozen`` list).

    Returns:
        De-duplicated globs of the records that froze something.
    """
    spare = tuple(fallback)
    globs = (
        glob
        for gid in _gate_order(records)
        if freezes(records[gid])
        for glob in _record_globs(records[gid], spare)
    )
    return tuple(dict.fromkeys(globs))


def added(
    records: Mapping[str, Mapping[str, Any]],
    present: Iterable[str],
    ecos: Iterable[Mapping[str, Any]],
    fallback: Iterable[str],
) -> tuple[str, ...]:
    """Find files under frozen globs that no record's manifest lists.

    Args:
        records: Gate ID to record data.
        present: Files on disk now that match :func:`freeze_globs`.
        ecos: ECO entries from ``state.json``; an open ECO may cover a new file.
        fallback: Globs for records that predate the ``freeze`` field.

    Returns:
        One message per new file, naming the first gate whose globs cover it.
    """
    spare = tuple(fallback)
    open_ecos = tuple(ecos)
    freezing = [gid for gid in _gate_order(records) if freezes(records[gid])]
    manifest = {path for gid in freezing for path in records[gid].get("frozen_hashes") or {}}
    problems: list[str] = []
    for path in present:
        if path in manifest or eco_cover(path, open_ecos):
            continue
        gid = next(
            (g for g in freezing if frozen_match(path, _record_globs(records[g], spare))), None
        )
        if gid is not None:
            problems.append(f"{path} was added under a frozen path since {gid} was decided")
    return tuple(problems)
