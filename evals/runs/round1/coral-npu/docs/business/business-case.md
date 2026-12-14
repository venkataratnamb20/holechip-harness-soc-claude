# Business case: Wren open NPU

**Project:** coral-npu
**Revision:** r2
**Date:** 2026-12-14 (analysis as of the brief's concept year, 2025)
**Status:** Draft
**Owner:** product-manager
**Decision requested at:** G1 Concept approval

## Problem

Wearables shipped 538 million units in 2024 [S1], but always-on ML on them is limited by energy, by proprietary NPUs that each need their own compiler, and by user trust in on-device processing (IDEA-01) [S1].

## Solution

A royalty-free, open RISC-V NPU IP block that partners integrate into wearable, hearable and IoT SoCs: a C-programmable RISC-V core with vector and matrix datapaths, a compiler path from the main frameworks through open MLIR infrastructure, and security and memory safety built in. It targets the use cases WL-01 to WL-13 and starts with an open-PDK pilot test die that runs WL-14 bit-exact [S2]. A developer kit (IDEA-06) carries adoption.

## Why now

- The RISC-V vector extension is ratified, so a standard ISA can carry ML kernels [S6].
- Open MLIR-based compilers import mainstream frameworks and run on bare metal [S7].
- Small transformer models aimed at on-device use exist now, for example a 270-million-parameter model with INT4 checkpoints [S2].

## Market

IP segment, value-equivalent (royalty a partner avoids), model year 2025: TAM USD 13.45 M, SAM USD 6.72 M, SOM USD 0.34 M to USD 1.35 M a year by year 3, about 6.7 million partner devices a year in the base case; confidence Low [S3]. Kit segment: SOM USD 54 K a year [S3].

## Competition summary

S2 result, from `docs/competition/competitive-brief.md` and the weighted totals in `docs/competition/scorecard.md` [S8]: OURS ranks first on adjusted totals (5.84 against 3.74 for COMP-ceva-neupro-nano-npn64 and 3.43 for COMP-arm-ethos-u85) [S8], but on targets with Low confidence. The products that bound the opportunity are COMP-arm-ethos-u85 (licensed IP with transformer support and a standard bus) and COMP-syntiant-ndp120 (audited always-on energy of 35.29 uJ per keyword inference) [S8]. No competitor read is open or royalty-free, which satisfies the first release condition below.

## Costs

| Item | Value | Source |
| --- | --- | --- |
| Pilot NRE, open PDK | USD 0.32 M to USD 0.97 M [S4] | NRE model, pilot scenarios |
| Sponsor IP release | USD 9.86 M to USD 15.62 M, base USD 12.74 M [S4] | NRE model, sensitivity table; estimates |
| Partner production SoC (partner-borne) | about USD 24.49 M per partner [S4] | NRE model; order-of-magnitude estimate |
| Unit economics | none: royalty-free, no per-unit margin [S4] | NRE model, Break-even |

## Revenue scenarios

Arithmetic: kit revenue a year = kit SOM [S3]; years to recover the sponsor NRE from kits = (base release NRE USD 12.74 M plus full pilot USD 0.97 M) ÷ kit revenue [S4]. The IP itself earns nothing by design, so direct payback is not a meaningful test; the scenarios show it to make that explicit, and add the adoption measure that the sponsor actually buys [A1].

| Scenario | Partner devices a year by year 3 | Value-equivalent SOM a year | Kit revenue a year | Years to recover sponsor NRE from kits |
| --- | --- | --- | --- | --- |
| Low | 4.0 million [S3][A1] | USD 0.34 M [S3] | USD 54 K [S3] | about 250 [S3][S4][A1] |
| Base | 6.7 million [S3] | USD 0.67 M [S3] | USD 54 K [S3] | about 250 [S3][S4][A1] |
| High | 9.4 million [S3][A1] | USD 1.35 M [S3] | USD 54 K [S3] | about 250 [S3][S4][A1] |

The low and high device counts scale the base by the attach-rate sensitivity of market sizing (15% and 35% against 25%) [S3][A1]. The scenarios ignore cost of capital, the ramp before year 3 and any strategic value to the sponsor's own products [A1].

## Risks

Top risks, kept in `docs/program/risk-register.md`:

- RISK-009: partners choose licensed NPUs with mature tools, so design wins stay below the base case.
- RISK-011: uneven framework importers force hand work, breaking the no-hand-tuning promise.
- RISK-010: small language models do not fit the wearable energy budget.
- RISK-008: pilot energy on the IHP node does not predict partner-node energy.
- RISK-007: concept-year shuttle prices and dates are unverified.

## Recommendation

**Go with conditions** for the pilot and the IP release; the production track is the partners' decision.

- Pilot (open PDK): Go, at most USD 0.97 M [S4], once G1 confirms the differentiators in S2.
- IP release: Go with conditions, each checked at the named gate: (1) S2 shows no incumbent that is open, royalty-free and on a standard ISA with one compiler path (G1); (2) at least one silicon partner states intent to integrate before G2 [A2]; (3) the S4 energy model meets the WL-01 and WL-04 targets at a partner-class node (G3).
- Direct payback: No. The sponsor funds the release for adoption and ecosystem value, which this case measures in partner devices, not in recovered NRE [A1].

## Sources

- [S1] Project file `docs/business/ideation.md`, revision r1, citing IDC's 538 million wearables shipped in 2024.
- [S2] Project file `docs/business/workload-catalogue.md`, revision r1: workloads WL-01 to WL-14 and the Gemma 3 270M figures.
- [S3] Project file `docs/business/market-sizing.md`, revision r1: segment ranges, units and sensitivity.
- [S4] Project file `docs/business/nre-cost-model.md`, revision r1: pilot, release and partner scenarios, sensitivity.
- [S6] HPCwire (RISC-V International release), "RISC-V International Ratifies 15 New Specifications", December 2021 (headline and listing read 2026-12-14). https://www.hpcwire.com/off-the-wire/risc-v-international-ratifies-15-new-specifications/
- [S8] Project files `docs/competition/competitive-brief.md` and `docs/competition/scorecard.md`, revision r1.
- [S7] IREE project documentation index (opensecura mirror revision), read 2026-12-14: MLIR-based compiler and runtime, bare-metal runtime, RISC-V CPU target. https://opensecura.googlesource.com/3p/openxla/iree/+/ec9d9f133a98c894258c085bfffcd724abd7234b/docs/website/docs/index.md

## Assumptions

- [A1] Method: payback on kit revenue only, ignoring cost of capital, ramp and strategic value; device counts scaled linearly with the attach-rate sensitivity; rounded to two significant digits.
- [A2] Partner-intent condition set by the product manager as the adoption test before spec freeze.
- [A3] S1 landscape judgement from the brief; S2 replaces it with `COMP-` evidence.
