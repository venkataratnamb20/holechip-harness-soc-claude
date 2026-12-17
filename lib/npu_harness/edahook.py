"""Hooks 13 and 15: lint RTL by its target, check the Tiny Tapeout tile files (§11).

``npu-lint --hook`` (the PostToolUse dispatch of Phase 2 §11) sends written
files here through :func:`npu_harness.lint.lint_file`:

* **Hook 13**, RTL (``rtl/**/*.{v,sv,svh}``, ``pilot/tt/src/**/*.{v,sv}``):
  Verilator ``--lint-only -Wall`` of the ``eda/config.toml`` target whose
  sources hold the file (or that includes it), as ``npu-eda lint`` runs it,
  with the Approved waivers of ``docs/design/waivers.md`` applied. The hook
  reports the unwaived findings in the written file and every unwaived error
  of the target (an error stops the whole design). A file no target holds is
  linted alone. When Verilator is missing, Icarus Verilog parses the same
  files (``iverilog -g2012 -t null``); when neither is installed the hook is
  silent. Tools are found on ``PATH``, then in ``$NPU_EDA_HOME/bin`` and
  ``[tools] home``/bin.
* **Hook 15**, ``pilot/tt/info.yaml`` and ``pilot/tt/docs/info.md``: the
  ``ttcheck`` rules that need no other file (:func:`npu_harness.tttile.hook_problems`).

Other HDL files (testbenches, formal) keep hook 7.
"""

from __future__ import annotations

import re
from pathlib import Path

from npu_harness import edaconfig as ec
from npu_harness import edalint as el
from npu_harness import edatools as et
from npu_harness import lint
from npu_harness import tttile as tt
from npu_harness import waivers as wv

#: The lint kind of the tile files (hook 15).
TILE = "tile"
_RTL = re.compile(r"^(?:rtl/(?:.+/)?[^/]+\.(?:v|sv|svh)|pilot/tt/src/(?:.+/)?[^/]+\.(?:v|sv))$")
_ICARUS = re.compile(r"^(?P<file>[^\s:][^:]*):(?P<line>\d+): (?P<message>.+)$")


def is_rtl(rel: str) -> bool:
    """Whether a project file is RTL that hook 13 lints by its target.

    Args:
        rel: Project-relative POSIX path.

    Returns:
        True for ``rtl/**/*.{v,sv,svh}`` and ``pilot/tt/src/**/*.{v,sv}``.
    """
    return bool(_RTL.match(rel))


def is_tile_file(rel: str) -> bool:
    """Whether a project file is one hook 15 checks.

    Args:
        rel: Project-relative POSIX path.

    Returns:
        True for ``pilot/tt/info.yaml`` and ``pilot/tt/docs/info.md``.
    """
    return rel in (tt.INFO_YAML, tt.INFO_MD)


def holder(root: Path, rel: str) -> tuple[ec.Target | None, tuple[str, ...], str | None]:
    """Find the target whose sources hold (or include) a file.

    Args:
        root: Project root.
        rel: The written file.

    Returns:
        ``(target, its sources, [tools] home)``; ``(None, (rel,), home)`` when
        no target holds it or the configuration cannot be read.
    """
    try:
        config = ec.read_config(root)
    except ec.ConfigError:
        return None, (rel,), None
    for target in config.targets:
        try:
            sources = ec.expand_sources(root, target)
        except ec.ConfigError:
            continue
        if rel in sources or rel in ec.included_files(root, target, sources):
            return target, sources, config.home
    return None, (rel,), config.home


def _find(name: str, tools: lint.Tools, home: str | None) -> str | None:
    """A program on PATH (``tools.which``), else in the EDA folders."""
    eda_env = {"NPU_EDA_HOME": tools.env.get(et.HOME_ENV, "")}
    return tools.which(name) or et.locate(name, eda_env, home)


def _verilator(
    root: Path,
    rel: str,
    exe: str,
    target: ec.Target | None,
    sources: tuple[str, ...],
    tools: lint.Tools,
) -> tuple[lint.Problem, ...]:
    """Run Verilator on the holding target (or the file) and keep what concerns the hook."""
    argv = el.verilator_argv(exe, target, sources) if target else [exe, *el.FLAGS, rel]
    done = tools.run(argv, root, tools.env, lint.HDL_TIMEOUT)
    if done is not None and done.timed_out:
        return (lint.Problem(rel, "verilator", f"timed out after {lint.HDL_TIMEOUT:g} s"),)
    completed = et.Completed(done.code, done.output, "") if done else None
    findings = el.parse_verilator(done.output if done else "", root)
    findings += el.failure_findings("verilator", completed, findings, lint.HDL_TIMEOUT)
    _, waivers = wv.read_waivers(root)
    kept = [
        f
        for f in el.apply_waivers(findings, waivers)
        if f["waived_by"] is None and (f["file"] == rel or f["severity"] == "error")
    ]
    return tuple(
        lint.Problem(
            f["file"] or rel,
            "verilator",
            f"{f['file'] or rel}:{f['line']}: {f['severity']} {f['rule']} {f['message']}",
        )
        for f in kept
    )


def _icarus(
    root: Path,
    rel: str,
    exe: str,
    target: ec.Target | None,
    sources: tuple[str, ...],
    tools: lint.Tools,
) -> tuple[lint.Problem, ...]:
    """Parse the holding target (or the file) with Icarus Verilog."""
    argv = [exe, "-g2012", "-t", "null"]
    if target:
        argv += [f"-s{target.top}", *(f"-I{d}" for d in target.include_dirs)]
        argv += [f"-D{d}" for d in target.defines]
    done = tools.run([*argv, *sources], root, tools.env, lint.HDL_TIMEOUT)
    if done is None or done.code == 0:
        return ()
    lines = [m for line in done.output.splitlines() if (m := _ICARUS.match(line))]
    if not lines:
        return (lint.Problem(rel, "iverilog", f"iverilog exited {done.code}"),)
    return tuple(lint.Problem(m["file"], "iverilog", m.group(0)) for m in lines)


def lint_rtl(root: Path, rel: str, tools: lint.Tools) -> tuple[lint.Problem, ...]:
    """Hook 13: lint the target that holds a written RTL file.

    Args:
        root: Project root.
        rel: The written file, project-relative.
        tools: External tool access.

    Returns:
        The problems; nothing when neither Verilator nor Icarus is installed.
    """
    target, sources, home = holder(root, rel)
    verilator = _find("verilator", tools, home)
    if verilator:
        return _verilator(root, rel, verilator, target, sources, tools)
    icarus = _find("iverilog", tools, home)
    return _icarus(root, rel, icarus, target, sources, tools) if icarus else ()


def lint_tile(rel: str, text: str) -> tuple[lint.Problem, ...]:
    """Hook 15: the tile rules of one written file.

    Args:
        rel: ``pilot/tt/info.yaml`` or ``pilot/tt/docs/info.md``.
        text: Its text.

    Returns:
        One ``tt`` problem per rule broken.
    """
    return tuple(lint.Problem(rel, "tt", message) for message in tt.hook_problems(rel, text))
