"""Gate definitions, gate runs and gate decisions (contract sections 5 and 6).

* :func:`read_gates` loads ``config/gates.toml``: the project's file first,
  then the plugin default, merged key by key for each gate.
* :func:`entry_gates` and :func:`feeding_gate` map sub-stages to gates: S1
  and S2 need G0, S3 needs G1; S1 feeds G1 in partial mode.
* :func:`run_gate` runs a gate's checks from the registry in
  :mod:`npu_harness.checks`, optionally only those whose inputs belong to one
  sub-stage (``--partial S1``).
* :func:`apply_decision` turns a reviewer's decision into a new state and a
  gate record: ``pass`` is refused while a check fails, ``waive`` needs notes,
  and both freeze the gate's globs and move the stage to ``next_stage``.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import MappingProxyType
from typing import Any

from npu_harness import checks, layout
from npu_harness import state as st

MODES: tuple[str, ...] = ("auto", "review", "approve")
DECISIONS: Mapping[str, str] = {"pass": "passed", "fail": "failed", "waive": "waived"}
_GATE_ID = re.compile(r"^G(\d+)$")


class GateError(Exception):
    """Raised for an invalid gate configuration or a refused decision."""


@dataclass(frozen=True)
class GateDef:
    """One gate from ``gates.toml``.

    Attributes:
        id: ``G0`` to ``G12``.
        name: Gate title.
        closes: Sub-stage the gate closes.
        next_stage: Sub-stage after a pass or waive (``""`` for none).
        mode: Default decision mode.
        artifacts: Files that must exist.
        checks: Check IDs to run.
        freeze: Globs frozen after a pass or waive.
        params: Numeric thresholds the checks read (``kpi_margin_pct`` …); a
            project may raise them, never lower them.
    """

    id: str
    name: str
    closes: str
    next_stage: str
    mode: str
    artifacts: tuple[str, ...]
    checks: tuple[str, ...]
    freeze: tuple[str, ...]
    params: Mapping[str, float] = field(default_factory=dict, hash=False)


@dataclass(frozen=True)
class CheckResult:
    """Outcome of one check in a gate run.

    Attributes:
        id: Check ID.
        passed: Whether it passed.
        detail: One-line explanation.
    """

    id: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class GateRecord:
    """The content of ``.npu/gates/G<n>.json``.

    Attributes:
        gate: Gate ID.
        decision: ``pass``, ``fail`` or ``waive``.
        mode: Decision mode.
        reviewer: Who decided.
        decided_at: ISO-8601 UTC time.
        checks: The check results the decision was based on.
        notes: Free text (required for a waive or a reopen).
        frozen_hashes: SHA-256 of each frozen file when the gate passed; its
            keys are the manifest of files present under the freeze globs.
        reopened_from: Status the gate had before a ``--reopen``, or None.
        freeze: The gate's freeze globs for a pass or waive (empty for a fail).
        doc_versions: Path to the control-table version of each versioned
            gate document, on a pass or waive (layout 2).
        git: ``{"commit": sha, "dirty": bool}`` when the project is in a git
            work tree, else None.
        tag: The annotated tag created for the decision, or None.
    """

    gate: str
    decision: str
    mode: str
    reviewer: str
    decided_at: str
    checks: tuple[CheckResult, ...]
    notes: str
    frozen_hashes: Mapping[str, str] = field(default_factory=dict)
    reopened_from: str | None = None
    freeze: tuple[str, ...] = ()
    doc_versions: Mapping[str, str] = field(default_factory=dict)
    git: Mapping[str, Any] | None = None
    tag: str | None = None


# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------


def _string_list(gid: str, key: str, value: Any) -> tuple[str, ...]:
    """Validate an optional list of strings."""
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise GateError(f"{gid}.{key} must be a list of strings")
    return tuple(value)


def _is_number(value: Any) -> bool:
    """Return True for an int or float that is not a bool."""
    return isinstance(value, int | float) and not isinstance(value, bool)


def _params(gid: str, value: Any) -> dict[str, float]:
    """Validate an optional table of numeric params."""
    if not isinstance(value, dict):
        raise GateError(f"{gid}.params must be a table of numbers")
    bad = next((key for key, item in value.items() if not _is_number(item)), None)
    if bad is not None:
        raise GateError(f"{gid}.params.{bad} must be a number")
    return dict(value)


def _stage_field(gid: str, key: str, value: Any, allow_empty: bool) -> str:
    """Validate a sub-stage field."""
    if allow_empty and value == "":
        return ""
    if not isinstance(value, str) or value not in st.STAGES:
        raise GateError(f"{gid}.{key} must be a sub-stage S0 to S16, got {value!r}")
    return value


def _parse_gate(gid: str, table: Any) -> GateDef:
    """Validate one gate table."""
    if not isinstance(table, dict):
        raise GateError(f"{gid} must be a table")
    name = table.get("name")
    if not isinstance(name, str) or not name:
        raise GateError(f"{gid}.name must be a non-empty string")
    mode = table.get("mode")
    if mode not in MODES:
        raise GateError(f"{gid}.mode must be one of {', '.join(MODES)}, got {mode!r}")
    return GateDef(
        gid,
        name,
        _stage_field(gid, "closes", table.get("closes"), allow_empty=False),
        _stage_field(gid, "next_stage", table.get("next_stage"), allow_empty=True),
        mode,
        _string_list(gid, "artifacts", table.get("artifacts", [])),
        _string_list(gid, "checks", table.get("checks", [])),
        _string_list(gid, "freeze", table.get("freeze", [])),
        _params(gid, table.get("params", {})),
    )


def parse_gates(data: Mapping[str, Any]) -> tuple[GateDef, ...]:
    """Validate parsed ``gates.toml`` data.

    Args:
        data: Mapping of gate ID to gate table.

    Returns:
        Gate definitions sorted by gate number.

    Raises:
        GateError: For an invalid gate ID or field.
    """
    for gid in data:
        if not _GATE_ID.match(gid):
            raise GateError(f"'{gid}' is not a gate ID (expected G0 to G12)")
    ordered = sorted(data, key=lambda gid: int(gid[1:]))
    return tuple(_parse_gate(gid, data[gid]) for gid in ordered)


_LIST_KEYS = ("artifacts", "checks", "freeze")
_FIXED_KEYS = ("closes", "next_stage")


def _stricter_mode(base: Any, extra: Any) -> Any:
    """Return the stricter of two modes (auto < review < approve).

    An invalid project mode is returned as is, so the parser reports it.
    """
    if extra not in MODES or base not in MODES:
        return extra
    return max(base, extra, key=MODES.index)


def _raised_params(base: Any, extra: Any) -> Any:
    """Merge params: the larger of two numbers wins; malformed values go to the parser."""
    if not isinstance(base, dict) or not isinstance(extra, dict):
        return extra
    merged = dict(base)
    for key, value in extra.items():
        both = _is_number(value) and _is_number(base.get(key))
        merged[key] = max(base[key], value) if both else value
    return merged


def _tighten(gid: str, base: Mapping[str, Any], extra: Mapping[str, Any]) -> dict[str, Any]:
    """Merge one project gate table into the plugin default, tightening only."""
    merged = dict(base)
    for key, value in extra.items():
        if key in _FIXED_KEYS and key in base and value != base[key]:
            raise GateError(f"project gates.toml may not change {gid}.{key}")
        if key in _LIST_KEYS and isinstance(value, list) and isinstance(base.get(key), list):
            merged[key] = [*base[key], *(item for item in value if item not in base[key])]
        elif key == "mode" and "mode" in base:
            merged[key] = _stricter_mode(base["mode"], value)
        elif key == "params" and "params" in base:
            merged[key] = _raised_params(base["params"], value)
        else:
            merged[key] = value
    return merged


def merge_gate_tables(
    default: Mapping[str, Any], override: Mapping[str, Any]
) -> dict[str, dict[str, Any]]:
    """Merge project gate tables into the plugin defaults; a project may only tighten.

    For a gate the plugin defines: ``artifacts``, ``checks`` and ``freeze`` are
    the union of both lists (plugin order first); ``mode`` is the stricter of
    the two (auto < review < approve); each numeric ``params`` value is the
    larger of the two; ``name`` may be renamed; ``closes`` and ``next_stage``
    may not change. A gate only the project defines is taken as
    written. Malformed project values are kept so the parser reports them.

    Args:
        default: Plugin ``gates.toml`` data.
        override: Project ``gates.toml`` data.

    Returns:
        Merged data for every gate of either file.

    Raises:
        GateError: If the project tries to move a gate (``closes`` or
            ``next_stage``).
    """
    merged: dict[str, Any] = {}
    for gid in dict.fromkeys((*default, *override)):
        base = default.get(gid)
        extra = override.get(gid, {})
        if base is None or not isinstance(extra, dict):
            merged[gid] = extra if gid in override else base
        else:
            merged[gid] = _tighten(gid, base, extra)
    return merged


def _load_toml(path: Path) -> dict[str, Any]:
    """Read a TOML file, or return an empty mapping when it does not exist."""
    if not path.is_file():
        return {}
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise GateError(f"{path} is not valid TOML (gates.toml): {exc}") from exc


def select_layout(data: Mapping[str, Any], version: int) -> dict[str, Any]:
    """Pick each gate's artifact and freeze lists for a document layout.

    A gate table may hold a ``layout2`` sub-table with ``artifacts`` and
    ``freeze`` lists for layout 2; they replace the top-level lists when
    ``version`` is 2. The sub-table is dropped either way.

    Args:
        data: Parsed ``gates.toml`` data.
        version: The project's ``layout_version``.

    Returns:
        Gate tables without ``layout2`` keys (non-table values are kept for
        the parser to report).
    """
    selected: dict[str, Any] = {}
    for gid, table in data.items():
        if not isinstance(table, dict):
            selected[gid] = table
            continue
        extra = table.get("layout2")
        base = {key: value for key, value in table.items() if key != "layout2"}
        if version == 2 and isinstance(extra, dict):
            base |= {key: extra[key] for key in ("artifacts", "freeze") if key in extra}
        selected[gid] = base
    return selected


def read_gates(
    project_dir: Path, plugin_root: Path, layout_version: int | None = None
) -> tuple[GateDef, ...]:
    """Load gate definitions with project-over-plugin precedence.

    Args:
        project_dir: Project root (its ``config/gates.toml`` is optional).
        plugin_root: Plugin root holding the default ``config/gates.toml``.
        layout_version: Document layout whose artifact and freeze lists to
            use; None reads it from the project's ``state.json`` (1 without
            one).

    Returns:
        The merged, validated gate definitions.

    Raises:
        GateError: If either file is invalid, a project tries to move a gate,
            or a gate names a check that is not in the registry.
    """
    version = (
        layout.project_layout_version(project_dir) if layout_version is None else layout_version
    )
    default = select_layout(_load_toml(plugin_root / layout.GATES_PATH), version)
    override = select_layout(_load_toml(project_dir / layout.GATES_PATH), version)
    defs = parse_gates(merge_gate_tables(default, override))
    for gate in defs:
        unknown = [cid for cid in gate.checks if cid not in checks.REGISTRY]
        if unknown:
            raise GateError(f"{gate.id}.checks: unknown check '{unknown[0]}'")
    return defs


def is_built(gate: GateDef) -> bool:
    """Return True when this plugin version can judge the gate (it has checks).

    Args:
        gate: A gate definition.

    Returns:
        Whether the gate has at least one check.
    """
    return bool(gate.checks)


def gate_by_id(defs: Sequence[GateDef], gate_id: str) -> GateDef | None:
    """Find a gate definition.

    Args:
        defs: Gate definitions.
        gate_id: For example ``G1``.

    Returns:
        The definition, or None.
    """
    return next((gate for gate in defs if gate.id == gate_id), None)


# --------------------------------------------------------------------------
# Stage-to-gate mapping
# --------------------------------------------------------------------------


def entry_gates(stage: str, defs: Sequence[GateDef]) -> tuple[str, ...]:
    """Return the gates that must be passed before a sub-stage starts.

    A stage needs every gate whose ``next_stage`` is that stage; a stage that
    no gate opens (S2, for example) inherits the entry gates of the stage
    before it. S0 needs none.

    Args:
        stage: Sub-stage ID.
        defs: Gate definitions.

    Returns:
        Gate IDs in gate order.
    """
    index = st.stage_index(stage)
    direct = tuple(gate.id for gate in defs if gate.next_stage == stage)
    if direct or index == 0:
        return direct
    return entry_gates(st.STAGES[index - 1], defs)


def unpassed_entry_gates(
    gate: GateDef, defs: Sequence[GateDef], files: Mapping[str, str]
) -> tuple[str, ...]:
    """Return the gates that must pass before ``gate`` and are not passed or waived yet.

    These are the entry gates of the stage the gate closes (G3 before G4):
    :func:`apply_decision` refuses a ``pass`` or ``waive`` until they pass, so
    ``npu-gate check`` warns about them even when every check passes.

    Args:
        gate: The gate being checked.
        defs: Gate definitions.
        files: Snapshot files holding ``.npu/state.json``.

    Returns:
        Gate IDs in gate order; empty when the state cannot be read (the
        ``state_valid`` check reports that).
    """
    data = checks.state_data(files)
    if not data:
        return ()
    statuses = data.get("gates")
    statuses = statuses if isinstance(statuses, dict) else {}

    def passed(gid: str) -> bool:
        entry = statuses.get(gid)
        return isinstance(entry, dict) and entry.get("status") in st.PASSED_STATUSES

    return tuple(gid for gid in entry_gates(gate.closes, defs) if not passed(gid))


def entry_warning(gate_id: str, blocking: Sequence[str]) -> str:
    """Return the warning that a gate cannot be decided before earlier gates pass.

    Args:
        gate_id: The gate checked.
        blocking: The earlier gates that are not passed (not empty).

    Returns:
        For example ``G4 cannot be recorded as passed or waived until G3 is passed``.
    """
    verb = "is" if len(blocking) == 1 else "are"
    return (
        f"{gate_id} cannot be recorded as passed or waived until "
        f"{' and '.join(blocking)} {verb} passed"
    )


def feeding_gate(stage: str, defs: Sequence[GateDef]) -> tuple[GateDef, str | None] | None:
    """Return the gate a sub-stage's work is judged at (its exit gate).

    Args:
        stage: Sub-stage ID.
        defs: Gate definitions.

    Returns:
        ``(gate, partial)``: the gate that closes this stage, else the first
        gate in gate order that closes a later stage, with ``partial`` the
        stage (S1 feeds G1 in partial mode; S6 feeds G5, which closes S8,
        while S7 feeds G6, which closes it). None when no gate follows.
    """
    index = st.stage_index(stage)
    exact = next((gate for gate in defs if gate.closes == stage), None)
    if exact is not None:
        return exact, None
    later = [gate for gate in defs if st.stage_index(gate.closes) > index]
    if not later:
        return None
    return min(later, key=lambda g: gate_number(g.id)), stage


def stage_built(stage: str, defs: Sequence[GateDef]) -> bool:
    """Tell whether this plugin version can run a sub-stage.

    Args:
        stage: Sub-stage ID.
        defs: Gate definitions.

    Returns:
        True when a built gate closes this stage or a later one (S7 is built
        with G5, which closes S8, though its own exit gate G6 is not).
    """
    index = st.stage_index(stage)
    return any(is_built(gate) and st.stage_index(gate.closes) >= index for gate in defs)


def judging_gate(stage: str, defs: Sequence[GateDef]) -> GateDef | None:
    """Return the first built gate, in gate order, that closes this stage or a later one.

    Args:
        stage: Sub-stage ID.
        defs: Gate definitions.

    Returns:
        The gate that judges the stage's work in this plugin version (G5 for
        S6, S7 and S8), or None when no built gate follows.
    """
    index = st.stage_index(stage)
    built = [g for g in defs if is_built(g) and st.stage_index(g.closes) >= index]
    return min(built, key=lambda g: gate_number(g.id)) if built else None


# --------------------------------------------------------------------------
# Running checks
# --------------------------------------------------------------------------


def _in_scope(spec: checks.CheckSpec, stage_keys: set[str]) -> bool:
    """Return True when a check belongs to a partial run (it reads only stage artifacts)."""
    return spec.scoped or set(spec.reads) <= stage_keys


def run_gate(
    gate: GateDef,
    snap: checks.Snapshot,
    partial: str | None = None,
    registry: Mapping[str, checks.CheckSpec] = checks.REGISTRY,
) -> tuple[CheckResult, ...]:
    """Run a gate's checks.

    Args:
        gate: The gate.
        snap: Project snapshot.
        partial: Run only checks whose inputs belong to this sub-stage, with
            scoped checks limited to that stage's artifacts. The checks see
            the gate's ``params`` in ``snap.params`` and its ID in
            ``snap.gate``.
        registry: Check registry (injectable for tests).

    Returns:
        One result per check run, in gate order. Unknown check IDs fail; a
        check that raises fails with the exception text; an advisory check
        that misses passes with a ``warning:`` detail.
    """
    snap = replace(snap, params=MappingProxyType(dict(gate.params)), gate=gate.id)
    stage_files = set(snap.layout.stage_artifacts(partial)) if partial else set()
    stage_keys = set(snap.layout.keys_for_stage(partial)) if partial else set()
    scope = tuple(a for a in gate.artifacts if not partial or a in stage_files)
    results: list[CheckResult] = []
    for cid in gate.checks:
        spec = registry.get(cid)
        if spec is None:
            results.append(CheckResult(cid, False, f"unknown check '{cid}'"))
            continue
        if partial and not _in_scope(spec, stage_keys):
            continue
        try:
            passed, detail = spec.func(snap, scope)
        except Exception as exc:  # a broken check must not crash a hook
            passed, detail = False, f"check crashed: {type(exc).__name__}: {exc}"
        if spec.advisory and not passed:
            passed, detail = True, f"warning: {detail}"
        results.append(CheckResult(cid, passed, detail))
    return tuple(results)


def missing_artifacts(
    gate: GateDef,
    files: Mapping[str, str],
    partial: str | None = None,
    lay: layout.Layout = layout.LAYOUTS[1],
) -> tuple[str, ...]:
    """Return the gate artifacts that do not exist.

    Args:
        gate: The gate.
        files: Snapshot files.
        partial: Limit to the artifacts of this sub-stage.
        lay: The project's document layout (for the sub-stage's artifacts).

    Returns:
        Missing project-relative paths, in gate order; the tile files of an
        open-shuttle pilot (:data:`npu_harness.layout.PILOT_ONLY`) only when
        the project's pilot is one.
    """
    stage_files = set(lay.stage_artifacts(partial)) if partial else None
    needed = checks.required_artifacts(gate.artifacts, files)
    return tuple(a for a in needed if a not in files and (stage_files is None or a in stage_files))


def failing(results: Sequence[CheckResult]) -> tuple[CheckResult, ...]:
    """Return the failed results.

    Args:
        results: Check results.

    Returns:
        The failures.
    """
    return tuple(result for result in results if not result.passed)


def render_results(results: Sequence[CheckResult]) -> tuple[str, ...]:
    """Render results as ``✓ id: detail`` / ``✗ id: detail`` lines.

    Args:
        results: Check results.

    Returns:
        One line per result.
    """
    return tuple(f"{'✓' if r.passed else '✗'} {r.id}: {r.detail}" for r in results)


# --------------------------------------------------------------------------
# Decisions
# --------------------------------------------------------------------------


def apply_decision(
    state: st.State,
    gate: GateDef,
    decision: str,
    reviewer: str,
    mode: str,
    notes: str,
    results: Sequence[CheckResult],
    now: str,
    required: Sequence[str] = (),
    reopen: bool = False,
    configured_mode: str | None = None,
) -> tuple[st.State, GateRecord]:
    """Apply a gate decision.

    Args:
        state: Current state.
        gate: The gate decided.
        decision: ``pass``, ``fail`` or ``waive``.
        reviewer: Who decided.
        mode: ``auto``, ``review`` or ``approve``.
        notes: Free text; required for ``waive``.
        results: Fresh check results.
        now: ISO-8601 decision time.
        required: Earlier gates that must be passed or waived before this
            gate can pass or be waived (see :func:`entry_gates`).
        reopen: Allow re-deciding a gate that is not open (needs ``notes``).
        configured_mode: The gate's mode from ``gates.toml``; deciding in a
            weaker mode (``auto`` < ``review`` < ``approve``) needs ``notes``.

    Returns:
        The new state and the gate record to write.

    Raises:
        GateError: For a bad decision, mode or reviewer, a ``pass`` or
            ``waive`` before the earlier gates, a ``pass`` while a check
            fails, or a ``waive`` without notes.
    """
    if decision not in DECISIONS:
        raise GateError(f"decision must be one of {', '.join(DECISIONS)}, got {decision!r}")
    if mode not in MODES:
        raise GateError(f"mode must be one of {', '.join(MODES)}, got {mode!r}")
    if not reviewer.strip():
        raise GateError("a reviewer name is required")
    weaker = configured_mode in MODES and MODES.index(mode) < MODES.index(str(configured_mode))
    if weaker and not notes.strip():
        raise GateError(
            f"--mode {mode} is weaker than {gate.id}'s configured mode {configured_mode}; "
            "give --notes explaining why"
        )
    current = st.gate_state(state, gate.id)
    previous = current.status if current is not None else "open"
    if previous != "open" and not reopen:
        raise GateError(f"{gate.id} is already {previous}; re-deciding it needs --reopen --notes")
    if reopen and previous != "open" and not notes.strip():
        raise GateError("--reopen needs --notes explaining why the decision changes")
    blocking = [gid for gid in required if not st.is_passed(state, gid)]
    if decision != "fail" and blocking:
        raise GateError(f"{gate.id} cannot {decision} before {', '.join(blocking)} passes")
    failed = failing(results)
    if decision == "pass" and failed:
        reasons = "; ".join(f"{r.id}: {r.detail}" for r in failed)
        raise GateError(f"cannot pass {gate.id}: {len(failed)} checks fail: {reasons}")
    if decision == "waive" and not notes.strip():
        raise GateError(f"waiving {gate.id} requires --notes explaining the accepted risk")
    record_path = f".npu/gates/{gate.id}.json"
    new = st.set_gate(state, gate.id, st.GateState(DECISIONS[decision], mode, now, record_path))
    if decision in ("pass", "waive"):
        new = st.add_frozen(new, gate.freeze)
        if gate.next_stage:
            new = st.set_stage(new, st.later_stage(new.stage, gate.next_stage))
    reopened = previous if previous != "open" else None
    freeze = gate.freeze if decision in ("pass", "waive") else ()
    record = GateRecord(
        gate.id, decision, mode, reviewer.strip(), now, tuple(results), notes, {}, reopened, freeze
    )
    return new, record


def gate_number(gate_id: str) -> int:
    """Return the number of a gate ID (``"G12"`` -> 12).

    Args:
        gate_id: A gate ID.

    Returns:
        Its number.
    """
    return int(gate_id[1:])


def later_decided(state: st.State, gate_id: str) -> tuple[tuple[str, str], ...]:
    """Return the gates after ``gate_id`` that are already decided.

    Their decisions rest on the earlier gate, so re-deciding it with
    ``--reopen`` needs ``--cascade``, which reopens them too.

    Args:
        state: The state.
        gate_id: The gate being re-decided.

    Returns:
        ``(gate ID, status)`` pairs in gate order.
    """
    number = gate_number(gate_id)
    return tuple(
        (gid, gate.status)
        for gid, gate in state.gates
        if gate_number(gid) > number and gate.status != "open"
    )


def reopen_gates(state: st.State, gate_ids: Iterable[str]) -> st.State:
    """Set gates back to open (no decision, record or digest), keeping their mode.

    Args:
        state: The state.
        gate_ids: Gates to reopen.

    Returns:
        The updated state. Their record files stay on disk as history and are
        overwritten when the gate is decided again.
    """
    for gid in gate_ids:
        current = st.gate_state(state, gid)
        mode = current.mode if current is not None else "review"
        state = st.set_gate(state, gid, st.GateState("open", mode, None, None))
    return state


def with_hashes(record: GateRecord, hashes: Mapping[str, str]) -> GateRecord:
    """Return the record with the frozen-file hashes attached.

    Args:
        record: A gate record.
        hashes: Project-relative path to SHA-256 hex digest.

    Returns:
        A new record.
    """
    return replace(record, frozen_hashes=dict(sorted(hashes.items())))


def record_to_dict(record: GateRecord) -> dict[str, Any]:
    """Convert a gate record to JSON-ready data.

    Args:
        record: The record.

    Returns:
        Data matching ``schemas/gate-record.schema.json``.
    """
    return {
        "gate": record.gate,
        "decision": record.decision,
        "mode": record.mode,
        "reviewer": record.reviewer,
        "decided_at": record.decided_at,
        "checks": [{"id": r.id, "passed": r.passed, "detail": r.detail} for r in record.checks],
        "notes": record.notes,
        "freeze": list(record.freeze),
        "frozen_hashes": dict(record.frozen_hashes),
        "doc_versions": dict(record.doc_versions),
        **({"reopened_from": record.reopened_from} if record.reopened_from else {}),
        **({"git": dict(record.git)} if record.git is not None else {}),
        **({"tag": record.tag} if record.tag else {}),
    }
