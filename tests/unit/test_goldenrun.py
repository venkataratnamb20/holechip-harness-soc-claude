"""Tests for golden-model runs (Phase 2 contract §5.5)."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest

from npu_harness import goldenrun as gr

GOOD_TEST = """
import unittest

from npu_golden.ops import double


class DoubleTest(unittest.TestCase):
    def test_double(self):
        self.assertEqual(double(3), 6)
"""

BAD_TEST = GOOD_TEST.replace("6)", "7)")


def make_model(root: Path, test: str = GOOD_TEST, max_error: float = 0.0) -> Path:
    """Write a tiny golden model with one test, one vector file and its manifest."""
    model = root / "model"
    (model / "npu_golden").mkdir(parents=True)
    (model / "npu_golden" / "__init__.py").write_text("", encoding="utf-8")
    (model / "npu_golden" / "ops.py").write_text("def double(x):\n    return 2 * x\n")
    (model / "tests").mkdir()
    (model / "tests" / "test_ops.py").write_text(test, encoding="utf-8")
    vectors = model / "vectors"
    vectors.mkdir()
    data = json.dumps({"in": 3, "out": 6}) + "\n"
    (vectors / "double.jsonl").write_text(data, encoding="utf-8")
    digest = hashlib.sha256(data.encode()).hexdigest()
    (vectors / "manifest.toml").write_text(
        "[[vector]]\n"
        'op = "double"\n'
        'function = "npu_golden.ops.double"\n'
        'file = "model/vectors/double.jsonl"\n'
        f'sha256 = "{digest}"\n'
        "count = 1\n"
        f"max_error = {max_error}\n"
        "bound = 0.5\n"
        'metric = "abs"\n',
        encoding="utf-8",
    )
    return model


def env() -> dict[str, str]:
    return {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}


# --------------------------------------------------------------------------
# Manifest
# --------------------------------------------------------------------------

VECTOR = {
    "op": "softmax",
    "function": "npu_golden.softmax.softmax_i8",
    "file": "model/vectors/softmax_i8.jsonl",
    "sha256": "a" * 64,
    "count": 256,
    "max_error": 0.0035,
    "bound": 0.004,
    "metric": "abs",
}


def test_parse_manifest():
    (vector,) = gr.parse_manifest({"vector": [VECTOR]})
    assert vector == gr.Vector(
        "softmax",
        "npu_golden.softmax.softmax_i8",
        "model/vectors/softmax_i8.jsonl",
        "a" * 64,
        256,
        0.0035,
        0.004,
        "abs",
    )


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            {"function": "softmax"},
            "vector[0].function must be a dotted name such as pkg.module.func",
        ),
        ({"file": "/abs/x.jsonl"}, "vector[0].file must be a project-relative path"),
        ({"file": "model/../x.jsonl"}, "vector[0].file must be a project-relative path"),
        ({"sha256": "xyz"}, "vector[0].sha256 must be a SHA-256 (64 lower-case hex digits)"),
        ({"count": 0}, "vector[0].count must be an integer >= 1"),
        ({"metric": "mse"}, "vector[0].metric must be one of: abs, rel, lsb, ulp"),
        ({"bound": -1}, "vector[0].bound must be a number >= 0"),
        ({"extra": 1}, "vector[0].extra is not a known key"),
    ],
)
def test_manifest_problems(change, message):
    with pytest.raises(gr.GoldenError) as caught:
        gr.parse_manifest({"vector": [{**VECTOR, **change}]})
    assert message in caught.value.problems


def test_manifest_row_sum_keys_are_optional_and_go_together():
    (vector,) = gr.parse_manifest(
        {"vector": [{**VECTOR, "sum_error": 0.01, "sum_tolerance": 0.03}]}
    )
    assert (vector.sum_error, vector.sum_tolerance) == (0.01, 0.03)
    (plain,) = gr.parse_manifest({"vector": [VECTOR]})
    assert (plain.sum_error, plain.sum_tolerance) == (None, None)
    with pytest.raises(gr.GoldenError) as caught:
        gr.parse_manifest({"vector": [{**VECTOR, "sum_error": 0.01}]})
    assert caught.value.problems == ("vector[0].sum_error and sum_tolerance go together",)
    with pytest.raises(gr.GoldenError) as caught:
        gr.parse_manifest({"vector": [{**VECTOR, "sum_tolerance": -1}]})
    assert "vector[0].sum_tolerance must be a number >= 0" in caught.value.problems


def test_manifest_needs_vectors():
    with pytest.raises(gr.GoldenError) as caught:
        gr.parse_manifest({"vectors": []})
    assert caught.value.problems == (
        "vectors is not a known key",
        "vector must be a non-empty array of tables",
    )
    assert str(caught.value) == "; ".join(caught.value.problems)
    with pytest.raises(gr.GoldenError) as caught:
        gr.parse_manifest({"vector": ["x", VECTOR]})
    assert caught.value.problems == ("vector[0] must be a table",)


# --------------------------------------------------------------------------
# Test summaries
# --------------------------------------------------------------------------


def test_parse_junit_sums_every_suite():
    text = (
        '<testsuites><testsuite tests="5" failures="1" errors="0" skipped="1"/>'
        '<testsuite tests="2" failures="0" errors="1" skipped="0"/></testsuites>'
    )
    summary = gr.parse_junit(text)
    assert summary == gr.TestSummary("pytest", 4, 1, 1, 1, "")
    assert not summary.ok
    assert gr.parse_junit('<testsuite tests="2" failures="0" errors="0"/>').ok


def test_parse_junit_reports_an_unreadable_report():
    summary = gr.parse_junit("<testsuite")
    assert (summary.errors, summary.ok) == (1, False)
    assert summary.detail.startswith("junit report unreadable:")


@pytest.mark.parametrize(
    ("output", "expected"),
    [
        ("....\nRan 4 tests in 0.01s\n\nOK\n", (4, 0, 0, 0)),
        ("Ran 5 tests in 0.1s\n\nOK (skipped=2)\n", (3, 0, 0, 2)),
        ("Ran 6 tests in 0.1s\n\nFAILED (failures=1, errors=2, skipped=1)\n", (2, 1, 2, 1)),
        ("Ran 1 test in 0.1s\n\nOK\n", (1, 0, 0, 0)),
    ],
)
def test_parse_unittest(output, expected):
    summary = gr.parse_unittest(output)
    assert (summary.passed, summary.failed, summary.errors, summary.skipped) == expected
    assert summary.runner == "unittest"


def test_parse_unittest_without_a_summary_is_an_error():
    summary = gr.parse_unittest("ImportError: no module named npu_golden\n")
    assert (summary.passed, summary.errors, summary.ok) == (0, 1, False)
    assert "no unittest summary" in summary.detail


def test_summary_as_dict():
    assert gr.TestSummary("pytest", 2, 0, 0, 1, "").to_dict() == {
        "runner": "pytest",
        "passed": 2,
        "failed": 0,
        "errors": 0,
        "skipped": 1,
        "detail": "",
    }


# --------------------------------------------------------------------------
# Commands and environment
# --------------------------------------------------------------------------


def test_commands_for_pytest_and_unittest(tmp_path):
    model = tmp_path / "model"
    junit = tmp_path / "j.xml"
    assert gr.build_command("py", model, junit) == [
        "py",
        "-m",
        "pytest",
        "-q",
        "-p",
        "no:cacheprovider",
        "--junitxml",
        str(junit),
        str(model / "tests"),
    ]
    unittest = ["py", "-m", "unittest", "discover", "-s", str(model / "tests")]
    assert gr.build_command("py", model, None) == unittest
    assert gr.build_command("py", model, None, package=True) == [*unittest, "-t", str(model)]


def test_environment_puts_the_model_first_and_writes_no_bytecode(tmp_path):
    got = gr.build_env({"PYTHONPATH": "/x", "HOME": "/h"}, tmp_path)
    assert got["PYTHONPATH"] == f"{tmp_path}{os.pathsep}/x"
    assert (got["PYTHONDONTWRITEBYTECODE"], got["HOME"]) == ("1", "/h")
    assert gr.build_env({}, tmp_path)["PYTHONPATH"] == str(tmp_path)


def test_model_files_skip_caches(tmp_path):
    model = make_model(tmp_path)
    for cache in ("__pycache__", ".pytest_cache", ".hypothesis", ".ruff_cache"):
        (model / cache).mkdir()
        (model / cache / "junk.py").write_text("", encoding="utf-8")
    assert [p.relative_to(tmp_path).as_posix() for p in gr.model_files(model)] == [
        "model/npu_golden/__init__.py",
        "model/npu_golden/ops.py",
        "model/tests/test_ops.py",
    ]


# --------------------------------------------------------------------------
# Running the golden model
# --------------------------------------------------------------------------


@pytest.mark.parametrize(("has_pytest", "package"), [(True, False), (False, False), (False, True)])
def test_a_passing_model_is_ok_and_leaves_no_caches(tmp_path, has_pytest, package):
    model = make_model(tmp_path)
    if package:
        (model / "tests" / "__init__.py").write_text("", encoding="utf-8")
    result = gr.run_golden(tmp_path, "model", 120, env(), has_pytest=has_pytest)
    assert result.ok, result
    assert result.tests.runner == ("pytest" if has_pytest else "unittest")
    assert result.tests.passed == 1
    assert result.problems == ()
    assert result.functions == (
        {
            "op": "double",
            "function": "npu_golden.ops.double",
            "vectors": 1,
            "max_error": 0.0,
            "bound": 0.5,
            "metric": "abs",
            "file": "model/vectors/double.jsonl",
            "max_dim": 0,
        },
    )
    tests = ("model/tests/__init__.py",) if package else ()
    assert result.inputs == (
        "model/npu_golden/__init__.py",
        "model/npu_golden/ops.py",
        *tests,
        "model/tests/test_ops.py",
        "model/vectors/manifest.toml",
        "model/vectors/double.jsonl",
    )
    caches = [p for p in (tmp_path / "model").rglob("*") if p.name in gr.CACHE_DIRS]
    assert caches == []


def test_a_failing_test_makes_the_run_not_ok(tmp_path):
    make_model(tmp_path, BAD_TEST)
    result = gr.run_golden(tmp_path, "model", 120, env())
    assert (result.ok, result.tests.failed) == (False, 1)


def test_vector_problems_make_the_run_not_ok(tmp_path):
    model = make_model(tmp_path, max_error=0.75)
    (model / "vectors" / "double.jsonl").write_text("changed\n", encoding="utf-8")
    result = gr.run_golden(tmp_path, "model", 120, env())
    assert not result.ok
    assert result.problems == (
        "model/vectors/double.jsonl does not match its manifest sha256",
        "npu_golden.ops.double: max_error 0.75 exceeds bound 0.5",
    )
    (model / "vectors" / "double.jsonl").unlink()
    result = gr.run_golden(tmp_path, "model", 120, env())
    assert "model/vectors/double.jsonl is missing" in result.problems
    assert "model/vectors/double.jsonl" not in result.inputs


def test_a_row_sum_above_its_tolerance_makes_the_run_not_ok(tmp_path):
    model = make_model(tmp_path)
    data = (model / "vectors" / "double.jsonl").read_bytes()
    base = gr.Vector(
        "double",
        "npu_golden.ops.double",
        "model/vectors/double.jsonl",
        hashlib.sha256(data).hexdigest(),
        1,
        0.0,
        0.5,
        "abs",
    )
    summed = dataclasses.replace(base, sum_error=0.25, sum_tolerance=0.125)
    functions, problems = gr.check_vectors(tmp_path, (summed, base))
    assert problems == ("npu_golden.ops.double: row-sum error 0.25 exceeds tolerance 0.125",)
    assert (functions[0]["sum_error"], functions[0]["sum_tolerance"]) == (0.25, 0.125)
    assert "sum_error" not in functions[1]


def test_a_missing_or_invalid_manifest_is_a_problem(tmp_path):
    model = make_model(tmp_path)
    (model / "vectors" / "manifest.toml").unlink()
    result = gr.run_golden(tmp_path, "model", 120, env())
    assert not result.ok
    assert result.problems == ("model/vectors/manifest.toml is missing",)
    (model / "vectors" / "manifest.toml").write_text('[[vector]]\nop = "x"\n', encoding="utf-8")
    result = gr.run_golden(tmp_path, "model", 120, env())
    assert "vector[0].function is required" in result.problems
    assert "model/vectors/manifest.toml" in result.inputs


def test_a_missing_model_folder_is_an_error(tmp_path):
    with pytest.raises(gr.GoldenError, match="model is missing"):
        gr.run_golden(tmp_path, "model", 120, env())


def test_a_timeout_is_an_error(tmp_path):
    make_model(tmp_path)

    def slow(argv, environment, cwd, timeout):
        raise subprocess.TimeoutExpired(argv, timeout)

    result = gr.run_golden(tmp_path, "model", 7, env(), runner=slow, has_pytest=True)
    assert not result.ok
    assert result.tests == gr.TestSummary("pytest", 0, 0, 1, 0, "timed out after 7 s")


def test_pytest_without_a_report_is_an_error(tmp_path):
    make_model(tmp_path)

    def broken(argv, environment, cwd, timeout):
        return 4, "usage error\n" * 30

    summary = gr.run_golden(tmp_path, "model", 7, env(), runner=broken, has_pytest=True).tests
    assert (summary.errors, summary.ok) == (1, False)
    assert summary.detail.startswith("pytest wrote no report (exit 4): ")
    assert len(summary.detail) < 600


def test_the_default_runner_captures_output(tmp_path):
    code, output = gr.subprocess_runner(
        [os.sys.executable, "-c", "import sys; print('out'); print('err', file=sys.stderr)"],
        env(),
        str(tmp_path),
        30,
    )
    assert code == 0 and "out" in output and "err" in output


def test_results_hold_tests_functions_and_problems(tmp_path):
    make_model(tmp_path)
    result = gr.run_golden(tmp_path, "model", 120, env())
    assert gr.results(result) == {
        "tests": result.tests.to_dict(),
        "functions": list(result.functions),
        "problems": [],
        "warnings": list(result.warnings),
        "template_version": None,
    }
    assert len(result.warnings) == 2  # no perf/model.toml, no template marker
