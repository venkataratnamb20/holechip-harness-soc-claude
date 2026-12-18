"""Lint what agents write: hooks 7, 8, 10, 12 and 14 of the plan (Phase 2 and 3 contracts §11).

``npu-lint`` picks the checks from the path of a written file:

* **HDL** (``*.sv``, ``*.svh``, ``*.v``, hook 7): ``verilator --lint-only -Wall``
  and ``verible-verilog-lint``, each when it is on PATH.
* **Golden model** (``model/**/*.py``, hook 8): ``ruff check`` when it is on
  PATH, then pytest (when importable) on the touched test file or on
  ``model/tests/test_<stem>.py``, with ``PYTHONPATH=model``, no bytecode, no
  pytest cache and a temporary working directory, so nothing is written under
  ``model/`` (a frozen path after G3).
* **UPF** (``*.upf``, hook 10): no domain created twice, no ``-domain``
  naming a domain the file does not create, and no ``set_isolation
  -no_isolation`` without ``-elements``; then every ``create_power_domain``
  against the Power-domain table of ``power-intent.md`` (the production die),
  isolation for every switchable domain (a ``-no_isolation`` exception does
  not count) and retention for every switchable domain that retains flops
  (Retention neither ``none`` nor ``sram:``, an SRAM macro's own retention
  mode). The optional
  ``constraints/upf/pilot.upf`` is checked on its own, not against the table.
* **SystemRDL** (``*.rdl``, hook 10): balanced braces and at least one
  ``addrmap``.
* **Performance inputs** (``perf/**/*.toml`` outside ``perf/runs/``, hook 10):
  the TOML parses and has the tables of contract §5.2 to §5.4, chosen by the
  file's content (``workload``, ``kpi`` or ``tech``/``objective``/``point``/
  ``sweep``) for files other than ``model.toml``, ``arch.toml`` and
  ``kpis.toml``, and every power, energy or TOPS/W KPI names its ``plane``
  (``core`` or ``supply``); ``npu_harness.perfinputs.lint_text`` decides
  instead when that function exists.

* **SDC** (``constraints/sdc/*.sdc``, hook 14): the file parses
  (:mod:`npu_harness.sdc`), every path exception carries a ``# reason:`` or
  ``# WAIV-NNN`` comment, and, when ``clock-reset.md`` has a Clock table,
  every ``create_clock`` names a Clock-table clock with the period of its
  frequency (within 0.5 %).

Hook 12 (``SubagentStop``) checks the final report of an ``npu:`` subagent:
every prose line that states a number needs an ``[S#]``/``[A#]`` tag, a URL, a
trace ID or a project file path (:func:`unevidenced_lines`).

External tools are optional: a missing one is skipped silently, a timeout is a
problem. Checks on text are pure; :func:`run_command` and :func:`real_tools`
are the I/O edge, and :class:`Tools` lets tests inject both.
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from npu_harness import citations, evidence, hosts, rtlfiles, sdc
from npu_harness.tables import all_rows, find_tables, row_records, split_lines

HDL, GOLDEN, UPF, RDL, PERF = "hdl", "golden", "upf", "rdl", "perf"
#: Hook 14: the SDC files of ``constraints/sdc/`` (Phase 3 contract §11).
SDC = "sdc"
#: Hook 15: the Tiny Tapeout ``info.yaml`` and ``docs/info.md`` (``edahook.TILE`` is this value).
TILE = "tile"
#: The kinds ``npu-lint`` without a path looks for (:func:`find_lintable`); no golden model.
_SCANNED: tuple[str, ...] = (HDL, UPF, RDL, PERF, SDC, TILE)
CLOCK_RESET = "docs/architecture-and-plan/micro-architecture/clock-reset.md"
CLOCK_HEADER: tuple[str, ...] = ("Clock", "Source", "Frequency (MHz)", "Blocks", "Req")
POWER_INTENT = "docs/architecture-and-plan/micro-architecture/power-intent.md"
#: The optional pilot die's UPF: linted on its own, never against power-intent.md.
PILOT_UPF = "constraints/upf/pilot.upf"
DOMAIN_HEADER: tuple[str, ...] = (
    "Domain",
    "Supply",
    "Voltage (V)",
    "States",
    "Switchable",
    "Isolation",
    "Retention",
    "Blocks",
    "Req",
)
HDL_TIMEOUT = 45
RUFF_TIMEOUT = 20
PYTEST_TIMEOUT = 90
#: pytest's exit code when it collected no tests.
_NO_TESTS = 5
_EXCERPT = 12
_HDL_SUFFIXES = (".sv", ".svh", ".v")
_PERF_FILE = re.compile(r"^perf/(?!runs/)(?:[^/]+/)*[^/]+\.toml$")
_SDC_FILE = re.compile(r"^constraints/sdc/[^/]+\.sdc$")
_NONE = re.compile(r"^\s*none(?![\w-])", re.IGNORECASE)
#: A Retention cell kept by an SRAM macro's own retention mode: no set_retention needed.
_SRAM = re.compile(r"^\s*sram\s*:", re.IGNORECASE)
_SKIP_DIRS = frozenset({"node_modules", "__pycache__"})
_CREATE = re.compile(r"^\s*create_power_domain\s+(\S+)")
_DOMAIN_OPT = re.compile(r"-domain\s+(\S+)")
_NO_ISOLATION = re.compile(r"(?<!\S)-no_isolation(?!\S)")
_RDL_NOISE = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"', re.DOTALL)
_ADDRMAP = re.compile(r"\baddrmap\b")
_WL_ID = re.compile(r"^WL-\d{2,}$")
_KPI_ID = re.compile(r"^KPI-\d{2,}$")
_TARGET = re.compile(r"^\s*(?:>=|<=|==|=|≥|≤)\s*-?\d+(?:\.\d+)?\s*$")
_WORKLOAD_KINDS = ("decoder", "encoder", "ops")
_CURSOR_PATH_KEYS = ("file_path", "path", "target_file", "filePath")

#: Phase 2 trace IDs (contract §3), recognised even before the ID registry has them.
PHASE2_IDS = re.compile(
    r"(?<![\w-])(?:RUN-[0-9a-f]{10}|(?:REF|BLK)-[a-z0-9]+(?:-[a-z0-9]+)*"
    r"|(?:TECH|CAND|KPI|DP)-\d{2,}|VP-\d{3,})(?![\w-])"
)
_URL = re.compile(r"https?://\S+")
#: A project file path: one or more folders and a file name with an extension.
_PATH = re.compile(
    r"(?<![\w/.-])(?:\.{1,2}/)?(?:[A-Za-z_.][\w.-]*/)+[\w.-]+\.[A-Za-z][A-Za-z0-9]{0,5}\b"
)
#: An inline code span that names an npu command, whose output is the evidence.
_COMMAND_SPAN = re.compile(r"`[^`\n]*\bnpu-[a-z]+\b[^`\n]*`")

#: A perf-input checker: ``(path, text)`` to problem messages.
PerfChecker = Callable[[str, str], Iterable[str]]
_DEFAULT: Any = object()


@dataclass(frozen=True)
class Problem:
    """One lint finding.

    Attributes:
        path: Project-relative path of the linted file.
        tool: Check or tool that found it (``verilator``, ``pytest``, ``upf`` …).
        message: What is wrong; tool output is shortened.
    """

    path: str
    tool: str
    message: str

    def render(self) -> str:
        """Return ``path: [tool] message``."""
        return f"{self.path}: [{self.tool}] {self.message}"


@dataclass(frozen=True)
class Done:
    """Result of an external tool run.

    Attributes:
        code: Exit code (``-1`` after a timeout).
        output: stdout followed by stderr.
        timed_out: Whether the run hit its timeout.
    """

    code: int
    output: str
    timed_out: bool = False


#: Runs ``argv`` in ``cwd`` (None: a fresh temporary folder) with ``env`` and a
#: timeout; returns None when the program cannot start.
Runner = Callable[[Sequence[str], "Path | None", Mapping[str, str], float], "Done | None"]


@dataclass(frozen=True)
class Tools:
    """The outside world the linters need.

    Attributes:
        run: Runs a program (:func:`run_command`).
        which: Finds a program on PATH (:func:`shutil.which`).
        has_module: Whether a Python module is importable.
        python: The Python interpreter for pytest.
        env: Environment for the tools.
    """

    run: Runner
    which: Callable[[str], str | None]
    has_module: Callable[[str], bool]
    python: str
    env: Mapping[str, str]


# --------------------------------------------------------------------------
# Classification
# --------------------------------------------------------------------------


def kind_of(rel: str) -> str | None:
    """Return which linter a project file needs.

    Args:
        rel: Project-relative POSIX path.

    Returns:
        :data:`TILE`, :data:`HDL`, :data:`GOLDEN`, :data:`UPF`, :data:`RDL`,
        :data:`PERF`, :data:`SDC` or None for files no linter handles.
    """
    from npu_harness import edahook  # hook 15 (Phase 3 contract §11)

    if edahook.is_tile_file(rel):
        return edahook.TILE
    if rel.endswith(_HDL_SUFFIXES):
        return HDL
    if rel.startswith("model/") and rel.endswith(".py"):
        return GOLDEN
    if rel.endswith(".upf"):
        return UPF
    if rel.endswith(".rdl"):
        return RDL
    if _SDC_FILE.match(rel):
        return SDC
    return PERF if _PERF_FILE.match(rel) else None


# --------------------------------------------------------------------------
# UPF
# --------------------------------------------------------------------------


def _upf_commands(text: str) -> tuple[str, ...]:
    """Return the UPF command lines: continuations joined, comments dropped."""
    joined = re.sub(r"\\\r?\n", " ", text)
    lines = (line.strip() for line in joined.splitlines())
    return tuple(line for line in lines if line and not line.startswith("#"))


def _created(text: str) -> tuple[str, ...]:
    """Return every ``create_power_domain`` name, duplicates included."""
    return tuple(m.group(1) for line in _upf_commands(text) if (m := _CREATE.match(line)))


def upf_domains(text: str) -> tuple[str, ...]:
    """Return the power domains a UPF file creates.

    Args:
        text: UPF source.

    Returns:
        Distinct domain names in file order.
    """
    return tuple(dict.fromkeys(_created(text)))


def _names_domain(text: str, command: str, domain: str) -> bool:
    """Return True when a ``command ... -domain <domain>`` line exists.

    A ``set_isolation ... -no_isolation`` line (an exception for named ports)
    does not count: it isolates nothing.
    """
    return any(
        line.split()[0] == command
        and domain in _DOMAIN_OPT.findall(line)
        and not _NO_ISOLATION.search(line)
        for line in _upf_commands(text)
    )


def _unscoped_no_isolation(rel: str, text: str) -> list[Problem]:
    """Flag ``set_isolation ... -no_isolation`` lines without ``-elements``."""
    found = []
    for line in _upf_commands(text):
        words = line.split()
        if words[0] == "set_isolation" and _NO_ISOLATION.search(line) and "-elements" not in words:
            domains = ", ".join(_DOMAIN_OPT.findall(line)) or "its domain"
            message = (
                f"set_isolation {words[1]} -no_isolation has no -elements: it leaves every "
                f"port of {domains} unisolated"
            )
            found.append(Problem(rel, UPF, message))
    return found


def upf_problems(rel: str, text: str, intent: str | None) -> tuple[Problem, ...]:
    """Check a UPF file against the Power-domain table.

    Args:
        rel: Project-relative path of the UPF file.
        text: UPF source.
        intent: Text of ``power-intent.md``, or None when it does not exist.

    Returns:
        Duplicated domains, ``-domain`` options naming a domain the file
        does not create and ``-no_isolation`` strategies without
        ``-elements``; and, when the power intent has a Power-domain table:
        domains missing from the UPF, domains the table does not define,
        switchable domains without an isolating ``set_isolation``, and
        switchable domains that retain state in flops (Retention neither
        ``none`` nor ``sram:``, an SRAM macro's own retention mode) without
        ``set_retention``.
    """
    created = _created(text)
    repeated = [name for name in dict.fromkeys(created) if created.count(name) > 1]
    found = [
        Problem(rel, UPF, f"power domain {name} is created more than once") for name in repeated
    ]
    found += [
        Problem(
            rel,
            UPF,
            f"{line.split()[0]} names power domain {name}, which this file does not create",
        )
        for line in _upf_commands(text)
        for name in _DOMAIN_OPT.findall(line)
        if name not in created
    ]
    found += _unscoped_no_isolation(rel, text)
    rows = all_rows(find_tables(intent or "", DOMAIN_HEADER))
    if not rows:
        return tuple(found)
    table = [row[0] for row in rows]
    found += [
        Problem(rel, UPF, f"power domain {name} of {POWER_INTENT} has no create_power_domain")
        for name in table
        if name not in created
    ]
    found += [
        Problem(
            rel,
            UPF,
            f"create_power_domain {name} is not in the Power-domain table of {POWER_INTENT}",
        )
        for name in dict.fromkeys(created)
        if name not in table
    ]
    switchable = [row for row in rows if row[4].strip().lower() == "yes"]
    for row in switchable:
        name = row[0]
        flops = not (_NONE.match(row[6]) or _SRAM.match(row[6]))
        commands = ("set_isolation", "set_retention") if flops else ("set_isolation",)
        found += [
            Problem(rel, UPF, f"switchable power domain {name} has no {command} -domain {name}")
            for command in commands
            if not _names_domain(text, command, name)
        ]
    return tuple(found)


# --------------------------------------------------------------------------
# SystemRDL
# --------------------------------------------------------------------------


def _blank(match: re.Match[str]) -> str:
    """Replace comment or string text with spaces, keeping line breaks."""
    return re.sub(r"[^\n]", " ", match.group(0))


def rdl_problems(rel: str, text: str) -> tuple[Problem, ...]:
    """Check a SystemRDL file: balanced braces and an ``addrmap``.

    Comments and string literals are ignored.

    Args:
        rel: Project-relative path.
        text: SystemRDL source.

    Returns:
        The first unmatched ``}``, the count of unclosed ``{`` and a missing
        ``addrmap``, in that order.
    """
    code = _RDL_NOISE.sub(_blank, text)
    found: list[Problem] = []
    depth = 0
    for number, line in enumerate(code.split("\n"), start=1):
        for char in line:
            if char == "{":
                depth += 1
            elif char == "}" and depth:
                depth -= 1
            elif char == "}" and not found:
                found.append(Problem(rel, RDL, f"'}}' without a matching '{{' on line {number}"))
    if depth:
        found.append(Problem(rel, RDL, f"{depth} unclosed '{{'"))
    if not _ADDRMAP.search(code):
        found.append(Problem(rel, RDL, "no addrmap: a SystemRDL register map needs one"))
    return tuple(found)


# --------------------------------------------------------------------------
# SDC (hook 14)
# --------------------------------------------------------------------------


def sdc_problems(rel: str, text: str, clock_reset: str | None) -> tuple[Problem, ...]:
    """Check an SDC file's structure against the Clock table.

    Args:
        rel: Project-relative path of the SDC file.
        text: SDC source.
        clock_reset: Text of ``clock-reset.md``, or None when it does not exist.

    Returns:
        Parse problems (unbalanced brackets, clocks without a name or a
        numeric period), path exceptions without a reason or waiver, and,
        when the Clock table exists, clocks it does not define and Clock-table
        clocks whose ``-period`` is not ``1000 / MHz`` within 0.5 %. Which
        clocks each target must create is G5's ``sdc_valid`` question.
    """
    found = sdc.parse(text)
    problems = [*found.problems, *sdc.unjustified(found)]
    rows = [
        row for table in find_tables(clock_reset or "", CLOCK_HEADER) for row in row_records(table)
    ]
    if rows:
        mhz = {row["Clock"]: _frequency(row["Frequency (MHz)"]) for row in rows}
        problems += [
            f"create_clock {name} is not a clock of the Clock table of {CLOCK_RESET}"
            for name in sdc.unknown_clocks(found, mhz)
        ]
        used = {c.name: mhz[c.name] for c in found.clocks if mhz.get(c.name)}
        problems += sdc.clock_problems(found, used)
    return tuple(Problem(rel, SDC, message) for message in problems)


def _frequency(cell: str) -> float | None:
    """Parse a Clock-table frequency (a positive number), or None."""
    try:
        value = float(cell.replace(",", ""))
    except ValueError:
        return None
    return value if value > 0 else None


# --------------------------------------------------------------------------
# Performance inputs
# --------------------------------------------------------------------------


def _tables(data: Mapping[str, Any], key: str) -> list[Mapping[str, Any]] | None:
    """Return an array of tables, or None when it is missing, empty or not tables."""
    value = data.get(key)
    if not isinstance(value, list) or not value or not all(isinstance(v, dict) for v in value):
        return None
    return value


def _filled(value: Any) -> bool:
    """Return True for a non-blank string."""
    return isinstance(value, str) and bool(value.strip())


def _model_rules(data: Mapping[str, Any]) -> list[str]:
    """Basic rules for ``perf/model.toml`` (contract §5.2)."""
    workloads = _tables(data, "workload")
    if workloads is None:
        return ["needs at least one [[workload]] table"]
    found: list[str] = []
    for index, workload in enumerate(workloads):
        wid, kind = workload.get("id"), workload.get("kind")
        if not (isinstance(wid, str) and _WL_ID.match(wid)):
            found.append(f"workload[{index}].id '{wid}' must be a WL- ID")
        if kind not in _WORKLOAD_KINDS:
            found.append(
                f"workload[{index}].kind '{kind}' must be one of: {', '.join(_WORKLOAD_KINDS)}"
            )
        if not _filled(workload.get("source")):
            found.append(f"workload[{index}].source is required (a tag, URL or ID)")
    return found


def _arch_rules(data: Mapping[str, Any]) -> list[str]:
    """Basic rules for ``perf/arch.toml`` (contract §5.3)."""
    tech, objective = data.get("tech"), data.get("objective")
    found: list[str] = []
    if not isinstance(tech, dict):
        found.append("needs a [tech] table")
    elif not _filled(tech.get("source")):
        found.append("[tech].source is required (a tag, URL or ID)")
    if not isinstance(objective, dict):
        found.append("needs an [objective] table")
    elif not _filled(objective.get("metric")):
        found.append("[objective].metric is required")
    if _tables(data, "point") is None and not isinstance(data.get("sweep"), dict):
        found.append("needs at least one [[point]] table or a [sweep] table")
    return found


def _kpi_rules(data: Mapping[str, Any]) -> list[str]:
    """Basic rules for ``perf/kpis.toml`` (contract §5.4)."""
    kpis = _tables(data, "kpi")
    if kpis is None:
        return ["needs at least one [[kpi]] table"]
    found: list[str] = []
    for index, kpi in enumerate(kpis):
        kid, target = kpi.get("id"), kpi.get("target")
        if not (isinstance(kid, str) and _KPI_ID.match(kid)):
            found.append(f"kpi[{index}].id '{kid}' must be a KPI- ID")
        if not _filled(kpi.get("metric")):
            found.append(f"kpi[{index}].metric is required")
        if not (isinstance(target, str) and _TARGET.match(target)):
            found.append(
                f"kpi[{index}].target '{target}' must be a comparator and a number, such as '>= 20'"
            )
        found += _plane_rule(kpi, index)
    return found


#: Metrics whose KPIs state their power plane (contract §5.4).
_PLANE_METRICS = frozenset(
    {"power_w", "avg_power_w", "energy_mj_per_token", "energy_mj_per_inference", "tops_per_w"}
)


def _plane_rule(kpi: Mapping[str, Any], index: int) -> list[str]:
    """A power, energy or TOPS/W KPI names its plane: ``core`` or ``supply``."""
    plane = kpi.get("plane")
    if plane is not None and plane not in ("core", "supply"):
        return [f"kpi[{index}].plane '{plane}' must be core or supply"]
    if plane is None and kpi.get("metric") in _PLANE_METRICS:
        return [f"kpi[{index}].plane is required for metric {kpi['metric']} (core or supply)"]
    return []


_BASIC_RULES: Mapping[str, Callable[[Mapping[str, Any]], list[str]]] = {
    "model.toml": _model_rules,
    "arch.toml": _arch_rules,
    "kpis.toml": _kpi_rules,
}


def _basic_rules(rel: str, data: Mapping[str, Any]) -> Callable[[Mapping[str, Any]], list[str]]:
    """Pick the basic rules: by file name, else by the file's top-level keys."""
    named = _BASIC_RULES.get(rel.rsplit("/", 1)[-1])
    if named is not None or "kpi" in data:
        return named or _kpi_rules
    if "workload" in data:
        return _model_rules
    arch = any(key in data for key in ("tech", "objective", "point", "sweep"))
    return _arch_rules if arch else lambda _data: []


def perf_problems(rel: str, text: str, checker: PerfChecker | None) -> tuple[Problem, ...]:
    """Check a ``perf/*.toml`` input file.

    Args:
        rel: Project-relative path such as ``perf/arch.toml``.
        text: File text.
        checker: The full input checker (``perfinputs.lint_text``), or None
            to apply the basic table rules here.

    Returns:
        Parse errors first; then the checker's or the basic rules' problems.
    """
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return (Problem(rel, PERF, f"not valid TOML: {exc}"),)
    if checker is not None:
        return tuple(Problem(rel, PERF, message) for message in checker(rel, text))
    return tuple(Problem(rel, PERF, message) for message in _basic_rules(rel, data)(data))


def perf_checker() -> PerfChecker | None:
    """Return ``npu_harness.perfinputs.lint_text`` when it exists.

    Returns:
        The checker, or None when the module or the function is missing.
    """
    try:
        module = importlib.import_module("npu_harness.perfinputs")
    except ImportError:
        return None
    found = getattr(module, "lint_text", None)
    return found if callable(found) else None


# --------------------------------------------------------------------------
# External tools
# --------------------------------------------------------------------------


def tool_problems(
    rel: str,
    tool: str,
    done: Done | None,
    timeout: float = 0,
    *,
    tail: bool = False,
    ok_codes: tuple[int, ...] = (0,),
) -> tuple[Problem, ...]:
    """Turn a tool run into problems.

    Args:
        rel: Linted file.
        tool: Tool name.
        done: The run, or None when the tool could not start (skipped).
        timeout: The timeout used, for the message.
        tail: Keep the last output lines (pytest's summary) instead of the first.
        ok_codes: Exit codes that mean success.

    Returns:
        Nothing for a success or a tool that could not start; otherwise one
        problem with the exit code and an excerpt of the output.
    """
    if done is None or (not done.timed_out and done.code in ok_codes):
        return ()
    if done.timed_out:
        return (Problem(rel, tool, f"timed out after {timeout:g} s"),)
    lines = [line for line in done.output.splitlines() if line.strip()]
    excerpt = lines[-_EXCERPT:] if tail else lines[:_EXCERPT]
    body = ":\n" + "\n".join(excerpt) if excerpt else ""
    return (Problem(rel, tool, f"exit {done.code}{body}"),)


def golden_tests(root: Path, rel: str) -> tuple[str, ...]:
    """Return the golden-model tests to run for a changed file.

    Args:
        root: Project root.
        rel: Project-relative path under ``model/``.

    Returns:
        The file itself when it is a test file, else
        ``model/tests/test_<stem>.py`` when it exists, else nothing.
    """
    name = rel.rsplit("/", 1)[-1]
    if name.startswith("test_"):
        return (rel,)
    candidate = f"model/tests/test_{name.removesuffix('.py')}.py"
    return (candidate,) if (root / candidate).is_file() else ()


def _lint_hdl(root: Path, rel: str, tools: Tools) -> tuple[Problem, ...]:
    """Hook 7: run the installed HDL linters on one file (RTL: hook 13, by its target)."""
    from npu_harness import edahook  # hook 13 (Phase 3 contract §11)

    if edahook.is_rtl(rel):
        return edahook.lint_rtl(root, rel, tools)
    target = str(root / rel)
    found: list[Problem] = []
    for name, args in (
        ("verilator", ("--lint-only", "-Wall", target)),
        ("verible-verilog-lint", (target,)),
    ):
        exe = tools.which(name)
        if exe:
            done = tools.run((exe, *args), root, tools.env, HDL_TIMEOUT)
            found += tool_problems(rel, name, done, HDL_TIMEOUT)
    return tuple(found)


def _lint_golden(root: Path, rel: str, tools: Tools) -> tuple[Problem, ...]:
    """Hook 8: ruff, then the matching golden-model tests, writing no caches."""
    found: list[Problem] = []
    ruff = tools.which("ruff")
    if ruff:
        done = tools.run((ruff, "check", str(root / rel)), root, tools.env, RUFF_TIMEOUT)
        found += tool_problems(rel, "ruff", done, RUFF_TIMEOUT)
    tests = golden_tests(root, rel) if tools.has_module("pytest") else ()
    if tests:
        model = str(root / "model")
        extra = tools.env.get("PYTHONPATH")
        env = {
            **tools.env,
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONPATH": f"{model}{os.pathsep}{extra}" if extra else model,
        }
        argv = (tools.python, "-m", "pytest", "-q", "-p", "no:cacheprovider")
        done = tools.run((*argv, *(str(root / t) for t in tests)), None, env, PYTEST_TIMEOUT)
        found += tool_problems(
            rel, "pytest", done, PYTEST_TIMEOUT, tail=True, ok_codes=(0, _NO_TESTS)
        )
    return tuple(found)


def _read(path: Path) -> tuple[str | None, str | None]:
    """Read UTF-8 text: ``(text, None)`` or ``(None, reason)``."""
    try:
        return path.read_text(encoding="utf-8"), None
    except UnicodeDecodeError:
        return None, "not valid UTF-8"
    except OSError as exc:
        return None, exc.strerror or str(exc)


def lint_file(
    root: Path, rel: str, tools: Tools, perf: PerfChecker | None = _DEFAULT
) -> tuple[Problem, ...]:
    """Lint one project file by its kind.

    Args:
        root: Project root.
        rel: Project-relative POSIX path.
        tools: External tool access.
        perf: Checker for ``perf/*.toml``; default :func:`perf_checker`, None
            for the basic rules only.

    Returns:
        The problems; nothing for a file no linter handles or a missing file.
    """
    kind = kind_of(rel)
    path = root / rel
    if kind is None or not path.is_file():
        return ()
    if kind == HDL:
        return _lint_hdl(root, rel, tools)
    if kind == GOLDEN:
        return _lint_golden(root, rel, tools)
    text, problem = _read(path)
    if text is None:
        return (Problem(rel, "read", f"cannot read: {problem}"),)
    if kind == TILE:  # hook 15 (Phase 3 contract §11)
        from npu_harness import edahook

        return edahook.lint_tile(rel, text)
    if kind == UPF:
        intent, _ = (None, None) if rel == PILOT_UPF else _read(root / POWER_INTENT)
        return upf_problems(rel, text, intent)
    if kind == RDL:
        return rdl_problems(rel, text)
    if kind == SDC:
        return sdc_problems(rel, text, _read(root / CLOCK_RESET)[0])
    return perf_problems(rel, text, perf_checker() if perf is _DEFAULT else perf)


def lint_files(
    root: Path, rels: Iterable[str], tools: Tools, perf: PerfChecker | None = _DEFAULT
) -> tuple[Problem, ...]:
    """Lint several project files in one invocation, each RTL target once.

    Args:
        root: Project root.
        rels: Project-relative POSIX paths; a path named twice is linted once.
        tools: External tool access.
        perf: Checker for ``perf/*.toml``, as for :func:`lint_file`.

    Returns:
        The problems, file by file in the order asked. With at most one RTL
        file (hook 13) this is :func:`lint_file` for each path. With several,
        the RTL files that exist are linted through
        :func:`npu_harness.edahook.lint_rtl_files`: one run of the tool per
        holding target instead of one per file, every file's findings kept and
        an error of the target reported once.
    """
    from npu_harness import edahook  # hook 13 (Phase 3 contract §11)

    asked = tuple(dict.fromkeys(rels))
    rtl = tuple(rel for rel in asked if edahook.is_rtl(rel) and (root / rel).is_file())
    shared = edahook.lint_rtl_files(root, rtl, tools) if len(rtl) > 1 else {}
    return tuple(
        problem
        for rel in asked
        for problem in (shared[rel] if rel in shared else lint_file(root, rel, tools, perf))
    )


def find_lintable(root: Path) -> tuple[str, ...]:
    """List the HDL, UPF, SystemRDL, perf-input, SDC and Tiny Tapeout tile files of a project.

    Golden-model Python is left out: it is linted when named, and
    ``npu-perf golden`` runs its whole test suite. Simulation and formal work
    output is left out by the gate's own rule (:func:`rtlfiles.is_work_file`):
    a path with a ``sim_build/`` folder, a file named ``results.xml`` and a
    path under ``formal/<name>_<task>/``. Such files are copies or generated
    code, never design sources.

    Args:
        root: Project root.

    Returns:
        Sorted project-relative paths; hidden, cache, ``node_modules`` and
        work-output folders are skipped (the last are not walked at all).
    """
    found: list[str] = []
    for folder, dirs, files in os.walk(root):
        base = Path(folder).relative_to(root)
        dirs[:] = [
            d
            for d in dirs
            if not d.startswith(".")
            and d not in _SKIP_DIRS
            and not rtlfiles.is_work_file((base / d / "_").as_posix())
        ]
        for name in files:
            rel = (base / name).as_posix()
            if kind_of(rel) in _SCANNED and not rtlfiles.is_work_file(rel):
                found.append(rel)
    return tuple(sorted(found))


# --------------------------------------------------------------------------
# Hook payloads
# --------------------------------------------------------------------------


def hook_paths(payload: Mapping[str, Any]) -> tuple[str, tuple[str, ...]]:
    """Return the host and the files a post-tool hook payload reports as written.

    Args:
        payload: Parsed hook input from Claude Code (``PostToolUse``), Codex
            (``PostToolUse`` with ``apply_patch``), Cursor (``postToolUse``
            or ``afterFileEdit``) or Antigravity.

    Returns:
        ``(host, paths)``; paths may be absolute or relative to the project.
    """
    event = payload.get("hook_event_name")
    if event == "afterFileEdit":
        path = payload.get("file_path")
        return "cursor", (path,) if isinstance(path, str) else ()
    if event == "postToolUse":
        raw = payload.get("tool_input")
        tool_input = raw if isinstance(raw, dict) else {}
        found = next(
            (v for k in _CURSOR_PATH_KEYS if isinstance(v := tool_input.get(k), str)), None
        )
        return "cursor", (found,) if found is not None else ()
    call = hosts.normalise(payload)
    return call.host, call.paths


def hook_reply(host: str, reason: str) -> str:
    """Write a post-tool lint finding in the host's format.

    Args:
        host: ``claude``, ``codex``, ``cursor`` or ``antigravity``.
        reason: What the agent must fix.

    Returns:
        Cursor: ``{"additional_context": …}`` (its post-tool hooks inject
        context and cannot block); every other host: ``{"decision": "block",
        "reason": …}``.
    """
    if host == "cursor":
        return json.dumps({"additional_context": reason}, ensure_ascii=False)
    return json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False)


# --------------------------------------------------------------------------
# Hook 12: numbers in subagent reports
# --------------------------------------------------------------------------


def is_evidenced(line: str) -> bool:
    """Return True when a line cites evidence for its numbers.

    Args:
        line: One line of a report.

    Returns:
        Whether it holds an ``[S#]``/``[A#]`` tag, a URL, a trace ID (Phase 1
        and Phase 2 kinds), a project file path, or an inline code span that
        names an ``npu-`` command.
    """
    return any(
        pattern.search(line)
        for pattern in (
            re.compile(r"\[[SA]\d+\]"),
            _URL,
            citations.ANY_ID,
            PHASE2_IDS,
            _PATH,
            _COMMAND_SPAN,
        )
    )


def unevidenced_lines(text: str) -> tuple[evidence.Finding, ...]:
    """Find report lines that state numbers without evidence.

    Uses the evidence lint of :mod:`npu_harness.evidence` (prose only: tables,
    headings, code blocks, ``## Sources`` and ``## Assumptions`` are skipped;
    dates, stage and gate names, standard names and list numbers are not
    claims) and accepts the evidence of :func:`is_evidenced`.

    Args:
        text: The report (Markdown).

    Returns:
        One finding per defective line.
    """
    stripped = evidence.strip_non_claims(text)
    lines = split_lines(stripped)
    original = split_lines(text)
    return tuple(
        evidence.Finding(number, count, original[number - 1].strip())
        for number, count in evidence.untagged_numbers(stripped)
        if not is_evidenced(lines[number - 1])
    )


def _text_of(content: Any) -> str | None:
    """Return the text of a transcript message's content, or None."""
    if isinstance(content, str):
        return content if content.strip() else None
    if not isinstance(content, list):
        return None
    texts = [
        block["text"]
        for block in content
        if isinstance(block, dict)
        and block.get("type") == "text"
        and isinstance(block.get("text"), str)
    ]
    joined = "\n".join(texts)
    return joined if joined.strip() else None


def last_assistant_text(jsonl: str) -> str | None:
    """Return the text of the last assistant message in a JSON-lines transcript.

    Args:
        jsonl: Transcript text, one JSON object per line.

    Returns:
        The latest assistant message that holds text, or None. Malformed
        lines and tool-only messages are skipped.
    """
    for line in reversed(jsonl.splitlines()):
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(entry, dict):
            continue
        message = entry.get("message")
        message = message if isinstance(message, dict) else {}
        if entry.get("type") != "assistant" and message.get("role") != "assistant":
            continue
        found = _text_of(message.get("content", entry.get("content")))
        if found is not None:
            return found
    return None


# --------------------------------------------------------------------------
# I/O edge
# --------------------------------------------------------------------------


def _execute(argv: Sequence[str], cwd: str, env: Mapping[str, str], timeout: float) -> Done:
    """Run a program to completion or timeout in ``cwd``."""
    try:
        done = subprocess.run(
            list(argv),
            cwd=cwd,
            env=dict(env),
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return Done(-1, "", timed_out=True)
    return Done(done.returncode, done.stdout + done.stderr)


def run_command(
    argv: Sequence[str], cwd: Path | None, env: Mapping[str, str], timeout: float
) -> Done | None:
    """Run an external tool.

    Args:
        argv: Program and arguments.
        cwd: Working directory; None runs in a fresh temporary folder.
        env: Environment.
        timeout: Seconds before the run is stopped.

    Returns:
        The result, or None when the program cannot start.
    """
    try:
        if cwd is not None:
            return _execute(argv, str(cwd), env, timeout)
        with tempfile.TemporaryDirectory(prefix="npu-lint-") as scratch:
            return _execute(argv, scratch, env, timeout)
    except OSError:
        return None


def has_module(name: str) -> bool:
    """Return True when a top-level Python module can be imported.

    Args:
        name: Module name such as ``pytest``.

    Returns:
        Whether the import system finds it.
    """
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def real_tools(env: Mapping[str, str]) -> Tools:
    """Return tool access for the running process.

    Args:
        env: Environment for the tools (usually ``os.environ``).

    Returns:
        The tools.
    """
    return Tools(run_command, shutil.which, has_module, sys.executable, dict(env))
