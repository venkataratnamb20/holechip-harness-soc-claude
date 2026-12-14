# ADR-0001: Pilot shuttle TTSKY27a on Sky130, with TTSKY27b as backup

- Status: Accepted
- Date: 2026-12-14
- Deciders: product-manager, program-manager; accepted by the example's product owner (preset shuttle TTSKY27a at init)
- Stage: S1
- Related: WL-18, RISK-008, RISK-009

## Context

The pilot must prove the engine (INT4 x INT8 MAC slice, softmax, RMSNorm and SiLU units) bit-exact on silicon before the production die is funded. Its cell area is about 0.145 mm² [A1], which needs the largest Tiny Tapeout configuration, 8x2, at 84% fill [S1][A1]. GDS is planned ready by 2027-04-15 [A2]. Without a decision, the pilot has no deadline to plan back from.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Tiny Tapeout TTSKY27a, Sky130, 8x2 tiles | Earliest silicon (shipping estimated November 2027), lowest cost, project PDK, dev kit | Deadline is a planned month with no fixed day; 8x2 is the largest configuration | [S2][S3] |
| B | Tiny Tapeout TTSKY27b, Sky130 | Four more months of margin | Silicon about five months later (April 2028) | [S2] |
| C | ChipFoundry chipIgnite CI2709, Sky130 | Different programme, 15 mm² and 100 QFN parts | USD 14,950 for far more area than needed; delivery 2028-03-08 | [S4] |
| D (do nothing) | No pilot; go straight to the production die | Saves about USD 0.34 M | The engine's first silicon would be a USD 16.8 M mask set | [A3] |

## Decision

We choose option A, TTSKY27a, because it ranks first in the scored comparison (4.25 against 4.15 for B and 3.40 for C [A4]) on time to silicon and cost, and it matches the preset shuttle. B is the backup and C the fallback on a different programme.

## Consequences

- Positive: the pilot costs about USD 0.34 M including people [A3]; silicon in hand by late 2027 informs the production go or no-go.
- Negative and accepted trade-offs: the fit is tight (0.028 mm² headroom [S1][A1]); a planned deadline month can move.
- Follow-ups: RISK-008 (deadline and fit), RISK-009 (Sky130 price and terms unverified); S3 turns the pilot into `[Pilot]` requirements and SPEC-5xx rows.
- How to revisit: a GDS-ready date later than about 2027-04-30, the runs page fixing a TTSKY27a date before 2027-04-15, or a post-synthesis cell area above 0.173 mm².

## Assumptions

- [A1] Pilot cell area of 0.1449 mm² from the die-size estimate in `docs/product-research/concept/nre-cost-model.md` (logic of about 16,400 NAND2 equivalents and about 3,328 register bits), at 60% utilisation.
- [A2] GDS-ready date set by the program plan.
- [A3] NRE model figures (`docs/product-research/concept/nre-cost-model.md`, version 0.2): TTSKY27a pilot USD 343.24 K; production USD 16.77 M; both rest on assumptions listed there.
- [A4] Weighted scores from `docs/product-research/concept/shuttle-scores.toml`; weights and scores are judgements.

## Sources

- [S1] Tiny Tapeout ttsky-verilog-template info.yaml, read 2026-12-14: tile about 167 x 108 µm; 1x1 to 8x2. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S2] Tiny Tapeout runs page, read 2026-12-14: TTSKY27a May 2027, shipping November 2027; TTSKY27b September 2027, shipping April 2028. https://www.tinytapeout.com/runs
- [S3] Tiny Tapeout customer FAQ, last updated 2025-09-29: dev kits and per-tile pricing (TTIHP25b). https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- [S4] ChipFoundry home page, read 2026-12-14: chipIgnite USD 14,950; CI2709 commitment 2027-07-24, delivery 2028-03-08. https://chipfoundry.io/
