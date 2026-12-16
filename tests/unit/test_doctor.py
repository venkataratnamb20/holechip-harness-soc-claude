"""Tests for the tool doctor and toolchain lock (npu_harness.doctor)."""

from __future__ import annotations

import tomllib

import pytest

from npu_harness import doctor

NOW = "2026-12-14T10:00:00Z"


def fake_which(found: set[str]):
    return lambda name: f"/usr/bin/{name}" if name in found else None


def fake_run(outputs: dict[str, str]):
    def run(argv):
        return outputs.get(argv[0], "")

    return run


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("git version 2.43.0", "2.43.0"),
        ("Yosys 0.40+25 (git sha1 abc)", "0.40"),
        ("Docker version 27.1.1, build x", "27.1.1"),
        ("weird output", "weird output"),
        ("", ""),
    ],
)
def test_parse_version(text, expected):
    assert doctor.parse_version(text) == expected


def test_version_tuple():
    assert doctor.version_tuple("3.11.4") == (3, 11, 4)
    assert doctor.version_tuple("3.13.0rc1") == (3, 13, 0)
    assert doctor.version_tuple("x") == ()


def test_probe_tools_all_found():
    statuses = doctor.probe_tools(
        fake_which({"git", "docker", "verilator", "yosys", "klayout", "openroad"}),
        fake_run({"/usr/bin/git": "git version 2.43.0", "/usr/bin/yosys": "Yosys 0.40"}),
        "3.13.1",
        "/usr/bin/python3",
    )
    by_name = {s.name: s for s in statuses}
    assert by_name["python"] == doctor.ToolStatus(
        "python", True, True, "3.13.1", "/usr/bin/python3"
    )
    assert by_name["git"].version == "2.43.0"
    assert by_name["yosys"].version == "0.40"
    ok, lines = doctor.evaluate(statuses)
    assert ok
    assert all(line.startswith("✓") for line in lines)


def test_probe_tools_missing_optional_is_a_warning():
    statuses = doctor.probe_tools(fake_which({"git"}), fake_run({}), "3.11.0", "/py")
    ok, lines = doctor.evaluate(statuses)
    assert ok
    assert any(line.startswith("! docker") for line in lines)


def test_missing_git_or_old_python_fails():
    statuses = doctor.probe_tools(fake_which(set()), fake_run({}), "3.10.9", "/py")
    ok, lines = doctor.evaluate(statuses)
    assert not ok
    assert any(line.startswith("✗ python") and "3.11" in line for line in lines)
    assert any(line.startswith("✗ git") for line in lines)


def test_render_and_check_lock_round_trip():
    statuses = doctor.probe_tools(fake_which({"git"}), fake_run({}), "3.12.2", "/py")
    text = doctor.render_lock(statuses, NOW)
    data = tomllib.loads(text)
    assert data["generated_at"] == NOW
    assert data["tools"]["python"]["version"] == "3.12.2"
    assert data["tools"]["docker"]["found"] is False
    assert doctor.check_lock(text) == (True, "toolchain.lock OK: python 3.12.2, git found")


@pytest.mark.parametrize(
    ("text", "fragment"),
    [
        ("not = [toml", "not valid TOML"),
        ("schema_version = 1\n", "no [tools] table"),
        ('[tools.python]\nfound = true\nversion = "3.10.0"\n', "python 3.10.0 < 3.11"),
        ('[tools.python]\nfound = true\nversion = "3.12.0"\n', "git not found"),
        (
            '[tools.python]\nfound = true\nversion = "3.12.0"\n[tools.git]\nfound = false\n',
            "git not found",
        ),
        ('[tools]\npython = "x"\n[tools.git]\nfound = true\n', "python not found"),
    ],
)
def test_check_lock_failures(text, fragment):
    ok, detail = doctor.check_lock(text)
    assert not ok
    assert fragment in detail


def test_run_command_handles_missing_binary_and_success():
    assert doctor.run_command(["definitely-not-a-binary-xyz"]) == ""
    assert "hello" in doctor.run_command(["python3", "-c", "print('hello')"])


def test_status_dicts():
    statuses = doctor.probe_tools(fake_which({"git"}), fake_run({}), "3.12.0", "/py")
    data = doctor.statuses_to_dicts(statuses)
    assert data[0] == {
        "name": "python",
        "required": True,
        "found": True,
        "version": "3.12.0",
        "path": "/py",
    }


# ---------------------------------------------------------------- round 2: pilot profiles


def test_tool_profiles_follow_the_pilot():
    assert doctor.tool_profile("fpga") == "fpga"
    assert doctor.tool_profile("open-shuttle") == "asic-shuttle"
    assert doctor.tool_profile("commercial-shuttle") == "asic-shuttle"
    assert doctor.tool_profile("none") == "asic-shuttle"
    fpga = [spec.name for spec in doctor.TOOL_PROFILES["fpga"]]
    assert fpga == [
        "git",
        "docker",
        "verilator",
        "yosys",
        "nextpnr-ecp5",
        "nextpnr-ice40",
        "openFPGALoader",
        "icepack",
    ]
    asic = [spec.name for spec in doctor.TOOL_PROFILES["asic-shuttle"]]
    assert asic == ["git", "docker", "verilator", "yosys", "klayout", "openroad"]
    assert doctor.TOOL_PROFILES["asic-shuttle"] == doctor.TOOLS


def test_probe_tools_uses_the_profile_and_the_lock_records_it():
    statuses = doctor.probe_tools(
        fake_which({"git", "icepack"}), fake_run({}), "3.12.0", "/py", "fpga"
    )
    by_name = {s.name: s for s in statuses}
    assert by_name["icepack"].found and not by_name["nextpnr-ecp5"].found
    ok, lines = doctor.evaluate(statuses)
    assert ok and "! openFPGALoader: not found (optional, needed in later stages)" in lines
    lock = doctor.render_lock(statuses, NOW, "fpga")
    assert 'profile = "fpga"' in lock
    assert doctor.check_lock(lock)[0]


# ---------------------------------------------------------------- phase 2: optional stage-2 tools


def test_stage2_tools_are_optional_and_kept_out_of_the_profiles():
    names = [tool.name for tool in doctor.STAGE2_TOOLS]
    assert names == [
        "ruff",
        "pytest",
        "verilator",
        "verible-verilog-lint",
        "peakrdl",
        "timeloop-model",
        "zigzag",
        "scalesim",
    ]
    for specs in doctor.TOOL_PROFILES.values():
        assert not {spec.name for spec in specs} & (set(names) - {"verilator"})


def test_probe_stage2_finds_programs_and_modules():
    statuses = doctor.probe_stage2(
        lambda name: f"/bin/{name}" if name in {"ruff", "peakrdl"} else None,
        lambda name: name == "pytest",
    )
    found = {s.name: (s.found, s.path, s.required) for s in statuses}
    assert found["ruff"] == (True, "/bin/ruff", False)
    assert found["pytest"] == (True, "python module", False)
    assert found["zigzag"] == (False, "", False)
    assert found["verilator"] == (False, "", False)
    lines = doctor.stage2_lines(statuses)
    assert lines[0] == "✓ ruff (/bin/ruff): hook 8: lint the golden model"
    assert lines[1].startswith("✓ pytest (python module): hook 8")
    assert "! zigzag: not found (optional, design-space exploration engine" in lines[6]
    ok, _ = doctor.evaluate(statuses)
    assert ok


def test_stage2_lines_without_a_known_purpose():
    unknown = doctor.ToolStatus("other", False, False, "", "")
    known = doctor.ToolStatus("other", False, True, "", "/x")
    assert doctor.stage2_lines((unknown, known), ()) == (
        "! other: not found (optional, stage 2)",
        "✓ other (/x)",
    )
