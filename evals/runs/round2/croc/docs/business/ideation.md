# Product ideation: Finch open teaching SoC

**Project:** finch
**Revision:** r1
**Date:** 2026-12-14 (as-of mode: evidence dated on or before 2024-06-30)
**Status:** Draft
**Owner:** product-manager

## Problem framing

- **Who has the pain.** Students and teaching assistants in digital-design and VLSI courses, and researchers who need a small host for experimental accelerators (brief). The "buyer" is the course lead who adopts a platform.
- **What they do today.** Stop at RTL simulation or FPGA; or use research platforms built for configurability and commercial tools, such as an open RISC-V microcontroller that supports Questa, Design Compiler and Genus [S1] or a microcontroller platform whose README lists commercial simulators [S2].
- **Why that falls short.** Commercial licences, NDA PDKs and tape-out cost keep students from silicon (brief); configurable platforms are larger than a student can read in a course (brief).
- **Why silicon.** The learning goal is a working chip: synthesis, place-and-route, layout and bring-up on a real die, which an FPGA does not teach.
- **Why now.** An open 130 nm PDK with an open-tool flow exists [S3], and IHP ran a non-commercial open-source tape-in on 10 May 2024 with 10 mm² of SG13G2 area [S4]; an open SKY130 shuttle with packaged parts has been sold since 2021 [S5].

## Jobs to be done

- (Student) When I take the VLSI course, I want to take a small SoC through the whole open flow to a chip I can test, so I can learn every step and not only simulation.
- (Teaching assistant) When I prepare a course round, I want a design and flow I can read end to end and rerun on a laptop, so I can help students without vendor support.
- (Course lead) When I plan the course budget, I want shuttle seats instead of licences and NDAs, so I can run the course every year.
- (Researcher) When I build a small accelerator, I want a simple, proven host SoC to attach it to, so I can tape it out without designing a microcontroller.

## Constraints

- Profile `embedded`: microcontroller-class SoC. Pilot `open-shuttle` on an open 130 nm-class PDK [S3]; business model `academic` (brief).
- Readability over configurability; reuse open IP (small RISC-V core, simple bus, UART, GPIO, timer, debug); a student area (brief).
- First chip by two students in a few weeks; small-die offer and low-cost package; flow in a container on a laptop (brief).

## Scoring

Score = Value × Feasibility × Differentiation, each 1–5 on the product-ideation rubric with the non-revenue Value anchors (adoption and teaching value) [A1]. `Pursue` the best one or two ideas with no criterion below 3; `Park` ideas with one fixable weakness; `Drop` the rest [A1].

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | Minimal, readable RISC-V microcontroller SoC taped out each course round on an open 130 nm shuttle | Courses stop before silicon | Students, teaching assistants, course leads | 5 | 4 | 4 | 80 | Pursue |
| IDEA-02 | The same SoC as a host for small research accelerators, with a reserved user area | Researchers rebuild a host for every accelerator tape-out | Researchers | 4 | 4 | 3 | 48 | Pursue |
| IDEA-03 | Highly configurable feature-rich microcontroller platform | One platform for many research chips | Research groups | 3 | 3 | 2 | 18 | Drop |
| IDEA-04 | FPGA-only teaching kit with the same RTL | No silicon cost | Students | 2 | 5 | 1 | 10 | Drop |
| IDEA-05 | Tile-sized micro-SoC for multi-project tile shuttles | Cheapest possible silicon | Hobbyists, students | 3 | 3 | 3 | 27 | Park |
| IDEA-06 | Course material and open-flow container without a chip | Teaching the flow | Teaching assistants | 3 | 5 | 2 | 30 | Park |

## Score rationale

- IDEA-01: Value 5 [A1] because the course's goal is silicon and Europe alone has more than 600 academic and research institutions using a chip-prototyping service [S6]; Feasibility 4 [A1] because open IP and an open 130 nm flow exist [S3]; Differentiation 4 [A1] because the open platforms found target configurability and commercial tools [S1][S2].
- IDEA-02: same design; Differentiation 3 [A1] because research platforms already host accelerators [S1].
- IDEA-05 (Park): a core plus SRAM may not fit a tile; revisit if a tile offer with SRAM macros appears.
- IDEA-06 (Park): useful, but the brief's success is a working chip.
- IDEA-03, IDEA-04 (Drop): configurability contradicts readability; FPGA-only does not reach silicon.

## Decision

Pursue IDEA-01 and IDEA-02 (one design). Next: `market-sizing` sizes courses and research teams (adoption mode); the use-case catalogue leads with readability, flow runtime and student effort; `mrd-writer` cites IDEA-01 and IDEA-02.

## Sources

- [S1] Machetti et al., "X-HEEP: An Open-Source, Configurable and Extendible RISC-V Microcontroller...", arXiv 2401.05548v1, January 2024, retrieved 2026-12-14. https://arxiv.org/html/2401.05548v1
- [S2] PULP platform, PULPissimo repository README, retrieved 2026-12-14 (stored copy; the repository predates the as-of date). https://github.com/pulp-platform/pulpissimo
- [S3] IHP, IHP-Open-PDK README: SG13G2 0.13 µm BiCMOS; open tools listed; "As of March 2023" targets SG13G2; retrieved 2026-12-14. https://github.com/IHP-GmbH/IHP-Open-PDK
- [S4] IHP-Open-DesignLib documentation: IHP Free MPW tape-in 10 May 2024, SG13G2, 10 mm²; non-commercial, open-source licence required; retrieved 2026-12-14. https://ihp-open-ip.readthedocs.io/en/latest/
- [S5] Efabless chipIgnite launch, Business Wire, 2021-05-20: USD 9,750 per project, 10 mm², SKY130, 100 packaged parts. https://www.businesswire.com/news/home/20210520005351/en
- [S6] EUROPRACTICE activity report covering 2023: more than 600 European academic and research institutions served; 813 designs submitted in 2023. https://www.europractice.stfc.ac.uk/media/pdf/home/EPactivity2023-2024.pdf

## Assumptions

- [A1] Scoring method of this file: product of three 1–5 ratings (non-revenue Value anchors) and the decision rule under Scoring.
