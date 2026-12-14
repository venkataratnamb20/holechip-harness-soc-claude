"""Tests for the example-quality scorer (evals/score_quality.py)."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from evals import score_quality as sq

ROOT = Path(__file__).resolve().parents[2]
GOOD = ROOT / "tests" / "fixtures" / "phase1_good_v2"
GOOD_V1 = ROOT / "tests" / "fixtures" / "phase1_good"

BAR = """
[meta]
example = "demo"
class = "Demo NPU"
mvp_note = "MVP keeps the interfaces, scales the compute"
sources = ["https://example.org/a"]

[[reference]]
name = "Ref A"
vendor = "Vendor"
year = 2024
datasheet = "https://example.org/ds"

[[parameter]]
category = "Compute"
parameter = "Peak INT8 throughput"
aliases = ["TOPS"]
why = "headline"
typical_min = "20"
typical_max = "60"
unit = "TOPS"
mvp_scalable = true
sources = ["https://example.org/ds"]

[[parameter]]
category = "Interfaces"
parameter = "Host interface"
aliases = ["PCIe", "host"]
why = "every module states it"
sources = ["https://example.org/ds"]

[[parameter]]
category = "Thermal"
parameter = "Junction temperature range"
aliases = ["junction", "Tj"]
why = "operating range"
sources = ["https://example.org/ds"]

[[document]]
path = "docs/product-research/requirements/srs.md"
table = "srs"
min_rows = 1
why = "at least one requirement"

[[document]]
path = "docs/product-research/competition/competitors.md"
table = "competitor"
min_rows = 500
why = "deliberately unmet"

[[document]]
path = "docs/product-research/requirements/missing.md"
table = "srs"
min_rows = 1
why = "file does not exist"

[[document]]
path = "docs/product-research/requirements/srs.md"
table = "no-such-kind"
min_rows = 1
why = "unknown table kind"
"""

REVIEW = """# Quality review

| Category | Parameter | Our SPEC | Our value | Market range | Verdict | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| Compute | Peak INT8 | SPEC-001 | 4 TOPS | 20-60 | **Scaled** | MVP scale 1/8 |
| Interfaces | Host | SPEC-010 | PCIe | PCIe | in range | same |
| Thermal | Tj | — | — | -40..105 | missing | not stated |
| Power | Typical power | SPEC-020 | 9 W | 2-5 | Justified (higher clock) | stated |
| Area | Die | SPEC-030 | 9 mm2 | 1-3 | unjustified | no reason |
| Debug | JTAG | — | — | — | n/a | out of scope |

## Document rubric

| Document | Completeness | Correctness | Evidence | Clarity | Comment |
| --- | --- | --- | --- | --- | --- |
| srs.md | 4 | 5 | 4 | 5 | fine |
| mrd.md | 3 | 3 | 2 | 4 | thin |
"""

CONTROL = (
    "# Doc\n\n| Document | Version | Status | Date | Owner |\n| --- | --- | --- | --- | --- |\n"
    "| DEMO-PR-SRS | 1.0 | Approved | 2026-12-14 | requirements-engineer |\n\n"
    "## Revision history\n\n| Version | Date | Author | Change |\n| --- | --- | --- | --- |\n"
    "| 0.1 | 2026-12-13 | requirements-engineer | First draft |\n"
    "| 1.0 | 2026-12-14 | requirements-engineer | Approved at G2 |\n"
)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """Return a copy of the valid layout-2 fixture project with a quality folder."""
    target = tmp_path / "demo"
    shutil.copytree(GOOD, target)
    quality = target / "quality"
    quality.mkdir()
    (quality / "quality-bar.toml").write_text(BAR, encoding="utf-8")
    (quality / "quality-review.md").write_text(REVIEW, encoding="utf-8")
    return target


# ------------------------------------------------------------------ the bar


def test_load_bar_reads_all_sections(project: Path) -> None:
    """The bar exposes meta, references, parameters and documents."""
    bar = sq.load_bar(project / "quality" / "quality-bar.toml")
    assert bar.example == "demo"
    assert [r.name for r in bar.references] == ["Ref A"]
    assert bar.parameters[0].aliases == ("TOPS",)
    assert bar.parameters[0].mvp_scalable is True
    assert bar.documents[1].min_rows == 500


def test_load_bar_rejects_a_missing_file(tmp_path: Path) -> None:
    """A missing bar raises a QualityError naming the file."""
    with pytest.raises(sq.QualityError, match="quality-bar.toml"):
        sq.load_bar(tmp_path / "quality-bar.toml")


def test_load_bar_rejects_invalid_toml(tmp_path: Path) -> None:
    """Broken TOML raises a QualityError."""
    path = tmp_path / "quality-bar.toml"
    path.write_text("[meta\n", encoding="utf-8")
    with pytest.raises(sq.QualityError, match="not valid TOML"):
        sq.load_bar(path)


def test_parameter_without_aliases_matches_on_its_name() -> None:
    """With no aliases, the parameter name itself is the search term."""
    param = sq.Parameter("Compute", "Clock", (), "", "", "", "", False)
    assert param.terms == ("clock",)


# ------------------------------------------------------------------ layout


def test_spec_path_follows_the_layout_version(tmp_path: Path) -> None:
    """v1 projects use docs/requirements, v2 use docs/product-research."""
    assert sq.spec_path(tmp_path).as_posix().endswith("docs/requirements/target-spec-sheet.md")
    npu = tmp_path / ".npu"
    npu.mkdir()
    (npu / "state.json").write_text(json.dumps({"layout_version": 2}), encoding="utf-8")
    assert "docs/product-research/requirements" in sq.spec_path(tmp_path).as_posix()


@pytest.mark.parametrize("content", ["{bad", "[]"])
def test_project_name_tolerates_a_bad_state(tmp_path: Path, content: str) -> None:
    """Unreadable or non-object state falls back to the folder name."""
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text(content, encoding="utf-8")
    assert sq.project_name(tmp_path) == tmp_path.name


# ------------------------------------------------------------ completeness


def test_completeness_matches_aliases_by_category(project: Path) -> None:
    """Parameters whose alias appears in a spec row count as present."""
    bar = sq.load_bar(project / "quality" / "quality-bar.toml")
    result = sq.completeness(bar, sq.spec_rows(project))
    assert result["total"] == 3
    assert result["ratio"] == pytest.approx(result["present"] / 3)
    names = {"Peak INT8 throughput", "Host interface", "Junction temperature range"}
    assert set(result["missing"]) <= names


def test_completeness_counts_a_match_in_another_category() -> None:
    """A term found under a different category still counts, with a note."""
    param = sq.Parameter("Thermal", "Junction range", ("junction",), "", "", "", "", False)
    bar = sq.QualityBar("x", "", "", (), (param,), ())
    rows = ({"Category": "Reliability", "Parameter": "Junction temperature", "Conditions": ""},)
    result = sq.completeness(bar, rows)
    assert result["present"] == 1
    assert result["category_mismatch"] == ["Junction range"]


def test_completeness_matches_words_in_any_order_and_the_unit() -> None:
    """An alias matches when all its words are in the row; the Unit column counts."""
    power = sq.Parameter("Power", "Max power", ("maximum power",), "", "", "", "", False)
    tops = sq.Parameter("Compute", "Headline TOPS", ("TOPS",), "", "", "", "", True)
    bar = sq.QualityBar("x", "", "", (), (power, tops), ())
    rows = (
        {"Category": "Power", "Parameter": "Maximum module power", "Conditions": "", "Unit": "W"},
        {"Category": "Compute", "Parameter": "Peak INT8 throughput", "Unit": "TOPS"},
    )
    assert sq.completeness(bar, rows)["present"] == 2


@pytest.mark.parametrize(
    ("alias", "parameter"),
    [("YOLO", "Detection, YOLO11m at 640 x 640"), ("ResNet-50", "ResNet50 throughput")],
)
def test_completeness_splits_letters_from_digits(alias: str, parameter: str) -> None:
    """Model names with version digits match their family name and either spelling."""
    param = sq.Parameter("Compute", "CNN", (alias,), "", "", "", "", True)
    bar = sq.QualityBar("x", "", "", (), (param,), ())
    assert sq.completeness(bar, ({"Category": "Compute", "Parameter": parameter},))["present"] == 1


def test_completeness_does_not_match_part_of_a_word() -> None:
    """A term must match whole words: 'max' does not match 'maximum'."""
    param = sq.Parameter("Power", "Max", ("max power",), "", "", "", "", False)
    bar = sq.QualityBar("x", "", "", (), (param,), ())
    rows = ({"Category": "Power", "Parameter": "Maximum module power"},)
    assert sq.completeness(bar, rows)["missing"] == ["Max"]


def test_completeness_follows_the_reviewer_when_the_review_covers_the_bar() -> None:
    """The reviewer's SPEC mapping decides; alias disagreements are listed."""
    found = sq.Parameter("Power", "Max power", ("maximum power",), "", "", "", "", False)
    unseen = sq.Parameter("Thermal", "Storage", ("storage temperature",), "", "", "", "", False)
    bar = sq.QualityBar("x", "", "", (), (found, unseen), ())
    rows = ({"Category": "Power", "Parameter": "Maximum module power"},)
    result = sq.completeness(bar, rows, ("missing", "in range"))
    assert result["method"] == "review"
    assert result["missing"] == ["Max power"]
    assert result["present"] == 1
    assert result["disagreements"] == [
        "Max power: aliases found a row, reviewer says missing",
        "Storage: reviewer found a SPEC row, aliases did not",
    ]


def test_completeness_falls_back_to_aliases_when_the_review_does_not_fit() -> None:
    """A review with a different row count cannot be mapped, so aliases decide."""
    param = sq.Parameter("Power", "Max power", ("maximum power",), "", "", "", "", False)
    bar = sq.QualityBar("x", "", "", (), (param,), ())
    rows = ({"Category": "Power", "Parameter": "Maximum module power"},)
    result = sq.completeness(bar, rows, ("missing", "missing"))
    assert result["method"] == "aliases"
    assert result["present"] == 1
    assert result["disagreements"] == []


def test_completeness_with_an_empty_bar_is_zero() -> None:
    """No parameters to check gives a ratio of 0, not a division error."""
    bar = sq.QualityBar("x", "", "", (), (), ())
    assert sq.completeness(bar, ())["ratio"] == 0.0


# ------------------------------------------------------------ plausibility


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("in range", "in range"),
        ("**In range**", "in range"),
        ("Scaled", "scaled"),
        ("Justified (higher clock)", "justified"),
        ("unjustified", "unjustified"),
        ("Missing", "missing"),
        ("n/a", "n/a"),
        ("N/A — out of scope", "n/a"),
        ("partly", "other"),
    ],
)
def test_normalise_quality_verdict(raw: str, expected: str) -> None:
    """Verdict cells map onto the review vocabulary."""
    assert sq.normalise_verdict(raw) == expected


@given(
    verdict=st.sampled_from(sorted(sq.VERDICT_WEIGHTS)),
    upper=st.booleans(),
    tail=st.sampled_from(["", " (note)", " — why"]),
)
def test_normalise_verdict_ignores_case_and_tail(verdict: str, upper: bool, tail: str) -> None:
    """Case and trailing notes never change the verdict."""
    text = verdict.upper() if upper else verdict
    assert sq.normalise_verdict(text + tail) == verdict


def test_plausibility_weights_the_verdicts() -> None:
    """In range and scaled count 1, justified 0.75, the rest 0; n/a is excluded."""
    result = sq.plausibility(REVIEW)
    assert result["counts"]["n/a"] == 1
    assert result["scored"] == 5
    assert result["ratio"] == pytest.approx((1 + 1 + 0 + 0.75 + 0) / 5)


def test_plausibility_without_a_review() -> None:
    """No review table scores 0 with a note."""
    result = sq.plausibility("")
    assert result["ratio"] == 0.0
    assert "no verdict table" in result["note"]


def test_rubric_mean_averages_the_document_scores() -> None:
    """The document rubric mean covers every numeric cell."""
    assert sq.rubric_mean(REVIEW) == pytest.approx((4 + 5 + 4 + 5 + 3 + 3 + 2 + 4) / 8)


def test_rubric_mean_without_a_rubric_is_none() -> None:
    """No rubric table gives None."""
    assert sq.rubric_mean("nothing") is None


# ------------------------------------------------------------------- depth


def test_depth_checks_row_counts_per_document(project: Path) -> None:
    """Each expectation is met when the file has enough rows of its table."""
    bar = sq.load_bar(project / "quality" / "quality-bar.toml")
    result = sq.depth(bar, project)
    assert result["total"] == 4
    assert result["met"] == 1
    notes = " ".join(result["notes"])
    assert "missing file" in notes
    assert "unknown table" in notes


def test_depth_matches_the_scorecard_by_prefix(project: Path) -> None:
    """The scorecard has per-project columns, so it is matched by its leading cells."""
    exp = sq.DocExpectation("docs/product-research/competition/scorecard.md", "scorecard", 1, "")
    bar = sq.QualityBar("x", "", "", (), (), (exp,))
    assert sq.depth(bar, project)["met"] == 1


def test_depth_with_no_expectations_is_zero(project: Path) -> None:
    """A bar without document expectations scores 0."""
    bar = sq.QualityBar("x", "", "", (), (), ())
    assert sq.depth(bar, project)["ratio"] == 0.0


# ----------------------------------------------------------------- evidence

EVIDENCE_DOC = """# MRD

## Summary

- Peak throughput 4 TOPS at 1 GHz [S1].
- Typical power 2 W and 15 mm package.
- At most 2.0 W typical (SPEC-031).
- Developed to ISO 26262 ASIL B and AEC-Q100 Grade 2.
- Derived from `docs/product-research/requirements/srs.md` (0.2, frozen).
- No numbers on this line.

## Sources

- [S1] Vendor page 2026, 4 TOPS.
"""


def _evidence_project(tmp_path: Path, text: str) -> Path:
    """Return a layout-2 project holding one MRD with the given text."""
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text('{"layout_version": 2}', encoding="utf-8")
    mrd = tmp_path / "docs" / "product-research" / "concept" / "mrd.md"
    mrd.parent.mkdir(parents=True)
    mrd.write_text(text, encoding="utf-8")
    return tmp_path


def test_evidence_counts_tagged_and_traced_lines(tmp_path: Path) -> None:
    """Tags and trace IDs evidence a line; standards and version citations are not numbers."""
    result = sq.evidence(_evidence_project(tmp_path, EVIDENCE_DOC))
    assert result["numeric_lines"] == 3
    assert result["untraced_lines"] == 1
    assert result["ratio"] == pytest.approx(2 / 3)
    assert result["examples"] == ["docs/product-research/concept/mrd.md:6"]


def test_evidence_without_numbers_is_zero(tmp_path: Path) -> None:
    """A project with no numeric prose has nothing to credit."""
    result = sq.evidence(_evidence_project(tmp_path, "# MRD\n\nNo numbers here.\n"))
    assert result == {"ratio": 0.0, "numeric_lines": 0, "untraced_lines": 0, "examples": []}


@given(st.integers(min_value=1, max_value=999), st.sampled_from(["ISO", "IEC", "ISO/SAE"]))
def test_standard_names_are_not_numbers(number: int, body: str) -> None:
    """A standard's designation never counts as a numeric claim."""
    assert (
        sq.strip_non_claims(f"Developed to {body} {number}.").strip(" .").endswith("Developed to")
    )


# --------------------------------------------------------------- versioning


def test_versioned_doc_needs_control_table_and_history() -> None:
    """A document is versioned when its control version appears in the history."""
    assert sq.is_versioned(CONTROL)
    stale = CONTROL.replace(
        "| 1.0 | 2026-12-14 | requirements-engineer | Approved", "| 0.2 | x | y | z"
    )
    assert not sq.is_versioned(stale)
    assert not sq.is_versioned("# No tables\n")


def test_versioning_scores_docs_records_and_tags(project: Path) -> None:
    """Unversioned v1 fixture docs and missing tags score low but do not crash."""
    result = sq.versioning(project)
    assert 0.0 <= result["ratio"] <= 1.0
    assert result["docs"]["total"] > 0
    assert result["tags"]["found"] == 0


def test_versioning_layout_1_has_no_versioned_documents() -> None:
    """Layout 1 predates versioning, so its document part counts nothing."""
    result = sq.versioning(GOOD_V1)
    assert result["docs"] == {"versioned": 0, "total": 0}


def test_versioning_counts_gate_records_with_versions(project: Path) -> None:
    """Gate records with doc_versions and git fields count as versioned."""
    gates = project / ".npu" / "gates"
    gates.mkdir(parents=True, exist_ok=True)
    record = {"gate": "G1", "doc_versions": {"a.md": "1.0"}, "git": {"commit": "abc"}}
    (gates / "G1.json").write_text(json.dumps(record), encoding="utf-8")
    (gates / "G0.json").write_text("{bad json", encoding="utf-8")
    result = sq.versioning(project)
    assert result["records"]["versioned"] == 1


def test_versioning_finds_gate_tags_in_git(project: Path) -> None:
    """Annotated npu/<project>/<gate> tags in the enclosing repo are found."""
    ident = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
    for args in (["init", "-q"], ["add", "-A"], [*ident, "commit", "-qm", "c"]):
        subprocess.run(["git", *args], cwd=project, check=True, capture_output=True)
    name = sq.project_name(project)
    subprocess.run(["git", "tag", f"npu/{name}/G0"], cwd=project, check=True)
    assert sq.versioning(project)["tags"]["found"] == 1


def test_project_name_falls_back_to_folder(tmp_path: Path) -> None:
    """Without a readable state, the folder name is the project name."""
    assert sq.project_name(tmp_path) == tmp_path.name


# -------------------------------------------------------------------- score


def test_score_example_combines_components(project: Path) -> None:
    """The score has every component and a grade."""
    result = sq.score_example(project)
    assert set(result["components"]) == set(sq.WEIGHTS)
    assert 0 <= result["score"] <= 100
    assert result["grade"] in sq.GRADES


def test_score_example_without_a_review(project: Path) -> None:
    """A missing review scores 0 for plausibility and has no rubric mean."""
    (project / "quality" / "quality-review.md").unlink()
    result = sq.score_example(project)
    assert result["components"]["plausibility"]["ratio"] == 0.0
    assert result["rubric_mean"] is None


@given(
    st.fixed_dictionaries(
        {
            name: st.floats(0, 1)
            for name in (
                "gates",
                "completeness",
                "plausibility",
                "depth",
                "evidence",
                "trace",
                "versioning",
            )
        }
    )
)
def test_total_is_bounded(ratios: dict[str, float]) -> None:
    """Any ratios in [0, 1] give a total in [0, 100]."""
    assert 0 <= sq.total(ratios) <= 100


@pytest.mark.parametrize(
    ("score", "expected"), [(85, "datasheet-grade"), (70, "usable draft"), (40, "needs work")]
)
def test_grade_bands(score: float, expected: str) -> None:
    """Scores fall into the three documented bands."""
    assert sq.grade(score) == expected


def test_render_markdown_lists_components_and_misses(project: Path) -> None:
    """The markdown shows the total, the grade and the components."""
    text = sq.render_markdown(sq.score_example(project))
    assert text.startswith("# Quality score: demo")
    assert "| Plausibility |" in text


# --------------------------------------------------------------------- main


def test_main_prints_markdown(project: Path) -> None:
    """By default main prints the markdown report."""
    out = io.StringIO()
    assert sq.main([str(project)], stdout=out) == 0
    assert "Quality score" in out.getvalue()


def test_main_prints_json(project: Path) -> None:
    """--json prints the result as JSON."""
    out = io.StringIO()
    assert sq.main([str(project), "--json"], stdout=out) == 0
    assert json.loads(out.getvalue())["example"] == "demo"


def test_main_writes_both_files(project: Path) -> None:
    """--write saves quality-score.json and quality-score.md beside the bar."""
    assert sq.main([str(project), "--write"], stdout=io.StringIO()) == 0
    assert (project / "quality" / "quality-score.json").is_file()
    assert (project / "quality" / "quality-score.md").is_file()


def test_main_reports_a_missing_bar(tmp_path: Path) -> None:
    """A project without a quality bar exits 2."""
    err = io.StringIO()
    assert sq.main([str(tmp_path)], stdout=io.StringIO(), stderr=err) == 2
    assert "quality-bar.toml" in err.getvalue()
