"""Sources that carry no date (smart-camera-soc P5, secure-iot-mcu R2-09).

A README on a moving branch, or a repository file pinned at a commit, has no
publication date in the document; ``npu-source check`` noted it on every run
after the stage's as-of date, and only a stage as-of date (set by the user)
silenced it. Now:

* ``--published undated`` (MCP ``published: "undated"``) records that the
  page carries no date (``published = "undated"`` in ``sources.toml``);
* ``check`` prints one summary note for the undated sources accessed after
  their as-of date, and keeps the per-source note for sources that simply
  lack the field, which now also names ``--published undated``;
* a commit date cannot be read offline from a GitHub URL (it holds only the
  commit), so the author gives it with ``--published``; the skills say so.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from npu_harness import cli_source, cli_state, mcp_source
from npu_harness import sources as so
from npu_harness import state as state_mod

REPO = Path(__file__).resolve().parents[2]
FOLDER = "docs/research/sources"
README = "https://github.com/tinytapeout/tt-support-tools/blob/main/README.md"
ENTRY = so.Entry(
    name="readme",
    url=README,
    file="readme.md",
    sha256="ab" * 32,
    retrieved="2026-12-17",
    stage="S4",
)


def entry(**changes) -> so.Entry:
    """The sample entry with some fields changed."""
    return so.Entry(**{**ENTRY.__dict__, **changes})


# ------------------------------------------------------------------ notes


def test_undated_sources_get_one_summary_note():
    entries = [
        entry(name="late", published="2027"),
        entry(name="tt-readme", published="undated"),
        entry(name="missing"),
        entry(name="ibex-readme", published="undated", stage="S5"),
        entry(name="early-undated", published="undated", retrieved="2026-12-01"),
    ]
    notes = so.date_notes(entries, "2026-12-14", {"S5": "2026-12-15"})
    assert len(notes) == 3
    assert notes[0].startswith("late: published 2027")
    assert notes[1].startswith("missing: accessed 2026-12-17, after the project's as_of")
    assert notes[2].startswith(
        '2 sources recorded as undated (published = "undated") were accessed after the as-of '
        "date they serve: tt-readme (accessed 2026-12-17, after the project's as_of 2026-12-14), "
        "ibex-readme (accessed 2026-12-17, after the S5 as-of date 2026-12-15)"
    )
    assert "early-undated" not in "".join(notes)
    assert sum("tt-readme" in note for note in notes) == 1


def test_one_undated_source_reads_in_the_singular():
    (note,) = so.date_notes([entry(published="undated")], "2026-12-14", {})
    assert note.startswith('1 source recorded as undated (published = "undated") was accessed')
    assert "npu-state as-of" in note


def test_the_per_source_note_names_undated():
    (note,) = so.date_notes([entry()], "2026-12-14", {})
    assert "--published undated" in note
    assert "commit date" in note


@given(as_of=st.dates().map(lambda d: d.isoformat()), retrieved=st.dates())
def test_an_undated_source_is_never_published_after_anything(as_of, retrieved):
    notes = so.date_notes([entry(published="undated", retrieved=retrieved.isoformat())], as_of, {})
    assert not any("published undated" in note for note in notes)
    assert len(notes) == (1 if retrieved.isoformat() > as_of else 0)


def test_the_citation_and_manifest_keep_undated(tmp_path):
    undated = entry(published="undated")
    assert ', "readme", undated, https://github.com/' in so.citation(undated, "s")
    path = tmp_path / "sources.toml"
    so.write_manifest(path, [undated])
    assert 'published = "undated"' in path.read_text(encoding="utf-8")
    assert so.read_manifest(path) == [undated]


# ------------------------------------------------------------------ CLI


def run(run_cli, project, *argv):
    """Run npu-source in ``project``."""
    return run_cli(cli_source.main, [*argv, "--project-dir", str(project)])


def project(run_cli, root, as_of="2026-12-01"):
    """A project at S4 with the given concept date."""
    argv = ["init", "--project", "demo", "--as-of", as_of, "--project-dir", str(root)]
    assert run_cli(cli_state.main, argv).code == 0
    path = root / ".npu/state.json"
    data = state_mod.state_from_dict(json.loads(path.read_text()))
    state_mod.write_state(root, state_mod.set_stage(data, "S4"))


def saved(tmp_path, name="README.md", text="# TT support tools\n"):
    """A file the user saved by hand."""
    path = tmp_path / "saved" / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return str(path)


def manifest(root):
    """The source manifest."""
    return so.read_manifest(root / FOLDER / "sources.toml")


def test_add_records_undated_and_check_prints_one_summary(run_cli, tmp_path):
    project(run_cli, tmp_path)
    for name in ("a.md", "b.md"):
        url = README.replace("README.md", name)
        argv = ["add", saved(tmp_path, name), "--url", url, "--published", "Undated"]
        done = run(run_cli, tmp_path, *argv)
        assert done.code == 0, done.err
        assert ", undated, https://github.com/" in done.out
    assert [item.published for item in manifest(tmp_path)] == ["undated", "undated"]
    result = run(run_cli, tmp_path, "check")
    assert result.code == 0
    lines = result.out.splitlines()
    assert lines[0] == "2 sources present and unchanged"
    assert len(lines) == 2 and lines[1].startswith("note: 2 sources recorded as undated")
    assert "(undated)" in run(run_cli, tmp_path, "list").out


def test_undated_survives_a_refetch_and_a_date_replaces_it(run_cli, tmp_path):
    project(run_cli, tmp_path)
    run(run_cli, tmp_path, "add", saved(tmp_path), "--url", README, "--published", "undated")
    assert run(run_cli, tmp_path, "add", saved(tmp_path, text="v2\n"), "--url", README).code == 0
    assert manifest(tmp_path)[0].published == "undated"
    run(run_cli, tmp_path, "add", saved(tmp_path), "--url", README, "--published", "2026-11-30")
    assert manifest(tmp_path)[0].published == "2026-11-30"


def test_a_bad_published_value_names_undated(run_cli, tmp_path):
    result = run(run_cli, tmp_path, "add", saved(tmp_path), "--url", README, "--published", "n/a")
    assert result.code == 2
    assert "YYYY, YYYY-MM or YYYY-MM-DD" in result.err and "undated" in result.err


def test_mcp_accepts_undated():
    for name in ("fetch", "add"):
        spec = mcp_source.TOOLS[name].definition()["inputSchema"]["properties"]["published"]
        assert re.fullmatch(spec["pattern"], "undated")
        assert re.fullmatch(spec["pattern"], "2025-06")
        assert not re.fullmatch(spec["pattern"], "June 2025")
        assert "undated" in spec["description"]
    arguments = {"path": "x", "url": README, "published": "undated"}
    argv = mcp_source.argv_for(mcp_source.TOOLS["add"], arguments)
    assert "--published=undated" in argv


# ------------------------------------------------------------------ documentation


def test_the_skills_and_contract_explain_undated_and_commit_dates():
    sources = (REPO / "skills" / "sources" / "SKILL.md").read_text(encoding="utf-8")
    research = (REPO / "skills" / "research" / "SKILL.md").read_text(encoding="utf-8")
    contract = (REPO / "docs" / "dev" / "phase1-contract.md").read_text(encoding="utf-8")
    for text in (sources, research, contract):
        assert "--published undated" in text
        assert "commit date" in text
    assert "one summary note" in sources and "one summary note" in contract
