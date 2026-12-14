"""Phase 1 artifact layout, machine-table headers and shared vocabularies.

This module is the single source of truth, inside the library, for the
contract's section 2 (artifact paths), section 4 (exact table headers and
enumerations) and section 8 (subagent names used as requirement owners).
"""

from __future__ import annotations

import posixpath
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class Artifact:
    """One Phase 1 artifact with a fixed path in the chip project.

    Attributes:
        path: Path relative to the project root, POSIX separators.
        stage: Sub-stage that produces it (``S0`` to ``S3``).
        table: Machine-table kind it must contain, or None.
        skill: Skill or CLI that writes it.
    """

    path: str
    stage: str
    table: str | None
    skill: str


ARTIFACTS: tuple[Artifact, ...] = (
    Artifact(".npu/state.json", "S0", None, "npu-state"),
    Artifact("CLAUDE.md", "S0", None, "harness-setup"),
    Artifact("config/toolchain.lock", "S0", None, "npu-state doctor --write-lock"),
    Artifact("docs/program/risk-register.md", "S0", "risk", "risk-register"),
    Artifact("docs/business/ideation.md", "S1", "idea", "product-ideation"),
    Artifact("docs/business/market-sizing.md", "S1", None, "market-sizing"),
    Artifact("docs/business/workload-catalogue.md", "S1", "workload", "nlp-workload-catalogue"),
    Artifact("docs/business/nre-cost-model.md", "S1", None, "nre-cost-model"),
    Artifact("docs/business/business-case.md", "S1", None, "business-case"),
    Artifact("docs/business/mrd.md", "S1", "mrd", "mrd-writer"),
    Artifact("docs/competition/competitors.md", "S2", "competitor", "datasheet-mining"),
    Artifact("docs/competition/benchmarks.md", "S2", "benchmark", "benchmark-normalization"),
    Artifact("docs/competition/scorecard.md", "S2", "scorecard", "competitor-scorecard"),
    Artifact("docs/competition/competitive-brief.md", "S2", None, "competitor-scorecard"),
    Artifact("docs/requirements/prd.md", "S3", "prd", "prd-writer"),
    Artifact("docs/requirements/srs.md", "S3", "srs", "system-requirements-spec"),
    Artifact("docs/requirements/ppa-budget.md", "S3", "budget", "ppa-budget"),
    Artifact("docs/requirements/power-states.md", "S3", "power_state", "power-state-spec"),
    Artifact("docs/requirements/interfaces.md", "S3", "interface", "interface-spec"),
    Artifact("docs/requirements/target-spec-sheet.md", "S3", "spec", "target-spec-sheet"),
    Artifact("docs/requirements/traceability.md", "S3", None, "npu-trace matrix --write"),
)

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

#: Directories whose files the PostToolUse validation hook checks.
VALIDATED_DIRS: tuple[str, ...] = ("docs/business/", "docs/competition/", "docs/requirements/")

TRACEABILITY_PATH = "docs/requirements/traceability.md"
STATE_PATH = ".npu/state.json"
GATES_PATH = "config/gates.toml"
LOCK_PATH = "config/toolchain.lock"

_BY_PATH: Mapping[str, Artifact] = MappingProxyType({a.path: a for a in ARTIFACTS})


def artifact_for(rel_path: str) -> Artifact | None:
    """Return the artifact registered at a project-relative path.

    Args:
        rel_path: Path relative to the project root; it is normalised first.

    Returns:
        The artifact, or None for an unregistered path.
    """
    return _BY_PATH.get(posixpath.normpath(rel_path))


def stage_artifacts(stage: str) -> tuple[str, ...]:
    """Return the paths of the artifacts produced in a sub-stage.

    Args:
        stage: Sub-stage ID such as ``"S1"``.

    Returns:
        The artifact paths, in contract order.
    """
    return tuple(a.path for a in ARTIFACTS if a.stage == stage)


def phase1_documents() -> tuple[str, ...]:
    """Return the Markdown artifacts that hold or may hold machine tables.

    The generated traceability matrix is excluded.

    Returns:
        Project-relative paths, in contract order.
    """
    return tuple(
        a.path
        for a in ARTIFACTS
        if a.path.endswith(".md") and a.path.startswith("docs/") and a.path != TRACEABILITY_PATH
    )


def in_validated_dirs(rel_path: str) -> bool:
    """Return True for Markdown files the PostToolUse hook should validate.

    Args:
        rel_path: Path relative to the project root.

    Returns:
        Whether the file is a ``.md`` file under a Phase 1 document folder.
    """
    return rel_path.endswith(".md") and rel_path.startswith(VALIDATED_DIRS)
