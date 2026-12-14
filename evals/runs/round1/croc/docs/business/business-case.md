# Business case: Finch teaching SoC

**Project:** finch
**Revision:** r2
**Date:** 2026-12-14
**Status:** Draft
**Owner:** product-manager
**Decision requested at:** G1 Concept approval

## Problem

Chip-design teaching stops at RTL simulation or FPGA because commercial EDA licences, NDA-bound PDKs and tapeout cost keep students from silicon [S1]. Students, teaching assistants, researchers and hobbyists need a whole SoC they can read and take to silicon with open tools (IDEA-01, IDEA-02) [S1].

## Solution

Finch: a minimal, readable RISC-V microcontroller SoC built from existing open IP (small core, simple standard bus, UART, GPIO, timer, debug port), with a reserved student extension area, a containerised open flow and course material, taped out on the IHP SG13G2 open PDK on a small-die seat (ADR-0001) [S1][S2]. It is judged on the use cases WL-01 to WL-08 [S3].

## Why now

- The IHP SG13G2 PDK is open and supported by OpenROAD and LibreLane [S5].
- IHP pre-pays seats for open-source designs under 2 mm² [S4]; Europractice lists 2024 SG13G2 mini@sic runs at EUR 5,110 per mm² for EU education [S2].

## Market

Value-equivalent, not revenue: European course adoption SOM USD 90 K to 270 K a year; outside Europe USD 45 K a year; confidence Low (only the 600-institution count is sourced) [S6].

## Competition summary

S2 result (`docs/competition/competitive-brief.md`, `docs/competition/scorecard.md`) [S7]: OURS ranks first on raw (8.71) and adjusted (6.10) totals, ahead of COMP-efabless-caravel (5.40 adjusted) and COMP-epfl-x-heep (5.14); the lead rests on targets. OURS leads on readability and on a whole chip on an open PDK; it trails on student area (COMP-efabless-caravel), core speed (COMP-epfl-x-heep), peripherals (COMP-eth-pulpissimo) and per-student cost (COMP-tiny-tapeout-ihp). Under a researcher weighting COMP-epfl-x-heep leads [S7].

## Costs

| Item | Value | Source |
| --- | --- | --- |
| First chip, pre-paid IHP seat | USD 21.90 K to 49.12 K, base USD 30.97 K [S2] | NRE model |
| First chip, paid mini@sic seat | USD 35.15 K to 62.36 K, base USD 44.22 K [S2] | NRE model |
| Yearly course round of 4 chips | USD 83.49 K [S2] | NRE model |

## Revenue scenarios

No sales revenue [S1]. Years of European adoption value needed to match the first chip on a paid seat (USD 44.22 K [S2]) [A1]:

| Scenario | European SOM value a year | Years to match the first-chip NRE |
| --- | --- | --- |
| Low | USD 90 K [S6] | 0.49 [S2][S6][A1] |
| Base | USD 180 K [S6] | 0.25 [S2][S6][A1] |
| High | USD 270 K [S6] | 0.16 [S2][S6][A1] |

The value accrues to adopting courses, not to the project; the comparison only shows the first chip is cheap relative to the teaching value it unlocks [A1].

## Risks

Top risks, kept in `docs/program/risk-register.md`:

- RISK-007: IHP seat not granted in the planned window.
- RISK-008: PDK preview status changes cells or macros.
- RISK-009: pad or area shortage on the small die.
- RISK-010: flow too slow on a laptop.
- RISK-003: unsourced numbers drive requirements.

## Recommendation

**Go with conditions** for the first chip; course rounds follow a working chip.

- First chip: Go, provided (1) G1 confirms at least three differentiators with `COMP-` evidence, and (2) by G2 the pad and area budget closes inside the 2 mm² seat [S4] with margin.
- Course rounds: Go after WL-08 passes on the first silicon.

## Sources

- [S1] Project Finch concept brief, concept date 2024 (project input `brief.md`).
- [S2] Project file `docs/business/nre-cost-model.md`, revision r1 (Europractice 2024 SG13G2 mini@sic price inside).
- [S3] Project file `docs/business/workload-catalogue.md`, revision r1.
- [S4] Hackster.io, IHP pre-paid open-source MPW seats (about 2024), https://www.hackster.io/news/ihp-offers-open-source-chip-designs-a-shot-at-a-free-130nm-bicmos-production-run-b88d98620be9 (accessed 2026-12-14).
- [S5] IHP-Open-PDK README, https://github.com/IHP-GmbH/IHP-Open-PDK (accessed 2026-12-14).
- [S6] Project file `docs/business/market-sizing.md`, revision r1.
- [S7] Project files `docs/competition/competitive-brief.md` and `docs/competition/scorecard.md`, revision r1.

## Assumptions

- [A1] Method: one-time cost divided by yearly value-equivalent; ignores ramp and who captures the value; two significant digits.
