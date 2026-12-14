# Market requirements document: Finch open teaching SoC

**Project:** finch
**Revision:** r2
**Date:** 2026-12-14 (as-of mode: 2024-06-30)
**Status:** Draft
**Owner:** product-manager

## Product vision

A minimal, readable RISC-V microcontroller SoC that students take from RTL to working silicon with only open tools and an open 130 nm PDK [S1], and that researchers reuse as a host for small accelerators (IDEA-01, IDEA-02).

## Target segments and personas

| Segment | Ideas | Persona | Adoption criteria |
| --- | --- | --- | --- |
| Chip-design courses | IDEA-01 | Course lead, teaching assistant, student | Readability, laptop flow, cost, working chip |
| Research hosts | IDEA-02 | Researcher with an accelerator | Simple bus port, user area, proven silicon |

## Use cases

- Read the RTL and flow (WL-01, WL-02); run the flow on a laptop (WL-03); tape out in weeks (WL-04).
- Boot and run software (WL-05, WL-06, WL-07); host a student block (WL-08).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Let a student read the whole SoC RTL and every flow script within a course | Chip-design courses | Must | WL-01, WL-02, IDEA-01 |
| MR-002 | Run the full flow with open tools in a container on an ordinary laptop in reasonable time | Chip-design courses | Must | WL-03, [S1] |
| MR-003 | Use only open-source licences for RTL, scripts and software | All | Must | IDEA-01, [S2] |
| MR-004 | Tape out on a low-cost multi-project shuttle with an open 130 nm-class PDK and a small die | All | Must | WL-09, [S2] |
| MR-005 | Let two students reach tape-out in a few weeks | Chip-design courses | Must | WL-04 |
| MR-006 | Boot and run student software on the returned chip | All | Must | WL-05, WL-09 |
| MR-007 | Provide a RISC-V core, a simple standard bus, a serial port, GPIO, a timer and a debug port from existing open IP | All | Must | IDEA-01, [S3], COMP-epfl-x-heep |
| MR-008 | Keep a clear area and bus port for students' own designs | All | Must | WL-08, IDEA-02 |
| MR-009 | Run control firmware at a useful speed | All | Should | WL-06, WL-07 |
| MR-010 | Fit a low-cost standard package and a simple lab board | Chip-design courses | Should | WL-09, [S2] |
| MR-011 | Document the design so other universities reproduce the flow without help | All | Should | IDEA-01 |

## Differentiators

- Readable in full: OURS leads COMP-efabless-caravel by 5 points and COMP-epfl-x-heep and COMP-pulp-platform-pulpissimo by 6 on readability (scorecard gap table; target-based, MR-001, WL-01) [S4].
- Open from RTL to GDS: OURS leads COMP-efabless-caravel by 1 point and the two research platforms by 6 to 7 on the open flow (MR-002, MR-003, WL-03) [S4].
- Cheapest route to silicon per course round: OURS leads COMP-efabless-caravel by 3 points through the free open-source tape-in (MR-004, ADR-0001) [S4].

Agreed by product-manager on 2026-12-14 from docs/competition/competitive-brief.md.

## Constraints

- First chip on the IHP Free MPW (ADR-0001); die about 2 mm² [S2].
- Readability over configurability (brief).

## Out of scope

- High performance, operating-system support, security features, analog blocks.

## Questions for S2

- Answered: no competitor publishes RTL size; the research platforms describe themselves as configurable or complex (competitors.md).
- Answered: only COMP-efabless-caravel runs a fully open flow, inside a fixed harness (competitors.md).

## Revision history

| Revision | Date | Stage | Change |
| --- | --- | --- | --- |
| r1 | 2026-12-14 | S1 | Draft from ideation, market sizing and the use-case catalogue |
| r2 | 2026-12-14 | S2 | Differentiators confirmed from the scorecard gap table; COMP- evidence added |

## Sources

- [S1] IHP-Open-PDK README: open tools listed for SG13G2. https://github.com/IHP-GmbH/IHP-Open-PDK
- [S2] IHP-Open-DesignLib documentation: free non-commercial open-source tape-ins, small dies preferred. https://ihp-open-ip.readthedocs.io/en/latest/
- [S3] X-HEEP paper (arXiv 2401.05548v1, January 2024): configurable platform, commercial tools supported. https://arxiv.org/html/2401.05548v1

- [S4] Project files `docs/competition/scorecard.md` and `docs/competition/competitive-brief.md`, revision r1.

## Assumptions

None in this revision.
