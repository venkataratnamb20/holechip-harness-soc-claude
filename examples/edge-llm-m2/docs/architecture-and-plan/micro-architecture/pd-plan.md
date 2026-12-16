# Physical-design plan: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-PD-PLAN | 0.1 | Draft | 2026-12-16 | physical-design-engineer |

**Product:** edge-llm-m2 pilot tile on Tiny Tapeout TTSKY27a, Sky130 (ADR-0001, ADR-0004); the production die is planned on the deferred commercial track
**Inputs:** `docs/architecture-and-plan/micro-architecture/block-budget.md` (EDGELLMM2-AP-BLOCK-BUDGET), `clock-reset.md`, `microarch-spec.md`, `docs/architecture-and-plan/architecture/design-space.md`

## 1. Plan

| Item | Value | Unit | Basis |
| --- | --- | --- | --- |
| Die area | 0.3111 | mm2 | [S1] |
| Utilisation | 50 | % | [A1] |
| Clock | 20 | MHz | [S2] |
| Tile | 8x2 | — | ADR-0004 |
| Block cell area to place | 0.1222 | mm2 | [S3] |
| Area-fit headroom | 21.5 | % | [A2] |
| Macros | none: latch and flip-flop storage in standard cells | — | ADR-0004 |
| Power grid | shuttle VPWR and VGND straps of the tile template, no extra rings | — | ADR-0001 |
| Flow | LibreLane through the TTSKY27a GitHub Actions of the Tiny Tapeout template, sky130_fd_sc_hd | — | ADR-0001 |
| IO | 8 inputs, 8 outputs, 8 bidirectional, clk, rst_n | — | [S2] |
| Production die (DP-02 model) | 14.03 | mm2 | RUN-ef4038c86f |

- **Die area.** The 8x2 Sky130 shape is a 1378.16 x 225.76 µm die box in the shuttle tools [S1]: 0.3111 mm². The state's tile mode is `estimate`, so this is the smallest offered shape that holds the design with the planned utilisation; 6x2 (1030.4 x 225.76 µm, 0.2326 mm² [S1]) would need 52.5 % utilisation, above the plan's 50 % [A1] [A2].
- **Utilisation.** 50 % of the die box for standard cells [A1]: the tile mixes a large latch array with random logic and has narrow 225.76 µm height [S1].
- **Clock.** 20 MHz on `clk_pilot`, the REQ-CLK-002 target [S2]; the clock tree is the flow's default CTS.

## 2. Area fit

- Cells to place: the Area (pilot) leaves of `EDGELLMM2-AP-BLOCK-BUDGET` sum to 122191 µm² = 0.1222 mm² [S3].
- Usable cell area: 0.3111 mm² x 50 % = 0.1556 mm² [S1] [A1].
- Fit: 0.1222 ≤ 0.1556 mm², with 0.0334 mm² (21.5 %) of the usable area to spare [A2]. The fit holds; no cut is needed.
- Cross-check with S3: the S3 placed-area estimate of 212,268 µm² (`EDGELLMM2-PR-PPA-BUDGET`) is 68 % of the die box [S1] [S3], so both views agree the 8x2 tile fits.
- Production die: DP-02 models at 14.03 mm² (RUN-ef4038c86f) within the 18 mm² available under REQ-AREA-001; its floorplan is planned on the commercial track.

## Sources

- [S1] Tiny Tapeout tt-support-tools `tech/sky130A/tile_sizes.yaml` (8x2: "0 0 1378.16 225.76"; 6x2: "0 0 1030.40 225.76"), source pack `tt-sky130-tile-sizes`, page 1, https://raw.githubusercontent.com/TinyTapeout/tt-support-tools/main/tech/sky130A/tile_sizes.yaml, retrieved 2026-12-16.
- [S2] Project files `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen: REQ-CLK-002 20 MHz, REQ-IF-005 pins) and `interfaces.md` (EDGELLMM2-PR-INTERFACES, frozen: pin map).
- [S3] Project file `docs/architecture-and-plan/micro-architecture/block-budget.md` (EDGELLMM2-AP-BLOCK-BUDGET): Area (pilot) leaves summing to 122191 µm²; and `docs/product-research/requirements/ppa-budget.md` (S3 placed estimate 212,268 µm²).

## Assumptions

- [A1] Planned standard-cell utilisation of 50 %, below the 60 % the S3 budget used for logic and the 70 % to 76 % reached by Tiny Tapeout examples, because the latch array is wide and the tile is only 225.76 µm tall.
- [A2] 0.1556 − 0.1222 = 0.0334 mm², 21.5 % of 0.1556 mm²; 0.1222 ÷ 0.2326 = 52.5 % for 6x2.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | physical-design-engineer | First physical-design plan for the 8x2 pilot tile; area fit with 21.5 % headroom |
