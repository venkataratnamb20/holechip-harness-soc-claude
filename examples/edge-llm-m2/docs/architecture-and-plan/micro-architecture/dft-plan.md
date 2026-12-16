# DFT plan: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-DFT-PLAN | 0.1 | Draft | 2026-12-16 | dft-engineer |

**Product:** edge-llm-m2 NPU: the Sky130 pilot tile on TTSKY27a (open-shuttle pilot) and the production die (DP-02)
**Inputs:** `docs/architecture-and-plan/micro-architecture/microarch-spec.md`, `clock-reset.md` (seven clock domains), `register-map.md`, `docs/product-research/requirements/interfaces.md`

## 1. Test access

- **Pilot tile.** The tile has only the shuttle's 8 input, 8 output and 8 bidirectional pins plus clock and reset [S1], and no room for a TAP's four extra pins. Test mode is entered with the `P_PINMODE.TEST_MODE` bit through a pin command; in test mode `ui[0]` carries scan enable, `ui[1]` scan in and `uo[0]` scan out, so scan costs no extra pin [A1]. The pilot has no JTAG TAP: its test access is the command port's read-back of every accumulator and buffer word (P.READ, REQ-DBG-002).
- **Production die.** An IEEE 1149.1 TAP on the module test pads (REQ-IF-004) with IDCODE, BYPASS and boundary scan; IEEE 1687 (IJTAG) networks reach the memory self-test, the PHY self-tests and the temperature sensor [S2].

## 2. Plan

| Item | Approach | Target | Blocks | Req |
| --- | --- | --- | --- | --- |
| Scan, pilot tile | Full scan with mux-D flip-flops (sky130 sdfxtp) on all about 900 flip-flops in one chain on `clk_pilot`, shifted through the test-mode pins | 100% of flip-flops on the chain [A2] | BLK-mac-array, BLK-nonlinear, BLK-sram, BLK-dma, BLK-host-if, BLK-ctrl | REQ-DBG-002 |
| ATPG stuck-at, pilot tile | Patterns from the open DFT flow (Fault), simulated on the netlist | >= 95% stuck-at coverage of the scannable logic [A3] | all | — |
| Scan, production die | Full scan with mux-D flops, at least one chain group per clock domain (`clk_npu`, `clk_pcie`, `clk_ref`, `clk_dfi`, `clk_osc`, `clk_tck`), lock-up latches between domains, on-chip compression | 100% of scannable flops on a chain [A2] | all | — |
| ATPG stuck-at and transition, production die | Compressed patterns; launch-on-capture at the 1000 MHz NPU clock for transition faults | >= 99% stuck-at and >= 90% transition coverage [A3] | all | — |
| JTAG TAP, production die | IEEE 1149.1 TAP with IDCODE, BYPASS, boundary scan and scan-chain access as user data registers | pass: IDCODE read on 100% of modules at test | BLK-ctrl | REQ-IF-004 |
| JTAG on the pilot | No TAP (pin limit); test access through the scan pins in test mode and the P.READ read-back of every word | 100% of accumulator and buffer words readable in simulation (VP-016) | BLK-ctrl, BLK-host-if | REQ-DBG-002 |
| Memory test, production SRAM | March C- memory built-in self-test on the 16 SRAM banks through IJTAG | 100% of SRAM bits tested; pass/fail per bank in `SRAM_STATUS` | BLK-sram | REQ-MEM-004 |
| Memory test, pilot storage | Functional march test through P.LOADA and P.READ: latches are not scannable | 100% of 3,072 latch bits and 256 flip-flops tested (VP-011) | BLK-sram | REQ-MEM-006 |
| PHY self-test, production die | PCIe and LPDDR4X PHY loopback and built-in self-test through IJTAG | 4 of 4 PCIe lanes and 2 of 2 LPDDR4X channel pairs pass loopback | BLK-host-if, BLK-ddr-ctrl | REQ-IF-001, REQ-IF-003 |
| Untestable logic | Latch storage, clock-gating cells and the power switch are excluded from scan and covered by the functional tests above | 0 untested blocks; every exclusion listed in the S8 DFT report | BLK-sram, BLK-ctrl | — |

## 3. Cost

- **Pins:** 0 extra pins on the pilot (scan shares `ui[0]`, `ui[1]` and `uo[0]` in test mode) [A1]; 5 test pads on the production module (TCK, TMS, TDI, TDO, TRST) [S1].
- **Pilot area:** about 900 flip-flops x (26.2752 − 20.0192) µm² ≈ 5630 µm² for scan cells [S3], held in the BLK-ctrl leaf of `EDGELLMM2-AP-BLOCK-BUDGET`.
- **Production area:** scan, compression and MBIST are inside the block estimates of the production area tree; the IJTAG network and TAP sit in BLK-ctrl's 0.6 mm² leaf [A4].

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (EDGELLMM2-PR-INTERFACES, frozen): pilot pins (8 in, 8 out, 8 bidirectional, clock, reset); production JTAG with 4 signals plus reset on test pads at 10 MHz.
- [S2] IEEE 1149.1 (boundary scan) and IEEE 1687 (IJTAG) standards, https://standards.ieee.org/ieee/1149.1/4484/ and https://standards.ieee.org/ieee/1687/5434/.
- [S3] SkyWater sky130_fd_sc_hd liberty data, source pack `sky130-hd-dfxtp-1` (20.0192 µm²) and `sky130-hd-sdfxtp-1` (26.2752 µm²), https://raw.githubusercontent.com/google/skywater-pdk-libs-sky130_fd_sc_hd/main/cells/, retrieved 2026-12-16.

## Assumptions

- [A1] Test mode shares three project pins with functional use; the pilot's functional pins are idle while the tile is in test mode.
- [A2] About 900 flip-flops in the pilot: 256 scratch, 192 accumulator bits (8 x 24) and about 450 pipeline, engine and control registers; S8 counts them exactly.
- [A3] Coverage bars are the plan's typical targets for a research pilot (95 %) and for a commercial die (99 % stuck-at, 90 % transition); the production DPPM target may tighten them.
- [A4] Production DFT logic estimated at a few percent of each block's logic area, inside the S3 leaves; to be refined with the commercial DFT flow.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dft-engineer | First DFT plan: pilot scan through shared pins and read-back access; production scan, ATPG, JTAG, IJTAG, MBIST and PHY self-test |
