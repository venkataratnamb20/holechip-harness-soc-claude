"""Gate checks (contract section 6) as a registry of pure functions.

Every check has the signature ``check(snapshot, artifacts) -> (passed, detail)``:
``snapshot`` holds the project files read once at the edge, and ``artifacts``
is the gate's artifact list (filtered to one sub-stage in partial mode). The
:data:`REGISTRY` maps each check ID to a :class:`CheckSpec` that also records
which files the check reads, so ``npu-gate check G1 --partial S1`` can run only
the checks whose inputs belong to S1.

Check meanings:

* ``artifacts_exist``: every gate artifact exists and is not blank.
* ``state_valid``: ``.npu/state.json`` parses and matches its schema, and
  every passed or waived gate has ``.npu/gates/G<n>.json`` that matches the
  gate-record schema, records the same decision, and agrees with the
  ``frozen_digest`` the state keeps for it (see :func:`integrity_problems`).
  Every built gate runs it.
* ``toolchain_lock``: ``config/toolchain.lock`` records Python >= 3.11 and git.
* ``ideas_valid``, ``workloads_valid``, ``mrd_valid``, ``prd_valid``,
  ``srs_valid``: the machine table of that document passes its rules.
* ``mrd_differentiators``: the MRD has ``## Differentiators`` with 3+ top-level
  items that do not start with "Dropped".
* ``competitors_valid``: the Competitor table and the Benchmark table.
* ``scorecard_valid``: scorecard table rules plus ``## Weighted totals``.
* ``spec_valid``: the target spec sheet (table and header block) and the
  tables it summarises: power states and interfaces.
* ``budget_valid``: the PPA Budget table rules plus its tree: every parent
  exists with the same metric and unit, no cycles, and each parent's children
  sum to at most its budget minus its margin.
* ``trace_complete``: no dangling references (including ``Req`` cells of the
  budget, power-state and interface tables), no uncovered ``Must`` MR, no
  orphan SPEC row, and ``traceability.md`` is present and current.
* ``frozen_intact``: every file hashed in a gate record (``frozen_hashes``)
  is unchanged, and no file was added under a frozen glob since the gate was
  decided (the hashes are the manifest), unless an open ECO lists it.
* ``no_placeholders``: no ``TBD``/``TBC``/``TODO``/``XXX`` (outside quoted
  text) or lone ``?`` in the gate's Markdown artifacts, outside code blocks and
  HTML comments, and no template sample marker (the upper-case ``EXAMPLE``
  token, or a machine-table cell that is exactly ``example``).
* ``docs_versioned``: the gate's versioned documents, and the risk register at
  every gate, have a control table and a matching revision history (layout 2).
* ``business_case_refreshed`` (advisory): ``business-case.md`` has a
  ``## S2 refresh`` section that cites the competitive brief or the scorecard
  and states a number. An advisory check never fails a gate: a miss is
  reported as a passing result whose detail starts with ``warning:``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import MappingProxyType
from typing import Any

from npu_harness import (
    budget,
    doctor,
    evidence,
    ids,
    integrity,
    layout,
    schema,
    trace,
    validators,
    versioning,
)
from npu_harness.layout import HEADERS, LOCK_PATH, STATE_PATH
from npu_harness.tables import all_rows, find_tables

#: ``(artifact key, table kind)`` of the tables whose ``Req`` cells must resolve.
_REQ_SATELLITES = (
    ("budget", "budget"),
    ("power_states", "power_state"),
    ("interfaces", "interface"),
)
_SHOWN_ERRORS = 3


@dataclass(frozen=True)
class Snapshot:
    """Project files read once, for pure checks.

    Attributes:
        files: Project-relative path to text, for files that exist and can be
            read (gate records ``.npu/gates/G<n>.json`` included).
        state_schema: The parsed ``schemas/state.schema.json``.
        unreadable: Path to the reason a file that exists could not be read.
        digests: Path to the current SHA-256 of every file a gate record has
            hashed (absent when the file is missing or unreadable).
        record_schema: The parsed ``schemas/gate-record.schema.json`` (empty:
            records are not schema-checked).
        frozen_files: Files on disk that match a glob some gate froze, or None
            when not collected (new files are then not looked for).
        layout: The project's document layout (from ``layout_version``).
    """

    files: Mapping[str, str]
    state_schema: Mapping[str, Any]
    unreadable: Mapping[str, str] = field(default_factory=dict)
    digests: Mapping[str, str] = field(default_factory=dict)
    record_schema: Mapping[str, Any] = field(default_factory=dict)
    frozen_files: tuple[str, ...] | None = None
    layout: layout.Layout = layout.LAYOUTS[1]


CheckFn = Callable[[Snapshot, tuple[str, ...]], tuple[bool, str]]


@dataclass(frozen=True)
class CheckSpec:
    """A registered gate check.

    Attributes:
        id: Check ID used in ``gates.toml``.
        func: The check function.
        reads: Artifact keys (see :mod:`npu_harness.layout`) of the files the
            check reads; empty for scoped checks.
        scoped: True when the check works on the gate's artifact list.
        advisory: True when a miss is only a warning and never fails a gate.
    """

    id: str
    func: CheckFn
    reads: tuple[str, ...] = ()
    scoped: bool = False
    advisory: bool = False


# --------------------------------------------------------------------------
# Edge: reading the snapshot
# --------------------------------------------------------------------------


def _read_text(path: Path) -> tuple[str | None, str | None]:
    """Read a UTF-8 file: ``(text, None)``, ``(None, reason)`` or ``(None, None)`` if absent."""
    try:
        return path.read_text(encoding="utf-8"), None
    except FileNotFoundError:
        return None, None
    except IsADirectoryError:
        return None, "is a directory"
    except UnicodeDecodeError:
        return None, "not valid UTF-8"
    except OSError as exc:
        return None, exc.strerror or str(exc)


def _state_data(files: Mapping[str, str]) -> dict[str, Any]:
    """Parse ``state.json`` from snapshot files; empty when missing or invalid."""
    try:
        data = json.loads(files.get(STATE_PATH, ""))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _state_field(files: Mapping[str, str], name: str) -> tuple[Any, ...]:
    """Return a list field of ``state.json`` as a tuple (empty when unusable)."""
    value = _state_data(files).get(name)
    return tuple(value) if isinstance(value, list) else ()


def read_snapshot(project_dir: Path, plugin_root: Path, extra: Iterable[str] = ()) -> Snapshot:
    """Read every Phase 1 artifact, every gate record and ``extra`` paths.

    Args:
        project_dir: Project root.
        plugin_root: Plugin root holding ``schemas/``.
        extra: More project-relative paths to read, such as gate artifacts.

    Returns:
        The snapshot: readable files in ``files``, files that exist but could
        not be read in ``unreadable``, the digests of every file a gate
        record hashed in ``digests``, and the files now under the frozen
        globs in ``frozen_files``.
    """
    lay = layout.layout_for(layout.project_layout_version(project_dir))
    records = sorted(project_dir.glob(".npu/gates/G*.json"))
    rels = (
        *(a.path for a in lay.artifacts),
        *extra,
        *(path.relative_to(project_dir).as_posix() for path in records),
    )
    files: dict[str, str] = {}
    unreadable: dict[str, str] = {}
    for rel in dict.fromkeys(rels):
        text, problem = _read_text(project_dir / rel)
        if text is not None:
            files[rel] = text
        elif problem is not None:
            unreadable[rel] = problem
    records = integrity.parse_records(files)
    hashed = {path for record in records.values() for path in record.get("frozen_hashes") or {}}
    globs = integrity.freeze_globs(records, _state_field(files, "frozen"))
    return Snapshot(
        MappingProxyType(files),
        schema.load_schema("state", plugin_root),
        MappingProxyType(unreadable),
        MappingProxyType(integrity.digests(project_dir, sorted(hashed))),
        schema.load_schema("gate-record", plugin_root),
        integrity.matching_files(project_dir, globs) if globs else (),
        lay,
    )


def with_files(snap: Snapshot, changes: Mapping[str, str | None]) -> Snapshot:
    """Return a snapshot with files replaced, added or (with None) removed.

    Args:
        snap: The original snapshot.
        changes: Path to new text, or to None to remove the file.

    Returns:
        A new snapshot (everything but the files is kept).
    """
    files = {**snap.files, **{k: v for k, v in changes.items() if v is not None}}
    for path in (k for k, v in changes.items() if v is None):
        files.pop(path, None)
    return replace(snap, files=MappingProxyType(files))


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def summarise(path: str, issues: tuple[validators.Issue, ...]) -> str:
    """Summarise validation errors in one line.

    Args:
        path: Document path.
        issues: Error issues.

    Returns:
        ``"N errors in <path>: first; second; third (+k more)"``.
    """
    shown = "; ".join(f"line {i.line} [{i.rule}] {i.message}" for i in issues[:_SHOWN_ERRORS])
    more = f" (+{len(issues) - _SHOWN_ERRORS} more)" if len(issues) > _SHOWN_ERRORS else ""
    return f"{len(issues)} errors in {path}: {shown}{more}"


def _absent(snap: Snapshot, path: str) -> str:
    """Explain why a file is not in the snapshot: unreadable or missing."""
    if path in snap.unreadable:
        return f"{path} is unreadable: {snap.unreadable[path]}"
    return f"{path} is missing"


def _validate_files(
    snap: Snapshot, keys: tuple[str, ...], validate: Callable[[str, str], tuple]
) -> tuple[bool, str]:
    """Validate several documents (by artifact key); fail on the first missing or invalid one."""
    paths = tuple(snap.layout.path(key) for key in keys)
    for path in paths:
        if path not in snap.files:
            return False, _absent(snap, path)
        problems = validators.errors(validate(path, snap.files[path]))
        if problems:
            return False, summarise(path, problems)
    return True, f"{', '.join(paths)} valid"


def _table_check(*keys: str) -> CheckFn:
    """Build a check that validates the machine tables of the given artifacts."""

    def check(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
        """Validate the machine tables of the bound documents."""
        return _validate_files(snap, keys, validators.validate_tables)

    return check


def _document_check(*keys: str) -> CheckFn:
    """Build a check that validates tables and document-level rules."""

    def check(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
        """Validate the tables and document-level rules of the bound documents."""
        return _validate_files(snap, keys, validators.validate_document)

    return check


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------

_COMPETITORS = ("competitors", "benchmarks")
_SPEC = ("spec", "power_states", "interfaces")

ideas_valid = _table_check("ideation")
workloads_valid = _table_check("workloads")
mrd_valid = _table_check("mrd")
competitors_valid = _table_check(*_COMPETITORS)
prd_valid = _table_check("prd")
srs_valid = _table_check("srs")
spec_valid = _document_check(*_SPEC)


def budget_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the Budget table and its tree: parents, cycles, sums under margin."""
    path = snap.layout.path("budget")
    if path not in snap.files:
        return False, _absent(snap, path)
    text = snap.files[path]
    problems = validators.errors(validators.validate_tables(path, text))
    if problems:
        return False, summarise(path, problems)
    found = budget.violations(budget.rows_from_text(text))
    if found:
        return False, f"{len(found)} budget violations in {path}: " + "; ".join(found)
    rows = budget.rows_from_text(text)
    roots = sum(1 for row in rows if row.parent.strip() in ("—", "–", "-", "", "n/a"))
    return True, f"{len(rows)} budget rows in {roots} trees are consistent"


def artifacts_exist(snap: Snapshot, artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that every artifact exists and is not blank."""
    missing = [a for a in artifacts if a not in snap.files and a not in snap.unreadable]
    unreadable = [f"{a} ({snap.unreadable[a]})" for a in artifacts if a in snap.unreadable]
    empty = [a for a in artifacts if a in snap.files and not snap.files[a].strip()]
    if not missing and not empty and not unreadable:
        return True, f"{len(artifacts)} artifacts present"
    parts = []
    if missing:
        parts.append(f"missing: {', '.join(missing)}")
    if unreadable:
        parts.append(f"unreadable: {', '.join(unreadable)}")
    if empty:
        parts.append(f"empty: {', '.join(empty)}")
    return False, "; ".join(parts)


def _record_problem(snap: Snapshot, gid: str, gate: Mapping[str, Any]) -> str | None:
    """Check a passed or waived gate's record: present, schema, decision, digest."""
    status = gate.get("status")
    path = f".npu/gates/{gid}.json"
    if path not in snap.files:
        return f"{gid} is {status} but {path} is missing"
    record = integrity.parse_records({path: snap.files[path]}).get(gid)
    if record is None or record.get("gate") != gid:
        return f"{gid} is {status} but {path} is not a valid gate record"
    problems = schema.validate(record, snap.record_schema) if snap.record_schema else []
    if problems:
        return f"{path} fails the gate-record schema: " + "; ".join(problems[:_SHOWN_ERRORS])
    expected = {"passed": "pass", "waived": "waive"}[status]
    if record.get("decision") != expected:
        return f"{gid} is {status} but {path} records decision '{record.get('decision')}'"
    stored = gate.get("frozen_digest")
    if (stored or "freeze" in record) and stored != integrity.record_digest(record):
        return (
            f"{gid}'s record does not match the frozen-file digest in state.json; {path} or "
            "the state was edited outside npu-gate. Restore it, or ask the user to re-decide "
            f"{gid} with `npu-gate record {gid} --reopen`"
        )
    return None


def integrity_problems(snap: Snapshot, skip: Iterable[str] = ()) -> tuple[str, ...]:
    """Check every passed or waived gate's record against the state.

    Args:
        snap: Project snapshot.
        skip: Gate IDs to leave out (a gate being re-decided).

    Returns:
        One message per gate whose record is missing, invalid, records another
        decision, or disagrees with the state's ``frozen_digest``; empty when
        the state cannot be parsed (``state_valid`` reports that).
    """
    gates = _state_data(snap.files).get("gates")
    if not isinstance(gates, dict):
        return ()
    left_out = set(skip)
    closed = (
        (gid, gate)
        for gid, gate in gates.items()
        if gid not in left_out
        and isinstance(gate, dict)
        and gate.get("status") in ("passed", "waived")
    )
    return tuple(p for p in (_record_problem(snap, gid, gate) for gid, gate in closed) if p)


def state_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check ``.npu/state.json``: JSON, schema, and a record for every closed gate."""
    text = snap.files.get(STATE_PATH)
    if text is None:
        reason = _absent(snap, STATE_PATH)
        return False, reason if STATE_PATH in snap.unreadable else f"{reason}; run `npu-state init`"
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return False, f"{STATE_PATH} is not valid JSON: {exc}"
    problems = schema.validate(data, snap.state_schema)
    if problems:
        return False, f"{STATE_PATH} fails the schema: " + "; ".join(problems[:_SHOWN_ERRORS])
    problems = integrity_problems(snap)
    if problems:
        return False, problems[0]
    return True, f"{STATE_PATH} matches the schema and every closed gate has its record"


def frozen_intact(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that files hashed at earlier gates are unchanged unless an open ECO covers them."""
    records = integrity.parse_records(snap.files)
    hashed = sum(len(r.get("frozen_hashes") or {}) for r in records.values())
    if not any(integrity.freezes(record) for record in records.values()):
        return True, "nothing frozen yet"
    ecos = _state_field(snap.files, "eco")
    problems = integrity.tampered(records, snap.digests, ecos)
    if snap.frozen_files is not None:
        fallback = _state_field(snap.files, "frozen")
        problems += integrity.added(records, snap.frozen_files, ecos, fallback)
    if problems:
        shown = "; ".join(problems[:5])
        more = f" (+{len(problems) - 5} more)" if len(problems) > 5 else ""
        return False, f"{shown}{more}; restore them, or ask the user to approve an ECO"
    return True, f"frozen files unchanged ({hashed} hashed)"


_REFRESH_TITLE = "S2 refresh"
_REFRESH_HEADING = f"## {_REFRESH_TITLE}"
_BRIEF_CITE = re.compile(r"(?:competitive-brief|scorecard)\.md")


def business_case_refreshed(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check (advisory) that the business case was refreshed after S2 research.

    The ``## S2 refresh`` section must cite the competitive brief or the
    scorecard (``competitive-brief.md`` or ``scorecard.md``, as a link or a
    path) and state at least one number (the weighted totals); a heading over
    a placeholder line is not a refresh.
    """
    path = snap.layout.path("business_case")
    text = snap.files.get(path)
    if text is None:
        return False, _absent(snap, path)
    section = validators.section_text(text, _REFRESH_TITLE)
    if section is None:
        return False, (
            f"business-case.md has no '{_REFRESH_HEADING}' section; refresh the numbers with the "
            "S2 competition and benchmark results"
        )
    cites = _BRIEF_CITE.search(section)
    numbers = evidence.count_numbers(section)
    if cites and numbers:
        return True, (
            f"business-case.md '{_REFRESH_HEADING}' cites {cites.group(0)} and states "
            f"{numbers} numbers"
        )
    missing = [] if cites else ["does not cite competitive-brief.md or scorecard.md"]
    missing += [] if numbers else ["states no number (give the weighted totals)"]
    return False, f"business-case.md '{_REFRESH_HEADING}' " + " and ".join(missing)


def toolchain_lock(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that the toolchain lock records Python >= 3.11 and git."""
    text = snap.files.get(LOCK_PATH)
    if text is None:
        reason = _absent(snap, LOCK_PATH)
        if LOCK_PATH in snap.unreadable:
            return False, reason
        return False, f"{reason}; run `npu-state doctor --write-lock`"
    return doctor.check_lock(text)


def mrd_differentiators(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that the MRD lists at least three differentiators."""
    path = snap.layout.path("mrd")
    if path not in snap.files:
        return False, _absent(snap, path)
    count = validators.differentiator_count(snap.files[path])
    if count >= 3:
        return True, f"{count} differentiators"
    return False, f"'## Differentiators' in {path} has {count} bullet points; need at least 3"


def scorecard_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the scorecard table and its ``## Weighted totals`` section."""
    return _validate_files(snap, ("scorecard",), validators.validate_document)


def no_placeholders(snap: Snapshot, artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the gate's Markdown artifacts for placeholders and template example rows."""
    docs = [a for a in artifacts if a.endswith(".md") and a in snap.files]
    examples = [i for p in docs for i in validators.example_row_issues(p, snap.files[p])]
    found = [i for p in docs for i in validators.placeholder_issues(p, snap.files[p])]
    if not found and not examples:
        return True, f"no placeholders or example rows in {len(docs)} documents"
    parts = [i.message for i in examples[:_SHOWN_ERRORS]]
    parts += [f"placeholder at {i.path}:{i.line}" for i in found[:_SHOWN_ERRORS]]
    hidden = len(examples) + len(found) - len(parts)
    more = f" (+{hidden} more)" if hidden else ""
    return False, "; ".join(parts) + more


def trace_report(
    files: Mapping[str, str], lay: layout.Layout = layout.LAYOUTS[1]
) -> trace.TraceReport:
    """Build the trace report from snapshot files.

    Args:
        files: Snapshot files.
        lay: The project's document layout.

    Returns:
        The trace report over the MRD, PRD, SRS and spec sheet.
    """
    sources = trace.sources_for(lay)
    docs = {s.path: files[s.path] for s in sources if s.path in files}
    return trace.build_report(trace.collect_nodes(docs, sources))


def _satellite_dangling(
    files: Mapping[str, str], defined: set[str], lay: layout.Layout
) -> tuple[str, ...]:
    """Find REQ IDs in budget, power-state and interface tables that do not exist."""
    dangling = []
    for key, kind in _REQ_SATELLITES:
        path = lay.path(key)
        rows = all_rows(find_tables(files.get(path, ""), HEADERS[kind]))
        for row in rows:
            missing = [r for r in ids.find_ids(row[-1], ("REQ",)) if r not in defined]
            dangling.extend(f"{path} -> {ref}" for ref in missing)
    return tuple(dangling)


def trace_complete(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the trace graph and that ``traceability.md`` is current."""
    report = trace_report(snap.files, snap.layout)
    defined = {node.id for node in report.nodes}
    problems = [line for line in trace.issue_lines(report) if not line.startswith("warning:")]
    dangling = _satellite_dangling(snap.files, defined, snap.layout)
    problems += [f"dangling reference: {d}" for d in dangling]
    matrix_path = snap.layout.traceability
    matrix = snap.files.get(matrix_path)
    if matrix is None:
        problems.append(f"{matrix_path} is missing; run `npu-trace matrix --write`")
    elif not trace.matrix_is_current(matrix, report):
        problems.append(f"{matrix_path} is stale; run `npu-trace matrix --write`")
    if problems:
        return False, "; ".join(problems)
    warnings = [line for line in trace.issue_lines(report) if line.startswith("warning:")]
    counts = ", ".join(f"{k} {sum(n.kind == k for n in report.nodes)}" for k in trace.KINDS)
    return True, "; ".join([f"trace complete ({counts})", *warnings])


def versioned_present(snap: Snapshot) -> tuple[str, ...]:
    """Return the versioned documents of the layout that exist in the snapshot.

    Args:
        snap: Project snapshot.

    Returns:
        Their paths in layout order (empty in layout 1).
    """
    return tuple(path for path in snap.layout.versioned_documents() if path in snap.files)


def docs_versioned(snap: Snapshot, artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the control table and revision history of the gate's present documents.

    The risk register is a versioned document from G0 on, so it is checked at
    every gate when it exists, whatever the gate's artifacts.
    """
    if snap.layout.version < 2:
        return True, "layout 1: documents carry no control table"
    versioned = set(snap.layout.versioned_documents())
    risks = snap.layout.path("risk_register")
    wanted = dict.fromkeys((*artifacts, risks))
    docs = [a for a in wanted if a in versioned and a in snap.files]
    problems = [p for path in docs for p in versioning.problems(path, snap.files[path])]
    if problems:
        more = f" (+{len(problems) - _SHOWN_ERRORS} more)" if len(problems) > _SHOWN_ERRORS else ""
        return False, "; ".join(problems[:_SHOWN_ERRORS]) + more
    return True, f"{len(docs)} documents have a control table and revision history"


_ASIL = re.compile(r"\bASIL[- ]?[A-D]\b")
_AEC_GRADE = re.compile(r"\bAEC-Q100\b[^|]*?\bGrade\s*[0-3]\b", re.IGNORECASE)


def automotive_requirements(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the automotive profile: safety requirements, an ASIL and an AEC-Q100 grade."""
    if _state_data(snap.files).get("automotive") is not True:
        return True, "automotive profile off"
    srs, spec = snap.layout.path("srs"), snap.layout.path("spec")
    for path in (srs, spec):
        if path not in snap.files:
            return False, _absent(snap, path)
    req_ids = [row[0] for row in all_rows(find_tables(snap.files[srs], HEADERS["srs"]))]
    safety = [rid for rid in req_ids if ids.is_id("REQ", rid) and rid.startswith("REQ-SAF-")]
    rows = all_rows(find_tables(snap.files[spec], HEADERS["spec"]))
    asil = [row[0] for row in rows if row[1] == "Safety" and _ASIL.search(" ".join(row))]
    grade = [row[0] for row in rows if _AEC_GRADE.search(" ".join(row))]
    problems = []
    if not safety:
        problems.append(f"{srs} has no REQ-SAF-NNN requirement")
    if not asil:
        problems.append(f"{spec} has no Safety row naming an ASIL (ASIL A-D)")
    if not grade:
        problems.append(f"{spec} has no row naming an AEC-Q100 grade (Grade 0-3)")
    if problems:
        return False, "automotive profile: " + "; ".join(problems)
    return True, (
        f"automotive profile: {len(safety)} REQ-SAF requirements; ASIL in {asil[0]}; "
        f"AEC-Q100 grade in {grade[0]}"
    )


# --------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------

_TRACE_READS = ("mrd", "prd", "srs", "spec", *(key for key, _ in _REQ_SATELLITES), "traceability")

REGISTRY: Mapping[str, CheckSpec] = MappingProxyType(
    {
        spec.id: spec
        for spec in (
            CheckSpec("artifacts_exist", artifacts_exist, scoped=True),
            CheckSpec("state_valid", state_valid, ("state",)),
            CheckSpec("toolchain_lock", toolchain_lock, ("toolchain_lock",)),
            CheckSpec("docs_versioned", docs_versioned, scoped=True),
            CheckSpec("ideas_valid", ideas_valid, ("ideation",)),
            CheckSpec("workloads_valid", workloads_valid, ("workloads",)),
            CheckSpec("mrd_valid", mrd_valid, ("mrd",)),
            CheckSpec("mrd_differentiators", mrd_differentiators, ("mrd",)),
            CheckSpec("competitors_valid", competitors_valid, _COMPETITORS),
            CheckSpec("scorecard_valid", scorecard_valid, ("scorecard",)),
            CheckSpec("prd_valid", prd_valid, ("prd",)),
            CheckSpec("srs_valid", srs_valid, ("srs",)),
            CheckSpec("spec_valid", spec_valid, _SPEC),
            CheckSpec("budget_valid", budget_valid, ("budget",)),
            CheckSpec("trace_complete", trace_complete, _TRACE_READS),
            CheckSpec("automotive_requirements", automotive_requirements, ("state", "srs", "spec")),
            CheckSpec("frozen_intact", frozen_intact, ("state",)),
            CheckSpec("no_placeholders", no_placeholders, scoped=True),
            CheckSpec(
                "business_case_refreshed",
                business_case_refreshed,
                ("business_case", "scorecard"),
                advisory=True,
            ),
        )
    }
)
