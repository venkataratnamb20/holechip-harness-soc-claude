"""Tests for skills/competitor-scorecard/scripts/scorecard.py.

Unit tests pin parsing, validation, totals, gaps and rendering. Hypothesis
properties pin the scoring invariants the skill relies on: criteria order and
product order do not change totals, scaling every score scales every total,
weight normalisation preserves ratios, totals stay on the 0-10 scale, and the
confidence multiplier never raises a total. Behavioural tests run the CLI on
the template shipped with the skill.
"""

from __future__ import annotations

import importlib.util
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

REPO = Path(__file__).resolve().parents[2]
SKILL_DIR = REPO / "skills" / "competitor-scorecard"
SCRIPT = SKILL_DIR / "scripts" / "scorecard.py"
TEMPLATE = SKILL_DIR / "templates" / "scorecard.md"
COMPETITORS_TEMPLATE = REPO / "skills" / "datasheet-mining" / "templates" / "competitors.md"


def _load():
    """Load the script as a module without making skills/ a package."""
    spec = importlib.util.spec_from_file_location("npu_skill_scorecard", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


sc = _load()

HEADER = "| Criterion | Weight | COMP-a | COMP-b | OURS |\n| --- | --- | --- | --- | --- |\n"
BASIC = HEADER + "| Perf | 0.6 | 5 | 7 | 8 |\n| Power | 0.4 | 9 | 4 | 6 |\n"


def unmarked(path):
    """Return a template's text with sample markers and ``<placeholder>`` brackets removed."""
    text = (
        path.read_text(encoding="utf-8").replace(" (EXAMPLE)", "").replace("{{DOC_PREFIX}}", "EDGE")
    )
    return re.sub(r"<([A-Za-z][^<>\n]*)>", r"\1", text)


def card_of(weights, rows, products=("COMP-a", "COMP-b", "OURS")):
    """Build a Scorecard from weights and per-criterion score rows."""
    criteria = tuple(
        sc.Criterion(f"C{index}", weight, tuple(scores))
        for index, (weight, scores) in enumerate(zip(weights, rows, strict=True))
    )
    return sc.Scorecard(tuple(products), criteria)


# --- parsing -----------------------------------------------------------------


def test_split_row_handles_outer_pipes_and_escapes():
    assert sc.split_row("| a | b\\|c |") == ("a", "b|c")
    assert sc.split_row("a | b") == ("a", "b")


def test_iter_tables_ignores_code_fences_and_comments():
    text = (
        "```\n| Criterion | Weight | OURS |\n| --- | --- | --- |\n| X | 1 | 2 |\n```\n"
        "<!--\n| Criterion | Weight | OURS |\n| --- | --- | --- |\n-->\n"
        "| A | B |\n| --- | --- |\n| 1 | 2 |\n"
    )
    tables = sc.iter_tables(text)
    assert [header for header, _ in tables] == [("A", "B")]
    assert tables[0][1] == (("1", "2"),)


def test_iter_tables_single_line_comment_and_padding():
    text = "<!-- note -->\n| A | B |\n| --- | --- |\n| 1 |\n| 1 | 2 | 3 |\n\nplain | text\n"
    tables = sc.iter_tables(text)
    assert tables[0][1] == (("1", ""), ("1", "2"))


def test_iter_tables_skips_pipe_lines_without_delimiter():
    assert sc.iter_tables("a | b\nnot a delimiter\n") == ()


def test_parse_number_accepts_tags_and_rejects_text():
    assert sc.parse_number("0.25") == 0.25
    assert sc.parse_number("7 [A1]") == 7.0
    assert sc.parse_number("8 [S2], [A3]") == 8.0
    with pytest.raises(sc.ScorecardError):
        sc.parse_number("high")
    with pytest.raises(sc.ScorecardError):
        sc.parse_number("nan")


def test_parse_scorecard_reads_products_and_criteria():
    card = sc.parse_scorecard(BASIC)
    assert card.products == ("COMP-a", "COMP-b", "OURS")
    assert [c.name for c in card.criteria] == ["Perf", "Power"]
    assert card.criteria[1].scores == (9.0, 4.0, 6.0)


def test_parse_scorecard_concatenates_tables_with_the_same_header():
    text = BASIC + "\nprose\n\n" + HEADER + "| Software | 0.0 | 1 | 2 | 3 |\n"
    assert len(sc.parse_scorecard(text).criteria) == 3


def test_parse_scorecard_rejects_missing_or_mixed_tables():
    with pytest.raises(sc.ScorecardError, match="no Scorecard table"):
        sc.parse_scorecard("| A | B |\n| --- | --- |\n")
    other = "| Criterion | Weight | COMP-z | OURS |\n| --- | --- | --- | --- |\n| P | 1 | 1 | 1 |\n"
    with pytest.raises(sc.ScorecardError, match="product columns"):
        sc.parse_scorecard(BASIC + "\n" + other)
    with pytest.raises(sc.ScorecardError, match="Weight"):
        sc.parse_scorecard(HEADER + "| Perf | heavy | 1 | 2 | 3 |\n")


def test_parse_scorecard_ignores_profile_tables():
    text = BASIC + "\n| Criterion | Edge weight |\n| --- | --- |\n| Perf | 1 |\n"
    assert len(sc.parse_scorecard(text).criteria) == 2


# --- validation --------------------------------------------------------------


def test_validate_accepts_a_good_card():
    assert sc.validate(sc.parse_scorecard(BASIC)) == ()


def test_validate_reports_every_problem():
    card = sc.Scorecard(
        ("COMP-a", "Vendor X", "COMP-a"),
        (
            sc.Criterion("Perf", 0.5, (11.0, 5.0, 5.0)),
            sc.Criterion("Perf", -0.1, (-1.0, 5.0, 5.0)),
        ),
    )
    errors = "\n".join(sc.validate(card))
    assert "sum to 0.40" in errors
    assert "negative weight" in errors
    assert "outside 0-10" in errors
    assert "duplicate criterion" in errors
    assert "duplicate product" in errors
    assert "not a COMP- ID or OURS" in errors
    assert "OURS column" in errors


def test_validate_checks_known_competitor_ids():
    card = sc.parse_scorecard(BASIC)
    errors = sc.validate(card, known_ids=frozenset({"COMP-a"}))
    assert errors == ("COMP-b is not in competitors.md",)


def test_validate_needs_a_competitor_and_criteria():
    errors = sc.validate(sc.Scorecard(("OURS",), ()))
    assert "no criteria" in errors[0]
    assert any("no COMP- product" in error for error in errors)


def test_validate_respects_tolerance():
    card = card_of((0.505, 0.5), ((1, 1, 1), (1, 1, 1)))
    assert sc.validate(card) == ()
    assert sc.validate(card, tolerance=0.001)


# --- arithmetic --------------------------------------------------------------


def test_weighted_totals_basic():
    totals = sc.weighted_totals(sc.parse_scorecard(BASIC))
    assert totals["COMP-a"] == pytest.approx(0.6 * 5 + 0.4 * 9)
    assert totals["OURS"] == pytest.approx(0.6 * 8 + 0.4 * 6)


def test_normalise_weights_and_errors():
    assert sc.normalise_weights((1, 3)) == pytest.approx((0.25, 0.75))
    with pytest.raises(sc.ScorecardError):
        sc.normalise_weights((0, 0))
    with pytest.raises(sc.ScorecardError):
        sc.normalise_weights((1, -1, 2))


def test_relative_score_both_directions_and_errors():
    assert sc.relative_score(20, 40) == pytest.approx(5.0)
    assert sc.relative_score(2, 1, higher_is_better=False) == pytest.approx(5.0)
    assert sc.relative_score(50, 40) == 10.0
    with pytest.raises(sc.ScorecardError):
        sc.relative_score(1, 0)
    with pytest.raises(sc.ScorecardError):
        sc.relative_score(-1, 4)
    with pytest.raises(sc.ScorecardError):
        sc.relative_score(0, 4, higher_is_better=False)


def test_multiplier_parsing_and_defaults():
    assert dict(sc.DEFAULT_MULTIPLIERS) == {"High": 1.0, "Medium": 0.85, "Low": 0.7}
    assert sc.parse_multiplier_arg("Low=0.5, High=1") == {"Low": 0.5, "High": 1.0}
    with pytest.raises(sc.ScorecardError):
        sc.parse_multiplier_arg("Low")
    with pytest.raises(sc.ScorecardError):
        sc.parse_multiplier_arg("Unknown=0.5")
    with pytest.raises(sc.ScorecardError):
        sc.parse_multiplier_arg("Low=2")
    text = "| Confidence | Multiplier |\n| --- | --- |\n| Low | 0.6 |\n"
    merged = sc.parse_multipliers(text)
    assert merged["Low"] == 0.6 and merged["High"] == 1.0
    assert sc.parse_multipliers("no table") == sc.DEFAULT_MULTIPLIERS
    with pytest.raises(sc.ScorecardError):
        sc.parse_multipliers("| Confidence | Multiplier |\n| --- | --- |\n| Odd | 0.6 |\n")


def test_confidence_tables():
    evidence = "| Product | Confidence | Basis |\n| --- | --- | --- |\n| OURS | Medium | model |\n"
    assert sc.parse_confidence(evidence) == {"OURS": "Medium"}
    with pytest.raises(sc.ScorecardError):
        sc.parse_confidence("| Product | Confidence |\n| --- | --- |\n| OURS | Sure |\n")
    competitors = COMPETITORS_TEMPLATE.read_text(encoding="utf-8")
    found = sc.competitor_confidence(competitors)
    assert found == {"COMP-hailo-10h": "Medium", "COMP-nxp-ara240": "Medium"}


def test_resolve_confidence_order_and_warnings():
    resolved, warnings = sc.resolve_confidence(
        ("COMP-a", "COMP-b", "OURS"),
        evidence={"COMP-a": "High"},
        competitors={"COMP-a": "Low", "COMP-b": "Medium"},
        ours_default="Low",
    )
    assert resolved == {"COMP-a": "High", "COMP-b": "Medium", "OURS": "Low"}
    assert warnings == ()
    resolved, warnings = sc.resolve_confidence(("COMP-c",), {}, {}, "Low")
    assert resolved == {"COMP-c": "Low"}
    assert "COMP-c" in warnings[0]


def test_adjusted_totals_ranks_by_adjusted_then_name():
    raw = {"COMP-a": 8.0, "COMP-b": 8.0, "OURS": 10.0}
    confidence = {"COMP-a": "High", "COMP-b": "High", "OURS": "Low"}
    ranked = sc.adjusted_totals(raw, confidence, sc.DEFAULT_MULTIPLIERS)
    assert [t.product for t in ranked] == ["COMP-a", "COMP-b", "OURS"]
    assert ranked[2].adjusted == pytest.approx(7.0)
    with pytest.raises(sc.ScorecardError):
        sc.adjusted_totals(raw, {"COMP-a": "High"}, sc.DEFAULT_MULTIPLIERS)


def test_profiles_parse_and_reweight():
    text = (
        BASIC + "\n| Criterion | Edge weight | Client weight |\n| --- | --- | --- |\n"
        "| Perf | 0.5 | 0.2 |\n| Power | 0.5 | 0.8 |\n"
    )
    profiles = sc.parse_profiles(text)
    assert list(profiles) == ["Edge", "Client"]
    card = sc.with_profile(sc.parse_scorecard(text), profiles["Client"])
    assert [c.weight for c in card.criteria] == [0.2, 0.8]
    with pytest.raises(sc.ScorecardError, match="Power"):
        sc.with_profile(card, {"Perf": 1.0})
    partial = "| Criterion | Embedded weight |\n| --- | --- |\n| Perf | n/a |\n| Power | 1 |\n"
    assert sc.parse_profiles(partial) == {"Embedded": {"power": 1.0}}


def test_criterion_key_ignores_sample_markers_case_and_spacing():
    assert sc.criterion_key("Perf  (EXAMPLE)") == sc.criterion_key("perf")
    assert sc.criterion_key("EXAMPLE: Perf") == "perf"
    marked = sc.parse_scorecard(BASIC.replace("| Perf |", "| Perf (EXAMPLE) |"))
    reweighted = sc.with_profile(marked, {"perf": 0.5, "power": 0.5})
    assert [c.weight for c in reweighted.criteria] == [0.5, 0.5]


def test_template_markers_find_sample_and_placeholder_text():
    text = (
        "# Title <product name>\n"
        "| Criterion | Weight |\n| --- | --- |\n| Perf (EXAMPLE) | 1 |\n| x | example |\n"
        "Result <1 s stays legal; so does a lower-case example in prose.\n"
        "{{name}} and (placeholder) and (example row)\n"
        "```\nEXAMPLE inside code is ignored\n```\n<!-- EXAMPLE in a comment -->\n"
        "| 0.2 | 2026-12-14 | product owner (example) | Lower-case prose is not a marker |\n"
        "| x | (pilot, EXAMPLE) |\n"
    )
    assert sc.template_markers(text) == (1, 4, 5, 7, 13)


def test_multiplier_tag_and_profile_from_state():
    text = "## Assumptions\n\n- [A1] Rubric.\n- [A3] Evidence-confidence multipliers default.\n"
    assert sc.multiplier_tag(text) == "[A3]"
    assert sc.multiplier_tag("## Assumptions\n\n- [A1] Rubric.\n") == ""
    assert sc.profile_from_state('{"profile": "Embedded"}') == "embedded"
    assert sc.profile_from_state('{"stage": "S2"}') is None
    assert sc.profile_from_state("not json") is None


def test_gaps_verdicts_and_differentiators():
    gaps = sc.gaps(sc.parse_scorecard(BASIC))
    assert [(g.criterion, g.best_product, g.verdict) for g in gaps] == [
        ("Perf", "COMP-b", "Lead"),
        ("Power", "COMP-a", "Gap"),
    ]
    assert gaps[0].gap == pytest.approx(1.0)
    assert [g.criterion for g in sc.differentiators(gaps)] == ["Perf"]
    parity = sc.gaps(sc.parse_scorecard(BASIC), band=5.0)
    assert {g.verdict for g in parity} == {"Parity"}
    with pytest.raises(sc.ScorecardError):
        sc.gaps(sc.Scorecard(("COMP-a",), (sc.Criterion("P", 1.0, (1.0,)),)))


def test_find_criterion_exact_prefix_and_errors():
    card = sc.parse_scorecard(BASIC + "\n" + HEADER + "| Performance per W | 0 | 1 | 1 | 1 |\n")
    assert sc.find_criterion(card, "perf").name == "Perf"
    assert sc.find_criterion(card, "Performance").name == "Performance per W"
    assert sc.find_criterion(card, "pow").name == "Power"
    with pytest.raises(sc.ScorecardError, match="ambiguous"):
        sc.find_criterion(card, "P")
    with pytest.raises(sc.ScorecardError, match="no criterion"):
        sc.find_criterion(card, "Cost")


def test_quadrant_chart_scales_and_sanitises():
    card = sc.Scorecard(
        ("COMP-a", "OURS"),
        (sc.Criterion("X", 0.5, (2.5, 10.0)), sc.Criterion("Y", 0.5, (5.0, 0.0))),
    )
    chart = sc.quadrant_chart(card, "X", "Y", title="Pos: [1]")
    assert chart.startswith("```mermaid\nquadrantChart\n")
    assert "title Pos 1" in chart
    assert "COMP-a: [0.25, 0.50]" in chart
    assert "OURS: [1.00, 0.00]" in chart
    assert chart.rstrip().endswith("```")


def test_replace_section_replaces_or_appends():
    doc = "# T\n\n## Weighted totals\n\nold\n\n## Sources\n\n- [S1] x\n"
    new = sc.replace_section(doc, "## Weighted totals", "## Weighted totals\n\nnew\n")
    assert "new" in new and "old" not in new and new.index("new") < new.index("## Sources")
    appended = sc.replace_section("# T\n", "## Weighted totals", "## Weighted totals\n\nx\n")
    assert appended.endswith("## Weighted totals\n\nx\n")
    tail = sc.replace_section("## Weighted totals\nold", "## Weighted totals", "## W\n")
    assert tail == "## W\n"


def test_render_totals_and_gaps_tables():
    card = sc.parse_scorecard(BASIC)
    raw = sc.weighted_totals(card)
    ranked = sc.adjusted_totals(raw, {p: "High" for p in card.products}, sc.DEFAULT_MULTIPLIERS)
    text = sc.render_totals(ranked, {"Edge": ranked}, tag="[A3]")
    assert text.startswith("## Weighted totals\n")
    assert "| 1 | OURS | 7.20 | High | 1.00 | 7.20 |" in text
    assert "| 2 | COMP-a | 6.60 | High | 1.00 | 6.60 |" in text
    assert "| Product | Edge |" in text
    prose = [line for line in text.splitlines() if line and not line.startswith(("|", "#"))]
    assert prose
    assert all(not any(ch.isdigit() for ch in line.replace("[A3]", "")) for line in prose)
    assert "[A3]" in text
    untagged = sc.render_totals(ranked, {})
    assert "segment profile" not in untagged and "[A" not in untagged
    gaps_md = sc.render_gaps(sc.gaps(card))
    assert "| Perf | 0.60 | 8 | COMP-b | 7 | +1 | Lead |" in gaps_md


# --- Hypothesis properties ---------------------------------------------------

scores = st.floats(min_value=0, max_value=10, allow_nan=False)
weights = st.floats(min_value=0.01, max_value=1, allow_nan=False)


@st.composite
def cards(draw):
    """Draw a scorecard with 1-5 competitors plus OURS and 1-8 criteria."""
    n_comp = draw(st.integers(1, 5))
    products = tuple(f"COMP-p{index}" for index in range(n_comp)) + ("OURS",)
    n_crit = draw(st.integers(1, 8))
    raw_weights = draw(st.lists(weights, min_size=n_crit, max_size=n_crit))
    norm = sc.normalise_weights(raw_weights)
    rows = draw(
        st.lists(
            st.lists(scores, min_size=len(products), max_size=len(products)),
            min_size=n_crit,
            max_size=n_crit,
        )
    )
    return card_of(norm, rows, products)


@given(cards(), st.randoms(use_true_random=False))
def test_property_criteria_order_does_not_change_totals(card, rng):
    shuffled = list(card.criteria)
    rng.shuffle(shuffled)
    other = sc.Scorecard(card.products, tuple(shuffled))
    before, after = sc.weighted_totals(card), sc.weighted_totals(other)
    assert all(math.isclose(before[p], after[p], abs_tol=1e-9) for p in card.products)


@given(cards(), st.randoms(use_true_random=False))
def test_property_product_order_does_not_change_totals(card, rng):
    order = list(range(len(card.products)))
    rng.shuffle(order)
    products = tuple(card.products[i] for i in order)
    criteria = tuple(
        sc.Criterion(c.name, c.weight, tuple(c.scores[i] for i in order)) for c in card.criteria
    )
    before = sc.weighted_totals(card)
    after = sc.weighted_totals(sc.Scorecard(products, criteria))
    assert all(math.isclose(before[p], after[p], abs_tol=1e-9) for p in card.products)


@given(cards(), st.floats(min_value=0, max_value=1, allow_nan=False))
def test_property_scaling_scores_scales_totals(card, factor):
    scaled = sc.Scorecard(
        card.products,
        tuple(
            sc.Criterion(c.name, c.weight, tuple(s * factor for s in c.scores))
            for c in card.criteria
        ),
    )
    before, after = sc.weighted_totals(card), sc.weighted_totals(scaled)
    assert all(math.isclose(after[p], before[p] * factor, abs_tol=1e-9) for p in card.products)


@given(st.lists(weights, min_size=1, max_size=10))
def test_property_normalised_weights_sum_to_one_and_keep_ratios(raw):
    norm = sc.normalise_weights(raw)
    assert math.isclose(sum(norm), 1.0, abs_tol=1e-9)
    assert all(math.isclose(n * sum(raw), r, rel_tol=1e-9) for n, r in zip(norm, raw, strict=True))
    assert sc.normalise_weights(norm) == pytest.approx(norm)


@given(cards(), st.floats(min_value=0.1, max_value=5, allow_nan=False))
def test_property_unnormalised_weights_scale_totals(card, factor):
    heavier = sc.Scorecard(
        card.products,
        tuple(sc.Criterion(c.name, c.weight * factor, c.scores) for c in card.criteria),
    )
    before, after = sc.weighted_totals(card), sc.weighted_totals(heavier)
    assert all(math.isclose(after[p], before[p] * factor, abs_tol=1e-9) for p in card.products)


@given(cards())
def test_property_valid_cards_have_bounded_totals_and_adjusted_never_exceeds_raw(card):
    assert sc.validate(card) == ()
    raw = sc.weighted_totals(card)
    assert all(-1e-9 <= value <= 10 + 1e-9 for value in raw.values())
    for level in ("High", "Medium", "Low"):
        ranked = sc.adjusted_totals(
            raw, dict.fromkeys(card.products, level), sc.DEFAULT_MULTIPLIERS
        )
        assert all(t.adjusted <= t.raw + 1e-12 for t in ranked)


@given(cards())
def test_property_render_parse_round_trip(card):
    parsed = sc.parse_scorecard(sc.render_scorecard(card))
    assert parsed.products == card.products
    for got, want in zip(parsed.criteria, card.criteria, strict=True):
        assert got.weight == pytest.approx(want.weight, abs=1e-9)
        assert got.scores == pytest.approx(want.scores, abs=1e-9)


@given(st.floats(min_value=0, max_value=1e6), st.floats(min_value=1e-6, max_value=1e6))
def test_property_relative_score_is_on_scale(value, best):
    assume(value >= 0)
    assert 0 <= sc.relative_score(value, best) <= 10


# --- behaviour: CLI on the shipped template ----------------------------------


def test_cli_check_flags_template_samples_and_passes_once_replaced(tmp_path, capsys):
    code = sc.main(["check", str(TEMPLATE), "--competitors", str(COMPETITORS_TEMPLATE)])
    out = capsys.readouterr().out
    assert code == 1
    assert out.count("error:") == out.count("template sample or placeholder") > 0
    card, comps = tmp_path / "scorecard.md", tmp_path / "competitors.md"
    card.write_text(unmarked(TEMPLATE), encoding="utf-8")
    comps.write_text(unmarked(COMPETITORS_TEMPLATE), encoding="utf-8")
    assert sc.main(["check", str(card), "--competitors", str(comps)]) == 0
    assert "ok" in capsys.readouterr().out


def test_cli_check_fails_on_bad_card(tmp_path, capsys):
    bad = tmp_path / "scorecard.md"
    bad.write_text(HEADER + "| Perf | 0.5 | 5 | 7 | 8 |\n", encoding="utf-8")
    assert sc.main(["check", str(bad)]) == 1
    assert "sum to 0.50" in capsys.readouterr().out


def test_cli_reports_usage_errors(tmp_path, capsys):
    assert sc.main(["check", str(tmp_path / "missing.md")]) == 2
    empty = tmp_path / "empty.md"
    empty.write_text("# nothing\n", encoding="utf-8")
    assert sc.main(["totals", str(empty)]) == 2
    assert "no Scorecard table" in capsys.readouterr().err
    assert sc.main(["score", "1", "0"]) == 2


def test_cli_totals_write_is_idempotent(tmp_path, capsys):
    target = tmp_path / "scorecard.md"
    shutil.copy(TEMPLATE, target)
    args = ["totals", str(target), "--competitors", str(COMPETITORS_TEMPLATE), "--write"]
    assert sc.main(args) == 0
    first = target.read_text(encoding="utf-8")
    assert sc.main(args) == 0
    assert target.read_text(encoding="utf-8") == first
    assert first.splitlines().count("## Weighted totals") == 1
    # The shipped template already holds the generated section.
    assert first == TEMPLATE.read_text(encoding="utf-8")
    capsys.readouterr()


def test_cli_totals_prints_warnings_and_honours_overrides(tmp_path, capsys):
    card = tmp_path / "scorecard.md"
    card.write_text(BASIC, encoding="utf-8")
    code = sc.main(["totals", str(card), "--ours-confidence", "High", "--multipliers", "Low=0.5"])
    out = capsys.readouterr()
    assert code == 0
    assert "| 1 | OURS | 7.20 | High | 1.00 | 7.20 |" in out.out
    assert "COMP-a" in out.err and "Low" in out.err


def test_cli_totals_refuses_invalid_card(tmp_path, capsys):
    card = tmp_path / "scorecard.md"
    card.write_text(HEADER + "| Perf | 0.5 | 5 | 7 | 8 |\n", encoding="utf-8")
    assert sc.main(["totals", str(card)]) == 1
    assert "sum to 0.50" in capsys.readouterr().out


def test_cli_gaps_quadrant_and_score(capsys):
    assert sc.main(["gaps", str(TEMPLATE)]) == 0
    out = capsys.readouterr().out
    assert "| Criterion | Weight | OURS | Best competitor |" in out
    assert "Candidate differentiators" in out
    assert sc.main(["quadrant", str(TEMPLATE), "--x", "Energy", "--y", "LLM"]) == 0
    assert "quadrantChart" in capsys.readouterr().out
    assert sc.main(["quadrant", str(TEMPLATE), "--x", "Nope", "--y", "LLM"]) == 2
    assert sc.main(["score", "20", "40"]) == 0
    assert capsys.readouterr().out.strip() == "5.00"
    assert sc.main(["score", "2", "1", "--lower-is-better"]) == 0


def test_cli_gaps_without_leads(tmp_path, capsys):
    card = tmp_path / "scorecard.md"
    card.write_text(HEADER + "| Perf | 1 | 9 | 9 | 1 |\n", encoding="utf-8")
    assert sc.main(["gaps", str(card)]) == 0
    assert "none" in capsys.readouterr().out


def test_script_runs_as_a_subprocess():
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "totals", str(TEMPLATE)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


# --- coverage of profile errors and stale totals -----------------------------------------


def test_cli_totals_only_the_project_profile_is_required(tmp_path, capsys):
    card = tmp_path / "scorecard.md"
    missing = "\n| Criterion | Edge weight |\n| --- | --- |\n| Perf | 1.0 |\n"
    card.write_text(BASIC + missing, encoding="utf-8")
    assert sc.main(["totals", str(card), "--profile", "edge"]) == 1
    assert "profile Edge: profile has no weight for: Power" in capsys.readouterr().out
    # Without a column for the project's profile the Scorecard's own Weight
    # column stands for it: a warning naming the column rule, not an error.
    assert sc.main(["totals", str(card), "--profile", "embedded"]) == 0
    out = capsys.readouterr()
    assert "no Embedded weight column" in out.err and "Weight column" in out.err
    assert "skipping profile Edge" in out.err
    # Without a project profile every column is optional: warning, column skipped.
    assert sc.main(["totals", str(card)]) == 0
    out = capsys.readouterr()
    assert "skipping profile Edge" in out.err and "segment profile" not in out.out
    light = "\n| Criterion | Edge weight |\n| --- | --- |\n| Perf | 0.2 |\n| Power | 0.3 |\n"
    card.write_text(BASIC + light, encoding="utf-8")
    assert sc.main(["totals", str(card), "--profile", "edge"]) == 1
    assert "profile Edge: weights sum to 0.50" in capsys.readouterr().out


def test_cli_reads_the_profile_from_project_state(tmp_path, capsys):
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text('{"profile": "edge"}', encoding="utf-8")
    card = tmp_path / "scorecard.md"
    missing = "\n| Criterion | Edge weight |\n| --- | --- |\n| Perf | 1.0 |\n"
    card.write_text(BASIC + missing, encoding="utf-8")
    assert sc.main(["totals", str(card), "--project-dir", str(tmp_path)]) == 1
    assert "profile Edge" in capsys.readouterr().out
    ok = "\n| Criterion | Edge weight |\n| --- | --- |\n| Perf | 0.5 |\n| Power | 0.5 |\n"
    card.write_text(BASIC + ok, encoding="utf-8")
    assert sc.main(["totals", str(card), "--project-dir", str(tmp_path)]) == 0
    assert "| Product | Edge |" in capsys.readouterr().out


def test_cli_check_warns_when_totals_are_stale(tmp_path, capsys):
    card = tmp_path / "scorecard.md"
    text = unmarked(TEMPLATE)
    card.write_text(
        text.replace("| 0.20 | 5 | 6 | 7 |", "| 0.20 | 9 | 6 | 7 |", 1), encoding="utf-8"
    )
    assert sc.main(["check", str(card)]) == 0
    assert "stale" in capsys.readouterr().out


# --- update 1: versioning tables, automotive criteria, MVP scaling -----------------------

CONTROL = (
    "# Scorecard\n\n| Document | Version | Status | Date | Owner |\n"
    "| --- | --- | --- | --- | --- |\n"
    "| EDGE-PR-SCORECARD | 0.1 | Draft | 2026-12-14 | competitive-analyst |\n\n"
)
HISTORY = (
    "\n## Revision history\n\n| Version | Date | Author | Change |\n| --- | --- | --- | --- |\n"
    "| 0.1 | 2026-12-14 | competitive-analyst | First draft |\n"
)
MVP = (
    "\n## MVP comparison\n\n| Criterion | MVP scaled | Normalised basis |\n| --- | --- | --- |\n"
    "| Power | yes | per W |\n| Perf | no | absolute |\n"
)


def test_versioning_tables_do_not_disturb_parsing_or_totals(tmp_path, capsys):
    card = tmp_path / "scorecard.md"
    card.write_text(CONTROL + BASIC + "\n## Weighted totals\n\nx\n" + HISTORY, encoding="utf-8")
    assert sc.main(["totals", str(card), "--write"]) == 0
    text = card.read_text(encoding="utf-8")
    assert text.rstrip().endswith("| 0.1 | 2026-12-14 | competitive-analyst | First draft |")
    assert text.index("## Weighted totals") < text.index("## Revision history")
    assert sc.main(["check", str(card)]) == 0
    capsys.readouterr()


def test_parse_mvp_reads_scaled_criteria_and_marks_their_gaps():
    assert sc.parse_mvp(BASIC + MVP) == {"power": "per W"}
    assert sc.parse_mvp(BASIC) == {}
    found = sc.gaps(sc.parse_scorecard(BASIC), mvp_scaled=sc.parse_mvp(BASIC + MVP))
    assert [(g.criterion, g.verdict) for g in found] == [
        ("Perf", "Lead"),
        ("Power", "Gap (MVP scale)"),
    ]


def test_cli_gaps_reports_mvp_scaling(tmp_path, capsys):
    card = tmp_path / "scorecard.md"
    card.write_text(BASIC + MVP, encoding="utf-8")
    assert sc.main(["gaps", str(card)]) == 0
    out = capsys.readouterr().out
    assert "| Gap (MVP scale) |" in out
    assert "Deliberate MVP scaling" in out and "Power (per W)" in out


def test_automotive_criteria_warning_and_state():
    assert sc.automotive_from_state('{"automotive": true}') is True
    assert sc.automotive_from_state('{"automotive": "yes"}') is False
    assert sc.automotive_from_state("broken") is False
    assert sc.missing_automotive_criteria(sc.parse_scorecard(BASIC)) == ("ASIL", "AEC-Q100")
    safe = BASIC.replace("| Perf |", "| ASIL capability |").replace(
        "| Power |", "| AEC-Q100 grade |"
    )
    assert sc.missing_automotive_criteria(sc.parse_scorecard(safe)) == ()


def test_cli_check_warns_when_automotive_criteria_are_missing(tmp_path, capsys):
    (tmp_path / ".npu").mkdir()
    state = tmp_path / ".npu" / "state.json"
    state.write_text('{"profile": "edge", "automotive": true}', encoding="utf-8")
    card = tmp_path / "scorecard.md"
    card.write_text(BASIC + "\n## Weighted totals\n\nx\n", encoding="utf-8")
    sc.main(["totals", str(card), "--write", "--project-dir", str(tmp_path)])
    capsys.readouterr()
    assert sc.main(["check", str(card), "--project-dir", str(tmp_path)]) == 0
    assert "automotive profile is on" in capsys.readouterr().out
    state.write_text('{"profile": "edge"}', encoding="utf-8")
    assert sc.main(["check", str(card), "--project-dir", str(tmp_path)]) == 0
    assert "automotive" not in capsys.readouterr().out


# --- ties toward published values, lower-is-better axes (examples-findings C2) -------------

TIED = (
    HEADER
    + "| Whole-SoC power (W) | 0.5 | 5 | 5 | 10 |\n| Perf | 0.5 | 6 | 6 | 7 |\n\n"
    + "## Score basis\n\n| Criterion | COMP-a | COMP-b | OURS |\n| --- | --- | --- | --- |\n"
    + "| Whole-SoC power | no figure; neutral 5 [A7] | 2 W typical, BM-08 | WL-12 target |\n"
    + "| Perf | not published [A1] | not stated [A1] | WL-01 |\n"
)


def test_unpublished_basis_cells_are_found_by_criterion_and_product():
    found = sc.unpublished_cells(TIED)
    assert ("whole-soc power", "COMP-a") in found
    assert ("whole-soc power", "COMP-b") not in found
    assert {("perf", "COMP-a"), ("perf", "COMP-b")} <= found
    assert sc.unpublished_cells(BASIC) == frozenset()


def test_gaps_break_ties_toward_a_published_value():
    card = sc.parse_scorecard(TIED)
    plain = sc.gaps(card)
    assert plain[0].best_product == "COMP-a"
    found = sc.gaps(card, unpublished=sc.unpublished_cells(TIED))
    assert found[0].best_product == "COMP-b"
    assert found[0].best_unpublished is False
    assert found[1].best_product == "COMP-a"
    assert found[1].best_unpublished is True
    text = sc.render_gaps(found)
    assert "| Whole-SoC power (W) | 0.50 | 10 | COMP-b | 5 | +5 | Lead |" in text
    assert "| Perf | 0.50 | 7 | COMP-a (no published value) | 6 | +1 | Lead |" in text


def test_a_higher_unpublished_score_still_wins_over_a_lower_published_one():
    text = TIED.replace(
        "| Whole-SoC power (W) | 0.5 | 5 | 5 | 10 |", "| Whole-SoC power (W) | 0.5 | 6 | 5 | 10 |"
    )
    found = sc.gaps(sc.parse_scorecard(text), unpublished=sc.unpublished_cells(text))
    assert found[0].best_product == "COMP-a"
    assert found[0].best_unpublished is True


def test_cli_gaps_reads_the_score_basis(tmp_path, capsys):
    path = tmp_path / "scorecard.md"
    path.write_text(TIED, encoding="utf-8")
    assert sc.main(["gaps", str(path)]) == 0
    out = capsys.readouterr().out
    assert "| Whole-SoC power (W) | 0.50 | 10 | COMP-b | 5 | +5 | Lead |" in out


def test_quadrant_labels_a_lower_is_better_axis_from_high_to_low():
    card = sc.parse_scorecard(TIED)
    chart = sc.quadrant_chart(card, "Whole", "Perf", x_lower_is_better=True)
    assert "x-axis High whole-SoC power --> Low whole-SoC power" in chart
    assert "y-axis Low perf --> High perf" in chart
    assert "quadrant-4 Low whole-SoC power only" in chart
    assert "quadrant-2 Perf only" in chart
    flipped = sc.quadrant_chart(card, "Perf", "Whole", y_lower_is_better=True)
    assert "y-axis High whole-SoC power --> Low whole-SoC power" in flipped
    assert "quadrant-2 Low whole-SoC power only" in flipped


def test_quadrant_keeps_acronyms_and_cli_flags(tmp_path, capsys):
    card = sc.Scorecard(
        ("COMP-a", "OURS"),
        (sc.Criterion("LLM performance", 0.5, (5, 6)), sc.Criterion("TOPS/W", 0.5, (5, 6))),
    )
    chart = sc.quadrant_chart(card, "LLM", "TOPS")
    assert "x-axis Low LLM performance --> High LLM performance" in chart
    assert "y-axis Low TOPS/W --> High TOPS/W" in chart
    path = tmp_path / "scorecard.md"
    path.write_text(TIED, encoding="utf-8")
    assert (
        sc.main(["quadrant", str(path), "--x", "Whole", "--y", "Perf", "--x-lower-is-better"]) == 0
    )
    assert "x-axis High whole-SoC power --> Low whole-SoC power" in capsys.readouterr().out
    assert (
        sc.main(["quadrant", str(path), "--x", "Perf", "--y", "Whole", "--y-lower-is-better"]) == 0
    )
    assert "y-axis High whole-SoC power" in capsys.readouterr().out


@given(st.lists(st.integers(min_value=0, max_value=10), min_size=2, max_size=5), st.data())
def test_property_tie_break_never_changes_the_best_score(scores, data):
    products = [f"COMP-p{i}" for i in range(len(scores))] + ["OURS"]
    card = sc.Scorecard(tuple(products), (sc.Criterion("C", 1.0, (*map(float, scores), 5.0)),))
    hidden = data.draw(st.sets(st.sampled_from(products[:-1])))
    unpublished = frozenset(("c", product) for product in hidden)
    best = sc.gaps(card, unpublished=unpublished)[0]
    assert best.best == max(scores)
    published_best = [
        p for p, s in zip(products, scores, strict=False) if s == max(scores) and p not in hidden
    ]
    if published_best:
        assert best.best_product == published_best[0]
        assert best.best_unpublished is False
