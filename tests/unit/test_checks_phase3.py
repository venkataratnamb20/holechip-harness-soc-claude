"""Unit tests for the G5 checks (npu_harness.designchecks, Phase 3 contract §6).

Every check runs on a complete stage-3 project built by :mod:`tests.phase3kit`;
each failure branch is one edit of that project's snapshot.
"""

from __future__ import annotations

import dataclasses

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from npu_harness import checks, designchecks, gates, layout, runs
from tests import phase3kit
from tests.phase3kit import DESIGN, SDC, TOP, VERIFICATION, add_run, eda_record, edit, results
from tests.phase3kit import state as with_state

UARCH = phase3kit.UARCH
RTL = DESIGN + "rtl-design.md"
CDC = DESIGN + "cdc-review.md"
WAIVERS = DESIGN + "waivers.md"
TILE = DESIGN + "tile-integration.md"
DFT = DESIGN + "dft-implementation.md"
STATUS = VERIFICATION + "verification-status.md"
CONFIG = "eda/config.toml"
G5_CHECKS = (
    "rtl_plan_valid",
    "ip_valid",
    "lint_clean",
    "waivers_valid",
    "cdc_reviewed",
    "sdc_valid",
    "registers_implemented",
    "tile_valid",
    "synth_fits",
    "tests_pass",
    "golden_compared",
    "dft_rules_clean",
    "dft_implemented",
    "eda_runs_intact",
)


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    return phase3kit.build(tmp_path_factory.mktemp("phase3") / "project")


@pytest.fixture(scope="module")
def snap(kit):
    return phase3kit.snapshot(kit)


def run(snap, name):
    return getattr(designchecks, name)(snap, ())


def fails(snap, name, *parts):
    """Assert that a check fails and its detail holds every part."""
    passed, detail = run(snap, name)
    assert not passed, detail
    for part in parts:
        assert part in detail, (part, detail)
    return detail


PRODUCTION = """
[[target]]
name = "production"
top = "tt_um_hole_n1"
sources = ["pilot/tt/src/*.v"]
sdc = "constraints/sdc/pilot.sdc"
sim_dirs = ["tb/top"]
"""


def waiver(wid: str, tool: str, rule: str, location: str, reason: str = "kept") -> str:
    """Render an Approved waiver row (owner rtl-designer, approver chief-architect, expiry G7)."""
    cells = (wid, tool, rule, location, reason, "rtl-designer", "chief-architect", "G7", "Approved")
    return "| " + " | ".join(cells) + " |\n"


def production(snap):
    """A project without an open-shuttle pilot, with a production target."""
    snap = with_state(snap, pilot="fpga")
    return edit(snap, CONFIG, 'liberty = ""\n', 'liberty = ""\n' + PRODUCTION)


# ---------------------------------------------------------------- the whole gate


def test_every_g5_check_passes_on_the_kit(snap, kit):
    defs = gates.read_gates(kit, phase3kit.PLUGIN_ROOT)
    gate = gates.gate_by_id(defs, "G5")
    assert gate.params == {"tile_area_headroom_pct": 40.0}
    assert gate.checks[3:17] == G5_CHECKS
    found = gates.run_gate(gate, snap)
    assert [r.id for r in found if not r.passed] == []
    assert all(checks.REGISTRY[name].func.__name__ == name for name in G5_CHECKS)


def test_partial_s6_runs_the_checks_without_s7_or_s8_documents(kit, snap):
    defs = gates.read_gates(kit, phase3kit.PLUGIN_ROOT)
    ran = [r.id for r in gates.run_gate(gates.gate_by_id(defs, "G5"), snap, "S6")]
    assert "lint_clean" in ran and "rtl_plan_valid" in ran and "sdc_valid" in ran
    assert "tests_pass" not in ran and "dft_implemented" not in ran
    assert "eda_runs_intact" not in ran


def test_the_snapshot_reads_the_stage3_files(snap):
    for rel in (*phase3kit.SOURCES, SDC, layout.TT_INFO, layout.TT_DOCS, *phase3kit.REGS):
        assert rel in snap.files
    assert any(p.startswith("eda/runs/RUN-") for p in snap.files)
    assert snap.inputs["pilot/tt/src/project.v"]
    assert snap.today == "2026-12-17"
    assert len(dataclasses.replace(checks.Snapshot({}, {})).today) == 10


# ---------------------------------------------------------------- what G5 judges


def test_judged_targets_and_blocks(snap):
    assert designchecks.judged_targets(snap) == ("pilot",)
    blocks = ("BLK-mac-array", "BLK-softmax", "BLK-sram", "BLK-host-if")
    assert designchecks.judged_blocks(snap) == blocks
    fpga = with_state(snap, pilot="fpga")
    assert designchecks.judged_targets(fpga) == ("production",)
    assert designchecks.judged_blocks(fpga) == blocks
    budget = UARCH + "block-budget.md"
    fewer = edit(
        snap, budget, "| BLK-host-if | Area (pilot) |", "| BLK-host-if | Area (production) |"
    )
    assert designchecks.judged_blocks(fewer) == blocks[:3]
    domain = (
        "\n## 4. Pilot die\n\n| Pilot domain | Supply | Voltage (V) | States | Switchable | "
        "Isolation | Retention | Blocks | Req |\n| --- | --- | --- | --- | --- | --- | --- | --- "
        "| --- |\n| PD_PILOT | VPWR | 1.8 | Active | No | — | — | BLK-host-if | — |\n"
    )
    intent = UARCH + "power-intent.md"
    pilot_domain = checks.with_files(fewer, {intent: fewer.files[intent] + domain})
    assert designchecks.judged_blocks(pilot_domain) == blocks


def test_current_engine_and_latest_run(snap):
    record = eda_record("lint", {}, {})
    assert designchecks.current_engine(record)
    assert designchecks.current_engine(eda_record("lint", {}, {}, version="2"))
    assert not designchecks.current_engine(eda_record("lint", {}, {}, version="0"))
    assert not designchecks.current_engine(eda_record("lint", {}, {}, version="v1"))
    other = runs.new_record("lint", "other", "1", {}, {"target": "pilot"}, True, {}, "t")
    assert not designchecks.current_engine(other)
    newer = eda_record("lint", {}, {"findings": []}, created="2026-12-18T00:00:00Z")
    later = add_run(snap, newer)
    assert designchecks.latest_run(later, "lint", "pilot").id == newer.id
    assert designchecks.latest_run(snap, "lint", "production") is None


# ---------------------------------------------------------------- rtl_plan_valid


def test_rtl_plan_needs_its_documents(snap):
    fails(checks.with_files(snap, {RTL: None}), "rtl_plan_valid", f"{RTL} is missing")
    broken = edit(snap, RTL, "| mac_array | pilot", "| 2mac | pilot")
    fails(broken, "rtl_plan_valid", "[verilog-name]")


def test_rtl_plan_file_and_block_rules(snap):
    missing = edit(snap, RTL, "pilot/tt/src/sram_bank.v", "rtl/sram/sram_bank.v")
    fails(missing, "rtl_plan_valid", "sram_bank: rtl/sram/sram_bank.v is missing")
    wrong = edit(
        snap,
        RTL,
        "| softmax_unit | pilot/tt/src/softmax_unit.v",
        "| softmax | pilot/tt/src/softmax_unit.v",
    )
    fails(
        wrong,
        "rtl_plan_valid",
        "softmax: pilot/tt/src/softmax_unit.v does not declare module softmax",
    )
    unknown = edit(
        snap, RTL, "| BLK-sram | pilot | Implemented", "| BLK-dram | pilot | Implemented"
    )
    fails(
        unknown,
        "rtl_plan_valid",
        "modules of undefined blocks: BLK-dram",
        "BLK-sram has no Implemented",
    )


def test_a_judged_block_cannot_be_deferred_or_left_out(snap):
    deferred = edit(
        snap,
        RTL,
        "| BLK-sram | pilot | Implemented | — |",
        "| BLK-sram | pilot | Deferred | production SRAM macro |",
    )
    detail = fails(
        deferred, "rtl_plan_valid", "sram_bank: BLK-sram is judged at G5 and cannot be Deferred"
    )
    assert (
        "BLK-sram has no Implemented module of target pilot in its sources (pilot/tt/src/*.v)"
        in detail
    )
    production_only = edit(snap, RTL, "| BLK-softmax | pilot |", "| BLK-softmax | production |")
    fails(
        production_only, "rtl_plan_valid", "BLK-softmax has no Implemented module of target pilot"
    )


def test_a_block_outside_the_pilot_may_be_deferred(snap):
    budget = UARCH + "block-budget.md"
    outside = edit(snap, budget, "| BLK-sram | Area (pilot) |", "| BLK-sram | Area (production) |")
    deferred = edit(
        outside,
        RTL,
        "| BLK-sram | pilot | Implemented | — |",
        "| BLK-sram | production | Deferred | production SRAM macro |",
    )
    assert run(deferred, "rtl_plan_valid")[0]


def outside_pilot(snap):
    """The kit with BLK-sram a production-only block (no pilot area row)."""
    budget = UARCH + "block-budget.md"
    return edit(snap, budget, "| BLK-sram | Area (pilot) |", "| BLK-sram | Area (production) |")


SRAM_ROW = "| sram_bank | pilot/tt/src/sram_bank.v | BLK-sram | pilot | Implemented | — |"


def test_a_deferred_production_block_needs_no_file(snap):
    """Finding P-06: a production-only block without RTL is a Deferred row with File `—`."""
    deferred = edit(
        outside_pilot(snap),
        RTL,
        SRAM_ROW,
        "| sram_macro | — | BLK-sram | production | Deferred | production SRAM macro, no RTL |",
    )
    passed, detail = run(deferred, "rtl_plan_valid")
    assert passed, detail
    assert detail == (
        "7 modules (1 Deferred); 3 judged blocks implemented in target pilot; "
        "every block has a row; signed off"
    )
    named = edit(deferred, RTL, "| sram_macro | — |", "| sram_macro | rtl/sram/sram_macro.v |")
    fails(named, "rtl_plan_valid", "sram_macro: rtl/sram/sram_macro.v is missing")
    implemented = edit(deferred, RTL, "| production | Deferred |", "| production | Implemented |")
    fails(implemented, "rtl_plan_valid", "[file]")


def test_every_block_has_a_module_row(snap):
    """A block with neither RTL nor a Deferred row is missing from the plan."""
    left_out = edit(outside_pilot(snap), RTL, SRAM_ROW + "\n", "")
    fails(
        left_out,
        "rtl_plan_valid",
        "BLK-sram has no Module row: list its module as Implemented, or as Deferred with "
        "File — and the reason in the Note",
    )
    judged = edit(snap, RTL, SRAM_ROW + "\n", "")
    detail = fails(judged, "rtl_plan_valid", "BLK-sram has no Implemented module of target pilot")
    assert "BLK-sram has no Module row" in detail
    no_file = edit(snap, RTL, SRAM_ROW, "| sram_bank | — | BLK-sram | pilot | Deferred | later |")
    fails(no_file, "rtl_plan_valid", "sram_bank: BLK-sram is judged at G5 and cannot be Deferred")


def test_rtl_plan_sign_off_and_targets(snap):
    unsigned = edit(snap, RTL, "| chief-architect | rtl |", "| chief-architect | ip |")
    fails(unsigned, "rtl_plan_valid", "no dated sign-off by chief-architect (rtl)")
    fails(checks.with_files(snap, {CONFIG: None}), "rtl_plan_valid", f"{CONFIG} is missing")
    fails(
        edit(snap, CONFIG, 'name = "pilot"', 'name = "tile"'),
        "rtl_plan_valid",
        "has no [[target]] named pilot",
    )
    fails(checks.with_files(snap, {CONFIG: "[[target\n"}), "rtl_plan_valid", "is not valid TOML")
    covered = production(snap)
    assert (
        run(
            edit(covered, RTL, "| BLK-softmax | pilot |", "| BLK-softmax | both |"),
            "rtl_plan_valid",
        )[0]
        is False
    )
    both = covered
    for module in (
        "tt_um_hole_n1",
        "host_if",
        "mac_array",
        "softmax_unit",
        "sram_bank",
        "scan_mux",
    ):
        both = edit(
            both,
            RTL,
            f"| {module} | pilot/tt/src/{module if module != TOP else 'project'}.v | BLK",
            f"| {module} | pilot/tt/src/{module if module != TOP else 'project'}.v | BLK",
        )
    both = edit(both, RTL, "| pilot | Implemented | — |", "| both | Implemented | — |", count=4)
    passed, detail = run(both, "rtl_plan_valid")
    assert passed, detail
    assert "target production" in detail


# ---------------------------------------------------------------- ip_valid


@given(
    st.sampled_from(layout.PERMISSIVE_LICENSES), st.sampled_from(("GPL-3.0-only", "Proprietary"))
)
def test_permissive_expressions(permissive, other):
    assert designchecks.is_permissive(permissive)
    assert designchecks.is_permissive(f"{other} OR {permissive}")
    assert designchecks.is_permissive(f"{permissive} WITH LLVM-exception")
    assert not designchecks.is_permissive(other)
    assert not designchecks.is_permissive(f"{permissive} AND {other}")


def test_ip_valid(snap):
    assert run(snap, "ip_valid") == (True, "1 IP rows; 0 non-permissive licences waived")
    fails(checks.with_files(snap, {RTL: None}), "ip_valid", f"{RTL} is missing")
    fails(edit(snap, RTL, "| IP-001 | async", "| IP-1 | async"), "ip_valid", "[bad-id]")
    none = edit(snap, RTL, "## Integrated IP", "## Integrated IP (none)")
    none = checks.with_files(
        none, {RTL: none.files[RTL].replace("| ID | IP | Source", "| Key | IP | Source")}
    )
    assert run(none, "ip_valid") == (True, "no integrated IP (rtl-design.md has no IP table)")
    unknown = edit(snap, RTL, "| MIT | BLK-host-if |", "| MIT | BLK-dsp |")
    fails(unknown, "ip_valid", "IP of undefined blocks: BLK-dsp")
    gpl = edit(snap, RTL, "| MIT | BLK-host-if |", "| GPL-3.0-only | BLK-host-if |")
    needs = (
        "IP-001 (GPL-3.0-only) needs an Approved ip waiver (Tool ip, Rule IP-001) named in its Note"
    )
    fails(gpl, "ip_valid", needs)
    row = waiver("WAIV-009", "ip", "IP-001", "pilot/tt/src/async_fifo.v", "Only the testbench")
    unnamed = edit(gpl, WAIVERS, "| WAIV-002 |", row + "| WAIV-002 |")
    fails(unnamed, "ip_valid", needs)
    waived = edit(unnamed, RTL, "gray pointers | — |", "gray pointers | WAIV-009 |")
    other_rule = edit(waived, WAIVERS, "| ip | IP-001 |", "| ip | GPL-3.0-only |")
    fails(other_rule, "ip_valid", needs)
    other_tool = edit(waived, RTL, "gray pointers | WAIV-009 |", "gray pointers | WAIV-001 |")
    fails(other_tool, "ip_valid", needs)
    gone = edit(waived, RTL, "gray pointers | WAIV-009 |", "gray pointers | WAIV-077 |")
    fails(gone, "ip_valid", needs)
    assert run(waived, "ip_valid") == (True, "1 IP rows; 1 non-permissive licences waived")


# ---------------------------------------------------------------- lint_clean, dft_rules_clean


def test_lint_clean(snap):
    passed, detail = run(snap, "lint_clean")
    assert passed and "1 findings, all waived or none" in detail
    proposed = edit(snap, WAIVERS, "| G7 | Approved |", "| G7 | Proposed |")
    fails(proposed, "lint_clean", "1 unwaived findings: UNUSEDSIGNAL at pilot/tt/src/project.v:29")
    error = {
        "tool": "verilator",
        "rule": "WIDTH",
        "severity": "error",
        "object": "u_mac",
        "waived_by": None,
    }
    more = results(snap, "lint", lambda d: d["results"]["findings"].append(error))
    fails(more, "lint_clean", "WIDTH at u_mac")
    broken = results(snap, "lint", lambda d: d["results"].update(findings="none"))
    fails(broken, "lint_clean", "results.findings is not a list")


def test_a_waiver_waives_only_its_own_tool(snap):
    other = edit(snap, WAIVERS, "| verilator | UNUSEDSIGNAL |", "| verible | UNUSEDSIGNAL |")
    fails(other, "lint_clean", "1 unwaived findings: UNUSEDSIGNAL")
    assert designchecks.waived(
        {"waived_by": "WAIV-001"}, designchecks.approved_waivers(snap), "verilator"
    )
    assert not designchecks.waived(
        {"waived_by": None}, designchecks.approved_waivers(snap), "verilator"
    )


def test_lint_needs_a_fresh_current_run(snap):
    gone = phase3kit.remove_run(snap, "lint")
    fails(
        gone, "lint_clean", "no fresh lint run of target pilot; run `npu-eda lint --target pilot`"
    )
    stale = phase3kit.changed_input(snap, "pilot/tt/src/project.v")
    fails(stale, "lint_clean", "no fresh lint run of target pilot (1 stale or of an older engine)")
    old = add_run(gone, eda_record("lint", {}, {"findings": []}, version="0"))
    fails(old, "lint_clean", "(1 stale or of an older engine)")


def test_dft_rules_clean(snap):
    assert run(snap, "dft_rules_clean")[0]
    warning = {"rule": "clock-gating", "severity": "warning", "object": "u_cg", "waived_by": None}
    error = {
        "rule": "comb-loop",
        "severity": "error",
        "object": "u_mac/acc",
        "waived_by": "WAIV-001",
    }
    noisy = results(snap, "dftcheck", lambda d: d["results"].update(findings=[warning]))
    assert run(noisy, "dft_rules_clean")[0]
    looped = results(snap, "dftcheck", lambda d: d["results"].update(findings=[error]))
    # WAIV-001 is a verilator waiver: it cannot waive a DFT rule.
    fails(looped, "dft_rules_clean", "1 unwaived errors: comb-loop at u_mac/acc")
    row = waiver("WAIV-008", "dft", "comb-loop", "pilot/tt/src/mac_array.v", "ring oscillator")
    dft_waived = edit(looped, WAIVERS, "| WAIV-002 |", row + "| WAIV-002 |")
    dft_waived = results(
        dft_waived,
        "dftcheck",
        lambda d: d["results"].update(findings=[{**error, "waived_by": "WAIV-008"}]),
    )
    assert run(dft_waived, "dft_rules_clean")[0]
    unwaived = results(
        snap,
        "dftcheck",
        lambda d: d["results"].update(findings=[{**error, "waived_by": "WAIV-002"}]),
    )
    fails(unwaived, "dft_rules_clean", "1 unwaived errors: comb-loop at u_mac/acc")
    fails(
        phase3kit.remove_run(snap, "dftcheck"), "dft_rules_clean", "npu-eda dftcheck --target pilot"
    )


# ---------------------------------------------------------------- waivers_valid


def test_waivers_valid(snap):
    assert run(snap, "waivers_valid") == (True, "2 waivers (1 Approved); none expired or stale")
    fails(checks.with_files(snap, {WAIVERS: None}), "waivers_valid", f"{WAIVERS} is missing")
    fails(
        edit(snap, WAIVERS, "| verilator | UNUSEDSIGNAL |", "| lint | UNUSEDSIGNAL |"),
        "waivers_valid",
        "[enum]",
    )
    fails(
        checks.with_files(snap, {WAIVERS: "# Waivers\n\nNone.\n"}),
        "waivers_valid",
        "waivers.md has no Waiver table",
    )


def test_an_empty_waiver_table_is_allowed_without_runs_to_waive(snap):
    header = "| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |"
    empty = "# Waivers\n\n" + header + "\n| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
    assert run(checks.with_files(snap, {WAIVERS: empty}), "waivers_valid") == (
        True,
        "0 waivers (0 Approved); none expired or stale",
    )


def test_waivers_expire(snap):
    g4 = edit(snap, WAIVERS, "| G7 | Approved |", "| G4 | Approved |")
    fails(g4, "waivers_valid", "WAIV-001 expired when G4 was recorded (passed)")
    dated = edit(snap, WAIVERS, "| G7 | Approved |", "| 2026-12-01 | Approved |")
    fails(dated, "waivers_valid", "WAIV-001 expired on 2026-12-01 (today is 2026-12-17)")
    future = edit(snap, WAIVERS, "| G7 | Approved |", "| 2027-01-01 | Approved |")
    assert run(future, "waivers_valid")[0]
    no_gates = with_state(g4, gates="broken")
    assert run(no_gates, "waivers_valid")[0]


def test_a_waiver_cannot_carry_a_finding_through_its_expiry_gate(snap):
    at_g5 = edit(snap, WAIVERS, "| G7 | Approved |", "| G5 | Approved |")
    assert run(at_g5, "waivers_valid")[0]
    judged = dataclasses.replace(at_g5, gate="G5")
    fails(
        judged,
        "waivers_valid",
        "WAIV-001 expires at G5, which G5 reaches; fix the finding or renew it",
    )
    assert run(dataclasses.replace(snap, gate="G5"), "waivers_valid")[0]
    seen = {}

    def spy(found, _artifacts):
        seen["gate"] = found.gate
        return True, "seen"

    registry = {"spy": checks.CheckSpec("spy", spy)}
    gate = gates.GateDef("G5", "RTL freeze", "S8", "S9", "auto", (), ("spy",), ())
    gates.run_gate(gate, snap, registry=registry)
    assert seen == {"gate": "G5"}


def test_a_waiver_that_waives_nothing_is_stale(snap):
    quiet = results(snap, "lint", lambda d: d["results"].update(findings=[]))
    fails(quiet, "waivers_valid", "WAIV-001 (verilator UNUSEDSIGNAL) waives nothing in RUN-")
    other_tool = results(snap, "lint", lambda d: d["results"]["findings"][0].update(tool="verible"))
    fails(other_tool, "waivers_valid", "waives nothing")
    dft = waiver("WAIV-003", "dft", "latch", "pilot/tt/src/sram_bank.v", "x")
    with_dft = edit(snap, WAIVERS, "| WAIV-002 |", dft + "| WAIV-002 |")
    fails(with_dft, "waivers_valid", "WAIV-003 (dft latch) waives nothing")
    latch = {
        "rule": "latch",
        "severity": "error",
        "object": "u_sram",
        "waived_by": "WAIV-003",
        "tool": "yosys",
    }
    used = results(with_dft, "dftcheck", lambda d: d["results"].update(findings=[latch]))
    assert run(used, "waivers_valid")[0]
    no_runs = phase3kit.remove_run(phase3kit.remove_run(with_dft, "dftcheck"), "lint")
    assert run(no_runs, "waivers_valid")[0]


# ---------------------------------------------------------------- cdc_reviewed


def test_cdc_reviewed(snap):
    assert run(snap, "cdc_reviewed") == (True, "2 judged crossings reviewed; signed off")
    fails(checks.with_files(snap, {CDC: None}), "cdc_reviewed", f"{CDC} is missing")
    fails(edit(snap, CDC, "| Reviewed |", "| OK |"), "cdc_reviewed", "[enum]")
    unreviewed = edit(
        snap, CDC, "| pcie_clk | core_clk | cmd |", "| pcie_clk | core_clk | cmd_valid |"
    )
    detail = fails(
        unreviewed, "cdc_reviewed", "pcie_clk -> core_clk cmd (BLK-host-if) has no CDC review row"
    )
    assert "review row pcie_clk -> core_clk cmd_valid is not a row of the S5 CDC table" in detail


def test_a_crossing_may_be_waived(snap):
    waived = edit(snap, CDC, "| Reviewed |", "| WAIV-004 |")
    fails(waived, "cdc_reviewed", "WAIV-004 is not an Approved cdc waiver")
    row = waiver(
        "WAIV-004", "cdc", "async-fifo", "pilot/tt/src/host_if.v", "same clock in the pilot"
    )
    approved = edit(waived, WAIVERS, "| WAIV-002 |", row + "| WAIV-002 |")
    assert run(approved, "cdc_reviewed")[0]


def test_cdc_instances_must_exist(snap):
    fails(
        edit(snap, CDC, "host_if.u_cmd_fifo", "host_if.u_fifo"),
        "cdc_reviewed",
        "host_if.u_fifo: module host_if has no instance u_fifo",
    )
    fails(
        edit(snap, CDC, "host_if.u_cmd_fifo", "pcie.u_cmd_fifo"),
        "cdc_reviewed",
        "pcie.u_cmd_fifo: pcie is not a module of the Module table",
    )
    undeclared = checks.with_files(snap, {"pilot/tt/src/async_fifo.v": None})
    fails(
        edit(undeclared, CDC, "host_if.u_cmd_fifo", "async_fifo"),
        "cdc_reviewed",
        "async_fifo: no source of the judged target declares module async_fifo",
    )
    assert run(edit(snap, CDC, "host_if.u_cmd_fifo", "async_fifo"), "cdc_reviewed")[0]


def test_cdc_crossings_outside_the_judged_blocks_need_no_review(snap):
    budget = UARCH + "block-budget.md"
    outside = edit(
        snap, budget, "| BLK-host-if | Area (pilot) |", "| BLK-host-if | Area (production) |"
    )
    passed, detail = run(
        edit(outside, CDC, "| pcie_clk | core_clk | cmd |", "| pcie_clk | core_clk | x |"),
        "cdc_reviewed",
    )
    assert (
        not passed
        and "is not a row of the S5 CDC table" in detail
        and "has no CDC review" not in detail
    )
    unsigned = edit(snap, CDC, "| rtl-designer | cdc |", "| rtl-designer | rtl |")
    fails(unsigned, "cdc_reviewed", "no dated sign-off by rtl-designer (cdc)")


# ---------------------------------------------------------------- sdc_valid


def test_sdc_valid(snap):
    passed, detail = run(snap, "sdc_valid")
    assert passed and detail.startswith(f"{SDC} (2 clocks, 1 exceptions)")
    clock_reset = UARCH + "clock-reset.md"
    fails(checks.with_files(snap, {clock_reset: None}), "sdc_valid", f"{clock_reset} is missing")
    fails(edit(snap, CONFIG, f'sdc = "{SDC}"\n', ""), "sdc_valid", "target pilot names no sdc file")
    fails(checks.with_files(snap, {SDC: None}), "sdc_valid", f"{SDC} is missing")
    fails(
        edit(snap, SDC, "-period 1.000 [get_ports clk]", "-period 1.000 [get_ports {clk]"),
        "sdc_valid",
        "unbalanced brackets",
    )


def test_sdc_clocks_follow_the_clock_table(snap):
    fails(
        edit(snap, SDC, "-period 1.000", "-period 1.2"),
        "sdc_valid",
        "core_clk: -period 1.2 ns but the Clock table's 1000 MHz needs 1 ns",
    )
    fails(
        edit(snap, SDC, "create_clock -name pcie_clk -period 4.000\n", ""),
        "sdc_valid",
        "pcie_clk (250 MHz) has no create_clock -name pcie_clk",
    )
    budget = UARCH + "block-budget.md"
    outside = edit(
        snap, budget, "| BLK-host-if | Area (pilot) |", "| BLK-host-if | Area (production) |"
    )
    assert run(edit(outside, SDC, "create_clock -name pcie_clk -period 4.000\n", ""), "sdc_valid")[
        0
    ]


def test_sdc_exceptions_need_a_reason_or_an_approved_waiver(snap):
    bare = edit(snap, SDC, " ;# reason: asynchronous reset, released by a synchroniser", "")
    fails(
        bare,
        "sdc_valid",
        f"{SDC}: line 7: set_false_path has no '# reason: ...' or '# WAIV-NNN' comment",
    )
    cited = edit(snap, SDC, "reason: asynchronous reset, released by a synchroniser", "WAIV-005")
    fails(
        cited,
        "sdc_valid",
        f"{SDC}:7: set_false_path cites WAIV-005, which is not an Approved sdc waiver",
    )
    row = waiver("WAIV-005", "sdc", "set_false_path", "constraints/sdc/pilot.sdc:7", "async reset")
    assert run(edit(cited, WAIVERS, "| WAIV-002 |", row + "| WAIV-002 |"), "sdc_valid")[0]


def test_sdc_io_delays_cover_the_top_ports(snap):
    no_out = edit(
        snap,
        SDC,
        "[get_ports {uo_out[*] uio_out[*] uio_oe[*]}]",
        "[get_ports {uo_out[*] uio_out[*]}]",
    )
    fails(
        no_out,
        "sdc_valid",
        f"{SDC}: output uio_oe has no set_output_delay "
        "(or an Approved sdc waiver with Rule io-delay)",
    )
    row = waiver("WAIV-006", "sdc", "io-delay", "uio_o*", "static output enables")
    assert run(edit(no_out, WAIVERS, "| WAIV-002 |", row + "| WAIV-002 |"), "sdc_valid")[0]
    no_in = edit(snap, SDC, "{ui_in[*] uio_in[*] ena}", "{ui_in[*] uio_in[*]}")
    fails(no_in, "sdc_valid", "input ena has no set_input_delay")
    top = edit(snap, CONFIG, f'top = "{TOP}"', 'top = "tt_um_other"')
    fails(top, "sdc_valid", "target pilot: no source declares the top module tt_um_other")
    inout = edit(snap, "pilot/tt/src/project.v", "input  wire       ena,", "inout  wire       ena,")
    inout = edit(inout, SDC, "{ui_in[*] uio_in[*] ena}", "{ui_in[*] uio_in[*]}")
    detail = fails(inout, "sdc_valid", "inout ena has no set_input_delay")
    assert "inout ena has no set_output_delay" in detail


# ---------------------------------------------------------------- registers_implemented


def test_registers_implemented(snap):
    assert run(snap, "registers_implemented") == (
        True,
        "3 registers of the judged blocks in 2 generated files (register map 0.1)",
    )
    regs = UARCH + "register-map.md"
    fails(checks.with_files(snap, {regs: None}), "registers_implemented", f"{regs} is missing")
    gone = checks.with_files(snap, dict.fromkeys(phase3kit.REGS))
    fails(
        gone,
        "registers_implemented",
        "no generated register RTL (rtl/regs/gen/*.sv or a judged target's source with the "
        "regmap.py header); run regmap.py --emit-sv",
    )
    moved = checks.with_files(
        gone,
        {
            f"pilot/tt/src/{module}.v": phase3kit.regs_file(module, names)
            for module, names in phase3kit.REGS.values()
        },
    )
    assert run(moved, "registers_implemented") == (
        True,
        "3 registers of the judged blocks in 2 generated files (register map 0.1)",
    )
    mac = "pilot/tt/src/mac_array_regs.v"
    stale = checks.with_files(moved, {mac: phase3kit.regs_file("mac_array_regs", ("CFG",), "0.0")})
    fails(stale, "registers_implemented", f"{mac} is stale")
    unheaded = checks.with_files(moved, {mac: "module mac_array_regs; endmodule\n"})
    fails(
        unheaded, "registers_implemented", "BLK-mac-array CFG is not in the generated register RTL"
    )
    budget = UARCH + "block-budget.md"
    none = gone
    for block in ("BLK-host-if", "BLK-mac-array"):
        none = edit(none, budget, f"| {block} | Area (pilot) |", f"| {block} | Area (production) |")
    assert run(none, "registers_implemented") == (True, "no registers on the judged blocks")


def test_registers_implemented_reads_what_regmap_writes(snap):
    """regmap.py --emit-sv names a register by its <NAME>_MASK constant and <name>_q signal."""
    header = f"// Generated by regmap.py from {phase3kit.REGISTER_MAP} version 0.1 -- do not edit\n"
    emitted = (
        header
        + "module mac_array_regs (input logic pclk, output logic [15:0] cfg_q);\n"
        + "  // Register CFG @ 0x0, 16 bits, RW, reset 0x0\n"
        + "  localparam logic [15:0] CFG_MASK = 16'hffff;\nendmodule\n"
    )
    mac = "rtl/regs/gen/mac_array_regs.sv"
    assert run(checks.with_files(snap, {mac: emitted}), "registers_implemented")[0]
    # The name in a comment, or as part of another identifier, does not count.
    for body in ("  // Register CFG\n", "  localparam int CFG_MASKED = 1;\n", "  wire cfg_q;\n"):
        other = header + "module mac_array_regs (input logic pclk);\n" + body + "endmodule\n"
        fails(
            checks.with_files(snap, {mac: other}),
            "registers_implemented",
            "BLK-mac-array CFG is not in the generated register RTL",
        )


def test_generated_registers_are_current(snap):
    host = "rtl/regs/gen/host_if_regs.sv"
    stale = checks.with_files(
        snap, {host: phase3kit.regs_file("host_if_regs", ("CTRL", "STATUS"), "0.0")}
    )
    fails(
        stale,
        "registers_implemented",
        f"{host} is stale: generated from version 0.0, register-map.md is 0.1",
    )
    other = edit(snap, host, "micro-architecture/register-map.md", "micro-architecture/regs.md")
    fails(
        other,
        "registers_implemented",
        f"{host} was generated from docs/architecture-and-plan/micro-architecture/regs.md",
    )
    hand = edit(snap, host, "// Generated by regmap.py", "// Written by hand")
    fails(hand, "registers_implemented", f"{host}: the first line is not the regmap.py header")
    lost = edit(snap, host, "localparam int STATUS", "localparam int STAT")
    fails(lost, "registers_implemented", "BLK-host-if STATUS is not in the generated register RTL")
    lower = edit(snap, host, "localparam int STATUS", "localparam int status")
    assert run(lower, "registers_implemented")[0]


def test_an_unversioned_register_map(snap):
    regs = UARCH + "register-map.md"
    text = snap.files[regs]
    plain = text.replace(
        "| HOLEN1-AP-REG | 0.1 | Draft | 2026-12-16 | chief-architect |\n", ""
    ).replace(
        "| Document | Version | Status | Date | Owner |\n| --- | --- | --- | --- | --- |\n", ""
    )
    unversioned = checks.with_files(snap, {regs: plain})
    fails(unversioned, "registers_implemented", "register-map.md is unversioned")


# ---------------------------------------------------------------- tile_valid


def test_tile_top_file_may_be_named_after_its_module(snap):
    old, new = "pilot/tt/src/project.v", f"pilot/tt/src/{TOP}.v"
    renamed = checks.with_files(snap, {old: None, new: snap.files[old]})
    renamed = edit(renamed, RTL, f"| {old} |", f"| {new} |")
    for name in ("rtl_plan_valid", "tile_valid", "registers_implemented"):
        passed, detail = run(renamed, name)
        assert passed, (name, detail)


def test_tile_valid(snap):
    passed, detail = run(snap, "tile_valid")
    assert passed and detail.endswith(
        "(sky130, 1x1 tiles, top tt_um_hole_n1); 5 pins mapped; signed off"
    )
    assert run(with_state(snap, pilot="fpga"), "tile_valid") == (True, "no open-shuttle pilot")
    fails(checks.with_files(snap, {TILE: None}), "tile_valid", f"{TILE} is missing")
    fails(
        checks.with_files(snap, {layout.TT_INFO: None}),
        "tile_valid",
        f"{layout.TT_INFO} is missing",
    )
    fails(
        edit(
            snap,
            TILE,
            "| ui_in[4] | wake | BLK-host-if | in |",
            "| ui_in[4] | wake | BLK-host-if | out |",
        ),
        "tile_valid",
        "[pin-direction]",
    )


WAKE_PIN = "| ui_in[4] | wake | BLK-host-if | in | Wake pin |"
FIXED_PINS = (
    "| clk | clk | BLK-host-if | in | Tile clock |\n"
    "| rst_n | rst_n | BLK-host-if | in | Reset, active low |\n"
    "| ena | ena | BLK-host-if | in | Tile enable |"
)


def test_the_fixed_tile_pins_need_no_port_table_row(snap):
    """Finding P-09: clk, rst_n and ena are Tiny Tapeout's own pins, not ports of the design."""
    fixed = edit(snap, TILE, WAKE_PIN, f"{WAKE_PIN}\n{FIXED_PINS}")
    passed, detail = run(fixed, "tile_valid")
    assert passed, detail
    assert detail.endswith(
        "8 pins mapped (fixed Tiny Tapeout pins that need no Port-table row: clk, rst_n, ena); "
        "signed off"
    )
    fails(
        edit(fixed, TILE, "| ui_in[4] | wake |", "| ui_in[4] | clk |"),
        "tile_valid",
        "ui_in[4]: BLK-host-if.clk is not an external port of the Port table",
    )
    fails(
        edit(fixed, TILE, "| clk | clk | BLK-host-if | in |", "| clk | clk | BLK-host-if | out |"),
        "tile_valid",
        "[pin-direction]",
    )
    fails(
        edit(fixed, TILE, "| ena | ena | BLK-host-if |", "| ena | ena | host |"),
        "tile_valid",
        "[bad-id]",
    )


def test_tile_valid_does_not_read_the_pin_map_of_the_interface_spec(snap):
    """Known limit (contract §6): the S3 pin map is a prose table, judged at G5-H15.

    The kit's tile uses ``ui_in[4]`` as the ``wake`` input; an interface spec
    frozen at G2 that gives the pin to another signal does not fail the check.
    """
    interfaces = snap.layout.path("interfaces")
    pin_map = (
        "\n### Pin map\n\n| Pin | Direction | Function |\n| --- | --- | --- |\n"
        "| `ui_in[3:0]` | in | Host lanes |\n| `ui_in[4]` | in | `mode`: 0 run, 1 test |\n"
    )
    frozen = checks.with_files(snap, {interfaces: snap.files[interfaces] + pin_map})
    passed, detail = run(frozen, "tile_valid")
    assert passed and "5 pins mapped" in detail, detail
    assert "interfaces" not in checks.REGISTRY["tile_valid"].reads


def test_tile_pins_and_ttcheck(snap):
    fails(
        edit(snap, TILE, "| ui_in[4] | wake |", "| ui_in[4] | wakeup |"),
        "tile_valid",
        "ui_in[4]: BLK-host-if.wakeup is not an external port of the Port table",
    )
    fails(
        phase3kit.remove_run(snap, "ttcheck"),
        "tile_valid",
        "no fresh ttcheck run of target pilot; run `npu-eda tt check --target pilot`",
    )
    errors = results(
        snap,
        "ttcheck",
        lambda d: d["results"].update(errors=["info.yaml: tiles 9x9 is not offered"]),
    )
    fails(errors, "tile_valid", "1 Tiny Tapeout errors: info.yaml: tiles 9x9 is not offered")
    fails(
        results(snap, "ttcheck", lambda d: d["results"].update(errors="none")),
        "tile_valid",
        "results.errors is not a list",
    )
    fails(
        edit(snap, TILE, "| rtl-designer | tile |", "| rtl-designer | rtl |"),
        "tile_valid",
        "rtl-designer (tile)",
    )


# ---------------------------------------------------------------- synth_fits


def test_synth_fits_names_the_largest_module(snap):
    """Finding P-12: the per-block evidence is in the detail; the pass rule is the tile's."""
    assert run(snap, "synth_fits")[1].endswith(
        "is 49.9 % of the 18036 um2 tile (limit 60 %); latches 0; largest module mac_array "
        "5400 um2 (700 cells, with the instances below it)"
    )
    for odd in ("none", [7, {"module": "x"}]):
        unlisted = results(snap, "synth", lambda d, odd=odd: d["results"].update(modules=odd))
        passed, detail = run(unlisted, "synth_fits")
        assert passed and detail.endswith("latches 0; no module below the top in this run")
    old = results(snap, "synth", lambda d: d["results"].pop("modules"))
    passed, detail = run(old, "synth_fits")
    assert passed, "a run recorded before the field existed still judges the tile"
    assert detail.endswith(
        "latches 0; no per-module areas in this run (`npu-eda synth` records them)"
    )
    over = results(snap, "synth", lambda d: d["results"]["modules"][1].update(area_um2=99999.0))
    assert run(over, "synth_fits")[0], "module areas are evidence for the reviewer, not a rule"


def test_synth_fits(snap):
    assert "is 49.9 % of the 18036 um2 tile (limit 60 %); latches 0" in run(snap, "synth_fits")[1]
    fails(phase3kit.remove_run(snap, "synth"), "synth_fits", "npu-eda synth --target pilot")
    big = results(snap, "synth", lambda d: d["results"].update(area_um2=12000.0))
    fails(
        big,
        "synth_fits",
        "12000 um2 (estimate) is 66.5 % of the 18036 um2 tile (limit 60 %): "
        "does not fit with 40 % headroom",
    )
    raised = dataclasses.replace(snap, params={"tile_area_headroom_pct": 60.0})
    fails(raised, "synth_fits", "limit 40 %")
    unfit = results(snap, "synth", lambda d: d["results"].update(fits=False))
    fails(unfit, "synth_fits", "does not fit")
    blank = results(snap, "synth", lambda d: d["results"].update(tile_area_um2=None))
    fails(blank, "synth_fits", "results.area_um2 and tile_area_um2 must be numbers (estimate)")


def test_synth_latches(snap):
    fails(
        results(snap, "synth", lambda d: d["results"].update(latches="?")),
        "synth_fits",
        "results.latches is not a number",
    )
    latched = results(snap, "synth", lambda d: d["results"].update(latches=1))
    fails(latched, "synth_fits", "1 latches; the latest dftcheck run waives 0 latch findings")
    latch = {"rule": "latch", "severity": "error", "object": "u_sram/mem", "waived_by": "WAIV-007"}
    row = waiver(
        "WAIV-007", "dft", "latch", "pilot/tt/src/sram_bank.v", "latch-based register file"
    )
    waived = edit(latched, WAIVERS, "| WAIV-002 |", row + "| WAIV-002 |")
    waived = results(waived, "dftcheck", lambda d: d["results"].update(findings=[latch]))
    dftcheck = phase3kit.run_id(snap, "dftcheck")
    passed, detail = run(waived, "synth_fits")
    assert passed and f"; 1 latches waived in {dftcheck}; largest module " in detail, detail
    half = results(
        waived,
        "dftcheck",
        lambda d: d["results"].update(findings=[latch, {**latch, "waived_by": None}]),
    )
    fails(half, "synth_fits", "waives 1 latch findings")
    fails(phase3kit.remove_run(latched, "dftcheck"), "synth_fits", "waives 0 latch")


def test_synth_blackboxes(snap):
    named = results(snap, "synth", lambda d: d["results"].update(blackboxes=["sky130_sram_1kbyte"]))
    fails(
        named, "synth_fits", "blackboxes not declared as macros in the IP table: sky130_sram_1kbyte"
    )
    declared = edit(named, RTL, "| valid/ready, gray pointers |", "| sky130_sram_1kbyte macro |")
    assert run(declared, "synth_fits")[0]
    counted = results(snap, "synth", lambda d: d["results"].update(blackboxes=2))
    fails(counted, "synth_fits", "2 unnamed blackboxes")
    assert run(results(snap, "synth", lambda d: d["results"].update(blackboxes=0)), "synth_fits")[0]
    fails(
        results(snap, "synth", lambda d: d["results"].update(blackboxes="x")),
        "synth_fits",
        "results.blackboxes is not a list",
    )
    assert run(results(snap, "synth", lambda d: d["results"].pop("blackboxes")), "synth_fits")[0]


def test_synth_of_a_production_target(snap):
    prod = production(snap)
    fails(prod, "synth_fits", "npu-eda synth --target production")
    record = eda_record(
        "synth",
        {},
        {"total_cells": 90000, "latches": 0, "area_method": "liberty"},
        target="production",
    )
    passed, detail = run(add_run(prod, record), "synth_fits")
    assert passed and detail == (
        f"{record.id}: 90000 cells (liberty); latches 0; "
        "no per-module areas in this run (`npu-eda synth` records them)"
    )


# ---------------------------------------------------------------- tests_pass


HOST_ROW = "| VP-005 | BLK-host-if | cocotb | Pass |"
PLAN = UARCH + "verification-plan.md"


def test_every_judged_block_has_a_passing_cocotb_test(snap):
    """Finding P-14: a plan without S6 rows asks nothing, so every judged block is tested."""
    formal_only = edit(snap, STATUS, HOST_ROW, "| VP-005 | BLK-mac-array | cocotb | Pass |")
    fails(
        formal_only,
        "tests_pass",
        "BLK-host-if has no Pass cocotb test in the latest fresh sim run of target pilot",
    )
    planned = edit(snap, STATUS, HOST_ROW, "| VP-005 | BLK-host-if | cocotb | Planned |")
    detail = fails(planned, "tests_pass", "TEST-005 is Planned but RUN-")
    assert "BLK-host-if has no Pass cocotb test" in detail

    def drop(data):
        data["results"]["tests"] = data["results"]["tests"][:3]

    not_run = results(snap, "sim", drop)
    detail = fails(not_run, "tests_pass", "TEST-005 is Pass but", "did not run it")
    assert "BLK-host-if has no Pass cocotb test" in detail
    assert designchecks.tested_blocks(not_run) == {"BLK-mac-array", "BLK-softmax", "BLK-sram"}
    assert designchecks.tested_blocks(phase3kit.remove_run(snap, "sim")) == set()


def test_the_detail_counts_the_tested_blocks_and_the_s6_rows(snap):
    """The rule on S6 rows is vacuous for a plan written before Phase 3: say so in the detail.

    The kit's plan stages each of its four pilot blocks in S6 (VP-001, VP-002,
    VP-008 and VP-005), as G4 ``verification_planned`` asks since 0.7.0.
    """
    assert run(snap, "tests_pass") == (
        True,
        "5 tests agree with the sim runs; 4 judged blocks tested; 4 S6 rows covered",
    )
    no_s6 = edit(snap, PLAN, "| S6 |", "| S7 |", count=4)
    assert run(no_s6, "tests_pass") == (
        True,
        "5 tests agree with the sim runs; 4 judged blocks tested; 0 S6 rows covered",
    )


def test_tests_pass(snap):
    assert run(snap, "tests_pass")[0]
    fails(checks.with_files(snap, {STATUS: None}), "tests_pass", f"{STATUS} is missing")
    fails(edit(snap, STATUS, "| cocotb | Pass |", "| cocotb | Passed |"), "tests_pass", "[enum]")
    unknown = edit(snap, STATUS, "| VP-005 | BLK-host-if |", "| VP-099 | BLK-dsp |")
    detail = fails(unknown, "tests_pass", "tests of undefined VP rows: VP-099")
    assert "tests of undefined blocks: BLK-dsp" in detail


def test_cocotb_rows_agree_with_the_sim_run(snap):
    fails(
        edit(
            snap,
            STATUS,
            "| VP-002 | BLK-softmax | cocotb | Pass |",
            "| VP-002 | BLK-softmax | cocotb | Planned |",
        ),
        "tests_pass",
        "TEST-002 is Planned but RUN-",
    )
    fails(
        edit(
            snap,
            STATUS,
            "| VP-002 | BLK-softmax | cocotb | Pass |",
            "| VP-002 | BLK-softmax | cocotb | Fail |",
        ),
        "tests_pass",
        "TEST-002 is Fail but",
        "reports it pass",
    )
    renamed = edit(snap, STATUS, "test_softmax_vectors", "test_softmax_rows")
    fails(renamed, "tests_pass", "TEST-002 is Pass but", "did not run it")
    elsewhere = edit(snap, STATUS, "pilot/tt/test/test_softmax.py", "tb/softmax/test_softmax.py")
    fails(
        elsewhere, "tests_pass", "TEST-002: tb/softmax/test_softmax.py is in no target's sim_dirs"
    )
    no_sim = phase3kit.remove_run(snap, "sim")
    detail = fails(no_sim, "tests_pass", "TEST-001: no fresh sim run of target pilot")
    assert "\n" not in detail


def test_no_test_fails_and_s6_rows_pass(snap):
    def fail_one(data):
        data["results"]["tests"][1]["status"] = "fail"

    failing = results(snap, "sim", fail_one)
    failing = edit(
        failing,
        STATUS,
        "| VP-002 | BLK-softmax | cocotb | Pass |",
        "| VP-002 | BLK-softmax | cocotb | Fail |",
    )
    detail = fails(
        failing,
        "tests_pass",
        "1 failing tests: pilot/tt/test/test_softmax.py::test_softmax_vectors",
    )
    assert "VP-002 (S6, BLK-softmax) has no Pass test" in detail
    planned = edit(
        snap,
        STATUS,
        "| VP-005 | BLK-host-if | formal | Planned |",
        "| VP-005 | BLK-host-if | formal | Pass |",
    )
    assert run(planned, "tests_pass")[0]


def test_tests_of_a_production_target(snap):
    prod = production(snap)
    detail = fails(prod, "tests_pass", "no fresh sim run of target production")
    assert "TEST-001" not in detail


# ---------------------------------------------------------------- golden_compared


GEMM_OP = "| GEMM | BLK-mac-array | pilot | Implemented | — |"
SOFTMAX_OP = "| softmax | BLK-softmax | pilot | Implemented | — |"
OP_HEADER = "| Op | Block | Target | Status | Note |"


def compared(snap, ops: int, deferred: int, target: str = "pilot") -> str:
    """The detail of a passing golden_compared: the ops compared and the ops deferred."""
    return (
        f"{ops} ops: each has a golden vector file named by a test file of the passing sim run "
        f"{phase3kit.run_id(snap, 'sim')} (the literal path is in a Python file of the folders "
        "run; G5-H2 confirms the test reads the file and compares every line); "
        f"{deferred} deferred (Op implementation table: Deferred or not of target {target}; "
        "G5-H16 reviews the reasons)"
    )


def test_golden_compared(snap):
    passed, detail = run(snap, "golden_compared")
    assert passed and detail == compared(snap, 2, 0), (
        "the check sees the path in a test file, not the comparison (finding P-13), and counts "
        "the ops the Op implementation table defers"
    )
    numerics = "docs/architecture-and-plan/architecture/numerics.md"
    fails(checks.with_files(snap, {numerics: None}), "golden_compared", f"{numerics} is missing")
    fails(checks.with_files(snap, {RTL: None}), "golden_compared", f"{RTL} is missing")
    read_one = results(
        snap, "sim", lambda d: d["results"].update(vectors=["model/vectors/gemm_w4a8.jsonl"])
    )
    fails(
        read_one,
        "golden_compared",
        "softmax: model/vectors/softmax_i8.jsonl is not named by a test file of RUN-",
    )
    broken = results(snap, "sim", lambda d: d["results"].update(vectors="all"))
    fails(broken, "golden_compared", "GEMM:", "softmax:")


def test_golden_compared_needs_a_passing_run(snap):
    failed = results(snap, "sim", lambda d: d.update(ok=False))
    fails(failed, "golden_compared", "is not named by a test file of any passing fresh sim run")
    empty = results(snap, "sim", lambda d: d["results"].update(tests=[]))
    fails(empty, "golden_compared", "is not named by a test file of any passing fresh sim run")
    fails(phase3kit.remove_run(snap, "sim"), "golden_compared", "any passing fresh sim run")


ISA = "docs/architecture-and-plan/architecture/isa.md"
NUMERICS = "docs/architecture-and-plan/architecture/numerics.md"
MANIFEST = "model/vectors/manifest.toml"
CONV_OP = (
    "| convolution | INT8 | INT8 | INT32 | INT8 | integer MAC | 0 | lsb | "
    "npu_golden.conv.conv_i8 | REQ-NUM-001 |"
)
CONV_ROW = (
    "| 0x04 | CONV | descriptor | src, dst, k | Convolution (production die only) | "
    "convolution | BLK-mac-array | REQ-NUM-001 |"
)
CONV_VECTORS = (
    '\n[[vector]]\nop = "convolution"\nfunction = "npu_golden.conv.conv_i8"\n'
    'file = "model/vectors/conv_i8.jsonl"\n'
)


def shared_block(snap):
    """The kit with BLK-mac-array shared by the pilot and the production die.

    Its ISA rows also name a convolution that only the production die runs,
    with a golden function and vectors, as in ``examples/adas-vision-soc``
    (``BLK-cnn-array``); the pilot tile implements and tests GEMM alone.
    """
    more = edit(snap, NUMERICS, "| softmax | — |", f"{CONV_OP}\n| softmax | — |")
    more = edit(more, ISA, "| 0x02 | SOFTMAX |", f"{CONV_ROW}\n| 0x02 | SOFTMAX |")
    return checks.with_files(more, {MANIFEST: more.files[MANIFEST] + CONV_VECTORS})


def op_row(op: str, block: str, target: str, status: str, note: str = "—") -> str:
    """Render one Op implementation row."""
    return f"| {op} | {block} | {target} | {status} | {note} |"


CONV_DEFERRED = op_row(
    "convolution", "BLK-mac-array", "production", "Deferred", "Production die only: no line buffer"
)


def with_op(snap, row: str):
    """Add a row to the kit's Op implementation table."""
    return edit(snap, RTL, SOFTMAX_OP, f"{SOFTMAX_OP}\n{row}")


def test_golden_compared_demands_a_row_for_every_op_of_a_block_the_pilot_shares(snap):
    """The shared-block case (contract §6): the ISA gives the pairs, the Op table decides each."""
    shared = shared_block(snap)
    assert designchecks.isa_ops(shared) == (
        [("GEMM", "BLK-mac-array"), ("convolution", "BLK-mac-array"), ("softmax", "BLK-softmax")],
        [],
    )
    detail = fails(
        shared, "golden_compared", "convolution in BLK-mac-array has no Op implementation row"
    )
    assert "GEMM" not in detail and "softmax" not in detail, "the gate cannot pass by omission"
    implemented = with_op(shared, op_row("convolution", "BLK-mac-array", "pilot", "Implemented"))
    detail = fails(
        implemented,
        "golden_compared",
        "convolution: model/vectors/conv_i8.jsonl is not named by a test file of RUN-",
    )
    assert "GEMM:" not in detail and "softmax:" not in detail
    both = with_op(shared, op_row("convolution", "BLK-mac-array", "both", "Implemented"))
    fails(both, "golden_compared", "convolution: model/vectors/conv_i8.jsonl is not named")
    moved = ("| convolution | BLK-mac-array |", "| convolution | BLK-sram |")
    own_block = edit(outside_pilot(shared), ISA, *moved)
    assert run(own_block, "golden_compared") == (True, compared(snap, 2, 0)), (
        "an op of a block the pilot does not hold needs no row"
    )
    fails(
        with_op(own_block, op_row("convolution", "BLK-sram", "production", "Deferred", "later")),
        "golden_compared",
        "convolution in BLK-sram is not an op that an ISA row of a judged block names",
    )


def test_golden_compared_asks_only_for_the_ops_implemented_for_the_judged_target(snap):
    """A pilot that implements GEMM alone defers the convolution and owes no vectors for it."""
    shared = with_op(shared_block(snap), CONV_DEFERRED)
    assert run(shared, "golden_compared") == (True, compared(snap, 2, 1))
    one_row = edit(shared, ISA, CONV_ROW + "\n", "")
    one_row = edit(one_row, ISA, "| Matrix multiply | GEMM |", "| Multiply | GEMM; convolution |")
    assert run(one_row, "golden_compared") == (True, compared(snap, 2, 1)), (
        "one ISA row with a pilot op and a production op, as in examples/adas-vision-soc"
    )
    module_both = edit(shared, RTL, "| BLK-mac-array | pilot |", "| BLK-mac-array | both |")
    assert run(module_both, "golden_compared") == (True, compared(snap, 2, 1))
    other_die = edit(shared, RTL, CONV_DEFERRED, CONV_DEFERRED.replace("Deferred", "Implemented"))
    assert run(other_die, "golden_compared") == (True, compared(snap, 2, 1)), (
        "Implemented for the die G5 does not judge is not compared either"
    )
    lower = edit(shared, RTL, "| convolution | BLK-mac-array |", "| Convolution  | BLK-mac-array |")
    assert run(lower, "golden_compared")[0], "op names match as the ISA's Numerics cells do"


_DECLARED = st.tuples(
    st.sampled_from(layout.MODULE_TARGETS), st.sampled_from(layout.MODULE_STATUSES)
)


@settings(max_examples=40, deadline=None)
@given(gemm=_DECLARED, conv=_DECLARED, softmax=_DECLARED)
def test_only_the_ops_implemented_for_the_pilot_need_vectors(snap, gemm, conv, softmax):
    """Property: an op is compared exactly when its row is Implemented for pilot or both."""
    declared = {"GEMM": gemm, "convolution": conv, "softmax": softmax}
    blocks = {"GEMM": "BLK-mac-array", "convolution": "BLK-mac-array", "softmax": "BLK-softmax"}
    table = "\n".join(
        op_row(op, blocks[op], target, status, "the reason")
        for op, (target, status) in declared.items()
    )
    shared = edit(shared_block(snap), RTL, f"{GEMM_OP}\n{SOFTMAX_OP}", table)
    done = [
        op
        for op, (target, status) in declared.items()
        if status == "Implemented" and target in ("pilot", "both")
    ]
    passed, detail = run(shared, "golden_compared")
    assert passed == ("convolution" not in done), "the kit's tests name every file but the conv's"
    if passed and done:
        assert detail == compared(snap, len(done), 3 - len(done))
    elif passed:
        assert detail.startswith("no Numerics op is Implemented for target pilot; 3 deferred (")
    else:
        assert detail.startswith("convolution: model/vectors/conv_i8.jsonl is not named by")


def test_golden_compared_names_the_missing_op_table(snap):
    """No Op implementation table: the check fails and says which table (no old-rule fallback)."""
    wanted = (
        f"{RTL} has no Op implementation table ({OP_HEADER}) with a row for each of the 2 ops "
        "the ISA rows of the judged blocks name: GEMM in BLK-mac-array, softmax in BLK-softmax"
    )
    renamed = edit(snap, RTL, OP_HEADER, "| Operation | Block | Target | Status | Note |")
    assert run(renamed, "golden_compared") == (False, wanted)
    empty = edit(snap, RTL, f"{GEMM_OP}\n{SOFTMAX_OP}\n", "")
    assert run(empty, "golden_compared") == (False, wanted)
    no_ops = edit(renamed, ISA, "| GEMM | BLK-mac-array |", "| — | BLK-mac-array |")
    no_ops = edit(no_ops, ISA, "| softmax | BLK-softmax |", "| — | BLK-softmax |")
    assert run(no_ops, "golden_compared") == (
        True,
        "no ISA row of a judged block names a Numerics op",
    ), "nothing to declare, so no table is needed"


def test_golden_compared_wants_exactly_one_row_for_each_pair(snap):
    one = edit(snap, RTL, SOFTMAX_OP + "\n", "")
    assert run(one, "golden_compared") == (
        False,
        "softmax in BLK-softmax has no Op implementation row",
    )
    wrong_block = with_op(snap, op_row("softmax", "BLK-mac-array", "pilot", "Deferred", "later"))
    fails(
        wrong_block,
        "golden_compared",
        "softmax in BLK-mac-array is not an op that an ISA row of a judged block names",
    )
    unknown = with_op(snap, op_row("layernorm", "BLK-softmax", "pilot", "Deferred", "later"))
    fails(unknown, "golden_compared", "layernorm in BLK-softmax is not an op that an ISA row")
    twice = with_op(snap, op_row("gemm", "BLK-mac-array", "production", "Deferred", "later"))
    fails(twice, "golden_compared", "GEMM in BLK-mac-array has 2 Op implementation rows")
    bad_status = edit(snap, RTL, GEMM_OP, GEMM_OP.replace("Implemented", "Done"))
    fails(bad_status, "golden_compared", f"1 errors in {RTL}", "[enum]")
    unreasoned = edit(snap, RTL, GEMM_OP, GEMM_OP.replace("Implemented", "Deferred"))
    fails(unreasoned, "golden_compared", "[note] Status: a Deferred row needs a Note (the reason)")


def test_golden_compared_reports_an_isa_op_the_numerics_table_lacks(snap):
    odd = edit(snap, ISA, "| Matrix multiply | GEMM |", "| Matrix multiply | GEMM; rmsnorm |")
    assert designchecks.isa_ops(odd) == (
        [("GEMM", "BLK-mac-array"), ("softmax", "BLK-softmax")],
        ["rmsnorm (ISA, BLK-mac-array) is not an op of the Numerics table"],
    )
    fails(odd, "golden_compared", "rmsnorm (ISA, BLK-mac-array) is not an op of the Numerics table")


def test_a_block_may_defer_every_op_when_each_is_listed(snap):
    """An Implemented block none of whose ops is Implemented: allowed, every op being listed."""
    reason = "Not in this tile: the softmax runs on the host"
    softmax_off = edit(
        snap, RTL, SOFTMAX_OP, op_row("softmax", "BLK-softmax", "pilot", "Deferred", reason)
    )
    assert run(softmax_off, "golden_compared") == (True, compared(snap, 1, 1))
    assert run(softmax_off, "rtl_plan_valid")[0], "the block's module stays Implemented"
    none = edit(
        softmax_off, RTL, GEMM_OP, op_row("GEMM", "BLK-mac-array", "pilot", "Deferred", reason)
    )
    assert run(none, "golden_compared") == (
        True,
        "no Numerics op is Implemented for target pilot; 2 deferred (Op implementation table: "
        "Deferred or not of target pilot; G5-H16 reviews the reasons)",
    )
    unlisted = edit(softmax_off, RTL, GEMM_OP + "\n", "")
    fails(unlisted, "golden_compared", "GEMM in BLK-mac-array has no Op implementation row")


def test_golden_compared_reads_the_target_of_an_op_row(snap):
    """Target covers the judged target as in the Module table: `both` counts for either die."""
    fpga = production(snap)
    passed, detail = run(fpga, "golden_compared")
    assert passed and detail.startswith("no Numerics op is Implemented for target production; 2 ")
    op_both = edit(fpga, RTL, GEMM_OP, op_row("GEMM", "BLK-mac-array", "both", "Implemented"))
    fails(
        op_both,
        "golden_compared",
        "GEMM is Implemented for target production in BLK-mac-array, which has no Implemented "
        "module of that target in the Module table",
    )
    module = "| BLK-mac-array | pilot | Implemented |"
    both = edit(op_both, RTL, module, module.replace("pilot", "both"))
    fails(both, "golden_compared", "GEMM: model/vectors/gemm_w4a8.jsonl is not named by a test")


def test_golden_compared_reads_the_manifest(snap):
    manifest = "model/vectors/manifest.toml"
    fails(
        checks.with_files(snap, {manifest: "[[vector\n"}),
        "golden_compared",
        "the vector manifest has no file for npu_golden.gemm.gemm_w4a8",
    )
    fails(checks.with_files(snap, {manifest: "vector = 1\n"}), "golden_compared", "has no file for")
    fails(
        checks.with_files(snap, {manifest: "[[vector]]\nop = 'x'\n"}),
        "golden_compared",
        "has no file for",
    )


def test_an_implemented_op_needs_an_implemented_module_of_the_judged_target(snap):
    deferred = snap
    for module in ("mac_array", "softmax_unit"):
        deferred = edit(
            deferred,
            RTL,
            f"| {module} | pilot/tt/src/{module}.v",
            f"| {module}_x | pilot/tt/src/{module}.v",
        )
    deferred = edit(
        deferred,
        RTL,
        "| BLK-mac-array | pilot | Implemented |",
        "| BLK-mac-array | production | Implemented |",
    )
    deferred = edit(
        deferred,
        RTL,
        "| BLK-softmax | pilot | Implemented |",
        "| BLK-softmax | production | Implemented |",
    )
    fails(
        deferred,
        "golden_compared",
        "GEMM is Implemented for target pilot in BLK-mac-array, which has no Implemented module "
        "of that target in the Module table",
        "softmax is Implemented for target pilot in BLK-softmax",
    )
    for row in (GEMM_OP, SOFTMAX_OP):
        deferred = edit(deferred, RTL, row, row.replace("| pilot |", "| production |"))
    passed, detail = run(deferred, "golden_compared")
    assert passed and detail.startswith("no Numerics op is Implemented for target pilot; 2 ")


# ---------------------------------------------------------------- dft_implemented


def test_dft_implemented(snap):
    assert run(snap, "dft_implemented") == (
        True,
        "2 S5 DFT items covered (1 implemented); signed off",
    )
    fails(checks.with_files(snap, {DFT: None}), "dft_implemented", f"{DFT} is missing")
    fails(
        edit(snap, DFT, "Not in pilot: the tile has no spare pins for a TAP; production die", "—"),
        "dft_implemented",
        "[note]",
    )
    missing = edit(snap, DFT, "| JTAG | IEEE 1149.1 TAP |", "| TAP | IEEE 1149.1 TAP |")
    detail = fails(missing, "dft_implemented", "S5 DFT item 'JTAG' has no implementation row")
    assert "'TAP' is not an item of the S5 DFT plan" in detail
    ghost = edit(snap, DFT, f"scan_mux, {TOP}.u_scan", f"scan_chain, {TOP}.u_scan2")
    detail = fails(
        ghost,
        "dft_implemented",
        "scan_chain: no source of the judged target declares module scan_chain",
    )
    assert f"{TOP}.u_scan2: module {TOP} has no instance u_scan2" in detail
    fails(
        edit(
            snap,
            DFT,
            "| dft-engineer | dft-implementation |",
            "| rtl-designer | dft-implementation |",
        ),
        "dft_implemented",
        "dft-engineer (dft-implementation)",
    )
    fails(
        edit(snap, CONFIG, 'name = "pilot"', 'name = "tile"'),
        "dft_implemented",
        "no [[target]] named pilot",
    )


def test_dft_rows_outside_the_judged_blocks(snap):
    budget = UARCH + "block-budget.md"
    outside = edit(
        snap, budget, "| BLK-host-if | Area (pilot) |", "| BLK-host-if | Area (production) |"
    )
    dropped = edit(outside, DFT, "| JTAG | IEEE 1149.1 TAP |", "| Scan | IEEE 1149.1 TAP |")
    assert run(dropped, "dft_implemented")[1].startswith("1 S5 DFT items covered")


# ---------------------------------------------------------------- eda_runs_intact


def test_eda_runs_intact(snap):
    assert run(snap, "eda_runs_intact") == (True, "4 cited runs present and fresh")
    assert designchecks.stage3_documents(snap)[0] == RTL
    cited = edit(snap, STATUS, "The S6 tests pass", "RUN-ffffffffff and the S6 tests pass")
    fails(
        cited,
        "eda_runs_intact",
        "RUN-ffffffffff: neither perf/runs/RUN-ffffffffff.json "
        "nor eda/runs/RUN-ffffffffff.json exists",
    )
    sim = phase3kit.run_id(snap, "sim")
    stale = phase3kit.changed_input(snap, "pilot/tt/test/test_gemm.py")
    fails(
        stale,
        "eda_runs_intact",
        f"{sim} is stale: pilot/tt/test/test_gemm.py changed since the run",
    )
    history = edit(cited, STATUS, "RUN-ffffffffff and the S6", "The S6")
    history = edit(history, STATUS, "| First draft |", "| First draft, RUN-ffffffffff |")
    assert run(history, "eda_runs_intact")[0]


def test_work_file_inputs_of_eda_runs_are_ignored(snap):
    work = {
        "pilot/tt/test/sim_build/sim.vvp": "0" * 64,
        "pilot/tt/test/results.xml": "1" * 64,
        "formal/host_if_prove/status": "2" * 64,
    }
    source = "pilot/tt/src/project.v"
    record = eda_record(
        "lint",
        {source: snap.inputs[source], **work},
        {"findings": []},
        created="2026-12-17T23:00:00Z",
    )
    added = add_run(snap, record)
    assert designchecks.stale_inputs(record, added) == ()
    assert designchecks.latest_run(added, "lint", "pilot") == record
    changed = phase3kit.changed_input(added, source)
    assert designchecks.stale_inputs(record, changed) == (source,)


def test_snapshot_never_reads_work_files(tmp_path):
    root = phase3kit.build(tmp_path / "project")
    work = (
        "pilot/tt/src/sim_build/junk.v",
        "pilot/tt/test/results.xml",
        "formal/host_if_prove/src/host_if.v",
    )
    for rel in work:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text("module junk; endmodule\n", encoding="utf-8")
    record = eda_record("sim", dict.fromkeys(work, "0" * 64), {"tests": []})
    runs.write_record(root, record, runs.EDA_RUN_DIR)
    snap = phase3kit.snapshot(root)
    assert not set(work) & (set(snap.files) | set(snap.inputs) | set(snap.unreadable))
    assert runs.run_path(record.id, runs.EDA_RUN_DIR) in snap.files


def test_eda_runs_intact_engine_and_parse_problems(snap):
    old = eda_record("lint", {}, {"findings": []}, version="0")
    cites_old = edit(
        add_run(snap, old), STATUS, "The S6 tests pass", f"{old.id}: the S6 tests pass"
    )
    fails(
        cites_old,
        "eda_runs_intact",
        f"{old.id} was recorded by npu-eda version 0; re-run with npu-eda engine version 1",
    )
    sim = phase3kit.run_id(snap, "sim")
    broken = checks.with_files(snap, {runs.run_path(sim, runs.EDA_RUN_DIR): "{"})
    fails(broken, "eda_runs_intact", f"{sim}: not valid JSON")
    perf = next(rid for rid in runs.parse_records(snap.files)[0])
    cites_perf = edit(snap, STATUS, "The S6 tests pass", f"{perf}: the S6 tests pass")
    assert run(cites_perf, "eda_runs_intact")[0]
    gone = checks.with_files(cites_perf, {runs.run_path(perf): "{"})
    fails(gone, "eda_runs_intact", f"{perf}: not valid JSON")


# ---------------------------------------------------------------- one reader of eda/config.toml

#: The checks that read the judged targets (the others read runs or documents only).
NEED_TARGETS = (
    "rtl_plan_valid",
    "lint_clean",
    "cdc_reviewed",
    "sdc_valid",
    "registers_implemented",
    "synth_fits",
    "tests_pass",
    "dft_rules_clean",
    "dft_implemented",
)


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ('liberty = ""\n', 'liberty = ""\nweird = 1\n', "target 1: unknown key 'weird'"),
        (
            'sources = ["pilot/tt/src/*.v"]',
            "sources = []",
            "target 1: sources must be a non-empty list of strings",
        ),
        (
            'language = "verilog"',
            'language = "vhdl"',
            "target 1: language 'vhdl' must be one of: verilog, systemverilog",
        ),
        (
            'include_dirs = ["pilot/tt/src"]',
            'include_dirs = ["pilot/tt/my src"]',
            "target 1: include_dirs 'pilot/tt/my src' must not hold white space",
        ),
        ('liberty = ""\n', 'liberty = ""\n[extra]\nx = 1\n', "unknown table [extra]"),
        (
            'liberty = ""\n',
            'liberty = ""\n[[target]]\nname = "pilot"\ntop = "t"\nsources = ["a.v"]\n',
            "target 2: name 'pilot' is used twice",
        ),
    ],
)
def test_a_config_the_engine_rejects_fails_every_check_that_needs_targets(snap, old, new, problem):
    broken = edit(snap, CONFIG, old, new)
    for name in NEED_TARGETS:
        fails(broken, name, f"eda/config.toml: {problem}")
    for name in G5_CHECKS:
        passed, detail = run(broken, name)
        assert isinstance(passed, bool) and isinstance(detail, str)


def test_a_source_glob_that_matches_nothing_fails_the_checks_that_need_targets(snap):
    broken = edit(
        snap,
        CONFIG,
        'sources = ["pilot/tt/src/*.v"]',
        'sources = ["pilot/tt/src/*.v", "pilot/tt/none/*.v"]',
    )
    problem = "eda/config.toml: target pilot: sources pattern 'pilot/tt/none/*.v' matches no file"
    for name in NEED_TARGETS:
        fails(broken, name, problem)


def test_an_unreadable_source_of_a_judged_target_fails_the_checks_that_need_targets(snap):
    source = "pilot/tt/src/host_if.v"
    assert source in snap.files
    hidden = dataclasses.replace(
        checks.with_files(snap, {source: None}),
        unreadable={**snap.unreadable, source: "not valid UTF-8"},
    )
    for name in NEED_TARGETS:
        fails(hidden, name, f"{source} is unreadable: not valid UTF-8")
    only = edit(
        hidden, CONFIG, 'sources = ["pilot/tt/src/*.v"]', f'sources = ["{source}", "rtl/**/*.sv"]'
    )
    detail = fails(only, "lint_clean", f"{source} is unreadable: not valid UTF-8")
    assert "matches no file" not in detail


def test_a_leftover_simulation_dump_is_not_a_judged_source(snap):
    wide = edit(snap, CONFIG, 'sources = ["pilot/tt/src/*.v"]', 'sources = ["pilot/tt/**/*.v"]')
    dump = "pilot/tt/test/sim_build/dump.v"
    left = checks.with_files(wide, {dump: "module tt_um_hole_n1; endmodule\n"})
    judged = designchecks._judged(left)[0]
    assert dump not in designchecks._sources(left, judged)
    assert set(designchecks._sources(left, judged)) == set(designchecks._sources(wide, judged))
