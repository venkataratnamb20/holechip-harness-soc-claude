"""In-process tests for ``npu-lint`` (hooks 7, 8, 10 and 12; Phase 2 contract §7, §11)."""

from __future__ import annotations

import json
import sys

import pytest

from npu_harness import cli_lint, lint

INTENT = "docs/architecture-and-plan/micro-architecture/power-intent.md"
DOMAINS = "\n".join(
    [
        "# Power intent",
        "",
        "| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention |"
        " Blocks | Req |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        "| PD_AON | VDD | 1.8 | D0 | No | — | — | BLK-ctrl | REQ-PWR-001 |",
    ]
)
BAD_REPORT = "Files written.\nDecode reaches 12.5 tokens/s.\nPrefill takes 310 ms [A2].\n"


@pytest.fixture(autouse=True)
def no_external_tools(monkeypatch):
    """Lint with no external program or module, whatever the host has installed."""
    fake = lint.Tools(lambda *a: None, lambda name: None, lambda name: False, sys.executable, {})
    monkeypatch.setattr(cli_lint, "make_tools", lambda io: fake)


def make(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# ---------------------------------------------------------------- plain CLI


def test_lint_named_files_reports_problems(run_cli, good_project):
    make(good_project, INTENT, DOMAINS)
    make(good_project, "constraints/upf/top.upf", "create_power_domain PD_X\n")
    make(good_project, "rtl/regs/a.rdl", "addrmap a { };\n")
    result = run_cli(
        cli_lint.main,
        ["constraints/upf/top.upf", "rtl/regs/a.rdl", "--project-dir", str(good_project)],
    )
    assert result.code == 1
    assert "constraints/upf/top.upf: [upf] power domain PD_AON of" in result.out
    assert result.out.splitlines()[-1] == "2 files checked, 2 problems."


def test_lint_json_and_clean_files(run_cli, good_project):
    make(good_project, "rtl/regs/a.rdl", "addrmap a { };\n")
    result = run_cli(
        cli_lint.main, ["rtl/regs/a.rdl", "--json", "--project-dir", str(good_project)]
    )
    assert result.code == 0
    assert result.json() == {
        "ok": True,
        "files": ["rtl/regs/a.rdl"],
        "skipped": [],
        "problems": [],
    }


def test_lint_without_paths_scans_the_project(run_cli, good_project):
    make(good_project, "perf/kpis.toml", "x = 1\n")
    make(good_project, "model/npu_golden/a.py", "x = 1\n")
    result = run_cli(cli_lint.main, ["--json", "--project-dir", str(good_project)])
    data = result.json()
    assert result.code == 1
    assert data["files"] == ["perf/kpis.toml"]
    assert data["problems"][0]["tool"] == "perf"


def test_lint_resolves_paths_from_the_cwd_and_skips_outside_files(run_cli, good_project, tmp_path):
    make(good_project, "rtl/regs/a.rdl", "addrmap a { };\n")
    outside = make(tmp_path, "elsewhere/b.rdl", "nothing")
    result = run_cli(
        cli_lint.main,
        ["a.rdl", str(outside), "--project-dir", str(good_project)],
        cwd=str(good_project / "rtl" / "regs"),
    )
    assert result.code == 0
    assert result.out.splitlines()[-1] == "1 file checked, 0 problems."
    assert f"skipped {outside} (outside the project)" in result.err


def test_lint_reads_a_relative_path_from_the_project_root(run_cli, good_project):
    make(good_project, "rtl/regs/a.rdl", "regfile a { };\n")
    result = run_cli(cli_lint.main, ["rtl/regs/a.rdl", "--project-dir", str(good_project)])
    assert result.code == 1 and "1 problem." in result.out


def test_tools_text_and_json(run_cli, monkeypatch):
    monkeypatch.setattr(
        cli_lint.shutil, "which", lambda name: "/bin/ruff" if name == "ruff" else None
    )
    monkeypatch.setattr(cli_lint.lint, "has_module", lambda name: name == "pytest")
    text = run_cli(cli_lint.main, ["--tools"])
    assert text.code == 0
    lines = text.out.splitlines()
    assert lines[0] == "Stage 2 tools (optional):"
    assert lines[1] == "✓ ruff (/bin/ruff): hook 8: lint the golden model"
    data = run_cli(cli_lint.main, ["--tools", "--json"]).json()
    assert [t["name"] for t in data["tools"]][:2] == ["ruff", "pytest"]
    assert data["tools"][1]["found"] is True


def test_usage_error(run_cli):
    assert run_cli(cli_lint.main, ["--bogus"]).code == 2


def test_make_tools_uses_the_process_tools(run_cli, monkeypatch):
    monkeypatch.undo()
    tools = cli_lint.make_tools(type("IoLike", (), {"env": {"A": "1"}})())
    assert tools.run is lint.run_command and tools.env == {"A": "1"}


# ---------------------------------------------------------------- --hook (hooks 7, 8, 10)


def write_payload(root, rel, event="PostToolUse", **extra):
    payload = {
        "hook_event_name": event,
        "cwd": str(root),
        "tool_name": "Write",
        "tool_input": {"file_path": str(root / rel)},
    }
    payload.update(extra)
    return json.dumps(payload)


def test_hook_blocks_a_bad_file_for_claude(run_cli, good_project):
    make(good_project, "rtl/regs/a.rdl", "addrmap a { reg { };\n")
    result = run_cli(cli_lint.main, ["--hook"], stdin=write_payload(good_project, "rtl/regs/a.rdl"))
    assert result.code == 0
    out = result.json()
    assert out["decision"] == "block"
    assert out["reason"].startswith(
        "npu-lint: 1 problem in rtl/regs/a.rdl:\n- rtl/regs/a.rdl: [rdl]"
    )


def test_hook_gives_cursor_context(run_cli, good_project):
    make(good_project, "rtl/regs/a.rdl", "regfile a { };\n")
    payload = {
        "hook_event_name": "postToolUse",
        "cwd": str(good_project),
        "tool_name": "Write",
        "tool_input": {"file_path": str(good_project / "rtl/regs/a.rdl")},
    }
    out = run_cli(cli_lint.main, ["--hook"], stdin=json.dumps(payload)).json()
    assert set(out) == {"additional_context"}
    assert "no addrmap" in out["additional_context"]


def test_hook_shortens_long_reports(run_cli, good_project):
    text = "\n".join(f"create_power_domain PD_{n}\ncreate_power_domain PD_{n}" for n in range(12))
    make(good_project, "constraints/upf/top.upf", text + "\n")
    out = run_cli(
        cli_lint.main, ["--hook"], stdin=write_payload(good_project, "constraints/upf/top.upf")
    ).json()
    reason = out["reason"].splitlines()
    assert reason[0] == "npu-lint: 12 problems in constraints/upf/top.upf:"
    assert reason[-1] == "- ... 2 more"


def test_hook_indents_multi_line_messages(run_cli, good_project, monkeypatch):
    make(good_project, "rtl/top.sv", "module top; endmodule\n")
    fake = lint.Tools(
        lambda argv, cwd, env, timeout: lint.Done(1, "%Error: a\n%Error: b"),
        lambda name: "/bin/verilator" if name == "verilator" else None,
        lambda name: False,
        sys.executable,
        {},
    )
    monkeypatch.setattr(cli_lint, "make_tools", lambda io: fake)
    out = run_cli(cli_lint.main, ["--hook"], stdin=write_payload(good_project, "rtl/top.sv")).json()
    assert "- rtl/top.sv: [verilator] exit 1:\n  %Error: a\n  %Error: b" in out["reason"]


@pytest.mark.parametrize("rel", ["docs/notes.md", "rtl/regs/ok.rdl"])
def test_hook_is_silent_for_clean_or_other_files(run_cli, good_project, rel):
    make(good_project, rel, "addrmap ok { };\n")
    result = run_cli(cli_lint.main, ["--hook"], stdin=write_payload(good_project, rel))
    assert (result.code, result.out) == (0, "")


def test_hook_is_silent_outside_an_npu_project(run_cli, tmp_path):
    make(tmp_path, "a.rdl", "regfile a {")
    result = run_cli(cli_lint.main, ["--hook"], stdin=write_payload(tmp_path, "a.rdl"))
    assert (result.code, result.out) == (0, "")


@pytest.mark.parametrize("garbage", ["", "{not json", "[1]"])
def test_hook_survives_malformed_input(run_cli, garbage):
    result = run_cli(cli_lint.main, ["--hook"], stdin=garbage)
    assert (result.code, result.out) == (0, "")
    assert "npu-lint --hook:" in result.err


def test_hook_never_crashes(run_cli, good_project, monkeypatch):
    def boom(payload):
        raise RuntimeError("bad")

    monkeypatch.setattr(cli_lint.lint, "hook_paths", boom)
    result = run_cli(cli_lint.main, ["--hook"], stdin=write_payload(good_project, "a.rdl"))
    assert (result.code, result.out) == (0, "")
    assert "RuntimeError: bad" in result.err


# ---------------------------------------------------------------- --evidence-hook (hook 12)


def stop_payload(root, **fields):
    payload = {
        "hook_event_name": "SubagentStop",
        "cwd": str(root),
        "stop_hook_active": False,
        "agent_id": "a1",
        "agent_type": "npu:performance-modeler",
        "last_assistant_message": BAD_REPORT,
    }
    payload.update(fields)
    return json.dumps(payload)


def test_evidence_hook_blocks_a_report_with_untagged_numbers(run_cli, good_project):
    result = run_cli(cli_lint.main, ["--evidence-hook"], stdin=stop_payload(good_project))
    assert result.code == 0
    out = result.json()
    assert out["decision"] == "block"
    reason = out["reason"].splitlines()
    assert reason[0] == (
        "npu-lint: the npu:performance-modeler report states numbers without evidence on 1 line:"
    )
    assert reason[1] == "- line 2: Decode reaches 12.5 tokens/s."
    assert "RUN-" in reason[-1] and "[S#]" in reason[-1]


def test_evidence_hook_lists_at_most_ten_lines(run_cli, good_project):
    report = "\n".join(f"Value {n} is {n + 1} units." for n in range(13))
    out = run_cli(
        cli_lint.main,
        ["--evidence-hook"],
        stdin=stop_payload(good_project, last_assistant_message=report),
    ).json()
    lines = out["reason"].splitlines()
    assert "on 13 lines:" in lines[0]
    assert "- ... 3 more" in lines


@pytest.mark.parametrize(
    "fields",
    [
        {"stop_hook_active": True},
        {"agent_type": "Explore"},
        {"agent_type": None},
        {"last_assistant_message": "All numbers sourced: 12 tokens/s [S1]."},
        {"last_assistant_message": "  ", "agent_transcript_path": None},
    ],
)
def test_evidence_hook_is_silent(run_cli, good_project, fields):
    result = run_cli(cli_lint.main, ["--evidence-hook"], stdin=stop_payload(good_project, **fields))
    assert (result.code, result.out) == (0, "")


def test_evidence_hook_is_silent_outside_an_npu_project(run_cli, tmp_path):
    result = run_cli(cli_lint.main, ["--evidence-hook"], stdin=stop_payload(tmp_path))
    assert (result.code, result.out) == (0, "")


def test_evidence_hook_reads_the_transcript_when_the_message_is_missing(
    run_cli, good_project, tmp_path
):
    transcript = tmp_path / "agent.jsonl"
    entry = {
        "type": "assistant",
        "message": {"role": "assistant", "content": [{"type": "text", "text": BAD_REPORT}]},
    }
    transcript.write_text(json.dumps(entry) + "\n", encoding="utf-8")
    payload = json.loads(stop_payload(good_project, agent_transcript_path=str(transcript)))
    del payload["last_assistant_message"]
    out = run_cli(cli_lint.main, ["--evidence-hook"], stdin=json.dumps(payload)).json()
    assert out["decision"] == "block"


def test_evidence_hook_with_an_unreadable_transcript_is_silent(run_cli, good_project, tmp_path):
    bad = tmp_path / "bad.jsonl"
    bad.write_bytes(b"\xff\xfe")
    for path in (str(bad), str(tmp_path / "missing.jsonl")):
        payload = json.loads(stop_payload(good_project, agent_transcript_path=path))
        del payload["last_assistant_message"]
        result = run_cli(cli_lint.main, ["--evidence-hook"], stdin=json.dumps(payload))
        assert (result.code, result.out) == (0, "")


def test_evidence_hook_survives_malformed_input_and_errors(run_cli, good_project, monkeypatch):
    garbage = run_cli(cli_lint.main, ["--evidence-hook"], stdin="{")
    assert (garbage.code, garbage.out) == (0, "")
    assert "npu-lint --evidence-hook:" in garbage.err

    def boom(text):
        raise ValueError("odd")

    monkeypatch.setattr(cli_lint.lint, "unevidenced_lines", boom)
    result = run_cli(cli_lint.main, ["--evidence-hook"], stdin=stop_payload(good_project))
    assert (result.code, result.out) == (0, "")
    assert "ValueError: odd" in result.err
