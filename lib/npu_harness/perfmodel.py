"""Builtin analytical performance, power and area model (Phase 2 contract §5).

The engine (``builtin``, version ``3``) does three things, all pure:

1. **Workload analysis** (:func:`analyse`): operations and external-memory
   bytes per operator for each phase of a workload. A decoder has a
   ``prefill`` phase over the whole prompt (causal attention, LM head on the
   last token) and a ``decode`` phase for one token at the mean context
   ``seq_in + seq_out / 2``; an encoder has one ``single`` phase with
   bidirectional attention; an ``ops`` workload lists its operators.
   Weights are read once per phase pass at ``weight_bits``, the KV cache is
   read and written at ``kv_bits``, and activations stay on chip.
2. **Design points** (:func:`evaluate_phase`, :func:`sweep`): every operator
   runs on one engine of the point (the point's own array, ``main``, unless
   an ``[[point.engine]]`` selects it) at its own roof, ``max(GOP / (peak ×
   utilisation), MB / bandwidth)`` with the engine's peak at the operator's
   precision; the phase time is the sum of the operator times, so a
   memory-bound operator inside a compute-bound phase is not averaged away.
   Every time, throughput and energy metric of contract §5.6 comes from that
   time. The phase roofline row (``attainable = min(peak × utilisation,
   intensity × bandwidth)`` on the main engine, contract §4.1) is kept beside
   it. Power and energy are referred to the supply: divided by the point's
   ``regulator_efficiency`` (1 by default, which keeps them at the core
   rail). A workload with a required ``rate`` also gets the duty-cycle power
   ``avg_power_w`` (active energy at the rate plus static power over the
   whole period) and its ``duty_cycle``.
3. **KPIs** (:func:`evaluate_kpis`): each KPI's modelled value at the selected
   point on its power plane, its margin against the target and the verdict;
   a power, energy or TOPS/W KPI without a plane, a ``supply`` KPI on a
   defaulted regulator efficiency and an average power at an unsustainable
   rate fail with a reason.

The ``*_results`` functions give the JSON ``results`` of the run records
(contract §5.1) and the ``render_*`` functions turn those results into the
exact machine tables of contract §4.1, so a stored run renders the same way
as a fresh one. :data:`ENGINE_VERSION` changes whenever results change
meaning or shape (version 1: phase-total roofline, one engine per point;
version 2: per-operator time, engines, plane; version 3: a golden function's
stated ``reduction``).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Any

from npu_harness import perfinputs as pi
from npu_harness.tables import render_table

ENGINE = "builtin"
#: Bumped whenever run results change meaning or shape (contract §5.1); the
#: result keys of each version are pinned by tests/unit/test_engine_schema.py.
ENGINE_VERSION = "3"
_DASH = "—"

#: Machine-table headers, verbatim from contract §4.1.
OP_HEADER: tuple[str, ...] = ("Workload", "Phase", "Operator", "GOP", "MB", "Intensity", "Run")
ROOFLINE_HEADER: tuple[str, ...] = (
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
DESIGN_POINT_HEADER: tuple[str, ...] = (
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
KPI_HEADER: tuple[str, ...] = (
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


# --------------------------------------------------------------------------
# Workload analysis
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class OpRow:
    """Work of one operator in one phase.

    Attributes:
        workload: ``WL-`` ID.
        phase: ``prefill``, ``decode`` or ``single``.
        operator: Operator name (``total`` for the phase total).
        gop: Giga-operations (a MAC is two operations).
        mb: Megabytes moved to and from external memory.
        precision: Precision it runs at (the operator's or the workload's),
            or None for its engine's own.
    """

    workload: str
    phase: str
    operator: str
    gop: float
    mb: float
    precision: str | None = None

    @property
    def intensity(self) -> float | None:
        """Operations per byte, or None without external traffic."""
        return self.gop * 1000 / self.mb if self.mb > 0 else None


@dataclass(frozen=True)
class PhaseLoad:
    """One phase of one workload.

    Attributes:
        workload: ``WL-`` ID.
        phase: Phase name.
        rows: Operator rows (no total).
        tokens: Tokens the phase processes or produces.
        inferences: Inferences (the batch) the phase serves.
        rate: Required rate of the phase (decode tokens/s, else
            inferences/s), or None.
    """

    workload: str
    phase: str
    rows: tuple[OpRow, ...]
    tokens: float
    inferences: float
    rate: float | None = None

    @property
    def gop(self) -> float:
        """Giga-operations of the phase."""
        return sum(row.gop for row in self.rows)

    @property
    def mb(self) -> float:
        """External megabytes of the phase."""
        return sum(row.mb for row in self.rows)

    @property
    def intensity(self) -> float | None:
        """Operations per byte of the phase, or None without external traffic."""
        return self.total.intensity

    @property
    def total(self) -> OpRow:
        """The phase total as an operator row named ``total``."""
        return OpRow(self.workload, self.phase, "total", self.gop, self.mb)


def _transformer_rows(w: pi.Workload, phase: str) -> tuple[tuple[str, float, float], ...]:
    """Operations and bytes per operator of a transformer phase (contract §5.2)."""
    b, h, nh, nkv, d, f, v, n = (
        w.batch,
        w.hidden,
        w.heads,
        w.kv_heads,
        w.head_dim,
        w.ffn,
        w.vocab,
        w.layers,
    )
    m = 3 if w.gated_ffn else 2
    wb, kb = w.weight_bits / 8, w.kv_bits / 8
    qkv = nh * d + 2 * nkv * d
    weights = (n * h * qkv * wb, n * nh * d * h * wb, n * m * h * f * wb)
    if phase == "decode":
        tokens, pairs = 1, w.seq_in + w.seq_out / 2
        kv = b * pairs * 2 * nkv * d * kb * n + b * 2 * nkv * d * kb * n
    else:
        tokens = w.seq_in
        pairs = tokens * (tokens + 1) / 2 if phase == "prefill" else tokens * tokens
        kv = b * tokens * 2 * nkv * d * kb * n if phase == "prefill" else 0.0
    t = tokens
    rows = [
        ("QKV projection", 2 * b * t * h * qkv * n, weights[0]),
        ("attention", 4 * b * nh * d * pairs * n, kv),
        ("softmax", 5 * b * nh * pairs * n, 0.0),
        ("output projection", 2 * b * t * nh * d * h * n, weights[1]),
        ("FFN", 2 * b * t * h * f * m * n, weights[2]),
        ("norm", 4 * b * t * h * (2 * n + 1), 0.0),
        ("activation", 8 * b * t * f * n, 0.0),
        ("RoPE", 3 * b * t * (nh + nkv) * d * n, 0.0),
    ]
    if v > 0:
        rows.append(("LM head", 2 * b * h * v, v * h * wb))
    return tuple(rows)


def analyse(workload: pi.Workload) -> tuple[PhaseLoad, ...]:
    """Analyse every phase of one workload.

    Args:
        workload: A parsed workload.

    Returns:
        One load per phase, in phase order.
    """

    def rate(phase: str) -> float | None:
        return workload.rate if phase in workload.rate_phases else None

    if workload.kind == "ops":
        rows = tuple(
            OpRow(
                workload.id,
                workload.phase,
                op.name,
                op.gop,
                op.mb,
                op.precision or workload.precision,
            )
            for op in workload.ops
        )
        return (PhaseLoad(workload.id, workload.phase, rows, 1, 1, rate(workload.phase)),)
    loads = []
    for phase in workload.phases:
        raw = _transformer_rows(workload, phase)
        rows = tuple(
            OpRow(workload.id, phase, name, ops / 1e9, size / 1e6, workload.precision)
            for name, ops, size in raw
        )
        tokens = workload.batch if phase == "decode" else workload.batch * workload.seq_in
        loads.append(PhaseLoad(workload.id, phase, rows, tokens, workload.batch, rate(phase)))
    return tuple(loads)


def analyse_model(model: pi.Model) -> tuple[PhaseLoad, ...]:
    """Analyse every workload of a model file.

    Args:
        model: Parsed ``perf/model.toml``.

    Returns:
        The phase loads, in file and phase order.
    """
    return tuple(load for workload in model.workloads for load in analyse(workload))


# --------------------------------------------------------------------------
# Design points
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class OperatorResult:
    """One operator of a workload phase on its engine.

    Attributes:
        operator: Operator name.
        engine: Name of the engine that runs it (``main``: the point's array).
        precision: Precision it runs at.
        gop: Giga-operations.
        mb: External megabytes.
        peak_gops: The engine's peak at that precision.
        utilization: The engine's achievable fraction of its peak.
        time_s: ``max(gop / (peak × utilisation), mb / bandwidth)`` in seconds.
        bound: ``memory`` when the bandwidth term is the larger, else ``compute``.
        energy_j: Core-rail dynamic energy (operations and external bytes).
    """

    operator: str
    engine: str
    precision: str
    gop: float
    mb: float
    peak_gops: float
    utilization: float
    time_s: float
    bound: str
    energy_j: float


@dataclass(frozen=True)
class PhaseResult:
    """A workload phase at one design point: its roofline, operators and metrics.

    Attributes:
        workload: ``WL-`` ID.
        phase: Phase name.
        peak_gops: Peak compute of the point's main engine (contract §4.1).
        dram_gbps: External bandwidth of the point.
        intensity: Operations per byte (None without external traffic).
        attainable_gops: ``min(peak × utilisation, intensity × bandwidth)``,
            the phase roofline on the main engine.
        bound: ``compute`` or ``memory`` (of that phase roofline).
        metrics: Phase metrics of contract §5.6, from the per-operator time.
        operators: Each operator on its engine.
        effective_gops: Phase operations over the per-operator phase time.
    """

    workload: str
    phase: str
    peak_gops: float
    dram_gbps: float
    intensity: float | None
    attainable_gops: float
    bound: str
    metrics: Mapping[str, float]
    operators: tuple[OperatorResult, ...] = ()
    effective_gops: float = 0.0


@dataclass(frozen=True)
class PointResult:
    """One evaluated design point.

    Attributes:
        point: The design point.
        peak_gops: Peak compute.
        area_mm2: Estimated area.
        power_w: Highest average power over the workload phases.
        phases: One result per workload phase.
        feasible: Every objective constraint holds.
        objective: The objective metric's value.
    """

    point: pi.Point
    peak_gops: float
    area_mm2: float
    power_w: float
    phases: tuple[PhaseResult, ...]
    feasible: bool
    objective: float

    @property
    def peak_tops(self) -> float:
        """Peak compute in TOPS."""
        return self.peak_gops / 1000


def peak_gops(point: pi.Point) -> float:
    """Return the peak compute of a design point (its main engine at its base rate).

    Args:
        point: The design point.

    Returns:
        ``macs × ops_per_mac × clock_mhz / 1000`` in GOPS.
    """
    return point.macs * point.ops_per_mac * point.clock_mhz / 1000


def engine_peak_gops(engine: pi.Engine, precision: str | None = None) -> float:
    """Return an engine's peak compute at a precision.

    Args:
        engine: The engine.
        precision: A precision name, or None for the engine's own.

    Returns:
        ``macs × rate(precision) × clock_mhz / 1000`` in GOPS.
    """
    return engine.macs * engine.rate(precision) * engine.clock_mhz / 1000


def engine_area_mm2(engine: pi.Engine, tech: pi.Tech) -> float:
    """Return the area of an engine's MACs and its own fixed area.

    Args:
        engine: The engine.
        tech: The point's technology constants (:func:`npu_harness.perfinputs.point_tech`).

    Returns:
        ``macs × area_per_mac_um2 / 1e6 + extra_area_mm2`` with the engine's
        area per MAC when it states one (0 included: an engine that reuses
        the main array adds only its fixed area), else the point's.
    """
    own = engine.area_per_mac_um2
    per_mac = tech.area_per_mac_um2 if own is None else own
    return engine.macs * per_mac / 1e6 + engine.extra_area_mm2


def area_mm2(point: pi.Point, tech: pi.Tech) -> float:
    """Return the estimated area of a design point.

    Args:
        point: The design point (its technology overrides apply).
        tech: Technology constants.

    Returns:
        The MAC area of every engine, the SRAM area, the fixed area, the
        point's extra area and each engine's own fixed area, in mm².
    """
    tech = pi.point_tech(point, tech)
    engines = sum(engine_area_mm2(engine, tech) for engine in pi.point_engines(point))
    sram = point.sram_kb * tech.area_per_kb_sram_um2 / 1e6
    return engines + sram + tech.area_fixed_mm2 + point.extra_area_mm2


def point_loads(
    model: pi.Model, point: pi.Point, loads: tuple[PhaseLoad, ...]
) -> tuple[PhaseLoad, ...]:
    """Return the phase loads a design point runs.

    Args:
        model: Parsed workloads.
        point: The design point.
        loads: The loads analysed at each workload's own widths.

    Returns:
        ``loads`` itself, or, when the point sets ``weight_bits`` or
        ``kv_bits``, every transformer workload analysed again at those widths
        (``ops`` workloads state their bytes and are unchanged).
    """
    widths = {
        key: value
        for key in ("weight_bits", "kv_bits")
        if (value := getattr(point, key)) is not None
    }
    if not widths:
        return loads
    changed = tuple(
        replace(workload, **widths) if workload.kind != "ops" else workload
        for workload in model.workloads
    )
    return analyse_model(pi.Model(changed))


def evaluate_operator(point: pi.Point, tech: pi.Tech, workload: str, row: OpRow) -> OperatorResult:
    """Put one operator on its engine's roof.

    Args:
        point: The design point.
        tech: The point's technology constants (:func:`npu_harness.perfinputs.point_tech`).
        workload: The operator's ``WL-`` ID (engines may select by workload).
        row: The operator (engines may also select by its phase).

    Returns:
        Its engine, precision, roof, time ``max(gop / (peak × utilisation),
        mb / bandwidth)`` and core-rail dynamic energy.
    """
    engine = pi.engine_for(point, workload, row.operator, row.phase)
    precision = row.precision or engine.precision
    peak = engine_peak_gops(engine, precision)
    utilization = engine.utilization or tech.utilization
    compute = row.gop / (peak * utilization)
    memory = row.mb / (1000 * point.dram_gbps)
    energy_per_op = engine.energy_per_op_pj or tech.energy_per_op_pj
    energy = (row.gop * 1e9 * energy_per_op + row.mb * 1e6 * tech.energy_per_byte_dram_pj) * 1e-12
    return OperatorResult(
        row.operator,
        engine.name,
        precision,
        row.gop,
        row.mb,
        peak,
        utilization,
        max(compute, memory),
        "memory" if memory > compute else "compute",
        energy,
    )


def evaluate_phase(point: pi.Point, tech: pi.Tech, load: PhaseLoad) -> PhaseResult:
    """Evaluate one workload phase at one design point.

    Args:
        point: The design point (its technology overrides apply).
        tech: Technology constants.
        load: The phase load.

    Returns:
        The phase roofline on the main engine (contract §4.1), each operator
        on its engine, and the phase metrics from the sum of the operator
        times. Power and energy are supply-referred: the core-rail energy
        divided by the regulator efficiency. With a required rate the
        metrics add ``duty_cycle`` (rate × time per token or inference) and
        ``avg_power_w`` (active energy × rate + static power, the whole
        period).
    """
    tech = pi.point_tech(point, tech)
    peak = peak_gops(point)
    compute = peak * tech.utilization
    intensity = load.intensity
    memory = intensity * point.dram_gbps if intensity is not None else None
    attainable = compute if memory is None else min(compute, memory)
    bound = "memory" if memory is not None and memory < compute else "compute"
    operators = tuple(evaluate_operator(point, tech, load.workload, row) for row in load.rows)
    time = sum(op.time_s for op in operators)
    dynamic = sum(op.energy_j for op in operators)
    static = tech.static_power_mw / 1000
    energy = (dynamic + static * time) / tech.regulator_efficiency
    power = energy / time
    busy = sum(op.gop / op.peak_gops for op in operators)
    metrics = {
        "latency_ms": time * 1e3,
        "power_w": power,
        "tops_per_w": load.gop / time / 1000 / power,
        "utilization": busy / time,
    }
    if load.rate is not None:
        units = load.tokens if load.phase == "decode" else load.inferences
        metrics |= {
            "avg_power_w": (dynamic / units * load.rate + static) / tech.regulator_efficiency,
            "duty_cycle": load.rate * time / units,
        }
    if load.phase == "prefill":
        metrics |= {
            "ttft_ms": time * 1e3,
            "prefill_tokens_per_s": load.tokens / time,
            "energy_mj_per_token": energy * 1e3 / load.tokens,
        }
    elif load.phase == "decode":
        metrics |= {
            "tpot_ms": time * 1e3,
            "decode_tokens_per_s": load.tokens / time,
            "energy_mj_per_token": energy * 1e3 / load.tokens,
        }
    else:
        metrics |= {
            "inferences_per_s": load.inferences / time,
            "energy_mj_per_inference": energy * 1e3 / load.inferences,
        }
    return PhaseResult(
        load.workload,
        load.phase,
        peak,
        point.dram_gbps,
        intensity,
        attainable,
        bound,
        MappingProxyType(metrics),
        operators,
        load.gop / time,
    )


def _point_metrics(point: pi.Point, peak: float, area: float) -> dict[str, float]:
    """The point metrics of contract §5.6."""
    return {
        "peak_tops": peak / 1000,
        "area_mm2": area,
        "sram_kb": point.sram_kb,
        "macs": float(point.macs),
        "clock_mhz": point.clock_mhz,
    }


def _value(
    model: pi.Model,
    point_metrics: Mapping[str, float],
    phases: tuple[PhaseResult, ...],
    metric: str,
    workload: str | None,
    phase: str | None,
) -> float:
    """Look up a metric: a point metric, or a phase metric of a resolved phase."""
    if metric in point_metrics:
        return point_metrics[metric]
    resolved, _ = pi.resolve_phase(metric, model.workload(workload), phase)
    found = next(p for p in phases if (p.workload, p.phase) == (workload, resolved))
    return found.metrics[metric]


_COMPARE: Mapping[str, Callable[[float, float], bool]] = MappingProxyType(
    {
        "<=": lambda a, b: a <= b,
        ">=": lambda a, b: a >= b,
        "<": lambda a, b: a < b,
        ">": lambda a, b: a > b,
    }
)


def evaluate_point(
    model: pi.Model, arch: pi.Arch, point: pi.Point, loads: tuple[PhaseLoad, ...]
) -> PointResult:
    """Evaluate one design point against every workload phase and the objective.

    Args:
        model: Parsed workloads (for phase resolution).
        arch: Parsed architecture file (technology and objective).
        point: The design point.
        loads: The analysed phase loads (analysed again when the point
            overrides the weight or KV width, see :func:`point_loads`).

    Returns:
        The point's metrics, feasibility and objective value.
    """
    peak = peak_gops(point)
    area = area_mm2(point, arch.tech)
    phases = tuple(
        evaluate_phase(point, arch.tech, load) for load in point_loads(model, point, loads)
    )
    metrics = _point_metrics(point, peak, area)
    objective = arch.objective

    def value(metric: str, workload: str | None, phase: str | None) -> float:
        return _value(model, metrics, phases, metric, workload, phase)

    feasible = all(
        _COMPARE[c.op](value(c.metric, c.workload or objective.workload, c.phase), c.value)
        for c in objective.constraints
    )
    return PointResult(
        point,
        peak,
        area,
        max(phase.metrics["power_w"] for phase in phases),
        phases,
        feasible,
        value(objective.metric, objective.workload, objective.phase),
    )


@dataclass(frozen=True)
class Sweep:
    """A design-space exploration.

    Attributes:
        model: The workloads.
        arch: The architecture file.
        points: Every evaluated point, in file order.
        best: The objective's best feasible point, or None.
    """

    model: pi.Model
    arch: pi.Arch
    points: tuple[PointResult, ...]
    best: str | None


def _best(points: tuple[PointResult, ...], goal: str) -> str | None:
    """The best feasible point; the first one wins a tie."""
    chosen: PointResult | None = None
    for result in points:
        if not result.feasible:
            continue
        better = chosen is None or (
            result.objective > chosen.objective
            if goal == "max"
            else result.objective < chosen.objective
        )
        chosen = result if better else chosen
    return chosen.point.id if chosen else None


def sweep(model: pi.Model, arch: pi.Arch) -> Sweep:
    """Evaluate every design point.

    Args:
        model: Parsed ``perf/model.toml``.
        arch: Parsed ``perf/arch.toml``.

    Returns:
        The evaluated points and the best feasible one.

    Raises:
        InputError: When the files do not cross-check.
    """
    problems = pi.cross_check(model, arch)
    if problems:
        raise pi.InputError(problems)
    loads = analyse_model(model)
    points = tuple(evaluate_point(model, arch, point, loads) for point in arch.points)
    return Sweep(model, arch, points, _best(points, arch.objective.goal))


# --------------------------------------------------------------------------
# KPIs
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class KpiRow:
    """One evaluated KPI.

    Attributes:
        id: ``KPI-NN``.
        kpi: KPI name.
        req: ``REQ-`` IDs, comma-separated.
        workload: Workload, or None for a point metric.
        phase: Resolved phase, or None for a point metric.
        target: Target text, for example ``>= 20``.
        model: Modelled value.
        unit: Unit.
        margin_pct: Headroom against the target, in percent.
        verdict: ``Pass`` (margin ≥ 0 and no reason) or ``Fail``.
        plane: ``core`` or ``supply`` for a power, energy or TOPS/W KPI, else None.
        reason: Why the KPI fails whatever its margin (a missing or
            inconsistent plane, an unsustainable rate), or None.
    """

    id: str
    kpi: str
    req: str
    workload: str | None
    phase: str | None
    target: str
    model: float
    unit: str
    margin_pct: float
    verdict: str
    plane: str | None = None
    reason: str | None = None


def margin_pct(target: pi.Target, model: float) -> float:
    """Return the headroom of a modelled value against a target.

    Args:
        target: ``>= T``, ``<= T`` or an exact ``= X``.
        model: The modelled value.

    Returns:
        ``(model / T − 1) × 100`` for ``>=``; ``(1 − model / T) × 100`` for ``<=``;
        for ``= X`` 0 within 0.5 % of X, else negative
        (:func:`npu_harness.perfinputs.margin_pct`).
    """
    return pi.margin_pct(target.op, target.value, model)


def to_core(metric: str, value: float, efficiency: float) -> float:
    """Refer a supply-referred power, energy or TOPS/W value back to the core rail.

    Args:
        metric: A metric of :data:`npu_harness.perfinputs.PLANE_METRICS`.
        value: Its supply-referred value.
        efficiency: The regulator efficiency it was referred with.

    Returns:
        ``value × η`` for power and energy, ``value / η`` for ``tops_per_w``.
    """
    return value / efficiency if metric == "tops_per_w" else value * efficiency


def _kpi_value(
    kpi: pi.KpiSpec, value: float, point: pi.Point, tech: pi.Tech
) -> tuple[float, list[str]]:
    """Put a modelled value on the KPI's plane; list why the plane makes it fail."""
    if kpi.metric not in pi.PLANE_METRICS:
        return value, []
    if kpi.plane is None:
        return value, [f"plane is required for metric {kpi.metric}: core or supply"]
    if kpi.plane == "core":
        return to_core(kpi.metric, value, pi.point_tech(point, tech).regulator_efficiency), []
    if not pi.regulator_stated(point, tech):
        return value, [
            f"plane supply needs regulator_efficiency stated in [tech] or at {point.id}: "
            "the default 1 is the core rail"
        ]
    return value, []


def evaluate_kpis(
    model: pi.Model, arch: pi.Arch, kpis: pi.Kpis, point: str | None = None
) -> tuple[KpiRow, ...]:
    """Evaluate the KPIs at the selected design point.

    Args:
        model: Parsed ``perf/model.toml``.
        arch: Parsed ``perf/arch.toml``.
        kpis: Parsed ``perf/kpis.toml``.
        point: Design point that overrides the file's ``point``.

    Returns:
        One row per KPI, in file order. A power, energy or TOPS/W KPI is
        modelled on its plane (``core``: the core rail; ``supply``: divided
        by the regulator efficiency). It fails with a reason when its plane
        is missing or is ``supply`` on a defaulted regulator efficiency, and
        an ``avg_power_w`` KPI fails when its rate needs a duty cycle above 1.

    Raises:
        InputError: When the files do not cross-check.
    """
    problems = pi.cross_check(model, arch, kpis, point)
    if problems:
        raise pi.InputError(problems)
    chosen = arch.point(point or kpis.point)
    result = evaluate_point(model, arch, chosen, analyse_model(model))
    metrics = _point_metrics(chosen, result.peak_gops, result.area_mm2)
    rows = []
    for kpi in kpis.kpis:
        phase = None
        if kpi.metric not in metrics:
            phase, _ = pi.resolve_phase(kpi.metric, model.workload(kpi.workload), kpi.phase)
        value = _value(model, metrics, result.phases, kpi.metric, kpi.workload, phase)
        value, reasons = _kpi_value(kpi, value, chosen, arch.tech)
        if kpi.metric == "avg_power_w":
            duty = _value(model, metrics, result.phases, "duty_cycle", kpi.workload, phase)
            reasons += (
                [
                    f"the required rate needs a duty cycle of {pi.format_number(duty)} "
                    f"(above 1): {phase} of {kpi.workload} cannot keep up at {chosen.id}"
                ]
                if duty > 1
                else []
            )
        margin = margin_pct(kpi.target, value)
        reason = "; ".join(reasons) or None
        rows.append(
            KpiRow(
                kpi.id,
                kpi.name,
                ", ".join(kpi.req),
                kpi.workload,
                phase,
                str(kpi.target),
                value,
                kpi.unit,
                margin,
                "Pass" if margin >= 0 and reason is None else "Fail",
                kpi.plane,
                reason,
            )
        )
    return tuple(rows)


# --------------------------------------------------------------------------
# Run results (contract §5.1)
# --------------------------------------------------------------------------


def _row_dict(row: OpRow) -> dict[str, Any]:
    """One operator row as JSON."""
    return {
        "workload": row.workload,
        "phase": row.phase,
        "operator": row.operator,
        "gop": row.gop,
        "mb": row.mb,
        "intensity": row.intensity,
    }


def workload_results(loads: tuple[PhaseLoad, ...]) -> dict[str, Any]:
    """Return the ``results`` of a ``workload`` run.

    Args:
        loads: Analysed phase loads.

    Returns:
        ``rows`` (every operator, then the phase ``total``) and ``totals``.
    """
    rows = [_row_dict(row) for load in loads for row in (*load.rows, load.total)]
    totals = [
        {
            "workload": load.workload,
            "phase": load.phase,
            "gop": load.gop,
            "mb": load.mb,
            "intensity": load.intensity,
            "tokens": load.tokens,
        }
        for load in loads
    ]
    return {"rows": rows, "totals": totals}


def _engine_dict(engine: pi.Engine, tech: pi.Tech) -> dict[str, Any]:
    """One engine of a point as JSON (``tech``: the point's constants)."""
    return {
        "name": engine.name,
        "macs": engine.macs,
        "clock_mhz": engine.clock_mhz,
        "ops_per_mac": engine.ops_per_mac,
        "precision": engine.precision,
        "rates": dict(engine.rates),
        "utilization": engine.utilization or tech.utilization,
        "peak_tops": engine_peak_gops(engine) / 1000,
        "area_mm2": engine_area_mm2(engine, tech),
        "runs": list(engine.runs),
    }


def _operator_dict(op: OperatorResult) -> dict[str, Any]:
    """One operator of a phase as JSON."""
    return {
        "operator": op.operator,
        "engine": op.engine,
        "precision": op.precision,
        "gop": op.gop,
        "mb": op.mb,
        "peak_gops": op.peak_gops,
        "utilization": op.utilization,
        "time_ms": op.time_s * 1e3,
        "bound": op.bound,
    }


def sweep_results(result: Sweep) -> dict[str, Any]:
    """Return the ``results`` of a ``sweep`` run.

    Args:
        result: The sweep.

    Returns:
        ``utilization``, ``points``, ``roofline``, ``objective`` and ``best``.
        Each point lists its ``engines`` (``main`` first); each roofline row
        adds the phase's ``effective_gops`` and its ``operators``.
    """
    objective = result.arch.objective
    phase = objective.phase
    if objective.workload is not None:
        phase, _ = pi.resolve_phase(
            objective.metric, result.model.workload(objective.workload), objective.phase
        )
    points = [
        {
            "id": p.point.id,
            "dataflow": p.point.dataflow,
            "macs": p.point.macs,
            "clock_mhz": p.point.clock_mhz,
            "sram_kb": p.point.sram_kb,
            "dram_gbps": p.point.dram_gbps,
            "precision": p.point.precision,
            "ops_per_mac": p.point.ops_per_mac,
            "utilization": pi.point_tech(p.point, result.arch.tech).utilization,
            "regulator_efficiency": pi.point_tech(p.point, result.arch.tech).regulator_efficiency,
            "peak_tops": p.peak_tops,
            "area_mm2": p.area_mm2,
            "power_w": p.power_w,
            "feasible": p.feasible,
            "objective": p.objective,
            "engines": [
                _engine_dict(engine, pi.point_tech(p.point, result.arch.tech))
                for engine in pi.point_engines(p.point)
            ],
        }
        for p in result.points
    ]
    roofline = [
        {
            "point": p.point.id,
            "workload": phase_result.workload,
            "phase": phase_result.phase,
            "peak_gops": phase_result.peak_gops,
            "dram_gbps": phase_result.dram_gbps,
            "intensity": phase_result.intensity,
            "attainable_gops": phase_result.attainable_gops,
            "bound": phase_result.bound,
            "metrics": dict(phase_result.metrics),
            "effective_gops": phase_result.effective_gops,
            "operators": [_operator_dict(op) for op in phase_result.operators],
        }
        for p in result.points
        for phase_result in p.phases
    ]
    constraints = [
        {"metric": c.metric, "op": c.op, "value": c.value, "workload": c.workload, "phase": c.phase}
        for c in objective.constraints
    ]
    return {
        "utilization": result.arch.tech.utilization,
        "points": points,
        "roofline": roofline,
        "objective": {
            "metric": objective.metric,
            "workload": objective.workload,
            "phase": phase,
            "goal": objective.goal,
            "constraints": constraints,
        },
        "best": result.best,
    }


def kpi_results(point: str, rows: tuple[KpiRow, ...]) -> dict[str, Any]:
    """Return the ``results`` of a ``kpi`` run.

    Args:
        point: The design point the KPIs were evaluated at.
        rows: The evaluated KPIs.

    Returns:
        ``point`` and ``rows`` (each with its ``plane`` and failure ``reason``).
    """
    return {
        "point": point,
        "rows": [
            {
                "id": row.id,
                "kpi": row.kpi,
                "req": row.req,
                "workload": row.workload,
                "phase": row.phase,
                "target": row.target,
                "model": row.model,
                "unit": row.unit,
                "margin_pct": row.margin_pct,
                "verdict": row.verdict,
                "plane": row.plane,
                "reason": row.reason,
            }
            for row in rows
        ],
    }


# --------------------------------------------------------------------------
# Machine tables (contract §4.1)
# --------------------------------------------------------------------------


def _num(value: float | None) -> str:
    """A number to four significant digits, or a dash for None."""
    return _DASH if value is None else pi.format_number(value)


def _text(value: str | None) -> str:
    """A text cell, or a dash for None."""
    return _DASH if value is None else value


def render_workload(results: Mapping[str, Any], run: str) -> str:
    """Render the Operator table of a ``workload`` run.

    Args:
        results: The run's ``results``.
        run: The run ID for the Run column.

    Returns:
        The Markdown table.
    """
    rows = (
        (
            r["workload"],
            r["phase"],
            r["operator"],
            _num(r["gop"]),
            _num(r["mb"]),
            _num(r["intensity"]),
            run,
        )
        for r in results["rows"]
    )
    return render_table(OP_HEADER, rows)


def render_sweep(results: Mapping[str, Any], run: str) -> str:
    """Render the Design-point and Roofline tables of a ``sweep`` run.

    Args:
        results: The run's ``results``.
        run: The run ID for the Run columns.

    Returns:
        The two Markdown tables separated by a blank line. Selected is ``Yes``
        on the objective's best feasible point and ``No`` elsewhere.
    """
    points = (
        (
            p["id"],
            p["dataflow"],
            str(p["macs"]),
            _num(p["clock_mhz"]),
            _num(p["sram_kb"]),
            _num(p["dram_gbps"]),
            p["precision"],
            _num(p["peak_tops"]),
            _num(p["area_mm2"]),
            _num(p["power_w"]),
            "Yes" if p["id"] == results["best"] else "No",
            run,
        )
        for p in results["points"]
    )
    roofline = (
        (
            r["point"],
            r["workload"],
            r["phase"],
            _num(r["peak_gops"]),
            _num(r["dram_gbps"]),
            _num(r["intensity"]),
            _num(r["attainable_gops"]),
            r["bound"],
            run,
        )
        for r in results["roofline"]
    )
    return (
        render_table(DESIGN_POINT_HEADER, points) + "\n" + render_table(ROOFLINE_HEADER, roofline)
    )


def render_kpis(results: Mapping[str, Any], run: str) -> str:
    """Render the KPI table of a ``kpi`` run.

    Args:
        results: The run's ``results``.
        run: The run ID for the Run column.

    Returns:
        The Markdown table.
    """
    rows = (
        (
            r["id"],
            r["kpi"],
            r["req"],
            _text(r["workload"]),
            _text(r["phase"]),
            r["target"],
            _num(r["model"]),
            r["unit"],
            _num(r["margin_pct"]),
            r["verdict"],
            run,
        )
        for r in results["rows"]
    )
    return render_table(KPI_HEADER, rows)
