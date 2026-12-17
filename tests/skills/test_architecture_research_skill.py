"""Conformance tests for the architecture-research skill (Phase 2 S4 note, §4.1, §9).

Besides the common checks, these pin the survey rules G3 ``sota_survey_valid``
applies (six references, two dataflows, ``n/a`` never 0, techniques citing
defined references) on the template, and check that the template's rows for
the open-source designs in ``evals/socs`` agree with their ground truth.
"""

from __future__ import annotations

import importlib.util
import re
import sys
import tomllib
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s4_skill_checks.py")


def _load():
    """Load the shared S4 check helper once."""
    name = "npu_s4_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()
OUTPUT = f"{chk.ARCH_DIR}/sota-survey.md"
SPEC = chk.S4Skill(
    name="architecture-research",
    paths=(OUTPUT,),
    tables=("reference", "technique"),
    commands=(
        "npu-source check",
        f"npu-trace validate {OUTPUT}",
        f"npu-trace evidence {OUTPUT}",
        "npu-gate check G3",
    ),
    output=OUTPUT,
    template="sota-survey.md",
    runs=False,
)
DATAFLOWS = {
    "weight-stationary",
    "output-stationary",
    "input-stationary",
    "row-stationary",
    "vector",
    "scalar",
    "configurable",
    "other",
}
#: Template row -> (eval SoC folder, values its row must state, as the ground truth gives them).
GROUND_TRUTH = {
    "REF-gemmini": ("gemmini", ("16x16", "256 KiB scratchpad", "64 KiB accumulator", "INT8")),
    "REF-nvdla-small": ("nvdla-small", ("64 INT8 MACs", "8x8", "128 KB")),
    "REF-vta": ("vta", ("1x16x16", "256 KiB weight", "128 KiB accumulator", "32 KiB input")),
    "REF-coral-npu": ("coral-npu", ("256 MACs per cycle", "8 KB ITCM", "32 KB DTCM", "BF16")),
}


@pytest.mark.parametrize("check", chk.SKILL_CHECKS + chk.TEMPLATE_CHECKS, ids=chk.check_id)
def test_common(check):
    chk.run_checks(SPEC, check)


def _references():
    return chk.rows(chk.fill(SPEC.template_text), "reference")


def test_survey_rules_on_the_template():
    refs = _references()
    assert len(refs) >= 6
    assert {row[5] for row in refs} <= DATAFLOWS and len({row[5] for row in refs}) >= 2
    for row in refs:
        assert re.fullmatch(r"REF-[a-z0-9]+(?:-[a-z0-9]+)*", row[0])
        assert re.fullmatch(r"\d{4}", row[3])
        assert row[4] in {"ASIC", "IP", "open-source", "research", "FPGA"}
        for cell in (row[10], row[11]):
            assert cell == "n/a" or float(cell) > 0, row
        assert row[14] in {"High", "Medium", "Low"}


def test_techniques_cite_defined_references():
    defined = {row[0] for row in _references()}
    techniques = chk.rows(chk.fill(SPEC.template_text), "technique")
    assert techniques
    categories = {
        "dataflow",
        "numerics",
        "sparsity",
        "memory",
        "non-gemm",
        "interconnect",
        "scheduling",
        "power",
        "other",
    }
    for row in techniques:
        assert row[2] in categories
        refs = {r.strip() for r in row[6].split(",")}
        assert refs <= defined, refs - defined


@pytest.mark.parametrize("ref", sorted(GROUND_TRUTH))
def test_open_source_rows_agree_with_the_eval_ground_truth(ref):
    soc, needles = GROUND_TRUTH[ref]
    row = " | ".join(next(r for r in _references() if r[0] == ref))
    for needle in needles:
        assert needle in row, needle
    truth = tomllib.loads(
        (chk.REPO / "evals" / "socs" / soc / "ground_truth.toml").read_text(encoding="utf-8")
    )
    assert str(truth["meta"]["year"]) in row
    urls = set(truth["meta"]["sources"]) | {s["source"] for s in truth["spec"]}
    tag = row.split(" | ")[13]
    sources = "\n".join(chk.section(SPEC.template_text, "Sources"))
    line = next(line for line in sources.splitlines() if line.startswith(f"- {tag}"))
    assert any(url in line for url in urls), line


def test_where_to_look_covers_venues_and_open_designs():
    text = (SPEC.folder / "references" / "where-to-look.md").read_text(encoding="utf-8")
    for needle in (
        "ISCA",
        "MICRO",
        "HPCA",
        "ASPLOS",
        "ISSCC",
        "VLSI",
        "Hot Chips",
        "arXiv",
        "Gemmini",
        "NVDLA",
        "VTA",
        "Coral NPU",
        "Eyeriss",
        "as_of",
    ):
        assert needle in text, needle


def test_skill_pins_sources_and_never_writes_zero_for_unknown():
    text = SPEC.skill_text
    for needle in (
        "npu-source fetch",
        "npu-source add",
        "mcp__plugin_npu_sources__fetch",
        "mcp__plugin_npu_sources__read",
        "`n/a`",
        "never 0",
        "as_of",
        "Never install",
        "min_references",
    ):
        assert needle in text, needle


def test_where_to_look_covers_repositories_refused_hosts_and_other_socs():
    text = (SPEC.folder / "references" / "where-to-look.md").read_text(encoding="utf-8")
    for needle in (
        "git clone",
        "--filter=blob:none",
        "npu-source add",
        "commit",
        "refused",
        "not pinned",
        "OpenTitan",
        "Ibex",
        "X-HEEP",
        "Croc",
        "Caliptra",
    ):
        assert needle in text, needle
    assert "refused" in SPEC.skill_text and "not pinned" in SPEC.skill_text
