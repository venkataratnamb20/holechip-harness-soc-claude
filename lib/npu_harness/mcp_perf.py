"""``npu-perf mcp``: the performance model as an MCP server over stdio (contract §10).

The ``perfmodel`` server gives agents the ``npu-perf`` operations as tools:

* ``workload``, ``sweep``, ``kpi``: analyse the workloads, evaluate the design
  points, evaluate the KPIs at the selected point; each records a run and
  returns the machine tables with the run ID in their Run column;
* ``golden``: run the golden model's tests and check its vectors;
* ``runs``, ``check``, ``show``: list the records, check cited runs (present,
  valid, ok, not stale), and print a stored run.

Each tool runs :func:`npu_harness.cli_perf.main` with captured streams, so the
server and the CLI behave the same. A negative verdict (a failing KPI, no
feasible point, a golden run that is not ok, a stale run) comes back as the
tool's content, not as an error: the analysis worked. Invalid inputs and usage
errors are results with ``isError: true``; unknown tools and malformed
requests are JSON-RPC errors. The protocol is that of the source-pack server
(:mod:`npu_harness.mcp_source`): JSON-RPC 2.0, one message per line, the
``initialize`` handshake of MCP 2024-11-05 to 2025-11-25.
"""

from __future__ import annotations

import io
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import Any

from npu_harness import __version__
from npu_harness.cli_common import Io
from npu_harness.mcp_source import PROTOCOL_VERSIONS, Tool, validate

__all__ = ["PROTOCOL_VERSIONS", "TOOLS", "argv_for", "errors_only", "handle", "run_tool", "serve"]

INSTRUCTIONS = (
    "Tools for the chip project's performance model (perf/model.toml, perf/arch.toml, "
    "perf/kpis.toml) and golden model (model/). workload, sweep and kpi record a run in "
    "perf/runs/ and return the Operator, Design-point, Roofline and KPI tables of the "
    "architecture documents; paste them as they are, with the RUN- ID in the Run column, and "
    "cite that RUN- ID for every number you take from them. Every power, energy and TOPS/W KPI "
    "states its plane (core or supply) in perf/kpis.toml; a supply KPI needs "
    "regulator_efficiency written in perf/arch.toml. golden runs the golden model's tests, "
    "checks its vectors and warns about vectors short of the production sizes of "
    "perf/model.toml. check tells whether the runs the documents cite are still valid: a run "
    "whose inputs changed is stale and must be re-run."
)

Runner = Callable[[Sequence[str], Io], int]

#: Tools whose exit code 1 is a verdict printed on stdout, not a failure to run.
VERDICTS = frozenset({"sweep", "kpi", "golden", "check"})

_FORMAT = {
    "type": "string",
    "enum": ["md", "json"],
    "description": "md: the machine tables (default); json: the run record",
}
_RECORD = {
    "type": "boolean",
    "description": "write the run record to perf/runs/ (default true)",
}
_MODEL = {"type": "string", "description": "workload file (default perf/model.toml)"}
_ARCH = {"type": "string", "description": "design-point file (default perf/arch.toml)"}
_RUN = {"type": "string", "description": "a run ID such as RUN-3fa9c2d1e0"}


def _tool(
    name: str,
    title: str,
    description: str,
    properties: Mapping[str, Mapping[str, Any]],
    required: tuple[str, ...] = (),
    positionals: tuple[str, ...] = (),
    read_only: bool = False,
) -> Tool:
    """Build a tool backed by the ``npu-perf`` subcommand of the same name."""
    return Tool(name, title, description, name, positionals, properties, required, read_only)


TOOLS: dict[str, Tool] = {
    tool.name: tool
    for tool in (
        _tool(
            "workload",
            "Analyse workloads",
            "Operations and external-memory bytes per operator for each workload phase "
            "(prefill and decode for a decoder) from perf/model.toml; records a workload run "
            "and returns the Operator table.",
            {"model": _MODEL, "record": _RECORD, "format": _FORMAT},
        ),
        _tool(
            "sweep",
            "Evaluate design points",
            "Put every design point of perf/arch.toml on the roofline of every workload phase: "
            "peak TOPS, area, power, attainable GOPS and bound; selects the objective's best "
            "feasible point. Records a sweep run; returns the Design-point and Roofline tables.",
            {"model": _MODEL, "arch": _ARCH, "record": _RECORD, "format": _FORMAT},
        ),
        _tool(
            "kpi",
            "Evaluate KPIs",
            "Evaluate the KPIs of perf/kpis.toml at the selected design point: modelled value, "
            "margin against the target and verdict. A power, energy or TOPS/W KPI without a "
            "plane (core or supply), or on the supply plane with a defaulted "
            "regulator_efficiency, fails with its reason. Records a kpi run; returns the KPI "
            "table.",
            {
                "model": _MODEL,
                "arch": _ARCH,
                "kpis": {"type": "string", "description": "KPI file (default perf/kpis.toml)"},
                "point": {
                    "type": "string",
                    "pattern": r"^DP-\d{2,}$",
                    "description": "design point (default: point in perf/kpis.toml)",
                },
                "record": _RECORD,
                "format": _FORMAT,
            },
        ),
        _tool(
            "golden",
            "Run the golden model",
            "Run the golden model's tests (model/tests) without writing caches and check every "
            "vector file of model/vectors/manifest.toml against its hash and error bound. "
            "Records a golden run with each function's largest vector dimension, and warns "
            "about probability outputs without a row-sum check, vectors shorter than the "
            "production sizes of the workload file and an outdated golden-model template.",
            {
                "model_dir": {"type": "string", "description": "model folder (default model)"},
                "model": {
                    "type": "string",
                    "description": "workload file whose sizes the vectors reach "
                    "(default perf/model.toml)",
                },
                "timeout": {"type": "integer", "minimum": 1, "description": "seconds (600)"},
                "record": _RECORD,
                "format": _FORMAT,
            },
        ),
        _tool(
            "runs",
            "List runs",
            "List the run records in perf/runs/: ID, kind, engine, creation time, ok and which "
            "inputs changed since (stale).",
            {},
            read_only=True,
        ),
        _tool(
            "check",
            "Check cited runs",
            "Check runs (default: every RUN- ID cited in docs/architecture-and-plan/): present, "
            "valid, ok and not stale. Run before a gate.",
            {"runs": {"type": "array", "items": {"type": "string"}, "description": "run IDs"}},
            positionals=("runs",),
            read_only=True,
        ),
        _tool(
            "show",
            "Show a run",
            "Print a stored run's tables (or its record as JSON); warns when the run is stale.",
            {"run": _RUN, "format": _FORMAT},
            required=("run",),
            positionals=("run",),
            read_only=True,
        ),
    )
}


def argv_for(tool: Tool, arguments: Mapping[str, Any]) -> list[str]:
    """Build the ``npu-perf`` arguments for a tool call.

    Options go first as ``--key=value`` (``record: false`` becomes
    ``--no-record``) and positionals after ``--``, so a value that starts with
    a dash is never read as an option.

    Args:
        tool: The tool.
        arguments: Validated arguments.

    Returns:
        The argument vector, without the program name.
    """
    argv = [tool.command]
    order = tool.definition()["inputSchema"]["properties"]
    for key in order:
        if key not in arguments or key in tool.positionals:
            continue
        value = arguments[key]
        if key == "record":
            argv += [] if value else ["--no-record"]
            continue
        argv.append(f"--{key.replace('_', '-')}={value}")
    rest: list[str] = []
    for key in tool.positionals:
        value = arguments.get(key, [])
        rest += value if isinstance(value, list) else [value]
    return [*argv, "--", *rest] if rest else argv


def errors_only(stderr: str) -> str:
    """Keep the ``error:`` lines of an argparse failure, without the usage text.

    Args:
        stderr: Captured standard error.

    Returns:
        The error lines, or the whole text when there are none.
    """
    lines = [line for line in stderr.splitlines() if "error:" in line]
    return "\n".join(lines) if lines else stderr


def _result(text: str, error: bool) -> dict[str, Any]:
    """A ``CallToolResult`` with one text item."""
    return {"content": [{"type": "text", "text": text}], "isError": error}


def run_tool(tool: Tool, arguments: Mapping[str, Any], io_: Io, run: Runner) -> dict[str, Any]:
    """Run one tool call.

    Args:
        tool: The tool.
        arguments: Its arguments.
        io_: The server's I/O bundle (environment and working directory).
        run: The CLI entry point.

    Returns:
        The ``CallToolResult``.
    """
    problem = validate(tool, arguments)
    if problem:
        return _result(f"{tool.name}: {problem}", True)
    out, err = io.StringIO(), io.StringIO()
    code = run(argv_for(tool, arguments), replace(io_, stdin=io.StringIO(), stdout=out, stderr=err))
    stdout, stderr = out.getvalue(), err.getvalue().strip()
    if code == 2:
        return _result(errors_only(stderr), True)
    text = "\n".join(part for part in (stdout.rstrip("\n"), stderr) if part)
    verdict = tool.name in VERDICTS and bool(stdout.strip())
    return _result(text, code != 0 and not verdict)


def _error(ident: Any, code: int, message: str) -> dict[str, Any]:
    """A JSON-RPC error response."""
    return {"jsonrpc": "2.0", "id": ident, "error": {"code": code, "message": message}}


def _initialize(params: Mapping[str, Any]) -> dict[str, Any]:
    """The ``initialize`` result, with the protocol version agreed."""
    asked = params.get("protocolVersion")
    return {
        "protocolVersion": asked if asked in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
        "capabilities": {"tools": {"listChanged": False}},
        "serverInfo": {
            "name": "npu-perfmodel",
            "title": "npu performance model",
            "version": __version__,
        },
        "instructions": INSTRUCTIONS,
    }


def _call(ident: Any, params: Any, io_: Io, run: Runner) -> dict[str, Any]:
    """Answer ``tools/call``."""
    if not isinstance(params, dict):
        return _error(ident, -32602, "params must be an object")
    tool = TOOLS.get(str(params.get("name")))
    if tool is None:
        return _error(ident, -32602, f"Unknown tool: {params.get('name')}")
    arguments = params.get("arguments", {})
    if not isinstance(arguments, dict):
        return _error(ident, -32602, "arguments must be an object")
    return {"jsonrpc": "2.0", "id": ident, "result": run_tool(tool, arguments, io_, run)}


def _default_runner() -> Runner:
    """The CLI entry point (imported late: the CLI imports this module)."""
    from npu_harness.cli_perf import main

    return main


def handle(message: Mapping[str, Any], io_: Io, run: Runner | None = None) -> dict | None:
    """Answer one JSON-RPC message.

    Args:
        message: A decoded JSON object.
        io_: The server's I/O bundle.
        run: The CLI entry point (default :func:`npu_harness.cli_perf.main`).

    Returns:
        The response, or None for notifications and for responses sent to us.
    """
    ident, method = message.get("id"), message.get("method")
    if "id" not in message or (method is None and ("result" in message or "error" in message)):
        return None
    if not isinstance(method, str):
        return _error(ident, -32600, "invalid request: method must be a string")
    params = message.get("params")
    if method == "initialize":
        result = _initialize(params if isinstance(params, dict) else {})
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [tool.definition() for tool in TOOLS.values()]}
    elif method == "tools/call":
        return _call(ident, params, io_, run or _default_runner())
    else:
        return _error(ident, -32601, f"Method not found: {method}")
    return {"jsonrpc": "2.0", "id": ident, "result": result}


def _decode(line: str) -> tuple[dict | None, dict | None]:
    """Decode one line: the message, or the error response to send instead."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError as error:
        return None, _error(None, -32700, f"parse error: {error}")
    if not isinstance(message, dict):
        return None, _error(None, -32600, "invalid request: expected a JSON object")
    return message, None


def serve(io_: Io, run: Runner | None = None) -> int:
    """Serve MCP over the bundle's stdin and stdout until stdin closes.

    Args:
        io_: The I/O bundle; only JSON-RPC messages are written to its stdout.
        run: The CLI entry point (default :func:`npu_harness.cli_perf.main`).

    Returns:
        0 when the client closes the connection.
    """
    for stream in (io_.stdin, io_.stdout):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    for line in iter(io_.stdin.readline, ""):
        if not line.strip():
            continue
        message, reply = _decode(line)
        if message is not None:
            reply = handle(message, io_, run)
        if reply is not None:
            io_.stdout.write(json.dumps(reply) + "\n")
            io_.stdout.flush()
    return 0
