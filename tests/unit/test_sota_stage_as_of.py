"""``sota_survey_valid`` compares reference years against the S4 as-of date (item 12).

A live project fixes ``as_of`` at ``npu-state init`` and surveys in S4 days or
months later; when ``npu-state as-of S4 <date>`` recorded the stage's own
date, the survey's years are judged against it, else against ``as_of``.
"""

from __future__ import annotations

import json
from dataclasses import replace
from types import MappingProxyType

import pytest

from npu_harness import checks
from tests import phase2kit
from tests.conftest import PLUGIN_ROOT

STATE = ".npu/state.json"


@pytest.fixture(scope="module")
def snap(tmp_path_factory):
    """A complete Phase 2 project snapshot (the shared kit)."""
    root = phase2kit.build(tmp_path_factory.mktemp("sota_as_of") / "p")
    base = checks.read_snapshot(root, PLUGIN_ROOT)
    return replace(base, params=MappingProxyType({"min_references": 6}))


def with_state(snap, **changes):
    """The snapshot with fields of state.json changed."""
    data = json.loads(snap.files[STATE])
    data.update(changes)
    return checks.with_files(snap, {STATE: json.dumps(data)})


def survey(snap):
    """Run sota_survey_valid."""
    return checks.REGISTRY["sota_survey_valid"].func(snap, ())


def test_the_s4_date_replaces_an_earlier_project_as_of(snap):
    early = with_state(snap, as_of="2024-06-01")
    ok, detail = survey(early)
    assert not ok and "references dated after as_of 2024-06-01" in detail
    pinned = with_state(snap, as_of="2024-06-01", stage_as_of={"S4": "2026-12-01"})
    assert survey(pinned)[0], survey(pinned)[1]


def test_another_stage_date_does_not_count(snap):
    other = with_state(snap, as_of="2024-06-01", stage_as_of={"S5": "2026-12-01"})
    ok, detail = survey(other)
    assert not ok and "after as_of 2024-06-01" in detail


def test_an_early_s4_date_is_enforced_even_against_a_later_project_date(snap):
    strict = with_state(snap, as_of="2026-12-01", stage_as_of={"S4": "2024-06-01"})
    ok, detail = survey(strict)
    assert not ok and "after as_of 2024-06-01" in detail
