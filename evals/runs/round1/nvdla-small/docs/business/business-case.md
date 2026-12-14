# Business case: Lynx open inference accelerator

**Project:** lynx
**Revision:** r2
**Date:** 2026-12-14 (evidence as of the 2017 concept year)
**Status:** Draft
**Owner:** product-manager
**Decision requested at:** G1 Concept approval

## Problem

SoC teams that need CNN inference in consumer and IoT devices can license a closed, royalty-bearing accelerator, design one, or run networks slowly on the CPU or GPU; each accelerator has its own programming model (IDEA-01, IDEA-05) [S1]. Edge devices were expected to hold most of a deep-learning chipset market worth USD 1.6 B in 2017 [S1].

## Solution

A free, open, configurable inference accelerator, sold as nothing and given as soft IP: RTL, verification environment, compiler and Linux driver under a permissive licence with a patent grant. The first release targets the smallest configuration for low-cost IoT SoCs that share DRAM with the host, running the classification and detection workloads WL-01 to WL-08 [S2]. A pilot on an FPGA reference platform runs WL-09 bit-exact first (ADR-0001).

## Why now

- Edge inference is expected to become the larger share of the chipset market [S1].
- Licensed accelerator IP appeared in 2017 from several vendors, each with its own tools [S1]; a single open architecture can still become the default before the market settles [A1].
- Connected things in use were forecast at 8.4 B in 2017 [S6], so the device base is large.

## Market

Displaced-value view for 2017 (royalties and licence fees integrators would otherwise pay): TAM about USD 85 M, SAM about USD 50 M, year-3 SOM USD 2.9 M to USD 14.5 M a year; confidence Low [S3].

## Competition summary

S2 compared four 2017 products in `docs/competition/competitive-brief.md` [S5]. On adjusted weighted totals COMP-synopsys-ev6x-cnn-engine leads (5.06), OURS is second (4.72) and COMP-cadence-vision-c5 third (4.46); on raw totals OURS leads (6.75) [S5]. OURS leads on licence cost, area fit and integration and trails on throughput headroom, efficiency evidence and software maturity [S5]. COMP-imagination-powervr-series2nx (licensed IP) and COMP-intel-myriad-x (discrete chip) bound the opportunity from the two sides [S5].

## Costs

| Item | Value | Source |
| --- | --- | --- |
| Pilot NRE, FPGA reference platform | USD 0.84 M [S4] | NRE model, `pilot-fpga-reference` |
| First open release | USD 4.09 M to USD 7.59 M, base USD 5.59 M [S4] | NRE model, `ip-release-v1` and sensitivity |
| Optional test chip | USD 1.68 M [S4] | NRE model, `testchip-mpw-28nm`; estimates, not quotes |
| Unit economics | none: the IP is free [S4] | NRE model, break-even section |

## Revenue scenarios

The IP has no revenue. The scenarios compare committed NRE (pilot plus release, USD 6.43 M base [S4]) with the yearly value adopters stop paying vendors, a proxy for ecosystem pull. Years to match NRE = NRE ÷ displaced value a year [A2].

| Scenario | Displaced value in year 3 | Years of year-3 value to match the NRE |
| --- | --- | --- |
| Low | USD 2.9 M [S3] | 2.2 [S3][S4][A2] |
| Base | USD 7.25 M [S3] | 0.9 [S3][S4][A2] |
| High | USD 14.5 M [S3] | 0.4 [S3][S4][A2] |

The scenarios ignore the cost of capital, maintenance after release and the sponsor's indirect returns (for example processor or GPU sales pulled by the ecosystem) [A2]. Displaced value accrues to adopters, not to the sponsor; it shows the size of the pull, not a payback.

## Risks

Top risks, kept in `docs/program/risk-register.md`:

- RISK-007: no silicon evidence of area and power before third parties tape out.
- RISK-008: release team cut if adoption is slow, leaving the IP unmaintained.
- RISK-009: licensed IP with mature mapping tools wins despite royalties.
- RISK-003: unsourced numbers drive requirements (many S1 inputs are assumptions).
- RISK-005: competitor data goes stale during the program.

## Recommendation

**Go with conditions** for the pilot and the open release.

- Pilot (FPGA reference platform): Go; it costs USD 0.84 M [S4] and proves the brief's success criterion.
- Open release: Go, on two conditions checked at G2: (1) the target spec sheet keeps the smallest configuration's area and DRAM traffic within the WL-08 cap and the area requirement in the SRS; (2) at least two named integrators in the sponsor's partner programme confirm they would evaluate the release on the FPGA kit [A3].
- Test chip: No-go now; revisit when RISK-007 triggers.

## Sources

- [S1] Project file `docs/business/ideation.md`, revision r1, citing Tractica (USD 1.6 B in 2017; edge more than three quarters by 2025).
- [S2] Project file `docs/business/workload-catalogue.md`, revision r1: WL-01 to WL-09.
- [S3] Project file `docs/business/market-sizing.md`, revision r1: TAM, SAM, SOM and sensitivity.
- [S4] Project file `docs/business/nre-cost-model.md`, revision r1: scenarios, people plan, sensitivity.
- [S5] Project files `docs/competition/scorecard.md` and `docs/competition/competitive-brief.md`, revision r1: weighted totals and gaps.
- [S6] Gartner press release, 2017-02-07: 8.4 B connected things in use in 2017. https://www.gartner.com/en/newsroom/press-releases/2017-02-07-gartner-says-8-billion-connected-things-will-be-in-use-in-2017-up-31-percent-from-2016

## Assumptions

- [A1] Judgement of the product manager: the edge-inference programming model had not consolidated in 2017.
- [A2] Method: simple ratio of committed NRE to yearly displaced value, two significant digits; ignores capital cost, maintenance and indirect returns.
- [A3] Condition set by the product manager; the sponsor's partner programme is the channel.
