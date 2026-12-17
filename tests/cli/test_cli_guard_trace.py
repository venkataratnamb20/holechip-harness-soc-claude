"""In-process tests for ``npu-guard`` and ``npu-trace`` (cli_guard, cli_trace)."""

from __future__ import annotations

import json
import os
import shutil

import pytest

from npu_harness import cli_common, cli_guard, cli_state, cli_trace


def write_tool(root, rel, tool="Write"):
    return json.dumps(
        {
            "hook_event_name": "PreToolUse",
            "cwd": str(root),
            "tool_name": tool,
            "tool_input": {"file_path": str(root / rel), "content": "x"},
        }
    )


# ---------------------------------------------------------------- guard


def test_guard_hook_denies_frozen_path(run_cli, good_project):
    result = run_cli(
        cli_guard.main, ["--hook"], stdin=write_tool(good_project, "docs/requirements/srs.md")
    )
    assert result.code == 0
    out = result.json()["hookSpecificOutput"]
    assert out["hookEventName"] == "PreToolUse"
    assert out["permissionDecision"] == "deny"
    assert "docs/requirements/**" in out["permissionDecisionReason"]


def test_guard_hook_allows_unfrozen_outside_and_eco(run_cli, good_project, tmp_path):
    allowed = run_cli(cli_guard.main, ["--hook"], stdin=write_tool(good_project, "rtl/top.sv"))
    assert allowed.out == ""
    payload = json.loads(write_tool(good_project, "x"))
    payload["tool_input"]["file_path"] = str(tmp_path / "elsewhere.md")
    outside = run_cli(cli_guard.main, ["--hook"], stdin=json.dumps(payload))
    assert outside.out == ""
    run_cli(
        cli_state.main,
        [
            "eco",
            "open",
            "--path",
            "docs/requirements/srs.md",
            "--reason",
            "r",
            "--project-dir",
            str(good_project),
        ],
    )
    eco = run_cli(
        cli_guard.main, ["--hook"], stdin=write_tool(good_project, "docs/requirements/srs.md")
    )
    assert eco.out == ""


def test_guard_hook_silent_cases(run_cli, tmp_path):
    no_state = run_cli(cli_guard.main, ["--hook"], stdin=write_tool(tmp_path, "docs/a.md"))
    assert (no_state.code, no_state.out) == (0, "")
    malformed = run_cli(cli_guard.main, ["--hook"], stdin="{{{", cwd=str(tmp_path))
    assert (malformed.code, malformed.out) == (0, "")
    assert "malformed" in malformed.err
    no_path = json.dumps({"hook_event_name": "PreToolUse", "cwd": str(tmp_path), "tool_input": {}})
    assert run_cli(cli_guard.main, ["--hook"], stdin=no_path).out == ""


def test_guard_hook_with_corrupt_state(run_cli, tmp_path):
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text("[1, 2]")
    result = run_cli(cli_guard.main, ["--hook"], stdin=write_tool(tmp_path, "docs/a.md"))
    assert (result.code, result.out) == (0, "")
    (tmp_path / ".npu" / "state.json").write_text("{bad")
    result = run_cli(cli_guard.main, ["--hook"], stdin=write_tool(tmp_path, "docs/a.md"))
    assert result.code == 0 and "cannot read state" in result.err


def test_guard_hook_never_crashes(run_cli, good_project, monkeypatch):
    def boom(*_args):
        raise RuntimeError("bad glob engine")

    monkeypatch.setattr(cli_guard.guard, "decide", boom)
    result = run_cli(cli_guard.main, ["--hook"], stdin=write_tool(good_project, "docs/x.md"))
    assert result.code == 0 and "bad glob engine" in result.err


def test_guard_manual_mode(run_cli, good_project, tmp_path):
    denied = run_cli(cli_guard.main, ["docs/business/mrd.md", "--project-dir", str(good_project)])
    assert denied.code == 1 and denied.out.startswith("denied:")
    allowed = run_cli(cli_guard.main, ["rtl/a.sv", "--project-dir", str(good_project)])
    assert (allowed.code, allowed.out.strip()) == (0, "allowed: rtl/a.sv")
    no_project = run_cli(cli_guard.main, ["/abs/x", "--project-dir", str(tmp_path)])
    assert (no_project.code, no_project.out.strip()) == (0, "allowed: /abs/x")
    assert run_cli(cli_guard.main, ["--project-dir", str(tmp_path)]).code == 2
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text("{bad")
    assert run_cli(cli_guard.main, ["a.md", "--project-dir", str(tmp_path)]).code == 1
    assert run_cli(cli_guard.main, ["--bogus"]).code == 2


def test_relative_path_resolves_symlinks(tmp_path):
    real = tmp_path / "real"
    (real / "docs").mkdir(parents=True)
    link = tmp_path / "link"
    os.symlink(real, link)
    assert cli_common.relative_path(str(link / "docs" / "a.md"), real) == "docs/a.md"
    assert cli_common.relative_path("docs/a.md", link) == "docs/a.md"
    assert cli_common.relative_path("", real) is None


# ---------------------------------------------------------------- trace validate


def test_validate_all_good(run_cli, good_project):
    result = run_cli(cli_trace.main, ["validate", "--project-dir", str(good_project)])
    assert result.code == 0, result.out
    assert result.out.strip().endswith("0 errors, 0 warnings.")
    assert "0 errors" in result.out


def test_validate_bad_and_json(run_cli, bad_project):
    result = run_cli(cli_trace.main, ["validate", "--project-dir", str(bad_project)])
    assert result.code == 1
    assert "error: [" in result.out
    data = run_cli(cli_trace.main, ["validate", "--json", "--project-dir", str(bad_project)]).json()
    assert data["ok"] is False
    assert {"path", "line", "rule", "message", "severity"} <= set(data["issues"][0])


def test_validate_explicit_paths(run_cli, good_project, tmp_path):
    srs = good_project / "docs" / "requirements" / "srs.md"
    ok = run_cli(cli_trace.main, ["validate", str(srs), "--project-dir", str(good_project)])
    assert ok.code == 0 and "1 files checked" in ok.out
    missing = run_cli(
        cli_trace.main, ["validate", "docs/nope.md", "--project-dir", str(good_project)]
    )
    assert missing.code == 1 and "[unreadable]" in missing.out
    outside = tmp_path / "x.md"
    outside.write_text(
        "| ID | Need | Segment | Priority | Evidence |\n| - | - | - | - | - |\n"
        "| MR-1 | a | b | Must | [S1] |\n"
    )
    result = run_cli(cli_trace.main, ["validate", str(outside), "--project-dir", str(good_project)])
    assert result.code == 1 and "[bad-id]" in result.out


def post(root, rel):
    return json.dumps(
        {
            "hook_event_name": "PostToolUse",
            "cwd": str(root),
            "tool_name": "Edit",
            "tool_input": {"file_path": str(root / rel)},
        }
    )


def test_validate_hook_blocks_on_errors(run_cli, bad_project):
    result = run_cli(
        cli_trace.main, ["validate", "--hook"], stdin=post(bad_project, "docs/requirements/srs.md")
    )
    assert result.code == 0
    data = result.json()
    assert data["decision"] == "block"
    assert data["reason"].startswith("npu-trace:")
    assert "more" in data["reason"]


def test_validate_hook_silent_cases(run_cli, good_project, tmp_path):
    clean = run_cli(
        cli_trace.main, ["validate", "--hook"], stdin=post(good_project, "docs/requirements/srs.md")
    )
    assert clean.out == ""
    other_dir = run_cli(
        cli_trace.main, ["validate", "--hook"], stdin=post(good_project, "rtl/a.sv")
    )
    assert other_dir.out == ""
    no_state = run_cli(
        cli_trace.main, ["validate", "--hook"], stdin=post(tmp_path, "docs/business/mrd.md")
    )
    assert no_state.out == ""
    bad = run_cli(cli_trace.main, ["validate", "--hook"], stdin="", cwd=str(tmp_path))
    assert bad.code == 0 and "empty hook input" in bad.err
    payload = json.loads(post(good_project, "x"))
    payload["tool_input"]["file_path"] = str(tmp_path / "docs" / "business" / "mrd.md")
    assert run_cli(cli_trace.main, ["validate", "--hook"], stdin=json.dumps(payload)).out == ""
    no_path = json.dumps({"hook_event_name": "PostToolUse", "cwd": str(good_project)})
    assert run_cli(cli_trace.main, ["validate", "--hook"], stdin=no_path).out == ""


def test_validate_hook_few_errors_have_no_more_line(run_cli, good_project):
    mrd = good_project / "docs" / "business" / "mrd.md"
    mrd.write_text(
        mrd.read_text().replace("| Must | WL-01, IDEA-01 |", "| Urgent | WL-01, IDEA-01 |")
    )
    data = run_cli(
        cli_trace.main, ["validate", "--hook"], stdin=post(good_project, "docs/business/mrd.md")
    ).json()
    assert "Urgent" in data["reason"]
    assert "more" not in data["reason"]


def test_validate_hook_never_crashes(run_cli, good_project, monkeypatch):
    def boom(*_args):
        raise ValueError("parser exploded")

    monkeypatch.setattr(cli_trace.validators, "validate_document", boom)
    result = run_cli(
        cli_trace.main, ["validate", "--hook"], stdin=post(good_project, "docs/business/mrd.md")
    )
    assert result.code == 0 and "parser exploded" in result.err


# ---------------------------------------------------------------- trace matrix


def test_matrix_print_write_and_json(run_cli, good_project):
    target = good_project / "docs" / "requirements" / "traceability.md"
    before = target.read_text()
    printed = run_cli(cli_trace.main, ["matrix", "--project-dir", str(good_project)])
    assert printed.code == 0
    assert printed.out.startswith("# Traceability matrix")
    assert target.read_text() == before
    target.unlink()
    written = run_cli(
        cli_trace.main, ["matrix", "--write", "--json", "--project-dir", str(good_project)]
    )
    assert written.code == 0
    assert written.json()["ok"] is True
    assert target.read_text() == before


def test_matrix_fails_on_dangling(run_cli, bad_project):
    result = run_cli(cli_trace.main, ["matrix", "--project-dir", str(bad_project)])
    assert result.code == 1
    assert "Dangling references:" in result.out


def test_trace_usage_error(run_cli):
    assert run_cli(cli_trace.main, ["nope"]).code == 2


# ---------------------------------------------------------------- fix round: guard integrity


def bash(root, command, cwd=None):
    return json.dumps(
        {
            "hook_event_name": "PreToolUse",
            "cwd": str(cwd or root),
            "tool_name": "Bash",
            "tool_input": {"command": command, "description": "x"},
        }
    )


def decision(result):
    return result.json()["hookSpecificOutput"]["permissionDecision"] if result.out else None


@pytest.mark.parametrize("rel", [".npu/state.json", ".npu/gates/G1.json", "config/gates.toml"])
def test_guard_denies_writes_to_project_state(run_cli, good_project, rel):
    result = run_cli(cli_guard.main, ["--hook"], stdin=write_tool(good_project, rel))
    assert decision(result) == "deny"
    assert "ask the user" in result.json()["hookSpecificOutput"]["permissionDecisionReason"]


def test_guard_protects_state_even_when_state_is_corrupt(run_cli, tmp_path):
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text("{bad")
    result = run_cli(cli_guard.main, ["--hook"], stdin=write_tool(tmp_path, ".npu/state.json"))
    assert decision(result) == "deny"


def test_guard_checks_the_in_project_name_of_symlinked_folders(run_cli, good_project, tmp_path):
    outside = tmp_path / "outside"
    shutil.move(good_project / "docs" / "business", outside)
    (good_project / "docs" / "business").symlink_to(outside)
    result = run_cli(
        cli_guard.main, ["--hook"], stdin=write_tool(good_project, "docs/business/mrd.md")
    )
    assert decision(result) == "deny"


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("sed -i 's/a/b/' docs/requirements/srs.md", "deny"),
        ("echo x >> docs/business/mrd.md", "deny"),
        ("rm -rf docs", "deny"),
        ("echo '{}' > .npu/state.json", "deny"),
        ("cp /tmp/gates.toml config/gates.toml", "deny"),
        ("cat docs/requirements/srs.md && npu-gate check G2", None),
        ("echo note > /tmp/scratch.md", None),
        ("npu-gate record G2 --decision pass --reviewer me", "ask"),
        ("npu-state eco open --paths docs/requirements/srs.md --reason fix", "ask"),
        ("npu-gate record G2 --decision pass --reviewer me; rm docs/requirements/srs.md", "deny"),
    ],
)
def test_guard_inspects_bash_commands(run_cli, good_project, command, expected):
    result = run_cli(cli_guard.main, ["--hook"], stdin=bash(good_project, command))
    assert decision(result) == expected


def test_guard_bash_relative_paths_use_the_shell_cwd(run_cli, good_project):
    sub = good_project / "docs" / "requirements"
    result = run_cli(cli_guard.main, ["--hook"], stdin=bash(good_project, "sed -i x srs.md", sub))
    assert decision(result) == "deny"


def test_guard_bash_respects_open_ecos_and_bad_payloads(run_cli, good_project):
    run_cli(
        cli_state.main,
        [
            "eco",
            "open",
            "--paths",
            "docs/requirements/srs.md",
            "--reason",
            "fix",
            "--project-dir",
            str(good_project),
        ],
    )
    allowed = run_cli(
        cli_guard.main, ["--hook"], stdin=bash(good_project, "sed -i x docs/requirements/srs.md")
    )
    assert decision(allowed) is None
    payload = json.loads(bash(good_project, "x"))
    payload["tool_input"]["command"] = 42
    payload["cwd"] = 7
    assert run_cli(cli_guard.main, ["--hook"], stdin=json.dumps(payload)).out == ""


# ---------------------------------------------------------------- fix round: trace robustness


def test_matrix_reports_unreadable_documents(run_cli, good_project):
    (good_project / "docs" / "business" / "mrd.md").write_bytes(b"\xff\xfe")
    result = run_cli(cli_trace.main, ["matrix", "--project-dir", str(good_project)])
    assert result.code == 1
    assert "docs/business/mrd.md is unreadable" in result.err


def test_validate_prints_warnings_without_failing(run_cli, good_project):
    srs = good_project / "docs" / "requirements" / "srs.md"
    srs.write_text(srs.read_text().replace("[Prod] Decode rate", "Decode rate"))
    scorecard = good_project / "docs" / "competition" / "scorecard.md"
    scorecard.write_text(scorecard.read_text().replace("COMP-nxp-ara240 |", "COMP-ghost |", 1))
    result = run_cli(cli_trace.main, ["validate", "--project-dir", str(good_project)])
    assert result.code == 0, result.out
    assert "warning: [title-scope]" in result.out
    assert "warning: [scorecard-unknown-comp]" in result.out
    assert "warning: [dangling-reference] COMP-ghost is cited" in result.out
    assert "0 errors, 3 warnings" in result.out


def test_validate_scorecard_alone_reads_the_competitor_list(run_cli, good_project):
    scorecard = good_project / "docs" / "competition" / "scorecard.md"
    scorecard.write_text(scorecard.read_text().replace("COMP-nxp-ara240 |", "COMP-ghost |", 1))
    result = run_cli(
        cli_trace.main, ["validate", str(scorecard), "--project-dir", str(good_project)]
    )
    assert "[scorecard-unknown-comp]" in result.out
    (good_project / "docs" / "competition" / "competitors.md").write_bytes(b"\xff")
    quiet = run_cli(
        cli_trace.main, ["validate", str(scorecard), "--project-dir", str(good_project)]
    )
    assert "[scorecard-unknown-comp]" not in quiet.out


def test_matrix_with_some_documents_missing(run_cli, good_project):
    (good_project / "docs" / "requirements" / "target-spec-sheet.md").unlink()
    result = run_cli(cli_trace.main, ["matrix", "--json", "--project-dir", str(good_project)])
    assert result.json()["counts"]["SPEC"] == 0


# ---------------------------------------------------------------- round 2: guard hardening


def test_guard_denies_notebook_edits_of_frozen_paths(run_cli, good_project):
    payload = {
        "hook_event_name": "PreToolUse",
        "cwd": str(good_project),
        "tool_name": "NotebookEdit",
        "tool_input": {"notebook_path": str(good_project / "docs" / "requirements" / "n.ipynb")},
    }
    result = run_cli(cli_guard.main, ["--hook"], stdin=json.dumps(payload))
    assert decision(result) == "deny"


def test_guard_explains_opaque_and_root_denials(run_cli, good_project):
    program = bash(good_project, "python3 -c \"print(open('docs/requirements/srs.md').read())\"")
    reason = run_cli(cli_guard.main, ["--hook"], stdin=program).json()["hookSpecificOutput"]
    assert reason["permissionDecision"] == "deny"
    assert "a python3 program" in reason["permissionDecisionReason"]
    assert "Read tool" in reason["permissionDecisionReason"]
    root = run_cli(cli_guard.main, ["--hook"], stdin=bash(good_project, "rm -rf ."))
    assert "project root" in root.json()["hookSpecificOutput"]["permissionDecisionReason"]


def test_guard_asks_about_huge_commands_that_name_guarded_paths(run_cli, good_project):
    filler = "x" * (cli_guard.MAX_ANALYSED + 1)
    huge = run_cli(
        cli_guard.main, ["--hook"], stdin=bash(good_project, f"echo {filler} > .NPU/state.json")
    )
    assert decision(huge) == "ask"
    assert "too long" in huge.json()["hookSpecificOutput"]["permissionDecisionReason"]
    tool = run_cli(cli_guard.main, ["--hook"], stdin=bash(good_project, f"npu-gate {filler}"))
    assert decision(tool) == "ask"
    plain = run_cli(cli_guard.main, ["--hook"], stdin=bash(good_project, f"echo {filler}"))
    assert decision(plain) is None


def test_guard_bash_targets_with_tilde_nul_and_unknown_cwd(run_cli, good_project, monkeypatch):
    monkeypatch.setenv("HOME", str(good_project))
    tilde = run_cli(
        cli_guard.main, ["--hook"], stdin=bash(good_project, "rm ~/docs/business/mrd.md")
    )
    assert decision(tilde) == "deny"
    nul = run_cli(cli_guard.main, ["--hook"], stdin=bash(good_project, "rm 'a\x00b'"))
    assert decision(nul) is None
    outside = run_cli(
        cli_guard.main,
        ["--hook"],
        stdin=bash(good_project, "cd /tmp && python3 -c \"open('docs/requirements/x','w')\""),
    )
    assert decision(outside) is None
    many = " ".join(f"/tmp/f{i}" for i in range(cli_guard.MAX_WORDS + 5))
    capped = run_cli(
        cli_guard.main,
        ["--hook"],
        stdin=bash(good_project, f"python3 -c 'x' {many} {good_project}/docs/requirements/s"),
    )
    assert decision(capped) == "deny"


def test_guard_bash_with_cwd_inside_a_frozen_folder(run_cli, good_project):
    sub = good_project / "docs" / "requirements"
    program = bash(good_project, "python3 -c \"open('notes','w')\"", sub)
    assert decision(run_cli(cli_guard.main, ["--hook"], stdin=program)) == "deny"
    relative = bash(
        good_project, "python3 -c \"open('requirements/x','w')\"", good_project / "docs"
    )
    assert decision(run_cli(cli_guard.main, ["--hook"], stdin=relative)) == "deny"


def test_guard_bash_inside_a_frozen_folder_with_an_eco(run_cli, good_project):
    eco = ["eco", "open", "--paths", "docs/requirements/**", "--reason", "rework"]
    assert run_cli(cli_state.main, [*eco, "--project-dir", str(good_project)]).code == 0
    sub = good_project / "docs" / "requirements"
    program = bash(good_project, "python3 -c \"open('notes','w')\"", sub)
    assert decision(run_cli(cli_guard.main, ["--hook"], stdin=program)) is None


def test_glob_expansion_skips_files_used_as_folders(tmp_path):
    (tmp_path / "plain.md").write_text("x")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a.md").write_text("x")
    matches, left = cli_guard._expand_glob(f"{tmp_path}/*/*.md", 100)
    assert matches == (str(tmp_path / "sub" / "a.md"),)
    assert left == 100 - 2 - 1


# ---------------------------------------------------------------- update 1: layout 2


def test_validate_reads_the_layout2_documents(run_cli, good_project_v2, bad_project_v2):
    clean = run_cli(cli_trace.main, ["validate", "--project-dir", str(good_project_v2)])
    assert clean.code == 0
    assert clean.out.strip() == "17 files checked, 0 errors, 0 warnings."
    bad = run_cli(cli_trace.main, ["validate", "--json", "--project-dir", str(bad_project_v2)])
    rules = {issue["rule"] for issue in bad.json()["issues"]}
    assert "versioning" in rules


def test_validate_hook_scope_follows_the_layout(run_cli, bad_project_v2):
    srs = "docs/product-research/requirements/srs.md"
    blocked = run_cli(cli_trace.main, ["validate", "--hook"], stdin=post(bad_project_v2, srs))
    assert blocked.json()["decision"] == "block"
    (bad_project_v2 / "docs" / "business").mkdir(parents=True)
    old = bad_project_v2 / "docs" / "business" / "mrd.md"
    old.write_text(
        "| ID | Need | Segment | Priority | Evidence |\n| --- | --- | --- | --- | --- |\n"
    )
    ignored = run_cli(
        cli_trace.main, ["validate", "--hook"], stdin=post(bad_project_v2, "docs/business/mrd.md")
    )
    assert ignored.out == ""


def test_matrix_writes_the_layout2_traceability(run_cli, good_project_v2):
    target = good_project_v2 / "docs" / "product-research" / "requirements" / "traceability.md"
    before = target.read_text()
    target.unlink()
    written = run_cli(cli_trace.main, ["matrix", "--write", "--project-dir", str(good_project_v2)])
    assert written.code == 0
    assert "wrote docs/product-research/requirements/traceability.md" in written.err
    assert target.read_text() == before


def test_validate_layout2_scorecard_alone_reads_the_competitors(run_cli, good_project_v2):
    scorecard = good_project_v2 / "docs" / "product-research" / "competition" / "scorecard.md"
    scorecard.write_text(scorecard.read_text().replace("COMP-hailo-10h", "COMP-ghost"))
    result = run_cli(
        cli_trace.main,
        ["validate", str(scorecard), "--project-dir", str(good_project_v2)],
    )
    assert "scorecard-unknown-comp" in result.out
    assert "docs/product-research/competition/competitors.md" in result.out


# ---------------------------------------------------------------- dangling references in prose (R1)

SHEET = "docs/product-research/requirements/target-spec-sheet.md"


def test_validate_warns_about_ids_cited_in_prose_that_do_not_exist(run_cli, good_project_v2):
    sheet = good_project_v2 / SHEET
    sheet.write_text(sheet.read_text() + "\nThe pilot row SPEC-517 follows ADR-0042.\n")
    result = run_cli(cli_trace.main, ["validate", "--json", "--project-dir", str(good_project_v2)])
    assert result.code == 0
    found = [i for i in result.json()["issues"] if i["rule"] == "dangling-reference"]
    assert [(i["path"], i["severity"]) for i in found] == [(SHEET, "warning")] * 2
    assert found[0]["message"] == f"SPEC-517 is cited, but {SHEET} does not define it"
    assert found[1]["message"] == "ADR-0042 is cited, but no docs/decisions/ADR-0042-*.md exists"
    (good_project_v2 / "docs" / "decisions").mkdir()
    (good_project_v2 / "docs" / "decisions" / "ADR-0042-pilot.md").write_text("# ADR-0042\n")
    one = run_cli(cli_trace.main, ["validate", SHEET, "--project-dir", str(good_project_v2)])
    assert f"{SHEET}:" in one.out and "[dangling-reference] SPEC-517" in one.out
    assert "ADR-0042" not in one.out


def test_matrix_lists_ids_cited_in_prose_that_do_not_exist(run_cli, good_project_v2):
    sheet = good_project_v2 / SHEET
    lines = sheet.read_text().splitlines()
    sheet.write_text("\n".join([*lines, "", "See SPEC-517."]) + "\n")
    text = run_cli(cli_trace.main, ["matrix", "--project-dir", str(good_project_v2)])
    assert text.code == 0
    assert (
        f"warning: dangling reference in prose: {SHEET}:{len(lines) + 2} cites SPEC-517, "
        f"which {SHEET} does not define"
    ) in text.err
    data = run_cli(cli_trace.main, ["matrix", "--json", "--project-dir", str(good_project_v2)])
    assert data.json()["cited_dangling"] == [
        {"path": SHEET, "line": len(lines) + 2, "ref": "SPEC-517", "defined_in": SHEET}
    ]
    assert data.json()["ok"] is True


def test_matrix_on_a_clean_project_lists_no_prose_references(run_cli, good_project_v2):
    data = run_cli(cli_trace.main, ["matrix", "--json", "--project-dir", str(good_project_v2)])
    assert data.json()["cited_dangling"] == []


def test_matrix_names_missing_decision_records(run_cli, good_project_v2):
    sheet = good_project_v2 / SHEET
    sheet.write_text(sheet.read_text() + "\nSee ADR-0042.\n")
    text = run_cli(cli_trace.main, ["matrix", "--project-dir", str(good_project_v2)])
    assert "cites ADR-0042, but no docs/decisions/ADR-0042-*.md exists" in text.err


def test_unreadable_documents_do_not_break_the_prose_check(run_cli, good_project_v2):
    mrd = good_project_v2 / "docs" / "product-research" / "concept" / "mrd.md"
    mrd.write_bytes(b"\xff\xfe broken")
    srs = "docs/product-research/requirements/srs.md"
    result = run_cli(cli_trace.main, ["validate", srs, "--project-dir", str(good_project_v2)])
    assert result.code == 0, result.out


# ---------------------------------------------------------------- PATH resolution (I2/C9/N6)


def test_validate_resolves_paths_from_the_current_directory_first(run_cli, good_project_v2):
    repo = good_project_v2.parent
    rel = f"{good_project_v2.name}/{SHEET}"
    result = run_cli(
        cli_trace.main,
        ["validate", rel, "--project-dir", str(good_project_v2)],
        cwd=str(repo),
    )
    assert result.code == 0, result.out
    assert result.out.strip().endswith("1 files checked, 0 errors, 0 warnings.")
    project_relative = run_cli(
        cli_trace.main,
        ["validate", SHEET, "--project-dir", str(good_project_v2)],
        cwd=str(repo),
    )
    assert project_relative.code == 0 and "unreadable" not in project_relative.out
    missing = run_cli(
        cli_trace.main,
        ["validate", "nope.md", "--project-dir", str(good_project_v2)],
        cwd=str(repo),
    )
    assert missing.code == 1 and "nope.md:0: error: [unreadable]" in missing.out


# ---------------------------------------------------------------- npu-trace evidence (A11/E9/C3)


def test_evidence_warns_by_default_and_fails_with_strict(run_cli, good_project_v2):
    case = good_project_v2 / "docs" / "program" / "risk-register.md"
    case.write_text(case.read_text() + "\nThe pilot costs 12 k USD.\nISO 26262 applies.\n")
    lines = len(case.read_text().splitlines())
    rel = "docs/program/risk-register.md"
    plain = run_cli(cli_trace.main, ["evidence", "--project-dir", str(good_project_v2)])
    assert plain.code == 0
    assert (
        f"{rel}:{lines - 1}: warning: [evidence] 1 untagged number: The pilot costs 12 k USD."
    ) in plain.out
    assert "ISO 26262" not in plain.out
    # G2 froze docs/product-research/**: its 16 documents are skipped, not linted.
    assert plain.out.splitlines()[-1].startswith("1 files checked, ")
    assert plain.out.splitlines()[-1].endswith(
        "1 without an evidence tag or a trace ID; 16 frozen files skipped."
    )
    strict = run_cli(
        cli_trace.main, ["evidence", rel, "--strict", "--project-dir", str(good_project_v2)]
    )
    assert strict.code == 1
    data = run_cli(
        cli_trace.main,
        ["evidence", rel, "--strict", "--json", "--project-dir", str(good_project_v2)],
    ).json()
    assert data["ok"] is False and data["strict"] is True and data["files"] == [rel]
    assert data["untagged_lines"] == 1 and data["numeric_lines"] >= 1
    assert data["issues"][0] == {
        "path": rel,
        "line": lines - 1,
        "rule": "evidence",
        "message": "1 untagged number: The pilot costs 12 k USD.",
        "severity": "warning",
    }


def test_evidence_on_a_clean_project_passes_strict(run_cli, good_project_v2):
    result = run_cli(
        cli_trace.main, ["evidence", "--strict", "--json", "--project-dir", str(good_project_v2)]
    )
    assert result.code == 0 and result.json()["ok"] is True and result.json()["issues"] == []


def test_evidence_reports_unreadable_files_as_errors(run_cli, good_project_v2):
    result = run_cli(
        cli_trace.main, ["evidence", "missing.md", "--project-dir", str(good_project_v2)]
    )
    assert result.code == 1 and "missing.md:0: error: [unreadable]" in result.out
