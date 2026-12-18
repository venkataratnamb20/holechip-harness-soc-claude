# ADR-0001: Pilot on Tiny Tapeout TTGF27a (GF180MCU), backup TTGF27b

- Status: Accepted
- Date: 2026-12-14
- Deciders: product-manager, program-manager; accepted by the example's product owner (the session that built this example; `/soc:init` preset the PDK and shuttle)
- Stage: S1
- Related: WL-12, WL-13, RISK-008, RISK-009

## Context

The pilot must prove the AVS-1 safety datapath (INT8 multiply-accumulate with a lockstep shadow copy and SECDED-protected buffers) bit-exact on silicon, at open-shuttle cost, before the production SoC goes to the commercial track. `/soc:init` preset the PDK to GF180MCU and the shuttle to TTGF27a. The pilot's cell area is estimated at 0.1579 mm² [A1], which fits a 3x2 configuration of GF180 tiles at 55% utilisation [S1][A1]. GDS must be ready by 2027-03-31 [A2]. TTGF27a has a planned April 2027 deadline and shipping estimated October 2027; TTGF27b a July 2027 deadline and shipping estimated January 2028 [S2].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Tiny Tapeout TTGF27a, 3x2 tiles | Earliest GF180 silicon; tile ring, dev kit and microcontroller supplied; lowest cost | Deadline is a planned month with about one month of margin; GF180 Tiny Tapeout runs are young | [S1][S2], weighted score 4.30 [A3] |
| B | Tiny Tapeout TTGF27b, 3x2 tiles | Three more months of design margin | Silicon about three months later | [S2], weighted score 4.20 [A3] |
| C | Own die on a wafer.space GF180MCU MPW | Room for SRAM macros and more MAC lanes; 1,000 dies | Own pad ring and packaging; no published run dates; higher cost | [S3], weighted score 2.65 [A3] |
| D (do nothing) | No pilot; go straight to the commercial node | Saves about USD 0.3 M | The lockstep and ECC design reaches a USD 1.8 M mask set unproven in silicon | nre-cost-model.md |

## Decision

We choose option A, Tiny Tapeout TTGF27a, with option B as the backup run, because A gives the earliest silicon at the lowest cost on the preset PDK and B keeps the same flow and tile plan if A's deadline slips. The margin between them is small (0.10 points [A3]), so the program re-checks the runs page monthly.

## Consequences

- Positive: the pilot costs about USD 0.30 M including people (nre-cost-model.md); the same RTL and tile plan serve TTGF27b unchanged.
- Negative and accepted trade-offs: no SRAM macros or camera interface in the pilot; the pilot proves the safety datapath, not product speed.
- Follow-ups: RISK-008 (TTGF27a deadline is a planned month only) and RISK-009 (GF180 tile price and chip terms unverified) in the risk register; S3 sizes the pilot area tree in the PPA budget.
- How to revisit: TTGF27a's deadline is fixed earlier than 2027-04-15, the GDS-ready date slips past it, or the tile price makes option C cheaper per useful mm².

## Assumptions

- [A1] Pilot cell area 0.1579 mm² from the die-size estimate in nre-cost-model.md (about 14,400 NAND2 equivalents at 10.976 µm² each); utilisation 55%.
- [A2] GDS-ready date 2027-03-31 from the pilot plan: RTL and verification from January 2027.
- [A3] Weighted scores from `docs/product-research/concept/shuttle-scores.toml` (score_options.py output in nre-cost-model.md).

## Sources

- [S1] Tiny Tapeout, `ttgf-verilog-template` `info.yaml`, read 2026-12-14: tile about 340 × 160 µm; configurations 1x1 to 4x4. https://github.com/TinyTapeout/ttgf-verilog-template/blob/main/info.yaml
- [S2] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14. https://www.tinytapeout.com/runs
- [S3] Tiny Tapeout news, "wafer.space GF180 — first functional tapeout confirmed", 2026-04-30: from USD 4,000 for 1,000 dies. https://tinytapeout.com/news/wafer-space-gf180/
