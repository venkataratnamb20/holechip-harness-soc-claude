"""Conformance tests for the test-vector-generation skill (phase2-contract §5.5)."""

from __future__ import annotations

import importlib.util
import sys
import tomllib
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s4_numerics_checks.py")
REPO = Path(__file__).resolve().parents[2]
MODEL = REPO / "skills" / "python-golden-model" / "templates" / "model"
if str(MODEL) not in sys.path:
    sys.path.insert(0, str(MODEL))


def _load(name: str, path: Path):
    """Load a module from a file once."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load("npu_s4_numerics_checks", HELPER)
GENERATE = (
    "PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors"
)
SPEC = chk.SkillSpec(
    name="test-vector-generation",
    outputs=("model/vectors/<name>.jsonl", "model/vectors/manifest.toml"),
    commands=(
        GENERATE,
        "npu-perf golden",
        "npu-trace validate docs/architecture-and-plan/architecture/numerics.md",
        "npu-gate check G3",
    ),
    paths=("model/vectors/manifest.toml",),
)
EXAMPLE = SPEC.folder / "templates" / "manifest-example.toml"
KEYS = {"op", "function", "file", "sha256", "count", "max_error", "bound", "metric"}


@pytest.mark.parametrize("check", chk.SKILL_CHECKS, ids=chk.check_id)
def test_skill(check):
    check(SPEC)


def test_manifest_example_has_the_contract_keys():
    data = tomllib.loads(EXAMPLE.read_text(encoding="utf-8"))
    (row,) = data["vector"]
    assert set(row) == KEYS | {"sum_error", "sum_tolerance"}
    assert row["max_error"] <= row["bound"]
    assert row["sum_error"] <= row["sum_tolerance"]
    assert row["file"].startswith("model/vectors/")
    assert "EXAMPLE" in EXAMPLE.read_text(encoding="utf-8")


def test_skill_matches_the_generator():
    vectors = pytest.importorskip("npu_golden.vectors")
    text = SPEC.skill_text
    assert f"{vectors.DEFAULT_COUNT} vectors per function" in text
    assert f"seed {vectors.DEFAULT_SEED}" in text
    assert "Case(name, op, function, metric, bound, build)" in text
    for field in ("name", "op", "function", "metric", "bound", "build"):
        assert field in vectors.Case.__dataclass_fields__
    assert '`Random("2026:softmax_i8")`' in text


def test_skill_defines_its_assumption_tag():
    text = SPEC.skill_text
    assert "[A1]" in text
    assert "## Assumptions" in text and "- [A1]" in text
