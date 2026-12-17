"""Tests for the UPF lint's handling of per-port isolation exceptions (backlog item 8).

``upf_draft.py`` now writes ``set_isolation ... -elements {...}`` exception
strategies after a domain's default one, including ``-no_isolation`` for ports
that must cross unisolated. ``npu-lint`` must accept that, must not count a
``-no_isolation`` strategy as isolating a switchable domain, and must flag a
domain-wide ``-no_isolation`` (one without ``-elements``).
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from npu_harness import lint

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "skills" / "low-power-upf" / "scripts" / "upf_draft.py"
HEADER = (
    "| Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention | Blocks | Req |"
)
AON = "| PD_AON | VDD | 0.8 | Active, Standby | No | — | — | BLK-aon | — |"
IO = "| PD_IO | VDDIO | 1.8 | Active, Standby | No | — | — | BLK-pads | — |"
SOC = (
    "| PD_SOC | VDD_SOC | 0.8 | Active | Yes | clamp 0; clamp1: BLK-ddr/rst_n; "
    "io-retention@VDDIO: BLK-ddr/cke; no-isolation: BLK-noc/ack | none (reload) "
    "| BLK-ddr, BLK-noc | — |"
)


def intent(*rows: str) -> str:
    """A power-intent document with one Power-domain table."""
    return "\n".join(["# Power intent", "", HEADER, "| " + " | ".join(["---"] * 9) + " |", *rows])


def _draft_module():
    """Load upf_draft.py (shared module name with the skill tests)."""
    name = "npu_skill_upf_draft"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPT)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def test_a_drafted_upf_with_exceptions_lints_clean():
    up = _draft_module()
    text = intent(AON, IO, SOC)
    upf = up.render_upf(up.analyse(text), "p.md")
    assert "-no_isolation" in upf and "-elements {u_ddr/rst_n}" in upf
    assert lint.upf_problems("constraints/upf/top.upf", upf, text) == ()


def test_no_isolation_alone_does_not_isolate_a_switchable_domain():
    upf = (
        "create_power_domain PD_AON -include_scope\n"
        "create_power_domain PD_SOC -elements {u_ddr u_noc}\n"
        "set_isolation iso_PD_SOC_none -domain PD_SOC -elements {u_noc/ack} -no_isolation\n"
    )
    messages = [p.message for p in lint.upf_problems("t.upf", upf, intent(AON, SOC))]
    assert messages == ["switchable power domain PD_SOC has no set_isolation -domain PD_SOC"]


def test_a_domain_wide_no_isolation_is_a_problem_in_any_upf():
    upf = (
        "create_power_domain PD_AON -include_scope\n"
        "create_power_domain PD_SOC -elements {u_ddr}\n"
        "set_isolation iso_PD_SOC -domain PD_SOC -clamp_value 0 -applies_to outputs\n"
        "set_isolation iso_all -domain PD_SOC -no_isolation\n"
    )
    expected = [
        "set_isolation iso_all -no_isolation has no -elements: it leaves every port of "
        "PD_SOC unisolated"
    ]
    assert [p.message for p in lint.upf_problems(lint.PILOT_UPF, upf, None)] == expected
    found = lint.upf_problems("t.upf", upf, intent(AON, SOC))
    assert [p.message for p in found] == expected
