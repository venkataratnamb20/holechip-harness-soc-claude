"""Shared conformance checks for the S4 numerics and golden-model skills.

Loaded by ``tests/skills/test_<skill>_skill.py`` with
``importlib.util.spec_from_file_location`` (not a conftest, not a test
module). It reuses the Markdown parsers of ``_s3_skill_checks.py`` and adds
the Phase 2 rules: stage-2 output paths, ``{{DOC_PREFIX}}-AP-<FILE>`` document
IDs, the Numerics table header (phase2-contract §4.1) and the CLI lines the
Quality checks must name.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SKILLS = REPO / "skills"


def _load_s3():
    """Load the S3 helper once (it is shared by name with the S3 tests)."""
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

NUMERICS_HEADER = (
    "| Op | Weights | Activations | Accumulator | Output | Method"
    " | Max error | Metric | Golden | Req |"
)
DOC_CONTROL = s3.HEADERS["doc_control"]
REVISION = s3.HEADERS["revision"]
_DOC_ID = re.compile(r"^[A-Z0-9]+(?:-[A-Z0-9]+)+$")
_DOC_STATUS = ("Draft", "Review", "Approved", "Frozen")
STAGE2_DOCS = "docs/architecture-and-plan/architecture/"


@dataclass(frozen=True)
class SkillSpec:
    """What one Phase 2 numerics skill must provide.

    Attributes:
        name: Skill folder name.
        outputs: Project paths the Outputs section must name.
        commands: Exact CLI lines the Quality checks must name.
        paths: Globs the ``paths`` frontmatter must list (empty: no ``paths``).
    """

    name: str
    outputs: tuple[str, ...]
    commands: tuple[str, ...]
    paths: tuple[str, ...] = ()

    @property
    def folder(self) -> Path:
        """Skill folder."""
        return SKILLS / self.name

    @property
    def skill_text(self) -> str:
        """Text of SKILL.md."""
        return (self.folder / "SKILL.md").read_text(encoding="utf-8")


@dataclass(frozen=True)
class TemplateSpec:
    """A versioned Markdown template of a Phase 2 skill.

    Attributes:
        skill: Owning skill folder.
        file: Template file name under ``templates/``.
        output: Project path the template is copied to.
        header: Machine-table header the template must hold, or None.
    """

    skill: str
    file: str
    output: str
    header: str | None

    @property
    def text(self) -> str:
        """Template text."""
        return (SKILLS / self.skill / "templates" / self.file).read_text(encoding="utf-8")

    @property
    def document_id(self) -> str:
        """``{{DOC_PREFIX}}-AP-<FILE>``, FILE the output's stem upper-cased (contract §2)."""
        return f"{s3.DOC_PREFIX}-AP-{Path(self.output).stem.upper()}"


def table_rows(text: str, header: str) -> list[tuple[str, ...]]:
    """Return the body rows of every table with this exact header line."""
    lines = s3.body_lines(text)
    found: list[tuple[str, ...]] = []
    for index, line in enumerate(lines[:-1]):
        if line.strip() == header and lines[index + 1].startswith("|"):
            cursor = index + 2
            while cursor < len(lines) and lines[cursor].startswith("|"):
                found.append(s3.split_cells(lines[cursor]))
                cursor += 1
    return found


# ------------------------------------------------------------------ skill checks


def check_frontmatter(spec: SkillSpec) -> None:
    """Name equals folder; trigger-first description within limits; allowed keys only."""
    data = s3.frontmatter(spec.skill_text)
    assert set(data) <= s3.ALLOWED_KEYS, set(data) - s3.ALLOWED_KEYS
    assert data["name"] == spec.name
    description = str(data["description"])
    assert description.startswith("Use when")
    assert len(description) <= 1024
    assert "<" not in description and ">" not in description


def check_paths(spec: SkillSpec) -> None:
    """The skill auto-activates on exactly the globs it owns."""
    data = s3.frontmatter(spec.skill_text)
    if not spec.paths:
        assert "paths" not in data
        return
    assert data["paths"] == list(spec.paths)


def check_sections(spec: SkillSpec) -> None:
    """Body sections appear once each, in contract order; under 500 lines."""
    headings = [h for h in s3.level2(spec.skill_text) if h in s3.SECTION_ORDER]
    assert headings == list(s3.SECTION_ORDER)
    assert len(spec.skill_text.splitlines()) < 500


def check_other_soc_line(spec: SkillSpec) -> None:
    """Purpose says how to adapt the skill to a non-ML SoC."""
    assert "**Other SoCs:**" in "\n".join(s3.section(spec.skill_text, "Purpose"))


def check_reads_state(spec: SkillSpec) -> None:
    """The skill reads the project state, including the pilot kind."""
    assert "npu-state show --json" in spec.skill_text
    assert "`pilot`" in spec.skill_text


def check_outputs(spec: SkillSpec) -> None:
    """Outputs names every project path the skill writes."""
    outputs = "\n".join(s3.section(spec.skill_text, "Outputs"))
    for path in spec.outputs:
        assert path in outputs, path


def check_quality_commands(spec: SkillSpec) -> None:
    """Quality checks name the exact Phase 2 commands (code blocks included)."""
    text = spec.skill_text
    quality = text[text.index("## Quality checks") : text.index("## Pitfalls")]
    for command in spec.commands:
        assert command in quality, command


def check_bundled_and_plugin_paths(spec: SkillSpec) -> None:
    """Every skill-dir and plugin-root path exists; no bare plugin-internal paths."""
    for path in [spec.folder / "SKILL.md", *sorted(spec.folder.rglob("*.md"))]:
        text = path.read_text(encoding="utf-8")
        for rel in re.findall(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)", text):
            assert (spec.folder / rel.rstrip("/.")).exists(), f"{path.name}: {rel}"
        for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text):
            assert (REPO / rel).exists(), f"{path.name}: {rel}"
        match = s3._BARE_PLUGIN_PATH.search(text)
        assert match is None, f"{path.name}: {match.group(0) if match else ''}"


def check_relative_links(spec: SkillSpec) -> None:
    """Markdown links to bundled files resolve."""
    for rel in re.findall(r"\]\(((?:references|templates|scripts)/[^)]+)\)", spec.skill_text):
        assert (spec.folder / rel).exists(), rel


def check_no_placeholders(spec: SkillSpec) -> None:
    """No placeholder words in the skill outside code blocks."""
    for line in s3.body_lines(spec.skill_text):
        assert not re.search(r"(?<!\w)(?:TBD|TBC|TODO|XXX)(?!\w)", line), line


SKILL_CHECKS = (
    check_frontmatter,
    check_paths,
    check_sections,
    check_other_soc_line,
    check_reads_state,
    check_outputs,
    check_quality_commands,
    check_bundled_and_plugin_paths,
    check_relative_links,
    check_no_placeholders,
)


# --------------------------------------------------------------- template checks


def check_template_versioning(spec: TemplateSpec) -> None:
    """H1, then the control table with the AP document ID; matching revision history."""
    text = spec.text
    lines = [line for line in s3.body_lines(text) if line.strip()]
    assert lines[0].startswith("# "), lines[0]
    assert lines[1] == DOC_CONTROL, lines[1]
    (control,) = table_rows(text, DOC_CONTROL)
    assert control[0] == spec.document_id, control[0]
    document, version, status, date, owner = table_rows(s3.fill(text), DOC_CONTROL)[0]
    assert _DOC_ID.match(document), document
    assert re.fullmatch(r"\d+\.\d+", version), version
    assert status in _DOC_STATUS and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) and owner
    assert s3.level2(text)[-1] == "Revision history"
    history = table_rows("\n".join(s3.section(text, "Revision history")), REVISION)
    assert history and version in [row[0] for row in history]
    assert all(any("EXAMPLE" in cell for cell in row) for row in history)


def check_template_passes_versioning_lib(spec: TemplateSpec) -> None:
    """The plugin's docs_versioned rules accept the filled template."""
    versioning = pytest.importorskip("npu_harness.versioning")
    assert versioning.problems(spec.output, s3.fill(spec.text)) == ()


def check_template_tags(spec: TemplateSpec) -> None:
    """Sources and Assumptions exist; every tag used is defined and vice versa."""
    text = spec.text
    assert "Sources" in s3.level2(text) and "Assumptions" in s3.level2(text)
    assert s3.tags_used(text) == s3.tags_defined(text)


def check_template_markers(spec: TemplateSpec) -> None:
    """Machine rows carry EXAMPLE; filling removes every marker; no other markers."""
    text = spec.text
    assert not s3._BAD_MARKERS.search(text), s3._BAD_MARKERS.search(text)
    filled = s3.fill(text)
    assert "EXAMPLE" not in filled
    if spec.header:
        rows = table_rows(text, spec.header)
        assert rows
        assert all(any("EXAMPLE" in cell for cell in row) for row in rows)


def check_template_no_placeholders(spec: TemplateSpec) -> None:
    """No placeholder words outside code, and no lone ``?`` cells."""
    for line in s3.body_lines(spec.text):
        assert not re.search(r"(?<!\w)(?:TBD|TBC|TODO|XXX)(?!\w)", line, re.IGNORECASE), line
        if line.startswith("|"):
            assert "?" not in s3.split_cells(line), line


def check_template_output_path(spec: TemplateSpec) -> None:
    """The template is for a stage-2 architecture document."""
    assert spec.output.startswith(STAGE2_DOCS)
    assert "CLAUDE_PLUGIN_ROOT" not in spec.text


TEMPLATE_CHECKS = (
    check_template_versioning,
    check_template_passes_versioning_lib,
    check_template_tags,
    check_template_markers,
    check_template_no_placeholders,
    check_template_output_path,
)


def check_id(check) -> str:
    """Readable pytest ID for a check function."""
    return check.__name__.removeprefix("check_")
