"""The S4 templates agree with the performance engine (Phase 2 §4.1, §5, §7).

The TOML templates (``perf/model.toml``, ``perf/arch.toml``, ``perf/kpis.toml``)
are run through the real ``npu-perf`` launcher in a temporary project, and the
tables it prints must reproduce the sample rows of the Markdown templates within
the contract's 1 % tolerance (Run IDs aside). So the templates show what a
project will actually get, and a change to the engine's model shows up here.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s4_skill_checks.py")


def _load():
    """Load the shared S4 check helper once."""
    name = "npu_s4_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()
LAUNCHER = chk.REPO / "scripts" / "cli" / "npu-perf"
TOML = {
    "model.toml": chk.SKILLS / "transformer-workload-analysis" / "templates" / "model.toml",
    "arch.toml": chk.SKILLS / "design-space-exploration" / "templates" / "arch.toml",
    "kpis.toml": chk.SKILLS / "design-space-exploration" / "templates" / "kpis.toml",
}
MARKDOWN = {
    "op": chk.SKILLS / "transformer-workload-analysis" / "templates" / "workload-analysis.md",
    "design_point": chk.SKILLS / "design-space-exploration" / "templates" / "design-space.md",
    "roofline": chk.SKILLS / "roofline-analysis" / "templates" / "roofline.md",
    "kpi": chk.SKILLS / "design-space-exploration" / "templates" / "performance-model.md",
}
#: The command whose output holds each table.
COMMAND = {"op": "workload", "design_point": "sweep", "roofline": "sweep", "kpi": "kpi"}


@pytest.fixture(scope="module")
def engine_output(tmp_path_factory) -> dict[str, str]:
    """Run workload, sweep and kpi on the TOML templates; return each command's output."""
    project = tmp_path_factory.mktemp("s4-templates")
    (project / "perf").mkdir()
    for name, source in TOML.items():
        shutil.copyfile(source, project / "perf" / name)
    outputs = {}
    for command in ("workload", "sweep", "kpi"):
        done = subprocess.run(
            [sys.executable, str(LAUNCHER), command, "--project-dir", str(project)]
            + ["--no-record", "--format", "md"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert done.returncode == 0, f"npu-perf {command}: {done.stdout}{done.stderr}"
        outputs[command] = done.stdout
    assert not (project / "perf" / "runs").exists(), "--no-record wrote a run"
    return outputs


def _same(expected: str, found: str) -> bool:
    """Compare two cells: numbers within 1 %, anything else exactly."""
    try:
        a, b = float(expected.replace(",", "")), float(found.replace(",", ""))
    except ValueError:
        return expected == found
    return abs(a - b) <= 0.01 * max(abs(a), abs(b), 1e-12)


@pytest.mark.parametrize("kind", sorted(MARKDOWN))
def test_template_rows_equal_the_engine_rows(engine_output, kind):
    template = chk.rows(chk.fill(MARKDOWN[kind].read_text(encoding="utf-8")), kind)
    engine = chk.rows(chk.fill(engine_output[COMMAND[kind]]), kind)
    assert len(template) == len(engine), (len(template), len(engine))
    for want, got in zip(template, engine, strict=True):
        cells = list(zip(want[:-1], got[:-1], strict=True))  # the Run column differs
        assert all(_same(a, b) for a, b in cells), (want, got)
