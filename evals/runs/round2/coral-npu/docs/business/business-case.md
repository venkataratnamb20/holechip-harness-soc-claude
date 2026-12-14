# Business case: Wren open NPU IP

**Project:** wren
**Revision:** r2
**Date:** 2026-12-14
**As of:** 2025-01-01; every external source is dated on or before it, or its dated item is
**Status:** Draft
**Owner:** product-manager
**Decision requested at:** G1 Concept approval

## Problem

Always-on, battery-powered devices (earbuds, smartwatches, AR glasses, IoT sensors) need on-device ML for privacy and latency, measured by energy per inference [S1]. Wearables shipped 538 M units in 2024 [S2], yet SoC teams that add an NPU must license a closed IP block with its own toolchain, or build one in house (IDEA-01, IDEA-06) [S2]. Closed blocks fragment the software: each vendor's compiler supports a different operator set, so models need hand porting per device [S1].

## Solution

An open, royalty-free RISC-V NPU IP with three tiers (a scalar control core running plain C, a vector unit and a matrix engine) and an open MLIR-based compiler from mainstream frameworks [S1][S2]. It targets the sensing, audio, vision and small-transformer workloads WL-01 to WL-16 at an always-on budget of 1 mW (WL-15) [S4], is proved bit-exact on FPGA (WL-17) [S4], and reaches production through a partner's SoC on a modern node (IDEA-02) [S1].

## Why now

- Licensed edge NPU IP already spans 256 GOPS to 4 TOPS with transformer support (Arm Ethos-U85, announced 2024-04) [S2], so SoC buyers expect transformer support in always-on parts.
- The open MLIR compiler IREE joined LF AI & Data on 2024-05-23 and targets RISC-V and bare metal [S2], so an open compiler path exists to build on.
- Wearable growth continues at 3.9% in 2025 [S2], and hearables grew 10.3% in 2024 [S2].

## Market

Adoption mode: TAM 165 SoC designs a year, SAM 75, SOM 9 by year 3, with a displaced licence value of USD 9.00 M a year at the SOM; confidence Low [S3].

## Competition summary

Five IP competitors bound the opportunity as of the concept date [S6]: COMP-ceva-neupro-nano-npn64 leads the adjusted totals and shares the always-on, no-companion-MCU pitch; COMP-arm-ethos-u85 has the mature toolchain; COMP-cadence-neo-npu has the widest configuration range; COMP-nvidia-nvdla shows open RTL exists, but without an open framework compiler in the sources read [S6]. Wren leads only on licence terms and openness in the scorecard, and on its open compiler against the open-IP subset [S6].

## Costs

| Item | Value | Source |
| --- | --- | --- |
| FPGA pilot NRE | USD 638.16 K [S5] | NRE model, `pilot-fpga` |
| Open IP release NRE (RTL, verification, compiler, documentation) | USD 8.70 M [S5] | NRE model, `ip-release` |
| Both scenarios | USD 9.34 M [S5]; USD 7.03 M to USD 11.64 M across the people-rate range [S5] | NRE model, sensitivity |
| Recurring unit cost to adopters | None: royalty-free [S1] | Brief |

## Value scenarios

Non-commercial arithmetic: adopters a year come from the market-sizing SOM and its wearable-attach sensitivity; displaced value = adopters × USD 1 M licence value per design [S3]; cost per adopter = total NRE of USD 9.34 M [S5] ÷ one year of adopters [A2]. Payback does not apply.

| Scenario | Adopters a year | Displaced value a year | Cost per adopter (one year of SOM) |
| --- | --- | --- | --- |
| Low | 6.75 [S3] | USD 6.75 M [S3] | USD 1.38 M [S3][S5][A2] |
| Base | 9 [S3] | USD 9.00 M [S3] | USD 1.04 M [S3][S5][A2] |
| High | 11.25 [S3] | USD 11.25 M [S3] | USD 0.83 M [S3][S5][A2] |

Strategic value, beyond the displaced fees: one open ISA and compiler across devices lets model developers target many SoCs without per-vendor porting [S1]; security and memory safety designed in raise the floor for always-on devices that hear and see [S1]; and an open reference invites contributions that a closed IP vendor pays for itself [A3]. At the base case the displaced value of one year (USD 9.00 M [S3]) is about equal to the total NRE (USD 9.34 M [S5]).

## Risks

Top risks, kept in `docs/program/risk-register.md`:

- RISK-007: fewer adopters than the SOM, so the cost per adopter rises.
- RISK-009: the open compiler misses its compile-coverage target (WL-16).
- RISK-003: invented or unsourced numbers; most market and cost inputs here are assumptions.
- RISK-008: FPGA board fit and price.

## S2 refresh

- Refreshed after S2 from the competitive brief [docs/competition/competitive-brief.md](../competition/competitive-brief.md) and the scorecard `docs/competition/scorecard.md` [S6].
- Weighted totals (adjusted, embedded profile): COMP-ceva-neupro-nano-npn64 5.40, OURS 5.25, COMP-arm-ethos-u85 4.90, COMP-cadence-neo-npu 4.79, COMP-sifive-intelligence-x390 3.43, COMP-nvidia-nvdla 2.69; OURS raw 7.50 is the highest before the Low-evidence discount [S6].
- Positioning: the open, royalty-free always-on NPU with an open compiler; at parity on the energy and always-on power targets, ahead on licence terms and openness, behind on configurability and memory footprint [S6].
- What changed: the competition summary now names COMP-ceva-neupro-nano-npn64 as the closest threat (same always-on, no-companion-MCU pitch) and NVDLA as an existing open RTL, so openness alone is not unique; the recommendation is unchanged, with one added condition (read the Ceva and Syntiant energy results before G2) [S6].

## Recommendation

**Go with conditions.**

- FPGA pilot and open IP release: Go, once S2 confirms at least three differentiators against the licensed alternatives; the pilot costs USD 638.16 K [S5] and retires correctness risk for every adopter.
- Partner production silicon: proceed only when one launch partner commits to a design-in (RISK-007), checked at G2.
- Before G2: read the energy-per-inference results of COMP-ceva-neupro-nano-npn64 and COMP-syntiant-ndp120 so the energy target is set against evidence (RISK-010).

## Sources

- [S1] Project Wren concept brief, concept date 2025 (project input `brief.md`).
- [S2] Project file `docs/business/ideation.md`, revision r1 (2026-12-14), citing IDC 2024-12-16 (538 M wearables in 2024, +10.3% hearables, 3.9% growth in 2025), CNX Software on Arm Ethos-U85 (2024-04-09: 256 GOPS to 4 TOPS, transformer support), Ceva NeuPro-Nano (2024-06-24), Cadence Neo (2023-09-15) and iree.dev (LF AI & Data, 2024-05-23).
- [S3] Project file `docs/business/market-sizing.md`, revision r1 (2026-12-14): TAM 165, SAM 75, SOM 9 adopting designs a year; USD 1 M per design; wearable attach sensitivity 25% to 75%.
- [S4] Project file `docs/business/workload-catalogue.md`, revision r1 (2026-12-14): WL-01 to WL-17.
- [S6] Project files `docs/competition/competitive-brief.md` and `docs/competition/scorecard.md`, revision r1 (2026-12-14): weighted totals, gap table, threats and positioning.
- [S5] Project file `docs/business/nre-cost-model.md`, revision r1 (2026-12-14): pilot and release scenarios, sensitivity, cost per adopter.

## Assumptions

- [A1] Judgement from the ideation sources only; S2 checks for open NPU competitors.
- [A2] Cost per adopter divides the total NRE by one year of adopters, which is conservative; three years at the same rate would cut it to a third.
- [A3] Judgement: open hardware projects attract outside contributions.
