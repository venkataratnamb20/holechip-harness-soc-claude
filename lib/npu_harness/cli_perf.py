"""``npu-perf``: the performance model and the golden model, with recorded runs.

Every analysis writes a run record ``perf/runs/RUN-<10 hex>.json`` (Phase 2
contract §5.1) unless ``--no-record`` is given, and prints the machine tables
the architecture documents paste, each row citing that run:

* ``workload [--model perf/model.toml]``: operations and external bytes per
  operator and phase; the Operator table.
* ``sweep [--model …] [--arch perf/arch.toml]``: every design point on the
  roofline; the Design-point table (the objective's best feasible point
  selected) and the Roofline table. Exit 1 when no point is feasible.
* ``kpi [--model …] [--arch …] [--kpis perf/kpis.toml] [--point DP-NN]``: the
  KPI table at the point (the selected one, or the pilot point with the pilot's
  files). Targets are ``>= T``, ``<= T`` or an exact ``= X`` (margin 0 within
  0.5 % of X). A KPI that fails whatever its margin (no ``plane`` on a power,
  energy or TOPS/W metric, a ``supply`` plane on a defaulted regulator
  efficiency, an unsustainable rate) has its reason on stderr. Exit 1 when a
  KPI fails.
* ``golden [--model-dir model] [--model perf/model.toml] [--timeout S]``: run
  the golden model's tests and check its vectors; warn about probability
  outputs without a row-sum check, vectors short of the production sizes of
  the workload file and an outdated template copy. Exit 1 when the run is not
  ok (warnings never fail it).
* ``import --tool NAME --file PATH … [--input PATH …] [--note TEXT]``: record
  an external tool's results (Timeloop/Accelergy, ZigZag, SCALE-Sim, …).
* ``runs [--json]``, ``check [RUN-ID …] [--json]``, ``show RUN-ID``: list the
  records, check that the runs the documents cite exist, are valid, ok and not
  stale, and print a stored run.
* ``mcp``: serve these operations as MCP tools (:mod:`npu_harness.mcp_perf`).

Input paths are relative to the project root and must lie inside it. Exit
codes: 0 success, 1 failure (invalid inputs, failed KPI, stale run …), 2 usage
error.
"""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from npu_harness import citations, runs
from npu_harness import goldenrun as gr
from npu_harness import perfinputs as pi
from npu_harness import perfmodel as pm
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
from npu_harness.tables import render_table

DOCS_DIR = "docs/architecture-and-plan"
_RUN_REF = re.compile(r"(?<![\w-])RUN-[0-9a-f]{10}(?![\w-])")
_TOOL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$")
_DP = re.compile(r"^DP-\d{2,}$")
_FUNCTIONS_HEADER = ("Op", "Function", "Vectors", "Max dim", "Max error", "Bound", "Metric")
_RUNS_HEADER = ("Run", "Kind", "Engine", "Created", "OK", "Stale")


# --------------------------------------------------------------------------
# Argument types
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


def point_arg(text: str) -> str:
    """Validate a ``DP-NN`` argument.

    Args:
        text: The value.

    Returns:
        The design-point ID.

    Raises:
        argparse.ArgumentTypeError: For anything else.
    """
    if _DP.match(text):
        return text
    raise argparse.ArgumentTypeError(f"invalid design point '{text}': use DP-NN")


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


def seconds_arg(text: str) -> float:
    """Validate a timeout in seconds.

    Args:
        text: The value.

    Returns:
        A number greater than zero.

    Raises:
        argparse.ArgumentTypeError: For anything else.
    """
    try:
        value = float(text)
    except ValueError:
        value = 0.0
    if value > 0:
        return value
    raise argparse.ArgumentTypeError(f"invalid timeout '{text}': give seconds > 0")


def build_parser() -> argparse.ArgumentParser:
    """Build the ``npu-perf`` argument parser.

    Returns:
        The parser.
    """
    parser = argparse.ArgumentParser(
        prog="npu-perf", description="performance model, golden model and recorded runs"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    workload = sub.add_parser("workload", help="operations and bytes per operator and phase")
    sweep = sub.add_parser("sweep", help="evaluate every design point on the roofline")
    kpi = sub.add_parser("kpi", help="evaluate the KPIs at the selected design point")
    golden = sub.add_parser("golden", help="run the golden model's tests and check its vectors")
    for command in (workload, sweep, kpi):
        command.add_argument("--model", default="perf/model.toml", help="workload file")
    for command in (sweep, kpi):
        command.add_argument("--arch", default="perf/arch.toml", help="design-point file")
    kpi.add_argument("--kpis", default="perf/kpis.toml", help="KPI file")
    kpi.add_argument("--point", type=point_arg, help="design point (default: point in the file)")
    golden.add_argument("--model-dir", default="model", help="golden-model folder")
    golden.add_argument(
        "--model", default="perf/model.toml", help="workload file whose sizes the vectors reach"
    )
    golden.add_argument("--timeout", type=seconds_arg, default=600.0, help="seconds (600)")
    for command in (workload, sweep, kpi, golden):
        command.add_argument("--no-record", action="store_true", help="do not write the record")
        command.add_argument("--format", choices=("md", "json"), default="md")
    imported = sub.add_parser("import", help="record an external tool's results")
    imported.add_argument("--tool", type=tool_arg, required=True, help="tool name")
    imported.add_argument("--file", action="append", required=True, help="output file (repeat)")
    imported.add_argument("--input", action="append", default=[], help="file it read (repeat)")
    imported.add_argument("--note", default="", help="what was run")
    listing = sub.add_parser("runs", help="list the run records")
    listing.add_argument("--json", action="store_true")
    check = sub.add_parser("check", help="check cited runs: present, valid, ok and not stale")
    check.add_argument("runs", nargs="*", type=run_id_arg, help="run IDs (default: cited ones)")
    check.add_argument("--json", action="store_true")
    show = sub.add_parser("show", help="print a stored run")
    show.add_argument("run", type=run_id_arg)
    show.add_argument("--format", choices=("md", "json"), default="md")
    sub.add_parser("mcp", help="serve these operations as MCP tools over stdio")
    for command in (workload, sweep, kpi, golden, imported, listing, check, show):
        add_project_dir(command)
    return parser


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def _inside(root: Path, text: str) -> str:
    """Return a path argument relative to the project root.

    Raises:
        InputError: When the path lies outside the project.
    """
    rel = relative_path(text, root)
    if rel is None:
        raise pi.InputError([f"{text} is outside the project"])
    return rel


def _existing(root: Path, text: str) -> str:
    """Return an existing file's project-relative path.

    Raises:
        InputError: When it is outside the project or missing.
    """
    rel = _inside(root, text)
    if not (root / rel).is_file():
        raise pi.InputError([f"{rel} is missing"])
    return rel


def _load(root: Path, text: str, parse: Callable[[Mapping[str, Any]], Any]) -> tuple[str, Any]:
    """Read and parse an input file; problems are prefixed with its path."""
    rel = _existing(root, text)
    data = pi.read_toml(root / rel)
    try:
        return rel, parse(data)
    except pi.InputError as exc:
        raise pi.InputError([f"{rel}: {problem}" for problem in exc.problems]) from exc


def _save(
    args: argparse.Namespace,
    io: Io,
    root: Path,
    kind: str,
    inputs: Sequence[str],
    params: Mapping[str, Any],
    ok: bool,
    results: Mapping[str, Any],
    engine: tuple[str, str] = (pm.ENGINE, pm.ENGINE_VERSION),
) -> runs.RunRecord:
    """Build a run record and write it unless ``--no-record``."""
    digests = runs.input_digests(root, dict.fromkeys(inputs))
    record = runs.new_record(kind, *engine, digests, params, ok, results, io.now())
    if not getattr(args, "no_record", False):
        runs.write_record(root, record)
    return record


def _print(args: argparse.Namespace, io: Io, record: runs.RunRecord, body: str) -> None:
    """Print the record as JSON, or a ``Run:`` line and the Markdown body."""
    if getattr(args, "format", "md") == "json":
        emit(io, json.dumps(runs.record_to_dict(record), indent=2, ensure_ascii=False))
        return
    where = (
        "not recorded"
        if getattr(args, "no_record", False)
        else (f"recorded in {runs.run_path(record.id)}")
    )
    emit(io, f"Run: {record.id} ({record.kind}; {where})")
    emit(io, "")
    io.stdout.write(body)


def _reach_cell(function: Mapping[str, Any]) -> str:
    """The Max dim cell: the dimension, with a stated reduction; a dash for a version-1 run."""
    if "max_dim" not in function:
        return "—"
    reduction = function.get("reduction")
    suffix = f" (reduction {reduction})" if reduction is not None else ""
    return f"{function['max_dim']}{suffix}"


def render_golden(results: Mapping[str, Any], ok: bool) -> str:
    """Render a golden run: verdict, test counts, vectors, problems and warnings.

    Args:
        results: The run's ``results`` (a version-1 run has no ``max_dim``
            and no ``warnings``; its Max dim cells show a dash).
        ok: The run's ``ok``.

    Returns:
        Markdown text.
    """
    tests = results["tests"]
    lines = [
        f"Golden model: {'ok' if ok else 'NOT OK'}",
        f"Tests ({tests['runner']}): {tests['passed']} passed, {tests['failed']} failed, "
        f"{tests['errors']} errors, {tests['skipped']} skipped",
    ]
    lines += [tests["detail"]] if tests.get("detail") else []
    text = "\n".join(lines) + "\n"
    if results["functions"]:
        rows = (
            (
                f["op"],
                f["function"],
                str(f["vectors"]),
                _reach_cell(f),
                pi.format_number(f["max_error"]),
                pi.format_number(f["bound"]),
                f["metric"],
            )
            for f in results["functions"]
        )
        text += "\n" + render_table(_FUNCTIONS_HEADER, rows)
    if results.get("problems"):
        text += "\nProblems:\n" + "".join(f"- {p}\n" for p in results["problems"])
    if results.get("warnings"):
        text += "\nWarnings:\n" + "".join(f"- {w}\n" for w in results["warnings"])
    return text


def _render(record: runs.RunRecord) -> str:
    """Render a stored run of any kind."""
    results = record.results
    if record.kind == "workload":
        return pm.render_workload(results, record.id)
    if record.kind == "sweep":
        return pm.render_sweep(results, record.id)
    if record.kind == "kpi":
        return pm.render_kpis(results, record.id)
    if record.kind == "golden":
        return render_golden(results, record.ok)
    files = "".join(f"- {path}\n" for path in results.get("files", {}))
    note = f"\n{results['note']}\n" if results.get("note") else ""
    return f"Imported from {results.get('tool', record.engine)}:\n{files}{note}"


# --------------------------------------------------------------------------
# Analyses
# --------------------------------------------------------------------------


def cmd_workload(args: argparse.Namespace, io: Io) -> int:
    """Analyse the workloads and record a ``workload`` run."""
    root = project_dir(args.project_dir, io)
    model_rel, model = _load(root, args.model, pi.parse_model)
    results = pm.workload_results(pm.analyse_model(model))
    record = _save(args, io, root, "workload", [model_rel], {}, True, results)
    _print(args, io, record, pm.render_workload(results, record.id))
    return 0


def cmd_sweep(args: argparse.Namespace, io: Io) -> int:
    """Evaluate the design points and record a ``sweep`` run."""
    root = project_dir(args.project_dir, io)
    model_rel, model = _load(root, args.model, pi.parse_model)
    arch_rel, arch = _load(root, args.arch, pi.parse_arch)
    results = pm.sweep_results(pm.sweep(model, arch))
    record = _save(args, io, root, "sweep", [model_rel, arch_rel], {}, True, results)
    _print(args, io, record, pm.render_sweep(results, record.id))
    if results["best"] is None:
        warn(io, "npu-perf sweep: no design point meets the objective's constraints")
        return 1
    return 0


def cmd_kpi(args: argparse.Namespace, io: Io) -> int:
    """Evaluate the KPIs and record a ``kpi`` run."""
    root = project_dir(args.project_dir, io)
    model_rel, model = _load(root, args.model, pi.parse_model)
    arch_rel, arch = _load(root, args.arch, pi.parse_arch)
    kpis_rel, kpis = _load(root, args.kpis, pi.parse_kpis)
    rows = pm.evaluate_kpis(model, arch, kpis, args.point)
    point = args.point or kpis.point
    results = pm.kpi_results(point, rows)
    record = _save(
        args, io, root, "kpi", [model_rel, arch_rel, kpis_rel], {"point": point}, True, results
    )
    _print(args, io, record, pm.render_kpis(results, record.id))
    for row in rows:
        if row.reason:
            warn(io, f"npu-perf kpi: {row.id}: {row.reason}")
    failed = [row.id for row in rows if row.verdict == "Fail"]
    if failed:
        warn(io, f"npu-perf kpi: {len(failed)} of {len(rows)} KPIs fail: {', '.join(failed)}")
        return 1
    return 0


def cmd_golden(args: argparse.Namespace, io: Io) -> int:
    """Run the golden model and record a ``golden`` run."""
    root = project_dir(args.project_dir, io)
    model_dir = _inside(root, args.model_dir)
    workloads = _inside(root, args.model)
    result = gr.run_golden(root, model_dir, args.timeout, io.env, workloads=workloads)
    results = gr.results(result)
    params = {"model_dir": model_dir, "model": workloads}
    record = _save(args, io, root, "golden", result.inputs, params, result.ok, results)
    _print(args, io, record, render_golden(results, result.ok))
    return 0 if result.ok else 1


def cmd_import(args: argparse.Namespace, io: Io) -> int:
    """Record an external tool's output files as an ``import`` run."""
    root = project_dir(args.project_dir, io)
    files = [_existing(root, text) for text in args.file]
    inputs = [_existing(root, text) for text in args.input]
    digests = runs.input_digests(root, files)
    results = {"tool": args.tool, "files": digests, "note": args.note}
    record = _save(
        args, io, root, "import", [*files, *inputs], {}, True, results, (args.tool, "external")
    )
    _print(args, io, record, _render(record))
    return 0


# --------------------------------------------------------------------------
# Records
# --------------------------------------------------------------------------


def _stale(root: Path, record: runs.RunRecord) -> tuple[str, ...]:
    """The record's inputs that changed or disappeared."""
    return runs.stale_inputs(record, runs.input_digests(root, record.inputs))


def cmd_runs(args: argparse.Namespace, io: Io) -> int:
    """List the run records."""
    root = project_dir(args.project_dir, io)
    records, problems = runs.read_records(root)
    listed = [(record, _stale(root, record)) for _, record in sorted(records.items())]
    if args.json:
        data = {
            "runs": [
                {
                    "id": record.id,
                    "kind": record.kind,
                    "engine": record.engine,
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
        emit(io, f"no runs recorded in {runs.RUN_DIR}/")
        return 0
    rows = (
        (
            record.id,
            record.kind,
            record.engine,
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
    """Return the run IDs cited in the stage-2 documents.

    Args:
        root: Project root.

    Returns:
        Sorted distinct IDs found in ``docs/architecture-and-plan/**/*.md``
        (unreadable files are skipped). Control-table and revision-history rows
        are history, not citations, as for the gate's ``perf_runs_intact``.
    """
    found: set[str] = set()
    for path in sorted((root / DOCS_DIR).rglob("*.md")):
        try:
            text = path.read_text(encoding="utf-8")
            found.update(_RUN_REF.findall(citations.without_records(text)))
        except (OSError, UnicodeDecodeError):
            continue
    return tuple(sorted(found))


def _redo(record: runs.RunRecord) -> str:
    """How to refresh a stale run."""
    if record.kind == "import":
        return f"re-import the {record.engine} results"
    return f"re-run npu-perf {record.kind}"


def _status(
    root: Path,
    rid: str,
    records: Mapping[str, runs.RunRecord],
    problems: Mapping[str, str],
) -> dict[str, Any]:
    """Check one run: missing, invalid, stale, failed or ok."""
    path = runs.run_path(rid)
    record = records.get(rid)
    if record is None:
        if path in problems:
            return {"id": rid, "status": "invalid", "line": f"{rid}: invalid: {problems[path]}"}
        return {"id": rid, "status": "missing", "line": f"{rid}: missing ({path})"}
    stale = _stale(root, record)
    if stale:
        line = f"{rid}: stale: {', '.join(stale)} changed; {_redo(record)}"
        return {
            "id": rid,
            "status": "stale",
            "kind": record.kind,
            "stale": list(stale),
            "line": line,
        }
    if not record.ok:
        line = f"{rid}: failed ({record.kind} run is not ok)"
        return {"id": rid, "status": "failed", "kind": record.kind, "line": line}
    return {"id": rid, "status": "ok", "kind": record.kind, "line": f"{rid}: ok ({record.kind})"}


def cmd_check(args: argparse.Namespace, io: Io) -> int:
    """Check runs: present, valid, ok and not stale."""
    root = project_dir(args.project_dir, io)
    wanted = tuple(dict.fromkeys(args.runs)) or cited_runs(root)
    records, problems = runs.read_records(root)
    statuses = [_status(root, rid, records, problems) for rid in wanted]
    ok = all(status["status"] == "ok" for status in statuses)
    if args.json:
        cleaned = [{k: v for k, v in s.items() if k != "line"} for s in statuses]
        emit(io, json.dumps({"ok": ok, "runs": cleaned}, indent=2))
    elif not wanted:
        emit(io, f"no runs cited in {DOCS_DIR}/")
    for status in statuses if not args.json else ():
        emit(io, status["line"])
    return 0 if ok else 1


def cmd_show(args: argparse.Namespace, io: Io) -> int:
    """Print a stored run."""
    root = project_dir(args.project_dir, io)
    path = runs.run_path(args.run)
    if not (root / path).is_file():
        warn(io, f"npu-perf show: {args.run} is missing ({path})")
        return 1
    records, problems = runs.parse_records({path: (root / path).read_text(encoding="utf-8")})
    if path in problems:
        warn(io, f"npu-perf show: {args.run}: {problems[path]}")
        return 1
    record = records[args.run]
    stale = _stale(root, record)
    if stale:
        warn(io, f"npu-perf show: warning: {record.id} is stale: {', '.join(stale)} changed")
    if args.format == "json":
        emit(io, json.dumps(runs.record_to_dict(record), indent=2, ensure_ascii=False))
    else:
        io.stdout.write(_render(record))
    return 0


def cmd_mcp(args: argparse.Namespace, io: Io) -> int:
    """Serve the performance model over MCP until stdin closes."""
    from npu_harness import mcp_perf

    return mcp_perf.serve(io, main)


_COMMANDS: Mapping[str, Callable[[argparse.Namespace, Io], int]] = {
    "workload": cmd_workload,
    "sweep": cmd_sweep,
    "kpi": cmd_kpi,
    "golden": cmd_golden,
    "import": cmd_import,
    "runs": cmd_runs,
    "check": cmd_check,
    "show": cmd_show,
    "mcp": cmd_mcp,
}


def main(argv: Sequence[str] | None = None, io: Io | None = None) -> int:
    """Run ``npu-perf``.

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
    try:
        return _COMMANDS[args.command](args, io)
    except BrokenPipeError:
        raise  # guarded() ends quietly with 141
    except (pi.InputError, gr.GoldenError) as error:
        for problem in error.problems:
            warn(io, f"npu-perf {args.command}: {problem}")
        return 1
    except (runs.RunError, OSError, UnicodeDecodeError) as error:
        warn(io, f"npu-perf {args.command}: {error}")
        return 1
