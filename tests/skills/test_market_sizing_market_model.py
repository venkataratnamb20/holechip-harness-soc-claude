"""Tests for skills/market-sizing/scripts/market_model.py.

Unit tests pin the parser, arithmetic and formatting; Hypothesis properties
pin the invariants (TAM >= SAM >= SOM, linearity, tag merging, parser
robustness); behavioural tests run the CLI on the template example shipped
with the skill.
"""

from __future__ import annotations

import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

REPO = Path(__file__).resolve().parents[2]
SKILL_DIR = REPO / "skills" / "market-sizing"
SCRIPT = SKILL_DIR / "scripts" / "market_model.py"
EXAMPLE = SKILL_DIR / "templates" / "market-model.toml"
ADOPTION_EXAMPLE = SKILL_DIR / "templates" / "market-model-adoption.toml"


def _load():
    """Load the script as a module without making skills/ a package."""
    spec = importlib.util.spec_from_file_location("npu_skill_market_model", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mm = _load()


def tagged(value, tag):
    """Build the TOML-shaped mapping for one tagged number."""
    return {"value": value, "tag": tag}


def minimal_data(**overrides):
    """Return a valid model mapping; keyword overrides replace top-level keys."""
    data = {
        "meta": {"currency": "USD", "year": 2026},
        "tags": {
            "S1": "Analyst unit forecast",
            "S2": "Analyst market value",
            "A1": "Attach rate",
            "A2": "ASP",
            "A3": "Serviceable share",
            "A4": "Obtainable share",
            "A5": "Scope share of the anchor",
        },
        "segment": [
            {
                "name": "Module",
                "units": tagged(1_000_000, "S1"),
                "attach_rate": tagged(0.5, "A1"),
                "asp": tagged(20.0, "A2"),
                "serviceable_share": tagged(0.5, "A3"),
                "obtainable_share": tagged(0.1, "A4"),
            }
        ],
        "top_down": [
            {
                "label": "Edge AI hardware",
                "value": tagged(100_000_000, "S2"),
                "scope_share": tagged(0.1, "A5"),
            }
        ],
    }
    data.update(overrides)
    return data


def write(tmp_path, text):
    """Write a TOML file and return its path."""
    path = tmp_path / "model.toml"
    path.write_text(text, encoding="utf-8")
    return path


MINIMAL_TOML = """
[meta]
currency = "USD"
year = 2026

[tags]
S1 = "Analyst unit forecast"
S2 = "Analyst market value"
A1 = "Attach rate"
A2 = "ASP"
A3 = "Serviceable share"
A4 = "Obtainable share"
A5 = "Scope share"

[[segment]]
name = "Module"
units = { value = 1000000, tag = "S1" }
attach_rate = { value = 0.5, tag = "A1" }
asp = { value = 20.0, tag = "A2" }
serviceable_share = { value = 0.5, tag = "A3" }
obtainable_share = { value = 0.1, tag = "A4" }

[[top_down]]
label = "Edge AI hardware"
value = { value = 100000000, tag = "S2" }
scope_share = { value = 0.1, tag = "A5" }
"""


# --- tags -------------------------------------------------------------------


@pytest.mark.parametrize("tag", ["S1", "A1", "S10", "A123"])
def test_tag_pattern_accepts_source_and_assumption_tags(tag):
    assert mm.TAG_RE.fullmatch(tag)


@pytest.mark.parametrize("tag", ["S0", "A01", "s1", "X1", "S", "S1a", "", "[S1]"])
def test_tag_pattern_rejects_malformed_tags(tag):
    assert not mm.TAG_RE.fullmatch(tag)


def test_merge_tags_orders_sources_before_assumptions_numerically():
    assert mm.merge_tags(("A2", "S10"), ("S2", "A2"), ("A10",)) == ("S2", "S10", "A2", "A10")


def test_format_tags_renders_bracketed_tags_and_empty_string():
    assert mm.format_tags(("S1", "A2")) == "[S1][A2]"
    assert mm.format_tags(()) == ""


# --- formatting -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (0, "0.00"),
        (999, "999.00"),
        (1_500, "1.50 K"),
        (143_113_000, "143.11 M"),
        (2.5e9, "2.50 B"),
        (3e12, "3.00 T"),
        (-1_500, "-1.50 K"),
    ],
)
def test_human_scales_numbers(value, text):
    assert mm.human(value) == text


@pytest.mark.parametrize(
    ("value", "text"), [(0.02, "2%"), (0.055, "5.5%"), (1.0, "100%"), (0.0, "0%")]
)
def test_percent_formats_fractions(value, text):
    assert mm.percent(value) == text


# --- parsing --------------------------------------------------------------------


def test_parse_model_builds_typed_model_with_defaults():
    data = minimal_data(meta={"year": 2026})
    model = mm.parse_model(data)
    assert model.currency == "USD"
    assert model.year == 2026
    assert model.max_ratio == mm.DEFAULT_MAX_RATIO
    assert model.segments[0].units == mm.Tagged(1_000_000.0, ("S1",))
    assert model.anchors[0].label == "Edge AI hardware"
    assert ("S1", "Analyst unit forecast") in model.tags


def test_parse_model_accepts_a_tagged_max_ratio_and_renders_its_tag():
    data = minimal_data(meta={"year": 2026, "max_ratio": tagged(2.5, "A5")})
    model = mm.parse_model(data)
    assert model.max_ratio == 2.5
    assert model.max_ratio_tags == ("A5",)
    text = mm.render_markdown(model, mm.evaluate(model), "m.toml")
    assert "within a factor of 2.5 [A5]" in text


def test_plain_max_ratio_has_no_tag():
    model = mm.parse_model(minimal_data(meta={"year": 2026, "max_ratio": 4}))
    assert model.max_ratio_tags == ()
    assert "within a factor of 4 (" in mm.render_markdown(model, mm.evaluate(model), "m.toml")


def test_max_ratio_tag_counts_as_used():
    data = minimal_data(meta={"year": 2026, "max_ratio": tagged(3, "A6")})
    data["tags"]["A6"] = "Tolerance"
    assert "A6" not in mm.unused_tags(mm.parse_model(data))


@pytest.mark.parametrize(
    ("ratio", "fragment"),
    [
        (tagged(1.0, "A5"), "meta.max_ratio must be greater than 1"),
        (tagged(2.0, "A77"), "meta.max_ratio.tag A77 is not defined"),
    ],
)
def test_parse_model_rejects_bad_tagged_max_ratio(ratio, fragment):
    assert fragment in _errors(minimal_data(meta={"year": 2026, "max_ratio": ratio}))


def test_parse_model_accepts_missing_top_down():
    data = minimal_data()
    del data["top_down"]
    assert mm.parse_model(data).anchors == ()


def _errors(data):
    with pytest.raises(mm.ModelError) as info:
        mm.parse_model(data)
    return "\n".join(info.value.errors)


def test_parse_model_requires_segments():
    data = minimal_data()
    del data["segment"]
    assert "at least one [[segment]]" in _errors(data)


@pytest.mark.parametrize(
    ("meta", "fragment"),
    [
        ("not a table", "[meta] must be a table"),
        ({"year": "2026"}, "meta.year"),
        ({"year": True}, "meta.year"),
        ({"year": 1999}, "meta.year"),
        ({}, "meta.year"),
        ({"year": 2026, "currency": "dollars"}, "meta.currency"),
        ({"year": 2026, "max_ratio": 1.0}, "meta.max_ratio"),
        ({"year": 2026, "max_ratio": "3"}, "meta.max_ratio"),
    ],
)
def test_parse_model_rejects_bad_meta(meta, fragment):
    assert fragment in _errors(minimal_data(meta=meta))


@pytest.mark.parametrize(
    ("tags", "fragment"),
    [
        ("nope", "[tags] must be a table"),
        ({"X1": "bad key"}, "tags.X1"),
        ({"S1": ""}, "tags.S1"),
        ({"S1": 3}, "tags.S1"),
    ],
)
def test_parse_model_rejects_bad_tag_tables(tags, fragment):
    assert fragment in _errors(minimal_data(tags=tags))


def _segment(**changes):
    segment = dict(minimal_data()["segment"][0])
    segment.update(changes)
    return segment


@pytest.mark.parametrize(
    ("segment", "fragment"),
    [
        ("not a table", "segment[1] must be a table"),
        (_segment(name=""), "segment[1].name"),
        (_segment(units=5), "segment[1].units must be a table"),
        (_segment(units={"tag": "S1"}), "segment[1].units.value"),
        (_segment(units=tagged(True, "S1")), "segment[1].units.value"),
        (_segment(units=tagged(-1, "S1")), "segment[1].units.value"),
        (_segment(units=tagged(math.inf, "S1")), "segment[1].units.value"),
        (_segment(units=tagged(math.nan, "S1")), "segment[1].units.value"),
        (_segment(attach_rate=tagged(1.5, "A1")), "segment[1].attach_rate.value"),
        (_segment(asp=tagged(5, "A9")), "segment[1].asp.tag"),
        (_segment(asp=tagged(5, "B1")), "segment[1].asp.tag"),
        (_segment(asp={"value": 5}), "segment[1].asp.tag"),
    ],
)
def test_parse_model_rejects_bad_segments(segment, fragment):
    assert fragment in _errors(minimal_data(segment=[segment]))


def test_parse_model_rejects_duplicate_segment_names():
    data = minimal_data(segment=[_segment(), _segment()])
    assert "duplicate segment name" in _errors(data)


def test_parse_model_rejects_segment_list_that_is_not_a_list():
    assert "at least one [[segment]]" in _errors(minimal_data(segment={"name": "x"}))


@pytest.mark.parametrize(
    ("anchors", "fragment"),
    [
        ("nope", "[[top_down]] must be a list"),
        (["nope"], "top_down[1] must be a table"),
        ([{"value": tagged(1, "S2"), "scope_share": tagged(1, "A5")}], "top_down[1].label"),
        ([{"label": "x", "scope_share": tagged(1, "A5")}], "top_down[1].value"),
        ([{"label": "x", "value": tagged(1, "S2"), "scope_share": tagged(2, "A5")}], "scope"),
    ],
)
def test_parse_model_rejects_bad_anchors(anchors, fragment):
    assert fragment in _errors(minimal_data(top_down=anchors))


def test_parse_model_rejects_integers_too_large_for_a_float():
    data = minimal_data(segment=[_segment(units=tagged(10**400, "S1"))])
    assert "segment[1].units.value is too large" in _errors(data)


def test_parse_model_rejects_a_document_that_is_not_a_table():
    assert "must be a TOML table" in _errors(["not", "a", "table"])


def test_parse_model_collects_every_error_before_raising():
    data = minimal_data(meta={"year": "x"}, segment=[_segment(name="", asp=tagged(-1, "A2"))])
    text = _errors(data)
    assert "meta.year" in text
    assert "segment[1].name" in text
    assert "segment[1].asp.value" in text


# --- arithmetic -----------------------------------------------------------------


def test_evaluate_segment_multiplies_units_attach_asp_and_shares():
    model = mm.parse_model(minimal_data())
    result = mm.evaluate_segment(model.segments[0])
    assert result.tam == pytest.approx(1_000_000 * 0.5 * 20.0)
    assert result.sam == pytest.approx(result.tam * 0.5)
    assert result.som == pytest.approx(result.sam * 0.1)
    assert result.tam_tags == ("S1", "A1", "A2")
    assert result.som_tags == ("S1", "A1", "A2", "A3", "A4")


def test_check_anchor_reports_ratio_inside_and_outside_tolerance():
    anchor = mm.Anchor("x", mm.Tagged(100.0, ("S2",)), mm.Tagged(0.1, ("A5",)))
    inside = mm.check_anchor(anchor, tam=20.0, max_ratio=3.0)
    assert inside.comparable == pytest.approx(10.0)
    assert inside.ratio == pytest.approx(2.0)
    assert inside.within is True
    assert inside.tags == ("S2", "A5")
    outside = mm.check_anchor(anchor, tam=1.0, max_ratio=3.0)
    assert outside.within is False


def test_check_anchor_with_zero_comparable_has_no_ratio():
    anchor = mm.Anchor("x", mm.Tagged(0.0, ("S2",)), mm.Tagged(0.1, ("A5",)))
    result = mm.check_anchor(anchor, tam=5.0, max_ratio=3.0)
    assert result.ratio is None
    assert result.within is False


def test_evaluate_sums_segments_and_checks_anchors():
    second = _segment(name="Second", units=tagged(2_000_000, "S1"))
    model = mm.parse_model(minimal_data(segment=[_segment(), second]))
    result = mm.evaluate(model)
    assert result.tam == pytest.approx(sum(s.tam for s in result.segments))
    assert result.sam == pytest.approx(sum(s.sam for s in result.segments))
    assert result.som == pytest.approx(sum(s.som for s in result.segments))
    assert result.anchors[0].ratio == pytest.approx(result.tam / 10_000_000)
    assert result.tags == ("S1", "A1", "A2", "A3", "A4")


def test_unused_tags_lists_defined_but_unreferenced_tags():
    data = minimal_data()
    data["tags"]["A9"] = "Never used"
    assert mm.unused_tags(mm.parse_model(data)) == ("A9",)


# --- rendering ------------------------------------------------------------------


def test_render_markdown_shows_tagged_inputs_and_derived_values():
    model = mm.parse_model(minimal_data())
    text = mm.render_markdown(model, mm.evaluate(model), "model.toml")
    assert "Generated by market_model.py from model.toml" in text
    assert (
        "| Segment | Units/yr | Attach | ASP | Serviceable | Obtainable | TAM | SAM | SOM |" in text
    )
    assert "| Module | 1.00 M [S1] | 50% [A1] | USD 20.00 [A2]" in text
    assert "USD 10.00 M [S1][A1][A2]" in text
    assert "| **Total** |" in text
    assert "### Top-down cross-check" in text
    assert "| Edge AI hardware | USD 100.00 M [S2] | 10% [A5] | USD 10.00 M [S2][A5] |" in text
    assert "| 1.00 | Yes |" in text


def test_render_markdown_marks_missing_ratio_and_skips_empty_anchor_section():
    data = minimal_data(
        top_down=[{"label": "Zero", "value": tagged(0, "S2"), "scope_share": tagged(0.1, "A5")}]
    )
    model = mm.parse_model(data)
    assert "| n/a | No |" in mm.render_markdown(model, mm.evaluate(model), "m.toml")
    del data["top_down"]
    model = mm.parse_model(data)
    assert "Top-down" not in mm.render_markdown(model, mm.evaluate(model), "m.toml")


def test_result_to_dict_is_json_serialisable():
    model = mm.parse_model(minimal_data())
    payload = mm.result_to_dict(model, mm.evaluate(model))
    text = json.dumps(payload)
    assert json.loads(text)["totals"]["tam"] == pytest.approx(10_000_000)
    assert payload["segments"][0]["tags"]["som"] == ["S1", "A1", "A2", "A3", "A4"]
    assert payload["anchors"][0]["within"] is True


# --- I/O and CLI ----------------------------------------------------------------


def test_read_model_parses_toml_file(tmp_path):
    model = mm.read_model(write(tmp_path, MINIMAL_TOML))
    assert model.segments[0].name == "Module"


def test_main_prints_markdown_and_exits_zero(tmp_path, capsys):
    assert mm.main([str(write(tmp_path, MINIMAL_TOML))]) == 0
    assert "| **Total** |" in capsys.readouterr().out


def test_main_json_mode_prints_json(tmp_path, capsys):
    assert mm.main([str(write(tmp_path, MINIMAL_TOML)), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["currency"] == "USD"


def test_main_missing_file_is_a_usage_error(tmp_path, capsys):
    assert mm.main([str(tmp_path / "absent.toml")]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_main_bad_toml_is_a_usage_error(tmp_path, capsys):
    assert mm.main([str(write(tmp_path, "this is = = not toml"))]) == 2
    assert "invalid TOML" in capsys.readouterr().err


def test_main_invalid_model_fails_with_every_error(tmp_path, capsys):
    text = MINIMAL_TOML.replace('tag = "A2"', 'tag = "A99"')
    assert mm.main([str(write(tmp_path, text))]) == 1
    assert "segment[1].asp.tag" in capsys.readouterr().err


def test_main_warns_on_anchor_outside_tolerance_and_strict_fails(tmp_path, capsys):
    text = MINIMAL_TOML.replace("value = 100000000", "value = 1000000000000")
    path = write(tmp_path, text)
    assert mm.main([str(path)]) == 0
    assert "outside" in capsys.readouterr().err
    assert mm.main([str(path), "--strict"]) == 1


def test_main_warns_on_unused_tags(tmp_path, capsys):
    text = MINIMAL_TOML.replace('A5 = "Scope share"', 'A5 = "Scope share"\nA6 = "Unused"')
    assert mm.main([str(write(tmp_path, text))]) == 0
    assert "unused tag A6" in capsys.readouterr().err


def test_shipped_example_runs_clean_as_a_subprocess():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(EXAMPLE), "--strict"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "| **Total** |" in proc.stdout


def test_shipped_example_uses_only_defined_tags():
    model = mm.read_model(EXAMPLE)
    assert mm.unused_tags(model) == ()


def test_argparse_rejects_unknown_option():
    with pytest.raises(SystemExit) as info:
        mm.main(["--bogus"])
    assert info.value.code == 2


# --- properties -----------------------------------------------------------------

fractions = st.floats(min_value=0.0, max_value=1.0, allow_nan=False)
amounts = st.floats(min_value=0.0, max_value=1e12, allow_nan=False, allow_infinity=False)


@given(units=amounts, attach=fractions, asp=amounts, serve=fractions, obtain=fractions)
def test_property_tam_sam_som_are_ordered_and_non_negative(units, attach, asp, serve, obtain):
    segment = mm.Segment(
        "s",
        mm.Tagged(units, ("S1",)),
        mm.Tagged(attach, ("A1",)),
        mm.Tagged(asp, ("A2",)),
        mm.Tagged(serve, ("A3",)),
        mm.Tagged(obtain, ("A4",)),
    )
    result = mm.evaluate_segment(segment)
    assert result.tam >= result.sam >= result.som >= 0.0


@given(
    units=st.floats(min_value=1.0, max_value=1e9), factor=st.floats(min_value=1.0, max_value=1e3)
)
def test_property_tam_is_linear_in_units(units, factor):
    def tam(count):
        segment = mm.Segment(
            "s",
            mm.Tagged(count, ("S1",)),
            mm.Tagged(0.3, ("A1",)),
            mm.Tagged(12.5, ("A2",)),
            mm.Tagged(1.0, ("A3",)),
            mm.Tagged(1.0, ("A4",)),
        )
        return mm.evaluate_segment(segment).tam

    assert math.isclose(tam(units * factor), tam(units) * factor, rel_tol=1e-9)


tags_strategy = st.from_regex(r"\A[SA][1-9][0-9]{0,2}\Z")


@given(st.lists(st.lists(tags_strategy, max_size=5), max_size=4))
def test_property_merge_tags_is_sorted_unique_union(groups):
    merged = mm.merge_tags(*groups)
    assert set(merged) == {tag for group in groups for tag in group}
    assert len(merged) == len(set(merged))
    assert list(merged) == sorted(merged, key=mm.tag_sort_key)
    assert mm.merge_tags(merged, merged) == merged


toml_like = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats() | st.text(max_size=5),
    lambda children: (
        st.lists(children, max_size=3) | st.dictionaries(st.text(max_size=12), children, max_size=4)
    ),
    max_leaves=12,
)


@given(st.dictionaries(st.sampled_from(["meta", "tags", "segment", "top_down", "x"]), toml_like))
def test_property_parser_only_ever_raises_model_error(data):
    try:
        mm.parse_model(data)
    except mm.ModelError as error:
        assert error.errors


# --- tag lists (one value backed by several sources or assumptions) ----------------


def test_a_value_may_carry_a_list_of_tags():
    data = minimal_data(segment=[_segment(units=tagged(1_000_000, ["S1", "A5"]))])
    model = mm.parse_model(data)
    assert model.segments[0].units.tags == ("S1", "A5")
    result = mm.evaluate_segment(model.segments[0])
    assert result.tam_tags == ("S1", "A1", "A2", "A5")
    text = mm.render_markdown(model, mm.evaluate(model), "m.toml")
    assert "| Module | 1.00 M [S1][A5] |" in text


def test_tags_named_only_inside_a_list_count_as_used():
    data = minimal_data(segment=[_segment(units=tagged(1, ["S1", "A5"]))])
    del data["top_down"]
    data["tags"]["S2"] = "used nowhere"
    assert mm.unused_tags(mm.parse_model(data)) == ("S2",)


@pytest.mark.parametrize(
    ("tag", "fragment"),
    [
        ([], "segment[1].units.tag must name at least one tag"),
        (["S1", "bad"], "segment[1].units.tag[2] must look like S1 or A1"),
        (["S1", "A99"], "segment[1].units.tag[2] A99 is not defined"),
    ],
)
def test_bad_tag_lists_are_rejected(tag, fragment):
    assert fragment in _errors(minimal_data(segment=[_segment(units=tagged(1, tag))]))


# --- adoption mode (open-source, academic or internal business models) -------------


def adoption_segment(**changes):
    """A segment for adoption mode: no ASP, optional value per adopter."""
    segment = _segment()
    del segment["asp"]
    segment.update(changes)
    return segment


def adoption_data(*segments, **meta):
    """Model mapping in adoption mode with the given segments."""
    data = minimal_data(
        meta={"year": 2026, "mode": "adoption", "unit_label": "designs", **meta},
        segment=list(segments) or [adoption_segment()],
    )
    del data["top_down"]
    return data


def test_adoption_mode_counts_adopters_without_a_price():
    model = mm.parse_model(adoption_data())
    assert model.mode == "adoption"
    assert model.priced is False
    result = mm.evaluate(model)
    assert result.tam == pytest.approx(500_000)
    assert result.segments[0].som_count == pytest.approx(500_000 * 0.5 * 0.1)
    assert result.segments[0].tam_tags == ("S1", "A1")
    text = mm.render_markdown(model, result, "m.toml")
    assert "### Bottom-up adoption model (2026, designs)" in text
    assert "| Segment | Base/yr | Adoption | Value per adopter |" in text
    assert "| Module | 1.00 M [S1] | 50% [A1] | n/a | 50% [A3] | 10% [A4] |" in text
    assert "500.00 K designs [S1][A1]" in text


def test_adoption_mode_with_displaced_value_reports_counts_and_money():
    model = mm.parse_model(adoption_data(adoption_segment(value_per_unit=tagged(20.0, "A2"))))
    assert model.priced is True
    result = mm.evaluate(model)
    assert result.tam == pytest.approx(10_000_000)
    assert result.segments[0].tam_count == pytest.approx(500_000)
    text = mm.render_markdown(model, result, "m.toml")
    assert "### Bottom-up adoption model (2026, designs; displaced value in USD)" in text
    assert "500.00 K designs [S1][A1]; USD 10.00 M [S1][A1][A2]" in text
    assert "| **Total** |" in text


def test_adoption_anchor_compares_counts_when_unpriced():
    data = adoption_data()
    data["top_down"] = [
        {
            "label": "Design starts",
            "value": tagged(1_000_000, "S2"),
            "scope_share": tagged(0.5, "A5"),
        }
    ]
    model = mm.parse_model(data)
    result = mm.evaluate(model)
    assert result.anchors[0].ratio == pytest.approx(1.0)
    assert "| Design starts | 1.00 M designs [S2] | 50% [A5] | 500.00 K designs [S2][A5] |" in (
        mm.render_markdown(model, result, "m.toml")
    )


def test_adoption_result_to_dict_has_mode_and_counts():
    model = mm.parse_model(adoption_data())
    payload = mm.result_to_dict(model, mm.evaluate(model))
    assert payload["mode"] == "adoption"
    assert payload["unit_label"] == "designs"
    assert payload["priced"] is False
    assert payload["segments"][0]["counts"]["tam"] == pytest.approx(500_000)
    assert payload["totals"]["counts"]["som"] == pytest.approx(25_000)


@pytest.mark.parametrize(
    ("data", "fragment"),
    [
        (minimal_data(meta={"year": 2026, "mode": "free"}), "meta.mode"),
        (minimal_data(meta={"year": 2026, "unit_label": ""}), "meta.unit_label"),
        (
            minimal_data(segment=[_segment(value_per_unit=tagged(1, "A2"))]),
            "segment[1].value_per_unit is only used in adoption mode",
        ),
        (adoption_data(_segment()), "segment[1].asp is only used in revenue mode"),
        (
            adoption_data(
                adoption_segment(), adoption_segment(name="B", value_per_unit=tagged(1, "A2"))
            ),
            "value_per_unit on every segment or on none",
        ),
        (minimal_data(segment=[adoption_segment()]), "segment[1].asp"),
    ],
)
def test_mode_rules_are_enforced(data, fragment):
    assert fragment in _errors(data)


def test_revenue_mode_defaults_keep_the_original_labels():
    model = mm.parse_model(minimal_data())
    assert (model.mode, model.unit_label, model.priced) == ("revenue", "units", True)


def test_shipped_adoption_example_runs_clean_and_uses_every_tag():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(ADOPTION_EXAMPLE), "--strict"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stderr == ""
    assert "adoption model" in proc.stdout


@given(units=amounts, attach=fractions, serve=fractions, obtain=fractions)
def test_property_adoption_counts_are_ordered(units, attach, serve, obtain):
    segment = mm.Segment(
        "s",
        mm.Tagged(units, ("S1",)),
        mm.Tagged(attach, ("A1",)),
        None,
        mm.Tagged(serve, ("A3",)),
        mm.Tagged(obtain, ("A4",)),
    )
    result = mm.evaluate_segment(segment)
    assert result.tam_count >= result.sam_count >= result.som_count >= 0.0
    assert result.tam == result.tam_count


@pytest.mark.parametrize(
    ("value", "text"), [(0, "0"), (5, "5"), (12.5, "12.5"), (999, "999"), (1500, "1.50 K")]
)
def test_count_text_keeps_small_counts_exact(value, text):
    assert mm.count_text(value) == text


def test_small_adoption_counts_render_without_decimals():
    data = adoption_data(adoption_segment(units=tagged(500, "S1")))
    model = mm.parse_model(data)
    text = mm.render_markdown(model, mm.evaluate(model), "m.toml")
    assert "| Module | 500 [S1] |" in text
    assert "250 designs [S1][A1]" in text


# --- examples-findings N8, N9, C10: units per segment, IP licensing, cited tags -------------

IP_EXAMPLE = SKILL_DIR / "templates" / "market-model-ip-licensing.toml"


def ip_data():
    """Royalties per PC and licence fees per design: two streams, two units."""
    return minimal_data(
        segment=[
            _segment(
                name="Royalties",
                unit_label="PCs",
                stream="royalty",
                units=tagged(1_000_000, "S1"),
                asp=tagged(0.5, "A2"),
            ),
            _segment(
                name="Licence fees",
                unit_label="design projects",
                stream="licence-fee",
                units=tagged(40, "A1"),
                attach_rate=tagged(0.25, "A1"),
                asp=tagged(2_000_000.0, "A2"),
            ),
        ]
    )


def test_counts_are_totalled_per_unit_not_across_units():
    model = mm.parse_model(ip_data())
    result = mm.evaluate(model)
    assert [label for label, *_ in result.counts_by_unit] == ["PCs", "design projects"]
    assert result.counts_by_unit[0][1] == pytest.approx(500_000)
    assert result.counts_by_unit[1][1] == pytest.approx(10)
    assert result.tam_count is None and result.som_count is None
    payload = mm.result_to_dict(model, result)
    assert payload["totals"]["counts"] is None
    assert payload["totals"]["counts_by_unit"]["PCs"]["tam"] == pytest.approx(500_000)
    assert payload["totals"]["tam"] == pytest.approx(500_000 * 0.5 + 10 * 2_000_000)


def test_one_unit_still_totals_counts():
    result = mm.evaluate(mm.parse_model(minimal_data()))
    assert result.tam_count == pytest.approx(500_000)
    assert len(result.counts_by_unit) == 1


def test_revenue_streams_for_ip_licensing():
    model = mm.parse_model(ip_data())
    result = mm.evaluate(model)
    streams = dict((name, values) for name, *values in result.streams)
    assert streams["royalty"][0] == pytest.approx(250_000)
    assert streams["licence-fee"][0] == pytest.approx(20_000_000)
    text = mm.render_markdown(model, result, "m.toml")
    assert "| Royalties | 1.00 M PCs [S1] | 50% [A1] | USD 0.50 [A2] (royalty per unit) |" in text
    assert "USD 2.00 M [A2] (licence fee per design)" in text
    assert "### Revenue streams" in text
    assert "| Royalty | USD 250.00 K [S1][A1][A2] |" in text
    assert "| Licence fee | USD 20.00 M [A1][A2] |" in text
    assert mm.result_to_dict(model, result)["streams"]["royalty"]["tam"] == pytest.approx(250_000)


def test_product_only_models_have_no_streams_section():
    model = mm.parse_model(minimal_data())
    assert "### Revenue streams" not in mm.render_markdown(model, mm.evaluate(model), "m.toml")


@pytest.mark.parametrize(
    ("data", "fragment"),
    [
        (minimal_data(segment=[_segment(stream="rent")]), "segment[1].stream must be one of"),
        (adoption_data(adoption_segment(stream="royalty")), "stream is only used in revenue mode"),
        (minimal_data(segment=[_segment(unit_label="")]), "segment[1].unit_label"),
    ],
)
def test_stream_and_unit_label_rules(data, fragment):
    assert fragment in _errors(data)


def test_adoption_totals_with_mixed_units_are_listed_per_unit():
    data = adoption_data(
        adoption_segment(unit_label="designs"),
        adoption_segment(name="Courses", unit_label="courses", units=tagged(20, "S1")),
    )
    model = mm.parse_model(data)
    text = mm.render_markdown(model, mm.evaluate(model), "m.toml")
    total = next(line for line in text.splitlines() if line.startswith("| **Total**"))
    assert "500.00 K designs [S1][A1]" in total and "10 courses [S1][A1]" in total


def test_tags_cited_inside_other_tags_or_host_prose_count_as_used():
    data = minimal_data()
    data["tags"]["S3"] = "Licensor filing cited by A2"
    data["tags"]["A2"] = "ASP bracketed by the licensor filing (S3)"
    data["tags"]["A6"] = "Cited only in prose"
    data["tags"]["A7"] = "Never cited"
    model = mm.parse_model(data)
    assert mm.unused_tags(model) == ("A6", "A7")
    host = "## Notes\n\nThe range rests on [A6].\n\n## Assumptions\n\n- [A7] Never cited.\n"
    assert mm.unused_tags(model, host) == ("A7",)
    assert mm.host_citations("- [A1] defined here, see [S9].\nText [A2][S3].") == frozenset(
        {"S9", "A2", "S3"}
    )


def test_main_reads_the_host_document_for_prose_citations(tmp_path, capsys):
    text = MINIMAL_TOML.replace('A5 = "Scope share"', 'A5 = "Scope share"\nA6 = "In prose"')
    path = write(tmp_path, text)
    host = tmp_path / "host.md"
    host.write_text("The base case uses [A6].\n", encoding="utf-8")
    assert mm.main([str(path), "--host", str(host)]) == 0
    assert "unused tag" not in capsys.readouterr().err
    sibling = tmp_path / "market-sizing.md"
    sibling.write_text("See [A6].\n", encoding="utf-8")
    assert mm.main([str(path)]) == 0
    assert "unused tag" not in capsys.readouterr().err
    assert mm.main([str(path), "--host", str(tmp_path / "missing.md")]) == 2


def test_shipped_ip_licensing_example_runs_clean():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(IP_EXAMPLE), "--strict"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stderr == ""
    assert "### Revenue streams" in proc.stdout


@given(st.lists(st.sampled_from(["a", "b", "c"]), min_size=1, max_size=5))
def test_property_counts_per_unit_add_up_to_the_segments(labels):
    segments = [
        _segment(name=f"s{i}", unit_label=label, units=tagged(1000 * (i + 1), "S1"))
        for i, label in enumerate(labels)
    ]
    result = mm.evaluate(mm.parse_model(minimal_data(segment=segments)))
    by_unit = {label: tam for label, tam, _, _ in result.counts_by_unit}
    for label in set(labels):
        expected = sum(
            r.tam_count for r, lb in zip(result.segments, labels, strict=True) if lb == label
        )
        assert by_unit[label] == pytest.approx(expected)
    assert (result.tam_count is None) == (len(set(labels)) > 1)
