"""G5 RTL-freeze checks (Phase 3 contract §6), registered in :mod:`npu_harness.checks`.

Every check has the gate-check signature ``check(snapshot, artifacts) ->
(passed, detail)`` and reads the snapshot only. What G5 judges:

* **Judged target and blocks.** For an open-shuttle pilot (the state's
  ``pilot``, default ``open-shuttle``) G5 judges the ``pilot`` target of
  ``eda/config.toml`` and the pilot blocks: the Block-table blocks named in the
  pilot-die power-domain table or given an ``Area (pilot)`` row in
  block-budget.md. Any other project is judged on its ``production`` target
  and every block of the Block table (:func:`judged_targets`,
  :func:`judged_blocks`).
* **Runs.** A check that reads an EDA run takes, per judged target, the
  newest record by ``created`` among the fresh records of that kind whose
  ``params.target`` is the target and whose engine is ``npu-eda`` at engine
  version :data:`EDA_ENGINE_VERSION` or later (:func:`latest_run`). A stale
  record (an input changed) or one of an older or non-numeric engine version
  is not evidence.
* **Waivers.** A finding is waived when its ``waived_by`` names a waiver of
  waivers.md whose Status is ``Approved`` and whose Tool is the finding's: the
  finding's ``tool`` for a lint run, ``dft`` for a dftcheck run
  (:func:`waived`). A waiver whose Expiry is a gate cannot carry a finding
  through that gate: it is expired once the gate is passed or waived, and
  while that gate or a later one is being judged.
* **Sources.** A target's sources are the snapshot files its globs match
  (:func:`npu_harness.rtlfiles.target_files`, the expansion ``npu-eda`` runs
  its tools on); a module or instance is present when one of them declares
  the module (and, for ``<module>.<instance>``, the instance name appears as
  an identifier in that module).
* **Configuration.** ``eda/config.toml`` is read with the EDA engines' parser
  (:func:`npu_harness.rtlfiles.targets`). A file they reject, a source glob
  of a judged target that matches no file and a judged source that cannot be
  read each fail every check that reads the judged targets, with the problem
  ``npu-eda`` prints (:func:`_judged`).

Everything here is pure.
"""

from __future__ import annotations

import fnmatch
import re
import tomllib
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import replace
from typing import Any

from npu_harness import (
    checks,
    citations,
    guard,
    ids,
    layout,
    rtlfiles,
    runs,
    sdc,
    validators,
    versioning,
)
from npu_harness.checks import Snapshot, _require, _rows_of, _signoff_problems, _verdict
from npu_harness.layout import PILOT_TARGET, PRODUCTION_TARGET
from npu_harness.tables import find_tables

#: The EDA engine and the version whose results the checks read (Phase 3 §5.1).
EDA_ENGINE = "npu-eda"
EDA_ENGINE_VERSION = "1"
#: The G5 param: the share of the tile the quick-synthesis area must leave free.
DEFAULT_HEADROOM_PCT = 40.0
#: The command that records a run of each kind.
_COMMANDS: Mapping[str, str] = {
    "lint": "npu-eda lint",
    "sim": "npu-eda sim",
    "synth": "npu-eda synth",
    "dftcheck": "npu-eda dftcheck",
    "ttcheck": "npu-eda tt check",
}
#: Waiver tools whose findings EDA runs list, and the run kind that lists them.
_TOOL_RUNS: Mapping[str, str] = {"verilator": "lint", "verible": "lint", "dft": "dftcheck"}
#: The Tiny Tapeout reset (always a top-level input of a tile).
_TT_RESET = "rst_n"
#: The waiver Rule that covers a top-level port without an I/O delay.
IO_DELAY_RULE = "io-delay"
_COVERS: Mapping[str, tuple[str, ...]] = {
    PILOT_TARGET: (PILOT_TARGET, "both"),
    PRODUCTION_TARGET: (PRODUCTION_TARGET, "both"),
}
_EMPTY = ("—", "–", "-", "", "n/a")


# --------------------------------------------------------------------------
# What G5 judges
# --------------------------------------------------------------------------


def judged_targets(snap: Snapshot) -> tuple[str, ...]:
    """Return the ``eda/config.toml`` target names G5 judges.

    Args:
        snap: Project snapshot.

    Returns:
        ``("pilot",)`` for an open-shuttle pilot, else ``("production",)``.
    """
    return (PILOT_TARGET,) if checks.open_shuttle(snap.files) else (PRODUCTION_TARGET,)


def _pilot_blocks(snap: Snapshot) -> set[str]:
    """Return the blocks of the pilot-die domains and the ``Area (pilot)`` budget rows."""
    intent = snap.files.get(snap.layout.path("power_intent"), "")
    budget = snap.files.get(snap.layout.path("block_budget"), "")
    domains = checks._ids_in(_rows_of(intent, "pilot_domain"), "Blocks", "BLK")
    areas = {row["Block"] for row in _rows_of(budget, "budget") if row["Metric"] == "Area (pilot)"}
    return domains | areas


def judged_blocks(snap: Snapshot) -> tuple[str, ...]:
    """Return the blocks whose RTL G5 judges, in Block-table order.

    Args:
        snap: Project snapshot.

    Returns:
        The pilot blocks for an open-shuttle pilot, else every block.
    """
    text = snap.files.get(snap.layout.path("arch_spec"), "")
    blocks = tuple(row["ID"] for row in _rows_of(text, "block"))
    if not checks.open_shuttle(snap.files):
        return blocks
    pilot = _pilot_blocks(snap)
    return tuple(block for block in blocks if block in pilot)


def _config(snap: Snapshot) -> tuple[dict[str, rtlfiles.Target], list[str]]:
    """Return the targets of ``eda/config.toml`` and its problems (missing included)."""
    text = snap.files.get(rtlfiles.EDA_CONFIG)
    if text is None:
        return {}, [checks._absent(snap, rtlfiles.EDA_CONFIG)]
    found, problems = rtlfiles.targets(text)
    return found, list(problems)


def _judged(snap: Snapshot) -> tuple[list[rtlfiles.Target], list[str]]:
    """Return the judged targets of ``eda/config.toml`` and the problems finding them.

    The problems are those of the file (:func:`_config`), a judged target the
    file does not define, a source glob of a judged target that matches no
    file (as ``npu-eda`` reports it) and a judged source that exists but
    cannot be read.
    """
    found, problems = _config(snap)
    if not found:
        return [], problems
    judged = [found[name] for name in judged_targets(snap) if name in found]
    problems += [
        f"{rtlfiles.EDA_CONFIG} has no [[target]] named {name} (the target G5 judges)"
        for name in judged_targets(snap)
        if name not in found
    ]
    known = (*snap.files, *snap.unreadable)
    for target in judged:
        problems += rtlfiles.source_problems(target, known)
        problems += [
            checks._absent(snap, path) for path in rtlfiles.target_files(target, snap.unreadable)
        ]
    return judged, problems


# --------------------------------------------------------------------------
# Runs
# --------------------------------------------------------------------------


def current_engine(record: runs.RunRecord) -> bool:
    """Tell whether a run was recorded by ``npu-eda`` at the current engine version or later.

    Args:
        record: A run record.

    Returns:
        False for another engine, an older version or a non-numeric version.
    """
    version = record.engine_version
    return (
        record.engine == EDA_ENGINE
        and version.isdigit()
        and int(version) >= int(EDA_ENGINE_VERSION)
    )


def _eda_records(snap: Snapshot) -> dict[str, runs.RunRecord]:
    """Return the parsed records of the EDA store."""
    return runs.parse_records(snap.files, runs.EDA_RUN_DIR)[0]


def _of(snap: Snapshot, kind: str, target: str) -> list[runs.RunRecord]:
    """Return the EDA records of a kind and target."""
    return [
        r
        for r in _eda_records(snap).values()
        if r.kind == kind and r.params.get("target") == target
    ]


def stale_inputs(record: runs.RunRecord, snap: Snapshot) -> tuple[str, ...]:
    """Return an EDA run's changed inputs, work files aside.

    Args:
        record: The run.
        snap: Project snapshot (its input digests).

    Returns:
        The recorded inputs whose digest differs now, leaving out work output
        (:func:`rtlfiles.is_work_file`), which no check reads.
    """
    inputs = {p: d for p, d in record.inputs.items() if not rtlfiles.is_work_file(p)}
    return runs.stale_inputs(replace(record, inputs=inputs), snap.inputs)


def _usable(snap: Snapshot, record: runs.RunRecord) -> bool:
    """Tell whether a record is evidence: current engine and fresh inputs."""
    return current_engine(record) and not stale_inputs(record, snap)


def latest_run(snap: Snapshot, kind: str, target: str) -> runs.RunRecord | None:
    """Return the latest fresh run of a kind and target.

    Args:
        snap: Project snapshot.
        kind: An EDA run kind (``lint``, ``sim``, ``synth``, ``dftcheck``, ``ttcheck``).
        target: The ``params.target`` the run must have.

    Returns:
        The newest by ``created`` among the fresh records of the current
        engine, or None.
    """
    usable = [r for r in _of(snap, kind, target) if _usable(snap, r)]
    return max(usable, key=lambda r: r.created) if usable else None


def _no_run(snap: Snapshot, kind: str, target: str) -> str:
    """Explain the missing run of a kind and target, with the command that records one."""
    unusable = len(_of(snap, kind, target))
    why = f" ({unusable} stale or of an older engine)" if unusable else ""
    return f"no fresh {kind} run of target {target}{why}; run `{_COMMANDS[kind]} --target {target}`"


def _findings(record: runs.RunRecord) -> list[Mapping[str, Any]] | None:
    """Return a run's ``results.findings``, or None when it is not a list."""
    value = record.results.get("findings")
    return [f for f in value if isinstance(f, dict)] if isinstance(value, list) else None


def _number(value: Any) -> float | None:
    """Return a JSON number as a float, or None."""
    return checks._numeric(value)


# --------------------------------------------------------------------------
# Waivers and sources
# --------------------------------------------------------------------------


def waiver_rows(snap: Snapshot) -> tuple[Mapping[str, str], ...]:
    """Return the rows of waivers.md's Waiver table.

    Args:
        snap: Project snapshot.

    Returns:
        Header-to-cell rows (empty without the file or the table).
    """
    return _rows_of(snap.files.get(snap.layout.path("waivers"), ""), "waiver")


def approved_waivers(snap: Snapshot) -> dict[str, Mapping[str, str]]:
    """Return the ``Approved`` waivers by ID.

    Args:
        snap: Project snapshot.

    Returns:
        Waiver ID to its row.
    """
    return {row["ID"]: row for row in waiver_rows(snap) if row["Status"] == "Approved"}


def waived(
    finding: Mapping[str, Any], approved: Mapping[str, Mapping[str, str]], tool: str
) -> bool:
    """Tell whether a finding is waived.

    Args:
        finding: A finding of a lint or dftcheck run.
        approved: The Approved waivers (:func:`approved_waivers`).
        tool: The waiver Tool that may waive it: the finding's ``tool`` for
            lint, ``dft`` for dftcheck.

    Returns:
        True when its ``waived_by`` names an Approved waiver of that tool.
    """
    row = approved.get(str(finding.get("waived_by")))
    return row is not None and row["Tool"] == tool


def finding_tool(kind: str, finding: Mapping[str, Any]) -> str:
    """Return the waiver Tool that may waive a finding of a run kind.

    Args:
        kind: ``lint`` or ``dftcheck``.
        finding: The finding.

    Returns:
        The finding's ``tool`` for lint, else ``dft``.
    """
    return str(finding.get("tool")) if kind == "lint" else "dft"


def _approved_of(snap: Snapshot, waiver: str, tool: str) -> bool:
    """Tell whether a waiver ID is Approved for a tool."""
    row = approved_waivers(snap).get(waiver)
    return row is not None and row["Tool"] == tool


def _sources(snap: Snapshot, targets: Iterable[rtlfiles.Target]) -> dict[str, str]:
    """Return the source files of targets that the snapshot holds."""
    return {
        path: snap.files[path]
        for target in targets
        for path in rtlfiles.target_files(target, snap.files)
    }


def _declared(sources: Mapping[str, str]) -> dict[str, str]:
    """Map each module the sources declare to its file (the first one)."""
    found: dict[str, str] = {}
    for path, text in sources.items():
        for name in rtlfiles.declared_modules(text):
            found.setdefault(name, path)
    return found


def _instance_problem(
    ref: str, sources: Mapping[str, str], table: set[str] | None = None
) -> str | None:
    """Explain why ``<module>`` or ``<module>.<instance>`` is not in the sources.

    Args:
        ref: The reference.
        sources: The judged targets' source files.
        table: The Module table's module names, when the module must be one.
    """
    module, _, rest = ref.partition(".")
    if table is not None and module not in table:
        return f"{ref}: {module} is not a module of the Module table"
    declared = _declared(sources)
    if module not in declared:
        return f"{ref}: no source of the judged target declares module {module}"
    instance = rest.split(".")[0]
    text = rtlfiles.module_text(sources[declared[module]], module) or ""
    if instance and instance not in rtlfiles.identifiers(text):
        return f"{ref}: module {module} has no instance {instance}"
    return None


def _module_rows(snap: Snapshot) -> tuple[Mapping[str, str], ...]:
    """Return the Module-table rows of rtl-design.md."""
    return _rows_of(snap.files.get(snap.layout.path("rtl_design"), ""), "module")


def _empty(cell: str) -> bool:
    """Tell whether a cell states no value."""
    return cell.strip() in _EMPTY


# --------------------------------------------------------------------------
# rtl_plan_valid, ip_valid
# --------------------------------------------------------------------------


def _file_problems(snap: Snapshot, rows: Iterable[Mapping[str, str]]) -> list[str]:
    """Report Module rows whose File is missing or does not declare the module.

    A ``Deferred`` row without a File (``—``, which the Module-table rules
    allow only there) names no file to check.
    """
    problems = []
    for row in rows:
        if _empty(row["File"]):
            continue
        text = snap.files.get(row["File"])
        if text is None:
            problems.append(f"{row['Module']}: {checks._absent(snap, row['File'])}")
        elif row["Module"] not in rtlfiles.declared_modules(text):
            problems.append(
                f"{row['Module']}: {row['File']} does not declare module {row['Module']}"
            )
    return problems


def _coverage_problems(
    snap: Snapshot, rows: tuple[Mapping[str, str], ...], targets: list[rtlfiles.Target]
) -> list[str]:
    """Report judged blocks without an Implemented module in each judged target's sources."""
    problems = []
    for target in targets:
        files = set(rtlfiles.target_files(target, snap.files))
        covers = _COVERS.get(target.name, (target.name, "both"))
        built = {
            row["Block"]
            for row in rows
            if row["Status"] == "Implemented" and row["Target"] in covers and row["File"] in files
        }
        problems += [
            f"{block} has no Implemented module of target {target.name} in its sources "
            f"({', '.join(target.sources) or 'none'})"
            for block in judged_blocks(snap)
            if block not in built
        ]
    return problems


def rtl_plan_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the Module table: files declare modules, every judged block implemented, signed off.

    A ``Deferred`` row (with its Note, and with a File or ``—``) is allowed
    only for a block G5 does not judge; every judged block has an
    ``Implemented`` module whose Target covers the judged target and whose
    File is among that target's sources; and every block of the Block table
    has at least one row, so a block without RTL is stated as ``Deferred``
    with its reason instead of being left out.
    """
    texts, missing = _require(snap, "rtl_design", "arch_spec")
    if missing:
        return False, missing
    errors = checks._document_errors(snap, "rtl_design")
    if errors:
        return False, errors
    rows = _module_rows(snap)
    targets, problems = _judged(snap)
    judged = set(judged_blocks(snap))
    unknown = sorted({row["Block"] for row in rows} - checks._defined_blocks(snap))
    if unknown:
        problems.append(f"modules of undefined blocks: {', '.join(unknown)}")
    problems += _file_problems(snap, rows)
    problems += [
        f"{row['Module']}: {row['Block']} is judged at G5 and cannot be Deferred"
        for row in rows
        if row["Status"] == "Deferred" and row["Block"] in judged
    ]
    problems += _coverage_problems(snap, rows, targets)
    listed = {row["Block"] for row in rows}
    blocks = _rows_of(texts["arch_spec"], "block")
    problems += [
        f"{block['ID']} has no Module row: list its module as Implemented, or as Deferred "
        "with File — and the reason in the Note"
        for block in blocks
        if block["ID"] not in listed
    ]
    problems += _signoff_problems(snap, "rtl_design")
    names = ", ".join(t.name for t in targets)
    deferred = sum(1 for row in rows if row["Status"] == "Deferred")
    return _verdict(
        problems,
        f"{len(rows)} modules ({deferred} Deferred); {len(judged)} judged blocks implemented "
        f"in target {names}; every block has a row; signed off",
    )


def is_permissive(license_cell: str) -> bool:
    """Tell whether an SPDX licence expression is permissive or open hardware.

    Args:
        license_cell: An IP row's License, such as ``MIT OR GPL-2.0-only``.

    Returns:
        True when some ``OR`` alternative has every ``AND`` part (its ``WITH``
        exception dropped) in :data:`npu_harness.layout.PERMISSIVE_LICENSES`.
    """
    alternatives = (part.split(" AND ") for part in license_cell.split(" OR "))
    return any(
        all(item.split(" WITH ")[0].strip() in layout.PERMISSIVE_LICENSES for item in parts)
        for parts in alternatives
    )


def ip_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the IP table: blocks defined, other licences waived.

    A licence that is not permissive (:func:`is_permissive`) needs an
    ``Approved`` waiver with Tool ``ip`` and Rule the IP row's ID, and the
    row's Note must name that waiver's ``WAIV-NNN``.
    """
    texts, missing = _require(snap, "rtl_design")
    if missing:
        return False, missing
    errors = checks._document_errors(snap, "rtl_design")
    if errors:
        return False, errors
    rows = _rows_of(texts["rtl_design"], "ip")
    if not rows:
        return True, "no integrated IP (rtl-design.md has no IP table)"
    unknown = sorted(checks._ids_in(rows, "Blocks", "BLK") - checks._defined_blocks(snap))
    problems = [f"IP of undefined blocks: {', '.join(unknown)}"] if unknown else []
    waivers = approved_waivers(snap)
    others = [row for row in rows if not is_permissive(row["License"])]
    problems += [
        f"{row['ID']} ({row['License']}) needs an Approved ip waiver "
        f"(Tool ip, Rule {row['ID']}) named in its Note"
        for row in others
        if not _ip_waived(row, waivers)
    ]
    return _verdict(problems, f"{len(rows)} IP rows; {len(others)} non-permissive licences waived")


def _ip_waived(row: Mapping[str, str], waivers: Mapping[str, Mapping[str, str]]) -> bool:
    """Tell whether the IP row's Note names an Approved ip waiver of its ID."""
    named = (waivers.get(ref) for ref in ids.find_ids(row["Note"], ("WAIV",)))
    return any(w is not None and w["Tool"] == "ip" and w["Rule"] == row["ID"] for w in named)


# --------------------------------------------------------------------------
# lint_clean, waivers_valid, dft_rules_clean
# --------------------------------------------------------------------------


def unwaived(
    snap: Snapshot, record: runs.RunRecord, errors_only: bool
) -> tuple[list[Mapping[str, Any]] | None, int]:
    """Return a lint or dftcheck run's unwaived findings and its finding count.

    Args:
        snap: Project snapshot (for the waivers).
        record: The run.
        errors_only: Judge only findings of severity ``error``.

    Returns:
        ``(unwaived findings, number of findings)``; ``(None, 0)`` when
        ``results.findings`` is not a list.
    """
    findings = _findings(record)
    if findings is None:
        return None, 0
    approved = approved_waivers(snap)
    judged = (f for f in findings if not errors_only or f.get("severity") == "error")
    left = [f for f in judged if not waived(f, approved, finding_tool(record.kind, f))]
    return left, len(findings)


def _where(finding: Mapping[str, Any]) -> str:
    """Name a finding: its rule and location."""
    place = finding.get("file") or finding.get("object") or "?"
    line = f":{finding['line']}" if finding.get("line") else ""
    return f"{finding.get('rule', '?')} at {place}{line}"


def _finding_check(snap: Snapshot, kind: str, errors_only: bool) -> tuple[list[str], list[str]]:
    """Judge the findings of the latest fresh run of a kind per judged target.

    Returns:
        ``(problems, summaries)``.
    """
    targets, problems = _judged(snap)
    done = []
    for target in targets:
        record = latest_run(snap, kind, target.name)
        if record is None:
            problems.append(_no_run(snap, kind, target.name))
            continue
        left, total = unwaived(snap, record, errors_only)
        if left is None:
            problems.append(f"{record.id}: results.findings is not a list")
        elif left:
            shown = "; ".join(_where(f) for f in left[:3])
            what = "errors" if errors_only else "findings"
            problems.append(f"{record.id} ({target.name}): {len(left)} unwaived {what}: {shown}")
        else:
            done.append(f"{record.id} ({target.name}, {total} findings, all waived or none)")
    return problems, done


def lint_clean(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that the latest fresh lint run of each judged target has no unwaived finding.

    Every finding, error or warning, needs a ``waived_by`` naming an
    ``Approved`` waiver.
    """
    problems, done = _finding_check(snap, "lint", errors_only=False)
    return _verdict(problems, "lint clean: " + "; ".join(done))


def dft_rules_clean(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that the latest fresh dftcheck run of each judged target has no unwaived error."""
    problems, done = _finding_check(snap, "dftcheck", errors_only=True)
    return _verdict(problems, "DFT rules clean: " + "; ".join(done))


def _expired(snap: Snapshot, row: Mapping[str, str]) -> str | None:
    """Explain why an open waiver is past its expiry (a gate or a date), or return None."""
    expiry = row["Expiry"]
    if expiry.startswith("G"):
        gates = checks.state_data(snap.files).get("gates")
        entry = gates.get(expiry) if isinstance(gates, dict) else None
        status = entry.get("status") if isinstance(entry, dict) else None
        if status in ("passed", "waived"):
            return f"{row['ID']} expired when {expiry} was recorded ({status})"
        if snap.gate and int(expiry[1:]) <= int(snap.gate[1:]):
            return (
                f"{row['ID']} expires at {expiry}, which {snap.gate} reaches; "
                "fix the finding or renew it"
            )
        return None
    if expiry < snap.today:
        return f"{row['ID']} expired on {expiry} (today is {snap.today})"
    return None


def _latest_findings(snap: Snapshot, kind: str) -> tuple[list[Mapping[str, Any]], list[str]]:
    """Return the findings of the latest fresh run of a kind of every target, and those runs."""
    targets = {r.params.get("target") for r in _eda_records(snap).values() if r.kind == kind}
    names = sorted(t for t in targets if isinstance(t, str))
    latest = [r for r in (latest_run(snap, kind, t) for t in names) if r is not None]
    return [f for record in latest for f in _findings(record) or []], [r.id for r in latest]


def _waives_something(row: Mapping[str, str], kind: str, findings: list[Mapping[str, Any]]) -> bool:
    """Tell whether a waiver is named by a finding of its tool (lint) or by any finding (dft)."""
    return any(
        f.get("waived_by") == row["ID"] and (kind != "lint" or f.get("tool") == row["Tool"])
        for f in findings
    )


def waivers_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the Waiver table: valid rows, none expired, none stale.

    A waiver that is not ``Closed`` expires when its Expiry gate is passed or
    waived, or after its Expiry date. An ``Approved`` waiver of a tool whose
    runs list findings (``verilator`` and ``verible``: lint; ``dft``:
    dftcheck) must be named by the ``waived_by`` of a finding of that tool in
    the latest fresh run of that kind of some target, when such runs exist.
    """
    texts, missing = _require(snap, "waivers")
    if missing:
        return False, missing
    errors = checks._document_errors(snap, "waivers")
    if errors:
        return False, errors
    if not find_tables(texts["waivers"], layout.HEADERS["waiver"]):
        header = " | ".join(layout.HEADERS["waiver"])
        return False, f"waivers.md has no Waiver table (| {header} |); keep it empty when none"
    rows = waiver_rows(snap)
    problems = [p for row in rows if row["Status"] != "Closed" and (p := _expired(snap, row))]
    for tool, kind in _TOOL_RUNS.items():
        findings, latest = _latest_findings(snap, kind)
        if not latest:
            continue
        problems += [
            f"{row['ID']} ({tool} {row['Rule']}) waives nothing in {', '.join(latest)}; "
            "close it (Status Closed)"
            for row in rows
            if row["Status"] == "Approved"
            and row["Tool"] == tool
            and not _waives_something(row, kind, findings)
        ]
    approved = sum(row["Status"] == "Approved" for row in rows)
    return _verdict(problems, f"{len(rows)} waivers ({approved} Approved); none expired or stale")


# --------------------------------------------------------------------------
# cdc_reviewed, sdc_valid
# --------------------------------------------------------------------------

_CROSSING = ("From clock", "To clock", "Signal", "Synchronizer")


def cdc_reviewed(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the CDC review: every judged S5 crossing reviewed or waived, instances real.

    A judged crossing is an S5 CDC row whose Block is judged; its review row
    has the same From clock, To clock, Signal and Synchronizer and Status
    ``Reviewed`` or an ``Approved`` ``cdc`` waiver. Every review row is an S5
    row, and its Instance is a Module-table module (or ``<module>.<instance>``)
    declared in the judged target's sources.
    """
    texts, missing = _require(snap, "cdc_review", "clock_reset", "rtl_design")
    if missing:
        return False, missing
    errors = checks._document_errors(snap, "cdc_review")
    if errors:
        return False, errors
    judged = set(judged_blocks(snap))
    crossings = [r for r in _rows_of(texts["clock_reset"], "cdc") if r["Block"] in judged]
    s5 = {tuple(r[c] for c in _CROSSING) for r in _rows_of(texts["clock_reset"], "cdc")}
    reviews = {
        tuple(r[c] for c in _CROSSING): r for r in _rows_of(texts["cdc_review"], "cdc_review")
    }
    targets, problems = _judged(snap)
    sources = _sources(snap, targets)
    table = {row["Module"] for row in _module_rows(snap)}
    for row in crossings:
        key = tuple(row[c] for c in _CROSSING)
        label = f"{key[0]} -> {key[1]} {key[2]} ({row['Block']})"
        review = reviews.get(key)
        if review is None:
            problems.append(f"{label} has no CDC review row")
        elif review["Status"] != layout.REVIEWED and not _approved_of(
            snap, review["Status"], "cdc"
        ):
            problems.append(f"{label}: {review['Status']} is not an Approved cdc waiver")
    for key, review in reviews.items():
        if key not in s5:
            problems.append(
                f"review row {key[0]} -> {key[1]} {key[2]} is not a row of the S5 CDC table"
            )
        found = _instance_problem(review["Instance"], sources, table)
        problems += [found] if found else []
    problems += _signoff_problems(snap, "cdc_review")
    return _verdict(problems, f"{len(crossings)} judged crossings reviewed; signed off")


def _wanted_clocks(snap: Snapshot) -> dict[str, float]:
    """Return the Clock-table clocks whose Blocks meet the judged blocks, with their MHz."""
    judged = set(judged_blocks(snap))
    text = snap.files.get(snap.layout.path("clock_reset"), "")
    wanted: dict[str, float] = {}
    for row in _rows_of(text, "clock"):
        mhz = validators.parse_value(row["Frequency (MHz)"])
        if mhz and set(ids.find_ids(row["Blocks"], ("BLK",))) & judged:
            wanted[row["Clock"]] = mhz
    return wanted


def _port_waived(snap: Snapshot, port: str) -> bool:
    """Tell whether an Approved sdc waiver with Rule io-delay covers a port (Location glob)."""
    return any(
        w["Tool"] == "sdc"
        and w["Rule"] == IO_DELAY_RULE
        and fnmatch.fnmatchcase(port, w["Location"])
        for w in approved_waivers(snap).values()
    )


def _io_problems(
    snap: Snapshot, target: rtlfiles.Target, found: sdc.Sdc, sources: Mapping[str, str]
) -> list[str]:
    """Report top-level inputs and outputs without an I/O delay or waiver."""
    declared = _declared(sources)
    if target.top not in declared:
        return [f"target {target.name}: no source declares the top module {target.top}"]
    resets = {
        row["Reset"]
        for row in _rows_of(snap.files.get(snap.layout.path("clock_reset"), ""), "reset")
    }
    exempt = {*sdc.clock_ports(found), *resets, _TT_RESET}
    needs = {"input": ("input",), "output": ("output",), "inout": ("input", "output")}
    problems = []
    for direction, port in rtlfiles.ports(sources[declared[target.top]], target.top):
        if port in exempt or _port_waived(snap, port):
            continue
        for kind in needs[direction]:
            if not any(sdc.port_matches(p, port) for p in sdc.covered(found, kind)):
                problems.append(
                    f"{target.sdc}: {direction} {port} has no set_{kind}_delay "
                    f"(or an Approved sdc waiver with Rule {IO_DELAY_RULE})"
                )
    return problems


def _exception_problems(snap: Snapshot, path: str, found: sdc.Sdc) -> list[str]:
    """Report unjustified exceptions and exceptions citing a waiver that is not Approved."""
    problems = [f"{path}: {message}" for message in sdc.unjustified(found)]
    problems += [
        f"{path}:{e.line}: {e.command} cites {w}, which is not an Approved sdc waiver"
        for e in found.exceptions
        for w in e.waivers
        if not _approved_of(snap, w, "sdc")
    ]
    return problems


def sdc_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check each judged target's SDC: clocks and periods, justified exceptions, I/O delays.

    Every Clock-table clock whose Blocks meet the judged blocks needs
    ``create_clock -name <Clock>`` with ``-period`` = 1000 / MHz within 0.5 %;
    every path exception carries ``# reason: ...`` or an Approved ``sdc``
    waiver; every top-level input and output of the target's top module,
    except the clock ports, the Reset-table resets and ``rst_n``, has an I/O
    delay or an Approved ``sdc`` waiver with Rule ``io-delay`` whose Location
    matches the port (an ``inout`` needs both delays).
    """
    _, missing = _require(snap, "clock_reset")
    if missing:
        return False, missing
    targets, problems = _judged(snap)
    wanted = _wanted_clocks(snap)
    done = []
    for target in targets:
        if not target.sdc:
            problems.append(f"target {target.name} names no sdc file in {rtlfiles.EDA_CONFIG}")
            continue
        text = snap.files.get(target.sdc)
        if text is None:
            problems.append(checks._absent(snap, target.sdc))
            continue
        found = sdc.parse(text)
        problems += [f"{target.sdc}: {p}" for p in found.problems]
        problems += [f"{target.sdc}: {p}" for p in sdc.clock_problems(found, wanted)]
        problems += _exception_problems(snap, target.sdc, found)
        problems += _io_problems(snap, target, found, _sources(snap, [target]))
        done.append(
            f"{target.sdc} ({len(found.clocks)} clocks, {len(found.exceptions)} exceptions)"
        )
    return _verdict(problems, f"{'; '.join(done)}: clocks, exceptions and I/O delays constrained")


# --------------------------------------------------------------------------
# registers_implemented, tile_valid
# --------------------------------------------------------------------------


def _generated_registers(snap: Snapshot) -> list[str]:
    """Return the generated register files: ``rtl/regs/gen/*.sv`` and headed target sources."""
    folder = (p for p in snap.files if guard.glob_match(rtlfiles.REGS_GLOB, p))
    headed = (
        path
        for path, text in _sources(snap, _judged(snap)[0]).items()
        if rtlfiles.regs_header(text) is not None
    )
    return sorted({*folder, *headed})


#: Suffix of the constant ``regmap.py --emit-sv`` writes for every register (``CTRL_MASK``).
_REGISTER_MARK = "_mask"


def register_names(text: str) -> set[str]:
    """Return the names, lower-cased, under which a generated file implements registers.

    A register is named by an identifier of its own (``CTRL``) or by the
    ``<NAME>_MASK`` constant that ``regmap.py --emit-sv`` writes for every
    register; comments do not count.

    Args:
        text: A generated register file.

    Returns:
        Every identifier, lower-cased, and the stem of every ``*_MASK`` one.
    """
    names = {name.lower() for name in rtlfiles.identifiers(text)}
    return names | {
        name.removesuffix(_REGISTER_MARK) for name in names if name.endswith(_REGISTER_MARK)
    }


def registers_implemented(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the generated register RTL: every judged register present, none stale.

    The generated files are ``rtl/regs/gen/*.sv`` and every source file of a
    judged target (``eda/config.toml``; for the pilot, ``pilot/tt/src/``)
    whose first line is the ``regmap.py`` header. That header names
    register-map.md and its version (the control table's, or ``unversioned``),
    which must be the register map's current version. Every register of a
    judged block appears as an identifier (case aside) in them, or as the
    stem of its ``<NAME>_MASK`` constant (:func:`register_names`). With judged
    registers the judged targets must be readable (:func:`_judged`): their
    sources may hold generated files.
    """
    texts, missing = _require(snap, "register_map")
    if missing:
        return False, missing
    judged = set(judged_blocks(snap))
    registers = [r for r in _rows_of(texts["register_map"], "register") if r["Block"] in judged]
    if not registers:
        return True, "no registers on the judged blocks"
    problems = _judged(snap)[1]
    generated = _generated_registers(snap)
    if not generated:
        return _verdict(
            [
                *problems,
                f"no generated register RTL ({rtlfiles.REGS_GLOB} or a judged target's source "
                "with the regmap.py header); run regmap.py --emit-sv",
            ],
            "",
        )
    source = snap.layout.path("register_map")
    version = versioning.version_of(texts["register_map"]) or "unversioned"
    for path in generated:
        header = rtlfiles.regs_header(snap.files[path])
        if header is None:
            problems.append(f"{path}: the first line is not the regmap.py header")
        elif header[0] != source:
            problems.append(f"{path} was generated from {header[0]}, not {source}")
        elif header[1] != version:
            problems.append(
                f"{path} is stale: generated from version {header[1]}, register-map.md is "
                f"{version}; run regmap.py --emit-sv"
            )
    names = set().union(*(register_names(snap.files[path]) for path in generated))
    problems += [
        f"{row['Block']} {row['Register']} is not in the generated register RTL"
        for row in registers
        if row["Register"].lower() not in names
    ]
    return _verdict(
        problems,
        f"{len(registers)} registers of the judged blocks in {len(generated)} generated files "
        f"(register map {version})",
    )


def _pin_problems(snap: Snapshot, rows: tuple[Mapping[str, str], ...]) -> list[str]:
    """Report Pin rows whose Port is not an external port of its Block.

    ``clk``, ``rst_n`` and ``ena`` (:data:`layout.TT_FIXED_PINS`) are the
    shuttle's own pins: every tile has them whatever the Port table says (a
    design's clock may be a Clock-table row and no port), so their rows are
    not looked up.
    """
    wires = checks.wiring(snap.files.get(snap.layout.path("microarch_spec"), ""))
    problems = []
    for row in rows:
        if row["Pin"] in layout.TT_FIXED_PINS:
            continue
        port = wires.ports.get((row["Block"], row["Port"]))
        if port is None or port["Peer"].strip() != layout.PEER_EXTERNAL:
            problems.append(
                f"{row['Pin']}: {row['Block']}.{row['Port']} is not an external port of the "
                "Port table"
            )
    return problems


def tile_valid(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the Tiny Tapeout tile (open-shuttle pilot only).

    tile-integration.md's Pin table maps each pin to an external port of the
    Port table on its block (the fixed pins ``clk``, ``rst_n`` and ``ena``
    aside); the latest fresh ``ttcheck`` run of the pilot target lists no
    errors; ``rtl-designer`` signed off ``tile``.
    """
    if not checks.open_shuttle(snap.files):
        return True, "no open-shuttle pilot"
    texts, missing = _require(snap, "tile_integration")
    if missing:
        return False, missing
    if layout.TT_INFO not in snap.files:
        return False, checks._absent(snap, layout.TT_INFO)
    errors = checks._document_errors(snap, "tile_integration")
    if errors:
        return False, errors
    rows = _rows_of(texts["tile_integration"], "pin")
    problems = _pin_problems(snap, rows)
    record = latest_run(snap, "ttcheck", PILOT_TARGET)
    summary = ""
    if record is None:
        problems.append(_no_run(snap, "ttcheck", PILOT_TARGET))
    else:
        found = record.results.get("errors")
        if not isinstance(found, list):
            problems.append(f"{record.id}: results.errors is not a list")
        elif found:
            problems.append(
                f"{record.id}: {len(found)} Tiny Tapeout errors: "
                + "; ".join(str(e) for e in found[:3])
            )
        results = record.results
        summary = (
            f"{record.id}: Tiny Tapeout checks pass ({results.get('pdk')}, "
            f"{results.get('tiles')} tiles, top {results.get('top_module')}); "
        )
    problems += _signoff_problems(snap, "tile_integration")
    fixed = [row["Pin"] for row in rows if row["Pin"] in layout.TT_FIXED_PINS]
    note = f" (fixed Tiny Tapeout pins that need no Port-table row: {', '.join(fixed)})"
    mapped = f"{len(rows)} pins mapped{note if fixed else ''}"
    return _verdict(problems, f"{summary}{mapped}; signed off")


# --------------------------------------------------------------------------
# synth_fits
# --------------------------------------------------------------------------


def _latches(snap: Snapshot, record: runs.RunRecord, target: str) -> tuple[str | None, str]:
    """Judge the latches of a synthesis run.

    Latches pass when ``results.latches`` is 0, or when the target's latest
    fresh dftcheck run lists at least as many ``latch`` findings as synthesis
    counted, every one waived.

    Returns:
        ``(problem or None, note for the detail)``: the note is ``latches 0``
        or ``N latches waived in RUN-…``.
    """
    latches = _number(record.results.get("latches"))
    if latches is None:
        return f"{record.id}: results.latches is not a number", ""
    if latches == 0:
        return None, "latches 0"
    check = latest_run(snap, "dftcheck", target)
    found = [f for f in (_findings(check) or []) if f.get("rule") == "latch"] if check else []
    approved = approved_waivers(snap)
    count = sum(waived(f, approved, "dft") for f in found)
    if check is not None and count >= latches and count == len(found):
        return None, f"{latches:g} latches waived in {check.id}"
    problem = (
        f"{record.id}: {latches:g} latches; the latest dftcheck run waives {count} "
        "latch findings (waive each latch, or remove it)"
    )
    return problem, ""


def _declared_macros(snap: Snapshot) -> set[str]:
    """Return the words of the IP and Interface cells of the IP table (declared macros)."""
    rows = _rows_of(snap.files.get(snap.layout.path("rtl_design"), ""), "ip")
    return {
        word
        for row in rows
        for cell in (row["IP"], row["Interface"])
        for word in re.findall(r"[\w$]+", cell)
    }


def _blackbox_problem(snap: Snapshot, record: runs.RunRecord) -> str | None:
    """Explain blackboxes that are not declared macros, or return None."""
    boxes = record.results.get("blackboxes", [])
    if isinstance(boxes, int) and not isinstance(boxes, bool):
        return f"{record.id}: {boxes} unnamed blackboxes" if boxes else None
    if not isinstance(boxes, list):
        return f"{record.id}: results.blackboxes is not a list"
    undeclared = [str(b) for b in boxes if str(b) not in _declared_macros(snap)]
    if undeclared:
        return (
            f"{record.id}: blackboxes not declared as macros in the IP table: "
            f"{', '.join(undeclared)}"
        )
    return None


def _fit(record: runs.RunRecord, headroom: float) -> tuple[str | None, str]:
    """Judge the tile fit of a pilot synthesis run: ``(problem, summary)``."""
    results = record.results
    method = results.get("area_method", "?")
    area, tile = _number(results.get("area_um2")), _number(results.get("tile_area_um2"))
    if area is None or tile is None or tile <= 0:
        return f"{record.id}: results.area_um2 and tile_area_um2 must be numbers ({method})", ""
    limit = tile * (1 - headroom / 100)
    share = 100 * area / tile
    summary = (
        f"{record.id}: {area:g} um2 ({method}) is {share:.1f} % of the {tile:g} um2 tile "
        f"(limit {100 - headroom:g} %)"
    )
    if results.get("fits") is not True or area > limit * (1 + 1e-9):
        return f"{summary}: does not fit with {headroom:g} % headroom", summary
    return None, summary


def _largest_module(record: runs.RunRecord) -> str:
    """Name the largest module below the top of a synthesis run, for the detail.

    ``results.modules`` holds ``{module, cells, area_um2}`` per module, each
    with the instances below it; a run recorded before the field existed has
    none, and says so.
    """
    modules = record.results.get("modules")
    if modules is None:
        return "no per-module areas in this run (`npu-eda synth` records them)"
    top = record.results.get("top")
    rows = [
        (area, str(row["module"]), row.get("cells"))
        for row in (modules if isinstance(modules, list) else [])
        if isinstance(row, dict) and row.get("module") != top
        for area in [_number(row.get("area_um2"))]
        if area is not None
    ]
    if not rows:
        return "no module below the top in this run"
    area, name, cells = max(rows, key=lambda row: row[0])
    return f"largest module {name} {area:g} um2 ({cells} cells, with the instances below it)"


def synth_fits(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the latest fresh synthesis run of each judged target.

    No latch unless each is waived (:func:`_latches`), no blackbox but
    the macros the IP table declares, and for an open-shuttle pilot ``fits``
    true and ``area_um2`` at most ``tile_area_um2 × (1 − tile_area_headroom_pct
    / 100)``. The detail names the area method, says how the latches
    pass (``latches 0`` or ``N latches waived in RUN-…``) and names the
    largest module below the top (:func:`_largest_module`): the areas per
    module are the evidence a reviewer compares with the block budgets
    (checklist item G5-H14); they are not part of the pass rule.
    """
    targets, problems = _judged(snap)
    headroom = snap.params.get("tile_area_headroom_pct", DEFAULT_HEADROOM_PCT)
    done = []
    for target in targets:
        record = latest_run(snap, "synth", target.name)
        if record is None:
            problems.append(_no_run(snap, "synth", target.name))
            continue
        latch, note = _latches(snap, record, target.name)
        found = [latch, _blackbox_problem(snap, record)]
        results = record.results
        summary = f"{record.id}: {results.get('total_cells')} cells ({results.get('area_method')})"
        if target.name == PILOT_TARGET and checks.open_shuttle(snap.files):
            fit, summary = _fit(record, headroom)
            found.append(fit)
        problems += [p for p in found if p]
        done.append(f"{summary}; {note}; {_largest_module(record)}")
    return _verdict(problems, "; ".join(done))


# --------------------------------------------------------------------------
# tests_pass, golden_compared
# --------------------------------------------------------------------------


def _test_results(record: runs.RunRecord) -> dict[str, str]:
    """Map each test name of a sim run to its status."""
    tests = record.results.get("tests")
    items = [t for t in tests if isinstance(t, dict)] if isinstance(tests, list) else []
    return {str(t.get("name")): str(t.get("status")) for t in items}


def _passing(record: runs.RunRecord) -> bool:
    """Tell whether a sim run passed: ok, at least one test, none failing."""
    statuses = _test_results(record).values()
    return record.ok and bool(statuses) and "fail" not in statuses


def _cocotb_problems(
    snap: Snapshot, rows: Iterable[Mapping[str, str]], config: Mapping[str, rtlfiles.Target]
) -> list[str]:
    """Check each cocotb row's Status against the latest fresh sim run of its target."""
    problems = []
    for row in rows:
        path = row["Test"].partition("::")[0]
        target = next((t for t in config.values() if rtlfiles.in_sim_dirs(t, path)), None)
        if target is None:
            problems.append(f"{row['ID']}: {path} is in no target's sim_dirs")
            continue
        record = latest_run(snap, "sim", target.name)
        if record is None:
            problems.append(f"{row['ID']}: {_no_run(snap, 'sim', target.name)}")
            continue
        status = _test_results(record).get(row["Test"])
        expected = {"Pass": "pass", "Fail": "fail", "Planned": None}[row["Status"]]
        if status != expected:
            ran = f"reports it {status}" if status else "did not run it"
            problems.append(f"{row['ID']} is {row['Status']} but {record.id} {ran}")
    return problems


def tested_blocks(snap: Snapshot) -> set[str]:
    """Return the blocks a passing cocotb test of a judged target's sim run covers.

    Args:
        snap: Project snapshot.

    Returns:
        The Block cells of the Test rows of Kind ``cocotb`` and Status
        ``Pass`` whose test the latest fresh ``sim`` run of a judged target
        ran and passed (judged or not: the caller picks the judged ones).
    """
    status = snap.files.get(snap.layout.path("verification_status"), "")
    latest = (latest_run(snap, "sim", name) for name in judged_targets(snap))
    passed = {
        name
        for record in latest
        if record is not None
        for name, result in _test_results(record).items()
        if result == "pass"
    }
    return {
        row["Block"]
        for row in _rows_of(status, "test")
        if row["Kind"] == "cocotb" and row["Status"] == "Pass" and row["Test"] in passed
    }


def tests_pass(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the Test table against the sim runs, the judged blocks and the S6 rows.

    Every ``cocotb`` row's Status agrees with the latest fresh sim run of the
    target whose ``sim_dirs`` hold its file (``Pass``: run and passed;
    ``Fail``: run and failed; ``Planned``: not run); each judged target has a
    latest fresh sim run in which no test fails; every judged block has a
    ``Pass`` ``cocotb`` row that such a run passed (:func:`tested_blocks`);
    every VP row with Stage ``S6`` on a judged block has a ``Pass`` test row.
    A plan written before Phase 3 may hold no ``S6`` row at all: the block
    rule is what then keeps the check from passing on nothing, and the detail
    gives both counts.
    """
    texts, missing = _require(snap, "verification_status", "verification_plan")
    if missing:
        return False, missing
    errors = checks._document_errors(snap, "verification_status")
    if errors:
        return False, errors
    rows = _rows_of(texts["verification_status"], "test")
    vps = _rows_of(texts["verification_plan"], "vp")
    config, problems = _config(snap)
    targets, judged_problems = _judged(snap)
    problems = list(dict.fromkeys(problems + judged_problems))
    unknown = sorted(checks._ids_in(rows, "VP", "VP") - {vp["ID"] for vp in vps})
    problems += [f"tests of undefined VP rows: {', '.join(unknown)}"] if unknown else []
    blocks = sorted({row["Block"] for row in rows} - checks._defined_blocks(snap))
    problems += [f"tests of undefined blocks: {', '.join(blocks)}"] if blocks else []
    problems += _cocotb_problems(snap, (r for r in rows if r["Kind"] == "cocotb"), config)
    for target in targets:
        record = latest_run(snap, "sim", target.name)
        failing = [n for n, s in _test_results(record).items() if s == "fail"] if record else []
        if record is None:
            problems.append(_no_run(snap, "sim", target.name))
        elif failing:
            problems.append(f"{record.id}: {len(failing)} failing tests: {', '.join(failing[:3])}")
    passed = {
        vp for row in rows if row["Status"] == "Pass" for vp in ids.find_ids(row["VP"], ("VP",))
    }
    judged = judged_blocks(snap)
    tested = tested_blocks(snap)
    names = ", ".join(judged_targets(snap))
    problems += [
        f"{block} has no Pass cocotb test in the latest fresh sim run of target {names}"
        for block in judged
        if block not in tested
    ]
    s6 = [vp for vp in vps if vp["Stage"] == "S6" and vp["Block"] in judged]
    problems += [
        f"{vp['ID']} (S6, {vp['Block']}) has no Pass test" for vp in s6 if vp["ID"] not in passed
    ]
    return _verdict(
        problems,
        f"{len(rows)} tests agree with the sim runs; {len(judged)} judged blocks tested; "
        f"{len(s6)} S6 rows covered",
    )


#: What the Op implementation table is called in a check's detail.
_OP_TABLE = "Op implementation"


def isa_ops(snap: Snapshot) -> tuple[list[tuple[str, str]], list[str]]:
    """Return the Numerics ops the ISA gives the judged blocks.

    Args:
        snap: Project snapshot.

    Returns:
        ``(pairs, problems)``: every ``(op, block)`` an ISA row of a judged
        block names (:func:`npu_harness.checks.numerics_ops`), in ISA order,
        the op spelt as the Numerics table spells it; and one problem for
        each name an ISA row gives that is no op of the Numerics table.
    """
    judged = set(judged_blocks(snap))
    numerics = snap.files.get(snap.layout.path("numerics"), "")
    known = [row["Op"] for row in _rows_of(numerics, "numerics")]
    isa = snap.files.get(snap.layout.path("isa"), "")
    named = dict.fromkeys(
        (op, row["Block"])
        for row in _rows_of(isa, "isa")
        if row["Block"] in judged and not _empty(row["Numerics"])
        for op in checks.numerics_ops(row["Numerics"], known)
    )
    pairs = [pair for pair in named if pair[0] in known]
    problems = [
        f"{op} (ISA, {block}) is not an op of the Numerics table"
        for op, block in named
        if op not in known
    ]
    return pairs, problems


def _op_key(op: str, block: str) -> tuple[str, str]:
    """Return the key an op of a block is matched by (op names case and spacing aside)."""
    return checks.op_key(op), block


def _op_row_problems(
    snap: Snapshot, pairs: list[tuple[str, str]], rows: tuple[Mapping[str, str], ...]
) -> list[str]:
    """Check the Op implementation rows against the pairs the ISA gives.

    Every pair has exactly one row, every row is a pair, and an op that is
    ``Implemented`` for a judged target sits in a block with an
    ``Implemented`` module of that target in the Module table.
    """
    wanted = {_op_key(*pair): pair for pair in pairs}
    count = Counter(_op_key(row["Op"], row["Block"]) for row in rows)
    problems = [
        f"{op} in {block} has no {_OP_TABLE} row"
        if not count[key]
        else f"{op} in {block} has {count[key]} {_OP_TABLE} rows"
        for key, (op, block) in wanted.items()
        if count[key] != 1
    ]
    problems += [
        f"{row['Op']} in {row['Block']} is not an op that an ISA row of a judged block names"
        for row in rows
        if _op_key(row["Op"], row["Block"]) not in wanted
    ]
    modules = _module_rows(snap)
    for target in judged_targets(snap):
        built = {
            row["Block"]
            for row in modules
            if row["Status"] == "Implemented" and row["Target"] in _COVERS[target]
        }
        problems += [
            f"{row['Op']} is Implemented for target {target} in {row['Block']}, which has no "
            "Implemented module of that target in the Module table"
            for row in rows
            if row["Status"] == "Implemented"
            and row["Target"] in _COVERS[target]
            and _op_key(row["Op"], row["Block"]) in wanted
            and row["Block"] not in built
        ]
    return problems


def _implemented_ops(
    snap: Snapshot, pairs: list[tuple[str, str]], rows: tuple[Mapping[str, str], ...]
) -> list[str]:
    """Return the ops a row declares ``Implemented`` for a judged target, in ISA order."""
    covers = {name for target in judged_targets(snap) for name in _COVERS[target]}
    done = {
        _op_key(row["Op"], row["Block"])
        for row in rows
        if row["Status"] == "Implemented" and row["Target"] in covers
    }
    return list(dict.fromkeys(op for op, block in pairs if _op_key(op, block) in done))


def _vector_files(snap: Snapshot) -> dict[str, list[str]]:
    """Map each golden function of the vector manifest to its vector files."""
    text = snap.files.get(snap.layout.path("golden_manifest"), "")
    try:
        entries = tomllib.loads(text).get("vector", [])
    except tomllib.TOMLDecodeError:
        entries = []
    files: dict[str, list[str]] = {}
    for entry in entries if isinstance(entries, list) else []:
        if isinstance(entry, dict) and "function" in entry and "file" in entry:
            files.setdefault(str(entry["function"]), []).append(str(entry["file"]))
    return files


def golden_compared(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check that a passing test file names the golden vectors of every op the RTL implements.

    The ISA gives the ops: every Numerics op an ISA row of a judged block
    names (:func:`isa_ops`). The Op implementation table of ``rtl-design.md``
    decides each: it holds exactly one row for every such op and block, no
    other row, and says whether the judged target implements the op
    (``Implemented`` with a Target that covers the judged target) or not
    (``Deferred`` with its reason, or ``Implemented`` for the other die).
    Without the table the check fails and names it: a block shared by the
    pilot and the production die cannot be judged from the S4 and S5 tables
    alone, and an op is never left out silently.

    For each implemented op, the latest fresh sim run of a judged target
    passed and lists one of the op's vector files (the manifest's entries for
    the Numerics row's Golden function) in ``results.vectors``.

    What that proves is narrow, and the detail says so: ``results.vectors``
    holds the ``model/vectors/…`` files whose literal path stands in a Python
    file of the cocotb folders the run executed. A file is **named by a
    passing test file**; that the test opens it and compares every line with
    the RTL is not something a path can show, so the gate reviewer confirms
    it (checklist item G5-H2), as the reviewer confirms the reason of every
    op that is not implemented (G5-H16).
    """
    texts, missing = _require(snap, "numerics", "isa", "golden_manifest", "rtl_design")
    if missing:
        return False, missing
    errors = checks._document_errors(snap, "rtl_design")
    if errors:
        return False, errors
    pairs, problems = isa_ops(snap)
    rows = _rows_of(texts["rtl_design"], "op_impl")
    if pairs and not rows:
        header = " | ".join(layout.HEADERS["op_impl"])
        listed = ", ".join(f"{op} in {block}" for op, block in pairs)
        return False, (
            f"{snap.layout.path('rtl_design')} has no {_OP_TABLE} table (| {header} |) with a "
            f"row for each of the {len(pairs)} ops the ISA rows of the judged blocks name: "
            f"{listed}"
        )
    problems += _op_row_problems(snap, pairs, rows)
    if not pairs:
        return _verdict(problems, "no ISA row of a judged block names a Numerics op")
    ops = _implemented_ops(snap, pairs, rows)
    targets = ", ".join(judged_targets(snap))
    deferred = (
        f"{len({op for op, _ in pairs} - set(ops))} deferred ({_OP_TABLE} table: Deferred or "
        f"not of target {targets}; G5-H16 reviews the reasons)"
    )
    if not ops:
        return _verdict(problems, f"no Numerics op is Implemented for target {targets}; {deferred}")
    golden = {row["Op"]: row["Golden"] for row in _rows_of(texts["numerics"], "numerics")}
    files = _vector_files(snap)
    latest = [latest_run(snap, "sim", t) for t in judged_targets(snap)]
    passing = [r for r in latest if r is not None and _passing(r)]
    read = {
        str(v)
        for r in passing
        for v in (r.results.get("vectors") if isinstance(r.results.get("vectors"), list) else [])
    }
    for op in ops:
        wanted = files.get(golden[op], [])
        if not wanted:
            problems.append(f"{op}: the vector manifest has no file for {golden[op]}")
        elif not read & set(wanted):
            runs_named = ", ".join(r.id for r in passing) or "any passing fresh sim run"
            verb = "is" if len(wanted) == 1 else "are"
            problems.append(
                f"{op}: {', '.join(wanted)} {verb} not named by a test file of {runs_named}"
            )
    names = ", ".join(r.id for r in passing)
    return _verdict(
        problems,
        f"{len(ops)} ops: each has a golden vector file named by a test file of the passing "
        f"sim run {names} (the literal path is in a Python file of the folders run; G5-H2 "
        f"confirms the test reads the file and compares every line); {deferred}",
    )


# --------------------------------------------------------------------------
# dft_implemented, eda_runs_intact
# --------------------------------------------------------------------------


def dft_implemented(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check the DFT implementation table against the S5 DFT plan.

    Every S5 DFT row whose Blocks meet the judged blocks (``all`` meets every
    block) has a row with the same Item; every row is an S5 item; an
    ``Implemented`` row's modules and instances are in the judged target's
    sources; ``dft-engineer`` signed off ``dft-implementation``.
    """
    texts, missing = _require(snap, "dft_implementation", "dft_plan")
    if missing:
        return False, missing
    errors = checks._document_errors(snap, "dft_implementation")
    if errors:
        return False, errors
    judged = set(judged_blocks(snap))
    plan = _rows_of(texts["dft_plan"], "dft")
    rows = {row["Item"]: row for row in _rows_of(texts["dft_implementation"], "dft_impl")}
    needed = [
        row["Item"]
        for row in plan
        if row["Blocks"].strip() == "all" or set(ids.find_ids(row["Blocks"], ("BLK",))) & judged
    ]
    targets, problems = _judged(snap)
    problems += [
        f"S5 DFT item '{item}' has no implementation row" for item in needed if item not in rows
    ]
    items = {row["Item"] for row in plan}
    problems += [
        f"'{item}' is not an item of the S5 DFT plan" for item in rows if item not in items
    ]
    sources = _sources(snap, targets)
    for row in rows.values():
        if row["Status"] == "Implemented":
            problems += [
                p
                for ref in ids.split_refs(row["Implementation"])
                if (p := _instance_problem(ref, sources))
            ]
    problems += _signoff_problems(snap, "dft_implementation")
    implemented = sum(row["Status"] == "Implemented" for row in rows.values())
    return _verdict(
        problems,
        f"{len(needed)} S5 DFT items covered ({implemented} implemented); signed off",
    )


def stage3_documents(snap: Snapshot) -> tuple[str, ...]:
    """Return the stage-3 documents present in the snapshot.

    Args:
        snap: Project snapshot.

    Returns:
        Paths under ``docs/design/`` and ``docs/verification/``, in layout order.
    """
    return tuple(
        p for p in snap.layout.documents() if p.startswith(layout.STAGE3_ROOTS) and p in snap.files
    )


def run_problem(snap: Snapshot, rid: str) -> str | None:
    """Explain why a cited run of either store is not usable evidence, or return None.

    An EDA record must parse, be fresh and come from the current ``npu-eda``
    engine; a performance record follows the Phase 2 rule (``perf_runs_intact``).

    Args:
        snap: Project snapshot.
        rid: A ``RUN-`` ID.

    Returns:
        The problem, or None.
    """
    path = runs.run_path(rid, runs.EDA_RUN_DIR)
    records, problems = runs.parse_records(snap.files, runs.EDA_RUN_DIR)
    if path in problems:
        return f"{rid}: {problems[path]}"
    record = records.get(rid)
    if record is None:
        if runs.run_path(rid) in snap.files:
            return checks._run_problem(snap, rid, None)
        return f"{rid}: neither {runs.run_path(rid)} nor {path} exists"
    if not current_engine(record):
        return (
            f"{rid} was recorded by {record.engine} version {record.engine_version}; re-run with "
            f"{EDA_ENGINE} engine version {EDA_ENGINE_VERSION}"
        )
    stale = stale_inputs(record, snap)
    if stale:
        return f"{rid} is stale: {', '.join(stale)} changed since the run; run npu-eda again"
    return None


def eda_runs_intact(snap: Snapshot, _artifacts: tuple[str, ...]) -> tuple[bool, str]:
    """Check every run cited in a stage-3 document: present in a store, fresh, current.

    The rows of the control table and the revision history are history and
    are not citations. No stage-3 table has a Run column, so no run kind is
    required.
    """
    needed = list(
        dict.fromkeys(
            rid
            for path in stage3_documents(snap)
            for rid in ids.find_ids(citations.without_records(snap.files[path]), ("RUN",))
        )
    )
    problems = [p for rid in needed if (p := run_problem(snap, rid))]
    return _verdict(problems, f"{len(needed)} cited runs present and fresh")
