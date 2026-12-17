# Physical-design plan: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-PD-PLAN | 0.2 | Draft | 2026-12-17 | physical-design-engineer |

**Product:** edge-llm-m2 pilot tile on Tiny Tapeout TTSKY27a, Sky130 (ADR-0001, ADR-0004); the production die is planned on the deferred commercial track
**Inputs:** `docs/architecture-and-plan/micro-architecture/block-budget.md` (EDGELLMM2-AP-BLOCK-BUDGET), `clock-reset.md`, `microarch-spec.md`, `docs/architecture-and-plan/architecture/design-space.md`

## 1. Plan

| Item | Value | Unit | Basis |
| --- | --- | --- | --- |
| Die area | 0.3111 | mm2 | [S1] |
| Utilisation | 50 | % | [A1] |
| Clock | 20 | MHz | [S2] |
| Tile | 8x2 | — | ADR-0004 |
| Block cell area to place | 0.1265 | mm2 | [S3] |
| Area-fit headroom | 18.7 | % | [A2] |
| Macros | none: latch and flip-flop storage in standard cells | — | ADR-0004 |
| Power grid | shuttle VPWR and VGND straps of the tile template, no extra rings | — | ADR-0001 |
| Flow | LibreLane through the TTSKY27a GitHub Actions of the Tiny Tapeout template, sky130_fd_sc_hd | — | ADR-0001 |
| IO | 8 inputs, 8 outputs, 8 bidirectional, clk, rst_n | — | [S2] |
| Die area (production) | 16.0 | mm2 | [A3] |
| Utilisation (production) | 72 | % | [A3] |
| Clock (production) | 1000 | MHz | [S2] |
| Engine estimate of the production die (DP-02, KPI-10) | 15.33 | mm2 | RUN-3055ae71f6 |
| Production block area to place | 11.101 | mm2 | [S3] |

- **Die area.** The 8x2 Sky130 shape is a 1378.16 x 225.76 µm die box in the shuttle tools [S1]: 0.3111 mm². The state's tile mode is `estimate`, so this is the smallest offered shape that holds the design with the planned utilisation; 6x2 (1030.4 x 225.76 µm, 0.2326 mm² [S1]) would need 54.4 % utilisation, above the plan's 50 % [A1] [A2].
- **Utilisation.** 50 % of the die box for standard cells [A1]: the tile mixes a large latch array with random logic and has narrow 225.76 µm height [S1].
- **Clock.** 20 MHz on `clk_pilot`, the REQ-CLK-002 target [S2]; the clock tree is the flow's default CTS.

## 2. Area fit

- Cells to place: the Area (pilot) leaves of `EDGELLMM2-AP-BLOCK-BUDGET` sum to 126508 µm² = 0.1265 mm² [S3].
- Usable cell area: 0.3111 mm² x 50 % = 0.1556 mm² [S1] [A1].
- Fit: 0.1265 ≤ 0.1556 mm², with 0.0291 mm² (18.7 %) of the usable area to spare [A2]. The fit holds; no cut is needed.
- Cross-check with S3: the S3 placed-area estimate of 212,268 µm² (`EDGELLMM2-PR-PPA-BUDGET`) is 68 % of the die box [S1] [S3], so both views agree the 8x2 tile fits.

## 3. Production die

- **Die.** A 4.0 x 4.0 mm flip-chip die, 16.0 mm², inside REQ-AREA-001's 20 mm² cap and the 15 x 15 mm package of REQ-PKG-002 [S2] [A3]. Flip-chip bumps over the core remove the pad-ring limit: the LPDDR4X interface needs about 130 signal bumps and PCIe Gen3 x4 about 20 [A3].
- **Fit.** The Area (production) leaves of `EDGELLMM2-AP-BLOCK-BUDGET` sum to 11.101 mm² of cells and macro outlines [S3]; at 72 % utilisation the 16.0 mm² die holds 11.52 mm², 0.419 mm² (3.6 %) to spare [A3]. The utilisation is a die-level average: the IO ring and PLLs (3.0 mm²), the macro halos and the logic placed at 70 % take the rest (`EDGELLMM2-AP-DESIGN-SPACE`).
- **Model check.** The engine's die-area estimate for DP-02 is 15.33 mm² (RUN-3055ae71f6, KPI-10); the plan rounds it up to a square die.
- **Floorplan intent.** LPDDR4X PHY on one long edge facing the two DRAM packages, PCIe PHY on the edge facing the M.2 connector, the 16 SRAM banks in two columns either side of the 80 x 64 array, PD_NPU and PD_DDR as switched regions with header switches, PD_AON in the corner beside the PCIe PHY [A4]. This is the commercial track's starting point; the open flow builds only the pilot.

## Sources

- [S1] Tiny Tapeout tt-support-tools `tech/sky130A/tile_sizes.yaml` (8x2: "0 0 1378.16 225.76"; 6x2: "0 0 1030.40 225.76"), source pack `tt-sky130-tile-sizes`, page 1, https://raw.githubusercontent.com/TinyTapeout/tt-support-tools/main/tech/sky130A/tile_sizes.yaml, retrieved 2026-12-16.
- [S2] Project files `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen: REQ-CLK-001 1.0 GHz, REQ-CLK-002 20 MHz, REQ-AREA-001 20 mm², REQ-PKG-002 15 x 15 mm flip-chip, REQ-IF-005 pins) and `interfaces.md` (EDGELLMM2-PR-INTERFACES, frozen: pin map).
- [S3] Project file `docs/architecture-and-plan/micro-architecture/block-budget.md` (EDGELLMM2-AP-BLOCK-BUDGET): Area (pilot) leaves summing to 126508 µm² and Area (production) leaves summing to 11.101 mm²; and `docs/product-research/requirements/ppa-budget.md` (S3 placed estimate 212,268 µm²).

## Assumptions

- [A1] Planned standard-cell utilisation of 50 %, below the 60 % the S3 budget used for logic and the 70 % to 76 % reached by Tiny Tapeout examples, because the latch array is wide and the tile is only 225.76 µm tall.
- [A2] 0.1556 − 0.1265 = 0.0291 mm², 18.7 % of 0.1556 mm²; 0.1265 ÷ 0.2326 = 54.4 % for 6x2.
- [A3] Production die of 4.0 x 4.0 mm = 16.0 mm²; 16.0 x 0.72 = 11.52 mm² ≥ 11.101 mm²; 72 % is the die-level average of cells and macro outlines over the die (the engine's die model gives 11.101 ÷ 15.33 = 72.4 %). LPDDR4X signals: 64 DQ, 16 DQS, 8 DMI, 24 CA, 8 CK, 4 CKE, 4 CS and 2 RESET_n (`EDGELLMM2-AP-MICROARCH-SPEC`). Low confidence until the PHY outlines are known (RISK-026).
- [A4] Floorplan intent of the physical-design engineer; no production floorplan is run in S5.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | physical-design-engineer | First physical-design plan for the 8x2 pilot tile; area fit with 21.5 % headroom |
| 0.2 | 2026-12-17 | physical-design-engineer | Production die rows (16.0 mm² at 72 %) and the production area fit against the block budget; pilot fit updated to 126508 µm² of cells (18.7 % headroom) |
