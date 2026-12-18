"""Hooks 13 and 15: lint RTL by its target, check the Tiny Tapeout tile files (§11).

``npu-lint --hook`` (the PostToolUse dispatch of Phase 2 §11) sends written
files here through :func:`npu_harness.lint.lint_file`:

* **Hook 13**, RTL (``rtl/**/*.{v,sv,svh}``, ``pilot/tt/src/**/*.{v,sv}``):
  Verilator ``--lint-only -Wall`` of the ``eda/config.toml`` target whose
  sources hold the file (or that includes it), as ``npu-eda lint`` runs it,
  with the Approved waivers of ``docs/design/waivers.md`` applied. The hook
  reports the unwaived findings in the written file and every unwaived error
  of the target (an error stops the whole design). A file no target holds is
  linted alone. A module Verilator read from a file outside the target's
  sources is reported as ``npu`` ``not-in-sources``, as ``npu-eda lint``
  reports it (:func:`npu_harness.edalint.outside_findings`). When Verilator
  is missing, Icarus Verilog parses the same files (``iverilog -t null``,
  ``-g2005`` for a ``verilog`` target of ``.v`` files and ``-g2012``
  otherwise, :func:`icarus_generation`); when neither is installed the hook is
  silent. Tools are found on ``PATH``, then in ``$NPU_EDA_HOME/bin`` and
  ``[tools] home``/bin. When one ``npu-lint`` invocation lints several RTL
  files (:func:`npu_harness.lint.lint_files`: named paths, the whole-project
  scan, a hook payload with several files), :func:`lint_rtl_files` runs the
  tool once per holding target and reports the unwaived findings in every
  linted file of the target, and each unwaived error of the target once.
* **Hook 15**, ``pilot/tt/info.yaml`` and ``pilot/tt/docs/info.md``: the
  ``ttcheck`` rules that need no other file (:func:`npu_harness.tttile.hook_problems`).

Other HDL files (testbenches, formal) keep hook 7.
"""

from __future__ import annotations

import re
import tempfile
from collections.abc import Sequence
from pathlib import Path

from npu_harness import edaconfig as ec
from npu_harness import edalint as el
from npu_harness import edatools as et
from npu_harness import lint
from npu_harness import tttile as tt
from npu_harness import waivers as wv

#: The lint kind of the tile files (hook 15).
TILE = lint.TILE
#: A file's holding target, the target's sources and ``[tools] home`` (:func:`holder`).
Held = tuple[ec.Target | None, tuple[str, ...], str | None]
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


def holders(root: Path, rels: Sequence[str]) -> dict[str, Held]:
    """Find the holding target of several files with one read of the configuration.

    Args:
        root: Project root.
        rels: The files, project-relative.

    Returns:
        For every file what :func:`holder` returns for it alone: the first
        target, in file order, whose sources hold or include it. Each target's
        sources are expanded and scanned for includes once.
    """
    try:
        config = ec.read_config(root)
    except ec.ConfigError:
        return {rel: (None, (rel,), None) for rel in rels}
    found: dict[str, Held] = {}
    for target in config.targets:
        try:
            sources = ec.expand_sources(root, target)
        except ec.ConfigError:
            continue
        members = {*sources, *ec.included_files(root, target, sources)}
        held = (target, sources, config.home)
        found.update({rel: held for rel in rels if rel in members and rel not in found})
    return {rel: found.get(rel, (None, (rel,), config.home)) for rel in rels}


def _find(name: str, tools: lint.Tools, home: str | None) -> str | None:
    """A program on PATH (``tools.which``), else in the EDA folders."""
    eda_env = {"NPU_EDA_HOME": tools.env.get(et.HOME_ENV, "")}
    return tools.which(name) or et.locate(name, eda_env, home)


def icarus_generation(target: ec.Target | None, sources: Sequence[str]) -> str:
    """Return the language generation Icarus Verilog parses a target in.

    Icarus takes one generation for a whole command, not one per file.

    Args:
        target: The holding target, or None for a file linted alone.
        sources: The files parsed.

    Returns:
        ``-g2005`` when every file is Verilog by
        :func:`npu_harness.edaconfig.file_language` (a ``verilog`` target of
        ``.v`` files), else ``-g2012``.
    """
    verilog = target is not None and all(
        ec.file_language(source, target.language) == "verilog" for source in sources
    )
    return "-g2005" if verilog else "-g2012"


def _verilator(
    root: Path,
    rels: Sequence[str],
    exe: str,
    target: ec.Target | None,
    sources: tuple[str, ...],
    tools: lint.Tools,
) -> tuple[lint.Problem, ...]:
    """Run Verilator once on the holding target (or the file) and keep what concerns the hook.

    ``rels`` are the linted files of that target (one file when no target holds
    it); a finding without a file is reported on the first of them.
    """
    first = rels[0]
    with tempfile.TemporaryDirectory(prefix="npu-lint-") as mdir:
        held = el.verilator_argv(exe, target, sources, mdir) if target else None
        done = tools.run(held or [exe, *el.FLAGS, first], root, tools.env, lint.HDL_TIMEOUT)
        read = el.files_read(Path(mdir), root) or ()
    if done is not None and done.timed_out:
        return (lint.Problem(first, "verilator", f"timed out after {lint.HDL_TIMEOUT:g} s"),)
    completed = et.Completed(done.code, done.output, "") if done else None
    findings = el.parse_verilator(done.output if done else "", root)
    findings += el.failure_findings("verilator", completed, findings, lint.HDL_TIMEOUT)
    _, waivers = wv.read_waivers(root)
    outside = []
    if target:
        others = (*ec.included_files(root, target, sources), *read)
        outside = el.outside_findings(root, target, sources, others)
    kept = [
        f
        for f in (*el.apply_waivers(findings, waivers), *outside)
        if f["waived_by"] is None and (f["file"] in rels or f["severity"] == "error")
    ]
    return tuple(
        lint.Problem(
            f["file"] or first,
            f["tool"],
            f"{f['file'] or first}:{f['line']}: {f['severity']} {f['rule']} {f['message']}",
        )
        for f in kept
    )


def _icarus(
    root: Path,
    rels: Sequence[str],
    exe: str,
    target: ec.Target | None,
    sources: tuple[str, ...],
    tools: lint.Tools,
) -> tuple[lint.Problem, ...]:
    """Parse the holding target (or the file) once with Icarus Verilog."""
    argv = [exe, icarus_generation(target, sources), "-t", "null"]
    if target:
        argv += [f"-s{target.top}", *(f"-I{d}" for d in target.include_dirs)]
        argv += [f"-D{d}" for d in target.defines]
    done = tools.run([*argv, *sources], root, tools.env, lint.HDL_TIMEOUT)
    if done is None or done.code == 0:
        return ()
    lines = [m for line in done.output.splitlines() if (m := _ICARUS.match(line))]
    if not lines:
        return (lint.Problem(rels[0], "iverilog", f"iverilog exited {done.code}"),)
    return tuple(lint.Problem(m["file"], "iverilog", m.group(0)) for m in lines)


def _lint_held(
    root: Path, rels: Sequence[str], held: Held, tools: lint.Tools
) -> tuple[lint.Problem, ...]:
    """Lint one holding target (or one unheld file) once, for the files ``rels`` of it."""
    target, sources, home = held
    verilator = _find("verilator", tools, home)
    if verilator:
        return _verilator(root, rels, verilator, target, sources, tools)
    icarus = _find("iverilog", tools, home)
    return _icarus(root, rels, icarus, target, sources, tools) if icarus else ()


def lint_rtl(root: Path, rel: str, tools: lint.Tools) -> tuple[lint.Problem, ...]:
    """Hook 13: lint the target that holds a written RTL file.

    Args:
        root: Project root.
        rel: The written file, project-relative.
        tools: External tool access.

    Returns:
        The problems; nothing when neither Verilator nor Icarus is installed.
    """
    return _lint_held(root, (rel,), holder(root, rel), tools)


def lint_rtl_files(
    root: Path, rels: Sequence[str], tools: lint.Tools
) -> dict[str, tuple[lint.Problem, ...]]:
    """Hook 13 for several RTL files: lint each holding target once.

    Args:
        root: Project root.
        rels: The RTL files, project-relative, each once.
        tools: External tool access.

    Returns:
        The problems by linted file, in the order of ``rels``. Files of one
        target share one run of the tool: each file gets the unwaived findings
        in it, and the first of them also gets what names no linted file (an
        unwaived error elsewhere in the target, a tool failure). A file no
        target holds is linted alone, as :func:`lint_rtl` does.
    """
    held = holders(root, rels)
    groups: dict[tuple[str, str], list[str]] = {}
    for rel in rels:
        target = held[rel][0]
        groups.setdefault((target.name, "") if target else ("", rel), []).append(rel)
    found: dict[str, list[lint.Problem]] = {rel: [] for rel in rels}
    for group in groups.values():
        for problem in _lint_held(root, group, held[group[0]], tools):
            found[problem.path if problem.path in group else group[0]].append(problem)
    return {rel: tuple(problems) for rel, problems in found.items()}


def lint_tile(rel: str, text: str) -> tuple[lint.Problem, ...]:
    """Hook 15: the tile rules of one written file.

    Args:
        rel: ``pilot/tt/info.yaml`` or ``pilot/tt/docs/info.md``.
        text: Its text.

    Returns:
        One ``tt`` problem per rule broken.
    """
    return tuple(lint.Problem(rel, "tt", message) for message in tt.hook_problems(rel, text))
