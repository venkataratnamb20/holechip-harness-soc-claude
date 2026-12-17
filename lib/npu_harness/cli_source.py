"""``npu-source``: download, keep and read datasheets and references.

Every chip project keeps its sources in ``docs/research/sources/`` (see
:mod:`npu_harness.sources`): the file as downloaded, its text with page
markers, and ``sources.toml`` with the URL, SHA-256 and retrieval date.

* ``fetch URL [--name N] [--title T] [--engine E] [--date D] [--published P]
  [--json]``: download a datasheet, product page or paper, extract its text
  and print the ``[S#]`` line to cite it. A site that refuses scripted
  downloads gets the manual route instead: save the file in a browser, then
  ``add`` it.
* ``add FILE --url URL [--name N] [--title T] [--published P]``: record a file
  downloaded by hand (it is copied into the sources folder).
* Both record the access date (``retrieved``: today or ``--date``), the
  document's own date when ``--published`` gives it (``undated`` for a page
  that carries none; kept on a later fetch without it), and the project stage
  they ran in (``stage``), so a source can be judged against the as-of date of
  the stage it serves. A GitHub URL holds no date, so the commit date of a
  file pinned at a commit is given with ``--published`` too.
* ``text NAME|PATH [--pages A-B] [--engine E] [--write]``: print the text of a
  stored source or of any PDF, page by page; ``--write`` re-extracts a stored
  source's text file.
* ``find PATTERN [NAME ...] [-i] [--json]``: search the stored texts; each
  match shows the source and page to cite.
* ``list [--json]`` and ``check``: show the sources; check that every file is
  present and unchanged (a fresh clone has only ``sources.toml``). ``check``
  also prints ``note:`` lines (never a failure) for sources published after
  the as-of date of their stage, or accessed after it without a publication
  date, and one note for the ``undated`` sources accessed after it.
* ``mcp``: serve the same operations as MCP tools over stdin and stdout
  (:mod:`npu_harness.mcp_source`), for agents that work through MCP.

PDF text comes from the built-in reader (standard library only) or, with
``--engine pdftotext`` or as the fallback for files the built-in reader
cannot open, from poppler's ``pdftotext``. Exit codes: 0 success, 1 failure
(download refused, unreadable file, no match, missing files), 2 usage error.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import urllib.parse
from collections.abc import Sequence
from dataclasses import asdict, replace
from pathlib import Path

from npu_harness import sources as so
from npu_harness import state as st
from npu_harness.cli_common import (
    Io,
    add_project_dir,
    default_io,
    emit,
    iso_date,
    parse_args,
    project_dir,
    warn,
)

_ENGINES = ("auto", "builtin", "pdftotext")
_HINT = (
    "  The site may refuse scripted downloads or need a login or cookie consent.\n"
    "  Open the URL in a browser, save the file, then run:\n"
    "    npu-source add <saved file> --url {url}"
)


def page_range(text: str) -> tuple[int, int]:
    """Parse ``--pages``: ``7`` or ``3-5``.

    Args:
        text: The option value.

    Returns:
        First and last page, 1-based and inclusive.

    Raises:
        argparse.ArgumentTypeError: For anything else.
    """
    match = re.fullmatch(r"(\d+)(?:-(\d+))?", text)
    first = int(match.group(1)) if match else 0
    last = int(match.group(2) or first) if match else 0
    if first < 1 or last < first:
        raise argparse.ArgumentTypeError(f"invalid page range '{text}': use 7 or 3-5")
    return first, last


def published_date(text: str) -> str:
    """Parse ``--published``: ``YYYY``, ``YYYY-MM``, a calendar date ``YYYY-MM-DD`` or ``undated``.

    Args:
        text: The option value; ``undated`` (any case) records a document that
            carries no date of its own, such as a README on a branch.

    Returns:
        The date as given, or ``undated``.

    Raises:
        argparse.ArgumentTypeError: For anything else.
    """
    if text.lower() == so.UNDATED:
        return so.UNDATED
    padded = {4: f"{text}-01-01", 7: f"{text}-01"}.get(len(text), text)
    try:
        valid = bool(re.fullmatch(r"\d{4}(?:-\d{2}){0,2}", text)) and bool(
            dt.date.fromisoformat(padded)
        )
    except ValueError:
        valid = False
    if not valid:
        raise argparse.ArgumentTypeError(
            f"invalid publication date '{text}': use YYYY, YYYY-MM or YYYY-MM-DD, or undated "
            "for a document that carries no date"
        )
    return text


def build_parser() -> argparse.ArgumentParser:
    """Build the ``npu-source`` argument parser.

    Returns:
        The parser.
    """
    parser = argparse.ArgumentParser(
        prog="npu-source", description="download, keep and read datasheets and references"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser("fetch", help="download a source into docs/research/sources/")
    fetch.add_argument("url")
    add = sub.add_parser("add", help="record a file you downloaded yourself")
    add.add_argument("file")
    add.add_argument("--url", required=True, help="where the file came from")
    for command in (fetch, add):
        command.add_argument("--name", help="file name stem (default: from the title or URL)")
        command.add_argument("--title", default="", help="human title for the citation")
        command.add_argument("--engine", choices=_ENGINES, default="auto", help="PDF text engine")
        command.add_argument(
            "--date", type=iso_date, help="access (retrieval) date (default: today)"
        )
        command.add_argument(
            "--published",
            type=published_date,
            help=(
                "the document's own date: YYYY, YYYY-MM or YYYY-MM-DD (a repository file pinned "
                "at a commit: its commit date), or undated when it carries none (kept when omitted)"
            ),
        )
        command.add_argument("--json", action="store_true")
    text = sub.add_parser("text", help="print the text of a source or a PDF, page by page")
    text.add_argument("source", help="a stored source name, or a file path")
    text.add_argument("--pages", type=page_range, help="7 or 3-5")
    text.add_argument("--engine", choices=_ENGINES, help="re-extract with this engine")
    text.add_argument("--write", action="store_true", help="rewrite a stored source's text file")
    find = sub.add_parser("find", help="search the text of stored sources")
    find.add_argument("pattern", help="a regular expression")
    find.add_argument("names", nargs="*", help="only these sources")
    find.add_argument("-i", "--ignore-case", action="store_true")
    find.add_argument("--json", action="store_true")
    listing = sub.add_parser("list", help="list stored sources")
    listing.add_argument("--json", action="store_true")
    check = sub.add_parser("check", help="check that every source file is present and unchanged")
    sub.add_parser("mcp", help="serve these operations as MCP tools over stdio")
    for command in (fetch, add, text, find, listing, check):
        add_project_dir(command)
    return parser


def _folder(args: argparse.Namespace, io: Io) -> Path:
    """The project's sources folder."""
    return project_dir(args.project_dir, io) / so.SOURCES_DIR


def _state(args: argparse.Namespace, io: Io) -> st.State | None:
    """The project state, or None when there is none or it cannot be read."""
    root = project_dir(args.project_dir, io)
    if not st.has_state(root):
        return None
    try:
        return st.read_state(root, io.plugin_root)
    except st.StateError:
        return None


def _save(
    args: argparse.Namespace,
    io: Io,
    data: bytes,
    extracted: so.Extracted,
    *,
    url: str,
    final_url: str,
    content_type: str,
    stem: str,
    local: str = "",
) -> int:
    """Store a source, update the manifest and report it with its citation."""
    folder = _folder(args, io)
    entries = so.read_manifest(folder / so.MANIFEST)
    wanted = so.slug(args.name or "") or so.name_for(url, args.title or stem)
    name = so.unique_name(wanted, url, entries)
    stored = so.store(
        folder,
        name,
        data,
        extracted,
        url=url,
        final_url=final_url,
        retrieved=args.date or io.now()[:10],
        title=args.title,
        content_type=content_type,
        local=local,
    )
    # The access date is today's; the document's own date survives a re-fetch.
    previous = next((item for item in entries if item.name == name), None)
    state = _state(args, io)
    entry = replace(
        stored,
        published=args.published or (previous.published if previous else ""),
        stage=(state.active.stage if state.active else state.stage) if state else "",
    )
    so.write_manifest(folder / so.MANIFEST, so.upsert(entries, entry))
    citation = so.citation(entry, so.SOURCES_DIR)
    if args.json:
        emit(io, json.dumps({"entry": asdict(entry), "citation": citation}, indent=2))
        return 0
    verb = "fetched" if args.command == "fetch" else "added"
    size = f"{entry.bytes // 1024:,} KB"
    emit(io, f"{verb} {entry.name}: {entry.pages} pages, {size}, text by {entry.engine}")
    emit(io, f"  file: {so.SOURCES_DIR}/{entry.file}")
    if entry.text:
        emit(io, f"  text: {so.SOURCES_DIR}/{entry.text}")
    emit(io, f"  sha256: {entry.sha256}")
    for message in entry.warnings:
        emit(io, f"  warning: {message}")
    emit(io, "cite as:")
    emit(io, f"  {citation}")
    return 0


def cmd_fetch(args: argparse.Namespace, io: Io) -> int:
    """Download a source and store it."""
    try:
        got = so.download(args.url)
        kind = so.kind_of(got.data, got.content_type, args.url)
        if urllib.parse.urlsplit(args.url).path.lower().endswith(".pdf") and kind != "pdf":
            what = "a web page (a login, cookie or download page?)" if kind == "html" else "no PDF"
            raise so.SourceError(f"expected a PDF but got {what}")
    except so.SourceError as error:
        warn(io, f"npu-source fetch: could not download {args.url}: {error}")
        warn(io, _HINT.format(url=args.url))
        return 1
    extracted = so.extract_text(got.data, kind, args.engine)
    stem = Path(urllib.parse.urlsplit(args.url).path).stem
    return _save(
        args,
        io,
        got.data,
        extracted,
        url=args.url,
        final_url=got.final_url,
        content_type=got.content_type,
        stem=stem,
    )


def _input_path(text: str, io: Io, root: Path | None = None) -> Path | None:
    """Find a file named on the command line (the working directory first, then the project)."""
    path = Path(text)
    candidates = [path] if path.is_absolute() else [Path(io.cwd) / path]
    if root is not None and not path.is_absolute():
        candidates.append(root / path)
    return next((candidate for candidate in candidates if candidate.is_file()), None)


def cmd_add(args: argparse.Namespace, io: Io) -> int:
    """Record a file downloaded by hand."""
    path = _input_path(args.file, io)
    if path is None:
        raise so.SourceError(f"no such file: {args.file}")
    data = path.read_bytes()
    extracted = so.extract_text(data, so.kind_of(data, "", path.name), args.engine)
    return _save(
        args,
        io,
        data,
        extracted,
        url=args.url,
        final_url=args.url,
        content_type="",
        stem=path.stem,
        local=path.name,
    )


def _pages_of(args: argparse.Namespace, io: Io) -> list[str] | int:
    """The pages to print for ``text``, or an exit code after ``--write``."""
    folder = _folder(args, io)
    entries = so.read_manifest(folder / so.MANIFEST)
    entry = next((item for item in entries if item.name == args.source), None)
    if entry is None:
        path = _input_path(args.source, io, folder.parents[2])
        if path is None:
            raise so.SourceError(f"no source or file named {args.source}")
        data = path.read_bytes()
        extracted = so.extract_text(data, so.kind_of(data, "", path.name), args.engine or "auto")
        for message in extracted.warnings:
            warn(io, f"warning: {message}")
        return list(extracted.pages)
    stored = folder / entry.text if entry.text else None
    if not (args.write or args.engine) and stored is not None and stored.is_file():
        return so.read_pages(stored.read_text(encoding="utf-8"))
    data = (folder / entry.file).read_bytes()
    kind = so.kind_of(data, entry.content_type, entry.file)
    extracted = so.extract_text(data, kind, args.engine or "auto")
    if args.write:
        updated = so.retext(folder, entry, extracted)
        so.write_manifest(folder / so.MANIFEST, so.upsert(entries, updated))
        emit(io, f"wrote {so.SOURCES_DIR}/{updated.text}")
        return 0
    return list(extracted.pages)


def cmd_text(args: argparse.Namespace, io: Io) -> int:
    """Print the text of a source or a file, page by page."""
    if args.write:
        entries = so.read_manifest(_folder(args, io) / so.MANIFEST)
        if args.source not in {entry.name for entry in entries}:
            warn(io, "npu-source text: --write needs the name of a stored source")
            return 2
    pages = _pages_of(args, io)
    if isinstance(pages, int):
        return pages
    first, last = args.pages or (1, len(pages))
    if last > len(pages):
        raise so.SourceError(f"{args.source} has {len(pages)} pages")
    for number in range(first, last + 1):
        io.stdout.write(f"--- page {number} ---\n{pages[number - 1]}\n")
    return 0


def cmd_find(args: argparse.Namespace, io: Io) -> int:
    """Search the stored texts."""
    folder = _folder(args, io)
    entries = so.read_manifest(folder / so.MANIFEST)
    try:
        hits = so.find(
            folder, entries, args.pattern, names=args.names or None, ignore_case=args.ignore_case
        )
    except re.error as error:
        warn(io, f"npu-source find: invalid pattern: {error}")
        return 2
    if args.json:
        emit(io, json.dumps([asdict(hit) for hit in hits], indent=2))
    else:
        for hit in hits:
            emit(io, f"{hit.name} p.{hit.page}: {hit.line}")
    return 0 if hits else 1


def cmd_list(args: argparse.Namespace, io: Io) -> int:
    """List the stored sources."""
    entries = so.read_manifest(_folder(args, io) / so.MANIFEST)
    if args.json:
        emit(io, json.dumps([asdict(entry) for entry in entries], indent=2))
        return 0
    if not entries:
        emit(io, "no sources yet: `npu-source fetch <url>` downloads one")
    for entry in entries:
        size = f"{entry.bytes // 1024:,} KB"
        label = entry.title or entry.url
        dated = f" (published {entry.published})" if entry.published else ""
        dated = " (undated)" if entry.published == so.UNDATED else dated
        emit(io, f"{entry.name}  {entry.pages} pages  {size}  {entry.retrieved}{dated}  {label}")
    return 0


def cmd_check(args: argparse.Namespace, io: Io) -> int:
    """Check every stored source is present and unchanged; note dates after the as-of date."""
    folder = _folder(args, io)
    entries = so.read_manifest(folder / so.MANIFEST)
    problems = so.check(folder, entries)
    for problem in problems:
        emit(io, problem)
    if not problems:
        plural = "" if len(entries) == 1 else "s"
        emit(io, f"{len(entries)} source{plural} present and unchanged")
    state = _state(args, io)
    if state is not None:
        for note in so.date_notes(entries, state.as_of, dict(state.stage_as_of)):
            emit(io, f"note: {note}")
    return 1 if problems else 0


def cmd_mcp(args: argparse.Namespace, io: Io) -> int:
    """Serve the source pack over MCP until stdin closes."""
    from npu_harness import mcp_source

    return mcp_source.serve(io, main)


_COMMANDS = {
    "mcp": cmd_mcp,
    "fetch": cmd_fetch,
    "add": cmd_add,
    "text": cmd_text,
    "find": cmd_find,
    "list": cmd_list,
    "check": cmd_check,
}


def main(argv: Sequence[str] | None = None, io: Io | None = None) -> int:
    """Run ``npu-source``.

    Args:
        argv: Arguments without the program name (``sys.argv[1:]`` when None).
        io: I/O bundle (the real process when None).

    Returns:
        The exit code.
    """
    io = io or default_io()
    args = parse_args(build_parser(), argv, io)
    if isinstance(args, int):
        return args
    try:
        return _COMMANDS[args.command](args, io)
    except (so.SourceError, OSError) as error:
        warn(io, f"npu-source {args.command}: {error}")
        return 1
