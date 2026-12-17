# DFT implementation: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-DE-DFT-IMPLEMENTATION | 0.1 | Draft | 2026-12-17 | dft-engineer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU, pilot tile on a Tiny Tapeout sky130 shuttle
**Inputs:** `docs/architecture-and-plan/micro-architecture/dft-plan.md` (frozen at G4), `docs/design/rtl-design.md` (Module table), the latest `dftcheck` run

> Template from the `dft-implementation` skill. Every row marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table headers exactly. One row per row of the S5 DFT table, Item copied unchanged; `Deferred` and `Not applicable` rows need a Note with the reason. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Test access

EXAMPLE: A test-mode input on `ui_in[7]` bypasses both reset synchronizers and selects the JTAG TAP on four bidirectional pins shared with the SPI host link, as the DFT plan's test-access section says [S1].

## 2. Scan-ready rules

EXAMPLE: `npu-eda dftcheck --target pilot` (RUN-0123456789) reports no unwaived error; the latch memory of `BLK-sram` is waived (WAIV-003) and covered by the march test.

## 3. Implementation

| Item | Approach | Implementation | Blocks | Status | Note |
| --- | --- | --- | --- | --- | --- |
| EXAMPLE: Scan insertion | Scan-ready RTL now (test-mode reset bypass, clock enables instead of gated clocks); chains inserted on the netlist by the open DFT flow | nx1_reset_sync | all | Deferred | The Tiny Tapeout flow inserts no scan chain; insertion runs on the production netlist in S9 [A1] |
| EXAMPLE: ATPG stuck-at | Patterns generated on the scan netlist | — | all | Deferred | Measured on the netlist in S8 and S9 and judged at G7 |
| EXAMPLE: ATPG transition | Launch-on-capture at the core clock | — | BLK-mac-array, BLK-nonlinear, BLK-ctrl | Deferred | Measured on the netlist in S8 and S9 and judged at G7 |
| EXAMPLE: JTAG TAP | IEEE 1149.1 TAP with IDCODE and BYPASS on shared pins under test mode | nx1_jtag_tap, tt_um_nx1_npu | BLK-ctrl | Implemented | IDCODE read back by the tile test; test-mode lockout reviewed by the security architect |
| EXAMPLE: Latch memory test | March test driven by the controller through the register map | nx1_ctrl | BLK-sram | Implemented | Every word written and read in both polarities [A2] |

## 4. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| EXAMPLE: dft-engineer | dft-implementation | 2026-12-17 | Every S5 DFT row implemented or deferred with its reason |
| EXAMPLE: security-architect | dft-implementation | 2026-12-17 | advisory: test mode cannot read the configuration registers while locked |

## Sources

- [S1] EXAMPLE: IEEE 1149.1 test access port and boundary-scan architecture, https://standards.ieee.org/ieee/1149.1/4484/

## Assumptions

- [A1] EXAMPLE: The production die is built with the open DFT flow of the plugin plan's S9.
- [A2] EXAMPLE: Word count of the latch memory in the micro-architecture.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-17 | dft-engineer | EXAMPLE: DFT implementation of the pilot tile |
