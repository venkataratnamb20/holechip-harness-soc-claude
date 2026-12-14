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
    assert "Selected: options 1 to 2 close the gap; record the choice as an ADR." in text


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
