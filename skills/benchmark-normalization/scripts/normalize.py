#!/usr/bin/env python3
"""Benchmark normalisation: units, derived metrics and a Benchmark-table lint.

Puts MLPerf results and vendor claims on one basis so that
``docs/product-research/competition/benchmarks.md`` compares like with like:

* unit conversion within a dimension (power, energy, time, compute rate,
  bandwidth, area, token and sample rates, efficiencies);
* derived metrics: tokens/J, inferences/s/W, TOPS/W, per mm2, per dollar,
  utilisation = achieved / peak, achieved TOPS from tokens/s (about 2 x N
  operations per generated token for an N-parameter decoder);
* the decode ceiling: tokens/s <= memory bandwidth / weight bytes per token;
* vision, tiny ML and microcontroller units (frames/s, uJ/inference,
  CoreMark/MHz, uA, MHz) and speedup (``x``) over a ``BASELINE`` row;
* camera units: pixel rate (MP/s, also written Mpixel/s or MPixel/s) from
  width x height x frames/s x streams, encoder ``streams``, MP/s/W;
* model-size scaling: a result on one model size restated at a reference
  size (for example 3B-equivalent tokens/s), first order;
* in ``lint``, template sample text and (with an as-of date) sources dated
  after the project's concept date;
* MLPerf scenario names normalised to SingleStream, MultiStream, Offline,
  Server or Interactive (``n/a`` for claims that name none);
* ``lint``: checks the Benchmark machine table (contract section 4) for row
  IDs, products, scenarios, numeric results, units, tags and confidence.

Standard library only (Python >= 3.11). Pure functions do the work; ``main``
and ``_read`` are the only I/O.

Example:
    python3 normalize.py convert 2500 mW W
    python3 normalize.py derive --result 14 --unit tokens/s --watts 6.5
    python3 normalize.py ceiling --bandwidth-gb-s 100 --params-b 8 --bits 4
    python3 normalize.py pixel-rate --width 3840 --height 2160 --fps 30 --streams 1
    python3 normalize.py scale --result 20 --unit tokens/s --from-size 8 --to-size 3
    python3 normalize.py lint docs/product-research/competition/benchmarks.md
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

#: Unit -> (dimension, factor to the dimension's base unit).
UNITS: Mapping[str, tuple[str, float]] = MappingProxyType(
    {
        # power, base W
        "uW": ("power", 1e-6),
        "mW": ("power", 1e-3),
        "W": ("power", 1.0),
        "kW": ("power", 1e3),
        # energy, base J
        "uJ": ("energy", 1e-6),
        "mJ": ("energy", 1e-3),
        "J": ("energy", 1.0),
        # time, base s
        "us": ("time", 1e-6),
        "ms": ("time", 1e-3),
        "s": ("time", 1.0),
        # compute rate, base ops/s (TOPS and TFLOPS share the base)
        "GOPS": ("compute", 1e9),
        "TOPS": ("compute", 1e12),
        "POPS": ("compute", 1e15),
        "TFLOPS": ("compute", 1e12),
        "PFLOPS": ("compute", 1e15),
        # bandwidth, base bytes/s (decimal prefixes, as vendors quote them)
        "MB/s": ("bandwidth", 1e6),
        "GB/s": ("bandwidth", 1e9),
        "TB/s": ("bandwidth", 1e12),
        # area, base mm2
        "um2": ("area", 1e-6),
        "mm2": ("area", 1.0),
        "cm2": ("area", 100.0),
        # cost
        "USD": ("cost", 1.0),
        # rates
        "tokens/s": ("token_rate", 1.0),
        "samples/s": ("sample_rate", 1.0),
        "inferences/s": ("sample_rate", 1.0),
        "queries/s": ("sample_rate", 1.0),
        # efficiencies and densities
        "tokens/J": ("token_efficiency", 1.0),
        "tokens/s/W": ("token_efficiency", 1.0),
        "inferences/s/W": ("sample_efficiency", 1.0),
        "samples/J": ("sample_efficiency", 1.0),
        "TOPS/W": ("compute_efficiency", 1.0),
        "GOPS/W": ("compute_efficiency", 1e-3),
        "tokens/s/mm2": ("token_density", 1.0),
        "inferences/s/mm2": ("sample_density", 1.0),
        "TOPS/mm2": ("compute_density", 1.0),
        "tokens/s/USD": ("token_value", 1.0),
        "inferences/s/USD": ("sample_value", 1.0),
        "TOPS/USD": ("compute_value", 1.0),
        # dimensionless
        "ratio": ("ratio", 1.0),
        "%": ("ratio", 0.01),
        "x": ("speedup", 1.0),
        # camera, ISP and video-encoder throughput (vision SoCs)
        "MP/s": ("pixel_rate", 1e6),
        "GP/s": ("pixel_rate", 1e9),
        "MP/s/W": ("pixel_efficiency", 1.0),
        "MP/s/mm2": ("pixel_density", 1.0),
        "streams": ("stream_count", 1.0),
        # vision and tiny ML
        "frames/s": ("sample_rate", 1.0),
        "uJ/inference": ("energy_per_inference", 1e-6),
        "mJ/inference": ("energy_per_inference", 1e-3),
        "J/inference": ("energy_per_inference", 1.0),
        # microcontrollers and secure elements
        "CoreMark": ("coremark", 1.0),
        "CoreMark/MHz": ("coremark_per_mhz", 1.0),
        "CoreMark/mW": ("coremark_efficiency", 1.0),
        "uA": ("current", 1e-6),
        "mA": ("current", 1e-3),
        "A": ("current", 1.0),
        "Hz": ("frequency", 1.0),
        "kHz": ("frequency", 1e3),
        "MHz": ("frequency", 1e6),
        "GHz": ("frequency", 1e9),
    }
)

#: Spelling variants accepted on input.
ALIASES: Mapping[str, str] = MappingProxyType(
    {
        "µW": "uW",
        "μW": "uW",
        "µJ": "uJ",
        "μJ": "uJ",
        "µs": "us",
        "μs": "us",
        "sec": "s",
        "msec": "ms",
        "mm²": "mm2",
        "µm²": "um2",
        "um²": "um2",
        "cm²": "cm2",
        "tok/s": "tokens/s",
        "token/s": "tokens/s",
        "tokens/sec": "tokens/s",
        "tok/J": "tokens/J",
        "QPS": "queries/s",
        "IPS": "inferences/s",
        "$": "USD",
        "fps": "frames/s",
        "Mpixel/s": "MP/s",
        "MPixel/s": "MP/s",
        "Mpx/s": "MP/s",
        "MPix/s": "MP/s",
        "Gpixel/s": "GP/s",
        "GPixel/s": "GP/s",
        "stream": "streams",
        "FPS": "frames/s",
        "µA": "uA",
        "μA": "uA",
        "µJ/inference": "uJ/inference",
        "μJ/inference": "uJ/inference",
        "×": "x",
    }
)

#: Canonical scenario names: MLPerf Inference names plus MLPerf Tiny's
#: Streaming; ``n/a`` covers claims and suites that name none.
SCENARIOS: tuple[str, ...] = (
    "SingleStream",
    "MultiStream",
    "Offline",
    "Server",
    "Interactive",
    "Streaming",
)
LEVELS: tuple[str, ...] = ("High", "Medium", "Low")
#: Operations per parameter per generated token (multiply + add), decoder only.
OPS_PER_PARAM_PER_TOKEN = 2

BENCHMARK_HEADER = (
    "ID",
    "Product",
    "Benchmark",
    "Model",
    "Precision",
    "Scenario",
    "Result",
    "Unit",
    "Normalized",
    "Normalized unit",
    "Source",
    "Confidence",
)

_BM_ID = re.compile(r"^BM-\d{2,}$")
_PRODUCT = re.compile(r"^(?:(?:COMP|BASELINE)-[a-z0-9]+(?:-[a-z0-9]+)*|OURS|BASELINE)$")
#: Template sample and placeholder markers that must not survive into a project file.
#: Upper-case EXAMPLE only (as in lib/npu_harness/validators.py): lower-case
#: "(example)" is prose, such as an author cell "product owner (example)".
_MARKERS = (
    re.compile(r"(?<![\w])EXAMPLE(?![\w])"),
    re.compile(r"\(placeholder\)", re.IGNORECASE),
    re.compile(r"\{\{"),
    re.compile(r"<[A-Za-z][^<>\n]*>"),
)
_ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
_ACCESSED = re.compile(
    r"\b(?:accessed|retrieved|visited|fetched)\b(?:\s+on)?[\s:]*[^,;()\[\]]*?\d{4}(?:-\d{2}-\d{2})?",
    re.IGNORECASE,
)
_LOCAL_PATH = re.compile(r"(?:^|[\s`(\[])(?:\.{1,2}/|docs/)[\w./-]+")
#: Explicit marker for a page that carries no publication date.
_UNDATED = re.compile(r"\bundated\b", re.IGNORECASE)
_PROJECT_REF = re.compile(r"\b(?:WL|MR|ADR)-\d+\b")
_RESULT = re.compile(r"^\s*(<=|>=|≤|≥|<|>|~|≈)?\s*(\d+(?:\.\d+)?)\s*((?:\[[SA]\d+\][,\s]*)*)$")
_TAG = re.compile(r"\[([SA]\d+)\]")
_URL = re.compile(r"https?://\S+")
_PLACEHOLDER = re.compile(r"\b(?:TBD|TBC|TODO|XXX)\b|^\s*\?\s*$", re.IGNORECASE)
#: Quoted text (vendor wording such as a datasheet's "TBD") is not our placeholder; a
#: straight quote opens only after a non-word character (mirrors lib/npu_harness/validators.py).
_QUOTED = re.compile(r"(?<![\w\"])\"(?=\S)[^\"\n]*?(?<=\S)\"(?!\w)|\u201c[^\u201d\n]*\u201d")
_LIST_TAG = re.compile(r"^\s*(?:[-*+]|\d+\.)?\s*\[([SA]\d+)\]")
_ALIGN = re.compile(r"^:?-+:?$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")


class NormalizationError(ValueError):
    """Raised for unknown units, impossible conversions or invalid inputs."""


@dataclass(frozen=True)
class Derived:
    """One derived metric.

    Attributes:
        name: Metric name, for example ``tokens/J``.
        value: The value.
        unit: Unit of the value.
        formula: How it was computed, for the ``[A#]`` note.
    """

    name: str
    value: float
    unit: str
    formula: str


@dataclass(frozen=True)
class Finding:
    """One lint finding.

    Attributes:
        severity: ``error`` (blocks) or ``warning`` (review).
        row_id: Row ID, or ``-`` for document-level findings.
        message: What is wrong and how to fix it.
    """

    severity: str
    row_id: str
    message: str


# --- Units ---------------------------------------------------------------------------


def canonical_unit(unit: str) -> str:
    """Return the canonical spelling of a unit.

    Args:
        unit: A unit, for example ``"mm²"`` or ``"tok/s"``.

    Returns:
        The key used in :data:`UNITS`.

    Raises:
        NormalizationError: When the unit is unknown.
    """
    name = ALIASES.get(unit.strip(), unit.strip())
    if name not in UNITS:
        raise NormalizationError(f"unknown unit {unit!r}")
    return name


def dimension(unit: str) -> str:
    """Return the physical dimension of a unit.

    Args:
        unit: A known unit.

    Returns:
        The dimension name, for example ``power``.
    """
    return UNITS[canonical_unit(unit)][0]


def convert(value: float, from_unit: str, to_unit: str) -> float:
    """Convert a value between two units of the same dimension.

    Args:
        value: The value in ``from_unit``.
        from_unit: Source unit.
        to_unit: Target unit.

    Returns:
        The value in ``to_unit``.

    Raises:
        NormalizationError: On unknown units or different dimensions.
    """
    src_dim, src_factor = UNITS[canonical_unit(from_unit)]
    dst_dim, dst_factor = UNITS[canonical_unit(to_unit)]
    if src_dim != dst_dim:
        raise NormalizationError(f"cannot convert {from_unit} ({src_dim}) to {to_unit} ({dst_dim})")
    return value * src_factor / dst_factor


# --- Ratios --------------------------------------------------------------------------


def ratio(numerator: float, denominator: float) -> float:
    """Divide two finite numbers with a positive denominator.

    Args:
        numerator: Finite value.
        denominator: Finite, strictly positive value.

    Returns:
        ``numerator / denominator``.

    Raises:
        NormalizationError: On a non-finite input or a denominator <= 0.
    """
    if not math.isfinite(numerator) or not math.isfinite(denominator) or denominator <= 0:
        raise NormalizationError(f"invalid ratio {numerator!r} / {denominator!r}")
    return numerator / denominator


def per_watt(value: float, watts: float) -> float:
    """Return ``value`` per watt (for example tokens/s/W, which is tokens/J)."""
    return ratio(value, watts)


def per_mm2(value: float, area_mm2: float) -> float:
    """Return ``value`` per square millimetre of die area."""
    return ratio(value, area_mm2)


def per_dollar(value: float, usd: float) -> float:
    """Return ``value`` per US dollar of unit price."""
    return ratio(value, usd)


def tokens_per_joule(tokens_per_s: float, watts: float) -> float:
    """Return tokens/J from decode throughput and power at that workload."""
    return ratio(tokens_per_s, watts)


def joules_per_token(watts: float, tokens_per_s: float) -> float:
    """Return J/token, the inverse of :func:`tokens_per_joule`."""
    return ratio(watts, tokens_per_s)


def tops_per_watt(tops: float, watts: float) -> float:
    """Return TOPS/W."""
    return ratio(tops, watts)


def inferences_per_s_per_w(inferences_per_s: float, watts: float) -> float:
    """Return inferences/s/W (equal to inferences per joule)."""
    return ratio(inferences_per_s, watts)


def utilisation(achieved: float, peak: float) -> float:
    """Return achieved / peak (1.0 means the peak was reached).

    Args:
        achieved: Achieved rate (same unit as ``peak``), >= 0.
        peak: Peak rate, > 0.

    Returns:
        The utilisation ratio; above 1 signals inconsistent inputs.

    Raises:
        NormalizationError: On a negative achieved or non-positive peak.
    """
    if achieved < 0:
        raise NormalizationError("achieved must be >= 0")
    return ratio(achieved, peak)


# --- LLM helpers ---------------------------------------------------------------------


def speedup(value: float, baseline: float, higher_is_better: bool = True) -> float:
    """Return how many times better ``value`` is than a baseline result.

    Args:
        value: The product's result.
        baseline: The baseline's result in the same unit and basis.
        higher_is_better: True for rates (value / baseline), False for
            latency or energy (baseline / value).

    Returns:
        The speedup (``x``).

    Raises:
        NormalizationError: On a non-positive divisor.
    """
    return ratio(value, baseline) if higher_is_better else ratio(baseline, value)


def pixel_rate(width: int, height: int, fps: float, streams: int = 1) -> float:
    """Return a camera, ISP or encoder throughput in MP/s.

    ``4KP30`` is 3840 x 2160 x 30 = 248.8 MP/s; two 1080p30 streams are
    124.4 MP/s. Use it to put "4K30", "5MP@30" and "2 x 1080p30" on one basis.

    Args:
        width: Pixels per line, > 0.
        height: Lines per frame, > 0.
        fps: Frames per second per stream, > 0.
        streams: Number of concurrent streams, >= 1.

    Returns:
        Megapixels per second (1e6 pixels/s).

    Raises:
        NormalizationError: On a non-positive dimension, rate or stream count.
    """
    if min(width, height, fps) <= 0 or streams < 1:
        raise NormalizationError("width, height and fps must be > 0 and streams >= 1")
    return width * height * fps * streams / 1e6


def scale_result(
    result: float,
    *,
    from_size: float,
    to_size: float,
    from_bits: float | None = None,
    to_bits: float | None = None,
) -> tuple[float, str]:
    """Restate a rate measured on one model size at a reference size (first order).

    Work per token (about 2 x parameters) and bytes per token (parameters x
    bits / 8) both scale linearly with model size, so a rate scales by
    ``from_size / to_size``; for vision, use GOPs per frame as the size. When
    the stored precision differs too (memory-bound decode), the rate also
    scales by ``from_bits / to_bits``. Attention over long contexts, KV-cache
    traffic, batch effects and fixed overheads are ignored, so the result is
    an estimate: tag it with an ``[A#]`` that states the method.

    Args:
        result: The measured rate (tokens/s, frames/s).
        from_size: Size of the measured model (billions of parameters, or
            GOPs per frame), > 0.
        to_size: Reference size in the same unit, > 0.
        from_bits: Stored bits per weight of the measured run (optional).
        to_bits: Stored bits per weight at the reference (with ``from_bits``).

    Returns:
        ``(scaled rate, formula)``.

    Raises:
        NormalizationError: On a non-positive size or only one of the bit widths.
    """
    if min(from_size, to_size) <= 0:
        raise NormalizationError("model sizes must be > 0")
    if (from_bits is None) != (to_bits is None):
        raise NormalizationError("give both from_bits and to_bits, or neither")
    factor = ratio(from_size, to_size)
    formula = f"result x {from_size:g} / {to_size:g} (model size)"
    if from_bits is not None and to_bits is not None:
        factor *= ratio(from_bits, to_bits)
        formula += f" x {from_bits:g} / {to_bits:g} (bits per weight)"
    return result * factor, formula


def tokens_per_s_from_tpot(tpot_ms: float) -> float:
    """Return per-user decode tokens/s from time per output token (ms)."""
    return ratio(1000.0, tpot_ms)


def ops_per_token(params_b: float) -> float:
    """Return about 2 x N operations per generated token for N parameters.

    Args:
        params_b: Parameters in billions, > 0.

    Returns:
        Operations per token (attention-score terms ignored).

    Raises:
        NormalizationError: When ``params_b`` is not positive.
    """
    if params_b <= 0:
        raise NormalizationError("params_b must be > 0")
    return OPS_PER_PARAM_PER_TOKEN * params_b * 1e9


def achieved_tops(tokens_per_s: float, params_b: float) -> float:
    """Return the dense TOPS a decode rate implies (2 x N ops per token)."""
    return tokens_per_s * ops_per_token(params_b) / 1e12


def decode_ceiling(bandwidth_gb_s: float, params_b: float, bits_per_weight: float) -> float:
    """Return the bandwidth bound on batch-1 decode tokens/s.

    Each token reads every weight once: tokens/s <= bandwidth / weight bytes.
    KV-cache and activation traffic make the real ceiling lower.

    Args:
        bandwidth_gb_s: Memory bandwidth in GB/s (decimal).
        params_b: Parameters in billions.
        bits_per_weight: Stored bits per weight (4 for INT4).

    Returns:
        Upper bound on tokens/s.

    Raises:
        NormalizationError: When any input is not positive.
    """
    if min(bandwidth_gb_s, params_b, bits_per_weight) <= 0:
        raise NormalizationError("bandwidth, parameters and bits must all be > 0")
    return ratio(bandwidth_gb_s * 1e9, params_b * 1e9 * bits_per_weight / 8)


# --- Scenario and result cells ------------------------------------------------------------


def canonical_scenario(name: str) -> str:
    """Normalise a scenario name.

    Args:
        name: For example ``single-stream``, ``OFFLINE`` or ``n/a``.

    Returns:
        One of :data:`SCENARIOS`, or ``n/a``.

    Raises:
        NormalizationError: When the name is not a known scenario.
    """
    key = re.sub(r"[\s_-]", "", name).casefold()
    if key == "n/a":
        return "n/a"
    for scenario in SCENARIOS:
        if scenario.casefold() == key:
            return scenario
    raise NormalizationError(f"unknown scenario {name!r}; use one of {', '.join(SCENARIOS)}, n/a")


def parse_result(cell: str) -> tuple[str, float] | None:
    """Parse a Result cell such as ``14``, ``>10`` or ``< 1 [S2]``.

    Args:
        cell: Cell text.

    Returns:
        ``(comparator, value)`` with comparator ``""`` for a plain value, or
        None when the cell is not a number.
    """
    match = _RESULT.match(cell)
    if not match:
        return None
    return match.group(1) or "", float(match.group(2))


# --- Derived metrics -------------------------------------------------------------------------


def derive(
    result: float,
    unit: str,
    *,
    watts: float | None = None,
    area_mm2: float | None = None,
    price_usd: float | None = None,
    peak_tops: float | None = None,
    params_b: float | None = None,
    batch: int = 1,
    baseline: float | None = None,
    clock_mhz: float | None = None,
) -> tuple[Derived, ...]:
    """Derive the comparison metrics a result supports.

    Args:
        result: The measured or claimed value.
        unit: Its unit (token, sample or frame rate, compute rate, pixel
            rate, time or CoreMark score).
        watts: Power at that workload, if known.
        area_mm2: Die area, if known.
        price_usd: Unit price, if known.
        peak_tops: Peak dense TOPS at the same precision, if known.
        params_b: Model parameters in billions (token rates only).
        batch: Samples per query for latency results.
        baseline: The baseline product's result in the same unit (for
            example a CPU), for a speedup in ``x``.
        clock_mhz: Clock for a CoreMark score, giving CoreMark/MHz.

    Returns:
        The derived metrics that the given inputs allow.

    Raises:
        NormalizationError: For a unit with no derived metrics.
    """
    name = canonical_unit(unit)
    dim = UNITS[name][0]
    out: list[Derived] = []

    def add(metric: str, value: float, metric_unit: str, formula: str) -> None:
        out.append(Derived(metric, value, metric_unit, formula))

    if dim == "token_rate":
        if watts is not None:
            add("tokens/J", tokens_per_joule(result, watts), "tokens/J", "result / watts")
        if area_mm2 is not None:
            add("tokens/s/mm2", per_mm2(result, area_mm2), "tokens/s/mm2", "result / area")
        if price_usd is not None:
            add("tokens/s/USD", per_dollar(result, price_usd), "tokens/s/USD", "result / price")
        if params_b is not None:
            tops = achieved_tops(result, params_b)
            add("achieved TOPS", tops, "TOPS", "result x 2 x params / 1e12")
            if peak_tops is not None:
                add("utilisation", utilisation(tops, peak_tops), "ratio", "achieved / peak")
    elif dim == "sample_rate":
        if watts is not None:
            add(
                "inferences/s/W",
                inferences_per_s_per_w(result, watts),
                "inferences/s/W",
                "result / watts",
            )
        if area_mm2 is not None:
            add("inferences/s/mm2", per_mm2(result, area_mm2), "inferences/s/mm2", "result / area")
        if price_usd is not None:
            add(
                "inferences/s/USD",
                per_dollar(result, price_usd),
                "inferences/s/USD",
                "result / price",
            )
    elif dim == "compute":
        tops = convert(result, name, "TOPS")
        add("TOPS", tops, "TOPS", f"{name} -> TOPS")
        if watts is not None:
            add("TOPS/W", tops_per_watt(tops, watts), "TOPS/W", "TOPS / watts")
        if area_mm2 is not None:
            add("TOPS/mm2", per_mm2(tops, area_mm2), "TOPS/mm2", "TOPS / area")
        if price_usd is not None:
            add("TOPS/USD", per_dollar(tops, price_usd), "TOPS/USD", "TOPS / price")
        if peak_tops is not None:
            add("utilisation", utilisation(tops, peak_tops), "ratio", "achieved / peak")
    elif dim == "time":
        seconds = convert(result, name, "s")
        add("latency ms", seconds * 1e3, "ms", f"{name} -> ms")
        add("samples/s", ratio(batch, seconds), "samples/s", "batch / latency (back-to-back)")
        if watts is not None:
            energy = ratio(watts * seconds * 1e6, batch)
            add("uJ/inference", energy, "uJ/inference", "watts x latency / batch")
    elif dim == "pixel_rate":
        mps = convert(result, name, "MP/s")
        if watts is not None:
            add("MP/s/W", ratio(mps, watts), "MP/s/W", "MP/s / watts")
        if area_mm2 is not None:
            add("MP/s/mm2", per_mm2(mps, area_mm2), "MP/s/mm2", "MP/s / area")
    elif dim == "coremark":
        if clock_mhz is not None:
            add("CoreMark/MHz", ratio(result, clock_mhz), "CoreMark/MHz", "result / clock")
        if watts is not None:
            add("CoreMark/mW", ratio(result, watts * 1e3), "CoreMark/mW", "result / milliwatts")
    else:
        raise NormalizationError(f"no derived metrics for {name} ({dim})")
    if baseline is not None:
        lower_is_better = dim == "time"
        value = speedup(result, baseline, higher_is_better=not lower_is_better)
        formula = "baseline / result" if lower_is_better else "result / baseline"
        add("speedup", value, "x", formula)
    return tuple(out)


# --- Markdown parsing (self-contained; mirrors lib/npu_harness/tables.py) ------------------


def _split_row(line: str) -> tuple[str, ...]:
    """Split one pipe-table row into trimmed cells (an escaped pipe is literal)."""
    body = line.strip()
    cells = body.replace("\\|", "\x00").split("|")
    if body.startswith("|"):
        cells = cells[1:]
    if body.endswith("|") and cells:
        cells = cells[:-1]
    return tuple(cell.replace("\x00", "|").strip() for cell in cells)


def _masked_lines(text: str) -> tuple[str, ...]:
    """Blank fenced code and HTML comment lines, keeping line numbers."""
    masked: list[str] = []
    fence: str | None = None
    in_comment = False
    for line in text.splitlines():
        if fence is not None:
            stripped = line.strip()
            if stripped.startswith(fence) and set(stripped) == {fence[0]}:
                fence = None
            masked.append("")
        elif in_comment:
            in_comment = "-->" not in line
            masked.append("")
        elif opening := _FENCE.match(line):
            fence = opening.group(1)
            masked.append("")
        elif line.lstrip().startswith("<!--"):
            in_comment = "-->" not in line.split("<!--", 1)[1]
            masked.append("")
        else:
            masked.append(line)
    return tuple(masked)


def _rows_with_header(text: str, header: tuple[str, ...]) -> tuple[tuple[str, ...], ...] | None:
    """Return the concatenated body rows of tables with ``header``, or None."""
    lines = _masked_lines(text)
    rows: list[tuple[str, ...]] = []
    found = False
    index = 0
    while index < len(lines) - 1:
        cells = _split_row(lines[index]) if "|" in lines[index] else ()
        delimiter = _split_row(lines[index + 1])
        is_table = (
            cells and len(delimiter) == len(cells) and all(_ALIGN.match(c) for c in delimiter)
        )
        if not is_table:
            index += 1
            continue
        cursor = index + 2
        while cursor < len(lines) and lines[cursor].strip() and "|" in lines[cursor]:
            if cells == header:
                row = _split_row(lines[cursor])
                rows.append((row + ("",) * len(header))[: len(header)])
            cursor += 1
        found = found or cells == header
        index = cursor
    return tuple(rows) if found else None


def section_items(text: str, section: str) -> dict[str, str]:
    """Return the ``[S#]``/``[A#]`` list items of a section, by tag.

    Args:
        text: The Markdown document.
        section: Heading text without the hashes, for example ``Sources``.

    Returns:
        Tag (such as ``S1``) to the full list-item line.
    """
    items: dict[str, str] = {}
    inside = False
    for line in _masked_lines(text):
        heading = _HEADING.match(line)
        if heading:
            inside = heading.group(2) == section
            continue
        match = _LIST_TAG.match(line) if inside else None
        if match:
            items[match.group(1)] = line
    return items


def defined_tags(text: str, section: str) -> frozenset[str]:
    """Return the ``[S#]``/``[A#]`` tags that start list items in a section.

    Args:
        text: The Markdown document.
        section: Heading text without the hashes, for example ``Sources``.

    Returns:
        Tags such as ``S1`` defined in that section.
    """
    return frozenset(section_items(text, section))


def source_status(item: str, as_of: str) -> str:
    """Classify a source list item against the as-of date.

    A project file (a ``docs/`` or relative path, no URL) is never dated
    against ``as_of``. URLs and access notes (``accessed``, ``retrieved``,
    ``visited``, ``fetched`` and the date after them) are ignored, so an
    access date is never read as a publication date.

    Args:
        item: One ``## Sources`` list item.
        as_of: Concept date, ``YYYY-MM-DD``.

    Returns:
        ``project``, ``after`` (an ISO date after ``as_of`` or a year after
        its year), ``ok`` (dated on or before), ``declared`` (no date, but
        the item says ``undated``, so the author checked) or ``undated``.
    """
    if not _URL.search(item) and _LOCAL_PATH.search(item):
        return "project"
    text = _ACCESSED.sub(" ", _URL.sub(" ", item))
    dates = _ISO_DATE.findall(text)
    years = _YEAR.findall(_ISO_DATE.sub(" ", text))
    if any(date > as_of for date in dates) or any(year > as_of[:4] for year in years):
        return "after"
    if dates or years:
        return "ok"
    return "declared" if _UNDATED.search(text) else "undated"


def source_dated_after(item: str, as_of: str) -> bool:
    """Tell whether a source list item postdates the as-of date.

    Args:
        item: One ``## Sources`` list item.
        as_of: Concept date, ``YYYY-MM-DD``.

    Returns:
        True when :func:`source_status` is ``after``.
    """
    return source_status(item, as_of) == "after"


def undated_finding(
    cited: Sequence[str], sources: Mapping[str, str], as_of: str
) -> tuple[Finding, ...]:
    """Return one warning listing cited sources without a publication date.

    Args:
        cited: Tags (``S1``) cited in the table's Source cells.
        sources: ``## Sources`` items by tag.
        as_of: Concept date, ``YYYY-MM-DD``.

    Returns:
        A single document-level warning, or nothing.
    """
    undated = sorted(
        {t for t in cited if t in sources and source_status(sources[t], as_of) == "undated"},
        key=lambda tag: int(tag[1:]),
    )
    if not undated:
        return ()
    listed = ", ".join(f"[{tag}]" for tag in undated)
    message = (
        f"undated sources cannot be checked against the as-of date {as_of}: {listed}; "
        "add their publication dates, or write undated in the source item when the page "
        "carries none"
    )
    return (Finding("warning", "-", message),)


def declared_units(text: str) -> frozenset[str]:
    """Return the units declared in ``## Assumptions``.

    An assumption item that mentions "unit" declares every back-ticked token
    in it, for example ``- [A2] Unit `widgets/s` counts widgets.``

    Args:
        text: The Markdown document.

    Returns:
        The declared unit spellings.
    """
    return frozenset(
        token
        for item in section_items(text, "Assumptions").values()
        if "unit" in item.casefold()
        for token in re.findall(r"`([^`]+)`", item)
    )


def as_of_from_state(state_json: str) -> str | None:
    """Read ``as_of`` (``YYYY-MM-DD``) from ``.npu/state.json`` text.

    Args:
        state_json: The file's text.

    Returns:
        The concept date, or None when absent, malformed or unreadable.
    """
    try:
        state = json.loads(state_json)
    except json.JSONDecodeError:
        return None
    value = state.get("as_of") if isinstance(state, dict) else None
    return value if isinstance(value, str) and _ISO_DATE.fullmatch(value) else None


# --- Lint ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Context:
    """Document-wide inputs to the row checks.

    Attributes:
        sources: ``## Sources`` items by tag.
        assumptions: Tags listed in ``## Assumptions``.
        units: Units declared in ``## Assumptions``.
        as_of: Concept date, or None.
    """

    sources: Mapping[str, str]
    assumptions: frozenset[str]
    units: frozenset[str]
    as_of: str | None


def _row_findings(row: tuple[str, ...], ctx: _Context) -> list[Finding]:
    """Check one Benchmark row (no cross-row checks)."""
    sources, assumptions, as_of = ctx.sources, ctx.assumptions, ctx.as_of
    cell = dict(zip(BENCHMARK_HEADER, row, strict=True))
    rid = cell["ID"] or "-"
    errors: list[str] = []
    warnings: list[str] = []
    errors.extend(
        f"blank cell in column {c!r} (write n/a)" for c in BENCHMARK_HEADER if not cell[c]
    )
    errors.extend(
        f"placeholder in column {c!r}"
        for c in BENCHMARK_HEADER
        if _PLACEHOLDER.search(_QUOTED.sub(" ", cell[c]))
    )
    errors.extend(
        f"template sample or placeholder text in column {c!r}: replace it"
        for c in BENCHMARK_HEADER
        if any(p.search(cell[c]) for p in _MARKERS) or cell[c].casefold() == "example"
    )
    if not _BM_ID.match(cell["ID"]):
        errors.append(f"ID {cell['ID']!r} must look like BM-01")
    if not _PRODUCT.match(cell["Product"]):
        errors.append(f"Product {cell['Product']!r} must be a COMP- ID, OURS or BASELINE")
    try:
        scenario = canonical_scenario(cell["Scenario"]) if cell["Scenario"] else "n/a"
    except NormalizationError:
        errors.append(f"Scenario {cell['Scenario']!r} must be one of {', '.join(SCENARIOS)}, n/a")
        scenario = "n/a"
    if "mlperf inference" in cell["Benchmark"].casefold() and scenario == "n/a":
        errors.append("MLPerf Inference results must name the scenario")
    if as_of:
        warnings.extend(
            f"[{tag}] is dated after the as-of date {as_of}: use a result published by then"
            for tag in sorted(set(_TAG.findall(cell["Source"])))
            if tag in sources and source_dated_after(sources[tag], as_of)
        )
    result = parse_result(cell["Result"])
    if result is None:
        errors.append(f"Result {cell['Result']!r} must be a number (optionally <, >, ~)")
    elif result[0] and cell["Confidence"] == "High":
        warnings.append("a bound (<, >, ~) is a claim, not a measurement; use Medium or Low")
    for column in ("Unit", "Normalized unit"):
        value = cell[column]
        known = ALIASES.get(value, value) in UNITS or value in ctx.units
        if value and value != "n/a" and not known:
            warnings.append(f"unit {value!r} is outside the vocabulary; define it in Assumptions")
    normalized = cell["Normalized"]
    if normalized and normalized != "n/a":
        if parse_result(normalized) is None:
            errors.append(f"Normalized {normalized!r} must be a number or n/a")
        if cell["Normalized unit"] in ("", "n/a"):
            errors.append("Normalized unit is required when Normalized is a number")
        if not _TAG.search(normalized):
            warnings.append("Normalized is derived: tag it with the [A#] that states its inputs")
    source = cell["Source"]
    project_ref = cell["Product"] == "OURS" and _PROJECT_REF.search(source)
    if source and not (_URL.search(source) or _TAG.search(source) or project_ref):
        errors.append(
            f"Source {source!r} must be a URL or [S#] tag (OURS rows may cite WL-, MR- or ADR- IDs)"
        )
    for tag in sorted(set(_TAG.findall(" ".join(row)))):
        listed = sources if tag.startswith("S") else assumptions
        if tag not in listed:
            section = "Sources" if tag.startswith("S") else "Assumptions"
            errors.append(f"[{tag}] is not listed in ## {section}")
    if cell["Confidence"] not in LEVELS:
        errors.append(f"Confidence {cell['Confidence']!r} must be High, Medium or Low")
    return [Finding("error", rid, m) for m in errors] + [
        Finding("warning", rid, m) for m in warnings
    ]


def lint(text: str, as_of: str | None = None) -> tuple[Finding, ...]:
    """Check the Benchmark machine table of ``benchmarks.md``.

    Args:
        text: The benchmarks document.
        as_of: The project's concept date (``YYYY-MM-DD``); when given, rows
            citing sources dated later get a warning.

    Returns:
        Findings, errors first per row; empty when the table is clean.
    """
    rows = _rows_with_header(text, BENCHMARK_HEADER)
    if rows is None:
        return (Finding("error", "-", "no Benchmark table with the contract header"),)
    ctx = _Context(
        sources=section_items(text, "Sources"),
        assumptions=defined_tags(text, "Assumptions"),
        units=declared_units(text),
        as_of=as_of,
    )
    findings: list[Finding] = []
    seen: set[str] = set()
    for row in rows:
        if row[0] in seen:
            findings.append(Finding("error", row[0], f"duplicate ID {row[0]!r}"))
        seen.add(row[0])
        findings.extend(_row_findings(row, ctx))
    if as_of:
        cited = [tag for row in rows for tag in _TAG.findall(row[BENCHMARK_HEADER.index("Source")])]
        findings.extend(undated_finding(cited, ctx.sources, as_of))
    return tuple(findings)


# --- CLI -------------------------------------------------------------------------------------


def _read(path: str) -> str:
    """Read a UTF-8 text file."""
    return Path(path).read_text(encoding="utf-8")


def _parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    conv = sub.add_parser("convert", help="convert VALUE from one unit to another")
    conv.add_argument("value", type=float)
    conv.add_argument("from_unit")
    conv.add_argument("to_unit")
    der = sub.add_parser("derive", help="derived metrics for one result")
    der.add_argument("--result", type=float, required=True)
    der.add_argument("--unit", required=True)
    der.add_argument("--watts", type=float)
    der.add_argument("--area-mm2", type=float)
    der.add_argument("--price-usd", type=float)
    der.add_argument("--peak-tops", type=float)
    der.add_argument("--params-b", type=float, help="model parameters in billions")
    der.add_argument("--batch", type=int, default=1)
    der.add_argument("--baseline", type=float, help="baseline result in the same unit (speedup)")
    der.add_argument("--clock-mhz", type=float, help="clock for a CoreMark score")
    ceil = sub.add_parser("ceiling", help="bandwidth bound on batch-1 decode tokens/s")
    ceil.add_argument("--bandwidth-gb-s", type=float, required=True)
    ceil.add_argument("--params-b", type=float, required=True)
    ceil.add_argument("--bits", type=float, required=True, help="stored bits per weight")
    pix = sub.add_parser("pixel-rate", help="MP/s from width x height x fps x streams")
    pix.add_argument("--width", type=int, required=True)
    pix.add_argument("--height", type=int, required=True)
    pix.add_argument("--fps", type=float, required=True)
    pix.add_argument("--streams", type=int, default=1)
    scl = sub.add_parser("scale", help="restate a rate at a reference model size")
    scl.add_argument("--result", type=float, required=True)
    scl.add_argument("--unit", required=True, help="unit of the rate, e.g. tokens/s or frames/s")
    scl.add_argument("--from-size", type=float, required=True, help="measured model size")
    scl.add_argument("--to-size", type=float, required=True, help="reference model size")
    scl.add_argument("--from-bits", type=float, help="stored bits per weight, measured run")
    scl.add_argument("--to-bits", type=float, help="stored bits per weight, reference")
    lnt = sub.add_parser("lint", help="check the Benchmark table of benchmarks.md")
    lnt.add_argument("path")
    lnt.add_argument("--as-of", help="concept date YYYY-MM-DD (default: as_of in .npu/state.json)")
    lnt.add_argument("--project-dir", default=".", help="project root holding .npu/")
    return parser


def _as_of(args: argparse.Namespace) -> str | None:
    """Resolve the as-of date from ``--as-of`` or the project state file."""
    if args.as_of is not None:
        if not _ISO_DATE.fullmatch(args.as_of):
            raise NormalizationError(f"--as-of must be YYYY-MM-DD, got {args.as_of!r}")
        return args.as_of
    state = Path(args.project_dir) / ".npu" / "state.json"
    return as_of_from_state(_read(str(state))) if state.is_file() else None


def _run(args: argparse.Namespace) -> int:
    """Execute a parsed command; may raise NormalizationError or OSError."""
    if args.command == "convert":
        value = convert(args.value, args.from_unit, args.to_unit)
        print(f"{value:.6g} {canonical_unit(args.to_unit)}")
        return 0
    if args.command == "derive":
        derived = derive(
            args.result,
            args.unit,
            watts=args.watts,
            area_mm2=args.area_mm2,
            price_usd=args.price_usd,
            peak_tops=args.peak_tops,
            params_b=args.params_b,
            batch=args.batch,
            baseline=args.baseline,
            clock_mhz=args.clock_mhz,
        )
        print("| Metric | Value | Unit | Formula |\n| --- | --- | --- | --- |")
        print("\n".join(f"| {d.name} | {d.value:.4g} | {d.unit} | {d.formula} |" for d in derived))
        return 0
    if args.command == "ceiling":
        bound = decode_ceiling(args.bandwidth_gb_s, args.params_b, args.bits)
        note = "upper bound: bandwidth / weight bytes per token; KV cache ignored"
        print(f"{bound:.4g} tokens/s ({note})")
        return 0
    if args.command == "pixel-rate":
        rate = pixel_rate(args.width, args.height, args.fps, args.streams)
        print(f"{rate:.4g} MP/s (width x height x fps x streams / 1e6)")
        return 0
    if args.command == "scale":
        value, formula = scale_result(
            args.result,
            from_size=args.from_size,
            to_size=args.to_size,
            from_bits=args.from_bits,
            to_bits=args.to_bits,
        )
        unit = canonical_unit(args.unit)
        print(f"{value:.4g} {unit}, {args.to_size:g}-equivalent ({formula}; first order)")
        return 0
    findings = lint(_read(args.path), _as_of(args))
    for f in findings:
        print(f"{f.severity} {f.row_id}: {f.message}")
    errors = sum(f.severity == "error" for f in findings)
    print(f"failed: {errors} error(s)" if errors else "ok: Benchmark table is clean")
    return 1 if errors else 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI.

    Args:
        argv: Arguments without the program name; ``sys.argv[1:]`` if None.

    Returns:
        0 on success, 1 when lint finds errors, 2 on a usage or input error.
    """
    args = _parser().parse_args(argv)
    try:
        return _run(args)
    except (NormalizationError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
