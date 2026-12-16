"""Tests for skills/shuttle-selection/scripts/score_options.py.

Unit tests pin parsing, weighted totals, ranking (exclusions, ties, missing
backup) and rendering; Hypothesis properties pin the invariants (a total lies
inside the score scale, the ranking is sorted, the parser only raises
ModelError); behavioural tests run the CLI on the example shipped with the
skill and check it agrees with the section template.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

REPO = Path(__file__).resolve().parents[2]
SKILL_DIR = REPO / "skills" / "shuttle-selection"
SCRIPT = SKILL_DIR / "scripts" / "score_options.py"
EXAMPLE = SKILL_DIR / "templates" / "shuttle-scores.toml"


def _load():
    """Load the script as a module without making skills/ a package."""
    spec = importlib.util.spec_from_file_location("npu_skill_score_options", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


so = _load()


def tagged(value, tag):
    """Build the TOML-shaped mapping for one tagged number."""
    return {"value": value, "tag": tag}


def option(ident="A", name="Option A", scores=None, **extra):
    """Build one option mapping scored against criteria X and Y."""
    data = {"id": ident, "name": name, "tag": "A3", "scores": scores or {"X": 5, "Y": 3}}
    data.update(extra)
    return data


def model_data(**overrides):
    """Return a valid scoring mapping; keyword overrides replace top-level keys."""
    data = {
        "tags": {"A2": "weights", "A3": "scores", "A4": "other scores"},
        "criterion": [
            {"name": "X", "weight": tagged(0.6, "A2")},
            {"name": "Y", "weight": tagged(0.4, "A2")},
        ],
        "option": [
            option(),
            option("B", "Option B", {"X": 2, "Y": 5}, tag="A4"),
        ],
    }
    data.update(overrides)
    return data


def _errors(data):
    with pytest.raises(so.ModelError) as info:
        so.parse_model(data)
    return "\n".join(info.value.errors)


def write(tmp_path, text):
    """Write a TOML file and return its path."""
    path = tmp_path / "scores.toml"
    path.write_text(text, encoding="utf-8")
    return path


MINIMAL_TOML = """
[tags]
A2 = "weights"
A3 = "scores"

[[criterion]]
name = "X"
weight = { value = 1.0, tag = "A2" }

[[option]]
id = "A"
name = "Only option"
tag = "A3"
scores = { X = 4 }
"""


# --- parsing -----------------------------------------------------------------------


def test_parse_model_builds_criteria_and_options():
    model = so.parse_model(model_data())
    assert [c.name for c in model.criteria] == ["X", "Y"]
    assert model.criteria[0].weight == so.Tagged(0.6, ("A2",))
    assert model.options[1].scores == (2, 5)
    assert model.options[1].tags == ("A4",)
    assert model.scale == (1, 5)


def test_option_tags_may_be_a_list():
    data = model_data(option=[option(tag=["A3", "A4"])])
    assert so.parse_model(data).options[0].tags == ("A3", "A4")


@pytest.mark.parametrize(
    ("overrides", "fragment"),
    [
        ({"tags": "x"}, "[tags] must be a table"),
        ({"tags": {"B1": "bad"}}, "tags.B1"),
        ({"tags": {"A2": ""}}, "tags.A2"),
        ({"meta": "x"}, "[meta] must be a table"),
        ({"meta": {"scale": [5, 1]}}, "meta.scale"),
        ({"meta": {"scale": [1, True]}}, "meta.scale"),
        ({"meta": {"scale": "1-5"}}, "meta.scale"),
        ({"criterion": []}, "at least one [[criterion]]"),
        ({"criterion": ["x"]}, "criterion[1] must be a table"),
        ({"criterion": [{"weight": tagged(1, "A2")}]}, "criterion[1].name"),
        ({"criterion": [{"name": "X", "weight": 0.5}]}, "criterion[1].weight must be a table"),
        ({"criterion": [{"name": "X", "weight": tagged(2, "A2")}]}, "criterion[1].weight.value"),
        ({"criterion": [{"name": "X", "weight": tagged(1, "A9")}]}, "criterion[1].weight.tag"),
        ({"option": []}, "at least one [[option]]"),
        ({"option": ["x"]}, "option[1] must be a table"),
    ],
)
def test_parse_model_rejects_bad_tables(overrides, fragment):
    assert fragment in _errors(model_data(**overrides))


def test_weights_must_sum_to_one():
    data = model_data(
        criterion=[
            {"name": "X", "weight": tagged(0.6, "A2")},
            {"name": "Y", "weight": tagged(0.5, "A2")},
        ]
    )
    assert "criterion weights sum to 1.100; they must sum to 1" in _errors(data)


def test_duplicate_criterion_names_are_rejected():
    data = model_data(
        criterion=[
            {"name": "X", "weight": tagged(0.5, "A2")},
            {"name": "X", "weight": tagged(0.5, "A2")},
        ]
    )
    assert "duplicate criterion name 'X'" in _errors(data)


@pytest.mark.parametrize(
    ("bad", "fragment"),
    [
        (option(ident="a b"), "option[1].id"),
        (option(name=""), "option[1].name"),
        (option(tag="Q1"), "option[1].tag"),
        (option(tag=[]), "option[1].tag must name at least one tag"),
        (option(tag=["A3", "A9"]), "option[1].tag[2] A9 is not defined"),
        (option(scores="5"), "option[1].scores must be a table"),
        (option(scores={"X": 5}), "option[1].scores lacks 'Y'"),
        (option(scores={"X": 5, "Y": 3, "Z": 1}), "option[1].scores.Z is not a criterion"),
        (option(scores={"X": 6, "Y": 3}), "option[1].scores.X must be a whole number from 1 to 5"),
        (option(scores={"X": 2.5, "Y": 3}), "option[1].scores.X must be a whole number"),
        (option(scores={"X": True, "Y": 3}), "option[1].scores.X must be a whole number"),
        (option(excluded=""), "option[1].excluded must be a non-empty reason"),
    ],
)
def test_parse_model_rejects_bad_options(bad, fragment):
    assert fragment in _errors(model_data(option=[bad]))


def test_duplicate_option_ids_are_rejected():
    assert "duplicate option id 'A'" in _errors(model_data(option=[option(), option()]))


def test_parse_model_rejects_a_document_that_is_not_a_table():
    assert "must be a TOML table" in _errors(["x"])


def test_a_custom_scale_is_honoured():
    data = model_data(meta={"scale": [0, 10]}, option=[option(scores={"X": 10, "Y": 0})])
    assert so.parse_model(data).scale == (0, 10)


# --- arithmetic and ranking -----------------------------------------------------------


def test_weighted_totals_and_ranking():
    model = so.parse_model(model_data())
    ranking = so.evaluate(model)
    totals = {r.option.id: r.total for r in ranking.results}
    assert totals["A"] == pytest.approx(0.6 * 5 + 0.4 * 3)
    assert totals["B"] == pytest.approx(0.6 * 2 + 0.4 * 5)
    assert [r.option.id for r in ranking.ranked] == ["A", "B"]
    assert ranking.primary.option.id == "A"
    assert ranking.backup.option.id == "B"
    assert ranking.margin == pytest.approx(4.2 - 3.2)
    assert ranking.results[0].tags == ("A2", "A3")
    assert ranking.tie is False


def test_excluded_options_are_scored_but_not_ranked():
    data = model_data(option=[option(excluded="deadline before GDS-ready"), option("B")])
    ranking = so.evaluate(so.parse_model(data))
    assert [r.option.id for r in ranking.ranked] == ["B"]
    assert ranking.results[0].rank is None
    assert ranking.backup is None
    assert ranking.margin is None


def test_no_eligible_option_gives_no_primary():
    data = model_data(option=[option(excluded="closed")])
    ranking = so.evaluate(so.parse_model(data))
    assert ranking.primary is None
    text = so.render_markdown(so.parse_model(data), ranking, "s.toml")
    assert "No option is eligible" in text


def test_ties_are_flagged_and_broken_by_id():
    data = model_data(option=[option("B"), option("A")])
    ranking = so.evaluate(so.parse_model(data))
    assert [r.option.id for r in ranking.ranked] == ["A", "B"]
    assert ranking.tie is True
    text = so.render_markdown(so.parse_model(data), ranking, "s.toml")
    assert "tie at 4.20" in text


def test_unused_tags():
    data = model_data()
    data["tags"]["A9"] = "spare"
    assert so.unused_tags(so.parse_model(data)) == ("A9",)


# --- rendering -----------------------------------------------------------------------


def test_render_markdown_table_ranking_and_selection():
    model = so.parse_model(model_data())
    text = so.render_markdown(model, so.evaluate(model), "s.toml")
    assert "Generated by score_options.py from s.toml" in text
    assert "Options: A = Option A [A3]; B = Option B [A4]." in text
    assert "| Criterion | Weight | A | B |" in text
    assert "| X | 0.60 [A2] | 5 [A3] | 2 [A4] |" in text
    assert "| **Weighted total** | 1.00 [A2] | **4.20** [A2][A3] | **3.20** [A2][A4] |" in text
    assert "Ranking: 1. A, 4.20 [A2][A3]; 2. B, 3.20 [A2][A4]." in text
    assert "Primary: A; backup: B; margin 1.00 [A2][A3][A4]." in text


def test_render_markdown_lists_exclusions_and_missing_backup():
    data = model_data(option=[option(), option("B", "Option B", excluded="no 2027 dates")])
    model = so.parse_model(data)
    text = so.render_markdown(model, so.evaluate(model), "s.toml")
    assert "B = Option B [A3] (excluded: no 2027 dates)" in text
    assert "Excluded: B (no 2027 dates) [A3]." in text
    assert "Primary: A; no backup: add a second eligible option." in text


def test_ranking_to_dict_is_json_serialisable():
    model = so.parse_model(model_data())
    payload = json.loads(json.dumps(so.ranking_to_dict(model, so.evaluate(model))))
    assert payload["primary"] == "A"
    assert payload["backup"] == "B"
    assert payload["options"][0]["total"] == pytest.approx(4.2)
    assert payload["weight_sum"] == pytest.approx(1.0)


# --- I/O and CLI ---------------------------------------------------------------------


def test_main_prints_markdown(tmp_path, capsys):
    assert so.main([str(write(tmp_path, MINIMAL_TOML))]) == 0
    assert "Primary: A; no backup" in capsys.readouterr().out


def test_main_json(tmp_path, capsys):
    assert so.main([str(write(tmp_path, MINIMAL_TOML)), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["backup"] is None


def test_main_usage_errors(tmp_path, capsys):
    assert so.main([str(tmp_path / "missing.toml")]) == 2
    assert "cannot read" in capsys.readouterr().err
    assert so.main([str(write(tmp_path, "[[criterion]\n"))]) == 2
    assert "invalid TOML" in capsys.readouterr().err


def test_main_invalid_model_and_unused_tag_warning(tmp_path, capsys):
    assert so.main([str(write(tmp_path, MINIMAL_TOML.replace("X = 4", "X = 9")))]) == 1
    assert "must be a whole number" in capsys.readouterr().err
    text = MINIMAL_TOML.replace('A3 = "scores"', 'A3 = "scores"\nA4 = "spare"')
    assert so.main([str(write(tmp_path, text))]) == 0
    assert "unused tag A4" in capsys.readouterr().err


def test_shipped_example_runs_clean_and_matches_the_section_template():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(EXAMPLE)], capture_output=True, text=True, check=False
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stderr == ""
    template = (SKILL_DIR / "templates" / "shuttle-options.md").read_text(encoding="utf-8")
    for line in proc.stdout.splitlines():
        if line.startswith("| **Weighted total**") or line.startswith("Primary:"):
            assert line in template, line


# --- properties ----------------------------------------------------------------------


@given(
    st.lists(st.integers(min_value=1, max_value=20), min_size=1, max_size=6),
    st.lists(st.integers(min_value=1, max_value=5), min_size=6, max_size=6),
)
def test_property_total_lies_inside_the_scale(raw_weights, scores):
    total_weight = sum(raw_weights)
    criteria = tuple(
        so.Criterion(f"c{i}", so.Tagged(w / total_weight, ("A2",)))
        for i, w in enumerate(raw_weights)
    )
    item = so.Option("A", "A", tuple(scores[: len(criteria)]), ("A3",), None)
    total = so.weighted_total(item, criteria)
    assert 1 - 1e-9 <= total <= 5 + 1e-9


@given(st.lists(st.tuples(st.integers(1, 5), st.integers(1, 5)), min_size=1, max_size=8))
def test_property_ranking_is_sorted_and_complete(score_pairs):
    criteria = (
        so.Criterion("X", so.Tagged(0.5, ("A2",))),
        so.Criterion("Y", so.Tagged(0.5, ("A2",))),
    )
    options = tuple(
        so.Option(f"O{i}", f"O{i}", pair, ("A3",), None) for i, pair in enumerate(score_pairs)
    )
    model = so.Model((("A2", "w"), ("A3", "s")), criteria, options, (1, 5))
    ranking = so.evaluate(model)
    totals = [r.total for r in ranking.ranked]
    assert totals == sorted(totals, reverse=True)
    assert len(ranking.ranked) == len(options)
    assert [r.rank for r in ranking.ranked] == list(range(1, len(options) + 1))


toml_like = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats() | st.text(max_size=5),
    lambda children: (
        st.lists(children, max_size=3) | st.dictionaries(st.text(max_size=12), children, max_size=4)
    ),
    max_leaves=12,
)


@given(st.dictionaries(st.sampled_from(["meta", "tags", "criterion", "option", "x"]), toml_like))
def test_property_parser_only_ever_raises_model_error(data):
    try:
        so.parse_model(data)
    except so.ModelError as error:
        assert error.errors
