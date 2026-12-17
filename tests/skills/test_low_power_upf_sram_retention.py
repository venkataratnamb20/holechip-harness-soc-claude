"""Retention by an SRAM macro's own retention mode (client-npu-ip round-2 review, defect 2).

``upf_draft.py`` drafted ``set_retention`` with save and restore signals (flop
retention) for every switchable domain whose Retention cell is not ``none``,
also for a domain whose only state is an SRAM bank kept by the macro's own
retention mode (array held, periphery off). A Retention cell that starts with
``sram:`` now says so: the draft writes no ``set_retention`` for that domain,
only a comment for S6 (connect the macro's array supply and retention pins),
and keeps its switch and isolation; npu-lint accepts the domain without
``set_retention``. A cell without the ``sram:`` keyword drafts as before.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from npu_harness import checks, lint
from tests import phase2kit

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "skills" / "low-power-upf" / "scripts" / "upf_draft.py"
FROZEN = REPO / "tests" / "fixtures" / "upf" / "upf_draft_v0_6_0.py"
HEADER = (
    "| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |"
)
DELIM = "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"


def _load(name: str, path: Path):
    """Load a script as a module once (shared name with the other upf_draft tests)."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


up = _load("npu_skill_upf_draft", SCRIPT)
old = _load("npu_skill_upf_draft_v0_6_0", FROZEN)

AON = "| PD_AON | VDD_AON | 0.75 | Active, Retention, Off | No | — | — | BLK-pmu | — |"
RET = (
    "| PD_RET | VDD_RET | 0.75 | Active, Retention | Yes | clamp 0 on every output "
    "| {retention} | BLK-ret-sram | — |"
)
CELL = "sram: 64 KiB bank held in its retention mode (ret_ctrl), periphery off"


def doc(*rows: str) -> str:
    """A power-intent document with one Power-domain table."""
    return "\n".join(["# Power intent", "", HEADER, DELIM, *rows, ""])


def draft(text: str) -> str:
    """Analyse an error-free document and render its UPF."""
    report = up.analyse(text)
    assert report.errors == (), [f.message for f in report.errors]
    return up.render_upf(report, "p.md")


@pytest.mark.parametrize(
    "cell",
    [CELL, "SRAM : bank 0 in retention mode", "Sram:bank 0", "  sram:  bank 0 kept"],
)
def test_sram_retention_drafts_no_flop_retention(cell):
    text = doc(AON, RET.format(retention=cell))
    upf = draft(text)
    assert not [line for line in upf.splitlines() if line.startswith("set_retention")]
    assert "create_power_switch sw_PD_RET -domain PD_RET" in upf
    assert "set_isolation iso_PD_RET -domain PD_RET" in upf
    comments = [line for line in upf.splitlines() if line.startswith("# Retention by SRAM macro")]
    assert len(comments) == 1 and comments[0].endswith(cell.split(":", 1)[1].strip())
    assert "no set_retention" in comments[0] and "S6" in comments[0]
    assert lint.upf_problems("constraints/upf/top.upf", upf, text) == ()


@pytest.mark.parametrize(
    "cell",
    [
        "SRAM array on the always-on retention supply",
        "64 KiB SRAM bank held in its retention mode, periphery off",
        "sram bank 0 kept",
    ],
)
def test_prose_about_sram_still_drafts_flop_retention_as_before(cell):
    text = doc(AON, RET.format(retention=cell))
    report = up.analyse(text)
    assert up.render_upf(report, "p.md") == old.render_upf(old.analyse(text), "p.md")
    assert "set_retention ret_PD_RET -domain PD_RET" in up.render_upf(report, "p.md")


def test_npu_lint_still_wants_flop_retention_without_the_keyword():
    text = doc(AON, RET.format(retention="64 KiB SRAM bank held in its retention mode"))
    upf = "\n".join(
        line for line in draft(text).splitlines() if not line.startswith("set_retention")
    )
    messages = [p.message for p in lint.upf_problems("t.upf", upf, text)]
    assert messages == ["switchable power domain PD_RET has no set_retention -domain PD_RET"]


@settings(max_examples=80, deadline=None)
@given(kinds=st.lists(st.sampled_from(("sram", "flops", "none")), min_size=1, max_size=5))
def test_an_sram_domain_never_gets_set_retention(kinds):
    cells = {"sram": "sram: bank kept", "flops": "state flops", "none": "none (reload)"}
    rows = [AON] + [
        f"| PD_{index} | VDD_{index} | 0.75 | Active | Yes | clamp 0 | {cells[kind]} "
        f"| BLK-b{index} | — |"
        for index, kind in enumerate(kinds)
    ]
    text = doc(*rows)
    upf = draft(text)
    for index, kind in enumerate(kinds):
        has = f"set_retention ret_PD_{index} -domain PD_{index} " in upf
        assert has is (kind == "flops")
    assert lint.upf_problems("constraints/upf/top.upf", upf, text) == ()


@pytest.mark.xfail(
    strict=True,
    reason=(
        "lib/npu_harness/checks.py (gate owner): power_intent_valid must not require "
        "set_retention when the Retention cell starts with 'sram:'"
    ),
)
def test_g4_accepts_sram_retention_without_set_retention(tmp_path):
    snap = checks.read_snapshot(phase2kit.build(tmp_path / "project"), REPO)
    intent, upf = snap.layout.path("power_intent"), snap.layout.path("upf")
    assert "| clamp 0 | none |" in snap.files[intent]
    files = {
        intent: snap.files[intent].replace("| clamp 0 | none |", "| clamp 0 | sram: bank 0 |"),
        upf: snap.files[upf].replace("set_retention ret_core -domain PD_CORE\n", ""),
    }
    ok, detail = checks.REGISTRY["power_intent_valid"].func(checks.with_files(snap, files), ())
    assert ok, detail


def test_the_skill_reference_and_contract_document_sram_retention():
    for path in (
        REPO / "skills" / "low-power-upf" / "SKILL.md",
        REPO / "skills" / "low-power-upf" / "references" / "isolation-and-paths.md",
        REPO / "docs" / "dev" / "phase2-contract.md",
    ):
        text = path.read_text(encoding="utf-8")
        assert "`sram:`" in text, path
        assert "macro" in text, path
