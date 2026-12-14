# Business case: Finch open teaching SoC

**Project:** finch
**Revision:** r2
**Date:** 2026-12-14 (as-of mode: 2024-06-30)
**Status:** Draft
**Owner:** product-manager
**Decision requested at:** G1 Concept approval

## Problem

Chip-design courses stop at simulation or FPGA because of licences, NDA PDKs and tape-out cost; open research SoCs are built for configurability, not for reading (IDEA-01) [S1].

## Solution

A minimal, readable RISC-V microcontroller SoC built only with open IP, open tools and an open 130 nm PDK, taped out each course round, with a user area for student and research blocks (IDEA-01, IDEA-02). Use cases WL-01 to WL-08; the first chip runs WL-09 [S2].

## Why now

- An open 130 nm PDK with an open-tool flow is available [S1].
- IHP held a free, non-commercial open-source tape-in on 2024-05-10 [S4].
- Open RISC-V cores with published area and CoreMark figures exist for reuse [S2].

## Market

Adoption mode: about 8.5 adopting teams by year 3 (3 to 12 courses plus about 2.5 research groups), avoiding about USD 80 K a year; confidence Low [S3].

## Competition summary

S1 draft: the open platforms found are configurable research SoCs that support commercial tools [S1].

## S2 competitive update

- Brief: `docs/competition/competitive-brief.md` [S5].
- Weighted totals (adjusted): COMP-efabless-caravel 5.44, OURS 5.18, COMP-epfl-x-heep 4.59, COMP-pulp-platform-pulpissimo 4.33; raw: OURS 7.40 [S5].
- Positioning: the teaching SoC (readability, open flow, cost to silicon); under research-host weights OURS ranks last (4.30) [S5].
- Effect on the recommendation: none for the first chip; IDEA-02 (research host) is weaker than S1 assumed, so the research-host adoption in market sizing is the less certain segment.

## Costs

| Item | Value | Source |
| --- | --- | --- |
| First student chip | USD 28.6 K (22.6 K to 52.6 K) [S4] | NRE model, pilot and sensitivity |
| Three course rounds on paid seats | USD 77.6 K [S4] | NRE model, upper bound |

## Value scenarios

Business model `academic`: value is adoption and cost avoided, not revenue [A1].

| Scenario | Course adopters by year 3 | Cost avoided a year | Pilot cost per adopting team |
| --- | --- | --- | --- |
| Low | 3 [S3] | USD 12 K [S3] | USD 5.2 K [S3][S4][A1] |
| Base | 6 [S3] | USD 30 K [S3] | USD 3.6 K [S4] |
| High | 12 [S3] | USD 60 K [S3] | USD 2.0 K [S3][S4][A1] |

Strategic value not in the table: students who have taken a chip to silicon, and a reusable host for research tape-outs.

## Risks

- RISK-007: free-MPW date or area not granted.
- RISK-008: bare-die packaging delays bring-up.
- RISK-009: SoC too small for extensions.
- RISK-006: open tools change and break the flow.

## Recommendation

**Go** for the first student chip; **Go with conditions** for the course rounds, on two conditions: first, the chip boots (WL-09) before the first paid round; second, the flow reproduces on a laptop within the WL-03 target, checked at the first course round.

## Sources

- [S1] Project file `docs/business/ideation.md`, revision r1.
- [S2] Project file `docs/business/workload-catalogue.md`, revision r1.
- [S3] Project file `docs/business/market-sizing.md`, revision r1.
- [S4] Project file `docs/business/nre-cost-model.md`, revision r1.
- [S5] Project files `docs/competition/scorecard.md` and `docs/competition/competitive-brief.md`, revision r1.

## Assumptions

- [A1] Method: pilot NRE ÷ adopting teams (low 3 plus 2.5 research, high 12 plus 2.5), two significant digits.
