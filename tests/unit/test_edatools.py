"""Tests for npu_harness.edatools: finding, versioning and running the EDA tools."""

from __future__ import annotations

import os

import pytest

from npu_harness import edatools as et
from tests.edakit import printing_stub, stub


def test_engine_identity():
    assert et.ENGINE == "npu-eda"
    assert et.ENGINE_VERSION == "1"


def test_search_dirs_order_path_then_home_env_then_config(tmp_path):
    env = {"PATH": os.pathsep.join(["/a", "", "/b"]), "NPU_EDA_HOME": "/suite"}
    assert et.search_dirs(env, "/cfg") == ("/a", "/b", "/suite/bin", "/cfg/bin")
    assert et.search_dirs({}, None) == ()
    assert et.search_dirs({"NPU_EDA_HOME": ""}, "") == ()


def test_locate_prefers_path_then_npu_eda_home_then_config_home(tmp_path):
    first = printing_stub(tmp_path / "p", "yosys")
    home = printing_stub(tmp_path / "suite" / "bin", "yosys")
    config = printing_stub(tmp_path / "cfg" / "bin", "sby")
    env = {"PATH": str(tmp_path / "p"), "NPU_EDA_HOME": str(tmp_path / "suite")}
    assert et.locate("yosys", env, str(tmp_path / "cfg")) == str(first)
    assert et.locate("yosys", {"NPU_EDA_HOME": str(tmp_path / "suite")}, None) == str(home)
    assert et.locate("sby", env, str(tmp_path / "cfg")) == str(config)
    assert et.locate("eqy", env, str(tmp_path / "cfg")) is None


def test_locate_skips_files_that_are_not_executable(tmp_path):
    (tmp_path / "yosys").write_text("x")
    assert et.locate("yosys", {"PATH": str(tmp_path)}, None) is None


def test_tool_path_appends_the_eda_folders(tmp_path):
    env = {"PATH": "/usr/bin", "NPU_EDA_HOME": "/suite"}
    assert et.tool_path(env, "/cfg") == os.pathsep.join(["/usr/bin", "/suite/bin", "/cfg/bin"])
    assert et.tool_path({}, None) == ""


def test_version_line_is_the_first_non_blank_line():
    assert et.version_line("\n  Yosys 0.72 (git)\nmore") == "Yosys 0.72 (git)"
    assert et.version_line("   \n") == ""


def test_run_captures_streams_codes_and_timeouts(tmp_path):
    tool = printing_stub(tmp_path, "t", out="hello\n", err="warn\n", code=3)
    done = et.run([str(tool)], tmp_path, {"PATH": ""}, 30)
    assert (done.code, done.stdout, done.stderr, done.timed_out) == (3, "hello\n", "warn\n", False)
    assert done.output == "hello\nwarn\n"
    slow = stub(tmp_path, "slow", "import time\ntime.sleep(5)\n")
    late = et.run([str(slow)], tmp_path, {}, 0.2)
    assert late.timed_out and late.code == -1
    assert et.run([str(tmp_path / "missing")], tmp_path, {}, 5) is None


def test_toolbox_finds_requires_and_reports_versions(tmp_path):
    printing_stub(tmp_path / "bin", "yosys", out="Yosys 0.72+25 (git sha1 x)\n")
    printing_stub(tmp_path / "bin", "iverilog", err="", out="", code=1)
    box = et.toolbox({"PATH": "/usr/bin", "NPU_EDA_HOME": str(tmp_path)}, None)
    assert box.find("yosys") == str(tmp_path / "bin" / "yosys")
    assert box.require("yosys") == str(tmp_path / "bin" / "yosys")
    assert box.version("yosys") == "Yosys 0.72+25 (git sha1 x)"
    assert box.version("iverilog") == "unknown"
    assert box.version("verilator") == "unknown"
    assert box.env["PATH"].endswith(str(tmp_path / "bin"))
    with pytest.raises(et.MissingTool) as caught:
        box.require("verilator")
    assert str(caught.value) == "verilator not found; see npu-eda doctor"
    assert caught.value.tool == "verilator"


def test_version_of_a_tool_that_times_out_is_unknown(tmp_path):
    slow = stub(tmp_path / "bin", "sby", "import time\ntime.sleep(5)\n")
    box = et.toolbox({"PATH": str(slow.parent)}, None, timeout=0.2)
    assert box.version("sby") == "unknown"


def test_doctor_reports_every_tool_and_the_verdict(tmp_path):
    printing_stub(tmp_path / "bin", "iverilog", out="Icarus Verilog version 14.0\n")
    printing_stub(tmp_path / "bin", "yosys", out="Yosys 0.72\n")
    printing_stub(tmp_path / "bin", "cocotb-config", out="2.1.0\n")
    box = et.toolbox({"PATH": str(tmp_path / "bin")}, None)
    rows = et.doctor(box)
    names = [row.name for row in rows]
    assert names == [spec.name for spec in et.DOCTOR_TOOLS]
    by_name = {row.name: row for row in rows}
    assert by_name["iverilog"].version == "Icarus Verilog version 14.0"
    assert by_name["verilator"].path is None and by_name["verilator"].version is None
    assert et.doctor_problems(rows) == ()
    assert et.doctor_row_dict(by_name["yosys"]) == {
        "name": "yosys",
        "path": str(tmp_path / "bin" / "yosys"),
        "version": "Yosys 0.72",
        "need": "required",
        "role": by_name["yosys"].role,
    }


def test_doctor_problems_name_each_missing_requirement():
    empty = et.doctor(et.toolbox({"PATH": ""}, None))
    assert et.doctor_problems(empty) == (
        "Icarus Verilog (iverilog) or Verilator (verilator) is missing",
        "yosys is missing",
        "cocotb-config is missing",
    )


def test_excerpt_keeps_the_first_non_blank_lines():
    assert et.excerpt("\n a \n\nb\nc\n", lines=2) == " a\nb"
    assert et.excerpt("") == ""
    assert et.excerpt("a\nb\nc\n", lines=2, tail=True) == "b\nc"


def test_project_file_relative_inside_unchanged_outside():
    assert et.project_file("rtl/a.v", "/p") == "rtl/a.v"
    assert et.project_file("/p/rtl/a.v", "/p") == "rtl/a.v"
    assert et.project_file("/q/a.v", "/p") == "/q/a.v"
