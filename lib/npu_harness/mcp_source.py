"""``npu-source mcp``: the project's source pack as an MCP server over stdio.

An agent that cannot run shell commands, or a tool that prefers MCP, gets the
same six operations as the ``npu-source`` CLI:

* ``fetch``: download a datasheet, paper or page into ``docs/research/sources/``;
* ``add``: record a file the user saved from a browser;
* ``read``: the text of a stored source or of any PDF, with ``--- page N ---``
  markers, clipped at a page boundary when long;
* ``find``: search the stored texts, one ``<name> p.<N>: <line>`` per hit;
* ``list`` and ``check``: the stored sources, and whether every file is present
  and unchanged.

Each tool runs :func:`npu_harness.cli_source.main` with captured streams, so the
server and the CLI behave the same. The server speaks JSON-RPC 2.0, one message
per line, with the ``initialize`` handshake of MCP 2024-11-05 to 2025-11-25
(clients of later versions fall back to it, as the 2026-07-28 specification
describes for servers that answer ``server/discover`` with an error). The
project folder is the ``project_dir`` argument, else ``$CLAUDE_PROJECT_DIR``,
else the server's working directory, as for the CLI. Only the standard library
is used.
"""

from __future__ import annotations

import io
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from npu_harness import __version__
from npu_harness.cli_common import Io

PROTOCOL_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
MAX_CHARS = 40_000
MIN_CHARS = 1_000
ENGINES = ("auto", "builtin", "pdftotext")

INSTRUCTIONS = (
    "Tools for the chip project's source pack in docs/research/sources/: fetch downloads a "
    "datasheet, paper or page and prints its [S#] citation line; add records a file the user "
    "saved from a browser when a site refuses downloads; read and find give text page by page, "
    "so cite the page (for example [S3] p. 4); list and check show the pack. PDFs are read "
    "without installing anything: never install software to read a PDF. A U+FFFD in the text is "
    "a character the PDF does not map; check such values against the rendered page."
)

Runner = Callable[[Sequence[str], Io], int]

_PROJECT_DIR = {
    "type": "string",
    "description": "chip project root (default: $CLAUDE_PROJECT_DIR, else the working directory)",
}
_STORE = {
    "title": {"type": "string", "description": "human title for the citation"},
    "name": {"type": "string", "description": "file name stem (default: from the title or URL)"},
    "engine": {
        "type": "string",
        "enum": list(ENGINES),
        "description": "PDF text engine: auto (built-in, then pdftotext if installed)",
    },
    "published": {
        "type": "string",
        "pattern": r"^(\d{4}(-\d{2}){0,2}|undated)$",
        "description": (
            "the document's own date (YYYY, YYYY-MM or YYYY-MM-DD; a repository file pinned at a "
            "commit: its commit date), not the access date; undated when it carries no date"
        ),
    },
}
_MARK = re.compile(r"(?m)^--- page (\d+) ---$")


@dataclass(frozen=True)
class Tool:
    """One MCP tool backed by an ``npu-source`` subcommand.

    Attributes:
        name: Tool name.
        title: Display title.
        description: What it does, for the model.
        command: The ``npu-source`` subcommand.
        positionals: Arguments passed as positionals, in order.
        properties: JSON Schema of each argument (``project_dir`` is added).
        required: Required arguments.
        read_only: Whether the tool changes nothing.
        open_world: Whether the tool reaches the network.
    """

    name: str
    title: str
    description: str
    command: str
    positionals: tuple[str, ...]
    properties: Mapping[str, Mapping[str, Any]]
    required: tuple[str, ...]
    read_only: bool
    open_world: bool = False

    def definition(self) -> dict[str, Any]:
        """The tool as listed by ``tools/list``."""
        schema: dict[str, Any] = {
            "type": "object",
            "properties": {**self.properties, "project_dir": _PROJECT_DIR},
            "additionalProperties": False,
        }
        if self.required:
            schema["required"] = list(self.required)
        return {
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "inputSchema": schema,
            "annotations": {
                "title": self.title,
                "readOnlyHint": self.read_only,
                "destructiveHint": False,
                "idempotentHint": True,
                "openWorldHint": self.open_world,
            },
        }


TOOLS: dict[str, Tool] = {
    tool.name: tool
    for tool in (
        Tool(
            "fetch",
            "Download a source",
            "Download a datasheet, paper or web page into the project's source pack "
            "(docs/research/sources/), extract its text and print the [S#] line to cite it. "
            "Fetching the same URL again updates it. If the site refuses (HTTP 403, a login or "
            "cookie page), ask the user to save the file in a browser and use add.",
            "fetch",
            ("url",),
            {"url": {"type": "string", "description": "http(s) URL of the PDF or page"}, **_STORE},
            ("url",),
            read_only=False,
            open_world=True,
        ),
        Tool(
            "add",
            "Record a saved file",
            "Record a file the user downloaded by hand: copy it into the source pack, extract its "
            "text and print the [S#] line. Give the URL it came from.",
            "add",
            ("path",),
            {
                "path": {"type": "string", "description": "the saved file"},
                "url": {"type": "string", "description": "where the file came from"},
                **_STORE,
            },
            ("path", "url"),
            read_only=False,
        ),
        Tool(
            "read",
            "Read pages",
            "Text of a stored source (by name) or of any PDF, HTML or text file (by path), with a "
            "'--- page N ---' line before each page. Long text stops at a page boundary and says "
            "which pages to ask for next. Warnings (scanned pages, unmapped glyphs) come last.",
            "text",
            ("source",),
            {
                "source": {"type": "string", "description": "stored source name, or a file path"},
                "pages": {
                    "type": "string",
                    "pattern": r"^\d+(-\d+)?$",
                    "description": "7 or 3-5 (default: all)",
                },
                "max_chars": {
                    "type": "integer",
                    "minimum": MIN_CHARS,
                    "description": f"most characters to return (default {MAX_CHARS})",
                },
            },
            ("source",),
            read_only=True,
        ),
        Tool(
            "find",
            "Search sources",
            "Search the stored texts with a regular expression; each hit is '<name> p.<N>: <line>' "
            "so the page can be cited.",
            "find",
            ("pattern", "names"),
            {
                "pattern": {"type": "string", "description": "regular expression"},
                "names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "only these sources",
                },
                "ignore_case": {"type": "boolean", "description": "case-insensitive"},
            },
            ("pattern",),
            read_only=True,
        ),
        Tool(
            "list",
            "List sources",
            "List the stored sources: name, pages, size, retrieval date and title.",
            "list",
            (),
            {},
            (),
            read_only=True,
        ),
        Tool(
            "check",
            "Check the source pack",
            "Check that every source in sources.toml is present and unchanged; each problem comes "
            "with the command that restores it. Run before a gate.",
            "check",
            (),
            {},
            (),
            read_only=True,
        ),
    )
}

_TYPES: dict[str, tuple[Callable[[Any], bool], str]] = {
    "string": (lambda value: isinstance(value, str), "a string"),
    "boolean": (lambda value: isinstance(value, bool), "a boolean"),
    "integer": (
        lambda value: isinstance(value, int) and not isinstance(value, bool),
        "an integer",
    ),
    "array": (
        lambda value: isinstance(value, list) and all(isinstance(item, str) for item in value),
        "a list of strings",
    ),
}


def validate(tool: Tool, arguments: Mapping[str, Any]) -> str | None:
    """Check tool arguments against the tool's schema.

    Args:
        tool: The tool.
        arguments: The arguments sent.

    Returns:
        The first problem, or None when the arguments fit.
    """
    schema = tool.definition()["inputSchema"]["properties"]
    for key in arguments:
        if key not in schema:
            return f"unknown argument: {key}"
    for key in tool.required:
        if key not in arguments:
            return f"missing required argument: {key}"
    for key, value in arguments.items():
        spec = schema[key]
        fits, wanted = _TYPES[spec["type"]]
        if not fits(value):
            return f"argument {key} must be {wanted}"
        if "enum" in spec and value not in spec["enum"]:
            return f"argument {key} must be one of {', '.join(spec['enum'])}"
        if "minimum" in spec and value < spec["minimum"]:
            return f"argument {key} must be at least {spec['minimum']}"
    return None


def argv_for(tool: Tool, arguments: Mapping[str, Any]) -> list[str]:
    """Build the ``npu-source`` arguments for a tool call.

    Options go first as ``--key=value`` and positionals after ``--``, so a
    value that starts with a dash is never read as an option.

    Args:
        tool: The tool.
        arguments: Validated arguments.

    Returns:
        The argument vector, without the program name.
    """
    argv = [tool.command]
    if arguments.get("ignore_case"):
        argv.append("-i")
    for key in ("url", "title", "name", "engine", "published", "pages", "project_dir"):
        if key in arguments and key not in tool.positionals:
            argv.append(f"--{key.replace('_', '-')}={arguments[key]}")
    rest: list[str] = []
    for key in tool.positionals:
        value = arguments.get(key, [])
        rest += value if isinstance(value, list) else [value]
    return [*argv, "--", *rest] if rest else argv


def clip(text: str, limit: int) -> str:
    """Shorten page-marked text to at most ``limit`` characters plus a note.

    Whole pages are kept when at least one fits; otherwise the text is cut.

    Args:
        text: Text with ``--- page N ---`` markers.
        limit: Most characters to keep.

    Returns:
        The text, or its start with a note saying what to ask for next.
    """
    if len(text) <= limit:
        return text
    marks = list(_MARK.finditer(text))
    ends = [mark.start() for mark in marks[1:]] + [len(text)]
    kept = [index for index, end in enumerate(ends) if end <= limit]
    if not kept:
        return f"{text[:limit]}\n[cut at {limit:,} characters: ask for fewer pages]\n"
    numbers = [int(mark.group(1)) for mark in marks]
    shown, last = numbers[kept[-1]], numbers[-1]
    note = (
        f"[pages {numbers[0]}-{shown} shown of {numbers[0]}-{last}; "
        f'call read with pages "{shown + 1}-{last}" for the rest]\n'
    )
    return text[: ends[kept[-1]]] + note


def _errors_only(stderr: str) -> str:
    """Keep the ``error:`` lines of an argparse failure, without the usage text."""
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
    if tool.name == "find" and code == 1 and not stdout and not stderr:
        return _result(f"no matches for {arguments['pattern']}", False)
    if code == 2:
        return _result(_errors_only(stderr), True)
    if tool.name == "read" and code == 0:
        stdout = clip(stdout, arguments.get("max_chars", MAX_CHARS))
    text = "\n".join(part for part in (stdout.rstrip("\n"), stderr) if part)
    return _result(text, code != 0)


def _error(ident: Any, code: int, message: str) -> dict[str, Any]:
    """A JSON-RPC error response."""
    return {"jsonrpc": "2.0", "id": ident, "error": {"code": code, "message": message}}


def _initialize(params: Mapping[str, Any]) -> dict[str, Any]:
    """The ``initialize`` result, with the protocol version agreed."""
    asked = params.get("protocolVersion")
    return {
        "protocolVersion": asked if asked in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
        "capabilities": {"tools": {"listChanged": False}},
        "serverInfo": {"name": "npu-sources", "title": "npu source pack", "version": __version__},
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
    from npu_harness.cli_source import main

    return main


def handle(message: Mapping[str, Any], io_: Io, run: Runner | None = None) -> dict | None:
    """Answer one JSON-RPC message.

    Args:
        message: A decoded JSON object.
        io_: The server's I/O bundle.
        run: The CLI entry point (default :func:`npu_harness.cli_source.main`).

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
        run: The CLI entry point (default :func:`npu_harness.cli_source.main`).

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
