"""Lint runs: Verilator ``--lint-only -Wall`` (and Verible when present), waivers applied.

``npu-eda lint`` lints one target of ``eda/config.toml`` as a whole design:

```text
verilator --lint-only -Wall -Wno-fatal --top-module <top> [+1364-2005ext+v] \
          -I<dir>… -D<def>… --MMD --Mdir <scratch> <sources>
verible-verilog-lint <sources>          # only when installed
```

``-Wno-fatal`` only changes Verilator's exit code (warnings no longer make it
fail); every warning is still printed and becomes a finding. **Language by
file** (:func:`npu_harness.edaconfig.file_language`): Verilator reads ``.sv``
and ``.svh`` files as SystemVerilog, and ``+1364-2005ext+v`` makes it read
``.v`` files as Verilog-2005 when the target's ``language`` is ``verilog``,
so one target may hold both.

**The files read.** Verilator looks for a module no source declares as
``<module>.v`` or ``<module>.sv`` in the include folders and the project
root, so a design can lint clean on a ``sources`` list that leaves a file
out. ``--MMD --Mdir <scratch>`` makes it write the files it read
(:func:`files_read`); each one that is not a source and declares a module,
and each such file the sources include, is an error finding of tool ``npu``,
rule ``not-in-sources`` (:func:`outside_findings`). No waiver covers it
(``npu`` is not a waiver tool): the gate judges a target's sources, and they
must be the whole design. A Verilator that exits 0 without a dependency file
gives a ``tool-error``, because the files it read are then unknown.

Each finding is
``{tool, rule, severity, file, line, message, waived_by}``: ``rule`` is the
Verilator warning code (``WIDTHTRUNC``, ``UNUSEDSIGNAL`` …; ``error`` for an
error without a code) or the Verible rule name (``syntax-error`` for a parse
error), ``file`` is project-relative when the file is inside the project, and
``waived_by`` is the ``WAIV-`` ID of the first ``Approved`` waiver of
``docs/design/waivers.md`` that covers it (:mod:`npu_harness.waivers`), or
null. A tool that crashes, times out or exits with an error but prints no
finding gives a ``tool-error`` or ``timeout`` error finding.

The ``lint`` results (contract §5.1): ``findings`` (sorted by file, line,
tool, rule), ``errors`` and ``warnings`` (unwaived findings of each severity),
``waived`` (waived findings) and ``top``. The run is ok when ``errors`` and
``warnings`` are both 0. Inputs: ``eda/config.toml``, the sources, every file
they include and the waiver register when it exists.

Parsing and result building are pure; :func:`run_lint` runs the tools.
"""

from __future__ import annotations

import re
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any

from npu_harness import edaconfig as ec
from npu_harness import edatools as et
from npu_harness import rtlfiles
from npu_harness import waivers as wv

#: Verilator's flags; ``-Wno-fatal`` keeps warnings from failing the exit code.
FLAGS: tuple[str, ...] = ("--lint-only", "-Wall", "-Wno-fatal")
#: Makes Verilator read ``.v`` files as Verilog-2005 (a ``verilog`` target).
VERILOG_V = "+1364-2005ext+v"
#: The tool and rule of a module read from a file that is not a source.
OUTSIDE_TOOL = "npu"
OUTSIDE_RULE = "not-in-sources"
#: Seconds a lint tool may run.
TIMEOUT = 300.0

_VERILATOR = re.compile(
    r"^%(?P<level>Warning|Error)(?:-(?P<code>[A-Za-z0-9_]+))?: "
    r"(?:(?P<file>[^\s:][^:]*):(?P<line>\d+):(?:\d+:)? )?(?P<message>.*)$"
)
_EXITING = re.compile(r"^Exiting due to ")
#: One word of a make dependency list (a space inside a path is written ``\ ``).
_DEPENDENCY = re.compile(r"(?:\\.|\S)+")
_MODULE_LINE = re.compile(r"\b(?:macro)?module\b")
_VERIBLE = re.compile(
    r"^(?P<file>[^\s:][^:]*):(?P<line>\d+):(?P<col>\d+)(?:-\d+)?: (?P<message>.*?)"
    r"(?:\s*\[(?P<rule>[A-Za-z0-9_-]+)\])?\s*$"
)


def raw(tool: str, rule: str, severity: str, file: str, line: int, message: str) -> dict[str, Any]:
    """Build an unwaived finding.

    Args:
        tool: ``verilator`` or ``verible``.
        rule: Warning code or rule name.
        severity: ``error`` or ``warning``.
        file: Project-relative file ("" when the tool names none).
        line: 1-based line (0 when unknown).
        message: The tool's message.

    Returns:
        The finding with ``waived_by`` None.
    """
    return {
        "tool": tool,
        "rule": rule,
        "severity": severity,
        "file": file,
        "line": line,
        "message": message,
        "waived_by": None,
    }


def parse_verilator(text: str, root: str | Path) -> list[dict[str, Any]]:
    """Read Verilator's warnings and errors.

    Args:
        text: Verilator's output (it prints to standard error).
        root: Project root, to make absolute paths relative.

    Returns:
        One finding per ``%Warning``/``%Error`` line, in order; the summary
        ``Exiting due to …`` line is not a finding.
    """
    found = []
    for line in text.splitlines():
        match = _VERILATOR.match(line)
        if not match or _EXITING.match(match["message"]):
            continue
        severity = match["level"].lower()
        file = et.project_file(match["file"], root) if match["file"] else ""
        found.append(
            raw(
                "verilator",
                match["code"] or "error",
                severity,
                file,
                int(match["line"] or 0),
                match["message"].strip(),
            )
        )
    return found


def parse_verible(text: str, root: str | Path) -> list[dict[str, Any]]:
    """Read ``verible-verilog-lint`` findings.

    Args:
        text: Its output.
        root: Project root.

    Returns:
        One finding per ``file:line:col: message [rule]`` line: a warning
        with the rule, or a ``syntax-error`` error for a line without one.
    """
    found = []
    for line in text.splitlines():
        match = _VERIBLE.match(line)
        if not match:
            continue
        rule = match["rule"] or "syntax-error"
        severity = "warning" if match["rule"] else "error"
        file = et.project_file(match["file"], root)
        found.append(raw("verible", rule, severity, file, int(match["line"]), match["message"]))
    return found


def failure_findings(
    tool: str, done: et.Completed | None, findings: Sequence[Mapping[str, Any]], timeout: float
) -> list[dict[str, Any]]:
    """Turn a tool that failed without findings into a finding.

    Args:
        tool: Program name.
        done: The run, or None when it could not start.
        findings: What its output gave.
        timeout: The timeout used.

    Returns:
        A ``timeout`` or ``tool-error`` error finding, or nothing.
    """
    if done is None:
        return [raw(tool, "tool-error", "error", "", 0, f"{tool} could not start")]
    if done.timed_out:
        return [raw(tool, "timeout", "error", "", 0, f"{tool} timed out after {timeout:g} s")]
    if done.code == 0 or findings:
        return []
    detail = et.excerpt(done.output)
    message = f"{tool} exited {done.code}" + (f": {detail}" if detail else "")
    return [raw(tool, "tool-error", "error", "", 0, message)]


def apply_waivers(
    findings: Iterable[Mapping[str, Any]], waivers: Sequence[wv.Waiver]
) -> list[dict[str, Any]]:
    """Set each finding's ``waived_by`` from the Waiver table.

    Args:
        findings: Findings of any tool.
        waivers: The Waiver table.

    Returns:
        New findings with ``waived_by`` set (None when nothing waives them).
    """
    return [
        {
            **finding,
            "waived_by": wv.waiver_for(
                waivers, finding["tool"], finding["rule"], finding["file"], finding["line"]
            ),
        }
        for finding in findings
    ]


def lint_results(top: str, findings: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Build the ``lint`` results of contract §5.1.

    Args:
        top: The top module.
        findings: Findings with ``waived_by`` set.

    Returns:
        ``{findings, errors, warnings, waived, top}``; the counts are of
        unwaived errors, unwaived warnings and waived findings.
    """
    ordered = sorted(findings, key=lambda f: (f["file"], f["line"], f["tool"], f["rule"]))
    open_ = [f for f in ordered if f["waived_by"] is None]
    return {
        "findings": ordered,
        "errors": sum(1 for f in open_ if f["severity"] == "error"),
        "warnings": sum(1 for f in open_ if f["severity"] == "warning"),
        "waived": len(ordered) - len(open_),
        "top": top,
    }


def language_flags(target: ec.Target) -> tuple[str, ...]:
    """Return Verilator's language options for a target.

    Args:
        target: The target.

    Returns:
        :data:`VERILOG_V` for a ``verilog`` target, so its ``.v`` files are
        Verilog-2005; nothing otherwise. ``.sv`` and ``.svh`` files are
        SystemVerilog either way.
    """
    return (VERILOG_V,) if target.language == "verilog" else ()


def verilator_argv(
    exe: str, target: ec.Target, sources: Sequence[str], mdir: str | None = None
) -> list[str]:
    """Build Verilator's lint command line.

    Args:
        exe: The verilator program.
        target: The target.
        sources: Its expanded sources, project-relative.
        mdir: An existing scratch folder for the dependency file
            (:func:`files_read`), or None to ask for none.

    Returns:
        The argument vector (run in the project root).
    """
    return [
        exe,
        *FLAGS,
        "--top-module",
        target.top,
        *language_flags(target),
        *(f"-I{folder}" for folder in target.include_dirs),
        *(f"-D{define}" for define in target.defines),
        *(("--MMD", "--Mdir", mdir) if mdir else ()),
        *sources,
    ]


def files_read(mdir: Path, root: str | Path) -> tuple[str, ...] | None:
    """Return the project files Verilator read, from its dependency file.

    Args:
        mdir: The ``--Mdir`` folder of the run.
        root: Project root.

    Returns:
        The prerequisites of ``<mdir>/*.d`` that lie inside the project,
        project-relative, each once, in file order (Verilator's own files and
        anything else outside the project are left out); None when the run
        wrote no dependency file.
    """
    files = sorted(mdir.glob("*.d"))
    if not files:
        return None
    found: list[str] = []
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace").replace("\\\n", " ")
        _, _, prerequisites = text.partition(" : ")
        for word in _DEPENDENCY.findall(prerequisites):
            rel = et.project_file(word.replace("\\ ", " "), root)
            found += [] if PurePosixPath(rel).is_absolute() else [rel]
    return tuple(dict.fromkeys(found))


def outside_message(target: str, modules: Sequence[str], file: str) -> str:
    """Say that modules are read from a file outside a target's sources.

    Args:
        target: The target's name.
        modules: The modules the file declares.
        file: The file, project-relative.

    Returns:
        The message, with a glob to add to ``sources``.
    """
    path = PurePosixPath(file)
    names = f"module {modules[0]} is" if len(modules) == 1 else f"modules {', '.join(modules)} are"
    # "declared in" holds for both tools: Verilator read the file, Yosys could not find the module.
    return (
        f"{names} declared in {file}, which is not one of target {target}'s sources: add it to "
        f'`sources` in {ec.CONFIG_PATH} (for example "{path.parent.as_posix()}/*{path.suffix}")'
    )


def declared_in(root: Path, rel: str) -> tuple[tuple[str, ...], int]:
    """Return the modules a project file declares.

    Args:
        root: Project root.
        rel: The file, project-relative.

    Returns:
        ``(names, line)``: the modules in file order and the line of the
        first declaration; ``((), 0)`` for a file that declares none or
        cannot be read.
    """
    try:
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return (), 0
    names = rtlfiles.declared_modules(text)
    lines = rtlfiles.strip_comments(text).splitlines()
    first = next((n for n, line in enumerate(lines, 1) if _MODULE_LINE.search(line)), 0)
    return names, first


def outside_findings(
    root: Path, target: ec.Target, sources: Sequence[str], read: Iterable[str]
) -> list[dict[str, Any]]:
    """Report the modules a tool read from files that are not the target's sources.

    Args:
        root: Project root.
        target: The target.
        sources: Its expanded sources.
        read: The other project files the tool read: the files the sources
            include and, for Verilator, the files of its dependency file.

    Returns:
        One ``npu`` ``not-in-sources`` error per file outside the sources
        that declares a module, in the order read; ``waived_by`` is None and
        stays so (:func:`run_lint` applies no waiver to it).
    """
    found = []
    for rel in dict.fromkeys(read):
        names, line = ((), 0) if rel in sources else declared_in(root, rel)
        if names:
            message = outside_message(target.name, names, rel)
            found.append(raw(OUTSIDE_TOOL, OUTSIDE_RULE, "error", rel, line, message))
    return found


def no_dependency_file(
    done: et.Completed | None, read: Sequence[str] | None
) -> list[dict[str, Any]]:
    """Report a Verilator run that succeeded without saying which files it read.

    Args:
        done: The run.
        read: What :func:`files_read` returned.

    Returns:
        A ``tool-error`` finding when Verilator exited 0 and wrote no
        dependency file; nothing otherwise (a failed run has its own
        findings).
    """
    if done is None or done.timed_out or done.code != 0 or read is not None:
        return []
    message = "verilator wrote no dependency file (--MMD --Mdir), so the files it read are unknown"
    return [raw("verilator", "tool-error", "error", "", 0, message)]


def describe(finding: Mapping[str, Any]) -> str:
    """Render one finding for a terminal.

    Args:
        finding: A finding.

    Returns:
        ``file:line: severity [tool rule] message``.
    """
    where = f"{finding['file']}:{finding['line']}" if finding["file"] else "(no file)"
    return (
        f"{where}: {finding['severity']} [{finding['tool']} {finding['rule']}] {finding['message']}"
    )


def run_lint(
    root: Path, target: ec.Target, box: et.Toolbox, timeout: float = TIMEOUT
) -> et.Outcome:
    """Lint a target with Verilator, and Verible when it is installed.

    Args:
        root: Project root.
        target: The target.
        box: The toolbox.
        timeout: Seconds each tool may run.

    Returns:
        The outcome of a ``lint`` run.

    Raises:
        MissingTool: When Verilator is not installed.
        ConfigError: When a source pattern matches nothing.
    """
    verilator = box.require("verilator")
    sources = ec.expand_sources(root, target)
    includes = ec.included_files(root, target, sources)
    waiver_path, waivers = wv.read_waivers(root)
    with tempfile.TemporaryDirectory(prefix="npu-eda-lint-") as mdir:
        argv = verilator_argv(verilator, target, sources, mdir)
        done = box.runner(argv, root, box.env, timeout)
        read = files_read(Path(mdir), root)
    findings = parse_verilator(done.output if done else "", root)
    findings += failure_findings("verilator", done, findings, timeout)
    findings += no_dependency_file(done, read)
    others = tuple(dict.fromkeys((*includes, *(read or ()))))
    outside = outside_findings(root, target, sources, others)
    verible = box.find("verible-verilog-lint")
    if verible:
        checked = box.runner([verible, *sources], root, box.env, timeout)
        style = parse_verible(checked.output if checked else "", root)
        findings += style + failure_findings("verible", checked, style, timeout)
    results = lint_results(target.top, [*apply_waivers(findings, waivers), *outside])
    params = {
        "target": target.name,
        "tool": "verilator",
        "tool_version": box.version("verilator"),
        "top": target.top,
        "language": target.language,
        "defines": list(target.defines),
        "include_dirs": list(target.include_dirs),
        "flags": list(FLAGS),
        "verible_version": box.version("verible-verilog-lint") if verible else None,
    }
    extra = tuple(rel for rel in others if rel not in sources)
    inputs = (ec.CONFIG_PATH, *sources, *extra, *((waiver_path,) if waiver_path else ()))
    ok = results["errors"] == 0 and results["warnings"] == 0
    lines = [describe(f) for f in results["findings"] if f["waived_by"] is None]
    summary = (
        f"lint: {results['errors']} errors, {results['warnings']} warnings, "
        f"{results['waived']} waived (target {target.name}, top {target.top})"
    )
    return et.Outcome("lint", ok, params, inputs, results, (*lines, summary))
