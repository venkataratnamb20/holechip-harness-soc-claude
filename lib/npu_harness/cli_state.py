"""``npu-state``: create and inspect the project state, run the tool doctor.

Subcommands (contract section 7):

* ``init --project NAME [--profile] [--pdk] [--flow] [--as-of YYYY-MM-DD]
  [--pilot] [--business-model] [--force]``
* ``show [--json]``
* ``context [--hook]`` (SessionStart and FileChanged hooks)
* ``set [--pdk] [--pilot] [--business-model] [--as-of] [--profile]``: amend
  the concept's fixed choices while G1 is open (refused once G1 is passed or
  waived); each change is appended to ``.npu/logs/state-changes.jsonl``
* ``begin S1 --command /npu:concept [--as-of DATE|today]`` (refused while a
  decided gate's record is missing, invalid or disagrees with the state) and
  ``end [STAGE]``; the design sub-stages S6 (``/npu:rtl``), S7
  (``/npu:verify``) and S8 (``/npu:dft``) may run together, and S7 and S8
  need S6 begun; ``end`` without a stage refuses while several run
* ``as-of [STAGE [DATE|today]] [--clear] [--json]``: show the project's and
  the stages' as-of dates, print the date a stage uses, or record or clear a
  stage's own date (between the project's ``as_of`` and today, refused once
  the stage's exit gate has passed); logged like ``set``
* ``doctor [--pilot P] [--write-lock] [--json]``: tools for the pilot's
  profile (``asic-shuttle`` or ``fpga``)
* ``eco open --paths P [P ...] --reason TEXT`` (``--path P`` is a repeatable
  alias) and ``eco close ECO-NNN`` (re-hashes what the ECO covered and keeps
  the state's ``frozen_digest`` in step)
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import shutil
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from npu_harness import checks, doctor, envhook, gates, hookio, integrity, layout, lint
from npu_harness import state as st
from npu_harness.cli_common import (
    Io,
    add_project_dir,
    default_io,
    emit,
    iso_date,
    parse_args,
    project_dir,
    relative_path,
    relative_paths,
    warn,
)

_DETAIL_LIMIT = 160
_PROJECT_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
#: Missing artifacts named in the context block before the rest are counted.
_MISSING_SHOWN = 3
#: ``(number, name, gates, status)`` of each main stage this plugin version
#: builds; the status is what ``npu-state context`` says once its gates pass.
MAIN_STAGES: tuple[tuple[int, str, tuple[str, ...], str], ...] = (
    (1, "product research", ("G0", "G1", "G2"), "complete"),
    (2, "architecture and plan", ("G3", "G4"), "complete"),
    (3, "design", ("G5",), "RTL frozen; S7 verification continues to G6"),
)


# --------------------------------------------------------------------------
# Argument types (a bad value is a usage error: exit 2)
# --------------------------------------------------------------------------


def project_name(text: str) -> str:
    """Validate a project name: a letter or digit, then letters, digits, ``.``, ``_``, ``-``.

    Args:
        text: The ``--project`` value.

    Returns:
        The name.

    Raises:
        argparse.ArgumentTypeError: For an empty or invalid name.
    """
    if not _PROJECT_NAME.match(text):
        raise argparse.ArgumentTypeError(
            f"invalid project name '{text}': use 1-64 letters, digits, '.', '_' or '-'"
        )
    return text


def stage_id(text: str) -> str:
    """Validate a sub-stage argument such as ``S1``.

    Args:
        text: The stage value.

    Returns:
        The stage ID.

    Raises:
        argparse.ArgumentTypeError: For anything that is not S0 to S16.
    """
    if text not in st.STAGES:
        raise argparse.ArgumentTypeError(f"invalid stage '{text}': use S0 to S16")
    return text


def date_or_today(text: str) -> str:
    """Validate a stage's as-of date: ``today`` or a calendar date ``YYYY-MM-DD``.

    Args:
        text: The value.

    Returns:
        ``today`` (resolved by the command with its clock) or the date.

    Raises:
        argparse.ArgumentTypeError: For anything else.
    """
    return text if text == "today" else iso_date(text)


def tile_size(text: str) -> st.Tile:
    """Parse ``--tile estimate|<WxH>|<n>mm2``.

    Args:
        text: The option value.

    Returns:
        The tile setting.

    Raises:
        argparse.ArgumentTypeError: For anything else.
    """
    try:
        return st.parse_tile(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def slot_count(text: str) -> int:
    """Parse ``--slots N`` (a whole number of at least 1).

    Args:
        text: The option value.

    Returns:
        The number.

    Raises:
        argparse.ArgumentTypeError: For anything else.
    """
    if not text.isdigit() or int(text) < 1:
        raise argparse.ArgumentTypeError(f"invalid slot count '{text}': use a whole number >= 1")
    return int(text)


def on_off(text: str) -> bool:
    """Parse ``--automotive on|off``.

    Args:
        text: The option value.

    Returns:
        True for ``on``, False for ``off``.

    Raises:
        argparse.ArgumentTypeError: For anything else.
    """
    if text not in ("on", "off"):
        raise argparse.ArgumentTypeError(f"invalid value '{text}': use on or off")
    return text == "on"


def shuttle_name(text: str) -> str:
    """Validate ``--shuttle``: 1-64 letters, digits, ``.``, ``_``, ``+`` or ``-``.

    Args:
        text: The option value.

    Returns:
        The name.

    Raises:
        argparse.ArgumentTypeError: For a name with spaces or other characters.
    """
    problem = st.AMENDABLE["shuttle"](text)
    if problem:
        raise argparse.ArgumentTypeError(f"invalid shuttle: {problem}")
    return text


def _add_decisions(parser: argparse.ArgumentParser, defaults: bool) -> None:
    """Add the concept-decision flags shared by ``init`` (with defaults) and ``set``."""

    def default(value: object) -> object:
        return value if defaults else None

    parser.add_argument(
        "--profile", "--segment", dest="profile", choices=st.PROFILES, default=default("edge")
    )
    parser.add_argument("--pdk", choices=st.PDKS, default=default(st.DEFAULT_PDK))
    parser.add_argument("--pilot", choices=st.PILOTS, default=default(st.DEFAULT_PILOT))
    parser.add_argument(
        "--business-model", choices=st.BUSINESS_MODELS, default=default(st.DEFAULT_BUSINESS_MODEL)
    )
    parser.add_argument(
        "--as-of", type=iso_date, default=None, help="concept date YYYY-MM-DD (init: today)"
    )
    parser.add_argument(
        "--shuttle", type=shuttle_name, default=None, help="for example tinytapeout-sky130"
    )
    parser.add_argument(
        "--tile",
        type=tile_size,
        default=None,
        metavar="estimate|WxH|<n>mm2",
        help="pilot tile size",
    )
    parser.add_argument("--slots", type=slot_count, default=None, metavar="N", help="shuttle slots")
    parser.add_argument("--tracker", choices=st.TRACKERS, default=default("markdown"))
    parser.add_argument(
        "--automotive",
        type=on_off,
        default=default(False),
        metavar="on|off",
        help="automotive profile",
    )
    parser.add_argument("--ci", choices=st.CI_KINDS, default=default("github"))
    parser.add_argument("--eda-vendor", choices=st.EDA_VENDORS, default=default("undecided"))


def build_parser() -> argparse.ArgumentParser:
    """Build the ``npu-state`` argument parser.

    Returns:
        The parser.
    """
    parser = argparse.ArgumentParser(prog="npu-state", description="npu project state")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="create .npu/ with every gate open and stage S0")
    init.add_argument("--project", required=True, type=project_name, help="project name")
    init.add_argument("--flow", choices=st.FLOWS, default="open")
    _add_decisions(init, defaults=True)
    init.add_argument("--force", action="store_true", help="overwrite an existing state")

    show = sub.add_parser("show", help="print stage, gates, frozen paths and ECOs")
    show.add_argument("--json", action="store_true")

    context = sub.add_parser("context", help="print a short context block for Claude")
    context.add_argument("--hook", action="store_true", help="SessionStart/FileChanged mode")

    env = sub.add_parser("env", help="print the line that puts the plugin's CLIs on PATH")
    env.add_argument(
        "--hook", action="store_true", help="SessionStart: append it to CLAUDE_ENV_FILE"
    )

    begin = sub.add_parser("begin", help="mark a stage command as running")
    begin.add_argument("stage", type=stage_id, help="sub-stage, for example S1")
    begin.add_argument(
        "--command",
        dest="slash_command",
        required=True,
        help="slash command, for example /npu:concept",
    )
    begin.add_argument(
        "--as-of",
        type=date_or_today,
        help="also record the stage's as-of date (YYYY-MM-DD or today)",
    )

    as_of = sub.add_parser(
        "as-of", help="show, record or clear the as-of date a stage's research is pinned to"
    )
    as_of.add_argument("stage", nargs="?", type=stage_id, help="sub-stage, for example S4")
    as_of.add_argument("date", nargs="?", type=date_or_today, help="YYYY-MM-DD or today")
    as_of.add_argument("--clear", action="store_true", help="drop the stage's own date")
    as_of.add_argument("--json", action="store_true")

    end = sub.add_parser("end", help="end the running stage command (or one design stage)")
    end.add_argument(
        "stage", nargs="?", type=stage_id, help="the design stage to end when several run"
    )

    amend = sub.add_parser("set", help="amend the concept's decisions while G1 is open")
    _add_decisions(amend, defaults=False)

    doc = sub.add_parser("doctor", help="check Python, git and the optional EDA tools")
    doc.add_argument("--pilot", choices=st.PILOTS, default=None, help="default: the state's")
    doc.add_argument("--write-lock", action="store_true", help="write config/toolchain.lock")
    doc.add_argument("--json", action="store_true")

    eco = sub.add_parser("eco", help="open or close an engineering change order")
    eco_sub = eco.add_subparsers(dest="eco_command", required=True)
    eco_open = eco_sub.add_parser("open", help="unlock frozen paths (needs the user's approval)")
    eco_open.add_argument("--paths", nargs="+", action="extend", dest="paths", default=[])
    eco_open.add_argument("--path", action="append", dest="paths", help="alias of --paths")
    eco_open.add_argument("--reason", required=True)
    eco_close = eco_sub.add_parser("close", help="close an ECO and re-hash what it changed")
    eco_close.add_argument("eco_id")

    for subparser in (init, show, context, begin, as_of, amend, doc, eco_open, eco_close):
        add_project_dir(subparser)
    add_project_dir(sub.choices["end"])
    return parser


# --------------------------------------------------------------------------
# Rendering (pure)
# --------------------------------------------------------------------------


def _concept_line(state: st.State) -> str:
    """Describe the concept date, pilot kind and business model."""
    return (
        f"As of: {state.as_of or 'not set'}; pilot: {state.pilot}; "
        f"business model: {state.business_model}"
    )


def _stage_dates(state: st.State) -> str:
    """List the recorded stage as-of dates (``S4 2026-12-16, S5 …``)."""
    return ", ".join(f"{stage} {date}" for stage, date in state.stage_as_of)


def _flag(value: bool) -> str:
    """Render a boolean decision as on or off."""
    return "on" if value else "off"


def _decisions_line(state: st.State) -> str:
    """Describe the shuttle, tile, tracker, automotive, CI, EDA vendor and layout."""
    return (
        f"Pilot: shuttle {state.shuttle or 'not chosen'}; tile {st.describe_tile(state.tile)}; "
        f"tracker {state.tracker}; automotive {_flag(state.automotive)}; CI {state.ci}; "
        f"EDA vendor {state.eda_vendor}; layout {state.layout_version}"
    )


def _shown(value: object) -> str:
    """Render a state value for a ``set`` change line."""
    if isinstance(value, st.Tile):
        return st.describe_tile(value)
    if isinstance(value, bool):
        return _flag(value)
    return "none" if value is None else str(value)


def render_show(state: st.State, names: dict[str, str]) -> str:
    """Render the human-readable ``show`` output.

    Args:
        state: The state.
        names: Gate ID to gate name.

    Returns:
        The text.
    """
    active = state.active
    lines = [
        f"Project: {state.project} ({state.profile}, {state.pdk}, {state.flow} flow)",
        _concept_line(state),
        *([f"Stage as-of dates: {_stage_dates(state)}"] if state.stage_as_of else []),
        _decisions_line(state),
        f"Stage: {state.stage}",
        f"Active: {active.command} ({active.stage}, since {active.started_at})"
        if active
        else "Active: none",
        *([f"Design stages begun: {_begun(state)}"] if state.begun else []),
        *([f"Running together: {_running(state)}"] if len(state.running) > 1 else []),
        "Gates:",
    ]
    for gid, gate in state.gates:
        when = f", {gate.decided_at}" if gate.decided_at else ""
        lines.append(f"  {gid} {names.get(gid, '')}: {gate.status} ({gate.mode}{when})")
    lines.append("Frozen: " + (", ".join(state.frozen) or "none"))
    open_ecos = [e for e in state.eco if e.status == "open"]
    lines.append(
        "Open ECOs: "
        + ("; ".join(f"{e.id} ({', '.join(e.paths)}): {e.reason}" for e in open_ecos) or "none")
    )
    return "\n".join(lines)


def _begun(state: st.State) -> str:
    """List the design sub-stages begun and when (``S6 since …, S7 since …``)."""
    return ", ".join(f"{stage} since {when}" for stage, when in state.begun)


def _running(state: st.State) -> str:
    """List the design commands running together (``/npu:rtl (S6), …``)."""
    return ", ".join(f"{run.command} ({run.stage})" for run in state.running)


def _short(text: str) -> str:
    """Shorten a check detail for the context block."""
    return hookio.truncate(text, _DETAIL_LIMIT)


def _gate_lines(gate: gates.GateDef, partial: str | None, snap: checks.Snapshot) -> list[str]:
    """Describe the open gate ahead: missing artifacts and failing checks."""
    scope = f", checked with --partial {partial}" if partial else ""
    lines = [f"Next gate: {gate.id} {gate.name} [{gate.mode}]{scope}."]
    results = gates.run_gate(gate, snap, partial)
    missing = gates.missing_artifacts(gate, snap.files, partial, snap.layout)
    if missing:
        shown = missing if len(missing) <= _MISSING_SHOWN + 1 else missing[:_MISSING_SHOWN]
        rest = len(missing) - len(shown)
        more = f" and {rest} more (npu-gate check {gate.id} lists them)" if rest else ""
        lines.append("Missing artifacts: " + ", ".join(shown) + more)
    failed = gates.failing(results)
    if failed:
        lines.append("Failing checks:")
        lines += [f"- {r.id}: {_short(r.detail)}" for r in failed]
    else:
        lines.append(f"All {len(results)} checks pass; run /npu:gate {gate.id} to decide.")
    return lines


def render_context(
    state: st.State,
    defs: Sequence[gates.GateDef],
    snap: checks.Snapshot,
) -> str:
    """Render the context block injected at session start.

    Args:
        state: The state.
        defs: Gate definitions.
        snap: Project snapshot (for the gate's artifacts, checks and hashes).

    Returns:
        At most 2,000 characters.
    """
    stage = state.active.stage if state.active else state.stage
    running = f" (running: {state.active.command})" if state.active else ""
    vendor = state.eda_vendor
    if vendor == "undecided":
        vendor = "undecided (ask the user which vendor they prefer)"
    own = dict(state.stage_as_of).get(stage)
    pinned = f" ({stage} research as of {own})" if own else ""
    lines = [
        f"npu chip project '{state.project}': stage {state.stage}{running}; "
        f"as of {state.as_of or 'not set'}{pinned}, pilot {state.pilot}, "
        f"business model {state.business_model}.",
        f"Decisions: {state.profile} segment, PDK {state.pdk}, shuttle "
        f"{state.shuttle or 'not chosen'}, tile {st.describe_tile(state.tile)}, tracker "
        f"{state.tracker}, automotive {_flag(state.automotive)}, CI {state.ci}, EDA vendor "
        f"{vendor}; documents in layout {state.layout_version}.",
    ]
    # Freeze warnings come before the gate detail: truncation must never drop them.
    intact, detail = checks.frozen_intact(snap, ())
    if not intact:
        lines.append("Frozen files changed without an ECO: " + _short(detail))
    if state.frozen:
        lines.append("Frozen (edit only with an ECO the user approves): " + ", ".join(state.frozen))
    open_ecos = [e.id for e in state.eco if e.status == "open"]
    if open_ecos:
        lines.append("Open ECOs: " + ", ".join(open_ecos))
    fed = gates.feeding_gate(stage, defs)
    judging = gates.judging_gate(stage, defs)
    if fed is not None and not gates.is_built(fed[0]) and judging is not None:
        # S7 closes at G6 (not built); its work is judged at G5 meanwhile.
        fed = (judging, None) if not st.is_passed(state, judging.id) else fed
    done = [entry for entry in MAIN_STAGES if all(st.is_passed(state, g) for g in entry[2])]
    if fed is not None and not gates.is_built(fed[0]) and done:
        number, name, _, status = done[-1]
        lines.append(f"Main stage {number} ({name}) {status}; stage {number + 1} is not built yet.")
    elif fed is None or st.is_passed(state, fed[0].id) or not gates.is_built(fed[0]):
        lines.append("No open gate ahead of this stage.")
    else:
        lines += _gate_lines(fed[0], fed[1], snap)
    return hookio.truncate("\n".join(lines))


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------


def _load(args: argparse.Namespace, io: Io) -> tuple[Path, st.State]:
    """Resolve the project and read its state (raises StateError)."""
    root = project_dir(args.project_dir, io)
    return root, st.read_state(root, io.plugin_root)


def _gate_names(root: Path, io: Io) -> dict[str, str]:
    """Return gate names, or an empty mapping when gates.toml is invalid."""
    try:
        return {g.id: g.name for g in gates.read_gates(root, io.plugin_root)}
    except gates.GateError:
        return {}


def cmd_init(args: argparse.Namespace, io: Io) -> int:
    """Create ``.npu/`` and the initial state (validated against the schema first)."""
    root = project_dir(args.project_dir, io)
    tile = args.tile or st.ESTIMATE
    problem = st.tile_pdk_problem(args.pdk, tile)
    if problem:
        warn(io, f"npu-state init: {problem}")
        return 2
    defs = gates.read_gates(root, io.plugin_root)
    state = st.new_state(
        args.project,
        args.profile,
        args.pdk,
        args.flow,
        ((g.id, g.mode) for g in defs),
        as_of=args.as_of or io.now()[:10],
        pilot=args.pilot,
        business_model=args.business_model,
        shuttle=args.shuttle,
        tile=replace(tile, slots=args.slots) if args.slots is not None else tile,
        tracker=args.tracker,
        automotive=args.automotive,
        ci=args.ci,
        eda_vendor=args.eda_vendor,
    )
    problems = st.validate_state_data(st.state_to_dict(state), io.plugin_root)
    if problems:
        raise st.StateError("the new state fails its schema: " + "; ".join(problems))
    path = st.init_project(root, state, args.force)
    emit(io, f"Created {path} (stage S0, gates {defs[0].id}-{defs[-1].id} open).")
    emit(io, _concept_line(state) + ".")
    emit(io, _decisions_line(state) + ".")
    emit(io, "Next: run `npu-state doctor --write-lock`, write CLAUDE.md, then check G0.")
    return 0


def cmd_show(args: argparse.Namespace, io: Io) -> int:
    """Print the state."""
    root, state = _load(args, io)
    if args.json:
        emit(io, json.dumps(st.state_to_dict(state), indent=2))
    else:
        emit(io, render_show(state, _gate_names(root, io)))
    return 0


def _context_text(root: Path, io: Io) -> str:
    """Read state, gates and snapshot, and render the context block."""
    state = st.read_state(root, io.plugin_root)
    defs = gates.read_gates(root, io.plugin_root)
    extra = tuple(a for g in defs for a in g.artifacts)
    return render_context(state, defs, checks.read_snapshot(root, io.plugin_root, extra))


def cmd_context(args: argparse.Namespace, io: Io) -> int:
    """Print the context block (non-hook mode)."""
    emit(io, _context_text(project_dir(args.project_dir, io), io))
    return 0


def _watch_paths(root: Path) -> tuple[str, ...]:
    """Absolute paths the FileChanged hook should watch."""
    absolute = root.resolve()
    return (str(absolute / layout.STATE_PATH), str(absolute / layout.GATES_PATH))


def hook_context(io: Io) -> int:
    """SessionStart / FileChanged hook: inject or announce the project state."""
    payload, problem = hookio.read_hook_input(io.stdin)
    if problem:
        warn(io, f"npu-state context --hook: {problem}")
    root = project_dir(None, io, payload)
    if not st.has_state(root):
        return 0
    event = payload.get("hook_event_name") or "SessionStart"
    if event == "FileChanged":
        changed = payload.get("file_path")
        rel = relative_path(changed, root) if isinstance(changed, str) else None
        if rel not in (layout.STATE_PATH, layout.GATES_PATH):
            return 0
    try:
        text = _context_text(root, io)
    except (st.StateError, gates.GateError) as exc:
        text = (
            f"npu chip project: the state or gate configuration is invalid: {exc}. "
            "The freeze guard cannot read the frozen list until this is fixed; tell the user."
        )
    if event == "FileChanged":
        summary = " ".join(text.splitlines()[:2])
        emit(io, hookio.system_message_output(f"npu: {rel} changed. {summary}"))
    else:
        watch = _watch_paths(root) if event == "SessionStart" else ()
        emit(io, hookio.context_output(event, text, watch))
    return 0


def cmd_begin(args: argparse.Namespace, io: Io) -> int:
    """Mark a stage command as running, if the stage is open, built and entered."""
    root, state = _load(args, io)
    problems = checks.integrity_problems(checks.read_snapshot(root, io.plugin_root))
    if problems:
        raise st.StateError(f"cannot begin {args.stage}: {problems[0]}")
    defs = gates.read_gates(root, io.plugin_root)
    fed = gates.feeding_gate(args.stage, defs)
    new = st.begin(
        state,
        args.stage,
        args.slash_command,
        io.now(),
        gates.entry_gates(args.stage, defs),
        exit_gate=fed[0].id if fed else None,
        built=gates.stage_built(args.stage, defs),
        after=st.prerequisite(args.stage),
    )
    pinned = ""
    if args.as_of:
        today = io.now()[:10]
        date = today if args.as_of == "today" else args.as_of
        before = dict(new.stage_as_of).get(args.stage)
        new = st.set_stage_as_of(new, args.stage, date, today)
        _log_change(root, io, "begin --as-of", {f"stage_as_of.{args.stage}": [before, date]})
        pinned = f" {args.stage} as of {date}."
    st.write_state(root, new)
    emit(io, f"{args.stage} started with {args.slash_command}; stage is now {new.stage}.{pinned}")
    if len(new.begun) > 1 and args.stage in st.DESIGN_STAGES:
        emit(io, f"Design stages begun: {_begun(new)}; the Stop hook follows {args.stage}.")
    return 0


def _log_change(root: Path, io: Io, command: str, changes: dict[str, list[Any]]) -> None:
    """Append one change entry to ``.npu/logs/state-changes.jsonl``."""
    log = root / _LOG_PATH
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"at": io.now(), "command": command, "changes": changes}) + "\n")


def _show_as_of(state: st.State, args: argparse.Namespace, io: Io) -> int:
    """Print the project's as-of date and every stage's, or the one a stage uses."""
    if args.stage is None:
        if args.json:
            data = {"as_of": state.as_of, "stage_as_of": dict(state.stage_as_of)}
            emit(io, json.dumps(data, indent=2))
            return 0
        emit(io, f"Project as of: {state.as_of or 'not set'}")
        listed = _stage_dates(state) or "none (every stage uses the project's)"
        emit(io, f"Stage as-of dates: {listed}")
        return 0
    own = dict(state.stage_as_of).get(args.stage)
    date = st.as_of_for(state, args.stage)
    origin = "stage" if own else ("project" if date else None)
    if args.json:
        emit(io, json.dumps({"stage": args.stage, "as_of": date, "from": origin}, indent=2))
    else:
        label = {"stage": "stage date", "project": "project as_of"}.get(origin or "", "")
        emit(io, f"{args.stage}: {date} ({label})" if date else f"{args.stage}: not set")
    return 0


def cmd_as_of(args: argparse.Namespace, io: Io) -> int:
    """Show, record or clear the as-of date a stage's research is pinned to."""
    if args.clear and args.date is not None:
        warn(io, "npu-state as-of: --clear takes no DATE")
        return 2
    if args.clear and args.stage is None:
        warn(io, "npu-state as-of: --clear needs a STAGE")
        return 2
    root, state = _load(args, io)
    if args.date is None and not args.clear:
        return _show_as_of(state, args, io)
    fed = gates.feeding_gate(args.stage, gates.read_gates(root, io.plugin_root))
    today = io.now()[:10]
    wanted = None if args.clear else (today if args.date == "today" else args.date)
    new = st.set_stage_as_of(state, args.stage, wanted, today, fed[0].id if fed else None)
    old_date = dict(state.stage_as_of).get(args.stage)
    new_date = dict(new.stage_as_of).get(args.stage)
    if new_date == old_date:
        emit(io, f"Nothing changed: {args.stage} is already as of {old_date or 'the project'}.")
        return 0
    st.write_state(root, new)
    _log_change(root, io, "as-of", {f"stage_as_of.{args.stage}": [old_date, new_date]})
    emit(
        io,
        f"{args.stage} as-of date: {old_date or 'none'} -> {new_date or 'none'} "
        f"(project as of {state.as_of or 'not set'})",
    )
    emit(io, f"Logged in {_LOG_PATH}.")
    return 0


def cmd_end(args: argparse.Namespace, io: Io) -> int:
    """End the running stage command (or one design stage) and say what still runs."""
    root, state = _load(args, io)
    new = st.end(state, args.stage)
    st.write_state(root, new)
    ended = next((r for r in state.running if r.stage == args.stage), state.active)
    if ended is None:
        emit(io, "No stage command was running.")
    elif new.active is None:
        emit(io, f"Ended {ended.command} ({ended.stage}). No stage command is running now.")
    else:
        emit(
            io,
            f"Ended {ended.command} ({ended.stage}). Still running: {_running(new)}; "
            f"the Stop hook follows {new.active.stage}.",
        )
    return 0


_LOG_PATH = ".npu/logs/state-changes.jsonl"
_SIMPLE_DECISIONS = (
    "profile",
    "pdk",
    "pilot",
    "business_model",
    "as_of",
    "shuttle",
    "tracker",
    "automotive",
    "ci",
    "eda_vendor",
)
_SET_FLAGS = (
    "--profile/--segment, --pdk, --pilot, --business-model, --as-of, --shuttle, --tile, "
    "--slots, --tracker, --automotive, --ci, --eda-vendor"
)


def _requested(args: argparse.Namespace, state: st.State) -> dict[str, object]:
    """Collect the decisions ``set`` was given; ``--tile`` and ``--slots`` form one tile."""
    values: dict[str, object] = {
        name: getattr(args, name) for name in _SIMPLE_DECISIONS if getattr(args, name) is not None
    }
    if args.tile is not None or args.slots is not None:
        tile = args.tile or state.tile
        slots = args.slots if args.slots is not None else state.tile.slots
        values["tile"] = replace(tile, slots=slots)
    return values


def cmd_set(args: argparse.Namespace, io: Io) -> int:
    """Amend the concept's decisions while G1 is open, and log the change."""
    given = [
        name for name in (*_SIMPLE_DECISIONS, "tile", "slots") if getattr(args, name) is not None
    ]
    if not given:
        warn(io, f"npu-state set: give at least one of {_SET_FLAGS}")
        return 2
    root, state = _load(args, io)
    values = _requested(args, state)
    tile = args.tile or state.tile
    problem = st.tile_pdk_problem(args.pdk or state.pdk, tile)
    if problem:
        keep = "" if args.tile is not None else " (the current tile is kept; give --tile too)"
        warn(io, f"npu-state set: {problem}{keep}")
        return 2
    new, changes = st.amend(state, values)
    if not changes:
        emit(io, "Nothing changed: the state already has these values.")
        return 0
    st.write_state(root, new)
    entry = {
        "at": io.now(),
        "command": "set",
        "changes": {
            name: [st.plain_value(old), st.plain_value(value)]
            for name, (old, value) in changes.items()
        },
    }
    log = root / _LOG_PATH
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")
    for name, (old, value) in changes.items():
        emit(io, f"{name}: {_shown(old)} -> {_shown(value)}")
    emit(io, f"Logged in {_LOG_PATH}.")
    return 0


def _doctor_pilot(args: argparse.Namespace, io: Io) -> str:
    """Return the pilot whose tools to probe: ``--pilot``, the state's, or the default."""
    if args.pilot:
        return str(args.pilot)
    root = project_dir(args.project_dir, io)
    try:
        return st.read_state(root, io.plugin_root).pilot if st.has_state(root) else st.DEFAULT_PILOT
    except st.StateError:
        return st.DEFAULT_PILOT


def cmd_doctor(args: argparse.Namespace, io: Io) -> int:
    """Check the toolchain for the pilot's profile and optionally write the lock."""
    pilot = _doctor_pilot(args, io)
    profile = doctor.tool_profile(pilot)
    statuses = doctor.probe_tools(
        shutil.which, doctor.run_command, platform.python_version(), sys.executable, profile
    )
    ok, lines = doctor.evaluate(statuses)
    stage2 = doctor.probe_stage2(shutil.which, lint.has_module)
    if args.json:
        data = {
            "ok": ok,
            "profile": profile,
            "pilot": pilot,
            "tools": doctor.statuses_to_dicts(statuses),
            "stage2": doctor.statuses_to_dicts(stage2),
        }
        emit(io, json.dumps(data, indent=2))
    else:
        emit(io, f"Tool profile: {profile} (pilot {pilot})")
        for line in lines:
            emit(io, line)
        emit(io, "Stage 2 tools (optional, never in the lock):")
        for line in doctor.stage2_lines(stage2):
            emit(io, line)
    if args.write_lock:
        lock = project_dir(args.project_dir, io) / layout.LOCK_PATH
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text(doctor.render_lock(statuses, io.now(), profile), encoding="utf-8")
        warn(io, f"wrote {lock}")
    return 0 if ok else 1


def _normalise_eco_paths(paths: Sequence[str], root: Path) -> tuple[str, ...]:
    """Make ECO paths project-relative POSIX paths; refuse paths outside the project.

    A relative path is read relative to the project root, as the guard reads
    frozen globs.
    """
    normalised: list[str] = []
    for raw in paths:
        rels = relative_paths(raw, root)
        if not rels:
            raise st.StateError(f"ECO path '{raw}' is outside the project")
        normalised.append(rels[0])
    return tuple(dict.fromkeys(normalised))


def _rehash_records(
    root: Path, eco: st.Eco, defs: Sequence[gates.GateDef]
) -> dict[str, dict[str, Any]]:
    """Return the gate records whose hashes change for the paths a closing ECO covered."""
    updated: dict[str, dict[str, Any]] = {}
    for gate in defs:
        rel = f".npu/gates/{gate.id}.json"
        path = root / rel
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        record = integrity.parse_records({rel: text}).get(gate.id)
        if record is None or not integrity.freezes(record):
            continue
        old = record.get("frozen_hashes") or {}
        candidates = set(old) | set(integrity.matching_files(root, eco.paths))
        current = integrity.digests(root, sorted(candidates))
        globs = record.get("freeze", gate.freeze)
        hashes = integrity.rehash(old, eco.paths, globs, current)
        if hashes != old:
            updated[gate.id] = record | {"frozen_hashes": hashes}
    return updated


def cmd_eco(args: argparse.Namespace, io: Io) -> int:
    """Open or close an ECO."""
    root, state = _load(args, io)
    if args.eco_command == "open":
        paths = _normalise_eco_paths(args.paths, root)
        new, eco = st.open_eco(state, paths, args.reason)
        st.write_state(root, new)
        emit(io, f"{eco.id} open for {', '.join(eco.paths)}.")
        emit(io, f"Close it when done: npu-state eco close {eco.id}")
        return 0
    new = st.close_eco(state, args.eco_id)
    eco = next(e for e in new.eco if e.id == args.eco_id)
    updated = _rehash_records(root, eco, gates.read_gates(root, io.plugin_root))
    for gid, record in updated.items():
        path = root / ".npu" / "gates" / f"{gid}.json"
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        decided = st.gate_state(new, gid)
        if decided is not None and decided.status in ("passed", "waived"):
            digest = integrity.record_digest(record)
            new = st.set_gate(new, gid, replace(decided, frozen_digest=digest))
    st.write_state(root, new)
    emit(io, f"{args.eco_id} closed.")
    if updated:
        emit(io, f"Re-hashed the approved changes in: {', '.join(updated)}.")
    return 0


def cmd_env(args: argparse.Namespace, io: Io) -> int:
    """Print, or with ``--hook`` persist, the PATH line for ``scripts/cli``.

    Args:
        args: Parsed arguments (``hook``).
        io: I/O bundle.

    Returns:
        0 (the hook never fails a session).
    """
    if args.hook:
        return envhook.run_hook(io.env, io.plugin_root, io.stderr)
    emit(io, envhook.path_line(envhook.cli_dir(io.env, io.plugin_root)))
    return 0


_COMMANDS = {
    "init": cmd_init,
    "show": cmd_show,
    "context": cmd_context,
    "env": cmd_env,
    "begin": cmd_begin,
    "as-of": cmd_as_of,
    "end": cmd_end,
    "set": cmd_set,
    "doctor": cmd_doctor,
    "eco": cmd_eco,
}


def main(argv: Sequence[str] | None = None, io: Io | None = None) -> int:
    """Run ``npu-state``.

    Args:
        argv: Arguments without the program name (``sys.argv[1:]`` when None).
        io: I/O bundle (the real process when None).

    Returns:
        The exit code.
    """
    io = io or default_io()
    args = parse_args(build_parser(), argv, io)
    if isinstance(args, int):
        return args
    if args.command == "context" and args.hook:
        try:
            return hook_context(io)
        except Exception as exc:  # a hook must never break the session
            warn(io, f"npu-state context --hook: {type(exc).__name__}: {exc}")
            return 0
    try:
        return _COMMANDS[args.command](args, io)
    except BrokenPipeError:
        raise  # guarded() ends quietly
    except (st.StateError, gates.GateError, OSError) as exc:
        warn(io, f"npu-state {args.command}: {exc}")
        return 1
