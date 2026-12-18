"""In-process tests for the stage as-of date in ``npu-state`` (backlog item 12).

``npu-state as-of`` shows the project's and each stage's as-of date, prints
the date one stage uses, records one (``DATE`` or ``today``) or clears it;
``npu-state begin STAGE --as-of DATE`` records it as the stage begins. The
run_cli clock reads 2026-12-14.
"""

from __future__ import annotations

import json

from npu_harness import cli_state
from npu_harness import state as st


def init(run_cli, root, as_of="2026-12-01"):
    """Create a project whose concept date is ``as_of``."""
    argv = ["init", "--project", "demo", "--as-of", as_of, "--project-dir", str(root)]
    assert run_cli(cli_state.main, argv).code == 0


def as_of(run_cli, root, *args):
    """Run ``npu-state as-of`` in the project."""
    return run_cli(cli_state.main, ["as-of", *args, "--project-dir", str(root)])


def stored(root) -> dict:
    """The state file as JSON."""
    return json.loads((root / ".npu" / "state.json").read_text(encoding="utf-8"))


def test_show_lists_the_project_date_and_no_stage_dates(run_cli, tmp_path):
    init(run_cli, tmp_path)
    result = as_of(run_cli, tmp_path)
    assert result.code == 0
    assert result.out.splitlines() == [
        "Project as of: 2026-12-01",
        "Stage as-of dates: none (every stage uses the project's)",
    ]
    assert "stage_as_of" not in stored(tmp_path)


def test_set_print_and_clear_a_stage_date(run_cli, tmp_path):
    init(run_cli, tmp_path)
    result = as_of(run_cli, tmp_path, "S4", "2026-12-10")
    assert result.code == 0
    assert "S4 as-of date: none -> 2026-12-10 (project as of 2026-12-01)" in result.out
    assert stored(tmp_path)["stage_as_of"] == {"S4": "2026-12-10"}
    log = (tmp_path / ".npu" / "logs" / "state-changes.jsonl").read_text().splitlines()
    assert json.loads(log[-1]) == {
        "at": "2026-12-14T10:00:00Z",
        "command": "as-of",
        "changes": {"stage_as_of.S4": [None, "2026-12-10"]},
    }
    assert as_of(run_cli, tmp_path, "S4").out.strip() == "S4: 2026-12-10 (stage date)"
    assert as_of(run_cli, tmp_path, "S5").out.strip() == "S5: 2026-12-01 (project as_of)"
    listing = as_of(run_cli, tmp_path).out
    assert "Stage as-of dates: S4 2026-12-10" in listing
    cleared = as_of(run_cli, tmp_path, "S4", "--clear")
    assert cleared.code == 0 and "S4 as-of date: 2026-12-10 -> none" in cleared.out
    assert "stage_as_of" not in stored(tmp_path)


def test_today_and_json(run_cli, tmp_path):
    init(run_cli, tmp_path)
    assert as_of(run_cli, tmp_path, "S4", "today").code == 0
    assert stored(tmp_path)["stage_as_of"] == {"S4": "2026-12-14"}
    data = as_of(run_cli, tmp_path, "S4", "--json").json()
    assert data == {"stage": "S4", "as_of": "2026-12-14", "from": "stage"}
    whole = as_of(run_cli, tmp_path, "--json").json()
    assert whole == {"as_of": "2026-12-01", "stage_as_of": {"S4": "2026-12-14"}}


def test_setting_the_same_date_changes_nothing(run_cli, tmp_path):
    init(run_cli, tmp_path)
    as_of(run_cli, tmp_path, "S4", "2026-12-10")
    again = as_of(run_cli, tmp_path, "S4", "2026-12-10")
    assert again.code == 0 and "Nothing changed" in again.out
    log = (tmp_path / ".npu" / "logs" / "state-changes.jsonl").read_text().splitlines()
    assert len(log) == 1


def test_refusals(run_cli, tmp_path):
    init(run_cli, tmp_path)
    early = as_of(run_cli, tmp_path, "S4", "2026-11-30")
    assert early.code == 1 and "before the project's as_of 2026-12-01" in early.err
    late = as_of(run_cli, tmp_path, "S4", "2026-12-20")
    assert late.code == 1 and "after today (2026-12-14)" in late.err
    assert as_of(run_cli, tmp_path, "S4", "2026-02-30").code == 2
    assert as_of(run_cli, tmp_path, "S44", "2026-12-10").code == 2
    both = as_of(run_cli, tmp_path, "S4", "2026-12-10", "--clear")
    assert both.code == 2 and "--clear takes no DATE" in both.err
    bare = as_of(run_cli, tmp_path, "--clear")
    assert bare.code == 2 and "--clear needs a STAGE" in bare.err


def test_a_closed_stage_keeps_its_date(run_cli, tmp_path):
    init(run_cli, tmp_path)
    path = tmp_path / ".npu" / "state.json"
    state = st.state_from_dict(stored(tmp_path))
    state = st.set_gate(state, "G3", st.GateState("passed", "auto", "2026-12-12T00:00:00Z", None))
    path.write_text(json.dumps(st.state_to_dict(state)), encoding="utf-8")
    result = as_of(run_cli, tmp_path, "S4", "2026-12-10")
    assert result.code == 1 and "S4 is closed: its exit gate G3 has passed" in result.err


def test_begin_records_the_stage_date(run_cli, tmp_path):
    init(run_cli, tmp_path)
    argv = ["begin", "S0", "--command", "/soc:init", "--as-of", "today"]
    result = run_cli(cli_state.main, [*argv, "--project-dir", str(tmp_path)])
    assert result.code == 0, result.err
    assert "S0 as of 2026-12-14" in result.out
    assert stored(tmp_path)["stage_as_of"] == {"S0": "2026-12-14"}
    bad = ["begin", "S0", "--command", "/soc:init", "--as-of", "2026-11-01"]
    refused = run_cli(cli_state.main, [*bad, "--project-dir", str(tmp_path)])
    assert refused.code == 1 and "before the project's as_of" in refused.err


def test_begin_without_as_of_records_nothing(run_cli, tmp_path):
    init(run_cli, tmp_path)
    argv = ["begin", "S0", "--command", "/soc:init", "--project-dir", str(tmp_path)]
    result = run_cli(cli_state.main, argv)
    assert result.code == 0 and "as of" not in result.out
    assert "stage_as_of" not in stored(tmp_path)


def test_show_and_context_mention_stage_dates_only_when_set(run_cli, tmp_path):
    init(run_cli, tmp_path)
    show = run_cli(cli_state.main, ["show", "--project-dir", str(tmp_path)]).out
    context = run_cli(cli_state.main, ["context", "--project-dir", str(tmp_path)]).out
    assert "Stage as-of" not in show and "S0 research as of" not in context
    as_of(run_cli, tmp_path, "S0", "2026-12-10")
    show = run_cli(cli_state.main, ["show", "--project-dir", str(tmp_path)]).out
    context = run_cli(cli_state.main, ["context", "--project-dir", str(tmp_path)]).out
    assert "Stage as-of dates: S0 2026-12-10" in show
    assert "as of 2026-12-01 (S0 research as of 2026-12-10)" in context
