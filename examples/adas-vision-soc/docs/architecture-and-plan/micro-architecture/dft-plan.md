# AVS-1 design-for-test plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-DFT-PLAN | 0.2 | Draft | 2026-12-17 | dft-engineer |

## 1. Test access

- Pilot tile (TTGF27a): only the 24 user pins, `clk` and `rst_n` exist [S1], so test access shares them. With `uio[3]` (mode) high and the test-enable byte 0xA5 written in status mode [A1], the pins switch to test functions: TCK is the tile clock, TMS on `ui_in[1]`, TDI on `ui_in[2]`, TDO on `uo_out[0]`, scan-in on `ui_in[3]` and scan-out on `uo_out[1]`. The IEEE 1149.1 TAP has IDCODE, BYPASS and a SCAN user data register that drives scan enable.
- Production die: a dedicated five-pin IEEE 1149.1 port with boundary scan on every signal pad (REQ-DBG-001), behind the signed-token debug lock (REQ-SEC-004) [S2]; an IEEE 1687 network reaches the memory and logic BIST controllers, the PLLs and the monitors.
- The open flow inserts scan with Yosys and OpenROAD's DFT support and generates patterns with Fault for the pilot; the production track uses the deferred commercial flow [A2].

## 2. Plan

| Item | Approach | Target | Blocks | Req |
| --- | --- | --- | --- | --- |
| Pilot partial scan | Mux-D scan on the MAC-lane and lockstep-shadow datapath and control flops, one chain on clk_pilot, through the shared test pins; the ECC buffer flops are excluded and tested functionally | >= 90% stuck-at coverage of the scanned logic | BLK-cnn-array, BLK-cnn-safety, BLK-pilot-io | REQ-SAF-017 |
| Pilot JTAG TAP | IEEE 1149.1 TAP on shared pins in test mode: IDCODE, BYPASS, SCAN register | pass: IDCODE read and BYPASS shift on every pilot part | BLK-pilot-io | REQ-IF-007 |
| Pilot buffer march test | March C- over the 12 codewords through the byte stream, then the WL-13 ECC injection campaign | 100% of the 864 buffer bits written and read at both values | BLK-sram | REQ-MEM-005, REQ-SAF-018 |
| Pilot functional test | Replay of the golden pilot_layer_i8 vectors through the stream | 100% of pilot vectors bit-exact | BLK-cnn-array | REQ-NUM-005 |
| Production full scan | Full mux-D scan with on-chip compression, at least one chain per clock domain, launch-on-capture transition patterns | >= 99% stuck-at and >= 90% transition coverage | all | — |
| Production JTAG and boundary scan | IEEE 1149.1 TAP with boundary-scan cells on every signal pad, behind the debug lock | pass: boundary-scan interconnect test on every part | BLK-debug, BLK-io-ring | REQ-DBG-001, REQ-SEC-004 |
| Production memory BIST | March C- MBIST on every shared-SRAM bank, the accumulator buffer, the vector-DSP instruction and data memories and the safety island's TCM, including the check bits, run in production test and at every power-up | 100% of on-chip memory bits within the 50 ms start-up self-test | BLK-sram, BLK-cnn-array, BLK-cnn-vector, BLK-safety-island | REQ-SAF-012, REQ-MEM-002 |
| Production logic BIST | STUMPS logic BIST of the CNN engine at every power-up, started by the engine's self-test sequencer (`selftest_seq`) and followed by SELFTEST descriptors with injected faults that prove the comparators | >= 90% stuck-at coverage of the ASIL B engine logic within the 50 ms start-up self-test | BLK-cnn-array, BLK-cnn-vector, BLK-cnn-dma, BLK-cnn-safety | REQ-SAF-012, REQ-SAF-005 |
| Production IJTAG network | IEEE 1687 access to MBIST, LBIST, PLL and monitor instruments | pass: every instrument reachable from the TAP | BLK-sys-ctrl, BLK-debug | REQ-SAF-013 |
| At-speed clock control | On-chip clock controllers per PLL output for transition test | 100% of functional clocks controllable in test mode | BLK-sys-ctrl | REQ-CLK-002 |

- Pin and area cost for the block budget: the pilot's test logic adds about 14,000 µm² (two partial-scan sets of about 5,000 µm² and a 4,000 µm² TAP), carried in ADASVISIONSOC-AP-BLOCK-BUDGET and leaving 7,641 µm² of pilot-area headroom [A3]. No pin is added. Full scan of the pilot's roughly 1,300 flops would need about 36,000 µm² and does not fit, which is why the buffers are march-tested instead [A3].
- Production cost: the five JTAG pins of `interfaces.md` [S2]; scan, BIST and the IJTAG network sit inside the 2.5 mm² "IO, clocking and test" share of the area budget [S3].

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (ADASVISIONSOC-PR-INTERFACES): pilot pins `ui_in[7:0]`, `uo_out[7:0]`, `uio[7:0]`, `clk`, `rst_n`; production JTAG and CoreSight, 5 pins.
- [S2] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): REQ-DBG-001 (boundary scan behind the debug lock), REQ-SAF-012 (self-test within 50 ms), REQ-MEM-005 (96 bytes as 12 codewords).
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET): production area leaf "IO, clocking and test", 2.5 mm²; GF180MCU NAND2 10.976 µm².

## Assumptions

- [A1] Test-mode entry needs both the mode pin and a key byte, so a functional stream can never enter test mode by accident; the byte value is fixed in the S6 RTL.
- [A2] Open DFT tools (Yosys scan insertion, OpenROAD DFT, Fault ATPG) handle a design of the pilot's size; the CAD engineer confirms the versions in `config/toolchain.lock`.
- [A3] Flop and area estimates: about 1,300 pilot flops (864 buffer bits [S2] plus lanes, shadow and stream control), a scan multiplexer of about 27.4 µm² (2.5 NAND2 equivalents [S3]); 1,300 x 27.4 ≈ 36,000 µm² for full scan against the 21,641 µm² of headroom before DFT.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dft-engineer | First DFT plan: pilot partial scan, shared-pin TAP, buffer march test; production scan, boundary scan, MBIST, LBIST and IJTAG |
| 0.2 | 2026-12-17 | dft-engineer | Memory BIST extended to the accumulator buffer, the vector-DSP memories and the safety island's TCM of the reworked micro-architecture; logic BIST tied to the engine's self-test sequencer |
