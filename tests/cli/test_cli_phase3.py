"""CLI tests of main stage 3: begin S6 to S8, G5, the Stop hook, approval, trace and CI."""

from __future__ import annotations

import json
import shutil

import pytest

from npu_harness import cli_gate, cli_state, cli_trace, runs
from tests import phase3kit

RTL = phase3kit.DESIGN + "rtl-design.md"
STATUS = phase3kit.VERIFICATION + "verification-status.md"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return phase3kit.build(tmp_path_factory.mktemp("phase3cli") / "project")


@pytest.fixture
def kit(built, tmp_path):
    target = tmp_path / "project"
    shutil.copytree(built, target)
    return target


def state(run_cli, root, *args):
    return run_cli(cli_state.main, [*args, "--project-dir", str(root)])


def gate(run_cli, root, *args):
    return run_cli(cli_gate.main, [*args, "--project-dir", str(root)])


def trace(run_cli, root, *args):
    return run_cli(cli_trace.main, [*args, "--project-dir", str(root)])


def break_lint(root):
    """Make the lint run's finding unwaived (the waiver is no longer Approved)."""
    path = root / phase3kit.DESIGN / "waivers.md"
    path.write_text(path.read_text().replace("| G7 | Approved |", "| G7 | Proposed |"))


# ---------------------------------------------------------------- begin


def test_s7_and_s8_start_after_s6_and_run_together(run_cli, kit):
    early = state(run_cli, kit, "begin", "S7", "--command", "/soc:verify")
    assert early.code == 1 and "S7 cannot start before S6 has begun" in early.err
    rtl = state(run_cli, kit, "begin", "S6", "--command", "/soc:rtl")
    assert rtl.code == 0 and rtl.out == "S6 started with /soc:rtl; stage is now S6.\n"
    verify = state(run_cli, kit, "begin", "S7", "--command", "/soc:verify")
    assert verify.code == 0, verify.err
    assert "Design stages begun: S6 since 2026-12-14T10:00:00Z, S7 since" in verify.out
    assert "the Stop hook follows S7" in verify.out
    shown = state(run_cli, kit, "show").out
    assert "Active: /soc:verify (S7, since 2026-12-14T10:00:00Z)" in shown
    assert "Design stages begun: S6 since 2026-12-14T10:00:00Z, S7 since" in shown
    data = json.loads(state(run_cli, kit, "show", "--json").out)
    assert set(data["begun"]) == {"S6", "S7"}
    unbuilt = state(run_cli, kit, "begin", "S9", "--command", "/soc:synth")
    assert unbuilt.code == 1 and "S9 is not built" in unbuilt.err


# ---------------------------------------------------------------- G5 and the context


def test_g5_passes_on_the_kit_and_records(run_cli, kit):
    checked = gate(run_cli, kit, "check", "G5", "--json")
    assert checked.code == 0, checked.out
    data = checked.json()
    assert data["passed"] and data["warnings"] == [] and len(data["checks"]) == 19
    recorded = gate(run_cli, kit, "record", "G5", "--decision", "pass", "--reviewer", "kit")
    assert recorded.code == 0, recorded.err
    assert "Stage: S9." in recorded.out and "Frozen now: rtl/**, pilot/tt/src/**" in recorded.out
    record = json.loads((kit / ".npu" / "gates" / "G5.json").read_text())
    assert "pilot/tt/src/project.v" in record["frozen_hashes"]
    assert "docs/design/waivers.md" not in record["frozen_hashes"]
    assert "docs/design/rtl-design.md" in record["frozen_hashes"]
    context = state(run_cli, kit, "context").out
    assert (
        "Main stage 3 (design) RTL frozen; S7 verification continues to G6; "
        "stage 4 is not built yet." in context
    )
    closed = state(run_cli, kit, "begin", "S6", "--command", "/soc:rtl")
    assert closed.code == 1 and "G5 has passed" in closed.err


def test_s7_continues_after_g5(run_cli, kit):
    assert state(run_cli, kit, "begin", "S6", "--command", "/soc:rtl").code == 0
    assert state(run_cli, kit, "end").code == 0
    phase3kit.record_gate(kit, "G5")
    verify = state(run_cli, kit, "begin", "S7", "--command", "/soc:verify")
    assert verify.code == 0, verify.err
    context = state(run_cli, kit, "context").out
    assert "RTL frozen; S7 verification continues to G6" in context
    dft = state(run_cli, kit, "begin", "S8", "--command", "/soc:dft")
    assert dft.code == 1 and "G5 has passed" in dft.err


def test_context_follows_the_latest_design_stage(run_cli, kit):
    state(run_cli, kit, "begin", "S6", "--command", "/soc:rtl")
    rtl = state(run_cli, kit, "context").out
    assert "Next gate: G5 RTL freeze [auto], checked with --partial S6." in rtl
    assert "checks pass; run /soc:gate G5 to decide." in rtl
    state(run_cli, kit, "begin", "S7", "--command", "/soc:verify")
    verify = state(run_cli, kit, "context").out
    assert "Next gate: G5 RTL freeze [auto]." in verify and "--partial" not in verify


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ('liberty = ""\n', "liberty = 7\n", "eda/config.toml: target 1: liberty must be a string"),
        ('liberty = ""\n', 'macros = "sram"\n', "eda/config.toml: target 1: macros must be a list"),
        (
            'sources = ["pilot/tt/src/*.v"]',
            'sources = ["pilot/tt/src/*.v", "rtl/none/*.v"]',
            "eda/config.toml: target pilot: sources pattern 'rtl/none/*.v' matches no file",
        ),
        ('name = "pilot"', "name = 3", "eda/config.toml: target 1: name '3' must be a letter"),
        ("[[target]]", "target = [1]\n[other]", "eda/config.toml: target 1 must be a table"),
    ],
)
def test_g5_reports_a_bad_eda_config_and_never_crashes(run_cli, kit, old, new, problem):
    path = kit / "eda" / "config.toml"
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new))
    checked = gate(run_cli, kit, "check", "G5", "--json")
    assert checked.code == 1 and "Traceback" not in checked.err
    details = {check["id"]: check["detail"] for check in checked.json()["checks"]}
    assert len(details) == 19
    for name in ("rtl_plan_valid", "lint_clean", "sdc_valid", "synth_fits", "tests_pass"):
        assert problem in details[name], (name, details[name])


# ---------------------------------------------------------------- the Stop hook


def test_exit_check_runs_g5_for_s6_and_s8_but_not_s7(run_cli, kit):
    break_lint(kit)
    state(run_cli, kit, "begin", "S6", "--command", "/soc:rtl")
    rtl = gate(run_cli, kit, "exit-check")
    assert rtl.code == 1 and "`npu-gate check G5 --partial S6` fails: lint_clean" in rtl.out
    state(run_cli, kit, "begin", "S7", "--command", "/soc:verify")
    verify = gate(run_cli, kit, "exit-check")
    assert verify.code == 0 and "Nothing blocks stopping" in verify.out
    hooked = run_cli(cli_gate.main, ["exit-check", "--hook"], stdin=json.dumps({"cwd": str(kit)}))
    assert hooked.code == 0 and hooked.out == ""
    state(run_cli, kit, "begin", "S8", "--command", "/soc:dft")
    dft = gate(run_cli, kit, "exit-check")
    assert dft.code == 1 and "`npu-gate check G5` fails: lint_clean" in dft.out


# ---------------------------------------------------------------- approval


def test_approve_docs_g5_covers_the_stage3_documents(run_cli, kit):
    dry = gate(run_cli, kit, "approve-docs", "G5", "--dry-run", "--json")
    assert dry.code == 0, dry.err
    changed = [c["path"] for c in dry.json()["changed"]]
    assert changed == [
        "docs/design/rtl-design.md",
        "docs/design/tile-integration.md",
        "docs/design/cdc-review.md",
        "docs/design/waivers.md",
        "docs/verification/verification-status.md",
        "docs/design/dft-implementation.md",
    ]
    assert all(c["to"] == "1.0" for c in dry.json()["changed"])
    skipped = dry.json()["skipped"]
    assert skipped == [
        {"path": "docs/program/risk-register.md", "reason": "already Approved at 1.0"}
    ]


# ---------------------------------------------------------------- trace and CI


def test_trace_validates_the_stage3_documents_and_knows_eda_runs(run_cli, kit):
    valid = trace(run_cli, kit, "validate", "--json")
    assert valid.code == 0, valid.out
    files = valid.json()["files"]
    assert RTL in files and STATUS in files
    assert not [i for i in valid.json()["issues"] if i["rule"] == "dangling-reference"]
    path = kit / STATUS
    path.write_text(path.read_text().replace("The S6 tests", "RUN-ffffffffff: the S6 tests"))
    dangling = trace(run_cli, kit, "validate", STATUS).out
    assert (
        "RUN-ffffffffff is cited, but no perf/runs/RUN-ffffffffff.json or "
        "eda/runs/RUN-ffffffffff.json exists" in dangling
    )
    matrix = trace(run_cli, kit, "matrix")
    assert "but no perf/runs/RUN-ffffffffff.json or eda/runs/RUN-ffffffffff.json exists" in (
        matrix.err
    )


def test_eda_store_alone_defines_runs(run_cli, kit):
    shutil.rmtree(kit / runs.RUN_DIR)
    out = trace(run_cli, kit, "validate", STATUS).out
    assert "dangling-reference" not in out


def test_the_validate_hook_blocks_stage3_errors(run_cli, kit):
    path = kit / RTL
    path.write_text(path.read_text().replace("| mac_array | pilot", "| 2mac | pilot"))
    payload = {"cwd": str(kit), "tool_input": {"file_path": str(path)}}
    hooked = run_cli(cli_trace.main, ["validate", "--hook"], stdin=json.dumps(payload))
    assert '"decision": "block"' in hooked.out and "verilog-name" in hooked.out


def test_allocation_prints_vp_to_test(run_cli, kit):
    text = trace(run_cli, kit, "allocation")
    assert text.code == 0, text.err
    assert "## Verification status (VP -> TEST)" in text.out
    assert "| VP-001 | BLK-mac-array | S6 | TEST-001 | TEST-001 |" in text.out
    data = trace(run_cli, kit, "allocation", "--json").json()
    assert data["verification"][0]["tests"] == ["TEST-001"]
    written = trace(run_cli, kit, "allocation", "--write")
    assert written.code == 0
    allocation_md = (kit / "docs/architecture-and-plan/allocation.md").read_text()
    assert "VP -> TEST" not in allocation_md


def test_ci_checks_the_stage3_documents(run_cli, kit):
    clean = gate(run_cli, kit, "ci", "--json")
    assert clean.code == 0, clean.out
    path = kit / RTL
    path.write_text(path.read_text().replace("| mac_array | pilot", "| 2mac | pilot"))
    broken = gate(run_cli, kit, "ci", "--json")
    assert broken.code == 1
    issues = broken.json()["validation"]["issues"]
    assert any(i["path"] == RTL and i["severity"] == "error" for i in issues)


def test_end_one_design_stage_or_all(run_cli, kit):
    state(run_cli, kit, "begin", "S6", "--command", "/soc:rtl")
    state(run_cli, kit, "begin", "S8", "--command", "/soc:dft")
    assert "Running together: /soc:rtl (S6), /soc:dft (S8)" in state(run_cli, kit, "show").out
    refused = state(run_cli, kit, "end")
    assert refused.code == 1 and "several design stages are running: S6 (/soc:rtl), S8" in (
        refused.err
    )
    one = state(run_cli, kit, "end", "S8")
    assert one.code == 0 and one.out == (
        "Ended /soc:dft (S8). Still running: /soc:rtl (S6); the Stop hook follows S6.\n"
    )
    assert state(run_cli, kit, "end", "S7").code == 1
    last = state(run_cli, kit, "end")
    assert last.out == "Ended /soc:rtl (S6). No stage command is running now.\n"
    assert state(run_cli, kit, "end").out == "No stage command was running.\n"
