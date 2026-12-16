"""Integration test: start the perfmodel MCP server the way Claude Code does and talk to it.

The command comes from the plugin's ``.mcp.json`` with ``${CLAUDE_PLUGIN_ROOT}``
expanded, and the session runs over real pipes: initialize, the initialized
notification, tools/list, then workload, sweep and check in a project.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

from npu_harness import entry
from tests.cli.test_cli_perf import make_project
from tests.hookrun import ROOT


def launch(project):
    """Start the server from .mcp.json with the environment Claude Code gives it."""
    server = json.loads((ROOT / ".mcp.json").read_text())["mcpServers"]["perfmodel"]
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
    """Call a tool and return its text and error flag."""
    params = {"name": name, "arguments": arguments}
    reply = exchange(
        process, {"jsonrpc": "2.0", "id": ident, "method": "tools/call", "params": params}
    )
    assert reply["id"] == ident
    (content,) = reply["result"]["content"]
    return content["text"], reply["result"]["isError"]


def test_a_full_session_over_stdio(tmp_path):
    """A client can initialize, list the tools, model the workloads and check its runs."""
    project = make_project(tmp_path / "chip")
    process = launch(project)
    try:
        init = exchange(
            process,
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2025-06-18", "capabilities": {}},
            },
        )
        assert init["result"]["protocolVersion"] == "2025-06-18"
        assert init["result"]["serverInfo"]["name"] == "npu-perfmodel"
        exchange(process, {"jsonrpc": "2.0", "method": "notifications/initialized"})
        listed = exchange(process, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [t["name"] for t in listed["result"]["tools"]]
        assert names == ["workload", "sweep", "kpi", "golden", "runs", "check", "show"]
        text, error = tool(process, 3, "workload", {})
        assert not error and "| Workload | Phase | Operator |" in text
        workload = text.split()[1]
        text, error = tool(process, 4, "sweep", {})
        assert not error and "| DP-02 |" in text
        sweep = text.split()[1]
        text, error = tool(process, 5, "check", {"runs": [workload, sweep]})
        assert not error
        assert f"{workload}: ok (workload)" in text and f"{sweep}: ok (sweep)" in text
    finally:
        process.stdin.close()
        assert process.wait(timeout=30) == 0
        process.stdout.close()
        process.stderr.close()
    assert sorted(p.name for p in (project / "perf" / "runs").iterdir()) == sorted(
        [f"{workload}.json", f"{sweep}.json"]
    )


def test_every_tool_config_names_the_perfmodel_server():
    """Claude Code uses the bundled launcher; Codex and Cursor use npu-perf on PATH."""
    claude = json.loads((ROOT / ".mcp.json").read_text())["mcpServers"]["perfmodel"]
    assert claude == {
        "type": "stdio",
        "command": "${CLAUDE_PLUGIN_ROOT}/scripts/cli/npu-perf",
        "args": ["mcp"],
    }
    for rel in (".codex-plugin/mcp.json", ".cursor-plugin/mcp.json"):
        server = json.loads((ROOT / rel).read_text())["mcpServers"]["perfmodel"]
        assert server == {"command": "npu-perf", "args": ["mcp"]}, rel


def test_launcher_is_executable_python():
    """scripts/cli/npu-perf starts the CLI on the plugin's own library."""
    path = ROOT / "scripts" / "cli" / "npu-perf"
    assert os.access(path, os.X_OK)
    assert path.read_text().startswith("#!/usr/bin/env python3\n")
    done = subprocess.run([str(path), "--help"], capture_output=True, text=True, check=False)
    assert done.returncode == 0 and "workload" in done.stdout


def test_entry_point_loads_cli_perf(monkeypatch):
    """The npu-perf console script loads npu_harness.cli_perf."""
    calls = []
    monkeypatch.setattr(entry, "launch", lambda loader, *a: calls.append(loader().__module__) or 0)
    monkeypatch.setattr(sys, "argv", ["npu-perf", "--help"])
    assert entry.perf() == 0
    assert calls == ["npu_harness.cli_perf"]
