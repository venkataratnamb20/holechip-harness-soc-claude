"""``npu-eda``: open-source EDA runs with recorded results (Phase 3 contract §5, §7).

Every run command records ``eda/runs/RUN-<10 hex>.json`` (contract §5.1)
unless ``--no-record`` is given, then prints the run ID and its findings
(``--json``: the record):

* ``doctor``: tool paths and versions; exit 1 when Icarus or Verilator, Yosys
  or cocotb is missing.
* ``lint [--target T]``: Verilator ``--lint-only -Wall`` (Verible when
  present), waivers applied; exit 1 on unwaived findings.
* ``sim [--target T] [--dir D …] [--test NAME] [--seed N] [--simulator S]``:
  cocotb in each ``sim_dirs`` folder; exit 1 when a test fails or none passes.
* ``synth [--target T] [--liberty PATH] [--headroom PCT]``: quick synthesis;
  exit 1 on latches, undeclared blackboxes or a tile that does not fit.
* ``dftcheck [--target T]``: the DFT rules; exit 1 on unwaived errors.
* ``tt init --pdk P --name N|--top tt_um_N``, ``tt check [--pdk P]``, ``tt workflows [--pdk P]
  [--write]``, ``tt pinout``: the Tiny Tapeout tile (§5.5).
* ``import --tool NAME --file PATH …``: record a CI result (the Tiny Tapeout
  GDS action's metrics, for example) in the EDA store.
* ``runs [--kind K]``, ``show RUN-ID``, ``check [RUN-ID …]``: as ``npu-perf``,
  on the EDA store (``check`` also finds cited performance runs).
* ``mcp``: serve these operations as the ``eda`` MCP server.

Exit codes: 0 success, 1 findings or failure, 2 usage error or a missing tool
("<tool> not found; see npu-eda doctor"), 141 when stdout closes early.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import re
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from npu_harness import citations, layout, runs
from npu_harness import edaconfig as ec
from npu_harness import edadft as dft
from npu_harness import edalint as el
from npu_harness import edasim as es
from npu_harness import edasynth as sy
from npu_harness import edatools as et
from npu_harness import tttile as tt
from npu_harness import ttyaml as ty
from npu_harness.cli_common import (
    Io,
    add_project_dir,
    default_io,
    emit,
    parse_args,
    project_dir,
    relative_path,
    warn,
)
from npu_harness.tables import find_tables, render_table, row_records

#: Folders whose Markdown documents cite EDA runs (contract §2).
DOC_DIRS: tuple[str, ...] = ("docs/design", "docs/verification")
_RUN_REF = re.compile(r"(?<![\w-])RUN-[0-9a-f]{10}(?![\w-])")
_TOOL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$")
_RUNS_HEADER = ("Run", "Kind", "Target", "Created", "OK", "Stale")


class UsageError(ValueError):
    """A command line that cannot run (exit 2)."""


# --------------------------------------------------------------------------
# Parser
# --------------------------------------------------------------------------


def run_id_arg(text: str) -> str:
    """Validate a run ID argument.

    Args:
        text: The value.

    Returns:
        The run ID.

    Raises:
        argparse.ArgumentTypeError: For anything else.
    """
    if runs.is_run_id(text):
        return text
    raise argparse.ArgumentTypeError(f"invalid run ID '{text}': use RUN- and 10 lower-case hex")


def tool_arg(text: str) -> str:
    """Validate an external tool name.

    Args:
        text: The value.

    Returns:
        The name.

    Raises:
        argparse.ArgumentTypeError: Unless 1-64 letters, digits, ``.``, ``_``, ``+``, ``-``.
    """
    if _TOOL.match(text):
        return text
    raise argparse.ArgumentTypeError(f"invalid tool name '{text}': letters, digits, . _ + -")


def variable_arg(text: str) -> str:
    """Parse a ``--set`` value of ``npu-eda sim``.

    Args:
        text: ``NAME=VALUE``.

    Returns:
        The text.

    Raises:
        argparse.ArgumentTypeError: When make may not get it
            (:func:`npu_harness.edasim.variable_problem`).
    """
    problem = es.variable_problem(text)
    if problem:
        raise argparse.ArgumentTypeError(problem)
    return text


def percent_arg(text: str) -> float:
    """Validate a percentage in [0, 100).

    Args:
        text: The value.

    Returns:
        The number.

    Raises:
        argparse.ArgumentTypeError: For anything else.
    """
    try:
        value = float(text)
    except ValueError:
        value = -1.0
    if 0 <= value < 100:
        return value
    raise argparse.ArgumentTypeError(f"invalid percentage '{text}': give 0 <= PCT < 100")


def _record_options(command: argparse.ArgumentParser, target: bool = True) -> None:
    """Add ``--target``, ``--no-record``, ``--json`` and ``--project-dir``."""
    if target:
        command.add_argument("--target", help="target of eda/config.toml (default: pilot)")
    command.add_argument("--no-record", action="store_true", help="do not write the record")
    command.add_argument("--json", action="store_true", help="print the run record as JSON")
    add_project_dir(command)


def build_parser() -> argparse.ArgumentParser:
    """Build the ``npu-eda`` argument parser.

    Returns:
        The parser.
    """
    parser = argparse.ArgumentParser(
        prog="npu-eda", description="open-source EDA runs (lint, sim, synth, DFT, Tiny Tapeout)"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    doctor = sub.add_parser("doctor", help="tool paths and versions")
    doctor.add_argument("--json", action="store_true")
    add_project_dir(doctor)
    _record_options(sub.add_parser("lint", help="Verilator lint with waivers"))
    sim = sub.add_parser("sim", help="cocotb tests of a target")
    sim.add_argument("--dir", action="append", default=[], help="cocotb folder (repeat)")
    sim.add_argument("--test", help="run one test (function or file::function)")
    sim.add_argument("--seed", type=int, help="random seed")
    sim.add_argument("--simulator", choices=tuple(es.SIMULATORS), default="icarus")
    sim.add_argument(
        "--set",
        action="append",
        default=[],
        type=variable_arg,
        metavar="NAME=VALUE",
        help="make variable for every folder, such as WAVES=1 (repeat); recorded in the run",
    )
    _record_options(sim)
    synth = sub.add_parser("synth", help="quick synthesis, area and tile fit")
    synth.add_argument("--liberty", help="liberty file (project-relative)")
    synth.add_argument("--headroom", type=percent_arg, help="tile_area_headroom_pct (G5)")
    _record_options(synth)
    _record_options(sub.add_parser("dftcheck", help="DFT rules"))
    tile = sub.add_parser("tt", help="the Tiny Tapeout tile")
    tt_sub = tile.add_subparsers(dest="tt_command", required=True)
    init = tt_sub.add_parser("init", help="copy the template into pilot/tt/")
    init.add_argument("--pdk", required=True, help="sky130, ihp or gf180 (or the action name)")
    naming = init.add_mutually_exclusive_group(required=True)
    naming.add_argument("--name", help="project name: the top is tt_um_<name>")
    naming.add_argument("--top", dest="name", help="top module, tt_um_<name>")
    init.add_argument("--json", action="store_true")
    add_project_dir(init)
    check = tt_sub.add_parser("check", help="Tiny Tapeout checks of pilot/tt/")
    check.add_argument("--pdk", help="PDK (default: the pilot target's)")
    _record_options(check, target=False)
    flows = tt_sub.add_parser("workflows", help="project-root tt-test and tt-gds workflows")
    flows.add_argument("--pdk", help="PDK (default: the pilot target's)")
    flows.add_argument("--write", action="store_true", help="write them (default: print)")
    flows.add_argument("--json", action="store_true")
    add_project_dir(flows)
    add_project_dir(tt_sub.add_parser("pinout", help="the Pin table info.yaml implies"))
    imported = sub.add_parser("import", help="record a CI result in eda/runs/")
    imported.add_argument("--tool", type=tool_arg, required=True, help="tool name")
    imported.add_argument("--file", action="append", required=True, help="output file (repeat)")
    imported.add_argument("--input", action="append", default=[], help="file it read (repeat)")
    imported.add_argument("--note", default="", help="what was run")
    _record_options(imported, target=False)
    listing = sub.add_parser("runs", help="list the EDA run records")
    listing.add_argument("--kind", choices=(*runs.EDA_KINDS, "import"))
    listing.add_argument("--json", action="store_true")
    add_project_dir(listing)
    show = sub.add_parser("show", help="print a stored run")
    show.add_argument("run", type=run_id_arg)
    show.add_argument("--json", action="store_true")
    add_project_dir(show)
    checking = sub.add_parser("check", help="check cited runs: present, valid, ok, fresh")
    checking.add_argument("runs", nargs="*", type=run_id_arg, help="run IDs (default: cited)")
    checking.add_argument("--json", action="store_true")
    add_project_dir(checking)
    sub.add_parser("mcp", help="serve these operations as MCP tools over stdio")
    return parser


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def _config(root: Path) -> ec.EdaConfig:
    """The project's configuration."""
    return ec.read_config(root)


def _optional_home(root: Path) -> str | None:
    """``[tools] home`` when the configuration reads, else None."""
    try:
        return _config(root).home
    except ec.ConfigError:
        return None


def _save(args: argparse.Namespace, io: Io, root: Path, outcome: et.Outcome) -> runs.RunRecord:
    """Build the run record of an outcome and write it unless ``--no-record``."""
    digests = runs.input_digests(root, outcome.inputs)
    record = runs.new_record(
        outcome.kind,
        et.ENGINE,
        et.ENGINE_VERSION,
        digests,
        outcome.params,
        outcome.ok,
        outcome.results,
        io.now(),
    )
    if not args.no_record:
        runs.write_record(root, record)
    return record


def _report(args: argparse.Namespace, io: Io, root: Path, outcome: et.Outcome) -> int:
    """Record an outcome, print it and return the exit code."""
    record = _save(args, io, root, outcome)
    if args.json:
        emit(io, json.dumps(runs.record_to_dict(record), indent=2, ensure_ascii=False))
    else:
        stored = runs.run_path(record.id, runs.EDA_RUN_DIR)
        where = "not recorded" if args.no_record else f"recorded in {stored}"
        emit(io, f"Run: {record.id} ({record.kind}; {where})")
        for line in outcome.messages:
            emit(io, line)
    return 0 if outcome.ok else 1


def _box(io: Io, home: str | None) -> et.Toolbox:
    """The toolbox of the project."""
    return et.toolbox(io.env, home)


def _state_pdk(root: Path) -> str | None:
    """The PDK of ``.npu/state.json``, or None."""
    try:
        data = json.loads((root / ".npu" / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    value = data.get("pdk") if isinstance(data, dict) else None
    return value if isinstance(value, str) else None


def tile_pdk(root: Path, given: str | None) -> str:
    """Return the PDK of the tile: ``--pdk``, the pilot target's, else the state's.

    Args:
        root: Project root.
        given: ``--pdk``, or None.

    Returns:
        The PDK name.

    Raises:
        UsageError: When none is known.
    """
    if given:
        return given
    try:
        pilot = next(t for t in _config(root).targets if t.name == ec.PILOT)
    except (ec.ConfigError, StopIteration):
        pilot = None
    found = (pilot.pdk if pilot else "") or _state_pdk(root)
    if not found or tt.normalise_pdk(found) is None:
        raise UsageError("no Tiny Tapeout PDK: give --pdk or set pdk on the pilot target")
    return found


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------


def cmd_doctor(args: argparse.Namespace, io: Io) -> int:
    """Report the EDA tools."""
    root = project_dir(args.project_dir, io)
    rows = et.doctor(_box(io, _optional_home(root)))
    problems = et.doctor_problems(rows)
    if args.json:
        data = {
            "ok": not problems,
            "tools": [et.doctor_row_dict(row) for row in rows],
            "problems": list(problems),
        }
        emit(io, json.dumps(data, indent=2))
    else:
        table = ((row.name, row.need, row.path or "missing", row.version or "—") for row in rows)
        io.stdout.write(render_table(("Tool", "Need", "Path", "Version"), table))
        for problem in problems:
            emit(io, f"missing: {problem}")
        if not problems:
            emit(io, "The open flow can run: a simulator, Yosys and cocotb are installed.")
    return 1 if problems else 0


def cmd_lint(args: argparse.Namespace, io: Io) -> int:
    """Lint a target."""
    root = project_dir(args.project_dir, io)
    config = _config(root)
    target = ec.pick_target(config, args.target)
    return _report(args, io, root, el.run_lint(root, target, _box(io, config.home)))


def cmd_sim(args: argparse.Namespace, io: Io) -> int:
    """Run the cocotb tests of a target."""
    root = project_dir(args.project_dir, io)
    config = _config(root)
    target = ec.pick_target(config, args.target)
    dirs = [_inside(root, folder) for folder in args.dir]
    outcome = es.run_sim(
        root,
        target,
        _box(io, config.home),
        simulator=args.simulator,
        seed=args.seed,
        test=args.test,
        dirs=dirs or None,
        variables=tuple(args.set),
    )
    return _report(args, io, root, outcome)


def cmd_synth(args: argparse.Namespace, io: Io) -> int:
    """Run quick synthesis on a target.

    A pilot target that names no ``pdk`` takes the project's pilot PDK from
    ``.npu/state.json``, as ``tt check`` does, so the area estimate and the
    tile size use the PDK the project already chose.
    """
    root = project_dir(args.project_dir, io)
    config = _config(root)
    target = ec.pick_target(config, args.target)
    if target.name == ec.PILOT and not target.pdk:
        target = dataclasses.replace(target, pdk=_state_pdk(root) or "")
    floor = sy.gate_headroom(root, io.plugin_root)
    if args.headroom is not None and args.headroom < floor:
        raise UsageError(
            f"--headroom may raise G5's tile_area_headroom_pct ({floor:g}), never lower it"
        )
    headroom = floor if args.headroom is None else args.headroom
    liberty = _inside(root, args.liberty) if args.liberty else None
    outcome = sy.run_synth(root, target, _box(io, config.home), headroom, liberty)
    return _report(args, io, root, outcome)


def cmd_dftcheck(args: argparse.Namespace, io: Io) -> int:
    """Apply the DFT rules to a target."""
    root = project_dir(args.project_dir, io)
    config = _config(root)
    target = ec.pick_target(config, args.target)
    return _report(args, io, root, dft.run_dftcheck(root, target, _box(io, config.home)))


def _inside(root: Path, text: str) -> str:
    """A path argument relative to the project root."""
    rel = relative_path(text, root)
    if rel is None:
        raise UsageError(f"{text} is outside the project")
    return rel


def cmd_tt(args: argparse.Namespace, io: Io) -> int:
    """Run a ``tt`` subcommand."""
    root = project_dir(args.project_dir, io)
    return _TT[args.tt_command](args, io, root)


def tt_init(args: argparse.Namespace, io: Io, root: Path) -> int:
    """Scaffold ``pilot/tt/`` from the vendored template."""
    result = tt.init_tile(root, io.plugin_root, args.pdk, args.name)
    if args.json:
        data = {
            "written": list(result.written),
            "skipped": list(result.skipped),
            "top": result.top,
            "pdk": result.pdk,
            "config": result.config,
        }
        emit(io, json.dumps(data, indent=2))
        return 0
    emit(io, f"Tiny Tapeout tile {result.top} on {result.pdk}:")
    for rel in result.written:
        emit(io, f"wrote {rel}")
    for rel in result.skipped:
        emit(io, f"kept {rel} (exists)")
    note = "pilot target added" if result.config == "added" else "pilot target kept"
    emit(io, f"{ec.CONFIG_PATH}: {note}")
    return 0


def tt_check(args: argparse.Namespace, io: Io, root: Path) -> int:
    """Record a ``ttcheck`` run."""
    return _report(args, io, root, tt.run_ttcheck(root, tile_pdk(root, args.pdk)))


def tt_workflows(args: argparse.Namespace, io: Io, root: Path) -> int:
    """Print or write the project-root workflows."""
    texts = tt.workflow_texts(io.plugin_root, tile_pdk(root, args.pdk))
    if args.write:
        for rel, text in texts.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    if args.json:
        emit(io, json.dumps({"written": args.write, "files": texts}, indent=2))
    elif args.write:
        for rel in texts:
            emit(io, f"wrote {rel}")
    else:
        for rel, text in texts.items():
            emit(io, f"# --- {rel} ---")
            io.stdout.write(text)
    return 0


def tt_pinout(args: argparse.Namespace, io: Io, root: Path) -> int:
    """Print the Pin table skeleton ``info.yaml``'s pinout implies.

    The Port and Block of a pin come from the Port table of microarch-spec.md
    where an external port matches the pinout text; the pins no port matches
    are named on standard error.
    """
    path = root / tt.INFO_YAML
    if not path.is_file():
        warn(io, f"npu-eda tt pinout: {tt.INFO_YAML} is missing; run npu-eda tt init")
        return 1
    data = ty.load(path.read_text(encoding="utf-8"))
    pinout = data.get("pinout") if isinstance(data, dict) else None
    spec = root / layout.for_project(root).path("microarch_spec")
    text = spec.read_text(encoding="utf-8", errors="replace") if spec.is_file() else ""
    tables = find_tables(text, layout.HEADERS["port"])
    ports = [row for table in tables for row in row_records(table)]
    rows = tt.pinout_rows(pinout if isinstance(pinout, dict) else {}, ports)
    io.stdout.write(render_table(tt.PIN_HEADER, rows))
    unmatched = [row[0] for row in rows if row[1] == tt.NO_PORT]
    if unmatched:
        warn(
            io,
            "npu-eda tt pinout: no external port of the Port table matches the pinout text of "
            f"{', '.join(unmatched)}: its Port is `{tt.NO_PORT}`, which the Pin table rules "
            "refuse; name a port of the Port table (Peer `external`) or ask for an ECO that "
            "adds one. clk, rst_n and ena are fixed Tiny Tapeout pins and need no Port-table row.",
        )
    return 0


_TT: Mapping[str, Callable[[argparse.Namespace, Io, Path], int]] = {
    "init": tt_init,
    "check": tt_check,
    "workflows": tt_workflows,
    "pinout": tt_pinout,
}


def cmd_import(args: argparse.Namespace, io: Io) -> int:
    """Record an external tool's output files as an ``import`` run in the EDA store."""
    root = project_dir(args.project_dir, io)
    files = [_existing(root, text) for text in args.file]
    inputs = [_existing(root, text) for text in args.input]
    digests = runs.input_digests(root, files)
    results = {"tool": args.tool, "files": digests, "note": args.note}
    record = runs.new_record(
        "import",
        args.tool,
        "external",
        runs.input_digests(root, dict.fromkeys([*files, *inputs])),
        {},
        True,
        results,
        io.now(),
    )
    if not args.no_record:
        runs.write_record(root, record, runs.EDA_RUN_DIR)
    if args.json:
        emit(io, json.dumps(runs.record_to_dict(record), indent=2, ensure_ascii=False))
    else:
        emit(io, f"Run: {record.id} (import; {'not recorded' if args.no_record else 'recorded'})")
        io.stdout.write(render(record))
    return 0


def _existing(root: Path, text: str) -> str:
    """An existing project file's relative path."""
    rel = _inside(root, text)
    if not (root / rel).is_file():
        raise UsageError(f"{rel} is missing")
    return rel


# --------------------------------------------------------------------------
# Records
# --------------------------------------------------------------------------


def _findings_table(header: tuple[str, ...], rows: Sequence[Sequence[Any]]) -> str:
    """A Markdown table, or a line saying there is nothing."""
    if not rows:
        return "No findings.\n"
    return render_table(header, (tuple(str(c) for c in row) for row in rows))


def render(record: runs.RunRecord) -> str:
    """Render a stored EDA run for a terminal.

    Args:
        record: The record.

    Returns:
        Markdown text: the kind's findings, tests or numbers.
    """
    r = record.results
    head = f"{record.kind} run {record.id}: {'ok' if record.ok else 'NOT OK'}\n"
    if record.kind == "lint":
        rows = [
            (
                f["tool"],
                f["rule"],
                f["severity"],
                f["file"],
                f["line"],
                f["message"],
                f["waived_by"] or "—",
            )
            for f in r["findings"]
        ]
        body = _findings_table(
            ("Tool", "Rule", "Severity", "File", "Line", "Message", "Waived by"), rows
        )
        return f"{head}{body}{r['errors']} errors, {r['warnings']} warnings, {r['waived']} waived\n"
    if record.kind == "sim":
        rows = [(t["name"], t["status"], t["sim_time_ns"], t["seed"]) for t in r["tests"]]
        body = render_table(
            ("Test", "Status", "Sim time (ns)", "Seed"),
            (tuple(str(c) for c in row) for row in rows),
        )
        vectors = "".join(f"- {v}\n" for v in r["vectors"])
        counts = f"{r['passed']} passed, {r['failed']} failed, {r['skipped']} skipped\n"
        return f"{head}{body}{counts}" + (f"Vectors:\n{vectors}" if vectors else "")
    if record.kind == "dftcheck":
        rows = [
            (f["rule"], f["object"], f["message"], f["waived_by"] or "—") for f in r["findings"]
        ]
        body = _findings_table(("Rule", "Object", "Message", "Waived by"), rows)
        tail = f"{r['errors']} errors, {r['waived']} waived; flops by clock {r['flops_by_clock']}"
        return f"{head}{body}{tail}\n"
    if record.kind == "ttcheck":
        errors = "".join(f"- {e}\n" for e in r["errors"]) or "No errors.\n"
        return f"{head}pdk {r['pdk']}, tiles {r['tiles']}, top {r['top_module']}\n{errors}"
    if record.kind == "synth":
        keys = (
            "top",
            "total_cells",
            "flops",
            "latches",
            "blackboxes",
            "area_um2",
            "area_method",
            "tile_area_um2",
            "fill_pct",
            "fits",
        )
        modules = r.get("modules") or []
        table = (
            "Modules, each with the instances below it:\n"
            + render_table(
                ("Module", "Cells", "Area (µm²)"),
                ((str(m["module"]), str(m["cells"]), f"{m['area_um2']:g}") for m in modules),
            )
            if modules
            else ""
        )
        return head + "".join(f"- {key}: {r[key]}\n" for key in keys) + table
    files = "".join(f"- {path}\n" for path in r.get("files", {}))
    note = f"{r['note']}\n" if r.get("note") else ""
    return f"Imported from {r.get('tool', record.engine)}:\n{files}{note}"


def _records(root: Path) -> tuple[dict[str, runs.RunRecord], dict[str, str]]:
    """The records and problems of the EDA store."""
    return runs.read_records(root, runs.EDA_RUN_DIR)


def _stale(root: Path, record: runs.RunRecord) -> tuple[str, ...]:
    """The record's inputs that changed or disappeared."""
    return runs.stale_inputs(record, runs.input_digests(root, record.inputs))


def cmd_runs(args: argparse.Namespace, io: Io) -> int:
    """List the EDA run records."""
    root = project_dir(args.project_dir, io)
    records, problems = _records(root)
    listed = [
        (record, _stale(root, record))
        for _, record in sorted(records.items())
        if args.kind is None or record.kind == args.kind
    ]
    if args.json:
        data = {
            "runs": [
                {
                    "id": record.id,
                    "kind": record.kind,
                    "target": record.params.get("target"),
                    "created": record.created,
                    "ok": record.ok,
                    "stale": list(stale),
                }
                for record, stale in listed
            ],
            "problems": [{"path": path, "problem": text} for path, text in problems.items()],
        }
        emit(io, json.dumps(data, indent=2))
        return 0
    if not listed and not problems:
        emit(io, f"no runs recorded in {runs.EDA_RUN_DIR}/")
        return 0
    rows = (
        (
            record.id,
            record.kind,
            str(record.params.get("target", "—")),
            record.created,
            "yes" if record.ok else "no",
            ", ".join(stale) or "no",
        )
        for record, stale in listed
    )
    io.stdout.write(render_table(_RUNS_HEADER, rows))
    for path, text in problems.items():
        emit(io, f"invalid: {path}: {text}")
    return 0


def cited_runs(root: Path) -> tuple[str, ...]:
    """Return the run IDs cited in the stage-3 documents.

    Args:
        root: Project root.

    Returns:
        Sorted distinct IDs found in ``docs/design/**/*.md`` and
        ``docs/verification/**/*.md`` outside control tables and revision
        histories (unreadable files skipped).
    """
    found: set[str] = set()
    for folder in DOC_DIRS:
        for path in sorted((root / folder).rglob("*.md")):
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            found.update(_RUN_REF.findall(citations.without_records(text)))
    return tuple(sorted(found))


def _status(
    root: Path,
    rid: str,
    stores: Sequence[tuple[str, Mapping[str, runs.RunRecord], Mapping[str, str]]],
) -> dict[str, Any]:
    """Check one run in the EDA store, then the performance store."""
    for store, records, problems in stores:
        path = runs.run_path(rid, store)
        record = records.get(rid)
        if record is None and path in problems:
            return {"id": rid, "status": "invalid", "line": f"{rid}: invalid: {problems[path]}"}
        if record is None:
            continue
        stale = _stale(root, record)
        if stale:
            line = f"{rid}: stale: {', '.join(stale)} changed; re-run npu-eda {record.kind}"
            return {
                "id": rid,
                "status": "stale",
                "kind": record.kind,
                "stale": list(stale),
                "line": line,
            }
        if record.engine == et.ENGINE and record.engine_version != et.ENGINE_VERSION:
            line = (
                f"{rid}: outdated: engine version {record.engine_version}, current "
                f"{et.ENGINE_VERSION}; re-run npu-eda {record.kind}"
            )
            return {"id": rid, "status": "outdated", "kind": record.kind, "line": line}
        if not record.ok:
            line = f"{rid}: failed ({record.kind} run is not ok)"
            return {"id": rid, "status": "failed", "kind": record.kind, "line": line}
        return {
            "id": rid,
            "status": "ok",
            "kind": record.kind,
            "line": f"{rid}: ok ({record.kind})",
        }
    path = runs.run_path(rid, runs.EDA_RUN_DIR)
    return {"id": rid, "status": "missing", "line": f"{rid}: missing ({path})"}


def cmd_check(args: argparse.Namespace, io: Io) -> int:
    """Check runs: present, valid, current, ok and not stale."""
    root = project_dir(args.project_dir, io)
    wanted = tuple(dict.fromkeys(args.runs)) or cited_runs(root)
    stores = [
        (store, *runs.read_records(root, store)) for store in (runs.EDA_RUN_DIR, runs.RUN_DIR)
    ]
    statuses = [_status(root, rid, stores) for rid in wanted]
    ok = all(status["status"] == "ok" for status in statuses)
    if args.json:
        cleaned = [{k: v for k, v in s.items() if k != "line"} for s in statuses]
        emit(io, json.dumps({"ok": ok, "runs": cleaned}, indent=2))
        return 0 if ok else 1
    if not wanted:
        emit(io, f"no runs cited in {' or '.join(DOC_DIRS)}/")
    for status in statuses:
        emit(io, status["line"])
    return 0 if ok else 1


def cmd_show(args: argparse.Namespace, io: Io) -> int:
    """Print a stored EDA run."""
    root = project_dir(args.project_dir, io)
    path = runs.run_path(args.run, runs.EDA_RUN_DIR)
    if not (root / path).is_file():
        warn(io, f"npu-eda show: {args.run} is missing ({path})")
        return 1
    records, problems = runs.parse_records(
        {path: (root / path).read_text(encoding="utf-8")}, runs.EDA_RUN_DIR
    )
    if path in problems:
        warn(io, f"npu-eda show: {args.run}: {problems[path]}")
        return 1
    record = records[args.run]
    stale = _stale(root, record)
    if stale:
        warn(io, f"npu-eda show: warning: {record.id} is stale: {', '.join(stale)} changed")
    if args.json:
        emit(io, json.dumps(runs.record_to_dict(record), indent=2, ensure_ascii=False))
    else:
        io.stdout.write(render(record))
    return 0


def cmd_mcp(args: argparse.Namespace, io: Io) -> int:
    """Serve the EDA operations over MCP until stdin closes."""
    from npu_harness import mcp_eda

    return mcp_eda.serve(io, main)


_COMMANDS: Mapping[str, Callable[[argparse.Namespace, Io], int]] = {
    "doctor": cmd_doctor,
    "lint": cmd_lint,
    "sim": cmd_sim,
    "synth": cmd_synth,
    "dftcheck": cmd_dftcheck,
    "tt": cmd_tt,
    "import": cmd_import,
    "runs": cmd_runs,
    "show": cmd_show,
    "check": cmd_check,
    "mcp": cmd_mcp,
}


def main(argv: Sequence[str] | None = None, io: Io | None = None) -> int:
    """Run ``npu-eda``.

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
    name = " ".join(filter(None, (args.command, getattr(args, "tt_command", None))))
    try:
        return _COMMANDS[args.command](args, io)
    except BrokenPipeError:
        raise  # guarded() ends quietly with 141
    except (et.MissingTool, UsageError) as error:
        warn(io, f"npu-eda {name}: {error}")
        return 2
    except ec.ConfigError as error:
        for problem in error.problems:
            warn(io, f"npu-eda {name}: {problem}")
        return 1
    except (
        es.SimError,
        sy.SynthError,
        tt.TileError,
        ty.YamlError,
        runs.RunError,
        OSError,
        UnicodeDecodeError,
    ) as error:
        warn(io, f"npu-eda {name}: {error}")
        return 1
