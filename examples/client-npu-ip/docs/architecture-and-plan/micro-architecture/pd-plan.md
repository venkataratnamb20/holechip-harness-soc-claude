# CN-4K physical-design plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-PD-PLAN | 0.2 | Draft | 2026-12-17 | physical-design-engineer |

**Inputs:** state tile `4x2` (fixed) on sky130 and shuttle TTSKY27a, CLIENTNPUIP-AP-BLOCK-BUDGET (Area (pilot) and Area (production) leaves), CLIENTNPUIP-AP-DESIGN-SPACE (die model), CLIENTNPUIP-AP-MICROARCH-SPEC, CLIENTNPUIP-AP-DFT-PLAN, ADR-0001, ADR-0002, ADR-0007.

## 1. Plan

| Item | Value | Unit | Basis |
| --- | --- | --- | --- |
| Die area | 0.144288 | mm2 | [S1] |
| Utilisation | 60 | % | [S2] |
| Clock | 50 | MHz | [S2] |
| Tile | 4x2 | — | ADR-0001 |
| Pins | 24 | — | [S3] |
| Macros | none; the pilot has no SRAM, operands stream through the IO | — | ADR-0001 |
| Power grid | Tiny Tapeout tile power straps on the 1.8 V supply; no extra rings | — | [S2] |
| Flow | LibreLane in the Tiny Tapeout template's GitHub Actions, Sky130 HD cells | — | ADR-0002 |
| Floorplan | 4x4 PE tile in the centre, skew registers on its west and north edges, IO and SPI logic by the pin side | — | [A1] |
| Die area (production) | 1.239 | mm2 | RUN-08a454b4ed |
| Utilisation (production) | 87 | % | [A3] |
| Clock (production) | 1250 | MHz | DP-01 |
| Macros (production) | 16 SRAM banks of BLK-sram, the retained bank of BLK-ret-sram and the dual-port accumulator SRAM of BLK-mac-array | — | [A3] |

## 2. Area fit

- Area (pilot) leaves of CLIENTNPUIP-AP-BLOCK-BUDGET sum to 74,378 µm² = 0.074378 mm² (BLK-mac-array 51,440, BLK-nonlinear 6,694, BLK-pilot-io 16,244) [S4].
- Usable cell area: 0.144288 mm² × 60% = 0.0865728 mm² [S1][S2], so the leaves fit with 0.0121948 mm² (14.09%) to spare after the shared multiplier of ADR-0007, the margin RISK-008 tracks; pilot scan takes up to about 0.0037 mm² of it (CLIENTNPUIP-AP-DFT-PLAN).
- The die area is the conservative 8 × 167 × 108 µm outline of the frozen PPA budget [S1]; the harness's own 4x2 tile figure is larger, 0.1541 mm² [A2], so the plan stays inside the tile either way.
- If the first LibreLane run reports congestion at 85.9% fill of the 60% density target, the pre-ranked cuts of ADR-0001 apply (INT4-weight mode, then control trimming); Tiny Tapeout users report densities up to 80% working [S2].
- Production die (reference node, licensee implementation): the Area (production) leaves sum to 1.0749 mm² of cells and macros [S4]; the die model places the logic at 70% density and the SRAM macros with their halo, 1.239 mm² (RUN-08a454b4ed), so the overall utilisation is 1.0749 ÷ 1.239 = 86.8%, rounded up to the 87% row [A3]. 1.239 × 87% = 1.078 mm² ≥ 1.0749 mm², and 1.239 mm² ≤ the 1.5 mm² Area (production) root [S1].

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET): Pilot tile (4x2) root 144,288 µm² (8 × 167 × 108 µm), from the Tiny Tapeout template `info.yaml`.
- [S2] Tiny Tapeout, `ttsky-verilog-template` `src/config.json`, https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/src/config.json: PL_TARGET_DENSITY_PCT 60, users report up to 80; CLOCK_PERIOD 20 ns (as cited by CLIENTNPUIP-PR-PPA-BUDGET).
- [S3] Project file `docs/product-research/requirements/interfaces.md` (CLIENTNPUIP-PR-INTERFACES): 24 pins, 8 in, 8 out, 8 bidirectional.
- [S4] Project file `docs/architecture-and-plan/micro-architecture/block-budget.md` (CLIENTNPUIP-AP-BLOCK-BUDGET): Area (pilot) and Area (production) leaves.

## Assumptions

- [A1] Placing the PE tile centrally with the skew registers on its input edges keeps the systolic wires short; confirmed by the first LibreLane run in S10.
- [A2] `npu-gate check G4` compares the die with the harness's Sky130 4x2 tile area, 0.1541 mm², which differs from the S3 budget's 0.1443 mm²; the smaller value is used here.
- [A3] Production die model of CLIENTNPUIP-AP-DESIGN-SPACE (section 1.1): logic cells 0.3831 mm² placed at 70% (0.5473 mm²) plus 0.6918 mm² of SRAM macros with banking and halo; the 17 SRAM macros and the accumulator SRAM are the only macros. The licensee's own floorplan replaces this in their implementation.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | physical-design-engineer | First plan for the 4x2 pilot tile with the area fit; production rows for reference |
| 0.2 | 2026-12-17 | physical-design-engineer | Production rows `Die area (production)` 1.239 mm² and `Utilisation (production)` 87% from the sourced die model, production clock 1250 MHz; pilot fit after the shared multiplier of ADR-0007 (74,378 µm², 14.09% margin) |
