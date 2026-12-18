# DFT implementation: SIM-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-DE-DFT-IMPLEMENTATION | 0.1 | Draft | 2026-12-18 | dft-engineer |

**Product:** SIM-1 secure wireless microcontroller, pilot tile on the Tiny Tapeout sky130 shuttle TTSKY27a
**Inputs:** `docs/architecture-and-plan/micro-architecture/dft-plan.md`, `docs/design/rtl-design.md` (Module table), the latest `dftcheck` run

## 1. Test access

- **Functional test access.** PILOT.TEST (`isa.md`) reads, through the output pins and without changing anything, the four accumulators (TESTSEL 0), the AES state (TESTSEL 1) and the 32 buffer bytes (TESTSEL 2); STATUS.TEST is on `uio[6]` while a read-out runs. This is the read-out of REQ-DBG-002 and the access of the buffer test.
- **Scan test mode.** `uio[7]` is `test_mode`: held high, the `rst_n` pin resets every flop directly (the bypass of `sim1_reset_sync`), so a tester controls the reset while a chain shifts. The DFT plan enters test mode by the PILOT.TEST command and counts three shared pins and no extra pin; that cannot work for scan, because the flop that would hold the mode is itself on the chain and is overwritten by the first shift. The bypass therefore needs a pin (finding F-05); `uio[7]` was free. The pin does nothing else: it selects no data path and reads nothing.
- **Scan pins.** The plan's shared pins stay reserved for the chain: `ui_in[0]` scan-in, `ui_in[1]` scan-enable, `uo_out[0]` scan-out, selected by `test_mode`. No chain exists in the RTL (see Implementation, below) [S1].

## 2. Scan-ready rules

`npu-eda dftcheck --target pilot` (RUN-5c3dc935ec) reports no finding and nothing waived: no latch, no combinational loop, no undriven or multi-driven net, no gated clock, every one of the 816 flops on clk_pilot, and every asynchronous reset driven by the `rst_n` pin, through the test-mode bypass. Slow sequences use clock enables, not divided clocks. Flops without a reset (the data registers of `rtl-design.md`) are scan-ready: a chain loads them.

## 3. Implementation

| Item | Approach | Implementation | Blocks | Status | Note |
| --- | --- | --- | --- | --- | --- |
| Pilot scan insertion | Scan-ready RTL now (reset bypass on the test-mode pin, clock enables, no latch); one chain on clk_pilot through the shared pins would be inserted on the netlist | — | BLK-pilot-mac, BLK-pilot-aes, BLK-pilot-hostif | Deferred | The Tiny Tapeout flow inserts no scan chain, and a multiplexer on each of the 816 flops is about 9,200 µm² against the plan's 3,300 µm² and the tile's remaining area [A1]: the chain does not fit the 2x2 tile. The chief architect decides between a larger tile and no scan on the pilot (finding F-08); judged with the netlist at G7 |
| Pilot ATPG stuck-at | Patterns generated on the scan netlist | — | BLK-pilot-mac, BLK-pilot-aes, BLK-pilot-hostif | Deferred | Needs the netlist and a chain; measured in S8 and S9 and judged at G7. No coverage is claimed here |
| Pilot functional read-out | PILOT.TEST streams the accumulators or the AES state to the output pins, selected by TESTSEL | sim1_hostif, pilot_hostif_regs, sim1_mac, sim1_aes | BLK-pilot-hostif | Implemented | Every accumulator byte and AES state byte is read by the tile tests TEST-007 and TEST-008; the AES state reads as zero until an encryption has finished |
| Pilot buffer test | March patterns loaded with PILOT.LOADW and read back with PILOT.TEST (TESTSEL 2), the buffer turning once | sim1_mac, sim1_mac_buf | BLK-pilot-mac | Implemented | All 32 bytes written and read with all-zeros, all-ones, both checkerboards and walking patterns in TEST-008 [A2] |
| Production scan | Full scan with compression on the production netlist | — | all | Deferred | Production die only: it has no RTL in this program (ADR-0008); the pilot's scan is the row "Pilot scan insertion" |
| Production ATPG stuck-at and transition | Patterns on the production scan netlist | — | all | Deferred | Production die only (ADR-0008); the pilot's ATPG is the row "Pilot ATPG stuck-at" |

The other rows of the DFT plan (the production TAP, memory BIST, NVM and OTP test, secure scan, boundary scan, analog and RF test, the front-end functional test) belong to production blocks that G5 does not judge and that have no RTL.

## 4. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| dft-engineer | dft-implementation | 2026-12-18 | The RTL is scan-ready without a waiver; read-out and buffer test implemented and tested; scan insertion and ATPG deferred with their reasons; signed by the role agent in the example's S8 work, to be confirmed by the product owner at G5 |
| security-architect | dft-implementation | 2026-12-18 | advisory: test_mode bypasses only the reset synchronizer; PILOT.TEST cannot read the AES key register, and reads the state only after a finished encryption; the pilot holds no secret. A scan chain, if one is ever inserted, would shift the key register out: acceptable on the pilot (DFT plan), not on the production die, whose secure-scan row stands |

## Sources

- [S1] Project file `docs/architecture-and-plan/micro-architecture/dft-plan.md` (SECUREIOTMCU-AP-DFT-PLAN): the DFT table, the pilot's test access and its scan allowance of about 3,300 µm².

## Assumptions

- [A1] 816 flops (RUN-5c3dc935ec) times 11.26 µm² for a 2-input multiplexer of the synthesis estimate is 9,188 µm²; the estimate of RUN-b28f765dd5 is 42,758.5 µm² against the 45,361.5 µm² that 60 % of the tile allows, so about 2,600 µm² remain.
- [A2] The patterns of `test_buffer_march_and_state_readout`: each byte is written and read as 0x00, 0xFF, 0x55 and 0xAA, with one walking bit and its complement, and with its own index.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-18 | dft-engineer | DFT implementation of the pilot tile: scan-ready RTL, test-mode pin, read-out and buffer test; scan insertion and ATPG deferred |
