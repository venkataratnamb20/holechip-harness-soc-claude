# Business case: Otter open accelerator

**Project:** vta
**Revision:** r2
**Date:** 2026-12-14 (analysis as of the brief's concept year, 2018)
**Status:** Draft
**Owner:** product-manager
**Decision requested at:** G1 Concept approval

## Problem

Compiler and systems researchers cannot study hardware and software co-design on closed deep-learning accelerators; they need an open, programmable target that exposes tensor operations, explicit DMA and compute versus memory arbitration (IDEA-01) [S1].

## Solution

A small, generic, parameterised accelerator written in high-level synthesis, with the team's compiler back end, JIT runtime, driver and RPC workflow, running on a USD 199 FPGA SoC board [S5] and in a workstation simulator. It targets ResNet-class networks WL-01 to WL-09 [S2]. A teaching kit (IDEA-02) spreads it through courses.

## Why now

- Low-cost FPGA SoC boards with an ARM host now exist at student prices [S5].
- The team's compiler already targets CPUs and GPUs and has an RPC workflow to extend (brief).
- Convolutional networks such as ResNet-18 at 1.8 × 10^9 operations per image [S2] are small enough to accelerate on such a board.

## Market

Adoption, valued as enabled board spend for model year 2018: TAM USD 1.39 M, SAM USD 0.60 M, SOM USD 80 K a year by year 3, about 400 active users and seats; confidence Low [S3].

## Competition summary

S2 result from `docs/competition/competitive-brief.md` and `docs/competition/scorecard.md` [S6]: on adjusted totals OURS (5.53), COMP-nvidia-nvdla (5.52) and the board CPU COMP-xilinx-zynq-7020-cortex-a9 (5.50) tie [S6]; OURS leads only on compiler integration and openness, and trails COMP-nvidia-nvdla on throughput by a wide margin [S6]. The bounding alternatives are COMP-nvidia-nvdla (open, faster, no end-to-end compiler from the team's stack) and the board CPU (already compiler-integrated). The release condition is therefore a clearly measured speedup over the CPU (WL-01).

## Costs

| Item | Value | Source |
| --- | --- | --- |
| First release on the PYNQ-Z1 | USD 0.14 M to USD 0.36 M, base USD 0.23 M [S4] | NRE model, sensitivity |
| Retargeting to a second FPGA family | USD 0.12 M [S4] | NRE model |
| Unit economics | none: free open source [S4] | NRE model, Break-even |

## Revenue scenarios

There is no revenue (brief). The scenarios therefore show adoption against NRE as cost per active user by year 3: total NRE of USD 0.35 M [S4] divided by active users and seats [S3][A1].

| Scenario | Active users and seats a year by year 3 | Total NRE | NRE per active user |
| --- | --- | --- | --- |
| Low | 300 [S3][A1] | USD 0.35 M [S4] | about USD 1,200 [S3][S4][A1] |
| Base | 400 [S3] | USD 0.35 M [S4] | about USD 870 [S3][S4][A1] |
| High | 600 [S3][A1] | USD 0.35 M [S4] | about USD 580 [S3][S4][A1] |

Low and high scale the research users by the attach-rate sensitivity of market sizing (5% and 20% against 10%) [S3][A1]. Cost of capital and research value of publications are ignored [A1].

## Risks

Top risks, kept in `docs/program/risk-register.md`:

- RISK-009: researchers do not adopt it.
- RISK-007: HLS timing misses the planned clock.
- RISK-008: the tensor shape and buffers do not fit the board's DSP and block RAM.
- RISK-010: the compiler, runtime and driver slip together.
- RISK-011: the board or its tools go end of life.

## Recommendation

**Go** for the first FPGA release and **Go with conditions** for retargeting.

- First release: Go at about USD 0.23 M [S4]; it is the research vehicle the brief asks for.
- Retargeting: Go with conditions, each checked at the named gate: the first release meets WL-01 and WL-08 (S7 verification), and at least one external group asks for another board (adoption evidence before G3).

## Sources

- [S1] Project file `docs/business/ideation.md`, revision r1.
- [S2] Project file `docs/business/workload-catalogue.md`, revision r1: WL-01 to WL-09 and the ResNet operation counts.
- [S3] Project file `docs/business/market-sizing.md`, revision r1.
- [S4] Project file `docs/business/nre-cost-model.md`, revision r1.
- [S6] Project files `docs/competition/competitive-brief.md` and `docs/competition/scorecard.md`, revision r1.
- [S5] CNX Software, PYNQ-Z1 article, 2018-06-15: USD 199 from Digilent. https://cnx-software.com/2018/06/15/pynq-z1-fpga-python-board

## Assumptions

- [A1] Method: adoption scaled linearly with the attach-rate sensitivity; NRE is the sum of both scenarios; rounded to two significant digits; research value not monetised.
- [A2] S1 landscape judgement; S2 replaces it with `COMP-` evidence.
