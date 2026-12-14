"""Tests for skills/benchmark-normalization/scripts/normalize.py.

Unit tests pin unit conversion, the per-watt / per-mm2 / per-dollar ratios,
utilisation, the decode bandwidth ceiling, scenario names and the Benchmark
table lint. Hypothesis properties pin round trips and linearity. Behavioural
tests run the CLI on the template shipped with the skill.
"""

from __future__ import annotations

import importlib.util
import math
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

REPO = Path(__file__).resolve().parents[2]
SKILL_DIR = REPO / "skills" / "benchmark-normalization"
SCRIPT = SKILL_DIR / "scripts" / "normalize.py"
TEMPLATE = SKILL_DIR / "templates" / "benchmarks.md"


def _load():
    """Load the script as a module without making skills/ a package."""
    spec = importlib.util.spec_from_file_location("npu_skill_normalize", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


nz = _load()

HEADER = (
    "| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized "
    "| Normalized unit | Source | Confidence |\n"
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
)
GOOD_ROW = (
    "| BM-01 | COMP-x | Vendor claim | Llama2-7B | n/a | n/a | 14 | tokens/s | 2.15 [A1] "
    "| tokens/J | [S1] | Medium |\n"
)
SOURCES = (
    "\n## Sources\n\n- [S1] Vendor, fact sheet, https://example.com (accessed 2026-12-13)\n"
    "\n## Assumptions\n\n- [A1] Normalized = Result / typical power from competitors.md.\n"
)


def doc(*rows):
    """Build a benchmarks document with the given rows and a Sources list."""
    return HEADER + "".join(rows) + SOURCES


# --- units -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "src", "dst", "expected"),
    [
        (2500, "mW", "W", 2.5),
        (1, "kW", "W", 1000),
        (250, "ms", "s", 0.25),
        (1.5, "TOPS", "GOPS", 1500),
        (100, "GB/s", "TB/s", 0.1),
        (1, "cm2", "mm2", 100),
        (5, "µs", "us", 5),
        (12, "tok/s", "tokens/s", 12),
        (40, "%", "ratio", 0.4),
        (500, "GOPS/W", "TOPS/W", 0.5),
    ],
)
def test_convert_known_units(value, src, dst, expected):
    assert nz.convert(value, src, dst) == pytest.approx(expected)


def test_convert_rejects_unknown_and_mismatched_units():
    with pytest.raises(nz.NormalizationError, match="unknown unit"):
        nz.convert(1, "furlongs", "W")
    with pytest.raises(nz.NormalizationError, match="cannot convert"):
        nz.convert(1, "W", "ms")


def test_canonical_unit_and_dimension():
    assert nz.canonical_unit(" mm² ") == "mm2"
    assert nz.dimension("tokens/s/W") == nz.dimension("tokens/J")


# --- ratios ------------------------------------------------------------------


def test_ratios_and_their_guards():
    assert nz.per_watt(14, 6.5) == pytest.approx(2.1538461)
    assert nz.tokens_per_joule(10, 2.5) == pytest.approx(4.0)
    assert nz.joules_per_token(2.5, 10) == pytest.approx(0.25)
    assert nz.per_mm2(40, 20) == pytest.approx(2.0)
    assert nz.per_dollar(40, 80) == pytest.approx(0.5)
    assert nz.tops_per_watt(20, 2.5) == pytest.approx(8.0)
    assert nz.inferences_per_s_per_w(300, 3) == pytest.approx(100)
    for bad in (0, -1, math.inf, math.nan):
        with pytest.raises(nz.NormalizationError):
            nz.ratio(1, bad)
    with pytest.raises(nz.NormalizationError):
        nz.ratio(math.nan, 1)


def test_utilisation_and_guards():
    assert nz.utilisation(10, 40) == pytest.approx(0.25)
    with pytest.raises(nz.NormalizationError):
        nz.utilisation(1, 0)
    with pytest.raises(nz.NormalizationError):
        nz.utilisation(-1, 10)


def test_llm_helpers():
    assert nz.tokens_per_s_from_tpot(40) == pytest.approx(25)
    assert nz.ops_per_token(8) == pytest.approx(16e9)
    assert nz.achieved_tops(10, 2) == pytest.approx(0.04)
    # 100 GB/s, 8B parameters at 4 bits: 4 GB per token -> 25 tokens/s.
    assert nz.decode_ceiling(100, 8, 4) == pytest.approx(25)
    with pytest.raises(nz.NormalizationError):
        nz.decode_ceiling(100, 0, 4)
    with pytest.raises(nz.NormalizationError):
        nz.tokens_per_s_from_tpot(0)
    with pytest.raises(nz.NormalizationError):
        nz.ops_per_token(-1)


# --- scenarios and result cells -------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "canonical"),
    [
        ("single-stream", "SingleStream"),
        ("Single Stream", "SingleStream"),
        ("multistream", "MultiStream"),
        ("OFFLINE", "Offline"),
        ("server", "Server"),
        ("Interactive", "Interactive"),
        ("n/a", "n/a"),
    ],
)
def test_canonical_scenario(raw, canonical):
    assert nz.canonical_scenario(raw) == canonical


def test_canonical_scenario_rejects_unknown():
    with pytest.raises(nz.NormalizationError):
        nz.canonical_scenario("batch")


def test_parse_result_cells():
    assert nz.parse_result("14") == ("", 14.0)
    assert nz.parse_result(">10") == (">", 10.0)
    assert nz.parse_result("< 1 [S2]") == ("<", 1.0)
    assert nz.parse_result("~2.5") == ("~", 2.5)
    assert nz.parse_result("n/a") is None
    assert nz.parse_result("fast") is None


# --- derive ------------------------------------------------------------------------


def names(derived):
    """Return metric name -> value for a derive() result."""
    return {d.name: d.value for d in derived}


def test_derive_tokens():
    got = names(
        nz.derive(14, "tokens/s", watts=6.5, area_mm2=7, price_usd=140, peak_tops=40, params_b=7)
    )
    assert got["tokens/J"] == pytest.approx(14 / 6.5)
    assert got["tokens/s/mm2"] == pytest.approx(2)
    assert got["tokens/s/USD"] == pytest.approx(0.1)
    assert got["achieved TOPS"] == pytest.approx(14 * 14e9 / 1e12)
    assert got["utilisation"] == pytest.approx(14 * 14e9 / 1e12 / 40)


def test_derive_samples_compute_and_latency():
    samples = names(nz.derive(300, "samples/s", watts=3))
    assert samples == {"inferences/s/W": pytest.approx(100)}
    compute = names(nz.derive(500, "GOPS", watts=2, area_mm2=1, price_usd=5, peak_tops=1))
    assert compute["TOPS"] == pytest.approx(0.5)
    assert compute["TOPS/W"] == pytest.approx(0.25)
    assert compute["utilisation"] == pytest.approx(0.5)
    assert set(compute) == {"TOPS", "TOPS/W", "TOPS/mm2", "TOPS/USD", "utilisation"}
    latency = names(nz.derive(0.5, "s", batch=4))
    assert latency == {"latency ms": pytest.approx(500), "samples/s": pytest.approx(8)}


def test_derive_rejects_unsupported_dimension():
    with pytest.raises(nz.NormalizationError, match="no derived metrics"):
        nz.derive(5, "W")


# --- vision, tiny ML and microcontroller units; baselines and speedup ---------------------


@pytest.mark.parametrize(
    ("value", "src", "dst", "expected"),
    [
        (1, "MHz", "kHz", 1000),
        (2, "GHz", "MHz", 2000),
        (500, "µA", "mA", 0.5),
        (2, "mA", "uA", 2000),
        (30, "fps", "frames/s", 30),
        (3.2, "CoreMark/MHz", "CoreMark/MHz", 3.2),
        (20, "µJ/inference", "mJ/inference", 0.02),
        (4, "x", "x", 4),
    ],
)
def test_convert_embedded_and_vision_units(value, src, dst, expected):
    assert nz.convert(value, src, dst) == pytest.approx(expected)


def test_new_units_share_the_expected_dimensions():
    assert nz.dimension("frames/s") == nz.dimension("inferences/s")
    assert nz.dimension("MB/s") == "bandwidth"
    assert nz.dimension("CoreMark") != nz.dimension("CoreMark/MHz")


def test_speedup_both_directions_and_guards():
    assert nz.speedup(30, 3) == pytest.approx(10)
    assert nz.speedup(0.5, 2.0, higher_is_better=False) == pytest.approx(4)
    with pytest.raises(nz.NormalizationError):
        nz.speedup(1, 0)
    with pytest.raises(nz.NormalizationError):
        nz.speedup(0, 2, higher_is_better=False)


def test_derive_speedup_coremark_and_energy_per_inference():
    assert names(nz.derive(30, "frames/s", baseline=3)) == {"speedup": pytest.approx(10)}
    assert names(nz.derive(10, "tokens/s", baseline=2)) == {"speedup": pytest.approx(5)}
    assert names(nz.derive(1, "TOPS", baseline=0.25))["speedup"] == pytest.approx(4)
    latency = names(nz.derive(2, "ms", watts=0.01, baseline=8))
    assert latency["uJ/inference"] == pytest.approx(20)
    assert latency["speedup"] == pytest.approx(4)
    core = names(nz.derive(3000, "CoreMark", clock_mhz=1000, watts=0.05))
    assert core == {"CoreMark/MHz": pytest.approx(3), "CoreMark/mW": pytest.approx(60)}
    assert names(nz.derive(3000, "CoreMark")) == {}


# --- lint --------------------------------------------------------------------------


def messages(findings, severity=None):
    """Join finding messages, optionally of one severity."""
    return "\n".join(f.message for f in findings if severity in (None, f.severity))


def test_lint_accepts_a_good_document():
    assert nz.lint(doc(GOOD_ROW)) == ()


def test_lint_requires_the_table():
    findings = nz.lint("# nothing\n")
    assert findings[0].severity == "error" and "no Benchmark table" in findings[0].message


def test_lint_reports_row_errors():
    bad = (
        "| BM-1 | Vendor | | Llama | INT8 | batch | fast | tokens/s | 3 [A7] | n/a | [S9] "
        "| Sure |\n"
        "| BM-1 | OURS | MLPerf Inference Edge | Llama | TBD | n/a | 5 | tokens/s | n/a | n/a "
        "| none | Low |\n"
    )
    errors = messages(nz.lint(doc(bad)), "error")
    for expected in (
        "ID 'BM-1'",
        "duplicate ID",
        "Product 'Vendor'",
        "blank cell",
        "Scenario 'batch'",
        "Result 'fast'",
        "Normalized unit",
        "[S9] is not listed",
        "[A7] is not listed",
        "Confidence 'Sure'",
        "placeholder",
        "MLPerf",
        "Source 'none'",
    ):
        assert expected in errors, expected


def test_lint_accepts_baselines_tiny_ml_and_microcontroller_rows():
    rows = (
        "| BM-10 | BASELINE-arm-cortex-a9 | CPU baseline: ResNet-18 | ResNet-18 | INT8 "
        "| SingleStream | 100 | ms | n/a | n/a | [S1] | Medium |\n"
        "| BM-11 | OURS | Target: speedup over CPU | ResNet-18 | INT8 | SingleStream | 10 | ms "
        "| 10 [A1] | x | [S1] | Low |\n"
        "| BM-12 | COMP-x | MLPerf Tiny keyword spotting | DS-CNN | INT8 | n/a | 2.5 | ms | n/a "
        "| n/a | [S1] | High |\n"
        "| BM-13 | COMP-x | MLPerf Tiny streaming wakeword | 1D DS-CNN | INT8 | Streaming | 40 "
        "| uJ/inference | n/a | n/a | [S1] | High |\n"
        "| BM-14 | COMP-y | MLPerf Client | Phi-4 Mini | INT4 | n/a | 20 | tokens/s | n/a | n/a "
        "| [S1] | High |\n"
        "| BM-15 | COMP-y | CoreMark | n/a | n/a | n/a | 3.2 | CoreMark/MHz | 64 [A1] "
        "| CoreMark/mW | [S1] | Medium |\n"
        "| BM-16 | COMP-y | Vendor claim: AES-GCM | n/a | n/a | n/a | 120 | MB/s | n/a | n/a "
        "| [S1] | Medium |\n"
        "| BM-17 | COMP-y | Vendor claim: sleep current | n/a | n/a | n/a | 1.5 | µA | n/a "
        "| n/a | [S1] | Medium |\n"
        "| BM-18 | BASELINE | CPU | n/a | n/a | n/a | 30 | fps | n/a | n/a | [S1] | Low |\n"
        "| BM-19 | COMP-y | Clock | n/a | n/a | n/a | 48 | MHz | n/a | n/a | [S1] | High |\n"
    )
    assert nz.lint(doc(rows)) == ()


def test_lint_flags_template_markers_in_cells():
    for marker in ("(EXAMPLE)", "(pilot, EXAMPLE)", "<model>", "(placeholder)", "{{x}}"):
        row = GOOD_ROW.replace("| Vendor claim |", f"| Vendor claim {marker} |")
        assert "template sample or placeholder" in messages(nz.lint(doc(row)), "error"), marker
    row = GOOD_ROW.replace("| Vendor claim |", "| example |")
    assert "template sample or placeholder" in messages(nz.lint(doc(row)), "error")


def test_lower_case_example_prose_and_quoted_vendor_wording_are_not_markers():
    """Aligned with lib/npu_harness/validators.py (examples-findings E3, C8)."""
    for text in ("product owner (example)", "an example workload", 'datasheet says "TBD"'):
        row = GOOD_ROW.replace("| Vendor claim |", f"| Vendor claim, {text} |")
        assert not [f for f in nz.lint(doc(row)) if f.severity == "error"], text
    row = GOOD_ROW.replace("| Vendor claim |", "| Vendor claim, \u201cTBD\u201d in the brief |")
    assert not [f for f in nz.lint(doc(row)) if f.severity == "error"]
    row = GOOD_ROW.replace("| Vendor claim |", "| Vendor claim TBD |")
    assert "placeholder" in messages(nz.lint(doc(row)), "error")


def test_lint_as_of_flags_late_sources():
    late = doc(GOOD_ROW).replace(
        "https://example.com (accessed", "2019-05-01, https://e.com (accessed"
    )
    assert "as-of date 2017-06-30" in messages(nz.lint(late, as_of="2017-06-30"), "warning")
    assert nz.lint(late) == ()
    assert nz.source_dated_after("- [S1] Vendor, 2018, https://x.com/2030/1", "2017-12-31")
    assert not nz.source_dated_after("- [S1] Vendor, 2017, https://x.com/2030/1", "2017-12-31")
    assert nz.as_of_from_state('{"as_of": "2017-06-30"}') == "2017-06-30"
    assert nz.as_of_from_state('{"as_of": 2017}') is None
    assert nz.as_of_from_state("not json") is None


def test_lint_warnings_for_hygiene():
    rows = (
        "| BM-02 | COMP-x | Vendor claim | M | n/a | n/a | >10 | tokens/s | 4 | tokens/J | [S1] "
        "| High |\n"
        "| BM-03 | COMP-x | Vendor claim | M | n/a | n/a | 3 | widgets/s | 1 [A1] | widgets/J "
        "| https://example.com | Low |\n"
    )
    findings = nz.lint(doc(rows))
    assert not [f for f in findings if f.severity == "error"]
    warnings = messages(findings, "warning")
    assert "bound" in warnings
    assert "[A#]" in warnings
    assert "unit 'widgets/s'" in warnings
    assert "unit 'widgets/J'" in warnings


# --- Hypothesis properties ------------------------------------------------------------

positive = st.floats(min_value=1e-6, max_value=1e9, allow_nan=False, allow_infinity=False)
DIMENSION_UNITS = {
    "power": ["uW", "mW", "W", "kW"],
    "time": ["us", "ms", "s"],
    "compute": ["GOPS", "TOPS", "POPS"],
    "bandwidth": ["MB/s", "GB/s", "TB/s"],
}
unit_pairs = st.sampled_from(list(DIMENSION_UNITS.values())).flatmap(
    lambda units: st.tuples(st.sampled_from(units), st.sampled_from(units))
)


@given(positive, unit_pairs)
def test_property_convert_round_trip(value, pair):
    src, dst = pair
    assert nz.convert(nz.convert(value, src, dst), dst, src) == pytest.approx(value, rel=1e-9)


@given(positive, st.floats(min_value=0.001, max_value=1000), unit_pairs)
def test_property_convert_is_linear(value, factor, pair):
    src, dst = pair
    scaled = nz.convert(value * factor, src, dst)
    assert scaled == pytest.approx(nz.convert(value, src, dst) * factor, rel=1e-9)


@given(positive, positive)
def test_property_per_watt_inverts(value, watts):
    assert nz.per_watt(value, watts) * watts == pytest.approx(value, rel=1e-9)
    assert nz.tokens_per_joule(value, watts) * nz.joules_per_token(watts, value) == pytest.approx(1)


@given(positive, positive)
def test_property_utilisation_bounds(a, b):
    achieved, peak = min(a, b), max(a, b)
    assert 0 < nz.utilisation(achieved, peak) <= 1


@given(positive, positive, st.sampled_from([2, 4, 8, 16]))
def test_property_ceiling_scales_with_bandwidth_and_inverse_bits(bw, params, bits):
    base = nz.decode_ceiling(bw, params, bits)
    assert nz.decode_ceiling(2 * bw, params, bits) == pytest.approx(2 * base)
    assert nz.decode_ceiling(bw, params, bits / 2) == pytest.approx(2 * base)


# --- behaviour: CLI on the shipped template -------------------------------------------


def unmarked(path):
    """Return a template's text with its sample markers and ``{{DOC_PREFIX}}`` filled in."""
    text = path.read_text(encoding="utf-8").replace(" (EXAMPLE)", "")
    return text.replace("{{DOC_PREFIX}}", "EDGE")


def test_cli_lint_flags_template_samples_and_passes_once_replaced(tmp_path, capsys):
    assert nz.main(["lint", str(TEMPLATE)]) == 1
    errors = [line for line in capsys.readouterr().out.splitlines() if line.startswith("error")]
    assert errors and all("template sample or placeholder" in line for line in errors)
    clean = tmp_path / "benchmarks.md"
    clean.write_text(unmarked(TEMPLATE), encoding="utf-8")
    assert nz.main(["lint", str(clean)]) == 0
    assert "ok" in capsys.readouterr().out


def test_cli_lint_reads_as_of_and_derive_takes_baseline(tmp_path, capsys):
    late = doc(GOOD_ROW).replace("https://example.com (accessed", "2019, https://e.com (accessed")
    path = tmp_path / "benchmarks.md"
    path.write_text(late, encoding="utf-8")
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text('{"as_of": "2017-06-30"}', encoding="utf-8")
    assert nz.main(["lint", str(path), "--project-dir", str(tmp_path)]) == 0
    assert "as-of date 2017-06-30" in capsys.readouterr().out
    assert nz.main(["lint", str(path), "--as-of", "2020-01-01"]) == 0
    assert "as-of" not in capsys.readouterr().out
    assert nz.main(["lint", str(path), "--as-of", "soon"]) == 2
    capsys.readouterr()
    args = ["derive", "--result", "3000", "--unit", "CoreMark", "--clock-mhz", "1000"]
    assert nz.main([*args, "--baseline", "1500"]) == 0
    out = capsys.readouterr().out
    assert "| CoreMark/MHz | 3 | CoreMark/MHz |" in out and "| speedup | 2 | x |" in out


def test_cli_lint_fails_and_reports(tmp_path, capsys):
    bad = tmp_path / "benchmarks.md"
    bad.write_text(doc(GOOD_ROW.replace("Medium", "Sure")), encoding="utf-8")
    assert nz.main(["lint", str(bad)]) == 1
    assert "error BM-01" in capsys.readouterr().out


def test_cli_lint_prints_warnings_but_passes(tmp_path, capsys):
    warn = tmp_path / "benchmarks.md"
    warn.write_text(doc(GOOD_ROW.replace("2.15 [A1]", "2.15")), encoding="utf-8")
    assert nz.main(["lint", str(warn)]) == 0
    assert "warning BM-01" in capsys.readouterr().out


def test_cli_convert_derive_ceiling(capsys):
    assert nz.main(["convert", "2500", "mW", "W"]) == 0
    assert capsys.readouterr().out.strip() == "2.5 W"
    assert nz.main(["derive", "--result", "14", "--unit", "tokens/s", "--watts", "6.5"]) == 0
    out = capsys.readouterr().out
    assert "| tokens/J | 2.154 | tokens/J |" in out
    assert nz.main(["ceiling", "--bandwidth-gb-s", "100", "--params-b", "8", "--bits", "4"]) == 0
    assert capsys.readouterr().out.startswith("25 tokens/s")


def test_cli_usage_errors(tmp_path, capsys):
    assert nz.main(["convert", "1", "W", "ms"]) == 2
    assert nz.main(["lint", str(tmp_path / "missing.md")]) == 2
    assert "error" in capsys.readouterr().err


def test_script_runs_as_a_subprocess():
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "convert", "1500", "µA", "mA"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "1.5 mA"


# --- coverage of optional inputs and ignored blocks -------------------------------------


def test_derive_with_partial_inputs():
    assert nz.derive(10, "tokens/s") == ()
    assert set(names(nz.derive(10, "tokens/s", params_b=1))) == {"achieved TOPS"}
    samples = names(nz.derive(300, "samples/s", area_mm2=3, price_usd=30))
    assert samples == {"inferences/s/mm2": pytest.approx(100), "inferences/s/USD": 10}
    assert set(names(nz.derive(1, "TOPS"))) == {"TOPS"}


def test_lint_ignores_fenced_and_commented_tables_and_other_tables():
    noise = (
        "| Other | Table |\n| --- | --- |\n| a | b |\n\n"
        "```text\n" + HEADER + "| BM-9 | bad |\n```\n\n"
        "<!--\n" + HEADER + "-->\n<!-- one-line comment -->\n\n"
    )
    assert nz.lint(noise + doc(GOOD_ROW)) == ()


def test_lint_rejects_non_numeric_normalized():
    errors = messages(nz.lint(doc(GOOD_ROW.replace("2.15 [A1]", "high [A1]"))), "error")
    assert "Normalized 'high [A1]' must be a number" in errors


# --- round-2 follow-ups: project sources, declared units, undated sources ----------------

OURS_ROW = (
    "| BM-20 | OURS | Target | ResNet-18 | INT8 | SingleStream | 10 | ms | n/a | n/a "
    "| WL-02, MR-003 | Low |\n"
)


def test_lint_accepts_project_ids_as_the_source_of_ours_rows():
    assert nz.lint(doc(OURS_ROW)) == ()
    assert nz.lint(doc(OURS_ROW.replace("WL-02, MR-003", "ADR-0001"))) == ()
    competitor = OURS_ROW.replace("| OURS |", "| COMP-x |")
    assert "Source 'WL-02, MR-003'" in messages(nz.lint(doc(competitor)), "error")


def test_lint_reads_units_declared_in_assumptions():
    row = (
        "| BM-21 | COMP-x | Vendor claim | M | n/a | n/a | 3 | widgets/s | 1 [A1] | widgets/J "
        "| [S1] | Low |\n"
    )
    declared = doc(row) + "- [A2] Units `widgets/s` and `widgets/J` count widgets.\n"
    assert nz.lint(declared) == ()
    assert nz.declared_units(declared) == frozenset({"widgets/s", "widgets/J"})
    assert "widgets/s" in messages(nz.lint(doc(row)), "warning")


AS_OF_SOURCES = (
    "\n## Sources\n\n"
    "- [S1] `docs/business/workload-catalogue.md` (WL-02), revised 2026-12-14\n"
    "- [S2] Vendor, product page, https://e.com/2030/x, accessed 2026-12-14\n"
    "- [S3] Vendor, brief, retrieved on 14 December 2026\n"
    "- [S4] ./notes/bench.md 2030-01-01\n"
    "- [S5] Vendor, datasheet, 2016 (accessed 2026-12-14)\n"
    "\n## Assumptions\n\n- [A1] Normalized inputs.\n"
)


def test_as_of_skips_project_files_and_access_dates_and_reports_undated_once():
    rows = "".join(
        GOOD_ROW.replace("BM-01", f"BM-0{n}").replace("[S1]", tag)
        for n, tag in enumerate(("[S1]", "[S2]", "[S3], [S2]", "[S4]", "[S5]"), start=1)
    )
    findings = nz.lint(HEADER + rows + AS_OF_SOURCES, as_of="2017-06-30")
    assert not [f for f in findings if f.severity == "error"]
    warnings = [f for f in findings if f.severity == "warning"]
    assert len(warnings) == 1 and warnings[0].row_id == "-"
    assert "undated sources" in warnings[0].message
    assert "[S2], [S3]" in warnings[0].message
    assert nz.source_status("- [S9] x, 2018", "2017-12-31") == "after"
    assert nz.source_status("- [S9] x, 2017", "2017-12-31") == "ok"
    assert nz.source_status("- [S9] `docs/x.md` 2030-01-01", "2017-12-31") == "project"


# --- update 1: ADAS pixel rates and versioning tables ------------------------------------


def test_pixel_rate_units_for_isp_throughput():
    assert nz.convert(1.2, "GP/s", "MP/s") == pytest.approx(1200)
    assert nz.dimension("Mpixel/s") == "pixel_rate"


def test_lint_ignores_document_control_and_revision_tables():
    control = (
        "# Benchmarks\n\n| Document | Version | Status | Date | Owner |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| EDGE-PR-BENCHMARKS | 0.1 | Draft | 2026-12-14 | competitive-analyst |\n\n"
    )
    history = (
        "\n## Revision history\n\n| Version | Date | Author | Change |\n| --- | --- | --- | --- |\n"
        "| 0.1 | 2026-12-14 | competitive-analyst | First draft |\n"
    )
    assert nz.lint(control + doc(GOOD_ROW) + history) == ()


# --- examples-findings E8, I12, C11, E11: undated marker, vision units, scaling -------------


def test_an_explicit_undated_marker_silences_the_undated_warning():
    sources = AS_OF_SOURCES.replace(
        "- [S3] Vendor, brief, retrieved on", "- [S3] Vendor, brief, undated, retrieved on"
    )
    rows = "".join(
        GOOD_ROW.replace("BM-01", f"BM-0{n}").replace("[S1]", tag)
        for n, tag in enumerate(("[S2]", "[S3]"), start=1)
    )
    warnings = [f for f in nz.lint(HEADER + rows + sources, as_of="2026-12-14") if f.row_id == "-"]
    assert len(warnings) == 1 and "[S2]" in warnings[0].message
    assert "[S3]" not in warnings[0].message and "write undated" in warnings[0].message
    assert nz.source_status("- [S9] x, undated, https://e.com/2030", "2017-12-31") == "declared"


@pytest.mark.parametrize(
    ("unit", "dimension"),
    [
        ("MP/s", "pixel_rate"),
        ("MPixel/s", "pixel_rate"),
        ("Mpixel/s", "pixel_rate"),
        ("Mpx/s", "pixel_rate"),
        ("streams", "stream_count"),
        ("MP/s/W", "pixel_efficiency"),
    ],
)
def test_vision_and_encoder_units(unit, dimension):
    assert nz.dimension(unit) == dimension


def test_pixel_rate_from_resolution_frame_rate_and_streams():
    assert nz.pixel_rate(3840, 2160, 30) == pytest.approx(248.832)
    assert nz.pixel_rate(1920, 1080, 30, streams=2) == pytest.approx(124.416)
    with pytest.raises(nz.NormalizationError):
        nz.pixel_rate(0, 1080, 30)
    with pytest.raises(nz.NormalizationError):
        nz.pixel_rate(1920, 1080, 30, streams=0)


def test_derive_pixel_rate_per_watt_and_area():
    derived = {d.name: d for d in nz.derive(248.832, "MP/s", watts=2.0, area_mm2=10.0)}
    assert derived["MP/s/W"].value == pytest.approx(124.416)
    assert derived["MP/s/mm2"].value == pytest.approx(24.8832)
    assert nz.derive(248.832, "MP/s") == ()


def test_scale_to_a_reference_model_size():
    value, formula = nz.scale_result(20.0, from_size=8.0, to_size=3.0)
    assert value == pytest.approx(53.333, rel=1e-4)
    assert "8 / 3" in formula
    value, formula = nz.scale_result(20.0, from_size=8.0, to_size=3.0, from_bits=4, to_bits=8)
    assert value == pytest.approx(26.667, rel=1e-4)
    assert "bits" in formula
    with pytest.raises(nz.NormalizationError):
        nz.scale_result(20.0, from_size=0, to_size=3.0)
    with pytest.raises(nz.NormalizationError):
        nz.scale_result(20.0, from_size=8.0, to_size=3.0, from_bits=4)


def test_cli_pixel_rate_and_scale(capsys):
    assert nz.main(["pixel-rate", "--width", "3840", "--height", "2160", "--fps", "30"]) == 0
    assert "248.8 MP/s" in capsys.readouterr().out
    assert (
        nz.main(
            ["scale", "--result", "20", "--unit", "tokens/s", "--from-size", "8", "--to-size", "3"]
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "53.33 tokens/s" in out and "3-equivalent" in out
    assert (
        nz.main(
            [
                "scale",
                "--result",
                "20",
                "--unit",
                "tokens/s",
                "--from-size",
                "8",
                "--to-size",
                "3",
                "--from-bits",
                "4",
            ]
        )
        == 2
    )


@given(
    st.floats(min_value=0.01, max_value=1e4),
    st.floats(min_value=0.1, max_value=100),
    st.floats(min_value=0.1, max_value=100),
)
def test_property_scaling_there_and_back_is_the_identity(result, a, b):
    there, _ = nz.scale_result(result, from_size=a, to_size=b)
    back, _ = nz.scale_result(there, from_size=b, to_size=a)
    assert back == pytest.approx(result, rel=1e-9)
