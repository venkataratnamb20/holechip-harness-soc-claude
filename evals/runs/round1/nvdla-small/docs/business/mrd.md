# Market requirements document: Lynx open inference accelerator

**Project:** lynx
**Revision:** r2
**Date:** 2026-12-14 (evidence as of the 2017 concept year)
**Status:** Draft
**Owner:** product-manager

## Product vision

A free and open inference accelerator that any SoC team can configure, synthesise and integrate, with one programming model from the smallest IoT configuration to later premium ones (IDEA-01), proven end to end on an FPGA reference platform (IDEA-05).

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| Low-cost IoT SoCs | IDEA-01 | SoC architect at a chip company or start-up | Area, DRAM bandwidth, frame rate on camera networks, integration effort, licence terms |
| Research and early adopters | IDEA-05 | University or start-up team, software developer | Open RTL, FPGA flow, driver and compiler that work out of the box |

## Use cases

- Live image classification on an IoT camera (WL-01, WL-02).
- Heavier classification for accuracy-sensitive products (WL-03, WL-04).
- Person and object detection for event-triggered cameras (WL-05, WL-06).
- Battery- and DRAM-constrained operation (WL-07, WL-08).
- Evaluation and bring-up on FPGA before tape-out (WL-09).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Run image classification networks on the smallest configuration at live-video frame rates | Low-cost IoT SoCs | Must | WL-01, WL-03, IDEA-01 |
| MR-002 | Run object detection networks fast enough for event-triggered smart cameras | Low-cost IoT SoCs | Must | WL-05, IDEA-01 |
| MR-003 | Keep 8-bit inference accuracy close to the full-precision network | All | Must | WL-02, WL-04, WL-06 |
| MR-004 | Fit in the die area of a low-cost IoT SoC | Low-cost IoT SoCs | Must | IDEA-01, [S1] |
| MR-005 | Share system DRAM with the host and keep the accelerator's DRAM traffic low | Low-cost IoT SoCs | Must | WL-08, IDEA-01 |
| MR-006 | Connect to existing SoC interconnects through simple standard buses, with the host CPU scheduling work | All | Must | IDEA-01, COMP-cadence-vision-c5 |
| MR-007 | Provide RTL, documentation, verification environment and Linux driver under a permissive licence with a patent grant | All | Must | IDEA-01, IDEA-05, COMP-synopsys-ev6x-cnn-engine |
| MR-008 | Synthesise in any ASIC process and run in simulation and on FPGA | All | Must | IDEA-05, WL-09 |
| MR-009 | Scale by configuration so integrators trade area against performance on the same software stack | All | Should | IDEA-02, IDEA-01 |
| MR-010 | Import networks trained in common frameworks without hand-written kernels | All | Should | [S1], [S2], COMP-synopsys-ev6x-cnn-engine |
| MR-011 | Stay within a battery and thermal budget for always-on cameras | Low-cost IoT SoCs | Should | WL-07 |
| MR-012 | Expose debug and performance counters so integrators can tune networks | Research and early adopters | Could | IDEA-05 |

## Differentiators

- Free and open with a patent grant: OURS leads every competitor on licence cost and openness by 7 to 8 points; COMP-cadence-vision-c5, COMP-synopsys-ev6x-cnn-engine and COMP-imagination-powervr-series2nx are licensed IP and COMP-intel-myriad-x is a closed chip (scorecard gap table; MR-007) [S1][S3].
- Sized for low-cost IoT SoCs: OURS leads COMP-cadence-vision-c5 by 2 points on area fit, because the smallest configuration is sized from the WL-01 to WL-05 targets rather than a large fixed array (MR-004) [S3]. To be confirmed by the S3 area requirement.
- Drop-in integration: OURS leads COMP-cadence-vision-c5 by 2 points on standard buses with host scheduling and an open Linux driver, proven on the FPGA reference platform (MR-006, MR-007, WL-09) [S3].

Agreed by product-manager on 2026-12-14 from docs/competition/competitive-brief.md.

## Constraints

- The pilot is an FPGA reference platform (ADR-0001); it proves the stack bit-exact on WL-09, not ASIC area or power.
- The smallest configuration targets a shared-DRAM IoT SoC; larger configurations are a later release (IDEA-02 parked).

## Out of scope

- Training; recurrent and transformer networks; a discrete chip or module; per-unit royalties.

## Questions for S2

- Answered: competitors publish MAC counts and peak rates but no area, power or frame rates under stated conditions (benchmarks.md).
- Answered: no competitor of the concept year offers open RTL or an open programming model (competitors.md).
- Answered: Cadence and Synopsys import from Caffe and TensorFlow; the others do not say (competitors.md).

## Revision history

| Revision | Date | Stage | Change |
| --- | --- | --- | --- |
| r1 | 2026-12-14 | S1 | Draft from ideation, market sizing and the workload catalogue |
| r2 | 2026-12-14 | S2 | Differentiators confirmed from the scorecard; the single-programming-model hypothesis dropped because no scored criterion supports it; COMP- evidence added to MR-006, MR-007 and MR-010 |

## Sources

- [S1] Cadence Vision C5 press release, 2017-05-01, via Edge AI and Vision Alliance: licensed DSP IP, under 1 mm², Caffe and TensorFlow mapping. https://www.edge-ai-vision.com/2017/05/cadence-unveils-industrys-first-neural-network-dsp-ip-for-automotive-surveillance-drone-and-mobile-markets/
- [S2] Synopsys EV6x press release, 2017-06-26: licensed vision processor IP with a CNN mapping tool for Caffe and TensorFlow. https://news.synopsys.com/2017-06-26-Synopsys-Embedded-Vision-Processor-IP-Quadruples-Neural-Network-Performance-for-Machine-Learning-Applications

- [S3] Project files `docs/competition/scorecard.md` and `docs/competition/competitive-brief.md`, revision r1: gap table and differentiators.

## Assumptions

None in this revision; measurable needs point at `WL-` rows that hold the targets.
