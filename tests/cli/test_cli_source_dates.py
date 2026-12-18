"""``npu-source`` records publication dates and stages, and notes as-of conflicts (item 12).

Uses ``add`` (no network): it shares the storing code with ``fetch``. The
run_cli clock reads 2026-12-14.
"""

from __future__ import annotations

import json

from npu_harness import cli_source, cli_state, mcp_source
from npu_harness import sources as so
from npu_harness import state as st

FOLDER = "docs/research/sources"
URL = "https://vendor.example/ds.txt"


def source(run_cli, project, *argv):
    """Run npu-source in ``project``."""
    return run_cli(cli_source.main, [*argv, "--project-dir", str(project)])


def saved(tmp_path, text="LIR-32 NETD 50 mK\n"):
    """A file the user saved by hand."""
    path = tmp_path / "saved" / "ds.txt"
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return str(path)


def project(run_cli, root, stage="S4", as_of="2026-12-01"):
    """A project whose state is at ``stage`` with the given concept date."""
    argv = ["init", "--project", "demo", "--as-of", as_of, "--project-dir", str(root)]
    assert run_cli(cli_state.main, argv).code == 0
    state = st.set_stage(
        st.state_from_dict(json.loads((root / ".npu/state.json").read_text())), stage
    )
    st.write_state(root, state)


def manifest(root):
    """The source manifest."""
    return so.read_manifest(root / FOLDER / "sources.toml")


def test_add_records_the_publication_date_and_the_stage(run_cli, tmp_path):
    project(run_cli, tmp_path)
    done = source(run_cli, tmp_path, "add", saved(tmp_path), "--url", URL, "--published", "2025-06")
    assert done.code == 0, done.err
    (entry,) = manifest(tmp_path)
    assert (entry.published, entry.stage, entry.retrieved) == ("2025-06", "S4", "2026-12-14")
    assert ", 2025-06, https://vendor.example/ds.txt (accessed 2026-12-14;" in done.out


def test_the_active_stage_wins_and_no_state_records_no_stage(run_cli, tmp_path):
    project(run_cli, tmp_path, stage="S0")
    argv = ["begin", "S0", "--command", "/soc:init", "--project-dir", str(tmp_path)]
    assert run_cli(cli_state.main, argv).code == 0
    assert source(run_cli, tmp_path, "add", saved(tmp_path), "--url", URL).code == 0
    assert manifest(tmp_path)[0].stage == "S0"
    bare = tmp_path / "bare"
    bare.mkdir()
    assert source(run_cli, bare, "add", saved(tmp_path), "--url", URL).code == 0
    assert manifest(bare)[0].stage == ""


def test_a_broken_state_records_no_stage(run_cli, tmp_path):
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text("{not json", encoding="utf-8")
    assert source(run_cli, tmp_path, "add", saved(tmp_path), "--url", URL).code == 0
    assert manifest(tmp_path)[0].stage == ""
    assert source(run_cli, tmp_path, "check").code == 0


def test_recording_again_keeps_an_earlier_publication_date(run_cli, tmp_path):
    project(run_cli, tmp_path)
    source(run_cli, tmp_path, "add", saved(tmp_path), "--url", URL, "--published", "2025")
    assert source(run_cli, tmp_path, "add", saved(tmp_path, "v2\n"), "--url", URL).code == 0
    assert manifest(tmp_path)[0].published == "2025"
    source(run_cli, tmp_path, "add", saved(tmp_path), "--url", URL, "--published", "2024-02-29")
    assert manifest(tmp_path)[0].published == "2024-02-29"


def test_bad_publication_dates_are_usage_errors(run_cli, tmp_path):
    for bad in ("2025-13", "June 2025", "2025-02-30", "25"):
        result = source(run_cli, tmp_path, "add", saved(tmp_path), "--url", URL, "--published", bad)
        assert result.code == 2, bad
        assert "YYYY, YYYY-MM or YYYY-MM-DD" in result.err


def test_check_notes_dates_after_the_as_of_date_without_failing(run_cli, tmp_path):
    project(run_cli, tmp_path)
    source(run_cli, tmp_path, "add", saved(tmp_path), "--url", URL, "--date", "2026-12-10")
    result = source(run_cli, tmp_path, "check")
    assert result.code == 0
    lines = result.out.splitlines()
    assert lines[0] == "1 source present and unchanged"
    assert lines[1].startswith(
        "note: ds: accessed 2026-12-10, after the project's as_of 2026-12-01"
    )
    path = tmp_path / ".npu" / "state.json"
    state = st.state_from_dict(json.loads(path.read_text()))
    st.write_state(tmp_path, st.set_stage_as_of(state, "S4", "2026-12-12", today="2026-12-14"))
    assert source(run_cli, tmp_path, "check").out.splitlines() == ["1 source present and unchanged"]


def test_check_without_a_state_has_no_notes(run_cli, tmp_path):
    source(run_cli, tmp_path, "add", saved(tmp_path), "--url", URL, "--published", "2030")
    assert source(run_cli, tmp_path, "check").out.splitlines() == ["1 source present and unchanged"]


def test_list_shows_the_publication_date(run_cli, tmp_path):
    source(run_cli, tmp_path, "add", saved(tmp_path), "--url", URL, "--published", "2025-06")
    listing = source(run_cli, tmp_path, "list").out
    assert "2026-12-14 (published 2025-06)" in listing
    data = source(run_cli, tmp_path, "list", "--json").json()
    assert data[0]["published"] == "2025-06"


def test_mcp_fetch_and_add_pass_the_publication_date():
    for name in ("fetch", "add"):
        tool = mcp_source.TOOLS[name]
        assert "published" in tool.definition()["inputSchema"]["properties"]
    argv = mcp_source.argv_for(mcp_source.TOOLS["fetch"], {"url": URL, "published": "2025"})
    assert "--published=2025" in argv
