# SIM-1 physical-design plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-PD-PLAN | 0.1 | Draft | 2026-12-16 | physical-design-engineer |

The design laid out in this program is the pilot: the 2x2 Tiny Tapeout tile on Sky130 (state `tile` fixed at 2x2, ADR-0001, ADR-0002). The production die is planned only at block level here (`block-budget.md`); its floorplan belongs to the deferred commercial track (ADR-0008).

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
| Production die (block-level estimate) | 4.381 | mm2 | [S3] |

## 2. Area fit

- Usable area: 0.072144 mm² × 60 % = 0.04329 mm² [S1].
- Pilot leaves of `block-budget.md`: 0.034563 mm² (BLK-pilot-mac 19,924, BLK-pilot-aes 9,009 and BLK-pilot-hostif 5,630 µm²; the production blocks are 0 on the pilot) [S3]. With the scan allowance of 0.0033 mm² [S4] the pilot needs 0.03786 mm², 87 % of the usable area, with 0.0054 mm² to spare.
- The die area used is the conservative sum of four tiles (REQ-AREA-001); the template's 2x2 outline of 334.88 × 225.76 µm, about 0.0756 mm² [S5], is larger, so the plan stays inside the tile either way.
- Timing: 25 MHz is 40 ns per cycle on Sky130, well under the IO pad limit of about 66 MHz [S2]; one MAC lane per cycle needs no pipelining.
- Production: the block budget's 4.381 mm² fits the 5.0 mm² die cap with 0.119 mm² of headroom after the margin [S3]; the production die is core-limited, not pad-limited, as S3 showed.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SECUREIOTMCU-PR-SRS), REQ-AREA-001: 2x2 outline of 72,144 µm², at most 43,286 µm² of cells at 60 % utilisation.
- [S2] Project file `docs/product-research/requirements/srs.md`, REQ-CLK-003: pilot timing at 25 MHz, below the 66 MHz Tiny Tapeout pad limit.
- [S3] Project file `docs/architecture-and-plan/micro-architecture/block-budget.md` (SECUREIOTMCU-AP-BLOCK-BUDGET): Area (pilot) and Area (production) leaves.
- [S4] Project file `docs/architecture-and-plan/micro-architecture/dft-plan.md` (SECUREIOTMCU-AP-DFT-PLAN), section 3: about 3,300 µm² of scan multiplexers.
- [S5] Tiny Tapeout, `ttsky-verilog-template` `info.yaml` (as cited in SECUREIOTMCU-PR-SRS, its S1), https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml: pins, tile sizes and the template flow; the 2x2 outline of 334.88 × 225.76 µm as the harness's tile table records it.

## Assumptions

- [A1] No macro is needed on the pilot: Sky130's open SRAM macros are larger than the whole 32-byte buffer's flip-flops.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | physical-design-engineer | First PD plan: pilot in the 2x2 tile at 60 % utilisation, 25 MHz; area fit with scan allowance |
