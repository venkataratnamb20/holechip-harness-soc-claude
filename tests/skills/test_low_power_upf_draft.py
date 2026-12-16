"""Unit and property tests for skills/low-power-upf/scripts/upf_draft.py.

They pin the Power-domain table parser, the rules of phase2-contract §4.2
(unique domains, one always-on domain at least, isolation and retention on
every switchable domain, a block in one domain only), the UPF renderer
(every domain declared, switches, isolation and retention named with
``-domain``) and the CLI.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "skills" / "low-power-upf" / "scripts" / "upf_draft.py"

HEADER = (
    "| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |"
)
DELIM = "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"


def _load():
    """Load the script as a module without making skills/ a package."""
    spec = importlib.util.spec_from_file_location("npu_skill_upf_draft", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


up = _load()


def doc(*rows: str) -> str:
    """Build a Markdown document holding one Power-domain table."""
    return "\n".join(["# Power intent", "", HEADER, DELIM, *rows, ""])


AON = (
    "| PD_AON | VDD | 1.8 [S1] | D0-active, D0-idle, D3hot-retention | No | — | — "
    "| BLK-host-if, BLK-ctrl | REQ-PWR-003 |"
)
CORE = (
    "| PD_CORE | VDD_CORE | 1.8 [S1] | D0-active, D0-idle | Yes | clamp 0 on outputs "
    "| SRAM contents | BLK-mac-array, BLK-sram | REQ-PWR-003, REQ-MEM-004 |"
)
GOOD = doc(AON, CORE)


def rules(report) -> list[str]:
    """Sorted rule IDs of a report's findings (every finding is an error)."""
    return sorted(f.rule for f in report.findings)


# ------------------------------------------------------------------ parsing


@pytest.mark.parametrize(
    ("line", "expected"),
    [("| a | b |", ("a", "b")), ("a | b", ("a", "b")), ("| a \\| b |", ("a | b",))],
)
def test_split_row(line, expected):
    assert up.split_row(line) == expected


def test_find_rows_skips_code_and_comments():
    text = "\n".join(
        ["~~~", HEADER, DELIM, CORE, "~~~", "<!-- one line comment -->", "<!--", "x", "-->"]
    )
    assert up.find_rows(text + "\n" + GOOD) != ()
    assert up.find_rows(text) == ()


def test_good_table_parses():
    report = up.analyse(GOOD)
    assert report.findings == ()
    aon, core = report.domains
    assert aon.name == "PD_AON" and not aon.switchable and aon.voltage == 1.8
    assert core.states == ("D0-active", "D0-idle")
    assert core.blocks == ("BLK-mac-array", "BLK-sram")
    assert report.top == aon


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("clamp 0 on outputs", "0"),
        ("clamp-1 on outputs", "1"),
        ("clamp to high", "1"),
        ("clamp_1", "1"),
        ("isolation cells, latch last value", "0"),
    ],
)
def test_clamp_value(cell, expected):
    assert up.clamp_value(cell) == expected


@pytest.mark.parametrize(
    ("cell", "expected"),
    [("SRAM contents", True), ("none (weights reload)", False), ("None", False)],
)
def test_retains(cell, expected):
    assert up.retains(cell) is expected


def test_instance_name():
    assert up.instance_name("BLK-mac-array") == "u_mac_array"


# ------------------------------------------------------------------ rules


def test_missing_and_empty_tables():
    assert rules(up.analyse("# none\n")) == ["missing-table"]
    assert rules(up.analyse(doc())) == ["empty-table"]


@pytest.mark.parametrize(
    ("row", "rule"),
    [
        ("| PD-X | VDD | 1.8 | D0 | No | — | — | BLK-a | — |", "domain-name"),
        ("| PD_X | V-DD | 1.8 | D0 | No | — | — | BLK-a | — |", "supply"),
        ("| PD_X | VDD | high | D0 | No | — | — | BLK-a | — |", "voltage"),
        ("| PD_X | VDD | 0 | D0 | No | — | — | BLK-a | — |", "voltage"),
        ("| PD_X | VDD | 1.8 | D0 | Maybe | — | — | BLK-a | — |", "switchable"),
        ("| PD_X | VDD | 1.8 | — | No | — | — | BLK-a | — |", "required"),
        ("| PD_X | VDD | 1.8 | , | No | — | — | BLK-a | — |", "states"),
        ("| PD_X | VDD | 1.8 | D0 | No | — | — | ctrl | — |", "blocks"),
        ("| PD_X | VDD | 1.8 | D0 | No | — | — | BLK-a | PWR-1 |", "req"),
        ("| PD_X | VDD | 1.8 | D0 | No | — | — | BLK-a | TBD |", "placeholder"),
        ("| PD_X | VDD | 1.8 | D0 | No | — | — |  | — |", "required"),
        ("| PD_X | VDD | 1.8 | D0 | No |", "row-width"),
    ],
)
def test_cell_rules(row, rule):
    assert rule in rules(up.analyse(doc(row)))


def test_table_rules():
    report = up.analyse(
        doc(
            AON,
            "| PD_AON | VDD | 1.8 | D0 | No | — | — | BLK-x | — |",
            "| PD_SW | VDD_SW | 1.8 | D0 | Yes | — | — | BLK-ctrl | — |",
        )
    )
    assert rules(report) == ["block-twice", "duplicate-domain", "isolation", "retention"]


def test_needs_an_always_on_domain():
    report = up.analyse(doc(CORE))
    assert rules(report) == ["always-on"]
    assert report.top is None


def test_render_text_summary():
    text = up.render_text(up.analyse(doc(CORE)), "power-intent.md")
    assert "power-intent.md:0: error: [always-on]" in text
    assert text.endswith("1 domain, 1 error.")


# ------------------------------------------------------------------ UPF


def test_render_upf_names_every_domain_switch_isolation_and_retention():
    text = up.render_upf(up.analyse(GOOD), "docs/x/power-intent.md")
    assert text.startswith("# UPF draft generated by skills/low-power-upf/scripts/upf_draft.py")
    assert "upf_version 2.1" in text
    assert "create_power_domain PD_AON -include_scope" in text
    assert "create_power_domain PD_CORE -elements {u_mac_array u_sram}" in text
    assert "create_supply_port VDD" in text and "create_supply_port VDD_CORE" not in text
    assert "create_supply_net VDD_CORE" in text
    assert re.search(r"create_power_switch sw_PD_CORE -domain PD_CORE .*\{vin VDD\}", text)
    assert "set_domain_supply_net PD_CORE -primary_power_net VDD_CORE" in text
    assert "set_isolation iso_PD_CORE -domain PD_CORE" in text and "-clamp_value 0" in text
    assert "set_retention ret_PD_CORE -domain PD_CORE -retention_power_net VDD" in text
    assert "set_retention_control ret_PD_CORE -domain PD_CORE" in text
    assert "# PD_CORE is on in: D0-active, D0-idle" in text
    assert up.declared_domains(text) == ("PD_AON", "PD_CORE")


def test_render_upf_retention_none_and_second_always_on_domain():
    report = up.analyse(
        doc(
            AON,
            "| PD_IO | VDDIO | 3.3 [S2] | D0-active | No | — | — | BLK-pads | — |",
            "| PD_NPU | VDD_NPU | 1.8 | D0-active | Yes | clamp 1 | none (reload) | BLK-mac | — |",
        )
    )
    assert report.findings == ()
    text = up.render_upf(report, "p.md")
    assert "create_supply_port VDDIO" in text
    assert "create_power_domain PD_IO -elements {u_pads}" in text
    assert "-clamp_value 1" in text
    # Retention `none`: a comment only, no empty retention strategy that tools reject.
    assert "# Retention: none (reload)" in text
    assert "set_retention ret_PD_NPU" not in text and "-elements {}" not in text
    assert "set_retention_control ret_PD_NPU" not in text
    assert "set_isolation iso_PD_NPU -domain PD_NPU" in text


def test_declared_domains_ignores_comments():
    upf = (
        "# create_power_domain HIDDEN\n"
        "create_power_domain A -include_scope\n"
        "  create_power_domain B\n"
    )
    assert up.declared_domains(upf) == ("A", "B")


# ------------------------------------------------------------------ properties

_names = st.lists(
    st.from_regex(r"PD_[A-Z][A-Z0-9]{0,5}", fullmatch=True), min_size=1, max_size=5, unique=True
)


@given(names=_names, switch=st.lists(st.booleans(), min_size=5, max_size=5))
def test_every_domain_appears_in_the_upf(names, switch):
    lines = []
    for index, name in enumerate(names):
        switchable = index > 0 and switch[index]
        iso, ret = ("clamp 0", "state flops") if switchable else ("—", "—")
        lines.append(
            f"| {name} | VDD_{index} | 1.0 | D0-active | {'Yes' if switchable else 'No'} | {iso} "
            f"| {ret} | BLK-b{index} | — |"
        )
    report = up.analyse(doc(*lines))
    assert report.findings == ()
    text = up.render_upf(report, "p.md")
    assert up.declared_domains(text) == tuple(names)
    for index, name in enumerate(names):
        if index > 0 and switch[index]:
            assert f"set_isolation iso_{name} -domain {name}" in text
            assert f"set_retention ret_{name} -domain {name}" in text


# ------------------------------------------------------------------ CLI


def _project(tmp_path: Path, text: str) -> Path:
    path = tmp_path / up.DEFAULT_PATH
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_cli_writes_the_upf(tmp_path, capsys):
    _project(tmp_path, GOOD)
    assert up.main(["--project-dir", str(tmp_path)]) == 0
    assert "Wrote constraints/upf/top.upf" in capsys.readouterr().out
    written = (tmp_path / "constraints" / "upf" / "top.upf").read_text(encoding="utf-8")
    assert up.declared_domains(written) == ("PD_AON", "PD_CORE")


def test_cli_check_json_and_custom_out(tmp_path, capsys):
    _project(tmp_path, GOOD)
    assert up.main(["--project-dir", str(tmp_path), "--check"]) == 0
    assert not (tmp_path / "constraints").exists()
    assert "2 domains, 0 errors." in capsys.readouterr().out
    assert up.main(["--project-dir", str(tmp_path), "--out", "x/power.upf", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {
        "path": up.DEFAULT_PATH,
        "ok": True,
        "domains": ["PD_AON", "PD_CORE"],
        "findings": [],
        "written": "x/power.upf",
    }


def test_cli_errors_and_usage(tmp_path, capsys):
    _project(tmp_path, doc(CORE))
    assert up.main(["--project-dir", str(tmp_path)]) == 1
    assert not (tmp_path / "constraints").exists()
    other = tmp_path / "missing.md"
    assert up.main([str(other)]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_cli_runs_as_a_script(tmp_path):
    path = _project(tmp_path, GOOD)
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), str(path), "--check", "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["written"] is None
