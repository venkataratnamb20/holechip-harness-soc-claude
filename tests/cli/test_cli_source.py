"""Tests for the npu-source CLI (npu_harness.cli_source)."""

from __future__ import annotations

import functools
import http.server
import threading

import pytest

from npu_harness import cli_source
from npu_harness import sources as so
from tests.conftest import FIXTURES

PDF = (FIXTURES / "pdf" / "reportlab-datasheet.pdf").read_bytes()
FOLDER = "docs/research/sources"


@pytest.fixture
def server(tmp_path, monkeypatch):
    """A local web server with a PDF, a web page, a login wall and a forbidden file."""
    root = tmp_path / "web"
    root.mkdir()
    (root / "lir32.pdf").write_bytes(PDF)
    page = b"<html><body><h1>LIR-32</h1><p>NETD 50 mK</p></body></html>"
    (root / "product.html").write_bytes(page)
    (root / "wall.pdf").write_bytes(b"<html><body>Please log in</body></html>")

    class Handler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - the name http.server calls
            if self.path.startswith("/secret"):
                self.send_error(403, "Forbidden")
                return
            super().do_GET()

        def guess_type(self, path):
            if str(path).endswith("wall.pdf"):
                return "text/html"
            return super().guess_type(path)

        def log_message(self, *args):
            pass

    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    handler = functools.partial(Handler, directory=str(root))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def source(run_cli, project, *argv, **kwargs):
    """Run npu-source in ``project``."""
    return run_cli(cli_source.main, [*argv, "--project-dir", str(project)], **kwargs)


def manifest(project):
    """The project's sources manifest."""
    return so.read_manifest(project / FOLDER / "sources.toml")


# ------------------------------------------------------------------ fetch


def test_fetch_a_pdf_stores_it_with_its_text_and_suggests_a_citation(run_cli, tmp_path, server):
    """Fetch downloads, extracts, records and prints the [S#] line."""
    url = f"{server}/lir32.pdf"
    done = source(run_cli, tmp_path, "fetch", url, "--title", "LIR-32 datasheet")
    assert done.code == 0, done.err
    (entry,) = manifest(tmp_path)
    assert (entry.name, entry.pages, entry.engine) == ("lir-32-datasheet", 2, "builtin")
    assert (entry.retrieved, entry.content_type) == ("2026-12-14", "application/pdf")
    assert (tmp_path / FOLDER / "lir-32-datasheet.pdf").read_bytes() == PDF
    assert "Supply current" in (tmp_path / FOLDER / "lir-32-datasheet.txt").read_text()
    assert "fetched lir-32-datasheet: 2 pages" in done.out
    port = server.rsplit(":", 1)[1]
    assert f'[S#] 127.0.0.1:{port}, "LIR-32 datasheet", undated' in done.out
    again = source(run_cli, tmp_path, "fetch", url, "--title", "LIR-32 datasheet")
    assert again.code == 0 and len(manifest(tmp_path)) == 1


def test_fetch_a_web_page_and_an_explicit_name_and_date(run_cli, tmp_path, server):
    """A product page is kept as HTML with its text; --name and --date are honoured."""
    argv = ("fetch", f"{server}/product.html", "--name", "Vendor Page", "--date", "2026-01-02")
    done = source(run_cli, tmp_path, *argv)
    assert done.code == 0, done.err
    (entry,) = manifest(tmp_path)
    assert (entry.name, entry.file, entry.retrieved) == (
        "vendor-page",
        "vendor-page.html",
        "2026-01-02",
    )
    text = (tmp_path / FOLDER / "vendor-page.txt").read_text()
    assert text == "--- page 1 ---\nLIR-32\nNETD 50 mK\n"


def test_fetch_refusals_explain_the_manual_route(run_cli, tmp_path, server):
    """A 403 or a web page instead of a PDF stores nothing and says what to do."""
    done = source(run_cli, tmp_path, "fetch", f"{server}/secret/ds.pdf")
    assert done.code == 1
    assert "HTTP 403 Forbidden" in done.err
    assert "npu-source add <saved file> --url" in done.err
    wall = source(run_cli, tmp_path, "fetch", f"{server}/wall.pdf")
    assert wall.code == 1 and "expected a PDF but got a web page" in wall.err
    assert manifest(tmp_path) == []
    assert not (tmp_path / FOLDER).exists() or not any((tmp_path / FOLDER).iterdir())


def test_fetch_of_a_pdf_that_cannot_be_read(run_cli, tmp_path, monkeypatch):
    """A PDF that no engine can read is reported, and nothing is stored."""
    locked = (FIXTURES / "pdf" / "needs-password.pdf").read_bytes()
    monkeypatch.setattr(
        so, "download", lambda url, **kw: so.Download(locked, url, "application/pdf")
    )
    done = source(run_cli, tmp_path, "fetch", "https://vendor.example/locked.pdf")
    assert done.code == 1 and "password" in done.err
    assert manifest(tmp_path) == []


def test_fetch_of_a_file_without_text(run_cli, tmp_path, monkeypatch):
    """An image is stored without a text file, and the warning is shown."""
    monkeypatch.setattr(so, "download", lambda url, **kw: so.Download(b"\x89PNG", url, "image/png"))
    done = source(run_cli, tmp_path, "fetch", "https://vendor.example/pinout.png")
    assert done.code == 0
    assert "  text:" not in done.out and "warning: no text" in done.out


def test_text_of_a_scanned_pdf_warns(run_cli, tmp_path):
    """Warnings from reading a file (here: no text layer) go to stderr."""
    from tests import pdfmake as pm

    scanned = tmp_path / "scan.pdf"
    scanned.write_bytes(pm.write(pm.page_doc([b"0 0 m 10 10 l S"])))
    done = source(run_cli, tmp_path, "text", str(scanned))
    assert done.code == 0 and "no text layer on page 1" in done.err


def test_fetch_json_output(run_cli, tmp_path, monkeypatch):
    """--json prints the entry and the citation."""
    monkeypatch.setattr(so, "download", lambda url, **kw: so.Download(PDF, url, ""))
    done = source(run_cli, tmp_path, "fetch", "https://vendor.example/a.pdf", "--json")
    payload = done.json()
    assert payload["entry"]["name"] == "a"
    assert payload["citation"].startswith("[S#] vendor.example")


# ------------------------------------------------------------------ add


def test_add_a_file_the_user_saved(run_cli, tmp_path):
    """Add copies a saved file into the sources folder and records its URL."""
    saved = tmp_path / "Downloads" / "AMG8833 datasheet.pdf"
    saved.parent.mkdir()
    saved.write_bytes(PDF)
    url = "https://industrial.panasonic.com/ds.pdf"
    done = source(run_cli, tmp_path, "add", str(saved), "--url", url, "--title", "Grid-EYE")
    assert done.code == 0, done.err
    (entry,) = manifest(tmp_path)
    assert (entry.name, entry.url, entry.file) == ("grid-eye", url, "grid-eye.pdf")
    assert (tmp_path / FOLDER / "grid-eye.pdf").read_bytes() == PDF
    argv = ("add", "Downloads/AMG8833 datasheet.pdf", "--url", "https://x/y")
    assert source(run_cli, tmp_path, *argv, cwd=str(tmp_path)).code == 0
    assert manifest(tmp_path)[1].name == "amg8833-datasheet"


def test_add_errors(run_cli, tmp_path):
    """A missing file or an unreadable PDF is an error."""
    assert source(run_cli, tmp_path, "add", "nope.pdf", "--url", "https://x/y").code == 1
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"%PDF-1.4 but nothing else")
    done = source(run_cli, tmp_path, "add", str(bad), "--url", "https://x/y", "--engine", "builtin")
    assert done.code == 1 and "cannot read the PDF" in done.err


# ------------------------------------------------------------------ text, find, list, check


def fetched(run_cli, tmp_path, monkeypatch, name="ds"):
    """Store the fixture PDF as source ``name``."""
    monkeypatch.setattr(so, "download", lambda url, **kw: so.Download(PDF, url, "application/pdf"))
    assert source(run_cli, tmp_path, "fetch", f"https://vendor.example/{name}.pdf").code == 0


def test_text_prints_pages_by_name_or_path(run_cli, tmp_path, monkeypatch):
    """Text prints marked pages of a stored source, a page range, or any PDF path."""
    fetched(run_cli, tmp_path, monkeypatch)
    whole = source(run_cli, tmp_path, "text", "ds")
    assert whole.out.startswith("--- page 1 ---\nLIR-32") and "--- page 2 ---" in whole.out
    second = source(run_cli, tmp_path, "text", "ds", "--pages", "2")
    assert second.out == "--- page 2 ---\nPage two: register 0x24 = 0xA5\n"
    first = source(run_cli, tmp_path, "text", "ds", "--pages", "1-1")
    assert first.out.startswith("--- page 1 ---") and "page 2" not in first.out
    pdf = str(FIXTURES / "pdf" / "aes-256.pdf")
    assert "NETD 50 mK" in source(run_cli, tmp_path, "text", pdf).out
    (tmp_path / FOLDER / "ds.txt").unlink()
    assert source(run_cli, tmp_path, "text", "ds", "--pages", "2").out.startswith("--- page 2")


def test_text_write_refreshes_the_stored_text(run_cli, tmp_path, monkeypatch):
    """--write rewrites a stored source's text file and its manifest entry."""
    fetched(run_cli, tmp_path, monkeypatch)
    (tmp_path / FOLDER / "ds.txt").unlink()
    done = source(run_cli, tmp_path, "text", "ds", "--write")
    assert done.code == 0 and "wrote docs/research/sources/ds.txt" in done.out
    assert (tmp_path / FOLDER / "ds.txt").is_file()
    path = str(FIXTURES / "pdf" / "aes-256.pdf")
    refused = source(run_cli, tmp_path, "text", path, "--write")
    assert refused.code == 2 and "--write needs the name of a stored source" in refused.err


@pytest.mark.parametrize(
    ("argv", "message", "code"),
    [
        (("text", "missing"), "no source or file named missing", 1),
        (("text", "ds", "--pages", "9"), "has 2 pages", 1),
        (("text", "ds", "--pages", "x-y"), "invalid page range", 2),
        (("text", str(FIXTURES / "pdf" / "needs-password.pdf")), "password", 1),
    ],
)
def test_text_errors(run_cli, tmp_path, monkeypatch, argv, message, code):
    """Unknown sources, pages out of range, bad ranges and unreadable files are errors."""
    fetched(run_cli, tmp_path, monkeypatch)
    done = source(run_cli, tmp_path, *argv)
    assert done.code == code and message in done.err


def test_find_lists_matches_with_pages(run_cli, tmp_path, monkeypatch):
    """Find prints name, page and line for every match, and fails when nothing matches."""
    fetched(run_cli, tmp_path, monkeypatch)
    done = source(run_cli, tmp_path, "find", "supply current", "-i")
    assert done.code == 0
    assert done.out.startswith("ds p.1: Supply current")
    assert source(run_cli, tmp_path, "find", "register", "ds", "--json").json()[0]["page"] == 2
    assert source(run_cli, tmp_path, "find", "no such text").code == 1
    bad = source(run_cli, tmp_path, "find", "(unclosed")
    assert bad.code == 2 and "invalid pattern" in bad.err


def test_list_and_check(run_cli, tmp_path, monkeypatch):
    """List shows the manifest; check passes until a file goes missing."""
    assert "no sources yet" in source(run_cli, tmp_path, "list").out
    fetched(run_cli, tmp_path, monkeypatch)
    listed = source(run_cli, tmp_path, "list")
    assert "ds" in listed.out and "2 pages" in listed.out
    assert source(run_cli, tmp_path, "list", "--json").json()[0]["name"] == "ds"
    assert "1 source present and unchanged" in source(run_cli, tmp_path, "check").out
    fetched(run_cli, tmp_path, monkeypatch, name="other")
    assert "2 sources present and unchanged" in source(run_cli, tmp_path, "check").out
    (tmp_path / FOLDER / "ds.pdf").unlink()
    missing = source(run_cli, tmp_path, "check")
    assert missing.code == 1 and "ds.pdf is missing" in missing.out


def test_usage_errors(run_cli, tmp_path):
    """Bad arguments exit 2; a non-http URL is refused."""
    assert source(run_cli, tmp_path, "fetch").code == 2
    assert source(run_cli, tmp_path, "add", "x.pdf").code == 2
    refused = source(run_cli, tmp_path, "fetch", "file:///etc/passwd")
    assert refused.code == 1 and "only http and https" in refused.err


def test_main_uses_the_real_process_by_default(monkeypatch, capsys):
    """Without an Io bundle, main reads sys.argv and prints to the real streams."""
    monkeypatch.setattr("sys.argv", ["npu-source", "--help"])
    assert cli_source.main() == 0
    assert "npu-source" in capsys.readouterr().out
