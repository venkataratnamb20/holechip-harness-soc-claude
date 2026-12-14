"""Unit and property tests for the PPA budget tree rules (npu_harness.budget)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import budget
from npu_harness.layout import HEADERS
from npu_harness.tables import render_table

M = "Power (production)"


def rows(*items):
    return tuple(budget.BudgetRow(*item, line=n) for n, item in enumerate(items, start=1))


GOOD = rows(
    ("NPU chip", M, "2.5", "W", "10%", "—", "REQ-PWR-001"),
    ("Matrix engine", M, "1.3", "W", "10%", "NPU chip", "REQ-PWR-001"),
    ("SRAM", M, "0.35", "W", "0.05", "NPU chip", "REQ-PWR-001"),
    ("PHY", M, "0.6", "W", "", "NPU chip", "REQ-PWR-001"),
    ("MAC array", M, "1.0", "W", "—", "Matrix engine", "REQ-PWR-001"),
    ("NPU chip", "Area (pilot)", "1.0", "mm2", "0", "—", "REQ-AREA-001"),
)


def test_parse_margin():
    assert budget.parse_margin("10%", 2.0) == pytest.approx(0.2)
    assert budget.parse_margin("10 %", 2.0) == pytest.approx(0.2)
    assert budget.parse_margin("0.3", 2.0) == pytest.approx(0.3)
    for empty in ("", "—", "-", "–", "n/a"):
        assert budget.parse_margin(empty, 2.0) == 0.0
    assert budget.parse_margin("lots", 2.0) is None
    assert budget.parse_margin("x%", 2.0) is None
    assert budget.parse_margin("10% [A2]", 2.0) == pytest.approx(0.2)
    assert budget.parse_margin("[A2]", 2.0) == 0.0


def test_budget_numbers_may_carry_evidence_tags():
    tagged = rows(
        ("Tile", "Area (pilot)", "125240 [S1] [A1]", "um2", "30% [A2]", "—", "REQ-AREA-002"),
        ("SRAM", "Area (pilot)", "17547 [S2]", "um2", "0", "Tile", "REQ-AREA-002"),
    )
    assert budget.violations(tagged) == ()


def test_good_tree_has_no_violations():
    assert budget.violations(GOOD) == ()


def test_children_over_headroom():
    over = GOOD + rows(("PCIe", M, "0.2", "W", "—", "NPU chip", "REQ-PWR-001"))
    (message,) = budget.violations(over)
    assert "children of 'NPU chip' (Power (production)) sum to 2.45 W" in message
    assert "2.5 - 0.25 = 2.25 W" in message


def test_unknown_parent_unit_mismatch_and_bad_numbers():
    bad = rows(
        ("NPU chip", M, "2.5", "W", "10%", "—", "REQ-PWR-001"),
        ("Engine", M, "1.0", "W", "—", "NPU", "REQ-PWR-001"),
        ("Cache", "Area (pilot)", "1.0", "mm2", "—", "NPU chip", "REQ-AREA-001"),
        ("SRAM", M, "100", "mW", "—", "NPU chip", "REQ-PWR-001"),
        ("PHY", M, "lots", "W", "—", "NPU chip", "REQ-PWR-001"),
        ("Fabric", M, "0.1", "W", "plenty", "NPU chip", "REQ-PWR-001"),
    )
    found = budget.violations(bad)
    assert any("'Engine' (Power (production)): parent 'NPU' has no row" in v for v in found)
    assert any("'Cache' (Area (pilot)): parent 'NPU chip' has no row" in v for v in found)
    assert any("unit 'mW' differs from parent 'NPU chip' unit 'W'" in v for v in found)
    assert any("Budget 'lots' is not a number" in v for v in found)
    assert any("Margin 'plenty' is not a number or a percentage" in v for v in found)


def test_duplicates_and_cycles():
    dup = rows(
        ("NPU chip", M, "2.5", "W", "—", "—", "REQ-PWR-001"),
        ("NPU chip", M, "2.0", "W", "—", "—", "REQ-PWR-001"),
    )
    assert budget.violations(dup) == (
        "row 2: duplicate block 'NPU chip' for metric 'Power (production)'",
    )
    cyc = rows(
        ("A", M, "1", "W", "—", "B", "REQ-PWR-001"),
        ("B", M, "1", "W", "—", "A", "REQ-PWR-001"),
        ("C", M, "1", "W", "—", "C", "REQ-PWR-001"),
    )
    found = budget.violations(cyc)
    assert "cycle in Power (production): A -> B -> A" in found
    assert "cycle in Power (production): C -> C" in found


def test_parent_with_bad_budget_skips_sum():
    tree = rows(
        ("Top", M, "big", "W", "—", "—", "REQ-PWR-001"),
        ("Leaf", M, "1", "W", "—", "Top", "REQ-PWR-001"),
    )
    assert budget.violations(tree) == (
        "row 1 'Top' (Power (production)): Budget 'big' is not a number",
    )


def test_rows_from_text():
    text = render_table(HEADERS["budget"], (("NPU", M, "1", "W", "—", "—", "REQ-PWR-001"),))
    (row,) = budget.rows_from_text(text)
    assert row == budget.BudgetRow("NPU", M, "1", "W", "—", "—", "REQ-PWR-001", line=3)


# ---------------------------------------------------------------- properties

_amount = st.integers(min_value=1, max_value=1000)


@st.composite
def _valid_tree(draw):
    """A root with children whose budgets fit under the root's headroom."""
    children = draw(st.lists(_amount, min_size=1, max_size=6))
    margin_pct = draw(st.integers(min_value=0, max_value=50))
    total = sum(children)
    root = -(-total * 100 // (100 - margin_pct)) + draw(st.integers(min_value=0, max_value=50))
    items = [("Root", M, str(root), "W", f"{margin_pct}%", "—", "REQ-PWR-001")]
    items += [(f"C{i}", M, str(c), "W", "—", "Root", "REQ-PWR-001") for i, c in enumerate(children)]
    return rows(*items)


@given(_valid_tree(), st.sampled_from([0.001, 0.5, 2, 7.5, 1000]))
def test_scaling_all_budgets_keeps_validity(tree, factor):
    assert budget.violations(tree) == ()
    scaled = tuple(
        budget.BudgetRow(
            r.block,
            r.metric,
            repr(float(r.budget) * factor),
            r.unit,
            r.margin,
            r.parent,
            r.req,
            r.line,
        )
        for r in tree
    )
    assert budget.violations(scaled) == ()


@given(_valid_tree())
def test_child_exceeding_headroom_fails(tree):
    root = tree[0]
    headroom = float(root.budget) - budget.parse_margin(root.margin, float(root.budget))
    used = sum(float(r.budget) for r in tree[1:])
    extra = budget.BudgetRow(
        "Extra", M, repr(headroom - used + 1), "W", "—", "Root", "REQ-PWR-001", 99
    )
    assert any("children of 'Root'" in v for v in budget.violations(tree + (extra,)))


# ---------------------------------------------------------------- fix round (audit M6)


@pytest.mark.parametrize("value", ["nan", "inf", "-inf", "-4.5"])
def test_non_finite_and_negative_budgets_are_errors(value):
    tree = rows(
        ("Top", M, "10", "W", "—", "—", "REQ-PWR-001"),
        ("Leaf", M, value, "W", "—", "Top", "REQ-PWR-001"),
    )
    found = budget.violations(tree)
    assert any(f"Budget '{value}'" in v for v in found)


def test_negative_child_cannot_hide_an_overrun():
    tree = rows(
        ("Top", M, "1", "W", "—", "—", "REQ-PWR-001"),
        ("A", M, "5", "W", "—", "Top", "REQ-PWR-001"),
        ("B", M, "-4.5", "W", "—", "Top", "REQ-PWR-001"),
    )
    found = budget.violations(tree)
    assert any("Budget '-4.5' must be a finite number >= 0" in v for v in found)
    assert any("children of 'Top'" in v for v in found)


@pytest.mark.parametrize("margin", ["150%", "-5%", "-0.1", "12"])
def test_margins_outside_zero_to_budget_are_errors(margin):
    tree = rows(
        ("Top", M, "10", "W", margin, "—", "REQ-PWR-001"),
    )
    (message,) = budget.violations(tree)
    assert f"Margin '{margin}'" in message
    assert "between 0 and 100%" in message


@given(st.floats(min_value=0, max_value=100), st.floats(min_value=0.001, max_value=1e6))
def test_percent_margins_up_to_100_are_accepted(percent, value):
    tree = rows(
        ("Top", M, repr(value), "W", f"{percent}%", "—", "REQ-PWR-001"),
    )
    assert budget.violations(tree) == ()
