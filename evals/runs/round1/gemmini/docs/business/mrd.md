# Market requirements document: Heron accelerator generator

**Project:** heron
**Revision:** r2
**Date:** 2026-12-14
**Status:** Draft
**Owner:** product-manager

## Product vision

An open deep-learning accelerator generator that lives inside the lab's RISC-V SoC generator, so researchers, students and industry prototypers can change a few parameters, regenerate, and get credible end-to-end performance and area results on full networks running under an OS, with a default configuration proven in student test chips (IDEA-01, IDEA-02) [S1].

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| Academic research and teaching adoption | IDEA-01, IDEA-02 | Architecture PhD student or instructor | Realistic system effects, ease of changing parameters, full-network software, simulation speed, licence |
| Industry ML-SoC prototyping | IDEA-01 | Start-up or SoC architect | Credible area and performance, integration with a RISC-V host, permissive licence |

## Use cases

- End-to-end inference of full networks under Linux (WL-01, WL-03, WL-05, WL-08).
- Hand-written kernels through a C interface (WL-07).
- Design-space exploration on FPGA-accelerated simulation (WL-09).
- Test-chip bring-up of the default configuration (WL-10).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Generate accelerator instances from a small set of parameters (array dimensions, dataflow, on-chip memory sizes) without editing hardware code | All | Must | IDEA-01, [S1] |
| MR-002 | Attach to the lab's RISC-V core generators through the tightly coupled coprocessor port | All | Must | [S1] |
| MR-003 | Run under an operating system with virtual memory, sharing caches and memory bandwidth with the host | All | Must | WL-08, [S1] |
| MR-004 | Run complete networks imported from a standard model-exchange format end to end | All | Must | WL-01, WL-05, [S1] |
| MR-005 | Offer a low-level C programming interface for hand-written kernels | All | Must | WL-07, [S1] |
| MR-006 | Ship a default configuration small enough for academic test-chip area budgets | Academic research and teaching adoption | Must | IDEA-02, [S1] |
| MR-007 | Show large end-to-end speedups over the host CPU on real networks with the default configuration | All | Must | WL-01, WL-03, WL-05, [S1] |
| MR-008 | Keep quantised network accuracy close to the full-precision model | All | Must | WL-02, WL-04, WL-06 |
| MR-009 | Run cycle-accurate FPGA-accelerated simulation in the cloud with Linux and full networks | Academic research and teaching adoption | Should | WL-09, [S1] |
| MR-010 | Report credible area and performance results for each generated configuration | All | Should | WL-09, IDEA-01 |
| MR-011 | Be released under a permissive open-source licence | All | Must | [S1] |
| MR-012 | Let researchers compare dataflow choices within one generator | Academic research and teaching adoption | Should | IDEA-01, [S1] |
| MR-013 | Provide course-ready documentation and labs | Academic research and teaching adoption | Could | IDEA-04 |
| MR-014 | Provide a bit-exact functional model for verification and bring-up | All | Should | WL-10 |
| MR-015 | Run transformer encoder models as well as CNNs | All | Should | WL-05 |
| MR-016 | Report efficiency on a public network in a form comparable with standalone open accelerators | All | Should | COMP-nvidia-nvdla-2048-mac, [S2] |

## Differentiators

- SoC integration realism: the only open accelerator generator that runs full networks under an OS with virtual memory inside a RISC-V SoC; leads COMP-arm-ethos-n77 by 6 points and COMP-nvidia-nvdla-2048-mac by 7 points on the scorecard (MR-002, MR-003) [S2].
- Evaluation infrastructure: cycle-accurate FPGA-accelerated simulation of full networks plus a taped-out default configuration; leads COMP-mit-eyeriss by 3 points (MR-009, IDEA-02) [S2].
- Open and full-stack: permissive licence with model import and a C interface; leads COMP-apache-vta by 1 point on openness at equal software score, and COMP-nvidia-nvdla-2048-mac by 4 points on software (MR-004, MR-005, MR-011) [S2].

Agreed by product-manager on 2026-12-14 from docs/competition/competitive-brief.md.

## Constraints

- Written in the lab's hardware construction language; permissive licence; academic budget [S1].
- The test chip uses the lab's commercial FinFET node, not the harness's open PDK (ADR-0001).

## Out of scope

- Training; commercial chip sales; datacenter-scale arrays.

## Questions for S2

- Answered: no open accelerator found at the concept date documents running under an OS with virtual memory in a RISC-V SoC [S2].
- Answered: the best open efficiency figure found is an NVDLA estimate of 924 inferences/s/W on ResNet-50 at INT8 [S2]; carried into S3 as MR-016, with the target set after the S4 model.

## Revision history

| Revision | Date | Stage | Change |
| --- | --- | --- | --- |
| r1 | 2026-12-14 | S1 | Draft from ideation, market sizing and the workload catalogue |
| r2 | 2026-12-14 | S2 | Differentiators confirmed with COMP- evidence; MR-016 added from the efficiency gap |

## Sources

- [S1] Project Heron concept brief, concept date 2019 (project input `brief.md`).
- [S2] Project files `docs/competition/scorecard.md` and `docs/competition/competitive-brief.md`, revision r1.

## Assumptions

None yet.
