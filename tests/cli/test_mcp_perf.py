"""Tests for the perfmodel MCP server (npu_harness.mcp_perf, ``npu-perf mcp``)."""

from __future__ import annotations

import io
import json
import os

import pytest

from npu_harness import __version__, cli_perf
from npu_harness import mcp_perf as mcp
from npu_harness.cli_common import Io
from tests.cli.test_cli_perf import make_project
from tests.unit.test_goldenrun import make_model

TOOLS = ("workload", "sweep", "kpi", "golden", "runs", "check", "show")


def make_io(stdin="", *, env=None, cwd="/nonexistent"):
    """An Io bundle with captured streams and a fixed clock."""
    environment = (
        env if env is not None else {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    )
    return Io(
        io.StringIO(stdin),
        io.StringIO(),
        io.StringIO(),
        environment,
        cwd,
        lambda: "2026-12-16T10:00:00Z",
        cli_perf.default_io().plugin_root,
    )


def request(method, params=None, ident=1):
    message = {"jsonrpc": "2.0", "id": ident, "method": method}
    if params is not None:
        message["params"] = params
    return message


def call(name, arguments=None, *, bundle=None):
    params = {"name": name} if arguments is None else {"name": name, "arguments": arguments}
    return mcp.handle(request("tools/call", params), bundle or make_io())["result"]


def text_of(result):
    (content,) = result["content"]
    assert content["type"] == "text"
    return content["text"]


@pytest.fixture
def project(tmp_path):
    return make_project(tmp_path / "chip")


# --------------------------------------------------------------------------
# Lifecycle and protocol
# --------------------------------------------------------------------------


@pytest.mark.parametrize("version", mcp.PROTOCOL_VERSIONS)
def test_initialize_echoes_a_supported_version(version):
    reply = mcp.handle(request("initialize", {"protocolVersion": version}), make_io())
    result = reply["result"]
    assert result["protocolVersion"] == version
    assert result["serverInfo"] == {
        "name": "npu-perfmodel",
        "title": "npu performance model",
        "version": __version__,
    }
    assert result["capabilities"] == {"tools": {"listChanged": False}}
    assert "RUN-" in result["instructions"]


def test_initialize_offers_the_latest_version_otherwise():
    for params in ({"protocolVersion": "1999-01-01"}, None):
        reply = mcp.handle(request("initialize", params), make_io())
        assert reply["result"]["protocolVersion"] == mcp.PROTOCOL_VERSIONS[0]


def test_notifications_responses_and_ping():
    assert mcp.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}, make_io()) is None
    assert mcp.handle({"jsonrpc": "2.0", "id": 3, "result": {}}, make_io()) is None
    assert mcp.handle(request("ping"), make_io())["result"] == {}


@pytest.mark.parametrize(
    ("message", "code"),
    [
        (request("server/discover"), -32601),
        ({"jsonrpc": "2.0", "id": 1, "method": 5}, -32600),
        (request("tools/call", ["x"]), -32602),
        (request("tools/call", {"name": "fly"}), -32602),
        (request("tools/call", {"name": "runs", "arguments": "x"}), -32602),
    ],
)
def test_protocol_errors(message, code):
    assert mcp.handle(message, make_io())["error"]["code"] == code


def test_tools_list_describes_seven_tools():
    tools = mcp.handle(request("tools/list"), make_io())["result"]["tools"]
    assert tuple(tool["name"] for tool in tools) == TOOLS
    by_name = {tool["name"]: tool for tool in tools}
    for tool in tools:
        schema = tool["inputSchema"]
        assert schema["type"] == "object" and schema["additionalProperties"] is False
        assert "project_dir" in schema["properties"]
        assert tool["annotations"]["destructiveHint"] is False
        assert tool["annotations"]["openWorldHint"] is False
    assert by_name["show"]["inputSchema"]["required"] == ["run"]
    assert by_name["kpi"]["inputSchema"]["properties"]["point"]["pattern"] == r"^DP-\d{2,}$"
    read_only = {name for name, tool in by_name.items() if tool["annotations"]["readOnlyHint"]}
    assert read_only == {"runs", "check", "show"}


def test_argv_puts_options_first_and_positionals_after_a_separator():
    tool = mcp.TOOLS["kpi"]
    argv = mcp.argv_for(tool, {"point": "DP-02", "record": False, "project_dir": "/p"})
    assert argv == ["kpi", "--point=DP-02", "--no-record", "--project-dir=/p"]
    assert mcp.argv_for(mcp.TOOLS["workload"], {"record": True}) == ["workload"]
    check = mcp.argv_for(mcp.TOOLS["check"], {"runs": ["RUN-0123456789", "-x"]})
    assert check == ["check", "--", "RUN-0123456789", "-x"]
    assert mcp.argv_for(mcp.TOOLS["show"], {"run": "RUN-0123456789", "format": "json"}) == [
        "show",
        "--format=json",
        "--",
        "RUN-0123456789",
    ]
    assert mcp.argv_for(mcp.TOOLS["golden"], {"timeout": 60, "model_dir": "m"}) == [
        "golden",
        "--model-dir=m",
        "--timeout=60",
    ]
    assert mcp.argv_for(mcp.TOOLS["golden"], {"model": "perf/pilot/model.toml"}) == [
        "golden",
        "--model=perf/pilot/model.toml",
    ]


def test_tools_describe_engine_version_2_inputs():
    """The kpi tool names the plane; golden takes the workload file and names its warnings."""
    kpi = mcp.TOOLS["kpi"].definition()
    assert "plane" in kpi["description"]
    golden = mcp.TOOLS["golden"].definition()
    assert "model" in golden["inputSchema"]["properties"]
    assert "warn" in golden["description"]
    assert "plane" in mcp.INSTRUCTIONS


# --------------------------------------------------------------------------
# Tools
# --------------------------------------------------------------------------


def test_workload_sweep_and_show(project):
    result = call("workload", {"project_dir": str(project)})
    assert not result["isError"], text_of(result)
    rid = text_of(result).split()[1]
    assert (project / "perf" / "runs" / f"{rid}.json").is_file()
    sweep = call("sweep", {"project_dir": str(project), "format": "json"})
    assert json.loads(text_of(sweep))["kind"] == "sweep"
    shown = call("show", {"run": rid, "project_dir": str(project)})
    assert "| Workload | Phase | Operator |" in text_of(shown)
    listed = call("runs", {"project_dir": str(project)})
    assert rid in text_of(listed) and not listed["isError"]


def test_a_failing_kpi_is_a_verdict_not_a_tool_error(project):
    result = call("kpi", {"project_dir": str(project)})
    assert result["isError"] is False
    assert "| KPI-02 |" in text_of(result) and "1 of 3 KPIs fail" in text_of(result)


def test_invalid_inputs_are_tool_errors(project):
    (project / "perf" / "model.toml").write_text("[[workload]]\n")
    result = call("workload", {"project_dir": str(project)})
    assert result["isError"] is True
    assert "workload[0].id is required" in text_of(result)


def test_check_reports_stale_runs_as_content(project):
    rid = text_of(call("workload", {"project_dir": str(project)})).split()[1]
    (project / "perf" / "model.toml").write_text("# changed\n")
    result = call("check", {"runs": [rid], "project_dir": str(project)})
    assert result["isError"] is False
    assert f"{rid}: stale" in text_of(result)


def test_golden_runs_the_model(project):
    make_model(project)
    result = call("golden", {"project_dir": str(project), "timeout": 120})
    assert not result["isError"], text_of(result)
    assert "Golden model: ok" in text_of(result)


def test_project_dir_falls_back_to_the_environment(project):
    bundle = make_io(env={"CLAUDE_PROJECT_DIR": str(project)})
    result = call("workload", {"record": False}, bundle=bundle)
    assert "(workload; not recorded)" in text_of(result)


@pytest.mark.parametrize(
    ("name", "arguments", "message"),
    [
        ("show", {}, "missing required argument: run"),
        ("show", {"run": 7}, "argument run must be a string"),
        ("workload", {"colour": "red"}, "unknown argument: colour"),
        ("workload", {"format": "xml"}, "argument format must be one of md, json"),
        ("golden", {"timeout": 0}, "argument timeout must be at least 1"),
        ("check", {"runs": "RUN-0123456789"}, "argument runs must be a list of strings"),
    ],
)
def test_bad_arguments_are_tool_errors(name, arguments, message):
    result = call(name, arguments)
    assert result["isError"] is True
    assert text_of(result) == f"{name}: {message}"


def test_usage_errors_show_only_the_error_line(project):
    result = call("show", {"run": "RUN-xyz", "project_dir": str(project)})
    assert result["isError"] is True
    assert text_of(result).startswith("npu-perf show: error: argument run: invalid run ID")
    assert "usage:" not in text_of(result)


def test_errors_only_keeps_argparse_error_lines():
    assert mcp.errors_only("usage: x\nx: error: bad\n") == "x: error: bad"
    assert mcp.errors_only("something else") == "something else"


# --------------------------------------------------------------------------
# Serving
# --------------------------------------------------------------------------


def test_serve_answers_line_by_line_and_writes_only_json(project):
    lines = [
        json.dumps(request("initialize", {"protocolVersion": "2025-06-18"}, 1)),
        "",
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
        "not json",
        "[1]",
        json.dumps(request("tools/list", None, 2)),
    ]
    bundle = make_io("\n".join(lines) + "\n")
    assert mcp.serve(bundle) == 0
    replies = [json.loads(line) for line in bundle.stdout.getvalue().splitlines()]
    assert [reply.get("id") for reply in replies] == [1, None, None, 2]
    assert replies[1]["error"]["code"] == -32700
    assert replies[2]["error"]["code"] == -32600


def test_serve_switches_real_streams_to_utf8(tmp_path):
    stdin = io.TextIOWrapper(io.BytesIO(b""), encoding="latin-1")
    stdout = io.TextIOWrapper(io.BytesIO(), encoding="latin-1")
    bundle = Io(stdin, stdout, io.StringIO(), {}, str(tmp_path), lambda: "t", tmp_path)
    assert mcp.serve(bundle) == 0
    assert (stdin.encoding, stdout.encoding) == ("utf-8", "utf-8")


def test_npu_perf_mcp_runs_the_server():
    line = json.dumps(request("tools/list")) + "\n"
    bundle = make_io(line)
    assert cli_perf.main(["mcp"], bundle) == 0
    reply = json.loads(bundle.stdout.getvalue())
    assert len(reply["result"]["tools"]) == 7
