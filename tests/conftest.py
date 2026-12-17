"""Shared pytest fixtures: plugin root and copies of the Phase 1 fixture projects."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import pytest

# The suite imports and runs code from the plugin tree (the golden-model
# template, skill scripts), in-process and in subprocesses. Byte code written
# there would sit in skills/python-golden-model/templates/model/, which
# projects copy into model/ (frozen at G3), and in skills/*/scripts/. Neither
# this process nor any subprocess that inherits the environment writes it.
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = PLUGIN_ROOT / "tests" / "fixtures"


@pytest.fixture
def plugin_root() -> Path:
    """Return the plugin (repository) root."""
    return PLUGIN_ROOT


@pytest.fixture
def good_project(tmp_path: Path) -> Path:
    """Return a writable copy of the complete, valid Phase 1 fixture project."""
    target = tmp_path / "good"
    shutil.copytree(FIXTURES / "phase1_good", target)
    return target


@pytest.fixture
def bad_project(tmp_path: Path) -> Path:
    """Return a writable copy of the Phase 1 fixture project full of defects."""
    target = tmp_path / "bad"
    shutil.copytree(FIXTURES / "phase1_bad", target)
    return target


@pytest.fixture
def good_project_v2(tmp_path: Path) -> Path:
    """Return a writable copy of the valid Phase 1 fixture in layout 2 (G0-G2 passed)."""
    target = tmp_path / "good_v2"
    shutil.copytree(FIXTURES / "phase1_good_v2", target)
    return target


@pytest.fixture
def bad_project_v2(tmp_path: Path) -> Path:
    """Return a writable copy of the defective Phase 1 fixture in layout 2."""
    target = tmp_path / "bad_v2"
    shutil.copytree(FIXTURES / "phase1_bad_v2", target)
    return target


class RunResult:
    """Outcome of an in-process CLI run."""

    def __init__(self, code: int, out: str, err: str) -> None:
        self.code = code
        self.out = out
        self.err = err

    def json(self):
        """Parse stdout as JSON."""
        import json

        return json.loads(self.out)


@pytest.fixture
def run_cli(plugin_root):
    """Run a CLI ``main`` in-process with captured streams and a fixed clock."""
    import io

    from npu_harness.cli_common import Io

    def run(main, argv, *, stdin: str = "", env: dict | None = None, cwd: str = "/nonexistent"):
        out, err = io.StringIO(), io.StringIO()
        bundle = Io(
            io.StringIO(stdin),
            out,
            err,
            env or {},
            cwd,
            lambda: "2026-12-14T10:00:00Z",
            plugin_root,
        )
        code = main(list(argv), bundle)
        return RunResult(code, out.getvalue(), err.getvalue())

    return run
