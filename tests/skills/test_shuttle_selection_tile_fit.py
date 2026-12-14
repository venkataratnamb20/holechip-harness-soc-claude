"""Tests for skills/shuttle-selection/scripts/tile_fit.py.

Unit tests pin parsing, tile arithmetic, estimate mode (smallest fitting
configuration, slots when nothing fits) and fixed mode (gap and ranked
options); Hypothesis properties pin the invariants; behavioural tests run the
CLI on the examples shipped with the skill.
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
SKILL_DIR = REPO / "skills" / "shuttle-selection"
SCRIPT = SKILL_DIR / "scripts" / "tile_fit.py"
ESTIMATE_EXAMPLE = SKILL_DIR / "templates" / "tile-fit.toml"
FIXED_EXAMPLE = SKILL_DIR / "templates" / "tile-fit-fixed.toml"


def _load():
    """Load the script as a module without making skills/ a package."""
    spec = importlib.util.spec_from_file_location("npu_skill_tile_fit", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


tf = _load()


def tagged(value, tag):
    """Build the TOML-shaped mapping for one tagged number."""
    return {"value": value, "tag": tag}


def data(mode="estimate", cell=0.012, **overrides):
    """A valid mapping: 100 x 100 um tiles (0.01 mm2), utilisation 50%."""
    result = {
        "meta": {"mode": mode, "utilisation": tagged(0.5, "A2")},
        "tags": {"S1": "tile size", "A1": "cell area", "A2": "utilisation", "A3": "x", "A4": "y"},
        "tile": {
            "width_um": tagged(100, "S1"),
            "height_um": tagged(100, "S1"),
            "configs": ["1x1", "1x2", "2x2"],
        },
        "design": {"cell_area_mm2": tagged(cell, "A1")},
    }
    result.update(overrides)
    return result


def fixed(tiles="1x2", options=None, **extra):
    """A fixed-mode mapping with two options by default."""
    block = {"tiles": tiles, **extra}
    opts = (
        options
        if options is not None
        else [
            {"name": "Trim SRAM", "saving_mm2": tagged(0.001, "A3"), "impact": "Smaller buffer"},
            {"name": "Halve array", "saving_mm2": tagged(0.0015, "A4"), "impact": "Half speed"},
        ]
    )
    return data("fixed", fixed=block, option=opts)


def _errors(mapping):
    with pytest.raises(tf.ModelError) as info:
        tf.parse_model(mapping)
    return "\n".join(info.value.errors)


def write(tmp_path, text):
    """Write a TOML file and return its path."""
    path = tmp_path / "tile.toml"
    path.write_text(text, encoding="utf-8")
    return path


MINIMAL_TOML = """
[meta]
mode = "estimate"
utilisation = { value = 0.5, tag = "A2" }

[tags]
S1 = "tile size"
A1 = "cell area"
A2 = "utilisation"

[tile]
width_um = { value = 100, tag = "S1" }
height_um = { value = 100, tag = "S1" }
configs = ["1x1", "2x2"]

[design]
cell_area_mm2 = { value = 0.004, tag = "A1" }
"""


# --- formatting and tile arithmetic ---------------------------------------------------


def test_area_text_and_percent():
    assert tf.area_text(0.018036) == "0.0180 mm2"
    assert tf.area_text(15) == "15.0000 mm2"
    assert tf.percent(0.6) == "60%"


@pytest.mark.parametrize(("config", "count"), [("1x1", 1), ("2x2", 4), ("8x2", 16)])
def test_tile_count(config, count):
    assert tf.tile_count(config) == count


# --- parsing --------------------------------------------------------------------------


def test_parse_model_builds_typed_model():
    model = tf.parse_model(data())
    assert model.mode == "estimate"
    assert model.tile_area == pytest.approx(0.01)
    assert model.configs == ("1x1", "1x2", "2x2")
    assert model.cell_area == tf.Tagged(0.012, ("A1",))
    assert model.slots == 1


def test_tag_lists_are_accepted():
    mapping = data(design={"cell_area_mm2": tagged(0.01, ["A1", "A3"])})
    assert tf.parse_model(mapping).cell_area.tags == ("A1", "A3")


@pytest.mark.parametrize(
    ("overrides", "fragment"),
    [
        ({"meta": "x"}, "[meta] must be a table"),
        ({"meta": {"mode": "guess", "utilisation": tagged(0.5, "A2")}}, "meta.mode"),
        ({"meta": {"mode": "estimate", "utilisation": tagged(0, "A2")}}, "meta.utilisation"),
        ({"meta": {"mode": "estimate", "utilisation": tagged(1.5, "A2")}}, "meta.utilisation"),
        ({"tags": "x"}, "[tags] must be a table"),
        ({"tags": {"Q1": "bad"}}, "tags.Q1"),
        ({"tags": {"S1": ""}}, "tags.S1"),
        ({"tile": "x"}, "[tile] must be a table"),
        ({"tile": {"height_um": tagged(1, "S1"), "configs": ["1x1"]}}, "tile.width_um"),
        (
            {
                "tile": {
                    "width_um": tagged(0, "S1"),
                    "height_um": tagged(1, "S1"),
                    "configs": ["1x1"],
                }
            },
            "tile.width_um.value must be > 0",
        ),
        (
            {"tile": {"width_um": tagged(1, "S1"), "height_um": tagged(1, "S1"), "configs": []}},
            "tile.configs",
        ),
        (
            {
                "tile": {
                    "width_um": tagged(1, "S1"),
                    "height_um": tagged(1, "S1"),
                    "configs": ["1x1", "big"],
                }
            },
            "tile.configs[2]",
        ),
        (
            {
                "tile": {
                    "width_um": tagged(1, "S1"),
                    "height_um": tagged(1, "S1"),
                    "configs": ["1x1", "1x1"],
                }
            },
            "duplicate tile configuration '1x1'",
        ),
        ({"design": "x"}, "[design] must be a table"),
        ({"design": {}}, "design.cell_area_mm2"),
        ({"design": {"cell_area_mm2": tagged(1, "A9")}}, "design.cell_area_mm2.tag"),
        ({"design": {"cell_area_mm2": tagged(10**400, "A1")}}, "too large"),
        ({"design": {"cell_area_mm2": tagged(math.nan, "A1")}}, "must be finite"),
        ({"design": {"cell_area_mm2": tagged(True, "A1")}}, "must be a number"),
        (
            {"design": {"cell_area_mm2": tagged(-1, "A1")}},
            "design.cell_area_mm2.value must be >= 0",
        ),
        ({"design": {"cell_area_mm2": tagged(1, "bad")}}, "must look like S1 or A1"),
        ({"design": {"cell_area_mm2": tagged(1, [])}}, "must name at least one tag"),
    ],
)
def test_parse_model_rejects_bad_tables(overrides, fragment):
    assert fragment in _errors(data(**overrides))


@pytest.mark.parametrize(
    ("block", "fragment"),
    [
        (None, "fixed mode needs a [fixed] table"),
        ("x", "[fixed] must be a table"),
        ({}, "[fixed] needs exactly one of tiles or area_mm2"),
        ({"tiles": "1x2", "area_mm2": tagged(1, "A3")}, "exactly one of tiles or area_mm2"),
        ({"tiles": "4x2"}, "fixed.tiles '4x2' is not one of tile.configs"),
        ({"area_mm2": tagged(0, "A3")}, "fixed.area_mm2.value must be > 0"),
        ({"tiles": "1x2", "slots": 0}, "fixed.slots must be a whole number >= 1"),
        ({"tiles": "1x2", "slots": True}, "fixed.slots must be a whole number >= 1"),
    ],
)
def test_fixed_block_rules(block, fragment):
    mapping = data("fixed")
    if block is not None:
        mapping["fixed"] = block
    assert fragment in _errors(mapping)


@pytest.mark.parametrize(
    ("options", "fragment"),
    [
        ("x", "[[option]] must be a list"),
        (["x"], "option[1] must be a table"),
        ([{"saving_mm2": tagged(1, "A3")}], "option[1].name"),
        ([{"name": "a"}], "option[1].saving_mm2"),
        ([{"name": "a", "saving_mm2": tagged(1, "A3"), "impact": 5}], "option[1].impact"),
        (
            [
                {"name": "a", "saving_mm2": tagged(1, "A3")},
                {"name": "a", "saving_mm2": tagged(1, "A3")},
            ],
            "duplicate option name 'a'",
        ),
    ],
)
def test_option_rules(options, fragment):
    assert fragment in _errors(fixed(options=options))


def test_parse_model_rejects_a_document_that_is_not_a_table():
    assert "must be a TOML table" in _errors(["x"])


# --- estimate mode ----------------------------------------------------------------------


def test_estimate_picks_the_smallest_configuration_that_fits():
    result = tf.evaluate(tf.parse_model(data(cell=0.012)))
    assert [(r.config, r.fits) for r in result.rows] == [
        ("1x1", False),
        ("1x2", False),
        ("2x2", True),
    ]
    assert result.recommended == "2x2"
    assert result.slots == 1
    assert result.fill == pytest.approx(0.6)
    assert result.headroom == pytest.approx(0.008)
    assert result.fits is True


def test_estimate_needs_slots_when_nothing_fits():
    result = tf.evaluate(tf.parse_model(data(cell=0.05)))
    assert result.recommended == "2x2"
    assert result.slots == 3
    assert result.fits is False
    assert result.gap == pytest.approx(0.03)


def test_estimate_ranks_options_against_the_largest_configuration():
    mapping = data(cell=0.022)
    mapping["option"] = [{"name": "Trim", "saving_mm2": tagged(0.003, "A3")}]
    result = tf.evaluate(tf.parse_model(mapping))
    assert result.gap == pytest.approx(0.002)
    assert [o.closes for o in result.options] == ["Yes"]


def test_configurations_are_sorted_by_area_whatever_the_input_order():
    mapping = data(cell=0.004)
    mapping["tile"]["configs"] = ["2x2", "1x1"]
    result = tf.evaluate(tf.parse_model(mapping))
    assert [r.config for r in result.rows] == ["1x1", "2x2"]
    assert result.recommended == "1x1"


# --- fixed mode -------------------------------------------------------------------------


def test_fixed_mode_reports_gap_and_ranked_options():
    result = tf.evaluate(tf.parse_model(fixed()))
    assert result.capacity == pytest.approx(0.01)
    assert result.gap == pytest.approx(0.002)
    assert result.fits is False
    names = [o.option.name for o in result.options]
    assert names == ["Halve array", "Trim SRAM"]
    assert [o.closes for o in result.options] == ["No", "Yes"]
    assert result.options[1].cumulative == pytest.approx(0.0025)
    assert result.closed is True


def test_fixed_mode_marks_options_after_the_gap_closes_as_not_needed():
    opts = [
        {"name": "Big", "saving_mm2": tagged(0.005, "A3")},
        {"name": "Small", "saving_mm2": tagged(0.001, "A4")},
    ]
    result = tf.evaluate(tf.parse_model(fixed(options=opts)))
    assert [o.closes for o in result.options] == ["Yes", "Not needed"]


def test_fixed_mode_with_too_few_savings_leaves_a_remaining_gap():
    opts = [{"name": "Tiny", "saving_mm2": tagged(0.0005, "A3")}]
    result = tf.evaluate(tf.parse_model(fixed(options=opts)))
    assert result.closed is False
    assert result.remaining == pytest.approx(0.0015)


def test_fixed_mode_that_fits_has_headroom_and_no_gap():
    result = tf.evaluate(tf.parse_model(fixed(tiles="2x2", slots=2)))
    assert result.capacity == pytest.approx(0.04)
    assert result.fits is True
    assert result.headroom == pytest.approx(0.028)
    assert all(o.closes == "Not needed" for o in result.options)


def test_fixed_mode_with_an_area_instead_of_tiles():
    mapping = data("fixed", fixed={"area_mm2": tagged(0.03, "A3")})
    result = tf.evaluate(tf.parse_model(mapping))
    assert result.capacity == pytest.approx(0.015)
    assert result.capacity_tags == ("A2", "A3")


# --- rendering --------------------------------------------------------------------------


def test_render_estimate_markdown():
    model = tf.parse_model(data(cell=0.012))
    text = tf.render_markdown(model, tf.evaluate(model), "t.toml")
    assert "Generated by tile_fit.py from t.toml" in text
    assert "Tile: 100 x 100 um = 0.0100 mm2 per tile [S1]" in text
    assert "| Configuration | Tiles | Area | Usable at utilisation | Fits |" in text
    assert "| 2x2 | 4 | 0.0400 mm2 [S1] | 0.0200 mm2 [S1][A2] | Yes |" in text
    assert "Recommendation: 2x2 in 1 slot; fill 60% [S1][A1][A2]; headroom 0.0080 mm2" in text


def test_render_estimate_without_fit_names_slots():
    model = tf.parse_model(data(cell=0.05))
    text = tf.render_markdown(model, tf.evaluate(model), "t.toml")
    assert "Recommendation: 2x2 in 3 slots" in text
    assert "exceeds the largest configuration by 0.0300 mm2" in text


def test_render_fixed_markdown():
    model = tf.parse_model(fixed())
    text = tf.render_markdown(model, tf.evaluate(model), "t.toml")
    assert "Fixed: 1x2 in 1 slot; capacity 0.0100 mm2 [S1][A2]" in text
    assert "gap 0.0020 mm2 [S1][A1][A2]" in text
    assert "| Rank | Option | Saving | Cumulative | Closes gap | Impact |" in text
    assert "| 1 | Halve array | 0.0015 mm2 [A4] | 0.0015 mm2 [A4] | No | Half speed |" in text
    assert "By saving alone, options 1 to 2 close the gap. Choose by impact as well" in text


def test_render_fixed_markdown_when_options_fall_short_or_it_fits():
    short = tf.parse_model(fixed(options=[{"name": "Tiny", "saving_mm2": tagged(0.0005, "A3")}]))
    text = tf.render_markdown(short, tf.evaluate(short), "t.toml")
    assert "the options leave 0.0015 mm2" in text
    assert "| 1 | Tiny | 0.0005 mm2 [A3] | 0.0005 mm2 [A3] | No | n/a |" in text
    fits = tf.parse_model(fixed(tiles="2x2"))
    text = tf.render_markdown(fits, tf.evaluate(fits), "t.toml")
    assert "Fits: headroom 0.0080 mm2" in text
    no_options = tf.parse_model(fixed(options=[]))
    text = tf.render_markdown(no_options, tf.evaluate(no_options), "t.toml")
    assert "no options listed" in text


def test_result_to_dict_is_json_serialisable():
    model = tf.parse_model(fixed())
    payload = json.loads(json.dumps(tf.result_to_dict(model, tf.evaluate(model))))
    assert payload["mode"] == "fixed"
    assert payload["gap_mm2"] == pytest.approx(0.002)
    assert payload["options"][0]["name"] == "Halve array"
    assert payload["closed"] is True


def test_unused_tags():
    model = tf.parse_model(data())
    assert tf.unused_tags(model) == ("A3", "A4")


# --- I/O and CLI ------------------------------------------------------------------------


def test_main_estimate_and_json(tmp_path, capsys):
    path = write(tmp_path, MINIMAL_TOML)
    assert tf.main([str(path)]) == 0
    assert "Recommendation: 1x1 in 1 slot" in capsys.readouterr().out
    assert tf.main([str(path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["recommended"] == "1x1"


def test_main_strict_fails_when_the_design_does_not_fit(tmp_path, capsys):
    path = write(tmp_path, MINIMAL_TOML.replace("value = 0.004", "value = 0.05"))
    assert tf.main([str(path)]) == 0
    assert tf.main([str(path), "--strict"]) == 1


def test_main_usage_and_model_errors(tmp_path, capsys):
    assert tf.main([str(tmp_path / "missing.toml")]) == 2
    assert "cannot read" in capsys.readouterr().err
    assert tf.main([str(write(tmp_path, "[meta\n"))]) == 2
    assert "invalid TOML" in capsys.readouterr().err
    assert tf.main([str(write(tmp_path, MINIMAL_TOML.replace('"estimate"', '"x"')))]) == 1
    assert "meta.mode" in capsys.readouterr().err


def test_main_warns_on_unused_tags(tmp_path, capsys):
    text = MINIMAL_TOML.replace('A2 = "utilisation"', 'A2 = "utilisation"\nA7 = "spare"')
    assert tf.main([str(write(tmp_path, text))]) == 0
    assert "unused tag A7" in capsys.readouterr().err


@pytest.mark.parametrize("example", [ESTIMATE_EXAMPLE, FIXED_EXAMPLE])
def test_shipped_examples_run_clean(example):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(example)], capture_output=True, text=True, check=False
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stderr == ""


def test_shipped_estimate_example_uses_the_verified_sky130_tile():
    model = tf.read_model(ESTIMATE_EXAMPLE)
    assert (model.tile_width.value, model.tile_height.value) == (167, 108)
    assert model.configs == ("1x1", "1x2", "2x2", "3x2", "4x2", "6x2", "8x2")


# --- properties -------------------------------------------------------------------------


@given(
    cell=st.floats(min_value=0.0, max_value=1.0, allow_nan=False),
    utilisation=st.floats(min_value=0.05, max_value=1.0),
)
def test_property_estimate_recommendation_is_minimal_and_sufficient(cell, utilisation):
    mapping = data(cell=cell)
    mapping["meta"]["utilisation"] = tagged(utilisation, "A2")
    result = tf.evaluate(tf.parse_model(mapping))
    if result.fits:
        chosen = [r for r in result.rows if r.config == result.recommended][0]
        assert chosen.usable >= cell
        assert all(not r.fits for r in result.rows if r.area < chosen.area)
    else:
        largest = result.rows[-1]
        assert result.slots == math.ceil(round(cell / largest.usable, 9))
        assert result.slots * largest.usable >= cell - 1e-12


@given(st.lists(st.floats(min_value=0.0, max_value=0.01), min_size=0, max_size=6, unique=True))
def test_property_cumulative_savings_are_sorted_and_monotonic(savings):
    opts = [{"name": f"o{i}", "saving_mm2": tagged(s, "A3")} for i, s in enumerate(savings)]
    result = tf.evaluate(tf.parse_model(fixed(options=opts)))
    values = [o.option.saving.value for o in result.options]
    assert values == sorted(values, reverse=True)
    cumulative = [o.cumulative for o in result.options]
    assert cumulative == sorted(cumulative)


toml_like = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats() | st.text(max_size=5),
    lambda children: (
        st.lists(children, max_size=3) | st.dictionaries(st.text(max_size=12), children, max_size=4)
    ),
    max_leaves=12,
)


@given(
    st.dictionaries(
        st.sampled_from(["meta", "tags", "tile", "design", "fixed", "option"]), toml_like
    )
)
def test_property_parser_only_ever_raises_model_error(mapping):
    try:
        tf.parse_model(mapping)
    except tf.ModelError as error:
        assert error.errors


# --- exclusive groups, selected options and outlines (examples-findings I5, N3, I11) ---------


def grouped(**extra):
    """Fixed 1x2 (capacity 0.01 mm2, gap 0.002 mm2) with two alternatives in one group."""
    opts = [
        {"name": "Halve array", "saving_mm2": tagged(0.0015, "A4"), "exclusive_group": "array"},
        {"name": "Quarter array", "saving_mm2": tagged(0.0025, "A3"), "exclusive_group": "array"},
        {"name": "Trim SRAM", "saving_mm2": tagged(0.001, "A3"), **extra},
    ]
    return fixed(options=opts)


def test_exclusive_group_counts_one_option_per_group_but_lists_all():
    result = tf.evaluate(tf.parse_model(grouped()))
    names = [row.option.name for row in result.options]
    assert names == ["Quarter array", "Halve array", "Trim SRAM"]
    assert [row.counted for row in result.options] == [True, False, True]
    assert result.options[1].cumulative == pytest.approx(0.0025)
    assert result.options[1].closes == "Alternative (group array)"
    assert result.options[0].closes == "Yes"
    assert result.options[2].closes == "Not needed"


def test_exclusive_alternative_before_the_gap_closes_does_not_close_it():
    opts = [
        {"name": "Big A", "saving_mm2": tagged(0.0015, "A3"), "exclusive_group": "g"},
        {"name": "Big B", "saving_mm2": tagged(0.0014, "A4"), "exclusive_group": "g"},
        {"name": "Small", "saving_mm2": tagged(0.0006, "A4")},
    ]
    result = tf.evaluate(tf.parse_model(fixed(options=opts)))
    assert [row.closes for row in result.options] == ["No", "Alternative (group g)", "Yes"]
    assert result.closed is True
    assert result.remaining == 0.0


def test_render_shows_the_group_in_the_option_cell():
    model = tf.parse_model(grouped())
    text = tf.render_markdown(model, tf.evaluate(model), "t.toml")
    assert "| 2 | Halve array (group array) | 0.0015 mm2 [A4] | 0.0025 mm2 [A3] |" in text
    assert "Alternative (group array)" in text


@pytest.mark.parametrize(
    ("option", "fragment"),
    [
        ({"exclusive_group": ""}, "option[1].exclusive_group must be a non-empty string"),
        ({"exclusive_group": 3}, "option[1].exclusive_group must be a non-empty string"),
        ({"selected": "yes"}, "option[1].selected must be true or false"),
    ],
)
def test_group_and_selected_field_rules(option, fragment):
    opts = [{"name": "a", "saving_mm2": tagged(0.001, "A3"), **option}]
    assert fragment in _errors(fixed(options=opts))


def test_two_selected_options_in_one_group_are_an_error():
    opts = [
        {"name": "a", "saving_mm2": tagged(0.001, "A3"), "exclusive_group": "g", "selected": True},
        {"name": "b", "saving_mm2": tagged(0.002, "A4"), "exclusive_group": "g", "selected": True},
    ]
    assert "at most one selected option in exclusive_group 'g'" in _errors(fixed(options=opts))


def test_without_selected_options_the_verdict_asks_for_a_choice_by_impact():
    model = tf.parse_model(fixed())
    result = tf.evaluate(model)
    assert result.selected is None
    text = tf.render_markdown(model, result, "t.toml")
    assert "By saving alone, options 1 to 2 close the gap" in text
    assert "selected = true" in text


def test_selected_options_recompute_the_fit_in_one_file():
    model = tf.parse_model(grouped(selected=True))
    result = tf.evaluate(model)
    assert result.fits is False
    after = result.selected
    assert after is not None
    assert after.names == ("Trim SRAM",)
    assert after.cell_area == tf.Tagged(pytest.approx(0.011), ("A1", "A3"))
    assert after.result.fits is False
    assert after.result.gap == pytest.approx(0.001)
    text = tf.render_markdown(model, result, "t.toml")
    assert "Selected fit (options marked selected = true): Trim SRAM" in text
    assert "cell area 0.0110 mm2 [A1][A3]" in text
    assert "still a gap of 0.0010 mm2" in text


def test_selected_options_that_close_the_gap_report_a_fit():
    opts = [
        {"name": "Halve array", "saving_mm2": tagged(0.0015, "A4"), "selected": True},
        {"name": "Trim SRAM", "saving_mm2": tagged(0.001, "A3"), "selected": True},
    ]
    model = tf.parse_model(fixed(options=opts))
    result = tf.evaluate(model)
    assert result.selected.result.fits is True
    assert result.selected.cell_area.value == pytest.approx(0.0095)
    text = tf.render_markdown(model, result, "t.toml")
    assert "Selected fit (options marked selected = true): Halve array, Trim SRAM" in text
    assert "fits: headroom 0.0005 mm2" in text
    payload = tf.result_to_dict(model, result)
    assert payload["selected"]["names"] == ["Halve array", "Trim SRAM"]
    assert payload["selected"]["fits"] is True
    assert payload["options"][0]["selected"] is True


def test_selected_savings_never_drive_the_cell_area_below_zero():
    opts = [{"name": "Everything", "saving_mm2": tagged(1.0, "A3"), "selected": True}]
    result = tf.evaluate(tf.parse_model(fixed(options=opts)))
    assert result.selected.cell_area.value == 0.0


def test_estimate_mode_with_selected_options_recommends_a_smaller_configuration():
    mapping = data(cell=0.012)
    mapping["option"] = [{"name": "Trim", "saving_mm2": tagged(0.003, "A3"), "selected": True}]
    model = tf.parse_model(mapping)
    result = tf.evaluate(model)
    assert result.recommended == "2x2"
    assert result.selected.result.recommended == "1x2"
    text = tf.render_markdown(model, result, "t.toml")
    assert "Recommendation: 1x2 in 1 slot" in text


def test_strict_uses_the_selected_fit(tmp_path):
    base = MINIMAL_TOML.replace('"estimate"', '"fixed"').replace("value = 0.004", "value = 0.006")
    base += '\n[fixed]\ntiles = "1x1"\n'
    option = '\n[[option]]\nname = "Trim"\nsaving_mm2 = { value = 0.002, tag = "A1" }\n'
    assert tf.main([str(write(tmp_path, base + option)), "--strict"]) == 1
    chosen = option + "selected = true\n"
    assert tf.main([str(write(tmp_path, base + chosen)), "--strict"]) == 0


def test_outline_overrides_the_tile_product_for_its_configuration():
    mapping = data(cell=0.012)
    mapping["tags"]["S2"] = "block outline"
    mapping["tile"]["outlines"] = {
        "2x2": {"width_um": tagged(210, "S2"), "height_um": tagged(205, "S2")}
    }
    model = tf.parse_model(mapping)
    rows = {row.config: row for row in tf.evaluate(model).rows}
    assert rows["2x2"].area == pytest.approx(0.04305)
    assert rows["2x2"].tags == ("S2",)
    assert rows["1x2"].area == pytest.approx(0.02)
    assert rows["1x2"].tags == ("S1",)
    text = tf.render_markdown(model, tf.evaluate(model), "t.toml")
    assert "| 2x2 | 4 | 0.0430 mm2 [S2] | 0.0215 mm2 [S2][A2] | Yes |" in text
    assert tf.unused_tags(model) == ("A3", "A4")


def test_fixed_tiles_use_the_outline_area_and_tags():
    mapping = fixed(tiles="1x2")
    mapping["tags"]["S2"] = "block outline"
    mapping["tile"]["outlines"] = {
        "1x2": {"width_um": tagged(100, "S2"), "height_um": tagged(210, "S2")}
    }
    result = tf.evaluate(tf.parse_model(mapping))
    assert result.capacity == pytest.approx(0.0105)
    assert result.capacity_tags == ("S2", "A2")


@pytest.mark.parametrize(
    ("outlines", "fragment"),
    [
        ("x", "tile.outlines must be a table"),
        (
            {"9x9": {"width_um": tagged(1, "S1"), "height_um": tagged(1, "S1")}},
            "not one of tile.configs",
        ),
        ({"1x1": "x"}, "tile.outlines.1x1 must be a table"),
        (
            {"1x1": {"width_um": tagged(0, "S1"), "height_um": tagged(1, "S1")}},
            "width_um.value must be > 0",
        ),
    ],
)
def test_outline_rules(outlines, fragment):
    mapping = data()
    mapping["tile"]["outlines"] = outlines
    assert fragment in _errors(mapping)


def test_shipped_templates_use_the_sky130_digital_block_outlines():
    model = tf.read_model(ESTIMATE_EXAMPLE)
    rows = {row.config: row for row in tf.evaluate(model).rows}
    assert rows["2x2"].area == pytest.approx(334.88 * 225.76 / 1e6)
    assert rows["8x2"].area == pytest.approx(1378.16 * 225.76 / 1e6)
    fixed_model = tf.read_model(FIXED_EXAMPLE)
    assert any(option.selected for option in fixed_model.options)
    assert any(option.group for option in fixed_model.options)
    assert tf.evaluate(fixed_model).selected.result.fits is True


@given(
    st.lists(
        st.tuples(st.floats(min_value=0.0, max_value=0.01), st.sampled_from(["", "g", "h"])),
        min_size=0,
        max_size=6,
    )
)
def test_property_cumulative_counts_at_most_one_option_per_group(items):
    opts = [
        {"name": f"o{i}", "saving_mm2": tagged(s, "A3"), **({"exclusive_group": g} if g else {})}
        for i, (s, g) in enumerate(items)
    ]
    result = tf.evaluate(tf.parse_model(fixed(options=opts)))
    counted = [row for row in result.options if row.counted]
    groups = [row.option.group for row in counted if row.option.group]
    assert len(groups) == len(set(groups))
    total = math.fsum(row.option.saving.value for row in counted)
    assert (result.options[-1].cumulative if result.options else 0.0) == pytest.approx(total)


def test_template_outlines_match_the_lib_tile_table():
    """The tile-fit templates carry the Sky130 boxes of lib/npu_harness/tiles.py exactly."""
    from npu_harness import tiles

    spec = tiles.SPECS["sky130"]
    for example in (ESTIMATE_EXAMPLE, FIXED_EXAMPLE):
        model = tf.read_model(example)
        assert model.configs == spec.shapes
        assert {o.config: (o.width.value, o.height.value) for o in model.outlines} == dict(
            spec.shape_um
        )
