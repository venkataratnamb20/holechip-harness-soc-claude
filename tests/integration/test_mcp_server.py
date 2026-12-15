"""Integration test: start the source-pack MCP server the way Claude Code does and talk to it.

The command comes from the plugin's ``.mcp.json`` with ``${CLAUDE_PLUGIN_ROOT}``
expanded, and the session runs over real pipes: initialize, the initialized
notification, tools/list, then add, find and read on a real PDF.
"""

from __future__ import annotations

import json
import os
import subprocess

from tests.conftest import FIXTURES
from tests.hookrun import ROOT

PDF = FIXTURES / "pdf" / "reportlab-datasheet.pdf"


def launch(project):
    """Start the server from .mcp.json with the environment Claude Code gives it."""
    server = json.loads((ROOT / ".mcp.json").read_text())["mcpServers"]["sources"]
    command = [server["command"], *server["args"]]
    command = [part.replace("${CLAUDE_PLUGIN_ROOT}", str(ROOT)) for part in command]
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project), "CLAUDE_PLUGIN_ROOT": str(ROOT)}
    return subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env=env,
        cwd=project,
    )


def exchange(process, message):
    """Send one message; read one reply line when the message is a request."""
    process.stdin.write(json.dumps(message) + "\n")
    process.stdin.flush()
    return json.loads(process.stdout.readline()) if "id" in message else None


def tool(process, ident, name, arguments):
    """Call a tool and return its result."""
    params = {"name": name, "arguments": arguments}
    message = {"jsonrpc": "2.0", "id": ident, "method": "tools/call", "params": params}
    reply = exchange(process, message)
    assert reply["id"] == ident
    return reply["result"]


def test_a_full_session_over_stdio(tmp_path):
    """A client can initialize, list the tools and read a datasheet by page."""
    process = launch(tmp_path)
    try:
        init = exchange(
            process,
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "pytest", "version": "1"},
                },
            },
        )
        assert init["result"]["protocolVersion"] == "2025-06-18"
        exchange(process, {"jsonrpc": "2.0", "method": "notifications/initialized"})
        listed = exchange(process, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [item["name"] for item in listed["result"]["tools"]]
        assert names == ["fetch", "add", "read", "find", "list", "check"]
        added = tool(
            process, 3, "add", {"path": str(PDF), "url": "https://vendor.example/lir32.pdf"}
        )
        assert not added["isError"], added
        assert (tmp_path / "docs" / "research" / "sources" / "sources.toml").is_file()
        found = tool(process, 4, "find", {"pattern": "register 0x24"})
        assert "p.2:" in found["content"][0]["text"]
        page = tool(process, 5, "read", {"source": "reportlab-datasheet", "pages": "1"})
        assert "Supply current" in page["content"][0]["text"]
        assert "μA" in page["content"][0]["text"]
    finally:
        process.stdin.close()
        assert process.wait(timeout=30) == 0
        process.stdout.close()
        process.stderr.close()
