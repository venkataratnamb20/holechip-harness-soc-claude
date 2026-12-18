"""Tests for the power-intent extensions of skills/low-power-upf/scripts/upf_draft.py.

They pin backlog item 8 of the Phase 2 architecture review:

* per-port isolation exceptions in the Isolation cell (``clamp0:``,
  ``clamp1:``, ``latch:``, ``io-retention:`` and ``no-isolation:`` with
  ``BLK-<id>/<port>`` items and an optional ``@SUPPLY``), drafted as separate
  ``set_isolation ... -elements`` strategies;
* a block listed in two domains is never accepted;
* pilot-die domains stay out of ``top.upf``: the production table rejects
  them, and ``--pilot`` drafts ``constraints/upf/pilot.upf`` from the
  separate Pilot power-domain table;
* the optional Path table warns when a path that must work in a state
  crosses a domain that is off in it (an always-on block reaching a
  switched-off domain).
"""

from __future__ import annotations

import importlib.util
import json
import re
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
PILOT_HEADER = (
    "| Pilot domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention "
    "| Blocks | Req |"
)
PATH_HEADER = "| Path | Blocks | States |"
DELIM9 = "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"
DELIM3 = "| --- | --- | --- |"


def _load():
    """Load the script as a module (shared with the other upf_draft tests)."""
    name = "npu_skill_upf_draft"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPT)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


up = _load()

AON = (
    "| PD_AON | VDD_AON | 0.8 | Active, Idle, Standby | No | — | — "
    "| BLK-aon, BLK-pmu | REQ-PWR-001 |"
)
IO = "| PD_IO | VDDIO | 1.8 | Active, Idle, Standby | No | — | — | BLK-pads | — |"


def soc(isolation: str, blocks: str = "BLK-ddr, BLK-cpu, BLK-noc") -> str:
    """A switchable PD_SOC row with the given Isolation cell."""
    return (
        f"| PD_SOC | VDD_SOC | 0.8 | Active, Idle | Yes | {isolation} | none (reload) "
        f"| {blocks} | — |"
    )


def doc(*rows: str, pilot: tuple[str, ...] = (), paths: tuple[str, ...] = ()) -> str:
    """A power-intent document: production table, optional pilot and path tables."""
    lines = ["# Power intent", "", "## 1. Power domains", "", HEADER, DELIM9, *rows, ""]
    if paths:
        lines += ["### Paths", "", PATH_HEADER, DELIM3, *paths, ""]
    if pilot:
        lines += ["## 4. Pilot die", "", PILOT_HEADER, DELIM9, *pilot, ""]
    return "\n".join(lines)


def rules(findings) -> list[str]:
    """Sorted rule names of some findings."""
    return sorted(f.rule for f in findings)


def draft(text: str, **kwargs) -> str:
    """Analyse a document that must be error-free and render its UPF."""
    report = up.analyse(text, **kwargs)
    assert report.errors == (), [f.message for f in report.errors]
    return up.render_upf(report, "p.md")


# ------------------------------------------------------------------ isolation syntax


def test_parse_isolation_splits_prose_and_exceptions():
    prose, found, problems = up.parse_isolation(
        "clamp 0 on outputs into PD_AON; clamp1: BLK-ddr/ddr_reset_n, BLK-ddr/ddr_cs_n; "
        "io-retention@VDDIO: BLK-ddr/ddr_cke; Latch: BLK-cpu/wfi; No isolation: BLK-noc/ack"
    )
    assert prose == "clamp 0 on outputs into PD_AON"
    assert problems == ()
    assert found == (
        up.IsolationRule("clamp1", "", ("BLK-ddr/ddr_reset_n", "BLK-ddr/ddr_cs_n")),
        up.IsolationRule("io-retention", "VDDIO", ("BLK-ddr/ddr_cke",)),
        up.IsolationRule("latch", "", ("BLK-cpu/wfi",)),
        up.IsolationRule("no-isolation", "", ("BLK-noc/ack",)),
    )


@pytest.mark.parametrize(
    ("keyword", "kind"),
    [
        ("clamp0", "clamp0"),
        ("clamp 0", "clamp0"),
        ("clamp_1", "clamp1"),
        ("CLAMP-1", "clamp1"),
        ("latch", "latch"),
        ("io retention", "io-retention"),
        ("io_retention", "io-retention"),
        ("no-isolation", "no-isolation"),
        ("no_isolation", "no-isolation"),
    ],
)
def test_parse_isolation_keyword_spellings(keyword, kind):
    _, found, problems = up.parse_isolation(f"{keyword}: BLK-a/x")
    assert problems == () and found == (up.IsolationRule(kind, "", ("BLK-a/x",)),)


@pytest.mark.parametrize(
    "cell",
    ["clamp 0 on outputs", "clamp 0 on outputs: cells on VDD_AON", "—", "isolation cells"],
)
def test_parse_isolation_plain_prose_has_no_exceptions(cell):
    prose, found, problems = up.parse_isolation(cell)
    assert prose == cell and found == () and problems == ()


def test_parse_isolation_skips_empty_segments():
    assert up.parse_isolation("clamp 0;; latch: BLK-a/x; ") == (
        "clamp 0",
        (up.IsolationRule("latch", "", ("BLK-a/x",)),),
        (),
    )


@pytest.mark.parametrize(
    ("cell", "needle"),
    [
        ("clamp1:", "name at least one"),
        ("clamp1: , ", "name at least one"),
        ("clamp1: u_ddr/ddr_reset_n", "'u_ddr/ddr_reset_n' is not BLK-<id>/<port>"),
        ("latch: BLK-ddr", "'BLK-ddr' is not BLK-<id>/<port>"),
        ("latch@: BLK-a/x", "supply"),
        ("latch@VDD-X: BLK-a/x", "supply"),
    ],
)
def test_parse_isolation_problems(cell, needle):
    _, _, problems = up.parse_isolation(cell)
    assert any(needle in p for p in problems), problems


def test_default_clamp_reads_only_the_prose():
    assert up.default_clamp("clamp 0 on outputs; clamp1: BLK-a/rst_n") == "0"
    assert up.default_clamp("clamp 1 on outputs; clamp0: BLK-a/valid") == "1"
    assert up.default_clamp("clamp1: BLK-a/rst_n") == "0"


def test_port_path():
    assert up.port_path("BLK-ddr-ctrl/ddr_reset_n") == "u_ddr_ctrl/ddr_reset_n"


# ------------------------------------------------------------------ isolation rules


def test_exceptions_parse_onto_the_domain():
    report = up.analyse(doc(AON, IO, soc("clamp 0; clamp1: BLK-ddr/ddr_reset_n")))
    assert report.findings == ()
    domain = report.domains[-1]
    assert domain.exceptions == (up.IsolationRule("clamp1", "", ("BLK-ddr/ddr_reset_n",)),)


@pytest.mark.parametrize(
    ("isolation", "rule", "needle"),
    [
        ("clamp1: u_ddr/x", "isolation-syntax", "is not BLK-<id>/<port>"),
        ("clamp1: BLK-gpu/x", "isolation-port", "BLK-gpu is not in PD_SOC"),
        ("clamp1: BLK-ddr/x; latch: BLK-ddr/x", "isolation-twice", "BLK-ddr/x"),
        ("clamp1: BLK-ddr/x, BLK-ddr/x", "isolation-twice", "BLK-ddr/x"),
        ("latch@VDD_SOC: BLK-ddr/x", "isolation-supply", "VDD_SOC"),
        ("latch@VDD_OTHER: BLK-ddr/x", "isolation-supply", "VDD_OTHER"),
        ("no-isolation@VDDIO: BLK-ddr/x", "isolation-supply", "no-isolation"),
    ],
)
def test_isolation_exception_errors(isolation, rule, needle):
    report = up.analyse(doc(AON, IO, soc(isolation)))
    hits = [f for f in report.errors if f.rule == rule]
    assert hits and needle in hits[0].message, report.findings
    assert hits[0].line == 9


def test_exceptions_on_an_always_on_domain_are_an_error():
    row = "| PD_AON | VDD_AON | 0.8 | Active | No | clamp1: BLK-aon/x | — | BLK-aon | — |"
    report = up.analyse(doc(row))
    assert rules(report.errors) == ["isolation-always-on"]


@pytest.mark.parametrize(
    "isolation",
    [
        "clamp 0 on every output; DDR3L CKE and RESET_n held by IO retention",
        "clamp 0 on outputs except the wake interrupt",
        "clamp 0, the doorbell is not isolated",
        "latch the last value of the bus",
    ],
)
def test_prose_that_names_an_exception_is_a_warning(isolation):
    report = up.analyse(doc(AON, soc(isolation)))
    assert report.errors == ()
    assert rules(report.warnings) == ["isolation-prose"]
    assert "clamps every output" in report.warnings[0].message


def test_prose_next_to_a_directive_is_not_a_warning():
    report = up.analyse(doc(AON, soc("RESET_n held by IO retention; io-retention: BLK-ddr/rst_n")))
    assert report.findings == ()


# ------------------------------------------------------------------ isolation UPF


def test_exception_strategies_follow_the_default_one():
    upf = draft(
        doc(
            AON,
            IO,
            soc(
                "clamp 0 on outputs into PD_AON; clamp1: BLK-ddr/ddr_reset_n, BLK-ddr/ddr_cs_n; "
                "io-retention@VDDIO: BLK-ddr/ddr_cke; latch: BLK-cpu/wfi; "
                "no-isolation: BLK-noc/wake_ack"
            ),
        )
    )
    lines = upf.splitlines()
    default = lines.index(
        "set_isolation iso_PD_SOC -domain PD_SOC -isolation_power_net VDD_AON "
        "-isolation_ground_net VSS -clamp_value 0 -applies_to outputs"
    )
    expected = [
        "set_isolation iso_PD_SOC_clamp1 -domain PD_SOC "
        "-elements {u_ddr/ddr_reset_n u_ddr/ddr_cs_n} -isolation_power_net VDD_AON "
        "-isolation_ground_net VSS -clamp_value 1 -applies_to outputs",
        "set_isolation_control iso_PD_SOC_clamp1 -domain PD_SOC -isolation_signal pd_soc_iso "
        "-isolation_sense high -location parent",
        "set_isolation iso_PD_SOC_ioret_VDDIO -domain PD_SOC -elements {u_ddr/ddr_cke} "
        "-isolation_power_net VDDIO -isolation_ground_net VSS -clamp_value latch "
        "-applies_to outputs",
        "set_isolation_control iso_PD_SOC_ioret_VDDIO -domain PD_SOC "
        "-isolation_signal pd_soc_ioret -isolation_sense high -location parent",
        "set_isolation iso_PD_SOC_latch -domain PD_SOC -elements {u_cpu/wfi} "
        "-isolation_power_net VDD_AON -isolation_ground_net VSS -clamp_value latch "
        "-applies_to outputs",
        "set_isolation_control iso_PD_SOC_latch -domain PD_SOC -isolation_signal pd_soc_iso "
        "-isolation_sense high -location parent",
        "set_isolation iso_PD_SOC_none -domain PD_SOC -elements {u_noc/wake_ack} -no_isolation",
    ]
    tail = [line for line in lines[default + 2 :] if line.startswith("set_isolation")]
    assert tail == expected
    assert "# Isolation exceptions of PD_SOC (from its Isolation cell)" in lines
    assert up.declared_domains(upf) == ("PD_AON", "PD_IO", "PD_SOC")


def test_directives_of_one_kind_and_supply_merge_into_one_strategy():
    upf = draft(doc(AON, soc("clamp1: BLK-ddr/a; clamp1: BLK-cpu/b; clamp0: BLK-noc/c")))
    assert upf.count("set_isolation iso_PD_SOC_clamp1 ") == 1
    assert "-elements {u_ddr/a u_cpu/b}" in upf
    assert "set_isolation iso_PD_SOC_clamp0 -domain PD_SOC -elements {u_noc/c}" in upf


def test_a_plain_cell_drafts_exactly_as_before():
    upf = draft(doc(AON, soc("clamp 0 on every output into PD_AON")))
    assert upf.count("set_isolation ") == 1
    assert "-elements {u_" not in upf.split("# Switchable domain PD_SOC")[1]


# ------------------------------------------------------------------ split blocks


def test_a_block_in_two_domains_is_refused(tmp_path, capsys):
    text = doc(AON, soc("clamp 0", blocks="BLK-ddr, BLK-aon"))
    report = up.analyse(text)
    assert rules(report.errors) == ["block-twice"]
    assert "BLK-aon is in PD_AON and PD_SOC" in report.errors[0].message
    target = tmp_path / up.DEFAULT_PATH
    target.parent.mkdir(parents=True)
    target.write_text(text, encoding="utf-8")
    assert up.main(["--project-dir", str(tmp_path)]) == 1
    assert not (tmp_path / "constraints").exists()
    assert "[block-twice]" in capsys.readouterr().out


_slugs = st.from_regex(r"[a-z]{1,6}", fullmatch=True)


@given(
    blocks=st.lists(_slugs, min_size=1, max_size=6, unique=True),
    owners=st.lists(st.integers(0, 2), min_size=6, max_size=6),
    twice=st.integers(0, 5),
)
def test_no_block_in_two_domains_is_ever_accepted(blocks, owners, twice):
    names = ("PD_AON", "PD_A", "PD_B")
    cells: dict[str, list[str]] = {name: [] for name in names}
    for index, slug in enumerate(blocks):
        cells[names[owners[index]]].append(f"BLK-{slug}")
    shared = f"BLK-{blocks[twice % len(blocks)]}"
    home = next(name for name in names if shared in cells[name])
    other = next(name for name in names if name != home)
    cells[other].append(shared)
    rows = []
    for name in names:
        switchable = name != "PD_AON"
        rows.append(
            f"| {name} | VDD_{name[3:]} | 0.8 | Active | {'Yes' if switchable else 'No'} "
            f"| {'clamp 0' if switchable else '—'} | {'none' if switchable else '—'} "
            f"| {', '.join(cells[name]) or 'BLK-filler-' + name[3:].lower()} | — |"
        )
    report = up.analyse(doc(*rows))
    assert "block-twice" in rules(report.errors)


#: Port names the script reads as placeholder words, in any case: not port names.
_PLACEHOLDER_WORDS = ("tbd", "tbc", "todo", "xxx")
_ports = st.lists(
    st.tuples(st.sampled_from(["clamp0", "clamp1", "latch", "io-retention", "no-isolation"]),
              st.from_regex(r"[a-z][a-z0-9_]{0,6}", fullmatch=True)
              .filter(lambda name: name not in _PLACEHOLDER_WORDS)),
    min_size=1,
    max_size=6,
    unique_by=lambda item: item[1],
)  # fmt: skip


@pytest.mark.parametrize("word", _PLACEHOLDER_WORDS)
def test_an_exception_port_named_like_a_placeholder_is_a_placeholder(word):
    """The script refuses the cell, so the property below draws no such port name."""
    report = up.analyse(doc(AON, soc(f"clamp 0; clamp0: BLK-ddr/{word}")))
    assert "placeholder" in rules(report.errors)


@given(ports=_ports)
def test_every_exception_port_is_isolated_once_with_its_value(ports):
    cell = "clamp 0; " + "; ".join(f"{kind}: BLK-ddr/{port}" for kind, port in ports)
    upf = draft(doc(AON, soc(cell)))
    assert up.declared_domains(upf) == ("PD_AON", "PD_SOC")
    values = {"clamp0": "0", "clamp1": "1", "latch": "latch", "io-retention": "latch"}
    for kind, port in ports:
        holders = [
            line
            for line in upf.splitlines()
            if line.startswith("set_isolation ") and re.search(rf"[{{ ]u_ddr/{port}[}} ]", line)
        ]
        assert len(holders) == 1, (port, holders)
        if kind == "no-isolation":
            assert holders[0].endswith("-no_isolation")
        else:
            assert f"-clamp_value {values[kind]} " in holders[0]


# ------------------------------------------------------------------ pilot die


PILOT = "| PD_PILOT | VDD_PILOT | 1.8 | Run (pilot) | No | — | — | BLK-pilot-io | — |"


@pytest.mark.parametrize(
    "row",
    [
        "| PD_PILOT | VDD_P | 1.8 | Active | No | — | — | BLK-pilot-io | — |",
        "| PILOT_AON | VDD_P | 1.8 | Active | No | — | — | BLK-pilot-io | — |",
        "| PD_TILE | VDD_P | 1.8 | Run (pilot), Reset (Pilot) | No | — | — | BLK-io | — |",
    ],
)
def test_a_pilot_domain_in_the_production_table_is_an_error(row):
    report = up.analyse(doc(AON, row))
    assert rules(report.errors) == ["pilot-domain"]
    assert "Pilot power-domain table" in report.errors[0].message


def test_autopilot_is_not_a_pilot_domain():
    row = "| PD_AUTOPILOT | VDD_P | 1.8 | Active | No | — | — | BLK-adas | — |"
    assert up.analyse(doc(AON, row)).findings == ()


def test_pilot_states_on_a_production_domain_are_a_warning():
    row = "| PD_X | VDD_X | 0.8 | Active, Run (pilot) | No | — | — | BLK-x | — |"
    report = up.analyse(doc(row))
    assert report.errors == () and rules(report.warnings) == ["pilot-state"]
    assert "Run (pilot)" in report.warnings[0].message


def test_the_production_draft_ignores_the_pilot_table():
    text = doc(AON, soc("clamp 0"), pilot=(PILOT,))
    report = up.analyse(text)
    assert [d.name for d in report.domains] == ["PD_AON", "PD_SOC"]
    assert "PD_PILOT" not in up.render_upf(report, "p.md")


def test_the_pilot_table_drafts_alone_and_may_reuse_production_blocks():
    pilot = (
        PILOT,
        "| PD_PCORE | VDD_PC | 1.8 | Run (pilot) | No | — | — | BLK-cpu | — |",
    )
    text = doc(AON, soc("clamp 0"), pilot=pilot)
    report = up.analyse(text, pilot=True)
    assert report.findings == ()
    assert [d.name for d in report.domains] == ["PD_PILOT", "PD_PCORE"]
    upf = up.render_upf(report, "p.md", pilot=True)
    assert up.declared_domains(upf) == ("PD_PILOT", "PD_PCORE")
    assert "# Pilot die: no gate reads this file" in upf


def test_the_pilot_table_has_the_same_rules():
    bad = "| PD_PILOT | VDD | 1.8 | Run (pilot) | Yes | — | — | BLK-a, BLK-a | — |"
    report = up.analyse(doc(AON, pilot=(bad,)), pilot=True)
    assert rules(report.errors) == ["always-on", "block-twice", "isolation", "retention"]


def test_a_missing_pilot_table_is_reported():
    report = up.analyse(doc(AON), pilot=True)
    assert rules(report.errors) == ["missing-table"]
    assert "Pilot power-domain table" in report.errors[0].message
    empty = doc(AON) + "\n" + PILOT_HEADER + "\n" + DELIM9 + "\n"
    assert rules(up.analyse(empty, pilot=True).errors) == ["empty-table"]


# ------------------------------------------------------------------ paths


SAFETY = (
    "| PD_AON | VDD_AON | 0.8 | Active, Standby | No | — | — "
    "| BLK-safety-island, BLK-can, BLK-sys-ctrl | — |"
)
MAIN = (
    "| PD_MAIN | VDD_MAIN | 0.8 | Active | Yes | clamp 0 | none (reload) | BLK-noc, BLK-cpu | — |"
)


def test_a_path_through_an_off_domain_is_a_warning():
    text = doc(
        SAFETY,
        MAIN,
        paths=("| Safety watchdog | BLK-safety-island, BLK-noc, BLK-sys-ctrl | Active, Standby |",),
    )
    report = up.analyse(text)
    assert report.errors == ()
    assert rules(report.warnings) == ["path-off"]
    (warning,) = report.warnings
    assert warning.line == 14
    assert "Safety watchdog" in warning.message
    assert "BLK-noc (PD_MAIN), which is off in Standby" in warning.message
    assert "always-on route" in warning.message


def test_a_path_on_always_on_domains_is_clean():
    text = doc(SAFETY, MAIN, paths=("| CAN wake | BLK-can, BLK-sys-ctrl | Standby |",))
    assert up.analyse(text).findings == ()


@pytest.mark.parametrize(
    ("row", "rule"),
    [
        ("| Wake | BLK-ghost | Standby |", "path-block"),
        ("| Wake | BLK-can | Hibernate |", "path-state"),
        ("| Wake | can | Standby |", "path-syntax"),
        ("| Wake | BLK-can | — |", "path-syntax"),
        ("|  | BLK-can | Standby |", "path-syntax"),
    ],
)
def test_path_table_problems_are_warnings(row, rule):
    report = up.analyse(doc(SAFETY, MAIN, paths=(row,)))
    assert report.errors == () and rules(report.warnings) == [rule]


def test_paths_are_not_checked_for_the_pilot_die():
    text = doc(SAFETY, MAIN, paths=("| W | BLK-noc | Standby |",), pilot=(PILOT,))
    assert up.analyse(text, pilot=True).findings == ()


# ------------------------------------------------------------------ output and CLI


def _project(tmp_path: Path, text: str) -> None:
    path = tmp_path / up.DEFAULT_PATH
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")


def test_render_text_counts_warnings_only_when_there_are_some():
    report = up.analyse(doc(AON, soc("held by IO retention")))
    text = up.render_text(report, "p.md")
    assert "p.md:8: warning: [isolation-prose]" in text
    assert text.endswith("2 domains, 0 errors, 1 warning.")
    assert up.render_text(up.analyse(doc(AON)), "p.md") == "1 domain, 0 errors."


def test_cli_writes_despite_warnings_and_reports_severity(tmp_path, capsys):
    _project(tmp_path, doc(AON, soc("held by IO retention")))
    assert up.main(["--project-dir", str(tmp_path), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is True and data["written"] == "constraints/upf/top.upf"
    assert data["findings"][0]["severity"] == "warning"


def test_cli_pilot_writes_pilot_upf(tmp_path, capsys):
    _project(tmp_path, doc(AON, soc("clamp 0"), pilot=(PILOT,)))
    assert up.main(["--project-dir", str(tmp_path), "--pilot"]) == 0
    assert "Wrote constraints/upf/pilot.upf" in capsys.readouterr().out
    written = (tmp_path / up.PILOT_OUT).read_text(encoding="utf-8")
    assert up.declared_domains(written) == ("PD_PILOT",)
    assert not (tmp_path / up.DEFAULT_OUT).exists()


def test_cli_pilot_never_writes_top_upf(tmp_path, capsys):
    _project(tmp_path, doc(AON, pilot=(PILOT,)))
    for out in ("constraints/upf/top.upf", "./constraints/upf/top.upf"):
        assert up.main(["--project-dir", str(tmp_path), "--pilot", "--out", out]) == 2
        assert "top.upf" in capsys.readouterr().err
    assert not (tmp_path / "constraints").exists()


def test_cli_legacy_pilot_working_file_still_drafts_pilot_upf(tmp_path, capsys):
    legacy = tmp_path / "constraints" / "upf" / "pilot-domains.md"
    legacy.parent.mkdir(parents=True)
    legacy.write_text(doc(PILOT), encoding="utf-8")
    argv = ["constraints/upf/pilot-domains.md", "--project-dir", str(tmp_path)]
    assert up.main([*argv, "--check"]) == 1
    assert "[pilot-domain]" in capsys.readouterr().out
    assert up.main([*argv, "--out", "constraints/upf/pilot.upf"]) == 0
    written = (tmp_path / up.PILOT_OUT).read_text(encoding="utf-8")
    assert up.declared_domains(written) == ("PD_PILOT",)
