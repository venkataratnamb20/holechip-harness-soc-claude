# AVS-1 physical-design plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-PD-PLAN | 0.1 | Draft | 2026-12-16 | physical-design-engineer |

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
| Production die area | 25 | mm2 | [S4] |
| Production placed-block area | 20.06 | mm2 | RUN-6632c68df2 |
| Production CNN-engine clock | 1000 | MHz | DP-03 |

## 2. Area fit

- Pilot: placeable area 0.3264 x 55 / 100 = 0.17952 mm² [S1] [S2] holds the 171,879 µm² = 0.171879 mm² of Area (pilot) leaves in ADASVISIONSOC-AP-BLOCK-BUDGET (four blocks with logic, the rest zero), with 7,641 µm² to spare, so the design fits the 3x2 configuration in one slot. The smallest configuration that fits in estimate mode is 0.171879 ÷ 0.55 = 0.3125 mm² [A1], which needs six tiles of about 340 x 160 µm (3x2, 0.3264 mm²) [S1].
- The pilot clock of 25 MHz is the REQ-CLK-001 target [S3]; the 24-bit accumulator path has a full 40 ns cycle (ADASVISIONSOC-AP-MICROARCH-SPEC).
- Production: the 20.06 mm² of placed blocks (RUN-6632c68df2) stays under the 21.25 mm² that the 15% margin leaves of the 25 mm² die [S4]; the floorplan places the LPDDR4X PHY and the CSI-2 D-PHY on opposite die edges and the two lockstep engine copies apart, so one local defect cannot hit both [A2].

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET), section 2: GF180 tile about 340 x 160 µm, 3x2 outline 1020 x 320 µm = 326,400 µm², from the Tiny Tapeout `ttgf-verilog-template` `info.yaml`; and ADR-0001 (TTGF27a, LibreLane through the template's GitHub Actions).
- [S2] Same file: planned pilot utilisation 55%; the GF180MCU 512 x 8 SRAM macro measures 431.86 x 484.88 µm, larger than the pilot's whole cell area.
- [S3] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): REQ-CLK-001 (25 MHz), REQ-IF-007 (24 user pins), REQ-AREA-002 (3x2 tiles).
- [S4] Project file `docs/product-research/requirements/srs.md`: REQ-AREA-001 (25 mm²), REQ-PROC-004 (GDS by 2027-03-31); and `ppa-budget.md` (production area root 25 mm² with a 15% margin).

## Assumptions

- [A1] Estimate-mode sizing as the physical-design-plan skill describes: block total divided by the planned utilisation, rounded up to the smallest tile configuration.
- [A2] Physical separation of the lockstep copies reduces common-cause faults; the separation distance is set with the safety analysis in S10.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | physical-design-engineer | First plan: pilot on 3x2 GF180 tiles at 55% utilisation and 25 MHz with the area fit; production floorplan intent |
