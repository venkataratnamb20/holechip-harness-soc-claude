"""Shared checks for the S1 capability-skill tests.

Not a test module (the leading underscore keeps pytest from collecting it).
Each ``test_<skill>_skill.py`` loads it by file path, so no conftest edit is
needed. The checks encode the Phase 1 contract: §9 skill conventions (front
matter, section order, size, quality-check commands, non-ML adaptation line)
and §4 machine tables plus evidence tags for the templates.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
SKILLS = REPO / "skills"
SECTION_ORDER = (
    "Purpose",
    "Inputs",
    "Outputs",
    "Procedure",
    "Quality checks",
    "Pitfalls",
    "References",
)
PLACEHOLDER_RE = re.compile(r"\b(TBD|TBC|TODO|XXX)\b|^\?$", re.IGNORECASE)
TAG_RE = re.compile(r"\[([SA][1-9][0-9]*)\]")
DEFINITION_RE = re.compile(r"^\s*(?:[-*]|\d+\.)\s+\[([SA][1-9][0-9]*)\]")
SKILL_DIR_REF_RE = re.compile(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)")
LOCAL_LINK_RE = re.compile(r"\]\(((?:references|templates|scripts)/[\w./-]+)\)")
PLUGIN_ROOT_REF_RE = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)")
# Plugin-internal documents must never be cited as if they were project files (audit L17).
PLUGIN_INTERNAL_RE = re.compile(
    r"(?<![\w}/])docs/(?:PLAN\.md|dev/|research/(?:competition|references|harness|lifecycle)/)"
)
HEADER_PLACEHOLDER_RE = re.compile(r"\((?:YYYY-MM-DD|product working name|project name)")
# Layout v1 folders are gone (update-1 §3); only docs/product-research/... is allowed.
V1_PATH_RE = re.compile(r"(?<![\w-])docs/(?:business|competition|requirements)/")
CONTROL_HEADER = "| Document | Version | Status | Date | Owner |"
REVISION_HEADER = "| Version | Date | Author | Change |"
DOC_ID_RE = re.compile(r"^[A-Z0-9]+(-[A-Z0-9]+)+$")
DOC_PREFIX = "{{DOC_PREFIX}}"
LEGACY_DOC_ID_RE = re.compile(r"EXAMPLE-PR-|<PROJECT>-PR")
VERSION_RE = re.compile(r"^\d+\.\d+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
STATUSES = {"Draft", "Review", "Approved", "Frozen"}
MAX_LINES = 500


def skill_text(skill: str) -> str:
    """Return the SKILL.md text of a skill."""
    return (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")


def template_text(skill: str, name: str) -> str:
    """Return the text of a template owned by a skill."""
    return (SKILLS / skill / "templates" / name).read_text(encoding="utf-8")


def reference_text(skill: str, name: str) -> str:
    """Return the text of a reference file owned by a skill."""
    return (SKILLS / skill / "references" / name).read_text(encoding="utf-8")


def split_frontmatter(text: str) -> tuple[dict, str]:
    """Split YAML front matter from the markdown body."""
    assert text.startswith("---\n"), "SKILL.md must start with YAML front matter"
    _, front, body = text.split("---\n", 2)
    return yaml.safe_load(front), body


def strip_code(text: str) -> str:
    """Remove fenced code blocks so headings and tables inside them are ignored."""
    return re.sub(r"^```.*?^```[^\n]*$", "", text, flags=re.MULTILINE | re.DOTALL)


def headings(text: str, level: int = 2) -> list[str]:
    """Return heading titles of one level, outside code blocks."""
    marker = "#" * level + " "
    return [
        line[len(marker) :].strip()
        for line in strip_code(text).splitlines()
        if line.startswith(marker)
    ]


def section(text: str, title: str) -> str:
    """Return the body of a level-2 section, up to the next level-2 heading.

    Code blocks stay in the returned text (quality-check commands live in
    them); write no line starting with ``## `` inside a code block.
    """
    match = re.search(
        rf"^## {re.escape(title)}\s*$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL
    )
    assert match, f"missing section ## {title}"
    return match.group(1)


def _cells(line: str) -> tuple[str, ...]:
    """Split a pipe-table line into trimmed cells."""
    return tuple(cell.strip() for cell in line.strip().strip("|").split("|"))


def table_rows(text: str, header: str) -> list[dict[str, str]]:
    """Return rows of every pipe table whose header matches ``header`` exactly."""
    wanted = _cells(header)
    rows: list[dict[str, str]] = []
    lines = strip_code(text).splitlines()
    index = 0
    while index < len(lines):
        if lines[index].lstrip().startswith("|") and _cells(lines[index]) == wanted:
            index += 2  # skip the header and the separator row
            while index < len(lines) and lines[index].lstrip().startswith("|"):
                cells = _cells(lines[index])
                assert len(cells) == len(wanted), f"wrong cell count: {lines[index]}"
                rows.append(dict(zip(wanted, cells, strict=True)))
                index += 1
        index += 1
    return rows


def defined_tags(text: str) -> set[str]:
    """Tags defined as list items in the ## Sources and ## Assumptions sections."""
    found: set[str] = set()
    for title in ("Sources", "Assumptions"):
        for line in section(text, title).splitlines():
            match = DEFINITION_RE.match(line)
            if match:
                found.add(match.group(1))
    return found


def used_tags(text: str) -> set[str]:
    """Every [S#]/[A#] tag used in the text."""
    return set(TAG_RE.findall(text))


# Numbers followed by letters ("8B-class") count, as in evals/score_phase1.py.
NUMBER_RE = re.compile(r"(?<![\w.\-/])\d[\d,.]*(?!-)")
LIST_MARKER_RE = re.compile(r"^\s*\d+\.\s")


def untagged_number_lines(text: str, ignore_headers: tuple[str, ...] = ()) -> list[str]:
    """Lines that hold a number but no [S#]/[A#] tag (contract §4 evidence rule).

    Ignored: code blocks, HTML comments, headings, table separators, the
    Sources and Assumptions sections, list-item numbers, and rows of tables
    whose header is in ``ignore_headers`` (for example score tables of 1-5
    ratings). Metadata lines such as ``**Model year:** 2026`` are checked,
    as the eval scorer checks them.
    """
    body = re.sub(r"<!--.*?-->", "", strip_code(text), flags=re.DOTALL)
    body = re.split(r"^## (?:Sources|Assumptions)\s*$", body, flags=re.MULTILINE)[0]
    headers = (*ignore_headers, CONTROL_HEADER, REVISION_HEADER)
    ignored_rows = {
        " | ".join(row.values()) for header in headers for row in table_rows(text, header)
    }
    problems = []
    for line in body.splitlines():
        stripped = line.strip()
        if (
            not stripped
            or stripped.startswith("#")
            or set(stripped) <= {"|", "-", " ", ":"}
            or " | ".join(_cells(stripped)) in ignored_rows
        ):
            continue
        if NUMBER_RE.search(LIST_MARKER_RE.sub("", line)) and not TAG_RE.search(line):
            problems.append(line)
    return problems


def assert_skill_shape(
    skill: str,
    *,
    outputs: tuple[str, ...],
    fork: bool,
    paths: tuple[str, ...] = (),
    validate_targets: tuple[str, ...] = (),
) -> None:
    """Assert the §9 conventions for one capability skill."""
    text = skill_text(skill)
    front, body = split_frontmatter(text)
    assert front["name"] == skill
    description = front["description"]
    assert description.startswith("Use when"), "description must start with 'Use when'"
    assert len(description) <= 1024
    assert front.get("context") == ("fork" if fork else None)
    declared = front.get("paths", [])
    declared = [declared] if isinstance(declared, str) else declared
    assert set(paths) <= set(declared), f"paths must include {paths}"
    assert "disable-model-invocation" not in front, "capability skills stay model-invocable"
    assert tuple(headings(body)) == SECTION_ORDER
    assert len(text.splitlines()) < MAX_LINES
    assert "non-ML SoC" in section(body, "Purpose"), "one-line adaptation for non-ML SoCs"
    output_section = section(body, "Outputs")
    for output in outputs:
        assert output in output_section, f"Outputs must name {output}"
    checks = section(body, "Quality checks")
    assert "npu-gate check G1 --partial S1" in checks
    for target in validate_targets:
        assert f"npu-trace validate {target}" in checks
    for relative in SKILL_DIR_REF_RE.findall(text) + LOCAL_LINK_RE.findall(text):
        assert (SKILLS / skill / relative).exists(), f"{skill} refers to missing {relative}"
    for relative in PLUGIN_ROOT_REF_RE.findall(text):
        assert (REPO / relative).exists(), f"{skill} refers to missing plugin file {relative}"
    assert "${CLAUDE_SKILL_DIR}/../../docs" not in text, "use ${CLAUDE_PLUGIN_ROOT}/docs/..."
    assert not PLUGIN_INTERNAL_RE.search(text), "plugin docs must be ${CLAUDE_PLUGIN_ROOT}/docs/..."
    assert "does not see the conversation" not in text, "fork note is wrong when preloaded"
    assert "npu-state show --json" in text, "read as_of, pilot and business_model from state"
    assert "as_of" in text, "as-of mode: sources and options dated on or before as_of"
    assert "Research budget" in text, "research-budget rule"
    skill_files = [path for path in (SKILLS / skill).rglob("*") if path.is_file()]
    for path in skill_files:
        if path.suffix in {".md", ".toml", ".py"}:
            content = path.read_text(encoding="utf-8")
            assert not V1_PATH_RE.search(content), f"layout v1 path in {path.name}"
            assert not LEGACY_DOC_ID_RE.search(content), f"old document ID form in {path.name}"
    for needle in (
        "document control table",
        f"`{DOC_PREFIX}-PR-",
        "`0.1`",
        "`Draft`",
        "`Approved`",
        "Revision history",
    ):
        assert needle in text, f"versioning rule needs {needle!r}"
    # As-of fallback when no archived copy can be fetched (round-2 eval follow-up).
    assert "archived copy" in text and "dates the fact" in text, "as-of citation fallback"
    assert "confidence one step" in text, "lower confidence when the page does not date the fact"


def assert_template_basics(text: str, *, machine_headers: tuple[str, ...] = ()) -> None:
    """Assert evidence tags, example marking and placeholder rules for a template."""
    assert "EXAMPLE" in text, "example content must be marked EXAMPLE"
    found = headings(text)
    assert "Sources" in found and "Assumptions" in found
    undefined = used_tags(text) - defined_tags(text)
    assert not undefined, f"tags used but not defined in Sources/Assumptions: {sorted(undefined)}"
    for header in machine_headers:
        rows = table_rows(text, header)
        assert rows, f"template lacks a machine table with header {header}"
        for row in rows:
            for column, cell in row.items():
                assert not PLACEHOLDER_RE.search(cell), f"placeholder in {column}: {cell!r}"
    unmarked = sample_rows_without_example(text)
    assert not unmarked, f"sample table rows must carry EXAMPLE (audit M1): {unmarked[:3]}"
    assert not HEADER_PLACEHOLDER_RE.search(text), "header placeholders must say EXAMPLE"
    assert not PLUGIN_INTERNAL_RE.search(text), "cite the source URL, not a plugin file"


def sample_rows_without_example(text: str) -> list[str]:
    """Table body rows that lack the EXAMPLE marker (audit M1).

    Rows inside a script-generated block (from a ``<!-- Generated by`` comment
    to the next level-2 heading) are skipped: the script regenerates them from
    the project's own inputs. Such a block must still contain EXAMPLE once.
    """
    problems: list[str] = []
    in_generated = False
    generated_has_example = True
    lines = strip_code(text).splitlines()
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("<!-- Generated by"):
            in_generated, generated_has_example = True, False
            continue
        if stripped.startswith("## "):
            assert generated_has_example, "a generated sample block must contain EXAMPLE"
            in_generated = False
        if in_generated:
            generated_has_example |= "EXAMPLE" in stripped
            continue
        is_row = stripped.startswith("|") and not set(stripped) <= {"|", "-", " ", ":"}
        following = lines[index + 1].strip() if index + 1 < len(lines) else ""
        is_header = following.startswith("|") and set(following) <= {"|", "-", " ", ":"}
        is_control = stripped.startswith(f"| {DOC_PREFIX}-")
        if is_row and not is_header and not is_control and "EXAMPLE" not in stripped:
            problems.append(stripped)
    return problems


def doc_id_for(file_name: str) -> str:
    """Return the template Document ID for a product-research file (update-1 §4).

    Args:
        file_name: The document's file name, e.g. ``business-case.md``.

    Returns:
        ``{{DOC_PREFIX}}-PR-<FILE>``, FILE being the stem upper-cased with its
        hyphens kept, e.g. ``{{DOC_PREFIX}}-PR-BUSINESS-CASE``.
    """
    return f"{DOC_PREFIX}-PR-{Path(file_name).stem.upper()}"


def assert_versioned(text: str, file_name: str) -> None:
    """Assert the update-1 §4 document control table and revision history.

    The H1 comes first, then the control table, whose Document cell is
    ``{{DOC_PREFIX}}-PR-<FILE>`` (the ``{{`` placeholder marks the sample row);
    the last section is ``## Revision history`` with a row whose Version
    equals the control table's Version.

    Args:
        text: The template text.
        file_name: The file name the template is written to in a project.
    """
    lines = [line for line in text.splitlines() if line.strip()]
    assert lines[0].startswith("# "), "the template must start with its H1"
    assert lines[1].strip() == CONTROL_HEADER, "the control table must follow the H1"
    control = table_rows(text, CONTROL_HEADER)
    assert len(control) == 1, "exactly one control row"
    row = control[0]
    assert row["Document"] == doc_id_for(file_name), row["Document"]
    assert DOC_ID_RE.match(row["Document"].replace(DOC_PREFIX, "EDGELLMM2")), row["Document"]
    assert VERSION_RE.match(row["Version"]) and row["Version"] == "0.1"
    assert row["Status"] in STATUSES and row["Status"] == "Draft"
    assert DATE_RE.match(row["Date"]) and row["Owner"]
    assert headings(text)[-1] == "Revision history", "Revision history must be the last section"
    history = table_rows(section(text, "Revision history"), REVISION_HEADER)
    assert history, "revision history needs at least one row"
    assert any(entry["Version"] == row["Version"] for entry in history)
    assert all("EXAMPLE" in " ".join(entry.values()) for entry in history)
