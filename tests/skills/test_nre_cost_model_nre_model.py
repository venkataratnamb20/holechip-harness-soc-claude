"""Tests for skills/nre-cost-model/scripts/nre_model.py.

Unit tests pin parsing, currency conversion, category roll-up, contingency and
break-even; Hypothesis properties pin the arithmetic invariants; behavioural
tests run the CLI on the example inputs shipped with the skill.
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
SKILL_DIR = REPO / "skills" / "nre-cost-model"
SCRIPT = SKILL_DIR / "scripts" / "nre_model.py"
EXAMPLE = SKILL_DIR / "templates" / "nre-inputs.toml"
OPEN_EXAMPLE = SKILL_DIR / "templates" / "nre-inputs-open-source.toml"


def _load():
    """Load the script as a module without making skills/ a package."""
    spec = importlib.util.spec_from_file_location("npu_skill_nre_model", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


nre = _load()


def tagged(value, tag):
    """Build the TOML-shaped mapping for one tagged number."""
    return {"value": value, "tag": tag}


def line(category="Silicon", item="Shuttle slot", quantity=1, unit_cost=1000.0, **extra):
    """Build one cost line mapping with tags A1 (quantity) and S1 (unit cost)."""
    data = {
        "category": category,
        "item": item,
        "quantity": tagged(quantity, "A1"),
        "unit_cost": tagged(unit_cost, "S1"),
    }
    data.update(extra)
    return data


def scenario(**changes):
    """Build one valid scenario mapping."""
    data = {
        "id": "pilot",
        "name": "Pilot tile",
        "contingency": tagged(0.2, "A2"),
        "line": [
            line(),
            line("People", "Design", quantity=10, unit_cost=100.0),
        ],
    }
    data.update(changes)
    return data


def model_data(**overrides):
    """Return a valid NRE input mapping; keyword overrides replace top-level keys."""
    data = {
        "meta": {"currency": "USD"},
        "tags": {
            "S1": "Shuttle price list",
            "A1": "Quantity",
            "A2": "Contingency",
            "A3": "EUR to USD rate",
            "A4": "ASP",
            "A5": "Unit cost",
        },
        "fx": {"EUR": tagged(1.1, "A3")},
        "scenario": [scenario()],
    }
    data.update(overrides)
    return data


MINIMAL_TOML = """
[meta]
currency = "USD"

[tags]
S1 = "Shuttle price list"
A1 = "Quantity"
A2 = "Contingency"
A3 = "EUR to USD"
A4 = "ASP"
A5 = "Unit cost"

[fx]
EUR = { value = 1.1, tag = "A3" }

[[scenario]]
id = "pilot"
name = "Pilot tile"
contingency = { value = 0.2, tag = "A2" }

  [[scenario.line]]
  category = "Silicon"
  item = "Shuttle tiles"
  currency = "EUR"
  quantity = { value = 4, tag = "A1" }
  unit_cost = { value = 50, tag = "S1" }

  [scenario.economics]
  asp = { value = 30, tag = "A4" }
  unit_cost = { value = 10, tag = "A5" }
"""


def write(tmp_path, text):
    """Write a TOML file and return its path."""
    path = tmp_path / "nre.toml"
    path.write_text(text, encoding="utf-8")
    return path


def _errors(data):
    with pytest.raises(nre.ModelError) as info:
        nre.parse_model(data)
    return "\n".join(info.value.errors)


# --- formatting ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "text"),
    [(0, "0"), (4, "4"), (18.5, "18.5"), (999, "999"), (1500, "1.50 K"), (2e6, "2.00 M")],
)
def test_quantity_text_keeps_small_quantities_exact(value, text):
    assert nre.quantity_text(value) == text


def test_money_and_tags_formatting():
    assert nre.money(1_250_000, "USD") == "USD 1.25 M"
    assert nre.money(12.5, "EUR") == "EUR 12.50"
    assert nre.format_tags(("S1", "A2")) == "[S1][A2]"
    assert nre.merge_tags(("A2", "S3"), ("S1",)) == ("S1", "S3", "A2")


# --- parsing -----------------------------------------------------------------------


def test_parse_model_builds_typed_model():
    model = nre.parse_model(model_data())
    assert model.currency == "USD"
    assert model.fx == (("EUR", nre.Tagged(1.1, ("A3",))),)
    pilot = model.scenarios[0]
    assert pilot.id == "pilot"
    assert pilot.lines[0].currency == "USD"
    assert pilot.economics is None


def test_parse_model_defaults_currency_and_allows_missing_fx():
    data = model_data(meta=None)
    del data["fx"]
    model = nre.parse_model(data)
    assert model.currency == "USD"
    assert model.fx == ()


@pytest.mark.parametrize(
    ("overrides", "fragment"),
    [
        ({"meta": "x"}, "[meta] must be a table"),
        ({"meta": {"currency": "usd"}}, "meta.currency"),
        ({"tags": "x"}, "[tags] must be a table"),
        ({"tags": {"Z9": "bad"}}, "tags.Z9"),
        ({"tags": {"S1": " "}}, "tags.S1"),
        ({"fx": "x"}, "[fx] must be a table"),
        ({"fx": {"EUR": tagged(0, "A3")}}, "fx.EUR.value must be > 0"),
        ({"fx": {"USD": tagged(1, "A3")}}, "fx.USD"),
        ({"fx": {"euro": tagged(1, "A3")}}, "fx.euro"),
        ({"scenario": []}, "at least one [[scenario]]"),
        ({"scenario": "x"}, "at least one [[scenario]]"),
        ({"scenario": ["x"]}, "scenario[1] must be a table"),
    ],
)
def test_parse_model_rejects_bad_top_level_tables(overrides, fragment):
    assert fragment in _errors(model_data(**overrides))


@pytest.mark.parametrize(
    ("changes", "fragment"),
    [
        ({"id": "Pilot Tile"}, "scenario[1].id"),
        ({"id": 3}, "scenario[1].id"),
        ({"name": ""}, "scenario[1].name"),
        ({"contingency": tagged(1.5, "A2")}, "scenario[1].contingency.value"),
        ({"contingency": None}, "scenario[1].contingency"),
        ({"line": []}, "scenario[1] needs at least one [[scenario.line]]"),
        ({"line": ["x"]}, "scenario[1].line[1] must be a table"),
        ({"line": [line(category="Wafers")]}, "scenario[1].line[1].category"),
        ({"line": [line(item="")]}, "scenario[1].line[1].item"),
        ({"line": [line(quantity=-1)]}, "scenario[1].line[1].quantity.value"),
        ({"line": [line(quantity=True)]}, "scenario[1].line[1].quantity.value"),
        ({"line": [line(quantity=10**400)]}, "too large"),
        ({"line": [line(unit_cost=math.inf)]}, "scenario[1].line[1].unit_cost.value"),
        ({"line": [line(currency="GBP")]}, "scenario[1].line[1].currency GBP has no rate"),
        ({"line": [line(currency=5)]}, "scenario[1].line[1].currency"),
        ({"economics": "x"}, "scenario[1].economics must be a table"),
        ({"economics": {"asp": tagged(1, "A4")}}, "scenario[1].economics.unit_cost"),
    ],
)
def test_parse_model_rejects_bad_scenarios(changes, fragment):
    assert fragment in _errors(model_data(scenario=[scenario(**changes)]))


def test_parse_model_rejects_undefined_and_malformed_tags():
    bad = line()
    bad["quantity"] = tagged(1, "A99")
    bad["unit_cost"] = {"value": 1}
    text = _errors(model_data(scenario=[scenario(line=[bad])]))
    assert "quantity.tag A99 is not defined" in text
    assert "unit_cost.tag must look like S1 or A1" in text


def test_parse_model_rejects_duplicate_scenario_ids():
    assert "duplicate scenario id 'pilot'" in _errors(model_data(scenario=[scenario(), scenario()]))


def test_parse_model_rejects_a_document_that_is_not_a_table():
    assert "must be a TOML table" in _errors("nope")


# --- arithmetic --------------------------------------------------------------------


def test_line_cost_converts_currency_and_carries_tags():
    model = nre.parse_model(model_data(scenario=[scenario(line=[line(currency="EUR")])]))
    result = nre.evaluate_scenario(model, model.scenarios[0])
    only = result.lines[0]
    assert only.cost == pytest.approx(1000.0 * 1.1)
    assert only.tags == ("S1", "A1", "A3")


def test_evaluate_scenario_rolls_up_categories_contingency_and_total():
    model = nre.parse_model(model_data())
    result = nre.evaluate_scenario(model, model.scenarios[0])
    assert result.by_category == (("Silicon", 1000.0), ("People", 1000.0))
    assert result.subtotal == pytest.approx(2000.0)
    assert result.contingency == pytest.approx(400.0)
    assert result.total == pytest.approx(2400.0)
    assert result.tags == ("S1", "A1", "A2")
    assert result.break_even is None
    assert result.margin is None


def test_break_even_units_rounds_up():
    economics = nre.Economics(nre.Tagged(30.0, ("A4",)), nre.Tagged(10.0, ("A5",)))
    assert nre.break_even_units(2400.0, economics) == (120, 20.0)
    assert nre.break_even_units(2401.0, economics) == (121, 20.0)


def test_break_even_is_none_without_positive_margin():
    economics = nre.Economics(nre.Tagged(10.0, ("A4",)), nre.Tagged(10.0, ("A5",)))
    assert nre.break_even_units(2400.0, economics) == (None, 0.0)


def test_evaluate_scenario_notes_missing_margin():
    economics = {"asp": tagged(5, "A4"), "unit_cost": tagged(9, "A5")}
    model = nre.parse_model(model_data(scenario=[scenario(economics=economics)]))
    result = nre.evaluate_scenario(model, model.scenarios[0])
    assert result.break_even is None
    assert any("no break-even" in note for note in result.notes)


def test_evaluate_returns_one_result_per_scenario():
    second = scenario(id="production", name="Full mask")
    model = nre.parse_model(model_data(scenario=[scenario(), second]))
    assert [r.scenario.id for r in nre.evaluate(model)] == ["pilot", "production"]


def test_unused_tags_reports_defined_but_unreferenced_tags():
    model = nre.parse_model(model_data())
    assert nre.unused_tags(model) == ("A4", "A5")


# --- rendering ---------------------------------------------------------------------


def test_render_markdown_has_scenario_tables_and_comparison():
    economics = {"asp": tagged(30, "A4"), "unit_cost": tagged(10, "A5")}
    eur_line = line(currency="EUR", unit_cost=50, quantity=4)
    model = nre.parse_model(model_data(scenario=[scenario(line=[eur_line], economics=economics)]))
    text = nre.render_markdown(model, nre.evaluate(model), "nre.toml")
    assert "Generated by nre_model.py from nre.toml" in text
    assert "### Scenario `pilot`: Pilot tile" in text
    assert "| Category | Item | Quantity | Unit cost | Cost (USD) | Tags |" in text
    assert (
        "| Silicon | Shuttle slot | 4 [A1] | EUR 50.00 [S1] | USD 220.00 | [S1][A1][A3] |" in text
    )
    assert "| **Subtotal** |" in text
    assert "| Contingency | 20% [A2] of subtotal |" in text
    assert "| **Total NRE** |" in text
    assert "Break-even: 14 units at a unit margin of USD 20.00 [A4][A5]" in text
    assert "### Scenario comparison" in text
    assert (
        "| `pilot` | n/a | USD 264.00 [S1][A1][A2][A3] | Silicon "
        "| 14 [S1][A1][A2][A3][A4][A5] | n/a |" in text
    )


def test_render_markdown_reports_missing_break_even():
    model = nre.parse_model(model_data())
    text = nre.render_markdown(model, nre.evaluate(model), "nre.toml")
    assert "| n/a |" in text
    assert "Break-even:" not in text


def test_render_markdown_shows_notes():
    economics = {"asp": tagged(5, "A4"), "unit_cost": tagged(9, "A5")}
    model = nre.parse_model(model_data(scenario=[scenario(economics=economics)]))
    text = nre.render_markdown(model, nre.evaluate(model), "nre.toml")
    assert "Note: unit margin" in text


def test_results_to_dict_is_json_serialisable():
    model = nre.parse_model(model_data())
    payload = json.loads(json.dumps(nre.results_to_dict(model, nre.evaluate(model))))
    first = payload["scenarios"][0]
    assert first["total"] == pytest.approx(2400.0)
    assert first["by_category"] == {"Silicon": 1000.0, "People": 1000.0}
    assert payload["unused_tags"] == ["A4", "A5"]


# --- I/O and CLI -------------------------------------------------------------------


def test_main_prints_markdown(tmp_path, capsys):
    assert nre.main([str(write(tmp_path, MINIMAL_TOML))]) == 0
    out = capsys.readouterr().out
    assert "| **Total NRE** |" in out
    assert "Break-even: 14 units" in out


def test_main_json(tmp_path, capsys):
    assert nre.main([str(write(tmp_path, MINIMAL_TOML)), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["scenarios"][0]["break_even"] == 14


def test_main_missing_file_is_a_usage_error(tmp_path, capsys):
    assert nre.main([str(tmp_path / "missing.toml")]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_main_bad_toml_is_a_usage_error(tmp_path, capsys):
    assert nre.main([str(write(tmp_path, "[[scenario]\n"))]) == 2
    assert "invalid TOML" in capsys.readouterr().err


def test_main_invalid_model_exits_one(tmp_path, capsys):
    assert nre.main([str(write(tmp_path, MINIMAL_TOML.replace('"Silicon"', '"Wafers"')))]) == 1
    assert "category" in capsys.readouterr().err


def test_main_warns_on_unused_tags(tmp_path, capsys):
    text = MINIMAL_TOML.replace('A5 = "Unit cost"', 'A5 = "Unit cost"\nA6 = "Spare"')
    assert nre.main([str(write(tmp_path, text))]) == 0
    assert "unused tag A6" in capsys.readouterr().err


def test_shipped_example_runs_as_a_subprocess():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(EXAMPLE)], capture_output=True, text=True, check=False
    )
    assert proc.returncode == 0, proc.stderr
    assert "### Scenario comparison" in proc.stdout
    assert proc.stderr == ""


def test_shipped_example_covers_pilot_and_production():
    model = nre.read_model(EXAMPLE)
    ids = [scenario.id for scenario in model.scenarios]
    assert ids[0].startswith("pilot")
    assert any(identifier.startswith("production") for identifier in ids)


# --- properties --------------------------------------------------------------------

amounts = st.floats(min_value=0.0, max_value=1e9, allow_nan=False, allow_infinity=False)
fractions = st.floats(min_value=0.0, max_value=1.0, allow_nan=False)
categories = st.sampled_from(nre.CATEGORIES)


@given(
    st.lists(st.tuples(categories, amounts, amounts), min_size=1, max_size=8),
    fractions,
)
def test_property_totals_are_consistent(rows, contingency):
    lines = tuple(
        nre.Line(cat, f"item {i}", nre.Tagged(q, ("A1",)), nre.Tagged(u, ("S1",)), "USD")
        for i, (cat, q, u) in enumerate(rows)
    )
    model = nre.Model("USD", (("S1", "s"), ("A1", "q"), ("A2", "c")), (), ())
    item = nre.Scenario("p", "P", nre.Tagged(contingency, ("A2",)), lines, None)
    result = nre.evaluate_scenario(model, item)
    assert result.subtotal >= 0
    assert math.isclose(
        sum(v for _, v in result.by_category), result.subtotal, rel_tol=1e-9, abs_tol=1e-6
    )
    assert math.isclose(
        result.total, result.subtotal * (1 + contingency), rel_tol=1e-9, abs_tol=1e-6
    )
    assert [c for c, _ in result.by_category] == [
        c for c in nre.CATEGORIES if c in {row[0] for row in rows}
    ]


@given(
    total=st.floats(min_value=0.0, max_value=1e9, allow_nan=False),
    asp=st.floats(min_value=0.01, max_value=1e4, allow_nan=False),
    cost_share=st.floats(min_value=0.0, max_value=0.99),
)
def test_property_break_even_is_the_smallest_covering_volume(total, asp, cost_share):
    economics = nre.Economics(nre.Tagged(asp, ("A4",)), nre.Tagged(asp * cost_share, ("A5",)))
    units, margin = nre.break_even_units(total, economics)
    assert units is not None
    tolerance = 1e-6 * max(total, 1.0)
    assert units * margin >= total - tolerance
    assert units == 0 or (units - 1) * margin < total + tolerance


toml_like = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats() | st.text(max_size=5),
    lambda children: (
        st.lists(children, max_size=3) | st.dictionaries(st.text(max_size=12), children, max_size=4)
    ),
    max_leaves=12,
)


@given(st.dictionaries(st.sampled_from(["meta", "tags", "fx", "scenario", "x"]), toml_like))
def test_property_parser_only_ever_raises_model_error(data):
    try:
        nre.parse_model(data)
    except nre.ModelError as error:
        assert error.errors


# --- tag lists -----------------------------------------------------------------------


def test_a_value_may_carry_a_list_of_tags():
    tagged_line = line()
    tagged_line["unit_cost"] = tagged(1000.0, ["S1", "A2"])
    model = nre.parse_model(model_data(scenario=[scenario(line=[tagged_line])]))
    assert model.scenarios[0].lines[0].unit_cost.tags == ("S1", "A2")
    result = nre.evaluate_scenario(model, model.scenarios[0])
    assert result.lines[0].tags == ("S1", "A1", "A2")


@pytest.mark.parametrize(
    ("tag", "fragment"),
    [
        ([], "unit_cost.tag must name at least one tag"),
        (["S1", "Z1"], "unit_cost.tag[2] must look like S1 or A1"),
        (["S9"], "unit_cost.tag[1] S9 is not defined"),
    ],
)
def test_bad_tag_lists_are_rejected(tag, fragment):
    bad = line()
    bad["unit_cost"] = tagged(1, tag)
    assert fragment in _errors(model_data(scenario=[scenario(line=[bad])]))


# --- scenario kinds (pilot kinds from npu-state: open-shuttle, fpga, ...) -----------


@pytest.mark.parametrize("kind", nre.KINDS)
def test_every_documented_kind_is_accepted(kind):
    model = nre.parse_model(model_data(scenario=[scenario(kind=kind)]))
    assert model.scenarios[0].kind == kind


def test_unknown_kind_is_rejected():
    assert "scenario[1].kind must be one of" in _errors(
        model_data(scenario=[scenario(kind="wafer")])
    )


def test_fpga_scenario_with_silicon_cost_gets_a_note():
    model = nre.parse_model(model_data(scenario=[scenario(kind="fpga")]))
    result = nre.evaluate_scenario(model, model.scenarios[0])
    assert any("Silicon cost" in note for note in result.notes)


def test_fpga_scenario_without_silicon_has_no_note():
    boards = [line("Boards", "FPGA board"), line("People", "Design")]
    model = nre.parse_model(model_data(scenario=[scenario(kind="fpga", line=boards)]))
    assert nre.evaluate_scenario(model, model.scenarios[0]).notes == ()


def test_kind_appears_in_heading_and_comparison():
    model = nre.parse_model(model_data(scenario=[scenario(kind="open-shuttle")]))
    text = nre.render_markdown(model, nre.evaluate(model), "nre.toml")
    assert "### Scenario `pilot` (open-shuttle): Pilot tile" in text
    assert "| `pilot` | open-shuttle |" in text


# --- recurring rounds (for example a yearly course shuttle) -------------------------


def test_per_round_lines_multiply_by_tagged_rounds():
    lines = [line(per_round=True), line("People", "Design", quantity=10, unit_cost=100.0)]
    data = model_data(scenario=[scenario(rounds=tagged(3, "A2"), line=lines)])
    model = nre.parse_model(data)
    result = nre.evaluate_scenario(model, model.scenarios[0])
    assert result.lines[0].cost == pytest.approx(3000.0)
    assert result.lines[0].tags == ("S1", "A1", "A2")
    assert result.lines[1].cost == pytest.approx(1000.0)
    text = nre.render_markdown(model, nre.evaluate(model), "nre.toml")
    assert "| Silicon | Shuttle slot | 1 [A1] per round × 3 [A2] rounds |" in text


@pytest.mark.parametrize(
    ("changes", "fragment"),
    [
        ({"line": [line(per_round=True)]}, "scenario[1].line[1].per_round needs scenario.rounds"),
        ({"line": [line(per_round="yes")]}, "scenario[1].line[1].per_round must be true or false"),
        ({"rounds": tagged(0, "A2")}, "scenario[1].rounds.value must be a whole number >= 1"),
        ({"rounds": tagged(2.5, "A2")}, "scenario[1].rounds.value must be a whole number >= 1"),
        ({"rounds": 3}, "scenario[1].rounds must be a table"),
    ],
)
def test_round_rules_are_enforced(changes, fragment):
    assert fragment in _errors(model_data(scenario=[scenario(**changes)]))


# --- minimum charges (for example a minimum billable MPW area) ----------------------


def test_minimum_charge_applies_when_it_binds():
    area = line(quantity=0.5, unit_cost=2800.0, minimum=tagged(0.8, "S1"))
    model = nre.parse_model(model_data(scenario=[scenario(line=[area])]))
    result = nre.evaluate_scenario(model, model.scenarios[0])
    assert result.lines[0].cost == pytest.approx(0.8 * 2800.0)
    assert result.lines[0].charged == pytest.approx(0.8)
    text = nre.render_markdown(model, nre.evaluate(model), "nre.toml")
    assert "| 0.5 [A1] (minimum 0.8 [S1] charged) |" in text


def test_minimum_charge_is_ignored_when_it_does_not_bind():
    area = line(quantity=2.0, unit_cost=100.0, minimum=tagged(0.8, "A3"))
    data = model_data(scenario=[scenario(line=[area])])
    model = nre.parse_model(data)
    result = nre.evaluate_scenario(model, model.scenarios[0])
    assert result.lines[0].cost == pytest.approx(200.0)
    assert result.lines[0].tags == ("S1", "A1")
    assert "A3" not in nre.unused_tags(model)


def test_negative_minimum_is_rejected():
    area = line(minimum=tagged(-1, "S1"))
    assert "scenario[1].line[1].minimum.value" in _errors(
        model_data(scenario=[scenario(line=[area])])
    )


# --- adoption (open-source, academic or internal: cost per adopter) -----------------


def test_adoption_block_gives_cost_per_adopter():
    adoption = {"label": "tape-out", "count": tagged(40, "A4")}
    model = nre.parse_model(model_data(scenario=[scenario(adoption=adoption)]))
    result = nre.evaluate_scenario(model, model.scenarios[0])
    assert result.cost_per_adopter == pytest.approx(2400.0 / 40)
    text = nre.render_markdown(model, nre.evaluate(model), "nre.toml")
    assert "Cost per tape-out: USD 60.00 [S1][A1][A2][A4]" in text
    assert "| USD 60.00 per tape-out [S1][A1][A2][A4] |" in text
    payload = nre.results_to_dict(model, nre.evaluate(model))
    assert payload["scenarios"][0]["cost_per_adopter"] == pytest.approx(60.0)
    assert payload["scenarios"][0]["adoption_label"] == "tape-out"


@pytest.mark.parametrize(
    ("adoption", "fragment"),
    [
        ("x", "scenario[1].adoption must be a table"),
        ({"count": tagged(4, "A4")}, "scenario[1].adoption.label"),
        (
            {"label": "user", "count": tagged(0, "A4")},
            "scenario[1].adoption.count.value must be > 0",
        ),
    ],
)
def test_adoption_rules_are_enforced(adoption, fragment):
    assert fragment in _errors(model_data(scenario=[scenario(adoption=adoption)]))


def test_results_to_dict_reports_kind_and_rounds():
    data = model_data(scenario=[scenario(kind="fpga", rounds=tagged(2, "A2"))])
    payload = nre.results_to_dict(nre.parse_model(data), nre.evaluate(nre.parse_model(data)))
    assert payload["scenarios"][0]["kind"] == "fpga"
    assert payload["scenarios"][0]["rounds"] == 2
    assert payload["scenarios"][0]["cost_per_adopter"] is None


def test_shipped_open_source_example_runs_clean():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(OPEN_EXAMPLE)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stderr == ""
    assert "Cost per" in proc.stdout
    kinds = [s.kind for s in nre.read_model(OPEN_EXAMPLE).scenarios]
    assert kinds[0] == "fpga"


def test_shipped_examples_declare_a_kind_for_every_scenario():
    for path in (EXAMPLE, OPEN_EXAMPLE):
        assert all(s.kind in nre.KINDS for s in nre.read_model(path).scenarios), path


@given(
    rounds=st.integers(min_value=1, max_value=20),
    quantity=st.floats(min_value=0.0, max_value=1e4, allow_nan=False),
    minimum=st.floats(min_value=0.0, max_value=1e4, allow_nan=False),
)
def test_property_rounds_and_minimum_scale_costs(rounds, quantity, minimum):
    item = nre.Line(
        "Silicon",
        "area",
        nre.Tagged(quantity, ("A1",)),
        nre.Tagged(10.0, ("S1",)),
        "USD",
        True,
        nre.Tagged(minimum, ("S1",)),
    )
    model = nre.Model("USD", (("S1", "s"), ("A1", "q"), ("A2", "r")), (), ())
    result = nre.evaluate_line(model, item, nre.Tagged(float(rounds), ("A2",)))
    assert result.charged == max(quantity, minimum)
    assert math.isclose(
        result.cost, max(quantity, minimum) * 10.0 * rounds, rel_tol=1e-12, abs_tol=1e-9
    )


# --- automotive qualification (AEC-Q100) --------------------------------------------


def test_qualification_is_a_cost_category_after_test():
    assert "Qualification" in nre.CATEGORIES
    assert nre.CATEGORIES.index("Qualification") == nre.CATEGORIES.index("Test") + 1
    qual = line("Qualification", "AEC-Q100 stress tests", quantity=1, unit_cost=5000.0)
    model = nre.parse_model(model_data(scenario=[scenario(line=[line(), qual])]))
    result = nre.evaluate_scenario(model, model.scenarios[0])
    assert result.by_category == (("Silicon", 1000.0), ("Qualification", 5000.0))


def test_break_even_is_at_least_one_unit_for_any_positive_nre():
    economics = nre.Economics(nre.Tagged(3113.0, ("A4",)), nre.Tagged(0.0, ("A5",)))
    assert nre.break_even_units(1.5561285848141932e-06, economics)[0] == 1


def test_break_even_ignores_floating_point_noise():
    # 0.07 / 0.01 evaluates to 7.000000000000001, so a bare ceil gives 8.
    economics = nre.Economics(nre.Tagged(0.01, ("A4",)), nre.Tagged(0.0, ("A5",)))
    assert nre.break_even_units(0.07, economics)[0] == 7


# --- examples-findings N9, I15, A7: IP licensing, cited tags, the Qualification header ------

IP_EXAMPLE = SKILL_DIR / "templates" / "nre-inputs-ip-licensing.toml"


def licensing_model(**licensing):
    """Scenario total USD 2,400 (subtotal 2,000 plus 20%); licensing block from kwargs."""
    return nre.parse_model(model_data(scenario=[scenario(kind="none", licensing=licensing)]))


def test_licence_fees_and_royalties_recover_the_nre():
    model = licensing_model(
        licence_fee=tagged(1000.0, "A4"), licensees=tagged(2, "A1"), royalty=tagged(0.5, "A5")
    )
    result = nre.evaluate_scenario(model, model.scenarios[0])
    lic = result.licensing
    assert lic.fee_licensees == 3
    assert lic.fees == pytest.approx(2000.0)
    assert lic.remaining == pytest.approx(400.0)
    assert lic.royalty_units == 800
    text = nre.render_markdown(model, nre.evaluate(model), "nre.toml")
    assert (
        "Licence fees: USD 1.00 K [A4] per licensee; fees alone recover the NRE at 3 licensees"
        in text
    )
    assert "With 2 [A1] licensees, fees bring USD 2.00 K [A1][A4]" in text
    assert "NRE left to recover is USD 400.00" in text
    assert (
        "Royalties: USD 0.50 [A5] per licensee unit; the NRE left is recovered after "
        "800 royalty-bearing units" in text
    )
    assert "| 800 royalty units [S1][A1][A2][A4][A5] |" in text
    payload = nre.results_to_dict(model, nre.evaluate(model))
    assert payload["scenarios"][0]["licensing"]["royalty_units"] == 800


def test_fees_that_cover_the_nre_leave_royalties_as_margin():
    model = licensing_model(
        licence_fee=tagged(2000.0, "A4"), licensees=tagged(2, "A1"), royalty=tagged(0.5, "A5")
    )
    result = nre.evaluate_scenario(model, model.scenarios[0])
    assert result.licensing.remaining == 0.0
    assert result.licensing.royalty_units == 0
    text = nre.render_markdown(model, nre.evaluate(model), "nre.toml")
    assert "the licence fees already cover the NRE" in text


def test_royalty_only_and_fee_only_licensing():
    royalty = licensing_model(royalty=tagged(0.5, "A5"))
    result = nre.evaluate_scenario(royalty, royalty.scenarios[0])
    assert result.licensing.royalty_units == 4800
    assert result.licensing.fee_licensees is None and result.licensing.fees is None
    text = nre.render_markdown(royalty, nre.evaluate(royalty), "nre.toml")
    assert "Licence fees:" not in text
    assert "recovered after 4,800 royalty-bearing units [S1][A1][A2][A5]" in text
    fee = licensing_model(licence_fee=tagged(1000.0, "A4"))
    result = nre.evaluate_scenario(fee, fee.scenarios[0])
    assert result.licensing.fee_licensees == 3
    assert result.licensing.royalty_units is None
    text = nre.render_markdown(fee, nre.evaluate(fee), "nre.toml")
    assert "| 3 licensees [S1][A1][A2][A4] |" in text


@pytest.mark.parametrize(
    ("licensing", "fragment"),
    [
        ("x", "scenario[1].licensing must be a table"),
        ({}, "needs licence_fee, royalty or both"),
        ({"licensees": tagged(2, "A1"), "royalty": tagged(1, "A5")}, "licensees needs licence_fee"),
        ({"licence_fee": tagged(0, "A4")}, "licence_fee.value must be > 0"),
        ({"royalty": tagged(0, "A5")}, "royalty.value must be > 0"),
        ({"licence_fee": tagged(1, "A4"), "licensees": tagged(1.5, "A1")}, "whole number"),
    ],
)
def test_licensing_rules_are_enforced(licensing, fragment):
    data = model_data(scenario=[scenario(licensing=licensing)])
    assert fragment in _errors(data)


def test_tags_cited_inside_other_tags_or_host_prose_count_as_used():
    data = model_data()
    data["tags"]["A4"] = "ASP, bracketed by the price list (S1) and [A6]"
    data["tags"]["A6"] = "Cited only inside another tag"
    data["tags"]["A7"] = "Cited in prose only"
    model = nre.parse_model(data)
    assert nre.unused_tags(model) == ("A4", "A5", "A7")
    host = "The fee follows [A7].\n\n## Assumptions\n\n- [A5] Unit cost, see [A4].\n"
    assert nre.unused_tags(model, host) == ("A5",)


def test_main_reads_the_host_document(tmp_path, capsys):
    path = tmp_path / "nre-inputs.toml"
    path.write_text(MINIMAL_TOML.replace('A5 = "Unit cost"', 'A5 = "Unit cost"\nA6 = "Prose"'))
    host = tmp_path / "nre-cost-model.md"
    host.write_text("Prose cites [A6].\n", encoding="utf-8")
    assert nre.main([str(path)]) == 0
    assert "unused tag A6" not in capsys.readouterr().err
    assert nre.main([str(path), "--host", str(tmp_path / "other.md")]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_template_header_lists_every_category():
    header = EXAMPLE.read_text(encoding="utf-8").split("[meta]", 1)[0]
    for category in nre.CATEGORIES:
        assert category in header, category


def test_shipped_ip_licensing_example_runs_clean():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(IP_EXAMPLE)], capture_output=True, text=True, check=False
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stderr == ""
    assert "Licence fees:" in proc.stdout and "Royalties:" in proc.stdout
    assert nre.read_model(IP_EXAMPLE).scenarios[0].kind == "none"


@given(
    st.floats(min_value=1.0, max_value=1e7),
    st.floats(min_value=1.0, max_value=1e6),
    st.integers(min_value=0, max_value=20),
    st.floats(min_value=0.01, max_value=100.0),
)
def test_property_fees_plus_royalties_cover_the_nre(total, fee, licensees, royalty):
    licensing = nre.Licensing(
        nre.Tagged(fee, ("A4",)),
        nre.Tagged(float(licensees), ("A1",)),
        nre.Tagged(royalty, ("A5",)),
    )
    result = nre.evaluate_licensing(total, licensing)
    assert result.fees + result.royalty_units * royalty >= total - 1e-6
    if result.royalty_units:
        assert result.fees + (result.royalty_units - 1) * royalty < total
    assert result.fee_licensees * fee >= total - 1e-6
