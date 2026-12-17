"""Pin the plugin's Tiny Tapeout example workflow (phase 3 contract, section 12)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys

import yaml

from npu_harness import tttile as tt
from tests.conftest import PLUGIN_ROOT
from tests.edakit import CONFIG, write

WORKFLOW = PLUGIN_ROOT / ".github" / "workflows" / "tt-examples.yaml"
TEXT = WORKFLOW.read_text(encoding="utf-8")
DATA = yaml.safe_load(TEXT)


def script(job: str, name: str) -> str:
    """The run script of a named step."""
    step = next(s for s in DATA["jobs"][job]["steps"] if s.get("name") == name)
    return step["run"]


def test_triggers_jobs_and_style():
    assert set(DATA[True]) == {"push", "workflow_dispatch"}
    assert DATA["permissions"] == {"contents": "read"}
    assert list(DATA["jobs"]) == ["test", "list", "gds"]
    assert DATA["jobs"]["list"]["if"] == "github.event_name == 'workflow_dispatch'"
    assert DATA["jobs"]["gds"]["needs"] == "list"
    assert "\t" not in TEXT
    assert "--target pilot --no-record" in script("test", "npu-eda sim on every example tile")
    assert "apt-get install -y iverilog" in TEXT and "pip install -r" in TEXT


def test_every_pdk_tag_builds_prechecks_and_runs_the_gate_level_test():
    uses = [s["uses"] for s in DATA["jobs"]["gds"]["steps"] if "uses" in s]
    assert not any("${{" in use for use in uses)
    for tag in sorted({spec.tag for spec in tt.PDKS.values()}):
        for action in ("tt-gds-action", "tt-gds-action/precheck", "tt-gds-action/gl_test"):
            assert f"TinyTapeout/{action}@{tag}" in uses, (action, tag)
    copy = script("gds", "Copy the tile to the workspace root")
    assert 'cp -R "${tile}/info.yaml"' in copy


def run_bash(body: str, cwd, env=None):
    lines = "\n".join(line.strip() for line in body.splitlines())
    return subprocess.run(
        ["bash", "-c", lines],
        cwd=cwd,
        capture_output=True,
        text=True,
        env=env or {"PATH": "/usr/bin:/bin"},
        check=False,
    )


def test_the_push_jobs_pass_without_tiles_and_run_npu_eda_with_one(tmp_path):
    install = script("test", "Install Icarus Verilog and cocotb when a tile exists")
    loop = script("test", "npu-eda sim on every example tile")
    for body in (install, loop):
        done = run_bash(body, tmp_path)
        assert done.returncode == 0 and "No example has pilot/tt/ yet" in done.stdout
    write(tmp_path / "examples" / "demo", "eda/config.toml", CONFIG)
    (tmp_path / "examples" / "demo" / "pilot" / "tt").mkdir(parents=True)
    body = loop.replace("scripts/cli/npu-eda", f"{PLUGIN_ROOT}/scripts/cli/npu-eda")
    done = run_bash(body, tmp_path, {"PATH": os.environ["PATH"], "PYTHONDONTWRITEBYTECODE": "1"})
    assert done.returncode == 1 and "npu-eda sim examples/demo" in done.stdout


def test_the_list_script_reads_each_pilot_pdk(tmp_path):
    body = script("list", "Find the tiles and their PDKs")
    python = body[body.index("<<'PY'\n") + 7 : body.index("\nPY\n")]
    write(tmp_path / "examples" / "a", "eda/config.toml", CONFIG.replace("sky130A", "gf180"))
    (tmp_path / "examples" / "a" / "pilot" / "tt").mkdir(parents=True)
    write(tmp_path / "examples" / "b", "eda/config.toml", CONFIG.replace('"sky130A"', '""'))
    (tmp_path / "examples" / "b" / "pilot" / "tt").mkdir(parents=True)
    (tmp_path / "examples" / "c" / "pilot" / "tt").mkdir(parents=True)
    env = {"PYTHONPATH": str(PLUGIN_ROOT / "lib"), "PYTHONDONTWRITEBYTECODE": "1", "EXAMPLE": ""}
    done = subprocess.run(
        [sys.executable, "-c", python],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    lines = done.stdout.strip().splitlines()
    assert json.loads(lines[-1]) == [
        {"example": "a", "pdk": "gf180mcuD", "tag": "ttgf26c", "runner": "ubuntu-24.04"}
    ]
    assert sum(1 for line in lines if re.match(r"::warning::", line)) == 2
    env["EXAMPLE"] = "b"
    done = subprocess.run(
        [sys.executable, "-c", python],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert json.loads(done.stdout.strip().splitlines()[-1]) == []
