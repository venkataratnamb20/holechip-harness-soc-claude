"""Conformance tests for the transformer-workload-analysis skill (Phase 2 §4.1, §5.2, §9)."""

from __future__ import annotations

import importlib.util
import sys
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
OUTPUT = f"{chk.ARCH_DIR}/workload-analysis.md"
SPEC = chk.S4Skill(
    name="transformer-workload-analysis",
    paths=(OUTPUT, "perf/model.toml"),
    tables=("op",),
    commands=(
        "npu-perf check",
        f"npu-trace validate {OUTPUT}",
        f"npu-trace evidence {OUTPUT}",
        "npu-gate check G3",
    ),
    output=OUTPUT,
    template="workload-analysis.md",
)
DECODER_KEYS = {
    "id",
    "kind",
    "source",
    "layers",
    "hidden",
    "heads",
    "kv_heads",
    "head_dim",
    "ffn",
    "gated_ffn",
    "vocab",
    "seq_in",
    "seq_out",
    "batch",
    "weight_bits",
    "act_bits",
    "kv_bits",
}


@pytest.mark.parametrize("check", chk.SKILL_CHECKS + chk.TEMPLATE_CHECKS, ids=chk.check_id)
def test_common(check):
    chk.run_checks(SPEC, check)


def test_model_template_matches_contract_keys():
    data = chk.load_toml(SPEC.name, "model.toml")
    decoder, ops = data["workload"]
    assert set(decoder) == DECODER_KEYS
    assert decoder["kind"] == "decoder"
    assert set(ops) == {"id", "kind", "phase", "source", "op"}
    assert ops["kind"] == "ops" and ops["phase"] == "single"
    assert set(ops["op"][0]) == {"name", "gop", "mb"}
    assert all("EXAMPLE" in w["source"] for w in data["workload"])


def test_operator_intensity_is_gop_over_mb():
    for row in chk.rows(chk.fill(SPEC.template_text), "op"):
        gop, mb, intensity = row[3], float(row[4]), row[5]
        if mb == 0:
            assert intensity == "—", row
        else:
            assert float(intensity) == pytest.approx(float(gop) * 1000 / mb, rel=0.01), row


def test_every_decoder_workload_has_prefill_decode_and_totals():
    filled = chk.rows(chk.fill(SPEC.template_text), "op")
    phases = {(row[0], row[1]) for row in filled}
    assert {("WL-01", "prefill"), ("WL-01", "decode"), ("WL-10", "single")} <= phases
    totals = {(row[0], row[1]) for row in filled if row[2] == "total"}
    assert totals == phases


def test_workloads_in_template_match_model_template():
    ids = {w["id"] for w in chk.load_toml(SPEC.name, "model.toml")["workload"]}
    assert {row[0] for row in chk.rows(SPEC.template_text, "op")} == ids


def test_template_lists_unmodelled_workloads():
    assert "Not modelled" in chk.level2(SPEC.template_text)
    assert chk.section(SPEC.template_text, "Not modelled")


def test_skill_runs_the_engine_and_its_mcp_tool():
    text = SPEC.skill_text
    for needle in (
        "npu-perf workload",
        "mcp__plugin_npu_perfmodel__workload",
        "npu-source fetch",
        "mean context",
        'kind = "ops"',
        "## Not modelled",
    ):
        assert needle in text, needle


def test_skill_explains_fractional_storage_bits():
    """Group-scaled formats store more than their nominal bits (edge-llm-m2 finding 3)."""
    text = SPEC.skill_text
    for needle in ("fractional", "4.5", "group", "per-point", "`weight_bits`", "`kv_bits`"):
        assert needle in text, needle


def test_skill_says_one_workload_per_not_modelled_line_and_composite_loads():
    text = SPEC.skill_text
    assert "one workload per line" in text
    assert "composite" in text and "concurrent" in text
    other = "\n".join(chk.section(text, "Purpose"))
    assert "every later step stays the same" not in other
    assert "Model limitations" in other


def test_model_template_comments_allow_fractional_bits():
    text = (SPEC.folder / "templates" / "model.toml").read_text(encoding="utf-8")
    assert "4.5" in text and "fractional" in text
