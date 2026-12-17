"""Tests for the performance-model input files (Phase 2 contract §5.2-5.4)."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import perfinputs as pi

MODEL = """
[[workload]]
id = "WL-01"
kind = "decoder"
source = "[S3]"
layers = 16
hidden = 2048
heads = 32
kv_heads = 8
ffn = 8192
vocab = 128256
seq_in = 512
seq_out = 128
weight_bits = 4

[[workload]]
id = "WL-02"
kind = "encoder"
source = "[S4]"
layers = 12
hidden = 768
heads = 12
ffn = 3072
gated_ffn = false
seq_in = 128

[[workload]]
id = "WL-03"
kind = "ops"
source = "[A2]"
[[workload.op]]
name = "conv stack"
gop = 3.9
mb = 25.0
"""

ARCH = """
[tech]
node = "sky130"
source = "[S4], [A3]"
area_per_mac_um2 = 1500.0
area_per_kb_sram_um2 = 8000.0
area_fixed_mm2 = 0.3
energy_per_op_pj = 1.2
energy_per_byte_dram_pj = 25.0
static_power_mw = 5.0
utilization = 0.7

[objective]
metric = "decode_tokens_per_s"
workload = "WL-01"
goal = "max"
[[objective.constraint]]
metric = "area_mm2"
op = "<="
value = 2.5

[[point]]
dataflow = "weight-stationary"
macs = 256
clock_mhz = 50
sram_kb = 64
dram_gbps = 0.05
precision = "INT8"

[sweep]
dataflow = ["weight-stationary"]
macs = [64, 128]
clock_mhz = [50]
sram_kb = [32, 64]
dram_gbps = [0.05]
precision = ["INT8"]
"""

KPIS = """
point = "DP-01"
[[kpi]]
id = "KPI-01"
name = "Decode throughput"
req = "REQ-PERF-001, REQ-PERF-002"
workload = "WL-01"
metric = "decode_tokens_per_s"
target = ">= 2"

[[kpi]]
id = "KPI-02"
name = "Die area"
req = "REQ-AREA-001"
metric = "area_mm2"
target = "≤ 2.5"
unit = "mm2"
"""


def data(text: str) -> dict:
    return tomllib.loads(text)


def problems_of(parse, value) -> tuple[str, ...]:
    with pytest.raises(pi.InputError) as caught:
        parse(value)
    return caught.value.problems


# --------------------------------------------------------------------------
# model.toml
# --------------------------------------------------------------------------


def test_parse_model_reads_every_kind_with_defaults():
    model = pi.parse_model(data(MODEL))
    decoder, encoder, ops = model.workloads
    assert (decoder.id, decoder.kind, decoder.kv_heads, decoder.head_dim) == (
        "WL-01",
        "decoder",
        8,
        64,
    )
    assert (decoder.gated_ffn, decoder.batch, decoder.weight_bits, decoder.kv_bits) == (
        True,
        1,
        4,
        8,
    )
    assert decoder.phases == ("prefill", "decode")
    assert (encoder.kv_heads, encoder.head_dim, encoder.vocab, encoder.gated_ffn) == (
        12,
        64,
        0,
        False,
    )
    assert encoder.phases == ("single",)
    assert ops.phases == ("single",)
    assert ops.ops == (pi.OpSpec("conv stack", 3.9, 25.0),)
    assert model.workload("WL-03") is ops
    assert model.workload("WL-99") is None


def test_group_scale_formats_have_fractional_bits():
    text = MODEL.replace("weight_bits = 4\n", "weight_bits = 4.5\nkv_bits = 4.25\n")
    decoder = pi.parse_model(data(text)).workload("WL-01")
    assert (decoder.weight_bits, decoder.kv_bits) == (4.5, 4.25)


def test_ops_workloads_may_name_their_phase():
    text = MODEL.replace('kind = "ops"', 'kind = "ops"\nphase = "decode"')
    assert pi.parse_model(data(text)).workload("WL-03").phases == ("decode",)


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("layers", 0, "workload[0].layers must be an integer >= 1"),
        ("layers", 1.5, "workload[0].layers must be an integer >= 1"),
        ("layers", True, "workload[0].layers must be an integer >= 1"),
        ("gated_ffn", 1, "workload[0].gated_ffn must be true or false"),
        ("weight_bits", 33, "workload[0].weight_bits must be a number > 0 and <= 32"),
        ("kv_bits", 0, "workload[0].kv_bits must be a number > 0 and <= 32"),
        ("act_bits", 4.5, "workload[0].act_bits must be an integer >= 1 and <= 32"),
        ("vocab", -1, "workload[0].vocab must be an integer >= 0"),
        ("colour", 1, "workload[0].colour is not a known key"),
        ("kv_heads", 5, "workload[0].heads must be a multiple of kv_heads"),
        ("source", "", "workload[0].source must be a non-empty string"),
    ],
)
def test_decoder_field_problems_name_the_key(key, value, message):
    raw = data(MODEL)
    raw["workload"][0][key] = value
    assert message in problems_of(pi.parse_model, raw)


def test_missing_and_wrong_top_level_keys():
    assert problems_of(pi.parse_model, {}) == ("workload must be a non-empty array of tables",)
    assert problems_of(pi.parse_model, {"workload": []}) == (
        "workload must be a non-empty array of tables",
    )
    found = problems_of(pi.parse_model, {"workload": [{"id": "WL-01"}], "extra": 1})
    assert "extra is not a known key" in found
    assert "workload[0].kind is required" in found
    assert "workload[0].source is required" in found


def test_workload_ids_must_be_wl_ids_and_unique():
    text = MODEL.replace('id = "WL-02"', 'id = "WL-01"').replace('id = "WL-03"', 'id = "W3"')
    found = problems_of(pi.parse_model, data(text))
    assert "workload[1].id 'WL-01' is used more than once" in found
    assert "workload[2].id 'W3' must be a WL- ID such as WL-01" in found


def test_decoder_needs_seq_out_and_encoder_refuses_it():
    lines = [line for line in MODEL.splitlines() if not line.startswith("seq_out")]
    text = "\n".join(lines).replace("gated_ffn = false", "gated_ffn = false\nseq_out = 4")
    found = problems_of(pi.parse_model, data(text))
    assert "workload[0].seq_out is required" in found
    assert "workload[1].seq_out is only for decoder workloads" in found


def test_head_dim_is_needed_when_hidden_is_not_a_multiple_of_heads():
    text = MODEL.replace("hidden = 768", "hidden = 770")
    found = problems_of(pi.parse_model, data(text))
    assert "workload[1].head_dim is required when hidden is not a multiple of heads" in found
    fixed = text.replace("hidden = 770", "hidden = 770\nhead_dim = 64")
    assert pi.parse_model(data(fixed)).workload("WL-02").head_dim == 64


@pytest.mark.parametrize(
    ("ops", "message"),
    [
        ("", "workload[2].op must be a non-empty array of tables"),
        (
            '[[workload.op]]\nname = ""\ngop = 1\nmb = 1',
            "workload[2].op[0].name must be a non-empty string",
        ),
        (
            '[[workload.op]]\nname = "a"\ngop = -1\nmb = 1',
            "workload[2].op[0].gop must be a number >= 0",
        ),
        (
            '[[workload.op]]\nname = "a"\ngop = 0\nmb = 1',
            "workload[2].op needs at least one operator with gop > 0",
        ),
        (
            '[[workload.op]]\nname = "a"\ngop = 1\nmb = 1\n'
            '[[workload.op]]\nname = "a"\ngop = 1\nmb = 1',
            "workload[2].op[1].name 'a' is used more than once",
        ),
        (
            '[[workload.op]]\nname = "total"\ngop = 1\nmb = 1',
            "workload[2].op[0].name 'total' is reserved",
        ),
        (
            '[[workload.op]]\nname = "a"\ngop = 1\nmb = 1\nwatts = 2',
            "workload[2].op[0].watts is not a known key",
        ),
    ],
)
def test_ops_workload_problems(ops, message):
    head = MODEL.split("[[workload.op]]")[0]
    assert message in problems_of(pi.parse_model, data(head + ops))


def test_ops_workloads_refuse_transformer_keys():
    text = MODEL.replace('kind = "ops"', 'kind = "ops"\nlayers = 2')
    assert "workload[2].layers is not a known key" in problems_of(pi.parse_model, data(text))


def test_a_workload_entry_must_be_a_table():
    found = problems_of(pi.parse_model, {"workload": ["x"]})
    assert found == ("workload[0] must be a table",)


def test_unknown_kind_is_reported():
    found = problems_of(pi.parse_model, data(MODEL.replace('kind = "encoder"', 'kind = "rnn"')))
    assert "workload[1].kind must be one of: decoder, encoder, ops" in found


# --------------------------------------------------------------------------
# arch.toml
# --------------------------------------------------------------------------


def test_parse_arch_numbers_explicit_points_then_the_grid():
    arch = pi.parse_arch(data(ARCH))
    assert [p.id for p in arch.points] == ["DP-01", "DP-02", "DP-03", "DP-04", "DP-05"]
    assert [(p.macs, p.sram_kb) for p in arch.points] == [
        (256, 64),
        (64, 32),
        (64, 64),
        (128, 32),
        (128, 64),
    ]
    assert arch.points[0].ops_per_mac == 2
    assert arch.tech.utilization == 0.7
    assert arch.objective.goal == "max"
    assert arch.objective.constraints == (pi.Constraint("area_mm2", "<=", 2.5, None, None),)


def test_dataflows_follow_the_design_point_table():
    """A dataflow the Design-point table accepts (``configurable`` too) parses here."""
    from npu_harness import layout

    assert pi.DATAFLOWS == layout.DATAFLOWS
    text = ARCH.replace(
        'dataflow = "weight-stationary"\nmacs = 256', 'dataflow = "configurable"\nmacs = 256'
    )
    assert pi.parse_arch(data(text)).points[0].dataflow == "configurable"


def test_given_point_ids_are_kept():
    text = ARCH.replace(
        'dataflow = "weight-stationary"\nmacs = 256',
        'id = "DP-07"\ndataflow = "vector"\nmacs = 256',
    )
    arch = pi.parse_arch(data(text))
    assert arch.points[0].id == "DP-07" and arch.points[0].dataflow == "vector"
    assert arch.points[1].id == "DP-02"


OVERRIDES = """utilization = 0.45
area_per_mac_um2 = 900.0
area_per_kb_sram_um2 = 6000.0
area_fixed_mm2 = 0.1
extra_area_mm2 = 0.25
energy_per_op_pj = 0.8
energy_per_byte_dram_pj = 20.0
static_power_mw = 2.0
regulator_efficiency = 0.85
weight_bits = 4.5
kv_bits = 6
"""


def test_points_may_override_the_technology_and_the_bits():
    text = ARCH.replace(
        'precision = "INT8"\n\n[sweep]', f'precision = "INT8"\n{OVERRIDES}\n[sweep]'
    )
    arch = pi.parse_arch(data(text))
    first, second = arch.points[:2]
    assert (first.utilization, first.extra_area_mm2, first.weight_bits, first.kv_bits) == (
        0.45,
        0.25,
        4.5,
        6.0,
    )
    assert (second.utilization, second.extra_area_mm2, second.weight_bits) == (None, 0.0, None)
    tech = pi.point_tech(first, arch.tech)
    assert (tech.utilization, tech.area_per_mac_um2, tech.area_fixed_mm2) == (0.45, 900.0, 0.1)
    assert (tech.energy_per_op_pj, tech.energy_per_byte_dram_pj, tech.static_power_mw) == (
        0.8,
        20.0,
        2.0,
    )
    assert tech.node == arch.tech.node and tech.area_per_kb_sram_um2 == 6000.0
    assert (tech.regulator_efficiency, arch.tech.regulator_efficiency) == (0.85, 1.0)
    assert second.regulator_efficiency is None
    assert pi.point_tech(second, arch.tech) == arch.tech


def test_sweep_grids_may_vary_the_overrides():
    grid = ARCH.replace('precision = ["INT8"]', 'precision = ["INT8"]\nutilization = [0.5, 0.6]')
    points = pi.parse_arch(data(grid)).points
    assert len(points) == 9
    assert [p.utilization for p in points[1:4]] == [0.5, 0.6, 0.5]
    assert [(p.macs, p.sram_kb) for p in points[1:5:2]] == [(64, 32), (64, 64)]
    plain = pi.parse_arch(data(ARCH)).points
    assert [(p.macs, p.sram_kb, p.utilization) for p in plain[1:]] == [
        (64, 32, None),
        (64, 64, None),
        (128, 32, None),
        (128, 64, None),
    ]


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("utilization = 1.2", "point[0].utilization must be a number > 0 and <= 1"),
        ("area_per_mac_um2 = 0", "point[0].area_per_mac_um2 must be a number > 0"),
        ("extra_area_mm2 = -1", "point[0].extra_area_mm2 must be a number >= 0"),
        ("weight_bits = 0", "point[0].weight_bits must be a number > 0 and <= 32"),
        ("kv_bits = 40", "point[0].kv_bits must be a number > 0 and <= 32"),
        ("static_power_mw = -2", "point[0].static_power_mw must be a number >= 0"),
        (
            "regulator_efficiency = 0",
            "point[0].regulator_efficiency must be a number > 0 and <= 1",
        ),
        (
            "regulator_efficiency = 1.1",
            "point[0].regulator_efficiency must be a number > 0 and <= 1",
        ),
    ],
)
def test_point_overrides_are_checked(line, message):
    text = ARCH.replace('precision = "INT8"\n\n[sweep]', f'precision = "INT8"\n{line}\n\n[sweep]')
    assert message in problems_of(pi.parse_arch, data(text))
    grid = ARCH.replace(
        'precision = ["INT8"]', f'precision = ["INT8"]\n{line.replace("= ", "= [")}]'
    )
    assert any(
        p.startswith(f"sweep.{line.split()[0]}[0] must be")
        for p in problems_of(pi.parse_arch, data(grid))
    )


def test_tech_defaults_and_required_fields():
    text = ARCH.replace("area_fixed_mm2 = 0.3\n", "").replace("static_power_mw = 5.0\n", "")
    tech = pi.parse_arch(data(text)).tech
    assert (tech.area_fixed_mm2, tech.static_power_mw) == (0.0, 0.0)
    found = problems_of(pi.parse_arch, data(ARCH.replace("utilization = 0.7", "utilization = 1.5")))
    assert "tech.utilization must be a number > 0 and <= 1" in found
    found = problems_of(
        pi.parse_arch, data(ARCH.replace("energy_per_op_pj = 1.2", "energy_per_op_pj = 0"))
    )
    assert "tech.energy_per_op_pj must be a number > 0" in found
    assert tech.regulator_efficiency == 1.0
    supplied = pi.parse_arch(data(ARCH.replace("[tech]\n", "[tech]\nregulator_efficiency = 0.8\n")))
    assert supplied.tech.regulator_efficiency == 0.8
    found = problems_of(
        pi.parse_arch, data(ARCH.replace("[tech]\n", "[tech]\nregulator_efficiency = 0\n"))
    )
    assert "tech.regulator_efficiency must be a number > 0 and <= 1" in found


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("[tech]", "[technology]", "tech must be a table"),
        ("[objective]", "[goal]", "goal is not a known key"),
        ('metric = "decode_tokens_per_s"', 'metric = "speed"', "objective.metric must be one of"),
        ('goal = "max"', 'goal = "best"', "objective.goal must be one of: max, min"),
        ('op = "<="', 'op = "=="', "objective.constraint[0].op must be one of: <=, >=, <, >"),
        ("macs = 256", "macs = 0", "point[0].macs must be an integer >= 1"),
        (
            'precision = "INT8"\n\n[sweep]',
            'precision = ""\n\n[sweep]',
            "point[0].precision must be a non-empty string",
        ),
        (
            "dram_gbps = 0.05\nprecision",
            "dram_gbps = 0\nprecision",
            "point[0].dram_gbps must be a number > 0",
        ),
        (
            'dataflow = "weight-stationary"\nmacs = 256',
            'dataflow = "diagonal"\nmacs = 256',
            "point[0].dataflow must be one of",
        ),
        ("macs = [64, 128]", "macs = []", "sweep.macs must be a non-empty array"),
        ("macs = [64, 128]", "macs = [64, 0]", "sweep.macs[1] must be an integer >= 1"),
        ("macs = [64, 128]", "macs = 64", "sweep.macs must be a non-empty array"),
        (
            'precision = ["INT8"]',
            'precision = ["INT8"]\nlanes = [1]',
            "sweep.lanes is not a known key",
        ),
        ("[sweep]", "colour = 1\n[sweep]", "point[0].colour is not a known key"),
    ],
)
def test_arch_problems_name_the_key(old, new, message):
    text = ARCH.replace(old, new, 1)
    found = problems_of(pi.parse_arch, data(text))
    assert any(problem.startswith(message) for problem in found), found


def test_sweep_needs_every_dimension_but_ops_per_mac():
    text = ARCH.replace("sram_kb = [32, 64]\n", "")
    assert "sweep.sram_kb is required" in problems_of(pi.parse_arch, data(text))
    grid = ARCH.replace('precision = ["INT8"]', 'precision = ["INT8"]\nops_per_mac = [2, 4]')
    assert len(pi.parse_arch(data(grid)).points) == 9


def test_arch_needs_a_point_and_unique_ids():
    no_points = ARCH.split("[[point]]")[0]
    assert "arch needs at least one [[point]] or a [sweep] grid" in problems_of(
        pi.parse_arch, data(no_points)
    )
    text = ARCH.replace(
        'dataflow = "weight-stationary"\nmacs = 256',
        'id = "DP-02"\ndataflow = "vector"\nmacs = 256',
    )
    assert "point id 'DP-02' is used more than once" in problems_of(pi.parse_arch, data(text))
    text = ARCH.replace(
        'dataflow = "weight-stationary"\nmacs = 256', 'id = "P1"\ndataflow = "vector"\nmacs = 256'
    )
    assert "point[0].id 'P1' must be a DP- ID such as DP-01" in problems_of(
        pi.parse_arch, data(text)
    )


def test_phase_metrics_need_a_workload_in_the_objective_and_constraints():
    text = ARCH.replace('workload = "WL-01"\n', "")
    assert "objective.workload is required for metric decode_tokens_per_s" in problems_of(
        pi.parse_arch, data(text)
    )
    text = ARCH.replace('metric = "area_mm2"', 'metric = "power_w"\nphase = "warp"')
    assert "objective.constraint[0].phase must be one of: prefill, decode, single" in problems_of(
        pi.parse_arch, data(text)
    )


def test_point_metrics_refuse_a_workload():
    text = ARCH.replace('metric = "area_mm2"', 'metric = "area_mm2"\nworkload = "WL-01"')
    assert "objective.constraint[0].workload is not used by point metric area_mm2" in problems_of(
        pi.parse_arch, data(text)
    )


def test_arch_top_level_unknown_key():
    assert "budget is not a known key" in problems_of(pi.parse_arch, {**data(ARCH), "budget": 1})


def test_point_entries_and_constraints_must_be_tables():
    found = problems_of(pi.parse_arch, {**data(ARCH), "point": ["x"]})
    assert "point[0] must be a table" in found
    bad = data(ARCH)
    bad["objective"]["constraint"] = "x"
    assert "objective.constraint must be an array of tables" in problems_of(pi.parse_arch, bad)
    bad["objective"]["constraint"] = ["x"]
    assert "objective.constraint[0] must be a table" in problems_of(pi.parse_arch, bad)
    bad = data(ARCH)
    bad["sweep"] = 3
    assert "sweep must be a table" in problems_of(pi.parse_arch, bad)
    bad = data(ARCH)
    bad["point"] = {"macs": 1}
    assert "point must be a non-empty array of tables" in problems_of(pi.parse_arch, bad)
    bad = data(ARCH)
    del bad["objective"]
    assert "objective must be a table" in problems_of(pi.parse_arch, bad)
    bad = data(ARCH)
    bad["objective"]["constraint"][0]["value"] = "x"
    assert "objective.constraint[0].value must be a number" in problems_of(pi.parse_arch, bad)


# --------------------------------------------------------------------------
# kpis.toml and targets
# --------------------------------------------------------------------------


def test_parse_kpis():
    kpis = pi.parse_kpis(data(KPIS))
    assert kpis.point == "DP-01"
    first, second = kpis.kpis
    assert first.req == ("REQ-PERF-001", "REQ-PERF-002")
    assert first.target == pi.Target(">=", 2.0)
    assert (first.unit, second.unit) == ("tokens/s", "mm2")
    assert second.target == pi.Target("<=", 2.5)
    assert (second.workload, second.phase) == (None, None)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('point = "DP-01"', 'point = "X"', "point 'X' must be a DP- ID such as DP-01"),
        ('id = "KPI-01"', 'id = "K1"', "kpi[0].id 'K1' must be a KPI- ID such as KPI-01"),
        ('id = "KPI-02"', 'id = "KPI-01"', "kpi[1].id 'KPI-01' is used more than once"),
        ('req = "REQ-AREA-001"', 'req = "MR-001"', "kpi[1].req must list REQ- IDs"),
        (
            'target = ">= 2"',
            'target = "about 2"',
            "kpi[0].target must be '>= <number>' or '<= <number>'",
        ),
        (
            'target = ">= 2"',
            'target = ">= 0"',
            "kpi[0].target must be '>= <number>' or '<= <number>' with a number > 0",
        ),
        ('metric = "decode_tokens_per_s"', 'metric = "joy"', "kpi[0].metric must be one of"),
        (
            'workload = "WL-01"\n',
            'workload = "WL1"\n',
            "kpi[0].workload 'WL1' must be a WL- ID such as WL-01",
        ),
        ('workload = "WL-01"\n', "", "kpi[0].workload is required for metric decode_tokens_per_s"),
        (
            'metric = "area_mm2"',
            'metric = "area_mm2"\nphase = "decode"',
            "kpi[1].phase is not used by point metric area_mm2",
        ),
        ('unit = "mm2"', 'unit = ""', "kpi[1].unit must be a non-empty string"),
    ],
)
def test_kpi_problems_name_the_key(old, new, message):
    found = problems_of(pi.parse_kpis, data(KPIS.replace(old, new, 1)))
    assert any(problem.startswith(message) for problem in found), found


def test_kpis_need_entries():
    assert problems_of(pi.parse_kpis, {}) == ("kpi must be a non-empty array of tables",)
    assert pi.parse_kpis(data(KPIS.replace('point = "DP-01"\n', ""))).point is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (">= 20", pi.Target(">=", 20.0)),
        ("≥20", pi.Target(">=", 20.0)),
        ("<= 1.5", pi.Target("<=", 1.5)),
        ("≤ 1,000", pi.Target("<=", 1000.0)),
        ("> 3", None),
        ("<= -1", None),
        ("<= nan", None),
        (">=", None),
        (">= abc", None),
        ("= 16", pi.Target("=", 16.0)),
        ("== 0", pi.Target("=", 0.0)),
        ("=0.0016", pi.Target("=", 0.0016)),
        ("= -1", None),
        ("=", None),
        ("=< 3", None),
    ],
)
def test_parse_target(text, expected):
    assert pi.parse_target(text) == expected


@pytest.mark.parametrize(
    ("target", "text"),
    [
        (pi.Target("<=", 0.086573), "<= 0.086573"),
        (pi.Target(">=", 10.24), ">= 10.24"),
        (pi.Target("=", 0.0016), "= 0.0016"),
        (pi.Target(">=", 1000.0), ">= 1000"),
        (pi.Target("=", 0.1 + 0.2), "= 0.3"),
    ],
)
def test_targets_render_as_written(target, text):
    assert str(target) == text


@pytest.mark.parametrize(
    ("op", "value", "model", "margin"),
    [
        (">=", 20.0, 25.0, 25.0),
        ("<=", 2.0, 1.5, 25.0),
        ("=", 16.0, 16.0, 0.0),
        ("=", 16.0, 16.07, 0.0),
        ("=", 16.0, 17.0, -6.25),
        ("=", 0.0, 1e-10, 0.0),
        ("=", 0.0, 0.1, -100.0),
    ],
)
def test_margin_pct(op, value, model, margin):
    assert pi.margin_pct(op, value, model) == pytest.approx(margin)


def test_exact_kpis_parse():
    text = KPIS.replace('target = ">= 2"', 'target = "= 16"')
    assert pi.parse_kpis(data(text)).kpis[0].target == pi.Target("=", 16.0)
    found = problems_of(pi.parse_kpis, data(KPIS.replace('target = ">= 2"', 'target = "= -2"')))
    assert any("or '= <number>' with a number >= 0" in p for p in found), found


@given(value=st.floats(min_value=1e-6, max_value=1e9), op=st.sampled_from([">=", "<="]))
def test_target_text_round_trips_to_four_significant_digits(value, op):
    parsed = pi.parse_target(str(pi.Target(op, value)))
    assert parsed is not None and parsed.op == op
    assert parsed.value == pytest.approx(value, rel=1e-3)


# --------------------------------------------------------------------------
# Phases and cross-file checks
# --------------------------------------------------------------------------


def test_resolve_phase():
    model = pi.parse_model(data(MODEL))
    decoder, encoder = model.workload("WL-01"), model.workload("WL-02")
    assert pi.resolve_phase("decode_tokens_per_s", decoder, None) == ("decode", None)
    assert pi.resolve_phase("power_w", encoder, None) == ("single", None)
    assert pi.resolve_phase("power_w", decoder, "prefill") == ("prefill", None)
    assert pi.resolve_phase("power_w", decoder, None) == (
        None,
        "phase is required: WL-01 has phases prefill, decode",
    )
    assert pi.resolve_phase("decode_tokens_per_s", encoder, None) == (
        None,
        "metric decode_tokens_per_s does not apply to WL-02 (phases: single)",
    )
    assert pi.resolve_phase("power_w", decoder, "single") == (
        None,
        "phase single is not a phase of WL-01 (phases: prefill, decode)",
    )
    assert pi.resolve_phase("ttft_ms", decoder, "decode") == (
        None,
        "metric ttft_ms does not apply to phase decode of WL-01",
    )


def test_cross_check_finds_unknown_workloads_points_and_phases():
    model = pi.parse_model(data(MODEL))
    arch = pi.parse_arch(data(ARCH))
    kpis = pi.parse_kpis(data(KPIS))
    assert pi.cross_check(model, arch, kpis) == ()
    bad_arch = pi.parse_arch(data(ARCH.replace('workload = "WL-01"', 'workload = "WL-09"')))
    assert pi.cross_check(model, bad_arch) == (
        "objective.workload WL-09 is not in perf/model.toml",
    )
    bad_kpis = pi.parse_kpis(
        data(
            KPIS.replace('point = "DP-01"', 'point = "DP-09"').replace(
                'metric = "decode', 'phase = "prefill"\nmetric = "decode'
            )
        )
    )
    found = pi.cross_check(model, arch, bad_kpis)
    assert "kpis point DP-09 is not a design point of perf/arch.toml" in found
    assert "kpi[0]: metric decode_tokens_per_s does not apply to phase prefill of WL-01" in found
    assert pi.cross_check(model, arch, bad_kpis, point="DP-02") == (
        "kpi[0]: metric decode_tokens_per_s does not apply to phase prefill of WL-01",
    )
    no_point = pi.parse_kpis(data(KPIS.replace('point = "DP-01"\n', "")))
    assert pi.cross_check(model, arch, no_point) == (
        "kpis need a point: set point in perf/kpis.toml or pass --point",
    )
    missing = pi.parse_kpis(data(KPIS.replace('workload = "WL-01"', 'workload = "WL-08"')))
    assert "kpi[0].workload WL-08 is not in perf/model.toml" in pi.cross_check(model, arch, missing)


def test_cross_check_constraints_default_to_the_objective_workload():
    model = pi.parse_model(data(MODEL))
    text = ARCH.replace('metric = "area_mm2"', 'metric = "power_w"')
    found = pi.cross_check(model, pi.parse_arch(data(text)))
    assert found == (
        "objective.constraint[0]: phase is required: WL-01 has phases prefill, decode",
    )
    text = ARCH.replace('metric = "area_mm2"', 'metric = "power_w"\nworkload = "WL-07"')
    found = pi.cross_check(model, pi.parse_arch(data(text)))
    assert found == ("objective.constraint[0].workload WL-07 is not in perf/model.toml",)


def test_metric_table_lists_units_and_scopes():
    assert pi.METRICS["decode_tokens_per_s"].unit == "tokens/s"
    assert pi.METRICS["area_mm2"].phases == ()
    assert set(pi.POINT_METRICS) == {"peak_tops", "area_mm2", "sram_kb", "macs", "clock_mhz"}


# --------------------------------------------------------------------------
# Reading files
# --------------------------------------------------------------------------


def test_read_toml(tmp_path: Path):
    path = tmp_path / "model.toml"
    path.write_text(MODEL, encoding="utf-8")
    assert pi.read_toml(path)["workload"][0]["id"] == "WL-01"
    assert problems_of(pi.read_toml, tmp_path / "gone.toml") == (
        f"{tmp_path / 'gone.toml'} is missing",
    )
    path.write_text("x = [", encoding="utf-8")
    (problem,) = problems_of(pi.read_toml, path)
    assert problem.startswith(f"{path} is not valid TOML:")
    path.write_bytes(b"\xff")
    (problem,) = problems_of(pi.read_toml, path)
    assert problem.startswith(f"{path} is unreadable:")


@given(st.floats(min_value=-1e12, max_value=1e12, allow_nan=False))
def test_format_number_keeps_four_significant_digits(value):
    text = pi.format_number(value)
    assert "e" not in text
    assert float(text) == pytest.approx(value, rel=1e-3, abs=1e-12)


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (0, "0"),
        (1234.5, "1234"),
        (0.012344, "0.01234"),
        (123456, "123500"),
        (2.0, "2"),
        (-9.99961, "-10"),
    ],
)
def test_format_number_examples(value, text):
    assert pi.format_number(value) == text


@pytest.mark.parametrize(
    ("rel", "text"),
    [("perf/model.toml", MODEL), ("perf/arch.toml", ARCH), ("perf/kpis.toml", KPIS)],
)
def test_lint_text_accepts_valid_files(rel, text):
    assert pi.lint_text(rel, text) == ()


def test_lint_text_reports_schema_and_syntax_problems():
    assert pi.lint_text("perf/model.toml", MODEL.replace("layers = 16", "layers = 0")) == (
        "workload[0].layers must be an integer >= 1",
    )
    assert pi.lint_text("perf/arch.toml", ARCH.replace("[tech]", "[technology]")) == (
        "technology is not a known key",
        "tech must be a table",
    )
    assert pi.lint_text("perf/kpis.toml", "") == ("kpi must be a non-empty array of tables",)
    (problem,) = pi.lint_text("perf/kpis.toml", "x = [")
    assert problem.startswith("not valid TOML:")


def test_lint_text_ignores_other_files():
    assert pi.lint_text("perf/notes.toml", "x = [") == ()
    assert pi.lint_text("perf/notes.toml", "x = 1") == ()
    assert pi.lint_text("config/gates.toml", "") == ()
    assert pi.lint_text("config/model.toml", MODEL.replace("layers = 16", "layers = 0")) == ()
    assert pi.lint_text("perf/runs/model.toml", MODEL.replace("layers = 16", "layers = 0")) == ()


@pytest.mark.parametrize(
    ("rel", "text", "problem"),
    [
        (
            "perf/model-pilot.toml",
            MODEL.replace("layers = 16", "layers = 0"),
            "workload[0].layers must be an integer >= 1",
        ),
        (
            "perf/arch-pilot.toml",
            ARCH.replace("utilization = 0.7", "utilization = 2"),
            "tech.utilization must be a number > 0 and <= 1",
        ),
        (
            "perf/pilot/kpis.toml",
            KPIS.replace('id = "KPI-01"', 'id = "K1"'),
            "kpi[0].id 'K1' must be a KPI- ID such as KPI-01",
        ),
        (
            "perf/sensitivity/arch-low.toml",
            "[sweep]\nmacs = [0]\n",
            "sweep.macs[0] must be an integer >= 1",
        ),
    ],
)
def test_lint_text_classifies_other_perf_files_by_content(rel, text, problem):
    assert problem in pi.lint_text(rel, text)


@pytest.mark.parametrize(
    ("rel", "text"),
    [("perf/model-pilot.toml", MODEL), ("perf/pilot/arch.toml", ARCH), ("perf/kpis-b.toml", KPIS)],
)
def test_lint_text_accepts_valid_files_under_any_name(rel, text):
    assert pi.lint_text(rel, text) == ()


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        (MODEL, "model"),
        (ARCH, "arch"),
        (KPIS, "kpis"),
        ("[objective]\n", "arch"),
        ("x = 1\n", None),
    ],
)
def test_input_kind(text, kind):
    assert pi.input_kind(data(text)) == kind


def test_input_error_text_joins_problems():
    error = pi.InputError(["a", "b"])
    assert str(error) == "a; b" and error.problems == ("a", "b")
