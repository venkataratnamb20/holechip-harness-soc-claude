"""Lint runs: Verilator ``--lint-only -Wall`` (and Verible when present), waivers applied.

``npu-eda lint`` lints one target of ``eda/config.toml`` as a whole design:

```text
verilator --lint-only -Wall -Wno-fatal --top-module <top> -I<dir>… -D<def>… <sources>
verible-verilog-lint <sources>          # only when installed
```

``-Wno-fatal`` only changes Verilator's exit code (warnings no longer make it
fail); every warning is still printed and becomes a finding. Each finding is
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
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from npu_harness import edaconfig as ec
from npu_harness import edatools as et
from npu_harness import waivers as wv

#: Verilator's flags; ``-Wno-fatal`` keeps warnings from failing the exit code.
FLAGS: tuple[str, ...] = ("--lint-only", "-Wall", "-Wno-fatal")
#: Seconds a lint tool may run.
TIMEOUT = 300.0

_VERILATOR = re.compile(
    r"^%(?P<level>Warning|Error)(?:-(?P<code>[A-Za-z0-9_]+))?: "
    r"(?:(?P<file>[^\s:][^:]*):(?P<line>\d+):(?:\d+:)? )?(?P<message>.*)$"
)
_EXITING = re.compile(r"^Exiting due to ")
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


def verilator_argv(exe: str, target: ec.Target, sources: Sequence[str]) -> list[str]:
    """Build Verilator's lint command line.

    Args:
        exe: The verilator program.
        target: The target.
        sources: Its expanded sources, project-relative.

    Returns:
        The argument vector (run in the project root).
    """
    return [
        exe,
        *FLAGS,
        "--top-module",
        target.top,
        *(f"-I{folder}" for folder in target.include_dirs),
        *(f"-D{define}" for define in target.defines),
        *sources,
    ]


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
    done = box.runner(verilator_argv(verilator, target, sources), root, box.env, timeout)
    findings = parse_verilator(done.output if done else "", root)
    findings += failure_findings("verilator", done, findings, timeout)
    verible = box.find("verible-verilog-lint")
    if verible:
        checked = box.runner([verible, *sources], root, box.env, timeout)
        style = parse_verible(checked.output if checked else "", root)
        findings += style + failure_findings("verible", checked, style, timeout)
    results = lint_results(target.top, apply_waivers(findings, waivers))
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
    inputs = (ec.CONFIG_PATH, *sources, *includes, *((waiver_path,) if waiver_path else ()))
    ok = results["errors"] == 0 and results["warnings"] == 0
    lines = [describe(f) for f in results["findings"] if f["waived_by"] is None]
    summary = (
        f"lint: {results['errors']} errors, {results['warnings']} warnings, "
        f"{results['waived']} waived (target {target.name}, top {target.top})"
    )
    return et.Outcome("lint", ok, params, inputs, results, (*lines, summary))
