"""The result shape of each builtin run kind is pinned to the engine version (backlog item 11).

Engine version 1 added result fields without a version bump, so a gate could
not tell an old run's shape from a new one's. Here a run of every kind is
computed from fixtures that exercise every optional field, its key paths are
collected (``points[].engines[].runs``, ``roofline[].metrics.avg_power_w``)
and compared with the set pinned for :data:`npu_harness.perfmodel.ENGINE_VERSION`.
A change of shape fails this test until the version is bumped and the new
shape pinned under it; old records keep their version and still parse.
"""

from __future__ import annotations

import tomllib
from collections.abc import Mapping
from typing import Any

from npu_harness import goldenrun as gr
from npu_harness import perfinputs as pi
from npu_harness import perfmodel as pm
from tests.unit.test_goldenrun import make_model
from tests.unit.test_goldenrun_coverage import (
    CONV,
    GEMM,
    LONG_SOFTMAX,
    MODEL_TOML,
    SOFTMAX,
    SUMS,
    add_vectors,
    unittest_ok,
)
from tests.unit.test_perfmodel_engines import ENGINE_ARCH

#: Objects whose keys are data (precision names), not schema.
DATA_MAPS = frozenset({"rates"})

MODEL = """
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
precision = "INT4"
rate = 10

[[workload]]
id = "WL-02"
kind = "ops"
source = "[A2]"
rate = 30
[[workload.op]]
name = "conv"
gop = 0.002
mb = 0.001
precision = "INT8"
"""

KPIS = """
point = "DP-01"
[[kpi]]
id = "KPI-01"
name = "Decode average power"
req = "REQ-PWR-001"
workload = "WL-01"
phase = "decode"
metric = "avg_power_w"
target = "<= 1"
plane = "core"

[[kpi]]
id = "KPI-02"
name = "Area"
req = "REQ-AREA-001"
metric = "area_mm2"
target = "<= 1"
"""

_WORKLOAD_ROW = {"workload", "phase", "operator", "gop", "mb", "intensity"}
_ENGINE = {
    "name",
    "macs",
    "clock_mhz",
    "ops_per_mac",
    "precision",
    "rates",
    "rates.*",
    "utilization",
    "peak_tops",
    "area_mm2",
    "runs",
}
_POINT = {
    "id",
    "dataflow",
    "macs",
    "clock_mhz",
    "sram_kb",
    "dram_gbps",
    "precision",
    "ops_per_mac",
    "utilization",
    "regulator_efficiency",
    "peak_tops",
    "area_mm2",
    "power_w",
    "feasible",
    "objective",
    "engines",
    *(f"engines[].{key}" for key in _ENGINE),
}
_METRICS = {
    "latency_ms",
    "power_w",
    "tops_per_w",
    "utilization",
    "ttft_ms",
    "prefill_tokens_per_s",
    "tpot_ms",
    "decode_tokens_per_s",
    "energy_mj_per_token",
    "inferences_per_s",
    "energy_mj_per_inference",
    "avg_power_w",
    "duty_cycle",
}
_OPERATOR = {
    "operator",
    "engine",
    "precision",
    "gop",
    "mb",
    "peak_gops",
    "utilization",
    "time_ms",
    "bound",
}
_ROOFLINE = {
    "point",
    "workload",
    "phase",
    "peak_gops",
    "dram_gbps",
    "intensity",
    "attainable_gops",
    "bound",
    "metrics",
    *(f"metrics.{key}" for key in _METRICS),
    "effective_gops",
    "operators",
    *(f"operators[].{key}" for key in _OPERATOR),
}
_KPI_ROW = {
    "id",
    "kpi",
    "req",
    "workload",
    "phase",
    "target",
    "model",
    "unit",
    "margin_pct",
    "verdict",
    "plane",
    "reason",
}
_FUNCTION = {
    "op",
    "function",
    "vectors",
    "max_error",
    "bound",
    "metric",
    "file",
    "max_dim",
    "sum_error",
    "sum_tolerance",
}


def _nested(prefix: str, keys: set[str]) -> frozenset[str]:
    return frozenset({prefix, *(f"{prefix}.{key}" for key in keys)})


def _listed(prefix: str, keys: set[str]) -> frozenset[str]:
    return frozenset({prefix, *(f"{prefix}[].{key}" for key in keys)})


_V2 = {
    "workload": _listed("rows", _WORKLOAD_ROW)
    | _listed("totals", {"workload", "phase", "gop", "mb", "intensity", "tokens"}),
    "sweep": frozenset({"utilization", "best"})
    | _listed("points", _POINT)
    | _listed("roofline", _ROOFLINE)
    | _nested(
        "objective",
        {
            "metric",
            "workload",
            "phase",
            "goal",
            "constraints",
            *(f"constraints[].{key}" for key in ("metric", "op", "value", "workload", "phase")),
        },
    ),
    "kpi": frozenset({"point"}) | _listed("rows", _KPI_ROW),
    "golden": _nested("tests", {"runner", "passed", "failed", "errors", "skipped", "detail"})
    | _listed("functions", _FUNCTION)
    | frozenset({"problems", "warnings", "template_version"}),
}

#: The key paths of each run kind's ``results``, by engine version. Version 3
#: adds the optional ``functions[].reduction`` of golden runs (a stated
#: convolution reduction); the other kinds keep the version-2 shape.
SCHEMAS: Mapping[str, Mapping[str, frozenset[str]]] = {
    "2": _V2,
    "3": {**_V2, "golden": _V2["golden"] | {"functions[].reduction"}},
}


def key_paths(value: Any, prefix: str = "") -> set[str]:
    """Collect the key paths of a JSON value: ``a.b`` for objects, ``a[].b`` for lists."""
    found: set[str] = set()
    if isinstance(value, dict):
        for key, item in value.items():
            path = f"{prefix}.{key}" if prefix else key
            found.add(path)
            if key in DATA_MAPS and isinstance(item, dict):
                found |= {f"{path}.*"} if item else set()
                continue
            found |= key_paths(item, path)
    elif isinstance(value, list):
        for item in value:
            found |= key_paths(item, f"{prefix}[]")
    return found


def computed(tmp_path) -> dict[str, Mapping[str, Any]]:
    """A fresh run of every builtin kind, from fixtures with every optional field."""
    model = pi.parse_model(tomllib.loads(MODEL))
    constrained = ENGINE_ARCH.replace(
        'goal = "max"\n',
        'goal = "max"\n[[objective.constraint]]\nmetric = "area_mm2"\nop = "<="\nvalue = 9.0\n',
    )
    arch = pi.parse_arch(tomllib.loads(constrained))
    kpis = pi.parse_kpis(tomllib.loads(KPIS))
    make_model(tmp_path)
    add_vectors(
        tmp_path,
        [
            ("softmax", "npu_golden.softmax.softmax_i8", SOFTMAX + LONG_SOFTMAX, SUMS),
            ("GEMM", "npu_golden.gemm.gemm_i8", GEMM, ""),
            ("conv2d", "npu_golden.conv.conv2d_i8", CONV, "reduction = 72\n"),
        ],
    )
    (tmp_path / "perf").mkdir()
    (tmp_path / "perf/model.toml").write_text(MODEL_TOML, encoding="utf-8")
    golden = gr.run_golden(tmp_path, "model", 60, {}, unittest_ok, False)
    return {
        "workload": pm.workload_results(pm.analyse_model(model)),
        "sweep": pm.sweep_results(pm.sweep(model, arch)),
        "kpi": pm.kpi_results("DP-01", pm.evaluate_kpis(model, arch, kpis)),
        "golden": gr.results(golden),
    }


def test_result_keys_are_pinned_to_the_engine_version(tmp_path):
    assert pm.ENGINE_VERSION in SCHEMAS, (
        f"engine version {pm.ENGINE_VERSION} has no pinned result schema: add it to SCHEMAS"
    )
    pinned = SCHEMAS[pm.ENGINE_VERSION]
    for kind, results in computed(tmp_path).items():
        found = key_paths(results)
        assert found == pinned[kind], (
            f"the {kind} results changed shape (added {sorted(found - pinned[kind])}, removed "
            f"{sorted(pinned[kind] - found)}): bump perfmodel.ENGINE_VERSION and pin the new "
            "shape in SCHEMAS"
        )


def test_every_builtin_kind_is_pinned():
    assert set(SCHEMAS[pm.ENGINE_VERSION]) == {"workload", "sweep", "kpi", "golden"}


def test_key_paths():
    value = {"a": [{"b": 1}, {"c": {"d": 2}}], "rates": {"INT4": 4}, "e": {"rates": {}}}
    assert key_paths(value) == {
        "a",
        "a[].b",
        "a[].c",
        "a[].c.d",
        "rates",
        "rates.*",
        "e",
        "e.rates",
    }
