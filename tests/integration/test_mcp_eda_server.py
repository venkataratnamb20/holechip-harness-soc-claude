"""Integration test: start the eda MCP server the way Claude Code does and talk to it."""

from __future__ import annotations

import json
import os
import subprocess

from tests.hookrun import ROOT
from tests.unit.test_tttile import tile


def test_a_session_over_stdio_checks_the_tile(tmp_path):
    """initialize, tools/list and eda_tt_check over real pipes from .mcp.json's command."""
    project = tile(tmp_path / "chip")
    server = json.loads((ROOT / ".mcp.json").read_text())["mcpServers"]["eda"]
    command = [
        part.replace("${CLAUDE_PLUGIN_ROOT}", str(ROOT))
        for part in (server["command"], *server["args"])
    ]
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project), "CLAUDE_PLUGIN_ROOT": str(ROOT)}
    messages = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2025-06-18"},
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "eda_tt_check", "arguments": {}},
        },
    ]
    done = subprocess.run(
        command,
        input="".join(json.dumps(m) + "\n" for m in messages),
        capture_output=True,
        text=True,
        env=env,
        cwd=project,
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    init, listed, checked = (json.loads(line) for line in done.stdout.splitlines())
    assert init["result"]["serverInfo"]["name"] == "npu-eda"
    assert len(listed["result"]["tools"]) == 8
    (content,) = checked["result"]["content"]
    assert checked["result"]["isError"] is False and "tt check: 0 errors" in content["text"]
    assert len(list((project / "eda" / "runs").glob("RUN-*.json"))) == 1


def test_every_tool_config_names_the_eda_server():
    """Claude Code uses the bundled launcher; Codex and Cursor use npu-eda on PATH."""
    claude = json.loads((ROOT / ".mcp.json").read_text())["mcpServers"]["eda"]
    assert claude == {
        "type": "stdio",
        "command": "${CLAUDE_PLUGIN_ROOT}/scripts/cli/npu-eda",
        "args": ["mcp"],
    }
    for rel in (".codex-plugin/mcp.json", ".cursor-plugin/mcp.json"):
        assert json.loads((ROOT / rel).read_text())["mcpServers"]["eda"] == {
            "command": "npu-eda",
            "args": ["mcp"],
        }
