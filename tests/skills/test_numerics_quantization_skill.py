"""Conformance tests for the numerics-quantization skill and its numerics.md template.

Besides the shared checks, these pin the Numerics table against the golden
model: every template row names a golden function that has a vector case,
with Max error equal to that case's promised bound and the same metric, so a
filled-in template meets the G3 check ``numerics_valid`` (phase2-contract §4.1, §6).
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s4_numerics_checks.py")
REPO = Path(__file__).resolve().parents[2]
MODEL = REPO / "skills" / "python-golden-model" / "templates" / "model"
if str(MODEL) not in sys.path:
    sys.path.insert(0, str(MODEL))


def _load(name: str, path: Path):
    """Load a module from a file once."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load("npu_s4_numerics_checks", HELPER)
DOC = "docs/architecture-and-plan/architecture/numerics.md"
SPEC = chk.SkillSpec(
    name="numerics-quantization",
    outputs=(DOC,),
    commands=(
        "npu-trace validate docs/architecture-and-plan/architecture/numerics.md",
        "npu-perf golden",
        "npu-trace evidence docs/architecture-and-plan/architecture/numerics.md",
        "npu-gate check G3",
    ),
    paths=(DOC,),
)
TEMPLATE = chk.TemplateSpec("numerics-quantization", "numerics.md", DOC, chk.NUMERICS_HEADER)
FORMATS = {
    "INT4",
    "INT8",
    "INT16",
    "INT32",
    "INT64",
    "FP8-E4M3",
    "FP8-E5M2",
    "FP16",
    "BF16",
    "FP32",
    "MXFP4",
    "MXINT8",
    "UINT8",
    "UINT16",
    "UINT32",
    "—",
}


def _rows():
    """Numerics rows of the filled template as header-to-cell dicts."""
    header = chk.s3.split_cells(chk.NUMERICS_HEADER)
    filled = chk.s3.fill(TEMPLATE.text)
    return [
        dict(zip(header, row, strict=True)) for row in chk.table_rows(filled, chk.NUMERICS_HEADER)
    ]


@pytest.mark.parametrize("check", chk.SKILL_CHECKS, ids=chk.check_id)
def test_skill(check):
    check(SPEC)


@pytest.mark.parametrize("check", chk.TEMPLATE_CHECKS, ids=chk.check_id)
def test_template(check):
    check(TEMPLATE)


def test_skill_names_the_exact_header():
    assert chk.NUMERICS_HEADER in SPEC.skill_text


def test_template_formats_metrics_and_reqs():
    rows = _rows()
    assert len(rows) >= 5
    for row in rows:
        for column in ("Weights", "Activations", "Accumulator", "Output"):
            assert row[column] in FORMATS, (row["Op"], column, row[column])
        assert row["Metric"] in ("abs", "rel", "lsb", "ulp")
        assert float(row["Max error"]) >= 0
        assert row["Req"].startswith("REQ-NUM-")


def test_template_rows_match_the_golden_bounds():
    vectors = pytest.importorskip("npu_golden.vectors")
    cases = {case.function: case for case in vectors.CASES}
    for row in _rows():
        case = cases[row["Golden"]]
        assert float(row["Max error"]) == case.bound, row["Golden"]
        assert row["Metric"] == case.metric, row["Golden"]


def test_template_covers_the_decoder_operators():
    ops = {row["Op"].split(" (")[0] for row in _rows()}
    assert {"GEMM", "requantize", "softmax", "RMSNorm", "GELU", "SiLU", "RoPE"} <= ops


def test_filled_template_passes_the_numerics_validator():
    layout = pytest.importorskip("npu_harness.layout")
    validators = pytest.importorskip("npu_harness.validators")
    if "numerics" not in layout.HEADERS:
        pytest.skip("the core library does not register the Numerics table yet")
    issues = validators.errors(validators.validate_tables(DOC, chk.s3.fill(TEMPLATE.text)))
    assert issues == (), [issue.render() for issue in issues]


def test_bit_exact_performance_requirements_go_in_numerics_rows():
    text = SPEC.skill_text
    assert "bit-exact" in text and "`Must` `REQ-PERF-`" in text and "`kpis_met`" in text


# ---------------------------------------------------------------- 0.7.0: datapath and accuracy


def _table(kind: str) -> list[dict[str, str]]:
    """Rows of one of the filled template's machine tables, by header."""
    from npu_harness import layout

    header = layout.HEADERS[kind]
    rows = chk.table_rows(chk.s3.fill(TEMPLATE.text), "| " + " | ".join(header) + " |")
    return [dict(zip(header, row, strict=True)) for row in rows]


def test_template_states_the_datapath_of_every_accumulating_op():
    """Each named parameter exists in the template's golden function (numerics_valid)."""
    from npu_harness import goldencov, validators

    datapath = {row["Op"]: row for row in _table("datapath")}
    accumulating = [row for row in _rows() if row["Accumulator"] != "—"]
    assert [row["Op"] for row in accumulating] == list(datapath)
    for row in accumulating:
        source = (MODEL / goldencov.source_path(row["Golden"]).removeprefix("model/")).read_text()
        known = goldencov.parameters(source, row["Golden"].rsplit(".", 1)[-1])
        for column in validators.DATAPATH_TERMS:
            kind, names = validators.parse_datapath(datapath[row["Op"]][column])
            assert kind != "names" or set(names) <= set(known), (row["Op"], column)
            assert kind != "in" or names[0] in datapath, (row["Op"], column)


def test_template_shows_a_measured_result_beside_a_proxy():
    rows = _table("accuracy")
    assert [row["Kind"] for row in rows] == ["measured", "proxy"]
    assert rows[0]["Evidence"].startswith("RUN-") and rows[0]["Fallback"] == "GEMM"
    assert "## No accuracy target" in TEMPLATE.text


def test_skill_asks_for_evidence_and_semantics_not_assumptions():
    text = SPEC.skill_text
    for needle in (
        "| Op | Bias | Zero point | Clamp | Rounding |",
        "| Workload | Quality metric | Reference | Target | Result | Scheme | Kind | Evidence",
        "`npu-perf import",
        "`proxy`",
        "## No accuracy target",
        "`accuracy_evidenced`",
        "not literal zero",
    ):
        assert needle in text, needle
    assert "as an assumption to be measured" not in text
