"""Find, version and run the open-source EDA tools (Phase 3 contract §5.3).

Every EDA tool is an external program found at run time, never a Python
import. Discovery order: the ``PATH`` folders, then ``$NPU_EDA_HOME/bin`` (an
unpacked OSS CAD Suite), then ``[tools] home`` + ``/bin`` of
``eda/config.toml``. The child processes get the same order: the two EDA
folders are appended to ``PATH``, so a tool found on ``PATH`` (Icarus from
the OS, cocotb from pip, as in Tiny Tapeout's CI) wins over the suite's copy.

A missing tool raises :class:`MissingTool`, whose message is
``<tool> not found; see npu-eda doctor``; the CLI turns it into exit 2.

Everything here is pure except :func:`run` (the subprocess edge) and
:func:`locate` (which looks at the file system).
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

#: Engine name of every EDA run record (contract §5.1).
ENGINE = "npu-eda"
#: Bumped whenever the shape or meaning of an EDA run's ``results`` changes;
#: ``tests/unit/test_eda_engine_schema.py`` pins the result keys to it.
ENGINE_VERSION = "1"
#: Environment variable naming an unpacked OSS CAD Suite.
HOME_ENV = "NPU_EDA_HOME"
#: Seconds a ``--version`` call may take.
VERSION_TIMEOUT = 30.0


class MissingTool(RuntimeError):
    """A required EDA tool is not installed.

    Attributes:
        tool: The program name.
    """

    def __init__(self, tool: str) -> None:
        """Build the error for one program.

        Args:
            tool: The program name.
        """
        super().__init__(f"{tool} not found; see npu-eda doctor")
        self.tool = tool


@dataclass(frozen=True)
class Completed:
    """The outcome of one tool run.

    Attributes:
        code: Exit code (``-1`` after a timeout).
        stdout: Standard output.
        stderr: Standard error.
        timed_out: Whether the run hit its timeout.
    """

    code: int
    stdout: str
    stderr: str
    timed_out: bool = False

    @property
    def output(self) -> str:
        """Standard output followed by standard error."""
        return self.stdout + self.stderr


@dataclass(frozen=True)
class Outcome:
    """What one EDA run produced, before it is recorded.

    Attributes:
        kind: The run kind (``lint``, ``sim``, ``synth``, ``dftcheck``, ``ttcheck``).
        ok: Whether the run passed.
        params: Result-changing options (``target``, ``tool``, ``tool_version`` …).
        inputs: Project-relative files the run read, in order.
        results: The kind's results (contract §5.1).
        messages: Human-readable lines for standard error.
    """

    kind: str
    ok: bool
    params: Mapping[str, Any]
    inputs: tuple[str, ...]
    results: Mapping[str, Any]
    messages: tuple[str, ...] = ()


def project_file(path: str, root: str | Path) -> str:
    """Return a tool-reported path relative to the project when it lies inside.

    Args:
        path: The path the tool printed (relative to the project or absolute).
        root: Project root.

    Returns:
        The project-relative POSIX path, or the path unchanged.
    """
    if not os.path.isabs(path):
        return path
    base = os.path.normpath(str(root))
    normal = os.path.normpath(path)
    if normal.startswith(base + os.sep):
        return Path(os.path.relpath(normal, base)).as_posix()
    return path


def excerpt(text: str, lines: int = 8, tail: bool = False) -> str:
    """Return the first non-blank lines of a tool's output.

    Args:
        text: The output.
        lines: How many lines to keep.
        tail: Keep the last lines instead (make's error is at the end).

    Returns:
        The lines joined with newlines.
    """
    kept = [line.rstrip() for line in text.splitlines() if line.strip()]
    return "\n".join(kept[-lines:] if tail else kept[:lines])


#: Runs ``argv`` in ``cwd`` with ``env`` and a timeout; None when it cannot start.
Runner = Callable[[Sequence[str], Path, Mapping[str, str], float], "Completed | None"]


@dataclass(frozen=True)
class ToolSpec:
    """A tool ``npu-eda doctor`` reports.

    Attributes:
        name: Program name.
        version_args: Arguments that print the version line.
        role: What the harness uses it for.
        need: ``required``, ``either`` (Icarus or Verilator), ``recommended``
            or ``optional``.
    """

    name: str
    version_args: tuple[str, ...]
    role: str
    need: str


DOCTOR_TOOLS: tuple[ToolSpec, ...] = (
    ToolSpec("iverilog", ("-V",), "Icarus Verilog: cocotb simulation, parse fallback", "either"),
    ToolSpec("vvp", ("-V",), "Icarus Verilog runtime", "either"),
    ToolSpec("verilator", ("--version",), "lint (npu-eda lint, hook 13), simulation", "either"),
    ToolSpec("yosys", ("-V",), "quick synthesis and DFT rules", "required"),
    ToolSpec("sby", ("--version",), "SymbiYosys formal proofs", "recommended"),
    ToolSpec("eqy", ("--version",), "EQY equivalence checks", "recommended"),
    ToolSpec("verible-verilog-lint", ("--version",), "style lint (when present)", "optional"),
    ToolSpec("nextpnr-ice40", ("--version",), "FPGA place and route (iCE40)", "optional"),
    ToolSpec("cocotb-config", ("--version",), "cocotb testbenches", "required"),
)
_SPECS: Mapping[str, ToolSpec] = MappingProxyType({spec.name: spec for spec in DOCTOR_TOOLS})


@dataclass(frozen=True)
class DoctorRow:
    """One line of ``npu-eda doctor``.

    Attributes:
        name: Program name.
        path: Where it was found, or None.
        version: Its version line, or None when missing.
        need: The spec's need.
        role: What it is for.
    """

    name: str
    path: str | None
    version: str | None
    need: str
    role: str


# --------------------------------------------------------------------------
# Discovery
# --------------------------------------------------------------------------


def _eda_dirs(env: Mapping[str, str], home: str | None) -> tuple[str, ...]:
    """The EDA folders after PATH: ``$NPU_EDA_HOME/bin``, then ``<home>/bin``."""
    roots = (env.get(HOME_ENV, ""), home or "")
    return tuple(str(Path(root) / "bin") for root in roots if root)


def search_dirs(env: Mapping[str, str], home: str | None) -> tuple[str, ...]:
    """Return the folders searched for a tool, in order.

    Args:
        env: Environment (``PATH``, ``NPU_EDA_HOME``).
        home: ``[tools] home`` of ``eda/config.toml``, or None.

    Returns:
        The non-empty ``PATH`` entries, then ``$NPU_EDA_HOME/bin``, then
        ``<home>/bin``.
    """
    path = tuple(part for part in env.get("PATH", "").split(os.pathsep) if part)
    return path + _eda_dirs(env, home)


def _is_exe(path: Path) -> bool:
    """Whether ``path`` is an executable file."""
    return path.is_file() and os.access(path, os.X_OK)


def locate(name: str, env: Mapping[str, str], home: str | None) -> str | None:
    """Find a program in the search folders.

    Args:
        name: Program name.
        env: Environment.
        home: ``[tools] home``, or None.

    Returns:
        The first executable file named ``name``, or None.
    """
    found = (Path(folder) / name for folder in search_dirs(env, home))
    return next((str(path) for path in found if _is_exe(path)), None)


def tool_path(env: Mapping[str, str], home: str | None) -> str:
    """Return ``PATH`` for child processes: ``PATH``, then the EDA folders.

    Args:
        env: Environment.
        home: ``[tools] home``, or None.

    Returns:
        The joined folders.
    """
    return os.pathsep.join(search_dirs(env, home))


def version_line(text: str) -> str:
    """Return the first non-blank line of a tool's version output.

    Args:
        text: The output.

    Returns:
        The stripped line, or an empty string.
    """
    return next((line.strip() for line in text.splitlines() if line.strip()), "")


# --------------------------------------------------------------------------
# Subprocess edge
# --------------------------------------------------------------------------


def run(argv: Sequence[str], cwd: Path, env: Mapping[str, str], timeout: float) -> Completed | None:
    """Run a program to completion or timeout.

    Args:
        argv: Program and arguments.
        cwd: Working directory.
        env: Complete environment of the child.
        timeout: Seconds before the run is stopped.

    Returns:
        The outcome, or None when the program cannot start.
    """
    try:
        done = subprocess.run(
            list(argv),
            cwd=str(cwd),
            env=dict(env),
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return Completed(-1, "", "", timed_out=True)
    except OSError:
        return None
    return Completed(done.returncode, done.stdout, done.stderr)


@dataclass(frozen=True)
class Toolbox:
    """The EDA tools of one project: where they are and how to run them.

    Attributes:
        env: Environment of the child processes (``PATH`` extended).
        source_env: The caller's environment (for discovery).
        home: ``[tools] home``, or None.
        runner: Runs a program (:func:`run`).
        timeout: Seconds a version query may take.
    """

    env: Mapping[str, str]
    source_env: Mapping[str, str]
    home: str | None
    runner: Runner
    timeout: float = VERSION_TIMEOUT

    def find(self, name: str) -> str | None:
        """Return the path of a program, or None.

        Args:
            name: Program name.

        Returns:
            The path.
        """
        return locate(name, self.source_env, self.home)

    def require(self, name: str) -> str:
        """Return the path of a program that must exist.

        Args:
            name: Program name.

        Returns:
            The path.

        Raises:
            MissingTool: When it is not installed.
        """
        found = self.find(name)
        if found is None:
            raise MissingTool(name)
        return found

    def version(self, name: str) -> str:
        """Return a tool's version line.

        Args:
            name: Program name (a :data:`DOCTOR_TOOLS` name uses its own
                version flag, others ``--version``).

        Returns:
            The first line it prints, or ``unknown`` when it is missing, fails
            to start, times out or prints nothing.
        """
        exe = self.find(name)
        spec = _SPECS.get(name)
        args = spec.version_args if spec else ("--version",)
        done = self.runner((exe, *args), Path.cwd(), self.env, self.timeout) if exe else None
        line = version_line(done.output) if done and not done.timed_out else ""
        return line or "unknown"


def toolbox(
    env: Mapping[str, str],
    home: str | None,
    runner: Runner = run,
    timeout: float = VERSION_TIMEOUT,
) -> Toolbox:
    """Build the toolbox for an environment and an optional ``[tools] home``.

    Args:
        env: The caller's environment.
        home: ``[tools] home`` of ``eda/config.toml``, or None.
        runner: Runs a program.
        timeout: Seconds a version query may take.

    Returns:
        The toolbox; its ``env`` has ``PATH`` extended with the EDA folders.
    """
    child = {**env, "PATH": tool_path(env, home)}
    return Toolbox(MappingProxyType(child), MappingProxyType(dict(env)), home, runner, timeout)


# --------------------------------------------------------------------------
# Doctor
# --------------------------------------------------------------------------


def doctor(box: Toolbox) -> tuple[DoctorRow, ...]:
    """Find every tool of :data:`DOCTOR_TOOLS` and ask for its version.

    Args:
        box: The toolbox.

    Returns:
        One row per tool, in :data:`DOCTOR_TOOLS` order.
    """
    rows = []
    for spec in DOCTOR_TOOLS:
        path = box.find(spec.name)
        version = box.version(spec.name) if path else None
        rows.append(DoctorRow(spec.name, path, version, spec.need, spec.role))
    return tuple(rows)


def doctor_problems(rows: Sequence[DoctorRow]) -> tuple[str, ...]:
    """Name the missing requirements: a simulator (Icarus or Verilator), Yosys, cocotb.

    Args:
        rows: The doctor rows.

    Returns:
        One message per missing requirement; empty when the flow can run.
    """
    found = {row.name for row in rows if row.path}
    problems = []
    if not found & {"iverilog", "verilator"}:
        problems.append("Icarus Verilog (iverilog) or Verilator (verilator) is missing")
    problems += [
        f"{row.name} is missing" for row in rows if row.need == "required" and not row.path
    ]
    return tuple(problems)


def doctor_row_dict(row: DoctorRow) -> dict[str, str | None]:
    """Return the JSON form of a doctor row.

    Args:
        row: The row.

    Returns:
        ``{"name", "path", "version", "need", "role"}``.
    """
    return {
        "name": row.name,
        "path": row.path,
        "version": row.version,
        "need": row.need,
        "role": row.role,
    }
