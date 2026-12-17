"""Stored file names follow the content when the URL's extension disagrees (client-npu-ip R2-4).

``npu-source add ethos_u85.cpp --url .../ethos_u_vela-5.3.0.tar.gz`` stored
plain C++ text as ``vela-ethos-u85.gz``: the extension came from the URL. The
stored file's extension now comes from the content when the two disagree: a
gzip, zip, bzip2, xz, 7-Zip, tar, PNG, JPEG or GIF file by its leading bytes,
text by the saved file's own extension (``add``) or ``.source.txt``. Names
that already agreed with the content are unchanged, and manifests keep the
file names they recorded.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import tarfile
import zipfile

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import cli_source
from npu_harness import sources as so

CPP = b"// Ethos-U85 configurations\nstatic const int macs[] = {128, 256, 512};\n"
GZIP = gzip.compress(CPP)


def _zip() -> bytes:
    """A small zip archive."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("a.cpp", CPP)
    return buffer.getvalue()


def _tar() -> bytes:
    """A small uncompressed tar archive."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        info = tarfile.TarInfo("a.cpp")
        info.size = len(CPP)
        archive.addfile(info, io.BytesIO(CPP))
    return buffer.getvalue()


ZIP, TAR = _zip(), _tar()


def store(tmp_path, data: bytes, url: str, local: str = "", name: str = "src") -> so.Entry:
    """Store ``data`` as fetch (no local name) or add (``local``) would."""
    extracted = so.extract_text(data, so.kind_of(data, "", local or url), "auto")
    return so.store(tmp_path, name, data, extracted, url=url, retrieved="2026-12-17", local=local)


# ------------------------------------------------------------------ the R2-4 case


def test_cpp_text_saved_from_a_tar_gz_url_keeps_its_own_extension(tmp_path):
    url = "https://files.pythonhosted.org/packages/ac/b8/ethos_u_vela-5.3.0.tar.gz"
    entry = store(tmp_path, CPP, url, local="ethos_u85.cpp", name="vela-ethos-u85")
    assert (entry.file, entry.text, entry.engine) == (
        "vela-ethos-u85.cpp",
        "vela-ethos-u85.txt",
        "text",
    )
    assert (tmp_path / "vela-ethos-u85.cpp").read_bytes() == CPP


@pytest.mark.parametrize(
    ("url", "local", "file"),
    [
        ("https://x/a.tar.gz", "", "src.source.txt"),
        ("https://x/a.tar.gz", "notes.txt", "src.source.txt"),
        ("https://x/a.tar.gz", "saved", "src.source.txt"),
        ("https://x/a.zip", "b.gz", "src.source.txt"),
        ("https://x/ds.pdf", "ds.md", "src.md"),
        ("https://x/blob", "ethos_u85.cpp", "src.source.txt"),
        ("https://x/Configs.scala", "other.cpp", "src.scala"),
        ("https://x/vta_config.json", "", "src.json"),
        ("https://x/notes.txt", "", "src.source.txt"),
        ("https://x/a.c++", "", "src.source.txt"),
    ],
)
def test_text_names(tmp_path, url, local, file):
    assert store(tmp_path, CPP, url, local).file == file


# ------------------------------------------------------------------ binary content


@pytest.mark.parametrize(
    ("data", "url", "local", "file"),
    [
        (GZIP, "https://x/ethos_u85.cpp", "", "src.gz"),
        (GZIP, "https://x/a.tar.gz", "", "src.gz"),
        (GZIP, "https://x/a.tgz", "", "src.tgz"),
        (GZIP, "https://x/ethos_u85.cpp", "a.tgz", "src.tgz"),
        (GZIP, "https://x/download", "", "src.gz"),
        (GZIP, "https://x/notes.txt", "", "src.gz"),
        (ZIP, "https://x/pkg.whl", "", "src.whl"),
        (ZIP, "https://x/readme.md", "", "src.zip"),
        (TAR, "https://x/src.cpp", "", "src.tar"),
        (b"BZh91AY&SY\xff\x00", "https://x/a.txt", "", "src.bz2"),
        (b"\xfd7zXZ\x00\x00", "https://x/a", "", "src.xz"),
        (b"7z\xbc\xaf\x27\x1c\x00", "https://x/a", "", "src.7z"),
        (b"\x89PNG\r\n\x1a\n\x00", "https://x/chart.pdf.html", "", "src.png"),
        (b"\xff\xd8\xff\xe0\x00", "https://x/photo.jpeg", "", "src.jpeg"),
        (b"GIF89a\x01\x00", "https://x/a.png", "", "src.gif"),
    ],
    ids=lambda value: value if isinstance(value, str) else f"{len(value)}B",
)
def test_binary_names(tmp_path, data, url, local, file):
    assert store(tmp_path, data, url, local).file == file


@pytest.mark.parametrize(
    ("data", "url", "file"),
    [
        (b"\x89PNG", "https://v/i.png?x=1", "src.png"),
        (b"\x00", "https://v/raw", "src.bin"),
        (b"\x00\x01", "https://v/firmware.hex2", "src.hex2"),
        ("café".encode("latin-1"), "https://v/notes.txt", "src.source.txt"),
    ],
    ids=lambda value: value if isinstance(value, str) else f"{len(value)}B",
)
def test_names_that_agreed_stay_as_they_were(tmp_path, data, url, file):
    assert store(tmp_path, data, url).file == file


@pytest.mark.parametrize(
    ("data", "content_type", "url"),
    [
        (b"\x89PNG\r\n\x1a\n\x00", "", "https://x/chart.html"),
        (GZIP, "text/plain", "https://x/notes.txt"),
        (GZIP, "text/html", "https://x/page"),
    ],
    ids=lambda value: value if isinstance(value, str) else f"{len(value)}B",
)
def test_binary_bytes_are_never_html_or_text(data, content_type, url):
    assert so.kind_of(data, content_type, url) == "other"


def test_content_suffixes():
    assert so.content_suffixes(GZIP) == (".gz", ".tgz")
    assert so.content_suffixes(TAR) == (".tar",)
    assert so.content_suffixes(CPP) == ()
    assert so.content_suffixes(b"BZh") == ()  # text that happens to start like bzip2
    assert so.content_suffixes(b"") == ()


# ------------------------------------------------------------------ properties

_EXTENSIONS = st.sampled_from(
    ["", ".gz", ".tar.gz", ".zip", ".pdf", ".bin", ".png", ".cpp", ".txt", ".md", ".x-y", ".C"]
)


@given(
    text=st.text(min_size=1).filter(lambda s: "\x00" not in s and "%PDF" not in s),
    url_ext=_EXTENSIONS,
    local_ext=_EXTENSIONS,
)
def test_text_is_never_stored_under_a_binary_extension(tmp_path_factory, text, url_ext, local_ext):
    folder = tmp_path_factory.mktemp("src")
    data = text.encode("utf-8")
    entry = store(
        folder, data, f"https://x/doc{url_ext}", local=f"saved{local_ext}" if local_ext else ""
    )
    suffix = entry.file.removeprefix("src")
    assert suffix not in so.BINARY_SUFFIXES
    assert suffix != ".txt"  # src.txt is the extracted text file


@given(
    payload=st.binary(max_size=64),
    url_ext=_EXTENSIONS,
)
def test_gzip_is_always_stored_under_a_gzip_extension(tmp_path_factory, payload, url_ext):
    folder = tmp_path_factory.mktemp("gz")
    entry = store(folder, gzip.compress(payload), f"https://x/doc{url_ext}")
    assert entry.file.removeprefix("src") in (".gz", ".tgz")


# ------------------------------------------------------------------ old entries


def test_an_entry_recorded_under_the_old_name_still_checks(tmp_path):
    """A manifest that recorded vela-ethos-u85.gz for text stays valid."""
    (tmp_path / "vela-ethos-u85.gz").write_bytes(CPP)
    (tmp_path / "vela-ethos-u85.txt").write_text("--- page 1 ---\nx\n", encoding="utf-8")
    entry = so.Entry(
        name="vela-ethos-u85",
        url="https://files.pythonhosted.org/ethos_u_vela-5.3.0.tar.gz",
        file="vela-ethos-u85.gz",
        text="vela-ethos-u85.txt",
        sha256=hashlib.sha256(CPP).hexdigest(),
        engine="text",
    )
    so.write_manifest(tmp_path / so.MANIFEST, [entry])
    entries = so.read_manifest(tmp_path / so.MANIFEST)
    assert entries == [entry]
    assert so.check(tmp_path, entries) == []


# ------------------------------------------------------------------ CLI

FOLDER = "docs/research/sources"
VELA = "https://files.pythonhosted.org/packages/ac/b8/ethos_u_vela-5.3.0.tar.gz"


def test_cli_add_names_the_file_from_its_content(run_cli, tmp_path):
    saved = tmp_path / "Downloads" / "ethos_u85.cpp"
    saved.parent.mkdir()
    saved.write_bytes(CPP)
    argv = ["add", str(saved), "--url", VELA, "--name", "vela-ethos-u85"]
    done = run_cli(cli_source.main, [*argv, "--project-dir", str(tmp_path)])
    assert done.code == 0, done.err
    assert f"file: {FOLDER}/vela-ethos-u85.cpp" in done.out
    (entry,) = so.read_manifest(tmp_path / FOLDER / so.MANIFEST)
    assert (entry.file, entry.url, entry.engine) == ("vela-ethos-u85.cpp", VELA, "text")
    check = run_cli(cli_source.main, ["check", "--project-dir", str(tmp_path)])
    assert (check.code, check.out.strip()) == (0, "1 source present and unchanged")


def test_cli_fetch_names_a_gzip_from_its_content(run_cli, tmp_path, monkeypatch):
    monkeypatch.setattr(so, "download", lambda url, **kw: so.Download(GZIP, url, "text/plain"))
    argv = ["fetch", "https://x/ethos_u85.cpp", "--project-dir", str(tmp_path)]
    done = run_cli(cli_source.main, argv)
    assert done.code == 0, done.err
    (entry,) = so.read_manifest(tmp_path / FOLDER / so.MANIFEST)
    assert (entry.name, entry.file, entry.text) == ("ethos-u85", "ethos-u85.gz", "")
