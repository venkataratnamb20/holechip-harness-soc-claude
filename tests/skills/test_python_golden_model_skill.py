"""Conformance tests for the python-golden-model skill and the ml-numerics-engineer agent.

Besides the shared checks, these pin that the golden-model template cites
exactly one run (the G3 check ``golden_model_verified`` reads it), that the
procedure copies the package template and records the golden run, and that
the agent preloads the four numerics skills.
"""

from __future__ import annotations

import importlib.util
import re
import sys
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
DOC = "docs/architecture-and-plan/architecture/golden-model.md"
SPEC = chk.SkillSpec(
    name="python-golden-model",
    outputs=(
        "model/npu_golden/*.py",
        "model/tests/test_*.py",
        "model/vectors/manifest.toml",
        "perf/runs/RUN-<10 hex>.json",
        DOC,
    ),
    commands=(
        "npu-perf golden",
        "npu-perf check",
        "npu-trace validate docs/architecture-and-plan/architecture/golden-model.md",
        "npu-gate check G3",
    ),
    paths=("model/**/*.py", DOC),
)
TEMPLATE = chk.TemplateSpec("python-golden-model", "golden-model.md", DOC, header=None)
_RUN = re.compile(r"\bRUN-[0-9a-f]{10}\b")


@pytest.mark.parametrize("check", chk.SKILL_CHECKS, ids=chk.check_id)
def test_skill(check):
    check(SPEC)


@pytest.mark.parametrize("check", chk.TEMPLATE_CHECKS, ids=chk.check_id)
def test_template(check):
    check(TEMPLATE)


def test_template_cites_one_golden_run_in_section_5():
    section = "\n".join(chk.s3.section(TEMPLATE.text, "5. Golden run"))
    assert len(set(_RUN.findall(section))) == 1
    assert len(set(_RUN.findall(chk.s3.fill(TEMPLATE.text)))) == 1
    assert "EXAMPLE: RUN-" in section


def test_template_lists_every_golden_function():
    vectors = pytest.importorskip("npu_golden.vectors")
    for case in vectors.CASES:
        assert f"`{case.function}`" in TEMPLATE.text, case.function


def test_procedure_copies_the_package_and_records_the_run():
    text = SPEC.skill_text
    assert "${CLAUDE_SKILL_DIR}/templates/model/" in text
    assert "${CLAUDE_SKILL_DIR}/templates/golden-model.md" in text
    assert "never" in text and "working directory" in text
    assert "mcp__plugin_npu_perfmodel__golden" in text
    assert "unittest.TestCase" in text and "Hypothesis" in text
    assert "golden_model_verified" in text and "numerics_valid" in text


def test_version_4_note_says_how_to_fix_a_write_test_that_rejects_reduction():
    """Round 2 defect R2-1: copies made before the fix reject their own ``reduction`` key."""
    notes = SPEC.skill_text.split("## Template versions", 1)[1]
    four = next(line for line in notes.splitlines() if line.startswith("- **4**"))
    assert "WriteTest" in four and "rejects `reduction`" in four
    assert "copy the fixed test" in four and "REDUCTION_KEYS" in four
    assert "template version stays 4" in four


def test_every_copy_instruction_leaves_caches_behind():
    """Round 2 defect R2-5: the first copy and the migration copies exclude cache folders."""
    text = SPEC.skill_text
    assert "shutil.ignore_patterns('__pycache__', '*.pyc', '.pytest_cache', '.hypothesis'" in text
    notes = text.split("## Template versions", 1)[1]
    intro = next(line for line in notes.splitlines() if line.strip())
    assert "copy single `.py` files" in intro and "step-2 command" in intro
    assert "never `cp -r`" in intro and "`__pycache__`" in intro


def test_agent_preloads_the_numerics_skills():
    text = (REPO / "agents" / "ml-numerics-engineer.md").read_text(encoding="utf-8")
    data = chk.s3.frontmatter(text)
    assert data["name"] == "ml-numerics-engineer"
    assert data["model"] == "opus"
    skills = data["skills"]
    assert skills == [
        "numerics-quantization",
        "nonlinear-ops-engine",
        "python-golden-model",
        "test-vector-generation",
    ]
    for skill in skills:
        assert (REPO / "skills" / skill / "SKILL.md").is_file(), skill
    assert str(data["description"]).startswith("S4 numerics owner")
    for needle in ("npu-perf golden", "npu-gate record", chk.NUMERICS_HEADER.replace("|", "\\|")):
        assert needle in text, needle
    for path in (
        "docs/architecture-and-plan/architecture/numerics.md",
        "docs/architecture-and-plan/architecture/golden-model.md",
        "model/vectors/manifest.toml",
    ):
        assert path in text, path
