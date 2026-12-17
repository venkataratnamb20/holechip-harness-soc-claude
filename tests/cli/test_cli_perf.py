"""Tests for the npu-perf CLI (npu_harness.cli_perf, Phase 2 contract §7)."""

from __future__ import annotations

import io
import json
import os
import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from npu_harness import cli_perf, runs
from npu_harness import perfmodel as pm
from npu_harness.cli_common import Io, guarded
from npu_harness.tables import find_tables
from tests.unit.test_goldenrun import BAD_TEST, make_model
from tests.unit.test_perfmodel import ARCH_TEXT, KPI_TEXT, MODEL_TEXT


def make_project(root: Path) -> Path:
    """Write perf/model.toml, perf/arch.toml and perf/kpis.toml."""
    (root / "perf").mkdir(parents=True, exist_ok=True)
    (root / "perf" / "model.toml").write_text(MODEL_TEXT, encoding="utf-8")
    (root / "perf" / "arch.toml").write_text(ARCH_TEXT, encoding="utf-8")
    (root / "perf" / "kpis.toml").write_text(KPI_TEXT, encoding="utf-8")
    return root


@pytest.fixture
def project(tmp_path):
    return make_project(tmp_path / "chip")


def perf(run_cli, project, *argv, **kwargs):
    """Run npu-perf in ``project``."""
    env = kwargs.pop("env", None) or {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    return run_cli(cli_perf.main, [*argv, "--project-dir", str(project)], env=env, **kwargs)


def run_of(output: str) -> str:
    """The run ID on the first line of Markdown output."""
    first = output.splitlines()[0]
    assert first.startswith("Run: RUN-"), first
    return first.split()[1]


def record(project: Path, rid: str) -> runs.RunRecord:
    return runs.record_from_dict(json.loads((project / runs.run_path(rid)).read_text()))


# --------------------------------------------------------------------------
# workload
# --------------------------------------------------------------------------


def test_workload_records_a_run_and_prints_the_operator_table(run_cli, project):
    done = perf(run_cli, project, "workload")
    assert done.code == 0, done.err
    rid = run_of(done.out)
    assert f"(workload; recorded in perf/runs/{rid}.json)" in done.out
    (table,) = find_tables(done.out, pm.OP_HEADER)
    assert len(table.rows) == 20 and {row[-1] for row in table.rows} == {rid}
    saved = record(project, rid)
    assert (saved.kind, saved.engine) == ("workload", "builtin")
    assert saved.engine_version == pm.ENGINE_VERSION
    assert list(saved.inputs) == ["perf/model.toml"]
    assert saved.created == "2026-12-14T10:00:00Z"
    assert saved.results["totals"][0]["phase"] == "prefill"


def test_workload_json_and_no_record(run_cli, project):
    done = perf(run_cli, project, "workload", "--format", "json", "--no-record")
    assert done.code == 0
    data = json.loads(done.out)
    assert data["kind"] == "workload" and runs.is_run_id(data["id"])
    assert not (project / "perf" / "runs").exists()
    text = perf(run_cli, project, "workload", "--no-record").out
    assert "(workload; not recorded)" in text


def test_the_same_inputs_give_the_same_run(run_cli, project):
    first = run_of(perf(run_cli, project, "workload").out)
    assert run_of(perf(run_cli, project, "workload").out) == first
    text = (project / "perf" / "model.toml").read_text().replace("seq_in = 3", "seq_in = 4")
    (project / "perf" / "model.toml").write_text(text)
    assert run_of(perf(run_cli, project, "workload").out) != first


@settings(max_examples=10, deadline=None)
@given(seq_in=st.integers(1, 512), seq_out=st.integers(1, 512))
def test_run_ids_are_deterministic_through_the_cli(seq_in, seq_out):
    with tempfile.TemporaryDirectory() as tmp:
        root = make_project(Path(tmp))
        text = MODEL_TEXT.replace("seq_in = 3", f"seq_in = {seq_in}")
        (root / "perf" / "model.toml").write_text(
            text.replace("seq_out = 2", f"seq_out = {seq_out}")
        )

        def once() -> str:
            out = io.StringIO()
            bundle = Io(io.StringIO(), out, io.StringIO(), {}, tmp, lambda: "t", Path(tmp))
            assert cli_perf.main(["workload", "--project-dir", tmp], bundle) == 0
            return run_of(out.getvalue())

        first = once()
        assert once() == first
        assert (root / runs.run_path(first)).is_file()


def test_invalid_or_missing_inputs_fail_with_key_paths(run_cli, project):
    model = project / "perf" / "model.toml"
    model.write_text(MODEL_TEXT.replace("layers = 1", "layers = 0"))
    done = perf(run_cli, project, "workload")
    assert done.code == 1
    assert (
        "npu-perf workload: perf/model.toml: workload[0].layers must be an integer >= 1" in done.err
    )
    model.unlink()
    done = perf(run_cli, project, "workload")
    assert (done.code, done.err.strip()) == (1, "npu-perf workload: perf/model.toml is missing")


def test_inputs_outside_the_project_are_refused(run_cli, project, tmp_path):
    outside = tmp_path / "model.toml"
    outside.write_text(MODEL_TEXT)
    done = perf(run_cli, project, "workload", "--model", str(outside))
    assert done.code == 1
    assert f"npu-perf workload: {outside} is outside the project" in done.err


def test_absolute_inputs_inside_the_project_are_recorded_relative(run_cli, project):
    done = perf(run_cli, project, "workload", "--model", str(project / "perf" / "model.toml"))
    assert list(record(project, run_of(done.out)).inputs) == ["perf/model.toml"]


# --------------------------------------------------------------------------
# sweep and kpi
# --------------------------------------------------------------------------


def test_sweep_prints_both_tables_and_marks_the_best_point(run_cli, project):
    done = perf(run_cli, project, "sweep")
    assert done.code == 0, done.err
    rid = run_of(done.out)
    (design,) = find_tables(done.out, pm.DESIGN_POINT_HEADER)
    assert [row[10] for row in design.rows] == ["No", "Yes", "No"]
    (roofline,) = find_tables(done.out, pm.ROOFLINE_HEADER)
    assert len(roofline.rows) == 6
    saved = record(project, rid)
    assert (saved.kind, list(saved.inputs)) == ("sweep", ["perf/model.toml", "perf/arch.toml"])
    assert saved.results["best"] == "DP-02"


def test_sweep_without_a_feasible_point_fails_but_records(run_cli, project):
    arch = project / "perf" / "arch.toml"
    arch.write_text(ARCH_TEXT.replace("value = 0.102", "value = 0.001"))
    done = perf(run_cli, project, "sweep")
    assert done.code == 1
    assert "no design point meets the objective's constraints" in done.err
    assert record(project, run_of(done.out)).results["best"] is None


def test_sweep_reports_cross_file_problems(run_cli, project):
    arch = project / "perf" / "arch.toml"
    arch.write_text(ARCH_TEXT.replace('workload = "WL-01"', 'workload = "WL-07"'))
    done = perf(run_cli, project, "sweep")
    assert done.code == 1
    assert "objective.workload WL-07 is not in perf/model.toml" in done.err


def test_kpi_failures_exit_1_and_are_recorded(run_cli, project):
    done = perf(run_cli, project, "kpi")
    assert done.code == 1
    assert "1 of 3 KPIs fail: KPI-02" in done.err
    rid = run_of(done.out)
    (table,) = find_tables(done.out, pm.KPI_HEADER)
    assert [row[9] for row in table.rows] == ["Pass", "Fail", "Pass"]
    saved = record(project, rid)
    assert saved.params == {"point": "DP-02"}
    assert list(saved.inputs) == ["perf/model.toml", "perf/arch.toml", "perf/kpis.toml"]


def test_kpi_pass_and_point_override(run_cli, project):
    kpis = project / "perf" / "kpis.toml"
    kpis.write_text(KPI_TEXT.replace('target = "<= 0.001"', 'target = "<= 1"'))
    done = perf(run_cli, project, "kpi", "--point", "DP-03")
    assert done.code == 0, done.err
    assert record(project, run_of(done.out)).results["point"] == "DP-03"
    assert perf(run_cli, project, "kpi", "--point", "P1").code == 2


def test_kpi_exact_targets(run_cli, project):
    kpis = project / "perf" / "kpis.toml"
    exact = KPI_TEXT.replace('target = "<= 0.001"', 'target = "<= 1"')
    exact = exact.replace(
        'metric = "area_mm2"\ntarget = "<= 0.2"', 'metric = "macs"\ntarget = "== 4"'
    )
    kpis.write_text(exact)
    done = perf(run_cli, project, "kpi")
    assert done.code == 0, done.err
    (table,) = find_tables(done.out, pm.KPI_HEADER)
    assert table.rows[2][5:10] == ("= 4", "4", "MACs", "0", "Pass")
    kpis.write_text(exact.replace('target = "== 4"', 'target = "= 5"'))
    done = perf(run_cli, project, "kpi")
    assert done.code == 1 and "1 of 3 KPIs fail: KPI-03" in done.err
    (table,) = find_tables(done.out, pm.KPI_HEADER)
    assert table.rows[2][8:10] == ("-20", "Fail")


class ClosedPipe(io.StringIO):
    """A stdout whose reader went away."""

    def write(self, text):
        raise BrokenPipeError(32, "Broken pipe")


def test_a_closed_stdout_is_left_to_the_guard(project, plugin_root):
    bundle = Io(
        io.StringIO(""), ClosedPipe(), io.StringIO(), {}, "/x", lambda: "2026-12-14", plugin_root
    )
    with pytest.raises(BrokenPipeError):
        cli_perf.main(["sweep", "--project-dir", str(project)], bundle)
    err = io.StringIO()
    bundle = Io(io.StringIO(""), ClosedPipe(), err, {}, "/x", lambda: "2026-12-14", plugin_root)
    code = guarded(cli_perf.main, ["sweep", "--project-dir", str(project)], bundle, lambda: None)
    assert code == 141 and err.getvalue() == ""


def test_kpi_needs_a_point(run_cli, project):
    kpis = project / "perf" / "kpis.toml"
    kpis.write_text(KPI_TEXT.replace('point = "DP-02"\n', ""))
    done = perf(run_cli, project, "kpi")
    assert done.code == 1
    assert "kpis need a point: set point in perf/kpis.toml or pass --point" in done.err


# --------------------------------------------------------------------------
# golden and import
# --------------------------------------------------------------------------


def test_golden_records_an_ok_run(run_cli, project):
    make_model(project)
    done = perf(run_cli, project, "golden", "--timeout", "120")
    assert done.code == 0, done.out + done.err
    rid = run_of(done.out)
    assert "Golden model: ok" in done.out
    assert "| npu_golden.ops.double |" in done.out
    saved = record(project, rid)
    assert (saved.kind, saved.ok) == ("golden", True)
    assert saved.params == {"model_dir": "model", "model": "perf/model.toml"}
    assert "model/npu_golden/ops.py" in saved.inputs
    as_json = json.loads(perf(run_cli, project, "golden", "--format", "json").out)
    assert as_json["id"] == rid


def test_a_failing_golden_model_exits_1(run_cli, project):
    make_model(project, BAD_TEST, max_error=0.75)
    done = perf(run_cli, project, "golden", "--timeout", "120")
    assert done.code == 1
    assert "Golden model: NOT OK" in done.out
    assert "1 failed" in done.out
    assert "- npu_golden.ops.double: max_error 0.75 exceeds bound 0.5" in done.out
    assert record(project, run_of(done.out)).ok is False


def test_golden_shows_why_tests_could_not_run(run_cli, project):
    make_model(project)
    (project / "model" / "tests" / "test_ops.py").write_text("import missing_module\n")
    done = perf(run_cli, project, "golden", "--timeout", "120")
    assert done.code == 1
    assert "Tests (pytest): 0 passed, 0 failed, 1 errors, 0 skipped" in done.out


def test_golden_without_a_model_folder(run_cli, project):
    done = perf(run_cli, project, "golden")
    assert (done.code, done.err.strip()) == (1, "npu-perf golden: model is missing")
    assert perf(run_cli, project, "golden", "--timeout", "0").code == 2
    assert perf(run_cli, project, "golden", "--timeout", "soon").code == 2


def test_golden_without_a_manifest_lists_the_problem(run_cli, project):
    make_model(project)
    (project / "model" / "vectors" / "manifest.toml").unlink()
    done = perf(run_cli, project, "golden", "--timeout", "120")
    assert done.code == 1
    assert "| Op | Function |" not in done.out
    assert "Problems:\n- model/vectors/manifest.toml is missing" in done.out


def test_import_records_external_results(run_cli, project):
    (project / "perf" / "timeloop").mkdir()
    out = project / "perf" / "timeloop" / "stats.txt"
    out.write_text("cycles: 10\n")
    done = perf(
        run_cli,
        project,
        "import",
        "--tool",
        "timeloop",
        "--file",
        str(out),
        "--input",
        "perf/arch.toml",
        "--note",
        "mapper run",
    )
    assert done.code == 0, done.err
    saved = record(project, run_of(done.out))
    assert (saved.kind, saved.engine, saved.engine_version) == ("import", "timeloop", "external")
    assert list(saved.inputs) == ["perf/timeloop/stats.txt", "perf/arch.toml"]
    assert saved.results["note"] == "mapper run"
    assert list(saved.results["files"]) == ["perf/timeloop/stats.txt"]
    assert "- perf/timeloop/stats.txt" in done.out


def test_import_refuses_missing_files_and_bad_tool_names(run_cli, project):
    done = perf(run_cli, project, "import", "--tool", "zigzag", "--file", "perf/gone.txt")
    assert (done.code, done.err.strip()) == (1, "npu-perf import: perf/gone.txt is missing")
    assert perf(run_cli, project, "import", "--tool", "a b", "--file", "x").code == 2


# --------------------------------------------------------------------------
# runs, check and show
# --------------------------------------------------------------------------


def cite(project: Path, *rids: str) -> None:
    folder = project / "docs" / "architecture-and-plan" / "architecture"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "performance-model.md").write_text(
        "# Model\n\nNumbers from " + ", ".join(rids) + ".\n", encoding="utf-8"
    )


def test_runs_lists_records_with_staleness(run_cli, project):
    rid = run_of(perf(run_cli, project, "workload").out)
    sweep = run_of(perf(run_cli, project, "sweep").out)
    (project / "perf" / "arch.toml").write_text(ARCH_TEXT + "\n# changed\n")
    (project / "perf" / "runs" / "RUN-0000000000.json").write_text("{}")
    done = perf(run_cli, project, "runs")
    assert done.code == 0
    assert f"| {rid} | workload | builtin | 2026-12-14T10:00:00Z | yes | no |" in done.out
    assert (
        f"| {sweep} | sweep | builtin | 2026-12-14T10:00:00Z | yes | perf/arch.toml |" in done.out
    )
    assert "invalid: perf/runs/RUN-0000000000.json: missing field: schema_version" in done.out
    data = json.loads(perf(run_cli, project, "runs", "--json").out)
    assert [r["id"] for r in data["runs"]] == sorted([rid, sweep])
    assert data["problems"] == [
        {"path": "perf/runs/RUN-0000000000.json", "problem": "missing field: schema_version"}
    ]


def test_runs_without_records(run_cli, project):
    done = perf(run_cli, project, "runs")
    assert (done.code, done.out.strip()) == (0, "no runs recorded in perf/runs/")


def test_check_finds_cited_runs_and_their_problems(run_cli, project):
    rid = run_of(perf(run_cli, project, "workload").out)
    sweep = run_of(perf(run_cli, project, "sweep").out)
    cite(project, rid, sweep, "RUN-0000000000")
    done = perf(run_cli, project, "check")
    assert done.code == 1
    assert f"{rid}: ok (workload)" in done.out
    assert "RUN-0000000000: missing (perf/runs/RUN-0000000000.json)" in done.out
    (project / "perf" / "arch.toml").write_text(ARCH_TEXT + "\n# changed\n")
    done = perf(run_cli, project, "check", sweep)
    assert done.code == 1
    assert f"{sweep}: stale: perf/arch.toml changed; re-run npu-perf sweep" in done.out
    data = json.loads(perf(run_cli, project, "check", "--json", rid, sweep).out)
    assert data["ok"] is False
    assert [r["status"] for r in data["runs"]] == ["ok", "stale"]
    assert data["runs"][1]["stale"] == ["perf/arch.toml"]
    assert perf(run_cli, project, "check", rid).code == 0


def test_check_reports_invalid_and_failed_runs(run_cli, project):
    bad = project / "perf" / "runs" / "RUN-1111111111.json"
    bad.parent.mkdir(parents=True)
    bad.write_text("[]")
    make_model(project, BAD_TEST)
    failed = run_of(perf(run_cli, project, "golden", "--timeout", "120").out)
    imported = project / "perf" / "out.txt"
    imported.write_text("x")
    other = run_of(
        perf(run_cli, project, "import", "--tool", "onnxim", "--file", "perf/out.txt").out
    )
    imported.write_text("y")
    done = perf(run_cli, project, "check", "RUN-1111111111", failed, other)
    assert done.code == 1
    assert "RUN-1111111111: invalid: a run record must be a JSON object" in done.out
    assert f"{failed}: failed (golden run is not ok)" in done.out
    assert f"{other}: stale: perf/out.txt changed; re-import the onnxim results" in done.out


def test_check_without_cited_runs(run_cli, project):
    done = perf(run_cli, project, "check")
    assert (done.code, done.out.strip()) == (0, "no runs cited in docs/architecture-and-plan/")
    unreadable = project / "docs" / "architecture-and-plan" / "x.md"
    unreadable.parent.mkdir(parents=True)
    unreadable.write_bytes(b"\xff RUN-2222222222")
    assert perf(run_cli, project, "check").code == 0
    # A run named only in the revision history is history, not a citation.
    history = project / "docs" / "architecture-and-plan" / "h.md"
    history.write_text(
        "# H\n\n## Revision history\n\n| Version | Date | Author | Change |\n"
        "| --- | --- | --- | --- |\n| 0.2 | 2026-12-17 | me | replaced RUN-3333333333 |\n",
        encoding="utf-8",
    )
    done = perf(run_cli, project, "check")
    assert (done.code, done.out.strip()) == (0, "no runs cited in docs/architecture-and-plan/")
    assert perf(run_cli, project, "check", "RUN-xyz").code == 2


def test_show_renders_every_kind(run_cli, project):
    workload = run_of(perf(run_cli, project, "workload").out)
    sweep = run_of(perf(run_cli, project, "sweep").out)
    kpi = run_of(perf(run_cli, project, "kpi").out)
    make_model(project)
    golden = run_of(perf(run_cli, project, "golden", "--timeout", "120").out)
    (project / "perf" / "o.txt").write_text("x")
    imported = run_of(
        perf(run_cli, project, "import", "--tool", "zigzag", "--file", "perf/o.txt").out
    )
    assert find_tables(perf(run_cli, project, "show", workload).out, pm.OP_HEADER)
    shown = perf(run_cli, project, "show", sweep).out
    assert find_tables(shown, pm.DESIGN_POINT_HEADER) and find_tables(shown, pm.ROOFLINE_HEADER)
    assert find_tables(perf(run_cli, project, "show", kpi).out, pm.KPI_HEADER)
    assert "Golden model: ok" in perf(run_cli, project, "show", golden).out
    assert "Imported from zigzag" in perf(run_cli, project, "show", imported).out
    data = json.loads(perf(run_cli, project, "show", kpi, "--format", "json").out)
    assert data["id"] == kpi and data["kind"] == "kpi"


def test_show_warns_about_stale_and_missing_runs(run_cli, project):
    rid = run_of(perf(run_cli, project, "workload").out)
    (project / "perf" / "model.toml").write_text(MODEL_TEXT + "\n# changed\n")
    done = perf(run_cli, project, "show", rid)
    assert done.code == 0
    assert f"npu-perf show: warning: {rid} is stale: perf/model.toml changed" in done.err
    done = perf(run_cli, project, "show", "RUN-0000000000")
    assert (done.code, done.err.strip()) == (
        1,
        "npu-perf show: RUN-0000000000 is missing (perf/runs/RUN-0000000000.json)",
    )
    (project / "perf" / "runs" / "RUN-0000000000.json").write_text("[]")
    done = perf(run_cli, project, "show", "RUN-0000000000")
    assert (done.code, done.err.strip()) == (
        1,
        "npu-perf show: RUN-0000000000: a run record must be a JSON object",
    )


# --------------------------------------------------------------------------
# Usage
# --------------------------------------------------------------------------


def test_usage_errors_exit_2(run_cli, project):
    assert perf(run_cli, project, "workload", "--format", "xml").code == 2
    assert run_cli(cli_perf.main, []).code == 2
    assert run_cli(cli_perf.main, ["--help"]).code == 0


def test_an_unreadable_input_is_a_failure(run_cli, project):
    (project / "perf" / "model.toml").write_bytes(b"\xff\xfe")
    done = perf(run_cli, project, "workload")
    assert done.code == 1 and "is unreadable" in done.err


def test_a_record_that_cannot_be_written_is_a_failure(run_cli, project):
    (project / "perf" / "runs").write_text("not a folder")
    done = perf(run_cli, project, "workload")
    assert done.code == 1 and done.err.startswith("npu-perf workload: ")
