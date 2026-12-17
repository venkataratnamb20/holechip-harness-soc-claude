"""Inputs of the performance model: ``perf/model.toml``, ``perf/arch.toml``, ``perf/kpis.toml``.

Phase 2 contract §5.2 to §5.4 fix the three files; §5.6 lists the metrics.
Every parser takes parsed TOML and returns frozen values, or raises
:class:`InputError` with **every** problem found, each naming its key path
(``workload[0].layers must be an integer >= 1``) so an agent can fix the file
in one pass. :func:`cross_check` then checks the references between files:
the objective's and the KPIs' workloads, phases and design point.

Only :func:`read_toml` touches the file system.
"""

from __future__ import annotations

import itertools
import math
import re
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from types import MappingProxyType
from typing import Any, NamedTuple

from npu_harness import ids

PHASES: tuple[str, ...] = ("prefill", "decode", "single")
KINDS: tuple[str, ...] = ("decoder", "encoder", "ops")
DATAFLOWS: tuple[str, ...] = (
    "weight-stationary",
    "output-stationary",
    "input-stationary",
    "row-stationary",
    "vector",
    "scalar",
    "other",
)
GOALS: tuple[str, ...] = ("max", "min")
CONSTRAINT_OPS: tuple[str, ...] = ("<=", ">=", "<", ">")

_DP_ID = re.compile(r"^DP-\d{2,}$")
_KPI_ID = re.compile(r"^KPI-\d{2,}$")
_TARGET = re.compile(r"^\s*(>=|<=|==|=|≥|≤)\s*(\S.*?)\s*$")
_COMPARATORS = MappingProxyType({"≥": ">=", "≤": "<=", "==": "="})
_RESERVED_OP = "total"
_PERF_PATH = re.compile(r"^perf/(?!runs/)(?:[^/]+/)*[^/]+\.toml$")
#: An exact target ``= X`` passes when the model is within this fraction of ``|X|``.
EXACT_TOLERANCE = 0.005
#: ... or within this absolute amount when ``X`` is 0.
EXACT_ZERO_TOLERANCE = 1e-9


class InputError(ValueError):
    """An input file is missing, unreadable or invalid.

    Attributes:
        problems: Every problem found, each naming its key path.
    """

    def __init__(self, problems: Sequence[str]) -> None:
        """Keep the problems; the message joins them with ``; ``."""
        self.problems = tuple(problems)
        super().__init__("; ".join(self.problems))


# --------------------------------------------------------------------------
# Metrics and numbers
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Metric:
    """A metric the model reports (contract §5.6).

    Attributes:
        name: Metric name, for example ``decode_tokens_per_s``.
        unit: Default unit.
        phases: Workload phases it applies to; empty for a point metric.
    """

    name: str
    unit: str
    phases: tuple[str, ...]


_METRIC_SPECS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("prefill_tokens_per_s", "tokens/s", ("prefill",)),
    ("ttft_ms", "ms", ("prefill",)),
    ("decode_tokens_per_s", "tokens/s", ("decode",)),
    ("tpot_ms", "ms", ("decode",)),
    ("latency_ms", "ms", PHASES),
    ("inferences_per_s", "inferences/s", ("single",)),
    ("power_w", "W", PHASES),
    ("energy_mj_per_token", "mJ/token", ("prefill", "decode")),
    ("energy_mj_per_inference", "mJ/inference", ("single",)),
    ("tops_per_w", "TOPS/W", PHASES),
    ("utilization", "fraction", PHASES),
    ("avg_power_w", "W", PHASES),
    ("duty_cycle", "fraction", PHASES),
    ("peak_tops", "TOPS", ()),
    ("area_mm2", "mm2", ()),
    ("sram_kb", "KB", ()),
    ("macs", "MACs", ()),
    ("clock_mhz", "MHz", ()),
)

#: Every metric by name.
METRICS: Mapping[str, Metric] = MappingProxyType(
    {name: Metric(name, unit, phases) for name, unit, phases in _METRIC_SPECS}
)
#: Metrics of a design point rather than of a workload phase.
POINT_METRICS: tuple[str, ...] = tuple(name for name, m in METRICS.items() if not m.phases)
#: Power planes a power, energy or TOPS/W KPI is stated at (contract §5.4).
PLANES: tuple[str, ...] = ("core", "supply")
#: Metrics that depend on the power plane: every KPI of these needs a ``plane``.
PLANE_METRICS: tuple[str, ...] = (
    "power_w",
    "avg_power_w",
    "energy_mj_per_token",
    "energy_mj_per_inference",
    "tops_per_w",
)
#: Metrics that exist only for a workload phase with a required ``rate``.
RATE_METRICS: tuple[str, ...] = ("avg_power_w", "duty_cycle")
#: Golden-model operator classes with a production dimension (contract §5.5), in
#: the order :func:`npu_harness.goldencov.op_class` matches them; the keys of an
#: ``ops`` operator's ``dims``.
DIMENSION_CLASSES: tuple[str, ...] = ("softmax", "rope", "norm", "conv", "gemm")
#: Operator names of a transformer phase (contract §5.2), for engine selectors.
TRANSFORMER_OPERATORS: tuple[str, ...] = (
    "QKV projection",
    "attention",
    "softmax",
    "output projection",
    "FFN",
    "norm",
    "activation",
    "RoPE",
    "LM head",
)


def format_number(value: float, digits: int = 4) -> str:
    """Format a number to ``digits`` significant digits without an exponent.

    Args:
        value: A finite number.
        digits: Significant digits to keep.

    Returns:
        For example ``1235`` for 1234.5, ``0.01235`` for 0.012345, ``123500``
        for 123456; trailing zeros after the point are dropped.
    """
    if value == 0:
        return "0"
    exponent = math.floor(math.log10(abs(value)))
    decimals = digits - 1 - exponent
    rounded = round(value, decimals)
    if decimals <= 0:
        return str(int(rounded))
    return f"{rounded:.{decimals}f}".rstrip("0").rstrip(".")


@dataclass(frozen=True)
class Target:
    """A KPI target such as ``>= 20`` or ``= 16``.

    Attributes:
        op: ``>=``, ``<=`` or ``=`` (an exact value).
        value: The bound: greater than zero for ``>=`` and ``<=``, at least
            zero for ``=``.
    """

    op: str
    value: float

    def __str__(self) -> str:
        """Return ``<op> <value>`` with the value as written (up to 12 significant digits)."""
        return f"{self.op} {format_number(self.value, 12)}"


def parse_target(text: str) -> Target | None:
    """Parse a KPI target.

    Args:
        text: ``>= 20``, ``<= 1.5``, ``≥ 20``, ``≤ 1,000``, or an exact value
            ``= 16`` (``== 16`` reads the same).

    Returns:
        The target, or None when the text is not a comparator followed by a
        finite number greater than zero (at least zero for ``=``).
    """
    match = _TARGET.match(text)
    if not match:
        return None
    try:
        value = float(match.group(2).replace(",", ""))
    except ValueError:
        return None
    op = _COMPARATORS.get(match.group(1), match.group(1))
    if not math.isfinite(value) or value < 0 or (value == 0 and op != "="):
        return None
    return Target(op, value)


def margin_pct(op: str, value: float, model: float) -> float:
    """Return the headroom of a modelled value against a target, in percent.

    Args:
        op: ``>=``, ``<=`` or ``=``.
        value: The target's number (greater than zero for ``>=`` and ``<=``).
        model: The modelled value.

    Returns:
        ``(model / value - 1) * 100`` for ``>=`` and ``(1 - model / value) * 100``
        for ``<=``. For ``=``: 0 when ``|model - value|`` is at most 0.5 % of
        ``|value|`` (1e-9 when ``value`` is 0), else the negative miss
        ``-100 * |model - value| / |value|`` (-100 when ``value`` is 0).
    """
    if op == "=":
        miss = abs(model - value)
        if value == 0:
            return 0.0 if miss <= EXACT_ZERO_TOLERANCE else -100.0
        return 0.0 if miss <= EXACT_TOLERANCE * abs(value) else -100 * miss / abs(value)
    ratio = model / value
    return (ratio - 1) * 100 if op == ">=" else (1 - ratio) * 100


# --------------------------------------------------------------------------
# Field validation
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Field:
    """One key of a TOML table and the rule its value must meet.

    Attributes:
        key: The key.
        kind: ``int``, ``number``, ``bool``, ``text`` or ``choice``.
        required: Whether the key must be present.
        default: Value used when an optional key is absent.
        low: Inclusive lower bound (numbers).
        above: Exclusive lower bound (numbers).
        high: Inclusive upper bound (numbers).
        choices: Allowed values (``choice``).
    """

    key: str
    kind: str
    required: bool = True
    default: Any = None
    low: float | None = None
    above: float | None = None
    high: float | None = None
    choices: tuple[str, ...] = ()


def _bound(number: float) -> str:
    """Show a bound without a needless ``.0``."""
    return str(int(number)) if float(number).is_integer() else str(number)


def describe(field: Field) -> str:
    """Describe what a field accepts, for problem messages.

    Args:
        field: The field.

    Returns:
        For example ``an integer >= 1 and <= 32`` or ``one of: max, min``.
    """
    if field.kind == "bool":
        return "true or false"
    if field.kind == "text":
        return "a non-empty string"
    if field.kind == "choice":
        return "one of: " + ", ".join(field.choices)
    noun = "an integer" if field.kind == "int" else "a number"
    bounds = [
        f"{sign} {_bound(limit)}"
        for sign, limit in ((">=", field.low), (">", field.above), ("<=", field.high))
        if limit is not None
    ]
    return " ".join([noun, " and ".join(bounds)]) if bounds else noun


def _is_number(value: Any) -> bool:
    """Return True for a finite int or float that is not a bool."""
    numeric = isinstance(value, int | float) and not isinstance(value, bool)
    return numeric and math.isfinite(value)


def fits(field: Field, value: Any) -> bool:
    """Return True when a value meets a field's rule.

    Args:
        field: The field.
        value: A parsed TOML value.

    Returns:
        Whether the value has the right type and lies within the bounds.
    """
    if field.kind == "bool":
        return isinstance(value, bool)
    if field.kind == "text":
        return isinstance(value, str) and bool(value.strip())
    if field.kind == "choice":
        return isinstance(value, str) and value in field.choices
    if field.kind == "int" and (not isinstance(value, int) or isinstance(value, bool)):
        return False
    if not _is_number(value):
        return False
    return (
        (field.low is None or value >= field.low)
        and (field.above is None or value > field.above)
        and (field.high is None or value <= field.high)
    )


def _key(where: str, key: str) -> str:
    """Join a table path and a key: ``workload[0].layers`` (no dot at the top)."""
    return f"{where}.{key}" if where else key


def read_fields(
    table: Mapping[str, Any],
    fields: Sequence[Field],
    where: str,
    extra: Sequence[str] = (),
    check_unknown: bool = True,
) -> tuple[dict[str, Any], list[str]]:
    """Read the fields of one TOML table.

    Args:
        table: The table.
        fields: Its fields.
        where: Key path of the table, for messages.
        extra: Keys read elsewhere (sub-tables), not reported as unknown.
        check_unknown: Report keys that are neither fields nor ``extra``.

    Returns:
        ``(values, problems)``: values hold every valid field (numbers as
        floats, defaults for absent optional keys).
    """
    known = {field.key for field in fields} | set(extra)
    problems = [
        f"{_key(where, key)} is not a known key"
        for key in table
        if check_unknown and key not in known
    ]
    values: dict[str, Any] = {}
    for field in fields:
        name = _key(where, field.key)
        if field.key not in table:
            if field.required:
                problems.append(f"{name} is required")
            else:
                values[field.key] = field.default
            continue
        value = table[field.key]
        if not fits(field, value):
            problems.append(f"{name} must be {describe(field)}")
            continue
        values[field.key] = float(value) if field.kind == "number" else value
    return values, problems


def _tables(value: Any, where: str, empty_ok: bool = False) -> tuple[list[Any], list[str]]:
    """Check an array of tables; return the entries that are tables and the problems."""
    if not isinstance(value, list) or (not value and not empty_ok):
        return [], [f"{where} must be {'an' if empty_ok else 'a non-empty'} array of tables"]
    problems = [
        f"{where}[{i}] must be a table"
        for i, item in enumerate(value)
        if not isinstance(item, dict)
    ]
    return [item for item in value if isinstance(item, dict)], problems


# --------------------------------------------------------------------------
# perf/model.toml
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class OpSpec:
    """One explicit operator of an ``ops`` workload.

    Attributes:
        name: Operator name.
        gop: Giga-operations.
        mb: Megabytes moved to and from external memory.
        precision: Precision it runs at (an engine ``rates`` key), or None
            for the workload's.
        dims: ``(class, dimension)`` pairs: the production dimension of each
            golden-model operator class (:data:`DIMENSION_CLASSES`) the
            operator needs, for example ``("conv", 4608)`` for a convolution
            reducing over Cin × kh × kw = 4608 terms.
    """

    name: str
    gop: float
    mb: float
    precision: str | None = None
    dims: tuple[tuple[str, int], ...] = ()


@dataclass(frozen=True)
class Workload:
    """One workload of ``perf/model.toml``.

    Attributes:
        id: ``WL-`` ID from the workload catalogue.
        kind: ``decoder``, ``encoder`` or ``ops``.
        source: Provenance (evidence tag, URL or ID).
        phase: Phase of an ``ops`` workload (empty for transformers).
        layers: Transformer layers.
        hidden: Hidden size.
        heads: Attention heads.
        kv_heads: Key/value heads.
        head_dim: Head dimension.
        ffn: FFN inner size.
        gated_ffn: Three FFN matrices (SwiGLU) instead of two.
        vocab: Vocabulary size (0: no LM head).
        seq_in: Prompt or input tokens.
        seq_out: Generated tokens (decoders).
        batch: Batch size.
        weight_bits: Weight width in bits per weight (fractional for
            group-scaled formats such as 4.5).
        act_bits: Activation width.
        kv_bits: KV-cache width in bits per value (may be fractional).
        ops: Operators of an ``ops`` workload.
        precision: Precision the workload runs at (an engine ``rates`` key,
            for example ``INT4`` or ``W4A8``), or None for each engine's own.
        rate: Required rate for duty-cycle power, or None: decode tokens per
            second for a decoder, inferences (frames) per second otherwise.
    """

    id: str
    kind: str
    source: str
    phase: str = ""
    layers: int = 0
    hidden: int = 0
    heads: int = 0
    kv_heads: int = 0
    head_dim: int = 0
    ffn: int = 0
    gated_ffn: bool = True
    vocab: int = 0
    seq_in: int = 0
    seq_out: int = 0
    batch: int = 1
    weight_bits: float = 8.0
    act_bits: int = 8
    kv_bits: float = 8.0
    ops: tuple[OpSpec, ...] = ()
    precision: str | None = None
    rate: float | None = None

    @property
    def phases(self) -> tuple[str, ...]:
        """The phases this workload is analysed in."""
        if self.kind == "decoder":
            return ("prefill", "decode")
        if self.kind == "encoder":
            return ("single",)
        return (self.phase,)

    @property
    def rate_phases(self) -> tuple[str, ...]:
        """The phases the required rate applies to: a decoder's decode, else every phase."""
        if self.rate is None:
            return ()
        return ("decode",) if self.kind == "decoder" else self.phases


@dataclass(frozen=True)
class Model:
    """Every workload of ``perf/model.toml``.

    Attributes:
        workloads: The workloads, in file order.
    """

    workloads: tuple[Workload, ...]

    def workload(self, wid: str | None) -> Workload | None:
        """Return the workload with an ID, or None."""
        return next((w for w in self.workloads if w.id == wid), None)


_COMMON = (Field("id", "text"), Field("kind", "choice", choices=KINDS), Field("source", "text"))
_BITS = {"required": False, "default": 8, "low": 1, "high": 32}
#: Weight and KV widths may be fractional (group-scaled formats such as 4.5 bits).
_STORED_BITS = {"required": False, "default": 8.0, "above": 0, "high": 32}
_TRANSFORMER = (
    Field("layers", "int", low=1),
    Field("hidden", "int", low=1),
    Field("heads", "int", low=1),
    Field("kv_heads", "int", required=False, low=1),
    Field("head_dim", "int", required=False, low=1),
    Field("ffn", "int", low=1),
    Field("gated_ffn", "bool", required=False, default=True),
    Field("vocab", "int", required=False, default=0, low=0),
    Field("seq_in", "int", low=1),
    Field("seq_out", "int", required=False, low=1),
    Field("batch", "int", required=False, default=1, low=1),
    Field("weight_bits", "number", **_STORED_BITS),
    Field("act_bits", "int", **_BITS),
    Field("kv_bits", "number", **_STORED_BITS),
)
_PRECISION = Field("precision", "text", required=False)
#: Optional keys of every workload kind (engine version 2).
_RUNNING = (_PRECISION, Field("rate", "number", required=False, above=0))
_OPS_WORKLOAD = (Field("phase", "choice", required=False, default="single", choices=PHASES),)
_OP = (
    Field("name", "text"),
    Field("gop", "number", low=0),
    Field("mb", "number", low=0),
    _PRECISION,
)


def _parse_dims(value: Any, where: str) -> tuple[tuple[tuple[str, int], ...], list[str]]:
    """Read an operator's ``dims``: golden-model class to production dimension (>= 1)."""
    if value is None:
        return (), []
    if not isinstance(value, dict):
        return (), [f"{where}.dims must be a table of class = dimension, such as {{ conv = 4608 }}"]
    rule = Field("dimension", "int", low=1)
    problems = [
        f"{where}.dims.{key} is not one of: {', '.join(DIMENSION_CLASSES)}"
        for key in value
        if key not in DIMENSION_CLASSES
    ]
    problems += [
        f"{where}.dims.{key} must be {describe(rule)}"
        for key, dim in value.items()
        if key in DIMENSION_CLASSES and not fits(rule, dim)
    ]
    return tuple(value.items()), problems


def _parse_ops(table: Mapping[str, Any], where: str) -> tuple[tuple[OpSpec, ...], list[str]]:
    """Read the ``op`` array of an ``ops`` workload."""
    entries, problems = _tables(table.get("op"), f"{where}.op")
    ops: list[OpSpec] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        values, found = read_fields(entry, _OP, f"{where}.op[{index}]", extra=("dims",))
        dims, more = _parse_dims(entry.get("dims"), f"{where}.op[{index}]")
        found += more
        problems += found
        name = values.get("name")
        if name == _RESERVED_OP:
            problems.append(f"{where}.op[{index}].name '{name}' is reserved")
        elif name in seen:
            problems.append(f"{where}.op[{index}].name '{name}' is used more than once")
        if found or name == _RESERVED_OP or name in seen:
            seen.add(name)
            continue
        seen.add(name)
        ops.append(OpSpec(name, values["gop"], values["mb"], values["precision"], dims))
    if entries and not problems and not any(op.gop > 0 for op in ops):
        problems.append(f"{where}.op needs at least one operator with gop > 0")
    return tuple(ops), problems


def _transformer_problems(values: dict[str, Any], where: str) -> list[str]:
    """Fill dependent defaults (kv_heads, head_dim) and check head arithmetic."""
    problems: list[str] = []
    if values["kind"] == "decoder" and values.get("seq_out") is None:
        problems.append(f"{where}.seq_out is required")
    if values["kind"] == "encoder" and values.get("seq_out") is not None:
        problems.append(f"{where}.seq_out is only for decoder workloads")
    heads, hidden = values["heads"], values["hidden"]
    values["kv_heads"] = values.get("kv_heads") or heads
    if heads % values["kv_heads"]:
        problems.append(f"{where}.heads must be a multiple of kv_heads")
    if values.get("head_dim") is None:
        if hidden % heads:
            problems.append(f"{where}.head_dim is required when hidden is not a multiple of heads")
        else:
            values["head_dim"] = hidden // heads
    return problems


def _parse_workload(table: Mapping[str, Any], where: str) -> tuple[Workload | None, list[str]]:
    """Read one workload table."""
    kind = table.get("kind")
    extra_fields = _TRANSFORMER if kind in ("decoder", "encoder") else ()
    extra_fields = _OPS_WORKLOAD if kind == "ops" else extra_fields
    running = _RUNNING if kind in KINDS else ()
    values, problems = read_fields(
        table,
        (*_COMMON, *extra_fields, *running),
        where,
        extra=("op",) if kind == "ops" else (),
        check_unknown=kind in KINDS,
    )
    wid = values.get("id")
    if wid is not None and not ids.is_id("WL", wid):
        problems.append(f"{where}.id '{wid}' must be a WL- ID such as WL-01")
    if kind == "ops":
        ops, found = _parse_ops(table, where)
        problems += found
        values["ops"] = ops
    elif kind in ("decoder", "encoder") and not problems:
        problems += _transformer_problems(values, where)
    if problems:
        return None, problems
    values["seq_out"] = values.get("seq_out") or 0
    values["kv_heads"] = values.get("kv_heads") or 0
    values["head_dim"] = values.get("head_dim") or 0
    return Workload(**values), []


def parse_model(data: Mapping[str, Any]) -> Model:
    """Parse ``perf/model.toml``.

    Args:
        data: Parsed TOML.

    Returns:
        The workloads.

    Raises:
        InputError: With every problem found.
    """
    problems = [f"{key} is not a known key" for key in data if key != "workload"]
    entries, found = _tables(data.get("workload"), "workload")
    problems += found
    workloads: list[Workload] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        where = f"workload[{index}]"
        workload, found = _parse_workload(entry, where)
        problems += found
        wid = entry.get("id")
        if isinstance(wid, str) and wid in seen:
            problems.append(f"{where}.id '{wid}' is used more than once")
        seen.add(wid if isinstance(wid, str) else "")
        if workload is not None:
            workloads.append(workload)
    if problems:
        raise InputError(problems)
    return Model(tuple(workloads))


# --------------------------------------------------------------------------
# perf/arch.toml
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Tech:
    """Technology constants (contract §5.3 ``[tech]``).

    Attributes:
        node: Process node name.
        source: Provenance of the constants.
        area_per_mac_um2: Area of one MAC unit.
        area_per_kb_sram_um2: Area of one KB of SRAM.
        area_fixed_mm2: Control, IO and interconnect area.
        energy_per_op_pj: Energy per operation (half a MAC).
        energy_per_byte_dram_pj: Energy per byte of external traffic.
        static_power_mw: Leakage and always-on power.
        utilization: Achievable fraction of peak compute.
        regulator_efficiency: Efficiency of the conversion from the supply the
            requirements name (battery, module rail) to the core rail, ``0 < η
            <= 1``; power and energy are divided by it (supply-referred). 1
            (the default) leaves them at the core rail.
        regulator_stated: ``regulator_efficiency`` was written in ``[tech]``
            (a ``supply``-plane KPI needs a stated efficiency, contract §5.4).
    """

    node: str
    source: str
    area_per_mac_um2: float
    area_per_kb_sram_um2: float
    area_fixed_mm2: float
    energy_per_op_pj: float
    energy_per_byte_dram_pj: float
    static_power_mw: float
    utilization: float
    regulator_efficiency: float = 1.0
    regulator_stated: bool = False


@dataclass(frozen=True)
class Constraint:
    """An objective constraint such as ``area_mm2 <= 2.5``.

    Attributes:
        metric: Metric name.
        op: ``<=``, ``>=``, ``<`` or ``>``.
        value: The bound.
        workload: Workload of a phase metric (None: the objective's).
        phase: Phase of a phase metric (None: resolved from the workload).
    """

    metric: str
    op: str
    value: float
    workload: str | None
    phase: str | None


@dataclass(frozen=True)
class Objective:
    """What the design-space exploration optimises.

    Attributes:
        metric: Metric name.
        workload: Workload of a phase metric, else None.
        phase: Phase of a phase metric (None: resolved from the workload).
        goal: ``max`` or ``min``.
        constraints: Conditions a feasible point meets.
    """

    metric: str
    workload: str | None
    phase: str | None
    goal: str
    constraints: tuple[Constraint, ...]


#: Name of a point's own array: the engine its point-level fields describe.
MAIN_ENGINE = "main"


@dataclass(frozen=True)
class Engine:
    """A compute engine of a design point (contract §5.3, engine version 2).

    The point's own fields describe its ``main`` engine (the MAC array);
    ``[[point.engine]]`` tables add others (a vector unit, a crypto engine, a
    DSP), each with its own roof. Every operator runs on exactly one engine:
    the one whose ``runs`` selects it most specifically, else ``main``.

    Attributes:
        name: Engine name, unique in the point (``main`` is the point's array).
        macs: MAC units (or ALU lanes) of the engine.
        clock_mhz: Engine clock.
        ops_per_mac: Operations per MAC per cycle at the engine's precision.
        precision: The engine's own precision.
        rates: ``(precision, ops per MAC per cycle)`` pairs for other
            precisions (for example ``("INT4", 4.0)`` on an INT8 array).
        utilization: Achievable fraction of the engine's peak (None: the
            point's).
        energy_per_op_pj: Energy per operation (None: the point's).
        area_per_mac_um2: Area per MAC (None: the point's; 0 for an engine
            that reuses the main array or is costed in ``extra_area_mm2``).
        extra_area_mm2: Fixed area of the engine, added to the point's.
        runs: Operator selectors: an operator name (``softmax``), a workload
            (``WL-10``: every operator of it) or both (``WL-03:MFCC``), and a
            workload's phase (``WL-01:decode``) or one operator of it
            (``WL-01:prefill:FFN``); see :func:`split_selector`.
    """

    name: str
    macs: int
    clock_mhz: float
    ops_per_mac: float
    precision: str
    rates: tuple[tuple[str, float], ...] = ()
    utilization: float | None = None
    energy_per_op_pj: float | None = None
    area_per_mac_um2: float | None = None
    extra_area_mm2: float = 0.0
    runs: tuple[str, ...] = ()

    def rate(self, precision: str | None) -> float:
        """Return the operations per MAC per cycle at a precision.

        Args:
            precision: A precision name, or None for the engine's own.

        Returns:
            The ``rates`` entry for the precision, else ``ops_per_mac`` (an
            engine without a rate for a precision runs it at its base rate).
        """
        return dict(self.rates).get(precision or self.precision, self.ops_per_mac)


@dataclass(frozen=True)
class Point:
    """One design point.

    Attributes:
        id: ``DP-NN``.
        dataflow: Dataflow name.
        macs: MAC units.
        clock_mhz: Clock.
        sram_kb: On-chip SRAM.
        dram_gbps: External memory bandwidth.
        precision: Datapath precision, for example ``INT8``.
        ops_per_mac: Operations per MAC per cycle (2 by default).
        utilization: Achievable fraction of peak compute at this point (None:
            the ``[tech]`` value); the other technology overrides likewise.
        area_per_mac_um2: Area of one MAC unit at this point.
        area_per_kb_sram_um2: Area of one KB of SRAM at this point.
        area_fixed_mm2: Fixed area at this point.
        energy_per_op_pj: Energy per operation at this point.
        energy_per_byte_dram_pj: Energy per external byte at this point.
        static_power_mw: Static power at this point.
        regulator_efficiency: Supply conversion efficiency at this point.
        extra_area_mm2: Area added to the point's estimate (engines, ports).
        weight_bits: Weight width of every workload at this point (None:
            each workload's own).
        kv_bits: KV-cache width of every workload at this point.
        rates: Per-precision rates of the main engine (see :class:`Engine`).
        engines: The point's other engines, in file order.
    """

    id: str
    dataflow: str
    macs: int
    clock_mhz: float
    sram_kb: float
    dram_gbps: float
    precision: str
    ops_per_mac: float
    utilization: float | None = None
    area_per_mac_um2: float | None = None
    area_per_kb_sram_um2: float | None = None
    area_fixed_mm2: float | None = None
    energy_per_op_pj: float | None = None
    energy_per_byte_dram_pj: float | None = None
    static_power_mw: float | None = None
    regulator_efficiency: float | None = None
    extra_area_mm2: float = 0.0
    weight_bits: float | None = None
    kv_bits: float | None = None
    rates: tuple[tuple[str, float], ...] = ()
    engines: tuple[Engine, ...] = ()


@dataclass(frozen=True)
class Arch:
    """Everything of ``perf/arch.toml``.

    Attributes:
        tech: Technology constants.
        objective: The objective.
        points: Design points: explicit ones, then the sweep grid.
    """

    tech: Tech
    objective: Objective
    points: tuple[Point, ...]

    def point(self, pid: str | None) -> Point | None:
        """Return the design point with an ID, or None."""
        return next((p for p in self.points if p.id == pid), None)


_TECH = (
    Field("node", "text"),
    Field("source", "text"),
    Field("area_per_mac_um2", "number", above=0),
    Field("area_per_kb_sram_um2", "number", low=0),
    Field("area_fixed_mm2", "number", required=False, default=0.0, low=0),
    Field("energy_per_op_pj", "number", above=0),
    Field("energy_per_byte_dram_pj", "number", low=0),
    Field("static_power_mw", "number", required=False, default=0.0, low=0),
    Field("utilization", "number", above=0, high=1),
    Field("regulator_efficiency", "number", required=False, default=1.0, above=0, high=1),
)
#: ``[tech]`` constants a design point may override (contract §5.3).
TECH_OVERRIDES: tuple[str, ...] = (
    "utilization",
    "area_per_mac_um2",
    "area_per_kb_sram_um2",
    "area_fixed_mm2",
    "energy_per_op_pj",
    "energy_per_byte_dram_pj",
    "static_power_mw",
    "regulator_efficiency",
)
_OVERRIDES = (
    *(
        replace(field, required=False, default=None)
        for field in _TECH
        if field.key in TECH_OVERRIDES
    ),
    Field("extra_area_mm2", "number", required=False, default=0.0, low=0),
    Field("weight_bits", "number", required=False, above=0, high=32),
    Field("kv_bits", "number", required=False, above=0, high=32),
)
_METRIC = Field("metric", "choice", choices=tuple(METRICS))
_SCOPE = (
    Field("workload", "text", required=False),
    Field("phase", "choice", required=False, choices=PHASES),
)
_OBJECTIVE = (_METRIC, *_SCOPE, Field("goal", "choice", choices=GOALS))
_CONSTRAINT = (
    _METRIC,
    Field("op", "choice", choices=CONSTRAINT_OPS),
    Field("value", "number"),
    *_SCOPE,
)
_POINT_FIELDS = (
    Field("dataflow", "choice", choices=DATAFLOWS),
    Field("macs", "int", low=1),
    Field("clock_mhz", "number", above=0),
    Field("sram_kb", "number", low=0),
    Field("dram_gbps", "number", above=0),
    Field("precision", "text"),
    Field("ops_per_mac", "number", required=False, default=2.0, above=0),
    *_OVERRIDES,
)
_POINT = (Field("id", "text", required=False), *_POINT_FIELDS)


def point_tech(point: Point, tech: Tech) -> Tech:
    """Return the technology constants a design point uses.

    Args:
        point: The design point.
        tech: The ``[tech]`` constants.

    Returns:
        ``tech`` with every constant the point overrides replaced.
    """
    changes = {key: value for key in TECH_OVERRIDES if (value := getattr(point, key)) is not None}
    return replace(tech, **changes) if changes else tech


def regulator_stated(point: Point, tech: Tech) -> bool:
    """Return True when a point's regulator efficiency is written, not the default.

    Args:
        point: The design point.
        tech: The ``[tech]`` constants.

    Returns:
        Whether the point overrides ``regulator_efficiency`` or ``[tech]`` states it.
    """
    return point.regulator_efficiency is not None or tech.regulator_stated


def main_engine(point: Point) -> Engine:
    """Return the engine the point's own fields describe.

    Args:
        point: The design point.

    Returns:
        The ``main`` engine: the point's MACs, clock, ops per MAC, precision
        and rates; its technology constants are the point's.
    """
    return Engine(
        MAIN_ENGINE, point.macs, point.clock_mhz, point.ops_per_mac, point.precision, point.rates
    )


def point_engines(point: Point) -> tuple[Engine, ...]:
    """Return every engine of a point, ``main`` first.

    Args:
        point: The design point.

    Returns:
        The main engine, then the ``[[point.engine]]`` engines in file order.
    """
    return (main_engine(point), *point.engines)


class Selector(NamedTuple):
    """An engine ``runs`` selector split into its parts (contract §5.3).

    Attributes:
        workload: The ``WL-`` ID, or None (any workload).
        phase: A phase of :data:`PHASES` right after the workload, or None
            (every phase of the workload).
        operator: The operator name, or None (every operator).
    """

    workload: str | None
    phase: str | None
    operator: str | None


#: Rank of each selector form by which parts it gives (workload, phase,
#: operator), most specific first: workload, phase and operator; workload and
#: operator; operator; workload and phase; workload. Each phase form ranks just
#: above the same form without a phase, so selectors without a phase keep the
#: order they always had.
_SELECTOR_RANKS: Mapping[tuple[bool, bool, bool], int] = MappingProxyType(
    {
        (True, True, True): 5,
        (True, False, True): 4,
        (False, False, True): 3,
        (True, True, False): 2,
        (True, False, False): 1,
    }
)


def split_selector(selector: str) -> Selector:
    """Split an engine ``runs`` selector into its workload, phase and operator.

    Args:
        selector: ``softmax``, ``WL-10`` or ``WL-03:MFCC``, or with a phase
            after the workload: ``WL-01:prefill`` (every operator of that
            phase) or ``WL-01:prefill:FFN`` (one operator of it).

    Returns:
        The parts (stripped), each None when not given. The part right after a
        ``WL-`` ID is a phase only when it is exactly one of :data:`PHASES`;
        otherwise everything after the ID is the operator name (which may hold
        a ``:``). A selector that does not start with a ``WL-`` ID is an
        operator name, so ``prefill`` alone names an operator.
    """
    head, sep, tail = selector.partition(":")
    wid = head.strip()
    if sep and ids.is_id("WL", wid):
        first, more, rest = tail.partition(":")
        if first.strip() in PHASES:
            return Selector(wid, first.strip(), rest.strip() if more else None)
        return Selector(wid, None, tail.strip())
    if ids.is_id("WL", selector.strip()):
        return Selector(selector.strip(), None, None)
    return Selector(None, None, selector.strip())


def selector_rank(parts: Selector) -> int:
    """Return how specific a selector form is.

    Args:
        parts: A split selector (:func:`split_selector`).

    Returns:
        5 (workload, phase and operator), 4 (workload and operator), 3
        (operator), 2 (workload and phase) or 1 (workload).
    """
    given = (parts.workload is not None, parts.phase is not None, parts.operator is not None)
    return _SELECTOR_RANKS[given]


def _specificity(selector: str, workload: str, operator: str, phase: str | None) -> int:
    """How specifically a selector picks an operator: its rank, or 0 for no match."""
    parts = split_selector(selector)
    picks = (
        parts.workload in (None, workload)
        and parts.phase in (None, phase)
        and parts.operator in (None, operator)
    )
    return selector_rank(parts) if picks else 0


def engine_for(point: Point, workload: str, operator: str, phase: str | None = None) -> Engine:
    """Return the engine that runs one operator of one workload phase at a point.

    Args:
        point: The design point.
        workload: The operator's ``WL-`` ID.
        operator: The operator name.
        phase: The operator's phase; None matches no phase-qualified selector.

    Returns:
        The engine whose ``runs`` selects the operator most specifically
        (:func:`selector_rank`: workload, phase and operator, then workload
        and operator, then operator, then workload and phase, then workload);
        ``main`` when none does. Parsing refuses two engines with the same
        selector, so the choice is unique.
    """
    best, chosen = 0, main_engine(point)
    for engine in point.engines:
        found = max((_specificity(s, workload, operator, phase) for s in engine.runs), default=0)
        if found > best:
            best, chosen = found, engine
    return chosen


def scope_problems(values: Mapping[str, Any], where: str, needs_workload: bool) -> list[str]:
    """Check the workload and phase keys against the metric's scope.

    Args:
        values: Read fields with ``metric``, ``workload`` and ``phase``.
        where: Key path for messages.
        needs_workload: A phase metric must name its workload here.

    Returns:
        The problems: a point metric with a workload or phase, a phase metric
        without its workload, or a workload that is not a ``WL-`` ID.
    """
    metric = values.get("metric")
    if metric is None:
        return []
    problems: list[str] = []
    workload, phase = values.get("workload"), values.get("phase")
    if not METRICS[metric].phases:
        problems += [
            f"{where}.{key} is not used by point metric {metric}"
            for key, value in (("workload", workload), ("phase", phase))
            if value is not None
        ]
    elif workload is None and needs_workload:
        problems.append(f"{where}.workload is required for metric {metric}")
    if workload is not None and not ids.is_id("WL", workload):
        problems.append(f"{where}.workload '{workload}' must be a WL- ID such as WL-01")
    return problems


def _parse_objective(table: Any) -> tuple[Objective | None, list[str]]:
    """Read ``[objective]`` and its constraints."""
    if not isinstance(table, dict):
        return None, ["objective must be a table"]
    values, problems = read_fields(table, _OBJECTIVE, "objective", extra=("constraint",))
    problems += scope_problems(values, "objective", needs_workload=True)
    entries, found = _tables(table.get("constraint", []), "objective.constraint", empty_ok=True)
    problems += found
    constraints: list[Constraint] = []
    for index, entry in enumerate(entries):
        where = f"objective.constraint[{index}]"
        cvalues, cfound = read_fields(entry, _CONSTRAINT, where)
        cfound += scope_problems(cvalues, where, needs_workload=False)
        problems += cfound
        if not cfound:
            constraints.append(Constraint(**cvalues))
    if problems:
        return None, problems
    return Objective(**values, constraints=tuple(constraints)), []


def _parse_sweep(table: Any) -> tuple[list[dict[str, Any]], list[str]]:
    """Expand ``[sweep]`` into point value sets (every combination, in key order)."""
    if not isinstance(table, dict):
        return [], ["sweep must be a table"]
    known = {field.key: field for field in _POINT_FIELDS}
    problems = [f"sweep.{key} is not a known key" for key in table if key not in known]
    axes: list[list[Any]] = []
    for field in _POINT_FIELDS:
        values = table.get(field.key)
        if values is None:
            if field.required:
                problems.append(f"sweep.{field.key} is required")
            axes.append([field.default])
            continue
        if not isinstance(values, list) or not values:
            problems.append(f"sweep.{field.key} must be a non-empty array")
            continue
        bad = [i for i, value in enumerate(values) if not fits(field, value)]
        problems += [f"sweep.{field.key}[{i}] must be {describe(field)}" for i in bad]
        axes.append([float(v) if field.kind == "number" else v for v in values])
    if problems:
        return [], problems
    keys = [field.key for field in _POINT_FIELDS]
    return [dict(zip(keys, combo, strict=True)) for combo in itertools.product(*axes)], []


_ENGINE_NAME = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")
_ENGINE = (
    Field("name", "text"),
    Field("macs", "int", low=1),
    Field("clock_mhz", "number", required=False, above=0),
    Field("ops_per_mac", "number", required=False, default=2.0, above=0),
    Field("precision", "text", required=False),
    Field("utilization", "number", required=False, above=0, high=1),
    Field("energy_per_op_pj", "number", required=False, above=0),
    # 0 is allowed: an engine that is another mode of the main array (an INT8
    # attention view of a W4A8 array, a GEMV mode) or a block costed entirely
    # in extra_area_mm2 (an AES core) has no MAC area of its own. The point's
    # and [tech]'s area per MAC stay > 0: the main array always has MACs.
    Field("area_per_mac_um2", "number", required=False, low=0),
    Field("extra_area_mm2", "number", required=False, default=0.0, low=0),
)


def _parse_rates(value: Any, where: str) -> tuple[tuple[tuple[str, float], ...], list[str]]:
    """Read a ``rates`` table: precision name to ops per MAC per cycle (> 0)."""
    if value is None:
        return (), []
    if not isinstance(value, dict):
        return (), [f"{where}.rates must be a table of precision = ops per MAC per cycle"]
    rule = Field("rate", "number", above=0)
    problems = [
        f"{where}.rates.{key} must be {describe(rule)}"
        for key, rate in value.items()
        if not fits(rule, rate)
    ]
    return tuple((key, float(rate)) for key, rate in value.items()), problems


def _parse_runs(value: Any, where: str) -> tuple[tuple[str, ...], list[str]]:
    """Read an engine's ``runs``: a non-empty array of non-empty selectors."""
    good = isinstance(value, list) and bool(value)
    good = good and all(isinstance(item, str) and item.strip() for item in value)
    if not good:
        return (), [f"{where}.runs must be a non-empty array of operator names or WL- IDs"]
    return tuple(item.strip() for item in value), []


def _parse_engine(
    table: Mapping[str, Any], where: str, point: Mapping[str, Any]
) -> tuple[Engine | None, list[str]]:
    """Read one ``[[point.engine]]`` table; clock and precision default to the point's."""
    values, problems = read_fields(table, _ENGINE, where, extra=("rates", "runs"))
    name = values.get("name")
    if name == MAIN_ENGINE:
        problems.append(f"{where}.name '{name}' is reserved for the point's own array")
    elif name is not None and not _ENGINE_NAME.match(name):
        problems.append(
            f"{where}.name '{name}' must be lower-case letters, digits, - or _, "
            "starting with a letter"
        )
    rates, found = _parse_rates(table.get("rates"), where)
    runs, more = _parse_runs(table.get("runs"), where)
    problems += found + more
    if problems:
        return None, problems
    values["clock_mhz"] = values["clock_mhz"] or point["clock_mhz"]
    values["precision"] = values["precision"] or point["precision"]
    return Engine(**values, rates=rates, runs=runs), []


def _parse_engines(
    value: Any, where: str, point: Mapping[str, Any]
) -> tuple[tuple[Engine, ...], list[str]]:
    """Read a point's engines; names and selectors are unique within the point."""
    if value is None:
        return (), []
    entries, problems = _tables(value, f"{where}.engine")
    engines: list[Engine] = []
    owners: dict[Selector, str] = {}
    for index, entry in enumerate(entries):
        at = f"{where}.engine[{index}]"
        engine, found = _parse_engine(entry, at, point)
        problems += found
        if engine is None:
            continue
        if any(other.name == engine.name for other in engines):
            problems.append(f"{at}.name '{engine.name}' is used more than once")
        for selector in engine.runs:
            owner = owners.setdefault(split_selector(selector), engine.name)
            if owner != engine.name:
                problems.append(f"{at}.runs '{selector}' is also run by engine '{owner}'")
        engines.append(engine)
    return tuple(engines), problems


def _parse_point(entry: Mapping[str, Any], where: str) -> tuple[dict[str, Any], list[str]]:
    """Read one explicit ``[[point]]`` with its rates and engines."""
    values, problems = read_fields(entry, _POINT, where, extra=("rates", "engine"))
    given = values.get("id")
    if given is not None and not _DP_ID.match(given):
        problems.append(f"{where}.id '{given}' must be a DP- ID such as DP-01")
    values["rates"], found = _parse_rates(entry.get("rates"), where)
    problems += found
    if not problems:
        values["engines"], problems = _parse_engines(entry.get("engine"), where, values)
    return values, problems


def _parse_points(data: Mapping[str, Any]) -> tuple[tuple[Point, ...], list[str]]:
    """Read explicit points and the sweep grid; number them DP-01, DP-02, …."""
    problems: list[str] = []
    sets: list[dict[str, Any]] = []
    if "point" in data:
        entries, problems = _tables(data["point"], "point")
        for index, entry in enumerate(entries):
            values, found = _parse_point(entry, f"point[{index}]")
            problems += found
            sets.append(values)
    if "sweep" in data:
        grid, found = _parse_sweep(data["sweep"])
        problems += found
        sets += grid
    if not sets and not problems:
        problems.append("arch needs at least one [[point]] or a [sweep] grid")
    if problems:
        return (), problems
    points = tuple(
        Point(**{**values, "id": values.get("id") or f"DP-{number:02d}"})
        for number, values in enumerate(sets, 1)
    )
    seen: set[str] = set()
    for point in points:
        if point.id in seen:
            problems.append(f"point id '{point.id}' is used more than once")
        seen.add(point.id)
    return points, problems


def parse_arch(data: Mapping[str, Any]) -> Arch:
    """Parse ``perf/arch.toml``.

    Args:
        data: Parsed TOML.

    Returns:
        Technology constants, objective and design points.

    Raises:
        InputError: With every problem found.
    """
    allowed = ("tech", "objective", "point", "sweep")
    problems = [f"{key} is not a known key" for key in data if key not in allowed]
    tech_table = data.get("tech")
    if isinstance(tech_table, dict):
        tech_values, found = read_fields(tech_table, _TECH, "tech")
        problems += found
    else:
        tech_values = {}
        problems.append("tech must be a table")
    objective, found = _parse_objective(data.get("objective"))
    problems += found
    points, found = _parse_points(data)
    problems += found
    if problems or objective is None:
        raise InputError(problems)
    stated = "regulator_efficiency" in tech_table
    return Arch(Tech(**tech_values, regulator_stated=stated), objective, points)


# --------------------------------------------------------------------------
# perf/kpis.toml
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class KpiSpec:
    """One KPI of ``perf/kpis.toml``.

    Attributes:
        id: ``KPI-NN``.
        name: KPI name.
        req: ``REQ-`` IDs it proves.
        workload: Workload of a phase metric, else None.
        phase: Phase of a phase metric (None: resolved from the workload).
        metric: Metric name.
        target: Target.
        unit: Unit shown in the KPI table.
        plane: ``core`` or ``supply`` for a power, energy or TOPS/W metric
            (:data:`PLANE_METRICS`); None when not given (such a KPI fails).
    """

    id: str
    name: str
    req: tuple[str, ...]
    workload: str | None
    phase: str | None
    metric: str
    target: Target
    unit: str
    plane: str | None = None


@dataclass(frozen=True)
class Kpis:
    """Everything of ``perf/kpis.toml``.

    Attributes:
        point: The selected design point, or None (then ``--point`` gives it).
        kpis: The KPIs, in file order.
    """

    point: str | None
    kpis: tuple[KpiSpec, ...]


_KPI = (
    Field("id", "text"),
    Field("name", "text"),
    Field("req", "text"),
    *_SCOPE,
    _METRIC,
    Field("target", "text"),
    Field("unit", "text", required=False),
    Field("plane", "choice", required=False, choices=PLANES),
)


def _parse_kpi(table: Mapping[str, Any], where: str) -> tuple[KpiSpec | None, list[str]]:
    """Read one KPI table."""
    values, problems = read_fields(table, _KPI, where)
    problems += scope_problems(values, where, needs_workload=True)
    if values.get("plane") is not None and values.get("metric") not in PLANE_METRICS:
        problems.append(
            f"{where}.plane is only for power, energy and TOPS/W metrics "
            f"({', '.join(PLANE_METRICS)})"
        )
    kid = values.get("id")
    if kid is not None and not _KPI_ID.match(kid):
        problems.append(f"{where}.id '{kid}' must be a KPI- ID such as KPI-01")
    reqs = ids.split_refs(values.get("req") or "")
    if values.get("req") is not None and (not reqs or not all(ids.is_id("REQ", r) for r in reqs)):
        problems.append(f"{where}.req must list REQ- IDs (comma-separated)")
    target = parse_target(values["target"]) if values.get("target") is not None else None
    if values.get("target") is not None and target is None:
        problems.append(
            f"{where}.target must be '>= <number>' or '<= <number>' with a number > 0, "
            "or '= <number>' with a number >= 0"
        )
    if problems:
        return None, problems
    unit = values["unit"] or METRICS[values["metric"]].unit
    return KpiSpec(
        kid,
        values["name"],
        reqs,
        values["workload"],
        values["phase"],
        values["metric"],
        target,
        unit,
        values["plane"],
    ), []


def parse_kpis(data: Mapping[str, Any]) -> Kpis:
    """Parse ``perf/kpis.toml``.

    Args:
        data: Parsed TOML.

    Returns:
        The selected point and the KPIs.

    Raises:
        InputError: With every problem found.
    """
    problems = [f"{key} is not a known key" for key in data if key not in ("point", "kpi")]
    point = data.get("point")
    if point is not None and not (isinstance(point, str) and _DP_ID.match(point)):
        problems.append(f"point '{point}' must be a DP- ID such as DP-01")
    entries, found = _tables(data.get("kpi"), "kpi")
    problems += found
    kpis: list[KpiSpec] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        where = f"kpi[{index}]"
        kpi, found = _parse_kpi(entry, where)
        kid = entry.get("id")
        if isinstance(kid, str) and kid in seen:
            found.append(f"{where}.id '{kid}' is used more than once")
        seen.add(kid if isinstance(kid, str) else "")
        problems += found
        if kpi is not None:
            kpis.append(kpi)
    if problems:
        raise InputError(problems)
    return Kpis(point, tuple(kpis))


def plane_problems(kpis: Kpis) -> tuple[str, ...]:
    """List the power, energy and TOPS/W KPIs that do not state their plane.

    The KPI file still parses without a plane (``npu-perf kpi`` then gives
    such a KPI the verdict ``Fail``); ``npu-lint`` reports these so the file
    is fixed when it is written.

    Args:
        kpis: Parsed ``perf/kpis.toml``.

    Returns:
        One problem per KPI of :data:`PLANE_METRICS` without a ``plane``.
    """
    return tuple(
        f"kpi[{index}].plane is required for metric {kpi.metric}: core or supply"
        for index, kpi in enumerate(kpis.kpis)
        if kpi.metric in PLANE_METRICS and kpi.plane is None
    )


# --------------------------------------------------------------------------
# Phases and cross-file references
# --------------------------------------------------------------------------


def resolve_phase(
    metric: str, workload: Workload, phase: str | None
) -> tuple[str | None, str | None]:
    """Find the phase a phase metric is measured in.

    Args:
        metric: A phase metric.
        workload: Its workload.
        phase: The phase given, or None to infer it.

    Returns:
        ``(phase, None)``, or ``(None, problem)`` when the phase is not one of
        the workload's, the metric does not apply to it, or several phases fit
        and none was given.
    """
    applies = METRICS[metric].phases
    if phase is not None:
        if phase not in workload.phases:
            shown = ", ".join(workload.phases)
            return None, f"phase {phase} is not a phase of {workload.id} (phases: {shown})"
        if phase not in applies:
            return None, f"metric {metric} does not apply to phase {phase} of {workload.id}"
        return phase, None
    candidates = [p for p in workload.phases if p in applies]
    if not candidates:
        shown = ", ".join(workload.phases)
        return None, f"metric {metric} does not apply to {workload.id} (phases: {shown})"
    if len(candidates) > 1:
        return None, f"phase is required: {workload.id} has phases {', '.join(candidates)}"
    return candidates[0], None


def _reference_problem(
    model: Model, metric: str, workload: str | None, phase: str | None, where: str
) -> str | None:
    """Check a metric's workload exists and its phase resolves."""
    if not METRICS[metric].phases:
        return None
    found = model.workload(workload)
    if found is None:
        return f"{where}.workload {workload} is not in perf/model.toml"
    resolved, problem = resolve_phase(metric, found, phase)
    if problem:
        return f"{where}: {problem}"
    if metric in RATE_METRICS and resolved not in found.rate_phases:
        return (
            f"{where}: metric {metric} needs a required rate on {found.id} for its {resolved} "
            "phase: set rate in perf/model.toml (a decoder's rate is its decode tokens/s)"
        )
    return None


def _selects(model: Model, selector: str) -> bool:
    """Return True when an engine selector picks at least one operator of the model.

    A phase-qualified selector needs the phase to be one of its workload's
    (``WL-03:prefill`` on an ``ops`` workload of phase ``single`` picks none).
    """
    parts = split_selector(selector)
    for workload in model.workloads:
        names = (
            tuple(o.name for o in workload.ops) if workload.kind == "ops" else TRANSFORMER_OPERATORS
        )
        if (
            parts.workload in (None, workload.id)
            and (parts.phase is None or parts.phase in workload.phases)
            and (parts.operator is None or parts.operator in names)
        ):
            return True
    return False


def _engine_problems(model: Model, arch: Arch) -> list[str]:
    """Report engine selectors that pick no operator (a typo or a missing workload)."""
    return [
        f"point {point.id} engine {engine.name}: runs '{selector}' matches no operator "
        "in perf/model.toml"
        for point in arch.points
        for engine in point.engines
        for selector in engine.runs
        if not _selects(model, selector)
    ]


def cross_check(
    model: Model, arch: Arch, kpis: Kpis | None = None, point: str | None = None
) -> tuple[str, ...]:
    """Check the references between the three input files.

    Args:
        model: Parsed ``perf/model.toml``.
        arch: Parsed ``perf/arch.toml``.
        kpis: Parsed ``perf/kpis.toml``, if KPIs are evaluated.
        point: A design point that overrides the KPI file's ``point``.

    Returns:
        The problems: unknown workloads or design point, and phases that do
        not resolve for the objective, its constraints and the KPIs.
    """
    objective = arch.objective
    found = [
        _reference_problem(
            model, objective.metric, objective.workload, objective.phase, "objective"
        )
    ]
    found += [
        _reference_problem(
            model,
            constraint.metric,
            constraint.workload or objective.workload,
            constraint.phase,
            f"objective.constraint[{index}]",
        )
        for index, constraint in enumerate(objective.constraints)
    ]
    found += _engine_problems(model, arch)
    if kpis is not None:
        chosen = point or kpis.point
        if chosen is None:
            found.append("kpis need a point: set point in perf/kpis.toml or pass --point")
        elif arch.point(chosen) is None:
            found.append(f"kpis point {chosen} is not a design point of perf/arch.toml")
        found += [
            _reference_problem(model, kpi.metric, kpi.workload, kpi.phase, f"kpi[{index}]")
            for index, kpi in enumerate(kpis.kpis)
        ]
    return tuple(problem for problem in found if problem)


# --------------------------------------------------------------------------
# Lint (hook 10) and edge
# --------------------------------------------------------------------------

#: Which parser checks which kind of input file.
PARSERS: Mapping[str, Any] = MappingProxyType(
    {"model": parse_model, "arch": parse_arch, "kpis": parse_kpis}
)
#: The kind of the three standard input files, by path.
NAMED_INPUTS: Mapping[str, str] = MappingProxyType(
    {"perf/model.toml": "model", "perf/arch.toml": "arch", "perf/kpis.toml": "kpis"}
)
_ARCH_KEYS = ("tech", "objective", "point", "sweep")


def input_kind(data: Mapping[str, Any]) -> str | None:
    """Classify parsed TOML as a performance input by its top-level keys.

    Args:
        data: Parsed TOML.

    Returns:
        ``kpis`` (a ``kpi`` array), ``model`` (``workload`` tables), ``arch``
        (``tech``, ``objective``, ``point`` or ``sweep``), or None.
    """
    if "kpi" in data:
        return "kpis"
    if "workload" in data:
        return "model"
    return "arch" if any(key in data for key in _ARCH_KEYS) else None


def lint_text(rel: str, text: str) -> tuple[str, ...]:
    """Check the text of one input file, for the ``npu-lint`` hook.

    Args:
        rel: Project-relative path. ``perf/model.toml``, ``perf/arch.toml`` and
            ``perf/kpis.toml`` use their own schema; any other ``perf/**.toml``
            (``perf/runs/`` excepted, such as ``perf/model-pilot.toml`` or
            ``perf/pilot/arch.toml``) is classified by :func:`input_kind`; other
            paths are not checked.
        text: The file's text.

    Returns:
        The problems (each naming its key path), or ``("not valid TOML: …",)``
        for a standard input file; empty when the file is fine, cannot be
        classified or is not an input file. A KPI file also reports every
        power, energy or TOPS/W KPI without a ``plane`` (:func:`plane_problems`).
    """
    if not _PERF_PATH.match(rel):
        return ()
    named = NAMED_INPUTS.get(rel)
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return (f"not valid TOML: {exc}",) if named else ()
    kind = named or input_kind(data)
    if kind is None:
        return ()
    try:
        parsed = PARSERS[kind](data)
    except InputError as exc:
        return exc.problems
    return plane_problems(parsed) if kind == "kpis" else ()


def read_toml(path: Path) -> dict[str, Any]:
    """Read and parse a TOML file.

    Args:
        path: The file.

    Returns:
        The parsed data.

    Raises:
        InputError: When the file is missing, unreadable or not valid TOML.
    """
    if not path.exists():
        raise InputError([f"{path} is missing"])
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise InputError([f"{path} is not valid TOML: {exc}"]) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError([f"{path} is unreadable: {exc}"]) from exc
