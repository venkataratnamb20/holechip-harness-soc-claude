"""Unit tests for the 0.7.0 hardening of the G3 and G4 checks (Phase 2 contract §4, §6).

Five independent reviews failed G3 and G4 on gaps the automated checks could
not see. Each rule added for them has a passing case on the project built by
:mod:`tests.phase2kit` and one failing case per rule, as one edit of that
project's snapshot.
"""

from __future__ import annotations

import json
from dataclasses import replace
from types import MappingProxyType

import pytest

from npu_harness import checks, runs
from tests import phase2kit
from tests.conftest import PLUGIN_ROOT

PARAMS = {"kpi_margin_pct": 10.0, "min_references": 6, "min_candidates": 3}
STATE = ".npu/state.json"


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    return phase2kit.build(tmp_path_factory.mktemp("hardening") / "project")


@pytest.fixture(scope="module")
def snap(kit):
    base = checks.read_snapshot(kit, PLUGIN_ROOT)
    return replace(base, params=MappingProxyType(PARAMS))


# ---------------------------------------------------------------- helpers


def path(snap, key):
    return snap.layout.path(key)


def edit(snap, key, old, new, count=1):
    """Replace text in one artifact (the text must be there)."""
    rel = path(snap, key)
    text = snap.files[rel]
    assert old in text, (key, old)
    return checks.with_files(snap, {rel: text.replace(old, new, count)})


def append(snap, key, text):
    """Add text at the end of one artifact."""
    rel = path(snap, key)
    return checks.with_files(snap, {rel: snap.files[rel] + text})


def drop_lines(snap, key, *starts):
    """Remove the lines of an artifact that start with any of ``starts``."""
    rel = path(snap, key)
    lines = snap.files[rel].splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith(starts)]
    assert len(kept) < len(lines), (key, starts)
    return checks.with_files(snap, {rel: "".join(kept)})


def state(snap, **changes):
    """Change fields of the project state."""
    data = json.loads(snap.files[STATE])
    data.update(changes)
    return checks.with_files(snap, {STATE: json.dumps(data)})


def run_id(snap, kind):
    """Return the ID of the kit's run of a kind."""
    records = runs.parse_records(snap.files)[0]
    return next(rid for rid, record in records.items() if record.kind == kind)


def check(cid, snap, artifacts=()):
    return checks.REGISTRY[cid].func(snap, artifacts)


def passing(cid, snap, *parts):
    """Assert a check passes and its detail holds every part."""
    ok, detail = check(cid, snap)
    assert ok, detail
    for part in parts:
        assert part in detail, (part, detail)
    return detail


def failing(cid, snap, *parts):
    """Assert a check fails and its detail holds every part."""
    ok, detail = check(cid, snap)
    assert not ok, detail
    for part in parts:
        assert part in detail, (part, detail)
    return detail


# ---------------------------------------------------------------- accuracy_evidenced (G3)

ACCURACY_ROW = phase2kit.ACCURACY[0]


def accuracy_row(snap, **cells):
    """Replace cells of the kit's one Accuracy row (by header)."""
    header = checks.HEADERS["accuracy"]
    new = tuple(cells.get(column, old) for column, old in zip(header, ACCURACY_ROW, strict=True))
    assert set(cells) <= set(header), cells
    return edit(snap, "numerics", " | ".join(ACCURACY_ROW), " | ".join(new))


def test_accuracy_evidenced_passes_on_the_built_project(snap):
    passing("accuracy_evidenced", snap, "1 of 3 workloads", "2 with a stated reason")


def test_accuracy_needs_the_numerics_document_and_the_catalogue(snap):
    for key in ("numerics", "workloads"):
        gone = checks.with_files(snap, {path(snap, key): None})
        failing("accuracy_evidenced", gone, "is missing")


def test_accuracy_reports_table_errors(snap):
    failing("accuracy_evidenced", accuracy_row(snap, Kind="assumed"), "[enum]")


def test_a_workload_without_a_row_or_a_reason_fails(snap):
    silent = drop_lines(snap, "numerics", "- WL-03")
    failing("accuracy_evidenced", silent, "WL-03", "No accuracy target")
    untabled = drop_lines(snap, "numerics", "| WL-01 | Perplexity")
    failing("accuracy_evidenced", untabled, "WL-01")


def test_a_reason_needs_words(snap):
    bare = edit(snap, "numerics", phase2kit.NO_ACCURACY[1], "- WL-03: n/a.")
    failing("accuracy_evidenced", bare, "WL-03", "without a reason")


def test_a_reason_names_its_workload_first(snap):
    """A workload named later in another workload's reason is not exempted by it."""
    merged = drop_lines(snap, "numerics", "- WL-03")
    merged = edit(merged, "numerics", "- WL-02:", "- WL-02 (as WL-03):")
    failing("accuracy_evidenced", merged, "WL-03")


def test_a_proxy_result_is_not_evidence(snap):
    failing(
        "accuracy_evidenced",
        accuracy_row(snap, Kind="proxy"),
        "WL-01",
        "no measured or cited result",
    )


def test_a_result_that_misses_its_target_fails(snap):
    failing(
        "accuracy_evidenced", accuracy_row(snap, Result="11.2"), "WL-01", "11.2", "misses <= 10.8"
    )


def test_one_passing_row_per_workload_is_enough(snap):
    """A proxy row beside the cited one adds context, never a failure."""
    extra = list(ACCURACY_ROW)
    extra[6], extra[4] = "proxy", "12.5"
    both = edit(
        snap,
        "numerics",
        " | ".join(ACCURACY_ROW),
        " | ".join(ACCURACY_ROW) + " |\n| " + " | ".join(extra),
    )
    passing("accuracy_evidenced", both)


def test_a_measured_result_cites_a_fresh_evaluation_run(snap):
    golden = run_id(snap, "golden")
    measured = accuracy_row(snap, Kind="measured", Evidence=golden)
    passing("accuracy_evidenced", measured)
    workload = accuracy_row(snap, Kind="measured", Evidence=run_id(snap, "workload"))
    failing("accuracy_evidenced", workload, "is a workload run", "import or golden")
    absent = accuracy_row(snap, Kind="measured", Evidence="RUN-0123456789")
    failing("accuracy_evidenced", absent, "RUN-0123456789", "is missing")
    stale = replace(
        measured, inputs=MappingProxyType({**snap.inputs, "model/npu_golden/__init__.py": "0" * 64})
    )
    failing("accuracy_evidenced", stale, golden, "stale")


def test_a_cited_result_lists_its_source(snap):
    failing("accuracy_evidenced", accuracy_row(snap, Evidence="[S9]"), "[S9]", "not listed under")


def test_an_unpinned_cited_source_is_a_warning(snap):
    unpinned = edit(snap, "numerics", "https://example.org/1", "https://example.net/paper")
    passing("accuracy_evidenced", unpinned, "warning", "WL-01", "unpinned")


def test_a_fallback_names_a_real_path(snap):
    for name in ("softmax", "GEMM", "DMA"):
        passing("accuracy_evidenced", accuracy_row(snap, Fallback=name))
    failing(
        "accuracy_evidenced",
        accuracy_row(snap, Fallback="INT16 mode"),
        "INT16 mode",
        "neither a Numerics Op nor an ISA Mnemonic",
    )


def test_accuracy_rows_name_catalogue_workloads_and_srs_requirements(snap):
    failing(
        "accuracy_evidenced",
        accuracy_row(snap, Workload="WL-09"),
        "WL-09",
        "not in the workload catalogue",
    )
    failing("accuracy_evidenced", accuracy_row(snap, Req="REQ-NUM-099"), "REQ-NUM-099")


def test_accuracy_is_a_g3_check():
    gate = next(g for g in checks_gates() if g.id == "G3")
    assert "accuracy_evidenced" in gate.checks


def checks_gates():
    """Return the plugin's gate definitions."""
    from npu_harness import gates

    return gates.read_gates(PLUGIN_ROOT / "nowhere", PLUGIN_ROOT)


# ---------------------------------------------------------------- numerics_valid: datapath (G3)

GEMM_DATAPATH = phase2kit.DATAPATH[0]


def datapath(snap, **cells):
    """Replace cells of the kit's GEMM Datapath row (by header)."""
    header = checks.HEADERS["datapath"]
    assert set(cells) <= set(header), cells
    new = tuple(cells.get(column, old) for column, old in zip(header, GEMM_DATAPATH, strict=True))
    return edit(snap, "numerics", " | ".join(GEMM_DATAPATH), " | ".join(new))


def test_numerics_valid_passes_with_the_datapath_stated(snap):
    passing("numerics_valid", snap, "2 accumulating ops state their bias, zero point, clamp")


def test_every_accumulating_op_states_its_datapath(snap):
    """A convolution or GEMM with no word on its bias was reviewed as 'no bias anywhere'."""
    silent = drop_lines(snap, "numerics", "| softmax | none:")
    failing("numerics_valid", silent, "softmax", "no row in the Datapath table")
    untabled = drop_lines(silent, "numerics", "| GEMM | none:")
    failing("numerics_valid", untabled, "GEMM", "softmax", "Datapath table")


def test_an_op_without_an_accumulator_needs_no_datapath_row(snap):
    lookup = edit(snap, "numerics", "| softmax | — | INT8 | INT32 |", "| softmax | — | INT8 | — |")
    passing("numerics_valid", drop_lines(lookup, "numerics", "| softmax | none:"), "1 accumulating")


def test_a_datapath_row_names_a_numerics_op(snap):
    stray = edit(snap, "numerics", "| softmax | none:", "| tanh | none:")
    failing("numerics_valid", stray, "tanh", "not an Op of the Numerics table")


@pytest.mark.parametrize("column", ["Bias", "Zero point", "Clamp"])
def test_a_datapath_cell_names_a_golden_parameter_or_says_none_with_the_reason(snap, column):
    passing("numerics_valid", datapath(snap, **{column: "`packed_b`, n: carried with the weights"}))
    passing("numerics_valid", datapath(snap, **{column: "in softmax: applied by the softmax unit"}))
    for cell, part in (
        ("bias: per-channel, added before the shift", "bias is not a parameter of"),
        ("none", "none needs its reason"),
        ("none: no", "none needs its reason"),
        ("in requantize: after the shift", "requantize has no row in the Datapath table"),
        ("added before the shift", "must start with"),
    ):
        failing("numerics_valid", datapath(snap, **{column: cell}), "GEMM", column, part)


def test_rounding_is_stated_in_words(snap):
    passing("numerics_valid", datapath(snap, Rounding="ties away from zero after the shift"))
    failing("numerics_valid", datapath(snap, Rounding="—"), "[datapath]", "states nothing")


def test_an_unreadable_golden_function_is_left_to_the_operand_check(snap):
    gone = checks.with_files(snap, {GEMM_SOURCE: None})
    named = datapath(gone, Bias="bias: per-channel, added before the shift")
    passing("numerics_valid", named)


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("none: folded into the weights offline", ("none", ())),
        ("None: the op is exact here", ("none", ())),
        ("none: no", None),
        ("none", None),
        ("in requantize: after the shift", ("in", ("requantize",))),
        ("in GEMM (W4A8): saturates", ("in", ("GEMM (W4A8)",))),
        ("in requantize:", None),
        ("bias: INT32 per output channel", ("names", ("bias",))),
        ("`act_min`, act_max: clamps the output", ("names", ("act_min", "act_max"))),
        ("per channel: added before the shift", None),
        ("bias:", None),
        ("added before the shift", None),
    ],
)
def test_parse_datapath(cell, expected):
    from npu_harness import validators

    assert validators.parse_datapath(cell) == expected


def test_a_measured_accuracy_row_cites_exactly_one_run(snap):
    failing("accuracy_evidenced", accuracy_row(snap, Kind="measured"), "[evidence]", "one RUN- ID")
    two = accuracy_row(snap, Kind="measured", Evidence="RUN-0123456789, RUN-abcdef0123")
    failing("accuracy_evidenced", two, "[evidence]")
    failing("accuracy_evidenced", accuracy_row(snap, Evidence="a paper"), "[evidence]")


def test_the_new_tables_are_optional_for_the_validators():
    """A document without them validates: only the gate checks require them."""
    from npu_harness import validators

    for name, kinds in (
        ("numerics.md", ("datapath", "accuracy")),
        ("block-budget.md", ("cell_count",)),
    ):
        folder = phase2kit.ARCH if name == "numerics.md" else phase2kit.UARCH
        assert not set(kinds) & set(validators.expected_kinds(folder + name))
    assert validators.errors(validators.validate_tables("notes.md", "No tables here.\n")) == ()


# ---------------------------------------------------------------- isa_operands_complete (G3)

GEMM_SOURCE = "model/npu_golden/gemm.py"


def test_isa_operands_complete_passes_on_the_built_project(snap):
    passing("isa_operands_complete", snap, "2 data-transforming instructions", "1 parameter")


def test_the_snapshot_reads_the_golden_sources_the_numerics_table_names(snap):
    assert "def gemm_w4a8(" in snap.files[GEMM_SOURCE]
    assert "model/npu_golden/softmax.py" in snap.files


def test_an_operand_the_golden_function_reads_must_be_carried(snap):
    short = edit(snap, "isa", "a (src), packed_b (weights), dst, n", "a (src), dst, n")
    failing(
        "isa_operands_complete",
        short,
        "GEMM",
        "packed_b",
        "npu_golden.gemm.gemm_w4a8",
        "Operands not carried",
    )


def test_a_parameter_matches_as_whole_words(snap):
    """``frac_bits`` is carried by ``frac bits`` or ``FRAC_BITS``, not by ``fractional``."""
    for spelling in ("frac bits", "FRAC_BITS", "`frac_bits`[3:0]"):
        passing("isa_operands_complete", edit(snap, "isa", "frac_bits", spelling))
    failing("isa_operands_complete", edit(snap, "isa", "frac_bits", "fractional"), "frac_bits")


def test_a_parameter_not_carried_needs_a_reason(snap):
    for listing in ("- GEMM: acc_bits.", "- GEMM: acc_bits, frac_bits, packed_b."):
        bare = edit(snap, "isa", phase2kit.NOT_CARRIED[0], listing)
        failing("isa_operands_complete", bare, "GEMM", "acc_bits")
    silent = drop_lines(snap, "isa", "- GEMM:")
    failing("isa_operands_complete", silent, "GEMM", "acc_bits")
    other = edit(snap, "isa", "- GEMM: acc_bits", "- SOFTMAX: acc_bits")
    failing("isa_operands_complete", other, "GEMM", "acc_bits")


def test_a_control_command_and_an_unknown_op_are_not_judged(snap):
    """``—`` rows compute nothing; an op without a Numerics row is isa_numerics_mapped's."""
    unknown = edit(snap, "isa", "| Row softmax | softmax |", "| Row softmax | tanh |")
    passing("isa_operands_complete", unknown, "1 data-transforming")


def test_the_golden_function_must_be_readable(snap):
    gone = checks.with_files(snap, {GEMM_SOURCE: None})
    failing("isa_operands_complete", gone, GEMM_SOURCE, "is missing")
    renamed = checks.with_files(snap, {GEMM_SOURCE: "def other(a):\n    return a\n"})
    failing("isa_operands_complete", renamed, "gemm_w4a8", "not a function defined in")
    broken = checks.with_files(snap, {GEMM_SOURCE: "def gemm_w4a8(a,:\n"})
    failing("isa_operands_complete", broken, "gemm_w4a8", "not a function defined in")


# ---------------------------------------------------------------- clocks_valid (G4)

ROW_MEM = "| rst_mem_n | async-assert-sync-deassert | pad | core_clk | BLK-sram |"
WAKE_ROW = "| async | pcie_clk | wake | 2-flop | BLK-host-if |"
#: A 64-bit bus from the host interface (pcie_clk) into the MAC array (core_clk).
CROSSING = (
    ("| BLK-mac-array | cmd_in | in | 64 | AXI | core_clk |", "BLK-mac-array", "cmd_in"),
    ("| BLK-host-if | cmd_out | out | 64 | AXI | core_clk |", "BLK-host-if", "cmd_out"),
)


def crossing(snap, protocol="AXI", width="64"):
    """Clock the host interface's command port on pcie_clk, so the connection crosses."""
    old = CROSSING[1][0]
    new = old.replace("core_clk", "pcie_clk").replace("AXI", protocol).replace("64", width)
    moved = edit(snap, "microarch_spec", old, new)
    return edit(
        moved,
        "microarch_spec",
        CROSSING[0][0],
        CROSSING[0][0].replace("AXI", protocol).replace("64", width),
    )


def cdc(snap, *rows):
    """Add CDC rows after the kit's command-FIFO row."""
    anchor = "| pcie_clk | core_clk | cmd | async-fifo | BLK-host-if |"
    return edit(snap, "clock_reset", anchor, "\n".join((anchor, *rows)))


def test_clocks_valid_passes_on_the_built_project(snap):
    passing("clocks_valid", snap)


def test_every_block_has_a_reset_on_each_clock_it_runs_on(snap):
    """The power-on reset row that is left has no clock: it is only the source."""
    unreset = drop_lines(snap, "clock_reset", "| rst_host_n ")
    failing("clocks_valid", unreset, "BLK-host-if", "pcie_clk", "no reset")
    other = edit(
        snap,
        "clock_reset",
        "| por_n | pcie_clk | BLK-host-if |",
        "| por_n | core_clk | BLK-host-if |",
    )
    failing("clocks_valid", other, "BLK-host-if", "pcie_clk", "no reset")


def test_a_switchable_domain_does_not_share_its_reset(snap):
    shared = drop_lines(snap, "clock_reset", "| rst_mem_n ")
    shared = edit(
        shared,
        "clock_reset",
        "| BLK-mac-array, BLK-softmax |\n",
        "| BLK-mac-array, BLK-softmax, BLK-sram |\n",
    )
    failing("clocks_valid", shared, "rst_n", "PD_CORE", "PD_MEM", "its own reset")


def test_domains_that_never_power_down_may_share_a_reset(snap):
    always_on = edit(snap, "power_intent", "| Yes | clamp 0 | none |", "| No | — | — |")
    shared = drop_lines(always_on, "clock_reset", "| rst_mem_n ")
    shared = edit(
        shared,
        "clock_reset",
        "| BLK-mac-array, BLK-softmax |\n",
        "| BLK-mac-array, BLK-softmax, BLK-sram |\n",
    )
    passing("clocks_valid", shared)


def test_an_asynchronous_input_needs_its_synchroniser_row(snap):
    failing(
        "clocks_valid",
        drop_lines(snap, "clock_reset", WAKE_ROW),
        "BLK-host-if.wake",
        "asynchronous input",
        "From clock async",
    )
    elsewhere = edit(snap, "clock_reset", WAKE_ROW, WAKE_ROW.replace("| wake |", "| other pin |"))
    failing("clocks_valid", elsewhere, "BLK-host-if.wake")


@pytest.mark.parametrize("protocol", ["analog", "Clock input", "reset", "Power", "supply pin"])
def test_pins_that_are_not_logic_inputs_need_no_synchroniser(snap, protocol):
    pin = edit(
        snap,
        "microarch_spec",
        "| wake | in | 1 | wire | async |",
        f"| wake | in | 1 | {protocol} | async |",
    )
    passing("clocks_valid", drop_lines(pin, "clock_reset", WAKE_ROW))


def test_an_asynchronous_output_needs_no_row(snap):
    out = edit(
        snap,
        "microarch_spec",
        "| wake | in | 1 | wire | async |",
        "| wake | out | 1 | wire | async |",
    )
    passing("clocks_valid", drop_lines(out, "clock_reset", WAKE_ROW))


@pytest.mark.parametrize("synchronizer", ["2-flop", "pulse"])
def test_a_bus_does_not_cross_on_a_single_bit_synchroniser(snap, synchronizer):
    """A multi-bit signal on per-bit synchronisers can be sampled half-changed."""
    ranged = cdc(snap, f"| pcie_clk | core_clk | link_state[1:0] | {synchronizer} | BLK-host-if |")
    failing("clocks_valid", ranged, "link_state[1:0]", synchronizer, "more than one bit")
    named = cdc(snap, f"| pcie_clk | core_clk | pcie_rx lanes | {synchronizer} | BLK-host-if |")
    failing("clocks_valid", named, "pcie_rx", "4 bits", synchronizer)


@pytest.mark.parametrize("synchronizer", ["handshake", "async-fifo", "gray", "other"])
def test_a_bus_may_cross_on_a_structure_that_keeps_it_whole(snap, synchronizer):
    ranged = cdc(snap, f"| pcie_clk | core_clk | link_state[1:0] | {synchronizer} | BLK-host-if |")
    passing("clocks_valid", ranged)


def test_one_bit_of_a_range_is_a_single_bit(snap):
    passing(
        "clocks_valid",
        cdc(snap, "| pcie_clk | core_clk | status[3:3] and err[0] | 2-flop | BLK-host-if |"),
    )


def test_connected_buses_across_clocks_need_a_multi_bit_crossing(snap):
    wide = edit(
        crossing(snap, "valid/ready"), "clock_reset", "| cmd | async-fifo |", "| cmd | 2-flop |"
    )
    failing("clocks_valid", wide, "BLK-host-if.cmd_out", "64 bits", "2-flop")
    passing("clocks_valid", crossing(snap, "valid/ready"))
    passing(
        "clocks_valid",
        edit(
            crossing(snap, "wire", "1"), "clock_reset", "| cmd | async-fifo |", "| cmd | 2-flop |"
        ),
    )


@pytest.mark.parametrize(
    "protocol", ["AXI", "AXI4-Lite", "APB", "ahb-lite", "OBI", "TL-UL", "Wishbone"]
)
def test_a_memory_mapped_bus_across_clocks_has_a_row_for_its_return_path(snap, protocol):
    failing(
        "clocks_valid",
        crossing(snap, protocol),
        "BLK-host-if.cmd_out",
        "return path",
        "from core_clk to pcie_clk",
    )
    back = cdc(
        crossing(snap, protocol),
        "| core_clk | pcie_clk | cmd response | async-fifo | BLK-mac-array |",
    )
    passing("clocks_valid", back)


def test_a_stream_across_clocks_needs_one_row(snap):
    """A valid/ready stream's back-pressure stays inside its FIFO or handshake."""
    passing("clocks_valid", crossing(snap, "valid/ready"))


# ---------------------------------------------------------------- power states (G4)

POWER_ROOT = "Typical decode power (production)"
POWER_LEAVES = tuple(
    f"| {row[0]} | {POWER_ROOT} |" for row in phase2kit.BUDGET if row[5] == "NPU chip"
)


def test_block_budget_valid_passes_on_the_built_project(snap):
    passing("block_budget_valid", snap, "1 power-state root split by block")


def test_an_s3_power_state_root_is_split_by_block(snap):
    """The S3 root shares REQ-PWR-001 with the Active and Idle states."""
    unsplit = drop_lines(snap, "block_budget", *POWER_LEAVES)
    failing("block_budget_valid", unsplit, POWER_ROOT, "NPU chip", "Roots not split")
    absent = drop_lines(unsplit, "block_budget", f"| NPU chip | {POWER_ROOT} |")
    failing("block_budget_valid", absent, POWER_ROOT, "power state")


def test_a_root_that_is_not_split_gives_its_reason(snap):
    unsplit = drop_lines(snap, "block_budget", *POWER_LEAVES, f"| NPU chip | {POWER_ROOT} |")
    reasoned = append(
        unsplit,
        "block_budget",
        f"\n## Roots not split\n\n- {POWER_ROOT}: set by the regulator, no block holds a share.\n",
    )
    passing("block_budget_valid", reasoned, "1 not split, with a reason")
    bare = append(unsplit, "block_budget", f"\n## Roots not split\n\n- {POWER_ROOT}: n/a.\n")
    failing("block_budget_valid", bare, POWER_ROOT)


def test_roots_that_no_power_state_cites_need_no_split(snap):
    """The SRAM-capacity root of S3 belongs to no power state."""
    assert "On-chip SRAM capacity" not in snap.files[path(snap, "block_budget")]
    passing("block_budget_valid", snap)


def test_only_power_energy_current_and_latency_roots_belong_to_a_state(snap):
    """A capacity root that cites a state's requirement is no power-state budget."""
    states = path(snap, "power_states")
    shared = snap.files[states].replace("| Host power-on | REQ-PWR-002 |", "| x | REQ-MEM-001 |")
    assert shared != snap.files[states]
    passing("block_budget_valid", checks.with_files(snap, {states: shared}))
    wake = "| Wake | Retention exit latency (production) | 2 | ms | 10% | — | REQ-PWR-002 |\n"
    s3 = snap.files[phase2kit.PPA].replace(phase2kit.AREA_ROOT, wake + phase2kit.AREA_ROOT)
    timed = checks.with_files(snap, {phase2kit.PPA: s3})
    failing("block_budget_valid", timed, "Retention exit latency (production)", "Retention, Off")


@pytest.mark.parametrize(
    ("unit", "expected"),
    [
        ("mW", True),
        ("µW [A2]", True),
        ("mJ/token", True),
        ("mA", True),
        ("µs", True),
        ("us", True),
        ("ms", True),
        ("s", True),
        ("KiB", False),
        ("GB/s", False),
        ("mm²", False),
        ("cycles", False),
        ("tokens/s", False),
    ],
)
def test_state_units(unit, expected):
    assert checks.is_state_unit(unit) is expected


def test_block_budget_needs_the_power_states(snap):
    gone = checks.with_files(snap, {path(snap, "power_states"): None})
    failing("block_budget_valid", gone, "is missing")


def test_power_intent_valid_passes_on_the_built_project(snap):
    passing("power_intent_valid", snap, "4 power states sequenced")


def test_every_power_state_has_a_sequence(snap):
    silent = drop_lines(snap, "power_intent", "- Off:")
    failing("power_intent_valid", silent, "Off", "Sequences")
    untitled = edit(snap, "power_intent", "## 2. Sequences", "## 2. Notes")
    failing("power_intent_valid", untitled, "Active", "Idle", "Retention")


def test_a_state_is_named_without_its_qualifier_and_pilot_states_need_none(snap):
    states = path(snap, "power_states")
    text = snap.files[states]
    row = "| Off | All rails off |"
    assert row in text
    pilot = "| Run (pilot) | Tile clocked | 5 | mW | — | — | — | REQ-PWR-001 |\n"
    renamed = text.replace(row, pilot + "| Off (cold) | All rails off |")
    qualified = checks.with_files(snap, {states: renamed})
    passing("power_intent_valid", qualified, "4 power states sequenced")
    unsequenced = drop_lines(qualified, "power_intent", "- Off:")
    failing("power_intent_valid", unsequenced, "Off (cold)")


# ---------------------------------------------------------------- the pilot (G4)


def test_pilot_blocks_come_from_the_pilot_domains_and_the_pilot_area_rows(snap):
    every = {"BLK-mac-array", "BLK-softmax", "BLK-sram", "BLK-host-if"}
    assert set(checks.pilot_blocks(snap)) == every
    production = checks.with_files(
        snap,
        {
            path(snap, "block_budget"): snap.files[path(snap, "block_budget")].replace(
                "Area (pilot)", "Area (production)"
            )
        },
    )
    assert checks.pilot_blocks(production) == ()
    domain = "\n## 4. Pilot die\n\n" + phase2kit.table(
        "pilot_domain", [("PD_PILOT", "VDD", "1.2", "Active", "No", "—", "—", "BLK-sram", "—")]
    )
    assert checks.pilot_blocks(append(production, "power_intent", domain)) == ("BLK-sram",)
    assert checks.pilot_blocks(state(snap, pilot="fpga")) == ()


def test_verification_planned_passes_on_the_built_project(snap):
    passing("verification_planned", snap, "4 pilot blocks have Stage S6 rows")


def test_every_pilot_block_has_an_s6_row(snap):
    """G5 asks a Pass test of every S6 row on a judged block: no row, nothing asked."""
    later = edit(snap, "verification_plan", "(pass) | S6 |", "(pass) | S7 |")
    failing("verification_planned", later, "BLK-sram", "no verification row with Stage S6")
    unstaged = edit(snap, "verification_plan", f"{phase2kit.BIT_EXACT} | S6 |", "pass | S7 |")
    detail = failing("verification_planned", unstaged, "BLK-mac-array", "Stage S6")
    assert "bit-exact" not in detail  # one finding per block: the missing row comes first


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (
            "| simulation | bit-exact with the golden model on 100% of vectors |",
            "| simulation | 16 MACs per cycle counted |",
        ),
        (
            "| simulation | bit-exact with the golden model on 100% of vectors |",
            "| formal | bit-exact with the golden model on 100% of vectors |",
        ),
        (
            "| simulation | bit-exact with the golden model on 100% of vectors |",
            "| simulation | bit-exact on 100% of vectors |",
        ),
    ],
)
def test_a_pilot_datapath_block_is_compared_bit_exactly_with_the_golden_model_in_s6(snap, old, new):
    weak = edit(snap, "verification_plan", old, new)
    failing("verification_planned", weak, "BLK-mac-array", "bit-exact", "golden model")


@pytest.mark.parametrize(
    "wording",
    [
        "bit for bit equal to the golden vectors (pass)",
        "100% Bit-Exact against the golden model",
        "pass: bit exact with the golden model",
    ],
)
def test_bit_exact_wordings(snap, wording):
    reworded = edit(
        snap, "verification_plan", "bit-exact with the golden model on 100% of vectors", wording
    )
    passing("verification_planned", reworded)


def test_a_project_without_an_open_shuttle_pilot_plans_its_stages_freely(snap):
    later = edit(state(snap, pilot="fpga"), "verification_plan", "| S6 |", "| S7 |", 4)
    passing("verification_planned", later, "no open-shuttle pilot")


def test_the_pilot_cell_count_is_a_floor_under_every_pilot_leaf(snap):
    passing("block_budget_valid", snap, "4 pilot leaves at or above their cell-count floor")


def test_a_pilot_leaf_needs_a_cell_count(snap):
    failing(
        "block_budget_valid",
        drop_lines(snap, "block_budget", "| BLK-softmax | 500 |"),
        "BLK-softmax",
        "no row in the Pilot cell-count table",
    )


def test_a_pilot_leaf_below_its_cell_count_cannot_be_built(snap):
    """500 flops and 8,000 gates on IHP are 82,555 µm² of cells: more than 0.05 mm²."""
    small = edit(
        snap,
        "block_budget",
        "| BLK-softmax | Area (pilot) | 0.1 |",
        "| BLK-softmax | Area (pilot) | 0.05 |",
    )
    failing("block_budget_valid", small, "BLK-softmax", "82555", "50000", "floor")
    macro = edit(
        snap, "block_budget", "| BLK-sram | 0 | 2000 | 350000 |", "| BLK-sram | 0 | 2000 | 390000 |"
    )
    failing("block_budget_valid", macro, "BLK-sram", "404515", "400000")


def test_cell_counts_name_pilot_leaves_only(snap):
    extra = edit(
        snap,
        "block_budget",
        "| BLK-softmax | 500 |",
        "| BLK-dsp | 1 | 1 | 0 | [A1] |\n| BLK-softmax | 500 |",
    )
    failing("block_budget_valid", extra, "BLK-dsp", "no 'Area (pilot)' leaf")
    failing(
        "block_budget_valid",
        edit(snap, "block_budget", "| BLK-softmax | 500 |", "| BLK-softmax | many |"),
        "[int-min]",
    )


def test_a_pdk_without_cell_areas_keeps_the_counts_and_skips_the_arithmetic(snap):
    unknown = state(snap, pdk="tsmc-n16")
    small = edit(
        unknown,
        "block_budget",
        "| BLK-softmax | Area (pilot) | 0.1 |",
        "| BLK-softmax | Area (pilot) | 0.05 |",
    )
    passing("block_budget_valid", small, "warning", "no cell areas for PDK 'tsmc-n16'")
    failing(
        "block_budget_valid",
        drop_lines(unknown, "block_budget", "| BLK-softmax | 500 |"),
        "BLK-softmax",
    )


def test_only_an_open_shuttle_pilot_needs_cell_counts(snap):
    fpga = state(snap, pilot="fpga")
    uncounted = drop_lines(
        fpga,
        "block_budget",
        "| BLK-softmax | 500 |",
        "| BLK-sram | 0 |",
        "| BLK-host-if | 1000 |",
        "| BLK-mac-array | 4000 |",
    )
    passing("block_budget_valid", uncounted)


# ---------------------------------------------------------------- isa_delivered (G4)


def test_isa_delivered_passes_on_the_built_project(snap):
    passing("isa_delivered", snap, "3 instructions", "3 blocks")


def test_an_instruction_is_named_at_a_port_or_register_of_its_block(snap):
    """TOKEN.OUT on a block with no descriptor port or transfer register cannot run."""
    orphan = edit(snap, "microarch_spec", "| GEMM commands |", "| Commands |")
    failing("isa_delivered", orphan, "GEMM", "BLK-mac-array", "no Port or Register row")
    # Naming it on another block's port does not deliver it.
    elsewhere = edit(orphan, "microarch_spec", "| Commands to the core |", "| GEMM to the core |")
    failing("isa_delivered", elsewhere, "GEMM", "BLK-mac-array")


@pytest.mark.parametrize("cell", ["MODE[1:0]; GEMM_GO[2]", "MODE[1:0]"])
def test_a_register_may_deliver_the_instruction(snap, cell):
    orphan = edit(snap, "microarch_spec", "| GEMM commands |", "| Commands |")
    by_field = edit(orphan, "register_map", "| MODE[1:0] | Mode |", f"| {cell} | Starts GEMM |")
    passing("isa_delivered", by_field)


def test_a_longer_mnemonic_does_not_deliver_a_shorter_one(snap):
    longer = edit(snap, "register_map", "starts a DMA copy", "starts a DMA.LOAD or DMA_X copy")
    failing("isa_delivered", longer, "DMA", "BLK-host-if")
    lower = edit(snap, "register_map", "starts a DMA copy", "starts a dma copy")
    failing("isa_delivered", lower, "DMA", "BLK-host-if")


def test_a_family_of_instructions_is_named_with_a_wildcard(snap):
    family = edit(snap, "isa", "| DMA |", "| DMA.LOAD |")
    failing("isa_delivered", family, "DMA.LOAD")
    passing(
        "isa_delivered", edit(family, "register_map", "starts a DMA copy", "starts DMA.* copies")
    )
    passing("isa_delivered", edit(family, "register_map", "starts a DMA copy", "starts DMA.LOAD."))


def test_isa_delivered_needs_its_documents(snap):
    for key in ("isa", "microarch_spec", "register_map"):
        gone = checks.with_files(snap, {path(snap, key): None})
        failing("isa_delivered", gone, "is missing")
    failing("isa_delivered", edit(snap, "isa", "| 0x02 |", "| 2 |"), "[hex]")


# ---------------------------------------------------------------- adrs_decided (G3, G4)

ADR = "docs/decisions/ADR-0006-architecture.md"
ADR_TEXT = "# ADR-0006: Architecture\n\n- Status: {status}\n- Date: 2026-12-16\n"
G3_DOCS = (
    phase2kit.ARCH + "architecture-selection.md",
    phase2kit.ARCH + "isa.md",
    "perf/arch.toml",
)


def cited(snap, status, where=G3_DOCS[0], text="\nThe choice is recorded in ADR-0006.\n"):
    """Cite ADR-0006 in a G3 document and give it a status."""
    files = {where: snap.files[where] + text}
    if status is not None:
        files[ADR] = ADR_TEXT.format(status=status)
    return checks.with_files(snap, files)


def adrs(snap, artifacts=G3_DOCS):
    return checks.REGISTRY["adrs_decided"].func(snap, artifacts)


def test_documents_that_cite_no_decision_pass(snap):
    assert adrs(snap) == (True, "0 decision records cited by the gate's documents")


@pytest.mark.parametrize("status", ["Accepted", "accepted (user, 2026-12-17)", "**Accepted**"])
def test_an_accepted_decision_passes(snap, status):
    ok, detail = adrs(cited(snap, status))
    assert ok and detail == "1 decision records cited by the gate's documents, all Accepted"


@pytest.mark.parametrize(
    ("status", "part"),
    [
        ("Proposed", "is Proposed"),
        ("Proposed <!-- Proposed | Accepted -->", "is Proposed"),
        ("Superseded by ADR-0009", "is Superseded by ADR-0009"),
        ("Deprecated", "is Deprecated"),
    ],
)
def test_a_decision_the_gate_relies_on_must_be_accepted(snap, status, part):
    ok, detail = adrs(cited(snap, status))
    assert not ok and "ADR-0006" in detail and part in detail and "the user" in detail


def test_a_cited_decision_needs_its_record_and_its_status(snap):
    ok, detail = adrs(cited(snap, None))
    assert not ok and "ADR-0006 has no file under docs/decisions" in detail
    unstated = checks.with_files(cited(snap, "Accepted"), {ADR: "# ADR-0006: Architecture\n"})
    ok, detail = adrs(unstated)
    assert not ok and "ADR-0006" in detail and "no '- Status:' line" in detail


def test_only_the_gates_documents_are_read(snap):
    """An S5 citation is G4's; the revision history is history; TOML is not a document."""
    uarch = phase2kit.UARCH + "microarch-spec.md"
    assert adrs(cited(snap, "Proposed", where=uarch))[0]
    assert not adrs(cited(snap, "Proposed", where=uarch), (uarch,))[0]
    history = "| 0.2 | 2026-12-17 | chief-architect | After ADR-0006 |\n"
    assert adrs(cited(snap, "Proposed", text=history))[0]
    assert adrs(cited(snap, "Proposed", where="perf/arch.toml", text="# ADR-0006\n"))[0]
    assert adrs(snap, (*G3_DOCS, "docs/absent.md"))[0]


def test_the_snapshot_reads_the_decision_records(tmp_path):
    root = phase2kit.build(tmp_path / "project")
    record = root / ADR
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(ADR_TEXT.format(status="Proposed"), encoding="utf-8")
    (record.parent / "notes.md").write_text("Not a record.\n", encoding="utf-8")
    read = checks.read_snapshot(root, PLUGIN_ROOT)
    assert ADR in read.files and "docs/decisions/notes.md" not in read.files


def test_adrs_decided_is_the_users_decision_at_g3_and_g4():
    spec = checks.REGISTRY["adrs_decided"]
    assert spec.scoped and spec.decision
    assert not checks.REGISTRY["accuracy_evidenced"].decision
    for gate in (g for g in checks_gates() if g.id in ("G3", "G4")):
        assert "adrs_decided" in gate.checks


def test_the_stop_hook_does_not_hold_a_stage_on_the_users_decision(kit, snap):
    """An agent must not accept an ADR to be allowed to stop; the gate still fails."""
    from npu_harness import cli_gate, gates
    from npu_harness import state as st

    defs = gates.read_gates(kit, PLUGIN_ROOT)
    busy = st.begin(st.read_state(kit, PLUGIN_ROOT), "S4", "/soc:arch", "2026-12-16T10:00:00Z", ())
    gate = gates.gate_by_id(defs, "G3")
    assert cli_gate.blocking_reason(busy, defs, snap) is None
    proposed = cited(snap, "Proposed")
    assert [r.id for r in gates.failing(gates.run_gate(gate, proposed))] == ["adrs_decided"]
    assert cli_gate.blocking_reason(busy, defs, proposed) is None
    unproven = accuracy_row(proposed, Kind="proxy")
    reason = cli_gate.blocking_reason(busy, defs, unproven)
    assert "accuracy_evidenced" in reason and "adrs_decided" not in reason


# ---------------------------------------------------------------- issued_after_architecture (G4)

G4_DOCS = (
    phase2kit.UARCH + "microarch-spec.md",
    phase2kit.UARCH + "register-map.md",
    "constraints/upf/top.upf",
    "docs/architecture-and-plan/allocation.md",
)


def g3(snap, status="passed", decided_at="2026-12-16T18:00:00Z"):
    """Set the state's G3 entry."""
    data = json.loads(snap.files[STATE])
    data["gates"]["G3"] = {**data["gates"]["G3"], "status": status, "decided_at": decided_at}
    return checks.with_files(snap, {STATE: json.dumps(data)})


def issued(snap, artifacts=G4_DOCS):
    return checks.REGISTRY["issued_after_architecture"].func(snap, artifacts)


def test_s5_documents_written_while_g3_is_open_are_a_pre_draft(snap):
    ok, detail = issued(snap)
    assert not ok and "G3 is open" in detail and "pre-draft" in detail and "re-issue" in detail


@pytest.mark.parametrize("status", ["passed", "waived"])
def test_s5_documents_dated_on_or_after_the_g3_decision_pass(snap, status):
    ok, detail = issued(g3(snap, status))
    assert ok and detail == "2 S5 documents issued on or after the G3 decision of 2026-12-16"


def test_an_s5_document_older_than_g3_is_re_issued(snap):
    late = g3(snap, decided_at="2026-12-18T09:00:00Z")
    ok, detail = issued(late)
    assert not ok and "microarch-spec.md (2026-12-16)" in detail and "2026-12-18" in detail
    redated = edit(
        late,
        "microarch_spec",
        "| HOLEN1-AP-UARCH | 0.1 | Draft | 2026-12-16 |",
        "| HOLEN1-AP-UARCH | 0.2 | Draft | 2026-12-18 |",
    )
    ok, detail = issued(redated, G4_DOCS[:1])
    assert ok, detail


def test_issued_after_architecture_reads_only_present_versioned_documents(snap):
    """A missing document is artifacts_exist's; a document without a date is docs_versioned's."""
    late = g3(snap, decided_at="2026-12-18T09:00:00Z")
    undated = edit(late, "microarch_spec", "| 0.1 | Draft | 2026-12-16 |", "| 0.1 | Draft | soon |")
    assert issued(undated, G4_DOCS[:1])[0]
    assert issued(late, ("docs/absent.md", G4_DOCS[2]))[0]
    broken = checks.with_files(snap, {STATE: "{"})
    assert not issued(broken)[0]


def test_issued_after_architecture_is_a_g4_check():
    gate = next(g for g in checks_gates() if g.id == "G4")
    assert (
        "issued_after_architecture" in gate.checks
        and checks.REGISTRY["issued_after_architecture"].scoped
    )


def test_isa_operands_needs_its_documents(snap):
    for key in ("isa", "numerics"):
        gone = checks.with_files(snap, {path(snap, key): None})
        failing("isa_operands_complete", gone, "is missing")
    failing("isa_operands_complete", edit(snap, "isa", "| 0x02 |", "| 2 |"), "[hex]")
