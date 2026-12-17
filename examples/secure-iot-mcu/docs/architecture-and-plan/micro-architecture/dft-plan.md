# SIM-1 DFT plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-DFT-PLAN | 0.2 | Draft | 2026-12-17 | dft-engineer |

## 1. Test access

- **Pilot (TTSKY27a, 2x2 tile).** The tile has only the Tiny Tapeout pins: 8 inputs, 8 outputs and 8 bidirectional, plus clock and reset (REQ-IF-010) [S1]. There is no room for a separate TAP's four pins and its controller in the tile's headroom, so the pilot has no JTAG: a test-mode command (PILOT.TEST, `isa.md`) turns ui_in[0] into scan-in, uo_out[0] into scan-out and ui_in[1] into scan-enable, on the single clock clk_pilot. The functional read-out of REQ-DBG-002 uses the same multiplexer.
- **Production die.** The two-wire cJTAG port (IEEE 1149.7, REQ-DBG-001) carries an IEEE 1149.1 TAP with IDCODE and BYPASS; scan chains, MBIST and the boundary-scan register are its user data registers; the lifecycle controller closes the TAP after lock (REQ-SEC-008). Scan in the secure domain is protected (row "Secure scan").

## 2. Plan

| Item | Approach | Target | Blocks | Req |
| --- | --- | --- | --- | --- |
| Pilot scan insertion | Full scan with mux-D flops, one chain on clk_pilot through the shared test pins | 100% of pilot flops on the chain [A1] | BLK-pilot-mac, BLK-pilot-aes, BLK-pilot-hostif | REQ-DBG-002 |
| Pilot ATPG stuck-at | Patterns from the open DFT flow (Fault), simulated on the netlist | >= 99% stuck-at coverage [A2] | BLK-pilot-mac, BLK-pilot-aes, BLK-pilot-hostif | — |
| Pilot functional read-out | Accumulators and AES state on uo_out in test mode | 100% of accumulator and state bytes readable | BLK-pilot-hostif | REQ-DBG-002 |
| Pilot buffer test | March test through PILOT.LOADW and PILOT.TEST | 100% of the 32 bytes | BLK-pilot-mac | REQ-MEM-006 |
| Production scan | Full scan with compression, at least one chain per clock domain (the 9 production clocks of clock-reset.md); the synchronous clk_sys divisions share chains with clk_sys through clock-gating test control | 100% of scannable flops on a chain | all | — |
| Production ATPG stuck-at and transition | Stuck-at, then launch-on-capture at clk_sys and clk_crypto; the always-on sequencer and wake latches with their asynchronous sets bypassed in test mode | >= 99% stuck-at and >= 90% transition coverage [A2] | all | — |
| Production JTAG TAP | IEEE 1149.1 TAP behind the cJTAG port with IDCODE, BYPASS, scan and MBIST data registers | pass: IDCODE read at bring-up; TAP closed after lock in 100% of trials | BLK-debug, BLK-otp-lc | REQ-DBG-001, REQ-SEC-008 |
| Memory BIST | March C- on the SRAM banks, the secure SRAM, the NPU buffer, the big-number engine memories and the front end's FFT store, PCM ring, coefficient memory and feature ring; data-retention test of the 16 KB bank; ROM signature of the boot ROM and the front end's twiddle and logarithm tables | 100% of addresses of every memory | BLK-sram, BLK-sec-core, BLK-npu, BLK-crypto, BLK-afe | REQ-MEM-002, REQ-MEM-004 |
| NVM and OTP test | The NVM and OTP vendors' built-in tests, run by the secure core through the secure NVM window and OTP_CMD | pass of each vendor test program | BLK-nvm, BLK-otp-lc | REQ-MEM-001, REQ-REL-004 |
| Secure scan | PD_SEC flops reset before scan entry; scan of the secure domain enabled only in the test lifecycle state | pass: no key or secure-SRAM bit observable on scan-out in a locked state | BLK-sec-core, BLK-crypto, BLK-otp-lc | REQ-SEC-003, REQ-SEC-008 |
| Boundary scan | IEEE 1149.1 boundary cells on the 24 GPIO pads | 100% of GPIO pads | BLK-io | REQ-IF-009 |
| Analog and RF test | The radio and PMU vendors' test modes through their registers; the RC oscillator's FLL lock and the PDM clock frequency measured on a GPIO | pass of each vendor test program | BLK-radio, BLK-aon | — |
| Front-end functional test | A PDM test pattern looped from GPIO 22 into GPIO 23 on the tester, features compared with the golden model's | 100% of the 10 features of 49 frames bit-exact | BLK-afe | REQ-IF-006 |

## 3. Pin and area cost

- **Pilot.** Three shared pins, no extra pins. About 704 flops [S2] with a scan multiplexer of about 1.25 gate equivalents each at 3.7536 µm² per gate [S2][A3] add about 3,300 µm²; the test-mode decoder is already in BLK-pilot-hostif's budget. That fits the 8,723 µm² of pilot-area headroom in `block-budget.md` but uses 38 % of it; RISK-007 stays open until synthesis.
- **Production.** Scan, compression, MBIST and the TAP are inside each block's budget [A4]; the cJTAG port reuses the two debug pins.
- **Pilot flop count.** RISK-025 tracks the pilot's routability with scan; its fallbacks are those of ADR-0001.

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (SECUREIOTMCU-PR-INTERFACES): Tiny Tapeout pins of the pilot.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET): about 704 pilot flip-flops in the cross-check; 3.7536 µm² per gate equivalent on Sky130.

## Assumptions

- [A1] Every pilot flop is scannable; the AES key and state flops are ordinary flops in the pilot (no secret is stored on the pilot).
- [A2] Coverage bars of 99 % stuck-at and 90 % transition, common sign-off bars for digital logic, set by the DFT engineer.
- [A3] A mux-D scan flop costs about 1.25 gate equivalents more than a plain flop.
- [A4] DFT overhead of a few percent of each production block's logic, inside each block's rounded-up area budget and the die's 0.054 mm² of block-budget headroom (`block-budget.md`).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dft-engineer | First DFT plan: pilot scan on shared pins, production scan, TAP behind cJTAG, MBIST, secure scan |
| 0.2 | 2026-12-17 | dft-engineer | Rework with the micro-architecture: the audio front end's memories and ROM tables in MBIST and a front-end functional test; scan per production clock (9 clocks); asynchronous wake latches in test mode; headroom from the reworked block budget |
