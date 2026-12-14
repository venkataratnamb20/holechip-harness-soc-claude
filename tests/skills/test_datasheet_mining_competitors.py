"""Tests for skills/datasheet-mining/scripts/competitors.py.

Unit tests pin COMP- ID slugs, peak-TOPS arithmetic, power units and the
Competitor table lint (sources, confidence, n/a, duplicates, claims hygiene).
Hypothesis properties pin ID shape, slug idempotence and linearity of the
TOPS formula. Behavioural tests run the CLI on the template shipped with the
skill.
"""

from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

REPO = Path(__file__).resolve().parents[2]
SKILL_DIR = REPO / "skills" / "datasheet-mining"
SCRIPT = SKILL_DIR / "scripts" / "competitors.py"
TEMPLATE = SKILL_DIR / "templates" / "competitors.md"


def _load():
    """Load the script as a module without making skills/ a package."""
    spec = importlib.util.spec_from_file_location("npu_skill_competitors", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


cm = _load()

HEADER = (
    "| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W "
    "| Memory | Interfaces | Software | Source | Confidence |\n"
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
)
GOOD = (
    "| COMP-acme-n1 | Acme | N1 | Edge | n/a | 20 | INT8 | 2.5 typ | 8.0 [A1] | LPDDR4 "
    "| PCIe Gen3 x4 | SDK | [S1] | Medium |\n"
)
TAIL = (
    "\n## Sources\n\n- [S1] Acme, N1 product page, https://example.com (accessed 2026-12-13)\n"
    "\n## Assumptions\n\n- [A1] TOPS/W = Peak TOPS / typical power.\n"
)


def doc(*rows):
    """Build a competitors document with the given rows."""
    return HEADER + "".join(rows) + TAIL


def messages(findings, severity=None):
    """Join finding messages, optionally of one severity."""
    return "\n".join(f.message for f in findings if severity in (None, f.severity))


# --- IDs, arithmetic, units -----------------------------------------------------


@pytest.mark.parametrize(
    ("vendor", "product", "expected"),
    [
        ("Hailo", "Hailo-10H", "COMP-hailo-10h"),
        ("NXP", "Ara240", "COMP-nxp-ara240"),
        ("Arm", "Ethos-U85", "COMP-arm-ethos-u85"),
        ("Google", "Coral Edge TPU", "COMP-google-coral-edge-tpu"),
        ("Ceva", "NeuPro-M (NPM18)", "COMP-ceva-neupro-m"),
        ("Arm", "Ethos-U85 (2048 MACs)", "COMP-arm-ethos-u85"),
        ("Café Chips", "Éclair", "COMP-cafe-chips-eclair"),
        ("Hailo", "Hailo", "COMP-hailo"),
    ],
)
def test_comp_id(vendor, product, expected):
    assert cm.comp_id(vendor, product) == expected


def test_comp_id_rejects_empty_slug():
    with pytest.raises(cm.MiningError):
        cm.comp_id("!!!", "???")


def test_peak_tops_and_guards():
    assert cm.peak_tops(4096, 1.0) == pytest.approx(8.192)
    assert cm.peak_tops(256, 1.0, ops_per_mac=2) == pytest.approx(0.512)
    with pytest.raises(cm.MiningError):
        cm.peak_tops(0, 1.0)
    with pytest.raises(cm.MiningError):
        cm.peak_tops(1, 1.0, ops_per_mac=0)


@pytest.mark.parametrize(
    ("value", "unit", "watts"),
    [(2500, "mW", 2.5), (2.5, "W", 2.5), (300, "uW", 3e-4), (1, "kW", 1e3)],
)
def test_to_watts(value, unit, watts):
    assert cm.to_watts(value, unit) == pytest.approx(watts)


def test_to_watts_rejects_unknown_unit():
    with pytest.raises(cm.MiningError):
        cm.to_watts(1, "hp")


def test_leading_number():
    assert cm.leading_number("2.5 typ") == 2.5
    assert cm.leading_number("8.0 [A1]") == 8.0
    assert cm.leading_number("20") == 20.0
    assert cm.leading_number("n/a") is None
    assert cm.leading_number("up to 80") is None


# --- lint ----------------------------------------------------------------------------


def test_lint_accepts_good_rows():
    assert cm.lint(doc(GOOD)) == ()


def test_lint_requires_table():
    assert "no Competitor table" in messages(cm.lint("# x\n"))


def test_lint_reports_errors():
    rows = (
        "| comp-bad | Acme | N2 | | n/a | lots | INT8 | 2 | n/a | n/a | n/a | n/a | none | Sure |\n"
        "| COMP-acme-n1 | Acme | N1 | Edge | TBD | 1 | INT8 | 1 | n/a | n/a | n/a | n/a | [S7] "
        "| Low |\n"
        "| COMP-acme-n1b | ACME | n1 | Edge | n/a | 1 | INT8 | 1 | 1 [A9] | n/a | n/a | n/a "
        "| https://e.com | Low |\n"
        "| COMP-short | Acme |\n"
    )
    errors = messages(cm.lint(doc(GOOD, rows)), "error")
    for expected in (
        "ID 'comp-bad'",
        "blank cell",
        "Peak TOPS 'lots'",
        "Source 'none'",
        "Confidence 'Sure'",
        "duplicate ID 'COMP-acme-n1'",
        "placeholder",
        "[S7] is not listed",
        "[A9] is not listed",
        "duplicate product",
        "has 2 cells",
    ):
        assert expected in errors, expected


def test_lint_hygiene_warnings():
    rows = (
        "| COMP-acme-n3 | Acme | N3 | Edge | n/a | 40 | n/a | 2 | 40 [A1] | n/a | n/a | n/a "
        "| [S1] | Medium |\n"
        "| COMP-acme-n4 | Acme | N4 | Edge | n/a | 100 | INT8 sparse | n/a | n/a | n/a | n/a | n/a "
        "| [S1] | High |\n"
        "| COMP-other | Acme | N5 | Edge | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | [S1] "
        "| Low |\n"
    )
    findings = cm.lint(doc(rows))
    assert not [f for f in findings if f.severity == "error"]
    warnings = messages(findings, "warning")
    assert "differs from Peak TOPS / Power" in warnings
    assert "without a precision" in warnings
    assert "marketing figure" in warnings
    assert "expected COMP-acme-n5" in warnings


# --- Hypothesis properties -------------------------------------------------------------

names = st.text(min_size=1, max_size=30)


@given(names, names)
def test_property_comp_id_shape(vendor, product):
    try:
        value = cm.comp_id(vendor, product)
    except cm.MiningError:
        return
    assert re.fullmatch(r"COMP-[a-z0-9]+(?:-[a-z0-9]+)*", value)


@given(st.from_regex(r"[a-z][a-z0-9]{0,8}", fullmatch=True), names)
def test_property_comp_id_is_stable_under_its_own_slug(vendor, product):
    try:
        first = cm.comp_id(vendor, product)
    except cm.MiningError:
        return
    # Feeding an ID's own slug back in as the product returns the same ID.
    assert cm.comp_id(vendor, first.removeprefix("COMP-")) == first


@given(
    st.integers(min_value=1, max_value=1 << 20),
    st.floats(min_value=0.01, max_value=5),
    st.integers(min_value=1, max_value=8),
)
def test_property_peak_tops_is_linear(macs, ghz, factor):
    base = cm.peak_tops(macs, ghz)
    assert cm.peak_tops(macs * factor, ghz) == pytest.approx(base * factor)
    assert cm.peak_tops(macs, ghz * factor) == pytest.approx(base * factor)


# --- behaviour: CLI on the shipped template -----------------------------------------------


def unmarked(path):
    """Return a template's text with its sample markers and ``{{DOC_PREFIX}}`` filled in."""
    text = path.read_text(encoding="utf-8").replace(" (EXAMPLE)", "")
    return text.replace("{{DOC_PREFIX}}", "EDGE")


def test_cli_lint_flags_template_samples_and_passes_once_replaced(tmp_path, capsys):
    assert cm.main(["lint", str(TEMPLATE)]) == 1
    errors = [line for line in capsys.readouterr().out.splitlines() if line.startswith("error")]
    assert errors and all("template sample or placeholder" in line for line in errors)
    clean = tmp_path / "competitors.md"
    clean.write_text(unmarked(TEMPLATE), encoding="utf-8")
    assert cm.main(["lint", str(clean)]) == 0
    assert "ok" in capsys.readouterr().out


def test_lint_flags_every_marker_kind_in_table_cells():
    for marker in ("(EXAMPLE)", "(pilot, EXAMPLE)", "<vendor>", "(placeholder)", "{{x}}"):
        row = GOOD.replace("| Edge |", f"| Edge {marker} |")
        assert "template sample or placeholder" in messages(cm.lint(doc(row)), "error"), marker
    row = GOOD.replace("| Edge |", "| example |")
    assert "template sample or placeholder" in messages(cm.lint(doc(row)), "error")


def test_lint_accepts_configuration_in_product_and_optional_id_suffix():
    rows = (
        "| COMP-acme-n9 | Acme | N9 (256 MACs) | IP | n/a | n/a | n/a | n/a | n/a | n/a | n/a "
        "| n/a | [S1] | Low |\n"
        "| COMP-acme-n9-2048 | Acme | N9 (2048 MACs) | IP | n/a | n/a | n/a | n/a | n/a | n/a "
        "| n/a | n/a | [S1] | Low |\n"
        "| COMP-acme-other | Acme | N9 (4096 MACs) | IP | n/a | n/a | n/a | n/a | n/a | n/a "
        "| n/a | n/a | [S1] | Low |\n"
    )
    findings = cm.lint(doc(rows))
    assert not [f for f in findings if f.severity == "error"]
    assert [f.row_id for f in findings] == ["COMP-acme-other"]
    assert "expected COMP-acme-n9" in findings[0].message


def test_as_of_flags_sources_dated_after_the_concept_date():
    tail = (
        "\n## Sources\n\n"
        "- [S1] Acme, brief, 2016, https://example.com/2026/06/x (accessed 2026-12-13)\n"
        "- [S2] Acme, press release, 2018-03-01, https://example.com\n"
        "- [S3] Acme, datasheet, 2019, https://example.com\n"
        "\n## Assumptions\n\n- [A1] TOPS/W = Peak TOPS / typical power.\n"
    )
    second = (
        GOOD.replace("COMP-acme-n1", "COMP-acme-n2")
        .replace("| N1 |", "| N2 |")
        .replace("[S1]", "[S2], [S3]")
    )
    text = HEADER + GOOD + second + tail
    warnings = messages(cm.lint(text, as_of="2017-06-30"), "warning")
    assert "[S2] is dated after the as-of date 2017-06-30" in warnings
    assert "[S3] is dated after" in warnings
    assert "[S1]" not in warnings
    assert not [f for f in cm.lint(text) if "as-of" in f.message]
    assert cm.source_dated_after("- [S9] x, 2017-06-30, y", "2017-06-30") is False


def test_as_of_from_state_and_cli(tmp_path, capsys):
    assert cm.as_of_from_state('{"as_of": "2017-06-30"}') == "2017-06-30"
    assert cm.as_of_from_state('{"as_of": "June 2017"}') is None
    assert cm.as_of_from_state('{"as_of": null}') is None
    assert cm.as_of_from_state("[1, 2]") is None
    assert cm.as_of_from_state("{broken") is None
    late = doc(GOOD).replace(
        "https://example.com (accessed", "2025-01-01, https://example.com (accessed"
    )
    path = tmp_path / "competitors.md"
    path.write_text(late, encoding="utf-8")
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text('{"as_of": "2017-06-30"}', encoding="utf-8")
    assert cm.main(["lint", str(path), "--project-dir", str(tmp_path)]) == 0
    assert "as-of date 2017-06-30" in capsys.readouterr().out
    assert cm.main(["lint", str(path), "--as-of", "2030-01-01"]) == 0
    assert "as-of" not in capsys.readouterr().out
    assert cm.main(["lint", str(path), "--as-of", "2017"]) == 2


def test_cli_lint_fails(tmp_path, capsys):
    bad = tmp_path / "competitors.md"
    bad.write_text(doc(GOOD.replace("Medium", "Sure")), encoding="utf-8")
    assert cm.main(["lint", str(bad)]) == 1
    assert "error COMP-acme-n1" in capsys.readouterr().out


def test_cli_lint_warning_only(tmp_path, capsys):
    warn = tmp_path / "competitors.md"
    warn.write_text(doc(GOOD.replace("| INT8 |", "| n/a |")), encoding="utf-8")
    assert cm.main(["lint", str(warn)]) == 0
    assert "warning COMP-acme-n1" in capsys.readouterr().out


def test_cli_id_tops_watts(capsys):
    assert cm.main(["id", "Hailo", "Hailo-10H"]) == 0
    assert capsys.readouterr().out.strip() == "COMP-hailo-10h"
    assert cm.main(["tops", "--macs", "4096", "--clock-ghz", "1"]) == 0
    assert capsys.readouterr().out.startswith("8.192 TOPS")
    assert cm.main(["watts", "2500", "mW"]) == 0
    assert capsys.readouterr().out.strip() == "2.5 W"


def test_cli_usage_errors(tmp_path, capsys):
    assert cm.main(["id", "!!", "??"]) == 2
    assert cm.main(["lint", str(tmp_path / "missing.md")]) == 2
    assert "error" in capsys.readouterr().err


def test_script_runs_as_a_subprocess():
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "id", "Arm", "Ethos-U85 (256 MACs)"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "COMP-arm-ethos-u85"


# --- coverage of ignored blocks and unsluggable names ------------------------------------


def test_lint_ignores_fenced_commented_and_other_tables():
    noise = (
        "| Other | Table |\n| --- | --- |\n| a | b |\n\n"
        "~~~\n" + HEADER + "| COMP-x | bad |\n~~~\n\n"
        "<!--\n" + HEADER + "-->\n<!-- one-line comment -->\n\n"
    )
    assert cm.lint(noise + doc(GOOD)) == ()


def test_lint_tolerates_vendor_and_product_without_letters():
    row = (
        "| COMP-unknown | — | — | Edge | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | [S1] "
        "| Low |\n"
    )
    findings = cm.lint(doc(row, row.replace("COMP-unknown", "COMP-unknown-2")))
    assert not [f for f in findings if f.severity == "error"]
    assert not [f for f in findings if "expected" in f.message]


# --- round-2 follow-up: access dates are not publication dates ---------------------------


def test_as_of_ignores_access_dates_and_reports_undated_sources_once():
    tail = (
        "\n## Sources\n\n"
        "- [S1] Acme, product page, https://e.com/2030/x, accessed 2026-12-14\n"
        "- [S2] Acme, brief, retrieved on 14 December 2026\n"
        "- [S3] `docs/research/acme.md`, 2030-01-01\n"
        "- [S4] Acme, datasheet, 2016 (accessed 2026-12-14)\n"
        "\n## Assumptions\n\n- [A1] TOPS/W = Peak TOPS / typical power.\n"
    )
    rows = "".join(
        GOOD.replace("COMP-acme-n1", f"COMP-acme-n{n}")
        .replace("| N1 |", f"| N{n} |")
        .replace("[S1]", tag)
        for n, tag in enumerate(("[S1]", "[S2], [S1]", "[S3]", "[S4]"), start=1)
    )
    findings = cm.lint(HEADER + rows + tail, as_of="2017-06-30")
    warnings = [f for f in findings if f.severity == "warning"]
    assert len(warnings) == 1 and warnings[0].row_id == "-"
    assert "undated sources" in warnings[0].message and "[S1], [S2]" in warnings[0].message
    assert cm.source_status("- [S9] x, retrieved 2026-12-14", "2017-06-30") == "undated"
    assert cm.source_status("- [S9] ../notes.md, 2030", "2017-06-30") == "project"


# --- update 1: versioning tables -----------------------------------------------------------


def test_lint_ignores_document_control_and_revision_tables():
    control = (
        "# Competitors\n\n| Document | Version | Status | Date | Owner |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| EDGE-PR-COMPETITORS | 0.1 | Draft | 2026-12-14 | competitive-analyst |\n\n"
    )
    history = (
        "\n## Revision history\n\n| Version | Date | Author | Change |\n| --- | --- | --- | --- |\n"
        "| 0.1 | 2026-12-14 | competitive-analyst | First draft |\n"
    )
    assert cm.lint(control + doc(GOOD) + history) == ()


# --- examples-findings A8, E8, I12: undated marker and normalised IDs ---------------------


def test_an_explicit_undated_marker_silences_the_undated_warning():
    tail = (
        "\n## Sources\n\n"
        "- [S1] Acme, product page, undated, https://e.com/x (accessed 2026-12-14)\n"
        "- [S2] Acme, brief, retrieved 2026-12-14\n"
        "\n## Assumptions\n\n- [A1] TOPS/W = Peak TOPS / typical power.\n"
    )
    rows = GOOD + GOOD.replace("COMP-acme-n1", "COMP-acme-n2").replace("| N1 |", "| N2 |").replace(
        "[S1]", "[S2]"
    )
    warnings = [f for f in cm.lint(HEADER + rows + tail, as_of="2026-12-14") if f.row_id == "-"]
    assert len(warnings) == 1
    assert "[S2]" in warnings[0].message and "[S1]" not in warnings[0].message
    assert "write undated" in warnings[0].message
    assert cm.source_status("- [S1] x, Undated, https://e.com/2030", "2017-06-30") == "declared"
    assert cm.source_status("- [S1] x, undated (2016 footer)", "2017-06-30") == "ok"
    assert cm.source_status("- [S1] x, undated (2019 footer)", "2017-06-30") == "after"


@pytest.mark.parametrize(
    ("cell_id", "vendor", "product"),
    [
        ("COMP-texas-instruments-tda4vm", "Texas Instruments", "TDA4VM-Q1"),
        ("COMP-texas-instruments-tda4vm-q1", "Texas Instruments", "TDA4VM-Q1"),
        ("COMP-renesas-rcar-v3m", "Renesas", "R-Car V3M"),
        ("COMP-renesas-r-car-v3m", "Renesas", "RCar V3M"),
        ("COMP-ti-tda4vm", "Texas Instruments", "TDA4VM"),
        ("COMP-nordic-nrf54l15", "Nordic Semiconductor", "nRF54L15"),
        ("COMP-axelera-metis", "Axelera AI", "Metis (M.2 module)"),
        ("COMP-hailo-10h-m2", "Hailo", "Hailo-10H"),
        ("COMP-st-stm32wba55", "ST", "STM32WBA55CG"[:10]),
    ],
)
def test_id_matches_after_normalising_case_punctuation_and_suffixes(cell_id, vendor, product):
    assert cm.id_matches(cell_id, vendor, product)


@pytest.mark.parametrize(
    ("cell_id", "vendor", "product"),
    [
        ("COMP-hailo-8", "Hailo", "Hailo-10H"),
        ("COMP-hailo-10", "Hailo", "Hailo-1"),
        ("COMP-ambarella-cv22fs", "Ambarella", "CV2FS"),
        ("COMP-acme-other", "Acme", "N9"),
    ],
)
def test_id_mismatches_are_still_caught(cell_id, vendor, product):
    assert not cm.id_matches(cell_id, vendor, product)


def test_lint_no_longer_warns_on_a_qualification_suffix():
    row = (
        "| COMP-texas-instruments-tda4vm | Texas Instruments | TDA4VM-Q1 | Auto | 16 nm | 8 | INT8 "
        "| n/a | n/a | LPDDR4 | CSI-2 | TIDL | [S1] | Medium |\n"
    )
    assert not [f for f in cm.lint(doc(row)) if "does not match" in f.message]


@given(st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefgh0123456789 -.", min_size=1, max_size=20))
def test_property_the_canonical_id_always_matches(product):
    try:
        expected = cm.comp_id("Acme Labs Inc", product)
    except cm.MiningError:
        return
    assert cm.id_matches(expected, "Acme Labs Inc", product)


def test_lower_case_example_prose_and_quoted_vendor_wording_are_not_markers():
    """Aligned with lib/npu_harness/validators.py (examples-findings E3, C8)."""
    for text in ("(example row)", "an example board", 'datasheet says "TBD"', "\u201cTBC\u201d"):
        row = GOOD.replace("| SDK |", f"| SDK, {text} |")
        assert not [f for f in cm.lint(doc(row)) if f.severity == "error"], text
    row = GOOD.replace("| SDK |", "| SDK TBD |")
    assert "placeholder" in messages(cm.lint(doc(row)), "error")
