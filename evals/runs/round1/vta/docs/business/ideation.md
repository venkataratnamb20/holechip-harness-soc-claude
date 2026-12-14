# Product ideation: Otter open accelerator

**Project:** vta
**Revision:** r1
**Date:** 2026-12-14 (analysis as of the brief's concept year, 2018)
**Status:** Draft
**Owner:** product-manager

## Problem framing

- **Who has the pain.** ML-systems and compiler researchers, students and hardware designers who want to study hardware and software co-design. The "buyer" is a research group or course that buys low-cost boards; there is no chip buyer.
- **What they do today.** They target CPUs and GPUs from the team's open deep-learning compiler, or use closed accelerators whose ISA, memory system and compiler are hidden.
- **Why that falls short.** Closed accelerators cannot be changed, so tensor operations, explicit DMA loads and stores, and compute versus memory arbitration cannot be studied end to end (brief).
- **Why hardware.** Only a real, programmable accelerator exposes the timing, memory traffic and scheduling problems a compiler back end must solve; a simulator alone hides them.
- **Why now.** Low-cost FPGA system-on-chip boards put an ARM host and FPGA fabric on a student budget, for example a Zynq-7020 board at USD 199 [S1], and high-level synthesis makes the design editable by software researchers.

## Jobs to be done

- (researcher) When I invent a new scheduling or quantisation idea, I want to compile a real network onto real accelerator hardware and measure it, so I can publish results that hold on hardware.
- (student) When I take an accelerator or compiler course, I want an open design I can change and run on an affordable board, so I can learn co-design hands-on.
- (hardware designer) When I explore an accelerator variant, I want to change shapes, data types and buffer sizes as parameters, so I can evaluate it without rewriting the compiler.

## Constraints

- Open source under the compiler project's licence; academic and community budget; no dedicated silicon team (brief).
- First target is a low-cost, older-generation FPGA SoC board; an ASIC is out of scope for the first release (brief). The harness's open-PDK pilot track therefore does not apply in this release [A1].
- Written in high-level synthesis; shapes, data types and buffer sizes are parameters; must plug into the compiler's RPC workflow (brief).

## Scoring

Score = Value × Feasibility × Differentiation, each rated 1–5 with the anchored rubric of the product-ideation skill [A2]. Decision rule: `Pursue` the best one or two ideas with no criterion below 3; `Park` ideas held back by one fixable weakness; `Drop` the rest [A2].

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | Open, parameterised HLS deep-learning accelerator with a full compiler stack (back end, runtime, JIT, driver, RPC) on low-cost FPGA SoC boards | Closed accelerators block hardware and software co-design research | ML-systems and compiler researchers | 4 | 5 | 5 | 100 | Pursue |
| IDEA-02 | Teaching kit: the same accelerator with labs, a workstation simulator and course material for student boards | Courses lack an affordable, end-to-end accelerator to modify | Instructors and students | 3 | 5 | 3 | 45 | Pursue |
| IDEA-03 | ASIC tapeout of the accelerator | Silicon results carry more weight than FPGA results | Researchers | 3 | 1 | 3 | 9 | Drop |
| IDEA-04 | Large configuration on cloud FPGA instances | Some studies need more compute than a student board | Researchers with cloud budgets | 3 | 3 | 2 | 18 | Park |
| IDEA-05 | Closed commercial edge accelerator product | Edge vision needs low-cost inference | Device makers | 3 | 2 | 2 | 12 | Drop |
| IDEA-06 | Binarised-network dataflow accelerator generator | Very low-precision networks run fast on FPGAs | FPGA researchers | 2 | 4 | 1 | 8 | Drop |
| IDEA-07 | Recurrent-network configuration for speech recognition and translation | Speech and translation models use recurrent layers that CNN accelerators ignore | Speech and NLP researchers | 3 | 3 | 3 | 27 | Park |
| IDEA-08 | Keyword and intent engine for microcontroller-class devices | Embedded NLP on tiny devices | Embedded developers | 2 | 3 | 2 | 12 | Drop |

## Score rationale

- IDEA-01 (Pursue): Value 4 because the team's compiler community needs a target it can study, and no open, compiler-integrated accelerator exists in the landscape scan [A3]; Feasibility 5 because HLS on an existing board needs no silicon team [S1]; Differentiation 5 because the full stack from compiler to driver is open and parameterised [A3]. S2 confirms with `COMP-` evidence.
- IDEA-02 (Pursue): reuses IDEA-01 entirely and spreads it through courses; Differentiation 3 because course kits exist for other FPGA designs [A3].
- IDEA-04 (Park): revisit when a study needs more compute than the student board; cost per hour is the weakness.
- IDEA-07 (Park): recurrent layers fit a later ALU extension; the first release targets convolutional networks (brief). On-device large language models are not a segment in 2018 and get no idea [A4].
- IDEA-03, IDEA-05, IDEA-06, IDEA-08 (Drop): ASIC out of scope (brief); closed product contradicts the mission; binarised dataflow generators already exist [A3]; microcontroller NLP is outside the board class.

## Decision

Pursue IDEA-01 (the open accelerator and its compiler stack) and IDEA-02 (its teaching kit). Next: `market-sizing` sizes research and teaching adoption; `nlp-workload-catalogue` becomes a use-case catalogue of convolutional networks; `mrd-writer` cites IDEA-01 and IDEA-02; `business-case` uses this problem framing.

## Sources

- [S1] CNX Software, "Xilinx Zynq-7020 based PYNQ-Z1 Arm + FPGA Board is Meant to be Programmed with Python", 2018-06-15, read 2026-12-14: XC7Z020, dual-core Cortex-A9, 512 MB DDR3, USD 199 from Digilent. https://cnx-software.com/2018/06/15/pynq-z1-fpga-python-board

## Assumptions

- [A1] The harness's two-track rule (open-PDK pilot, then production chip) is replaced by an FPGA-first track because the brief puts an ASIC out of scope; the first FPGA board build plays the pilot role.
- [A2] Scoring method of this file: product of three 1–5 ratings; decision rule as stated under Scoring.
- [A3] Judgement from the brief and the S1 landscape scan; S2 replaces it with `COMP-` evidence.
- [A4] The skill's segment list includes on-device LLMs; that segment does not exist at the concept date, so it gets no idea.
