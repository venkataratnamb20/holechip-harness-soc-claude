"""Project state: ``.npu/state.json`` as immutable values (contract section 5).

The state records the current sub-stage, the running stage command, every
gate's status, the frozen globs and the engineering change orders (ECOs). All
transitions are pure functions that return a new :class:`State`; only
:func:`read_state`, :func:`write_state` and :func:`init_project` touch disk.
This module does not read ``gates.toml``: callers pass the gate list and the
entry gates a stage needs, which keeps it free of import cycles.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import os
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from npu_harness import schema

SCHEMA_VERSION = 1
PROFILES: tuple[str, ...] = ("edge", "client", "datacenter", "embedded")
PDKS: tuple[str, ...] = ("ihp-sg13g2", "gf180mcu", "sky130", "other", "none")
FLOWS: tuple[str, ...] = ("open",)
PILOTS: tuple[str, ...] = ("open-shuttle", "fpga", "commercial-shuttle", "none")
BUSINESS_MODELS: tuple[str, ...] = ("commercial", "open-source", "academic", "internal")
DEFAULT_PILOT = "open-shuttle"
DEFAULT_BUSINESS_MODEL = "commercial"
STAGES: tuple[str, ...] = tuple(f"S{n}" for n in range(17))
PASSED_STATUSES = frozenset({"passed", "waived"})
_COMMAND = re.compile(r"^/npu:[a-z][a-z0-9-]*$")
_STAGE = re.compile(r"^S(\d+)$")


class StateError(Exception):
    """Raised when a state transition or state file is invalid."""


@dataclass(frozen=True)
class GateState:
    """Status of one gate inside ``state.json``.

    Attributes:
        status: ``open``, ``passed``, ``failed`` or ``waived``.
        mode: ``auto``, ``review`` or ``approve``.
        decided_at: ISO-8601 UTC time of the decision, or None.
        record: Path of the gate record (``.npu/gates/G<n>.json``), or None.
        frozen_digest: SHA-256 over the record's ``freeze`` and
            ``frozen_hashes`` (see :func:`npu_harness.integrity.record_digest`),
            written by ``npu-gate record`` and ``npu-state eco close``; None for
            open or failed gates and for states written before the field existed.
    """

    status: str
    mode: str
    decided_at: str | None
    record: str | None
    frozen_digest: str | None = None


@dataclass(frozen=True)
class Active:
    """The stage command that is running.

    Attributes:
        stage: Sub-stage, for example ``S1``.
        command: Slash command, for example ``/npu:concept``.
        started_at: ISO-8601 UTC start time.
    """

    stage: str
    command: str
    started_at: str


@dataclass(frozen=True)
class Eco:
    """An engineering change order that unlocks frozen paths.

    Attributes:
        id: ``ECO-NNN``.
        paths: Paths or globs the ECO covers.
        status: ``open`` or ``closed``.
        reason: Why the change is needed.
    """

    id: str
    paths: tuple[str, ...]
    status: str
    reason: str


@dataclass(frozen=True)
class State:
    """The whole project state.

    Attributes:
        schema_version: Always 1.
        project: Project name.
        profile: ``edge``, ``client`` or ``datacenter``.
        pdk: Process design kit name.
        flow: Tool flow (``open``).
        stage: Current sub-stage ``S0`` to ``S16``.
        active: The running stage command, or None.
        gates: Ordered ``(gate_id, GateState)`` pairs.
        frozen: Frozen globs, relative to the project root.
        eco: Engineering change orders.
        as_of: Concept date ``YYYY-MM-DD`` that research is pinned to, or None
            for a state written before the field existed.
        pilot: How the first silicon is proven: ``open-shuttle``, ``fpga``,
            ``commercial-shuttle`` or ``none``.
        business_model: ``commercial``, ``open-source``, ``academic`` or
            ``internal``.
    """

    schema_version: int
    project: str
    profile: str
    pdk: str
    flow: str
    stage: str
    active: Active | None
    gates: tuple[tuple[str, GateState], ...]
    frozen: tuple[str, ...]
    eco: tuple[Eco, ...]
    as_of: str | None = None
    pilot: str = DEFAULT_PILOT
    business_model: str = DEFAULT_BUSINESS_MODEL


# --------------------------------------------------------------------------
# Construction and conversion
# --------------------------------------------------------------------------


def new_state(
    project: str,
    profile: str,
    pdk: str,
    flow: str,
    gate_modes: Iterable[tuple[str, str]],
    *,
    as_of: str | None = None,
    pilot: str = DEFAULT_PILOT,
    business_model: str = DEFAULT_BUSINESS_MODEL,
) -> State:
    """Create the initial state: stage S0, every gate open.

    Args:
        project: Project name.
        profile: Product profile.
        pdk: PDK name.
        flow: Tool flow.
        gate_modes: ``(gate_id, mode)`` pairs in gate order.
        as_of: Concept date ``YYYY-MM-DD``.
        pilot: Pilot kind.
        business_model: Business model.

    Returns:
        The new state.
    """
    gates = tuple((gid, GateState("open", mode, None, None)) for gid, mode in gate_modes)
    return State(
        SCHEMA_VERSION,
        project,
        profile,
        pdk,
        flow,
        "S0",
        None,
        gates,
        (),
        (),
        as_of,
        pilot,
        business_model,
    )


def _gate_to_dict(gate: GateState) -> dict[str, Any]:
    """Convert a gate status, leaving out an unset ``frozen_digest``."""
    data = dataclasses.asdict(gate)
    return data if gate.frozen_digest else {k: v for k, v in data.items() if k != "frozen_digest"}


def state_to_dict(state: State) -> dict[str, Any]:
    """Convert a state to ``state.json`` data.

    Args:
        state: The state.

    Returns:
        JSON-ready data in the contract's key order.
    """
    return {
        "schema_version": state.schema_version,
        "project": state.project,
        "profile": state.profile,
        "pdk": state.pdk,
        "flow": state.flow,
        "as_of": state.as_of,
        "pilot": state.pilot,
        "business_model": state.business_model,
        "stage": state.stage,
        "active": dataclasses.asdict(state.active) if state.active else None,
        "gates": {gid: _gate_to_dict(gate) for gid, gate in state.gates},
        "frozen": list(state.frozen),
        "eco": [{**dataclasses.asdict(eco), "paths": list(eco.paths)} for eco in state.eco],
    }


def state_from_dict(data: Mapping[str, Any]) -> State:
    """Build a state from schema-valid ``state.json`` data.

    Fields added after schema version 1 was first written (``as_of``,
    ``pilot``, ``business_model``) take their defaults when absent.

    Args:
        data: Parsed JSON that passed :func:`validate_state_data`.

    Returns:
        The state.
    """
    active = data["active"]
    return State(
        data["schema_version"],
        data["project"],
        data["profile"],
        data["pdk"],
        data["flow"],
        data["stage"],
        Active(**active) if active else None,
        tuple((gid, GateState(**gate)) for gid, gate in data["gates"].items()),
        tuple(data["frozen"]),
        tuple(Eco(e["id"], tuple(e["paths"]), e["status"], e["reason"]) for e in data["eco"]),
        data.get("as_of"),
        data.get("pilot", DEFAULT_PILOT),
        data.get("business_model", DEFAULT_BUSINESS_MODEL),
    )


def validate_state_data(data: Any, plugin_root: Path) -> tuple[str, ...]:
    """Validate parsed ``state.json`` data against ``schemas/state.schema.json``.

    Args:
        data: Parsed JSON.
        plugin_root: Plugin root holding ``schemas/``.

    Returns:
        Schema errors; empty when valid.
    """
    return schema.validate(data, schema.load_schema("state", plugin_root))


def format_timestamp(moment: dt.datetime) -> str:
    """Format a time as ISO-8601 UTC with second precision.

    Args:
        moment: A timezone-aware time.

    Returns:
        For example ``2026-12-14T10:00:00Z``.
    """
    return moment.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------
# Queries
# --------------------------------------------------------------------------


def stage_index(stage: str) -> int:
    """Return the number of a sub-stage.

    Args:
        stage: ``S0`` to ``S16``.

    Returns:
        The number.

    Raises:
        StateError: If the stage is not ``S0`` to ``S16``.
    """
    match = _STAGE.match(stage)
    if not match or stage not in STAGES:
        raise StateError(f"unknown stage '{stage}' (expected S0 to S16)")
    return int(match.group(1))


def later_stage(current: str, other: str) -> str:
    """Return whichever sub-stage comes later.

    Args:
        current: A sub-stage.
        other: Another sub-stage.

    Returns:
        The later one (``current`` on a tie).
    """
    return other if stage_index(other) > stage_index(current) else current


def gate_state(state: State, gate_id: str) -> GateState | None:
    """Return a gate's status entry.

    Args:
        state: The state.
        gate_id: For example ``G1``.

    Returns:
        The entry, or None for an unknown gate.
    """
    return dict(state.gates).get(gate_id)


def is_passed(state: State, gate_id: str) -> bool:
    """Return True when a gate is passed or waived.

    Args:
        state: The state.
        gate_id: For example ``G1``.

    Returns:
        Whether the gate no longer blocks later stages.
    """
    gate = gate_state(state, gate_id)
    return gate is not None and gate.status in PASSED_STATUSES


def next_open_gate(state: State) -> str | None:
    """Return the first gate, in gate order, that is not passed or waived.

    Args:
        state: The state.

    Returns:
        The gate ID, or None when every gate is closed.
    """
    return next((gid for gid, _ in state.gates if not is_passed(state, gid)), None)


# --------------------------------------------------------------------------
# Transitions
# --------------------------------------------------------------------------


def begin(
    state: State,
    stage: str,
    command: str,
    now: str,
    required: Sequence[str],
    exit_gate: str | None = None,
    built: bool = True,
) -> State:
    """Start (or resume) a stage command.

    Args:
        state: The state.
        stage: Sub-stage the command works on.
        command: Slash command, for example ``/npu:concept``.
        now: ISO-8601 start time.
        required: Entry gates that must be passed or waived first.
        exit_gate: The gate that judges this stage's work; a stage whose exit
            gate has passed is closed.
        built: False when this plugin version has no checks for the stage.

    Returns:
        The state with ``active`` set and ``stage`` moved forward (never back).
        Re-running the command that is already active resumes it and keeps its
        start time.

    Raises:
        StateError: For an unknown or unbuilt stage, a closed stage, a
            malformed command, another active command, or an entry gate that is
            not passed.
    """
    stage_index(stage)
    if not _COMMAND.match(command):
        raise StateError(f"command '{command}' must look like /npu:<name>")
    if not built:
        raise StateError(f"{stage} is not built in this plugin version")
    if exit_gate is not None and is_passed(state, exit_gate):
        raise StateError(
            f"{stage} is closed: its exit gate {exit_gate} has passed; later changes need an ECO"
        )
    active = state.active
    if active is not None and active.command != command:
        raise StateError(
            f"{active.command} ({active.stage}) is running since {active.started_at}; "
            "finish it or run `npu-state end` first"
        )
    blocking = [gid for gid in required if not is_passed(state, gid)]
    if blocking:
        details = ", ".join(
            f"{gid} ({(gate_state(state, gid) or GateState('unknown', '', None, None)).status})"
            for gid in blocking
        )
        raise StateError(f"{stage} cannot start: entry gate not passed: {details}")
    started = active.started_at if active is not None else now
    return dataclasses.replace(
        state,
        active=Active(stage, command, started),
        stage=later_stage(state.stage, stage),
    )


def end(state: State) -> State:
    """Clear the running stage command.

    Args:
        state: The state.

    Returns:
        The state with ``active`` set to None.
    """
    return dataclasses.replace(state, active=None)


def set_stage(state: State, stage: str) -> State:
    """Set the current sub-stage.

    Args:
        state: The state.
        stage: ``S0`` to ``S16``.

    Returns:
        The updated state.
    """
    stage_index(stage)
    return dataclasses.replace(state, stage=stage)


def set_gate(state: State, gate_id: str, gate: GateState) -> State:
    """Replace (or append) one gate's status.

    Args:
        state: The state.
        gate_id: For example ``G1``.
        gate: The new status entry.

    Returns:
        The updated state.
    """
    gates = dict(state.gates)
    gates[gate_id] = gate
    return dataclasses.replace(state, gates=tuple(gates.items()))


def add_frozen(state: State, globs: Iterable[str]) -> State:
    """Append frozen globs, skipping ones already present.

    Args:
        state: The state.
        globs: Globs to freeze.

    Returns:
        The updated state.
    """
    return dataclasses.replace(state, frozen=tuple(dict.fromkeys((*state.frozen, *globs))))


def open_eco(state: State, paths: Sequence[str], reason: str) -> tuple[State, Eco]:
    """Open an ECO that unlocks the given paths.

    Args:
        state: The state.
        paths: Paths or globs to unlock.
        reason: Why the change is needed.

    Returns:
        The updated state and the new ECO (numbered ``ECO-NNN``).

    Raises:
        StateError: Without paths or without a reason.
    """
    if not paths:
        raise StateError("an ECO needs at least one --path")
    if not reason.strip():
        raise StateError("an ECO needs a --reason")
    eco = Eco(f"ECO-{len(state.eco) + 1:03d}", tuple(paths), "open", reason.strip())
    return dataclasses.replace(state, eco=(*state.eco, eco)), eco


def close_eco(state: State, eco_id: str) -> State:
    """Close an ECO.

    Args:
        state: The state.
        eco_id: ``ECO-NNN``.

    Returns:
        The updated state.

    Raises:
        StateError: If no ECO has that ID.
    """
    if eco_id not in {eco.id for eco in state.eco}:
        raise StateError(f"no ECO with ID {eco_id}")
    ecos = tuple(
        dataclasses.replace(eco, status="closed") if eco.id == eco_id else eco for eco in state.eco
    )
    return dataclasses.replace(state, eco=ecos)


# --------------------------------------------------------------------------
# File I/O
# --------------------------------------------------------------------------


def state_path(project_dir: Path) -> Path:
    """Return the path of ``.npu/state.json``.

    Args:
        project_dir: Project root.

    Returns:
        The state file path.
    """
    return project_dir / ".npu" / "state.json"


def has_state(project_dir: Path) -> bool:
    """Return True when the directory is an npu project.

    Args:
        project_dir: Project root.

    Returns:
        Whether ``.npu/state.json`` exists.
    """
    return state_path(project_dir).is_file()


def read_state(project_dir: Path, plugin_root: Path) -> State:
    """Read and validate ``.npu/state.json``.

    Args:
        project_dir: Project root.
        plugin_root: Plugin root holding ``schemas/``.

    Returns:
        The state.

    Raises:
        StateError: If the file is missing, unreadable, not JSON, or fails the
            schema.
    """
    path = state_path(project_dir)
    if not path.is_file():
        raise StateError(f"no .npu/state.json in {project_dir}; run `npu-state init` first")
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise StateError(f"cannot read {path}: {exc}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise StateError(f"{path} is not valid JSON: {exc}") from exc
    problems = validate_state_data(data, plugin_root)
    if problems:
        raise StateError(f"{path} fails the state schema: " + "; ".join(problems[:5]))
    return state_from_dict(data)


def write_state(project_dir: Path, state: State) -> Path:
    """Write ``.npu/state.json`` atomically (temporary file, then rename).

    Args:
        project_dir: Project root.
        state: The state to write.

    Returns:
        The state file path.
    """
    path = state_path(project_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(state_to_dict(state), indent=2) + "\n", encoding="utf-8")
    os.replace(temp, path)
    return path


def init_project(project_dir: Path, state: State, force: bool) -> Path:
    """Create ``.npu/`` with ``gates/``, ``eco/``, ``logs/`` and the state file.

    Args:
        project_dir: Project root.
        state: The initial state.
        force: Overwrite an existing state file.

    Returns:
        The state file path.

    Raises:
        StateError: If a state file exists and ``force`` is False.
    """
    if has_state(project_dir) and not force:
        raise StateError(f"{state_path(project_dir)} exists; use --force to overwrite")
    for sub in ("gates", "eco", "logs"):
        (project_dir / ".npu" / sub).mkdir(parents=True, exist_ok=True)
    return write_state(project_dir, state)


#: Fields ``npu-state set`` may change, with their allowed values (None: a date).
AMENDABLE: Mapping[str, tuple[str, ...] | None] = MappingProxyType(
    {
        "pdk": PDKS,
        "pilot": PILOTS,
        "business_model": BUSINESS_MODELS,
        "profile": PROFILES,
        "as_of": None,
    }
)


def amend(
    state: State, values: Mapping[str, str], lock_gate: str = "G1"
) -> tuple[State, dict[str, tuple[str | None, str]]]:
    """Change the concept's fixed choices while the gate that fixes them is open.

    Args:
        state: The state.
        values: Field name (see :data:`AMENDABLE`) to new value.
        lock_gate: Once this gate is passed or waived the choices are fixed
            (G1, concept approval, by default).

    Returns:
        The new state and ``field -> (old, new)`` for the values that changed.

    Raises:
        StateError: For an unknown field or value, or when ``lock_gate`` is
            already passed or waived.
    """
    for name, value in values.items():
        if name not in AMENDABLE:
            raise StateError(f"cannot amend '{name}': only {', '.join(AMENDABLE)} can change")
        allowed = AMENDABLE[name]
        if allowed is not None and value not in allowed:
            raise StateError(f"'{name}' must be one of {', '.join(allowed)}, got '{value}'")
    gate = gate_state(state, lock_gate)
    if gate is not None and gate.status in ("passed", "waived"):
        raise StateError(
            f"{lock_gate} is {gate.status}: the concept's {', '.join(values)} is fixed now; "
            f"changing it needs the user to reopen {lock_gate} "
            f"(npu-gate record {lock_gate} --reopen --cascade --notes ...)"
        )
    changes = {
        name: (getattr(state, name), value)
        for name, value in values.items()
        if getattr(state, name) != value
    }
    new = dataclasses.replace(state, **{name: new for name, (_, new) in changes.items()})
    return new, changes
