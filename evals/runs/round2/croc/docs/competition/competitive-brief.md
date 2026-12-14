# Competitive brief: Finch open teaching SoC

Project: finch · Segment: open RISC-V teaching and research SoC platforms · Revision: r1 · Date: 2026-12-14 (as-of mode: 2024-06-30) · Owner: competitive-analyst

## Landscape

- Three open platforms compared [S1]: a configurable research microcontroller (COMP-epfl-x-heep), the PULP microcontroller platform (COMP-pulp-platform-pulpissimo) and the SKY130 shuttle harness with its management SoC (COMP-efabless-caravel).
- On adjusted totals COMP-efabless-caravel leads (5.44) and OURS is second (5.18); on raw totals OURS leads (7.40) [S2]. Under the research-host weights OURS drops to last (4.30) [S2]: OURS wins as a teaching platform, not as a research platform.
- No competitor publishes RTL size, flow runtime or student effort [S3].

## Positioning

Generated with `scorecard.py quadrant --x "Open flow" --y "Readability"` (score ÷ 10) [S2]:

```mermaid
quadrantChart
    title Teaching SoC positioning
    x-axis Low Open flow end to end --> High Open flow end to end
    y-axis Low Readability --> High Readability
    quadrant-1 Strong on both
    quadrant-2 Readability only
    quadrant-3 Weak on both
    quadrant-4 Open flow end to end only
    COMP-epfl-x-heep: [0.40, 0.30]
    COMP-pulp-platform-pulpissimo: [0.30, 0.30]
    COMP-efabless-caravel: [0.90, 0.40]
    OURS: [1.00, 0.90]
```

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| Turn-key open shuttle | COMP-efabless-caravel | open SKY130 flow, packaged parts [S1] | Courses can tape out without a custom SoC |
| Feature-rich platform | COMP-epfl-x-heep | full peripheral set and accelerator interface [S1] | Researchers prefer it as a host (research-host weights) |
| Mature silicon | COMP-pulp-platform-pulpissimo | silicon in 22 nm [S1] | Proven designs win trust |

## KPI gaps vs OURS

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Readability (whole design readable in a course) | 0.25 | 9 | COMP-efabless-caravel | 4 | +5 | Lead |
| Open flow end to end | 0.20 | 10 | COMP-efabless-caravel | 9 | +1 | Lead |
| Cost and route to silicon | 0.15 | 9 | COMP-efabless-caravel | 6 | +3 | Lead |
| Teaching peripherals and debug | 0.10 | 5 | COMP-epfl-x-heep | 9 | -4 | Gap |
| Extension support | 0.10 | 7 | COMP-epfl-x-heep | 9 | -2 | Gap |
| Performance (CoreMark/MHz, clock) | 0.10 | 4 | COMP-epfl-x-heep | 8 | -4 | Gap |
| Silicon maturity | 0.10 | 2 | COMP-pulp-platform-pulpissimo | 9 | -7 | Gap |

## Recommended positioning

Position OURS as the teaching SoC: small enough to read, fully open from RTL to GDS, and cheap to tape out every course round. Do not chase research-platform features; keep a clean extension port instead and close the maturity gap with the first working chip.

## Differentiators for the MRD

- Readability: OURS leads every competitor by at least 5 points (target-based, WL-01) [S2].
- Open flow: OURS leads COMP-efabless-caravel by 1 point and the two research platforms by 6 to 7 points (target-based, WL-03) [S2].
- Cost to silicon: OURS leads COMP-efabless-caravel by 3 points through the free open-source tape-in (ADR-0001) [S2].

## Sources

- [S1] `docs/competition/competitors.md`, revision r1
- [S2] `docs/competition/scorecard.md`, revision r1
- [S3] `docs/competition/benchmarks.md`, revision r1

## Assumptions

- [A1] OURS carries Low evidence confidence until the first chip works.
