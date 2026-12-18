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

Phase 2 (contract §6) adds the G3 checks ``sota_survey_valid``,
``selection_valid``, ``workload_analysis_valid``, ``roofline_valid``,
``design_space_valid``, ``kpis_met``, ``numerics_valid``,
``golden_model_verified``, ``golden_coverage``, ``isa_valid``, ``isa_numerics_mapped``,
``arch_spec_valid``, ``perf_runs_intact`` and ``allocation_complete``, and the G4 checks
``microarch_valid``, ``regmap_valid``, ``clocks_valid``,
``power_intent_valid``, ``block_budget_valid``, ``verification_planned``,
``dft_plan_valid`` and ``pd_plan_valid``. Tables must agree with the runs
they cite (``perf/runs/RUN-*.json``, within 1 %), and a run whose inputs
changed is stale evidence. Gate params (``kpi_margin_pct``,
``min_references``, ``min_candidates``) come from ``Snapshot.params``. KPI
margins are judged at the specified operating point (the frozen clock and MAC
count of the engine), ports are wired to named counterparts, and the
micro-architecture and register map carry dated sign-offs.

The 0.7.0 hardening adds ``accuracy_evidenced`` and ``isa_operands_complete``
(G3), ``isa_delivered`` and ``issued_after_architecture`` (G4) and
``adrs_decided`` (both), and rules inside ``numerics_valid`` (the Datapath
table), ``clocks_valid`` (resets per block and clock, asynchronous inputs,
buses, return paths), ``power_intent_valid`` (a sequence per power state),
``block_budget_valid`` (power-state roots, the pilot cell-count floor) and
``verification_planned`` (the pilot's S6 rows). For them the snapshot also
reads the golden functions' source files and the decision records.

Phase 3 (Phase 3 contract §6) adds the G5 checks ``rtl_plan_valid``,
``ip_valid``, ``lint_clean``, ``waivers_valid``, ``cdc_reviewed``,
``sdc_valid``, ``registers_implemented``, ``tile_valid``, ``synth_fits``,
``tests_pass``, ``golden_compared``, ``dft_rules_clean``, ``dft_implemented``
and ``eda_runs_intact``, defined in :mod:`npu_harness.designchecks` (which
builds on the helpers here) and registered below. For them the snapshot also
reads the EDA run records (``eda/runs/``), every target's sources and SDC
file, the Module table's files, the generated register RTL and the Tiny
Tapeout ``info.yaml`` and ``docs/info.md`` (:func:`npu_harness.rtlfiles.design_paths`).
``artifacts_exist`` skips the G5 artifacts only an open-shuttle pilot needs
(:data:`npu_harness.layout.PILOT_ONLY`) for other pilots.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import tomllib
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import MappingProxyType
from typing import Any

from npu_harness import (
    allocation,
    budget,
    citations,
    doctor,
    evidence,
    goldencov,
    ids,
    integrity,
    layout,
    perfinputs,
    perfmodel,
    rtlfiles,
    runs,
    schema,
    tiles,
    trace,
    validators,
    versioning,
)
from npu_harness.layout import HEADERS, LOCK_PATH, SELECTION_PREFIX, STAGE2_ROOT, STATE_PATH
from npu_harness.tables import (
    all_rows,
    find_tables,
    find_tables_by_prefix,
    iter_tables,
    row_records,
)

#: ``(artifact key, table kind)`` of the tables whose ``Req`` cells must resolve.
_REQ_SATELLITES = (
    ("budget", "budget"),
    ("power_states", "power_state"),
    ("interfaces", "interface"),
)
_SHOWN_ERRORS = 3
#: SRS verification methods whose ``Must`` ``REQ-PERF-`` rows a KPI, Numerics or ISA
#: row proves at G3; the other methods are covered by VP rows at G4.
MODELLED: tuple[str, ...] = ("Analysis", "Simulation")
#: The source pack's manifest (:mod:`npu_harness.sources`): the pinned sources.
SOURCE_MANIFEST = "docs/research/sources/sources.toml"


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
        params: The numeric params of the gate being run (set by
            :func:`npu_harness.gates.run_gate`).
        inputs: Current SHA-256 of every file a run record (of either store)
            or the golden vector manifest names (absent when missing or
            unreadable).
        today: The date the checks judge expiries against (``YYYY-MM-DD``,
            UTC; today by default).
        gate: The ID of the gate being run (set by
            :func:`npu_harness.gates.run_gate`; empty outside a gate run).
    """

    files: Mapping[str, str]
    state_schema: Mapping[str, Any]
    unreadable: Mapping[str, str] = field(default_factory=dict)
    digests: Mapping[str, str] = field(default_factory=dict)
    record_schema: Mapping[str, Any] = field(default_factory=dict)
    frozen_files: tuple[str, ...] | None = None
    layout: layout.Layout = layout.LAYOUTS[1]
    params: Mapping[str, float] = field(default_factory=dict)
    inputs: Mapping[str, str] = field(default_factory=dict)
    today: str = field(default_factory=lambda: dt.datetime.now(dt.UTC).date().isoformat())
    gate: str = ""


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
        decision: True when only the user can make the check pass (it judges
            a decision of theirs, such as accepting an ADR). It fails
            ``npu-gate check`` and ``record`` like any check, but the Stop
            hook's exit check does not hold a stage command on it: an agent
            must never take the decision to be allowed to stop.
    """

    id: str
    func: CheckFn
    reads: tuple[str, ...] = ()
    scoped: bool = False
    advisory: bool = False
    decision: bool = False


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


def state_data(files: Mapping[str, str]) -> dict[str, Any]:
    """Parse ``state.json`` from snapshot files.

    Args:
        files: Snapshot files.

    Returns:
        The parsed object; empty when the file is missing, not JSON or not an object.
    """
    try:
        data = json.loads(files.get(STATE_PATH, ""))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _state_field(files: Mapping[str, str], name: str) -> tuple[Any, ...]:
    """Return a list field of ``state.json`` as a tuple (empty when unusable)."""
    value = state_data(files).get(name)
    return tuple(value) if isinstance(value, list) else ()


def read_snapshot(project_dir: Path, plugin_root: Path, extra: Iterable[str] = ()) -> Snapshot:
    """Read every Phase 1 artifact, every gate record and ``extra`` paths.

    Args:
        project_dir: Project root.
        plugin_root: Plugin root holding ``schemas/``.
        extra: More project-relative paths to read, such as gate artifacts.

    Returns:
        The snapshot: readable files in ``files`` (the run records under
        ``perf/runs/`` and ``eda/runs/`` included, and the stage-3 files of
        :func:`npu_harness.rtlfiles.design_paths`), files that exist but could
        not be read in ``unreadable``, the digests of every file a gate record
        hashed in ``digests``, the files now under the frozen globs in
        ``frozen_files``, and the current digests of every file a run record
        or the vector manifest names in ``inputs``.
    """
    lay = layout.layout_for(layout.project_layout_version(project_dir))
    records = sorted(project_dir.glob(".npu/gates/G*.json"))
    rels = (
        *(a.path for a in lay.artifacts),
        *extra,
        *(path.relative_to(project_dir).as_posix() for path in records),
        *runs.record_paths(project_dir),
        SOURCE_MANIFEST,
    )
    files: dict[str, str] = {}
    unreadable: dict[str, str] = {}
    _read_into(project_dir, rels, files, unreadable)
    # The stage-3 files are named by eda/config.toml and rtl-design.md, read above.
    _read_into(project_dir, rtlfiles.design_paths(project_dir, files), files, unreadable)
    # The golden functions the Numerics table names: G3 reads their parameters.
    _read_into(project_dir, golden_sources(files, lay), files, unreadable)
    # The decision records: G3 and G4 read the status of those their documents cite.
    decisions = sorted(project_dir.glob(f"{citations.DECISIONS_DIR}/ADR-*.md"))
    _read_into(
        project_dir, (p.relative_to(project_dir).as_posix() for p in decisions), files, unreadable
    )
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
        inputs=MappingProxyType(runs.input_digests(project_dir, _input_paths(files, lay))),
    )


def _read_into(
    project_dir: Path, rels: Iterable[str], files: dict[str, str], unreadable: dict[str, str]
) -> None:
    """Read project files not read yet: text into ``files``, reasons into ``unreadable``."""
    for rel in dict.fromkeys(rels):
        if rel in files or rel in unreadable:
            continue
        text, problem = _read_text(project_dir / rel)
        if text is not None:
            files[rel] = text
        elif problem is not None:
            unreadable[rel] = problem


def _input_paths(files: Mapping[str, str], lay: layout.Layout) -> tuple[str, ...]:
    """Return the files run records and the vector manifest name (for their digests).

    EDA run inputs that are work output (:func:`rtlfiles.is_work_file`) are
    left out: no check judges them.
    """
    stored = (
        (store, record)
        for store in runs.RUN_DIRS
        for record in runs.parse_records(files, store)[0].values()
    )
    named = [
        path
        for store, record in stored
        for path in record.inputs
        if store != runs.EDA_RUN_DIR or not rtlfiles.is_work_file(path)
    ]
    try:
        manifest = tomllib.loads(files.get(lay.path("golden_manifest"), ""))
    except tomllib.TOMLDecodeError:
        manifest = {}
    vectors = manifest.get("vector")
    entries = vectors if isinstance(vectors, list) else []
    named += [str(e["file"]) for e in entries if isinstance(e, dict) and "file" in e]
    return tuple(dict.fromkeys(named))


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


def open_shuttle(files: Mapping[str, str]) -> bool:
    """Tell whether the project's pilot is an open shuttle (the default pilot).

    Args:
        files: Snapshot files holding ``.npu/state.json``.

    Returns:
        True when the state's ``pilot`` is ``open-shuttle`` or not set.
    """
    return state_data(files).get("pilot", "open-shuttle") == "open-shuttle"


def required_artifacts(artifacts: Iterable[str], files: Mapping[str, str]) -> tuple[str, ...]:
    """Return the gate artifacts this project needs.

    Args:
        artifacts: The gate's artifacts.
        files: Snapshot files holding ``.npu/state.json``.

    Returns:
        The artifacts without the tile files of :data:`layout.PILOT_ONLY`
        when the pilot is not an open shuttle.
    """
    pilot = open_shuttle(files)
    return tuple(a for a in artifacts if pilot or a not in layout.PILOT_ONLY)


def artifacts_exist(snap: Snapshot, artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that every artifact exists and is not blank (tile files: open-shuttle pilot only)."""
    artifacts = required_artifacts(artifacts, snap.files)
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
    gates = state_data(snap.files).get("gates")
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
    if state_data(snap.files).get("automotive") is not True:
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
# Phase 2 helpers (contract §4 and §6)
# --------------------------------------------------------------------------

_SHUTTLE_PILOTS = ("open-shuttle", "commercial-shuttle")
_RUN_KINDS = MappingProxyType(
    {"op": "workload", "roofline": "sweep", "design_point": "sweep", "kpi": "kpi"}
)
_S_TAG = re.compile(r"\[S\d+\]")
_EVIDENCE_TAG = re.compile(r"\[[SA]\d+\]")
_LINK = re.compile(r"https?://[^\s|<>()\[\]`\"']+")
_SOURCE_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(\[S\d+\])")
_WORD = re.compile(r"[A-Za-z]{2,}")
#: Section of sota-survey.md that maps S2 competitors not surveyed as a REF row.
_COVERAGE = "Competitor coverage"
#: Words a coverage line needs besides IDs and tags (what is known, or why a gap).
_MIN_NOTE_WORDS = 3
_NONE = re.compile(r"^\s*none(?![\w-])", re.IGNORECASE)
#: A Retention cell for an SRAM macro's own retention mode (no retention flops).
_SRAM_RETENTION = re.compile(r"^\s*sram\s*:", re.IGNORECASE)
_AREA_METRICS = ("area (pilot)", "area (production)")
_ROOTS = ("—", "–", "-", "", "n/a")
_AREA_UNITS = MappingProxyType(
    {"mm2": 1.0, "mm²": 1.0, "mm^2": 1.0, "um2": 1e-6, "µm²": 1e-6, "μm²": 1e-6, "um^2": 1e-6}
)
#: Frequency units of the target spec sheet, as factors to MHz.
_TO_MHZ = MappingProxyType({"hz": 1e-6, "khz": 1e-3, "mhz": 1.0, "ghz": 1e3})
#: A spec unit that counts MACs (``MACs``, ``MACs/cycle``, ``MAC/clock``, ``INT8 MACs``).
_MAC_UNIT = re.compile(r"\bMACs?\b", re.IGNORECASE)
_SPEC_NUMBER = re.compile(r"^SPEC-(\d+)$")
#: Spec Category of interface rows: their clocks never bind a design point.
_INTERFACE_CATEGORY = "Interfaces"
#: The S3 and block-budget metric of the production die's area.
_PRODUCTION_AREA = "area (production)"
#: An area KPI unit that states die (placed) area rather than cell area.
_DIE = re.compile(r"\bdie\b", re.IGNORECASE)
#: Relative rounding of a four-significant-digit table value (``npu-perf`` output).
_ROUNDING = 5e-4


def _rows_of(text: str, kind: str) -> tuple[Mapping[str, str], ...]:
    """Return every row of the tables of a kind as header-to-cell mappings."""
    return tuple(rec for table in find_tables(text, HEADERS[kind]) for rec in row_records(table))


def _require(snap: Snapshot, *keys: str) -> tuple[dict[str, str], str | None]:
    """Return the texts of artifacts by key, or the first one that is missing."""
    texts: dict[str, str] = {}
    for key in keys:
        path = snap.layout.path(key)
        if path not in snap.files:
            return {}, _absent(snap, path)
        texts[key] = snap.files[path]
    return texts, None


def _document_errors(snap: Snapshot, key: str) -> str | None:
    """Validate an artifact's tables and document rules; summarise the errors."""
    path = snap.layout.path(key)
    problems = validators.errors(validators.validate_document(path, snap.files[path]))
    return summarise(path, problems) if problems else None


def _verdict(problems: list[str], success: str) -> tuple[bool, str]:
    """Turn a problem list into a check result."""
    if not problems:
        return True, success
    shown = "; ".join(problems[:_SHOWN_ERRORS])
    more = f" (+{len(problems) - _SHOWN_ERRORS} more)" if len(problems) > _SHOWN_ERRORS else ""
    return False, shown + more


def _ids_in(rows: Iterable[Mapping[str, str]], column: str, kind: str) -> set[str]:
    """Collect the IDs of a kind cited in a column."""
    return {ref for row in rows for ref in ids.find_ids(row[column], (kind,))}


def _defined_blocks(snap: Snapshot) -> set[str]:
    """Return the BLK- IDs of the Block table (empty without an architecture spec)."""
    text = snap.files.get(snap.layout.path("arch_spec"), "")
    return {row["ID"] for row in _rows_of(text, "block")}


def _marked_point(snap: Snapshot, mark: str) -> str | None:
    """Return the one design point whose Selected cell is ``mark``, or None."""
    text = snap.files.get(snap.layout.path("design_space"), "")
    chosen = [row["ID"] for row in _rows_of(text, "design_point") if row["Selected"] == mark]
    return chosen[0] if len(chosen) == 1 else None


def _selected_point(snap: Snapshot) -> str | None:
    """Return the design point marked ``Selected: Yes`` (production), or None."""
    return _marked_point(snap, "Yes")


def _pilot_point(snap: Snapshot) -> str | None:
    """Return the design point marked ``Selected: Pilot`` (shuttle or FPGA pilot), or None."""
    return _marked_point(snap, "Pilot")


def _srs_rows(snap: Snapshot) -> tuple[Mapping[str, str], ...]:
    """Return the SRS rows (empty without an SRS)."""
    return _rows_of(snap.files.get(snap.layout.path("srs"), ""), "srs")


def _pilot(snap: Snapshot) -> str:
    """Return the state's pilot (``open-shuttle`` when not set)."""
    return str(state_data(snap.files).get("pilot", "open-shuttle"))


def _area_metric(snap: Snapshot) -> str:
    """Return the area metric blocks are budgeted in: ``Area (pilot)`` for a shuttle pilot."""
    return "Area (pilot)" if _pilot(snap) in _SHUTTLE_PILOTS else "Area (production)"


def _record(snap: Snapshot, rid: str) -> runs.RunRecord | None:
    """Return a parsed run record, or None."""
    return runs.parse_records(snap.files)[0].get(rid)


def _older_engine(version: str) -> bool:
    """Tell whether a builtin run's engine version is older than this plugin's engine.

    A run of an older engine lacks results the checks rely on (per-operator time,
    KPI planes, golden ``max_dim``), so it is not evidence; a version that is not a
    number is treated as older.
    """
    return not version.isdigit() or int(version) < int(perfmodel.ENGINE_VERSION)


def _run_problem(snap: Snapshot, rid: str, kind: str | None) -> str | None:
    """Explain why a cited run is not usable evidence, or return None."""
    records, problems = runs.parse_records(snap.files)
    path = runs.run_path(rid)
    if path in problems:
        return f"{rid}: {problems[path]}"
    record = records.get(rid)
    if record is None:
        return f"{rid}: {path} is missing"
    if kind is not None and record.kind != kind:
        return f"{rid} is a {record.kind} run, not a {kind} run"
    if record.engine == perfmodel.ENGINE and _older_engine(record.engine_version):
        return (
            f"{rid} was recorded by engine version {record.engine_version}; re-run with engine "
            f"version {perfmodel.ENGINE_VERSION} (`npu-perf`)"
        )
    stale = runs.stale_inputs(record, snap.inputs)
    if stale:
        return f"{rid} is stale: {', '.join(stale)} changed since the run; run npu-perf again"
    return None


def _result_rows(record: runs.RunRecord, key: str) -> list[Mapping[str, Any]]:
    """Return a list of objects from a run's results (malformed entries dropped)."""
    value = record.results.get(key)
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _numeric(value: Any) -> float | None:
    """Return a JSON number as a float, or None."""
    is_number = isinstance(value, int | float) and not isinstance(value, bool)
    return float(value) if is_number else None


def _mismatches(
    row: Mapping[str, str], found: Mapping[str, Any], pairs: tuple[tuple[str, str], ...]
) -> list[str]:
    """Compare table cells with run values (strings exactly, numbers within 1 %)."""
    problems = []
    for column, key in pairs:
        cell, value = row[column], found.get(key)
        if isinstance(value, str):
            if cell != value:
                problems.append(f"{column} '{cell}' but the run has '{value}'")
            continue
        if value is None and cell.strip() in ("—", "-", "n/a"):
            continue
        stated, expected = validators.parse_value(cell), _numeric(value)
        if stated is None or expected is None or not validators.is_close(stated, expected):
            problems.append(f"{column} '{cell}' but the run has {value}")
    return problems


def _match(record: runs.RunRecord, key: str, **wanted: str) -> Mapping[str, Any] | None:
    """Find the first result object whose fields equal ``wanted``."""
    items = _result_rows(record, key)
    return next((i for i in items if all(i.get(k) == v for k, v in wanted.items())), None)


def _agreement(
    snap: Snapshot,
    rows: tuple[Mapping[str, str], ...],
    kind: str,
    find: Callable[[runs.RunRecord, Mapping[str, str]], Mapping[str, Any] | None],
    pairs: tuple[tuple[str, str], ...],
    label: Callable[[Mapping[str, str]], str],
) -> list[str]:
    """Check table rows against the run each cites (fresh, right kind, same values)."""
    problems = []
    for row in rows:
        problem = _run_problem(snap, row["Run"], kind)
        record = _record(snap, row["Run"])
        if problem or record is None:
            problems.append(f"{label(row)}: {problem}")
            continue
        found = find(record, row)
        if found is None:
            problems.append(f"{label(row)}: {row['Run']} has no matching result")
            continue
        problems += [f"{label(row)}: {m}" for m in _mismatches(row, found, pairs)]
    return problems


# --------------------------------------------------------------------------
# G3 checks
# --------------------------------------------------------------------------


def _links(text: str) -> set[str]:
    """Return the URLs in a text, without trailing punctuation."""
    return {link.rstrip(".,;:") for link in _LINK.findall(text)}


def _source_entries(text: str) -> dict[str, str]:
    """Map each ``[S#]`` item of ``## Sources`` to its text (indented continuation lines too)."""
    entries: dict[str, str] = {}
    current: str | None = None
    for line in (validators.section_text(text, "Sources") or "").splitlines():
        found = _SOURCE_ITEM.match(line)
        if found:
            current = found.group(1)
            entries[current] = line
        elif current is not None and line[:1].isspace() and line.strip():
            entries[current] += " " + line.strip()
        else:
            current = None
    return entries


def _source_pack(snap: Snapshot) -> tuple[frozenset[str], frozenset[str]]:
    """Return the names and URLs of the pinned sources (``sources.toml``; empty when absent)."""
    try:
        data = tomllib.loads(snap.files.get(SOURCE_MANIFEST, ""))
    except tomllib.TOMLDecodeError:
        return frozenset(), frozenset()
    found = data.get("source")
    entries = [e for e in found if isinstance(e, dict)] if isinstance(found, list) else []
    names = {str(e["name"]) for e in entries if e.get("name")}
    urls = {str(e[key]) for e in entries for key in ("url", "final_url") if e.get(key)}
    return frozenset(names), frozenset(urls)


def _pinned(reference: str, names: frozenset[str], urls: frozenset[str]) -> bool:
    """Return True when a reference names a pinned source or links one of its URLs."""
    if _links(reference) & urls:
        return True
    return any(re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", reference) for name in names)


def _unpinned_references(
    snap: Snapshot,
    text: str,
    refs: tuple[Mapping[str, str], ...],
    source: str = "Source",
    label: str = "ID",
) -> list[str]:
    """Return the rows whose sources are URLs and none of them is pinned.

    Args:
        snap: Project snapshot (the source pack).
        text: The document, whose ``## Sources`` resolves ``[S#]`` tags.
        refs: Table rows.
        source: The column holding the URL or ``[S#]`` tags.
        label: The column that names the row in the result.
    """
    names, urls = _source_pack(snap)
    entries = _source_entries(text)
    unpinned = []
    for row in refs:
        cell = row[source]
        references = [cell, *(entries.get(tag, "") for tag in _S_TAG.findall(cell))]
        has_url = any(_links(reference) for reference in references)
        if has_url and not any(_pinned(reference, names, urls) for reference in references):
            unpinned.append(row[label])
    return unpinned


def _note_words(line: str) -> int:
    """Count the words of a line once its IDs, tags and table pipes are removed."""
    bare = line
    for found in ids.find_ids(line):
        bare = bare.replace(found, " ")
    return len(_WORD.findall(_EVIDENCE_TAG.sub(" ", bare)))


def _coverage_problems(
    text: str, refs: tuple[Mapping[str, str], ...], comps: list[str]
) -> list[str]:
    """Check that every S2 competitor is cited in a REF row or noted under the coverage section."""
    in_refs = {
        found for row in refs for cell in row.values() for found in ids.find_ids(cell, ("COMP",))
    }
    noted: set[str] = set()
    bare: set[str] = set()
    for line in (validators.section_text(text, _COVERAGE) or "").splitlines():
        cited = ids.find_ids(line, ("COMP",))
        (noted if _note_words(line) >= _MIN_NOTE_WORDS else bare).update(cited)
    covered = in_refs | noted
    problems = []
    unnoted = [comp for comp in comps if comp not in covered and comp in bare]
    if unnoted:
        problems.append(
            f"S2 competitors listed under '## {_COVERAGE}' without a note on their architecture "
            f"or why they are a gap: {', '.join(unnoted)}"
        )
    absent = [comp for comp in comps if comp not in covered and comp not in bare]
    if absent:
        problems.append(
            "S2 competitors not covered (cite each in a REF row, or list it under "
            f"'## {_COVERAGE}' with what is known of its architecture or why it is a gap): "
            + ", ".join(absent)
        )
    return problems


def sota_survey_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the survey: sourced references, years, technique refs, sources, S2 competitors.

    Every ``COMP-`` of the S2 Competitor table must be cited in a REF row or
    under ``## Competitor coverage`` with a note. A REF row whose sources are
    only URLs that the source pack does not pin is a warning in the detail.
    """
    texts, missing = _require(snap, "sota_survey")
    if missing:
        return False, missing
    errors = _document_errors(snap, "sota_survey")
    if errors:
        return False, errors
    text = texts["sota_survey"]
    refs, techniques = _rows_of(text, "reference"), _rows_of(text, "technique")
    comps = list(
        dict.fromkeys(
            row["ID"]
            for row in _rows_of(snap.files.get(snap.layout.path("competitors"), ""), "competitor")
        )
    )
    problems = _coverage_problems(text, refs, comps)
    minimum = int(snap.params.get("min_references", 0))
    if len(refs) < minimum:
        problems.append(f"{len(refs)} reference architectures; survey at least {minimum}")
    from npu_harness.state import as_of_for_data  # S4's own as-of date, else the project's

    as_of = str(as_of_for_data(state_data(snap.files), "S4") or "")
    if as_of[:4].isdigit():
        later = [row["ID"] for row in refs if int(row["Year"]) > int(as_of[:4])]
        if later:
            problems.append(f"references dated after as_of {as_of}: {', '.join(later)}")
    dangling = sorted(_ids_in(techniques, "Refs", "REF") - {row["ID"] for row in refs})
    if dangling:
        problems.append(f"techniques cite undefined references: {', '.join(dangling)}")
    listed = set(_S_TAG.findall(validators.section_text(text, "Sources") or ""))
    unlisted = sorted(set(_S_TAG.findall(text)) - listed, key=lambda tag: int(tag[2:-1]))
    if unlisted:
        problems.append(f"source tags not listed under '## Sources': {', '.join(unlisted)}")
    flows = {row["Dataflow"] for row in refs}
    unpinned = _unpinned_references(snap, text, refs)
    warning = (
        f"; warning: REF rows resting only on unpinned URLs: {', '.join(unpinned)} "
        "(`npu-source check` does not cover them; pin each with `npu-source fetch` or "
        "`npu-source add <file> --url <url>`)"
        if unpinned
        else ""
    )
    return _verdict(
        problems,
        f"{len(refs)} references ({len(flows)} dataflows), {len(techniques)} techniques, "
        f"{len(comps)} S2 competitors covered, every source listed{warning}",
    )


def selection_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the selection: scored candidates from the survey, tied to the design space."""
    texts, missing = _require(snap, "arch_selection", "sota_survey", "design_space", "srs")
    if missing:
        return False, missing
    errors = _document_errors(snap, "arch_selection")
    if errors:
        return False, errors
    text = texts["arch_selection"]
    candidates = _rows_of(text, "candidate")
    problems = []
    minimum = int(snap.params.get("min_candidates", 0))
    if len(candidates) < minimum:
        problems.append(f"{len(candidates)} candidates; compare at least {minimum}")
    matrix = tuple(
        rec for table in find_tables_by_prefix(text, SELECTION_PREFIX) for rec in row_records(table)
    )
    known = {
        "REQ": {row["ID"] for row in _srs_rows(snap)},
        "REF": {row["ID"] for row in _rows_of(texts["sota_survey"], "reference")},
        "TECH": {row["ID"] for row in _rows_of(texts["sota_survey"], "technique")},
        "DP": {row["ID"] for row in _rows_of(texts["design_space"], "design_point")},
    }
    cited = (
        ("REQ", _ids_in(matrix, "Req", "REQ")),
        ("REF", _ids_in(candidates, "Based on", "REF")),
        ("TECH", _ids_in(candidates, "Techniques", "TECH")),
        ("DP", _ids_in(candidates, "Design points", "DP")),
    )
    for kind, found in cited:
        unknown = sorted(found - known[kind])
        if unknown:
            problems.append(f"undefined {kind}- IDs: {', '.join(unknown)}")
    chosen = next(row for row in candidates if row["Decision"] == "Selected")
    point = _selected_point(snap)
    # Without a selected point design_space_valid fails; selection_matrix.py skips it too.
    if point is not None and point not in ids.find_ids(chosen["Design points"], ("DP",)):
        problems.append(
            f"the selected candidate {chosen['ID']} does not include the selected design point "
            f"{point}"
        )
    at = f" at {point}" if point else ""
    return _verdict(problems, f"{len(candidates)} candidates scored; {chosen['ID']} selected{at}")


def _decoders(snap: Snapshot) -> tuple[str, ...]:
    """Return the decoder workloads of ``perf/model.toml`` (none when it does not parse)."""
    try:
        data = tomllib.loads(snap.files.get(snap.layout.path("perf_model"), ""))
    except tomllib.TOMLDecodeError:
        return ()
    found = data.get("workload")
    entries = found if isinstance(found, list) else []
    return tuple(
        str(item.get("id"))
        for item in entries
        if isinstance(item, dict) and item.get("kind") == "decoder"
    )


def _not_modelled(text: str) -> set[str]:
    """Return the workloads the ``## Not modelled`` section explains.

    Each line names its workload first ("- WL-03: reused from WL-02"); IDs later
    in the reason are not exempted.
    """
    section = validators.section_text(text, "Not modelled") or ""
    firsts = (ids.find_ids(line, ("WL",)) for line in section.splitlines())
    return {found[0] for found in firsts if found}


def workload_analysis_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the operator table against its run, the catalogue and both decoder phases."""
    texts, missing = _require(snap, "workload_analysis", "workloads")
    if missing:
        return False, missing
    errors = _document_errors(snap, "workload_analysis")
    if errors:
        return False, errors
    text = texts["workload_analysis"]
    rows = _rows_of(text, "op")
    problems = _agreement(
        snap,
        rows,
        "workload",
        lambda record, row: _match(
            record, "rows", workload=row["Workload"], phase=row["Phase"], operator=row["Operator"]
        ),
        (("GOP", "gop"), ("MB", "mb"), ("Intensity", "intensity")),
        lambda row: f"{row['Workload']} {row['Phase']} {row['Operator']}",
    )
    catalogue = [row["ID"] for row in _rows_of(texts["workloads"], "workload")]
    covered = {row["Workload"] for row in rows}
    skipped = _not_modelled(text)
    uncovered = [wl for wl in catalogue if wl not in covered and wl not in skipped]
    if uncovered:
        problems.append(
            f"workloads without rows or a '## Not modelled' reason: {', '.join(uncovered)}"
        )
    phases: dict[str, set[str]] = {}
    for row in rows:
        phases.setdefault(row["Workload"], set()).add(row["Phase"])
    decoders = {wl for wl, found in phases.items() if found & {"prefill", "decode"}}
    decoders |= {wl for wl in _decoders(snap) if wl not in skipped}
    both = {"prefill", "decode"}
    one_phase = sorted(wl for wl in decoders if not both <= phases.get(wl, set()))
    if one_phase:
        problems.append(f"decoder workloads need prefill and decode rows: {', '.join(one_phase)}")
    return _verdict(
        problems, f"{len(rows)} operator rows agree with their runs; {len(covered)} workloads"
    )


def _point_utilization(record: runs.RunRecord | None, point: str) -> float | None:
    """Return a sweep run's utilisation at a point: its own when recorded, else the run's."""
    if record is None:
        return None
    found = _match(record, "points", id=point)
    own = _numeric(found.get("utilization")) if found else None
    return own if own is not None else _numeric(record.results.get("utilization"))


def _bound_problems(snap: Snapshot, rows: tuple[Mapping[str, str], ...]) -> list[str]:
    """Check each Bound against the point's utilisation: memory when I x BW < Peak x util."""
    problems = []
    for row in rows:
        util = _point_utilization(_record(snap, row["Run"]), row["Point"])
        intensity, bandwidth, peak = (
            validators.parse_value(row[c]) for c in ("Intensity", "DRAM GB/s", "Peak GOPS")
        )
        if util is None or intensity is None or bandwidth is None or peak is None:
            continue
        roof, ceiling = intensity * bandwidth, peak * util
        if validators.is_close(roof, ceiling):
            continue
        expected = "memory" if roof < ceiling else "compute"
        if row["Bound"] != expected:
            problems.append(
                f"{row['Point']} {row['Workload']} {row['Phase']}: Bound must be {expected} "
                f"(Intensity x DRAM {roof:.4g} vs Peak x utilisation {ceiling:.4g})"
            )
    return problems


def roofline_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the roofline table against the design space and its sweep run."""
    texts, missing = _require(snap, "roofline", "design_space")
    if missing:
        return False, missing
    errors = _document_errors(snap, "roofline")
    if errors:
        return False, errors
    rows = _rows_of(texts["roofline"], "roofline")
    points = {row["ID"] for row in _rows_of(texts["design_space"], "design_point")}
    problems = [
        f"{row['Point']} is not a design point in design-space.md"
        for row in rows
        if row["Point"] not in points
    ]
    problems += _agreement(
        snap,
        rows,
        "sweep",
        lambda record, row: _match(
            record, "roofline", point=row["Point"], workload=row["Workload"], phase=row["Phase"]
        ),
        (
            ("Peak GOPS", "peak_gops"),
            ("DRAM GB/s", "dram_gbps"),
            ("Intensity", "intensity"),
            ("Attainable GOPS", "attainable_gops"),
            ("Bound", "bound"),
        ),
        lambda row: f"{row['Point']} {row['Workload']} {row['Phase']}",
    )
    problems += _bound_problems(snap, rows)
    return _verdict(problems, f"{len(rows)} roofline rows agree with their runs")


def _infeasible(snap: Snapshot, row: Mapping[str, str], role: str) -> list[str]:
    """Report a selected or pilot design point its cited sweep run marks infeasible."""
    record = _record(snap, row["Run"])
    point = _match(record, "points", id=row["ID"]) if record else None
    if point is not None and point.get("feasible") is not True:
        return [f"the {role} point {row['ID']} is not feasible in {row['Run']}"]
    return []


def design_space_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the design points against their sweep runs; the selected and pilot ones feasible."""
    texts, missing = _require(snap, "design_space")
    if missing:
        return False, missing
    errors = _document_errors(snap, "design_space")
    if errors:
        return False, errors
    rows = _rows_of(texts["design_space"], "design_point")
    problems = _agreement(
        snap,
        rows,
        "sweep",
        lambda record, row: _match(record, "points", id=row["ID"]),
        (
            ("Dataflow", "dataflow"),
            ("MACs", "macs"),
            ("Clock (MHz)", "clock_mhz"),
            ("SRAM (KB)", "sram_kb"),
            ("DRAM (GB/s)", "dram_gbps"),
            ("Precision", "precision"),
            ("Peak (TOPS)", "peak_tops"),
            ("Area (mm2)", "area_mm2"),
            ("Power (W)", "power_w"),
        ),
        lambda row: row["ID"],
    )
    chosen = next(row for row in rows if row["Selected"] == "Yes")
    problems += _infeasible(snap, chosen, "selected")
    pilot = next((row for row in rows if row["Selected"] == "Pilot"), None)
    problems += _infeasible(snap, pilot, "pilot") if pilot else []
    shown = f"; pilot {pilot['ID']}" if pilot else ""
    return _verdict(
        problems, f"{len(rows)} design points agree with their runs; {chosen['ID']} selected{shown}"
    )


def _kpi_points(snap: Snapshot, rows: tuple[Mapping[str, str], ...]) -> tuple[list[str], bool]:
    """Check that every cited kpi run models the selected or the pilot point.

    Returns:
        The problems, and whether some row's run models the pilot point.
    """
    point, pilot = _selected_point(snap), _pilot_point(snap)
    allowed = {found for found in (point, pilot) if found is not None}
    problems: list[str] = []
    at_pilot = False
    for rid in dict.fromkeys(row["Run"] for row in rows):
        record = _record(snap, rid)
        if record is None or record.kind != "kpi":
            continue
        modelled = record.results.get("point")
        at_pilot = at_pilot or (pilot is not None and modelled == pilot)
        if modelled not in allowed:
            also = f" or the pilot point {pilot}" if pilot else ""
            problems.append(f"{rid} models {modelled}, not the selected point {point}{also}")
    return problems, at_pilot


def _frozen_value(row: Mapping[str, str]) -> float | None:
    """Return the value a spec row freezes: its Typ, else its Max, else its Min (or None)."""
    values = (validators.parse_value(row[column]) for column in ("Typ", "Max", "Min"))
    return next((value for value in values if value is not None), None)


def _spec_mhz(row: Mapping[str, str]) -> float | None:
    """Return the frequency a spec row freezes in MHz, or None (not a frequency or no value)."""
    factor, frozen = _TO_MHZ.get(row["Unit"].strip().lower()), _frozen_value(row)
    return None if factor is None or frozen is None else frozen * factor


def _knob_problem(point: Mapping[str, str], row: Mapping[str, str]) -> list[str]:
    """Report a design point whose clock or MAC count exceeds a frozen spec row.

    The spec row (from :func:`_binding_rows`) bounds the clock when its unit is
    a frequency, else the MAC count (``MACs``, ``MACs/cycle``, ``INT8 MACs``).
    A value within the four-significant-digit rounding of the tables passes.
    """
    frequency = row["Unit"].strip().lower() in _TO_MHZ
    knob, column, shown = (
        ("is clocked at {:g} MHz", "Clock (MHz)", "{:g} MHz")
        if frequency
        else ("has {:g} MACs", "MACs", "{:g}")
    )
    limit = _spec_mhz(row) if frequency else _frozen_value(row)
    stated = validators.parse_value(point[column])
    if limit is None or stated is None or stated <= limit * (1 + _ROUNDING):
        return []
    return [
        f"{point['ID']} {knob.format(stated)}, above the frozen {row['ID']} "
        f"({row['Parameter']}, {shown.format(limit)}): judge the KPIs at the specified "
        f"operating point, or raise {row['ID']} by ECO"
    ]


def _is_interface_clock(row: Mapping[str, str]) -> bool:
    """Tell whether a spec row describes an interface (its Category, or only IF requirements)."""
    reqs = ids.find_ids(row["Req"], ("REQ",))
    only_if = bool(reqs) and all(ref.startswith("REQ-IF-") for ref in reqs)
    return row["Category"] == _INTERFACE_CATEGORY or only_if


def _engine_blocks(snap: Snapshot) -> tuple[set[str], set[str]]:
    """Return the ISA table's blocks and its compute blocks.

    A compute block executes a data-transforming command: an ISA row whose
    Numerics cell names an op (not ``—``).
    """
    rows = _rows_of(snap.files.get(snap.layout.path("isa"), ""), "isa")
    compute = [row for row in rows if numerics_ops(row["Numerics"], ())]
    return _ids_in(rows, "Block", "BLK"), _ids_in(compute, "Block", "BLK")


def _binding_rows(
    rows: Iterable[Mapping[str, str]], served: set[str], computed: set[str]
) -> list[Mapping[str, str]]:
    """Choose the spec rows that bind one design point (contract §4.1 operating point).

    Args:
        rows: The spec rows of the point's range (production or pilot).
        served: Requirements allocated to a block of the ISA table.
        computed: Requirements allocated to a compute block.

    Returns:
        Every MAC-count row citing a served requirement, and the engine clock:
        of the frequency rows citing a served requirement that are not
        interface rows, the fastest one citing a computed requirement, else
        the fastest one.
    """
    cited = [(row, set(ids.find_ids(row["Req"], ("REQ",)))) for row in rows]
    macs = [row for row, reqs in cited if served & reqs and _MAC_UNIT.search(row["Unit"])]
    clocks = [
        (row, reqs)
        for row, reqs in cited
        if served & reqs and _spec_mhz(row) is not None and not _is_interface_clock(row)
    ]
    engine = [row for row, reqs in clocks if computed & reqs] or [row for row, _ in clocks]
    fastest = max(engine, key=lambda row: _spec_mhz(row) or 0.0, default=None)
    return [*macs, fastest] if fastest is not None else macs


def _operating_point_problems(snap: Snapshot) -> list[str]:
    """Check the selected and pilot points against the clock and MAC count the spec freezes.

    The design points model the engine whose commands the ISA table lists.
    Production rows (SPEC-001 to SPEC-499) bind the ``Yes`` point, pilot rows
    (SPEC-501 to SPEC-999) the ``Pilot`` point, when their Req cell cites a
    requirement allocated to a block of the ISA table (Block, Memory or ISA
    rows): every MAC-count row, and one frequency row, the engine clock
    (:func:`_binding_rows`). Interface clocks (Category ``Interfaces``, or only
    ``REQ-IF-`` requirements) never bind, and a slower clock of the engine's
    blocks (a reference or always-on clock) is not the engine's.
    """
    blocks, compute = _engine_blocks(snap)
    report = allocation.build(snap.files, snap.layout)
    served = {row.req for row in report.rows if blocks & set(row.blocks)}
    computed = {row.req for row in report.rows if compute & set(row.blocks)}
    spec = _rows_of(snap.files.get(snap.layout.path("spec"), ""), "spec")
    points = _rows_of(snap.files.get(snap.layout.path("design_space"), ""), "design_point")
    problems: list[str] = []
    for mark, low, high in (("Yes", 1, 499), ("Pilot", 501, 999)):
        point = next((p for p in points if p["Selected"] == mark), None)
        ranged = [
            row
            for row in spec
            if (number := _SPEC_NUMBER.match(row["ID"])) is not None
            and low <= int(number.group(1)) <= high
        ]
        bound = _binding_rows(ranged, served, computed) if point is not None else []
        problems += [p for row in bound for p in _knob_problem(point, row)]
    return problems


def _cell_area_problems(snap: Snapshot, rows: tuple[Mapping[str, str], ...]) -> list[str]:
    """Report area KPIs that compare cell area with the die-area requirement.

    The die-area requirements are those of the S3 ``Area (production)`` root.
    The engine's ``area_mm2`` is cell area unless the point's constants include
    placement; such a KPI says so with the word ``die`` in its Unit.
    """
    roots = budget.rows_from_text(snap.files.get(snap.layout.path("budget"), ""))
    die = {
        ref
        for row in roots
        if row.metric.lower() == _PRODUCTION_AREA and row.parent.strip() in _ROOTS
        for ref in ids.find_ids(row.req, ("REQ",))
    }
    problems = []
    for row in rows:
        cited = [ref for ref in ids.find_ids(row["Req"], ("REQ",)) if ref in die]
        if cited and allocation.kpi_area(row["Unit"]) == "AREA" and not _DIE.search(row["Unit"]):
            problems.append(
                f"{row['ID']} {row['KPI']}: compares a cell-area model (Unit '{row['Unit']}') "
                f"with the die-area requirement {', '.join(cited)} of the S3 'Area (production)'"
                f" root; write the unit '{row['Unit']} die' when the area constants include "
                "placement, or leave the requirement to the production die fit (pd-plan.md)"
            )
    return problems


def _omitted_rows(snap: Snapshot, rows: tuple[Mapping[str, str], ...]) -> list[str]:
    """Report rows of a cited kpi run that the KPI table leaves out (matched by ID).

    A KPI table may cite several kpi runs; each must be shown whole, so a row
    below the margin cannot be dropped from the table.
    """
    shown = {row["ID"] for row in rows}
    problems = []
    for rid in dict.fromkeys(row["Run"] for row in rows):
        record = _record(snap, rid)
        if record is None or record.kind != "kpi":
            continue
        left_out = [
            str(r.get("id")) for r in _result_rows(record, "rows") if r.get("id") not in shown
        ]
        if left_out:
            problems.append(f"{rid} has rows the KPI table leaves out: {', '.join(left_out)}")
    return problems


def kpis_met(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the KPIs: runs at the selected or pilot point, Pass with margin, coverage.

    Coverage: every ``Must`` ``REQ-PERF-`` verified by ``Analysis`` or
    ``Simulation`` is cited by a KPI, Numerics or ISA row. ``Test``,
    ``Inspection`` and ``Demonstration`` requirements are covered by VP rows
    at G4 (``verification_planned``), so they need no contrived KPI.
    """
    texts, missing = _require(snap, "performance_model", "design_space", "srs")
    if missing:
        return False, missing
    errors = _document_errors(snap, "performance_model")
    if errors:
        return False, errors
    rows = _rows_of(texts["performance_model"], "kpi")
    problems = _agreement(
        snap,
        rows,
        "kpi",
        lambda record, row: _match(record, "rows", id=row["ID"]),
        (("Model", "model"), ("Verdict", "verdict")),
        lambda row: row["ID"],
    )
    found, at_pilot = _kpi_points(snap, rows)
    problems += found + _omitted_rows(snap, rows) + _operating_point_problems(snap)
    problems += _cell_area_problems(snap, rows)
    floor = float(snap.params.get("kpi_margin_pct", 0.0))
    exact = [row["ID"] for row in rows if validators.is_exact_target(row["Target"])]
    for row in rows:
        margin = validators.parse_value(row["Margin (%)"])
        needed = 0.0 if row["ID"] in exact else floor
        if row["Verdict"] != "Pass" or margin is None or margin < needed:
            rule = "an exact target" if row["ID"] in exact else f"and >= {floor:g} %"
            problems.append(
                f"{row['ID']} {row['KPI']}: {row['Verdict']} with margin "
                f"{row['Margin (%)']} % (needs Pass {rule})"
            )
    # A KPI covers a performance requirement only when it measures performance.
    measuring = [row for row in rows if allocation.kpi_area(row["Unit"]) == "PERF"]
    carriers = (measuring, _rows_of(snap.files.get(snap.layout.path("numerics"), ""), "numerics"))
    carriers += (_rows_of(snap.files.get(snap.layout.path("isa"), ""), "isa"),)
    cited = {ref for found_rows in carriers for ref in _ids_in(found_rows, "Req", "REQ")}
    uncovered = [
        row["ID"]
        for row in _srs_rows(snap)
        if row["Priority"] == "Must"
        and row["ID"].startswith("REQ-PERF-")
        and row["Verification"] in MODELLED
        and row["ID"] not in cited
    ]
    if uncovered:
        problems.append(
            "Must performance requirements verified by Analysis or Simulation without a KPI, "
            "Numerics or ISA row: " + ", ".join(uncovered)
        )
    analysis = snap.files.get(snap.layout.path("workload_analysis"), "")
    both = {"prefill", "decode"}
    if both <= {row["Phase"] for row in _rows_of(analysis, "op")}:
        absent = sorted(both - {row["Phase"] for row in rows})
        if absent:
            problems.append(f"no KPI row for the {' and '.join(absent)} phase")
    where = _selected_point(snap)
    where = f"{where} and the pilot {_pilot_point(snap)}" if at_pilot else where
    note = f" ({len(exact)} exact)" if exact else ""
    return _verdict(problems, f"{len(rows)} KPIs pass at {where} with margin >= {floor:g} %{note}")


def _golden_run(snap: Snapshot) -> tuple[runs.RunRecord | None, str]:
    """Return the one golden run golden-model.md cites, or the reason there is none.

    Runs named in the control table or the revision history are history, not
    citations (:func:`citations.without_records`).
    """
    text = snap.files.get(snap.layout.path("golden_model"), "")
    cited = ids.find_ids(citations.without_records(text), ("RUN",))
    records = runs.parse_records(snap.files)[0]
    golden = [rid for rid in cited if rid in records and records[rid].kind == "golden"]
    if len(golden) != 1:
        return None, (
            f"golden-model.md must cite exactly one golden run (cites {', '.join(cited) or 'none'};"
            f" {len(golden)} golden); run `npu-perf golden`"
        )
    return records[golden[0]], ""


def numerics_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the numerics table against the golden run's measured errors."""
    texts, missing = _require(snap, "numerics", "golden_model")
    if missing:
        return False, missing
    errors = _document_errors(snap, "numerics")
    if errors:
        return False, errors
    record, problem = _golden_run(snap)
    if record is None:
        return False, problem
    functions = {item.get("function"): item for item in _result_rows(record, "functions")}
    rows = _rows_of(texts["numerics"], "numerics")
    problems = []
    for row in rows:
        found = functions.get(row["Golden"])
        if found is None:
            problems.append(f"{row['Op']}: {row['Golden']} is not in golden run {record.id}")
            continue
        measured = _numeric(found.get("max_error"))
        bound = validators.parse_value(row["Max error"])
        if found.get("metric") != row["Metric"]:
            problems.append(
                f"{row['Op']}: metric {row['Metric']} but the run measured {found.get('metric')}"
            )
        elif measured is None or bound is None or measured > bound * (1 + 1e-9) + 1e-12:
            problems.append(
                f"{row['Op']}: measured error {found.get('max_error')} exceeds {row['Max error']}"
            )
    unstated, stated = _datapath_problems(snap, texts["numerics"], rows)
    return _verdict(
        problems + unstated,
        f"{len(rows)} numerics rows within their golden-model bounds ({record.id}); {stated} "
        "accumulating ops state their bias, zero point, clamp and rounding",
    )


def _datapath_problems(
    snap: Snapshot, text: str, rows: tuple[Mapping[str, str], ...]
) -> tuple[list[str], int]:
    """Check the Datapath table of numerics.md against the Numerics table.

    Every Numerics row with an accumulator (Accumulator not ``—``) has a row
    in the Datapath table saying what the op does besides multiply and add:
    its bias, its zero points or input offsets, its clamp and its rounding. A
    Bias, Zero point or Clamp cell names the parameters of the row's golden
    function that carry it, names the Numerics op that applies it
    (``in <Op>:``, an op with a Datapath row of its own), or says ``none:``
    with the reason, so a layer cannot lack a bias or a zero point silently.

    Returns:
        The problems and the number of accumulating ops.
    """
    golden = {op_key(row["Op"]): row["Golden"] for row in rows}
    wanted = [row["Op"] for row in rows if row["Accumulator"].strip() not in _ROOTS]
    stated = _rows_of(text, "datapath")
    known = {op_key(row["Op"]) for row in stated}
    problems = [
        f"Datapath row '{row['Op']}' is not an Op of the Numerics table"
        for row in stated
        if op_key(row["Op"]) not in golden
    ]
    silent = [op for op in wanted if op_key(op) not in known]
    if silent:
        problems.append(
            "accumulating ops with no row in the Datapath table (Op, Bias, Zero point, Clamp, "
            f"Rounding; 'none: <reason>' where the op has none): {', '.join(silent)}"
        )
    for row in (r for r in stated if op_key(r["Op"]) in golden):
        function = golden[op_key(row["Op"])]
        source = snap.files.get(goldencov.source_path(function) or "")
        found = goldencov.parameters(source, function.rsplit(".", 1)[-1]) if source else None
        for column in validators.DATAPATH_TERMS:
            kind, names = validators.parse_datapath(row[column]) or ("none", ())
            if kind == "in" and op_key(names[0]) not in known:
                problems.append(
                    f"{row['Op']}: {column} is applied 'in {names[0]}', but {names[0]} has no row "
                    "in the Datapath table"
                )
            absent = [n for n in names if kind == "names" and found is not None and n not in found]
            if absent:
                problems.append(
                    f"{row['Op']}: {column} names {', '.join(absent)}, but "
                    f"{absent[0]} is not a parameter of {function} "
                    f"({', '.join(found or ())})"
                )
    return problems, len(wanted)


_MANIFEST_KEYS = ("op", "function", "file", "sha256", "count", "max_error", "bound", "metric")


def _manifest_problems(snap: Snapshot, text: str) -> list[str]:
    """Check the vector manifest: fields, file hashes and measured errors."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return [f"{snap.layout.path('golden_manifest')} is not valid TOML: {exc}"]
    entries = data.get("vector")
    if not isinstance(entries, list) or not entries:
        return [f"{snap.layout.path('golden_manifest')} has no [[vector]] entries"]
    problems = []
    for index, entry in enumerate(entries, start=1):
        absent = [key for key in _MANIFEST_KEYS if not isinstance(entry, dict) or key not in entry]
        if absent:
            problems.append(f"vector {index}: missing {', '.join(absent)}")
            continue
        name = entry["function"]
        if snap.inputs.get(str(entry["file"])) != entry["sha256"]:
            problems.append(f"{name}: {entry['file']} is missing or its SHA-256 differs")
        error, bound = _numeric(entry["max_error"]), _numeric(entry["bound"])
        if error is None or bound is None or error > bound:
            problems.append(
                f"{name}: max_error {entry['max_error']} exceeds bound {entry['bound']}"
            )
        if entry["metric"] not in layout.ERROR_METRICS:
            problems.append(f"{name}: metric '{entry['metric']}' is not one of abs, rel, lsb, ulp")
        summed, tolerance = _numeric(entry.get("sum_error")), _numeric(entry.get("sum_tolerance"))
        if summed is not None and tolerance is not None and summed > tolerance:
            problems.append(
                f"{name}: row-sum error {entry['sum_error']} exceeds tolerance "
                f"{entry['sum_tolerance']}"
            )
    return problems


def golden_model_verified(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the golden run (cited once, ok, fresh) and the vector manifest."""
    texts, missing = _require(snap, "golden_model", "golden_manifest")
    if missing:
        return False, missing
    record, problem = _golden_run(snap)
    if record is None:
        return False, problem
    problems = [p for p in (_run_problem(snap, record.id, "golden"),) if p]
    if not record.ok:
        problems.append(f"golden run {record.id} failed: {record.results.get('tests')}")
    problems += _manifest_problems(snap, texts["golden_manifest"])
    count = len(_result_rows(record, "functions"))
    return _verdict(
        problems, f"golden run {record.id} passed and is fresh; {count} functions with vectors"
    )


def _production_dims(text: str) -> tuple[dict[str, int] | None, str]:
    """Read the production dimension of each operator class from ``perf/model.toml``.

    Returns:
        The dimensions (:func:`goldencov.production_dims`), or None and the reason
        the workload file cannot be read.
    """
    try:
        model = perfinputs.parse_model(tomllib.loads(text))
    except tomllib.TOMLDecodeError as exc:
        return None, f"perf/model.toml is not valid TOML: {exc}"
    except perfinputs.InputError as exc:
        return None, f"perf/model.toml is invalid: {'; '.join(exc.problems[:_SHOWN_ERRORS])}"
    return goldencov.production_dims(model), ""


def golden_coverage(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that the golden vectors reach the production sizes and check row sums.

    The golden run golden-model.md cites records each function's ``max_dim``;
    every operator class with functions must reach the production dimension
    the workloads of ``perf/model.toml`` imply (:func:`goldencov.size_gaps`),
    and every probability output must carry a row-sum check
    (:func:`goldencov.missing_row_sums`). New classes and dimensions come from
    :mod:`npu_harness.goldencov` unchanged.
    """
    texts, missing = _require(snap, "golden_model", "perf_model")
    if missing:
        return False, missing
    record, problem = _golden_run(snap)
    if record is None:
        return False, problem
    dims, unreadable = _production_dims(texts["perf_model"])
    if dims is None:
        return False, unreadable
    functions = _result_rows(record, "functions")
    problems = [
        f"{gap.op_class}: the golden vectors reach {gap.reached}, but perf/model.toml needs a "
        f"{goldencov.DIMENSIONS.get(gap.op_class, 'dimension')} of {gap.required} "
        f"({', '.join(gap.functions)})"
        for gap in goldencov.size_gaps(functions, dims)
    ]
    # A convolution's vectors reach its stated reduction (Cin x kh x kw); a list
    # length cannot stand in for it, because weight layouts differ per project.
    unreduced = [
        str(f.get("function", ""))
        for f in functions
        if "conv" in dims
        and goldencov.op_class(str(f.get("op", "")), str(f.get("function", ""))) == "conv"
        and not isinstance(f.get("reduction"), int)
    ]
    if unreduced:
        problems.append(
            "convolutions without a stated reduction (Cin x kh x kw in the manifest), so their "
            f"vectors' reach is unknown: {', '.join(unreduced)}"
        )
    unsummed = goldencov.missing_row_sums(functions)
    if unsummed:
        problems.append(
            "probability outputs without a row-sum check (sum_error and sum_tolerance in the "
            f"manifest): {', '.join(unsummed)}"
        )
    sizes = ", ".join(f"{name} {dims[name]}" for name in sorted(dims)) or "none stated"
    probabilities = sum(
        goldencov.is_probability(str(f.get("op", "")), str(f.get("function", "")))
        for f in functions
    )
    noun = "output checks its" if probabilities == 1 else "outputs check their"
    return _verdict(
        problems,
        f"golden run {record.id} reaches the production sizes of perf/model.toml ({sizes}); "
        f"{probabilities} probability {noun} row sums",
    )


def isa_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the ISA table and that every instruction names a defined block."""
    texts, missing = _require(snap, "isa", "arch_spec")
    if missing:
        return False, missing
    errors = _document_errors(snap, "isa")
    if errors:
        return False, errors
    rows = _rows_of(texts["isa"], "isa")
    blocks = _defined_blocks(snap)
    problems = [
        f"{row['Mnemonic']}: {row['Block']} is not in the Block table"
        for row in rows
        if row["Block"] not in blocks
    ]
    used = len(_ids_in(rows, "Block", "BLK"))
    return _verdict(problems, f"{len(rows)} instructions on {used} blocks")


def op_key(name: str) -> str:
    """Normalise a Numerics op name for matching: case and spacing aside.

    Args:
        name: An op name, for example ``GEMM (W4A8,group 32)``.

    Returns:
        The lower-cased name with single spaces and ``, `` after every comma.
    """
    return re.sub(r"\s*,\s*", ", ", " ".join(name.split()).casefold())


def numerics_ops(cell: str, known: Iterable[str]) -> tuple[str, ...]:
    """Split an ISA Numerics cell into Numerics-table ops.

    A Numerics op's name may hold a comma (``GEMM (W4A8, group 32)``), so the
    cell is read in this order, comparing names case and spacing aside
    (:func:`op_key`): the whole cell as one op; else each ``;``-separated
    part as one op; else the part's comma-separated pieces, taking at each
    piece the longest run of consecutive pieces that is an op, and a piece no
    run matches as an op name of its own (reported as unknown).

    Args:
        cell: The cell: ``—`` (a control, DMA or synchronisation command), one
            Numerics ``Op``, or several separated by ``;`` or ``,``.
        known: The Numerics table's ops.

    Returns:
        The ops the cell names, spelt as the Numerics table spells them (an
        unknown name as written); empty for ``—`` or ``n/a``.
    """
    names = {op_key(op): op for op in known}
    text = cell.strip()
    if op_key(text) in names:
        return (names[op_key(text)],)
    found: list[str] = []
    for part in text.split(";"):
        pieces = [piece.strip() for piece in part.split(",")]
        start = 0
        while start < len(pieces):
            for end in range(len(pieces), start, -1):
                key = op_key(", ".join(pieces[start:end]))
                if key in names:
                    found.append(names[key])
                    start = end
                    break
            else:
                found.append(pieces[start])
                start += 1
    return tuple(op for op in found if op not in ("", "—", "–", "-", "n/a"))


def isa_numerics_mapped(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that every data-transforming instruction computes a measured Numerics op.

    Every ISA row whose Numerics cell names ops (not ``—``) must name rows of
    the Numerics table, and each such row's Golden function must appear in the
    golden run golden-model.md cites, so no opcode transforms data without a
    golden-model function.
    """
    texts, missing = _require(snap, "isa", "numerics", "golden_model")
    if missing:
        return False, missing
    errors = _document_errors(snap, "isa") or _document_errors(snap, "numerics")
    if errors:
        return False, errors
    record, problem = _golden_run(snap)
    if record is None:
        return False, problem
    measured = {item.get("function") for item in _result_rows(record, "functions")}
    golden = {row["Op"]: row["Golden"] for row in _rows_of(texts["numerics"], "numerics")}
    rows = _rows_of(texts["isa"], "isa")
    problems = []
    mapped = 0
    for row in rows:
        ops = numerics_ops(row["Numerics"], golden)
        mapped += bool(ops)
        for op in ops:
            if op not in golden:
                problems.append(f"{row['Mnemonic']}: no Numerics row '{op}'")
            elif golden[op] not in measured:
                problems.append(
                    f"{row['Mnemonic']}: Numerics row '{op}' names {golden[op]}, which "
                    f"{record.id} does not measure"
                )
    return _verdict(
        problems,
        f"{mapped} data-transforming instructions map to Numerics rows measured in {record.id}; "
        f"{len(rows) - mapped} control, DMA or synchronisation",
    )


#: Section of isa.md that names the golden parameters no operand carries, with the reason.
_NOT_CARRIED = "Operands not carried"
#: A line of that section: ``- MNEMONIC: parameter[, parameter] and why``.
_NOT_CARRIED_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+`?([A-Z][A-Z0-9_.]*)`?\s*:(.*)$")


def golden_sources(files: Mapping[str, str], lay: layout.Layout) -> tuple[str, ...]:
    """Return the golden-model modules the Numerics table's Golden cells name.

    Args:
        files: Snapshot files holding numerics.md.
        lay: The project's layout.

    Returns:
        Project-relative paths (``model/npu_golden/conv.py``), each once.
    """
    rows = _rows_of(files.get(lay.path("numerics"), ""), "numerics")
    paths = (goldencov.source_path(row["Golden"]) for row in rows)
    return tuple(dict.fromkeys(path for path in paths if path))


def _excused(text: str, names: set[str]) -> dict[str, list[str]]:
    """Read ``## Operands not carried``: per mnemonic, its lines that hold a reason.

    A line counts when, besides the parameter names it lists, it has at least
    :data:`_MIN_NOTE_WORDS` words saying why no operand carries them.
    """
    excused: dict[str, list[str]] = {}
    for line in (validators.section_text(text, _NOT_CARRIED) or "").splitlines():
        found = _NOT_CARRIED_ITEM.match(line)
        if not found:
            continue
        reason = [word for word in _WORD.findall(found.group(2)) if word.casefold() not in names]
        if len(reason) >= _MIN_NOTE_WORDS:
            excused.setdefault(found.group(1), []).append(found.group(2))
    return excused


def isa_operands_complete(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that every instruction carries what its golden functions read.

    For each ISA row whose Numerics cell names ops, every parameter of each
    op's Golden function (read from the golden package's source, never run)
    is named in the row's Operands cell (:func:`goldencov.carries`), or the
    row's mnemonic lists it under ``## Operands not carried`` of isa.md with
    the reason (fixed in hardware, produced inside the command, a test-only
    reference). So a stride, a bias table, a zero point or a clamp that the
    golden function needs cannot be missing from the command that runs it.
    """
    texts, missing = _require(snap, "isa", "numerics")
    if missing:
        return False, missing
    errors = _document_errors(snap, "isa") or _document_errors(snap, "numerics")
    if errors:
        return False, errors
    golden = {row["Op"]: row["Golden"] for row in _rows_of(texts["numerics"], "numerics")}
    signatures: dict[str, tuple[str, ...] | None] = {}
    problems = []
    for function in dict.fromkeys(golden.values()):
        path = goldencov.source_path(function) or ""
        if path not in snap.files:
            problems.append(f"{function}: {_absent(snap, path)}")
            continue
        signatures[function] = goldencov.parameters(snap.files[path], function.rsplit(".", 1)[-1])
        if signatures[function] is None:
            problems.append(f"{function} is not a function defined in {path}")
    # The words of every parameter name: they name operands, they are no reason.
    words = (name.casefold().split("_") for found in signatures.values() for name in found or ())
    excused = _excused(texts["isa"], {word for parts in words for word in parts})
    judged = spared = 0
    for row in _rows_of(texts["isa"], "isa"):
        ops = [op for op in numerics_ops(row["Numerics"], golden) if op in golden]
        judged += bool(ops)
        for function in dict.fromkeys(golden[op] for op in ops):
            lines = excused.get(row["Mnemonic"], [])
            absent = []
            for name in signatures.get(function) or ():
                if goldencov.carries(row["Operands"], name):
                    continue
                if any(goldencov.carries(line, name) for line in lines):
                    spared += 1
                else:
                    absent.append(name)
            if absent:
                problems.append(
                    f"{row['Mnemonic']}: the operands do not carry {', '.join(absent)} of "
                    f"{function} (name each in the Operands cell, or list it under "
                    f"'## {_NOT_CARRIED}' as '- {row['Mnemonic']}: <parameter> <why>')"
                )
    noun = "parameter" if spared == 1 else "parameters"
    return _verdict(
        problems,
        f"{judged} data-transforming instructions carry every parameter of their golden "
        f"functions; {spared} {noun} not carried, each with a reason",
    )


#: Section of numerics.md that names the workloads without an accuracy target.
_NO_ACCURACY = "No accuracy target"
#: Accuracy-table kinds that show a result: ``proxy`` rows are context only.
_PROOF_KINDS = ("measured", "cited")
#: Run kinds a ``measured`` accuracy result may cite: an evaluation recorded
#: with ``npu-perf import``, or the golden run.
_EVALUATION_RUNS = ("import", "golden")


def _first_ids(section: str, kind: str) -> tuple[set[str], set[str]]:
    """Read a section whose lines each name one ID first, then say why.

    Returns:
        ``(reasoned, bare)``: the IDs whose line holds a reason of at least
        :data:`_MIN_NOTE_WORDS` words, and the IDs whose line does not. IDs
        later in a line belong to its reason and are not listed.
    """
    reasoned: set[str] = set()
    bare: set[str] = set()
    for line in section.splitlines():
        found = ids.find_ids(line, (kind,))
        if found:
            (reasoned if _note_words(line) >= _MIN_NOTE_WORDS else bare).add(found[0])
    return reasoned, bare


def _evidence_problem(snap: Snapshot, row: Mapping[str, str], listed: set[str]) -> str | None:
    """Explain why an Accuracy row's evidence cannot be opened, or return None."""
    where = f"{row['Workload']} ({row['Kind']})"
    if row["Kind"] == "measured":
        rid = ids.find_ids(row["Evidence"], ("RUN",))[0]
        problem = _run_problem(snap, rid, None)
        record = _record(snap, rid)
        if problem is None and record is not None and record.kind not in _EVALUATION_RUNS:
            problem = (
                f"{rid} is a {record.kind} run; a measured result cites an "
                f"{' or '.join(_EVALUATION_RUNS)} run"
            )
        return f"{where}: {problem}" if problem else None
    unlisted = sorted(set(_S_TAG.findall(row["Evidence"])) - listed)
    if unlisted:
        return f"{where}: {', '.join(unlisted)} not listed under '## Sources' of numerics.md"
    return None


def _unproven(rows: list[Mapping[str, str]]) -> str | None:
    """Explain why a workload's Accuracy rows show no result that meets its target."""
    proof = [row for row in rows if row["Kind"] in _PROOF_KINDS]
    if not proof:
        return (
            "no measured or cited result (a proxy result is for another scheme and proves nothing)"
        )
    misses = []
    for row in proof:
        margin = validators.kpi_margin(row["Target"], validators.parse_value(row["Result"]) or 0.0)
        if margin is not None and margin >= 0:
            return None
        misses.append(f"{row['Result']} misses {row['Target']}")
    return "; ".join(misses)


def accuracy_evidenced(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that the quantised accuracy of every workload is shown, not asserted.

    The Accuracy table of numerics.md holds, per workload, the result of the
    chosen quantisation scheme: ``measured`` by an evaluation run or ``cited``
    from a published result for the same scheme. Every workload of the
    catalogue has such a row whose Result meets its Target, or is named under
    ``## No accuracy target`` with the reason. A ``proxy`` row (another scheme,
    model or precision) is context and never satisfies the check. A Fallback
    names a Numerics op or an ISA command that exists. Cited sources that the
    source pack does not pin are a warning.
    """
    texts, missing = _require(snap, "numerics", "workloads", "isa", "srs")
    if missing:
        return False, missing
    errors = _document_errors(snap, "numerics")
    if errors:
        return False, errors
    text = texts["numerics"]
    rows = _rows_of(text, "accuracy")
    catalogue = [row["ID"] for row in _rows_of(texts["workloads"], "workload")]
    reasoned, bare = _first_ids(validators.section_text(text, _NO_ACCURACY) or "", "WL")
    by_workload: dict[str, list[Mapping[str, str]]] = {}
    for row in rows:
        by_workload.setdefault(row["Workload"], []).append(row)
    problems = []
    unknown = sorted(set(by_workload) - set(catalogue))
    if unknown:
        problems.append(f"Accuracy rows not in the workload catalogue: {', '.join(unknown)}")
    silent = [wl for wl in catalogue if wl not in by_workload and wl not in reasoned]
    unreasoned = [wl for wl in silent if wl in bare]
    if unreasoned:
        problems.append(
            f"workloads listed under '## {_NO_ACCURACY}' without a reason: {', '.join(unreasoned)}"
        )
    absent = [wl for wl in silent if wl not in bare]
    if absent:
        problems.append(
            "workloads with neither a row of the Accuracy table (a measured or cited result of "
            f"the chosen scheme) nor a reason under '## {_NO_ACCURACY}': {', '.join(absent)}"
        )
    problems += [
        f"{wl}: {reason}" for wl, found in by_workload.items() if (reason := _unproven(found))
    ]
    listed = set(_source_entries(text))
    problems += [p for row in rows if (p := _evidence_problem(snap, row, listed))]
    paths = {op_key(row["Op"]) for row in _rows_of(text, "numerics")}
    paths |= {op_key(row["Mnemonic"]) for row in _rows_of(texts["isa"], "isa")}
    problems += [
        f"{row['Workload']}: Fallback '{row['Fallback']}' is neither a Numerics Op nor an ISA "
        "Mnemonic (write none when no higher-precision path exists)"
        for row in rows
        if op_key(row["Fallback"]) not in (*paths, "none")
    ]
    dangling = sorted(_ids_in(rows, "Req", "REQ") - {row["ID"] for row in _srs_rows(snap)})
    if dangling:
        problems.append(f"requirements not in the SRS: {', '.join(dangling)}")
    cited = tuple(row for row in rows if row["Kind"] == "cited")
    unpinned = list(dict.fromkeys(_unpinned_references(snap, text, cited, "Evidence", "Workload")))
    warning = (
        f"; warning: cited results resting only on unpinned URLs: {', '.join(unpinned)} "
        "(pin each with `npu-source fetch` so the reviewer can open it)"
        if unpinned
        else ""
    )
    shown = len([wl for wl in catalogue if wl in by_workload])
    return _verdict(
        problems,
        f"accuracy shown for {shown} of {len(catalogue)} workloads by a measured or cited "
        f"result that meets its target; {len(reasoned - set(by_workload))} with a stated "
        f"reason{warning}",
    )


def _stage2_documents(snap: Snapshot) -> tuple[str, ...]:
    """Return the stage-2 documents present in the snapshot."""
    return tuple(
        p for p in snap.layout.documents() if p.startswith(STAGE2_ROOT) and p in snap.files
    )


def _states_of(cell: str) -> tuple[str, ...]:
    """Return the power-state names of a States cell (none for ``—`` or ``n/a``)."""
    return tuple(s for s in ids.split_refs(cell) if s not in ("—", "–", "-", "n/a"))


def arch_spec_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the architecture spec: its tables, the selected point, every BLK- defined.

    Every power state a Partition row names must be a state of the S3
    power-state table. A block a revision-history row names (merged or
    removed since) need not exist.
    """
    texts, missing = _require(snap, "arch_spec", "design_space", "power_states")
    if missing:
        return False, missing
    errors = _document_errors(snap, "arch_spec")
    if errors:
        return False, errors
    states = _names(texts["power_states"], "power_state", "State")
    problems = [
        f"Partition '{row['Function']}': {state} is not a state of the S3 power-state table"
        for row in _rows_of(texts["arch_spec"], "partition")
        for state in _states_of(row["States"])
        if state not in states
    ]
    point = _selected_point(snap)
    if point is None or point not in ids.find_ids(texts["arch_spec"], ("DP",)):
        problems.append(
            f"architecture-spec.md must name the selected design point ({point or 'none selected'})"
        )
    blocks = _defined_blocks(snap)
    for path in _stage2_documents(snap):
        # The control table and the revision history are history, not references.
        tables = iter_tables(citations.without_records(snap.files[path]))
        cells = (cell for table in tables for row in table.rows for cell in row)
        unknown = sorted({ref for cell in cells for ref in ids.find_ids(cell, ("BLK",))} - blocks)
        if unknown:
            problems.append(f"{path} cites undefined blocks: {', '.join(unknown)}")
    return _verdict(problems, f"{len(blocks)} blocks defined; selected point {point} named")


def perf_runs_intact(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check every run cited in a stage-2 document: present, right kind, not stale.

    The rows of the control table and the revision history are history: they
    may name runs that were deleted or went stale, and are not citations.
    """
    needed: dict[str, str | None] = {}
    for path in _stage2_documents(snap):
        text = snap.files[path]
        for kind, run_kind in _RUN_KINDS.items():
            for row in _rows_of(text, kind):
                if runs.is_run_id(row["Run"]):
                    needed[row["Run"]] = run_kind
        for rid in ids.find_ids(citations.without_records(text), ("RUN",)):
            needed.setdefault(rid, None)
    problems = [p for rid, kind in needed.items() if (p := _run_problem(snap, rid, kind))]
    return _verdict(problems, f"{len(needed)} cited runs present and fresh")


def allocation_complete(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the allocation report: Must requirements carried, ``allocation.md`` current.

    Verification-plan coverage is ``verification_planned``'s job at G4, so a
    verification plan drafted before G3 is recorded never fails this check.
    """
    _, missing = _require(snap, "srs")
    if missing:
        return False, missing
    report = allocation.build(snap.files, snap.layout)
    problems = list(allocation.allocation_problems(report))
    path = snap.layout.allocation
    written = snap.files.get(path)
    if written is None:
        problems.append(f"{path} is missing; run `npu-trace allocation --write`")
    elif not allocation.is_current(written, report):
        problems.append(f"{path} is stale; run `npu-trace allocation --write`")
    others = report.unallocated_other
    warning = f"; warning: not yet carried: {', '.join(others)}" if others else ""
    return _verdict(problems, f"{len(report.rows)} requirements allocated; {path} current{warning}")


_ADR_STATUS = re.compile(r"^\s*(?:[-*+]\s+)?\**Status\**\s*:\s*(.*)$", re.IGNORECASE | re.MULTILINE)
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


def adr_status(text: str) -> str | None:
    """Read the status of a decision record.

    Args:
        text: The text of ``docs/decisions/ADR-NNNN-*.md``.

    Returns:
        The value of its first ``- Status:`` line without HTML comments and
        emphasis marks (``Accepted``, ``Proposed``, ``Superseded by ADR-0009``),
        or None when the record has no such line.
    """
    found = _ADR_STATUS.search(_HTML_COMMENT.sub("", text))
    return found.group(1).replace("*", "").strip() if found else None


def decision_records(files: Mapping[str, str]) -> dict[str, str]:
    """Map each ``ADR-NNNN`` to the path of its record among the snapshot files."""
    prefix = citations.DECISIONS_DIR + "/"
    records = {}
    for path in files:
        if path.startswith(prefix):
            records.update(dict.fromkeys(citations.adr_ids([path[len(prefix) :]]), path))
    return records


def adrs_decided(snap: Snapshot, artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that every decision the gate's documents rely on is accepted.

    Every ``ADR-NNNN`` cited in a Markdown artifact of the gate (outside its
    control table and revision history) has a record under ``docs/decisions/``
    whose Status is ``Accepted``. A ``Proposed`` record is a proposal the user
    has not agreed to, so the documents that rest on it cannot be frozen; a
    superseded or deprecated one is no longer the decision. Only the user
    accepts a decision, so the Stop hook does not hold a stage on this check
    (:attr:`CheckSpec.decision`).
    """
    cited: dict[str, None] = {}
    for path in (a for a in artifacts if a.endswith(".md") and a in snap.files):
        cited.update(
            dict.fromkeys(ids.find_ids(citations.without_records(snap.files[path]), ("ADR",)))
        )
    records = decision_records(snap.files)
    problems = []
    for adr in cited:
        if adr not in records:
            problems.append(f"{adr} has no file under {citations.DECISIONS_DIR}/")
            continue
        status = adr_status(snap.files[records[adr]])
        if status is None:
            problems.append(f"{adr}: {records[adr]} has no '- Status:' line")
        elif not status.casefold().startswith("accepted"):
            problems.append(
                f"{adr} is {status}: the gate's documents rest on it, so the user accepts it "
                "(Status: Accepted, the user among the Deciders) or the documents stop citing it"
            )
    accepted = ", all Accepted" if cited else ""
    return _verdict(
        problems, f"{len(cited)} decision records cited by the gate's documents{accepted}"
    )


#: Gate statuses that close a gate.
_CLOSED = ("passed", "waived")


def issued_after_architecture(snap: Snapshot, artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that the S5 documents were issued after G3 was decided.

    S5 builds on the architecture G3 freezes, so micro-architecture documents
    written while G3 is open are a pre-draft: every fix G3 asks for reaches
    into them. Each versioned document among the gate's artifacts carries a
    control-table Date on or after the day G3 was passed or waived; while G3
    is open the check fails.
    """
    gate = state_data(snap.files).get("gates", {}).get("G3", {})
    decided = str(gate.get("decided_at") or "")[:10]
    if gate.get("status") not in _CLOSED or not decided:
        return False, (
            "G3 is open: S5 documents written now are a pre-draft; pass G3, then re-issue each "
            "one (a new version dated on or after the G3 decision)"
        )
    versioned = set(snap.layout.versioned_documents())
    dated = {}
    for path in (a for a in artifacts if a in versioned and a in snap.files):
        control = versioning.control(snap.files[path])
        if control is not None and validators.is_iso_date(control.date):
            dated[path] = control.date
    early = [f"{path} ({date})" for path, date in dated.items() if date < decided]
    problems = (
        [
            f"issued before G3 was decided on {decided}: {', '.join(early)}; re-issue each with "
            "the changes G3 asked for (a new version and revision row)"
        ]
        if early
        else []
    )
    return _verdict(
        problems, f"{len(dated)} S5 documents issued on or after the G3 decision of {decided}"
    )


# --------------------------------------------------------------------------
# G4 checks
# --------------------------------------------------------------------------


def _names(text: str, kind: str, column: str) -> set[str]:
    """Return the values of one column of a table kind."""
    return {row[column] for row in _rows_of(text, kind)}


PortKey = tuple[str, str]


@dataclass(frozen=True)
class Wiring:
    """The ports of the Port table and their counterparts (contract §4.2 Peer column).

    Attributes:
        ports: ``(block, port)`` to its Port-table row.
        peers: ``(block, port)`` to the counterparts its Peer cell names
            (empty for ``external`` or an unreadable cell).
    """

    ports: Mapping[PortKey, Mapping[str, str]]
    peers: Mapping[PortKey, tuple[PortKey, ...]]

    def width(self, key: PortKey) -> float:
        """Return a port's width (0 when it is not a number)."""
        return validators.parse_value(self.ports[key]["Width"]) or 0.0

    def concatenates(self, key: PortKey) -> bool:
        """Tell whether a port with several counterparts is as wide as their sum."""
        found = [q for q in self.peers[key] if q in self.ports]
        return len(found) > 1 and sum(self.width(q) for q in found) == self.width(key)

    def connections(self) -> tuple[tuple[PortKey, PortKey], ...]:
        """Return each pair of ports that one of them names as its counterpart, once."""
        pairs: dict[frozenset[PortKey], tuple[PortKey, PortKey]] = {}
        for key, found in self.peers.items():
            for other in (q for q in found if q in self.ports):
                pairs.setdefault(frozenset((key, other)), (key, other))
        return tuple(pairs.values())


def wiring(microarch: str) -> Wiring:
    """Read the Port table of a micro-architecture spec.

    Args:
        microarch: The text of microarch-spec.md.

    Returns:
        The ports and their counterparts.
    """
    rows = _rows_of(microarch, "port")
    ports = {(row["Block"], row["Port"]): row for row in rows}
    peers = {key: validators.parse_peers(row["Peer"]) or () for key, row in ports.items()}
    return Wiring(MappingProxyType(ports), MappingProxyType(peers))


def _label(key: PortKey) -> str:
    """Name a port ``BLK-<block>.<port>``."""
    return f"{key[0]}.{key[1]}"


def _port_problems(wires: Wiring) -> list[str]:
    """Check the counterparts: present, naming the port back, compatible width and direction.

    An ``out`` port drives ``in`` ports and an ``inout`` port meets ``inout``
    ports. Two connected ports are as wide as each other, or one of them has
    several counterparts whose widths sum to its own (a concatenation).
    """
    problems = []
    for key, found in wires.peers.items():
        for other in found:
            if other not in wires.ports:
                problems.append(
                    f"{_label(key)}: counterpart {_label(other)} is not in the Port table"
                )
            elif key not in wires.peers[other]:
                problems.append(
                    f"{_label(key)}: {_label(other)} does not name {_label(key)} as its Peer"
                )
    for key, other in wires.connections():
        mine, theirs = wires.ports[key]["Direction"], wires.ports[other]["Direction"]
        if {mine, theirs} not in ({"in", "out"}, {"inout"}):
            problems.append(
                f"{_label(key)} ({mine}) cannot connect to {_label(other)} ({theirs}): "
                "out drives in, inout meets inout"
            )
        same = wires.width(key) == wires.width(other)
        if not (same or wires.concatenates(key) or wires.concatenates(other)):
            problems.append(
                f"{_label(key)} is {wires.width(key):g} bits wide but {_label(other)} is "
                f"{wires.width(other):g} bits"
            )
    return problems


def _signoff_problems(snap: Snapshot, key: str) -> list[str]:
    """Report the roles that have not signed off a document (its Sign-off table)."""
    path = snap.layout.path(key)
    signed = {
        (row["Role"], scope.strip())
        for row in _rows_of(snap.files.get(path, ""), "signoff")
        for scope in row["Scope"].split(",")
    }
    missing = [f"{role} ({scope})" for role, scope in SIGNOFFS[key] if (role, scope) not in signed]
    if not missing:
        return []
    return [f"{path} has no dated sign-off by {', '.join(missing)} in a Sign-off table"]


def microarch_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check sub-blocks and ports: every block has both; clocks and domains exist."""
    keys = ("microarch_spec", "arch_spec", "clock_reset", "power_intent")
    texts, missing = _require(snap, *keys)
    if missing:
        return False, missing
    errors = _document_errors(snap, "microarch_spec")
    if errors:
        return False, errors
    subs = _rows_of(texts["microarch_spec"], "subblock")
    ports = _rows_of(texts["microarch_spec"], "port")
    clocks = _names(texts["clock_reset"], "clock", "Clock")
    domains = {row["Domain"] for _, rows in domain_tables(texts["power_intent"]) for row in rows}
    blocks = _defined_blocks(snap)
    problems = [f"{b} has no sub-block row" for b in sorted(blocks - {r["Block"] for r in subs})]
    problems += [f"{b} has no port" for b in sorted(blocks - {r["Block"] for r in ports})]
    for row in subs:
        where = f"{row['Block']} {row['Sub-block']}"
        if row["Clock"] not in clocks:
            problems.append(f"{where}: clock {row['Clock']} is not in the Clock table")
        if row["Power domain"] not in domains:
            problems.append(
                f"{where}: domain {row['Power domain']} is not in the Power-domain table"
            )
    problems += [
        f"{row['Block']}.{row['Port']}: clock {row['Clock']} is not in the Clock table"
        for row in ports
        if row["Clock"] not in clocks and row["Clock"] != "async"
    ]
    unknown = sorted(({r["Block"] for r in subs} | {r["Block"] for r in ports}) - blocks)
    if unknown:
        problems.append(f"undefined blocks: {', '.join(unknown)}")
    wires = wiring(texts["microarch_spec"])
    problems += _port_problems(wires) + _signoff_problems(snap, "microarch_spec")
    return _verdict(
        problems,
        f"{len(blocks)} blocks with {len(subs)} sub-blocks and {len(ports)} ports "
        f"({len(wires.connections())} connections); signed off",
    )


def regmap_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the register map and that every register belongs to a defined block."""
    texts, missing = _require(snap, "register_map", "arch_spec")
    if missing:
        return False, missing
    errors = _document_errors(snap, "register_map")
    if errors:
        return False, errors
    rows = _rows_of(texts["register_map"], "register")
    unknown = sorted({row["Block"] for row in rows} - _defined_blocks(snap))
    problems = [f"registers of undefined blocks: {', '.join(unknown)}"] if unknown else []
    problems += _signoff_problems(snap, "register_map")
    return _verdict(problems, f"{len(rows)} registers, aligned and non-overlapping; signed off")


def _crossing_gaps(microarch: str, crossings: tuple[Mapping[str, str], ...]) -> list[str]:
    """List ports clocked by a clock their block does not run on, without a CDC row."""
    own: dict[str, set[str]] = {}
    for row in _rows_of(microarch, "subblock"):
        own.setdefault(row["Block"], set()).add(row["Clock"])
    gaps = []
    for port in _rows_of(microarch, "port"):
        mine = own.get(port["Block"], set())
        clock = port["Clock"]
        if clock == "async" or clock in mine or not mine:
            continue
        covered = any(
            c["Block"] == port["Block"]
            and clock in (c["From clock"], c["To clock"])
            and bool({c["From clock"], c["To clock"]} & mine)
            for c in crossings
        )
        if not covered:
            gaps.append(
                f"{port['Block']}.{port['Port']} on {clock} crosses from "
                f"{', '.join(sorted(mine))} without a CDC row"
            )
    return gaps


def _connection_crossings(wires: Wiring, crossings: tuple[Mapping[str, str], ...]) -> list[str]:
    """List connected ports in two blocks on different clocks without a CDC row.

    The CDC row runs from the driving (``out``) port's clock to the receiving
    port's clock, in either block; between two ``inout`` ports either
    direction counts. An ``async`` port is synchronised by its receiver's
    own rule.
    """
    gaps = []
    for key, other in wires.connections():
        if wires.ports[key]["Direction"] == "in":
            key, other = other, key
        driver, receiver = wires.ports[key], wires.ports[other]
        clocks = (driver["Clock"], receiver["Clock"])
        if "async" in clocks or clocks[0] == clocks[1]:
            continue
        either = driver["Direction"] == "inout"
        covered = any(
            c["Block"] in (key[0], other[0])
            and (
                (c["From clock"], c["To clock"]) == clocks
                or (either and c["From clock"] == clocks[1] and c["To clock"] == clocks[0])
            )
            for c in crossings
        )
        if not covered:
            verb = "meets" if either else "drives"
            gaps.append(
                f"{_label(key)} on {clocks[0]} {verb} {_label(other)} on {clocks[1]} without a "
                f"CDC row from {clocks[0]} to {clocks[1]} in {key[0]} or {other[0]}"
            )
    return gaps


#: Synchronisers that move one bit; a bus on them can be sampled half-changed.
_SINGLE_BIT = ("2-flop", "pulse")
#: A bit range in a CDC Signal cell: ``state[1:0]``.
_BIT_RANGE = re.compile(r"\[(\d+):(\d+)\]")
#: Port protocols of pins that are not logic inputs: no synchroniser row.
_NOT_LOGIC = ("analog", "clock", "reset", "power", "supply")
#: Memory-mapped buses: the response (read data) returns against the request.
_BUSES = ("axi", "ahb", "apb", "obi", "tl-ul", "tlul", "wishbone")


def _first_word(cell: str) -> str:
    """Return the first word of a cell, lower-cased (empty for a blank cell)."""
    return (cell.split() or [""])[0].casefold()


def _reset_gaps(microarch: str, intent: str, resets: tuple[Mapping[str, str], ...]) -> list[str]:
    """Check the Reset table against the sub-blocks' clocks and power domains.

    Every block has a reset synchronised to each clock its sub-blocks run on
    (a ``por`` row has no clock: it is the source of those resets). A reset
    whose sub-blocks sit in a switchable power domain serves that domain
    alone: the domain is held in reset while it is off and isolated, which
    must not reset the logic that stays on.
    """
    subs = _rows_of(microarch, "subblock")
    covered = {
        (block, row["Clock"])
        for row in resets
        if row["Kind"] != "por"
        for block in ids.find_ids(row["Blocks"], ("BLK",))
    }
    wanted = dict.fromkeys((row["Block"], row["Clock"]) for row in subs)
    problems = [
        f"{block} has sub-blocks on {clock} but no reset synchronised to {clock} in the Reset "
        "table (a por row is only the source)"
        for block, clock in wanted
        if (block, clock) not in covered
    ]
    switchable = {
        row["Domain"]
        for _, rows in domain_tables(intent)
        for row in rows
        if row["Switchable"] == "Yes"
    }
    for row in (r for r in resets if r["Kind"] != "por"):
        blocks = set(ids.find_ids(row["Blocks"], ("BLK",)))
        domains = sorted(
            {
                sub["Power domain"]
                for sub in subs
                if sub["Block"] in blocks and sub["Clock"] == row["Clock"]
            }
        )
        gated = [domain for domain in domains if domain in switchable]
        if gated and len(domains) > 1:
            problems.append(
                f"reset {row['Reset']} serves the switchable domain {gated[0]} and also "
                f"{', '.join(d for d in domains if d != gated[0])}: a domain that powers down "
                "needs its own reset, held while it is off without resetting the others"
            )
    return problems


def _async_gaps(wires: Wiring, crossings: tuple[Mapping[str, str], ...]) -> list[str]:
    """List asynchronous inputs without a synchroniser row that names them."""
    gaps = []
    for (block, port), row in wires.ports.items():
        if row["Clock"] != layout.ASYNC_CLOCK or row["Direction"] == "out":
            continue
        if _first_word(row["Protocol"]) in _NOT_LOGIC:
            continue
        named = any(
            c["Block"] == block
            and c["From clock"] == layout.ASYNC_CLOCK
            and goldencov.carries(c["Signal"], port)
            for c in crossings
        )
        if not named:
            gaps.append(
                f"{block}.{port} is an asynchronous input without a CDC row (From clock async, "
                f"Signal naming {port}, Block {block}); a pin that is no logic input says so in "
                f"its Protocol ({', '.join(_NOT_LOGIC)})"
            )
    return gaps


def _bus_problems(wires: Wiring, crossings: tuple[Mapping[str, str], ...]) -> list[str]:
    """Check the CDC rows of multi-bit signals and of memory-mapped buses.

    A CDC row on a single-bit synchroniser (:data:`_SINGLE_BIT`) may not carry
    a bit range wider than one bit, nor name a port of its block that is wider
    than one bit. Two connected ports wider than one bit on different clocks
    need a covering row on a structure that keeps the bus whole. A
    memory-mapped bus (:data:`_BUSES`) across clocks needs a row for its
    return path too.
    """
    problems = []
    for row in (c for c in crossings if c["Synchronizer"] in _SINGLE_BIT):
        ranges = [m.group(0) for m in _BIT_RANGE.finditer(row["Signal"]) if m[1] != m[2]]
        wide = [
            f"{port} ({wires.width((block, port)):g} bits)"
            for block, port in wires.ports
            if block == row["Block"]
            and wires.width((block, port)) > 1
            and goldencov.carries(row["Signal"], port)
        ]
        if ranges or wide:
            problems.append(
                f"CDC '{row['Signal']}' in {row['Block']} carries more than one bit "
                f"({', '.join(ranges + wide)}) through a {row['Synchronizer']} synchroniser: use "
                "handshake, async-fifo or gray, or other with the reason"
            )
    for key, other in wires.connections():
        if wires.ports[key]["Direction"] == "in":
            key, other = other, key
        driver, receiver = wires.ports[key], wires.ports[other]
        clocks = (driver["Clock"], receiver["Clock"])
        if layout.ASYNC_CLOCK in clocks or clocks[0] == clocks[1]:
            continue
        between = [c for c in crossings if c["Block"] in (key[0], other[0])]
        forward = [c for c in between if (c["From clock"], c["To clock"]) == clocks]
        back = [c for c in between if (c["To clock"], c["From clock"]) == clocks]
        covering = forward + (back if driver["Direction"] == "inout" else [])
        if (
            covering
            and wires.width(key) > 1
            and all(c["Synchronizer"] in _SINGLE_BIT for c in covering)
        ):
            problems.append(
                f"{_label(key)} ({wires.width(key):g} bits) crosses from {clocks[0]} to "
                f"{clocks[1]} only on {', '.join(sorted({c['Synchronizer'] for c in covering}))} "
                "rows: a bus needs handshake, async-fifo or gray"
            )
        if (
            covering
            and _first_word(driver["Protocol"]).startswith(_BUSES)
            and not (forward and back)
        ):
            missing = clocks[::-1] if forward else clocks
            problems.append(
                f"{_label(key)} is a {driver['Protocol']} bus to {_label(other)} across clocks: "
                f"its return path needs its own CDC row from {missing[0]} to {missing[1]}"
            )
    return problems


def clocks_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check clocks, resets and crossings: every port on a foreign clock has a CDC row.

    Since 0.7.0 also: a reset per block and clock, no reset shared with a
    switchable power domain (:func:`_reset_gaps`), a synchroniser row for every
    asynchronous input (:func:`_async_gaps`), and no bus on a single-bit
    synchroniser or without its return path (:func:`_bus_problems`).
    """
    texts, missing = _require(snap, "clock_reset", "microarch_spec", "arch_spec", "power_intent")
    if missing:
        return False, missing
    errors = _document_errors(snap, "clock_reset")
    if errors:
        return False, errors
    text = texts["clock_reset"]
    clocks = _names(text, "clock", "Clock")
    resets = _rows_of(text, "reset")
    problems = [
        f"reset {row['Reset']}: clock {row['Clock']} is not in the Clock table"
        for row in resets
        if row["Clock"] not in clocks and row["Kind"] != "por"
    ]
    crossings = _rows_of(text, "cdc")
    # An asynchronous input (From clock async) is synchronised into a clock.
    problems += [
        f"CDC {row['Signal']}: {row[column]} is not in the Clock table"
        for row in crossings
        for column in ("From clock", "To clock")
        if row[column] not in clocks
        and not (column == "From clock" and row[column] == layout.ASYNC_CLOCK)
    ]
    unknown = sorted(
        _ids_in((*_rows_of(text, "clock"), *resets), "Blocks", "BLK") - _defined_blocks(snap)
    )
    if unknown:
        problems.append(f"undefined blocks: {', '.join(unknown)}")
    problems += _crossing_gaps(texts["microarch_spec"], crossings)
    wires = wiring(texts["microarch_spec"])
    problems += _connection_crossings(wires, crossings)
    problems += _reset_gaps(texts["microarch_spec"], texts["power_intent"], resets)
    problems += _async_gaps(wires, crossings) + _bus_problems(wires, crossings)
    return _verdict(
        problems,
        f"{len(clocks)} clocks; {len(resets)} resets cover every block and clock; "
        f"{len(crossings)} crossings cover every port and asynchronous input",
    )


def upf_commands(text: str) -> tuple[tuple[str, ...], ...]:
    """Split a UPF file into commands (continuations joined, comment lines dropped).

    Args:
        text: UPF text.

    Returns:
        One token tuple per command.
    """
    joined = text.replace("\\\r\n", " ").replace("\\\n", " ")
    lines = (line.strip() for line in joined.splitlines())
    return tuple(tuple(line.split()) for line in lines if line and not line.startswith("#"))


def retains_nothing(cell: str) -> bool:
    """Tell whether a Power-domain Retention cell says nothing is retained.

    Args:
        cell: Retention text, such as ``none`` or ``None (state reloaded)``.

    Returns:
        True when the cell starts with the word ``none`` (any case): the
        domain needs no ``set_retention`` strategy.
    """
    return _NONE.match(cell) is not None


def needs_retention_strategy(cell: str) -> bool:
    """Tell whether a switchable domain's Retention cell needs a ``set_retention`` strategy.

    Args:
        cell: Retention text, such as ``CSR file``, ``none (reloaded)`` or
            ``sram: 64 KiB bank in its retention mode``.

    Returns:
        False when nothing is retained (:func:`retains_nothing`) or when the
        cell starts with ``sram:`` (any case, spaces allowed before the colon):
        an SRAM macro keeps its contents in its own retention mode, so there
        are no flops to save and restore; True otherwise.
    """
    return not (retains_nothing(cell) or _SRAM_RETENTION.match(cell))


def _domain_of(command: tuple[str, ...]) -> str | None:
    """Return the value after ``-domain`` in a UPF command."""
    if "-domain" in command[:-1]:
        return command[command.index("-domain") + 1]
    return None


def domain_tables(text: str) -> tuple[tuple[str, tuple[Mapping[str, str], ...]], ...]:
    """Read the power-domain tables of power-intent.md.

    Args:
        text: The document text.

    Returns:
        ``(label, rows)`` for the production Power-domain table and the
        optional pilot-die table (``## 4. Pilot die``); the pilot rows carry
        their ``Pilot domain`` cell under ``Domain`` too.
    """
    pilot = tuple({**row, "Domain": row["Pilot domain"]} for row in _rows_of(text, "pilot_domain"))
    return (("Power-domain table", _rows_of(text, "power_domain")), ("pilot-die table", pilot))


_HEADING2 = re.compile(r"^##\s+(.*?)\s*#*\s*$")
#: A qualifier in brackets at the end of a power-state name: ``D0-active (peak)``.
_QUALIFIER = re.compile(r"\s*\([^()]*\)\s*$")
_PILOT_WORD = re.compile(r"\bpilot\b", re.IGNORECASE)


def sections_named(text: str, word: str) -> str:
    """Return the bodies of the level-2 sections whose heading holds a word.

    Args:
        text: Document text.
        word: A word of the heading, any case (``sequence`` finds
            ``## 2. Sequences``).

    Returns:
        The lines under every such heading, up to the next level-1 or level-2
        heading, joined by newlines (empty when there is none).
    """
    kept: list[str] = []
    inside = False
    for line in text.splitlines():
        heading = _HEADING2.match(line)
        if heading or line.startswith("# "):
            inside = bool(heading) and word.casefold() in heading.group(1).casefold()
        elif inside:
            kept.append(line)
    return "\n".join(kept)


def _unsequenced(intent: str, states: Iterable[str]) -> list[str]:
    """Return the S3 power states the Sequences section of power-intent.md does not name.

    A state is named without the qualifier in brackets at the end of its
    name, any case. States of the pilot die (the word ``pilot`` in the name)
    need no sequence: a tile has no switched domain.
    """
    body = sections_named(intent, "sequence")
    silent = []
    for state in states:
        name = _QUALIFIER.sub("", state)
        named = re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", body, re.IGNORECASE)
        if not named and not _PILOT_WORD.search(state):
            silent.append(state)
    return silent


def power_intent_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check power domains against the S3 power states and the UPF draft.

    The production Power-domain table is checked against
    ``constraints/upf/top.upf``; the optional pilot-die table is not (its UPF is
    ``pilot.upf``), but its states and blocks are checked like the production
    ones. A ``set_isolation ... -no_isolation`` strategy is a per-port
    exception, not the isolation of a domain. A switchable domain needs a
    ``set_retention`` strategy unless its Retention starts with ``none`` or
    ``sram:`` (:func:`needs_retention_strategy`). Every production power state
    of S3 is named in the document's Sequences section (:func:`_unsequenced`).
    """
    texts, missing = _require(snap, "power_intent", "upf", "power_states", "arch_spec")
    if missing:
        return False, missing
    errors = _document_errors(snap, "power_intent")
    if errors:
        return False, errors
    tables = domain_tables(texts["power_intent"])
    domains = tables[0][1]
    states = _names(texts["power_states"], "power_state", "State")
    commands = upf_commands(texts["upf"])
    declared = {c[1] for c in commands if c[0] == "create_power_domain" and len(c) > 1}
    isolated = {
        _domain_of(c) for c in commands if c[0] == "set_isolation" and "-no_isolation" not in c
    }
    retained = {_domain_of(c) for c in commands if c[0] == "set_retention"}
    upf = snap.layout.path("upf")
    problems = []
    for row in (row for _, rows in tables for row in rows):
        unknown = [s for s in ids.split_refs(row["States"]) if s not in states]
        if unknown:
            problems.append(
                f"{row['Domain']}: states not in the power-state table: {', '.join(unknown)}"
            )
    for row in domains:
        name = row["Domain"]
        if name not in declared:
            problems.append(f"{name}: no create_power_domain {name} in {upf}")
        if row["Switchable"] == "Yes" and name not in isolated:
            problems.append(f"{name} is switchable but {upf} has no set_isolation -domain {name}")
        keeps = needs_retention_strategy(row["Retention"])
        if row["Switchable"] == "Yes" and keeps and name not in retained:
            problems.append(f"{name} is switchable but {upf} has no set_retention -domain {name}")
    every = tuple(row for _, rows in tables for row in rows)
    unknown_blocks = sorted(_ids_in(every, "Blocks", "BLK") - _defined_blocks(snap))
    if unknown_blocks:
        problems.append(f"undefined blocks: {', '.join(unknown_blocks)}")
    problems += _placement_problems(snap, tables)
    ordered = [row["State"] for row in _rows_of(texts["power_states"], "power_state")]
    silent = _unsequenced(texts["power_intent"], ordered)
    if silent:
        problems.append(
            f"power states without a sequence: {', '.join(silent)} (say how each is entered and "
            "left in a '## ... Sequences' section of power-intent.md, by its S3 name)"
        )
    sequenced = len([s for s in ordered if not _PILOT_WORD.search(s)])
    return _verdict(
        problems,
        f"{len(domains)} power domains match the power states and the UPF; {sequenced} power "
        "states sequenced",
    )


def _placement_problems(
    snap: Snapshot, tables: tuple[tuple[str, tuple[Mapping[str, str], ...]], ...]
) -> list[str]:
    """Check that each block sits in one domain per die that powers its Partition functions.

    In each table (production, pilot die) a block may sit in one row: in two it
    is split across domains. A block in no row of either table is unplaced. A
    sub-block whose domain is a row of one table must belong to the block that
    row places there. A Partition function on a block runs in each of its
    states on every domain of the block whose table knows the state (some row
    of that table lists it); when no domain of the block is powered in a state,
    each of them is reported.
    """
    placed: dict[str, dict[str, list[str]]] = {}
    table_of: dict[str, str] = {}
    powered: dict[str, set[str]] = {}
    for label, rows in tables:
        for row in rows:
            table_of[row["Domain"]] = label
            powered[row["Domain"]] = set(ids.split_refs(row["States"]))
            for block in ids.find_ids(row["Blocks"], ("BLK",)):
                placed.setdefault(label, {}).setdefault(block, []).append(row["Domain"])
    problems = [
        f"{block} is split across power domains {', '.join(found)}: give each domain its own block"
        for blocks in placed.values()
        for block, found in blocks.items()
        if len(found) > 1
    ]
    anywhere = {block for blocks in placed.values() for block in blocks}
    problems += [
        f"{block} is in no power domain" for block in sorted(_defined_blocks(snap) - anywhere)
    ]
    subs = _rows_of(snap.files.get(snap.layout.path("microarch_spec"), ""), "subblock")
    for row in (r for r in subs if r["Power domain"] in table_of):
        block, domain = row["Block"], row["Power domain"]
        label = table_of[domain]
        found = placed.get(label, {}).get(block, [])
        where = f"puts {block} in {found[0]}" if found else f"does not place {block}"
        if len(found) < 2 and found != [domain]:
            problems.append(
                f"{block} sub-block '{row['Sub-block']}' is in {domain}, but the {label} {where}: "
                "split the block"
            )
    knows = {label: set().union(*(powered[r["Domain"]] for r in rows)) for label, rows in tables}
    for row in _rows_of(snap.files.get(snap.layout.path("arch_spec"), ""), "partition"):
        where = [d for blocks in placed.values() for d in blocks.get(row["Block"], [])]
        for state in _states_of(row["States"]):
            none = not any(state in powered[d] for d in where)
            problems += [
                f"'{row['Function']}' runs on {row['Block']} in {state}, but {domain} is not "
                f"powered in {state} (States: {', '.join(sorted(powered[domain]))})"
                for domain in where
                if state not in powered[domain] and (none or state in knows[table_of[domain]])
            ]
    return problems


#: A block-budget row for an item with no block: ``off-chip`` or ``off-chip: <what>``.
_OFF_CHIP = re.compile(r"^off-chip(?::[ \t]*\S.*)?$", re.IGNORECASE)


def is_off_chip(block: str) -> bool:
    """Tell whether a block-budget Block cell names an off-chip item.

    Args:
        block: A Block cell, for example ``off-chip: LPDDR4X devices``.

    Returns:
        True for ``off-chip`` alone or followed by ``:`` and a name (any case):
        an item of a root that no block of the die holds (external DRAM,
        regulator losses, a module PHY). It sums into its parent like any row
        and takes no die area.
    """
    return bool(_OFF_CHIP.match(block.strip()))


#: Section of block-budget.md that names the S3 power-state roots it does not split.
_NOT_SPLIT = "Roots not split"
#: A time unit of an entry or exit latency: ``s``, ``ms``, ``µs`` (``us``), ``ns``.
_TIME_UNIT = re.compile(r"^[mµμun]?s$")


def is_state_unit(unit: str) -> bool:
    """Tell whether a budget unit measures what a power state budgets.

    Args:
        unit: A Budget-table Unit cell, such as ``mW``, ``µJ``, ``mA`` or ``µs``.

    Returns:
        True for power, energy and current (:func:`allocation.kpi_area` reads
        them as ``PWR``) and for a time; False for an area, a capacity, a rate
        or a cycle count.
    """
    text = _EVIDENCE_TAG.sub("", unit).strip().lower()
    return allocation.kpi_area(text) == "PWR" or bool(_TIME_UNIT.match(text))


_PILOT_AREA = "area (pilot)"


def pilot_blocks(snap: Snapshot) -> tuple[str, ...]:
    """Return the blocks the open-shuttle pilot builds, in Block-table order.

    Args:
        snap: Project snapshot.

    Returns:
        The blocks of the pilot-die power-domain table and of the
        ``Area (pilot)`` rows of block-budget.md (what G5 judges); empty when
        the pilot is not an open shuttle.
    """
    if not open_shuttle(snap.files):
        return ()
    intent = snap.files.get(snap.layout.path("power_intent"), "")
    budgets = budget.rows_from_text(snap.files.get(snap.layout.path("block_budget"), ""))
    found = _ids_in(_rows_of(intent, "pilot_domain"), "Blocks", "BLK")
    found |= {row.block for row in budgets if row.metric.lower() == _PILOT_AREA}
    text = snap.files.get(snap.layout.path("arch_spec"), "")
    return tuple(row["ID"] for row in _rows_of(text, "block") if row["ID"] in found)


def _cell_floor(
    snap: Snapshot, rows: tuple[budget.BudgetRow, ...], text: str
) -> tuple[list[str], str]:
    """Check each pilot area leaf against its bottom-up cell count.

    For an open-shuttle pilot every ``Area (pilot)`` leaf of a block has a row
    in the Pilot cell-count table, and on a PDK with cell areas
    (:data:`npu_harness.edasynth.CELL_AREAS`) the leaf's budget is at least
    ``Flops × dff + Gates × nand2 + Macros``: the count is a floor, since it
    takes the smallest flop and no routing or clock tree.

    Returns:
        The problems and a note for the check's detail.
    """
    if not open_shuttle(snap.files):
        return [], ""
    from npu_harness import edasynth, tttile  # edasynth imports gates, which imports this module

    leaves = [
        row
        for row in rows
        if row.metric.lower() == _PILOT_AREA
        and row.parent.strip() not in _ROOTS
        and row.block not in {r.parent for r in rows}
        and not is_off_chip(row.block)
    ]
    counts = {row["Block"]: row for row in _rows_of(text, "cell_count")}
    names = {row.block for row in leaves}
    problems = [
        f"{block} has a cell count but no 'Area (pilot)' leaf"
        for block in counts
        if block not in names
    ]
    uncounted = [row.block for row in leaves if row.block not in counts]
    if uncounted:
        problems.append(
            f"pilot leaves with no row in the Pilot cell-count table (Flops, Gates (NAND2), "
            f"Macros (um2), Basis): {', '.join(uncounted)}"
        )
    pdk = str(state_data(snap.files).get("pdk", ""))
    areas = edasynth.CELL_AREAS.get(tttile.normalise_pdk(pdk) or "")
    if areas is None:
        return problems, f"; warning: no cell areas for PDK '{pdk}', so the counts are not costed"
    for row in (r for r in leaves if r.block in counts):
        count = counts[row.block]
        flops, gates_, macros = (
            validators.parse_value(count[column]) or 0.0
            for column in ("Flops", "Gates (NAND2)", "Macros (um2)")
        )
        floor = flops * areas["dff"] + gates_ * areas["nand2"] + macros
        leaf = (_area_mm2(row.budget, row.unit) or 0.0) * 1e6
        if floor > leaf * (1 + 1e-9):
            problems.append(
                f"{row.block}: its cell count needs {floor:.0f} um2 on {pdk} ({flops:g} flops, "
                f"{gates_:g} gates, {macros:g} um2 of macros), above its 'Area (pilot)' leaf of "
                f"{leaf:.0f} um2; the count is a floor, so raise the leaf or cut the block"
            )
    noun = "leaf" if len(leaves) == 1 else "leaves"
    return problems, f"; {len(leaves)} pilot {noun} at or above their cell-count floor"


def _state_roots(
    snap: Snapshot, rows: tuple[budget.BudgetRow, ...], text: str
) -> tuple[list[str], int, int]:
    """Check that the S3 budget roots of the power states are split by block.

    A root of the S3 PPA budget belongs to a power state when it cites a
    requirement a row of the S3 power-state table cites (the state's power, an
    entry or exit latency, an energy). Each such root is a root of
    block-budget.md with at least one child row, or its Metric is named under
    ``## Roots not split`` with the reason.

    Returns:
        The problems, the number of roots split and the number excused.
    """
    states = _rows_of(snap.files.get(snap.layout.path("power_states"), ""), "power_state")
    cited = _ids_in(states, "Req", "REQ")
    s3 = budget.rows_from_text(snap.files.get(snap.layout.path("budget"), ""))
    wanted = [
        row
        for row in s3
        if row.parent.strip() in _ROOTS
        and cited & set(ids.find_ids(row.req, ("REQ",)))
        and is_state_unit(row.unit)
    ]
    split = {(row.parent, row.metric) for row in rows if row.parent.strip() not in _ROOTS}
    reasons = (validators.section_text(text, _NOT_SPLIT) or "").casefold().splitlines()
    problems = []
    excused = 0
    for root in wanted:
        if (root.block, root.metric) in split:
            continue
        metric = root.metric.casefold()
        if any(
            metric in line and _note_words(line.replace(metric, " ")) >= _MIN_NOTE_WORDS
            for line in reasons
        ):
            excused += 1
            continue
        states_of = ", ".join(
            row["State"]
            for row in states
            if set(ids.find_ids(row["Req"], ("REQ",))) & set(ids.find_ids(root.req, ("REQ",)))
        )
        problems.append(
            f"S3 root '{root.block}' ({root.metric}) of the power state {states_of} is not split "
            f"by block: give it a root row with child rows, or name the metric under "
            f"'## {_NOT_SPLIT}' with the reason"
        )
    return problems, len(wanted) - excused - len(problems), excused


def block_budget_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the block budget: the tree, roots tied to the S3 budget, an area row per block.

    Every non-root row names a block of the Block table or an off-chip item
    (:func:`is_off_chip`), which sums into its parent but is not a block.
    Every S3 root of a power state is split by block (:func:`_state_roots`).
    """
    texts, missing = _require(snap, "block_budget", "budget", "arch_spec", "power_states")
    if missing:
        return False, missing
    errors = _document_errors(snap, "block_budget")
    if errors:
        return False, errors
    rows = budget.rows_from_text(texts["block_budget"])
    s3 = {(row.block, row.metric): row for row in budget.rows_from_text(texts["budget"])}
    problems = []
    for row in (r for r in rows if r.parent.strip() in _ROOTS):
        match = s3.get((row.block, row.metric))
        value = validators.parse_value(row.budget)
        limit = validators.parse_value(match.budget) if match else None
        if match is None:
            problems.append(f"root '{row.block}' ({row.metric}) is not a row of the S3 PPA budget")
        elif match.unit != row.unit:
            problems.append(
                f"root '{row.block}' ({row.metric}): unit {row.unit} differs from S3 {match.unit}"
            )
        elif value is not None and limit is not None and value > limit:
            problems.append(
                f"root '{row.block}' ({row.metric}) {value:g} exceeds the S3 budget {limit:g}"
            )
    defined = _defined_blocks(snap)
    odd = [
        row.block
        for row in rows
        if row.parent.strip() not in _ROOTS
        and row.block not in defined
        and not is_off_chip(row.block)
    ]
    if odd:
        problems.append(
            "rows that name neither a block of the Block table nor an off-chip item "
            f"('off-chip: <what>'): {', '.join(dict.fromkeys(odd))}"
        )
    with_area = {row.block for row in rows if row.metric.lower() in _AREA_METRICS}
    lacking = sorted(defined - with_area)
    if lacking:
        problems.append(
            f"blocks without an 'Area (pilot)' or 'Area (production)' row: {', '.join(lacking)}"
        )
    unsplit, split, excused = _state_roots(snap, rows, texts["block_budget"])
    uncounted, counted = _cell_floor(snap, rows, texts["block_budget"])
    problems += unsplit + uncounted
    noun = "root" if split == 1 else "roots"
    return _verdict(
        problems,
        f"{len(rows)} block-budget rows close and tie to the S3 budget; {split} power-state "
        f"{noun} split by block, {excused} not split, with a reason{counted}",
    )


def verification_planned(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the verification plan: every block and every Must requirement covered.

    A ``Must`` requirement verified by ``Test``, ``Simulation``,
    ``Demonstration`` or ``Inspection`` (:data:`allocation.TESTABLE`) needs a
    VP row; one verified by ``Analysis`` needs a VP row whose Method is
    ``analysis``.
    """
    texts, missing = _require(snap, "verification_plan", "arch_spec", "srs")
    if missing:
        return False, missing
    errors = _document_errors(snap, "verification_plan")
    if errors:
        return False, errors
    rows = _rows_of(texts["verification_plan"], "vp")
    report = allocation.build(snap.files, snap.layout)
    problems = []
    if report.unverified:
        problems.append(
            f"testable Must requirements without a VP row: {', '.join(report.unverified)}"
        )
    if report.unanalysed:
        problems.append(
            "Must requirements verified by Analysis without an analysis VP row: "
            + ", ".join(report.unanalysed)
        )
    if report.blocks_without_vp:
        problems.append(f"blocks without a VP row: {', '.join(report.blocks_without_vp)}")
    unknown = sorted({row["Block"] for row in rows} - _defined_blocks(snap))
    if unknown:
        problems.append(f"undefined blocks: {', '.join(unknown)}")
    dangling = sorted(_ids_in(rows, "Req", "REQ") - {row["ID"] for row in _srs_rows(snap)})
    if dangling:
        problems.append(f"requirements not in the SRS: {', '.join(dangling)}")
    staged, pilot = _pilot_rows(snap, rows)
    return _verdict(
        problems + staged,
        f"{len(rows)} verification items cover every block and Must requirement; {pilot}",
    )


#: A family of instructions named with a wildcard: ``DMA.*``.
_FAMILY = re.compile(r"(?<![A-Za-z0-9_.])([A-Z][A-Z0-9_.]*)\.\*")


def names_mnemonic(text: str, mnemonic: str) -> bool:
    """Tell whether a text names an ISA mnemonic.

    Args:
        text: Port Description cells and Register, Fields and Description
            cells of one block.
        mnemonic: The mnemonic, for example ``TOKEN.OUT``.

    Returns:
        True when the mnemonic stands in the text as written (upper case, not
        inside a longer name such as ``TOKEN.OUT2``, ``XTOKEN.OUT`` or
        ``TOKEN.OUT.RAW``), or when the text names its family with a wildcard
        (``TOKEN.*``).
    """
    alone = rf"(?<![A-Za-z0-9_.]){re.escape(mnemonic)}(?![A-Za-z0-9_]|\.[A-Za-z0-9_*])"
    if re.search(alone, text):
        return True
    return any(mnemonic.startswith(family + ".") for family in _FAMILY.findall(text))


def isa_delivered(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that every instruction has a port or a register that delivers it to its block.

    An ISA row's Block executes the command, so the micro-architecture says
    how the command arrives there: a Port row of that block names the
    mnemonic in its Description (a descriptor or command port), or a Register
    row of that block names it in its Register, Fields or Description cell
    (:func:`names_mnemonic`; ``DMA.*`` names a family). An instruction on a
    block with neither cannot be issued by firmware or the compiler.
    """
    texts, missing = _require(snap, "isa", "microarch_spec", "register_map")
    if missing:
        return False, missing
    errors = (
        _document_errors(snap, "isa")
        or _document_errors(snap, "microarch_spec")
        or _document_errors(snap, "register_map")
    )
    if errors:
        return False, errors
    said: dict[str, list[str]] = {}
    for row in _rows_of(texts["microarch_spec"], "port"):
        said.setdefault(row["Block"], []).append(row["Description"])
    for row in _rows_of(texts["register_map"], "register"):
        said.setdefault(row["Block"], []).extend(
            (row["Register"], row["Fields"], row["Description"])
        )
    rows = _rows_of(texts["isa"], "isa")
    problems = [
        f"{row['Mnemonic']} runs on {row['Block']}, but no Port or Register row of "
        f"{row['Block']} names it: say in a Description which port or register delivers the "
        f"command ('{row['Mnemonic'].split('.')[0]}.*' names a family)"
        for row in rows
        if not names_mnemonic(" | ".join(said.get(row["Block"], [])), row["Mnemonic"])
    ]
    blocks = len({row["Block"] for row in rows})
    return _verdict(
        problems,
        f"{len(rows)} instructions are delivered by a port or register of their {blocks} blocks",
    )


_BIT_EXACT = re.compile(r"\bbit[- ](?:exact|for[- ]bit)\b", re.IGNORECASE)
_GOLDEN = re.compile(r"\bgolden\b", re.IGNORECASE)


def is_bit_exact_row(row: Mapping[str, str]) -> bool:
    """Tell whether a VP row compares RTL with the golden model bit for bit in simulation.

    Args:
        row: A VP-table row.

    Returns:
        True when its Method is ``simulation`` and its Feature and Coverage
        goal together say ``bit-exact`` (also ``bit exact``, ``bit-for-bit``,
        ``bit for bit``) and ``golden``.
    """
    text = f"{row['Feature']} {row['Coverage goal']}"
    return bool(row["Method"] == "simulation" and _BIT_EXACT.search(text) and _GOLDEN.search(text))


def _pilot_rows(snap: Snapshot, rows: tuple[Mapping[str, str], ...]) -> tuple[list[str], str]:
    """Check that the verification plan can judge the open-shuttle pilot in S6.

    G5 asks a passing test of every Stage S6 row on a block it judges, so a
    pilot block without one is not verified before the tile is built. Every
    pilot block (:func:`pilot_blocks`) has a Stage S6 row, and every pilot
    block that executes a Numerics op (an ISA row on it names one) has a Stage
    S6 row that compares it bit-exactly with the golden model
    (:func:`is_bit_exact_row`).

    Returns:
        The problems and a note for the check's detail.
    """
    blocks = pilot_blocks(snap)
    if not blocks:
        return [], "no open-shuttle pilot blocks to stage"
    s6 = [row for row in rows if row["Stage"] == "S6"]
    isa = _rows_of(snap.files.get(snap.layout.path("isa"), ""), "isa")
    computes = {row["Block"] for row in isa if numerics_ops(row["Numerics"], ())}
    problems = []
    unstaged = [b for b in blocks if not any(row["Block"] == b for row in s6)]
    if unstaged:
        problems.append(
            f"pilot blocks with no verification row with Stage S6 (G5 then asks no test of "
            f"them): {', '.join(unstaged)}"
        )
    inexact = [
        b
        for b in blocks
        if b in computes
        and b not in unstaged
        and not any(row["Block"] == b and is_bit_exact_row(row) for row in s6)
    ]
    if inexact:
        problems.append(
            "pilot datapath blocks with no Stage S6 simulation row whose goal is bit-exact "
            f"agreement with the golden model: {', '.join(inexact)}"
        )
    return problems, f"{len(blocks)} pilot blocks have Stage S6 rows"


def dft_plan_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the DFT plan: scan and JTAG rows for a shuttle or commercial pilot."""
    texts, missing = _require(snap, "dft_plan")
    if missing:
        return False, missing
    errors = _document_errors(snap, "dft_plan")
    if errors:
        return False, errors
    rows = _rows_of(texts["dft_plan"], "dft")
    pilot = _pilot(snap)
    items = " ".join(row["Item"] for row in rows)
    problems = []
    if pilot in _SHUTTLE_PILOTS:
        problems += [
            f"a {pilot} pilot needs a {word} row"
            for word in ("scan", "JTAG")
            if not re.search(rf"\b{word}\b", items, re.IGNORECASE)
        ]
    blocks = _defined_blocks(snap)
    unknown = sorted(_ids_in(rows, "Blocks", "BLK") - blocks)
    if blocks and unknown:
        problems.append(f"undefined blocks: {', '.join(unknown)}")
    return _verdict(problems, f"{len(rows)} DFT items for a {pilot} pilot")


#: Item suffix of the production die's PD rows in a shuttle-pilot project.
_PRODUCTION_SUFFIX = " (production)"
#: Dated sign-offs each document needs at G4 (contract §4.2 Sign-off table):
#: ``(role, scope)`` pairs a row's Role and Scope cells must cover.
SIGNOFFS: Mapping[str, tuple[tuple[str, str], ...]] = MappingProxyType(
    {
        "microarch_spec": (
            ("rtl-designer", "micro-architecture"),
            ("chief-architect", "micro-architecture"),
            ("rtl-designer", "ports"),
            ("chief-architect", "ports"),
        ),
        "register_map": (("compiler-engineer", "registers"),),
        # G5 (Phase 3 contract §6)
        "rtl_design": (("rtl-designer", "rtl"), ("chief-architect", "rtl")),
        "cdc_review": (("rtl-designer", "cdc"),),
        "tile_integration": (("rtl-designer", "tile"),),
        "dft_implementation": (("dft-engineer", "dft-implementation"),),
    }
)
#: ``(name, Item spellings, units allowed)`` of the required PD items (contract §4.2).
_PD_ITEMS = (
    ("Die area", ("die area",), ("mm2", "mm²")),
    ("Utilisation", ("utilisation", "utilization"), ("%",)),
    ("Clock", ("clock",), ("MHz",)),
)


def pd_item(item: str) -> str:
    """Normalise a PD-table Item for matching: case and spacing aside.

    Args:
        item: The Item cell, for example ``Die  Area(production)``.

    Returns:
        The lower-cased Item with single spaces, one space before ``(`` and
        none inside the brackets: ``die area (production)``.
    """
    text = " ".join(item.split()).casefold()
    return re.sub(r"\s*\)", ")", re.sub(r"\s*\(\s*", " (", text))


def _pd_values(
    rows: tuple[Mapping[str, str], ...],
    items: tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...],
    suffixes: tuple[str, ...],
) -> tuple[dict[str, float], list[str]]:
    """Read the PD items: the values found and the problems.

    Each item is the one row whose Item equals the item's name (or a listed
    spelling) followed by one of ``suffixes``, case and spacing aside
    (:func:`pd_item`); two such rows are ambiguous and fail.

    Args:
        rows: PD-table rows.
        items: ``(name, Item spellings, units allowed)``.
        suffixes: Item suffixes that name the die read: ``("",)`` for the
            pilot die of a shuttle project, ``(" (production)",)`` for its
            production die, both for a project whose only die is production.
    """
    values: dict[str, float] = {}
    problems = []
    for name, spellings, units in items:
        shown = name + (suffixes[0] if len(suffixes) == 1 else "")
        names = {pd_item(word + suffix) for word in spellings for suffix in suffixes}
        found = [row for row in rows if pd_item(row["Item"]) in names]
        number = validators.parse_value(found[0]["Value"]) if found else None
        if not found:
            problems.append(f"no '{shown}' row")
        elif len(found) > 1:
            problems.append(f"{len(found)} '{shown}' rows; keep one")
        elif found[0]["Unit"].strip() not in units or number is None:
            problems.append(f"'{found[0]['Item']}' must be a number in {units[0]}")
        else:
            values[name] = number
    return values, problems


def _production_area_fit(
    snap: Snapshot, rows: tuple[Mapping[str, str], ...], block_budget: str
) -> tuple[float | None, list[str]]:
    """Fit the production blocks in the production die of a shuttle-pilot project.

    Returns:
        The production die area (None when the PD plan states none) and the problems.
    """
    metrics = {row.metric.lower() for row in budget.rows_from_text(block_budget)}
    if _PRODUCTION_AREA not in metrics:
        return None, []
    values, problems = _pd_values(rows, _PD_ITEMS[:2], (_PRODUCTION_SUFFIX,))
    if len(values) == 2:
        die, utilisation = values["Die area"], values["Utilisation"]
        problems += _leaf_fit(block_budget, _PRODUCTION_AREA, die, utilisation, "production ")
    return values.get("Die area"), problems


def _die_limit(snap: Snapshot, die: float | None) -> list[str]:
    """Check the production die against the frozen S3 ``Area (production)`` root."""
    roots = [
        row
        for row in budget.rows_from_text(snap.files.get(snap.layout.path("budget"), ""))
        if row.metric.lower() == _PRODUCTION_AREA and row.parent.strip() in _ROOTS
    ]
    problems = []
    for root in roots if die is not None else ():
        limit = _area_mm2(root.budget, root.unit)
        if limit is not None and die > limit * (1 + 1e-9):
            problems.append(
                f"production die area {die:g} mm2 exceeds the S3 '{root.metric}' budget "
                f"{limit:.4g} mm2 ({root.block})"
            )
    return problems


def pd_plan_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the PD plan: required items, the block areas fit, the tile holds the die.

    For a shuttle pilot the required rows describe the pilot die; when the
    block budget also has ``Area (production)`` rows, the ``Die area
    (production)`` and ``Utilisation (production)`` rows must hold those
    blocks too. The production die never exceeds the S3 ``Area (production)``
    root. Items are matched exactly, case and spacing aside (:func:`pd_item`),
    and a required item given twice fails.
    """
    texts, missing = _require(snap, "pd_plan", "block_budget")
    if missing:
        return False, missing
    errors = _document_errors(snap, "pd_plan")
    if errors:
        return False, errors
    rows = _rows_of(texts["pd_plan"], "pd")
    shuttle = _pilot(snap) in _SHUTTLE_PILOTS
    suffixes = ("",) if shuttle else ("", _PRODUCTION_SUFFIX)
    values, problems = _pd_values(rows, _PD_ITEMS, suffixes)
    if "Die area" in values and "Utilisation" in values:
        problems += _area_fit(
            snap, texts["block_budget"], values["Die area"], values["Utilisation"]
        )
    production = None if shuttle else values.get("Die area")
    held = ""
    if shuttle:
        production, found = _production_area_fit(snap, rows, texts["block_budget"])
        problems += found
        held = f"; production die {production:g} mm2 holds its blocks" if production else ""
    problems += _die_limit(snap, production)
    return _verdict(problems, f"die {values.get('Die area', 0):g} mm2 holds the block areas{held}")


def _area_mm2(value: str, unit: str) -> float | None:
    """Convert an area to mm², or None for an unknown unit or a non-number."""
    number = validators.parse_value(value)
    factor = _AREA_UNITS.get(unit.strip())
    return number * factor if number is not None and factor is not None else None


def _tile_limit(pdk: str, tile: Any) -> float | None:
    """Return the die area a fixed tile allows, or None in estimate mode."""
    if not isinstance(tile, dict) or tile.get("mode") != "fixed":
        return None
    if "area_mm2" in tile:
        return _numeric(tile["area_mm2"])
    return tiles.area_mm2(pdk, str(tile.get("tiles", "")))


def _leaf_fit(
    block_budget: str, metric: str, die: float, utilisation: float, label: str = ""
) -> list[str]:
    """Check that the leaf rows of one area metric fit a die at a utilisation.

    Off-chip leaves (:func:`is_off_chip`) take no die area and are left out.
    """
    rows = [row for row in budget.rows_from_text(block_budget) if row.metric.lower() == metric]
    parents = {row.parent for row in rows}
    areas = [
        (row, _area_mm2(row.budget, row.unit))
        for row in rows
        if row.block not in parents and not is_off_chip(row.block)
    ]
    problems = [
        f"{row.block}: area unit '{row.unit}' is not mm2 or um2" for row, a in areas if a is None
    ]
    total = sum(a for _, a in areas if a is not None)
    usable = die * utilisation / 100
    if total > usable + 1e-9:
        problems.append(
            f"{label}block areas sum to {total:.4g} mm2 > {label}die {die:g} mm2 x "
            f"{utilisation:g} % = {usable:.4g} mm2"
        )
    return problems


def _area_fit(snap: Snapshot, block_budget: str, die: float, utilisation: float) -> list[str]:
    """Check that the block-area leaves fit the die and the die fits a fixed tile."""
    problems = _leaf_fit(block_budget, _area_metric(snap).lower(), die, utilisation)
    state = state_data(snap.files)
    limit = _tile_limit(str(state.get("pdk", "")), state.get("tile"))
    if limit is not None and die > limit * (1 + 1e-9):
        problems.append(f"die area {die:g} mm2 exceeds the fixed tile's {limit:.4g} mm2")
    return problems


# --------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------

_TRACE_READS = ("mrd", "prd", "srs", "spec", *(key for key, _ in _REQ_SATELLITES), "traceability")
_STAGE2_DOCS = tuple(a.key for a in layout.LAYOUTS[2].artifacts if a.path.startswith(STAGE2_ROOT))
_ALLOCATION_READS = (
    "srs",
    "arch_spec",
    "numerics",
    "isa",
    "performance_model",
    "verification_plan",
    "allocation",
)

_STAGE3_DOCS = tuple(
    a.key
    for a in layout.LAYOUTS[2].artifacts
    if a.path.startswith(layout.STAGE3_ROOTS) and a.path.endswith(".md")
)


def _g5(name: str) -> CheckFn:
    """Return a G5 check of :mod:`npu_harness.designchecks`, imported when it first runs.

    ``designchecks`` builds on this module's helpers, so it is imported at call
    time rather than here (an import cycle otherwise).

    Args:
        name: The check's function name in ``designchecks``.

    Returns:
        The check function.
    """

    def check(snap: Snapshot, artifacts: tuple[str, ...]) -> tuple[bool, str]:
        from npu_harness import designchecks

        return getattr(designchecks, name)(snap, artifacts)

    check.__name__ = check.__qualname__ = name
    check.__doc__ = f"Run the G5 check {name} (npu_harness.designchecks)."
    return check


#: G5 checks and the stage-3 artifacts each reads. Upstream S0 to S5 inputs
#: (the state, the architecture and micro-architecture documents) are frozen by
#: G4 and not listed, so ``--partial S6`` runs every check that needs no S7 or
#: S8 document.
_G5_READS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("rtl_plan_valid", ("rtl_design", "eda_config")),
    ("ip_valid", ("rtl_design", "waivers")),
    ("lint_clean", ("eda_config", "waivers")),
    ("waivers_valid", ("waivers",)),
    ("cdc_reviewed", ("cdc_review", "rtl_design", "eda_config", "waivers")),
    ("sdc_valid", ("eda_config", "waivers")),
    ("registers_implemented", ()),
    ("tile_valid", ("tile_integration",)),
    ("synth_fits", ("eda_config", "rtl_design", "waivers")),
    ("tests_pass", ("verification_status", "eda_config")),
    ("golden_compared", ("rtl_design", "eda_config")),
    ("dft_rules_clean", ("eda_config", "waivers")),
    ("dft_implemented", ("dft_implementation", "eda_config")),
    ("eda_runs_intact", _STAGE3_DOCS),
)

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
            # Phase 2: G3 (S4) and G4 (S5)
            CheckSpec(
                "sota_survey_valid", sota_survey_valid, ("sota_survey", "state", "competitors")
            ),
            CheckSpec(
                "selection_valid",
                selection_valid,
                ("arch_selection", "sota_survey", "design_space", "srs"),
            ),
            CheckSpec(
                "workload_analysis_valid",
                workload_analysis_valid,
                ("workload_analysis", "workloads", "perf_model"),
            ),
            CheckSpec("roofline_valid", roofline_valid, ("roofline", "design_space")),
            CheckSpec("design_space_valid", design_space_valid, ("design_space",)),
            CheckSpec(
                "kpis_met",
                kpis_met,
                (
                    "performance_model",
                    "design_space",
                    "srs",
                    "workload_analysis",
                    "numerics",
                    "isa",
                    "spec",
                    "arch_spec",
                    "budget",
                ),
            ),
            CheckSpec("numerics_valid", numerics_valid, ("numerics", "golden_model")),
            CheckSpec(
                "golden_model_verified", golden_model_verified, ("golden_model", "golden_manifest")
            ),
            CheckSpec("golden_coverage", golden_coverage, ("golden_model", "perf_model")),
            CheckSpec("isa_valid", isa_valid, ("isa", "arch_spec")),
            CheckSpec(
                "isa_numerics_mapped", isa_numerics_mapped, ("isa", "numerics", "golden_model")
            ),
            CheckSpec(
                "accuracy_evidenced", accuracy_evidenced, ("numerics", "workloads", "isa", "srs")
            ),
            CheckSpec("isa_operands_complete", isa_operands_complete, ("isa", "numerics")),
            CheckSpec(
                "arch_spec_valid", arch_spec_valid, ("arch_spec", "design_space", "power_states")
            ),
            CheckSpec("perf_runs_intact", perf_runs_intact, _STAGE2_DOCS),
            CheckSpec("allocation_complete", allocation_complete, _ALLOCATION_READS),
            CheckSpec("adrs_decided", adrs_decided, scoped=True, decision=True),
            CheckSpec("issued_after_architecture", issued_after_architecture, scoped=True),
            CheckSpec(
                "microarch_valid",
                microarch_valid,
                ("microarch_spec", "arch_spec", "clock_reset", "power_intent"),
            ),
            CheckSpec("regmap_valid", regmap_valid, ("register_map", "arch_spec")),
            CheckSpec("isa_delivered", isa_delivered, ("isa", "microarch_spec", "register_map")),
            CheckSpec(
                "clocks_valid",
                clocks_valid,
                ("clock_reset", "microarch_spec", "arch_spec", "power_intent"),
            ),
            CheckSpec(
                "power_intent_valid",
                power_intent_valid,
                ("power_intent", "upf", "power_states", "arch_spec", "microarch_spec"),
            ),
            CheckSpec(
                "block_budget_valid",
                block_budget_valid,
                ("block_budget", "budget", "arch_spec", "state", "power_states"),
            ),
            CheckSpec(
                "verification_planned",
                verification_planned,
                ("verification_plan", "arch_spec", "srs", "isa", "block_budget", "power_intent"),
            ),
            CheckSpec("dft_plan_valid", dft_plan_valid, ("dft_plan", "arch_spec", "state")),
            CheckSpec(
                "pd_plan_valid", pd_plan_valid, ("pd_plan", "block_budget", "state", "budget")
            ),
            # Phase 3: G5 (S6 to S8)
            *(CheckSpec(name, _g5(name), reads) for name, reads in _G5_READS),
        )
    }
)
