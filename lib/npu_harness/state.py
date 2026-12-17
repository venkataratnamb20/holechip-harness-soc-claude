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
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any

from npu_harness import schema, tiles
from npu_harness.layout import LATEST_LAYOUT

SCHEMA_VERSION = 1
PROFILES: tuple[str, ...] = ("edge", "client", "datacenter", "embedded")
PDKS: tuple[str, ...] = ("sky130", "ihp-sg13g2", "gf180mcu", "other", "none")
DEFAULT_PROFILE = "edge"
DEFAULT_PDK = "sky130"
TRACKERS: tuple[str, ...] = ("markdown", "linear", "github")
CI_KINDS: tuple[str, ...] = ("github", "none")
EDA_VENDORS: tuple[str, ...] = ("synopsys", "cadence", "siemens", "undecided")
#: Tiny Tapeout tile notation (width x height in tiles): the Sky130 shapes, kept
#: for PDKs without a shuttle. Each PDK's own shapes are in :mod:`npu_harness.tiles`.
TILE_SIZES: tuple[str, ...] = tiles.FALLBACK
_SHUTTLE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$")
_AREA = re.compile(r"^(\d+(?:\.\d+)?)mm2$")
FLOWS: tuple[str, ...] = ("open",)
PILOTS: tuple[str, ...] = ("open-shuttle", "fpga", "commercial-shuttle", "none")
BUSINESS_MODELS: tuple[str, ...] = (
    "commercial",
    "open-source",
    "academic",
    "internal",
    "ip-licensing",
)
DEFAULT_PILOT = "open-shuttle"
DEFAULT_BUSINESS_MODEL = "commercial"
STAGES: tuple[str, ...] = tuple(f"S{n}" for n in range(17))
PASSED_STATUSES = frozenset({"passed", "waived"})
#: The design sub-stages of main stage 3 (Phase 3 contract §6): S6 RTL, S7
#: verification (starts in stage 3, closes at G6) and S8 DFT. Their commands may
#: run together, and S7 and S8 start only after S6 has begun.
DESIGN_STAGES: tuple[str, ...] = ("S6", "S7", "S8")
_PREREQUISITES: Mapping[str, str] = MappingProxyType({"S7": "S6", "S8": "S6"})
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
class Tile:
    """Pilot tile size and shuttle slots.

    Attributes:
        mode: ``estimate`` (suggest a size from the SoC) or ``fixed``.
        tiles: Tiny Tapeout notation such as ``2x2`` (fixed mode).
        area_mm2: Fixed area in mm² (fixed mode, instead of ``tiles``).
        slots: Shuttle slots, or None when not set.
    """

    mode: str
    tiles: str | None = None
    area_mm2: float | None = None
    slots: int | None = None


#: The default tile setting: estimate the size from the SoC.
ESTIMATE = Tile("estimate")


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
        business_model: ``commercial``, ``open-source``, ``academic``,
            ``internal`` or ``ip-licensing`` (licensed IP: fees and royalties).
        shuttle: Chosen shuttle (free text such as ``tinytapeout-sky130``), or
            None until S1 chooses it.
        tile: Pilot tile size and shuttle slots.
        tracker: ``markdown``, ``linear`` or ``github``.
        automotive: Whether the automotive profile (ISO 26262, AEC-Q100) is on.
        ci: ``github`` or ``none``.
        eda_vendor: ``synopsys``, ``cadence``, ``siemens`` or ``undecided``.
        layout_version: Document layout (``1`` or ``2``; a state without the
            field is layout 1).
        stage_as_of: ``(stage, YYYY-MM-DD)`` pairs in stage order: the date a
            stage's research is pinned to when it differs from ``as_of`` (a
            live project whose S4 runs after the concept date). A stage
            without one uses ``as_of`` (:func:`as_of_for`).
        begun: ``(stage, ISO-8601 time)`` pairs in stage order: when each
            design sub-stage (:data:`DESIGN_STAGES`) was first begun.
        running: The design-stage commands running together, in the order
            they were (re)begun; ``active`` is the last of them while it is a
            design stage. Empty outside main stage 3.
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
    shuttle: str | None = None
    tile: Tile = field(default_factory=lambda: ESTIMATE)
    tracker: str = "markdown"
    automotive: bool = False
    ci: str = "github"
    eda_vendor: str = "undecided"
    layout_version: int = 1
    stage_as_of: tuple[tuple[str, str], ...] = ()
    begun: tuple[tuple[str, str], ...] = ()
    running: tuple[Active, ...] = ()


# --------------------------------------------------------------------------
# Tile size
# --------------------------------------------------------------------------


def parse_tile(text: str) -> Tile:
    """Parse ``--tile``: ``estimate``, a tile size such as ``2x2``, or ``<n>mm2``.

    Any shape some Tiny Tapeout shuttle offers parses; whether the project's
    PDK offers it is checked with :func:`tile_pdk_problem`.

    Args:
        text: The option value.

    Returns:
        The tile setting (without slots).

    Raises:
        ValueError: For anything else, or a non-positive area.
    """
    if text == "estimate":
        return Tile("estimate")
    if text in tiles.ALL_SHAPES:
        return Tile("fixed", tiles=text)
    match = _AREA.match(text)
    if match and float(match.group(1)) > 0:
        return Tile("fixed", area_mm2=float(match.group(1)))
    sizes = ", ".join(tiles.ALL_SHAPES)
    raise ValueError(f"invalid tile '{text}': use estimate, one of {sizes}, or <n>mm2")


def tile_pdk_problem(pdk: str, tile: Tile) -> str | None:
    """Check a fixed tile size against the shapes the PDK's shuttle offers.

    Args:
        pdk: PDK name.
        tile: The tile setting.

    Returns:
        None for estimate mode, an area or an offered shape; else the problem.
    """
    return tiles.check(pdk, tile.tiles) if tile.tiles else None


def describe_tile(tile: Tile) -> str:
    """Describe a tile setting for people.

    Args:
        tile: The setting.

    Returns:
        For example ``estimate``, ``2x2 tiles`` or ``0.5 mm2, 1 slot``.
    """
    size = tile.tiles and f"{tile.tiles} tiles" or tile.area_mm2 and f"{tile.area_mm2:g} mm2"
    text = size or "estimate"
    if tile.slots is not None:
        text += f", {tile.slots} slot{'s' if tile.slots != 1 else ''}"
    return text


def tile_to_dict(tile: Tile) -> dict[str, Any]:
    """Convert a tile setting to ``state.json`` data (unset fields left out).

    Args:
        tile: The setting.

    Returns:
        JSON-ready data.
    """
    return {k: v for k, v in dataclasses.asdict(tile).items() if v is not None}


def tile_problems(data: Any) -> tuple[str, ...]:
    """Check the rules of a tile object that the schema cannot express.

    Args:
        data: The ``tile`` value of ``state.json``.

    Returns:
        Problems; empty when ``fixed`` has exactly one of ``tiles`` and
        ``area_mm2`` and ``estimate`` has neither.
    """
    if not isinstance(data, dict):
        return ()
    sizes = sum(key in data for key in ("tiles", "area_mm2"))
    if data.get("mode") == "fixed" and sizes != 1:
        return ("$.tile: fixed mode needs exactly one of 'tiles' and 'area_mm2'",)
    if data.get("mode") == "estimate" and sizes:
        return ("$.tile: estimate mode takes no 'tiles' or 'area_mm2'",)
    return ()


def plain_value(value: Any) -> Any:
    """Return a state value as JSON-ready data (a tile becomes a dict).

    Args:
        value: A state field value.

    Returns:
        The JSON-ready value.
    """
    return tile_to_dict(value) if isinstance(value, Tile) else value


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
    shuttle: str | None = None,
    tile: Tile | None = None,
    tracker: str = "markdown",
    automotive: bool = False,
    ci: str = "github",
    eda_vendor: str = "undecided",
    layout_version: int = LATEST_LAYOUT,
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
        shuttle: Chosen shuttle, or None.
        tile: Pilot tile size and slots (None: estimate).
        tracker: Issue tracker.
        automotive: Automotive profile on or off.
        ci: CI kind.
        eda_vendor: Preferred EDA vendor.
        layout_version: Document layout; new projects use the latest.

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
        shuttle,
        tile or ESTIMATE,
        tracker,
        automotive,
        ci,
        eda_vendor,
        layout_version,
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
        JSON-ready data in the contract's key order; ``stage_as_of`` and
        ``begun`` only when set, so older states are written unchanged.
    """
    stage_dates = {"stage_as_of": dict(state.stage_as_of)} if state.stage_as_of else {}
    begun = {"begun": dict(state.begun)} if state.begun else {}
    if state.running:
        begun["running"] = [dataclasses.asdict(run) for run in state.running]
    return {
        "schema_version": state.schema_version,
        "project": state.project,
        "profile": state.profile,
        "pdk": state.pdk,
        "flow": state.flow,
        "as_of": state.as_of,
        **stage_dates,
        "pilot": state.pilot,
        "business_model": state.business_model,
        "shuttle": state.shuttle,
        "tile": tile_to_dict(state.tile),
        "tracker": state.tracker,
        "automotive": state.automotive,
        "ci": state.ci,
        "eda_vendor": state.eda_vendor,
        "layout_version": state.layout_version,
        "stage": state.stage,
        "active": dataclasses.asdict(state.active) if state.active else None,
        **begun,
        "gates": {gid: _gate_to_dict(gate) for gid, gate in state.gates},
        "frozen": list(state.frozen),
        "eco": [{**dataclasses.asdict(eco), "paths": list(eco.paths)} for eco in state.eco],
    }


def state_from_dict(data: Mapping[str, Any]) -> State:
    """Build a state from schema-valid ``state.json`` data.

    Fields added after schema version 1 was first written (``as_of``,
    ``pilot``, ``business_model``, ``shuttle``, ``tile``, ``tracker``,
    ``automotive``, ``ci``, ``eda_vendor``, ``layout_version``,
    ``stage_as_of``, ``begun``) take their defaults when absent; a missing
    ``layout_version`` means layout 1.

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
        data.get("shuttle"),
        Tile(**data["tile"]) if "tile" in data else ESTIMATE,
        data.get("tracker", "markdown"),
        data.get("automotive", False),
        data.get("ci", "github"),
        data.get("eda_vendor", "undecided"),
        data.get("layout_version", 1),
        _in_stage_order(data.get("stage_as_of", {}).items()),
        _in_stage_order(data.get("begun", {}).items()),
        tuple(Active(**run) for run in data.get("running", [])),
    )


def _calendar_date(value: str) -> bool:
    """Return True for a real calendar date written ``YYYY-MM-DD``."""
    try:
        return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)) and bool(
            dt.date.fromisoformat(value)
        )
    except ValueError:
        return False


def _in_stage_order(pairs: Iterable[tuple[str, str]]) -> tuple[tuple[str, str], ...]:
    """Return ``(stage, date)`` pairs sorted by stage number."""
    return tuple(sorted(pairs, key=lambda pair: stage_index(pair[0])))


def as_of_for(state: State, stage: str) -> str | None:
    """Return the as-of date a stage's research is pinned to.

    Args:
        state: The state.
        stage: A sub-stage such as ``S4``.

    Returns:
        The stage's own as-of date when recorded, else the project's
        ``as_of`` (None when neither is set).
    """
    return dict(state.stage_as_of).get(stage) or state.as_of


def as_of_for_data(data: Mapping[str, Any], stage: str) -> str | None:
    """Return the as-of date of a stage from raw ``state.json`` data.

    The gate checks read the state file without validating it, so malformed
    fields are ignored rather than raised.

    Args:
        data: Parsed ``state.json`` (possibly invalid).
        stage: A sub-stage such as ``S4``.

    Returns:
        The stage's own date when it is a non-empty text, else ``as_of`` when
        that is a non-empty text, else None.
    """
    dates = data.get("stage_as_of")
    own = dates.get(stage) if isinstance(dates, Mapping) else None
    if isinstance(own, str) and own:
        return own
    project = data.get("as_of")
    return project if isinstance(project, str) and project else None


def set_stage_as_of(
    state: State, stage: str, date: str | None, today: str, exit_gate: str | None = None
) -> State:
    """Record, replace or (with ``date`` None) clear a stage's as-of date.

    Args:
        state: The state.
        stage: ``S0`` to ``S16``.
        date: ``YYYY-MM-DD``, or None to fall back to the project's ``as_of``.
        today: Today's date ``YYYY-MM-DD``; a stage cannot be pinned later.
        exit_gate: The gate that closes the stage; once it is passed or
            waived the date is fixed.

    Returns:
        The updated state, its stage dates in stage order.

    Raises:
        StateError: For an unknown stage, a closed stage, a malformed date, a
            date before the project's ``as_of`` or after today.
    """
    stage_index(stage)
    if exit_gate is not None and is_passed(state, exit_gate):
        raise StateError(
            f"{stage} is closed: its exit gate {exit_gate} has passed; its as-of date is fixed"
        )
    dates = {name: value for name, value in state.stage_as_of if name != stage}
    if date is not None:
        if not _calendar_date(date):
            raise StateError(f"the as-of date of {stage} must be a date YYYY-MM-DD, got '{date}'")
        if state.as_of and date < state.as_of:
            raise StateError(
                f"{stage} cannot be pinned to {date}, before the project's as_of {state.as_of}"
            )
        if date > today:
            raise StateError(f"{stage} cannot be pinned to {date}, after today ({today})")
        dates[stage] = date
    return dataclasses.replace(state, stage_as_of=_in_stage_order(dates.items()))


def validate_state_data(data: Any, plugin_root: Path) -> tuple[str, ...]:
    """Validate parsed ``state.json`` data against ``schemas/state.schema.json``.

    Args:
        data: Parsed JSON.
        plugin_root: Plugin root holding ``schemas/``.

    Returns:
        Schema errors, then tile rules the schema cannot express; empty when
        valid.
    """
    problems = schema.validate(data, schema.load_schema("state", plugin_root))
    tile = data.get("tile") if isinstance(data, dict) else None
    return tuple(problems) + tile_problems(tile)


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


def prerequisite(stage: str) -> str | None:
    """Return the sub-stage that must have begun before a stage can start.

    Args:
        stage: A sub-stage.

    Returns:
        ``S6`` for S7 and S8 (verification and DFT start with the RTL), else
        None.
    """
    return _PREREQUISITES.get(stage)


def concurrent(running: str, starting: str) -> bool:
    """Tell whether two sub-stages' commands may run together.

    Args:
        running: The sub-stage of the active command.
        starting: The sub-stage being begun.

    Returns:
        True when both are design sub-stages (:data:`DESIGN_STAGES`).
    """
    return running in DESIGN_STAGES and starting in DESIGN_STAGES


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
    after: str | None = None,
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
        after: A sub-stage that must have begun first (:func:`prerequisite`).

    Returns:
        The state with ``active`` set to the command and ``stage`` moved
        forward (never back). Re-running the command that is already active
        resumes it and keeps its start time. Design sub-stages may run
        together (:func:`concurrent`): beginning one while another is active
        adds it to ``running`` and makes it the active (latest begun)
        command; a design stage already running resumes with its start time;
        ``begun`` keeps the first start of each.

    Raises:
        StateError: For an unknown or unbuilt stage, a closed stage, a
            malformed command, another active command (outside the design
            sub-stages), an entry gate that is not passed, or a prerequisite
            stage that has not begun.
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
    switching = active is not None and active.command != command
    if switching and not concurrent(active.stage, stage):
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
    begun = dict(state.begun)
    if after is not None and after not in begun:
        raise StateError(
            f"{stage} cannot start before {after} has begun; begin {after} with its command first"
        )
    started = active.started_at if active is not None and not switching else now
    known = next((r for r in state.running if r.command == command), None)
    started = known.started_at if known is not None else started
    running = state.running
    if stage in DESIGN_STAGES:
        begun.setdefault(stage, now)
        others = tuple(r for r in running if r.stage != stage)
        running = (*others, Active(stage, command, started))
    return dataclasses.replace(
        state,
        active=Active(stage, command, started),
        stage=later_stage(state.stage, stage),
        begun=_in_stage_order(begun.items()),
        running=running,
    )


def end(state: State, stage: str | None = None) -> State:
    """End a running stage command.

    Args:
        state: The state.
        stage: The sub-stage to end; None ends the one running command.

    Returns:
        Without ``stage``: the state with nothing running. With ``stage``: the
        state without that command; when it was the active one, the design
        command (re)begun most recently among those left becomes active.

    Raises:
        StateError: Without ``stage`` while several design stages run
            together (the message lists them), or for a ``stage`` that is not
            running.
    """
    if stage is None:
        if len(state.running) > 1:
            listed = ", ".join(f"{r.stage} ({r.command})" for r in state.running)
            raise StateError(
                f"several design stages are running: {listed}; end one with "
                f"`npu-state end {state.running[-1].stage}`"
            )
        return dataclasses.replace(state, active=None, running=())
    current = state.active is not None and state.active.stage == stage
    if not current and all(r.stage != stage for r in state.running):
        raise StateError(f"{stage} is not running")
    left = tuple(r for r in state.running if r.stage != stage)
    active = (left[-1] if left else None) if current else state.active
    return dataclasses.replace(state, active=active, running=left)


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


def _one_of(values: tuple[Any, ...]) -> Callable[[Any], str | None]:
    """Build a validator that accepts only the listed values."""

    def check(value: Any) -> str | None:
        """Explain why a value is not allowed, or return None."""
        shown = ", ".join(str(v) for v in values)
        return None if value in values else f"must be one of {shown}, got '{value}'"

    return check


def _shuttle_check(value: Any) -> str | None:
    """Accept a shuttle name: 1-64 letters, digits, ``.``, ``_``, ``+`` or ``-``."""
    if isinstance(value, str) and _SHUTTLE.match(value):
        return None
    return f"must be 1-64 letters, digits, '.', '_', '+' or '-' (no spaces), got '{value}'"


def _flag_check(value: Any) -> str | None:
    """Accept True or False only (not 1, 0 or text)."""
    return None if isinstance(value, bool) else f"must be one of True, False, got '{value}'"


def _tile_check(value: Any) -> str | None:
    """Accept a :class:`Tile`."""
    return None if isinstance(value, Tile) else f"must be a tile setting, got '{value}'"


def _date_check(value: Any) -> str | None:
    """Accept a ``YYYY-MM-DD`` text (the CLI checks that it is a real date)."""
    ok = isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)
    return None if ok else f"must be a date YYYY-MM-DD, got '{value}'"


#: Fields ``npu-state set`` may change, with their validators (not
#: ``layout_version``: moving documents between layouts is not supported).
AMENDABLE: Mapping[str, Callable[[Any], str | None]] = MappingProxyType(
    {
        "profile": _one_of(PROFILES),
        "pdk": _one_of(PDKS),
        "pilot": _one_of(PILOTS),
        "business_model": _one_of(BUSINESS_MODELS),
        "as_of": _date_check,
        "shuttle": _shuttle_check,
        "tile": _tile_check,
        "tracker": _one_of(TRACKERS),
        "automotive": _flag_check,
        "ci": _one_of(CI_KINDS),
        "eda_vendor": _one_of(EDA_VENDORS),
    }
)


def amend(
    state: State, values: Mapping[str, Any], lock_gate: str = "G1"
) -> tuple[State, dict[str, tuple[Any, Any]]]:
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
        problem = AMENDABLE[name](value)
        if problem:
            raise StateError(f"'{name}' {problem}")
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
