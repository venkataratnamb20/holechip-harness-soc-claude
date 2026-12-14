"""The repository installs with pip: four console scripts and the data they read."""

from __future__ import annotations

import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
COMMANDS = ("npu-state", "npu-gate", "npu-trace", "npu-guard")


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


def test_wheel_declares_the_four_commands(wheel):
    """Installing the wheel puts npu-state, npu-gate, npu-trace and npu-guard on PATH."""
    (entry_points,) = [n for n in wheel.namelist() if n.endswith("entry_points.txt")]
    text = wheel.read(entry_points).decode("utf-8")
    for name, func in zip(COMMANDS, ("state", "gate", "trace", "guard"), strict=True):
        assert f"{name} = npu_harness.entry:{func}" in text


def test_wheel_leaves_out_tests_and_examples(wheel):
    """Only the library is packaged."""
    tops = {name.split("/")[0] for name in wheel.namelist()}
    assert tops <= {"npu_harness"} | {t for t in tops if t.endswith(".dist-info")}
