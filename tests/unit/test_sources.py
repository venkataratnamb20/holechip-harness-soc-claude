"""Tests for the source library: downloads, manifest, text, search (npu_harness.sources)."""

from __future__ import annotations

import hashlib
import io
import tomllib
import urllib.error

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import sources as so
from tests.conftest import FIXTURES

PDF = (FIXTURES / "pdf" / "reportlab-datasheet.pdf").read_bytes()


# ------------------------------------------------------------------ names


@pytest.mark.parametrize(
    ("url", "title", "name"),
    [
        ("https://x.com/docs/MLX90640-Datasheet-Melexis.pdf", None, "mlx90640-datasheet-melexis"),
        ("https://x.com/a/b/?id=7", None, "x-com-a-b"),
        ("https://x.com/", None, "x-com"),
        ("https://x.com/file.pdf", "Grid-EYE AMG8833 Datasheet", "grid-eye-amg8833-datasheet"),
        ("https://x.com/" + "a" * 120 + ".pdf", None, "a" * 60),
        ("https://x.com/%%%.pdf", None, "x-com"),
    ],
)
def test_names(url, title, name):
    """Names come from the title, else the URL's file name, else its host and path."""
    assert so.name_for(url, title) == name


@given(st.text(max_size=80))
def test_slugs_are_safe_file_names(text):
    """A slug only has lower-case letters, digits and single hyphens."""
    slug = so.slug(text)
    assert all(char.isascii() and (char.isalnum() or char == "-") for char in slug)
    assert "--" not in slug and not slug.startswith("-") and not slug.endswith("-")
    assert slug == slug.lower()


def test_unique_names():
    """A taken name gets -2, -3 ... unless it is the same URL being fetched again."""
    taken = [so.Entry(name="a", url="https://one"), so.Entry(name="a-2", url="https://two")]
    assert so.unique_name("a", "https://one", taken) == "a"
    assert so.unique_name("a", "https://three", taken) == "a-3"
    assert so.unique_name("b", "https://three", taken) == "b"


# ------------------------------------------------------------------ manifest


def test_manifest_round_trip_with_awkward_text(tmp_path):
    """Entries survive writing and reading, including quotes, backslashes and new lines."""
    entry = so.Entry(
        name="x",
        url="https://x/a?b=1",
        file="x.pdf",
        text="x.txt",
        sha256="ab" * 32,
        bytes=10,
        pages=2,
        retrieved="2026-12-15",
        title='Quote " back\\slash\nnew line\ttab \x01 del\x7f',
        warnings=("w1", "w2"),
    )
    path = tmp_path / "sources.toml"
    so.write_manifest(path, [entry])
    assert so.read_manifest(path) == [entry]
    assert path.read_text().startswith("# Datasheets and references")


def test_missing_and_odd_manifests(tmp_path):
    """No manifest is an empty list; unknown keys are ignored."""
    assert so.read_manifest(tmp_path / "none.toml") == []
    path = tmp_path / "sources.toml"
    path.write_text('[[source]]\nname = "a"\nurl = "u"\nfuture = 1\n')
    assert so.read_manifest(path) == [so.Entry(name="a", url="u")]


@given(st.text(max_size=40))
def test_toml_strings_round_trip(text):
    """Any text survives the manifest's string quoting."""
    assert tomllib.loads("v = " + so.toml_string(text))["v"] == text


def test_upsert_replaces_by_name_and_keeps_order():
    """Updating an entry keeps its place; a new entry goes last."""
    a, b = so.Entry(name="a", url="1"), so.Entry(name="b", url="2")
    assert so.upsert([a, b], so.Entry(name="a", url="3")) == [so.Entry(name="a", url="3"), b]
    assert so.upsert([a], b) == [a, b]


# ------------------------------------------------------------------ downloads


class Response(io.BytesIO):
    """A fake urlopen() response."""

    def __init__(self, data: bytes, url: str, content_type: str):
        super().__init__(data)
        self.url = url
        self.headers = {"Content-Type": content_type}

    def geturl(self):
        return self.url


def opener_for(data: bytes, content_type: str = "application/pdf", url: str = "https://final"):
    """An opener that records the request and returns ``data``."""
    seen = {}

    def opener(request, timeout):
        seen["request"], seen["timeout"] = request, timeout
        return Response(data, url, content_type)

    return opener, seen


def test_download_sends_a_browser_like_request():
    """The request names the tool, accepts PDFs and HTML, and follows to the final URL."""
    opener, seen = opener_for(PDF)
    got = so.download("https://vendor.example/ds.pdf", opener=opener, timeout=9)
    assert (got.data, got.final_url, got.content_type) == (PDF, "https://final", "application/pdf")
    request = seen["request"]
    assert "npu-source" in request.get_header("User-agent")
    assert "application/pdf" in request.get_header("Accept")
    assert seen["timeout"] == 9


@pytest.mark.parametrize("url", ["ftp://x/y.pdf", "file:///etc/passwd", "javascript:1", "x"])
def test_download_only_allows_http_and_https(url):
    """Other schemes are refused before any request."""
    with pytest.raises(so.SourceError, match="http"):
        so.download(url, opener=lambda *a, **k: pytest.fail("no request"))


def test_download_errors_explain_what_happened():
    """HTTP errors, network errors, timeouts and oversized files become SourceError."""

    def refuse(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 403, "Forbidden", {}, None)

    with pytest.raises(so.SourceError, match="HTTP 403 Forbidden"):
        so.download("https://vendor.example/ds.pdf", opener=refuse)

    def offline(request, timeout):
        raise urllib.error.URLError("no route")

    with pytest.raises(so.SourceError, match="no route"):
        so.download("https://vendor.example/ds.pdf", opener=offline)

    def slow(request, timeout):
        raise TimeoutError("timed out")

    with pytest.raises(so.SourceError, match="timed out"):
        so.download("https://vendor.example/ds.pdf", opener=slow)
    opener, _ = opener_for(b"x" * 11)
    with pytest.raises(so.SourceError, match="larger than 10 bytes"):
        so.download("https://vendor.example/big.pdf", opener=opener, max_bytes=10)


def test_download_uses_urlopen_by_default(monkeypatch):
    """Without an opener, urllib's urlopen is used (so proxies from the environment apply)."""
    opener, seen = opener_for(b"%PDF-1.4")
    monkeypatch.setattr(so.urllib.request, "urlopen", opener)
    assert so.download("https://vendor.example/ds.pdf").data == b"%PDF-1.4"
    assert seen["timeout"] == 60


# ------------------------------------------------------------------ kinds and text


@pytest.mark.parametrize(
    ("data", "content_type", "url", "kind"),
    [
        (b"%PDF-1.7 ...", "application/octet-stream", "https://x/a", "pdf"),
        (b"\n\n%PDF-1.4", "", "https://x/a", "pdf"),
        (b"<!doctype html><p>hi", "text/html; charset=utf-8", "https://x/a", "html"),
        (b"<html>", "", "https://x/a.htm", "html"),
        (b"<p>x", "", "https://x/a.html", "html"),
        (b"  <!DOCTYPE HTML>", "", "https://x/a", "html"),
        (b"plain notes", "text/plain", "https://x/a", "text"),
        (b"a,b", "", "https://x/a.csv", "text"),
        (b"\x89PNG", "image/png", "https://x/a.png", "other"),
        (b"class Configs { val dim = 16 }\n", "", "file:///tmp/Configs.scala", "text"),
        (b'{"block_in": 16}', "application/json", "https://x/vta_config.json", "text"),
        (b"#define NVDLA_MAC_ATOMIC_C_SIZE 8\n", "application/octet-stream", "https://x/s", "text"),
        (b"ab\x00cd", "", "https://x/a.bin", "other"),
        (b"", "", "https://x/empty", "other"),
    ],
)
def test_kind_of(data, content_type, url, kind):
    """Content is classified by its bytes first, then its type and URL."""
    assert so.kind_of(data, content_type, url) == kind


def test_html_text_keeps_blocks_and_table_cells():
    """HTML becomes text: blocks on lines, cells joined with a bar, scripts and styles dropped."""
    page = (
        b"<html><head><style>p{}</style><script>var x=1;</script></head><body>"
        b"<h1>Grid-EYE</h1><p>Pixels:&nbsp;8&times;8</p><table><tr><th>Param</th><th>Typ</th>"
        b"</tr><tr><td>NETD</td><td>160 mK</td></tr></table><ul><li>I&sup2;C</li></ul>"
        b"<p>broken &#x3bc;A &#956;A</body></html>"
    )
    assert so.html_text(page) == (
        "Grid-EYE\nPixels: 8×8\nParam | Typ\nNETD | 160 mK\nI²C\nbroken μA μA"
    )


def test_html_text_uses_the_declared_charset():
    """A meta charset decodes the page; an unknown charset falls back to UTF-8."""
    assert so.html_text(b'<meta charset="iso-8859-1"><p>25 \xb0C</p>') == "25 °C"
    assert so.html_text(b'<meta charset="nope"><p>ok</p>') == "ok"


def test_extract_pdf_with_the_builtin_engine():
    """The built-in reader gives one text per page and its warnings."""
    got = so.extract_text(PDF, "pdf", "builtin")
    assert got.engine == "builtin"
    assert len(got.pages) == 2 and "Supply current" in got.pages[0]


def done(returncode: int, stdout: bytes = b"", stderr: bytes = b""):
    """A fake subprocess.run() result."""
    return type("Done", (), {"returncode": returncode, "stdout": stdout, "stderr": stderr})()


def test_extract_falls_back_to_pdftotext_when_the_builtin_reader_fails():
    """In auto mode pdftotext is used only when the built-in reader cannot open the file."""
    calls = []

    def run(argv, capture_output, timeout, check):
        calls.append(argv)
        return done(0, b"one\fpage two\f")

    found = lambda name: "/bin/pdftotext"  # noqa: E731
    got = so.extract_text(b"not a pdf", "pdf", "auto", which=found, run=run)
    assert (got.pages, got.engine) == (("one", "page two"), "pdftotext")
    assert calls[0][:2] == ["/bin/pdftotext", "-layout"]
    with pytest.raises(so.SourceError, match="not a PDF"):
        so.extract_text(b"not a pdf", "pdf", "auto", which=lambda name: None, run=run)
    with pytest.raises(so.SourceError, match="not a PDF"):
        so.extract_text(b"not a pdf", "pdf", "builtin", which=found, run=run)

    def no_final_form_feed(argv, capture_output, timeout, check):
        return done(0, b"only page\n")

    got = so.extract_text(PDF, "pdf", "pdftotext", which=found, run=no_final_form_feed)
    assert got.pages == ("only page",)


def test_pdftotext_engine_errors():
    """Asking for pdftotext when it is missing, or when it fails, is a SourceError."""
    with pytest.raises(so.SourceError, match="not installed"):
        so.extract_text(PDF, "pdf", "pdftotext", which=lambda name: None)

    def failing(argv, capture_output, timeout, check):
        return done(1, stderr=b"Syntax Error")

    with pytest.raises(so.SourceError, match="Syntax Error"):
        so.extract_text(PDF, "pdf", "pdftotext", which=lambda name: "/bin/pdftotext", run=failing)


def test_password_protected_pdfs_do_not_fall_back():
    """A password error is final: pdftotext cannot open the file either."""
    locked = (FIXTURES / "pdf" / "needs-password.pdf").read_bytes()
    with pytest.raises(so.SourceError, match="password"):
        so.extract_text(locked, "pdf", "auto", which=lambda name: "/bin/pdftotext")


def test_extract_html_text_and_other():
    """HTML and text are one page each; other files have no text."""
    assert so.extract_text(b"<p>a</p>", "html", "auto").pages == ("a",)
    assert so.extract_text(b"caf\xc3\xa9", "text", "auto").pages == ("café",)
    other = so.extract_text(b"\x89PNG", "other", "auto")
    assert other.pages == () and "no text" in other.warnings[0]


def test_text_file_has_page_markers_and_reads_back():
    """The .txt file marks every page so a search can report page numbers."""
    body = so.text_file(("first", "", "third\nline"))
    assert body == "--- page 1 ---\nfirst\n--- page 2 ---\n\n--- page 3 ---\nthird\nline\n"
    assert so.read_pages(body) == ["first", "", "third\nline"]
    assert so.read_pages("") == []


# ------------------------------------------------------------------ storing, finding, checking


def stored(tmp_path, data=PDF, name="ds", url="https://vendor/ds.pdf", title=""):
    """Store a source in tmp_path and return its entry."""
    extracted = so.extract_text(data, so.kind_of(data, "", url), "builtin")
    return so.store(
        tmp_path, name, data, extracted, url=url, final_url=url, retrieved="2026-12-15", title=title
    )


def test_store_writes_the_file_its_text_and_an_entry(tmp_path):
    """The file, its text and a complete entry are written; nothing else."""
    entry = stored(tmp_path, title="Data")
    assert (tmp_path / "ds.pdf").read_bytes() == PDF
    assert (tmp_path / "ds.txt").read_text().startswith("--- page 1 ---\nLIR-32")
    assert entry.sha256 == hashlib.sha256(PDF).hexdigest()
    assert (entry.file, entry.text, entry.pages, entry.bytes) == ("ds.pdf", "ds.txt", 2, len(PDF))
    assert (entry.engine, entry.title, entry.final_url) == ("builtin", "Data", entry.url)
    assert sorted(path.name for path in tmp_path.iterdir()) == ["ds.pdf", "ds.txt"]


def test_store_names_html_text_and_other_files(tmp_path):
    """Web pages are .html; text keeps its extension; other files keep their URL's extension."""
    html = so.extract_text(b"<p>x</p>", "html", "auto")
    entry = so.store(tmp_path, "page", b"<p>x</p>", html, url="https://v/p", retrieved="d")
    assert (entry.file, entry.text) == ("page.html", "page.txt")
    notes = so.extract_text(b"n", "text", "auto")
    entry = so.store(tmp_path, "notes", b"n", notes, url="https://v/notes.txt", retrieved="d")
    assert (entry.file, entry.text) == ("notes.source.txt", "notes.txt")
    blob = so.extract_text(b"\x89PNG", "other", "auto")
    entry = so.store(tmp_path, "img", b"\x89PNG", blob, url="https://v/i.png?x=1", retrieved="d")
    assert (entry.file, entry.text) == ("img.png", "")
    entry = so.store(tmp_path, "raw", b"\x00", blob, url="https://v/raw", retrieved="d")
    assert entry.file == "raw.bin"


def test_retext_rewrites_the_text_and_the_entry(tmp_path):
    """Reading a source again replaces its text file and records the new engine."""
    entry = stored(tmp_path)
    again = so.Extracted(("p1", "p2", "p3"), "pdftotext", ("note",))
    updated = so.retext(tmp_path, entry, again)
    assert (updated.pages, updated.engine, updated.warnings) == (3, "pdftotext", ("note",))
    assert so.read_pages((tmp_path / "ds.txt").read_text()) == ["p1", "p2", "p3"]
    bare = so.retext(tmp_path, so.Entry(name="new"), again)
    assert bare.text == "new.txt" and (tmp_path / "new.txt").is_file()


def test_find_reports_names_pages_and_lines(tmp_path):
    """A pattern is searched in every stored text, with page numbers."""
    entry = stored(tmp_path)
    hits = so.find(tmp_path, [entry], "supply (current|voltage)", ignore_case=True)
    assert [(hit.name, hit.page) for hit in hits] == [("ds", 1), ("ds", 1)]
    assert hits[0].line.startswith("Supply voltage")
    assert so.find(tmp_path, [entry], "register 0x24")[0].page == 2
    assert so.find(tmp_path, [entry], "register", names=["other"]) == []
    assert so.find(tmp_path, [so.Entry(name="gone", text="gone.txt")], "x") == []


def test_check_finds_missing_and_changed_files(tmp_path):
    """check() lists files that are missing or no longer match their hash."""
    entry = stored(tmp_path)
    assert so.check(tmp_path, [entry]) == []
    (tmp_path / "ds.pdf").write_bytes(b"changed")
    (tmp_path / "ds.txt").unlink()
    problems = so.check(tmp_path, [entry, so.Entry(name="lost", url="u", file="lost.pdf")])
    assert problems == [
        "ds: ds.pdf does not match its sha256 (changed since download)",
        "ds: ds.txt is missing (run: npu-source text ds --write)",
        "lost: lost.pdf is missing (run: npu-source fetch u --name lost)",
    ]


def test_citation_line():
    """The suggested [S#] line names the publisher, title, URL, date and local copy."""
    entry = so.Entry(
        name="ds",
        url="https://www.melexis.com/x.pdf",
        file="ds.pdf",
        sha256="0123456789abcdef" * 4,
        retrieved="2026-12-15",
        title="MLX90640 datasheet",
    )
    assert so.citation(entry, "docs/research/sources") == (
        '[S#] melexis.com, "MLX90640 datasheet", undated, https://www.melexis.com/x.pdf '
        "(accessed 2026-12-15; local copy docs/research/sources/ds.pdf, sha256 0123456789ab)"
    )
    untitled = so.Entry(name="ds", url="https://x.org/a", file="ds.pdf", retrieved="d")
    assert '"ds"' in so.citation(untitled, "s")
