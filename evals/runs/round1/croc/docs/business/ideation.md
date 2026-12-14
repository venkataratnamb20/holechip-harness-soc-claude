# Product ideation: Finch teaching SoC

**Project:** finch
**Revision:** r1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** product-manager
**Concept as-of year:** 2024 [S1] (analysis uses only products, prices and programmes that existed then)

Adaptation: this is a non-ML SoC, so the NLP segment grid of the skill is replaced with teaching, research-host and hobbyist segments, as the skill's "Other SoCs" line allows.

## Problem framing

- **Who has the pain.** Bachelor and master students and teaching assistants in digital-design and VLSI courses; researchers needing a simple host for small accelerators; hobbyists and other universities wanting a reproducible open flow [S1]. The buyer is the course instructor or lab head (course budget, shuttle seats).
- **What they do today.** Teaching stops at RTL simulation or FPGA, because commercial EDA licences, NDA-bound PDKs and tapeout costs keep students from silicon [S1].
- **Why that falls short.** Students never see physical design, signoff, packaging and bring-up; existing open SoC platforms target research breadth, not readability (see competitors in S2).
- **Why silicon.** The learning goal is the silicon itself: a chip that comes back and boots software [S1].
- **Why now.** An open 130 nm-class PDK (IHP SG13G2) runs with open tools including OpenROAD and LibreLane [S2], IHP offers pre-paid open-source MPW seats for designs under 2 mm² [S3], and Europractice lists IHP SG13G2 runs at EUR 5,110 per mm² for EU education designs in 2024 [S4].

## Jobs to be done

- (Student) When I take the VLSI course, I want to read the whole SoC and run every flow step myself, so I can understand and tape out a real chip.
- (Teaching assistant) When I prepare a course round, I want a flow that runs in a container on an ordinary laptop, so students reproduce it without help.
- (Instructor, buyer) When I plan the course budget, I want a design that fits the shuttle's small-die offering, so each round produces chips at low cost.
- (Researcher) When I build a small accelerator, I want a minimal host SoC with a clear extension area, so I can test it in silicon without designing a host.

## Constraints

- Open-source licences for all RTL, scripts and software; only open EDA tools; open 130 nm-class PDK through low-cost multi-project shuttles [S1].
- Readability over configurability; reuse existing open IP (small RISC-V core, simple standard bus, UART, GPIO, timer, debug port) [S1].
- First chip by two students in a few weeks; die size and pads limited by the shuttle's small-die offering; low-cost standard package [S1]. IHP's open-source seats target designs under 2 mm² [S3].

## Scoring

Score = Value × Feasibility × Differentiation, each rated 1–5 with the product-ideation rubric [A1]. Pursue the best one or two ideas with no criterion below 3; Park ideas held back by one fixable weakness; Drop the rest [A1]. Value counts teaching and research value, since the open licence rules out sales [A2].

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | Minimal, readable RISC-V microcontroller SoC taken to silicon with a fully open flow, with a reserved student extension area | Students cannot take a whole SoC to silicon | VLSI students and instructors | 5 | 4 | 4 | 80 | Pursue |
| IDEA-02 | Course kit: containerised flow, labs and a bring-up board around IDEA-01 | Courses lack a reproducible flow | Teaching assistants and instructors | 4 | 4 | 3 | 48 | Pursue |
| IDEA-03 | Feature-rich configurable microcontroller platform with many peripherals | Research needs breadth | Research groups | 3 | 2 | 1 | 6 | Drop |
| IDEA-04 | Tile-sized student designs on a shared multi-project carrier only | Very low cost per student | Hobbyists, beginners | 3 | 5 | 2 | 30 | Park |
| IDEA-05 | Linux-capable application-class teaching SoC | Teach OS-level software | Computer-engineering students | 3 | 1 | 2 | 6 | Drop |
| IDEA-06 | Host-only SoC for accelerator researchers, no teaching material | Accelerator tests need a host | Researchers | 3 | 4 | 2 | 24 | Park |

## Score rationale

- IDEA-01: Value 5 because the brief's success criterion is a working student chip and course adoption [S1]; Feasibility 4 because open core, bus and peripheral IP exist and the open PDK supports the open flow [S2]; Differentiation 4 because existing open platforms optimise breadth, not readability (to be confirmed in S2).
- IDEA-02: the delivery vehicle of IDEA-01 for courses; Differentiation 3 [A1] because flows and labs alone are easy to copy.
- IDEA-04 (Park): cheap and easy, but students see only a tile, not an SoC; revisit if shuttle seats become unaffordable.
- IDEA-06 (Park): IDEA-01's extension area already serves researchers; revisit if research users ask for more host features.
- IDEA-03 and IDEA-05 dropped: they contradict "readability over configurability" and the few-weeks two-student build [S1].

## Decision

Pursue IDEA-01 (the SoC) and IDEA-02 (its course kit); park IDEA-04 and IDEA-06. Next: `market-sizing` sizes course and research adoption; `nlp-workload-catalogue` becomes a use-case catalogue; `mrd-writer` cites IDEA-01 and IDEA-02; `business-case` uses this framing.

## Sources

- [S1] Project Finch concept brief, concept date 2024 (project input `brief.md`).
- [S2] IHP, "IHP-Open-PDK" README, https://github.com/IHP-GmbH/IHP-Open-PDK (accessed 2026-12-14; copy dated 2026-10-28): SG13G2 0.13 µm BiCMOS, 1.2 V and 3.3 V oxides, open tools including OpenROAD and LibreLane; "preview only", not intended for production.
- [S3] Hackster.io, "IHP Offers Open Source Chip Designs a Shot at a Free 130nm BiCMOS Production Run", undated (about 2024), https://www.hackster.io/news/ihp-offers-open-source-chip-designs-a-shot-at-a-free-130nm-bicmos-production-run-b88d98620be9 (accessed 2026-12-14): pre-paid MPW seats for non-commercial open-source designs under a 2 mm² footprint.
- [S4] Europractice, "Schedules and prices 2024", https://europractice-ic.com/schedules-prices-2024/ (accessed 2026-12-14): IHP SG13G2 mini@sic EUR 6,205 standard, 5,110 discounted per mm²; minimum 0.8 mm².

## Assumptions

- [A1] Scoring method of the product-ideation skill.
- [A2] Open licences mean no product revenue; value is teaching, research and adoption.
