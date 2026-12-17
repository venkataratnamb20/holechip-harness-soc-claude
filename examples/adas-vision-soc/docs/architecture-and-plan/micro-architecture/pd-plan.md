# AVS-1 physical-design plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-PD-PLAN | 0.2 | Draft | 2026-12-17 | physical-design-engineer |

**Inputs:** ADASVISIONSOC-AP-BLOCK-BUDGET (area leaves), ADASVISIONSOC-AP-CLOCK-RESET, state `pdk` gf180mcu and `tile` estimate, ADR-0001 (TTGF27a, 3x2 tiles)

## 1. Plan

The open flow builds the pilot tile; the first rows are the pilot's. The production rows record the floorplan intent for the deferred commercial track.

| Item | Value | Unit | Basis |
| --- | --- | --- | --- |
| Die area | 0.3264 | mm2 | [S1] |
| Utilisation | 55 | % | [S2] |
| Clock | 25 | MHz | [S3] |
| Tile | 3x2 Tiny Tapeout GF180 tiles, 1020 x 320 µm | — | ADR-0001 |
| Shuttle | TTGF27a, backup TTGF27b | — | ADR-0001 |
| Macros | none: the 96-byte buffers are flip-flops; a GF180MCU SRAM macro is larger than the whole pilot | — | [S2] |
| Power grid | Tiny Tapeout tile power straps; no extra rings | — | [S1] |
| Pins | 24 user pins plus clk and rst_n, shared with test access in test mode | — | [S3] |
| Flow | LibreLane through the GF180 template's GitHub Actions, GDS by 2027-03-31 | — | [S1] [S4] |
| Die area (production) | 23.4 | mm2 | [A3] |
| Utilisation (production) | 86 | % | [A3] |
| Die-size requirement (production), REQ-AREA-001 | 25 | mm2 | [S4] |
| Block-budget leaves (production) | 20.056 | mm2 | RUN-41d1f7d2ba |
| CNN-engine clock (production) | 1000 | MHz | DP-06 |

## 2. Area fit

- Pilot: placeable area 0.3264 x 55 / 100 = 0.17952 mm² [S1] [S2] holds the 171,879 µm² = 0.171879 mm² of Area (pilot) leaves in ADASVISIONSOC-AP-BLOCK-BUDGET (the four blocks with pilot logic), with 7,641 µm² to spare, so the design fits the 3x2 configuration in one slot. The smallest configuration that fits in estimate mode is 0.171879 ÷ 0.55 = 0.3125 mm² [A1], which needs six tiles of about 340 x 160 µm (3x2, 0.3264 mm²) [S1].
- The pilot clock of 25 MHz is the REQ-CLK-001 target [S3]; the 24-bit accumulator path has a full 40 ns cycle (ADASVISIONSOC-AP-MICROARCH-SPEC).
- Production: the floorplan estimate holds the 20.056 mm² of Area (production) leaves of ADASVISIONSOC-AP-BLOCK-BUDGET (DP-06, RUN-41d1f7d2ba) in a die of about 23.4 mm² [A3]: the S3 leaves are die shares already (10.4 mm² [S4]); the two lockstep arrays at the TPU's own placed density, 8192 x 758 µm² = 6.21 mm²; the shared SRAM, accumulator and vector memories (4.103 mm² of macro area) at 90%, 4.56 mm²; the other new engine and safety logic (0.9 mm²) at 70%, 1.29 mm²; 22.45 mm² plus 4% of the die for top-level channels, 23.4 mm². The leaves fill 20.056 ÷ 23.4 = 86% of that die, the Utilisation (production) row; it is not a standard-cell density, because most leaves already include their own whitespace. The die is 6.4% under REQ-AREA-001's 25 mm² [S4]; RISK-021 tracks the thin margin, and S6 synthesis of one array row checks the per-MAC area.
- The floorplan places the LPDDR4X PHY and the CSI-2 D-PHY on opposite die edges, the two lockstep engine copies apart so one local defect cannot hit both [A2], and the always-on domain (safety island, always-on bus, power controller, CAN, PMIC SPI) in one corner next to its supply pads, so the switched domains can be cut off without long always-on routes through them.
- The CNN engine closes 1.0 GHz at the 125 °C worst-case corner (DP-06; RISK-023): the array is placed as a regular 64 x 64 grid per copy with the accumulator banks below each column group, so the partial-sum path is local.

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET), section 2: GF180 tile about 340 x 160 µm, 3x2 outline 1020 x 320 µm = 326,400 µm², from the Tiny Tapeout `ttgf-verilog-template` `info.yaml`; and ADR-0001 (TTGF27a, LibreLane through the template's GitHub Actions).
- [S2] Same file: planned pilot utilisation 55%; the GF180MCU 512 x 8 SRAM macro measures 431.86 x 484.88 µm, larger than the pilot's whole cell area.
- [S3] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): REQ-CLK-001 (25 MHz), REQ-IF-007 (24 user pins), REQ-AREA-002 (3x2 tiles).
- [S4] Project file `docs/product-research/requirements/srs.md`: REQ-AREA-001 (25 mm²), REQ-PROC-004 (GDS by 2027-03-31); and `ppa-budget.md` (production area root 25 mm² with a 15% margin; non-CNN production leaves 10.4 mm²).

## Assumptions

- [A1] Estimate-mode sizing as the physical-design-plan skill describes: block total divided by the planned utilisation, rounded up to the smallest tile configuration.
- [A2] Physical separation of the lockstep copies reduces common-cause faults; the separation distance is set with the safety analysis in S10.
- [A3] Production die estimate (ADASVISIONSOC-AP-DESIGN-SPACE, A1 and A14): the TPU-derived 758 µm² per placed MAC at 16 nm, SRAM macros placed at 90%, new standard-cell logic at 70%, 4% of the die for top-level channels; macro area 3.613 + 0.29 + 0.2 = 4.103 mm²; other new logic 0.8 mm² of engine parts outside the memories plus 0.1 mm² of S5 safety and always-on logic; estimates, Low confidence, replaced by the S9 floorplan.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | physical-design-engineer | First plan: pilot on 3x2 GF180 tiles at 55% utilisation and 25 MHz with the area fit; production floorplan intent |
| 0.2 | 2026-12-17 | physical-design-engineer | Production die rows for DP-06 (RUN-41d1f7d2ba): Die area (production) 23.4 mm² and Utilisation (production) 86% from the floorplan estimate holding the 20.056 mm² of block-budget leaves, 6.4% under REQ-AREA-001; always-on corner and array placement notes |
