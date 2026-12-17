"""Download, keep and read a project's datasheets and references.

Competitor and requirement numbers are only as good as the documents behind
them, and most of those documents are vendor PDFs. This module gives every
project one place for them, ``docs/research/sources/``:

* ``<name>.pdf`` (or ``.html``, or another extension that matches the
  content: when the URL's extension disagrees with the bytes, the name follows
  the bytes, see :func:`content_suffixes`): the file as downloaded, kept with
  its URL, SHA-256 and access date (``retrieved``) in ``sources.toml``, plus,
  when known, the document's own date (``published``, or ``undated`` for a
  page that carries no date) and the project stage it was recorded in
  (``stage``), so :func:`date_notes` can tell a late access from a late
  publication against that stage's as-of date;
* ``<name>.txt``: its text, one ``--- page N ---`` block per page, from the
  built-in reader (:mod:`npu_harness.pdftext`) or poppler's ``pdftotext``,
  so any tool can search it and cite the page.

The files are the vendors' work and usually may not be redistributed, so the
harness's .gitignore keeps them out of git and commits only ``sources.toml``;
``npu-source check`` lists what a fresh clone must fetch again.
"""

from __future__ import annotations

import hashlib
import posixpath
import re
import shutil
import subprocess
import tempfile
import tomllib
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, fields, replace
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from npu_harness import pdftext
from npu_harness.pdfobjects import PdfError

SOURCES_DIR = "docs/research/sources"
MANIFEST = "sources.toml"
MAX_BYTES = 50 * 1024 * 1024
_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0 Safari/537.36 npu-source (+https://github.com/venkataratnamb20/"
    "holechip-harness-soc-claude)"
)
_ACCEPT = "application/pdf,text/html;q=0.9,*/*;q=0.8"
_MARKER = re.compile(r"^--- page (\d+) ---$", re.MULTILINE)
_HEADER = (
    "# Datasheets and references downloaded with npu-source (docs/research/sources/).\n"
    "# Cite each in a document as [S#] with its URL and retrieval date. The files and\n"
    "# their .txt text are not committed; `npu-source check` lists any that are missing.\n"
)
_TEXT_SUFFIXES = (".txt", ".md", ".csv", ".tsv")
#: Manifest keys written only when they hold a value (older manifests lack them).
_OPTIONAL = frozenset({"published", "stage"})
#: ``published`` of a document that carries no date (a README on a branch).
UNDATED = "undated"
#: Binary formats by their leading bytes: (offset, magic, extensions, usual one first).
_MAGIC: tuple[tuple[int, bytes, tuple[str, ...]], ...] = (
    (0, b"\x1f\x8b", (".gz", ".tgz")),
    (0, b"PK\x03\x04", (".zip", ".jar", ".whl", ".docx", ".xlsx", ".pptx", ".epub")),
    (0, b"BZh", (".bz2", ".tbz2")),
    (0, b"\xfd7zXZ\x00", (".xz", ".txz")),
    (0, b"7z\xbc\xaf\x27\x1c", (".7z",)),
    (0, b"\x89PNG\r\n\x1a\n", (".png",)),
    (0, b"\xff\xd8\xff", (".jpg", ".jpeg")),
    (0, b"GIF8", (".gif",)),
    (257, b"ustar", (".tar",)),
)
#: Extensions of binary formats: text stored under one of them would be misnamed.
BINARY_SUFFIXES = frozenset(
    {".pdf", ".tar", ".bin", ".exe", *(suffix for *_, names in _MAGIC for suffix in names)}
)


class SourceError(Exception):
    """A source could not be downloaded, read or stored."""


@dataclass(frozen=True)
class Entry:
    """One downloaded source, as recorded in ``sources.toml``.

    ``retrieved`` is the access date (the day the file was fetched or saved).
    ``published`` (the document's own date: ``YYYY``, ``YYYY-MM`` or
    ``YYYY-MM-DD``, or :data:`UNDATED` when the document carries none) and
    ``stage`` (the project stage it was recorded in) are optional and written
    only when set.
    """

    name: str = ""
    title: str = ""
    url: str = ""
    final_url: str = ""
    file: str = ""
    text: str = ""
    sha256: str = ""
    bytes: int = 0
    pages: int = 0
    content_type: str = ""
    engine: str = ""
    retrieved: str = ""
    warnings: tuple[str, ...] = ()
    published: str = ""
    stage: str = ""


@dataclass(frozen=True)
class Download:
    """A downloaded file: its bytes, where it really came from and its type."""

    data: bytes
    final_url: str
    content_type: str


@dataclass(frozen=True)
class Extracted:
    """The text of a source, one string per page, and how it was read."""

    pages: tuple[str, ...]
    engine: str
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class Hit:
    """A search match: source name, page number and the matching line."""

    name: str
    page: int
    line: str


# ------------------------------------------------------------------ names


def slug(text: str) -> str:
    """Turn text into a file-name-safe slug (lower-case ASCII, digits, hyphens).

    Args:
        text: Any text.

    Returns:
        The slug (possibly empty).
    """
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def _short(text: str) -> str:
    """A slug cut to 60 characters without a trailing hyphen."""
    return slug(text)[:60].rstrip("-")


def name_for(url: str, title: str | None = None) -> str:
    """Choose a source name.

    Args:
        url: The source URL.
        title: An explicit title, preferred when given.

    Returns:
        A slug from the title, else the URL's file name, else its host and folder.
    """
    if title and _short(title):
        return _short(title)
    parts = urllib.parse.urlsplit(url)
    path = urllib.parse.unquote(parts.path)
    stem = posixpath.splitext(posixpath.basename(path))[0]
    return _short(stem) or _short(parts.netloc + posixpath.dirname(path))


def unique_name(name: str, url: str, entries: Sequence[Entry]) -> str:
    """Return ``name``, or ``name-2``, ``name-3`` ... when another URL already has it.

    Args:
        name: The wanted name.
        url: The URL being stored (fetching the same URL again keeps its name).
        entries: The manifest.

    Returns:
        A free name.
    """
    owners = {entry.name: entry.url for entry in entries}
    candidate, number = name, 1
    while candidate in owners and owners[candidate] != url:
        number += 1
        candidate = f"{name}-{number}"
    return candidate


# ------------------------------------------------------------------ manifest


def toml_string(text: str) -> str:
    """Quote text as a TOML basic string."""
    out = []
    for char in text:
        if char in ('"', "\\"):
            out.append("\\" + char)
        elif char == "\n":
            out.append("\\n")
        elif char == "\t":
            out.append("\\t")
        elif ord(char) < 32 or ord(char) == 127:
            out.append(f"\\u{ord(char):04x}")
        else:
            out.append(char)
    return '"' + "".join(out) + '"'


def _toml_value(value: Any) -> str:
    """Write a manifest value (text, integer or list of text) as TOML."""
    if isinstance(value, tuple):
        return "[" + ", ".join(toml_string(item) for item in value) + "]"
    if isinstance(value, int):
        return str(value)
    return toml_string(value)


def write_manifest(path: Path, entries: Sequence[Entry]) -> None:
    """Write ``sources.toml``.

    Args:
        path: The manifest path.
        entries: The entries, in order.
    """
    blocks = [_HEADER]
    for entry in entries:
        lines = ["[[source]]"]
        for item in fields(entry):
            value = getattr(entry, item.name)
            if item.name in _OPTIONAL and not value:
                continue
            lines.append(f"{item.name} = {_toml_value(value)}")
        blocks.append("\n".join(lines) + "\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(blocks), encoding="utf-8")


def read_manifest(path: Path) -> list[Entry]:
    """Read ``sources.toml``.

    Args:
        path: The manifest path.

    Returns:
        The entries (empty when the file does not exist). Unknown keys are ignored.
    """
    if not path.is_file():
        return []
    known = {item.name for item in fields(Entry)}
    entries = []
    for table in tomllib.loads(path.read_text(encoding="utf-8")).get("source", []):
        values = {key: value for key, value in table.items() if key in known}
        if "warnings" in values:
            values["warnings"] = tuple(values["warnings"])
        entries.append(Entry(**values))
    return entries


def upsert(entries: Sequence[Entry], entry: Entry) -> list[Entry]:
    """Replace the entry with the same name, or append it.

    Args:
        entries: The manifest.
        entry: The new or updated entry.

    Returns:
        The new manifest.
    """
    if entry.name in {item.name for item in entries}:
        return [entry if item.name == entry.name else item for item in entries]
    return [*entries, entry]


# ------------------------------------------------------------------ downloads


def download(
    url: str,
    *,
    opener: Callable[..., Any] | None = None,
    timeout: float = 60,
    max_bytes: int = MAX_BYTES,
) -> Download:
    """Download a URL.

    Args:
        url: An http or https URL.
        opener: ``urllib.request.urlopen`` (the default) or a stand-in.
        timeout: Seconds to wait for the server.
        max_bytes: Largest file accepted.

    Returns:
        The bytes, the final URL after redirects and the Content-Type.

    Raises:
        SourceError: Another scheme, an HTTP or network error, a timeout or a
            file over the size limit.
    """
    if urllib.parse.urlsplit(url).scheme.lower() not in ("http", "https"):
        raise SourceError(f"only http and https URLs can be fetched, not {url!r}")
    request = urllib.request.Request(url, headers={"User-Agent": _AGENT, "Accept": _ACCEPT})
    opener = opener or urllib.request.urlopen
    try:
        with opener(request, timeout=timeout) as response:
            data = response.read(max_bytes + 1)
            final, content_type = response.geturl(), response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as error:
        raise SourceError(f"HTTP {error.code} {error.reason}") from error
    except urllib.error.URLError as error:
        raise SourceError(f"network error: {error.reason}") from error
    except OSError as error:
        raise SourceError(f"network error: {error}") from error
    if len(data) > max_bytes:
        raise SourceError(f"the file is larger than {max_bytes:,} bytes")
    return Download(data, final, content_type)


def kind_of(data: bytes, content_type: str, url: str) -> str:
    """Classify downloaded content.

    Args:
        data: The bytes.
        content_type: The HTTP Content-Type (may be empty).
        url: The URL (its extension is the last hint).

    Returns:
        ``pdf``, ``html``, ``text`` or ``other``. Content that is valid UTF-8
        without NUL bytes is ``text`` whatever its suffix (``Configs.scala``,
        ``nv_small.spec``, ``vta_config.json``); an archive or image (see
        :func:`content_suffixes`) is ``other`` whatever its type or URL says.
    """
    path = urllib.parse.urlsplit(url).path.lower()
    start = data[:1024].lstrip().lower()
    if b"%PDF" in data[:1024]:
        return "pdf"
    if content_suffixes(data):
        return "other"
    if "html" in content_type or start.startswith((b"<!doctype html", b"<html")):
        return "html"
    if path.endswith((".htm", ".html")):
        return "html"
    if content_type.startswith("text/") or path.endswith(_TEXT_SUFFIXES):
        return "text"
    return "text" if _is_utf8_text(data) else "other"


def _is_utf8_text(data: bytes) -> bool:
    """Return True for non-empty bytes that decode as UTF-8 and hold no NUL byte."""
    if not data or b"\x00" in data:
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def content_suffixes(data: bytes) -> tuple[str, ...]:
    """Name the binary format that a file's own bytes show.

    Args:
        data: The file.

    Returns:
        The extensions of the format (the usual one first) for a gzip, zip,
        bzip2, xz, 7-Zip, PNG, JPEG, GIF or tar file; ``()`` for text (UTF-8
        without NUL bytes, even when it starts like one of them) and for bytes
        of no known format.
    """
    if _is_utf8_text(data):
        return ()
    return next(
        (names for offset, magic, names in _MAGIC if data[offset : offset + len(magic)] == magic),
        (),
    )


# ------------------------------------------------------------------ text


_SKIP = {"script", "style", "noscript", "template", "svg", "head"}
_BLOCKS = {
    "p", "div", "br", "li", "tr", "table", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6",
    "section", "article", "header", "footer", "dt", "dd", "pre", "blockquote", "title",
    "caption", "figcaption",
}  # fmt: skip


class _TextParser(HTMLParser):
    """Collect the visible text of a page: blocks on lines, table cells joined by bars."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self.cells: list[str] = []
        self.buffer: list[str] = []
        self.skipping = 0

    def flush(self) -> None:
        """End the current line."""
        cell = " ".join("".join(self.buffer).split())
        parts = [*self.cells, cell] if cell else self.cells
        if parts:
            self.lines.append(" | ".join(parts))
        self.cells, self.buffer = [], []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Skip invisible elements; start a line at a block."""
        if tag in _SKIP:
            self.skipping += 1
        elif tag in _BLOCKS:
            self.flush()

    def handle_endtag(self, tag: str) -> None:
        """Close a cell or a block."""
        if tag in _SKIP:
            self.skipping = max(0, self.skipping - 1)
        elif tag in ("td", "th"):
            self.cells.append(" ".join("".join(self.buffer).split()))
            self.buffer = []
        elif tag in _BLOCKS:
            self.flush()

    def handle_data(self, data: str) -> None:
        """Keep visible text."""
        if not self.skipping:
            self.buffer.append(data)


def html_text(data: bytes) -> str:
    """The visible text of a web page.

    Args:
        data: The page bytes; a ``charset`` declaration is honoured.

    Returns:
        The text, one block or table row per line.
    """
    declared = re.search(rb"charset=[\"']?([A-Za-z0-9_\-]+)", data[:4096])
    encoding = declared.group(1).decode() if declared else "utf-8"
    try:
        text = data.decode(encoding, "replace")
    except LookupError:
        text = data.decode("utf-8", "replace")
    parser = _TextParser()
    parser.feed(text)
    parser.close()
    parser.flush()
    return "\n".join(parser.lines)


def _pdftotext(
    data: bytes, which: Callable[[str], str | None], run: Callable[..., Any]
) -> Extracted:
    """Read a PDF with poppler's pdftotext -layout."""
    binary = which("pdftotext")
    if not binary:
        raise SourceError("pdftotext is not installed (poppler-utils); use --engine builtin")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "source.pdf"
        path.write_bytes(data)
        argv = [binary, "-layout", str(path), "-"]
        result = run(argv, capture_output=True, timeout=300, check=False)
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise SourceError(f"pdftotext failed: {message}")
    pages = result.stdout.decode("utf-8", "replace").split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return Extracted(tuple(page.rstrip() for page in pages), "pdftotext", ())


def extract_text(
    data: bytes,
    kind: str,
    engine: str = "auto",
    *,
    which: Callable[[str], str | None] = shutil.which,
    run: Callable[..., Any] = subprocess.run,
) -> Extracted:
    """Get the text of a source.

    Args:
        data: The file.
        kind: From :func:`kind_of`.
        engine: For PDFs: ``builtin`` (the standard-library reader),
            ``pdftotext`` (poppler), or ``auto`` (built-in, then pdftotext
            when the built-in reader cannot open the file).
        which: Finds a program on PATH.
        run: Runs a program (``subprocess.run``).

    Returns:
        The pages of text, the engine used and any warnings.

    Raises:
        SourceError: The PDF cannot be read by any available engine.
    """
    if kind == "html":
        return Extracted((html_text(data),), "html", ())
    if kind == "text":
        return Extracted((data.decode("utf-8", "replace"),), "text", ())
    if kind != "pdf":
        return Extracted((), "", ("no text: the file is neither a PDF nor a web page",))
    if engine == "pdftotext":
        return _pdftotext(data, which, run)
    try:
        result = pdftext.extract(data)
    except PdfError as error:
        if engine == "builtin" or "password" in str(error) or not which("pdftotext"):
            raise SourceError(f"cannot read the PDF: {error}") from error
        return _pdftotext(data, which, run)
    return Extracted(result.pages, "builtin", result.warnings)


def text_file(pages: Sequence[str]) -> str:
    """Write pages as one text with ``--- page N ---`` markers.

    Args:
        pages: The text of each page.

    Returns:
        The text file's contents.
    """
    return "".join(f"--- page {number} ---\n{page}\n" for number, page in enumerate(pages, 1))


def read_pages(text: str) -> list[str]:
    """Split a text file written by :func:`text_file` back into pages.

    Args:
        text: The file's contents.

    Returns:
        The text of each page.
    """
    return [chunk[1:-1] for chunk in _MARKER.split(text)[2::2]]


# ------------------------------------------------------------------ storing and using sources


def _extension(path: str) -> str:
    """The lower-case extension of a path when it is plain (``.`` and 1-8 letters or digits)."""
    suffix = posixpath.splitext(path)[1].lower()
    return suffix if re.fullmatch(r"\.[a-z0-9]{1,8}", suffix) else ""


def _suffix(kind: str, url: str, data: bytes = b"", local: str = "") -> str:
    """The file extension for stored content.

    The URL's extension is kept while it agrees with the content. A binary
    format the bytes show (:func:`content_suffixes`) takes the URL's or the
    saved file's extension when it is one of the format's, else the format's
    usual one. Text under an archive or binary extension takes the saved
    file's own extension (``add``), else ``.source.txt`` (``<name>.txt`` is the
    extracted text).
    """
    if kind == "pdf":
        return ".pdf"
    if kind == "html":
        return ".html"
    given, own = _extension(urllib.parse.urlsplit(url).path), _extension(local)
    family = content_suffixes(data)
    if family:
        return next((suffix for suffix in (given, own) if suffix in family), family[0])
    if kind == "text":
        if given in BINARY_SUFFIXES:
            given = own if own not in BINARY_SUFFIXES else ""
        return given if given not in ("", ".txt") else ".source.txt"
    return given or ".bin"


def store(
    folder: Path,
    name: str,
    data: bytes,
    extracted: Extracted,
    *,
    url: str,
    retrieved: str,
    final_url: str = "",
    title: str = "",
    content_type: str = "",
    local: str = "",
) -> Entry:
    """Write a source and its text into ``folder`` and describe it.

    Args:
        folder: The sources folder.
        name: The source name (file stem).
        data: The file.
        extracted: Its text, from :func:`extract_text`.
        url: The URL it was fetched from (or recorded for).
        retrieved: The retrieval date, ``YYYY-MM-DD``.
        final_url: The URL after redirects.
        title: A human title.
        content_type: The HTTP Content-Type.
        local: The name of the file the user saved (``add``); its extension
            is used when the URL's extension disagrees with the content.

    Returns:
        The manifest entry.
    """
    folder.mkdir(parents=True, exist_ok=True)
    kinds = {"builtin": "pdf", "pdftotext": "pdf", "html": "html", "text": "text"}
    file = name + _suffix(kinds.get(extracted.engine, "other"), url, data, local)
    (folder / file).write_bytes(data)
    text = ""
    if extracted.pages:
        text = name + ".txt"
        (folder / text).write_text(text_file(extracted.pages), encoding="utf-8")
    return Entry(
        name=name,
        title=title,
        url=url,
        final_url=final_url or url,
        file=file,
        text=text,
        sha256=hashlib.sha256(data).hexdigest(),
        bytes=len(data),
        pages=len(extracted.pages),
        content_type=content_type,
        engine=extracted.engine,
        retrieved=retrieved,
        warnings=extracted.warnings,
    )


def retext(folder: Path, entry: Entry, extracted: Extracted) -> Entry:
    """Rewrite a source's text file after reading it again.

    Args:
        folder: The sources folder.
        entry: The source.
        extracted: Its new text.

    Returns:
        The updated entry.
    """
    text = entry.text or (entry.name + ".txt")
    (folder / text).write_text(text_file(extracted.pages), encoding="utf-8")
    return replace(
        entry,
        text=text,
        pages=len(extracted.pages),
        engine=extracted.engine,
        warnings=extracted.warnings,
    )


def find(
    folder: Path,
    entries: Sequence[Entry],
    pattern: str,
    *,
    names: Sequence[str] | None = None,
    ignore_case: bool = False,
) -> list[Hit]:
    """Search the stored text of sources.

    Args:
        folder: The sources folder.
        entries: The manifest.
        pattern: A regular expression.
        names: Only these sources (default: all).
        ignore_case: Match without regard to case.

    Returns:
        Every matching line with its source name and page number.
    """
    regex = re.compile(pattern, re.IGNORECASE if ignore_case else 0)
    hits = []
    for entry in entries:
        path = folder / entry.text if entry.text else None
        if (names and entry.name not in names) or path is None or not path.is_file():
            continue
        pages = read_pages(path.read_text(encoding="utf-8"))
        for number, page in enumerate(pages, 1):
            for line in page.splitlines():
                if regex.search(line):
                    hits.append(Hit(entry.name, number, line.strip()))
    return hits


def check(folder: Path, entries: Sequence[Entry]) -> list[str]:
    """List sources whose files are missing or changed.

    Args:
        folder: The sources folder.
        entries: The manifest.

    Returns:
        One line per problem, with the command that fixes it.
    """
    problems = []
    for entry in entries:
        path = folder / entry.file
        if not path.is_file():
            fetch = f"npu-source fetch {entry.url} --name {entry.name}"
            problems.append(f"{entry.name}: {entry.file} is missing (run: {fetch})")
            continue
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry.sha256:
            problems.append(
                f"{entry.name}: {entry.file} does not match its sha256 (changed since download)"
            )
        if entry.text and not (folder / entry.text).is_file():
            retext_command = f"npu-source text {entry.name} --write"
            problems.append(f"{entry.name}: {entry.text} is missing (run: {retext_command})")
    return problems


def citation(entry: Entry, folder: str) -> str:
    """Suggest the ``[S#]`` line for a source.

    Args:
        entry: The source.
        folder: The sources folder as shown to the reader.

    Returns:
        A ``## Sources`` line with the publication date (``undated`` when none
        is recorded) and the access date; replace ``[S#]`` and ``undated`` as
        needed.
    """
    host = urllib.parse.urlsplit(entry.url).netloc.removeprefix("www.")
    title = entry.title or entry.name
    local = f"local copy {folder}/{entry.file}, sha256 {entry.sha256[:12]}"
    dated = entry.published or "undated"
    return f'[S#] {host}, "{title}", {dated}, {entry.url} (accessed {entry.retrieved}; {local})'


# ------------------------------------------------------------------ dates


def published_after(published: str, as_of: str) -> bool:
    """Return True when a publication date lies after an as-of date.

    Args:
        published: ``YYYY``, ``YYYY-MM`` or ``YYYY-MM-DD``.
        as_of: ``YYYY-MM-DD``.

    Returns:
        Whether the publication date is later at its own precision (a year
        equal to the as-of year is not later).
    """
    return published > as_of[: len(published)]


def _undated_note(late: Sequence[tuple[Entry, str]]) -> str:
    """One note for every undated source accessed after the as-of date it serves."""
    count = len(late)
    listed = ", ".join(
        f"{entry.name} (accessed {entry.retrieved}, after {label})" for entry, label in late
    )
    plural, verb = ("s", "were") if count > 1 else ("", "was")
    return (
        f'{count} source{plural} recorded as undated (published = "undated") {verb} accessed '
        f"after the as-of date they serve: {listed}. The page may have changed since, so cite "
        "it only for what held on that date (say so in an [A#]), or record the stage's own "
        "date with `npu-state as-of <stage> <date>` when the stage works as of a later date"
    )


def date_notes(
    entries: Sequence[Entry], project_as_of: str | None, stage_dates: Mapping[str, str]
) -> list[str]:
    """List sources whose dates conflict with the as-of date they serve.

    Each source is judged against its stage's own as-of date when one is
    recorded, else the project's ``as_of``. A publication date after it is a
    note; so is an access date after it when no publication date says the
    document itself is older. Sources recorded as :data:`UNDATED` (pages that
    carry no date) accessed after it share one summary note, after the others.

    Args:
        entries: The manifest.
        project_as_of: The project's ``as_of`` (None when not set).
        stage_dates: Stage to as-of date, from the state's ``stage_as_of``.

    Returns:
        One line per conflicting source, then one line for the undated ones.
    """
    notes = []
    undated: list[tuple[Entry, str]] = []
    for entry in entries:
        own = stage_dates.get(entry.stage)
        as_of = own or project_as_of
        if not as_of:
            continue
        label = f"the {entry.stage} as-of date {as_of}" if own else f"the project's as_of {as_of}"
        if entry.published == UNDATED:
            if entry.retrieved > as_of:
                undated.append((entry, label))
        elif entry.published and published_after(entry.published, as_of):
            notes.append(
                f"{entry.name}: published {entry.published}, after {label}; it may only confirm "
                "an earlier fact (lower its confidence and say so in an [A#])"
            )
        elif not entry.published and entry.retrieved > as_of:
            stage = entry.stage or "<stage>"
            notes.append(
                f"{entry.name}: accessed {entry.retrieved}, after {label}, and no publication "
                f"date is recorded: record it with `npu-source fetch {entry.url} --name "
                f"{entry.name} --published <date>` if the document is dated on or before "
                f"{as_of} (for a repository file pinned at a commit, its commit date), with "
                "`--published undated` if it carries no date at all, or record the stage's own "
                f"date with `npu-state as-of {stage} <date>` when the stage works as of a later "
                "date"
            )
    return notes + ([_undated_note(undated)] if undated else [])
