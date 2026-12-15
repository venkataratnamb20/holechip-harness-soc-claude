"""Tests for the source-pack MCP server (npu_harness.mcp_source, ``npu-source mcp``)."""

from __future__ import annotations

import functools
import http.server
import io
import json
import threading

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import __version__, cli_source
from npu_harness import mcp_source as mcp
from npu_harness.cli_common import Io
from tests.conftest import FIXTURES

PDF_PATH = FIXTURES / "pdf" / "reportlab-datasheet.pdf"
TOOLS = ("fetch", "add", "read", "find", "list", "check")


def make_io(stdin="", *, env=None, cwd="/nonexistent", plugin_root=FIXTURES):
    """An Io bundle with captured streams and a fixed clock."""
    return Io(
        io.StringIO(stdin),
        io.StringIO(),
        io.StringIO(),
        env or {},
        cwd,
        lambda: "2026-12-15T10:00:00Z",
        plugin_root,
    )


def request(method, params=None, ident=1):
    """A JSON-RPC request."""
    message = {"jsonrpc": "2.0", "id": ident, "method": method}
    if params is not None:
        message["params"] = params
    return message


def call(name, arguments=None, *, bundle=None):
    """Call one tool and return the JSON-RPC result."""
    params = {"name": name} if arguments is None else {"name": name, "arguments": arguments}
    response = mcp.handle(request("tools/call", params), bundle or make_io())
    return response["result"]


def text_of(result):
    """The text content of a tool result."""
    (content,) = result["content"]
    assert content["type"] == "text"
    return content["text"]


@pytest.fixture
def web(tmp_path, monkeypatch):
    """A local web server with a PDF and a forbidden file."""
    root = tmp_path / "web"
    root.mkdir()
    (root / "lir32.pdf").write_bytes(PDF_PATH.read_bytes())

    class Handler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - the name http.server calls
            if self.path.startswith("/secret"):
                self.send_error(403, "Forbidden")
                return
            super().do_GET()

        def log_message(self, *args):
            pass

    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    httpd = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(Handler, directory=str(root))
    )
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


@pytest.fixture
def project(tmp_path):
    """A project with the reportlab datasheet already added to its source pack."""
    result = call(
        "add",
        {
            "path": str(PDF_PATH),
            "url": "https://vendor.example/ds/lir32.pdf",
            "title": "LIR-32 datasheet",
            "project_dir": str(tmp_path),
        },
    )
    assert not result["isError"], text_of(result)
    return tmp_path


# ------------------------------------------------------------------ lifecycle


@pytest.mark.parametrize("version", mcp.PROTOCOL_VERSIONS)
def test_initialize_echoes_a_supported_version(version):
    """A version the server knows is echoed back with the server's details."""
    result = mcp.handle(request("initialize", {"protocolVersion": version}), make_io())["result"]
    assert result["protocolVersion"] == version
    assert result["serverInfo"]["name"] == "npu-sources"
    assert result["serverInfo"]["version"] == __version__
    assert result["capabilities"] == {"tools": {"listChanged": False}}
    assert "docs/research/sources/" in result["instructions"]


@pytest.mark.parametrize("params", [{"protocolVersion": "1999-01-01"}, {}, None])
def test_initialize_offers_the_latest_version_otherwise(params):
    """An unknown or missing version gets the server's latest one."""
    result = mcp.handle(request("initialize", params), make_io())["result"]
    assert result["protocolVersion"] == mcp.PROTOCOL_VERSIONS[0]


def test_notifications_and_client_responses_get_no_reply():
    """Notifications and responses to the server's own requests are not answered."""
    bundle = make_io()
    assert mcp.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}, bundle) is None
    assert mcp.handle({"jsonrpc": "2.0", "method": "notifications/cancelled"}, bundle) is None
    assert mcp.handle({"jsonrpc": "2.0", "id": 9, "result": {}}, bundle) is None


def test_ping_answers_with_an_empty_result():
    """Ping is answered at any time."""
    assert mcp.handle(request("ping", ident="p"), make_io()) == {
        "jsonrpc": "2.0",
        "id": "p",
        "result": {},
    }


@pytest.mark.parametrize(
    ("message", "code"),
    [
        (request("server/discover"), -32601),
        (request("resources/list"), -32601),
        (request("tools/call", {"name": "nope"}), -32602),
        (request("tools/call", {"arguments": {}}), -32602),
        (request("tools/call", ["read"]), -32602),
        (request("tools/call", {"name": "read", "arguments": ["x"]}), -32602),
        ({"jsonrpc": "2.0", "id": 3}, -32600),
        ({"jsonrpc": "2.0", "id": 3, "method": 7}, -32600),
    ],
)
def test_protocol_errors(message, code):
    """Unknown methods, unknown tools and malformed requests are JSON-RPC errors."""
    response = mcp.handle(message, make_io())
    assert response["error"]["code"] == code
    assert response["id"] == message.get("id")


# ------------------------------------------------------------------ tools/list


def test_tools_list_describes_six_tools_with_schemas_and_hints():
    """Every tool has a closed object schema, a description and behaviour hints."""
    tools = mcp.handle(request("tools/list"), make_io())["result"]["tools"]
    assert tuple(tool["name"] for tool in tools) == TOOLS
    for tool in tools:
        schema = tool["inputSchema"]
        assert schema["type"] == "object" and schema["additionalProperties"] is False
        assert "project_dir" in schema["properties"]
        assert set(schema.get("required", [])) <= set(schema["properties"])
        assert tool["description"] and tool["title"]
        hints = tool["annotations"]
        assert hints["readOnlyHint"] == (tool["name"] in {"read", "find", "list", "check"})
    by_name = {tool["name"]: tool for tool in tools}
    assert by_name["fetch"]["annotations"]["openWorldHint"] is True
    assert by_name["add"]["annotations"]["openWorldHint"] is False
    assert by_name["fetch"]["inputSchema"]["required"] == ["url"]
    assert by_name["add"]["inputSchema"]["required"] == ["path", "url"]


# ------------------------------------------------------------------ tools/call


def test_add_records_a_file_and_prints_the_citation(project):
    """The add tool stores the PDF and its text and gives the [S#] line."""
    folder = project / "docs" / "research" / "sources"
    assert (folder / "lir-32-datasheet.pdf").is_file()
    assert (folder / "lir-32-datasheet.txt").is_file()
    listing = call("list", {"project_dir": str(project)})
    assert not listing["isError"] and "lir-32-datasheet  2 pages" in text_of(listing)


def test_fetch_downloads_into_the_source_pack(tmp_path, web):
    """The fetch tool downloads a PDF; a refused download is an error with the manual route."""
    done = call("fetch", {"url": f"{web}/lir32.pdf", "project_dir": str(tmp_path)})
    assert not done["isError"]
    assert "fetched lir32: 2 pages" in text_of(done)
    refused = call("fetch", {"url": f"{web}/secret.pdf", "project_dir": str(tmp_path)})
    assert refused["isError"]
    assert "HTTP 403" in text_of(refused) and "npu-source add" in text_of(refused)


def test_read_prints_pages_of_a_stored_source_or_a_file(project):
    """The read tool gives page-marked text of a stored source, or of any PDF path."""
    page = call("read", {"source": "lir-32-datasheet", "pages": "2", "project_dir": str(project)})
    assert text_of(page).startswith("--- page 2 ---\n") and "register 0x24" in text_of(page)
    direct = call("read", {"source": str(PDF_PATH), "project_dir": str(project)})
    assert "--- page 1 ---" in text_of(direct) and "--- page 2 ---" in text_of(direct)


def test_read_clips_long_text_at_a_page_boundary(project):
    """A long reading stops at a page boundary and says how to get the rest."""
    whole = text_of(call("read", {"source": "lir-32-datasheet", "project_dir": str(project)}))
    first = whole.index("--- page 2 ---")
    clipped = mcp.clip(whole, first + 5)
    assert clipped.startswith(whole[:first])
    assert "--- page 2 ---" not in clipped
    assert 'pages 1-1 shown of 1-2; call read with pages "2-2" for the rest' in clipped


@given(st.text(max_size=60), st.integers(1, 80))
def test_clip_never_grows_short_text_and_marks_cuts(text, limit):
    """Text within the limit is unchanged; longer text is cut with a note."""
    clipped = mcp.clip(text, limit)
    if len(text) <= limit:
        assert clipped == text
    else:
        assert clipped.startswith(text[:limit]) and "[cut at" in clipped


def test_find_lists_hits_and_reports_no_match_without_error(project):
    """The find tool gives source and page for each hit; no match is a normal answer."""
    hits = call(
        "find", {"pattern": "supply current", "ignore_case": True, "project_dir": str(project)}
    )
    assert not hits["isError"] and "lir-32-datasheet p.1:" in text_of(hits)
    named = call(
        "find",
        {"pattern": "0x24", "names": ["lir-32-datasheet"], "project_dir": str(project)},
    )
    assert "p.2:" in text_of(named)
    none = call("find", {"pattern": "-40 C", "project_dir": str(project)})
    assert not none["isError"] and text_of(none) == "no matches for -40 C"
    bad = call("find", {"pattern": "(", "project_dir": str(project)})
    assert bad["isError"] and "invalid pattern" in text_of(bad)


def test_check_reports_missing_files_as_an_error(project):
    """The check tool passes for an intact pack and fails, with the fix, for a missing file."""
    ok = call("check", {"project_dir": str(project)})
    assert not ok["isError"] and "1 source present and unchanged" in text_of(ok)
    (project / "docs" / "research" / "sources" / "lir-32-datasheet.pdf").unlink()
    broken = call("check", {"project_dir": str(project)})
    assert broken["isError"] and "npu-source" in text_of(broken)


def test_usage_errors_show_only_the_error_line(project):
    """A bad page range is a tool error whose text is the argparse message, not the usage."""
    arguments = {"source": "lir-32-datasheet", "pages": "9-1", "project_dir": str(project)}
    result = call("read", arguments)
    assert result["isError"]
    assert "usage:" not in text_of(result) and "error:" in text_of(result)


@pytest.mark.parametrize(
    ("name", "arguments", "message"),
    [
        ("fetch", {}, "missing required argument: url"),
        ("add", {"path": "x.pdf"}, "missing required argument: url"),
        ("read", {"source": 3}, "argument source must be a string"),
        ("read", {"source": "a", "max_chars": "many"}, "argument max_chars must be an integer"),
        ("read", {"source": "a", "max_chars": True}, "argument max_chars must be an integer"),
        ("read", {"source": "a", "max_chars": 10}, "argument max_chars must be at least 1000"),
        ("find", {"pattern": "a", "ignore_case": "yes"}, "argument ignore_case must be a boolean"),
        ("find", {"pattern": "a", "names": "lir"}, "argument names must be a list of strings"),
        ("find", {"pattern": "a", "names": [1]}, "argument names must be a list of strings"),
        ("fetch", {"url": "u", "engine": "ocr"}, "argument engine must be one of"),
        ("list", {"colour": "red"}, "unknown argument: colour"),
    ],
)
def test_bad_arguments_are_tool_errors(name, arguments, message):
    """Arguments that do not fit the schema come back as tool errors the model can fix."""
    result = call(name, arguments)
    assert result["isError"] and message in text_of(result)


def test_arguments_may_be_omitted_for_tools_without_required_ones(tmp_path):
    """The list and check tools need no arguments; the project comes from the environment."""
    bundle = make_io(env={"CLAUDE_PROJECT_DIR": str(tmp_path)})
    result = call("list", bundle=bundle)
    assert not result["isError"] and "no sources yet" in text_of(result)


def test_positionals_that_look_like_options_stay_positionals():
    """Values starting with a dash are passed after '--' and options as --key=value."""
    find = {"pattern": "-40", "names": ["a"], "ignore_case": True}
    assert mcp.argv_for(mcp.TOOLS["find"], find) == ["find", "-i", "--", "-40", "a"]
    add = {"path": "-f.pdf", "url": "u", "title": "-t", "engine": "builtin", "project_dir": "/p"}
    assert mcp.argv_for(mcp.TOOLS["add"], add) == [
        "add",
        "--url=u",
        "--title=-t",
        "--engine=builtin",
        "--project-dir=/p",
        "--",
        "-f.pdf",
    ]


# ------------------------------------------------------------------ stdio loop


class Reconfigurable(io.StringIO):
    """A stream that records reconfigure() calls, like sys.stdin and sys.stdout."""

    def reconfigure(self, *, encoding):
        """Record the encoding asked for."""
        self.encodings = [*getattr(self, "encodings", []), encoding]


def test_serve_answers_line_by_line_and_writes_only_json():
    """The loop answers each request on its own line and skips notifications and blanks."""
    lines = [
        json.dumps(request("initialize", {"protocolVersion": "2025-06-18"}, ident=1)),
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
        "",
        "{not json",
        json.dumps(["batch"]),
        json.dumps(request("tools/list", ident=2)),
        json.dumps(request("tools/call", {"name": "list"}, ident=3)),
    ]
    bundle = make_io("\n".join(lines) + "\n")
    assert mcp.serve(bundle) == 0
    replies = [json.loads(line) for line in bundle.stdout.getvalue().splitlines()]
    assert [reply.get("id") for reply in replies] == [1, None, None, 2, 3]
    assert replies[1]["error"]["code"] == -32700
    assert replies[2]["error"]["code"] == -32600
    assert bundle.stdout.getvalue().isascii()


def test_serve_switches_real_streams_to_utf8():
    """Streams that can be reconfigured are set to UTF-8 before serving."""
    stdin, stdout = Reconfigurable(""), Reconfigurable()
    bundle = Io(stdin, stdout, io.StringIO(), {}, "/", lambda: "", FIXTURES)
    assert mcp.serve(bundle) == 0
    assert stdin.encodings == ["utf-8"] and stdout.encodings == ["utf-8"]


def test_npu_source_mcp_runs_the_server():
    """`npu-source mcp` serves on the command's own stdin and stdout."""
    bundle = make_io(json.dumps(request("ping", ident=7)) + "\n")
    assert cli_source.main(["mcp"], bundle) == 0
    assert json.loads(bundle.stdout.getvalue()) == {"jsonrpc": "2.0", "id": 7, "result": {}}
