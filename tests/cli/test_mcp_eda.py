"""Tests for the eda MCP server (npu_harness.mcp_eda, ``npu-eda mcp``)."""

from __future__ import annotations

import io
import json

import pytest

from npu_harness import __version__, cli_eda
from npu_harness import mcp_eda as mcp
from npu_harness.cli_common import Io
from tests.conftest import PLUGIN_ROOT
from tests.edakit import make_project
from tests.unit.test_edalint import _box as lint_box
from tests.unit.test_tttile import tile

TOOLS = (
    "eda_doctor",
    "eda_lint",
    "eda_sim",
    "eda_synth",
    "eda_dftcheck",
    "eda_tt_check",
    "eda_runs",
    "eda_show",
)


def make_io(stdin="", *, env=None):
    return Io(
        io.StringIO(stdin),
        io.StringIO(),
        io.StringIO(),
        env or {},
        "/nonexistent",
        lambda: "2026-12-17T10:00:00Z",
        PLUGIN_ROOT,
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
    return content["text"]


@pytest.mark.parametrize("version", mcp.PROTOCOL_VERSIONS)
def test_initialize_echoes_a_supported_version(version):
    result = mcp.handle(request("initialize", {"protocolVersion": version}), make_io())["result"]
    assert result["protocolVersion"] == version
    assert result["serverInfo"] == {
        "name": "npu-eda",
        "title": "npu open-source EDA",
        "version": __version__,
    }
    assert "RUN-" in result["instructions"] and "waivers.md" in result["instructions"]
    other = mcp.handle(request("initialize", None), make_io())["result"]
    assert other["protocolVersion"] == mcp.PROTOCOL_VERSIONS[0]


def test_tools_list_names_the_contract_tools():
    tools = mcp.handle(request("tools/list"), make_io())["result"]["tools"]
    assert tuple(t["name"] for t in tools) == TOOLS
    show = next(t for t in tools if t["name"] == "eda_show")
    assert show["inputSchema"]["required"] == ["run"]
    assert show["annotations"]["readOnlyHint"] is True


def test_protocol_errors_and_notifications():
    assert mcp.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}, make_io()) is None
    assert mcp.handle({"jsonrpc": "2.0", "id": 3, "result": {}}, make_io()) is None
    assert mcp.handle(request("ping"), make_io())["result"] == {}
    assert mcp.handle(request("nope"), make_io())["error"]["code"] == -32601
    assert (
        mcp.handle({"jsonrpc": "2.0", "id": 1, "method": 3}, make_io())["error"]["code"] == -32600
    )
    bad = mcp.handle(request("tools/call", [1]), make_io())
    assert bad["error"]["message"] == "params must be an object"
    unknown = mcp.handle(request("tools/call", {"name": "x"}), make_io())
    assert unknown["error"]["message"] == "Unknown tool: x"
    args = mcp.handle(request("tools/call", {"name": "eda_runs", "arguments": [1]}), make_io())
    assert args["error"]["message"] == "arguments must be an object"


def test_argv_for_maps_options_flags_and_positionals():
    lint = mcp.TOOLS["eda_lint"]
    assert mcp.argv_for(lint, {"target": "pilot", "record": False, "json": True}) == [
        "lint",
        "--target=pilot",
        "--no-record",
        "--json",
    ]
    assert mcp.argv_for(lint, {"record": True, "json": False}) == ["lint"]
    check = mcp.TOOLS["eda_tt_check"]
    assert mcp.argv_for(check, {"pdk": "ihp"}) == ["tt", "check", "--pdk=ihp"]
    show = mcp.TOOLS["eda_show"]
    assert mcp.argv_for(show, {"run": "RUN-0123456789", "json": True}) == [
        "show",
        "--json",
        "--",
        "RUN-0123456789",
    ]
    sim = mcp.TOOLS["eda_sim"]
    assert mcp.argv_for(sim, {"seed": 3, "dir": "tb/a"}) == ["sim", "--dir=tb/a", "--seed=3"]
    assert mcp.argv_for(sim, {"set": "WAVES=1"}) == ["sim", "--set=WAVES=1"]
    assert "NAME=VALUE" in sim.definition()["inputSchema"]["properties"]["set"]["description"]


def test_tool_results_verdicts_and_errors(tmp_path):
    root = make_project(tmp_path / "chip")
    box = lint_box(tmp_path, "%Warning-WIDTH: pilot/tt/src/project.v:3:1: w\n")
    bundle = make_io(env=dict(box.source_env))
    result = call("eda_lint", {"project_dir": str(root)}, bundle=bundle)
    assert result["isError"] is False and "warning [verilator WIDTH]" in text_of(result)
    missing = call("eda_lint", {"project_dir": str(root)}, bundle=make_io(env={"PATH": ""}))
    assert missing["isError"] is True
    assert text_of(missing) == "npu-eda lint: verilator not found; see npu-eda doctor"
    invalid = call("eda_sim", {"seed": -1})
    assert invalid["isError"] and "seed must be at least 0" in text_of(invalid)
    shown = call("eda_show", {"run": "RUN-0000000000", "project_dir": str(root)})
    assert shown["isError"] is True and "is missing" in text_of(shown)
    listed = call("eda_runs", {"project_dir": str(root), "json": True})
    assert listed["isError"] is False and json.loads(text_of(listed))["runs"]
    usage = call("eda_show", {"run": "bad", "project_dir": str(root)})
    assert usage["isError"] and "invalid run ID" in text_of(usage)


def test_tt_check_over_mcp(tmp_path):
    root = tile(tmp_path / "chip")
    result = call("eda_tt_check", {"project_dir": str(root), "record": False})
    assert result["isError"] is False and "tt check: 0 errors" in text_of(result)


def test_serve_answers_line_by_line_and_reports_bad_json():
    lines = [
        "",
        "not json",
        "[1]",
        json.dumps(request("ping", ident=7)),
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
    ]
    bundle = make_io("\n".join(lines) + "\n")
    assert mcp.serve(bundle) == 0
    replies = [json.loads(line) for line in bundle.stdout.getvalue().splitlines()]
    assert replies[0]["error"]["code"] == -32700
    assert replies[1]["error"]["code"] == -32600
    assert replies[2] == {"jsonrpc": "2.0", "id": 7, "result": {}}


def test_default_runner_is_the_cli():
    assert mcp._default_runner() is cli_eda.main


def test_serve_reconfigures_real_text_streams_to_utf8():
    stdin = io.TextIOWrapper(io.BytesIO(b'{"jsonrpc": "2.0", "id": 1, "method": "ping"}\n'))
    stdout = io.TextIOWrapper(io.BytesIO(), encoding="latin-1")
    bundle = Io(stdin, stdout, io.StringIO(), {}, "/x", lambda: "now", PLUGIN_ROOT)
    assert mcp.serve(bundle) == 0
    assert stdout.encoding == "utf-8"
