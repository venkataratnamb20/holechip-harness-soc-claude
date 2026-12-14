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
* ``mrd_differentiators``: the MRD has ``## Differentiators`` with 3+ bullets.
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
* ``no_placeholders``: no ``TBD``/``TBC``/``TODO``/``XXX`` or lone ``?`` in
  the gate's Markdown artifacts, outside code blocks and HTML comments, and no
  machine-table row with a cell containing the whole word ``example`` (a
  template sample row left in).
* ``business_case_refreshed`` (advisory): ``business-case.md`` has a
  ``## S2 refresh`` section. An advisory check never fails a gate: a miss is
  reported as a passing result whose detail starts with ``warning:``.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import MappingProxyType
from typing import Any

from npu_harness import budget, doctor, ids, integrity, layout, schema, trace, validators
from npu_harness.layout import HEADERS, LOCK_PATH, STATE_PATH, TRACEABILITY_PATH
from npu_harness.tables import all_rows, find_tables

_REQ_SATELLITES = (
    ("docs/requirements/ppa-budget.md", "budget"),
    ("docs/requirements/power-states.md", "power_state"),
    ("docs/requirements/interfaces.md", "interface"),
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
    """

    files: Mapping[str, str]
    state_schema: Mapping[str, Any]
    unreadable: Mapping[str, str] = field(default_factory=dict)
    digests: Mapping[str, str] = field(default_factory=dict)
    record_schema: Mapping[str, Any] = field(default_factory=dict)
    frozen_files: tuple[str, ...] | None = None


CheckFn = Callable[[Snapshot, tuple[str, ...]], tuple[bool, str]]


@dataclass(frozen=True)
class CheckSpec:
    """A registered gate check.

    Attributes:
        id: Check ID used in ``gates.toml``.
        func: The check function.
        reads: Fixed files the check reads; empty for scoped checks.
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
    records = sorted(project_dir.glob(".npu/gates/G*.json"))
    rels = (
        *(a.path for a in layout.ARTIFACTS),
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
    snap: Snapshot, paths: tuple[str, ...], validate: Callable[[str, str], tuple]
) -> tuple[bool, str]:
    """Validate several documents; fail on the first missing or invalid one."""
    for path in paths:
        if path not in snap.files:
            return False, _absent(snap, path)
        problems = validators.errors(validate(path, snap.files[path]))
        if problems:
            return False, summarise(path, problems)
    return True, f"{', '.join(paths)} valid"


def _table_check(*paths: str) -> CheckFn:
    """Build a check that validates the machine tables of the given files."""

    def check(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
        """Validate the machine tables of the bound documents."""
        return _validate_files(snap, paths, validators.validate_tables)

    return check


def _document_check(*paths: str) -> CheckFn:
    """Build a check that validates tables and document-level rules."""

    def check(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
        """Validate the tables and document-level rules of the bound documents."""
        return _validate_files(snap, paths, validators.validate_document)

    return check


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------

_IDEATION = "docs/business/ideation.md"
_WORKLOADS = "docs/business/workload-catalogue.md"
_MRD = "docs/business/mrd.md"
_PRD = "docs/requirements/prd.md"
_SRS = "docs/requirements/srs.md"
_COMPETITORS = ("docs/competition/competitors.md", "docs/competition/benchmarks.md")
_BUDGET = "docs/requirements/ppa-budget.md"
_SPEC = (
    "docs/requirements/target-spec-sheet.md",
    "docs/requirements/power-states.md",
    "docs/requirements/interfaces.md",
)

ideas_valid = _table_check(_IDEATION)
workloads_valid = _table_check(_WORKLOADS)
mrd_valid = _table_check(_MRD)
competitors_valid = _table_check(*_COMPETITORS)
prd_valid = _table_check(_PRD)
srs_valid = _table_check(_SRS)
spec_valid = _document_check(*_SPEC)


def budget_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the Budget table and its tree: parents, cycles, sums under margin."""
    if _BUDGET not in snap.files:
        return False, _absent(snap, _BUDGET)
    text = snap.files[_BUDGET]
    problems = validators.errors(validators.validate_tables(_BUDGET, text))
    if problems:
        return False, summarise(_BUDGET, problems)
    found = budget.violations(budget.rows_from_text(text))
    if found:
        return False, f"{len(found)} budget violations in {_BUDGET}: " + "; ".join(found)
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


_BUSINESS_CASE = "docs/business/business-case.md"
_REFRESH_HEADING = "## S2 refresh"


def business_case_refreshed(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check (advisory) that the business case was refreshed after S2 research."""
    text = snap.files.get(_BUSINESS_CASE)
    if text is None:
        return False, _absent(snap, _BUSINESS_CASE)
    lines = (line.strip() for line in text.splitlines())
    if any(line == _REFRESH_HEADING for line in lines):
        return True, f"business-case.md has a '{_REFRESH_HEADING}' section"
    return False, (
        f"business-case.md has no '{_REFRESH_HEADING}' section; refresh the numbers with the "
        "S2 competition and benchmark results"
    )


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
    path = "docs/business/mrd.md"
    if path not in snap.files:
        return False, _absent(snap, path)
    count = validators.differentiator_count(snap.files[path])
    if count >= 3:
        return True, f"{count} differentiators"
    return False, f"'## Differentiators' in {path} has {count} bullet points; need at least 3"


def scorecard_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the scorecard table and its ``## Weighted totals`` section."""
    return _validate_files(snap, ("docs/competition/scorecard.md",), validators.validate_document)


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


def trace_report(files: Mapping[str, str]) -> trace.TraceReport:
    """Build the trace report from snapshot files.

    Args:
        files: Snapshot files.

    Returns:
        The trace report over the MRD, PRD, SRS and spec sheet.
    """
    docs = {s.path: files[s.path] for s in trace.SOURCES if s.path in files}
    return trace.build_report(trace.collect_nodes(docs))


def _satellite_dangling(files: Mapping[str, str], defined: set[str]) -> tuple[str, ...]:
    """Find REQ IDs in budget, power-state and interface tables that do not exist."""
    dangling = []
    for path, kind in _REQ_SATELLITES:
        rows = all_rows(find_tables(files.get(path, ""), HEADERS[kind]))
        for row in rows:
            missing = [r for r in ids.find_ids(row[-1], ("REQ",)) if r not in defined]
            dangling.extend(f"{path} -> {ref}" for ref in missing)
    return tuple(dangling)


def trace_complete(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the trace graph and that ``traceability.md`` is current."""
    report = trace_report(snap.files)
    defined = {node.id for node in report.nodes}
    problems = [line for line in trace.issue_lines(report) if not line.startswith("warning:")]
    problems += [f"dangling reference: {d}" for d in _satellite_dangling(snap.files, defined)]
    matrix = snap.files.get(TRACEABILITY_PATH)
    if matrix is None:
        problems.append(f"{TRACEABILITY_PATH} is missing; run `npu-trace matrix --write`")
    elif not trace.matrix_is_current(matrix, report):
        problems.append(f"{TRACEABILITY_PATH} is stale; run `npu-trace matrix --write`")
    if problems:
        return False, "; ".join(problems)
    warnings = [line for line in trace.issue_lines(report) if line.startswith("warning:")]
    counts = ", ".join(f"{k} {sum(n.kind == k for n in report.nodes)}" for k in trace.KINDS)
    return True, "; ".join([f"trace complete ({counts})", *warnings])


# --------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------

_TRACE_READS = (
    *(s.path for s in trace.SOURCES),
    *(path for path, _ in _REQ_SATELLITES),
    TRACEABILITY_PATH,
)

REGISTRY: Mapping[str, CheckSpec] = MappingProxyType(
    {
        spec.id: spec
        for spec in (
            CheckSpec("artifacts_exist", artifacts_exist, scoped=True),
            CheckSpec("state_valid", state_valid, (STATE_PATH,)),
            CheckSpec("toolchain_lock", toolchain_lock, (LOCK_PATH,)),
            CheckSpec("ideas_valid", ideas_valid, (_IDEATION,)),
            CheckSpec("workloads_valid", workloads_valid, (_WORKLOADS,)),
            CheckSpec("mrd_valid", mrd_valid, (_MRD,)),
            CheckSpec("mrd_differentiators", mrd_differentiators, (_MRD,)),
            CheckSpec("competitors_valid", competitors_valid, _COMPETITORS),
            CheckSpec("scorecard_valid", scorecard_valid, ("docs/competition/scorecard.md",)),
            CheckSpec("prd_valid", prd_valid, (_PRD,)),
            CheckSpec("srs_valid", srs_valid, (_SRS,)),
            CheckSpec("spec_valid", spec_valid, _SPEC),
            CheckSpec("budget_valid", budget_valid, (_BUDGET,)),
            CheckSpec("trace_complete", trace_complete, _TRACE_READS),
            CheckSpec("frozen_intact", frozen_intact, (STATE_PATH,)),
            CheckSpec("no_placeholders", no_placeholders, scoped=True),
            CheckSpec(
                "business_case_refreshed",
                business_case_refreshed,
                (_BUSINESS_CASE, "docs/competition/scorecard.md"),
                advisory=True,
            ),
        )
    }
)
