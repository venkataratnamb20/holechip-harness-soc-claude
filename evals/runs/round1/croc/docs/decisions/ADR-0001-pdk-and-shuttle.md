# ADR-0001: PDK and shuttle for the first Finch chip

- Status: Proposed
- Date: 2026-12-14
- Deciders: product-manager, program-manager (shuttle logistics), chief-architect
- Stage: S1
- Related: IDEA-01, RISK-007, RISK-008, REQ-PROC-001, SPEC-501

## Context

The brief requires only open EDA tools and an open 130 nm-class PDK available through low-cost multi-project shuttles, a small die and a low-cost standard package [S1]. IHP SG13G2 is an open 0.13 µm BiCMOS PDK supported by OpenROAD and LibreLane [S2]; IHP pre-pays open-source seats for designs under 2 mm² [S3]; Europractice sells SG13G2 mini@sic area at EUR 5,110 per mm² for EU education in 2024 [S4].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | IHP SG13G2 on an IHP pre-paid open-source seat, Europractice mini@sic as backup | Zero or low silicon cost; own pads; matches the harness PDK | Selection and dates not guaranteed; PDK marked preview | [S2], [S3], [S4] |
| B | SKY130 in a Caravel harness | Mature open flow; management SoC provided | Different PDK; the student SoC lives inside a harness, not on its own pads | [S5] |
| C | Tiny Tapeout tiles on IHP | Cheapest per student | Tile-sized, no own pad ring; public IHP shuttle not before mid-2025 | [S6] |
| D (do nothing) | Stay at FPGA | No cost | Fails the brief's silicon goal | [S1] |

## Decision

We choose option A because it is the only option that gives a whole SoC on its own small die on the project's open PDK at the brief's budget.

## Consequences

- Positive: open PDK, open flow, IHP's own seat programme; Europractice backup on the same PDK.
- Negative and accepted trade-offs: PDK in preview status (RISK-008); seat selection uncertain (RISK-007); die limited to 2 mm² [S3].
- Follow-ups: REQ-PROC-001, REQ-AREA-001 and SPEC-501 cite this ADR.
- How to revisit: if the seat is refused twice or the PDK changes incompatibly.

## Assumptions

- None.

## Sources

- [S1] Project Finch concept brief, concept date 2024 (project input `brief.md`).
- [S2] IHP-Open-PDK README, https://github.com/IHP-GmbH/IHP-Open-PDK (accessed 2026-12-14).
- [S3] Hackster.io, IHP pre-paid open-source MPW seats (about 2024), https://www.hackster.io/news/ihp-offers-open-source-chip-designs-a-shot-at-a-free-130nm-bicmos-production-run-b88d98620be9 (accessed 2026-12-14).
- [S4] Europractice, "Schedules and prices 2024", https://europractice-ic.com/schedules-prices-2024/ (accessed 2026-12-14).
- [S5] Efabless Caravel README, https://foss-eda-tools.googlesource.com/third_party/shuttle/sky130/mpw-002/slot-011/+/de4a4d45d3ccc4305667eadc5fcd92a52ec65a52/caravel/README.rst (accessed 2026-12-14).
- [S6] Tiny Tapeout, "First experimental tapeout on IHP SG13G2 process", 2024-08-10, https://tinytapeout.com/news/ihp-pdk-partnership/ (accessed 2026-12-14).
