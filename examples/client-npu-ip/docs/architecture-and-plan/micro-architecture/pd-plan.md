# CN-4K physical-design plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-PD-PLAN | 0.1 | Draft | 2026-12-16 | physical-design-engineer |

**Inputs:** state tile `4x2` (fixed) on sky130 and shuttle TTSKY27a, CLIENTNPUIP-AP-BLOCK-BUDGET (Area (pilot) leaves), CLIENTNPUIP-AP-MICROARCH-SPEC, CLIENTNPUIP-AP-DFT-PLAN, ADR-0001, ADR-0002.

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
| Production core area (reference node, licensee implementation) | 1.3 | mm2 | DP-01 |
| Production core frequency target | 1400 | MHz | DP-01 |

## 2. Area fit

- Area (pilot) leaves of CLIENTNPUIP-AP-BLOCK-BUDGET sum to 80,344 µm² = 0.080344 mm² (BLK-mac-array 51,000, BLK-nonlinear 13,100, BLK-pilot-io 16,244, the production-only blocks 0) [S4].
- Usable cell area: 0.144288 mm² × 60% = 0.0865728 mm² [S1][S2], so the leaves fit with 0.0062288 mm² (7.2%) to spare, the margin RISK-008 tracks; pilot scan adds up to about 0.004 mm² of it (CLIENTNPUIP-AP-DFT-PLAN).
- The die area is the conservative 8 × 167 × 108 µm outline of the frozen PPA budget [S1]; the harness's own 4x2 tile figure is larger, 0.1541 mm² [A2], so the plan stays inside the tile either way.
- If the first LibreLane run reports congestion at 92.7% fill of the 60% density target, the pre-ranked cuts of ADR-0001 apply (INT4-weight mode, then control trimming); Tiny Tapeout users report densities up to 80% working [S2].

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET): Pilot tile (4x2) root 144,288 µm² (8 × 167 × 108 µm), from the Tiny Tapeout template `info.yaml`.
- [S2] Tiny Tapeout, `ttsky-verilog-template` `src/config.json`, https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/src/config.json: PL_TARGET_DENSITY_PCT 60, users report up to 80; CLOCK_PERIOD 20 ns (as cited by CLIENTNPUIP-PR-PPA-BUDGET).
- [S3] Project file `docs/product-research/requirements/interfaces.md` (CLIENTNPUIP-PR-INTERFACES): 24 pins, 8 in, 8 out, 8 bidirectional.
- [S4] Project file `docs/architecture-and-plan/micro-architecture/block-budget.md` (CLIENTNPUIP-AP-BLOCK-BUDGET): Area (pilot) leaves.

## Assumptions

- [A1] Placing the PE tile centrally with the skew registers on its input edges keeps the systolic wires short; confirmed by the first LibreLane run in S10.
- [A2] `npu-gate check G4` compares the die with the harness's Sky130 4x2 tile area, 0.1541 mm², which differs from the S3 budget's 0.1443 mm²; the smaller value is used here.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | physical-design-engineer | First plan for the 4x2 pilot tile with the area fit; production rows for reference |
