"""Shared conformance checks for the S3 requirement skills.

Loaded by the ``tests/skills/test_<skill>_skill.py`` files with
``importlib.util.spec_from_file_location`` (it is not a conftest and not a
test module). Each check takes a ``SkillSpec`` and asserts one rule from the
Phase 1 contract (section 4 table headers, section 7 CLI names, section 9
skill conventions) against the skill's ``SKILL.md``, template and references.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SKILLS = REPO / "skills"

#: Body sections in the order contract section 9 requires.
SECTION_ORDER: tuple[str, ...] = (
    "Purpose",
    "Inputs",
    "Outputs",
    "Procedure",
    "Quality checks",
    "Pitfalls",
    "References",
)

#: Frontmatter keys contract section 9 and the Claude Code skills docs allow.
ALLOWED_KEYS = frozenset(
    {"name", "description", "when_to_use", "argument-hint", "paths", "context"}
)

#: Exact machine-table headers from contract section 4.
HEADERS: dict[str, str] = {
    "prd": "| ID | Requirement | Source | Priority | Acceptance criterion |",
    "srs": "| ID | Title | Requirement | Rationale | Source | Owner | Priority |"
    " Acceptance criterion | Verification | Status |",
    "budget": "| Block | Metric | Budget | Unit | Margin | Parent | Req |",
    "power_state": "| State | Description | Power | Unit | Entry latency | Exit latency |"
    " Wake sources | Req |",
    "interface": "| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |",
    "spec": "| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req |"
    " Basis | Confidence |",
    # Document versioning (phase1-update-1 §4).
    "doc_control": "| Document | Version | Status | Date | Owner |",
    "revision": "| Version | Date | Author | Change |",
}

#: Layout v1 folders that skills must no longer name (phase1-update-1 §3).
_V1_PATH = re.compile(r"(?<!product-research/)docs/(?:requirements|business|competition)/")
_DOC_ID = re.compile(r"^[A-Z0-9]+(?:-[A-Z0-9]+)+$")
_DOC_STATUS = ("Draft", "Review", "Approved", "Frozen")

_FENCE = re.compile(r"^ {0,3}(?:`{3,}|~{3,})")
_TAG = re.compile(r"\[[SA]\d+\]")
_DEFINED_TAG = re.compile(r"^\s*-\s*(\[[SA]\d+\])")
_ALIGN = re.compile(r"^:?-+:?$")
#: Template sample marker (shared interface decision: every sample row carries "EXAMPLE").
_EXAMPLE_MARK = re.compile(r"\bEXAMPLE\b:?\s*")
#: Document-ID prefix marker of the templates (phase1-update-1 §4); /npu:init records it.
DOC_PREFIX = "{{DOC_PREFIX}}"
#: Prefix a filled-in sample project uses in place of ``{{DOC_PREFIX}}``.
SAMPLE_PREFIX = "NX1"
#: Markers the placeholder check flags in project files; templates must not use them either
#: (the ``{{DOC_PREFIX}}`` marker is the one allowed template field).
_BAD_MARKERS = re.compile(
    r"\(example|<placeholder>|\(placeholder\)|\{\{(?!DOC_PREFIX\}\})", re.IGNORECASE
)
#: Plugin-internal paths written without ``${CLAUDE_PLUGIN_ROOT}/`` (audit L17).
_BARE_PLUGIN_PATH = re.compile(
    r"(?<!\{CLAUDE_PLUGIN_ROOT\}/)docs/(?:PLAN\.md|research/|dev/)|(?<![/\w])PLAN\.md"
)


@dataclass(frozen=True)
class SkillSpec:
    """What one S3 skill must provide.

    Attributes:
        name: Skill folder name.
        output: Project artifact path the skill writes (contract section 2).
        table: Key into ``HEADERS`` for the artifact's machine table.
        template: Template file name under ``templates/``.
        commands: Exact CLI lines the Quality checks must name.
    """

    name: str
    output: str
    table: str
    template: str
    commands: tuple[str, ...]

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


def frontmatter(text: str) -> dict[str, object]:
    """Parse the simple YAML frontmatter used by the skills.

    Supports ``key: value`` scalars and ``key:`` followed by ``- item`` lists,
    which is all the S3 skills use.

    Args:
        text: SKILL.md text starting with ``---``.

    Returns:
        The keys and values.
    """
    lines = text.splitlines()
    assert lines[0] == "---", "SKILL.md must start with frontmatter"
    end = lines.index("---", 1)
    data: dict[str, object] = {}
    key = ""
    for line in lines[1:end]:
        if line.startswith("  - ") or line.startswith("- "):
            existing = data.setdefault(key, [])
            assert isinstance(existing, list)
            existing.append(line.split("- ", 1)[1].strip())
            continue
        key, _, value = line.partition(":")
        assert not re.search(r":\s", value.strip()), f"unquoted ': ' in {key}"
        data[key.strip()] = value.strip() if value.strip() else []
    return data


def body_lines(text: str) -> list[str]:
    """Return the lines outside fenced code blocks (fenced lines become empty)."""
    out: list[str] = []
    fenced = False
    for line in text.splitlines():
        if _FENCE.match(line):
            fenced = not fenced
            out.append("")
        else:
            out.append("" if fenced else line)
    return out


def level2(text: str) -> list[str]:
    """Return the level-2 headings outside code blocks, in order."""
    return [line[3:].strip() for line in body_lines(text) if line.startswith("## ")]


def section(text: str, title: str) -> list[str]:
    """Return the lines of the level-2 section ``## <title>`` (empty if absent)."""
    lines = body_lines(text)
    start = next((i for i, line in enumerate(lines) if line.strip() == f"## {title}"), None)
    if start is None:
        return []
    rest = lines[start + 1 :]
    stop = next((i for i, line in enumerate(rest) if line.startswith("## ")), len(rest))
    return rest[:stop]


def split_cells(line: str) -> tuple[str, ...]:
    """Split a pipe-table row (no escaped pipes in the templates)."""
    return tuple(cell.strip() for cell in line.strip().strip("|").split("|"))


def rows(text: str, table: str) -> list[tuple[str, ...]]:
    """Return the body rows of every table with the given contract header."""
    lines = body_lines(text)
    header = split_cells(HEADERS[table])
    found: list[tuple[str, ...]] = []
    index = 0
    while index < len(lines) - 1:
        if (
            lines[index].startswith("|")
            and split_cells(lines[index]) == header
            and all(_ALIGN.match(c) for c in split_cells(lines[index + 1]))
        ):
            index += 2
            while index < len(lines) and lines[index].startswith("|"):
                found.append(split_cells(lines[index]))
                index += 1
        else:
            index += 1
    return found


def tags_defined(text: str) -> set[str]:
    """Tags listed as bullets under ``## Sources`` and ``## Assumptions``."""
    listed = section(text, "Sources") + section(text, "Assumptions")
    return {m.group(1) for line in listed if (m := _DEFINED_TAG.match(line))}


def tags_used(text: str) -> set[str]:
    """Tags used outside the Sources and Assumptions bullet definitions."""
    used: set[str] = set()
    for line in body_lines(text):
        definition = _DEFINED_TAG.match(line)
        rest = line[definition.end() :] if definition else line
        used.update(_TAG.findall(rest))
    return used


def fill(text: str) -> str:
    """Simulate a filled-in project document by dropping the template's sample markers.

    ``EXAMPLE: Pilot tile`` becomes ``Pilot tile`` in every cell alike, so
    parent links and IDs still match, and ``{{DOC_PREFIX}}`` becomes the
    sample project's prefix.

    Args:
        text: Template text.

    Returns:
        The same text without ``EXAMPLE`` markers or the prefix field.
    """
    return _EXAMPLE_MARK.sub("", text).replace(DOC_PREFIX, SAMPLE_PREFIX)


def document_id(spec: SkillSpec) -> str:
    """Template document ID: ``{{DOC_PREFIX}}-PR-<FILE>``, FILE the output stem upper-cased."""
    return f"{DOC_PREFIX}-PR-{Path(spec.output).stem.upper()}"


def bundle_files(spec: SkillSpec) -> list[Path]:
    """SKILL.md plus every template and reference file of the skill."""
    extra = [
        p for sub in ("templates", "references") for p in sorted((spec.folder / sub).glob("*"))
    ]
    return [spec.folder / "SKILL.md", *extra]


# ------------------------------------------------------------------- checks


def check_frontmatter(spec: SkillSpec) -> None:
    """Name equals folder; description is trigger-first and within limits."""
    data = frontmatter(spec.skill_text)
    assert set(data) <= ALLOWED_KEYS, set(data) - ALLOWED_KEYS
    assert data["name"] == spec.name
    description = str(data["description"])
    assert description.startswith("Use when")
    assert len(description) <= 1024
    assert len(description) + len(str(data.get("when_to_use", ""))) <= 1536
    # Angle brackets render as HTML entities in the skill listing.
    assert "<" not in description and ">" not in description


def check_paths_frontmatter(spec: SkillSpec) -> None:
    """The skill auto-activates on its own output file."""
    paths = frontmatter(spec.skill_text)["paths"]
    listed = paths if isinstance(paths, list) else [p.strip() for p in str(paths).split(",")]
    assert spec.output in listed


def check_sections_in_order(spec: SkillSpec) -> None:
    """Body sections appear once each, in contract order."""
    headings = [h for h in level2(spec.skill_text) if h in SECTION_ORDER]
    assert headings == list(SECTION_ORDER)


def check_line_limit(spec: SkillSpec) -> None:
    """SKILL.md stays under 500 lines."""
    assert len(spec.skill_text.splitlines()) < 500


def check_other_soc_line(spec: SkillSpec) -> None:
    """The skill says how to adapt it to a non-NPU SoC (contract section 9)."""
    assert "**Other SoCs:**" in "\n".join(section(spec.skill_text, "Purpose"))


def check_outputs_name_path_and_header(spec: SkillSpec) -> None:
    """Outputs names the artifact path and the exact machine-table header."""
    outputs = "\n".join(section(spec.skill_text, "Outputs"))
    assert spec.output in outputs
    assert HEADERS[spec.table] in spec.skill_text


def check_quality_commands(spec: SkillSpec) -> None:
    """Quality checks name the exact contract CLI commands."""
    text = spec.skill_text
    quality = text[text.index("## Quality checks") : text.index("## Pitfalls")]
    for command in spec.commands:
        assert command in quality, command


def check_bundled_files_exist(spec: SkillSpec) -> None:
    """Every ``${CLAUDE_SKILL_DIR}/...`` and plugin-root path named exists."""
    text = spec.skill_text
    for rel in re.findall(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)", text):
        assert (spec.folder / rel).exists(), rel
    for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text):
        assert (REPO / rel).exists(), rel


def check_template_header_and_rows(spec: SkillSpec) -> None:
    """The template holds the exact header with at least one row."""
    assert HEADERS[spec.table] in spec.template_text
    assert rows(spec.template_text, spec.table)


def check_template_rows_marked_example(spec: SkillSpec) -> None:
    """Every machine-table row in the template carries the ``EXAMPLE`` marker."""
    for row in rows(spec.template_text, spec.table):
        assert any("EXAMPLE" in cell for cell in row), row


def check_template_marker_style(spec: SkillSpec) -> None:
    """Only ``EXAMPLE`` marks samples; filling removes every trace of them."""
    text = spec.template_text
    assert not _BAD_MARKERS.search(text), _BAD_MARKERS.search(text)
    filled = fill(text)
    assert "EXAMPLE" not in filled
    for row in rows(filled, spec.table):
        assert not any(re.search(r"\bexample\b", cell, re.IGNORECASE) for cell in row), row


def check_plugin_paths_prefixed(spec: SkillSpec) -> None:
    """Plugin files are named through ``${CLAUDE_PLUGIN_ROOT}``; templates cite none."""
    for path in bundle_files(spec):
        text = path.read_text(encoding="utf-8")
        match = _BARE_PLUGIN_PATH.search(text)
        assert match is None, f"{path.name}: {match.group(0) if match else ''}"
        for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text):
            assert (REPO / rel).exists(), f"{path.name}: {rel}"
    assert "CLAUDE_PLUGIN_ROOT" not in spec.template_text


def check_v2_paths_only(spec: SkillSpec) -> None:
    """Skill, templates and references name only layout-v2 product-research paths."""
    for path in bundle_files(spec):
        match = _V1_PATH.search(path.read_text(encoding="utf-8"))
        assert match is None, f"{path.name}: {match.group(0) if match else ''}"
    assert spec.output.startswith("docs/product-research/requirements/")


def check_template_versioning(spec: SkillSpec) -> None:
    """H1, then the document control table; ends with a matching revision history.

    The Document cell is exactly ``{{DOC_PREFIX}}-PR-<FILE>`` with no
    ``EXAMPLE`` marker (phase1-update-1 §4); the SKILL names the same ID.
    """
    text = spec.template_text
    lines = [line for line in body_lines(text) if line.strip()]
    assert lines[0].startswith("# "), lines[0]
    assert lines[1] == HEADERS["doc_control"], lines[1]
    (control,) = rows(text, "doc_control")
    assert control[0] == document_id(spec), control[0]
    assert document_id(spec) in spec.skill_text
    document, version, status, date, owner = rows(fill(text), "doc_control")[0]
    assert _DOC_ID.match(document), document
    assert re.fullmatch(r"\d+\.\d+", version), version
    assert status in _DOC_STATUS and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) and owner
    assert level2(text)[-1] == "Revision history"
    history = rows("\n".join(section(text, "Revision history")), "revision")
    assert history and version in [row[0] for row in history]
    assert all(any("EXAMPLE" in cell for cell in row) for row in history)


def check_template_passes_versioning_lib(spec: SkillSpec) -> None:
    """The plugin's ``docs_versioned`` rules (lib/npu_harness/versioning) accept the filled file."""
    versioning = pytest.importorskip("npu_harness.versioning")
    assert versioning.problems(spec.output, fill(spec.template_text)) == ()


def check_reads_state(spec: SkillSpec) -> None:
    """The skill reads the project state, including the pilot kind."""
    text = spec.skill_text
    assert "npu-state show --json" in text
    assert "`pilot`" in text


def check_template_tags(spec: SkillSpec) -> None:
    """Sources and Assumptions exist; every tag used is defined and vice versa."""
    text = spec.template_text
    assert "Sources" in level2(text) and "Assumptions" in level2(text)
    assert tags_used(text) == tags_defined(text)


def check_template_no_placeholders(spec: SkillSpec) -> None:
    """No placeholder words anywhere outside code, and no lone ``?`` cells."""
    for line in body_lines(spec.template_text):
        assert not re.search(r"(?<!\w)(?:TBD|TBC|TODO|XXX)(?!\w)", line, re.IGNORECASE), line
        if line.startswith("|"):
            assert "?" not in split_cells(line), line


def check_template_passes_shared_validator(spec: SkillSpec) -> None:
    """The plugin's own validator (lib/npu_harness) accepts the filled-in template."""
    validators = pytest.importorskip("npu_harness.validators")
    text = fill(spec.template_text)
    issues = validators.validate_document(spec.output, text)
    issues += validators.placeholder_issues(spec.output, text)
    assert [i.render() for i in issues if i.severity == "error"] == []


def check_unfilled_template_is_flagged(spec: SkillSpec) -> None:
    """Copying the template without replacing its example rows fails validation."""
    validators = pytest.importorskip("npu_harness.validators")
    text = spec.template_text
    issues = validators.validate_document(spec.output, text)
    issues += validators.placeholder_issues(spec.output, text)
    issues += getattr(validators, "example_row_issues", lambda *_: ())(spec.output, text)
    flagged = {i.line for i in issues if i.severity == "error"}
    samples = set(rows(text, spec.table))
    row_lines = {
        number
        for number, line in enumerate(text.splitlines(), start=1)
        if line.startswith("|") and split_cells(line) in samples
    }
    assert row_lines and row_lines <= flagged, sorted(row_lines - flagged)


COMMON_CHECKS: tuple[Callable[[SkillSpec], None], ...] = (
    check_frontmatter,
    check_paths_frontmatter,
    check_sections_in_order,
    check_line_limit,
    check_other_soc_line,
    check_outputs_name_path_and_header,
    check_quality_commands,
    check_bundled_files_exist,
    check_template_header_and_rows,
    check_template_rows_marked_example,
    check_template_marker_style,
    check_plugin_paths_prefixed,
    check_v2_paths_only,
    check_template_versioning,
    check_template_passes_versioning_lib,
    check_reads_state,
    check_template_tags,
    check_template_no_placeholders,
    check_template_passes_shared_validator,
    check_unfilled_template_is_flagged,
)


def check_id(check: Callable[[SkillSpec], None]) -> str:
    """Readable pytest ID for a check function."""
    return check.__name__.removeprefix("check_")
