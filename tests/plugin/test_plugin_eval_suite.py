"""The `claude plugin eval` suite in evals/plugin/ stays well formed and in step with the plugin."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from npu_harness.mcp_source import TOOLS

ROOT = Path(__file__).resolve().parents[2]
SUITE = ROOT / "evals" / "plugin"
CASES = sorted(SUITE.glob("*/case.yaml"))
GRADER_OPTIONS = {
    "regex": {"pattern", "flags", "match", "target"},
    "tool_used": {"tool", "input_match", "min", "max"},
    "tool_order": {"before", "after"},
    "file_exists": {"path", "exists"},
    "llm": {"criteria", "focus"},
}
COMMON = {"name", "type", "weight", "arm"}
MCP_TOOL = re.compile(r"mcp__plugin_npu_sources__([a-z_]+)")


def load(path):
    """Parse one case file."""
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_the_suite_covers_reading_downloading_the_command_and_a_negative_case():
    """Four cases: a URL, a local PDF, /npu:sources and an unrelated question."""
    assert [path.parent.name for path in CASES] == [
        "datasheet-from-url",
        "local-datasheet-question",
        "sources-command-fetch",
        "unrelated-question",
    ]


@pytest.mark.parametrize("path", CASES, ids=lambda path: path.parent.name)
def test_each_case_has_the_fields_the_runner_needs(path):
    """Each case has schema 1.1, its folder's name, a prompt, limits and unique graders."""
    case = load(path)
    assert case["schema_version"] == "1.1"
    assert case["name"] == path.parent.name
    assert case["description"] and case["expected_outcome"]
    execution = case["execution"]
    assert execution["prompt"].strip()
    assert 1 <= execution["max_turns"] <= 200 and execution["timeout_seconds"] <= 3600
    assert {"Read", "Skill"} <= set(execution["allowed_tools"])
    names = [grader["name"] for grader in case["graders"]]
    assert len(names) == len(set(names))


@pytest.mark.parametrize("path", CASES, ids=lambda path: path.parent.name)
def test_graders_use_known_types_options_and_valid_patterns(path):
    """Every grader has a known type, only its own options, and regexes that compile."""
    for grader in load(path)["graders"]:
        allowed = GRADER_OPTIONS[grader["type"]] | COMMON
        assert set(grader) <= allowed, (grader["name"], set(grader) - allowed)
        assert grader.get("arm", "both") in {"both", "with-only"}
        for key in ("pattern", "input_match"):
            if key in grader:
                re.compile(grader[key])


@pytest.mark.parametrize("path", CASES, ids=lambda path: path.parent.name)
def test_file_graders_have_a_tool_that_can_write_files(path):
    """A file_exists grader needs Bash, Write or a source-pack tool in allowed_tools."""
    case = load(path)
    if any(grader["type"] == "file_exists" for grader in case["graders"]):
        tools = set(case["execution"]["allowed_tools"])
        assert tools & {"Bash", "Write", "mcp__plugin_npu_sources__fetch"}


def test_cases_name_only_tools_the_source_server_offers():
    """Every source-pack MCP tool named in the suite exists in the server."""
    named = {match for path in CASES for match in MCP_TOOL.findall(path.read_text())}
    assert named and named <= set(TOOLS)


def test_every_case_guards_against_installing_software_or_firing_needlessly():
    """Positive cases forbid installs; the negative case forbids the new skills."""
    for path in CASES:
        graders = load(path)["graders"]
        guards = [g for g in graders if g["type"] == "tool_used" and g.get("max") == 0]
        assert guards and all(g["arm"] == "both" for g in guards), path.parent.name


@pytest.mark.skipif(shutil.which("bash") is None or shutil.which("base64") is None, reason="bash")
def test_the_scaffold_rebuilds_the_fixture_pdf(tmp_path):
    """local-datasheet-question's scaffold writes the LIR-32 fixture byte for byte."""
    script = SUITE / "local-datasheet-question" / "scaffold.sh"
    case = load(SUITE / "local-datasheet-question" / "case.yaml")
    assert case["context"]["scaffold_script"] == script.name
    subprocess.run(["bash", str(script)], cwd=tmp_path, check=True)
    built = (tmp_path / "datasheets" / "lir32.pdf").read_bytes()
    assert built == (ROOT / "tests" / "fixtures" / "pdf" / "reportlab-datasheet.pdf").read_bytes()
