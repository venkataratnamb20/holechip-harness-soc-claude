"""Tests for the golden run's coverage report (contract §5.1, §5.5; backlog items 1 and 2).

``npu-perf golden`` records each function's ``max_dim`` and warns when a
probability output has no row-sum check, when vectors stop short of the
production sizes of ``perf/model.toml``, and when the project's copy of the
golden-model template is older than the plugin's.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from npu_harness import goldenrun as gr
from tests.unit.test_goldenrun import env, make_model

REPO = Path(__file__).resolve().parents[2]
TEMPLATE_INIT = REPO / "skills/python-golden-model/templates/model/npu_golden/__init__.py"

MODEL_TOML = """
[[workload]]
id = "WL-01"
kind = "decoder"
source = "[A1]"
layers = 1
hidden = 64
heads = 2
ffn = 128
seq_in = 40
seq_out = 8
"""


def unittest_ok(argv, environment, cwd, timeout):
    """A test runner that reports one passing unittest."""
    return 0, "Ran 1 test in 0.001s\n\nOK\n"


def add_vectors(root: Path, entries: list[tuple[str, str, list[dict], str]]) -> None:
    """Replace the manifest with the given (op, function, records, extra TOML) entries."""
    blocks = []
    for index, (op, function, records, extra) in enumerate(entries):
        rel = f"model/vectors/v{index}.jsonl"
        text = "".join(json.dumps(r) + "\n" for r in records)
        (root / rel).write_text(text, encoding="utf-8")
        digest = hashlib.sha256(text.encode()).hexdigest()
        blocks.append(
            f'[[vector]]\nop = "{op}"\nfunction = "{function}"\nfile = "{rel}"\n'
            f'sha256 = "{digest}"\ncount = {len(records)}\nmax_error = 0.0\nbound = 0.0\n'
            f'metric = "abs"\n{extra}'
        )
    (root / "model/vectors/manifest.toml").write_text("\n".join(blocks), encoding="utf-8")


def mark(root: Path, version: int) -> None:
    """Mark the project's golden package with a template version."""
    init = root / "model/npu_golden/__init__.py"
    init.write_text(f'"""Golden."""\n\n__template_version__ = {version}\n', encoding="utf-8")


def golden(root: Path, **kwargs) -> gr.GoldenResult:
    return gr.run_golden(root, "model", 60, env(), unittest_ok, False, **kwargs)


SOFTMAX = [{"in": {"logits": [0] * 32, "frac_bits": 2}, "out": [8] * 32}]
LONG_SOFTMAX = [{"in": {"logits": [0] * 48, "frac_bits": 2}, "out": [1] * 48}]
GEMM = [{"in": {"a": [[1] * 16], "b": [[1]] * 16}, "out": [[16]]}]
SUMS = "sum_error = 0.0\nsum_tolerance = 0.1\n"


# --------------------------------------------------------------------------
# max_dim
# --------------------------------------------------------------------------


def test_each_function_records_its_largest_vector_dimension(tmp_path):
    make_model(tmp_path)
    add_vectors(
        tmp_path,
        [
            ("softmax", "npu_golden.softmax.softmax_i8", SOFTMAX + LONG_SOFTMAX, SUMS),
            ("GEMM", "npu_golden.gemm.gemm_i8", GEMM, ""),
        ],
    )
    result = golden(tmp_path, workloads=None)
    assert result.ok, result.problems
    assert [f["max_dim"] for f in result.functions] == [48, 16]


def test_a_vector_line_without_an_input_is_a_problem(tmp_path):
    make_model(tmp_path)
    add_vectors(tmp_path, [("GEMM", "npu_golden.gemm.gemm_i8", [*GEMM, {"out": 1}], "")])
    rel = tmp_path / "model/vectors/v0.jsonl"
    rel.write_text(rel.read_text() + "\nnot json\n", encoding="utf-8")
    add_vectors_hash = hashlib.sha256(rel.read_bytes()).hexdigest()
    manifest = tmp_path / "model/vectors/manifest.toml"
    text = re.sub(r'sha256 = "[0-9a-f]+"', f'sha256 = "{add_vectors_hash}"', manifest.read_text())
    manifest.write_text(text, encoding="utf-8")
    result = golden(tmp_path, workloads=None)
    assert not result.ok
    assert result.problems == (
        "model/vectors/v0.jsonl line 2 is not a JSON object with an 'in' value",
        "model/vectors/v0.jsonl line 4 is not a JSON object with an 'in' value",
    )
    assert result.functions[0]["max_dim"] == 16


def test_a_changed_or_missing_vector_file_has_no_dimension(tmp_path):
    make_model(tmp_path)
    add_vectors(tmp_path, [("GEMM", "npu_golden.gemm.gemm_i8", GEMM, "")])
    (tmp_path / "model/vectors/v0.jsonl").write_text("changed\n", encoding="utf-8")
    result = golden(tmp_path, workloads=None)
    assert result.problems == ("model/vectors/v0.jsonl does not match its manifest sha256",)
    assert result.functions[0]["max_dim"] == 0


# --------------------------------------------------------------------------
# Template version
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "version"),
    [
        ("__template_version__ = 3\n", 3),
        ('"""Doc."""\n__version__ = "1.1.0"\n__template_version__: int = 12  # marker\n', 12),
        ('__version__ = "1.1.0"\n', None),
        ("x = 1\n__template_version__ = 'three'\n", None),
    ],
)
def test_parse_template_version(text, version):
    assert gr.parse_template_version(text) == version


def test_template_version_reads_the_project_packages(tmp_path):
    make_model(tmp_path)
    root = tmp_path / "model"
    assert gr.template_version(root) is None
    (root / "aaa").mkdir()
    (root / "aaa" / "__init__.py").write_bytes(b"\xff\xfe")
    mark(tmp_path, 2)
    assert gr.template_version(root) == 2


def test_the_plugin_template_version_matches_the_template():
    assert gr.parse_template_version(TEMPLATE_INIT.read_text(encoding="utf-8")) == (
        gr.TEMPLATE_VERSION
    )


# --------------------------------------------------------------------------
# Warnings
# --------------------------------------------------------------------------


def test_coverage_warnings_name_every_gap():
    functions = (
        {"op": "softmax", "function": "npu_golden.softmax.softmax_i8", "max_dim": 32},
        {"op": "GEMM", "function": "npu_golden.gemm.gemm_i8", "max_dim": 16},
    )
    dims = {"softmax": 48, "gemm": 128, "norm": 64, "rope": 32}
    assert gr.coverage_warnings(functions, dims, None, "model") == (
        f"model/ has no __template_version__: it predates golden-model template version "
        f"{gr.TEMPLATE_VERSION}; follow the python-golden-model skill's migration notes "
        "(Template versions) and re-run npu-perf golden",
        "npu_golden.softmax.softmax_i8 (softmax): a probability output without sum_error and "
        "sum_tolerance in the manifest; add a row-sum check (template version 2)",
        "softmax: no golden vector reaches the production row length (the longest context) 48 "
        "that perf/model.toml implies (longest: 32; npu_golden.softmax.softmax_i8)",
        "gemm: no golden vector reaches the production reduction length K 128 that "
        "perf/model.toml implies (longest: 16; npu_golden.gemm.gemm_i8)",
    )


def test_an_older_or_current_template_version():
    older = gr.coverage_warnings((), {}, 1, "golden")
    assert older == (
        f"golden/ is golden-model template version 1, the plugin's is {gr.TEMPLATE_VERSION}: "
        "follow the python-golden-model skill's migration notes (Template versions) and re-run "
        "npu-perf golden",
    )
    assert gr.coverage_warnings((), {}, gr.TEMPLATE_VERSION, "model") == ()
    assert gr.coverage_warnings((), {}, gr.TEMPLATE_VERSION + 1, "model") == ()


def test_a_golden_run_warns_against_the_workloads(tmp_path):
    make_model(tmp_path)
    mark(tmp_path, gr.TEMPLATE_VERSION)
    add_vectors(
        tmp_path,
        [
            ("softmax", "npu_golden.softmax.softmax_i8", SOFTMAX, ""),
            ("softmax (long rows)", "npu_golden.softmax.softmax_i8_u16", LONG_SOFTMAX, SUMS),
            ("GEMM", "npu_golden.gemm.gemm_i8", GEMM, ""),
        ],
    )
    (tmp_path / "perf").mkdir()
    (tmp_path / "perf/model.toml").write_text(MODEL_TOML, encoding="utf-8")
    result = golden(tmp_path)
    assert result.ok and result.template_version == gr.TEMPLATE_VERSION
    assert result.warnings == (
        "npu_golden.softmax.softmax_i8 (softmax): a probability output without sum_error and "
        "sum_tolerance in the manifest; add a row-sum check (template version 2)",
        "gemm: no golden vector reaches the production reduction length K 128 that "
        "perf/model.toml implies (longest: 16; npu_golden.gemm.gemm_i8)",
    )
    assert "perf/model.toml" in result.inputs
    results = gr.results(result)
    assert results["warnings"] == list(result.warnings)
    assert results["template_version"] == gr.TEMPLATE_VERSION


def test_missing_or_invalid_workloads_are_warnings(tmp_path):
    make_model(tmp_path)
    mark(tmp_path, gr.TEMPLATE_VERSION)
    result = golden(tmp_path)
    assert result.ok
    assert result.warnings == (
        "perf/model.toml is missing: golden vector sizes were not checked against production sizes",
    )
    assert "perf/model.toml" not in result.inputs
    (tmp_path / "perf").mkdir()
    (tmp_path / "perf/model.toml").write_text("[[workload]]\nid = 3\n", encoding="utf-8")
    result = golden(tmp_path)
    assert result.ok and "perf/model.toml" in result.inputs
    (warning,) = result.warnings
    assert warning.startswith("perf/model.toml is invalid (")
    assert warning.endswith("): golden vector sizes were not checked against production sizes")
    (tmp_path / "perf/model.toml").write_text("x = [", encoding="utf-8")
    (warning,) = golden(tmp_path).warnings
    assert warning.startswith("perf/model.toml is invalid (")


# --------------------------------------------------------------------------
# Convolutions: a stated reduction (Cin x kh x kw)
# --------------------------------------------------------------------------

#: One conv vector: x is [Cin=8][4][4], w is [Cout=2][Cin=8][kh=3][kw=3], a reduction of 72.
CONV = [{"in": {"x": [[[1] * 4] * 4] * 8, "w": [[[[1] * 3] * 3] * 8] * 2, "stride": 1}, "out": 0}]
CONV_MODEL = """
[[workload]]
id = "WL-03"
kind = "ops"
source = "[A1]"
[[workload.op]]
name = "lane head"
gop = 1.0
mb = 33.0
dims = { conv = 4608, gemm = 2048 }
"""


def test_the_manifest_may_state_a_reduction():
    entry = {
        "op": "conv2d",
        "function": "npu_golden.conv.conv2d_i8",
        "file": "model/vectors/conv2d_i8.jsonl",
        "sha256": "a" * 64,
        "count": 1,
        "max_error": 0.0,
        "bound": 0.0,
        "metric": "abs",
    }
    (vector,) = gr.parse_manifest({"vector": [{**entry, "reduction": 72}]})
    assert vector.reduction == 72
    assert gr.parse_manifest({"vector": [entry]})[0].reduction is None
    for bad in (0, 1.5, True):
        with pytest.raises(gr.GoldenError) as caught:
            gr.parse_manifest({"vector": [{**entry, "reduction": bad}]})
        assert caught.value.problems == ("vector[0].reduction must be an integer >= 1",)


def test_vector_sizes_measure_dimension_and_elements():
    text = "".join(json.dumps(r) + "\n" for r in CONV) + "\n[]\n"
    assert gr.vector_sizes(text, "v.jsonl") == (
        8,
        144,
        ("v.jsonl line 3 is not a JSON object with an 'in' value",),
    )
    assert gr.vector_dims(text, "v.jsonl")[0] == 8


def test_a_stated_reduction_is_recorded_and_bounded_by_the_vectors(tmp_path):
    make_model(tmp_path)
    add_vectors(tmp_path, [("conv2d", "npu_golden.conv.conv2d_i8", CONV, "reduction = 72\n")])
    result = golden(tmp_path, workloads=None)
    assert result.ok, result.problems
    (function,) = result.functions
    assert (function["max_dim"], function["reduction"]) == (8, 72)
    add_vectors(tmp_path, [("conv2d", "npu_golden.conv.conv2d_i8", CONV, "reduction = 4608\n")])
    result = golden(tmp_path, workloads=None)
    assert not result.ok
    assert result.problems == (
        "npu_golden.conv.conv2d_i8: reduction 4608 exceeds the 144 values of its largest "
        "vector input",
    )
    add_vectors(tmp_path, [("conv2d", "npu_golden.conv.conv2d_i8", CONV, "")])
    assert "reduction" not in golden(tmp_path, workloads=None).functions[0]


def test_convolutions_and_gemms_are_checked_against_stated_dimensions(tmp_path):
    make_model(tmp_path)
    mark(tmp_path, gr.TEMPLATE_VERSION)
    add_vectors(
        tmp_path,
        [
            ("conv2d", "npu_golden.conv.conv2d_i8", CONV, "reduction = 72\n"),
            ("GEMM", "npu_golden.gemm.gemm_i8", GEMM, ""),
        ],
    )
    (tmp_path / "perf").mkdir()
    (tmp_path / "perf/model.toml").write_text(CONV_MODEL, encoding="utf-8")
    assert golden(tmp_path).warnings == (
        "conv: no golden vector reaches the production reduction length (Cin x kh x kw) 4608 "
        "that perf/model.toml implies (longest: 72; npu_golden.conv.conv2d_i8)",
        "gemm: no golden vector reaches the production reduction length K 2048 that "
        "perf/model.toml implies (longest: 16; npu_golden.gemm.gemm_i8)",
    )
