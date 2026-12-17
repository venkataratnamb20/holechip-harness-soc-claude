# Physical-design plan: SCS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-PD-PLAN | 0.2 | Draft | 2026-12-17 | physical-design-engineer |

**Scope:** the pilot slice on a 4x4-tile Tiny Tapeout TTIHP27a project in IHP SG13G2 (state `tile` = estimate, sized in S3 and ADR-0001); the production die on the 22 nm node waits for its library (RISK-015) [A1].
**Inputs:** SMARTCAMERASOC-AP-BLOCK-BUDGET (Area (pilot) leaves), SMARTCAMERASOC-PR-PPA-BUDGET (tile fit), SMARTCAMERASOC-PR-INTERFACES (pilot pins), DP-07 (RUN-9ecae4f30e)

## 1. Plan

| Item | Value | Unit | Basis |
| --- | --- | --- | --- |
| Die area | 0.50096 | mm2 | [S1] |
| Utilisation | 50 | % | [S1] |
| Clock | 50 | MHz | [S2] |
| Tile shape | 4x4 tiles of 202 x 155 µm | — | [S1] |
| Cell area of the slice | 0.224826 | mm2 | RUN-9ecae4f30e |
| SRAM macro | 1 x IHP SRAM 1024 x 16, 236.80 x 336.46 µm, rotated | — | [S3] |
| Core supply | 1.2 | V | [S4] |
| Signal pins | 24 (8 in, 8 out, 8 bidirectional) | — | [S2] |
| Power grid | Tiny Tapeout tile power straps (VPWR, VGND) | — | [S5] |
| Flow | LibreLane in the TTIHP27a GitHub Actions template with the IHP-Open-PDK | — | [S5] |
| GDS ready date | 2027-03-01 | — | ADR-0001 |
| Production die area | deferred to the 22 nm library under NDA; NPU subsystem modelled at 1.483 mm2 (RUN-e15112b943) | — | DP-02 |

## 2. Area fit

Die area x utilisation = 0.50096 mm2 x 50 % = 0.25048 mm2 of placeable cell area [S1], against 0.224826 mm2 of cells in the Area (pilot) leaves of SMARTCAMERASOC-AP-BLOCK-BUDGET (MAC array 0.072576, requantisation 0.02903, sequencer 0.03266, SPI slave and pin logic 0.010886, SRAM macro 0.079674 mm2) [S1]: the slice fits with 0.025654 mm2 of headroom, about 10 % [S1]. The DFT plan's scan flops take about 0.0045 mm2 of it (SMARTCAMERASOC-AP-DFT-PLAN). The 50 % utilisation leaves room for the SRAM macro's halo and the routing to the tile pins; the macro alone needs a 2x2-tile footprint when rotated, which the 4x4 outline contains [S3].

## 3. Floorplan, timing and checks

- **Floorplan.** The SRAM macro on one edge, rotated, with its pins facing the MAC array; the 16 PEs (DP-07) and the requantisation lanes between it and the pin edge; the SPI slave and pin logic (`BLK-pilot-io`) next to the tile pins, with the sequencer between it and the array.
- **Timing.** One clock domain at 50 MHz (20 ns) and the SPI clock at 10 MHz inside `BLK-pilot-io`, with handshake crossings (SMARTCAMERASOC-AP-CLOCK-RESET); the PE's one-stage multiply-accumulate is the critical path [S2].
- **Checks.** DRC and LVS clean in the TTIHP27a precheck by 2027-02-15, two weeks before the GDS-ready date (RISK-004).

## Sources

- [S1] Project files `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET) and `docs/architecture-and-plan/micro-architecture/block-budget.md` (SMARTCAMERASOC-AP-BLOCK-BUDGET): 4x4 tiles = 500,960 µm²; planned utilisation 50 %; cell areas 224,826 µm² (72,576, 29,030, 32,660, 10,886 and 79,674 µm²); headroom 25,654 µm².
- [S2] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS) and `interfaces.md`: REQ-CLK-501 50 MHz tile clock; 8 inputs, 8 outputs and 8 bidirectional pins.
- [S3] Tiny Tapeout, memory specification, https://tinytapeout.com/specs/memory/: IHP SG13G2 1024 x 16 SRAM, 236.80 x 336.46 µm, minimum 2x2 tiles when rotated (cited in SMARTCAMERASOC-PR-PPA-BUDGET).
- [S4] IHP, IHP-Open-PDK README, https://github.com/IHP-GmbH/IHP-Open-PDK: 1.2 V digital core supply (cited in SMARTCAMERASOC-PR-PPA-BUDGET).
- [S5] Tiny Tapeout, ttihp-verilog-template, https://github.com/TinyTapeout/ttihp-verilog-template: tile project template with its GitHub Actions flow and power straps (cited in SMARTCAMERASOC-PR-PPA-BUDGET).

## Assumptions

- [A1] The production floorplan (22 nm die area, macro placement, the IO ring with the DDR3L IO ring on the DRAM rail, and package substrate for the 12.3 x 12.3 mm SiP of REQ-PKG-001) is planned in S8 once the library and SRAM compiler are under NDA; the S4 model's 1.483 mm² for the NPU subsystem at DP-02 (RUN-e15112b943) is its only area figure so far.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | physical-design-engineer | First PD plan: pilot slice fits the 4x4 tile at 50 % utilisation with about 10 % headroom |
| 0.2 | 2026-12-17 | physical-design-engineer | Review round 2: current pilot and production runs cited (RUN-9ecae4f30e, RUN-e15112b943 at DP-02); pilot control split into the sequencer and BLK-pilot-io; DDR3L IO ring on the DRAM rail in the production floorplan scope |
