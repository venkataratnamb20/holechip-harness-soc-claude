"""Tests for the untagged-number lint (npu_harness.evidence, findings A11/E9/C3)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from evals import score_phase1
from npu_harness import evidence


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Meets ISO 26262 and IEC 61508-2 and ISO/SAE 21434.", "Meets   and   and  ."),
        ("Radio per IEEE 802.15.4, JESD 22 too.", "Radio per  ,   too."),
        ("AEC-Q100 Grade 2 part", "AEC-Q100   part"),
        ("See `docs/srs.md` (0.2, frozen) here", "See   here"),
        ("Plain 12 W stays", "Plain 12 W stays"),
        ("Grade 12 is no grade", "Grade 12 is no grade"),
    ],
)
def test_strip_non_claims(text, expected):
    assert evidence.strip_non_claims(text) == expected


@pytest.mark.parametrize(
    ("line", "count"),
    [
        ("The NPU reaches 4 TOPS at 2.5 W.", 2),
        ("The NPU reaches 4 TOPS at 2.5 W [S3].", 0),
        ("Assumed 40% utilisation [A5].", 0),
        ("1. First step with 3 parts", 1),
        ("See SPEC-501 and BM-04 on 2026-12-14 in S2 and G1.", 0),
        ("Read `npu-gate ci` at https://x.org/a1/b2 now", 0),
        ("Version 0.2 of WL-01", 1),
        ("1,000 units and 3.5e9", 2),
    ],
)
def test_untagged_numbers_in_line(line, count):
    assert evidence.untagged_numbers_in_line(line) == count


@pytest.mark.parametrize(
    ("line", "count"),
    [
        # a cross-reference names a place, it states no quantity (finding P-16)
        ("The reset rule is in section 3 of the DFT plan.", 0),
        ("See §4.2, § 6 and Section 5.1.", 0),
        ("Step 5 writes the Pin table; step 3.2 says how.", 0),
        ("Row 12 and line 340 of the vector file differ.", 0),
        ("Table 2 and Figure 7 show it; so does figure 7a.", 0),
        ("Sections 3 and 4, steps 2 to 5, rows 3-5 and lines 10, 12 and 14.", 0),
        # a named value in backticks is code, not a claim
        ("`lane count 0` keeps the sums; so does `lanes = 0`.", 0),
        # every quantity around a reference still counts
        ("Section 3 lists 14 production blocks.", 1),
        ("Step 5 takes 31 cycles.", 1),
        ("The table has 3 rows and 120 lines.", 2),
        ("A line rate of 4 Gb/s.", 1),
        ("In step 2 and 5 tokens/s later.", 1),
        ("Lane count 0 keeps the sums.", 1),
        ("The figure is 12 W in section 3.", 1),
        ("Rows 3 to 5 hold 4096 words.", 1),
        ("A 2-step pipeline of 3 steps.", 2),
    ],
)
def test_ordinal_references_are_not_numeric_claims(line, count):
    found = evidence.scan("docs/x.md", line + "\n")
    assert sum(f.count for f in found.findings) == count, found.findings
    assert evidence.count_numbers(line) == count


def test_references_are_stripped_only_where_they_are_references():
    strip = evidence.strip_non_claims
    assert strip("in section 3 and §4") == "in   and  "
    assert strip("Table 12 of 3 tables") == "  of 3 tables"
    assert strip("subsection3 and step5") == "subsection3 and step5"
    assert strip("a dissection 3") == "a dissection 3"
    assert strip("12 lines") == "12 lines"


DOC = """# Business case

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| P-PR-BC | 0.2 | Draft | 2026-12-14 | product-manager |

The pilot costs 12 k USD.
The pilot costs 12 k USD [S1].
PR-012 asks for 8 tokens/s.
BM-04 shows 59.7 frames/s.
Compliant with ISO 26262 at ASIL B and AEC-Q100 Grade 2.
Per `docs/product-research/requirements/srs.md` (0.2, frozen), see below.
**Version:** 0.2

```
code 99 lines
```

## Sources

- [S1] Vendor list price 2026, 12 k USD.

## Assumptions

- [A1] 40 % margin.

## Notes

Volume 300 k units in 2030.
"""


def test_scan_counts_numeric_lines_and_untraced_ones():
    found = evidence.scan("docs/x.md", DOC)
    assert found.path == "docs/x.md"
    assert found.numeric_lines == 5
    assert [(f.line, f.count) for f in found.findings] == [(7, 1), (29, 2)]
    assert found.findings[0].text == "The pilot costs 12 k USD."


def test_issues_are_warnings_with_the_rule_evidence():
    issues = evidence.issues(evidence.scan("docs/x.md", DOC))
    assert [i.render() for i in issues] == [
        "docs/x.md:7: warning: [evidence] 1 untagged number: The pilot costs 12 k USD.",
        "docs/x.md:29: warning: [evidence] 2 untagged numbers: Volume 300 k units in 2030.",
    ]


def test_issue_text_is_shortened():
    line = "Cost 1 " + "x" * 200
    issue = evidence.issues(evidence.scan("a.md", line + "\n"))[0]
    assert issue.message.endswith("...") and len(issue.message) < 160


_WORDS = st.text(st.sampled_from("abcdefg TOPS W"), max_size=12)


@given(st.lists(st.one_of(_WORDS, st.integers(0, 9999).map(str), st.just("[S2]")), max_size=8))
def test_line_heuristic_matches_the_phase1_scorer(parts):
    line = " ".join(parts)
    assert evidence.untagged_numbers_in_line(line) == score_phase1.untagged_numbers_in_line(line)


_EVIDENCE = (
    *("[S1]", "[A2]", "SPEC-501", "REQ-PERF-001", "BM-04"),
    # Phase 2 trace IDs (contract §3)
    *("REF-gemmini", "TECH-03", "CAND-02", "BLK-mac-array", "DP-02", "KPI-01", "VP-001"),
    "RUN-0123456789",
)


@given(st.integers(1, 999), st.sampled_from(_EVIDENCE))
def test_a_tag_or_trace_id_evidences_a_line(value, evidence_ref):
    text = f"Target {value} W {evidence_ref}.\n"
    found = evidence.scan("a.md", text)
    assert found.numeric_lines == 1 and found.findings == ()
