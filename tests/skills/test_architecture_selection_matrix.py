"""Tests for skills/architecture-selection/scripts/selection_matrix.py.

Unit tests pin parsing, validation, cross-file checks, totals and rendering.
Hypothesis properties pin the scoring invariants the selection relies on:
criteria order does not change totals, scaling every weight does not change
them, totals stay on the 0-10 scale, and a uniform score gives that score.
Behavioural tests run the CLI on the template shipped with the skill.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

REPO = Path(__file__).resolve().parents[2]
SKILL_DIR = REPO / "skills" / "architecture-selection"
SCRIPT = SKILL_DIR / "scripts" / "selection_matrix.py"
TEMPLATE = SKILL_DIR / "templates" / "architecture-selection.md"
SURVEY = REPO / "skills" / "architecture-research" / "templates" / "sota-survey.md"
SPACE = REPO / "skills" / "design-space-exploration" / "templates" / "design-space.md"
EXAMPLE = re.compile(r"\bEXAMPLE\b:?\s*")


def _load():
    """Load the script as a module without making skills/ a package."""
    name = "npu_skill_selection_matrix"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPT)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


sm = _load()

MATRIX = """\
| Selection criterion | Weight | Req | CAND-01 | CAND-02 | CAND-03 |
| --- | --- | --- | --- | --- | --- |
| Decode | 0.5 | REQ-PERF-001 | 6 | 8 | 9 |
| Area | 0.5 | REQ-AREA-001, REQ-AREA-002 | 9 | 6 | 7 |
"""
CANDIDATES = """\
| ID | Candidate | Based on | Techniques | Design points | Score | Decision | Rationale |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CAND-01 | Small | REF-a | TECH-01 | DP-01 | 7.5 | Fallback | smallest |
| CAND-02 | Big | REF-a, REF-b | — | DP-02 | 7 | Rejected | misses area margin |
| CAND-03 | Wide | REF-b | TECH-01, TECH-02 | DP-03, DP-04 | 8 | Selected | best decode |
"""
DOC = f"# Selection\n\n{MATRIX}\n{CANDIDATES}"


def _doc(matrix: str = MATRIX, candidates: str = CANDIDATES) -> str:
    return f"# Selection\n\n{matrix}\n{candidates}"


def _rules(text: str, **kwargs) -> list[str]:
    return [p.rule for p in sm.validate(sm.parse(text), **kwargs)]


def _fill(text: str) -> str:
    return EXAMPLE.sub("", text).replace("{{DOC_PREFIX}}", "NX1")


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------


def test_parse_reads_both_tables():
    sel = sm.parse(DOC)
    assert sel.matrix.candidates == ("CAND-01", "CAND-02", "CAND-03")
    assert [c.name for c in sel.matrix.criteria] == ["Decode", "Area"]
    assert sel.matrix.criteria[0].weight == 0.5
    assert sel.matrix.criteria[1].req == "REQ-AREA-001, REQ-AREA-002"
    assert sel.matrix.criteria[0].scores == {"CAND-01": 6.0, "CAND-02": 8.0, "CAND-03": 9.0}
    assert [c.id for c in sel.candidates] == ["CAND-01", "CAND-02", "CAND-03"]
    third = sel.candidates[2]
    assert third.based_on == ("REF-b",)
    assert third.techniques == ("TECH-01", "TECH-02")
    assert third.design_points == ("DP-03", "DP-04")
    assert third.score == 8.0 and third.decision == "Selected"
    assert sel.candidates[1].techniques == ()


def test_parse_ignores_code_blocks_and_other_tables():
    text = "```\n" + MATRIX + "```\n\n| A | B |\n| - | - |\n| 1 | 2 |\n"
    sel = sm.parse(text)
    assert sel.matrix is None and sel.candidates == ()


def test_parse_handles_tildes_escaped_pipes_and_short_rows():
    text = "~~~\nx\n~~~\n" + CANDIDATES.replace("| smallest |", "| a \\| b |").replace(
        "| best decode |", ""
    )
    sel = sm.parse(text)
    assert sel.candidates[0].rationale == "a | b"
    assert sel.candidates[2].rationale == ""


@pytest.mark.parametrize(
    ("cell", "value"),
    [("7", 7.0), ("0.25", 0.25), ("1,000", 1000.0), ("8 [A2]", 8.0), ("x", None), ("", None)],
)
def test_parse_number(cell, value):
    assert sm.parse_number(cell) == value


def test_split_row_without_outer_pipes():
    assert sm.split_row("a | b") == ("a", "b")


def test_a_pipe_line_without_a_delimiter_is_not_a_table():
    assert sm.iter_tables("a | b\nplain text\n| c |\n") == ()


def test_a_matrix_without_candidate_columns():
    matrix = (
        "| Selection criterion | Weight | Req |\n| --- | --- | --- |\n"
        "| Decode | 1 | REQ-PERF-001 |\n"
    )
    rules = _rules(_doc(matrix=matrix))
    assert rules.count("column") == 3
    assert "not-best" not in rules


def test_split_refs_treats_dashes_as_empty():
    assert sm.split_refs("—") == ()
    assert sm.split_refs("-") == ()
    assert sm.split_refs("n/a") == ()
    assert sm.split_refs("TECH-01, TECH-02,") == ("TECH-01", "TECH-02")


# --------------------------------------------------------------------------
# Totals
# --------------------------------------------------------------------------


def test_weighted_totals_are_normalised():
    totals = sm.weighted_totals(sm.parse(DOC).matrix)
    assert totals == pytest.approx({"CAND-01": 7.5, "CAND-02": 7.0, "CAND-03": 8.0})
    heavy = DOC.replace("| Area | 0.5 |", "| Area | 1.5 |")
    assert sm.weighted_totals(sm.parse(heavy).matrix)["CAND-01"] == pytest.approx(8.25)


def test_weighted_totals_skip_unparsed_cells_and_zero_weights():
    text = MATRIX.replace("| 9 | 6 | 7 |", "| x | 6 | 7 |").replace(
        "0.5 | REQ-PERF", "y | REQ-PERF"
    )
    assert sm.weighted_totals(sm.parse(text).matrix)["CAND-01"] == 0.0
    zero = MATRIX.replace("0.5 |", "0 |")
    assert sm.weighted_totals(sm.parse(zero).matrix) == {
        "CAND-01": 0.0,
        "CAND-02": 0.0,
        "CAND-03": 0.0,
    }


_scores = st.lists(st.floats(0, 10, allow_nan=False), min_size=3, max_size=3)
_criteria = st.lists(
    st.tuples(st.floats(0.01, 5, allow_nan=False), _scores), min_size=1, max_size=6
)


def _matrix(rows) -> str:
    lines = [
        "| Selection criterion | Weight | Req | CAND-01 | CAND-02 | CAND-03 |",
        "|---|---|---|---|---|---|",
    ]
    for index, (weight, scores) in enumerate(rows):
        cells = " | ".join(repr(s) for s in scores)
        lines.append(f"| C{index} | {weight!r} | REQ-PERF-001 | {cells} |")
    return "\n".join(lines) + "\n"


@given(_criteria)
def test_totals_stay_on_the_score_scale(rows):
    for total in sm.weighted_totals(sm.parse(_matrix(rows)).matrix).values():
        assert -1e-9 <= total <= 10 + 1e-9


@given(_criteria, st.floats(0.1, 10, allow_nan=False))
def test_scaling_every_weight_keeps_totals(rows, factor):
    base = sm.weighted_totals(sm.parse(_matrix(rows)).matrix)
    scaled = sm.weighted_totals(sm.parse(_matrix([(w * factor, s) for w, s in rows])).matrix)
    assert scaled == pytest.approx(base, rel=1e-6, abs=1e-9)


@given(_criteria)
def test_criteria_order_does_not_change_totals(rows):
    forward = sm.weighted_totals(sm.parse(_matrix(rows)).matrix)
    backward = sm.weighted_totals(sm.parse(_matrix(list(reversed(rows)))).matrix)
    assert backward == pytest.approx(forward, rel=1e-9, abs=1e-9)


@given(st.lists(st.floats(0.01, 5, allow_nan=False), min_size=1, max_size=5), st.floats(0, 10))
def test_a_uniform_score_is_the_total(weights, score):
    rows = [(w, [score, score, score]) for w in weights]
    totals = sm.weighted_totals(sm.parse(_matrix(rows)).matrix)
    assert totals["CAND-02"] == pytest.approx(score, rel=1e-9, abs=1e-9)


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------


def test_a_good_selection_has_no_problems():
    assert sm.validate(sm.parse(DOC)) == ()


def test_missing_tables_are_reported():
    assert _rules("# empty\n") == ["missing-table", "missing-table"]
    assert _rules(_doc(candidates="")) == ["missing-table"]


def test_empty_tables_are_reported():
    empty_matrix = MATRIX.split("| Decode")[0]
    empty_candidates = CANDIDATES.split("| CAND-01")[0]
    rules = _rules(_doc(empty_matrix, empty_candidates))
    assert rules.count("empty-table") == 2


@pytest.mark.parametrize(
    ("old", "new", "rule"),
    [
        ("| 0.5 | REQ-PERF-001 |", "| -1 | REQ-PERF-001 |", "weight"),
        ("| 0.5 | REQ-PERF-001 |", "| 0.6 | REQ-PERF-001 |", "weights-sum"),
        ("REQ-PERF-001 |", "MR-001 |", "req"),
        ("REQ-AREA-001, REQ-AREA-002", "", "req"),
        ("| 6 | 8 | 9 |", "| 6 | 11 | 9 |", "score"),
        ("| 6 | 8 | 9 |", "| 6 | ? | 9 |", "score"),
    ],
)
def test_matrix_rules(old, new, rule):
    assert rule in _rules(_doc(matrix=MATRIX.replace(old, new, 1)))


def test_matrix_columns_must_be_candidates():
    bad = MATRIX.replace("CAND-03 |", "OURS |")
    rules = _rules(_doc(matrix=bad))
    assert "column" in rules
    extra = (
        MATRIX.replace("| CAND-03 |", "| CAND-03 | CAND-09 |")
        .replace("| 9 |\n", "| 9 | 5 |\n")
        .replace("| 7 |\n", "| 7 | 5 |\n")
        .replace("| --- |\n", "| --- | --- |\n")
    )
    assert "column" in _rules(_doc(matrix=extra))
    dup = MATRIX.replace("CAND-03 |", "CAND-02 |")
    assert "column" in _rules(_doc(matrix=dup))


@pytest.mark.parametrize(
    ("old", "new", "rule"),
    [
        ("| CAND-01 | Small", "| C-1 | Small", "bad-id"),
        ("| CAND-02 | Big", "| CAND-01 | Big", "duplicate-id"),
        ("| REF-a | TECH-01 | DP-01", "| COMP-a | TECH-01 | DP-01", "based-on"),
        ("| REF-a | TECH-01 | DP-01", "| REF-a | T-1 | DP-01", "techniques"),
        ("| TECH-01 | DP-01 |", "| TECH-01 | — |", "design-points"),
        ("| DP-01 | 7.5 |", "| DP-01 | high |", "score"),
        ("| Fallback |", "| Maybe |", "decision"),
        ("| Rejected | misses area margin |", "| Rejected |  |", "rationale"),
        ("| DP-01 | 7.5 |", "| DP-01 | 7.4 |", "total"),
    ],
)
def test_candidate_rules(old, new, rule):
    assert rule in _rules(_doc(candidates=CANDIDATES.replace(old, new, 1)))


def test_exactly_one_selected_with_the_best_total():
    none = CANDIDATES.replace("| Selected |", "| Fallback |")
    assert "selected" in _rules(_doc(candidates=none))
    two = CANDIDATES.replace("| Fallback |", "| Selected |")
    assert "selected" in _rules(_doc(candidates=two))
    worse = (
        CANDIDATES.replace("| Fallback |", "| Rejected |")
        .replace("| Selected |", "| Fallback |")
        .replace(
            "| CAND-01 | Small | REF-a | TECH-01 | DP-01 | 7.5 | Rejected |",
            "| CAND-01 | Small | REF-a | TECH-01 | DP-01 | 7.5 | Selected |",
        )
    )
    assert "not-best" in _rules(_doc(candidates=worse))


def test_a_tie_with_the_best_is_allowed():
    tied = MATRIX.replace("| 6 | 8 | 9 |", "| 7 | 8 | 9 |")
    candidates = CANDIDATES.replace("| DP-01 | 7.5 |", "| DP-01 | 8 |")
    assert sm.validate(sm.parse(_doc(tied, candidates))) == ()


def test_min_candidates():
    assert "min-candidates" in _rules(DOC, min_candidates=4)
    assert _rules(DOC, min_candidates=3) == []


def test_cross_file_checks():
    sel = sm.parse(DOC)
    problems = sm.validate(
        sel,
        known_refs=frozenset({"REF-a"}),
        known_techs=frozenset({"TECH-01"}),
        known_points=frozenset({"DP-01", "DP-02", "DP-03"}),
        selected_point="DP-01",
    )
    rules = [p.rule for p in problems]
    assert rules.count("unknown-ref") == 2
    assert rules.count("unknown-tech") == 1
    assert rules.count("unknown-point") == 1
    assert "selected-point" in rules
    fine = sm.validate(
        sel,
        known_refs=frozenset({"REF-a", "REF-b"}),
        known_techs=frozenset({"TECH-01", "TECH-02"}),
        known_points=frozenset({"DP-01", "DP-02", "DP-03", "DP-04"}),
        selected_point="DP-04",
    )
    assert fine == ()


def test_template_markers_are_flagged():
    marked = DOC.replace("| Small |", "| EXAMPLE: Small |")
    assert "template" in _rules(marked)


def test_problem_render():
    problem = sm.Problem(4, "score", "bad")
    assert problem.render("f.md") == "f.md:4: error: [score] bad"


# --------------------------------------------------------------------------
# Cross-file readers
# --------------------------------------------------------------------------


def test_ids_from_survey_and_design_space():
    survey = _fill(SURVEY.read_text(encoding="utf-8"))
    space = _fill(SPACE.read_text(encoding="utf-8"))
    refs, techs = sm.survey_ids(survey)
    assert "REF-tpu-v1" in refs and "TECH-01" in techs
    points, selected = sm.design_points(space)
    assert {"DP-01", "DP-02", "DP-03"} <= points
    assert selected == "DP-03"
    assert sm.design_points("# none\n") == (frozenset(), None)


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------


def test_render_totals_ranks_candidates():
    section = sm.render_totals(sm.parse(DOC))
    lines = section.splitlines()
    assert lines[0] == sm.TOTALS_HEADING
    assert "| 1 | CAND-03 | 8.00 | Selected |" in lines
    assert "| 2 | CAND-01 | 7.50 | Fallback |" in lines
    assert "| 3 | CAND-02 | 7.00 | Rejected |" in lines
    assert not re.search(
        r"(?<![|\w-])\d", "\n".join(line for line in lines if not line.startswith("|"))
    )


def test_render_totals_without_a_candidate_table():
    section = sm.render_totals(sm.parse(MATRIX))
    assert "| 1 | CAND-03 | 8.00 | — |" in section


def test_replace_section_replaces_or_appends():
    text = "# T\n\n## Weighted totals\n\nold\n\n## Sources\n\n- x\n"
    new = sm.replace_section(text, "## Weighted totals", "## Weighted totals\n\nnew\n")
    assert "old" not in new and "new" in new and new.index("new") < new.index("## Sources")
    added = sm.replace_section(
        "# T\n\n## Sources\n\n- x\n", "## Weighted totals", "## Weighted totals\n\nnew\n"
    )
    assert added.index("## Weighted totals") < added.index("## Sources")
    appended = sm.replace_section("# T\n", "## Weighted totals", "## Weighted totals\n\nnew\n")
    assert appended.endswith("## Weighted totals\n\nnew\n")
    nested = "# T\n\n## Weighted totals\n\nold\n\n### Detail\n\nmore\n"
    replaced = sm.replace_section(nested, "## Weighted totals", "## Weighted totals\n\nnew\n")
    assert "more" not in replaced and replaced.endswith("new\n")


def test_replace_section_inserts_after_the_section_that_holds_a_line():
    """A missing section goes at the end of the section holding ``after_line``."""
    text = (
        "# T\n\n## 3. Selection matrix\n\n| table |\n\n### 3.1 Notes\n\nn\n\n"
        "## 4. Score basis\n\nbasis\n\n## Sources\n\n- x\n"
    )
    new = sm.replace_section(text, "## Weighted totals", "## Weighted totals\n\nnew\n", 5)
    assert new.index("n\n") < new.index("## Weighted totals") < new.index("## 4. Score basis")
    assert "\n\n## Weighted totals\n\nnew\n\n## 4. Score basis" in new
    last = "# T\n\n## 3. Selection matrix\n\n| table |\n"
    appended = sm.replace_section(last, "## Weighted totals", "## Weighted totals\n\nnew\n", 5)
    assert appended == last + "\n## Weighted totals\n\nnew\n"
    existing = "# T\n\n## Weighted totals\n\nold\n\n## 3. Selection matrix\n\n| table |\n"
    kept = sm.replace_section(existing, "## Weighted totals", "## Weighted totals\n\nnew\n", 9)
    assert kept.index("new") < kept.index("## 3. Selection matrix")


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_cli_check_ok_and_json(tmp_path, capsys):
    path = _write(tmp_path, "sel.md", DOC)
    assert sm.main(["check", str(path)]) == 0
    assert "0 problems" in capsys.readouterr().out
    assert sm.main(["check", str(path), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {
        "ok": True,
        "problems": [],
        "totals": {"CAND-01": 7.5, "CAND-02": 7.0, "CAND-03": 8.0},
    }


def test_cli_check_fails_with_problems(tmp_path, capsys):
    path = _write(tmp_path, "sel.md", DOC.replace("| DP-01 | 7.5 |", "| DP-01 | 6 |"))
    assert sm.main(["check", str(path), "--min-candidates", "3"]) == 1
    assert "[total]" in capsys.readouterr().out


def test_cli_check_with_survey_and_design_space(tmp_path, capsys):
    survey = _write(
        tmp_path,
        "survey.md",
        "| ID | Architecture | Organisation | Year | Kind | Dataflow | Compute | Precision |"
        " On-chip memory | Non-GEMM support | Peak TOPS | TOPS/W | Process | Source |"
        " Confidence |\n" + "|---" * 15 + "|\n"
        "| REF-a | a | o | 2020 | ASIC | other | c | p | m | n | n/a | n/a | n/a | [S1] | High |\n",
    )
    space = _write(tmp_path, "space.md", "# none\n")
    path = _write(tmp_path, "sel.md", DOC)
    code = sm.main(["check", str(path), "--survey", str(survey), "--design-space", str(space)])
    assert code == 1
    out = capsys.readouterr().out
    assert "[unknown-ref]" in out and "[unknown-point]" in out


def test_cli_totals_prints_and_writes(tmp_path, capsys):
    path = _write(tmp_path, "sel.md", DOC + "\n## Sources\n\n- [S1] x\n")
    assert sm.main(["totals", str(path)]) == 0
    assert capsys.readouterr().out.startswith(sm.TOTALS_HEADING)
    assert sm.main(["totals", str(path), "--write"]) == 0
    written = path.read_text(encoding="utf-8")
    assert written.index(sm.TOTALS_HEADING) < written.index("## Sources")
    assert f"wrote {sm.TOTALS_HEADING}" in capsys.readouterr().out


def test_cli_totals_write_puts_a_new_section_right_after_the_matrix(tmp_path):
    text = f"# Selection\n\n## 3. Selection matrix\n\n{MATRIX}\n## 4. Candidates\n\n{CANDIDATES}"
    path = _write(tmp_path, "sel.md", text + "\n## 5. Score basis\n\nx\n\n## Sources\n\n- [S1] x\n")
    assert sm.main(["totals", str(path), "--write"]) == 0
    written = path.read_text(encoding="utf-8")
    assert written.index("## 3. Selection matrix") < written.index(sm.TOTALS_HEADING)
    assert written.index(sm.TOTALS_HEADING) < written.index("## 4. Candidates")


def test_cli_totals_json(tmp_path, capsys):
    path = _write(tmp_path, "sel.md", DOC)
    assert sm.main(["totals", str(path), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["ranking"][0] == {"candidate": "CAND-03", "total": 8.0, "decision": "Selected"}


def test_cli_totals_refuses_an_invalid_matrix(tmp_path, capsys):
    path = _write(tmp_path, "sel.md", "# empty\n")
    assert sm.main(["totals", str(path)]) == 1
    assert "missing-table" in capsys.readouterr().err


def test_cli_usage_errors(tmp_path, capsys):
    assert sm.main(["check", str(tmp_path / "missing.md")]) == 2
    assert "cannot read" in capsys.readouterr().err
    with pytest.raises(SystemExit) as exc:
        sm.main(["bogus"])
    assert exc.value.code == 2


def test_script_runs_as_a_program(tmp_path):
    import subprocess

    path = _write(tmp_path, "sel.md", DOC)
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "check", str(path)], capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr


# --------------------------------------------------------------------------
# The shipped template
# --------------------------------------------------------------------------


def test_template_passes_after_filling_with_the_sibling_templates(tmp_path, capsys):
    path = _write(tmp_path, "sel.md", _fill(TEMPLATE.read_text(encoding="utf-8")))
    survey = _write(tmp_path, "survey.md", _fill(SURVEY.read_text(encoding="utf-8")))
    space = _write(tmp_path, "space.md", _fill(SPACE.read_text(encoding="utf-8")))
    code = sm.main(["check", str(path), "--survey", str(survey), "--design-space", str(space)])
    assert code == 0, capsys.readouterr().out


def test_unfilled_template_is_flagged():
    assert "template" in _rules(TEMPLATE.read_text(encoding="utf-8"))


def test_template_totals_section_is_the_rendered_one():
    text = _fill(TEMPLATE.read_text(encoding="utf-8"))
    rendered = sm.render_totals(sm.parse(text))
    assert rendered.strip() in text
