"""CLI tests for the stage-2 parts of npu-trace (allocation, run-ID citations)."""

from __future__ import annotations

import shutil

import pytest

from npu_harness import cli_trace, layout
from tests import phase2kit

ALLOCATION = "docs/architecture-and-plan/allocation.md"
VPLAN = phase2kit.UARCH + "verification-plan.md"
GOLDEN = phase2kit.ARCH + "golden-model.md"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return phase2kit.build(tmp_path_factory.mktemp("kit") / "project")


@pytest.fixture
def kit(built, tmp_path):
    return shutil.copytree(built, tmp_path / "kit")


def trace(run_cli, root, *args):
    return run_cli(cli_trace.main, [*args, "--project-dir", str(root)])


def test_allocation_prints_the_current_report(run_cli, kit):
    result = trace(run_cli, kit, "allocation")
    assert result.code == 0, result.err
    assert result.out == (kit / ALLOCATION).read_text().rstrip() + "\n"
    assert "| REQ-PERF-001 |" in result.out and result.err == ""


def test_allocation_json(run_cli, kit):
    data = trace(run_cli, kit, "allocation", "--json").json()
    assert data["ok"] is True and data["planned"] is True
    assert "BLK-mac-array" in data["blocks"]
    assert data["unallocated"] == [] and data["dangling"] == []


def test_allocation_write_and_failures(run_cli, kit):
    vplan = kit / VPLAN
    rows = vplan.read_text().splitlines(keepends=True)
    # VP-005 is the only row of BLK-host-if.
    vplan.write_text("".join(line for line in rows if not line.startswith("| VP-005 |")))
    (kit / ALLOCATION).unlink()
    result = trace(run_cli, kit, "allocation", "--write")
    assert result.code == 1
    assert f"wrote {ALLOCATION}" in result.err
    assert "npu-trace allocation: blocks without a VP row: BLK-host-if" in result.err
    assert (kit / ALLOCATION).read_text() == result.out
    data = trace(run_cli, kit, "allocation", "--json").json()
    assert data["ok"] is False


def test_an_analysis_requirement_needs_an_analysis_vp_row(run_cli, kit):
    vplan = kit / VPLAN
    vplan.write_text(
        vplan.read_text().replace("| analysis | pass: STA", "| simulation | pass: STA")
    )
    result = trace(run_cli, kit, "allocation", "--write")
    assert result.code == 1
    assert (
        "npu-trace allocation: Must requirements verified by Analysis without an analysis VP "
        "row: REQ-PERF-002, REQ-CLK-001, REQ-MEM-002"
    ) in result.err
    assert trace(run_cli, kit, "allocation", "--json").json()["unanalysed"] == [
        "REQ-PERF-002",
        "REQ-CLK-001",
        "REQ-MEM-002",
    ]


def test_the_generated_allocation_report_passes_the_evidence_lint(run_cli, kit):
    result = trace(run_cli, kit, "evidence", ALLOCATION, "--strict", "--json")
    data = result.json()
    assert result.code == 0 and data["issues"] == [], data


def test_allocation_without_stage_two_documents(run_cli, good_project_v2):
    result = trace(run_cli, good_project_v2, "allocation", "--write")
    # No blocks yet: every Must hardware requirement is unallocated.
    assert result.code == 1
    assert "Must requirements not carried by a block, KPI or numerics row: REQ-" in result.err
    assert (good_project_v2 / layout.STAGE2_ROOT / "allocation.md").is_file()


def test_run_ids_are_checked_once_the_run_folder_exists(run_cli, kit):
    golden = kit / GOLDEN
    golden.write_text(golden.read_text() + "\nSee also RUN-ffffffffff for the old sweep.\n")
    result = trace(run_cli, kit, "validate", str(golden))
    assert "RUN-ffffffffff is cited, but no perf/runs/RUN-ffffffffff.json exists" in result.out
    matrix = trace(run_cli, kit, "matrix")
    assert "cites RUN-ffffffffff, but no perf/runs/RUN-ffffffffff.json exists" in matrix.err


def test_a_directory_argument_expands_to_its_markdown_files(run_cli, kit):
    arch = phase2kit.ARCH.rstrip("/")
    (kit / phase2kit.ARCH / "notes.txt").write_text("Not Markdown: 42 W.\n")
    (kit / phase2kit.ARCH / "drafts").mkdir()
    (kit / phase2kit.ARCH / "drafts" / "idea.md").write_text("# Idea\n\nIt draws 42 W.\n")
    evidence = trace(run_cli, kit, "evidence", arch, "--json").json()
    expected = sorted(p.relative_to(kit).as_posix() for p in (kit / phase2kit.ARCH).rglob("*.md"))
    assert evidence["files"] == expected and len(expected) == 11
    assert evidence["ok"] is True and evidence["numeric_lines"] >= 1
    assert any(i["path"].endswith("drafts/idea.md") for i in evidence["issues"])
    validate = trace(run_cli, kit, "validate", "docs/architecture-and-plan", "--json").json()
    assert len(validate["files"]) == 20 and validate["ok"] is True
    empty = kit / "docs" / "empty"
    empty.mkdir()
    result = trace(run_cli, kit, "evidence", str(empty))
    assert result.code == 0 and "0 files checked" in result.out


FIRST_DRAFT = "| 0.1 | 2026-12-16 | chief-architect | First draft |"


def test_retired_ids_and_runs_in_the_history_do_not_dangle(run_cli, kit):
    from npu_harness import cli_gate

    model = kit / phase2kit.ARCH / "performance-model.md"
    text = model.read_text().replace(
        FIRST_DRAFT, FIRST_DRAFT[:-2] + "; KPI-07 dropped with RUN-eeeeeeeeee |"
    )
    prose = "KPI-09 is retired: the die area is closed in the PD plan.\nKPI-08 models the rest.\n"
    model.write_text(text + "\n" + prose)
    rel = model.relative_to(kit).as_posix()
    result = trace(run_cli, kit, "validate", "--json")
    dangling = [
        (i["path"], i["message"].split()[0])
        for i in result.json()["issues"]
        if i["rule"] == "dangling-reference"
    ]
    # KPI-07 is a live citation in the history row; only RUN- IDs there are history.
    assert dangling == [(rel, "KPI-07"), (rel, "KPI-08")]
    matrix = trace(run_cli, kit, "matrix")
    assert "cites KPI-08" in matrix.err and "KPI-09" not in matrix.err
    assert "RUN-eeeeeeeeee" not in matrix.err
    ci = run_cli(cli_gate.main, ["ci", "--json", "--project-dir", str(kit)]).json()
    messages = [i["message"] for i in ci["validation"]["issues"]]
    assert not any("KPI-09" in m or "RUN-eeeeeeeeee" in m for m in messages)
    assert any(m.startswith("KPI-08 is cited") for m in messages)


def test_run_ids_are_not_checked_before_any_run(run_cli, good_project_v2):
    concept = good_project_v2 / "docs/product-research/concept/mrd.md"
    concept.write_text(concept.read_text() + "\nThe sweep RUN-ffffffffff is pending.\n")
    result = trace(run_cli, good_project_v2, "validate", str(concept))
    assert "RUN-ffffffffff" not in result.out


def test_gate_checks_report_the_new_rules_through_npu_gate(run_cli, kit):
    from npu_harness import cli_gate

    def check(gid):
        result = run_cli(cli_gate.main, ["check", gid, "--json", "--project-dir", str(kit)])
        return result.code, {c["id"]: c for c in result.json()["checks"]}

    code, g3 = check("G3")
    assert code == 0 and g3["isa_numerics_mapped"]["passed"] is True
    micro = kit / phase2kit.UARCH / "microarch-spec.md"
    text = micro.read_text()
    micro.write_text(text.replace("| BLK-host-if.cmd_out | Commands |", "| external | Commands |"))
    code, g4 = check("G4")
    assert code == 1 and g4["microarch_valid"]["passed"] is False
    assert (
        "BLK-host-if.cmd_out: BLK-mac-array.cmd_in does not name" in g4["microarch_valid"]["detail"]
    )
