"""``npu-eda mcp``: the open-source EDA runs as an MCP server over stdio (contract §10).

The ``eda`` server gives agents the ``npu-eda`` operations as tools, named
``mcp__plugin_npu_eda__<tool>`` in Claude Code:

* ``eda_doctor``: tool paths and versions;
* ``eda_lint``, ``eda_sim``, ``eda_synth``, ``eda_dftcheck``, ``eda_tt_check``:
  run one target (or the tile) and record a run in ``eda/runs/``, returning
  the run ID and the findings (``json: true``: the record);
* ``eda_runs``, ``eda_show``: list the records and print one.

Each tool runs :func:`npu_harness.cli_eda.main` with captured streams, so the
server and the CLI behave the same. A negative verdict (lint findings, a
failing test, a tile that does not fit) comes back as the tool's content, not
as an error: the run worked. A missing tool, invalid inputs and usage errors
are results with ``isError: true``; unknown tools and malformed requests are
JSON-RPC errors. The protocol is that of the other servers
(:mod:`npu_harness.mcp_source`): JSON-RPC 2.0, one message per line, MCP
2024-11-05 to 2025-11-25.
"""

from __future__ import annotations

import io
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import Any

from npu_harness import __version__
from npu_harness.cli_common import Io
from npu_harness.mcp_perf import errors_only
from npu_harness.mcp_source import PROTOCOL_VERSIONS, Tool, validate

__all__ = ["PROTOCOL_VERSIONS", "TOOLS", "argv_for", "handle", "run_tool", "serve"]

INSTRUCTIONS = (
    "Tools for the chip project's open-source EDA flow (eda/config.toml targets: pilot for the "
    "Tiny Tapeout tile, production). eda_lint, eda_sim, eda_synth, eda_dftcheck and eda_tt_check "
    "each record a run in eda/runs/ and return its RUN- ID with the findings; cite that RUN- ID "
    "in docs/design/ and docs/verification/ for every result you take from it. Waive a finding "
    "only through an Approved row of docs/design/waivers.md, never by changing the tool flags. "
    "Run eda_doctor first when a tool is reported missing."
)

Runner = Callable[[Sequence[str], Io], int]

#: Tools whose exit code 1 is a verdict printed on stdout, not a failure to run.
VERDICTS = frozenset(
    {"eda_doctor", "eda_lint", "eda_sim", "eda_synth", "eda_dftcheck", "eda_tt_check"}
)

_TARGET = {"type": "string", "description": "target of eda/config.toml (default: pilot)"}
_RECORD = {"type": "boolean", "description": "write the run record to eda/runs/ (default true)"}
_JSON = {"type": "boolean", "description": "return the run record as JSON (default: text)"}
_RUN = {"type": "string", "description": "a run ID such as RUN-3fa9c2d1e0"}


def _tool(
    name: str,
    title: str,
    command: str,
    description: str,
    properties: Mapping[str, Mapping[str, Any]],
    required: tuple[str, ...] = (),
    positionals: tuple[str, ...] = (),
    read_only: bool = False,
) -> Tool:
    """Build a tool backed by an ``npu-eda`` subcommand."""
    return Tool(name, title, description, command, positionals, properties, required, read_only)


TOOLS: dict[str, Tool] = {
    tool.name: tool
    for tool in (
        _tool(
            "eda_doctor",
            "Check the EDA tools",
            "doctor",
            "Find Icarus Verilog, Verilator, Yosys, SymbiYosys, EQY, Verible, nextpnr and cocotb "
            "(PATH, $NPU_EDA_HOME/bin, [tools] home) and report their versions; fails when a "
            "simulator, Yosys or cocotb is missing.",
            {"json": _JSON},
            read_only=True,
        ),
        _tool(
            "eda_lint",
            "Lint RTL",
            "lint",
            "Lint a target with Verilator --lint-only -Wall (and Verible when installed), apply "
            "the Approved waivers of docs/design/waivers.md and record a lint run.",
            {"target": _TARGET, "record": _RECORD, "json": _JSON},
        ),
        _tool(
            "eda_sim",
            "Run cocotb tests",
            "sim",
            "Run the cocotb tests of a target (make in each sim_dirs folder; Icarus by default) "
            "and record a sim run with each test's result and the golden vector files the test "
            "files name.",
            {
                "target": _TARGET,
                "dir": {"type": "string", "description": "one cocotb folder instead of sim_dirs"},
                "test": {"type": "string", "description": "run one test (function name)"},
                "seed": {"type": "integer", "minimum": 0, "description": "random seed"},
                "set": {
                    "type": "string",
                    "description": "one make variable as NAME=VALUE, such as WAVES=1",
                },
                "simulator": {
                    "type": "string",
                    "enum": ["icarus", "verilator"],
                    "description": "simulator (default icarus)",
                },
                "record": _RECORD,
                "json": _JSON,
            },
        ),
        _tool(
            "eda_synth",
            "Quick synthesis",
            "synth",
            "Synthesise a target with Yosys: cells, flops, latches, blackboxes, area (liberty or "
            "per-PDK estimate) and, for the pilot, the fill of its Tiny Tapeout tile against the "
            "G5 headroom. Records a synth run.",
            {
                "target": _TARGET,
                "liberty": {"type": "string", "description": "liberty file (project-relative)"},
                "headroom": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "tile_area_headroom_pct; may only raise G5's value",
                },
                "record": _RECORD,
                "json": _JSON,
            },
        ),
        _tool(
            "eda_dftcheck",
            "Check DFT rules",
            "dftcheck",
            "Apply the DFT rules to a target with Yosys: latches, combinational loops, flops on "
            "clocks the SDC does not declare, gated clocks and asynchronous resets without a "
            "test bypass, undriven and multi-driven nets. Records a dftcheck run.",
            {"target": _TARGET, "record": _RECORD, "json": _JSON},
        ),
        _tool(
            "eda_tt_check",
            "Check the Tiny Tapeout tile",
            "tt check",
            "Apply Tiny Tapeout's precheck rules to pilot/tt/ (info.yaml, docs/info.md, sources, "
            "the eight top-module ports) and the Pin table of docs/design/tile-integration.md. "
            "Records a ttcheck run.",
            {
                "pdk": {"type": "string", "description": "PDK (default: the pilot target's)"},
                "record": _RECORD,
                "json": _JSON,
            },
        ),
        _tool(
            "eda_runs",
            "List EDA runs",
            "runs",
            "List the run records in eda/runs/: ID, kind, target, creation time, ok and which "
            "inputs changed since (stale).",
            {
                "kind": {
                    "type": "string",
                    "enum": ["lint", "sim", "synth", "dftcheck", "ttcheck", "import"],
                    "description": "only runs of this kind",
                },
                "json": _JSON,
            },
            read_only=True,
        ),
        _tool(
            "eda_show",
            "Show an EDA run",
            "show",
            "Print a stored EDA run's findings or numbers (or its record as JSON); warns when the "
            "run is stale.",
            {"run": _RUN, "json": _JSON},
            required=("run",),
            positionals=("run",),
            read_only=True,
        ),
    )
}


def argv_for(tool: Tool, arguments: Mapping[str, Any]) -> list[str]:
    """Build the ``npu-eda`` arguments for a tool call.

    Options go first (``record: false`` becomes ``--no-record``, a true
    boolean a bare flag) and positionals after ``--``.

    Args:
        tool: The tool.
        arguments: Validated arguments.

    Returns:
        The argument vector, without the program name.
    """
    argv = tool.command.split()
    for key in tool.definition()["inputSchema"]["properties"]:
        if key not in arguments or key in tool.positionals:
            continue
        value = arguments[key]
        flag = f"--{key.replace('_', '-')}"
        if key == "record":
            argv += [] if value else ["--no-record"]
        elif isinstance(value, bool):
            argv += [flag] if value else []
        else:
            argv.append(f"{flag}={value}")
    rest = [str(arguments[key]) for key in tool.positionals if key in arguments]
    return [*argv, "--", *rest] if rest else argv


def _result(text: str, error: bool) -> dict[str, Any]:
    """A ``CallToolResult`` with one text item."""
    return {"content": [{"type": "text", "text": text}], "isError": error}


def run_tool(tool: Tool, arguments: Mapping[str, Any], io_: Io, run: Runner) -> dict[str, Any]:
    """Run one tool call.

    Args:
        tool: The tool.
        arguments: Its arguments.
        io_: The server's I/O bundle.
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
        "serverInfo": {"name": "npu-eda", "title": "npu open-source EDA", "version": __version__},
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
    from npu_harness.cli_eda import main

    return main


def handle(message: Mapping[str, Any], io_: Io, run: Runner | None = None) -> dict | None:
    """Answer one JSON-RPC message.

    Args:
        message: A decoded JSON object.
        io_: The server's I/O bundle.
        run: The CLI entry point (default :func:`npu_harness.cli_eda.main`).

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
        run: The CLI entry point (default :func:`npu_harness.cli_eda.main`).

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
