"""Unit and property tests for document versioning (npu_harness.versioning)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import versioning as v

GOOD = """# Market requirements

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLM-PR-MRD | 1.0 | Approved | 2026-12-14 | product-manager |

## Needs

Text.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-01 | product-manager | First draft |
| 1.0 | 2026-12-14 | product-manager | Approved for G1 |
"""


def test_a_complete_document_has_no_problems():
    assert v.problems("docs/x.md", GOOD) == ()
    assert v.version_of(GOOD) == "1.0"
    control = v.control(GOOD)
    assert control == v.Control(
        "EDGELLM-PR-MRD", "1.0", "Approved", "2026-12-14", "product-manager"
    )
    assert [r.version for r in v.revisions(GOOD)] == ["0.1", "1.0"]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (("| EDGELLM-PR-MRD | 1.0 |", "| edge-mrd | 1.0 |"), "Document 'edge-mrd' must look like"),
        (
            ("| 1.0 | Approved | 2026-12-14 | product", "| 1 | Approved | 2026-12-14 | product"),
            "Version '1'",
        ),
        (("| Approved | 2026-12-14 | product", "| Final | 2026-12-14 | product"), "Status 'Final'"),
        (
            ("| Approved | 2026-12-14 | product", "| Approved | 2026-13-14 | product"),
            "Date '2026-13-14'",
        ),
        (
            ("| 2026-12-14 | product-manager |\n\n## Needs", "| 2026-12-14 |  |\n\n## Needs"),
            "Owner is empty",
        ),
        (
            (
                "| 1.0 | 2026-12-14 | product-manager | Approved for G1 |",
                "| 1.1 | 2026-12-14 | pm | x |",
            ),
            "no revision row for version 1.0",
        ),
        (
            ("| 0.1 | 2026-12-01 | product-manager | First draft |", "| 0.1 | 2026-12-01 | | |"),
            "revision 0.1 needs an author and a change",
        ),
        (("| 0.1 | 2026-12-01 |", "| v0 | 2026-12-01 |"), "revision version 'v0'"),
        (("| 0.1 | 2026-12-01 |", "| 0.1 | yesterday |"), "revision 0.1 date 'yesterday'"),
        (("## Revision history", "## History"), "no '## Revision history' section"),
    ],
)
def test_problems(change, message):
    old, new = change
    text = GOOD.replace(old, new)
    assert text != GOOD
    found = v.problems("docs/x.md", text)
    assert any(message in item for item in found), found


def test_missing_or_misplaced_control_tables():
    bare = "# Title\n\nNo table.\n"
    assert v.problems("d.md", bare)[0].startswith("d.md: no document control table")
    assert v.version_of(bare) is None
    late = GOOD.replace("## Needs\n", "").replace("# Market requirements\n", "# T\n\n## Intro\n")
    assert any("must come right after the title" in p for p in v.problems("d.md", late))
    two_rows = GOOD.replace(
        "| EDGELLM-PR-MRD | 1.0 | Approved | 2026-12-14 | product-manager |",
        "| EDGELLM-PR-MRD | 1.0 | Approved | 2026-12-14 | product-manager |\n"
        "| EDGELLM-PR-MRD | 1.1 | Draft | 2026-12-15 | product-manager |",
    )
    assert any("exactly one row" in p for p in v.problems("d.md", two_rows))
    empty_history = GOOD.split("| 0.1 |")[0]
    assert any("at least one row" in p for p in v.problems("d.md", empty_history))


def test_tables_inside_code_fences_do_not_count():
    fenced = "# T\n\n```\n" + GOOD.split("\n", 2)[2] + "```\n"
    assert v.control(fenced) is None


@pytest.mark.parametrize(
    ("version", "bumped"), [(None, "1.0"), ("0.3", "1.0"), ("1.0", "2.0"), ("2.4", "3.0")]
)
def test_next_major(version, bumped):
    assert v.next_major(version) == bumped


_versions = st.tuples(st.integers(0, 40), st.integers(0, 40)).map(lambda p: f"{p[0]}.{p[1]}")


@given(_versions)
def test_any_well_formed_version_round_trips(version):
    text = GOOD.replace("| 1.0 | Approved |", f"| {version} | Approved |").replace(
        "| 1.0 | 2026-12-14 | product-manager | Approved",
        f"| {version} | 2026-12-14 | pm | Approved",
    )
    assert v.version_of(text) == version
    assert v.problems("d.md", text) == ()
    assert v.next_major(version) == f"{int(version.split('.')[0]) + 1}.0"


def test_a_control_table_without_headings_or_rows():
    only_control = GOOD.split("## Needs")[0]
    assert any("Revision history" in p for p in v.problems("d.md", only_control))
    header_only = (
        "# T\n\n| Document | Version | Status | Date | Owner |\n| --- | --- | --- | --- | --- |\n"
    )
    found = v.problems("d.md", header_only)
    assert any("exactly one row" in p for p in found)
    assert v.control(header_only) is None


@pytest.mark.parametrize(
    ("text", "parsed"),
    [
        ("1.0", (1, 0)),
        (" 2.13 ", (2, 13)),
        ("0.0", (0, 0)),
        ("01.2", None),
        ("1", None),
        ("v1.0", None),
    ],
)
def test_parse_version(text, parsed):
    assert v.parse_version(text) == parsed


@given(st.integers(0, 10_000), st.integers(0, 10_000))
def test_parse_version_round_trips(major, minor):
    assert v.parse_version(f"{major}.{minor}") == (major, minor)
