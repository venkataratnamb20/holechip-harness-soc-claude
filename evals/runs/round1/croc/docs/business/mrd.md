# Market requirements document: Finch teaching SoC

**Project:** finch
**Revision:** r2
**Date:** 2026-12-14
**Status:** Draft
**Owner:** product-manager

## Product vision

A minimal RISC-V microcontroller SoC that a student can read end to end and take to silicon with a fully open flow, with a clear area for student designs, adopted by courses that produce several student tapeouts a year (IDEA-01, IDEA-02) [S1].

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| European academic VLSI courses | IDEA-01, IDEA-02 | VLSI course instructor or teaching assistant | Readability, reproducible flow on a laptop, shuttle cost, working silicon |
| Academic and hobbyist users outside Europe | IDEA-01, IDEA-02 | Researcher or hobby group lead | Simple host for an accelerator, open licences, documented flow |

## Use cases

- Boot and run software on the first chip (WL-01, WL-08).
- Benchmark the core (WL-02) and handle interrupts (WL-03).
- Run the full flow on a laptop (WL-04); read the RTL (WL-05).
- Add a student block (WL-06); debug at the bench (WL-07).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Boot and run student software on the first chip | All | Must | WL-01, WL-08, [S1] |
| MR-002 | Let a student read the whole SoC RTL and every flow script | All | Must | WL-05, [S1] |
| MR-003 | Use only open EDA tools and an open 130 nm-class PDK with low-cost shuttles | All | Must | IDEA-01, [S1] |
| MR-004 | Run the full flow in a container on an ordinary laptop in reasonable time | All | Must | WL-04, [S1] |
| MR-005 | Reuse a small RISC-V core, a simple standard on-chip bus, a serial port, GPIO, a timer and a debug port | All | Must | [S1] |
| MR-006 | Keep a clear area where students add their own designs | All | Must | WL-06, [S1] |
| MR-007 | Fit the shuttle's small-die offering and pad limit in a low-cost standard package | All | Must | [S1], [S2] |
| MR-008 | Be buildable by two students in a few weeks | European academic VLSI courses | Must | IDEA-01, [S1] |
| MR-009 | Debug the chip from a host computer at the bench | All | Should | WL-07 |
| MR-010 | Run standard C benchmarks at a known speed | All | Should | WL-02 |
| MR-011 | Serve as a simple host for small experimental accelerators | Academic and hobbyist users outside Europe | Should | IDEA-06, [S1] |
| MR-012 | Release all RTL, scripts and software under open-source licences | All | Must | [S1] |
| MR-013 | Provide course material that lets students reproduce the flow without help | European academic VLSI courses | Could | IDEA-02, [S1] |
| MR-014 | Offer a documented bus port in the student area so an accelerator can be attached without changing the SoC core | Academic and hobbyist users outside Europe | Should | COMP-epfl-x-heep, [S3] |

## Differentiators

- Readability: the whole SoC is readable in about a week; leads COMP-tiny-tapeout-ihp by 3 points and COMP-epfl-x-heep by 4 points on the scorecard (MR-002, WL-05) [S3].
- Whole chip on an open PDK: the only option with its own pads on the IHP open PDK; leads COMP-efabless-caravel by 1 point and COMP-epfl-x-heep by 6 points (MR-003, MR-007) [S3].
- Laptop-scale flow for a whole SoC: matches COMP-tiny-tapeout-ihp's laptop-scale flow while delivering a full SoC, and leads COMP-efabless-caravel by 3 points (MR-004, WL-04) [S3].

Agreed by product-manager on 2026-12-14 from docs/competition/competitive-brief.md.

## Constraints

- Open licences, open tools, open PDK; two students, a few weeks; small die and limited pads; low-cost package [S1].
- First chip on an IHP pre-paid seat, Europractice mini@sic as backup (ADR-0001).

## Out of scope

- Caches, an MMU or an OS; security certification; analog blocks beyond pads; production qualification.

## Questions for S2

- Answered: no compared platform is easier to read as a whole SoC; PULPissimo and X-HEEP trade readability for breadth [S3].
- Answered: Caravel gives a harness user area and Tiny Tapeout gives tiles; only Finch targets its own pads on the IHP open PDK [S3]. MR-014 added from X-HEEP's accelerator interface.

## Revision history

| Revision | Date | Stage | Change |
| --- | --- | --- | --- |
| r1 | 2026-12-14 | S1 | Draft from ideation, market sizing and the use-case catalogue |
| r2 | 2026-12-14 | S2 | Differentiators confirmed with COMP- evidence; MR-014 added |

## Sources

- [S1] Project Finch concept brief, concept date 2024 (project input `brief.md`).
- [S2] Hackster.io, IHP pre-paid open-source MPW seats for designs under 2 mm² (about 2024), https://www.hackster.io/news/ihp-offers-open-source-chip-designs-a-shot-at-a-free-130nm-bicmos-production-run-b88d98620be9 (accessed 2026-12-14).
- [S3] Project files `docs/competition/scorecard.md` and `docs/competition/competitive-brief.md`, revision r1.

## Assumptions

None yet.
