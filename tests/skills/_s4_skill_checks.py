"""Shared conformance checks for the S4 skills, commands and agents.

Loaded by the ``tests/skills/test_<skill>_skill.py`` files of the S4 skills with
``importlib.util.spec_from_file_location`` (it is not a conftest and not a test
module). It reuses the parsers of ``_s3_skill_checks.py`` and checks one rule
of the Phase 2 contract (section 4.1 headers, section 9 skill conventions) or
of Phase 1 section 9 per function, against a skill's ``SKILL.md``, template and
references. The header strings below are copied from the contract on purpose:
a test fails when the contract, a skill or the library drifts apart.
"""

from __future__ import annotations

import importlib.util
import re
import sys
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SKILLS = REPO / "skills"
AGENTS = REPO / "agents"
ARCH_DIR = "docs/architecture-and-plan/architecture"


def _load_s3():
    """Load the S3 helper once (shared parsers)."""
    name = "npu_s3_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, Path(__file__).with_name("_s3_skill_checks.py")
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


s3 = _load_s3()
frontmatter = s3.frontmatter
body_lines = s3.body_lines
level2 = s3.level2
section = s3.section
split_cells = s3.split_cells
fill = s3.fill
tags_used = s3.tags_used
tags_defined = s3.tags_defined

SECTION_ORDER = s3.SECTION_ORDER
ALLOWED_KEYS = s3.ALLOWED_KEYS
COMMAND_KEYS = frozenset(
    {"name", "description", "argument-hint", "disable-model-invocation", "allowed-tools"}
)
DOC_PREFIX = s3.DOC_PREFIX

#: Exact machine-table headers from Phase 2 contract section 4.1 (``selection`` is a prefix).
HEADERS: dict[str, str] = {
    "reference": "| ID | Architecture | Organisation | Year | Kind | Dataflow | Compute |"
    " Precision | On-chip memory | Non-GEMM support | Peak TOPS | TOPS/W | Process | Source |"
    " Confidence |",
    "technique": "| ID | Technique | Category | Benefit | Cost | Evidence | Refs |",
    "selection": "| Selection criterion | Weight | Req |",
    "candidate": "| ID | Candidate | Based on | Techniques | Design points | Score | Decision |"
    " Rationale |",
    "op": "| Workload | Phase | Operator | GOP | MB | Intensity | Run |",
    "roofline": "| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS |"
    " Bound | Run |",
    "design_point": "| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision |"
    " Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |",
    "kpi": "| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict |"
    " Run |",
    "isa": "| Opcode | Mnemonic | Format | Operands | Operation | Numerics | Block | Req |",
    "block": "| ID | Block | Function | Interfaces | Req |",
    "memory": "| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |",
    "partition": "| Function | Partition | Block | States | Rationale |",
    "doc_control": "| Document | Version | Status | Date | Owner |",
    "revision": "| Version | Date | Author | Change |",
}

_ALIGN = re.compile(r"^:?-+:?$")
_DOC_ID = re.compile(r"^[A-Z0-9]+(?:-[A-Z0-9]+)+$")
_DOC_STATUS = ("Draft", "Review", "Approved", "Frozen")
_V1_PATH = re.compile(r"(?<!product-research/)docs/(?:requirements|business|competition)/")
_BARE_PLUGIN_PATH = re.compile(
    r"(?<!\{CLAUDE_PLUGIN_ROOT\}/)docs/(?:PLAN\.md|dev/)|(?<![/\w])PLAN\.md"
)
_BAD_MARKERS = re.compile(
    r"\(example|<placeholder>|\(placeholder\)|\{\{(?!DOC_PREFIX\}\})", re.IGNORECASE
)
EVIDENCE_PHRASES = (
    "One tag in a row covers every number repeated in that row",
    "not by version",
)


@dataclass(frozen=True)
class S4Skill:
    """What one S4 capability skill must provide.

    Attributes:
        name: Skill folder name.
        paths: Paths its ``paths`` frontmatter must list (auto-activation).
        tables: Header keys (``HEADERS``) the SKILL.md must name verbatim.
        commands: Exact command lines its Quality checks must name.
        output: Project document the skill writes from its template, or None.
        template: Template file name under ``templates/``, or None.
        runs: True when the skill writes numbers that come from ``npu-perf`` runs.
    """

    name: str
    paths: tuple[str, ...]
    tables: tuple[str, ...]
    commands: tuple[str, ...]
    output: str | None = None
    template: str | None = None
    runs: bool = True

    @property
    def folder(self) -> Path:
        """Skill folder."""
        return SKILLS / self.name

    @property
    def skill_text(self) -> str:
        """Text of SKILL.md."""
        return (self.folder / "SKILL.md").read_text(encoding="utf-8")

    @property
    def template_text(self) -> str:
        """Text of the Markdown template."""
        assert self.template is not None
        return (self.folder / "templates" / self.template).read_text(encoding="utf-8")

    @property
    def doc_id(self) -> str:
        """Template document ID ``{{DOC_PREFIX}}-AP-<FILE>``."""
        assert self.output is not None
        return f"{DOC_PREFIX}-AP-{Path(self.output).stem.upper()}"


# ------------------------------------------------------------------ parsing


def rows(text: str, kind: str) -> list[tuple[str, ...]]:
    """Return the body rows of every table with the contract header (prefix for ``selection``)."""
    lines = body_lines(text)
    header = split_cells(HEADERS[kind])
    found: list[tuple[str, ...]] = []
    index = 0
    while index < len(lines) - 1:
        cells = split_cells(lines[index]) if lines[index].startswith("|") else ()
        matches = cells[: len(header)] == header if kind == "selection" else cells == header
        if matches and all(_ALIGN.match(c) for c in split_cells(lines[index + 1])):
            index += 2
            while index < len(lines) and lines[index].startswith("|"):
                found.append(split_cells(lines[index]))
                index += 1
        else:
            index += 1
    return found


def bundle_files(spec: S4Skill) -> list[Path]:
    """SKILL.md plus every template and reference file of the skill."""
    extra = [
        p
        for sub in ("templates", "references")
        for p in sorted((spec.folder / sub).glob("*"))
        if p.is_file()
    ]
    return [spec.folder / "SKILL.md", *extra]


def load_toml(skill: str, name: str) -> dict:
    """Parse a TOML template of a skill."""
    return tomllib.loads((SKILLS / skill / "templates" / name).read_text(encoding="utf-8"))


# ------------------------------------------------------------ skill checks


def check_frontmatter(spec: S4Skill) -> None:
    """Name equals folder; description is trigger-first and within limits."""
    data = frontmatter(spec.skill_text)
    assert set(data) <= ALLOWED_KEYS, set(data) - ALLOWED_KEYS
    assert data["name"] == spec.name
    description = str(data["description"])
    assert description.startswith("Use when")
    assert len(description) <= 1024
    assert len(description) + len(str(data.get("when_to_use", ""))) <= 1536
    assert "<" not in description and ">" not in description


def check_frontmatter_parses_for_plugin_health(spec: S4Skill) -> None:
    """The plugin's own checker parses the frontmatter and finds no problem."""
    from scripts.plugin_health import _skill_findings

    assert [f.message for f in _skill_findings(spec.folder)] == []


def check_paths_frontmatter(spec: S4Skill) -> None:
    """The skill auto-activates on the files it writes."""
    paths = frontmatter(spec.skill_text)["paths"]
    listed = paths if isinstance(paths, list) else [p.strip() for p in str(paths).split(",")]
    for path in spec.paths:
        assert path in listed, path


def check_sections_in_order(spec: S4Skill) -> None:
    """Body sections appear once each, in contract order."""
    headings = [h for h in level2(spec.skill_text) if h in SECTION_ORDER]
    assert headings == list(SECTION_ORDER)


def check_line_limit(spec: S4Skill) -> None:
    """SKILL.md stays under 500 lines."""
    assert len(spec.skill_text.splitlines()) < 500


def check_other_soc_line(spec: S4Skill) -> None:
    """The skill says how to adapt it to a non-NPU SoC."""
    assert "**Other SoCs:**" in "\n".join(section(spec.skill_text, "Purpose"))


def check_outputs_name_paths_and_headers(spec: S4Skill) -> None:
    """Outputs names the written paths, and the SKILL.md quotes every header verbatim."""
    outputs = "\n".join(section(spec.skill_text, "Outputs"))
    for path in spec.paths:
        assert path in outputs, path
    for kind in spec.tables:
        assert HEADERS[kind] in spec.skill_text, kind


def check_quality_commands(spec: S4Skill) -> None:
    """Quality checks name the exact commands."""
    text = spec.skill_text
    quality = text[text.index("## Quality checks") : text.index("## Pitfalls")]
    for command in spec.commands:
        assert command in quality, command


def check_bundled_files_exist(spec: S4Skill) -> None:
    """Every ``${CLAUDE_SKILL_DIR}/...`` and plugin-root path named exists."""
    for path in bundle_files(spec):
        text = path.read_text(encoding="utf-8")
        for rel in re.findall(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)", text):
            assert (spec.folder / rel.rstrip(".")).exists(), f"{path.name}: {rel}"
        for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text):
            assert (REPO / rel.rstrip(".")).exists(), f"{path.name}: {rel}"


def check_plugin_paths_prefixed(spec: S4Skill) -> None:
    """Plugin documents are named through ``${CLAUDE_PLUGIN_ROOT}``; no layout-1 paths."""
    for path in bundle_files(spec):
        text = path.read_text(encoding="utf-8")
        match = _BARE_PLUGIN_PATH.search(text)
        assert match is None, f"{path.name}: {match.group(0) if match else ''}"
        old = _V1_PATH.search(text)
        assert old is None, f"{path.name}: {old.group(0) if old else ''}"


def check_reads_state(spec: S4Skill) -> None:
    """The skill reads the project state, including the pilot kind."""
    assert "npu-state show --json" in spec.skill_text
    assert "`pilot`" in spec.skill_text


def check_evidence_guidance(spec: S4Skill) -> None:
    """Evidence rules: one tag per row, cite by ID not version, run IDs as evidence."""
    for phrase in EVIDENCE_PHRASES:
        assert phrase in spec.skill_text, phrase
    if spec.runs:
        assert "`RUN-`" in spec.skill_text


def check_gate_named(spec: S4Skill) -> None:
    """The skill names the gate its work is judged at."""
    assert "npu-gate check G3" in spec.skill_text


SKILL_CHECKS: tuple[Callable[[S4Skill], None], ...] = (
    check_frontmatter,
    check_frontmatter_parses_for_plugin_health,
    check_paths_frontmatter,
    check_sections_in_order,
    check_line_limit,
    check_other_soc_line,
    check_outputs_name_paths_and_headers,
    check_quality_commands,
    check_bundled_files_exist,
    check_plugin_paths_prefixed,
    check_reads_state,
    check_evidence_guidance,
    check_gate_named,
)


# --------------------------------------------------------- template checks


def check_template_tables_and_markers(spec: S4Skill) -> None:
    """Every named table is in the template with rows, and every row is marked EXAMPLE."""
    for kind in spec.tables:
        found = rows(spec.template_text, kind)
        assert found, kind
        for row in found:
            assert any("EXAMPLE" in cell for cell in row), (kind, row)


def check_template_marker_style(spec: S4Skill) -> None:
    """Only ``EXAMPLE`` marks samples; filling removes every trace of them."""
    text = spec.template_text
    assert not _BAD_MARKERS.search(text), _BAD_MARKERS.search(text)
    filled = fill(text)
    assert "EXAMPLE" not in filled
    for kind in spec.tables:
        for row in rows(filled, kind):
            assert not any(re.search(r"\bexample\b", c, re.IGNORECASE) for c in row), row


def check_template_versioning(spec: S4Skill) -> None:
    """H1, then the control table with ``{{DOC_PREFIX}}-AP-<FILE>``; revision history last."""
    text = spec.template_text
    lines = [line for line in body_lines(text) if line.strip()]
    assert lines[0].startswith("# "), lines[0]
    assert lines[1] == HEADERS["doc_control"], lines[1]
    (control,) = rows(text, "doc_control")
    assert control[0] == spec.doc_id, control[0]
    assert spec.doc_id in spec.skill_text
    document, version, status, date, owner = rows(fill(text), "doc_control")[0]
    assert _DOC_ID.match(document), document
    assert re.fullmatch(r"\d+\.\d+", version) and status in _DOC_STATUS
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) and owner
    assert level2(text)[-1] == "Revision history"
    history = rows("\n".join(section(text, "Revision history")), "revision")
    assert history and version in [row[0] for row in history]
    assert all(any("EXAMPLE" in cell for cell in row) for row in history)


def check_template_passes_versioning_lib(spec: S4Skill) -> None:
    """The plugin's ``docs_versioned`` rules accept the filled file."""
    from npu_harness import versioning

    assert versioning.problems(spec.output, fill(spec.template_text)) == ()


def check_template_tags(spec: S4Skill) -> None:
    """Sources and Assumptions exist; every tag used is defined and vice versa."""
    text = spec.template_text
    assert "Sources" in level2(text) and "Assumptions" in level2(text)
    assert tags_used(text) == tags_defined(text)


def check_template_no_placeholders(spec: S4Skill) -> None:
    """No placeholder words outside code, and no lone ``?`` cells."""
    for line in body_lines(spec.template_text):
        assert not re.search(r"(?<!\w)(?:TBD|TBC|TODO|XXX)(?!\w)", line, re.IGNORECASE), line
        if line.startswith("|"):
            assert "?" not in split_cells(line), line


def check_library_headers_match_contract(spec: S4Skill) -> None:
    """``npu_harness.layout`` registers each table with the contract's exact header."""
    from npu_harness import layout

    for kind in spec.tables:
        cells = split_cells(HEADERS[kind])
        if kind == "selection":
            assert cells == layout.SELECTION_PREFIX
        else:
            assert layout.HEADERS[kind] == cells, kind


def check_filled_template_passes_validator(spec: S4Skill) -> None:
    """The plugin's validator accepts the filled template at its project path."""
    from npu_harness import validators

    text = fill(spec.template_text)
    issues = validators.validate_document(spec.output, text)
    issues += validators.placeholder_issues(spec.output, text)
    assert [i.render() for i in issues if i.severity == "error"] == []


def check_unfilled_template_is_flagged(spec: S4Skill) -> None:
    """Copying the template without replacing its sample rows fails validation."""
    from npu_harness import validators

    text = spec.template_text
    issues = validators.validate_document(spec.output, text)
    issues += validators.example_row_issues(spec.output, text)
    flagged = {i.line for i in issues if i.severity == "error"}
    samples = {row for kind in spec.tables for row in rows(text, kind)}
    row_lines = {
        number
        for number, line in enumerate(text.splitlines(), start=1)
        if line.startswith("|") and split_cells(line) in samples
    }
    assert row_lines and row_lines <= flagged, sorted(row_lines - flagged)


TEMPLATE_CHECKS: tuple[Callable[[S4Skill], None], ...] = (
    check_template_tables_and_markers,
    check_template_marker_style,
    check_template_versioning,
    check_template_passes_versioning_lib,
    check_template_tags,
    check_template_no_placeholders,
    check_library_headers_match_contract,
    check_filled_template_passes_validator,
    check_unfilled_template_is_flagged,
)


def check_id(check: Callable[[S4Skill], None]) -> str:
    """Readable pytest ID for a check function."""
    return check.__name__.removeprefix("check_")


def run_checks(spec: S4Skill, check: Callable[[S4Skill], None]) -> None:
    """Run one check; a template check on a skill without a template is a test error."""
    if check in TEMPLATE_CHECKS and spec.template is None:
        pytest.fail(f"{spec.name} has no template for {check_id(check)}")
    check(spec)
