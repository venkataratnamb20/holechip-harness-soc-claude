"""The repository installs with pip: eight console scripts and the data they read."""

from __future__ import annotations

import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
#: Every console script and the ``npu_harness.entry`` function it runs.
COMMANDS = {
    "npu-state": "state",
    "npu-gate": "gate",
    "npu-trace": "trace",
    "npu-guard": "guard",
    "npu-source": "source",
    "npu-perf": "perf",
    "npu-lint": "lint",
    "npu-eda": "eda",
}
TEMPLATES = ROOT / "skills" / "tiny-tapeout-tile" / "templates"
#: Files of each vendored Tiny Tapeout template that ``npu-eda tt init`` copies into ``pilot/tt/``.
TEMPLATE_FILES = (
    "info.yaml",
    "NOTICE",
    "LICENSE",
    "src/project.v",
    "test/Makefile",
    "test/tb.v",
    "test/test.py",
    "docs/info.md",
    ".github/workflows/gds.yaml",
)


@pytest.fixture(scope="module")
def wheel(tmp_path_factory) -> zipfile.ZipFile:
    """Build a wheel of the repository without network access."""
    out = tmp_path_factory.mktemp("wheel")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "wheel",
            "--no-deps",
            "--no-build-isolation",
            "-q",
            "-w",
            str(out),
            str(ROOT),
        ],
        check=True,
        capture_output=True,
    )
    (built,) = out.glob("npu_harness-*.whl")
    return zipfile.ZipFile(built)


def test_wheel_ships_the_gate_config_and_schemas(wheel):
    """config/gates.toml and every schema travel inside the package as _data/."""
    names = set(wheel.namelist())
    assert "npu_harness/_data/config/gates.toml" in names
    schemas = sorted(p.name for p in (ROOT / "schemas").glob("*.json"))
    assert schemas
    assert all(f"npu_harness/_data/schemas/{name}" in names for name in schemas)


def test_wheel_declares_the_eight_commands(wheel):
    """Installing the wheel puts all eight npu-* commands on PATH, and no other."""
    (entry_points,) = [n for n in wheel.namelist() if n.endswith("entry_points.txt")]
    lines = wheel.read(entry_points).decode("utf-8").splitlines()
    scripts = sorted(line for line in lines if " = npu_harness.entry:" in line)
    expected = sorted(f"{name} = npu_harness.entry:{func}" for name, func in COMMANDS.items())
    assert len(COMMANDS) == 8 and scripts == expected


def test_the_eight_commands_are_the_launchers_and_the_project_scripts():
    """pyproject.toml, scripts/cli/ and the entry module name the same eight commands."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["scripts"] == {
        name: f"npu_harness.entry:{func}" for name, func in COMMANDS.items()
    }
    launchers = sorted(p.name for p in (ROOT / "scripts" / "cli").iterdir() if p.is_file())
    assert launchers == sorted(COMMANDS)


@pytest.mark.parametrize(
    ("path", "end"),
    [
        ("pyproject.toml", "[build-system]"),
        ("tests/README.md", "## Running"),
        ("lib/npu_harness/entry.py", "from __future__"),
    ],
)
def test_the_packaging_notes_list_all_eight_commands(path, end):
    """pyproject.toml's header, the tests' README and the entry module name every CLI."""
    intro = (ROOT / path).read_text(encoding="utf-8").split(end, 1)[0]
    assert [name for name in COMMANDS if name not in intro] == []
    assert "eight" in intro


def test_wheel_ships_npu_eda_and_the_tiny_tapeout_templates(wheel):
    """npu-eda is a console script and tt init finds its templates in _data/."""
    names = set(wheel.namelist())
    (entry_points,) = [n for n in wheel.namelist() if n.endswith("entry_points.txt")]
    assert "npu-eda = npu_harness.entry:eda" in wheel.read(entry_points).decode("utf-8")
    base = "npu_harness/_data/skills/tiny-tapeout-tile/templates"
    for pdk in ("sky130", "ihp", "gf180"):
        for rel in TEMPLATE_FILES:
            assert (TEMPLATES / pdk / rel).is_file(), (pdk, rel)
            assert f"{base}/{pdk}/{rel}" in names, (pdk, rel)
        vendored = sorted(
            p.relative_to(TEMPLATES).as_posix() for p in (TEMPLATES / pdk).rglob("*") if p.is_file()
        )
        assert [rel for rel in vendored if f"{base}/{rel}" not in names] == []


def test_wheel_ships_the_pdf_reader_and_the_source_pack(wheel):
    """npu-source reads PDFs with modules that travel in the wheel."""
    names = set(wheel.namelist())
    for module in ("pdfobjects", "pdfcrypt", "pdffonts", "pdftext", "sources", "cli_source"):
        assert f"npu_harness/{module}.py" in names


def test_wheel_leaves_out_tests_and_examples(wheel):
    """Only the library is packaged."""
    tops = {name.split("/")[0] for name in wheel.namelist()}
    assert tops <= {"npu_harness"} | {t for t in tops if t.endswith(".dist-info")}
