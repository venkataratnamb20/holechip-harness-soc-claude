"""Run records for performance-model and golden-model runs (Phase 2 contract §5.1).

Every number the architecture documents take from ``npu-perf`` cites a run:
``perf/runs/RUN-<10 hex>.json``. A record names the files the run read and
their SHA-256 (``inputs``), so a gate can tell whether the evidence is still
current: a record is **stale** when any input changed or disappeared.

The run ID is a content address of the run's identity, not of its results:
``RUN-`` plus the first 10 hex digits of the SHA-256 of the canonical JSON of
``{"kind", "engine", "engine_version", "inputs", "params"}``. Running the same
analysis on the same inputs gives the same ID and overwrites the record, and a
record whose ID does not match its identity fields has been edited by hand.

Everything here is pure except :func:`input_digests`, :func:`record_paths`,
:func:`read_records` and :func:`write_record`, which touch the file system.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from npu_harness import integrity

SCHEMA_VERSION = 1
RUN_DIR = "perf/runs"
#: Run kinds (contract §5.1).
KINDS: tuple[str, ...] = ("workload", "sweep", "kpi", "golden", "import")

_RUN_ID = re.compile(r"^RUN-[0-9a-f]{10}$")
_RECORD_PATH = re.compile(r"^perf/runs/(RUN-[0-9a-f]{10})\.json$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_FIELDS: tuple[str, ...] = (
    "schema_version",
    "id",
    "kind",
    "engine",
    "engine_version",
    "created",
    "inputs",
    "params",
    "ok",
    "results",
)


class RunError(ValueError):
    """A run record or run ID is malformed."""


@dataclass(frozen=True)
class RunRecord:
    """One recorded run.

    Attributes:
        id: ``RUN-<10 hex>``, derived from the identity fields.
        kind: ``workload``, ``sweep``, ``kpi``, ``golden`` or ``import``.
        engine: ``builtin`` or the external tool's name.
        engine_version: Version of the engine's model.
        created: ISO-8601 time the run was recorded.
        inputs: Project-relative POSIX path to SHA-256 of every file read.
        params: Options that change the result.
        ok: False when the run itself failed (for example a golden test).
        results: Kind-specific results (contract §5.1).
    """

    id: str
    kind: str
    engine: str
    engine_version: str
    created: str
    inputs: Mapping[str, str]
    params: Mapping[str, Any]
    ok: bool
    results: Mapping[str, Any]


# --------------------------------------------------------------------------
# IDs
# --------------------------------------------------------------------------


def canonical_json(value: Any) -> str:
    """Serialise a JSON value canonically: sorted keys, no spaces, ASCII.

    Args:
        value: Any JSON-serialisable value.

    Returns:
        The canonical text.
    """
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def run_id(
    kind: str,
    engine: str,
    engine_version: str,
    inputs: Mapping[str, str],
    params: Mapping[str, Any],
) -> str:
    """Return the content-addressed ID of a run.

    Args:
        kind: Run kind.
        engine: Engine name.
        engine_version: Engine version.
        inputs: Input path to SHA-256.
        params: Result-changing options.

    Returns:
        ``RUN-`` followed by 10 lower-case hex digits.
    """
    identity = {
        "engine": engine,
        "engine_version": engine_version,
        "inputs": dict(inputs),
        "kind": kind,
        "params": dict(params),
    }
    digest = hashlib.sha256(canonical_json(identity).encode("ascii")).hexdigest()
    return f"RUN-{digest[:10]}"


def is_run_id(text: str) -> bool:
    """Return True when ``text`` is exactly a run ID.

    Args:
        text: Candidate text.

    Returns:
        Whether it matches ``RUN-[0-9a-f]{10}``.
    """
    return bool(_RUN_ID.match(text))


def run_path(rid: str) -> str:
    """Return the project-relative path of a run record.

    Args:
        rid: A run ID.

    Returns:
        ``perf/runs/<rid>.json``.

    Raises:
        RunError: When ``rid`` is not a run ID.
    """
    if not is_run_id(rid):
        raise RunError(f"'{rid}' is not a run ID (RUN- and 10 lower-case hex digits)")
    return f"{RUN_DIR}/{rid}.json"


def new_record(
    kind: str,
    engine: str,
    engine_version: str,
    inputs: Mapping[str, str],
    params: Mapping[str, Any],
    ok: bool,
    results: Mapping[str, Any],
    created: str,
) -> RunRecord:
    """Build a record and derive its ID.

    Args:
        kind: Run kind (:data:`KINDS`).
        engine: Engine name.
        engine_version: Engine version.
        inputs: Input path to SHA-256.
        params: Result-changing options.
        ok: Whether the run succeeded.
        results: Kind-specific results.
        created: ISO-8601 creation time.

    Returns:
        The record.

    Raises:
        RunError: For an unknown kind.
    """
    if kind not in KINDS:
        raise RunError(f"kind '{kind}' must be one of: {', '.join(KINDS)}")
    rid = run_id(kind, engine, engine_version, inputs, params)
    return RunRecord(
        rid,
        kind,
        engine,
        engine_version,
        created,
        MappingProxyType(dict(inputs)),
        MappingProxyType(dict(params)),
        ok,
        MappingProxyType(dict(results)),
    )


# --------------------------------------------------------------------------
# Serialisation
# --------------------------------------------------------------------------


def record_to_dict(record: RunRecord) -> dict[str, Any]:
    """Return the JSON object of a record, in contract field order.

    Args:
        record: The record.

    Returns:
        A plain dictionary.
    """
    return {
        "schema_version": SCHEMA_VERSION,
        "id": record.id,
        "kind": record.kind,
        "engine": record.engine,
        "engine_version": record.engine_version,
        "created": record.created,
        "inputs": dict(record.inputs),
        "params": dict(record.params),
        "ok": record.ok,
        "results": dict(record.results),
    }


def _field_problem(data: Mapping[str, Any]) -> str | None:
    """Return the first problem with a record's fields, or None."""
    rid = data["id"]
    checks: tuple[tuple[bool, str], ...] = (
        (data["schema_version"] == SCHEMA_VERSION, f"schema_version must be {SCHEMA_VERSION}"),
        (isinstance(rid, str) and is_run_id(rid), f"id '{rid}' is not a run ID"),
        (data["kind"] in KINDS, f"kind '{data['kind']}' must be one of: {', '.join(KINDS)}"),
        (
            isinstance(data["engine"], str) and bool(data["engine"]),
            "engine must be a non-empty string",
        ),
        (isinstance(data["engine_version"], str), "engine_version must be a string"),
        (isinstance(data["created"], str), "created must be a string"),
        (isinstance(data["inputs"], dict), "inputs must be an object"),
    )
    found = next((message for passed, message in checks if not passed), None)
    if found:
        return found
    bad = next(
        (key for key, value in data["inputs"].items() if not _SHA256.match(str(value))), None
    )
    if bad is not None:
        return f"inputs['{bad}'] must be a SHA-256 (64 lower-case hex digits)"
    later: tuple[tuple[bool, str], ...] = (
        (isinstance(data["params"], dict), "params must be an object"),
        (isinstance(data["ok"], bool), "ok must be true or false"),
        (isinstance(data["results"], dict), "results must be an object"),
    )
    return next((message for passed, message in later if not passed), None)


def record_from_dict(data: Any) -> RunRecord:
    """Validate parsed JSON and return the record.

    Args:
        data: Parsed JSON.

    Returns:
        The record.

    Raises:
        RunError: With the first problem found: not an object, a missing
            field, a bad field, or an ID that does not match the identity
            fields (the record was edited).
    """
    if not isinstance(data, dict):
        raise RunError("a run record must be a JSON object")
    missing = next((name for name in _FIELDS if name not in data), None)
    if missing:
        raise RunError(f"missing field: {missing}")
    problem = _field_problem(data)
    if problem:
        raise RunError(problem)
    record = new_record(
        data["kind"],
        data["engine"],
        data["engine_version"],
        data["inputs"],
        data["params"],
        data["ok"],
        data["results"],
        data["created"],
    )
    if record.id != data["id"]:
        raise RunError(
            f"id {data['id']} does not match its kind, engine, inputs and params "
            f"(expected {record.id}); the record was edited"
        )
    return record


def parse_records(files: Mapping[str, str]) -> tuple[dict[str, RunRecord], dict[str, str]]:
    """Parse the run records among snapshot files.

    Args:
        files: Project-relative path to text; only ``perf/runs/RUN-*.json``
            paths are read.

    Returns:
        ``(records by ID, problem by path)``. A record whose file name differs
        from its ID is a problem.
    """
    records: dict[str, RunRecord] = {}
    problems: dict[str, str] = {}
    for path, text in sorted(files.items()):
        match = _RECORD_PATH.match(path)
        if not match:
            continue
        try:
            record = record_from_dict(json.loads(text))
        except json.JSONDecodeError as exc:
            problems[path] = f"not valid JSON: {exc}"
            continue
        except RunError as exc:
            problems[path] = str(exc)
            continue
        if record.id != match.group(1):
            problems[path] = f"file name does not match its id {record.id}"
            continue
        records[record.id] = record
    return records, problems


def stale_inputs(record: RunRecord, digests: Mapping[str, str]) -> tuple[str, ...]:
    """Return the inputs of a record that changed or disappeared.

    Args:
        record: The record.
        digests: Current SHA-256 by project-relative path (absent: missing).

    Returns:
        The stale input paths, in record order; empty when the run is fresh.
    """
    return tuple(path for path, digest in record.inputs.items() if digests.get(path) != digest)


# --------------------------------------------------------------------------
# File system edge
# --------------------------------------------------------------------------


def input_digests(project_dir: Path, rels: Iterable[str]) -> dict[str, str]:
    """Hash project files that exist.

    Args:
        project_dir: Project root.
        rels: Project-relative POSIX paths.

    Returns:
        Path to SHA-256 for the files that could be read.
    """
    found = {rel: integrity.file_digest(project_dir / rel) for rel in rels}
    return {rel: digest for rel, digest in found.items() if digest is not None}


def record_paths(project_dir: Path) -> tuple[str, ...]:
    """List the run-record files of a project.

    Args:
        project_dir: Project root.

    Returns:
        Sorted project-relative paths of ``perf/runs/RUN-*.json``.
    """
    folder = project_dir / RUN_DIR
    if not folder.is_dir():
        return ()
    rels = (f"{RUN_DIR}/{path.name}" for path in folder.glob("RUN-*.json") if path.is_file())
    return tuple(sorted(rel for rel in rels if _RECORD_PATH.match(rel)))


def read_records(project_dir: Path) -> tuple[dict[str, RunRecord], dict[str, str]]:
    """Read and parse every run record of a project.

    Args:
        project_dir: Project root.

    Returns:
        ``(records by ID, problem by path)``; an unreadable file is a problem.
    """
    files: dict[str, str] = {}
    unreadable: dict[str, str] = {}
    for rel in record_paths(project_dir):
        try:
            files[rel] = (project_dir / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            unreadable[rel] = f"unreadable: {exc}"
    records, problems = parse_records(files)
    return records, {**unreadable, **problems}


def write_record(project_dir: Path, record: RunRecord) -> Path:
    """Write a record to ``perf/runs/<id>.json`` (overwriting the same ID).

    Args:
        project_dir: Project root.
        record: The record.

    Returns:
        The written path.
    """
    path = project_dir / run_path(record.id)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(record_to_dict(record), indent=2, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8")
    return path
