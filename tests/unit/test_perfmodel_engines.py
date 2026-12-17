"""Tests for engine version 2 of the builtin performance model (contract §5.1, §5.3, §5.4).

Per-operator time (each operator at its own roof), several engines per point
with per-precision rates, duty-cycle power at a required rate, and the power
plane of KPIs.
"""

from __future__ import annotations

import dataclasses
import tomllib

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import perfinputs as pi
from npu_harness import perfmodel as pm
from tests.unit.test_perfmodel import OPS, POINT, TECH, TINY, inputs

# TINY decode per operator at POINT (4 ops/ns after utilisation, 1 byte/ns):
# (ops, bytes) -> max(ops / 4, bytes / 1) ns.
DECODE_NS = {
    "QKV projection": 32.0,
    "attention": 20.0,
    "softmax": 10.0,
    "output projection": 16.0,
    "FFN": 96.0,
    "norm": 12.0,
    "activation": 16.0,
    "RoPE": 4.5,
    "LM head": 40.0,
}
PREFILL_NS = 48 + 24 + 15 + 24 + 144 + 36 + 48 + 13.5 + 40


def vector_point(**changes) -> pi.Point:
    """POINT with a vector engine that runs the softmax, norm and activation."""
    engine = pi.Engine(
        "vector",
        2,
        500.0,
        2.0,
        "INT16",
        utilization=1.0,
        energy_per_op_pj=0.5,
        area_per_mac_um2=50.0,
        extra_area_mm2=0.01,
        runs=("softmax", "norm", "activation"),
    )
    return dataclasses.replace(POINT, engines=(dataclasses.replace(engine, **changes),))


# --------------------------------------------------------------------------
# Item 13: every operator at its own roof
# --------------------------------------------------------------------------


def test_decode_time_is_the_sum_of_operator_times():
    _, decode = pm.analyse(TINY)
    result = pm.evaluate_phase(POINT, TECH, decode)
    time = sum(DECODE_NS.values()) * 1e-9
    assert time == pytest.approx(246.5e-9)
    assert result.metrics["tpot_ms"] == pytest.approx(time * 1e3)
    assert result.metrics["decode_tokens_per_s"] == pytest.approx(1 / time)
    energy = (602 * 1.0 + 204 * 10.0) * 1e-12
    assert result.metrics["power_w"] == pytest.approx(energy / time)
    assert result.metrics["energy_mj_per_token"] == pytest.approx(energy * 1e3)
    assert result.metrics["utilization"] == pytest.approx((602 / 8) * 1e-9 / time)
    assert result.effective_gops == pytest.approx(602e-9 / time)
    # The phase roofline row keeps the contract §4.1 arithmetic.
    assert result.attainable_gops == pytest.approx(602 / 204) and result.bound == "memory"
    by_name = {o.operator: o for o in result.operators}
    assert {name: o.time_s * 1e9 for name, o in by_name.items()} == pytest.approx(DECODE_NS)
    assert by_name["FFN"].bound == "memory" and by_name["softmax"].bound == "compute"
    assert {o.engine for o in result.operators} == {"main"}
    assert {o.precision for o in result.operators} == {"INT8"}
    assert by_name["FFN"].peak_gops == 8.0 and by_name["FFN"].utilization == 0.5


def test_a_memory_bound_operator_inside_a_compute_bound_phase_is_costed():
    prefill, _ = pm.analyse(TINY)
    result = pm.evaluate_phase(POINT, TECH, prefill)
    assert result.bound == "compute" and result.attainable_gops == pytest.approx(4.0)
    assert result.metrics["ttft_ms"] == pytest.approx(PREFILL_NS * 1e-6)
    assert PREFILL_NS > 1490 / 4  # the phase-total roofline hid the LM head
    head = next(o for o in result.operators if o.operator == "LM head")
    assert head.bound == "memory" and head.time_s == pytest.approx(40e-9)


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
def test_operator_time_is_never_below_the_phase_roofline_time(point):
    """Per-operator costing never beats the phase total; one operator gives the same time."""
    for load in (*pm.analyse(TINY), *pm.analyse(OPS)):
        result = pm.evaluate_phase(point, TECH, load)
        roofline_time = load.gop / result.attainable_gops
        latency = result.metrics["latency_ms"] / 1e3
        assert latency >= roofline_time * (1 - 1e-9)
        single = dataclasses.replace(load, rows=(load.total,))
        alone = pm.evaluate_phase(point, TECH, single).metrics["latency_ms"] / 1e3
        assert alone == pytest.approx(roofline_time)


@given(point=_points)
def test_a_point_without_engines_keeps_the_version_1_roofline(point):
    """Peak, intensity, attainable and bound are the version-1 values for every point."""
    for load in pm.analyse(TINY):
        result = pm.evaluate_phase(point, TECH, load)
        compute = pm.peak_gops(point) * TECH.utilization
        memory = load.intensity * point.dram_gbps
        assert result.peak_gops == pm.peak_gops(point)
        assert result.intensity == load.intensity and result.dram_gbps == point.dram_gbps
        assert result.attainable_gops == pytest.approx(min(compute, memory))
        assert result.bound == ("memory" if memory < compute else "compute")


@given(point=_points, runs=st.sets(st.sampled_from(pi.TRANSFORMER_OPERATORS), min_size=1))
def test_an_engine_identical_to_the_array_changes_nothing(point, runs):
    """Moving operators to an engine with the main engine's figures gives the same metrics."""
    twin = dataclasses.replace(pi.main_engine(point), name="twin", runs=tuple(sorted(runs)))
    split = dataclasses.replace(point, engines=(twin,))
    for load in pm.analyse(TINY):
        plain = pm.evaluate_phase(point, TECH, load).metrics
        moved = pm.evaluate_phase(split, TECH, load).metrics
        assert moved == pytest.approx(dict(plain))


# --------------------------------------------------------------------------
# Item 9: engines, rates and precisions
# --------------------------------------------------------------------------


def test_operators_run_on_their_engine_by_hand():
    _, decode = pm.analyse(TINY)
    point = vector_point()
    result = pm.evaluate_phase(point, TECH, decode)
    by_name = {o.operator: o for o in result.operators}
    # The vector engine: 2 MACs x 2 ops x 500 MHz = 2 GOPS at utilisation 1.
    assert by_name["softmax"].engine == "vector" and by_name["softmax"].peak_gops == 2.0
    assert by_name["softmax"].time_s == pytest.approx(20e-9)
    assert by_name["norm"].time_s == pytest.approx(24e-9)
    assert by_name["activation"].time_s == pytest.approx(32e-9)
    assert by_name["softmax"].precision == "INT16"
    time = (sum(DECODE_NS.values()) - 10 - 12 - 16 + 20 + 24 + 32) * 1e-9
    assert result.metrics["tpot_ms"] == pytest.approx(time * 1e3)
    vector_ops = 40 + 48 + 64
    energy = ((602 - vector_ops) * 1.0 + vector_ops * 0.5 + 204 * 10.0) * 1e-12
    assert result.metrics["energy_mj_per_token"] == pytest.approx(energy * 1e3)
    busy = (602 - vector_ops) / 8 + vector_ops / 2
    assert result.metrics["utilization"] == pytest.approx(busy * 1e-9 / time)


def test_engines_add_their_area():
    point = vector_point()
    assert pm.area_mm2(point, TECH) == pytest.approx(0.1014 + 2 * 50 / 1e6 + 0.01)
    plain = vector_point(area_per_mac_um2=None)
    assert pm.area_mm2(plain, TECH) == pytest.approx(0.1014 + 2 * 100 / 1e6 + 0.01)


def test_a_phase_selector_moves_only_that_phase():
    """``WL-01:decode`` puts the decode on its engine and leaves the prefill on main (R2-3)."""
    prefill, decode = pm.analyse(TINY)
    gemv = pi.Engine("gemv", 2, 500.0, 2.0, "INT8", utilization=1.0, runs=("WL-01:decode",))
    split = dataclasses.replace(POINT, engines=(gemv,))
    whole = dataclasses.replace(POINT, engines=(dataclasses.replace(gemv, runs=("WL-01",)),))
    assert pm.evaluate_phase(split, TECH, prefill) == pm.evaluate_phase(POINT, TECH, prefill)
    assert pm.evaluate_phase(split, TECH, decode) == pm.evaluate_phase(whole, TECH, decode)
    assert {o.engine for o in pm.evaluate_phase(split, TECH, decode).operators} == {"gemv"}
    ffn = dataclasses.replace(gemv, runs=("WL-01:decode:FFN",))
    ffn_only = dataclasses.replace(POINT, engines=(ffn,))
    engines = {o.operator: o.engine for o in pm.evaluate_phase(ffn_only, TECH, decode).operators}
    assert engines.pop("FFN") == "gemv" and set(engines.values()) == {"main"}


def test_an_engine_with_zero_area_per_mac_adds_only_its_own_fixed_area():
    """0 per MAC is the engine's own value, not a fallback to the point's (R2-2)."""
    point = vector_point(area_per_mac_um2=0.0)
    (engine,) = point.engines
    assert pm.engine_area_mm2(engine, TECH) == pytest.approx(0.01)
    assert pm.area_mm2(point, TECH) == pytest.approx(0.1014 + 0.01)


@given(
    point=_points,
    macs=st.integers(1, 65536),
    extra=st.floats(0, 50),
    runs=st.sets(st.sampled_from(pi.TRANSFORMER_OPERATORS), min_size=1),
)
def test_a_zero_area_engine_adds_nothing_but_its_fixed_area(point, macs, extra, runs):
    """An engine that reuses the main array (0 per MAC, no fixed area) leaves the area unchanged."""
    mode = pi.Engine(
        "mode",
        macs,
        point.clock_mhz,
        2.0,
        "INT8",
        area_per_mac_um2=0.0,
        extra_area_mm2=extra,
        runs=tuple(sorted(runs)),
    )
    with_mode = dataclasses.replace(point, engines=(mode,))
    assert pm.area_mm2(with_mode, TECH) == pytest.approx(pm.area_mm2(point, TECH) + extra)
    bare = dataclasses.replace(with_mode, engines=(dataclasses.replace(mode, extra_area_mm2=0.0),))
    assert pm.area_mm2(bare, TECH) == pm.area_mm2(point, TECH)


def test_an_engine_uses_the_points_constants_unless_it_states_its_own():
    _, decode = pm.analyse(TINY)
    point = vector_point(utilization=None, energy_per_op_pj=None)
    softmax = next(
        o for o in pm.evaluate_phase(point, TECH, decode).operators if o.operator == "softmax"
    )
    assert softmax.utilization == 0.5 and softmax.time_s == pytest.approx(40e-9)
    single = dataclasses.replace(TINY, precision="INT16")
    (_, decode16) = pm.analyse(single)
    softmax = next(
        o for o in pm.evaluate_phase(point, TECH, decode16).operators if o.operator == "softmax"
    )
    assert softmax.precision == "INT16"


def test_a_precision_rate_speeds_up_its_operators():
    fast = dataclasses.replace(POINT, rates=(("INT4", 4.0),))
    narrow = dataclasses.replace(TINY, precision="INT4")
    prefill, _ = pm.analyse(narrow)
    result = pm.evaluate_phase(fast, TECH, prefill)
    ffn = next(o for o in result.operators if o.operator == "FFN")
    assert (ffn.precision, ffn.peak_gops) == ("INT4", 16.0)
    assert ffn.time_s == pytest.approx(96e-9)  # memory-bound once compute doubles
    # The roofline row stays on the main engine's base rate.
    assert result.peak_gops == 8.0
    plain = pm.evaluate_phase(POINT, TECH, prefill)
    assert result.metrics["ttft_ms"] < plain.metrics["ttft_ms"]
    assert result.metrics["power_w"] > plain.metrics["power_w"]


def test_ops_operators_may_state_their_own_precision():
    ops = dataclasses.replace(
        OPS, precision="INT8", ops=(OPS.ops[0], dataclasses.replace(OPS.ops[1], precision="INT4"))
    )
    (single,) = pm.analyse(ops)
    assert [row.precision for row in single.rows] == ["INT8", "INT4"]
    fast = dataclasses.replace(POINT, rates=(("INT4", 8.0),))
    result = pm.evaluate_phase(fast, TECH, single)
    pool = result.operators[1]
    assert pool.peak_gops == 32.0 and pool.time_s == pytest.approx(0.5 / 16)


# --------------------------------------------------------------------------
# Item 9: duty-cycle power at a required rate
# --------------------------------------------------------------------------


def test_duty_cycle_power_by_hand():
    tech = dataclasses.replace(TECH, static_power_mw=1000.0, regulator_efficiency=0.5)
    (single,) = pm.analyse(dataclasses.replace(OPS, rate=1.2))
    assert single.rate == 1.2
    metrics = pm.evaluate_phase(POINT, tech, single).metrics
    time = 2.5 / 4.0
    dynamic = (2.5e9 * 1.0 + 1e6 * 10.0) * 1e-12
    assert metrics["duty_cycle"] == pytest.approx(1.2 * time)
    assert metrics["avg_power_w"] == pytest.approx((dynamic * 1.2 + 1.0) / 0.5)
    assert metrics["power_w"] == pytest.approx((dynamic / time + 1.0) / 0.5)


def test_a_decoder_rate_is_decode_tokens_per_second():
    prefill, decode = pm.analyse(dataclasses.replace(TINY, rate=1e6, batch=2))
    assert (prefill.rate, decode.rate) == (None, 1e6)
    metrics = pm.evaluate_phase(POINT, TECH, decode).metrics
    assert "avg_power_w" not in pm.evaluate_phase(POINT, TECH, prefill).metrics
    time = metrics["tpot_ms"] / 1e3
    assert metrics["duty_cycle"] == pytest.approx(1e6 * time / 2)


@given(
    rate=st.floats(1e-3, 1e9),
    static=st.floats(0, 5000),
    efficiency=st.floats(0.05, 1.0),
    point=_points,
)
def test_duty_cycle_power_is_at_least_static_and_at_most_busy_power(
    rate, static, efficiency, point
):
    tech = dataclasses.replace(TECH, static_power_mw=static, regulator_efficiency=efficiency)
    for load in (*pm.analyse(dataclasses.replace(TINY, rate=rate)), *pm.analyse(OPS)):
        loaded = dataclasses.replace(load, rate=rate)
        metrics = pm.evaluate_phase(point, tech, loaded).metrics
        assert metrics["avg_power_w"] >= static / 1000 * (1 - 1e-9)
        if metrics["duty_cycle"] <= 1:
            assert metrics["avg_power_w"] <= metrics["power_w"] * (1 + 1e-9)


# --------------------------------------------------------------------------
# Item 5: the power plane of KPIs
# --------------------------------------------------------------------------

PLANE_ARCH_EXTRA = "regulator_efficiency = 0.5\n"


def kpi(metric: str, plane: str | None, target: str = "<= 1000", **changes) -> pi.KpiSpec:
    phase = changes.pop("phase", "decode")
    return pi.KpiSpec(
        "KPI-09",
        "Power",
        ("REQ-PWR-001",),
        "WL-01",
        phase,
        metric,
        pi.parse_target(target),
        pi.METRICS[metric].unit,
        plane,
        **changes,
    )


def evaluate(spec: pi.KpiSpec, stated: bool, model=None):
    base, arch, kpis = inputs()
    tech = dataclasses.replace(arch.tech, regulator_efficiency=0.5, regulator_stated=stated)
    arch = dataclasses.replace(arch, tech=tech)
    (row,) = pm.evaluate_kpis(model or base, arch, dataclasses.replace(kpis, kpis=(spec,)))
    return row


def test_a_kpi_without_a_plane_fails_with_a_reason():
    row = evaluate(kpi("power_w", None), stated=True)
    assert (row.verdict, row.plane) == ("Fail", None)
    assert row.reason == "plane is required for metric power_w: core or supply"
    assert row.margin_pct > 0


def test_a_supply_kpi_needs_a_stated_regulator_efficiency():
    row = evaluate(kpi("power_w", "supply"), stated=False)
    assert row.verdict == "Fail"
    assert row.reason == (
        "plane supply needs regulator_efficiency stated in [tech] or at DP-02: "
        "the default 1 is the core rail"
    )
    row = evaluate(kpi("power_w", "supply"), stated=True)
    assert (row.verdict, row.reason, row.plane) == ("Pass", None, "supply")


def test_a_core_kpi_reports_the_core_rail_value():
    supply = evaluate(kpi("power_w", "supply"), stated=True)
    core = evaluate(kpi("power_w", "core"), stated=False)
    assert core.model == pytest.approx(supply.model * 0.5) and core.reason is None
    supply = evaluate(kpi("tops_per_w", "supply", ">= 0.001"), stated=True)
    core = evaluate(kpi("tops_per_w", "core", ">= 0.001"), stated=True)
    assert core.model == pytest.approx(supply.model / 0.5)


def test_a_kpi_on_another_metric_needs_no_plane():
    row = evaluate(kpi("tpot_ms", None, "<= 1"), stated=False)
    assert (row.verdict, row.reason, row.plane) == ("Pass", None, None)


def test_average_power_fails_when_the_rate_cannot_be_sustained():
    base, _, _ = inputs()
    fast = pi.Model((dataclasses.replace(base.workloads[0], rate=1e9),))
    row = evaluate(kpi("avg_power_w", "core"), stated=False, model=fast)
    assert row.verdict == "Fail"
    assert row.reason.startswith("the required rate needs a duty cycle of ")
    assert row.reason.endswith("(above 1): decode of WL-01 cannot keep up at DP-02")
    slow = pi.Model((dataclasses.replace(base.workloads[0], rate=1.0),))
    row = evaluate(kpi("avg_power_w", "core"), stated=False, model=slow)
    assert (row.verdict, row.reason) == ("Pass", None)
    both = evaluate(kpi("avg_power_w", None), stated=False, model=fast)
    assert both.reason.count("; ") == 1


def test_kpi_results_record_plane_and_reason():
    rows = (
        evaluate(kpi("power_w", None), stated=True),
        evaluate(kpi("tpot_ms", None, "<= 1"), True),
    )
    shown = pm.kpi_results("DP-02", rows)["rows"]
    assert [(r["plane"], r["reason"]) for r in shown] == [
        (None, "plane is required for metric power_w: core or supply"),
        (None, None),
    ]


# --------------------------------------------------------------------------
# Run results
# --------------------------------------------------------------------------

ENGINE_ARCH = """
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

[[point]]
dataflow = "weight-stationary"
macs = 4
clock_mhz = 1000
sram_kb = 1
dram_gbps = 1
precision = "INT8"
rates = { INT4 = 4 }
[[point.engine]]
name = "vector"
macs = 2
clock_mhz = 500
utilization = 1.0
runs = ["softmax"]
"""


def test_sweep_results_list_engines_and_operators():
    model, _, _ = inputs()
    arch = pi.parse_arch(tomllib.loads(ENGINE_ARCH))
    results = pm.sweep_results(pm.sweep(model, arch))
    (point,) = results["points"]
    main, vector = point["engines"]
    assert main == {
        "name": "main",
        "macs": 4,
        "clock_mhz": 1000.0,
        "ops_per_mac": 2.0,
        "precision": "INT8",
        "rates": {"INT4": 4.0},
        "utilization": 0.5,
        "peak_tops": 0.008,
        "area_mm2": pytest.approx(0.0004),
        "runs": [],
    }
    assert vector["runs"] == ["softmax"] and vector["peak_tops"] == pytest.approx(0.002)
    assert vector["utilization"] == 1.0 and vector["area_mm2"] == pytest.approx(0.0002)
    decode = results["roofline"][1]
    assert decode["effective_gops"] == pytest.approx(602e-9 / (decode["metrics"]["tpot_ms"] / 1e3))
    softmax = next(o for o in decode["operators"] if o["operator"] == "softmax")
    assert softmax == {
        "operator": "softmax",
        "engine": "vector",
        "precision": "INT8",
        "gop": pytest.approx(40e-9),
        "mb": 0.0,
        "peak_gops": 2.0,
        "utilization": 1.0,
        "time_ms": pytest.approx(20e-6),
        "bound": "compute",
    }
