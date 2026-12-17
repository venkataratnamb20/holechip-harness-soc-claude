# DFT plan: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-DFT-PLAN | 0.2 | Draft | 2026-12-17 | dft-engineer |

**Product:** edge-llm-m2 NPU: the Sky130 pilot tile on TTSKY27a (open-shuttle pilot) and the production die (DP-02)
**Inputs:** `docs/architecture-and-plan/micro-architecture/microarch-spec.md`, `clock-reset.md` (seven clock domains), `register-map.md` (`P_PINMODE`), `docs/architecture-and-plan/architecture/isa.md` (P.MODE), `docs/product-research/requirements/interfaces.md`

## 1. Test access

- **Pilot tile.** The tile has only the shuttle's 8 input, 8 output and 8 bidirectional pins plus clock and reset [S1], and no room for a TAP's four extra pins. The pilot has no JTAG TAP: its test access is scan in test mode plus the command port's read-back of every accumulator and buffer word (P.READ, REQ-DBG-002).
- **Pilot test-mode entry.** The pin command P.MODE (opcode 0x85, pin code 0x5 on `ui[3:0]`, mode nibble on `ui[7:4]`; `EDGELLMM2-AP-ISA`) writes `P_PINMODE` (`EDGELLMM2-AP-REGISTER-MAP`). Any P.MODE whose nibble is not a key sets the data-port direction from bit 0. Test mode needs an unlock: a P.MODE with the nibble 0xA advances `P_PINMODE.KEY` to 1, and a P.MODE with 0x5 that follows it at once sets `TEST_MODE`; any other command in between clears `KEY`, so no single command enters test mode. Once set, `TEST_MODE` holds until `rst_n`, because the scan shift would otherwise rewrite it. In test mode `ui[0]` carries scan enable, `ui[1]` scan in and `uo[0]` scan out, so scan costs no extra pin [A1]. `P_PINMODE` and its key counter are left off the scan chain, so shifting cannot leave test mode, and the unlock keeps a stray functional command from entering it (VP-054).
- **Enable pin.** The template's `ena` input is 1 whenever the design is powered [S4]; the tile still gates its command decoder with it, so no pin command, the unlock included, acts while it is low.
- **Production die.** An IEEE 1149.1 TAP on the module test pads (REQ-IF-004) with IDCODE, BYPASS and boundary scan; IEEE 1687 (IJTAG) networks reach the memory self-test, the PHY self-tests and the temperature sensor [S2].

## 2. Plan

| Item | Approach | Target | Blocks | Req |
| --- | --- | --- | --- | --- |
| Scan, pilot tile | Full scan with mux-D flip-flops (sky130 sdfxtp) on all about 900 flip-flops but `P_PINMODE` in one chain on `clk_pilot`, shifted through the test-mode pins after the P.MODE unlock | 100% of flip-flops but the 4 `P_PINMODE` bits on the chain [A2]; unlock checked by VP-054 | BLK-mac-array, BLK-nonlinear, BLK-sram, BLK-dma, BLK-host-if, BLK-ctrl | REQ-DBG-002, REQ-IF-005 |
| ATPG stuck-at, pilot tile | Patterns from the open DFT flow (Fault), simulated on the netlist | >= 95% stuck-at coverage of the scannable logic [A3] | all | — |
| Scan, production die | Full scan with mux-D flops, at least one chain group per clock domain (`clk_npu`, `clk_pcie`, `clk_ref`, `clk_dfi`, `clk_osc`, `clk_tck`), lock-up latches between domains, on-chip compression; in scan mode the DVFS switch is forced to the undivided leg and the throttle gate open, so `clk_npu` is a plain test clock | 100% of scannable flops on a chain [A2] | all | — |
| ATPG stuck-at and transition, production die | Compressed patterns; launch-on-capture at the 1000 MHz NPU clock for transition faults | >= 99% stuck-at and >= 90% transition coverage [A3] | all | — |
| JTAG TAP, production die | IEEE 1149.1 TAP with IDCODE, BYPASS, boundary scan and scan-chain access as user data registers | pass: IDCODE read on 100% of modules at test | BLK-ctrl | REQ-IF-004 |
| JTAG on the pilot | No TAP (pin limit); test access through the scan pins in test mode and the P.READ read-back of every word | 100% of accumulator and buffer words readable in simulation (VP-016) | BLK-ctrl, BLK-host-if | REQ-DBG-002 |
| Memory test, production SRAM | March C- memory built-in self-test on the 16 SRAM banks through IJTAG | 100% of SRAM bits tested; pass/fail per bank in `SRAM_STATUS` | BLK-sram | REQ-MEM-004 |
| Memory test, pilot storage | Functional march test through P.LOADA and P.READ: latches are not scannable | 100% of 3,072 latch bits and 256 flip-flops tested (VP-011) | BLK-sram | REQ-MEM-006 |
| PHY self-test, production die | PCIe and LPDDR4X PHY loopback and built-in self-test through IJTAG | 4 of 4 PCIe lanes and 2 of 2 LPDDR4X channel pairs pass loopback | BLK-host-if, BLK-ddr-ctrl | REQ-IF-001, REQ-IF-003 |
| Power-domain test, production die | Scan chains stop at the PD_NPU and PD_DDR boundaries with isolation cells transparent in test mode; the switches and the IO-retention cells on `lpddr_cke` and `lpddr_reset_n` are tested functionally by a standby entry and exit on the tester | 2 of 2 switchable domains power down and up; CKE and RESET_n held through the gating (VP-053) | BLK-ctrl, BLK-ddr-ctrl | REQ-PWR-004 |
| Untestable logic | Latch storage, clock-gating cells, the power switches, the glitch-free clock switch and the `P_PINMODE` bits are excluded from scan and covered by the functional tests above | 0 untested blocks; every exclusion listed in the S8 DFT report | BLK-sram, BLK-ctrl, BLK-host-if | — |

## 3. Cost

- **Pins:** 0 extra pins on the pilot (scan shares `ui[0]`, `ui[1]` and `uo[0]` in test mode) [A1]; 5 test pads on the production module (TCK, TMS, TDI, TDO, TRST) [S1].
- **Pilot area:** about 900 flip-flops x (26.2752 − 20.0192) µm² ≈ 5630 µm² for scan cells [S3], held in the BLK-ctrl leaf of `EDGELLMM2-AP-BLOCK-BUDGET`; the unlock adds a 2-bit key counter and a nibble compare in `pin_if`, inside the BLK-host-if leaf [A5].
- **Production area:** scan, compression and MBIST are inside the block estimates of the production area tree; the IJTAG network and TAP sit in BLK-ctrl's 0.6 mm² leaf [A4].

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (EDGELLMM2-PR-INTERFACES, frozen): pilot pins (8 in, 8 out, 8 bidirectional, clock, reset); production JTAG with 4 signals plus reset on test pads at 10 MHz.
- [S2] IEEE 1149.1 (boundary scan) and IEEE 1687 (IJTAG) standards, https://standards.ieee.org/ieee/1149.1/4484/ and https://standards.ieee.org/ieee/1687/5434/.
- [S3] SkyWater sky130_fd_sc_hd liberty data, source pack `sky130-hd-dfxtp-1` (20.0192 µm²) and `sky130-hd-sdfxtp-1` (26.2752 µm²), https://raw.githubusercontent.com/google/skywater-pdk-libs-sky130_fd_sc_hd/main/cells/, retrieved 2026-12-16.
- [S4] raw.githubusercontent.com, "Tiny Tapeout ttsky-verilog-template src/project.v (module ports)", 2024, https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/src/project.v (accessed 2026-12-17; local copy docs/research/sources/tt-template-project-v.v, sha256 743b565c9529): ports `ui_in`, `uo_out`, `uio_in`, `uio_out`, `uio_oe`, `ena`, `clk`, `rst_n`; `ena` is 1 whenever the design is powered.

## Assumptions

- [A1] Test mode shares three project pins with functional use; the pilot's functional pins are idle while the tile is in test mode.
- [A2] About 900 flip-flops in the pilot: 256 scratch, 192 accumulator bits (8 x 24) and about 450 pipeline, engine and control registers; S8 counts them exactly.
- [A3] Coverage bars are the plan's typical targets for a research pilot (95 %) and for a commercial die (99 % stuck-at, 90 % transition); the production DPPM target may tighten them.
- [A4] Production DFT logic estimated at a few percent of each block's logic area, inside the S3 leaves; to be refined with the commercial DFT flow.
- [A5] The key counter and compare are about 10 standard cells, a few hundred µm² in sky130, inside the BLK-host-if pilot leaf's margin; S8 synthesis counts them.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dft-engineer | First DFT plan: pilot scan through shared pins and read-back access; production scan, ATPG, JTAG, IJTAG, MBIST and PHY self-test |
| 0.2 | 2026-12-17 | dft-engineer | Pilot test-mode entry defined: P.MODE pin command with the 0xA, 0x5 unlock, `TEST_MODE` held until reset, `P_PINMODE` off the chain, `ena` gating; DVFS clock forced plain in scan; power-domain test of the PD_NPU and PD_DDR switches and the IO-retention cells |
