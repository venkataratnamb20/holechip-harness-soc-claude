"""Document IDs in skills, templates, agents and rules follow ``<PREFIX>-<AREA>-<FILE>``.

Phase 1 §2 and Phase 2 §2: AREA is ``PR`` under ``docs/product-research/``,
``AP`` under ``docs/architecture-and-plan/`` and ``PRG`` under
``docs/program/``; FILE is the file name upper-cased without its extension.
``docs_versioned`` checks only the ID's shape, so a skill that teaches the
wrong file part (``-AP-GOLDEN`` for ``golden-model.md``) goes unnoticed in
every project; these tests catch it in the plugin.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from npu_harness import layout

REPO = Path(__file__).resolve().parents[2]
SKILLS = REPO / "skills"
AREAS = {
    "PR": "docs/product-research/",
    "AP": "docs/architecture-and-plan/",
    "PRG": "docs/program/",
}
_ID = re.compile(r"(?:\{\{DOC_PREFIX\}\}|<PREFIX>)-(PRG|PR|AP)-([A-Z0-9]+(?:-[A-Z0-9]+)*)")
#: Command skills are rendered by the host as they are: no template placeholders.
COMMANDS = ("arch", "uarch", "arch-research", "stage", "gate", "next", "status", "review")


def _stems() -> dict[str, set[str]]:
    """Upper-cased file stems of the registered Markdown documents, by area."""
    paths = {a.path for a in layout.LAYOUTS[2].artifacts if a.path.endswith(".md")}
    return {
        area: {Path(p).stem.upper() for p in paths if p.startswith(root)}
        for area, root in AREAS.items()
    }


def _files() -> list[Path]:
    """Every Markdown file of the skills, plus the agents and the rules file."""
    found = sorted(p for p in SKILLS.rglob("*.md") if "__pycache__" not in p.parts)
    found += sorted((REPO / "agents").glob("*.md"))
    return [*found, REPO / "rules" / "npu-harness.mdc"]


@pytest.mark.parametrize("path", _files(), ids=lambda p: str(p.relative_to(REPO)))
def test_document_ids_name_a_registered_document(path):
    stems = _stems()
    text = path.read_text(encoding="utf-8")
    wrong = [f"{area}-{name}" for area, name in _ID.findall(text) if name not in stems[area]]
    assert wrong == [], f"{path.relative_to(REPO)}: {wrong}"


def test_template_control_tables_use_their_own_file_name():
    """A template's control-table ID ends with the template's own file stem."""
    for template in sorted(SKILLS.glob("*/templates/*.md")):
        lines = template.read_text(encoding="utf-8").splitlines()
        rows = [line for line in lines[:8] if line.startswith("| {{DOC_PREFIX}}-")]
        if not rows:
            continue
        doc_id = rows[0].split("|")[1].strip()
        assert doc_id.endswith("-" + template.stem.upper()), (template.name, doc_id)


@pytest.mark.parametrize("name", COMMANDS)
def test_command_skills_show_no_unrendered_prefix_placeholder(name):
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    assert "{{DOC_PREFIX}}" not in text, name
