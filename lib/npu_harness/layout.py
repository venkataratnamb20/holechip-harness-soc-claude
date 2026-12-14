"""Phase 1 artifact layout, machine-table headers and shared vocabularies.

This module is the single source of truth, inside the library, for the
contract's section 2 (artifact paths), section 4 (exact table headers and
enumerations) and section 8 (subagent names used as requirement owners).

Two layouts exist (``layout_version`` in ``state.json``; a state without it is
layout 1):

* **Layout 1** keeps the documents in ``docs/business/``, ``docs/competition/``
  and ``docs/requirements/`` (the round-1 and round-2 eval runs use it).
* **Layout 2** (new projects) keeps every product-research document under
  ``docs/product-research/{concept,competition,requirements}/`` and versions
  them (document control table and revision history).

Every artifact has a stable key (``"mrd"``, ``"srs"`` …); code asks a
:class:`Layout` for the path of a key instead of hard-coding paths.
"""

from __future__ import annotations

import json
import posixpath
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any


@dataclass(frozen=True)
class Artifact:
    """One Phase 1 artifact with a fixed path in the chip project.

    Attributes:
        path: Path relative to the project root, POSIX separators.
        stage: Sub-stage that produces it (``S0`` to ``S3``).
        table: Machine-table kind it must contain, or None.
        skill: Skill or CLI that writes it.
        key: Stable name of the artifact, the same in every layout.
    """

    path: str
    stage: str
    table: str | None
    skill: str
    key: str = ""


#: ``(key, layout-1 path, layout-2 path, stage, table, skill)`` for every artifact.
_SPECS: tuple[tuple[str, str, str, str, str | None, str], ...] = (
    ("state", ".npu/state.json", ".npu/state.json", "S0", None, "npu-state"),
    ("claude_md", "CLAUDE.md", "CLAUDE.md", "S0", None, "harness-setup"),
    (
        "toolchain_lock",
        "config/toolchain.lock",
        "config/toolchain.lock",
        "S0",
        None,
        "npu-state doctor --write-lock",
    ),
    (
        "risk_register",
        "docs/program/risk-register.md",
        "docs/program/risk-register.md",
        "S0",
        "risk",
        "risk-register",
    ),
    ("ideation", "business/ideation.md", "concept/ideation.md", "S1", "idea", "product-ideation"),
    (
        "market_sizing",
        "business/market-sizing.md",
        "concept/market-sizing.md",
        "S1",
        None,
        "market-sizing",
    ),
    (
        "workloads",
        "business/workload-catalogue.md",
        "concept/workload-catalogue.md",
        "S1",
        "workload",
        "nlp-workload-catalogue",
    ),
    (
        "nre",
        "business/nre-cost-model.md",
        "concept/nre-cost-model.md",
        "S1",
        None,
        "nre-cost-model",
    ),
    (
        "business_case",
        "business/business-case.md",
        "concept/business-case.md",
        "S1",
        None,
        "business-case",
    ),
    ("mrd", "business/mrd.md", "concept/mrd.md", "S1", "mrd", "mrd-writer"),
    (
        "competitors",
        "competition/competitors.md",
        "competition/competitors.md",
        "S2",
        "competitor",
        "datasheet-mining",
    ),
    (
        "benchmarks",
        "competition/benchmarks.md",
        "competition/benchmarks.md",
        "S2",
        "benchmark",
        "benchmark-normalization",
    ),
    (
        "scorecard",
        "competition/scorecard.md",
        "competition/scorecard.md",
        "S2",
        "scorecard",
        "competitor-scorecard",
    ),
    (
        "competitive_brief",
        "competition/competitive-brief.md",
        "competition/competitive-brief.md",
        "S2",
        None,
        "competitor-scorecard",
    ),
    ("prd", "requirements/prd.md", "requirements/prd.md", "S3", "prd", "prd-writer"),
    (
        "srs",
        "requirements/srs.md",
        "requirements/srs.md",
        "S3",
        "srs",
        "system-requirements-spec",
    ),
    (
        "budget",
        "requirements/ppa-budget.md",
        "requirements/ppa-budget.md",
        "S3",
        "budget",
        "ppa-budget",
    ),
    (
        "power_states",
        "requirements/power-states.md",
        "requirements/power-states.md",
        "S3",
        "power_state",
        "power-state-spec",
    ),
    (
        "interfaces",
        "requirements/interfaces.md",
        "requirements/interfaces.md",
        "S3",
        "interface",
        "interface-spec",
    ),
    (
        "spec",
        "requirements/target-spec-sheet.md",
        "requirements/target-spec-sheet.md",
        "S3",
        "spec",
        "target-spec-sheet",
    ),
    (
        "traceability",
        "requirements/traceability.md",
        "requirements/traceability.md",
        "S3",
        None,
        "npu-trace matrix --write",
    ),
)

_ROOTS = MappingProxyType({1: "docs/", 2: "docs/product-research/"})


def _full(version: int, path: str) -> str:
    """Return a document path under the layout's document root (fixed paths stay)."""
    fixed = path.startswith((".npu/", "config/", "docs/")) or "/" not in path
    return path if fixed else _ROOTS[version] + path


@dataclass(frozen=True)
class Layout:
    """Where every Phase 1 artifact lives in one layout version.

    Attributes:
        version: ``1`` or ``2``.
        artifacts: The artifacts in contract order.
        validated_dirs: Folders whose Markdown the PostToolUse hook validates.
    """

    version: int
    artifacts: tuple[Artifact, ...]
    validated_dirs: tuple[str, ...]

    def path(self, key: str) -> str:
        """Return the path of an artifact key.

        Args:
            key: Artifact key such as ``"mrd"``.

        Returns:
            The project-relative path.

        Raises:
            KeyError: For an unknown key.
        """
        found = next((a.path for a in self.artifacts if a.key == key), None)
        if found is None:
            raise KeyError(key)
        return found

    @property
    def traceability(self) -> str:
        """Return the path of the generated traceability matrix."""
        return self.path("traceability")

    def stage_artifacts(self, stage: str) -> tuple[str, ...]:
        """Return the paths of the artifacts produced in a sub-stage.

        Args:
            stage: Sub-stage ID such as ``"S1"``.

        Returns:
            The artifact paths, in contract order.
        """
        return tuple(a.path for a in self.artifacts if a.stage == stage)

    def keys_for_stage(self, stage: str) -> tuple[str, ...]:
        """Return the keys of the artifacts produced in a sub-stage.

        Args:
            stage: Sub-stage ID.

        Returns:
            The artifact keys, in contract order.
        """
        return tuple(a.key for a in self.artifacts if a.stage == stage)

    def documents(self) -> tuple[str, ...]:
        """Return the Markdown artifacts that hold or may hold machine tables.

        Returns:
            Project-relative paths under ``docs/``, without the generated
            traceability matrix, in contract order.
        """
        return tuple(
            a.path
            for a in self.artifacts
            if a.path.endswith(".md") and a.path.startswith("docs/") and a.key != "traceability"
        )

    def versioned_documents(self) -> tuple[str, ...]:
        """Return the documents that need a control table and revision history.

        Returns:
            Layout 2: every product-research Markdown document except the
            generated traceability matrix, plus the risk register; empty for
            layout 1. ADRs, research notes and status reports are exempt.
        """
        if self.version < 2:
            return ()
        research = (p for p in self.documents() if p.startswith(_ROOTS[2]))
        return (*research, self.path("risk_register"))

    def in_validated_dirs(self, rel_path: str) -> bool:
        """Return True for Markdown files the PostToolUse hook should validate.

        Args:
            rel_path: Path relative to the project root.

        Returns:
            Whether the file is a ``.md`` file under a product-research folder.
        """
        return rel_path.endswith(".md") and rel_path.startswith(self.validated_dirs)


def _layout(version: int, validated: tuple[str, ...]) -> Layout:
    """Build one layout from :data:`_SPECS`."""
    column = 1 if version == 1 else 2
    artifacts = tuple(
        Artifact(_full(version, spec[column]), spec[3], spec[4], spec[5], spec[0])
        for spec in _SPECS
    )
    return Layout(version, artifacts, validated)


LAYOUTS: Mapping[int, Layout] = MappingProxyType(
    {
        1: _layout(1, ("docs/business/", "docs/competition/", "docs/requirements/")),
        2: _layout(2, ("docs/product-research/",)),
    }
)
#: Layout of new projects (``npu-state init``).
LATEST_LAYOUT = 2


def layout_for(version: int) -> Layout:
    """Return a layout by version; an unknown version means layout 1.

    Args:
        version: ``layout_version`` from ``state.json``.

    Returns:
        The layout.
    """
    return LAYOUTS.get(version, LAYOUTS[1])


def layout_version_of(data: Any) -> int:
    """Return the layout version of parsed ``state.json`` data.

    Args:
        data: Parsed JSON (anything).

    Returns:
        ``layout_version`` when it is a known integer, else 1.
    """
    version = data.get("layout_version") if isinstance(data, dict) else None
    return version if isinstance(version, int) and version in LAYOUTS else 1


def project_layout_version(project_dir: Path) -> int:
    """Read a project's layout version from its ``state.json``.

    Args:
        project_dir: Project root.

    Returns:
        The version; 1 when there is no readable state.
    """
    try:
        data = json.loads((project_dir / ".npu" / "state.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return 1
    return layout_version_of(data)


def for_project(project_dir: Path) -> Layout:
    """Return a project's document layout (layout 1 without a readable state).

    Skill scripts call this to find documents: ``for_project(root).path("mrd")``.

    Args:
        project_dir: Project root.

    Returns:
        The layout named by ``layout_version`` in ``.npu/state.json``.
    """
    return layout_for(project_layout_version(project_dir))


#: Layout-1 artifacts (kept for callers written before layout 2).
ARTIFACTS: tuple[Artifact, ...] = LAYOUTS[1].artifacts

#: Exact header of each machine table kind (contract section 4).
HEADERS: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "idea": (
            "ID",
            "Idea",
            "Problem",
            "Target user",
            "Value",
            "Feasibility",
            "Differentiation",
            "Score",
            "Decision",
        ),
        "workload": (
            "ID",
            "Workload",
            "Model",
            "Params",
            "Precision",
            "Seq in",
            "Seq out",
            "Batch",
            "Metric",
            "Target",
            "Source",
        ),
        "mrd": ("ID", "Need", "Segment", "Priority", "Evidence"),
        "competitor": (
            "ID",
            "Vendor",
            "Product",
            "Segment",
            "Process",
            "Peak TOPS",
            "Precision",
            "Power (W)",
            "TOPS/W",
            "Memory",
            "Interfaces",
            "Software",
            "Source",
            "Confidence",
        ),
        "benchmark": (
            "ID",
            "Product",
            "Benchmark",
            "Model",
            "Precision",
            "Scenario",
            "Result",
            "Unit",
            "Normalized",
            "Normalized unit",
            "Source",
            "Confidence",
        ),
        "prd": ("ID", "Requirement", "Source", "Priority", "Acceptance criterion"),
        "srs": (
            "ID",
            "Title",
            "Requirement",
            "Rationale",
            "Source",
            "Owner",
            "Priority",
            "Acceptance criterion",
            "Verification",
            "Status",
        ),
        "budget": ("Block", "Metric", "Budget", "Unit", "Margin", "Parent", "Req"),
        "power_state": (
            "State",
            "Description",
            "Power",
            "Unit",
            "Entry latency",
            "Exit latency",
            "Wake sources",
            "Req",
        ),
        "interface": ("Interface", "Type", "Standard", "Width/lanes", "Rate", "Purpose", "Req"),
        "spec": (
            "ID",
            "Category",
            "Parameter",
            "Min",
            "Typ",
            "Max",
            "Unit",
            "Conditions",
            "Req",
            "Basis",
            "Confidence",
        ),
        "risk": (
            "ID",
            "Risk",
            "Likelihood",
            "Impact",
            "Owner",
            "Mitigation",
            "Trigger",
            "Status",
        ),
    }
)

#: The scorecard header is ``Criterion | Weight | <COMP- IDs> | OURS``.
SCORECARD_PREFIX: tuple[str, ...] = ("Criterion", "Weight")
OURS = "OURS"

PRIORITIES: tuple[str, ...] = ("Must", "Should", "Could")
CONFIDENCE: tuple[str, ...] = ("High", "Medium", "Low")
DECISIONS: tuple[str, ...] = ("Pursue", "Park", "Drop")
VERIFICATION: tuple[str, ...] = ("Test", "Analysis", "Inspection", "Demonstration", "Simulation")
REQ_STATUS: tuple[str, ...] = ("Draft", "Proposed", "Approved", "Frozen")
RISK_STATUS: tuple[str, ...] = ("Open", "Mitigating", "Closed")
SPEC_CATEGORIES: tuple[str, ...] = (
    "Compute",
    "Numerics",
    "Memory",
    "Interfaces",
    "Power",
    "Thermal",
    "Process",
    "Package",
    "Area",
    "Clock",
    "Software",
    "Security",
    "Reliability",
    "Debug",
    "Safety",
)

#: Phase 1 subagents (contract section 8); valid SRS owners.
PHASE1_AGENTS: tuple[str, ...] = (
    "cad-engineer",
    "product-manager",
    "competitive-analyst",
    "requirements-engineer",
    "chief-architect",
    "program-manager",
    "gate-reviewer",
    "research-librarian",
)

#: Layout-1 folders the PostToolUse validation hook checks.
VALIDATED_DIRS: tuple[str, ...] = LAYOUTS[1].validated_dirs

TRACEABILITY_PATH = LAYOUTS[1].traceability
STATE_PATH = ".npu/state.json"
GATES_PATH = "config/gates.toml"
LOCK_PATH = "config/toolchain.lock"

_BY_PATH: Mapping[str, Artifact] = MappingProxyType(
    {a.path: a for lay in LAYOUTS.values() for a in lay.artifacts}
)


def artifact_for(rel_path: str) -> Artifact | None:
    """Return the artifact registered at a project-relative path, in any layout.

    Args:
        rel_path: Path relative to the project root; it is normalised first.

    Returns:
        The artifact, or None for an unregistered path.
    """
    return _BY_PATH.get(posixpath.normpath(rel_path))


def key_of(rel_path: str) -> str | None:
    """Return the artifact key of a path in any layout.

    Args:
        rel_path: Path relative to the project root.

    Returns:
        The key, or None for an unregistered path.
    """
    found = artifact_for(rel_path)
    return found.key if found else None


def stage_artifacts(stage: str) -> tuple[str, ...]:
    """Return the layout-1 paths of the artifacts produced in a sub-stage.

    Args:
        stage: Sub-stage ID such as ``"S1"``.

    Returns:
        The artifact paths, in contract order.
    """
    return LAYOUTS[1].stage_artifacts(stage)


def phase1_documents() -> tuple[str, ...]:
    """Return the layout-1 Markdown artifacts that hold or may hold machine tables.

    Returns:
        Project-relative paths, in contract order (no traceability matrix).
    """
    return LAYOUTS[1].documents()


def in_validated_dirs(rel_path: str) -> bool:
    """Return True for layout-1 Markdown files the PostToolUse hook should validate.

    Args:
        rel_path: Path relative to the project root.

    Returns:
        Whether the file is a ``.md`` file under a layout-1 document folder.
    """
    return LAYOUTS[1].in_validated_dirs(rel_path)
