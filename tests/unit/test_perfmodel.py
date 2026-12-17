"""Tests for the builtin analytical performance model (Phase 2 contract §4.1, §5)."""

from __future__ import annotations

import dataclasses
import tomllib

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import perfinputs as pi
from npu_harness import perfmodel as pm
from npu_harness.tables import find_tables

# A decoder small enough to count by hand: B=1, H=4, heads 2, kv_heads 1, d=2,
# F=8 (gated, 3 matrices), V=10, one layer, 3 prompt tokens, 2 generated, 8-bit.
TINY = pi.Workload(
    id="WL-01",
    kind="decoder",
    source="[A1]",
    layers=1,
    hidden=4,
    heads=2,
    kv_heads=1,
    head_dim=2,
    ffn=8,
    gated_ffn=True,
    vocab=10,
    seq_in=3,
    seq_out=2,
)
# An encoder: kv_heads = heads = 2, plain FFN, no LM head.
ENCODER = dataclasses.replace(
    TINY, id="WL-02", kind="encoder", kv_heads=2, gated_ffn=False, vocab=0, seq_out=0
)
OPS = pi.Workload(
    id="WL-03",
    kind="ops",
    source="[A2]",
    phase="single",
    ops=(pi.OpSpec("conv", 2.0, 1.0), pi.OpSpec("pool", 0.5, 0.0)),
)
TECH = pi.Tech("toy", "[A3]", 100.0, 1000.0, 0.1, 1.0, 10.0, 0.0, 0.5)
POINT = pi.Point("DP-01", "weight-stationary", 4, 1000.0, 1.0, 1.0, "INT8", 2.0)


def rows_by_operator(load: pm.PhaseLoad) -> dict[str, tuple[float, float]]:
    return {row.operator: (row.gop * 1e9, row.mb * 1e6) for row in load.rows}


# --------------------------------------------------------------------------
# Workload analysis
# --------------------------------------------------------------------------


def test_tiny_decoder_prefill_counts_by_hand():
    prefill, decode = pm.analyse(TINY)
    assert (prefill.phase, prefill.tokens, prefill.inferences) == ("prefill", 3, 1)
    counted = rows_by_operator(prefill)
    expected = {
        "QKV projection": (192, 32),
        "attention": (96, 12),
        "softmax": (60, 0),
        "output projection": (96, 16),
        "FFN": (576, 96),
        "norm": (144, 0),
        "activation": (192, 0),
        "RoPE": (54, 0),
        "LM head": (80, 40),
    }
    assert counted.keys() == expected.keys()
    for name, (ops, size) in expected.items():
        assert counted[name] == pytest.approx((ops, size)), name
    assert prefill.gop * 1e9 == pytest.approx(1490)
    assert prefill.mb * 1e6 == pytest.approx(196)
    assert prefill.intensity == pytest.approx(1490 / 196)
    assert prefill.total == pm.OpRow("WL-01", "prefill", "total", prefill.gop, prefill.mb)


def test_tiny_decoder_decode_counts_by_hand():
    _, decode = pm.analyse(TINY)
    assert (decode.phase, decode.tokens) == ("decode", 1)
    counted = rows_by_operator(decode)
    expected = {
        "QKV projection": (64, 32),
        "attention": (64, 20),
        "softmax": (40, 0),
        "output projection": (32, 16),
        "FFN": (192, 96),
        "norm": (48, 0),
        "activation": (64, 0),
        "RoPE": (18, 0),
        "LM head": (80, 40),
    }
    for name, (ops, size) in expected.items():
        assert counted[name] == pytest.approx((ops, size)), name
    assert decode.gop * 1e9 == pytest.approx(602)
    assert decode.mb * 1e6 == pytest.approx(204)


def test_encoder_counts_by_hand():
    (single,) = pm.analyse(ENCODER)
    assert (single.phase, single.tokens, single.inferences) == ("single", 3, 1)
    counted = rows_by_operator(single)
    assert "LM head" not in counted
    assert counted["QKV projection"] == pytest.approx((288, 48))
    assert counted["attention"] == pytest.approx((144, 0))
    assert counted["FFN"] == pytest.approx((384, 64))
    assert single.gop * 1e9 == pytest.approx(1410)
    assert single.mb * 1e6 == pytest.approx(128)


def test_ops_workloads_pass_their_operators_through():
    (single,) = pm.analyse(OPS)
    assert [row.operator for row in single.rows] == ["conv", "pool"]
    assert (single.gop, single.mb, single.tokens, single.inferences) == (2.5, 1.0, 1, 1)
    assert single.rows[1].intensity is None
    assert single.intensity == pytest.approx(2500.0)


def test_analyse_model_keeps_file_order():
    model = pi.Model((TINY, OPS))
    assert [(load.workload, load.phase) for load in pm.analyse_model(model)] == [
        ("WL-01", "prefill"),
        ("WL-01", "decode"),
        ("WL-03", "single"),
    ]


_sizes = st.integers(min_value=1, max_value=4)


@given(layers=_sizes, batch=_sizes, seq_in=st.integers(1, 64), seq_out=st.integers(1, 64))
def test_totals_are_the_sum_of_the_operators(layers, batch, seq_in, seq_out):
    workload = dataclasses.replace(TINY, layers=layers, batch=batch, seq_in=seq_in, seq_out=seq_out)
    for load in pm.analyse(workload):
        assert load.gop == pytest.approx(sum(row.gop for row in load.rows))
        assert load.mb == pytest.approx(sum(row.mb for row in load.rows))
        assert all(row.gop >= 0 and row.mb >= 0 for row in load.rows)


@given(batch=_sizes)
def test_prefill_compute_scales_with_batch_but_weights_do_not(batch):
    one = rows_by_operator(pm.analyse(TINY)[0])
    many = rows_by_operator(pm.analyse(dataclasses.replace(TINY, batch=batch))[0])
    assert many["FFN"][0] == pytest.approx(batch * one["FFN"][0])
    assert many["FFN"][1] == pytest.approx(one["FFN"][1])


# --------------------------------------------------------------------------
# Design points
# --------------------------------------------------------------------------


def test_point_area_and_peak():
    assert pm.peak_gops(POINT) == pytest.approx(8.0)
    assert pm.area_mm2(POINT, TECH) == pytest.approx(0.1014)


def test_decode_at_a_memory_bound_point_by_hand():
    _, decode = pm.analyse(TINY)
    result = pm.evaluate_phase(POINT, TECH, decode)
    assert result.bound == "memory"
    assert result.attainable_gops == pytest.approx(602 / 204)
    # Engine version 2: each operator at its own roof (4 ops/ns, 1 byte/ns), summed.
    time = 246.5e-9
    assert result.metrics["decode_tokens_per_s"] == pytest.approx(1 / time)
    assert result.metrics["tpot_ms"] == pytest.approx(time * 1e3)
    energy = (602 * 1.0 + 204 * 10.0) * 1e-12
    assert result.metrics["power_w"] == pytest.approx(energy / time)
    assert result.metrics["energy_mj_per_token"] == pytest.approx(energy * 1e3)
    assert result.metrics["utilization"] == pytest.approx((602e-9 / time) / 8.0)
    assert result.metrics["tops_per_w"] == pytest.approx((602e-9 / time / 1000) / (energy / time))
    assert "ttft_ms" not in result.metrics


def test_prefill_at_a_compute_bound_point_by_hand():
    prefill, _ = pm.analyse(TINY)
    result = pm.evaluate_phase(POINT, TECH, prefill)
    assert result.bound == "compute"
    assert result.attainable_gops == pytest.approx(4.0)
    # The memory-bound LM head (80 ops, 40 bytes) costs 40 ns, not 20.
    time = (1490 / 4.0 + 20) * 1e-9
    assert result.metrics["ttft_ms"] == pytest.approx(time * 1e3)
    assert result.metrics["prefill_tokens_per_s"] == pytest.approx(3 / time)
    assert result.metrics["latency_ms"] == pytest.approx(time * 1e3)


def test_single_phase_metrics_and_static_power():
    tech = dataclasses.replace(TECH, static_power_mw=1000.0)
    (single,) = pm.analyse(OPS)
    result = pm.evaluate_phase(POINT, tech, single)
    time = 2.5 / 4.0
    assert result.metrics["inferences_per_s"] == pytest.approx(1 / time)
    energy = (2.5e9 * 1.0 + 1e6 * 10.0) * 1e-12 + 1.0 * time
    assert result.metrics["energy_mj_per_inference"] == pytest.approx(energy * 1e3)
    assert "energy_mj_per_token" not in result.metrics


def test_power_and_energy_are_referred_to_the_supply():
    """A regulator efficiency below 1 divides every power and energy metric by it."""
    _, decode = pm.analyse(TINY)
    core = pm.evaluate_phase(POINT, TECH, decode).metrics
    supplied = pm.evaluate_phase(
        POINT, dataclasses.replace(TECH, regulator_efficiency=0.5), decode
    ).metrics
    assert supplied["power_w"] == pytest.approx(core["power_w"] / 0.5)
    assert supplied["energy_mj_per_token"] == pytest.approx(core["energy_mj_per_token"] / 0.5)
    assert supplied["tops_per_w"] == pytest.approx(core["tops_per_w"] * 0.5)
    assert supplied["tpot_ms"] == pytest.approx(core["tpot_ms"])
    point = dataclasses.replace(POINT, regulator_efficiency=0.8)
    overridden = pm.evaluate_phase(
        point, dataclasses.replace(TECH, regulator_efficiency=0.5), decode
    ).metrics
    assert overridden["power_w"] == pytest.approx(core["power_w"] / 0.8)
    (single,) = pm.analyse(OPS)
    plain = pm.evaluate_phase(POINT, TECH, single).metrics
    ops = pm.evaluate_phase(point, TECH, single).metrics
    assert ops["energy_mj_per_inference"] == pytest.approx(plain["energy_mj_per_inference"] / 0.8)


@given(efficiency=st.floats(min_value=0.01, max_value=1.0))
def test_supply_referred_power_scales_inversely_with_efficiency(efficiency):
    prefill, _ = pm.analyse(TINY)
    tech = dataclasses.replace(TECH, static_power_mw=3.0)
    core = pm.evaluate_phase(POINT, tech, prefill).metrics
    supplied = pm.evaluate_phase(
        POINT, dataclasses.replace(tech, regulator_efficiency=efficiency), prefill
    ).metrics
    assert supplied["power_w"] * efficiency == pytest.approx(core["power_w"])
    assert supplied["energy_mj_per_token"] * efficiency == pytest.approx(
        core["energy_mj_per_token"]
    )
    assert supplied["ttft_ms"] == pytest.approx(core["ttft_ms"])


def test_a_phase_without_external_traffic_is_compute_bound():
    load = pm.PhaseLoad("WL-09", "single", (pm.OpRow("WL-09", "single", "x", 1.0, 0.0),), 1, 1)
    result = pm.evaluate_phase(POINT, TECH, load)
    assert (result.intensity, result.bound, result.attainable_gops) == (None, "compute", 4.0)


_points = st.builds(
    pi.Point,
    id=st.just("DP-01"),
    dataflow=st.just("vector"),
    macs=st.integers(1, 4096),
    clock_mhz=st.floats(1, 2000),
    sram_kb=st.floats(0, 4096),
    dram_gbps=st.floats(0.001, 500),
    precision=st.just("INT8"),
    ops_per_mac=st.sampled_from([1.0, 2.0, 4.0]),
)


@given(point=_points)
def test_roofline_is_the_minimum_of_compute_and_bandwidth(point):
    for load in pm.analyse(TINY):
        result = pm.evaluate_phase(point, TECH, load)
        compute = pm.peak_gops(point) * TECH.utilization
        memory = load.intensity * point.dram_gbps
        assert result.attainable_gops == pytest.approx(min(compute, memory))
        assert result.attainable_gops <= result.peak_gops
        assert result.bound == ("memory" if memory < compute else "compute")


@given(point=_points, factor=st.floats(1.0, 8.0))
def test_more_macs_or_bandwidth_never_slows_decode(point, factor):
    _, decode = pm.analyse(TINY)
    base = pm.evaluate_phase(point, TECH, decode).metrics["decode_tokens_per_s"]
    wider = dataclasses.replace(point, macs=int(point.macs * factor))
    faster = dataclasses.replace(point, dram_gbps=point.dram_gbps * factor)
    for better in (wider, faster):
        tokens = pm.evaluate_phase(better, TECH, decode).metrics["decode_tokens_per_s"]
        assert tokens >= base * (1 - 1e-9)


# --------------------------------------------------------------------------
# Sweeps, objectives and KPIs
# --------------------------------------------------------------------------

MODEL_TEXT = """
[[workload]]
id = "WL-01"
kind = "decoder"
source = "[A1]"
layers = 1
hidden = 4
heads = 2
kv_heads = 1
ffn = 8
vocab = 10
seq_in = 3
seq_out = 2
"""

ARCH_TEXT = """
[tech]
node = "toy"
source = "[A3]"
area_per_mac_um2 = 100.0
area_per_kb_sram_um2 = 1000.0
area_fixed_mm2 = 0.1
energy_per_op_pj = 1.0
energy_per_byte_dram_pj = 10.0
utilization = 0.5

[objective]
metric = "decode_tokens_per_s"
workload = "WL-01"
goal = "max"
[[objective.constraint]]
metric = "area_mm2"
op = "<="
value = 0.102

[[point]]
dataflow = "weight-stationary"
macs = 4
clock_mhz = 1000
sram_kb = 1
dram_gbps = 1
precision = "INT8"

[[point]]
dataflow = "weight-stationary"
macs = 4
clock_mhz = 1000
sram_kb = 1
dram_gbps = 2
precision = "INT8"

[[point]]
dataflow = "weight-stationary"
macs = 64
clock_mhz = 1000
sram_kb = 1
dram_gbps = 4
precision = "INT8"
"""

KPI_TEXT = """
point = "DP-02"
[[kpi]]
id = "KPI-01"
name = "Decode throughput"
req = "REQ-PERF-001"
workload = "WL-01"
metric = "decode_tokens_per_s"
target = ">= 6000000"

[[kpi]]
id = "KPI-02"
name = "Prefill power"
req = "REQ-PWR-001, REQ-PWR-002"
workload = "WL-01"
phase = "prefill"
metric = "power_w"
target = "<= 0.001"
plane = "core"

[[kpi]]
id = "KPI-03"
name = "Die area"
req = "REQ-AREA-001"
metric = "area_mm2"
target = "<= 0.2"
"""


def inputs():
    model = pi.parse_model(tomllib.loads(MODEL_TEXT))
    arch = pi.parse_arch(tomllib.loads(ARCH_TEXT))
    kpis = pi.parse_kpis(tomllib.loads(KPI_TEXT))
    return model, arch, kpis


def test_sweep_picks_the_best_feasible_point():
    model, arch, _ = inputs()
    result = pm.sweep(model, arch)
    assert [p.point.id for p in result.points] == ["DP-01", "DP-02", "DP-03"]
    assert [p.feasible for p in result.points] == [True, True, False]
    assert result.best == "DP-02"
    first = result.points[0]
    assert first.objective == pytest.approx(1 / 246.5e-9)
    assert first.power_w == max(phase.metrics["power_w"] for phase in first.phases)
    assert first.peak_tops == pytest.approx(0.008)


def test_sweep_with_minimisation_and_ties_keeps_the_first():
    model, arch, _ = inputs()
    objective = dataclasses.replace(arch.objective, goal="min", constraints=())
    result = pm.sweep(model, dataclasses.replace(arch, objective=objective))
    assert result.best == "DP-01"
    same = dataclasses.replace(
        arch, points=(arch.points[0], dataclasses.replace(arch.points[0], id="DP-02"))
    )
    assert pm.sweep(model, dataclasses.replace(same, objective=objective)).best == "DP-01"


@pytest.mark.parametrize(("op", "best"), [(">=", "DP-03"), (">", "DP-03"), ("<", None)])
def test_constraint_operators(op, best):
    model, arch, _ = inputs()
    constraint = pi.Constraint("area_mm2", op, 0.1014, None, None)
    objective = dataclasses.replace(arch.objective, constraints=(constraint,))
    result = pm.sweep(model, dataclasses.replace(arch, objective=objective))
    assert result.best == best


def test_constraints_on_phase_metrics_use_the_objective_workload():
    model, arch, _ = inputs()
    constraint = pi.Constraint("power_w", "<=", 1.0, None, "decode")
    objective = dataclasses.replace(arch.objective, constraints=(constraint,))
    assert pm.sweep(model, dataclasses.replace(arch, objective=objective)).best == "DP-03"


def test_sweep_refuses_inputs_that_do_not_cross_check():
    model, arch, _ = inputs()
    objective = dataclasses.replace(arch.objective, workload="WL-09")
    with pytest.raises(pi.InputError, match="WL-09 is not in perf/model.toml"):
        pm.sweep(model, dataclasses.replace(arch, objective=objective))


def test_point_metric_objective():
    model, arch, _ = inputs()
    objective = pi.Objective("area_mm2", None, None, "min", ())
    result = pm.sweep(model, dataclasses.replace(arch, objective=objective))
    assert result.best == "DP-01"
    shown = pm.sweep_results(result)["objective"]
    assert (shown["metric"], shown["workload"], shown["phase"]) == ("area_mm2", None, None)


def test_kpis_at_the_selected_point():
    model, arch, kpis = inputs()
    rows = pm.evaluate_kpis(model, arch, kpis)
    first, second, third = rows
    tokens = 4.0 / 602e-9  # DP-02 decode is compute-bound at 4 GOPS
    assert (first.workload, first.phase, first.unit) == ("WL-01", "decode", "tokens/s")
    assert first.model == pytest.approx(tokens)
    assert first.margin_pct == pytest.approx((tokens / 6e6 - 1) * 100)
    assert first.verdict == "Pass"
    assert second.req == "REQ-PWR-001, REQ-PWR-002"
    assert second.verdict == "Fail" and second.margin_pct < 0
    assert (third.workload, third.phase, third.target) == (None, None, "<= 0.2")
    assert third.model == pytest.approx(0.1014)
    assert third.margin_pct == pytest.approx((1 - 0.1014 / 0.2) * 100)


def test_points_override_the_technology():
    model, arch, _ = inputs()
    loads = pm.analyse_model(model)
    point = dataclasses.replace(
        arch.points[0],
        utilization=0.25,
        area_per_mac_um2=200.0,
        extra_area_mm2=0.2,
        energy_per_op_pj=2.0,
    )
    assert pm.area_mm2(point, arch.tech) == pytest.approx((4 * 200 + 1000) / 1e6 + 0.1 + 0.2)
    result = pm.evaluate_point(model, arch, point, loads)
    prefill, decode = result.phases
    assert prefill.attainable_gops == pytest.approx(8 * 0.25) and prefill.bound == "compute"
    assert result.area_mm2 == pytest.approx(0.3018) and result.feasible is False
    base = pm.evaluate_point(model, arch, arch.points[0], loads).phases[1]
    energy = decode.metrics["energy_mj_per_token"] - base.metrics["energy_mj_per_token"]
    assert energy == pytest.approx(602 * 1.0 * 1e-12 * 1e3)
    sweep = pm.Sweep(
        model, arch, (result, pm.evaluate_point(model, arch, arch.points[1], loads)), None
    )
    shown = pm.sweep_results(sweep)
    assert [p["utilization"] for p in shown["points"]] == [0.25, 0.5]
    assert [p["regulator_efficiency"] for p in shown["points"]] == [1.0, 1.0]
    assert shown["utilization"] == 0.5


def test_bit_overrides_change_the_bytes_at_that_point():
    model, arch, _ = inputs()
    loads = pm.analyse_model(model)
    assert pm.point_loads(model, arch.points[0], loads) is loads
    narrow = dataclasses.replace(arch.points[0], weight_bits=4.0, kv_bits=4.0)
    _, decode = pm.point_loads(model, narrow, loads)
    assert decode.mb == pytest.approx(102e-6) and decode.gop == pytest.approx(602e-9)
    result = pm.evaluate_point(model, arch, narrow, loads)
    assert result.phases[1].intensity == pytest.approx(602 / 102)
    weights_only = dataclasses.replace(arch.points[0], weight_bits=4.5)
    _, decode = pm.point_loads(model, weights_only, loads)
    assert 102e-6 < decode.mb < 204e-6
    (ops,) = pm.point_loads(pi.Model((OPS,)), narrow, pm.analyse(OPS))
    assert ops.mb == pytest.approx(1.0)


def test_exact_kpis_pass_inside_the_band():
    model, arch, kpis = inputs()
    exact = dataclasses.replace(
        kpis.kpis[2], metric="macs", target=pi.Target("=", 4.0), unit="MACs"
    )
    (row,) = pm.evaluate_kpis(model, arch, dataclasses.replace(kpis, kpis=(exact,)))
    assert (row.target, row.margin_pct, row.verdict) == ("= 4", 0.0, "Pass")
    missed = dataclasses.replace(exact, target=pi.Target("=", 5.0))
    (row,) = pm.evaluate_kpis(model, arch, dataclasses.replace(kpis, kpis=(missed,)))
    assert (row.margin_pct, row.verdict) == (pytest.approx(-20.0), "Fail")


def test_kpis_point_override_and_bad_references():
    model, arch, kpis = inputs()
    rows = pm.evaluate_kpis(model, arch, kpis, point="DP-03")
    assert rows[2].model == pytest.approx(pm.area_mm2(arch.point("DP-03"), arch.tech))
    with pytest.raises(pi.InputError, match="DP-09 is not a design point"):
        pm.evaluate_kpis(model, arch, kpis, point="DP-09")


@pytest.mark.parametrize(
    ("op", "model", "target", "margin"),
    [
        (">=", 12.0, 10.0, 20.0),
        (">=", 8.0, 10.0, -20.0),
        ("<=", 8.0, 10.0, 20.0),
        ("<=", 15.0, 10.0, -50.0),
        ("=", 10.04, 10.0, 0.0),
        ("=", 9.0, 10.0, -10.0),
    ],
)
def test_margin(op, model, target, margin):
    assert pm.margin_pct(pi.Target(op, target), model) == pytest.approx(margin)


# --------------------------------------------------------------------------
# Results and rendering
# --------------------------------------------------------------------------

RUN = "RUN-0123456789"


def test_workload_results_and_operator_table():
    model, _, _ = inputs()
    results = pm.workload_results(pm.analyse_model(model))
    totals = results["totals"]
    assert [t["phase"] for t in totals] == ["prefill", "decode"]
    assert totals[0]["tokens"] == 3 and totals[0]["gop"] == pytest.approx(1.49e-6)
    operators = [r["operator"] for r in results["rows"] if r["phase"] == "prefill"]
    assert operators[-1] == "total" and len(operators) == 10
    softmax = next(r for r in results["rows"] if r["operator"] == "softmax")
    assert softmax["intensity"] is None
    text = pm.render_workload(results, RUN)
    (table,) = find_tables(text, pm.OP_HEADER)
    assert table.rows[0] == (
        "WL-01",
        "prefill",
        "QKV projection",
        "0.000000192",
        "0.000032",
        "6",
        RUN,
    )
    assert table.rows[2][5] == "—"
    assert len(table.rows) == 20


def test_sweep_results_and_tables():
    model, arch, _ = inputs()
    results = pm.sweep_results(pm.sweep(model, arch))
    assert results["best"] == "DP-02" and results["utilization"] == 0.5
    assert results["objective"] == {
        "metric": "decode_tokens_per_s",
        "workload": "WL-01",
        "phase": "decode",
        "goal": "max",
        "constraints": [
            {"metric": "area_mm2", "op": "<=", "value": 0.102, "workload": None, "phase": None}
        ],
    }
    point = results["points"][0]
    assert set(point) >= {
        "id",
        "dataflow",
        "macs",
        "clock_mhz",
        "sram_kb",
        "dram_gbps",
        "precision",
        "peak_tops",
        "area_mm2",
        "power_w",
        "feasible",
        "objective",
    }
    roof = results["roofline"][1]
    assert (roof["point"], roof["workload"], roof["phase"], roof["bound"]) == (
        "DP-01",
        "WL-01",
        "decode",
        "memory",
    )
    assert "decode_tokens_per_s" in roof["metrics"]
    text = pm.render_sweep(results, RUN)
    (design,) = find_tables(text, pm.DESIGN_POINT_HEADER)
    assert [row[10] for row in design.rows] == ["No", "Yes", "No"]
    assert design.rows[0] == (
        "DP-01",
        "weight-stationary",
        "4",
        "1000",
        "1",
        "1",
        "INT8",
        "0.008",
        "0.1014",
        design.rows[0][9],
        "No",
        RUN,
    )
    (roofline,) = find_tables(text, pm.ROOFLINE_HEADER)
    assert len(roofline.rows) == 6
    assert roofline.rows[1][:3] == ("DP-01", "WL-01", "decode") and roofline.rows[1][7] == "memory"


def test_render_sweep_without_a_feasible_point_selects_nothing():
    model, arch, _ = inputs()
    objective = dataclasses.replace(
        arch.objective, constraints=(pi.Constraint("area_mm2", "<", 0.0, None, None),)
    )
    results = pm.sweep_results(pm.sweep(model, dataclasses.replace(arch, objective=objective)))
    assert results["best"] is None
    (design,) = find_tables(pm.render_sweep(results, RUN), pm.DESIGN_POINT_HEADER)
    assert {row[10] for row in design.rows} == {"No"}


def test_kpi_results_and_table():
    model, arch, kpis = inputs()
    results = pm.kpi_results("DP-02", pm.evaluate_kpis(model, arch, kpis))
    assert results["point"] == "DP-02"
    assert results["rows"][2]["workload"] is None
    text = pm.render_kpis(results, RUN)
    (table,) = find_tables(text, pm.KPI_HEADER)
    first, _, third = table.rows
    assert first[:5] == ("KPI-01", "Decode throughput", "REQ-PERF-001", "WL-01", "decode")
    assert first[5] == ">= 6000000" and first[9] == "Pass" and first[10] == RUN
    assert third[3:5] == ("—", "—") and third[7] == "mm2"


def test_headers_match_the_contract():
    assert pm.OP_HEADER == ("Workload", "Phase", "Operator", "GOP", "MB", "Intensity", "Run")
    assert pm.ROOFLINE_HEADER == (
        "Point",
        "Workload",
        "Phase",
        "Peak GOPS",
        "DRAM GB/s",
        "Intensity",
        "Attainable GOPS",
        "Bound",
        "Run",
    )
    assert pm.DESIGN_POINT_HEADER == (
        "ID",
        "Dataflow",
        "MACs",
        "Clock (MHz)",
        "SRAM (KB)",
        "DRAM (GB/s)",
        "Precision",
        "Peak (TOPS)",
        "Area (mm2)",
        "Power (W)",
        "Selected",
        "Run",
    )
    assert pm.KPI_HEADER == (
        "ID",
        "KPI",
        "Req",
        "Workload",
        "Phase",
        "Target",
        "Model",
        "Unit",
        "Margin (%)",
        "Verdict",
        "Run",
    )
