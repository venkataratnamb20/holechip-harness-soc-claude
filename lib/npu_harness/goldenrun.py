"""Golden-model runs: the model's tests and its vector manifest (Phase 2 contract §5.5).

The golden model is the bit-exact reference every later stage compares
against, so a gate needs evidence that it passes its own tests and that its
vectors are the ones it promises. :func:`run_golden`:

1. runs ``model/tests`` with the running interpreter, ``PYTHONPATH=model``,
   ``PYTHONDONTWRITEBYTECODE=1`` and a temporary working directory, so no
   cache lands in ``model/`` (which G3 freezes): pytest with a JUnit report
   when pytest is importable, else ``unittest discover``;
2. reads ``model/vectors/manifest.toml``, checks every vector file's SHA-256
   and that each measured ``max_error`` is within its ``bound`` (and, for a
   row-wise probability output, ``sum_error`` within ``sum_tolerance``);
3. lists the inputs (every ``model/**/*.py`` outside cache folders, the
   manifest and the vector files) for the run record.

Only :func:`subprocess_runner`, :func:`model_files`, :func:`check_vectors`,
:func:`run_tests` and :func:`run_golden` touch the system.
"""

from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from npu_harness import integrity
from npu_harness import perfinputs as pi

#: Folders whose files are never inputs (and never frozen evidence).
CACHE_DIRS = frozenset({"__pycache__", ".pytest_cache", ".hypothesis", ".ruff_cache"})
METRICS: tuple[str, ...] = ("abs", "rel", "lsb", "ulp")

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_DOTTED = re.compile(r"^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+$")
_RAN = re.compile(r"^Ran (\d+) tests? in ", re.MULTILINE)
_RESULT = re.compile(r"^(OK|FAILED)(?: \((.*)\))?\s*$", re.MULTILINE)
_COUNT = re.compile(r"(failures|errors|skipped)=(\d+)")
_DETAIL = 500

#: ``(argv, env, cwd, timeout) -> (exit code, stdout and stderr)``; raises
#: :class:`subprocess.TimeoutExpired` on a timeout.
Runner = Callable[[Sequence[str], Mapping[str, str], str, float], tuple[int, str]]


class GoldenError(ValueError):
    """The golden model cannot be run or its manifest is invalid.

    Attributes:
        problems: Every problem found.
    """

    def __init__(self, problems: Sequence[str]) -> None:
        """Keep the problems; the message joins them with ``; ``."""
        self.problems = tuple(problems)
        super().__init__("; ".join(self.problems))


# --------------------------------------------------------------------------
# Manifest
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Vector:
    """One vector file of the manifest.

    Attributes:
        op: Operation, for example ``softmax``.
        function: Dotted name of the golden function.
        file: Project-relative path of the vector file.
        sha256: SHA-256 of the file.
        count: Number of vectors.
        max_error: Worst error measured against the float reference.
        bound: Error bound the function promises.
        metric: ``abs``, ``rel``, ``lsb`` or ``ulp``.
        sum_error: Worst row-sum error ``|sum - 1|`` of a function whose output
            rows are probabilities (softmax), else None.
        sum_tolerance: The row-sum tolerance it promises (with ``sum_error``).
    """

    op: str
    function: str
    file: str
    sha256: str
    count: int
    max_error: float
    bound: float
    metric: str
    sum_error: float | None = None
    sum_tolerance: float | None = None


_VECTOR = (
    pi.Field("op", "text"),
    pi.Field("function", "text"),
    pi.Field("file", "text"),
    pi.Field("sha256", "text"),
    pi.Field("count", "int", low=1),
    pi.Field("max_error", "number", low=0),
    pi.Field("bound", "number", low=0),
    pi.Field("metric", "choice", choices=METRICS),
    pi.Field("sum_error", "number", required=False, low=0),
    pi.Field("sum_tolerance", "number", required=False, low=0),
)
_SUM_KEYS = ("sum_error", "sum_tolerance")


def _is_relative(path: str) -> bool:
    """Return True for a POSIX path inside the project (not absolute, no ``..``)."""
    pure = PurePosixPath(path)
    return not pure.is_absolute() and ".." not in pure.parts and "\\" not in path


def _vector_problems(values: Mapping[str, Any], where: str) -> list[str]:
    """Check the function name, file path and hash of one vector entry."""
    checks = (
        ("function", _DOTTED.match, "must be a dotted name such as pkg.module.func"),
        ("file", _is_relative, "must be a project-relative path"),
        ("sha256", _SHA256.match, "must be a SHA-256 (64 lower-case hex digits)"),
    )
    return [
        f"{where}.{key} {message}"
        for key, test, message in checks
        if values.get(key) is not None and not test(values[key])
    ]


def parse_manifest(data: Mapping[str, Any]) -> tuple[Vector, ...]:
    """Parse ``model/vectors/manifest.toml``.

    Args:
        data: Parsed TOML.

    Returns:
        The vectors, in file order.

    Raises:
        GoldenError: With every problem found.
    """
    problems = [f"{key} is not a known key" for key in data if key != "vector"]
    entries = data.get("vector")
    if not isinstance(entries, list) or not entries:
        raise GoldenError([*problems, "vector must be a non-empty array of tables"])
    vectors: list[Vector] = []
    for index, entry in enumerate(entries):
        where = f"vector[{index}]"
        if not isinstance(entry, dict):
            problems.append(f"{where} must be a table")
            continue
        values, found = pi.read_fields(entry, _VECTOR, where)
        found += _vector_problems(values, where)
        if sum(key in entry for key in _SUM_KEYS) == 1:
            found.append(f"{where}.sum_error and sum_tolerance go together")
        problems += found
        if not found:
            vectors.append(Vector(**values))
    if problems:
        raise GoldenError(problems)
    return tuple(vectors)


# --------------------------------------------------------------------------
# Test summaries
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class TestSummary:
    """What the golden model's test run reported.

    Attributes:
        runner: ``pytest`` or ``unittest``.
        passed: Tests that passed.
        failed: Tests that failed.
        errors: Tests (or the run) that errored.
        skipped: Tests skipped.
        detail: Why the run could not report, when it could not.
    """

    __test__ = False  # not a pytest test class

    runner: str
    passed: int
    failed: int
    errors: int
    skipped: int
    detail: str = ""

    @property
    def ok(self) -> bool:
        """At least one test passed and none failed or errored."""
        return self.passed > 0 and self.failed == 0 and self.errors == 0

    def to_dict(self) -> dict[str, Any]:
        """The summary as JSON (the ``tests`` of a golden run)."""
        return {
            "runner": self.runner,
            "passed": self.passed,
            "failed": self.failed,
            "errors": self.errors,
            "skipped": self.skipped,
            "detail": self.detail,
        }


def parse_junit(text: str) -> TestSummary:
    """Read a pytest JUnit XML report.

    Args:
        text: The report.

    Returns:
        The summed counts of every ``testsuite``; one error when the report
        cannot be parsed.
    """
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        return TestSummary("pytest", 0, 0, 1, 0, f"junit report unreadable: {exc}")
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))

    def total(key: str) -> int:
        return sum(int(suite.get(key, "0")) for suite in suites)

    failed, errors, skipped = total("failures"), total("errors"), total("skipped")
    return TestSummary(
        "pytest", total("tests") - failed - errors - skipped, failed, errors, skipped
    )


def parse_unittest(output: str) -> TestSummary:
    """Read the summary ``unittest`` prints.

    Args:
        output: Combined stdout and stderr.

    Returns:
        The counts; one error when no ``Ran N tests`` and ``OK``/``FAILED``
        summary is found (for example an import error).
    """
    ran = _RAN.findall(output)
    result = _RESULT.findall(output)
    if not ran or not result:
        tail = output.strip()[-_DETAIL:]
        return TestSummary("unittest", 0, 0, 1, 0, f"no unittest summary: {tail}")
    counts = {key: int(value) for key, value in _COUNT.findall(result[-1][1])}
    failed, errors, skipped = (counts.get(k, 0) for k in ("failures", "errors", "skipped"))
    return TestSummary(
        "unittest", int(ran[-1]) - failed - errors - skipped, failed, errors, skipped
    )


# --------------------------------------------------------------------------
# Running the tests
# --------------------------------------------------------------------------


def build_command(
    python: str, model_dir: Path, junit: Path | None, package: bool = False
) -> list[str]:
    """Build the test command.

    Args:
        python: Interpreter.
        model_dir: Absolute model folder.
        junit: Where pytest writes its report; None runs ``unittest``.
        package: ``model/tests`` is a package (has ``__init__.py``): unittest
            then imports it from the model folder (``-t``); a plain folder
            cannot be imported that way, so its modules load as top level.

    Returns:
        The argument vector.
    """
    tests = str(model_dir / "tests")
    if junit is not None:
        return [
            python,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "--junitxml",
            str(junit),
            tests,
        ]
    top = ["-t", str(model_dir)] if package else []
    return [python, "-m", "unittest", "discover", "-s", tests, *top]


def build_env(env: Mapping[str, str], model_dir: Path) -> dict[str, str]:
    """Build the test environment: the model first on ``PYTHONPATH``, no bytecode.

    Args:
        env: The caller's environment.
        model_dir: Absolute model folder.

    Returns:
        A new environment.
    """
    path = os.pathsep.join(p for p in (str(model_dir), env.get("PYTHONPATH", "")) if p)
    return {**env, "PYTHONPATH": path, "PYTHONDONTWRITEBYTECODE": "1"}


def subprocess_runner(
    argv: Sequence[str], env: Mapping[str, str], cwd: str, timeout: float
) -> tuple[int, str]:
    """Run a command and capture its output.

    Args:
        argv: The command.
        env: Its environment.
        cwd: Its working directory.
        timeout: Seconds before it is killed.

    Returns:
        ``(exit code, stdout + stderr)``.

    Raises:
        subprocess.TimeoutExpired: When the command runs too long.
    """
    done = subprocess.run(  # noqa: S603 - the project's own test suite
        list(argv), env=dict(env), cwd=cwd, timeout=timeout, capture_output=True, text=True
    )
    return done.returncode, done.stdout + done.stderr


def run_tests(
    model_dir: Path,
    env: Mapping[str, str],
    timeout: float,
    runner: Runner = subprocess_runner,
    has_pytest: bool | None = None,
) -> TestSummary:
    """Run the golden model's tests in a temporary working directory.

    Args:
        model_dir: Absolute model folder.
        env: Base environment.
        timeout: Seconds before the run counts as failed.
        runner: Runs the command (injectable for tests).
        has_pytest: Use pytest; None checks whether it is importable.

    Returns:
        The test summary.
    """
    use_pytest = (
        importlib.util.find_spec("pytest") is not None if has_pytest is None else has_pytest
    )
    name = "pytest" if use_pytest else "unittest"
    with tempfile.TemporaryDirectory(prefix="npu-golden-") as tmp:
        junit = Path(tmp) / "junit.xml" if use_pytest else None
        package = (model_dir / "tests" / "__init__.py").is_file()
        argv = build_command(sys.executable, model_dir, junit, package)
        try:
            code, output = runner(argv, build_env(env, model_dir), tmp, timeout)
        except subprocess.TimeoutExpired:
            return TestSummary(name, 0, 0, 1, 0, f"timed out after {timeout:g} s")
        if junit is None:
            return parse_unittest(output)
        if junit.is_file():
            return parse_junit(junit.read_text(encoding="utf-8"))
        tail = output.strip()[-_DETAIL:]
        return TestSummary(name, 0, 0, 1, 0, f"pytest wrote no report (exit {code}): {tail}")


# --------------------------------------------------------------------------
# Vectors and inputs
# --------------------------------------------------------------------------


def model_files(model_dir: Path) -> tuple[Path, ...]:
    """List the model's Python files outside cache folders.

    Args:
        model_dir: Model folder.

    Returns:
        Sorted paths.
    """
    found = (
        path
        for path in model_dir.rglob("*.py")
        if path.is_file() and not CACHE_DIRS & set(path.relative_to(model_dir).parts)
    )
    return tuple(sorted(found))


def check_vectors(
    project_dir: Path, vectors: Sequence[Vector]
) -> tuple[tuple[dict[str, Any], ...], tuple[str, ...]]:
    """Check each vector file's hash and error bound.

    Args:
        project_dir: Project root.
        vectors: Manifest entries.

    Returns:
        ``(functions, problems)``: one JSON entry per vector for the run
        record, and every missing file, changed file, bound exceeded or
        row-sum tolerance exceeded.
    """
    problems: list[str] = []
    for vector in vectors:
        digest = integrity.file_digest(project_dir / vector.file)
        if digest is None:
            problems.append(f"{vector.file} is missing")
        elif digest != vector.sha256:
            problems.append(f"{vector.file} does not match its manifest sha256")
        if vector.max_error > vector.bound:
            problems.append(
                f"{vector.function}: max_error {pi.format_number(vector.max_error)} exceeds "
                f"bound {pi.format_number(vector.bound)}"
            )
        if (
            vector.sum_error is not None
            and vector.sum_tolerance is not None
            and vector.sum_error > vector.sum_tolerance
        ):
            problems.append(
                f"{vector.function}: row-sum error {pi.format_number(vector.sum_error)} exceeds "
                f"tolerance {pi.format_number(vector.sum_tolerance)}"
            )
    functions = tuple(
        {
            "op": v.op,
            "function": v.function,
            "vectors": v.count,
            "max_error": v.max_error,
            "bound": v.bound,
            "metric": v.metric,
            "file": v.file,
            **(
                {"sum_error": v.sum_error, "sum_tolerance": v.sum_tolerance}
                if v.sum_error is not None
                else {}
            ),
        }
        for v in vectors
    )
    return functions, tuple(problems)


@dataclass(frozen=True)
class GoldenResult:
    """A golden-model run.

    Attributes:
        ok: Tests passed, the manifest is valid, and every vector checks.
        tests: The test summary.
        functions: One entry per manifest vector.
        problems: Manifest and vector problems.
        inputs: Project-relative paths the run read.
    """

    ok: bool
    tests: TestSummary
    functions: tuple[dict[str, Any], ...]
    problems: tuple[str, ...]
    inputs: tuple[str, ...]


def run_golden(
    project_dir: Path,
    model_dir: str = "model",
    timeout: float = 600,
    env: Mapping[str, str] | None = None,
    runner: Runner = subprocess_runner,
    has_pytest: bool | None = None,
) -> GoldenResult:
    """Run the golden model's tests and check its vectors.

    Args:
        project_dir: Project root.
        model_dir: Model folder, relative to the project root.
        timeout: Seconds before the tests count as failed.
        env: Environment for the tests (default: none besides the model path).
        runner: Runs the test command (injectable for tests).
        has_pytest: Use pytest; None checks whether it is importable.

    Returns:
        The result.

    Raises:
        GoldenError: When the model folder does not exist.
    """
    root = project_dir / model_dir
    if not root.is_dir():
        raise GoldenError([f"{model_dir} is missing"])
    manifest = f"{model_dir}/vectors/manifest.toml"
    vectors: tuple[Vector, ...] = ()
    problems: tuple[str, ...] = ()
    if not (project_dir / manifest).is_file():
        problems = (f"{manifest} is missing",)
    else:
        try:
            vectors = parse_manifest(pi.read_toml(project_dir / manifest))
        except (pi.InputError, GoldenError) as exc:
            problems = exc.problems
    functions, found = check_vectors(project_dir, vectors)
    problems += found
    tests = run_tests(root.resolve(), env or {}, timeout, runner, has_pytest)
    files = [path.relative_to(project_dir).as_posix() for path in model_files(root)]
    files += [manifest] if (project_dir / manifest).is_file() else []
    files += [v.file for v in vectors if (project_dir / v.file).is_file()]
    return GoldenResult(
        tests.ok and not problems, tests, functions, problems, tuple(dict.fromkeys(files))
    )


def results(result: GoldenResult) -> dict[str, Any]:
    """Return the ``results`` of a ``golden`` run record.

    Args:
        result: The golden run.

    Returns:
        ``tests``, ``functions`` and ``problems``.
    """
    return {
        "tests": result.tests.to_dict(),
        "functions": list(result.functions),
        "problems": list(result.problems),
    }
