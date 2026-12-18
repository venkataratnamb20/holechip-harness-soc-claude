"""Artifact layout, machine-table headers and shared vocabularies (Phases 1 to 3).

This module is the single source of truth, inside the library, for the
contracts' section 2 (artifact paths), section 4 (exact table headers and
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

Stage-2 artifacts (S4 and S5, Phase 2 contract §2) have the same path in both
layouts: documents under ``docs/architecture-and-plan/``, performance inputs
under ``perf/``, the golden model under ``model/`` and power intent under
``constraints/``. In layout 2 the stage-2 documents are versioned too.

Stage-3 artifacts (S6 to S8, Phase 3 contract §2) also have one path in both
layouts: documents under ``docs/design/`` (document IDs with AREA ``DE``) and
``docs/verification/`` (AREA ``VE``), versioned in layout 2, and the EDA
configuration ``eda/config.toml``. ``rtl/``, ``tb/``, ``pilot/``, ``formal/``
and ``eda/`` are fixed project paths.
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
    """One artifact with a fixed path in the chip project.

    Attributes:
        path: Path relative to the project root, POSIX separators.
        stage: Sub-stage that produces it (``S0`` to ``S5``).
        table: Machine-table kind it must contain (the first one when it holds
            several), or None.
        skill: Skill or CLI that writes it.
        key: Stable name of the artifact, the same in every layout.
        tables: Every machine-table kind it must contain, when it holds more
            than one (empty: just ``table``).
    """

    path: str
    stage: str
    table: str | None
    skill: str
    key: str = ""
    tables: tuple[str, ...] = ()

    @property
    def table_kinds(self) -> tuple[str, ...]:
        """Return every machine-table kind the artifact must contain."""
        return self.tables or ((self.table,) if self.table else ())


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

#: Root of the main-stage-2 documents (architecture and plan), in every layout.
STAGE2_ROOT = "docs/architecture-and-plan/"
_ARCH = STAGE2_ROOT + "architecture/"
_UARCH = STAGE2_ROOT + "micro-architecture/"

#: ``(key, path, stage, table kinds, skill)`` of every stage-2 artifact (Phase 2
#: contract §2); the path is the same in both layouts.
_STAGE2: tuple[tuple[str, str, str, tuple[str, ...], str], ...] = (
    ("perf_model", "perf/model.toml", "S4", (), "transformer-workload-analysis"),
    ("perf_arch", "perf/arch.toml", "S4", (), "design-space-exploration"),
    ("perf_kpis", "perf/kpis.toml", "S4", (), "design-space-exploration"),
    (
        "sota_survey",
        _ARCH + "sota-survey.md",
        "S4",
        ("reference", "technique"),
        "architecture-research",
    ),
    (
        "arch_selection",
        _ARCH + "architecture-selection.md",
        "S4",
        ("selection", "candidate"),
        "architecture-selection",
    ),
    (
        "workload_analysis",
        _ARCH + "workload-analysis.md",
        "S4",
        ("op",),
        "transformer-workload-analysis",
    ),
    ("roofline", _ARCH + "roofline.md", "S4", ("roofline",), "roofline-analysis"),
    (
        "design_space",
        _ARCH + "design-space.md",
        "S4",
        ("design_point",),
        "design-space-exploration",
    ),
    (
        "performance_model",
        _ARCH + "performance-model.md",
        "S4",
        ("kpi",),
        "design-space-exploration",
    ),
    ("numerics", _ARCH + "numerics.md", "S4", ("numerics",), "numerics-quantization"),
    ("isa", _ARCH + "isa.md", "S4", ("isa",), "npu-isa-design"),
    (
        "arch_spec",
        _ARCH + "architecture-spec.md",
        "S4",
        ("block", "memory", "partition"),
        "architecture-spec-writer",
    ),
    ("golden_model", _ARCH + "golden-model.md", "S4", (), "python-golden-model"),
    ("golden_manifest", "model/vectors/manifest.toml", "S4", (), "test-vector-generation"),
    ("allocation", STAGE2_ROOT + "allocation.md", "S4", (), "npu-trace allocation --write"),
    (
        "microarch_spec",
        _UARCH + "microarch-spec.md",
        "S5",
        ("subblock", "port"),
        "microarch-spec-writer",
    ),
    ("register_map", _UARCH + "register-map.md", "S5", ("register",), "register-map"),
    ("clock_reset", _UARCH + "clock-reset.md", "S5", ("clock", "reset"), "clock-reset-cdc"),
    ("power_intent", _UARCH + "power-intent.md", "S5", ("power_domain",), "low-power-upf"),
    ("upf", "constraints/upf/top.upf", "S5", (), "low-power-upf"),
    ("block_budget", _UARCH + "block-budget.md", "S5", ("budget",), "block-budget"),
    ("verification_plan", _UARCH + "verification-plan.md", "S5", ("vp",), "verification-plan"),
    ("dft_plan", _UARCH + "dft-plan.md", "S5", ("dft",), "dft-architecture"),
    ("pd_plan", _UARCH + "pd-plan.md", "S5", ("pd",), "physical-design-plan"),
)

#: Roots of the main-stage-3 documents (design and verification), in every layout.
STAGE3_DESIGN = "docs/design/"
STAGE3_VERIFICATION = "docs/verification/"
STAGE3_ROOTS: tuple[str, ...] = (STAGE3_DESIGN, STAGE3_VERIFICATION)
#: The AREA of the document IDs of each stage-3 root (``<PREFIX>-DE-RTL``).
DOCUMENT_AREAS: Mapping[str, str] = MappingProxyType(
    {STAGE3_DESIGN: "DE", STAGE3_VERIFICATION: "VE"}
)

#: ``(key, path, stage, table kinds, skill, owner)`` of every stage-3 artifact
#: (Phase 3 contract §2); the path is the same in both layouts. The IP,
#: CDC-review and Waiver tables are optional machine tables (a project may
#: integrate no IP, cross no clocks or waive nothing): they are validated where
#: they appear and required only by the G5 checks that read them.
_STAGE3: tuple[tuple[str, str, str, tuple[str, ...], str, str], ...] = (
    (
        "rtl_design",
        STAGE3_DESIGN + "rtl-design.md",
        "S6",
        ("module",),
        "sv-rtl-coding-standards",
        "rtl-designer",
    ),
    (
        "tile_integration",
        STAGE3_DESIGN + "tile-integration.md",
        "S6",
        ("pin",),
        "tiny-tapeout-tile",
        "rtl-designer",
    ),
    ("cdc_review", STAGE3_DESIGN + "cdc-review.md", "S6", (), "cdc-implementation", "rtl-designer"),
    ("waivers", STAGE3_DESIGN + "waivers.md", "S6", (), "waiver-management", "rtl-designer"),
    ("eda_config", "eda/config.toml", "S6", (), "rtl", "rtl-designer"),
    (
        "verification_status",
        STAGE3_VERIFICATION + "verification-status.md",
        "S7",
        ("test",),
        "cocotb-testbench",
        "dv-engineer",
    ),
    (
        "dft_implementation",
        STAGE3_DESIGN + "dft-implementation.md",
        "S8",
        ("dft_impl",),
        "dft-implementation",
        "dft-engineer",
    ),
)
#: Owner (subagent) of each stage-3 artifact key.
OWNERS: Mapping[str, str] = MappingProxyType({spec[0]: spec[5] for spec in _STAGE3})

#: Generated documents: no machine table of their own and never versioned.
_GENERATED = ("traceability", "allocation")

_ROOTS = MappingProxyType({1: "docs/", 2: "docs/product-research/"})
#: Project paths that stay at the root in every layout (the layout root never applies).
FIXED_PATHS: tuple[str, ...] = (
    ".npu/",
    "config/",
    "docs/",
    "perf/",
    "model/",
    "constraints/",
    "rtl/",
    "tb/",
    "pilot/",
    "formal/",
    "eda/",
)
_FIXED = FIXED_PATHS


def _full(version: int, path: str) -> str:
    """Return a document path under the layout's document root (fixed paths stay)."""
    fixed = path.startswith(_FIXED) or "/" not in path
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

    @property
    def allocation(self) -> str:
        """Return the path of the generated allocation report (stage 2)."""
        return self.path("allocation")

    def documents(self) -> tuple[str, ...]:
        """Return the Markdown artifacts that hold or may hold machine tables.

        Returns:
            Project-relative paths under ``docs/``, without the generated
            traceability matrix and allocation report, in contract order.
        """
        return tuple(
            a.path
            for a in self.artifacts
            if a.path.endswith(".md") and a.path.startswith("docs/") and a.key not in _GENERATED
        )

    def versioned_documents(self) -> tuple[str, ...]:
        """Return the documents that need a control table and revision history.

        Returns:
            Layout 2: every product-research, architecture-and-plan, design
            and verification Markdown document except the generated
            traceability matrix and allocation report, plus the risk register
            (last); empty for layout 1. ADRs, research notes and status
            reports are exempt.
        """
        if self.version < 2:
            return ()
        roots = (_ROOTS[2], STAGE2_ROOT, *STAGE3_ROOTS)
        documents = (p for p in self.documents() if p.startswith(roots))
        return (*documents, self.path("risk_register"))

    def in_validated_dirs(self, rel_path: str) -> bool:
        """Return True for Markdown files the PostToolUse hook should validate.

        Args:
            rel_path: Path relative to the project root.

        Returns:
            Whether the file is a ``.md`` file under a product-research,
            architecture-and-plan, design or verification folder.
        """
        return rel_path.endswith(".md") and rel_path.startswith(self.validated_dirs)


def _stage2_artifact(spec: tuple[str, str, str, tuple[str, ...], str]) -> Artifact:
    """Build one stage-2 artifact (the same in every layout)."""
    key, path, stage, kinds, skill = spec
    first = kinds[0] if kinds else None
    return Artifact(path, stage, first, skill, key, kinds if len(kinds) > 1 else ())


def _stage3_artifact(spec: tuple[str, str, str, tuple[str, ...], str, str]) -> Artifact:
    """Build one stage-3 artifact (the same in every layout)."""
    key, path, stage, kinds, skill, _owner = spec
    return _stage2_artifact((key, path, stage, kinds, skill))


def _layout(version: int, validated: tuple[str, ...]) -> Layout:
    """Build one layout from :data:`_SPECS`, :data:`_STAGE2` and :data:`_STAGE3`."""
    column = 1 if version == 1 else 2
    phase1 = tuple(
        Artifact(_full(version, spec[column]), spec[3], spec[4], spec[5], spec[0])
        for spec in _SPECS
    )
    stage2 = tuple(_stage2_artifact(spec) for spec in _STAGE2)
    stage3 = tuple(_stage3_artifact(spec) for spec in _STAGE3)
    return Layout(version, (*phase1, *stage2, *stage3), (*validated, STAGE2_ROOT, *STAGE3_ROOTS))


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
        # Phase 2, S4 (contract §4.1); the selection matrix is found by prefix.
        "reference": (
            "ID",
            "Architecture",
            "Organisation",
            "Year",
            "Kind",
            "Dataflow",
            "Compute",
            "Precision",
            "On-chip memory",
            "Non-GEMM support",
            "Peak TOPS",
            "TOPS/W",
            "Process",
            "Source",
            "Confidence",
        ),
        "technique": ("ID", "Technique", "Category", "Benefit", "Cost", "Evidence", "Refs"),
        "candidate": (
            "ID",
            "Candidate",
            "Based on",
            "Techniques",
            "Design points",
            "Score",
            "Decision",
            "Rationale",
        ),
        "op": ("Workload", "Phase", "Operator", "GOP", "MB", "Intensity", "Run"),
        "roofline": (
            "Point",
            "Workload",
            "Phase",
            "Peak GOPS",
            "DRAM GB/s",
            "Intensity",
            "Attainable GOPS",
            "Bound",
            "Run",
        ),
        "design_point": (
            "ID",
            "Dataflow",
            "MACs",
            "Clock (MHz)",
            "SRAM (KB)",
            "DRAM (GB/s)",
            "Precision",
            "Peak (TOPS)",
            "Area (mm2)",
            "Power (W)",
            "Selected",
            "Run",
        ),
        "kpi": (
            "ID",
            "KPI",
            "Req",
            "Workload",
            "Phase",
            "Target",
            "Model",
            "Unit",
            "Margin (%)",
            "Verdict",
            "Run",
        ),
        "numerics": (
            "Op",
            "Weights",
            "Activations",
            "Accumulator",
            "Output",
            "Method",
            "Max error",
            "Metric",
            "Golden",
            "Req",
        ),
        # What each accumulating op adds, offsets, clamps and rounds (numerics.md; 0.7.0).
        "datapath": ("Op", "Bias", "Zero point", "Clamp", "Rounding"),
        # Accuracy evidence per workload (numerics.md; contract §4.1, added in 0.7.0).
        "accuracy": (
            "Workload",
            "Quality metric",
            "Reference",
            "Target",
            "Result",
            "Scheme",
            "Kind",
            "Evidence",
            "Fallback",
            "Req",
        ),
        "isa": (
            "Opcode",
            "Mnemonic",
            "Format",
            "Operands",
            "Operation",
            "Numerics",
            "Block",
            "Req",
        ),
        "block": ("ID", "Block", "Function", "Interfaces", "Req"),
        "memory": ("Level", "Block", "Size (KB)", "Bandwidth (GB/s)", "Holds", "Req"),
        "partition": ("Function", "Partition", "Block", "States", "Rationale"),
        # Phase 2, S5 (contract §4.2)
        "subblock": ("Block", "Sub-block", "Function", "Clock", "Power domain", "Req"),
        "port": (
            "Block",
            "Port",
            "Direction",
            "Width",
            "Protocol",
            "Clock",
            "Peer",
            "Description",
        ),
        "signoff": ("Role", "Scope", "Date", "Note"),
        "register": (
            "Block",
            "Register",
            "Offset",
            "Width",
            "Access",
            "Reset",
            "Fields",
            "Description",
        ),
        "clock": ("Clock", "Source", "Frequency (MHz)", "Blocks", "Req"),
        "reset": ("Reset", "Kind", "Source", "Clock", "Blocks"),
        "cdc": ("From clock", "To clock", "Signal", "Synchronizer", "Block"),
        "power_domain": (
            "Domain",
            "Supply",
            "Voltage (V)",
            "States",
            "Switchable",
            "Isolation",
            "Retention",
            "Blocks",
            "Req",
        ),
        # The pilot die's domains (power-intent.md, ``## 4. Pilot die``): same columns.
        "pilot_domain": (
            "Pilot domain",
            "Supply",
            "Voltage (V)",
            "States",
            "Switchable",
            "Isolation",
            "Retention",
            "Blocks",
            "Req",
        ),
        "vp": ("ID", "Feature", "Block", "Req", "Method", "Coverage goal", "Stage"),
        "dft": ("Item", "Approach", "Target", "Blocks", "Req"),
        "pd": ("Item", "Value", "Unit", "Basis"),
        # The pilot's bottom-up count (block-budget.md; contract §4.2, added in 0.7.0).
        "cell_count": ("Block", "Flops", "Gates (NAND2)", "Macros (um2)", "Basis"),
        # Phase 3, S6 to S8 (Phase 3 contract §4)
        "module": ("Module", "File", "Block", "Target", "Status", "Note"),
        "ip": ("ID", "IP", "Source", "Version", "License", "Blocks", "Interface", "Note"),
        "pin": ("Pin", "Port", "Block", "Direction", "Description"),
        "cdc_review": ("From clock", "To clock", "Signal", "Synchronizer", "Instance", "Status"),
        "waiver": (
            "ID",
            "Tool",
            "Rule",
            "Location",
            "Reason",
            "Owner",
            "Approver",
            "Expiry",
            "Status",
        ),
        "dft_impl": ("Item", "Approach", "Implementation", "Blocks", "Status", "Note"),
        "test": ("ID", "Test", "VP", "Block", "Kind", "Status"),
        # The Numerics ops of the judged blocks (rtl-design.md); ``op`` is the S4 table.
        "op_impl": ("Op", "Block", "Target", "Status", "Note"),
    }
)
#: The machine-table kinds of Phase 3 (contract §4), in contract order.
STAGE3_KINDS: tuple[str, ...] = (
    "module",
    "ip",
    "pin",
    "cdc_review",
    "waiver",
    "dft_impl",
    "test",
    "op_impl",
)

#: The scorecard header is ``Criterion | Weight | <COMP- IDs> | OURS``.
SCORECARD_PREFIX: tuple[str, ...] = ("Criterion", "Weight")
OURS = "OURS"
#: The selection matrix header is ``Selection criterion | Weight | Req | <CAND- IDs>``.
SELECTION_PREFIX: tuple[str, ...] = ("Selection criterion", "Weight", "Req")
#: Table kinds found by a header prefix rather than an exact header.
PREFIX_KINDS: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {"scorecard": SCORECARD_PREFIX, "selection": SELECTION_PREFIX}
)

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

#: Phase 1 subagents (contract section 8).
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
#: Phase 1 and Phase 2 subagents (Phase 2 contract section 8); valid SRS owners.
AGENTS: tuple[str, ...] = (
    *PHASE1_AGENTS,
    "architecture-researcher",
    "performance-modeler",
    "ml-numerics-engineer",
    "compiler-engineer",
    "rtl-designer",
    "dv-engineer",
    "dft-engineer",
    "physical-design-engineer",
    # Phase 3 (Phase 3 contract §8): the others are extended Phase 2 subagents.
    "formal-engineer",
    "security-architect",
)

# Phase 2 vocabularies (contract §4).
REF_KINDS: tuple[str, ...] = ("ASIC", "IP", "open-source", "research", "FPGA")
TECH_CATEGORIES: tuple[str, ...] = (
    "dataflow",
    "numerics",
    "sparsity",
    "memory",
    "non-gemm",
    "interconnect",
    "scheduling",
    "power",
    "other",
)
CANDIDATE_DECISIONS: tuple[str, ...] = ("Selected", "Fallback", "Rejected")
PHASES: tuple[str, ...] = ("prefill", "decode", "single")
#: Dataflows of the Reference-architecture and Design-point tables (contract §4.1).
#: ``configurable``: an array that runs several dataflows (Gemmini: weight- or
#: output-stationary), named in the Compute cell or the prose.
DATAFLOWS: tuple[str, ...] = (
    "weight-stationary",
    "output-stationary",
    "input-stationary",
    "row-stationary",
    "vector",
    "scalar",
    "configurable",
    "other",
)
BOUNDS: tuple[str, ...] = ("compute", "memory")
YES_NO: tuple[str, ...] = ("Yes", "No")
#: Design-point ``Selected`` values: the production point, others, the pilot point.
SELECTIONS: tuple[str, ...] = ("Yes", "No", "Pilot")
VERDICTS: tuple[str, ...] = ("Pass", "Fail")
ERROR_METRICS: tuple[str, ...] = ("abs", "rel", "lsb", "ulp")
#: Accuracy-table ``Kind``: an evaluation of the chosen formats, a published
#: result for the same scheme, or one for another scheme (context, never proof).
ACCURACY_KINDS: tuple[str, ...] = ("measured", "cited", "proxy")
PARTITIONS: tuple[str, ...] = ("HW", "FW", "SW", "Host")
DIRECTIONS: tuple[str, ...] = ("in", "out", "inout")
REGISTER_WIDTHS: tuple[str, ...] = ("8", "16", "32", "64")
ACCESS_TYPES: tuple[str, ...] = ("RO", "RW", "WO", "RW1C", "RW1S", "RC")
RESET_KINDS: tuple[str, ...] = ("async-assert-sync-deassert", "sync", "async", "por")
SYNCHRONIZERS: tuple[str, ...] = ("2-flop", "pulse", "handshake", "async-fifo", "gray", "other")
VP_METHODS: tuple[str, ...] = (
    "simulation",
    "formal",
    "emulation",
    "fpga",
    "silicon",
    "analysis",
    "inspection",
)
VP_STAGES: tuple[str, ...] = ("S6", "S7", "S9", "S11", "S13", "S14")
#: What a Sign-off row covers (contract §4.2): one value per S4 and S5 document
#: (``micro-architecture`` and ``ports`` both for microarch-spec.md, the second
#: for its Port table). G4 requires only ``micro-architecture``, ``ports`` and
#: ``registers``; the others record reviews of the documents they name.
SIGNOFF_SCOPES: tuple[str, ...] = (
    # S4: sota-survey, architecture-selection, workload-analysis, roofline,
    # design-space, performance-model, numerics, golden-model, isa, architecture-spec
    "survey",
    "selection",
    "workloads",
    "roofline",
    "design-space",
    "performance-model",
    "numerics",
    "golden-model",
    "isa",
    "architecture",
    # S5: microarch-spec (and its ports), register-map, clock-reset, power-intent,
    # block-budget, verification-plan, dft-plan, pd-plan
    "micro-architecture",
    "ports",
    "registers",
    "clocks",
    "power-intent",
    "budget",
    "verification",
    "dft",
    "pd",
    # S6 to S8 (Phase 3 contract §4): rtl-design.md (rtl, ip), tile-integration.md,
    # cdc-review.md, the SDC files, waivers.md, dft-implementation.md and
    # verification-status.md. G5 requires rtl, tile, cdc and dft-implementation.
    "rtl",
    "ip",
    "tile",
    "cdc",
    "sdc",
    "waivers",
    "dft-implementation",
    "tests",
)
#: The Clock of a port with no clock (a pin or an asynchronous input), also the
#: CDC From clock of an asynchronous input synchronised into a clock.
ASYNC_CLOCK = "async"
#: The Peer cell of a port that leaves the design (a chip pin, or for an IP the
#: integrator's SoC) instead of naming a counterpart port.
PEER_EXTERNAL = "external"

# Phase 3 vocabularies (Phase 3 contract §4).
#: Module-table Target: the open-shuttle tile, the production die, or both.
MODULE_TARGETS: tuple[str, ...] = ("pilot", "production", "both")
MODULE_STATUSES: tuple[str, ...] = ("Implemented", "Deferred")
#: Licences an IP row may carry without an ``ip`` waiver (permissive or open hardware).
PERMISSIVE_LICENSES: tuple[str, ...] = (
    "Apache-2.0",
    "MIT",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "ISC",
    "CERN-OHL-P-2.0",
    "CERN-OHL-W-2.0",
    "CERN-OHL-S-2.0",
    "SHL-0.51",
    "SHL-2.1",
)
#: The pins of a Tiny Tapeout tile (Pin table), each used at most once.
TT_PINS: tuple[str, ...] = (
    *(f"ui_in[{n}]" for n in range(8)),
    *(f"uo_out[{n}]" for n in range(8)),
    *(f"uio[{n}]" for n in range(8)),
    "clk",
    "rst_n",
    "ena",
)
#: The pins every Tiny Tapeout tile has, whatever the design: the shuttle's
#: clock, reset and enable. A Pin row for one of them needs no Port-table row.
TT_FIXED_PINS: tuple[str, ...] = ("clk", "rst_n", "ena")
WAIVER_TOOLS: tuple[str, ...] = (
    "verilator",
    "verible",
    "yosys",
    "sdc",
    "cdc",
    "dft",
    "tt",
    "ip",
    "gate",
)
#: Only an ``Approved`` waiver waives a finding; ``Closed`` ones are history.
WAIVER_STATUSES: tuple[str, ...] = ("Proposed", "Approved", "Closed")
#: The CDC-review Status of a reviewed crossing (else a ``WAIV-`` ID).
REVIEWED = "Reviewed"
DFT_IMPL_STATUSES: tuple[str, ...] = ("Implemented", "Deferred", "Not applicable")
TEST_KINDS: tuple[str, ...] = ("cocotb", "formal", "lint", "synth", "inspection", "analysis")
TEST_STATUSES: tuple[str, ...] = ("Pass", "Fail", "Planned")
#: ``eda/config.toml`` target names (Phase 3 contract §5.2).
PILOT_TARGET = "pilot"
PRODUCTION_TARGET = "production"
#: The Tiny Tapeout tile's project file and documentation (``pilot/tt/``).
TT_INFO = "pilot/tt/info.yaml"
TT_DOCS = "pilot/tt/docs/info.md"
#: G5 artifacts that only an open-shuttle pilot needs.
PILOT_ONLY: tuple[str, ...] = (STAGE3_DESIGN + "tile-integration.md", TT_INFO)
#: Folder of the generated register RTL (``regmap.py --emit-sv``).
REGS_GEN = "rtl/regs/gen"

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
        Project-relative paths, in contract order (no traceability matrix and
        no stage-2 or stage-3 documents).
    """
    later = (STAGE2_ROOT, *STAGE3_ROOTS)
    return tuple(p for p in LAYOUTS[1].documents() if not p.startswith(later))


def in_validated_dirs(rel_path: str) -> bool:
    """Return True for layout-1 Markdown files the PostToolUse hook should validate.

    Args:
        rel_path: Path relative to the project root.

    Returns:
        Whether the file is a ``.md`` file under a layout-1 document folder.
    """
    return LAYOUTS[1].in_validated_dirs(rel_path)
