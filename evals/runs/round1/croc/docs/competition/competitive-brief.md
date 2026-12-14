# Competitive brief: Finch teaching SoC

Project: finch · Segment: open teaching and research microcontroller SoC platforms (as of the concept year) · Revision: r1 · Date: 2026-12-14 · Owner: competitive-analyst

## Landscape

- Four platforms compared (`competitors.md`) [S1]: PULPissimo, X-HEEP, the Caravel harness and Tiny Tapeout on IHP; CV32E20 is the reference core.
- On adjusted totals OURS ranks first (6.10) ahead of COMP-efabless-caravel (5.40) and COMP-epfl-x-heep (5.14) [S2]. The lead rests on targets (Low confidence) [A1].
- Sensitivity: under the researcher profile COMP-epfl-x-heep leads (6.12 against OURS 5.86) [S2], because its accelerator interface and faster cores weigh more there; Finch is a teaching platform first.

## Positioning

Generated with `scorecard.py quadrant` (score ÷ 10) [S2]:

```mermaid
quadrantChart
    title Teaching SoC positioning
    x-axis Low Laptop-scale flow and reproducibility --> High Laptop-scale flow and reproducibility
    y-axis Low Readability of the whole SoC --> High Readability of the whole SoC
    quadrant-1 Strong on both
    quadrant-2 Readability of the whole SoC only
    quadrant-3 Weak on both
    quadrant-4 Laptop-scale flow and reproducibility only
    COMP-eth-pulpissimo: [0.20, 0.30]
    COMP-epfl-x-heep: [0.40, 0.50]
    COMP-efabless-caravel: [0.60, 0.40]
    COMP-tiny-tapeout-ihp: [0.90, 0.60]
    OURS: [0.90, 0.90]
```

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| Larger student area and harness services | COMP-efabless-caravel | 2.92 mm by 3.52 mm user area, 38 user IOs [S1] | Students get more area for their own block |
| Accelerator interface and faster cores | COMP-epfl-x-heep | XAIF; up to 470 MHz on 65 nm [S1] | Researchers may prefer it as a host |
| Cheapest silicon per student | COMP-tiny-tapeout-ihp | Tiles on a shared IHP die [S1] | Courses with tiny budgets may choose tiles |

## KPI gaps vs OURS

Score gaps from `scorecard.py gaps` (OURS minus the best competitor; Lead or Gap at ±1 point) [S2]:

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Readability of the whole SoC | 0.25 | 9 | COMP-tiny-tapeout-ihp | 6 | +3 | Lead |
| Whole chip on an open PDK with an open flow | 0.20 | 10 | COMP-efabless-caravel | 9 | +1 | Lead |
| Laptop-scale flow and reproducibility | 0.15 | 9 | COMP-tiny-tapeout-ihp | 9 | 0 | Parity |
| Student extension area or accelerator interface | 0.15 | 8 | COMP-efabless-caravel | 10 | -2 | Gap |
| Core performance per MHz | 0.10 | 8.1 | COMP-epfl-x-heep | 10 | -1.9 | Gap |
| Peripheral and debug completeness | 0.10 | 7 | COMP-eth-pulpissimo | 10 | -3 | Gap |
| Silicon cost per student chip | 0.05 | 8 | COMP-tiny-tapeout-ihp | 10 | -2 | Gap |

KPI values behind the scores:

| KPI | OURS target | Best competitor | Best value | Basis |
| --- | --- | --- | --- | --- |
| CoreMark/MHz | at least 2.0 (WL-02) | COMP-openhw-cv32e20 small (used by X-HEEP) | 2.47 [S3] | BM-01, BM-06 |
| Area for student designs | reserved area on a 2 mm2 die (MR-006) | COMP-efabless-caravel | 10.28 mm2 user area [S3] | BM-05 |

## Recommended positioning

Position Finch as the readable whole-SoC teaching chip on the IHP open PDK: smaller and easier to read than PULPissimo and X-HEEP, a whole SoC with its own pads unlike tiles or a harness, and a flow that runs on a laptop. Accept smaller student area and fewer peripherals as the price of readability.

## Differentiators for the MRD

- Readability: OURS leads COMP-tiny-tapeout-ihp by 3 points and COMP-epfl-x-heep by 4 points on whole-SoC readability (scorecard; MR-002, WL-05) [S2].
- Whole chip on an open PDK: OURS leads COMP-efabless-caravel by 1 point and COMP-epfl-x-heep by 6 points; it is the only option with its own pads on the IHP open PDK (scorecard; MR-003, MR-007; competitors.md process rows) [S2].
- Laptop-scale flow for a whole SoC: OURS matches COMP-tiny-tapeout-ihp's laptop-scale flow while delivering a full SoC, and leads COMP-efabless-caravel by 3 points (scorecard; MR-004, WL-04) [S2].

## Sources

- [S1] `docs/competition/competitors.md` (Competitor table)
- [S2] `docs/competition/scorecard.md` (Scorecard table, Weighted totals, gap table)
- [S3] `docs/competition/benchmarks.md` (Benchmark table)

## Assumptions

- [A1] OURS carries Low evidence confidence (multiplier 0.70) until silicon backs the targets.
