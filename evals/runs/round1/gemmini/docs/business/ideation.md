# Product ideation: Heron accelerator generator

**Project:** heron
**Revision:** r1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** product-manager
**Concept as-of year:** 2019 (analysis uses only products and data that existed then [S1])

## Problem framing

- **Who has the pain.** Computer-architecture researchers, graduate students and course instructors (end users and "buyers" through their grants and course budgets); secondary: start-ups and industry teams prototyping ML SoCs [S1].
- **What they do today.** Accelerators are modelled as standalone units with idealised memory, no operating system, no virtual memory and no realistic host [S1]. Open designs of the time are standalone blocks on a memory-mapped bus (NVDLA [S2]) or FPGA-only stacks (VTA [S3]).
- **Why that falls short.** The lab found that conclusions change once the accelerator shares caches and memory bandwidth, uses page tables and runs under an OS [S1]; single-kernel results do not predict end-to-end network speedups.
- **Why silicon (and a generator).** Only an RTL generator inside a full SoC generator captures cache, TLB and OS effects, and only a taped-out default configuration makes area and performance claims credible [S1].
- **Why now.** Open RISC-V SoC generators, FPGA-accelerated cloud simulation and a common model-exchange format all exist at concept time [S1]; deep-learning chipset shipments are forecast to grow from 164.9 M units in 2018 to more than 2.9 B units a year by 2025 [S4], so ML-SoC research questions matter to industry.

## Jobs to be done

- (Researcher) When I evaluate an accelerator idea, I want to change a few parameters and rerun full networks on a realistic SoC with an OS, so I can publish conclusions that hold in a real system.
- (Course instructor) When I teach accelerator design, I want a readable, working generator and simulation flow, so my students can run labs without building infrastructure.
- (Lab, as buyer of its own test chips) When a shared tapeout slot opens, I want a ready, verified default configuration, so I can prove the design in silicon within the student budget.
- (Industry prototyper) When I scope an ML SoC, I want an open, permissively licensed reference with an end-to-end software stack, so I can measure design trade-offs before committing to IP.

## Constraints

- Open source under a permissive academic licence; written in the lab's hardware construction language; attaches to the lab's RISC-V core generators through the tightly coupled coprocessor port [S1].
- Must support virtual memory and coexist with an OS; must run models from a standard model-exchange format plus a low-level C interface [S1].
- Default configuration must fit academic test-chip area budgets; budget is student labour and shared shuttle runs [S1].
- Harness profile `edge` and PDK flag `ihp-sg13g2` were set at S0, but no open PDK existed in 2019 [A1]; the lab's test chips use a commercial FinFET node through university multi-project runs (see the NRE model and ADR-0001).

## Scoring

Score = Value × Feasibility × Differentiation, each rated 1–5 with the product-ideation rubric [A2]. Pursue the best one or two ideas with no criterion below 3; Park ideas held back by one fixable weakness; Drop the rest [A2]. "Value" is judged as research and teaching value plus industry pull, since the licence rules out sales revenue [A3].

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | Open systolic-array DNN accelerator generator inside the lab's RISC-V SoC generator, with virtual memory and a full software stack | Accelerators are studied without OS, caches or page tables | Architecture researchers and grad students | 5 | 4 | 4 | 80 | Pursue |
| IDEA-02 | Taped-out default configuration of IDEA-01 on the lab's shared research test chip | Area and performance claims lack silicon evidence | The lab and its sponsors | 4 | 3 | 3 | 36 | Pursue |
| IDEA-03 | Standalone accelerator RTL on a memory-mapped bus, bare metal | Need for an open inference block | SoC prototypers | 3 | 4 | 1 | 12 | Drop |
| IDEA-04 | Course lab kit on FPGA-accelerated simulation built on IDEA-01 | Courses stop at kernels and software models | Course instructors | 3 | 4 | 3 | 36 | Park |
| IDEA-05 | Analytical or cycle-level accelerator simulator only, no RTL | Fast design-space sweeps | Researchers | 3 | 5 | 2 | 30 | Park |
| IDEA-06 | Spin-out commercial edge inference chip | Low-power inference in devices | Device OEMs | 4 | 1 | 2 | 8 | Drop |
| IDEA-07 | Vector-extension ML unit in the core instead of a separate array | Programmability of ML kernels | Core designers | 3 | 3 | 2 | 18 | Drop |

## Score rationale

- IDEA-01: Value 5 because the brief's core pain is system-level evaluation and course adoption [S1]; Feasibility 4 because the SoC generator, coprocessor port and FPGA simulation already exist in the lab [S1]; Differentiation 4 because the open designs found at concept time are standalone (NVDLA [S2]) or FPGA-only (VTA [S3]).
- IDEA-02: Same engine as IDEA-01; Feasibility 3 because a shared shuttle slot and student labour bound the area and schedule [S1]; it is a step of IDEA-01, not an alternative, so both are pursued.
- IDEA-04 (Park): depends on IDEA-01 existing; revisit once the generator runs full networks on FPGA simulation.
- IDEA-05 (Park): fast, but it repeats the "idealised model" problem the brief rejects [S1]; revisit if RTL simulation speed blocks design-space sweeps.
- IDEA-03, IDEA-06, IDEA-07 dropped: me-too against NVDLA [S2], outside the academic budget [S1], or weaker throughput per area than a dedicated array [A4].

## Decision

Pursue IDEA-01 (generator) and IDEA-02 (taped-out default configuration); park IDEA-04 and IDEA-05. Next: `market-sizing` sizes academic adoption and industry prototyping; `nlp-workload-catalogue` (used as a DNN workload catalogue) lists end-to-end CNN and transformer workloads; `mrd-writer` cites IDEA-01 and IDEA-02; `business-case` uses this framing.

## Sources

- [S1] Project Heron concept brief, concept date 2019 (project input `brief.md`): problem, users, constraints and success criteria.
- [S2] NVIDIA, "NVDLA Primer", http://nvdla.org/primer.html (accessed 2026-12-14): configurable standalone accelerator with CSB, interrupt and AXI-like DBB host interfaces.
- [S3] T. Moreau et al., "A Hardware-Software Blueprint for Flexible Deep Learning Specialization" (VTA), arXiv:1807.04188, submitted 2018-07-11, https://arxiv.org/abs/1807.04188 (accessed 2026-12-14): edge-class FPGA platform.
- [S4] Edge AI and Vision Alliance, "Deep Learning Chipset Shipments to Increase to 2.9 Billion Units Annually by 2025" (Tractica data), 2019-05-07, https://www.edge-ai-vision.com/2019/05/deep-learning-chipset-shipments-to-increase-to-2-9-billion-units-annually-by-2025/ (accessed 2026-12-14).

## Assumptions

- [A1] Open PDKs (SKY130, GF180MCU, IHP open PDK) were released after 2019; the harness PDK flag has no commercial-node value, so `ihp-sg13g2` is a placeholder for this academic project (see findings).
- [A2] Scoring method of the product-ideation skill: product of three 1–5 ratings, decision rule as stated.
- [A3] Open-source licence means no product revenue; value is research output, teaching use and industry adoption.
- [A4] Judgement: a vector unit shares the core's register file and issue bandwidth, so its MACs per cycle per mm² are lower than a dedicated array's.
