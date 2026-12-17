"""Tests for the engine-version-2 input fields (Phase 2 contract §5.2 to §5.4).

Engines and per-precision rates on a design point, a workload's precision and
required rate, and the plane of a power, energy or TOPS/W KPI.
"""

from __future__ import annotations

import dataclasses
import tomllib

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import perfinputs as pi
from tests.unit.test_perfinputs import ARCH, KPIS, MODEL

ENGINE_ARCH = ARCH.replace(
    "[sweep]",
    """rates = { INT4 = 4 }
[[point.engine]]
name = "vector"
macs = 32
clock_mhz = 100
precision = "INT16"
rates = { INT8 = 4.0 }
utilization = 0.5
energy_per_op_pj = 0.8
area_per_mac_um2 = 900
extra_area_mm2 = 0.05
runs = ["softmax", "norm", "WL-03:conv stack"]
[[point.engine]]
name = "crypto"
macs = 1
runs = ["WL-02"]

[sweep]""",
)


def data(text: str) -> dict:
    return tomllib.loads(text)


def problems_of(parse, value) -> tuple[str, ...]:
    with pytest.raises(pi.InputError) as caught:
        parse(value)
    return caught.value.problems


# --------------------------------------------------------------------------
# model.toml: precision and required rate
# --------------------------------------------------------------------------


def test_workloads_and_operators_may_state_a_precision_and_a_rate():
    text = MODEL.replace("weight_bits = 4\n", 'weight_bits = 4\nprecision = "W4A8"\nrate = 10\n')
    text = text.replace("mb = 25.0", 'mb = 25.0\nprecision = "INT4"').replace(
        'source = "[A2]"', 'source = "[A2]"\nrate = 30\nprecision = "INT8"'
    )
    decoder, encoder, ops = pi.parse_model(data(text)).workloads
    assert (decoder.precision, decoder.rate) == ("W4A8", 10.0)
    assert (encoder.precision, encoder.rate) == (None, None)
    assert (ops.precision, ops.rate, ops.ops[0].precision) == ("INT8", 30.0, "INT4")
    assert decoder.rate_phases == ("decode",)
    assert encoder.rate_phases == ()
    assert ops.rate_phases == ("single",)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        (
            "weight_bits = 4\n",
            "weight_bits = 4\nrate = 0\n",
            "workload[0].rate must be a number > 0",
        ),
        ("weight_bits = 4\n", 'weight_bits = 4\nprecision = ""\n', "workload[0].precision must be"),
        ("mb = 25.0", "mb = 25.0\nprecision = 4", "workload[2].op[0].precision must be"),
    ],
)
def test_precision_and_rate_problems(old, new, message):
    found = problems_of(pi.parse_model, data(MODEL.replace(old, new, 1)))
    assert any(problem.startswith(message) for problem in found), found


# --------------------------------------------------------------------------
# arch.toml: engines and rates
# --------------------------------------------------------------------------


def test_points_may_declare_engines_and_rates():
    arch = pi.parse_arch(data(ENGINE_ARCH))
    point = arch.points[0]
    assert point.rates == (("INT4", 4.0),)
    vector, crypto = point.engines
    assert vector == pi.Engine(
        "vector",
        32,
        100.0,
        2.0,
        "INT16",
        (("INT8", 4.0),),
        0.5,
        0.8,
        900.0,
        0.05,
        ("softmax", "norm", "WL-03:conv stack"),
    )
    # Unstated clock and precision are the point's own.
    assert (crypto.clock_mhz, crypto.precision, crypto.ops_per_mac) == (50.0, "INT8", 2.0)
    assert (crypto.utilization, crypto.energy_per_op_pj, crypto.area_per_mac_um2) == (
        None,
        None,
        None,
    )
    assert crypto.extra_area_mm2 == 0.0 and crypto.runs == ("WL-02",)
    # Grid points have no engines and no rates.
    assert all(p.engines == () and p.rates == () for p in arch.points[1:])


def test_the_main_engine_is_the_point_itself():
    point = pi.parse_arch(data(ENGINE_ARCH)).points[0]
    main = pi.main_engine(point)
    assert main == pi.Engine(
        pi.MAIN_ENGINE, 256, 50.0, 2.0, "INT8", (("INT4", 4.0),), None, None, None, 0.0, ()
    )
    assert [e.name for e in pi.point_engines(point)] == ["main", "vector", "crypto"]


def test_engine_rates_fall_back_to_the_base_rate():
    point = pi.parse_arch(data(ENGINE_ARCH)).points[0]
    main, vector, _ = pi.point_engines(point)
    assert (main.rate("INT4"), main.rate("INT8"), main.rate(None), main.rate("FP16")) == (
        4.0,
        2.0,
        2.0,
        2.0,
    )
    assert vector.rate("INT8") == 4.0 and vector.rate("INT16") == 2.0


def test_operators_map_to_the_most_specific_engine():
    point = pi.parse_arch(data(ENGINE_ARCH)).points[0]
    point = dataclasses.replace(
        point,
        engines=(
            *point.engines,
            pi.Engine("dsp", 4, 50.0, 2.0, "INT8", runs=("WL-02:softmax",)),
        ),
    )

    def name(workload: str, operator: str) -> str:
        return pi.engine_for(point, workload, operator).name

    assert name("WL-01", "softmax") == "vector"  # operator name
    assert name("WL-01", "FFN") == "main"  # unmapped
    assert name("WL-03", "conv stack") == "vector"  # workload and operator
    assert name("WL-02", "FFN") == "crypto"  # whole workload
    assert name("WL-02", "norm") == "vector"  # an operator beats a workload
    assert name("WL-02", "softmax") == "dsp"  # workload and operator beat both


# --------------------------------------------------------------------------
# Selectors by phase (round 2 defect R2-3)
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("selector", "parts"),
    [
        ("softmax", (None, None, "softmax")),
        ("WL-10", ("WL-10", None, None)),
        ("WL-03:MFCC", ("WL-03", None, "MFCC")),
        ("WL-01:prefill", ("WL-01", "prefill", None)),
        ("WL-01:decode:FFN", ("WL-01", "decode", "FFN")),
        (" WL-01 : decode : LM head ", ("WL-01", "decode", "LM head")),
        ("WL-02:single", ("WL-02", "single", None)),
        ("WL-03:a:b", ("WL-03", None, "a:b")),
        ("WL-03:Prefill", ("WL-03", None, "Prefill")),
        ("prefill", (None, None, "prefill")),
        ("decode:FFN", (None, None, "decode:FFN")),
    ],
)
def test_selectors_split_into_workload_phase_and_operator(selector, parts):
    """A phase name right after the WL- ID qualifies the selector; anything else is an operator."""
    found = pi.split_selector(selector)
    assert found == parts
    assert (found.workload, found.phase, found.operator) == parts


def phase_point(*engines: tuple[str, tuple[str, ...]]) -> pi.Point:
    """The first point of ENGINE_ARCH with only the given (name, runs) engines."""
    point = pi.parse_arch(data(ENGINE_ARCH)).points[0]
    return dataclasses.replace(
        point,
        engines=tuple(pi.Engine(name, 4, 50.0, 2.0, "INT8", runs=runs) for name, runs in engines),
    )


def test_a_phase_selector_splits_a_decoder_across_engines():
    point = phase_point(
        ("gemv", ("WL-01:decode",)),
        ("vector", ("softmax",)),
        ("big", ("WL-01:prefill:FFN",)),
        ("head", ("WL-01:LM head",)),
    )

    def name(phase: str | None, operator: str) -> str:
        return pi.engine_for(point, "WL-01", operator, phase).name

    assert name("decode", "FFN") == "gemv"  # every decode operator
    assert name("decode", "QKV projection") == "gemv"
    assert name("prefill", "QKV projection") == "main"  # the prefill is not forced onto gemv
    assert name("prefill", "FFN") == "big"  # workload, phase and operator beat everything
    assert name("decode", "softmax") == "vector"  # an operator beats a workload's phase
    assert name("decode", "LM head") == "head"  # workload and operator beat both
    assert name("prefill", "LM head") == "head"
    assert name(None, "FFN") == "main"  # no phase given: phase selectors match nothing
    assert pi.engine_for(point, "WL-02", "FFN", "single").name == "main"


@pytest.mark.parametrize(
    ("narrow", "broad", "operator"),
    [
        ("WL-01:decode", "WL-01", "FFN"),  # a workload's phase beats the workload
        ("WL-01:decode:FFN", "WL-01:FFN", "FFN"),  # with the phase beats without it
        ("WL-01:decode:FFN", "FFN", "FFN"),
        ("WL-01:decode:FFN", "WL-01:decode", "FFN"),
    ],
)
def test_the_phase_qualified_selector_is_the_more_specific(narrow, broad, operator):
    for engines in ((("a", (narrow,)), ("b", (broad,))), (("b", (broad,)), ("a", (narrow,)))):
        point = phase_point(*engines)
        assert pi.engine_for(point, "WL-01", operator, "decode").name == "a"
        assert pi.engine_for(point, "WL-01", operator, "prefill").name == (
            "main" if broad.startswith("WL-01:decode") else "b"
        )


def test_specificity_ranks_every_selector_form():
    """Five distinct ranks, most specific first.

    Workload, phase and operator; workload and operator; operator; workload and
    phase; workload. Each phase form sits just above its form without a phase.
    """
    ranks = [
        pi.selector_rank(pi.split_selector(s))
        for s in ("WL-01:decode:FFN", "WL-01:FFN", "FFN", "WL-01:decode", "WL-01")
    ]
    assert ranks == sorted(ranks, reverse=True) and len(set(ranks)) == 5


#: Selectors of every form plugin 0.6.0 knew: an operator, a workload, or both.
_OLD_SELECTORS = st.sampled_from(
    [
        *pi.TRANSFORMER_OPERATORS,
        "conv stack",
        "WL-01",
        "WL-02",
        "WL-03",
        *(f"WL-0{n}:{op}" for n in (1, 2) for op in pi.TRANSFORMER_OPERATORS),
        "WL-03:conv stack",
    ]
)


def _old_engine_for(point: pi.Point, workload: str, operator: str) -> pi.Engine:
    """The engine choice of plugin 0.6.0 (before phase selectors), kept as the reference."""

    def specificity(selector: str) -> int:
        head, sep, tail = selector.partition(":")
        if sep and head.strip().startswith("WL-"):
            wid, op = head.strip(), tail.strip()
        elif selector.strip().startswith("WL-"):
            wid, op = selector.strip(), None
        else:
            wid, op = None, selector.strip()
        if (wid is not None and wid != workload) or (op is not None and op != operator):
            return 0
        return 3 if wid and op else 2 if op else 1

    best, chosen = 0, pi.main_engine(point)
    for engine in point.engines:
        found = max((specificity(s) for s in engine.runs), default=0)
        if found > best:
            best, chosen = found, engine
    return chosen


@given(st.lists(st.lists(_OLD_SELECTORS, min_size=1, max_size=4), min_size=1, max_size=4))
def test_selectors_without_a_phase_choose_as_before(runs_per_engine):
    """Any input without phase selectors maps every operator to the same engine as 0.6.0."""
    seen: set[str] = set()
    engines = []
    for index, runs in enumerate(runs_per_engine):
        own = tuple(dict.fromkeys(s for s in runs if s not in seen))
        seen.update(own)
        if own:  # parsing refuses a selector on two engines
            engines.append((f"e{index}", own))
    point = phase_point(*engines)
    model = pi.parse_model(data(MODEL))
    for workload in model.workloads:
        names = [o.name for o in workload.ops] or list(pi.TRANSFORMER_OPERATORS)
        for phase in workload.phases:
            for operator in names:
                old = _old_engine_for(point, workload.id, operator)
                assert pi.engine_for(point, workload.id, operator, phase) == old


@given(
    st.lists(_OLD_SELECTORS, max_size=4),
    st.sampled_from(["WL-01", "WL-02", "WL-03"]),
)
def test_every_phase_of_a_workload_selects_like_the_workload(others, workload):
    """An engine running each phase of a workload runs what the bare workload runs."""
    model = pi.parse_model(data(MODEL))
    wl = model.workload(workload)
    others = tuple(dict.fromkeys(s for s in others if s != workload))
    whole = phase_point(("x", (workload,)), *((("y", others),) if others else ()))
    by_phase = phase_point(
        ("x", tuple(f"{workload}:{phase}" for phase in wl.phases)),
        *((("y", others),) if others else ()),
    )
    names = [o.name for o in wl.ops] or list(pi.TRANSFORMER_OPERATORS)
    for phase in wl.phases:
        for operator in names:
            assert (
                pi.engine_for(by_phase, workload, operator, phase).name
                == pi.engine_for(whole, workload, operator, phase).name
            )


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        (
            'runs = ["WL-02"]',
            'runs = ["WL-01:decode"]\n[[point.engine]]\nname = "gemv"\nmacs = 2\n'
            'runs = ["WL-01 : decode"]',
            "point[0].engine[2].runs 'WL-01 : decode' is also run by engine 'crypto'",
        ),
        (
            'runs = ["WL-02"]',
            'runs = ["WL-01:prefill:FFN"]\n[[point.engine]]\nname = "big"\nmacs = 2\n'
            'runs = ["WL-01:prefill:FFN"]',
            "point[0].engine[2].runs 'WL-01:prefill:FFN' is also run by engine 'crypto'",
        ),
    ],
)
def test_a_phase_selector_on_two_engines_is_refused(old, new, message):
    found = problems_of(pi.parse_arch, data(ENGINE_ARCH.replace(old, new, 1)))
    assert message in found, found


def test_different_phases_of_one_workload_may_go_to_different_engines():
    text = ENGINE_ARCH.replace(
        'runs = ["WL-02"]',
        'runs = ["WL-01:decode", "WL-01:decode:FFN"]\n[[point.engine]]\nname = "big"\n'
        'macs = 2\nruns = ["WL-01:prefill", "WL-01:FFN"]',
        1,
    )
    model = pi.parse_model(data(MODEL))
    assert pi.cross_check(model, pi.parse_arch(data(text))) == ()


def test_cross_check_finds_phase_selectors_that_match_nothing():
    model = pi.parse_model(data(MODEL))
    good = '"WL-01:prefill", "WL-01:decode:LM head", "WL-02:single", "WL-03:single:conv stack"'
    text = ENGINE_ARCH.replace('"WL-03:conv stack"', good)
    assert pi.cross_check(model, pi.parse_arch(data(text))) == ()
    bad = '"WL-01:single", "WL-03:prefill", "WL-01:decode:MFCC", "WL-09:decode"'
    text = ENGINE_ARCH.replace('"WL-03:conv stack"', bad)
    assert pi.cross_check(model, pi.parse_arch(data(text))) == tuple(
        f"point DP-01 engine vector: runs '{s}' matches no operator in perf/model.toml"
        for s in ("WL-01:single", "WL-03:prefill", "WL-01:decode:MFCC", "WL-09:decode")
    )


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('name = "crypto"', 'name = "main"', "point[0].engine[1].name 'main' is reserved"),
        ('name = "crypto"', 'name = "vector"', "point[0].engine[1].name 'vector' is used more"),
        ('name = "crypto"', 'name = "Crypto Engine"', "point[0].engine[1].name 'Crypto Engine'"),
        ("macs = 32", "macs = 0", "point[0].engine[0].macs must be an integer >= 1"),
        ("clock_mhz = 100", "clock_mhz = 0", "point[0].engine[0].clock_mhz must be a number > 0"),
        ("utilization = 0.5", "utilization = 2", "point[0].engine[0].utilization must be"),
        ('runs = ["WL-02"]', "runs = []", "point[0].engine[1].runs must be a non-empty array"),
        ('runs = ["WL-02"]', 'runs = ["", 3]', "point[0].engine[1].runs must be a non-empty array"),
        ('runs = ["WL-02"]', 'runs = ["norm"]', "point[0].engine[1].runs 'norm' is also run by"),
        ("rates = { INT8 = 4.0 }", "rates = 4", "point[0].engine[0].rates must be a table"),
        ("rates = { INT8 = 4.0 }", "rates = { INT8 = 0 }", "point[0].engine[0].rates.INT8 must"),
        ("rates = { INT4 = 4 }", "rates = { INT4 = true }", "point[0].rates.INT4 must be"),
        ('[[point.engine]]\nname = "crypto"', '[point.x]\nname = "crypto"', "point[0].x is not"),
        (
            'macs = 1\nruns = ["WL-02"]',
            'macs = 1\nruns = ["WL-02"]\nspeed = 3',
            "point[0].engine[1].speed",
        ),
    ],
)
def test_engine_problems_name_the_key(old, new, message):
    found = problems_of(pi.parse_arch, data(ENGINE_ARCH.replace(old, new, 1)))
    assert any(problem.startswith(message) for problem in found), found


def test_an_engine_may_have_no_area_of_its_own():
    """A mode of the main array, or a block costed in extra_area_mm2, states 0 per MAC (R2-2)."""
    text = ENGINE_ARCH.replace("area_per_mac_um2 = 900", "area_per_mac_um2 = 0", 1)
    vector = pi.parse_arch(data(text)).points[0].engines[0]
    assert vector.area_per_mac_um2 == 0.0 and vector.extra_area_mm2 == 0.05
    text = ENGINE_ARCH.replace("area_per_mac_um2 = 900", "area_per_mac_um2 = -1", 1)
    assert "point[0].engine[0].area_per_mac_um2 must be a number >= 0" in problems_of(
        pi.parse_arch, data(text)
    )


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        (
            "area_per_mac_um2 = 1500.0",
            "area_per_mac_um2 = 0",
            "tech.area_per_mac_um2 must be a number > 0",
        ),
        (
            'precision = "INT8"\n\n[sweep]',
            'precision = "INT8"\narea_per_mac_um2 = 0\n\n[sweep]',
            "point[0].area_per_mac_um2 must be a number > 0",
        ),
    ],
)
def test_the_point_and_tech_area_per_mac_stay_above_zero(old, new, message):
    """The main array always has MACs of its own: only engines may state 0."""
    text = ARCH.replace(old, new, 1)
    assert text != ARCH
    assert message in problems_of(pi.parse_arch, data(text))


def test_engines_must_be_tables():
    bad = data(ENGINE_ARCH)
    bad["point"][0]["engine"] = {"name": "x"}
    assert "point[0].engine must be a non-empty array of tables" in problems_of(pi.parse_arch, bad)
    bad["point"][0]["engine"] = [3]
    assert "point[0].engine[0] must be a table" in problems_of(pi.parse_arch, bad)


def test_engines_and_rates_are_not_sweep_axes():
    text = ENGINE_ARCH.replace('precision = ["INT8"]', 'precision = ["INT8"]\nrates = [1]')
    assert "sweep.rates is not a known key" in problems_of(pi.parse_arch, data(text))


def test_cross_check_finds_engine_selectors_that_match_nothing():
    model = pi.parse_model(data(MODEL))
    assert pi.cross_check(model, pi.parse_arch(data(ENGINE_ARCH))) == ()
    text = ENGINE_ARCH.replace('"WL-03:conv stack"', '"WL-03:pool", "softmx", "WL-09"')
    assert pi.cross_check(model, pi.parse_arch(data(text))) == (
        "point DP-01 engine vector: runs 'WL-03:pool' matches no operator in perf/model.toml",
        "point DP-01 engine vector: runs 'softmx' matches no operator in perf/model.toml",
        "point DP-01 engine vector: runs 'WL-09' matches no operator in perf/model.toml",
    )
    text = ENGINE_ARCH.replace('"WL-03:conv stack"', '"WL-01:FFN", "WL-03"')
    assert pi.cross_check(model, pi.parse_arch(data(text))) == ()


# --------------------------------------------------------------------------
# Supply plane: stated regulator efficiency
# --------------------------------------------------------------------------


def test_the_regulator_efficiency_is_stated_or_defaulted():
    arch = pi.parse_arch(data(ARCH))
    point = arch.points[0]
    assert arch.tech.regulator_stated is False
    assert pi.regulator_stated(point, arch.tech) is False
    stated = pi.parse_arch(
        data(ARCH.replace("utilization = 0.7", "utilization = 0.7\nregulator_efficiency = 1.0"))
    )
    assert stated.tech.regulator_stated is True
    assert pi.regulator_stated(stated.points[0], stated.tech) is True
    overridden = dataclasses.replace(point, regulator_efficiency=0.85)
    assert pi.regulator_stated(overridden, arch.tech) is True


# --------------------------------------------------------------------------
# kpis.toml: plane
# --------------------------------------------------------------------------

POWER_KPIS = (
    KPIS
    + """
[[kpi]]
id = "KPI-03"
name = "Decode power"
req = "REQ-PWR-001"
workload = "WL-01"
phase = "decode"
metric = "power_w"
target = "<= 1.5"
plane = "supply"
"""
)


def test_power_kpis_carry_a_plane():
    kpis = pi.parse_kpis(data(POWER_KPIS))
    assert [k.plane for k in kpis.kpis] == [None, None, "supply"]
    assert pi.plane_problems(kpis) == ()


def test_a_missing_plane_parses_but_is_a_lint_problem():
    kpis = pi.parse_kpis(data(POWER_KPIS.replace('plane = "supply"\n', "")))
    assert kpis.kpis[2].plane is None
    assert pi.plane_problems(kpis) == (
        "kpi[2].plane is required for metric power_w: core or supply",
    )
    assert pi.lint_text("perf/kpis.toml", POWER_KPIS.replace('plane = "supply"\n', "")) == (
        "kpi[2].plane is required for metric power_w: core or supply",
    )


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('plane = "supply"', 'plane = "board"', "kpi[2].plane must be one of: core, supply"),
        (
            'target = ">= 2"',
            'target = ">= 2"\nplane = "core"',
            "kpi[0].plane is only for power, energy and TOPS/W metrics",
        ),
    ],
)
def test_plane_problems_name_the_key(old, new, message):
    found = problems_of(pi.parse_kpis, data(POWER_KPIS.replace(old, new, 1)))
    assert any(problem.startswith(message) for problem in found), found


def test_plane_and_rate_metrics_are_listed():
    assert set(pi.PLANE_METRICS) == {
        "power_w",
        "avg_power_w",
        "energy_mj_per_token",
        "energy_mj_per_inference",
        "tops_per_w",
    }
    assert pi.RATE_METRICS == ("avg_power_w", "duty_cycle")
    assert pi.METRICS["avg_power_w"].unit == "W"
    assert pi.METRICS["duty_cycle"].unit == "fraction"


def test_rate_metrics_need_a_rate_on_their_phase():
    model = pi.parse_model(data(MODEL.replace("weight_bits = 4\n", "weight_bits = 4\nrate = 5\n")))
    arch = pi.parse_arch(data(ARCH))
    kpis = pi.parse_kpis(
        data(
            POWER_KPIS.replace('metric = "power_w"', 'metric = "avg_power_w"').replace(
                'target = "<= 1.5"', 'target = "<= 1.5"', 1
            )
        )
    )
    assert pi.cross_check(model, arch, kpis) == ()
    prefill = dataclasses.replace(kpis.kpis[2], phase="prefill")
    found = pi.cross_check(model, arch, dataclasses.replace(kpis, kpis=(prefill,)))
    assert found == (
        "kpi[0]: metric avg_power_w needs a required rate on WL-01 for its prefill phase: "
        "set rate in perf/model.toml (a decoder's rate is its decode tokens/s)",
    )
    on_encoder = dataclasses.replace(
        kpis.kpis[2], workload="WL-02", phase=None, metric="duty_cycle"
    )
    found = pi.cross_check(model, arch, dataclasses.replace(kpis, kpis=(on_encoder,)))
    assert found == (
        "kpi[0]: metric duty_cycle needs a required rate on WL-02 for its single phase: "
        "set rate in perf/model.toml (a decoder's rate is its decode tokens/s)",
    )


# --------------------------------------------------------------------------
# model.toml: production dimensions of explicit operators
# --------------------------------------------------------------------------


def test_ops_operators_may_state_production_dimensions():
    text = MODEL.replace("mb = 25.0", "mb = 25.0\ndims = { conv = 4608, gemm = 2048 }")
    ops = pi.parse_model(data(text)).workloads[2]
    assert ops.ops[0].dims == (("conv", 4608), ("gemm", 2048))
    assert pi.parse_model(data(MODEL)).workloads[2].ops[0].dims == ()
    assert pi.DIMENSION_CLASSES == ("softmax", "rope", "norm", "conv", "gemm")


@pytest.mark.parametrize(
    ("dims", "message"),
    [
        ("dims = 3", "workload[2].op[0].dims must be a table of class = dimension"),
        ("dims = { fft = 64 }", "workload[2].op[0].dims.fft is not one of: softmax, rope"),
        ("dims = { conv = 0 }", "workload[2].op[0].dims.conv must be an integer >= 1"),
        ("dims = { conv = 72.5 }", "workload[2].op[0].dims.conv must be an integer >= 1"),
        ("dims = { conv = true }", "workload[2].op[0].dims.conv must be an integer >= 1"),
    ],
)
def test_operator_dimension_problems(dims, message):
    found = problems_of(pi.parse_model, data(MODEL.replace("mb = 25.0", f"mb = 25.0\n{dims}")))
    assert any(problem.startswith(message) for problem in found), found


def test_transformer_workloads_take_no_stated_dimensions():
    text = MODEL.replace("weight_bits = 4\n", "weight_bits = 4\ndims = { gemm = 8 }\n")
    assert "workload[0].dims is not a known key" in problems_of(pi.parse_model, data(text))
