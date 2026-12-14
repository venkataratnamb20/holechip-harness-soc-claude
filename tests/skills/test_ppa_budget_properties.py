"""Hypothesis properties for skills/ppa-budget/scripts/budget_rollup.py.

The properties pin what must hold for every Budget table, not just the
hand-written examples:

* a tree built so that every parent covers its children plus its margin
  passes with no findings, whatever its shape, margins or row order;
* inflating one child past its parent's headroom flags exactly that parent;
* the findings do not depend on row order;
* the parser never raises, whatever text it is given;
* rendering cells into a row and splitting it again is lossless.
"""

from __future__ import annotations

import importlib.util
import json
import math
import re
import sys
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "skills" / "ppa-budget" / "scripts" / "budget_rollup.py"

HEADER = "| Block | Metric | Budget | Unit | Margin | Parent | Req |"
DELIM = "| --- | --- | --- | --- | --- | --- | --- |"


def _load():
    """Load the script as a module without making skills/ a package."""
    spec = importlib.util.spec_from_file_location("npu_skill_budget_rollup_props", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


br = _load()


@st.composite
def valid_trees(draw):
    """Draw a valid budget tree as a list of row tuples.

    Node 0 is the root; every other node picks an earlier node as parent, so
    the structure is always a tree. Budgets are built bottom-up so that each
    parent's budget is its children's sum plus its margin plus some slack.
    """
    size = draw(st.integers(min_value=1, max_value=12))
    parents = [None] + [draw(st.integers(0, index - 1)) for index in range(1, size)]
    budgets = [0] * size
    margins = [""] * size
    for node in reversed(range(size)):
        children = [child for child in range(size) if parents[child] == node]
        allocated = sum(budgets[child] for child in children)
        slack = draw(st.integers(0, 50))
        budget = allocated + slack + (0 if children else draw(st.integers(0, 100)))
        if draw(st.booleans()) or budget == 0:
            margin_abs = draw(st.integers(0, budget - allocated))
            margins[node] = f"{margin_abs} [A2]"
        else:
            max_pct = math.floor(100 * (budget - allocated) / budget)
            margins[node] = f"{draw(st.integers(0, max_pct))}% [A2]"
        budgets[node] = budget
    rows = []
    for node in range(size):
        parent = "—" if parents[node] is None else f"B{parents[node]}"
        rows.append(
            (
                f"B{node}",
                "Power (pilot)",
                f"{budgets[node]} [A1]",
                "mW",
                margins[node],
                parent,
                "REQ-PWR-001",
            )
        )
    return rows, parents, budgets


def render(rows) -> str:
    """Render row tuples as one Budget table."""
    body = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([HEADER, DELIM, *body, ""])


def finding_keys(report):
    """Order-free view of findings: rule, metric and block (no line numbers)."""
    return sorted((f.severity, f.rule, f.metric, f.block) for f in report.findings)


@given(valid_trees())
def test_valid_trees_pass(tree):
    rows, _, _ = tree
    report = br.analyse(render(rows))
    assert report.findings == ()
    assert report.ok
    assert all(rollup.headroom >= -1e-9 for rollup in report.rollups)


@given(valid_trees(), st.randoms(use_true_random=False))
def test_row_order_does_not_matter(tree, rnd):
    rows, _, _ = tree
    shuffled = list(rows)
    rnd.shuffle(shuffled)
    assert finding_keys(br.analyse(render(shuffled))) == finding_keys(br.analyse(render(rows)))


@given(valid_trees(), st.integers(min_value=1, max_value=100), st.data())
def test_inflating_a_child_flags_only_its_parent(tree, extra, data):
    rows, parents, budgets = tree
    with_children = sorted({p for p in parents if p is not None})
    if not with_children:
        return
    parent = data.draw(st.sampled_from(with_children))
    child = data.draw(st.sampled_from([c for c, p in enumerate(parents) if p == parent]))
    report = br.analyse(render(rows))
    headroom = next(r.headroom for r in report.rollups if r.block == f"B{parent}")
    new_budget = budgets[child] + math.ceil(headroom) + extra
    inflated = list(rows)
    inflated[child] = (rows[child][0], rows[child][1], f"{new_budget} [A1]", *rows[child][3:])
    flagged = [f.block for f in br.analyse(render(inflated)).findings]
    assert flagged == [f"B{parent}"]


@given(st.text())
def test_analyse_never_raises_on_any_text(text):
    report = br.analyse(text)
    assert isinstance(report.findings, tuple)


cell_text = st.text(
    alphabet=st.characters(blacklist_categories=("Cs", "Cc", "Zl", "Zp")), max_size=12
)


@settings(max_examples=200)
@given(st.lists(st.tuples(*[cell_text] * 7), min_size=1, max_size=8))
def test_analyse_never_raises_on_random_cells(rows):
    safe = [tuple(cell.replace("|", "\\|") for cell in row) for row in rows]
    report = br.analyse(render(safe))
    assert isinstance(report.ok, bool)


@given(st.lists(cell_text.map(str.strip).filter(lambda c: "\\" not in c), min_size=1, max_size=6))
def test_split_row_round_trip(cells):
    line = "| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |"
    assert br.split_row(line) == tuple(cells)


@given(
    st.decimals(min_value=0, max_value=10**6, places=3, allow_nan=False, allow_infinity=False),
    st.sampled_from(["", " [A1]", " [S12]", " [A3] [S1]"]),
)
def test_parse_quantity_reads_back_formatted_numbers(value, suffix):
    quantity = br.parse_quantity(f"{value:f}{suffix}")
    assert quantity is not None
    assert quantity.value == float(value)
    assert quantity.percent is False


decimal_values = st.decimals(
    min_value=0, max_value=10**5, places=3, allow_nan=False, allow_infinity=False
)


@given(
    st.lists(decimal_values, min_size=1, max_size=8),
    decimal_values,
    st.sampled_from(["0", "10% [A2]", "2.5 [A2]"]),
)
def test_output_never_shows_exponent_noise(children, slack, margin):
    """Sums of decimal inputs print as plain decimals, in text and in JSON."""
    total = sum(children) + slack
    rows = [("Root", "Power (pilot)", f"{total:f} [A1]", "mW", margin, "—", "REQ-PWR-001")]
    rows += [
        (f"C{i}", "Power (pilot)", f"{value:f} [A1]", "mW", "0", "Root", "REQ-PWR-001")
        for i, value in enumerate(children)
    ]
    report = br.analyse(render(rows))
    printed = br.render_text(report, "x.md") + json.dumps(br.report_to_dict(report, "x.md"))
    assert not re.search(r"\d[eE][-+]?\d", printed), printed


@given(st.integers(min_value=0, max_value=100), st.integers(min_value=1, max_value=10**6))
def test_percentage_margin_is_fraction_of_budget(pct, budget):
    text = render(
        [("T", "Area (pilot)", f"{budget} [A1]", "um2", f"{pct}% [A2]", "—", "REQ-AREA-001")]
    )
    row = br.analyse(text).rows[0]
    assert math.isclose(row.margin, budget * pct / 100)
