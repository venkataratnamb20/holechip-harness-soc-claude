"""Run and check the golden-model package template (skills/python-golden-model/templates/model).

The template's own tests are unittest classes; they are loaded by file path
under unique module names and run inside this pytest session, so coverage of
``skills/`` sees both the package and its tests. Separate tests copy the
template into a temporary project and run it the way ``npu-perf golden``
does (phase2-contract §5.5): ``python -m unittest discover -s model/tests -t
model`` and pytest, from the project root, without writing caches into
``model/``.
"""

from __future__ import annotations

import dataclasses
import functools
import hashlib
import importlib
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path

import pytest

from npu_harness import goldencov, goldenrun

REPO = Path(__file__).resolve().parents[2]
MODEL = REPO / "skills" / "python-golden-model" / "templates" / "model"
TESTS = MODEL / "tests"
if str(MODEL) not in sys.path:
    sys.path.insert(0, str(MODEL))

from npu_golden import vectors  # noqa: E402  (needs the template on sys.path)

MODULES = sorted(path.stem for path in TESTS.glob("test_*.py"))
CACHES = (".hypothesis", ".pytest_cache", "__pycache__", ".ruff_cache")


def _load(name: str, path: Path):
    """Import a file as a module under a unique name."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        del sys.modules[name]
        raise
    return module


def test_template_has_the_expected_test_modules():
    assert MODULES == [
        "test_activation",
        "test_gemm",
        "test_norm",
        "test_properties",
        "test_quant",
        "test_rope",
        "test_softmax",
        "test_vectors",
    ]


@pytest.mark.parametrize("stem", MODULES)
def test_template_tests_pass(stem):
    module = _load(f"npu_golden_template_tests_{stem}", TESTS / f"{stem}.py")
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=0).run(suite)
    assert result.testsRun > 0, stem
    assert result.wasSuccessful(), stream.getvalue()
    assert not result.skipped, result.skipped


def test_write_test_accepts_a_case_that_states_its_reduction(monkeypatch):
    """A project case with ``reduction`` (v4 asks a convolution to state it) passes WriteTest.

    Round 2 defect R2-1: WriteTest compared each manifest row with a fixed key
    set without ``reduction``, so it failed as soon as a project followed the
    version-4 guidance; the template's own cases state no reduction.
    """
    module = _load("npu_golden_template_tests_reduced_write", TESTS / "test_vectors.py")
    reduced = (
        dataclasses.replace(vectors.CASES[0], reduction=lambda _inputs: 7),
        *vectors.CASES[1:],
    )
    monkeypatch.setattr(vectors, "CASES", reduced)
    monkeypatch.setattr(
        vectors, "write_vectors", functools.partial(vectors.write_vectors, cases=reduced)
    )
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(module.WriteTest)
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=0).run(suite)
    assert result.testsRun == 2
    assert result.wasSuccessful(), stream.getvalue()


def test_test_package_marker_imports():
    module = _load("npu_golden_template_tests_pkg", TESTS / "__init__.py")
    assert "unittest" in module.__doc__


def test_property_tests_skip_without_hypothesis(monkeypatch):
    monkeypatch.setitem(sys.modules, "hypothesis", None)
    with pytest.raises(unittest.SkipTest, match="hypothesis is not installed"):
        _load("npu_golden_template_tests_noprops", TESTS / "test_properties.py")


def test_package_version_and_modules():
    package = importlib.import_module("npu_golden")
    assert package.__version__ == "1.1.0"
    for name in ("quant", "gemm", "softmax", "norm", "activation", "rope", "vectors"):
        assert f"{name}:" in package.__doc__


def test_template_version_marker_matches_the_harness():
    """npu-perf golden compares a project's marker with this one (backlog item 1)."""
    package = importlib.import_module("npu_golden")
    assert package.__template_version__ == goldenrun.TEMPLATE_VERSION == 4
    text = (MODEL / "npu_golden" / "__init__.py").read_text(encoding="utf-8")
    assert goldenrun.parse_template_version(text) == 4


def test_default_vectors_reach_the_sizes_their_constants_name(tmp_path):
    """No size gap and no missing row sum at the production sizes the template names."""
    entries = vectors.write_vectors(tmp_path / "vectors")
    functions = []
    for entry in entries:
        text = (tmp_path / "vectors" / Path(entry.file).name).read_text(encoding="utf-8")
        reach, problems = goldenrun.vector_dims(text, entry.file)
        assert problems == ()
        row = {"op": entry.op, "function": entry.function, "max_dim": reach}
        if entry.sum_error is not None:
            row |= {"sum_error": entry.sum_error, "sum_tolerance": entry.sum_tolerance}
        functions.append(row)
    dims = {
        "softmax": max(vectors.LONG_ROWS),
        "norm": max(vectors.LONG_ROWS),
        "gemm": max(vectors.LONG_K),
        "rope": max(vectors.ROPE_DIMS),
    }
    assert goldencov.size_gaps(functions, dims) == ()
    assert goldencov.missing_row_sums(functions) == ()
    longer = {name: value + 1 for name, value in dims.items()}
    assert {gap.op_class for gap in goldencov.size_gaps(functions, longer)} == set(dims)


def test_every_case_function_resolves_to_the_template():
    for case in vectors.CASES:
        module_name, _, function = case.function.rpartition(".")
        module = importlib.import_module(module_name)
        assert callable(getattr(module, function)), case.function
        assert Path(module.__file__).resolve().is_relative_to(MODEL)


def test_default_bounds_cover_the_default_vectors(tmp_path):
    entries = vectors.write_vectors(tmp_path / "vectors")
    by_function = {entry.function: entry for entry in entries}
    assert len(by_function) == len(vectors.CASES)
    assert by_function["npu_golden.gemm.gemm_i8"].max_error == 0.0
    softmax = by_function["npu_golden.softmax.softmax_i8"]
    assert softmax.max_error <= softmax.bound == 0.0045
    wide = by_function["npu_golden.softmax.softmax_i8_u16"]
    assert wide.max_error <= wide.bound == 1.75e-5
    assert wide.sum_error <= wide.sum_tolerance == 2049 / 65536
    assert softmax.sum_error <= softmax.sum_tolerance
    assert by_function["npu_golden.gemm.gemm_i8"].sum_error is None
    for entry in entries:
        assert entry.count == vectors.DEFAULT_COUNT
        assert entry.max_error <= entry.bound, entry.function
        assert entry.file == f"model/vectors/{Path(entry.file).name}"


def test_generic_vector_tests_name_no_operator():
    """test_vectors.py derives its cases from CASES, so a SoC can replace the operators."""
    text = (TESTS / "test_vectors.py").read_text(encoding="utf-8")
    assert re.search(r"gelu|silu|softmax|rmsnorm|CASES\[[1-9]", text, re.IGNORECASE) is None
    assert "vectors.CASES" in text


def test_property_tests_keep_no_example_database():
    """Hypothesis writes no .hypothesis/ folder wherever the tests run from."""
    text = (TESTS / "test_properties.py").read_text(encoding="utf-8")
    assert "database=None" in text


SKILL_TEXT = (REPO / "skills" / "python-golden-model" / "SKILL.md").read_text(encoding="utf-8")


def _documented(prefix: str) -> str:
    """Return the first line of the SKILL.md that starts with ``prefix`` (a shell command)."""
    return next(line.strip() for line in SKILL_TEXT.splitlines() if line.strip().startswith(prefix))


def test_documented_copy_command_leaves_caches_behind(tmp_path):
    skill = tmp_path / "skill"
    shutil.copytree(MODEL, skill / "templates" / "model", ignore=shutil.ignore_patterns(*CACHES))
    for sub in ("npu_golden", "tests"):
        cache = skill / "templates" / "model" / sub / "__pycache__"
        cache.mkdir()
        (cache / "x.cpython-313.pyc").write_bytes(b"\0")
    root = tmp_path / "project"
    root.mkdir()
    command = _documented('python3 -c "import shutil')
    env = {**os.environ, "CLAUDE_SKILL_DIR": str(skill)}
    done = subprocess.run(
        ["bash", "-c", command.replace("python3", sys.executable, 1)],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr
    assert (root / "model" / "npu_golden" / "gemm.py").is_file()
    assert (root / "model" / "tests" / "test_vectors.py").is_file()
    assert _caches(root) == []


def test_documented_test_command_leaves_no_caches_in_the_project(tmp_path):
    root = _project(tmp_path)
    command = _documented("PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 HYPOTHESIS_STORAGE")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("COV_", "PYTEST_"))}
    done = subprocess.run(
        ["bash", "-c", command.replace("python3", sys.executable, 1)],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert sorted(p.name for p in root.iterdir()) == ["model"]
    assert _caches(root) == []


# ---------------------------------------------------------------- as a copied project


def _project(tmp_path: Path) -> Path:
    """Copy the template into ``<tmp>/project/model`` (no caches)."""
    root = tmp_path / "project"
    shutil.copytree(MODEL, root / "model", ignore=shutil.ignore_patterns(*CACHES))
    return root


def _env(root: Path) -> dict[str, str]:
    """Environment of the golden run: PYTHONPATH=model, no byte code."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("COV_", "PYTEST_"))}
    env["PYTHONPATH"] = str(root / "model")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _caches(root: Path) -> list[str]:
    """Cache folders under the project's model/ folder."""
    return [str(p.relative_to(root)) for name in CACHES for p in (root / "model").rglob(name)]


def test_copied_model_passes_unittest_discover(tmp_path):
    root = _project(tmp_path)
    command = [sys.executable, "-m", "unittest", "discover", "-s", "model/tests", "-t", "model"]
    done = subprocess.run(
        command, cwd=root, env=_env(root), capture_output=True, text=True, timeout=600
    )
    assert done.returncode == 0, done.stderr
    assert "OK" in done.stderr
    assert _caches(root) == []


def test_copied_model_passes_pytest_without_caches(tmp_path):
    root = _project(tmp_path)
    junit = tmp_path / "junit.xml"
    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "-p",
        "no:cacheprovider",
        f"--junitxml={junit}",
        str(root / "model" / "tests"),
    ]
    run_dir = tmp_path / "cwd"
    run_dir.mkdir()
    done = subprocess.run(
        command, cwd=run_dir, env=_env(root), capture_output=True, text=True, timeout=600
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert 'failures="0"' in junit.read_text(encoding="utf-8")
    assert _caches(root) == []


def test_copied_model_generates_a_contract_manifest(tmp_path):
    root = _project(tmp_path)
    command = [sys.executable, "-m", "npu_golden.vectors", "--out", "model/vectors"]
    done = subprocess.run(
        command, cwd=root, env=_env(root), capture_output=True, text=True, timeout=600
    )
    assert done.returncode == 0, done.stderr
    manifest = tomllib.loads((root / "model/vectors/manifest.toml").read_text(encoding="utf-8"))
    keys = {"op", "function", "file", "sha256", "count", "max_error", "bound", "metric"}
    for row in manifest["vector"]:
        assert keys <= set(row) <= keys | {"sum_error", "sum_tolerance"}
        assert row.get("sum_error", 0.0) <= row.get("sum_tolerance", 0.0)
        data = (root / row["file"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == row["sha256"]
        assert row["max_error"] <= row["bound"]
    assert _caches(root) == []


# ---------------------------------------------------------------- no byte code in the plugin tree


def test_running_the_template_writes_no_bytecode_into_the_plugin_tree(tmp_path):
    """Round 2 defect R2-5: the suite leaves no ``__pycache__`` under the template.

    ``/soc:init`` and the golden-model skill copy ``templates/model/`` into a
    project's ``model/``, which G3 freezes, so a cache written there by the
    plugin's own tests could travel with it. The suite runs the template both
    ways: in-process (every file imported again here, as the template, skill
    and numerics tests do) and in subprocesses that inherit the environment.
    """
    templates = MODEL.parent
    for index, path in enumerate(sorted(MODEL.rglob("*.py"))):
        _load(f"npu_golden_template_bytecode_{index}", path)
    done = subprocess.run(
        [sys.executable, "-c", "import npu_golden.vectors, tests.test_vectors"],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(MODEL)},
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr
    assert sorted(str(p.relative_to(templates)) for p in templates.rglob("__pycache__")) == []
