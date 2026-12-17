# SIM-1 physical-design plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-PD-PLAN | 0.2 | Draft | 2026-12-17 | physical-design-engineer |

The design laid out in this program is the pilot: the 2x2 Tiny Tapeout tile on Sky130 (state `tile` fixed at 2x2, ADR-0001, ADR-0002). The production die is planned at block level here, from the block budget's cell and macro areas and planned placement densities (`block-budget.md`); its floorplan belongs to the deferred commercial track (ADR-0008), where VP-055 checks it against REQ-AREA-002.

## 1. Plan

| Item | Value | Unit | Basis |
| --- | --- | --- | --- |
| Die area | 0.072144 | mm2 | [S1] |
| Utilisation | 60 | % | ADR-0001 |
| Clock | 25 | MHz | [S2] |
| Tile | 2x2 Tiny Tapeout tiles on TTSKY27a | — | ADR-0002 |
| Pilot cell area from the block budget | 0.034563 | mm2 | [S3] |
| Scan allowance | 0.0033 | mm2 | [S4] |
| Macros | none; the 32-byte buffer and the AES state are flip-flops | — | [A1] |
| Power grid | the shuttle template's power straps; no extra rings | — | [S5] |
| IO | 8 inputs, 8 outputs, 8 bidirectional pins, clock and reset of the template | — | [S5] |
| Flow | LibreLane through the TTSKY27a template's GitHub Actions, sky130_fd_sc_hd cells | — | ADR-0002 |
| Die area (production) | 4.818 | mm2 | [S3] [A2] |
| Utilisation (production) | 92.28 | % | [S3] [A2] |
| Clock (production) | 64 | MHz | [S6] |

## 2. Area fit

- Usable area: 0.072144 mm² × 60 % = 0.04329 mm² [S1].
- Pilot leaves of `block-budget.md`: 0.034563 mm² (BLK-pilot-mac 19,924, BLK-pilot-aes 9,009 and BLK-pilot-hostif 5,630 µm²; the production blocks are not on the pilot) [S3]. With the scan allowance of 0.0033 mm² [S4] the pilot needs 0.03786 mm², 87 % of the usable area, with 0.0054 mm² to spare.
- The die area used is the sum of four tiles that REQ-AREA-001 states [S1]; the pilot's cell area is checked against it at the 60 % utilisation of ADR-0001, and the shuttle's own DRC and precheck confirm the outline at S11 (VP-051).
- Timing: 25 MHz is 40 ns per cycle on Sky130, well under the IO pad limit of about 66 MHz [S2]; one MAC lane per cycle needs no pipelining.
- Production die [S3][A2]: the block budget's 14 production leaves are 4.446 mm² of cell and macro area. Hard macros (NVM 1.2, radio 1.2, SRAM 0.45, PMU and oscillators 0.421, pad ring 0.40 mm²: 3.671 mm²) placed at 97 % with their halos need 3.785 mm²; the standard-cell logic (0.775 mm²) at 75 % placement density needs 1.033 mm². The die is 4.818 mm², under the 5.0 mm² cap of REQ-AREA-002 by 0.182 mm² (3.6 %), and the blended utilisation is 4.446 ÷ 4.818 = 92.28 %. The die is core-limited, not pad-limited: 38 pads fit the perimeter of a 2.2 mm square [A3].
- The 3.6 % is below the 10 % margin S3 meant to keep (RISK-018): if the logic's density reaches only 70 %, the die is 4.892 mm², still under the cap; at 65 % it is 4.977 mm². Candidate cuts if S10 shows more are listed in RISK-018.
- **Unit cost (REQ-PROC-003).** The NRE model's unit cost of USD 1.05 assumes a die of about 5 mm² at 40 nm, a QFN40 and final test [S7]. A 4.818 mm² die has at least as many dies per wafer and at least the same yield, so its unit cost is at most the model's; VP-057 repeats the model with the floorplanned area at S11.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SECUREIOTMCU-PR-SRS), REQ-AREA-001: 2x2 outline of 72,144 µm², at most 43,286 µm² of cells at 60 % utilisation.
- [S2] Project file `docs/product-research/requirements/srs.md`, REQ-CLK-003: pilot timing at 25 MHz, below the 66 MHz Tiny Tapeout pad limit.
- [S3] Project file `docs/architecture-and-plan/micro-architecture/block-budget.md` (SECUREIOTMCU-AP-BLOCK-BUDGET): Area (pilot) and Area (production) leaves.
- [S4] Project file `docs/architecture-and-plan/micro-architecture/dft-plan.md` (SECUREIOTMCU-AP-DFT-PLAN), section 3: about 3,300 µm² of scan multiplexers.
- [S5] Tiny Tapeout, `ttsky-verilog-template` `info.yaml` (as cited in SECUREIOTMCU-PR-SRS, its S1), https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml: pins and the template flow.
- [S6] Project file `docs/architecture-and-plan/micro-architecture/clock-reset.md` (SECUREIOTMCU-AP-CLOCK-RESET): clk_sys at 64 MHz, the fastest production clock with clk_crypto.
- [S7] Project file `docs/product-research/concept/nre-cost-model.md` (SECUREIOTMCU-PR-NRE-COST-MODEL), its A36: unit cost USD 1.05 for a die of about 5 mm² at 40 nm with a QFN40 package and final test.

## Assumptions

- [A1] No macro is needed on the pilot: Sky130's open SRAM macros are larger than the whole 32-byte buffer's flip-flops.
- [A2] Production placement densities: 97 % for hard macros with their keep-out halos and 75 % for standard-cell logic, typical planning values for a block-level estimate; die = 3.671 ÷ 0.97 + 0.775 ÷ 0.75 = 4.818 mm². The S10 floorplan replaces them.
- [A3] A 2.2 mm × 2.2 mm die (4.84 mm²) has an 8.8 mm perimeter; at a pad pitch of about 60 µm on each side it holds well over 38 pads.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | physical-design-engineer | First PD plan: pilot in the 2x2 tile at 60 % utilisation, 25 MHz; area fit with scan allowance |
| 0.2 | 2026-12-17 | physical-design-engineer | Production die rows (Die area, Utilisation and Clock (production)) from the reworked block budget: 4.818 mm² at 92.28 % for 4.446 mm² of blocks, 3.6 % under the 5.0 mm² cap; density sensitivity; unit-cost analysis for REQ-PROC-003; the pilot's leaves are now its three blocks only; the 2x2 outline no longer cited from the harness's tile table (a plugin file is not a source) |
