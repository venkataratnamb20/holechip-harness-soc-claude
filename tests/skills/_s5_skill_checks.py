"""Shared conformance checks for the S5 micro-architecture skills.

Loaded by the ``tests/skills/test_<skill>_skill.py`` files of the S5 skills
with ``importlib.util.spec_from_file_location`` (it is not a conftest and not a
test module). It reuses the stage-independent checks of ``_s3_skill_checks``
(frontmatter, section order, line limit, plugin paths, evidence tags) and adds
the Phase 2 rules: outputs under ``docs/architecture-and-plan/micro-architecture/``,
document IDs ``{{DOC_PREFIX}}-AP-<FILE>``, one or more machine tables per
document with the exact headers of phase2-contract §4.2.

The checks that run the plugin's own validator need fork A's table kinds in
``npu_harness.layout.HEADERS``; until they exist those checks skip with the
reason "waits for the S5 table kinds".
"""

from __future__ import annotations

import importlib.util
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

_HELPER = Path(__file__).with_name("_s3_skill_checks.py")


def _load_s3():
    """Load the S3 helper once under a stable module name."""
    name = "npu_s3_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, _HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


s3 = _load_s3()

REPO = s3.REPO
SKILLS = s3.SKILLS
STAGE_DIR = "docs/architecture-and-plan/micro-architecture/"
CONTRACT = "${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md"

#: Exact machine-table headers (phase2-contract §4.2; the Budget header is Phase 1's).
HEADERS: dict[str, str] = {
    "subblock": "| Block | Sub-block | Function | Clock | Power domain | Req |",
    "port": "| Block | Port | Direction | Width | Protocol | Clock | Peer | Description |",
    "signoff": "| Role | Scope | Date | Note |",
    "register": "| Block | Register | Offset | Width | Access | Reset | Fields | Description |",
    "clock": "| Clock | Source | Frequency (MHz) | Blocks | Req |",
    "reset": "| Reset | Kind | Source | Clock | Blocks |",
    "cdc": "| From clock | To clock | Signal | Synchronizer | Block |",
    "power_domain": "| Domain | Supply | Voltage (V) | States | Switchable | Isolation |"
    " Retention | Blocks | Req |",
    "budget": s3.HEADERS["budget"],
    "vp": "| ID | Feature | Block | Req | Method | Coverage goal | Stage |",
    "dft": "| Item | Approach | Target | Blocks | Req |",
    "pd": "| Item | Value | Unit | Basis |",
    "doc_control": s3.HEADERS["doc_control"],
    "revision": s3.HEADERS["revision"],
}

_BLK = re.compile(r"^BLK-[a-z0-9]+(?:-[a-z0-9]+)*$")
_REQ = re.compile(r"^REQ-[A-Z]+-\d{3,}$")


@dataclass(frozen=True)
class SkillSpec:
    """What one S5 skill must provide.

    Attributes:
        name: Skill folder name.
        output: Project artifact path the skill writes (contract §2).
        tables: Keys into ``HEADERS`` of the document's machine tables.
        template: Template file name under ``templates/``.
        commands: Exact CLI lines the Quality checks must name.
        owner: Subagent that owns the document (control-table Owner).
    """

    name: str
    output: str
    tables: tuple[str, ...]
    template: str
    commands: tuple[str, ...]
    owner: str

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
        """Text of the template."""
        return (self.folder / "templates" / self.template).read_text(encoding="utf-8")


# ------------------------------------------------------------------ parsing


def rows(text: str, table: str) -> list[tuple[str, ...]]:
    """Return the body rows of every table with the given S5 header.

    Args:
        text: Markdown text.
        table: Key into :data:`HEADERS`.

    Returns:
        The rows, in document order.
    """
    lines = s3.body_lines(text)
    header = s3.split_cells(HEADERS[table])
    found: list[tuple[str, ...]] = []
    index = 0
    while index < len(lines) - 1:
        if (
            lines[index].startswith("|")
            and s3.split_cells(lines[index]) == header
            and all(re.match(r"^:?-+:?$", c) for c in s3.split_cells(lines[index + 1]))
        ):
            index += 2
            while index < len(lines) and lines[index].startswith("|"):
                found.append(s3.split_cells(lines[index]))
                index += 1
        else:
            index += 1
    return found


def filled_rows(spec: SkillSpec, table: str) -> list[dict[str, str]]:
    """Rows of a template table after filling, keyed by header cell."""
    header = s3.split_cells(HEADERS[table])
    return [dict(zip(header, row, strict=True)) for row in rows(s3.fill(spec.template_text), table)]


def document_id(spec: SkillSpec) -> str:
    """Template document ID: ``{{DOC_PREFIX}}-AP-<FILE>``."""
    return f"{s3.DOC_PREFIX}-AP-{Path(spec.output).stem.upper()}"


def is_blk(text: str) -> bool:
    """Return True for a ``BLK-<slug>`` ID."""
    return bool(_BLK.match(text))


def is_req(text: str) -> bool:
    """Return True for a ``REQ-<AREA>-NNN`` ID."""
    return bool(_REQ.match(text))


def refs(cell: str) -> list[str]:
    """Split a comma-separated reference cell."""
    return [item.strip() for item in cell.split(",") if item.strip()]


# ------------------------------------------------------------------- checks


def check_outputs_name_path_and_headers(spec: SkillSpec) -> None:
    """Outputs names the artifact path; every exact header appears in the skill."""
    outputs = "\n".join(s3.section(spec.skill_text, "Outputs"))
    assert spec.output in outputs
    for table in spec.tables:
        assert HEADERS[table] in spec.skill_text, table


def check_stage_paths(spec: SkillSpec) -> None:
    """The artifact is an S5 path; the skill names the contract and no layout-1 path."""
    assert spec.output.startswith(STAGE_DIR)
    assert CONTRACT in spec.skill_text
    for path in s3.bundle_files(spec):
        match = s3._V1_PATH.search(path.read_text(encoding="utf-8"))
        assert match is None, f"{path.name}: {match.group(0) if match else ''}"


def check_template_headers_and_rows(spec: SkillSpec) -> None:
    """Each table of the document has its exact header and at least one row."""
    for table in spec.tables:
        assert HEADERS[table] in spec.template_text, table
        assert rows(spec.template_text, table), table


def check_template_rows_marked_example(spec: SkillSpec) -> None:
    """Every machine-table row in the template carries the ``EXAMPLE`` marker."""
    for table in spec.tables:
        for row in rows(spec.template_text, table):
            assert any("EXAMPLE" in cell for cell in row), row


def check_template_marker_style(spec: SkillSpec) -> None:
    """Only ``EXAMPLE`` marks samples; filling removes every trace of them."""
    text = spec.template_text
    assert not s3._BAD_MARKERS.search(text), s3._BAD_MARKERS.search(text)
    filled = s3.fill(text)
    assert "EXAMPLE" not in filled
    for table in spec.tables:
        for row in rows(filled, table):
            assert not any(re.search(r"\bexample\b", c, re.IGNORECASE) for c in row), row


def check_template_versioning(spec: SkillSpec) -> None:
    """H1, the control table with the AP document ID and owner, and a revision history."""
    text = spec.template_text
    lines = [line for line in s3.body_lines(text) if line.strip()]
    assert lines[0].startswith("# "), lines[0]
    assert lines[1] == HEADERS["doc_control"], lines[1]
    (control,) = rows(text, "doc_control")
    assert control[0] == document_id(spec), control[0]
    assert document_id(spec) in spec.skill_text
    document, version, status, date, owner = rows(s3.fill(text), "doc_control")[0]
    assert s3._DOC_ID.match(document), document
    assert re.fullmatch(r"\d+\.\d+", version), version
    assert status == "Draft" and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date)
    assert owner == spec.owner
    assert s3.level2(text)[-1] == "Revision history"
    history = rows("\n".join(s3.section(text, "Revision history")), "revision")
    assert history and version in [row[0] for row in history]
    assert all(any("EXAMPLE" in cell for cell in row) for row in history)


def check_block_cells_are_ids(spec: SkillSpec) -> None:
    """Filled Block, Blocks and Req cells hold BLK- and REQ- IDs (or the allowed words)."""
    for table in spec.tables:
        if table in ("doc_control", "revision"):
            continue
        for row in filled_rows(spec, table):
            if "Block" in row and table not in ("budget",):
                assert is_blk(row["Block"]), (table, row["Block"])
            if "Blocks" in row:
                cells = refs(row["Blocks"])
                assert cells == ["all"] or all(is_blk(c) for c in cells), (table, row["Blocks"])
            if "Req" in row and row["Req"] not in ("—",):
                assert all(is_req(c) for c in refs(row["Req"])), (table, row["Req"])


def _kinds_or_skip(spec: SkillSpec):
    """Return the validators module, or skip until fork A registers the S5 kinds."""
    layout = pytest.importorskip("npu_harness.layout")
    validators = pytest.importorskip("npu_harness.validators")
    missing = [t for t in spec.tables if t not in layout.HEADERS]
    if missing or layout.artifact_for(spec.output) is None:
        pytest.skip(f"waits for the S5 table kinds in npu_harness.layout ({', '.join(missing)})")
    return validators


def check_template_passes_shared_validator(spec: SkillSpec) -> None:
    """The plugin's own validator accepts the filled-in template."""
    validators = _kinds_or_skip(spec)
    text = s3.fill(spec.template_text)
    issues = validators.validate_document(spec.output, text)
    issues += validators.placeholder_issues(spec.output, text)
    assert [i.render() for i in issues if i.severity == "error"] == []


def check_unfilled_template_is_flagged(spec: SkillSpec) -> None:
    """Copying the template without replacing its example rows fails validation."""
    validators = _kinds_or_skip(spec)
    text = spec.template_text
    issues = validators.validate_document(spec.output, text)
    issues += validators.placeholder_issues(spec.output, text)
    issues += validators.example_row_issues(spec.output, text)
    flagged = {i.line for i in issues if i.severity == "error"}
    samples = {row for table in spec.tables for row in rows(text, table)}
    row_lines = {
        number
        for number, line in enumerate(text.splitlines(), start=1)
        if line.startswith("|") and s3.split_cells(line) in samples
    }
    assert row_lines and row_lines <= flagged, sorted(row_lines - flagged)


COMMON_CHECKS: tuple[Callable[[SkillSpec], None], ...] = (
    s3.check_frontmatter,
    s3.check_paths_frontmatter,
    s3.check_sections_in_order,
    s3.check_line_limit,
    s3.check_other_soc_line,
    check_outputs_name_path_and_headers,
    s3.check_quality_commands,
    s3.check_bundled_files_exist,
    check_stage_paths,
    check_template_headers_and_rows,
    check_template_rows_marked_example,
    check_template_marker_style,
    s3.check_plugin_paths_prefixed,
    check_template_versioning,
    s3.check_template_passes_versioning_lib,
    s3.check_reads_state,
    s3.check_template_tags,
    s3.check_template_no_placeholders,
    check_block_cells_are_ids,
    check_template_passes_shared_validator,
    check_unfilled_template_is_flagged,
)


def check_id(check: Callable[[SkillSpec], None]) -> str:
    """Readable pytest ID for a check function."""
    return check.__name__.removeprefix("check_")
