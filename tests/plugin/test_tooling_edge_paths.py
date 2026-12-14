"""Edge-path tests for the eval scorer and the plugin self-check.

These cover branches the main test modules do not reach: the scorer's
import-path guard, a missing ground-truth file, a frontmatter block list
followed by a blank line, and the ``claude plugin validate`` branch of the
health check's ``main``.
"""

from __future__ import annotations

import importlib.util
import io
import sys
from pathlib import Path

import pytest

from evals import score_phase1 as sp
from scripts import plugin_health as ph

ROOT = Path(__file__).resolve().parents[2]


def test_scorer_adds_lib_to_sys_path_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Loading the scorer without ``lib`` on ``sys.path`` puts it there."""
    lib = str(ROOT / "lib")
    monkeypatch.setattr(sys, "path", [p for p in sys.path if p != lib])
    spec = importlib.util.spec_from_file_location("score_reload", ROOT / "evals/score_phase1.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Dataclasses look their module up in sys.modules while the class is built.
    monkeypatch.setitem(sys.modules, "score_reload", module)
    spec.loader.exec_module(module)
    assert lib in sys.path
    assert callable(module.score_run)


def test_scorer_main_reports_missing_ground_truth(tmp_path: Path) -> None:
    """A SoC folder without ground_truth.toml exits 2 with a clear message."""
    run_dir = tmp_path / "run"
    soc_dir = tmp_path / "soc"
    run_dir.mkdir()
    soc_dir.mkdir()
    err = io.StringIO()
    code = sp.main([str(run_dir), str(soc_dir)], stdout=io.StringIO(), stderr=err)
    assert code == 2
    assert "ground_truth.toml" in err.getvalue()


def test_frontmatter_block_list_followed_by_blank_line() -> None:
    """Trailing blank lines after a block list are dropped, not kept as items."""
    text = "---\nname: demo\nskills:\n  - one\n  - two\n\ndescription: Use when x.\n---\nbody\n"
    meta, body, error = ph.parse_frontmatter(text)
    assert error is None
    assert meta["skills"] == ["one", "two"]
    assert meta["description"] == "Use when x."
    assert body.strip() == "body"


def test_health_main_includes_claude_validate_result(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without --no-claude, main adds the validator's finding to the report."""
    finding = ph.Finding("info", "claude plugin validate", "passed: stub")
    monkeypatch.setattr(ph, "claude_validate", lambda root, which, run: finding)
    out = io.StringIO()
    code = ph.main([str(ROOT)], stdout=out)
    assert "claude plugin validate" in out.getvalue()
    assert code in (0, 1)


def test_health_main_skips_absent_claude(monkeypatch: pytest.MonkeyPatch) -> None:
    """When the validator returns None (no claude binary), nothing is added."""
    monkeypatch.setattr(ph, "claude_validate", lambda root, which, run: None)
    out = io.StringIO()
    ph.main([str(ROOT)], stdout=out)
    assert "claude plugin validate" not in out.getvalue()
