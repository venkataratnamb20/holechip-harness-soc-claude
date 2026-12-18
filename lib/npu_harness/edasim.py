"""Simulation runs: cocotb ``make`` in each ``sim_dirs`` folder, JUnit ``results.xml`` read.

``npu-eda sim`` runs, in every cocotb folder of the target (or the ``--dir``
given), the folder's own ``Makefile`` the way Tiny Tapeout's test workflow
does:

```text
make SIM=icarus SIM_BUILD=<temp>/sim_build COCOTB_RESULTS_FILE=<temp>/results.xml
```

Icarus is the default simulator; ``SIM=verilator`` is allowed. The build
folder and the results file live in a temporary folder, so a run never reads
an old ``results.xml`` and writes nothing but the waveform the testbench
dumps. The environment has ``PYTHONDONTWRITEBYTECODE=1`` (no ``__pycache__``
beside the tests), no ``GATES`` (RTL, not the gate-level netlist), the seed
(``COCOTB_RANDOM_SEED``; ``RANDOM_SEED`` for cocotb 1.x) and the test filter
(``COCOTB_TEST_FILTER`` matching ``<module>.<function>``; ``TESTCASE`` for
cocotb 1.x). When the simulator comes from an EDA folder rather than
``PATH`` (``$NPU_EDA_HOME`` or ``[tools] home``), that folder goes first on
the child's ``PATH``: the OSS CAD Suite's simulators run its own Python, so
cocotb must come from the same suite.

The ``sim`` results (contract §5.1): ``tests`` (``{name, status, sim_time_ns,
seed}``, ``name`` being ``<project-relative test file>::<function>``,
``status`` ``pass``, ``fail`` or ``skip``), ``passed``, ``failed``,
``skipped``, ``vectors`` (every existing ``model/vectors/…`` file whose
literal path appears in a Python file of the folders run) and ``simulator``.
The run is ok when every folder produced results, no test failed and at
least one passed. Inputs: ``eda/config.toml``, the target's sources and
includes, the Makefiles, Python and HDL files of the folders run, and the
vectors they name (so a changed vector makes the run stale).

Parsing is pure; :func:`run_sim` runs ``make``.
"""

from __future__ import annotations

import os
import re
import tempfile
import xml.etree.ElementTree as ElementTree
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any

from npu_harness import edaconfig as ec
from npu_harness import edatools as et

#: Simulators and the programs each needs.
SIMULATORS: Mapping[str, tuple[str, ...]] = {
    "icarus": ("iverilog", "vvp"),
    "verilator": ("verilator",),
}
#: Seconds one folder's ``make`` may run.
TIMEOUT = 1800.0
VECTOR_DIR = "model/vectors/"

_SIM_SUFFIXES = (".py", ".v", ".sv", ".svh", ".vh", ".mk")
_SKIP_DIRS = frozenset({"sim_build", "__pycache__"})
_VECTOR = re.compile(r"model/vectors/[A-Za-z0-9_.\-/]+")
_MAJOR = re.compile(r"^\s*v?(\d+)")
#: A character that may not go unquoted through make and the shell in a test filter.
_UNSAFE = re.compile(r"[^A-Za-z0-9_]")


class SimError(ValueError):
    """A simulation cannot be set up or its results cannot be read."""


# --------------------------------------------------------------------------
# Results
# --------------------------------------------------------------------------


def _float(text: str | None) -> float:
    """A float attribute, 0.0 when missing or not a number."""
    try:
        return float(text) if text is not None else 0.0
    except ValueError:
        return 0.0


def _seed(suite: ElementTree.Element) -> int | None:
    """The ``random_seed`` property of a test suite."""
    for prop in suite.iter("property"):
        if prop.get("name") == "random_seed" and (prop.get("value") or "").isdigit():
            return int(prop.get("value", ""))
    return None


def _test_file(case: ElementTree.Element, root: str | Path, sim_dir: str) -> str:
    """The project-relative file of a test case (from ``file``, else ``classname``)."""
    file = case.get("file")
    if file:
        absolute = os.path.isabs(file)
        return et.project_file(file, root) if absolute else PurePosixPath(sim_dir, file).as_posix()
    module = (case.get("classname") or "test").replace(".", "/")
    return PurePosixPath(sim_dir, f"{module}.py").as_posix()


def _status(case: ElementTree.Element) -> str:
    """``fail``, ``skip`` or ``pass``."""
    if case.find("failure") is not None or case.find("error") is not None:
        return "fail"
    return "skip" if case.find("skipped") is not None else "pass"


def parse_results(text: str, root: str | Path, sim_dir: str) -> list[dict[str, Any]]:
    """Read a cocotb JUnit ``results.xml``.

    Args:
        text: The XML.
        root: Project root.
        sim_dir: The cocotb folder, project-relative (for test files cocotb
            names relative to it or only by module).

    Returns:
        One ``{name, status, sim_time_ns, seed}`` per test case, in order.

    Raises:
        SimError: When the XML does not parse.
    """
    try:
        top = ElementTree.fromstring(text)
    except ElementTree.ParseError as exc:
        raise SimError(f"{sim_dir}: results.xml is not valid XML: {exc}") from exc
    suites = [top] if top.tag == "testsuite" else list(top.iter("testsuite"))
    tests = []
    for suite in suites:
        seed = _seed(suite)
        for case in suite.iter("testcase"):
            name = f"{_test_file(case, root, sim_dir)}::{case.get('name', '')}"
            tests.append(
                {
                    "name": name,
                    "status": _status(case),
                    "sim_time_ns": _float(case.get("sim_time_ns")),
                    "seed": seed,
                }
            )
    return tests


def sim_results(
    tests: Sequence[Mapping[str, Any]], vectors: Iterable[str], simulator: str
) -> dict[str, Any]:
    """Build the ``sim`` results of contract §5.1.

    Args:
        tests: The parsed tests of every folder.
        vectors: The vector files the test files name (:func:`vector_refs`).
        simulator: ``icarus`` or ``verilator``.

    Returns:
        ``{tests, passed, failed, skipped, vectors, simulator}``.
    """
    statuses = [test["status"] for test in tests]
    return {
        "tests": [dict(test) for test in tests],
        "passed": statuses.count("pass"),
        "failed": statuses.count("fail"),
        "skipped": statuses.count("skip"),
        "vectors": sorted(set(vectors)),
        "simulator": simulator,
    }


def vector_refs(text: str) -> tuple[str, ...]:
    """Find the literal ``model/vectors/…`` paths in a Python file.

    Args:
        text: The file's text.

    Returns:
        Each path once, in order of appearance (trailing dots dropped).
    """
    return tuple(dict.fromkeys(match.rstrip(".") for match in _VECTOR.findall(text)))


def test_filter(name: str) -> str:
    """Build cocotb 2's ``COCOTB_TEST_FILTER`` for one test.

    Args:
        name: A function name, or ``<file>::<function>``.

    Returns:
        A regular expression matching ``<module>.<function>``, written without
        a shell metacharacter: cocotb's makefiles put the value on the
        simulator's command line unquoted, where ``(``, ``|`` or a backslash
        would break the command (the simulator then starts without
        ``COCOTB_TEST_MODULES``). A character of the name that is not a
        letter, a digit or ``_`` becomes ``.``.
    """
    function = name.rsplit("::", 1)[-1]
    return f"[.]{_UNSAFE.sub('.', function)}$"


# --------------------------------------------------------------------------
# File system and subprocess edge
# --------------------------------------------------------------------------


def sim_files(root: Path, sim_dir: str) -> tuple[str, ...]:
    """List the files of a cocotb folder that decide a simulation.

    Args:
        root: Project root.
        sim_dir: The folder, project-relative.

    Returns:
        Sorted Makefiles and Python and HDL files, build, cache and hidden
        folders skipped, never work output (:func:`npu_harness.edaconfig.is_work_file`,
        the rule of the source globs and of the gate).
    """
    folder = root / sim_dir
    found = []
    for current, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in _SKIP_DIRS)
        base = Path(current)
        for name in files:
            if name.startswith("Makefile") or name.endswith(_SIM_SUFFIXES):
                found.append((base / name).relative_to(root).as_posix())
    return tuple(sorted(rel for rel in found if not ec.is_work_file(rel)))


def _vectors(root: Path, files: Sequence[str]) -> tuple[str, ...]:
    """The existing vector files the Python files name."""
    named: list[str] = []
    for rel in files:
        if rel.endswith(".py"):
            text = (root / rel).read_text(encoding="utf-8", errors="replace")
            named += vector_refs(text)
    return tuple(rel for rel in dict.fromkeys(named) if (root / rel).is_file())


def _major(version: str) -> int:
    """The major version of a ``cocotb-config --version`` line (2 when unknown)."""
    match = _MAJOR.match(version)
    return int(match.group(1)) if match else 2


def sim_env(
    box: et.Toolbox, simulator_exe: str, cocotb_version: str, seed: int | None, test: str | None
) -> dict[str, str]:
    """Build the environment of ``make``.

    Args:
        box: The toolbox.
        simulator_exe: The simulator's program.
        cocotb_version: ``cocotb-config --version``.
        seed: Random seed, or None.
        test: One test to run, or None.

    Returns:
        The environment.
    """
    env = dict(box.env)
    env.pop("GATES", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    folder = str(Path(simulator_exe).parent)
    path_dirs = et.search_dirs({"PATH": box.source_env.get("PATH", "")}, None)
    if folder not in path_dirs:
        env["PATH"] = os.pathsep.join([folder, env["PATH"]])
    modern = _major(cocotb_version) >= 2
    if seed is not None:
        env["COCOTB_RANDOM_SEED" if modern else "RANDOM_SEED"] = str(seed)
    if test:
        if modern:
            env["COCOTB_TEST_FILTER"] = test_filter(test)
        else:
            env["TESTCASE"] = test.rsplit("::", 1)[-1]
    return env


def _run_dir(
    root: Path, sim_dir: str, make: str, simulator: str, env: Mapping[str, str], timeout: float
) -> tuple[list[dict[str, Any]] | None, list[str]]:
    """Run ``make`` in one folder; return its tests (None on failure) and messages."""
    with tempfile.TemporaryDirectory(prefix="npu-eda-sim-") as scratch:
        results = Path(scratch) / "results.xml"
        argv = [
            make,
            f"SIM={simulator}",
            f"SIM_BUILD={Path(scratch) / 'sim_build'}",
            f"COCOTB_RESULTS_FILE={results}",
        ]
        done = et.run(argv, root / sim_dir, env, timeout)
        if done is None:
            return None, [f"{sim_dir}: make could not start"]
        if done.timed_out:
            return None, [f"{sim_dir}: make timed out after {timeout:g} s"]
        if not results.is_file():
            detail = et.excerpt(done.output, 12, tail=True)
            return None, [f"{sim_dir}: make exited {done.code} without results.xml", detail]
        try:
            return parse_results(results.read_text(encoding="utf-8"), root, sim_dir), []
        except SimError as exc:
            return None, [str(exc)]


def _folders(root: Path, target: ec.Target, dirs: Sequence[str] | None) -> tuple[str, ...]:
    """The cocotb folders to run."""
    chosen = tuple(dirs) if dirs else target.sim_dirs
    if not chosen:
        raise SimError(f"target {target.name} has no sim_dirs in {ec.CONFIG_PATH}")
    for folder in chosen:
        problem = ec.path_problem(folder)
        if problem:
            raise SimError(f"sim folder '{folder}' {problem}")
        if not (root / folder).is_dir():
            raise SimError(f"{folder} is not a folder of the project")
    return chosen


def run_sim(
    root: Path,
    target: ec.Target,
    box: et.Toolbox,
    simulator: str = "icarus",
    seed: int | None = None,
    test: str | None = None,
    dirs: Sequence[str] | None = None,
    timeout: float = TIMEOUT,
) -> et.Outcome:
    """Run the cocotb tests of a target.

    Args:
        root: Project root.
        target: The target.
        box: The toolbox.
        simulator: ``icarus`` (default) or ``verilator``.
        seed: Random seed, or None for cocotb's own.
        test: Run only this test (function name or ``file::function``).
        dirs: Folders to run instead of the target's ``sim_dirs``.
        timeout: Seconds each folder may run.

    Returns:
        The outcome of a ``sim`` run.

    Raises:
        SimError: For an unknown simulator or a folder that does not exist.
        MissingTool: When make, cocotb or the simulator is missing.
        ConfigError: When a source pattern matches nothing.
    """
    if simulator not in SIMULATORS:
        raise SimError("simulator must be icarus or verilator")
    folders = _folders(root, target, dirs)
    programs = SIMULATORS[simulator]
    exe = box.require(programs[0])
    for name in (*programs[1:], "make", "cocotb-config"):
        box.require(name)
    cocotb = box.version("cocotb-config")
    env = sim_env(box, exe, cocotb, seed, test)
    sources = ec.expand_sources(root, target)
    files = [rel for folder in folders for rel in sim_files(root, folder)]
    vectors = _vectors(root, files)
    tests: list[dict[str, Any]] = []
    messages: list[str] = []
    broken = False
    for folder in folders:
        found, notes = _run_dir(root, folder, box.require("make"), simulator, env, timeout)
        messages += [note for note in notes if note]
        broken = broken or found is None
        tests += found or []
    results = sim_results(tests, vectors, simulator)
    messages += [f"FAIL {t['name']}" for t in results["tests"] if t["status"] == "fail"]
    summary = (
        f"sim: {results['passed']} passed, {results['failed']} failed, "
        f"{results['skipped']} skipped ({simulator}, target {target.name})"
    )
    ok = not broken and results["failed"] == 0 and results["passed"] > 0
    if not results["passed"]:
        summary += "; no test passed"
    params = {
        "target": target.name,
        "tool": "cocotb",
        "tool_version": cocotb,
        "simulator": simulator,
        "simulator_version": box.version(programs[0]),
        "seed": seed,
        "test": test,
        "dirs": list(folders),
    }
    includes = ec.included_files(root, target, sources)
    inputs = tuple(dict.fromkeys((ec.CONFIG_PATH, *sources, *includes, *files, *vectors)))
    return et.Outcome("sim", ok, params, inputs, results, (*messages, summary))
