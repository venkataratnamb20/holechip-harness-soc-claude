"""Tests for supply notes, the ground net and analog ports in upf_draft.py.

They pin three plugin defects found while reworking the examples for 0.6.0:

* smart-camera-soc P3: a switchable domain whose rail a PMIC switches outside
  the die is written ``VDD_CORE (PMIC-switched)`` in the Supply cell (also
  ``(off-chip)`` or ``(external)``): it gets its own supply port and net and no
  ``create_power_switch``, and keeps its isolation and retention; an on-die
  switch fed from such a rail is written ``VDD_NPU (from VDD_CORE)``;
* smart-camera-soc P4: ``--ground VGND`` names the ground net (default ``VSS``);
* secure-iot-mcu R2-05: ``analog: BLK-<id>/<port>`` leaves an analog port
  without an isolation cell (``-no_isolation``), which still does not isolate
  its domain for npu-lint or G4;

and that a table without any of them drafts the same bytes as plugin 0.6.0
(a frozen copy of its script in ``tests/fixtures/upf``).
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from npu_harness import checks, lint
from tests import phase2kit

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "skills" / "low-power-upf" / "scripts" / "upf_draft.py"
FROZEN = REPO / "tests" / "fixtures" / "upf" / "upf_draft_v0_6_0.py"
HEADER = (
    "| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |"
)
PILOT_HEADER = HEADER.replace("| Domain |", "| Pilot domain |")
DELIM = "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"


def _load(name: str, path: Path):
    """Load a script as a module once (shared name with the other upf_draft tests)."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


up = _load("npu_skill_upf_draft", SCRIPT)
old = _load("npu_skill_upf_draft_v0_6_0", FROZEN)


def doc(*rows: str, pilot: tuple[str, ...] = ()) -> str:
    """A power-intent document with a Power-domain table and an optional pilot table."""
    lines = ["# Power intent", "", HEADER, DELIM, *rows, ""]
    if pilot:
        lines += ["## 4. Pilot die", "", PILOT_HEADER, DELIM, *pilot, ""]
    return "\n".join(lines)


def rules(findings) -> list[str]:
    """Sorted rule names of some findings."""
    return sorted(f.rule for f in findings)


def draft(text: str, **kwargs) -> str:
    """Analyse an error-free document and render its UPF."""
    report = up.analyse(text)
    assert report.errors == (), [f.message for f in report.errors]
    return up.render_upf(report, "p.md", **kwargs)


def commands(upf: str) -> list[str]:
    """The non-comment, non-blank lines of a UPF text."""
    return [line for line in upf.splitlines() if line.strip() and not line.startswith("#")]


def switches(upf: str) -> list[str]:
    """The ``create_power_switch`` commands of a UPF text."""
    return [line for line in commands(upf) if line.startswith("create_power_switch")]


AON = "| PD_AON | VDD_AON | 0.8 | Active, Idle, Standby, Off | No | — | — | BLK-aon | — |"
DDRIO = "| PD_DDRIO | VDD_DDR | 1.35 | Active, Idle, Standby | No | — | — | BLK-ddr-io | — |"
SOC = (
    "| PD_SOC | VDD_CORE (PMIC-switched) | 0.8 | Active, Idle | Yes | clamp 0 on every output; "
    "io-retention@VDD_DDR: BLK-ddr/pad_cke, BLK-ddr/pad_reset_n | none: context saved to DRAM "
    "| BLK-cpu, BLK-ddr | — |"
)
MEDIA = (
    "| PD_MEDIA | VDD_MEDIA (from VDD_CORE) | 0.8 | Active, Idle | Yes | clamp 0 "
    "| none: re-programmed on resume | BLK-isp | — |"
)
NPU = (
    "| PD_NPU | VDD_NPU (from VDD_CORE) | 0.8 | Active, Idle | Yes | clamp 0 "
    "| none: reloaded from DRAM | BLK-npu | — |"
)
CAMERA = doc(AON, DDRIO, SOC, MEDIA, NPU)


# ------------------------------------------------------------------ Supply cell


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("VDD_CORE", ("VDD_CORE", False, "", ())),
        ("VDD_CORE (PMIC-switched)", ("VDD_CORE", True, "", ())),
        ("VDD_CORE (pmic switched)", ("VDD_CORE", True, "", ())),
        ("VDD_CORE (PMIC)", ("VDD_CORE", True, "", ())),
        ("VDD_CORE (off-chip)", ("VDD_CORE", True, "", ())),
        ("VDD_CORE(Off chip switched)", ("VDD_CORE", True, "", ())),
        ("VDD_CORE (switched off-chip)", ("VDD_CORE", True, "", ())),
        ("VDD_CORE (external)", ("VDD_CORE", True, "", ())),
        ("VDD_CORE (externally switched)", ("VDD_CORE", True, "", ())),
        ("VDD_NPU (from VDD_CORE)", ("VDD_NPU", False, "VDD_CORE", ())),
        ("VDD_NPU ( Switched  from VDD_CORE )", ("VDD_NPU", False, "VDD_CORE", ())),
    ],
)
def test_parse_supply(cell, expected):
    assert up.parse_supply(cell) == expected


@pytest.mark.parametrize(
    ("cell", "needle"),
    [
        ("V-DD", "'V-DD' not a net name"),
        ("VDD (PMIC", "'VDD (PMIC' not a net name"),
        ("VDD ()", "'()' is not a supply note"),
        ("VDD (on the PMIC core rail)", "'(on the PMIC core rail)' is not a supply note"),
        ("VDD (from V-X)", "'V-X' is not a net name"),
        ("VDD (from)", "is not a supply note"),
    ],
)
def test_parse_supply_problems(cell, needle):
    net, external, source, problems = up.parse_supply(cell)
    assert (external, source) == (False, "")
    assert any(needle in problem for problem in problems), problems


def test_a_bad_supply_note_is_a_supply_error():
    report = up.analyse(doc(AON, SOC.replace("(PMIC-switched)", "(on a PMIC rail)")))
    assert rules(report.errors) == ["supply"]
    assert "PMIC-switched" in report.errors[0].message


def test_supply_notes_parse_onto_the_domains():
    report = up.analyse(CAMERA)
    assert report.findings == ()
    soc, media = report.domains[2:4]
    assert (soc.supply, soc.external, soc.source) == ("VDD_CORE", True, "")
    assert (media.supply, media.external, media.source) == ("VDD_MEDIA", False, "VDD_CORE")
    assert report.domains[0].external is False and report.domains[0].source == ""


@pytest.mark.parametrize(
    ("rows", "rule", "needle"),
    [
        ((AON.replace("VDD_AON |", "VDD_AON (PMIC-switched) |"),), "supply-note", "PD_AON"),
        ((AON, DDRIO.replace("VDD_DDR |", "VDD_DDR (from VDD_AON) |")), "supply-note", "PD_DDRIO"),
        ((MEDIA.replace("from VDD_CORE", "from VDD_NPU"), NPU), "supply-source", "VDD_NPU"),
        ((MEDIA.replace("from VDD_CORE", "from VDD_X"),), "supply-source", "VDD_X"),
        ((SOC, NPU.replace("VDD_NPU (from VDD_CORE)", "VDD_CORE")), "supply-shared", "PD_NPU"),
        ((SOC, AON.replace("PD_AON | VDD_AON", "PD_AUX | VDD_CORE")), "supply-shared", "PD_AUX"),
    ],
)
def test_supply_note_rules(rows, rule, needle):
    report = up.analyse(doc(AON, DDRIO, *rows))
    hits = [f for f in report.errors if f.rule == rule]
    assert hits and needle in hits[0].message, report.findings


def test_two_domains_on_one_off_chip_rail_share_one_port():
    gpu = (
        "| PD_GPU | VDD_CORE (off-chip) | 0.8 | Active | Yes | clamp 0 | none: reload "
        "| BLK-gpu | — |"
    )
    upf = draft(doc(AON, DDRIO, SOC, gpu))
    assert upf.count("create_supply_port VDD_CORE") == 1
    assert upf.count("create_supply_net VDD_CORE") == 1
    assert switches(upf) == []


# ------------------------------------------------------------------ UPF of supply notes


def test_an_off_chip_rail_gets_a_port_and_no_switch():
    upf = draft(CAMERA)
    lines = upf.splitlines()
    start = lines.index("# Supplies")
    assert lines[start + 1 : start + 15] == [
        "create_supply_port VDD_AON",
        "create_supply_port VDD_DDR",
        "create_supply_port VDD_CORE",
        "create_supply_port VSS",
        "create_supply_net VDD_AON",
        "create_supply_net VDD_DDR",
        "create_supply_net VDD_CORE",
        "create_supply_net VSS",
        "connect_supply_net VDD_AON -ports VDD_AON",
        "connect_supply_net VDD_DDR -ports VDD_DDR",
        "connect_supply_net VDD_CORE -ports VDD_CORE",
        "connect_supply_net VSS -ports VSS",
        "create_supply_net VDD_MEDIA",
        "create_supply_net VDD_NPU",
    ]
    assert "sw_PD_SOC" not in upf
    assert "# No create_power_switch: VDD_CORE is switched off-chip" in upf
    assert "set_domain_supply_net PD_SOC -primary_power_net VDD_CORE -primary_ground_net VSS" in upf
    # Isolation and IO retention stay on the always-on supplies.
    assert (
        "set_isolation iso_PD_SOC -domain PD_SOC -isolation_power_net VDD_AON "
        "-isolation_ground_net VSS -clamp_value 0 -applies_to outputs"
    ) in lines
    assert "set_isolation iso_PD_SOC_ioret_VDD_DDR -domain PD_SOC" in upf
    assert "# PD_SOC is on in: Active, Idle (VDD_CORE at 0.8 V)" in lines


def test_switches_fed_from_an_off_chip_rail():
    upf = draft(CAMERA)
    for name, net in (("PD_MEDIA", "VDD_MEDIA"), ("PD_NPU", "VDD_NPU")):
        signal = name.lower()
        assert (
            f"create_power_switch sw_{name} -domain {name} -input_supply_port {{vin VDD_CORE}} "
            f"-output_supply_port {{vout {net}}} -control_port {{en {signal}_en}} "
            "-on_state {on vin {en}}"
        ) in upf.splitlines()
    assert "{vin VDD_AON}" not in upf


def test_the_camera_draft_holds_the_hand_edited_commands():
    """The three hand edits of smart-camera-soc's top.upf (power-intent.md §5) as table notes."""
    upf = draft(CAMERA)
    assert len(switches(upf)) == 2
    assert upf.count("create_supply_net VDD_CORE") == 1
    assert lint.upf_problems("constraints/upf/top.upf", upf, CAMERA) == ()


def test_an_off_chip_domain_keeps_its_retention():
    upf = draft(doc(AON, DDRIO, SOC.replace("none: context saved to DRAM", "control flops")))
    assert "set_retention ret_PD_SOC -domain PD_SOC -retention_power_net VDD_AON" in upf
    assert switches(upf) == []


def test_from_the_top_supply_drafts_as_without_a_note():
    plain = doc(AON, MEDIA.replace("VDD_MEDIA (from VDD_CORE)", "VDD_MEDIA"))
    noted = doc(AON, MEDIA.replace("from VDD_CORE", "from VDD_AON"))
    assert draft(noted) == draft(plain)


def test_the_pilot_table_reads_supply_notes_too():
    pilot = "| PD_PILOT | VPWR (from VDD_X) | 1.2 | Active (pilot) | No | — | — | BLK-npu | — |"
    report = up.analyse(doc(AON, pilot=(pilot,)), pilot=True)
    assert rules(report.errors) == ["supply-note"]


# ------------------------------------------------------------------ ground net


def test_the_ground_net_is_configurable():
    retaining = SOC.replace("none: context saved to DRAM", "control flops")
    report = up.analyse(doc(AON, DDRIO, retaining))
    upf = up.render_upf(report, "p.md", ground="VGND")
    assert not re.search(r"\bVSS\b", upf)
    assert "# Ground net VGND (drafted with --ground VGND)." in upf.splitlines()[:4]
    for needle in (
        "create_supply_port VGND",
        "create_supply_net VGND",
        "connect_supply_net VGND -ports VGND",
        "-primary_ground_net VGND",
        "-isolation_ground_net VGND",
        "-retention_ground_net VGND",
    ):
        assert needle in upf, needle
    assert up.render_upf(report, "p.md", ground="VSS") == up.render_upf(report, "p.md")


def test_cli_ground_option_drafts_the_pilot_with_vgnd(tmp_path, capsys):
    pilot = "| PD_PILOT | VPWR | 1.2 | Active (pilot) | No | — | — | BLK-npu | — |"
    path = tmp_path / up.DEFAULT_PATH
    path.parent.mkdir(parents=True)
    path.write_text(doc(AON, pilot=(pilot,)), encoding="utf-8")
    argv = ["--project-dir", str(tmp_path), "--pilot", "--ground", "VGND"]
    assert up.main(argv) == 0
    assert "Wrote constraints/upf/pilot.upf" in capsys.readouterr().out
    written = (tmp_path / up.PILOT_OUT).read_text(encoding="utf-8")
    assert "set_domain_supply_net PD_PILOT -primary_power_net VPWR -primary_ground_net VGND" in (
        written
    )
    assert "VSS" not in written
    assert lint.upf_problems(lint.PILOT_UPF, written, None) == ()


def test_cli_refuses_a_ground_that_is_not_a_net_name(tmp_path, capsys):
    with pytest.raises(SystemExit) as stop:
        up.main(["--project-dir", str(tmp_path), "--ground", "V-GND"])
    assert stop.value.code == 2
    assert "'V-GND' is not a net name" in capsys.readouterr().err


# ------------------------------------------------------------------ analog ports

RADIO = (
    "| PD_RADIO | VDD_RADIO | 1.1 | Run | Yes | clamp 0 on bus responses; analog: BLK-radio/rf_io "
    "| none: the link layer restarts | BLK-radio | — |"
)


@pytest.mark.parametrize("keyword", ["analog", "Analog", "ANALOG"])
def test_parse_isolation_reads_analog(keyword):
    prose, found, problems = up.parse_isolation(f"clamp 0; {keyword}: BLK-radio/rf_io")
    assert (prose, problems) == ("clamp 0", ())
    assert found == (up.IsolationRule("analog", "", ("BLK-radio/rf_io",)),)


def test_analog_prose_without_a_colon_stays_prose():
    prose, found, _ = up.parse_isolation("analog front end outputs clamp 0")
    assert (prose, found) == ("analog front end outputs clamp 0", ())


def test_an_analog_port_gets_no_isolation_cell():
    upf = draft(doc(AON, RADIO))
    lines = upf.splitlines()
    assert (
        "set_isolation iso_PD_RADIO_analog -domain PD_RADIO -elements {u_radio/rf_io} -no_isolation"
    ) in lines
    assert "set_isolation_control iso_PD_RADIO_analog" not in upf
    assert "set_isolation iso_PD_RADIO -domain PD_RADIO -isolation_power_net VDD_AON" in upf
    assert lint.upf_problems("constraints/upf/top.upf", upf, doc(AON, RADIO)) == ()


@pytest.mark.parametrize(
    ("isolation", "rule", "needle"),
    [
        ("clamp 0; analog@VDD_AON: BLK-radio/rf_io", "isolation-supply", "analog@VDD_AON"),
        ("clamp 0; analog: BLK-radio/rf_io; clamp1: BLK-radio/rf_io", "isolation-twice", "rf_io"),
        ("clamp 0; analog: BLK-npu/rf_io", "isolation-port", "BLK-npu"),
        ("clamp 0; analog: rf_io", "isolation-syntax", "not BLK-<id>/<port>"),
    ],
)
def test_analog_exception_errors(isolation, rule, needle):
    row = RADIO.replace("clamp 0 on bus responses; analog: BLK-radio/rf_io", isolation)
    report = up.analyse(doc(AON, row))
    hits = [f for f in report.errors if f.rule == rule]
    assert hits and needle in hits[0].message, report.findings


def test_analog_alone_does_not_isolate_a_domain_for_npu_lint():
    upf = "\n".join(
        line for line in draft(doc(AON, RADIO)).splitlines() if not line.startswith("set_isolation")
    )
    upf += "\nset_isolation iso_PD_RADIO_analog -domain PD_RADIO -elements {u_radio/rf_io}"
    upf += " -no_isolation\n"
    messages = [p.message for p in lint.upf_problems("t.upf", upf, doc(AON, RADIO))]
    assert messages == ["switchable power domain PD_RADIO has no set_isolation -domain PD_RADIO"]


def test_analog_alone_does_not_isolate_a_domain_for_g4(tmp_path):
    snap = checks.read_snapshot(phase2kit.build(tmp_path / "project"), REPO)
    upf_path = snap.layout.path("upf")
    default = "set_isolation iso_core -domain PD_CORE -clamp_value 0"
    analog = "set_isolation iso_PD_CORE_analog -domain PD_CORE -elements {u_mac/rf} -no_isolation"
    only = checks.with_files(snap, {upf_path: snap.files[upf_path].replace(default, analog)})
    ok, detail = checks.REGISTRY["power_intent_valid"].func(only, ())
    assert not ok and f"PD_CORE is switchable but {upf_path} has no set_isolation" in detail
    both = snap.files[upf_path].replace(default, default + "\n" + analog)
    ok, detail = checks.REGISTRY["power_intent_valid"].func(
        checks.with_files(snap, {upf_path: both}), ()
    )
    assert ok, detail


# ------------------------------------------------------------------ properties

_SUPPLIES = ("VDD", "VDD_A", "VDDIO", "VDD_B")
_KINDS = ("clamp0", "clamp 1", "latch", "io-retention", "no-isolation")


@st.composite
def _old_syntax_row(draw, index: int, valid: bool) -> str:
    """One Power-domain row in the 0.6.0 syntax; ``valid`` keeps it error-free."""
    switchable = draw(st.booleans()) if index else False
    extras = ([], [f"BLK-c{index}"]) if valid else ([], [f"BLK-c{index}"], ["BLK-b0"])
    blocks = [f"BLK-b{index}", *draw(st.sampled_from(extras))]
    proses = ("clamp 0 on outputs", "clamp 1", "latch the bus", "—")
    prose = draw(st.sampled_from(proses[:3] if valid and switchable else proses))
    parts = [prose] if prose != "—" else []
    count = draw(st.integers(0, 3)) if switchable or not valid else 0
    for number in range(count):
        kind = draw(st.sampled_from(_KINDS))
        if valid:
            supply = "" if kind == "no-isolation" else draw(st.sampled_from(("", "@VDD")))
            port = f"{draw(st.sampled_from(blocks))}/p{number}"
        else:
            supply = draw(st.sampled_from(("", "@VDD", "@VDDIO", "@VDD_B")))
            port = draw(st.sampled_from((f"{blocks[0]}/p0", f"{blocks[-1]}/p1", "BLK-x/p")))
        parts.append(f"{kind}{supply}: {port}")
    isolation = "; ".join(parts) or "—"
    retentions = ("none (reload)", "state flops", "none", "SRAM array on the retention rail", "—")
    retention = draw(st.sampled_from(retentions[:4] if valid and switchable else retentions))
    supply = draw(st.sampled_from(_SUPPLIES)) if index else "VDD"
    states = draw(st.sampled_from(("Active", "Active, Idle", "Active, Idle, Standby")))
    voltage = draw(st.sampled_from(("0.8", "1.8 [S1]", "1.35", *(() if valid else ("0",)))))
    return (
        f"| PD_{index} | {supply} | {voltage} | {states} | {'Yes' if switchable else 'No'} "
        f"| {isolation} | {retention} | {', '.join(blocks)} | — |"
    )


@st.composite
def _old_syntax_doc(draw) -> str:
    """A document whose tables use only the 0.6.0 syntax (often error-free)."""
    valid = draw(st.booleans())
    count = draw(st.integers(1, 5))
    rows = [draw(_old_syntax_row(index, valid)) for index in range(count)]
    pilot = draw(st.sampled_from(((), ("| PD_P | VPWR | 1.2 | Run | No | — | — | BLK-p | — |",))))
    return doc(*rows, pilot=pilot)


def _verdict(report) -> list[tuple[str, int, str]]:
    """Rules, lines and severities of a report (messages may be reworded)."""
    return [(f.rule, f.line, f.severity) for f in report.findings]


@settings(max_examples=150, deadline=None)
@given(text=_old_syntax_doc(), pilot=st.booleans())
def test_a_table_without_the_new_syntax_drafts_byte_identical_upf(text, pilot):
    new_report, old_report = up.analyse(text, pilot=pilot), old.analyse(text, pilot=pilot)
    assert _verdict(new_report) == _verdict(old_report)
    if not new_report.errors:
        assert up.render_upf(new_report, "p.md", pilot=pilot) == old.render_upf(
            old_report, "p.md", pilot=pilot
        )


_NETS = st.lists(
    st.from_regex(r"VDD_[A-Z][A-Z0-9]{0,4}", fullmatch=True), min_size=2, max_size=6, unique=True
)


@settings(max_examples=100, deadline=None)
@given(nets=_NETS, data=st.data())
def test_an_off_chip_domain_never_gets_a_power_switch(nets, data):
    rows = [f"| PD_AON | {nets[0]} | 0.8 | Active, Off | No | — | — | BLK-aon | — |"]
    external: list[str] = []
    for index, net in enumerate(nets[1:], start=1):
        if data.draw(st.booleans()):
            external.append(net)
            supply = f"{net} ({data.draw(st.sampled_from(('PMIC-switched', 'off-chip')))})"
        else:
            sources = [nets[0], *external]
            source = data.draw(st.sampled_from(["", *sources]))
            supply = f"{net} (from {source})" if source else net
        rows.append(
            f"| PD_{index} | {supply} | 0.8 | Active | Yes | clamp 0 | none (reload) "
            f"| BLK-d{index} | — |"
        )
    text = doc(*rows)
    upf = draft(text)
    lines = set(commands(upf))
    named = {line.split()[1] for line in switches(upf)}
    for index, net in enumerate(nets[1:], start=1):
        name = f"PD_{index}"
        assert any(line.startswith(f"set_isolation iso_{name} -domain {name} ") for line in lines)
        if net in external:
            assert f"sw_{name}" not in named
            assert {f"create_supply_port {net}", f"connect_supply_net {net} -ports {net}"} <= lines
        else:
            assert f"sw_{name}" in named
            assert f"create_supply_port {net}" not in lines
    assert len(switches(upf)) == len(nets) - 1 - len(external)
    assert lint.upf_problems("constraints/upf/top.upf", upf, text) == ()


@settings(max_examples=60, deadline=None)
@given(text=_old_syntax_doc(), ground=st.from_regex(r"V[A-Z]{1,3}GND", fullmatch=True))
def test_the_ground_option_only_renames_the_ground_net(text, ground):
    report = up.analyse(text)
    if report.errors:
        return
    default = up.render_upf(report, "p.md")
    renamed = up.render_upf(report, "p.md", ground=ground)
    lines = re.sub(r"\bVSS\b", ground, default).splitlines()
    lines.insert(2, f"# Ground net {ground} (drafted with --ground {ground}).")
    assert renamed == "\n".join(lines) + "\n"
    assert commands(renamed) == [re.sub(r"\bVSS\b", ground, c) for c in commands(default)]


# ------------------------------------------------------------------ documentation


def test_the_skill_reference_and_contract_document_the_new_syntax():
    skill = (REPO / "skills" / "low-power-upf" / "SKILL.md").read_text(encoding="utf-8")
    reference = REPO / "skills" / "low-power-upf" / "references" / "isolation-and-paths.md"
    contract = (REPO / "docs" / "dev" / "phase2-contract.md").read_text(encoding="utf-8")
    for text in (skill, reference.read_text(encoding="utf-8"), contract):
        for needle in ("(PMIC-switched)", "(from <NET>)", "--ground", "VGND", "analog"):
            assert needle in text, needle
    assert "`analog`" in skill and "iso_<D>_analog" in reference.read_text(encoding="utf-8")
