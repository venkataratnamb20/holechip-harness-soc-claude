"""Tests for the npu-eda CLI (npu_harness.cli_eda, Phase 3 contract §7)."""

from __future__ import annotations

import io
import json
import sys

import pytest

from npu_harness import cli_eda, entry, runs
from npu_harness import edatools as et
from npu_harness.cli_common import Io, guarded
from tests.edakit import CONFIG, make_project, printing_stub, stub, write
from tests.unit.test_edadft import _yosys as dft_yosys
from tests.unit.test_edalint import _box as lint_box
from tests.unit.test_edasim import RESULTS, _project, _tools
from tests.unit.test_edasynth import _yosys as synth_yosys
from tests.unit.test_tttile import INFO, INFO_MD, PIN_DOC, tile


def eda(run_cli, root, *argv, env=None):
    """Run npu-eda in a project with a tool environment."""
    return run_cli(cli_eda.main, [*argv, "--project-dir", str(root)], env=dict(env or {}))


def run_of(output: str) -> str:
    """The run ID of the first line."""
    first = output.splitlines()[0]
    assert first.startswith("Run: RUN-"), first
    return first.split()[1]


def stored(root, rid):
    return runs.record_from_dict(
        json.loads((root / runs.run_path(rid, runs.EDA_RUN_DIR)).read_text())
    )


def test_doctor_reports_tools_and_fails_without_the_flow(run_cli, tmp_path):
    root = make_project(tmp_path / "chip")
    done = eda(run_cli, root, "doctor", env={"PATH": ""})
    assert done.code == 1 and "| Tool | Need | Path | Version |" in done.out
    assert "missing: yosys is missing" in done.out
    for name, out in (
        ("iverilog", "Icarus 14\n"),
        ("yosys", "Yosys 0.72\n"),
        ("cocotb-config", "2.1.0\n"),
    ):
        printing_stub(tmp_path / "suite" / "bin", name, out=out)
    write(root, "eda/config.toml", f'[tools]\nhome = "{tmp_path / "suite"}"\n' + CONFIG)
    done = eda(run_cli, root, "doctor", "--json", env={"PATH": ""})
    data = json.loads(done.out)
    assert done.code == 0 and data["ok"] and data["problems"] == []
    assert {row["name"]: row["version"] for row in data["tools"]}["yosys"] == "Yosys 0.72"
    text = eda(run_cli, root, "doctor", env={"PATH": ""})
    assert text.code == 0 and "The open flow can run" in text.out
    write(root, "eda/config.toml", "broken")
    assert eda(run_cli, root, "doctor", env={"PATH": ""}).code == 1


def test_lint_records_a_run_and_exits_on_findings(run_cli, tmp_path):
    root = make_project(tmp_path / "chip")
    box = lint_box(tmp_path, "%Warning-UNUSEDSIGNAL: pilot/tt/src/project.v:12:14: unused 'w'\n")
    env = dict(box.source_env)
    done = eda(run_cli, root, "lint", env=env)
    assert done.code == 1
    rid = run_of(done.out)
    assert f"recorded in eda/runs/{rid}.json" in done.out
    assert "pilot/tt/src/project.v:12: warning [verilator UNUSEDSIGNAL]" in done.out
    record = stored(root, rid)
    assert record.kind == "lint" and record.engine == "npu-eda" and record.engine_version == "1"
    assert record.inputs["pilot/tt/src/project.v"]
    clean = lint_box(tmp_path / "clean", "")
    done = eda(run_cli, root, "lint", "--json", "--no-record", env=dict(clean.source_env))
    assert done.code == 0 and json.loads(done.out)["ok"] is True
    assert "not recorded" not in done.out


def test_lint_missing_tool_is_exit_2_and_bad_target_exit_1(run_cli, tmp_path):
    root = make_project(tmp_path / "chip")
    done = eda(run_cli, root, "lint", env={"PATH": ""})
    assert done.code == 2 and "npu-eda lint: verilator not found; see npu-eda doctor" in done.err
    done = eda(run_cli, root, "lint", "--target", "nope", env={"PATH": ""})
    assert done.code == 1 and "no target 'nope'" in done.err
    (root / "eda" / "config.toml").unlink()
    done = eda(run_cli, root, "lint", env={"PATH": ""})
    assert done.code == 1 and "eda/config.toml is missing" in done.err


def test_sim_runs_make_and_records(run_cli, tmp_path):
    root = _project(tmp_path)
    log = tmp_path / "make.log"
    bin_dir = _tools(tmp_path, {"test": RESULTS, "alu": RESULTS})
    env = {"PATH": str(bin_dir), "MAKE_LOG": str(log), "ROOT": str(root)}
    done = eda(run_cli, root, "sim", "--seed", "7", "--test", "test_project", env=env)
    assert done.code == 1 and "FAIL pilot/tt/test/test.py::test_fails" in done.out
    record = stored(root, run_of(done.out))
    assert record.params["seed"] == 7 and record.results["vectors"] == ["model/vectors/add.jsonl"]
    write(root, "tb/alu/Makefile", "")
    done = eda(run_cli, root, "sim", "--dir", str(root / "tb/alu"), "--no-record", env=env)
    assert done.code == 1 and "not recorded" in done.out
    done = eda(run_cli, root, "sim", "--dir", "/elsewhere", env=env)
    assert done.code == 2 and "/elsewhere is outside the project" in done.err
    done = eda(run_cli, root, "sim", "--dir", "missing", env=env)
    assert done.code == 1 and "missing is not a folder" in done.err


def test_sim_set_passes_make_variables(run_cli, tmp_path):
    """Finding P-10: a make variable (a waveform switch, a plusarg) reaches the bench."""
    root = _project(tmp_path)
    log = tmp_path / "make.log"
    bin_dir = _tools(tmp_path, {"test": RESULTS})
    env = {"PATH": str(bin_dir), "MAKE_LOG": str(log), "ROOT": str(root)}
    done = eda(run_cli, root, "sim", "--set", "WAVES=1", "--set", "DEPTH=4", "--json", env=env)
    assert json.loads(done.out)["params"]["set"] == ["WAVES=1", "DEPTH=4"]
    call = json.loads(log.read_text())
    assert call["args"]["WAVES"] == "1" and call["args"]["DEPTH"] == "4"
    refused = eda(run_cli, root, "sim", "--set", "GATES=yes", env=env)
    assert refused.code == 2 and "GATES is not allowed" in refused.err
    refused = eda(run_cli, root, "sim", "--set", "WAVES", env=env)
    assert refused.code == 2 and "must be NAME=VALUE" in refused.err


def test_synth_headroom_rules_and_liberty_path(run_cli, tmp_path):
    root = make_project(tmp_path / "chip")
    write(root, "pilot/tt/info.yaml", 'project:\n  tiles: "1x1"\n')
    bin_dir = synth_yosys(tmp_path)
    env = {"PATH": str(bin_dir), "YOSYS_LOG": str(tmp_path / "s.ys")}
    done = eda(run_cli, root, "synth", env=env)
    assert done.code == 1 and "undeclared blackbox macro_x" in done.out
    assert stored(root, run_of(done.out)).params["tile_area_headroom_pct"] == 40.0
    done = eda(run_cli, root, "synth", "--headroom", "30", env=env)
    assert done.code == 2 and "never lower it" in done.err
    done = eda(run_cli, root, "synth", "--headroom", "50", "--no-record", "--json", env=env)
    assert json.loads(done.out)["params"]["tile_area_headroom_pct"] == 50.0
    done = eda(run_cli, root, "synth", "--headroom", "x", env=env)
    assert done.code == 2 and "invalid percentage" in done.err
    done = eda(run_cli, root, "synth", "--liberty", "eda/none.lib", env=env)
    assert done.code == 1 and "liberty eda/none.lib is missing" in done.err


def test_synth_takes_the_pilot_pdk_from_the_state_when_the_target_names_none(run_cli, tmp_path):
    root = make_project(tmp_path / "chip", config=CONFIG.replace('pdk = "sky130A"\n', ""))
    write(root, "pilot/tt/info.yaml", 'project:\n  tiles: "1x1"\n')
    env = {"PATH": str(synth_yosys(tmp_path)), "YOSYS_LOG": str(tmp_path / "s.ys")}
    done = eda(run_cli, root, "synth", "--no-record", env=env)
    assert done.code == 1 and "no cell areas for PDK ''" in done.err
    write(root, ".npu/state.json", json.dumps({"pdk": "sky130"}))
    done = eda(run_cli, root, "synth", "--no-record", "--json", env=env)
    record = json.loads(done.out)
    assert record["params"]["pdk"] == "sky130"
    assert record["results"]["area_method"] == "estimate"
    assert record["results"]["tile_area_um2"] > 0


def test_dftcheck_records(run_cli, tmp_path):
    root = make_project(tmp_path / "chip")
    box = dft_yosys(tmp_path)
    done = eda(run_cli, root, "dftcheck", env=dict(box.source_env))
    assert done.code == 1 and "latch: latch inferred on lat_q" in done.out
    assert stored(root, run_of(done.out)).kind == "dftcheck"


def test_tt_init_check_workflows_and_pinout(run_cli, tmp_path, plugin_root):
    root = tmp_path / "chip"
    done = eda(run_cli, root, "tt", "init", "--pdk", "sky130", "--name", "demo")
    assert done.code == 0 and "Tiny Tapeout tile tt_um_demo on sky130A:" in done.out
    assert "eda/config.toml: pilot target added" in done.out
    again = eda(run_cli, root, "tt", "init", "--pdk", "sky130", "--name", "demo", "--json")
    data = json.loads(again.out)
    assert data["written"] == [] and data["config"] == "kept" and data["skipped"]
    text = eda(run_cli, root, "tt", "init", "--pdk", "sky130", "--name", "demo")
    assert "kept pilot/tt/info.yaml (exists)" in text.out and "pilot target kept" in text.out
    done = eda(run_cli, root, "tt", "check")
    assert done.code == 1 and "Project title cannot be empty" in done.out
    assert stored(root, run_of(done.out)).results["pdk"] == "sky130A"
    done = eda(run_cli, root, "tt", "workflows")
    assert done.code == 0 and "# --- .github/workflows/tt-test.yaml ---" in done.out
    assert not (root / ".github").exists()
    done = eda(run_cli, root, "tt", "workflows", "--write")
    assert "wrote .github/workflows/tt-gds.yaml" in done.out
    assert "tt-gds-action@ttsky27a" in (root / ".github/workflows/tt-gds.yaml").read_text()
    done = eda(run_cli, root, "tt", "workflows", "--json", "--pdk", "gf180")
    assert "ttgf26c" in json.loads(done.out)["files"][".github/workflows/tt-gds.yaml"]
    done = eda(run_cli, root, "tt", "pinout")
    assert done.code == 0 and done.out.startswith(
        "| Pin | Port | Block | Direction | Description |"
    )
    assert done.err == "", "the template's pinout is blank: nothing to match"
    info = root / "pilot/tt/info.yaml"
    info.write_text(
        info.read_text().replace('ui[0]: ""', 'ui[0]: "WAKE"').replace('uo[0]: ""', 'uo[0]: "X"')
    )
    ports = (
        "| Block | Port | Direction | Width | Protocol | Clock | Peer | Description |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "| BLK-host-if | wake | in | 1 | wire | async | external | Wake pin |\n"
    )
    write(root, "docs/architecture-and-plan/micro-architecture/microarch-spec.md", ports)
    done = eda(run_cli, root, "tt", "pinout")
    assert "| ui_in[0] | wake | BLK-host-if | in | WAKE |" in done.out
    assert "| uo_out[0] | ? | BLK-? | out | X |" in done.out
    assert done.err == (
        "npu-eda tt pinout: no external port of the Port table matches the pinout text of "
        "uo_out[0]: its Port is `?`, which the Pin table rules refuse; name a port of the Port "
        "table (Peer `external`) or ask for an ECO that adds one. clk, rst_n and ena are fixed "
        "Tiny Tapeout pins and need no Port-table row.\n"
    )
    (root / "pilot/tt/info.yaml").write_text("x: [1\n")
    done = eda(run_cli, root, "tt", "pinout")
    assert done.code == 1 and "unterminated flow sequence" in done.err
    (root / "pilot/tt/info.yaml").write_text("- 1\n")
    assert eda(run_cli, root, "tt", "pinout").code == 0
    (root / "pilot/tt/info.yaml").unlink()
    done = eda(run_cli, root, "tt", "pinout")
    assert done.code == 1 and "run npu-eda tt init" in done.err


def test_tt_pdk_comes_from_option_target_or_state(run_cli, tmp_path):
    root = tile(tmp_path / "chip")
    done = eda(run_cli, root, "tt", "check", "--pdk", "ihp", "--json")
    assert done.code == 0, done.out
    assert json.loads(done.out)["results"]["pdk"] == "ihp-sg13g2"
    write(root, "eda/config.toml", CONFIG.replace('pdk = "sky130A"', 'pdk = ""'))
    done = eda(run_cli, root, "tt", "check")
    assert done.code == 2 and "no Tiny Tapeout PDK" in done.err
    write(root, ".npu/state.json", json.dumps({"pdk": "gf180mcu"}))
    assert eda(run_cli, root, "tt", "check", "--no-record").code == 0
    write(root, ".npu/state.json", "not json")
    assert eda(run_cli, root, "tt", "check").code == 2
    write(root, ".npu/state.json", json.dumps([1]))
    assert eda(run_cli, root, "tt", "check").code == 2
    (root / "eda/config.toml").unlink()
    assert eda(run_cli, root, "tt", "workflows").code == 2


def test_tt_init_takes_the_top_module_name(run_cli, tmp_path):
    root = tmp_path / "chip"
    done = eda(run_cli, root, "tt", "init", "--pdk", "ihp", "--top", "tt_um_acme")
    assert done.code == 0 and "wrote pilot/tt/src/tt_um_acme.v" in done.out
    assert eda(run_cli, root, "tt", "init", "--pdk", "ihp", "--top", "a", "--name", "b").code == 2


def test_tt_init_errors(run_cli, tmp_path):
    root = tmp_path / "chip"
    done = eda(run_cli, root, "tt", "init", "--pdk", "tsmc16", "--name", "demo")
    assert done.code == 1 and "unknown PDK 'tsmc16'" in done.err
    done = eda(run_cli, root, "tt", "init", "--pdk", "sky130")
    assert done.code == 2


def test_import_runs_show_and_check(run_cli, tmp_path):
    root = tile(tmp_path / "chip")
    write(root, "ci/metrics.csv", "util,42\n")
    done = eda(
        run_cli,
        root,
        "import",
        "--tool",
        "tt-gds-action",
        "--file",
        "ci/metrics.csv",
        "--input",
        "pilot/tt/info.yaml",
        "--note",
        "ttsky27a run",
    )
    assert done.code == 0 and "Imported from tt-gds-action:" in done.out
    imported = run_of(done.out)
    assert (root / "eda/runs" / f"{imported}.json").is_file()
    assert (
        json.loads(
            eda(
                run_cli,
                root,
                "import",
                "--tool",
                "x",
                "--file",
                "ci/metrics.csv",
                "--no-record",
                "--json",
            ).out
        )["kind"]
        == "import"
    )
    done = eda(run_cli, root, "import", "--tool", "x", "--file", "ci/none.csv")
    assert done.code == 2 and "ci/none.csv is missing" in done.err
    assert eda(run_cli, root, "import", "--tool", "bad name", "--file", "x").code == 2
    check = run_of(eda(run_cli, root, "tt", "check").out)
    listing = eda(run_cli, root, "runs")
    assert "| Run | Kind | Target | Created | OK | Stale |" in listing.out
    assert f"| {check} | ttcheck | pilot |" in listing.out
    data = json.loads(eda(run_cli, root, "runs", "--kind", "ttcheck", "--json").out)
    assert [r["id"] for r in data["runs"]] == [check]
    shown = eda(run_cli, root, "show", check)
    assert "ttcheck run" in shown.out and "No errors." in shown.out
    assert json.loads(eda(run_cli, root, "show", check, "--json").out)["id"] == check
    assert eda(run_cli, root, "show", imported).out.startswith("Imported from tt-gds-action")
    write(root, "docs/design/tile-integration.md", PIN_DOC + f"\nEvidence: {check}.\n")
    assert f"{check} is stale: docs/design/tile-integration.md changed" in (
        eda(run_cli, root, "show", check).err
    )
    done = eda(run_cli, root, "check")
    assert done.code == 1 and f"{check}: stale: docs/design/tile-integration.md changed" in done.out
    check = run_of(eda(run_cli, root, "tt", "check").out)
    write(root, "docs/design/tile-integration.md", PIN_DOC + f"\nEvidence: {check}.\n")
    check = run_of(eda(run_cli, root, "tt", "check").out)
    write(root, "docs/verification/x.md", f"{check}\n")
    done = eda(run_cli, root, "check", check, "--json")
    assert done.code == 0 and json.loads(done.out)["runs"][0]["status"] == "ok"


def test_check_statuses(run_cli, tmp_path):
    root = tile(tmp_path / "chip")
    assert "no runs cited in docs/design or docs/verification/" in eda(run_cli, root, "check").out
    assert "no runs recorded in eda/runs/" in eda(run_cli, root, "runs").out
    bad = run_of(eda(run_cli, root, "tt", "check", "--pdk", "tsmc16").out)
    done = eda(run_cli, root, "check", bad, "RUN-0000000000")
    assert done.code == 1
    assert f"{bad}: failed (ttcheck run is not ok)" in done.out
    assert "RUN-0000000000: missing (eda/runs/RUN-0000000000.json)" in done.out
    path = root / runs.run_path(bad, runs.EDA_RUN_DIR)
    data = json.loads(path.read_text())
    data["engine_version"] = "0"
    record = runs.record_from_dict(
        {
            **data,
            "id": runs.run_id(data["kind"], data["engine"], "0", data["inputs"], data["params"]),
        }
    )
    old = runs.write_record(root, record)
    done = eda(run_cli, root, "check", record.id)
    assert "outdated: engine version 0, current 1" in done.out
    old.write_text("{")
    done = eda(run_cli, root, "check", record.id)
    assert f"{record.id}: invalid:" in done.out
    assert "invalid: eda/runs/" in eda(run_cli, root, "runs").out
    assert json.loads(eda(run_cli, root, "runs", "--json").out)["problems"]
    shown = eda(run_cli, root, "show", record.id)
    assert shown.code == 1 and "not valid JSON" in shown.err
    assert eda(run_cli, root, "show", "RUN-1111111111").code == 1
    perf = runs.new_record("kpi", "builtin", "3", {}, {}, True, {}, "2026-12-14T10:00:00Z")
    runs.write_record(root, perf)
    assert f"{perf.id}: ok (kpi)" in eda(run_cli, root, "check", perf.id).out
    (root / "docs/design").mkdir(parents=True, exist_ok=True)
    (root / "docs/design/bad.md").write_bytes(b"\xff")
    assert cli_eda.cited_runs(root) == ()


def test_show_renders_every_kind(run_cli, tmp_path):
    lint = runs.new_record(
        "lint",
        "npu-eda",
        "1",
        {},
        {},
        True,
        {
            "findings": [
                {
                    "tool": "verilator",
                    "rule": "WIDTH",
                    "severity": "warning",
                    "file": "a.v",
                    "line": 1,
                    "message": "m",
                    "waived_by": "WAIV-001",
                }
            ],
            "errors": 0,
            "warnings": 0,
            "waived": 1,
            "top": "t",
        },
        "now",
    )
    assert "| verilator | WIDTH | warning | a.v | 1 | m | WAIV-001 |" in cli_eda.render(lint)
    empty = runs.new_record(
        "lint",
        "npu-eda",
        "1",
        {},
        {"x": 1},
        True,
        {"findings": [], "errors": 0, "warnings": 0, "waived": 0, "top": "t"},
        "now",
    )
    assert "No findings." in cli_eda.render(empty)
    sim = runs.new_record(
        "sim",
        "npu-eda",
        "1",
        {},
        {},
        False,
        {
            "tests": [{"name": "t.py::a", "status": "fail", "sim_time_ns": 1.0, "seed": 3}],
            "passed": 0,
            "failed": 1,
            "skipped": 0,
            "vectors": ["model/vectors/a.jsonl"],
            "simulator": "icarus",
        },
        "now",
    )
    text = cli_eda.render(sim)
    assert "NOT OK" in text and "| t.py::a | fail | 1.0 | 3 |" in text and "Vectors:" in text
    dftrun = runs.new_record(
        "dftcheck",
        "npu-eda",
        "1",
        {},
        {},
        True,
        {
            "findings": [
                {
                    "rule": "latch",
                    "severity": "error",
                    "object": "q",
                    "message": "m",
                    "waived_by": None,
                }
            ],
            "errors": 1,
            "waived": 0,
            "flops_by_clock": {"clk": 2},
        },
        "now",
    )
    assert "| latch | q | m | — |" in cli_eda.render(dftrun)
    synth = runs.new_record(
        "synth",
        "npu-eda",
        "1",
        {},
        {},
        True,
        {
            "top": "t",
            "cells": {},
            "total_cells": 3,
            "flops": 1,
            "latches": 0,
            "blackboxes": [],
            "area_um2": 9.0,
            "area_method": "estimate",
            "tile_area_um2": None,
            "fill_pct": None,
            "fits": None,
        },
        "now",
    )
    assert "- area_um2: 9.0" in cli_eda.render(synth)
    tt_run = runs.new_record(
        "ttcheck",
        "npu-eda",
        "1",
        {},
        {},
        False,
        {"errors": ["Missing info.yaml file"], "pdk": "sky130A", "tiles": None, "top_module": None},
        "now",
    )
    assert "- Missing info.yaml file" in cli_eda.render(tt_run)
    imported = runs.new_record("import", "x", "external", {}, {}, True, {}, "now")
    assert cli_eda.render(imported).startswith("Imported from x:")


def test_os_errors_and_usage(run_cli, tmp_path, monkeypatch):
    root = make_project(tmp_path / "chip")
    assert eda(run_cli, root, "show", "nope").code == 2
    assert run_cli(cli_eda.main, ["--help"]).code == 0

    def boom(*_args):
        raise OSError("disk full")

    monkeypatch.setattr(cli_eda.tt, "run_ttcheck", boom)
    done = eda(run_cli, root, "tt", "check", "--pdk", "sky130")
    assert done.code == 1 and "npu-eda tt check: disk full" in done.err


def test_broken_pipe_ends_quietly(tmp_path, monkeypatch):
    class Closed(io.StringIO):
        def write(self, text):
            raise BrokenPipeError(32, "Broken pipe")

    root = make_project(tmp_path / "chip")
    bundle = Io(
        io.StringIO(), Closed(), io.StringIO(), {"PATH": ""}, str(root), lambda: "now", tmp_path
    )
    with pytest.raises(BrokenPipeError):
        cli_eda.main(["doctor", "--project-dir", str(root)], bundle)
    err = io.StringIO()
    bundle = Io(io.StringIO(), Closed(), err, {"PATH": ""}, str(root), lambda: "now", tmp_path)
    code = guarded(
        cli_eda.main, ["doctor", "--project-dir", str(root)], bundle, silence=lambda: None
    )
    assert code == 141 and err.getvalue() == ""


def test_entry_point_and_launcher(monkeypatch, plugin_root):
    calls = []
    monkeypatch.setattr(entry, "launch", lambda loader, *a: calls.append(loader().__module__) or 0)
    monkeypatch.setattr(sys, "argv", ["npu-eda", "--help"])
    assert entry.eda() == 0
    assert calls == ["npu_harness.cli_eda"]
    import subprocess

    launcher = plugin_root / "scripts" / "cli" / "npu-eda"
    done = subprocess.run([str(launcher), "--help"], capture_output=True, text=True, check=False)
    assert done.returncode == 0 and "dftcheck" in done.stdout


def test_mcp_command_serves_until_stdin_closes(tmp_path):
    out = io.StringIO()
    request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}) + "\n"
    bundle = Io(
        io.StringIO(request), out, io.StringIO(), {}, str(tmp_path), lambda: "now", tmp_path
    )
    assert cli_eda.main(["mcp"], bundle) == 0
    assert json.loads(out.getvalue())["result"] == {}


def test_eda_tools_run_inside_the_project(tmp_path):
    stub(tmp_path / "bin", "yosys", "print(os.getcwd())\n")
    box = et.toolbox({"PATH": str(tmp_path / "bin")}, None)
    assert box.find("yosys")
    assert INFO and INFO_MD
