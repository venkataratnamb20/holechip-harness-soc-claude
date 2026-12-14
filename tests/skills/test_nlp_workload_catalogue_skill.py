"""Behavioural tests for the nlp-workload-catalogue skill."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path


def _lint():
    """Load the shared S1 skill checks by file path."""
    name = "npu_s1_skill_lint"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, Path(__file__).with_name("_s1_skill_lint.py")
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


lint = _lint()
SKILL = "nlp-workload-catalogue"
OUTPUT = "docs/product-research/concept/workload-catalogue.md"
WORKLOAD_HEADER = (
    "| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target "
    "| Source |"
)


def test_skill_follows_contract_conventions_and_forks():
    lint.assert_skill_shape(
        SKILL, outputs=(OUTPUT,), fork=True, paths=(OUTPUT,), validate_targets=(OUTPUT,)
    )


def test_skill_names_header_and_use_case_adaptation():
    text = lint.skill_text(SKILL)
    assert WORKLOAD_HEADER in text
    assert "use-case catalogue" in text


def test_template_workload_rows_follow_contract():
    text = lint.template_text(SKILL, "workload-catalogue.md")
    lint.assert_template_basics(text, machine_headers=(WORKLOAD_HEADER,))
    rows = lint.table_rows(text, WORKLOAD_HEADER)
    ids = [row["ID"] for row in rows]
    assert all(re.fullmatch(r"WL-\d{2}", identifier) for identifier in ids)
    assert len(ids) == len(set(ids))
    for row in rows:
        assert lint.TAG_RE.search(row["Source"]), f"{row['ID']} needs a source tag"
        assert row["Metric"] and row["Target"]
    models = " ".join(row["Model"] for row in rows)
    for family in ("Llama", "Whisper", "BERT", "NLLB"):
        assert family in models, f"no example workload with a {family} model"
    assert lint.untagged_number_lines(text) == []


def test_reference_lists_verified_mlperf_names_and_model_cards():
    text = lint.reference_text(SKILL, "mlperf-and-reference-models.md")
    for needle in (
        "v6.1",
        "MLPerf Client v2.5",
        "llama3.1-8b",
        "whisper",
        "bert",
        "qwen3.6-27b",
        "https://github.com/mlcommons/inference",
        "https://mlcommons.org/benchmarks/client",
        "2026-12-13",
    ):
        assert needle in text, needle


def test_skill_covers_workload_classes_beyond_llms():
    text = lint.skill_text(SKILL)
    for needle in (
        "encoder",
        "speech",
        "vision",
        "keyword spotting",
        "anomaly",
        "frames/s",
        "inferences/s",
        "speedup",
        "MLPerf Tiny",
    ):
        assert needle in text, needle


def test_non_ml_socs_lead_with_the_briefs_own_success_criteria():
    purpose = lint.section(lint.skill_text(SKILL), "Purpose")
    assert "success criteria" in purpose
    assert purpose.index("success criteria") < purpose.index("CoreMark")


def test_reference_lists_verified_tiny_and_vision_tasks():
    text = lint.reference_text(SKILL, "mlperf-and-reference-models.md")
    for needle in (
        "MLPerf Tiny",
        "Speech Commands",
        "DS-CNN",
        "Visual wake words",
        "ToyADMOS",
        "Streaming wakeword",
        "resnet50-v1.5",
        "YOLO11l",
        "https://mlcommons.org/benchmarks/inference-tiny/",
    ):
        assert needle in text, needle


def test_template_has_vision_and_keyword_spotting_examples():
    rows = lint.table_rows(lint.template_text(SKILL, "workload-catalogue.md"), WORKLOAD_HEADER)
    models = " ".join(row["Model"] for row in rows)
    assert "DS-CNN" in models and "ResNet" in models


def test_non_ml_socs_rank_conflicting_success_criteria_and_size_memory():
    procedure = lint.section(lint.skill_text(SKILL), "Procedure")
    assert "rank the brief's success criteria" in procedure
    assert "top-ranked criterion" in procedure
    assert "program size and memory footprint" in procedure
    reference = lint.reference_text(SKILL, "mlperf-and-reference-models.md")
    assert "Rank conflicting criteria" in reference
    assert "Program size and memory footprint" in reference


def test_reference_explains_the_as_of_citation_fallback():
    text = lint.reference_text(SKILL, "mlperf-and-reference-models.md")
    assert "dates the fact" in text and "confidence one step" in text


def test_template_is_versioned():
    lint.assert_versioned(
        lint.template_text(SKILL, "workload-catalogue.md"), "workload-catalogue.md"
    )


def test_automotive_workloads_are_covered():
    text = lint.skill_text(SKILL)
    assert "`automotive`" in text and "AEC-Q100" in text
    reference = lint.reference_text(SKILL, "mlperf-and-reference-models.md")
    assert "Automotive" in reference and "Grade 1" in reference


def test_vision_workload_guidance():
    """examples-findings A9, C11: vision rows reinterpret the NLP-centric columns."""
    text = lint.skill_text(SKILL)
    for needle in ("frames/s", "resolution", "MP/s", "encoder", "pixel-rate", "streams"):
        assert needle in text, needle
    reference = lint.reference_text(SKILL, "mlperf-and-reference-models.md")
    assert "Vision and camera workloads" in reference
    for needle in ("MP/s", "4KP30", "248.8", "encoder", "Seq in"):
        assert needle in reference, needle
