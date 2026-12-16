"""Conformance tests for the nonlinear-ops-engine skill and its methods reference."""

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
SPEC = chk.SkillSpec(
    name="nonlinear-ops-engine",
    outputs=("docs/architecture-and-plan/architecture/numerics.md",),
    commands=(
        "PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors"
        " --out model/vectors",
        "npu-perf golden",
        "npu-trace validate docs/architecture-and-plan/architecture/numerics.md",
        "npu-gate check G3",
    ),
)
METHODS = SPEC.folder / "references" / "methods.md"
#: Reference section title -> golden functions whose bound it quotes.
SECTIONS = {
    "2. Softmax": ("npu_golden.softmax.softmax_i8",),
    "3. RMSNorm and LayerNorm": ("npu_golden.norm.rmsnorm_i8", "npu_golden.norm.layernorm_i8"),
    "4. GELU and SiLU": ("npu_golden.activation.gelu_i8", "npu_golden.activation.silu_i8"),
    "5. Rotary position embedding (RoPE)": ("npu_golden.rope.rope_i8",),
    "6. Requantisation": ("npu_golden.quant.requantize",),
}


@pytest.mark.parametrize("check", chk.SKILL_CHECKS, ids=chk.check_id)
def test_skill(check):
    check(SPEC)


def test_skill_names_the_numerics_header():
    assert chk.NUMERICS_HEADER in SPEC.skill_text


def test_reference_sections_quote_the_golden_bounds():
    vectors = pytest.importorskip("npu_golden.vectors")
    bounds = {case.function: case.bound for case in vectors.CASES}
    text = METHODS.read_text(encoding="utf-8")
    for title, functions in SECTIONS.items():
        body = "\n".join(chk.s3.section(text, title))
        assert body, title
        match = re.search(r"bound (\d+(?:\.\d+)?)\.", body)
        assert match, title
        for function in functions:
            assert float(match.group(1)) == bounds[function], (title, function)
            assert f"`{function.rsplit('.', 1)[1]}`" in body, (title, function)


def test_reference_tags_are_defined():
    text = METHODS.read_text(encoding="utf-8")
    assert chk.s3.tags_used(text) == chk.s3.tags_defined(text)
    assert "arxiv.org/abs/2101.01321" in text and "arxiv.org/abs/1712.05877" in text
