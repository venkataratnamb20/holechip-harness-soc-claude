"""Unit and property tests for ID and evidence-tag patterns (npu_harness.ids)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import ids


@pytest.mark.parametrize(
    ("kind", "text"),
    [
        ("IDEA", "IDEA-03"),
        ("WL", "WL-02"),
        ("MR", "MR-007"),
        ("COMP", "COMP-hailo-10h"),
        ("PR", "PR-012"),
        ("REQ", "REQ-PERF-003"),
        ("SPEC", "SPEC-021"),
        ("RISK", "RISK-004"),
        ("ADR", "ADR-0002"),
        ("MR", "MR-1000"),
        ("BLK", "BLK-mac-array"),
        ("BLK", "BLK-dma"),
        ("DP", "DP-03"),
        ("DP", "DP-120"),
        ("KPI", "KPI-01"),
        ("VP", "VP-007"),
        ("RUN", "RUN-0123456789"),
        ("RUN", "RUN-abcdef0123"),
        ("REF", "REF-gemmini"),
        ("REF", "REF-intel-npu-4"),
        ("TECH", "TECH-03"),
        ("CAND", "CAND-02"),
    ],
)
def test_valid_ids(kind, text):
    assert ids.is_id(kind, text)


@pytest.mark.parametrize(
    ("kind", "text"),
    [
        ("IDEA", "IDEA-3"),
        ("MR", "MR-07"),
        ("COMP", "COMP-Hailo"),
        ("COMP", "COMP-hailo-"),
        ("REQ", "REQ-FOO-001"),
        ("REQ", "REQ-PERF-01"),
        ("SPEC", "spec-001"),
        ("ADR", "ADR-002"),
        ("NOPE", "MR-001"),
        ("BLK", "BLK-Mac"),
        ("BLK", "BLK-mac-"),
        ("DP", "DP-1"),
        ("KPI", "KPI-1"),
        ("VP", "VP-07"),
        ("RUN", "RUN-ABCDEF0123"),
        ("RUN", "RUN-012345678"),
        ("REF", "REF-Gemmini"),
        ("TECH", "TECH-3"),
        ("CAND", "CAND-2"),
    ],
)
def test_invalid_ids(kind, text):
    assert not ids.is_id(kind, text)


def test_kind_of():
    assert ids.kind_of("REQ-MEM-010") == "REQ"
    assert ids.kind_of("BLK-softmax-unit") == "BLK"
    assert ids.kind_of("DP-02") == "DP"
    assert ids.kind_of("KPI-04") == "KPI"
    assert ids.kind_of("VP-010") == "VP"
    assert ids.kind_of("RUN-3fa9c2d1e0") == "RUN"
    assert ids.kind_of("REF-nvdla-small") == "REF"
    assert ids.kind_of("TECH-12") == "TECH"
    assert ids.kind_of("CAND-03") == "CAND"
    assert ids.kind_of("COMP-coral-edge-tpu") == "COMP"
    assert ids.kind_of("hello") is None


def test_find_ids_respects_word_boundaries_and_order():
    text = "See MR-001, PR-002 and SPR-003; also MR-001 again and REQ-SW-004."
    assert ids.find_ids(text) == ("MR-001", "PR-002", "REQ-SW-004")
    assert ids.find_ids(text, ("PR",)) == ("PR-002",)


def test_split_refs():
    assert ids.split_refs(" MR-001, PR-002 ,, ") == ("MR-001", "PR-002")
    assert ids.split_refs("") == ()


def test_evidence_tags():
    assert ids.has_evidence_tag("value 3 W [S2]")
    assert ids.has_evidence_tag("value [A10]")
    assert not ids.has_evidence_tag("value [B2]")
    assert ids.evidence_tags("[S1] and [A2], [S1]") == ("[S1]", "[A2]")
    assert ids.has_source_tag("see [S12]")
    assert not ids.has_source_tag("see [A12]")


def test_areas_are_the_contract_list():
    assert ids.AREAS == (
        "PERF",
        "PWR",
        "AREA",
        "MEM",
        "NUM",
        "IF",
        "SW",
        "SEC",
        "PKG",
        "REL",
        "DBG",
        "CLK",
        "PROC",
        "SAF",
    )
    assert ids.is_id("REQ", "REQ-SAF-001")


_slug = st.from_regex(r"[a-z0-9]{1,6}(-[a-z0-9]{1,6}){0,2}", fullmatch=True)
_numbered = st.sampled_from(
    [("IDEA", 2), ("WL", 2), ("MR", 3), ("PR", 3), ("SPEC", 3), ("RISK", 3)]
)


@given(_numbered, st.integers(min_value=0, max_value=999))
def test_numbered_ids_round_trip(kind_width, number):
    kind, width = kind_width
    text = f"{kind}-{number:0{width}d}"
    assert ids.is_id(kind, text)
    assert ids.kind_of(text) == kind
    assert ids.find_ids(f"see ({text}).") == (text,)


@given(st.sampled_from(ids.AREAS), st.integers(min_value=0, max_value=999))
def test_req_ids_round_trip(area, number):
    text = f"REQ-{area}-{number:03d}"
    assert ids.is_id("REQ", text)
    assert ids.find_ids(f"Source: {text}, x") == (text,)


@given(_slug)
def test_comp_ids_round_trip(slug):
    text = f"COMP-{slug}"
    assert ids.is_id("COMP", text)
    assert ids.find_ids(f"vs {text} here") == (text,)


@given(st.integers(min_value=0, max_value=99))
def test_too_short_numbers_are_rejected(number):
    assert not ids.is_id("MR", f"MR-{number:02d}")
