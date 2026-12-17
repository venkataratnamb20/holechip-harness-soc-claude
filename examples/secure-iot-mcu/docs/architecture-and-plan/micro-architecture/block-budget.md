# SIM-1 block budget

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-BLOCK-BUDGET | 0.2 | Draft | 2026-12-17 | rtl-designer |

Each root repeats a row of the frozen S3 PPA budget [S1] with the same budget and margin; the children are the `BLK-` blocks of the architecture spec. The pilot trees cover the three blocks the 2x2 tile builds; the production trees cover the 14 blocks of the 5.0 mm² die. Areas are cell area: synthesised standard cells plus the outline of hard macros (NVM, radio, SRAM, PMU and oscillators, pads), without placement whitespace; `pd-plan.md` turns them into a die. Energies and powers are at the 3.0 V supply, the plane of the S3 roots, with the buck converter's loss carried by BLK-aon.

## 1. Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile, 2x2 | Area (pilot) | 72144 [S1] | µm² | 40% [S1] | — | REQ-AREA-001 |
| BLK-pilot-mac | Area (pilot) | 19924 [S1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001, REQ-PERF-007, REQ-MEM-006 |
| BLK-pilot-aes | Area (pilot) | 9009 [S1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001, REQ-PERF-008 |
| BLK-pilot-hostif | Area (pilot) | 5630 [S1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001, REQ-IF-010 |

Arithmetic: BLK-pilot-mac = MAC slice 9,009 + requantise and control 5,630 + buffer 5,285 µm² of the S3 leaves [S1]; the three pilot blocks sum to 34,563 µm² against 43,286 µm² available after the 40 % placement margin, 8,723 µm² of headroom [S1]. The production blocks are not on the pilot (ADR-0001), so they have production area rows only.

## 2. Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile, 2x2 | Power (pilot) | 5 [S1] | mW | 20% [S1] | — | REQ-PWR-011 |
| BLK-pilot-mac | Power (pilot) | 2.3 [S1] | mW | 0 | Pilot tile, 2x2 | REQ-PWR-011 |
| BLK-pilot-aes | Power (pilot) | 0.8 [S1] | mW | 0 | Pilot tile, 2x2 | REQ-PWR-011 |
| BLK-pilot-hostif | Power (pilot) | 0.5 [S1] | mW | 0 | Pilot tile, 2x2 | REQ-PWR-011 |

Arithmetic: BLK-pilot-mac = MAC slice 1.2 + buffer 0.6 + requantise and control 0.5 mW [S1]; total 3.6 mW of 4 mW available.

## 3. Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SIM-1 die | Area (production) | 5.0 [S1] | mm² | 10% [S1] | — | REQ-AREA-002 |
| BLK-nvm | Area (production) | 1.2 [S1] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-MEM-001 |
| BLK-radio | Area (production) | 1.2 [S1] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-IF-001 |
| BLK-sram | Area (production) | 0.45 [S1] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-MEM-002 |
| BLK-aon | Area (production) | 0.421 [S1] [A2] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-PWR-012 |
| BLK-io | Area (production) | 0.40 [S1] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-PKG-001 |
| BLK-periph | Area (production) | 0.18 [S1] [A2] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-IF-007, REQ-IF-008 |
| BLK-sys-bus | Area (production) | 0.05 [S1] [A2] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-IF-008 |
| BLK-app-core | Area (production) | 0.03 [S1] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-PERF-009 |
| BLK-npu | Area (production) | 0.045 [S2] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-PERF-003 |
| BLK-afe | Area (production) | 0.06 [A6] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-IF-006, REQ-PWR-003 |
| BLK-sec-core | Area (production) | 0.10 [A3] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-MEM-005 |
| BLK-crypto | Area (production) | 0.26 [S3] [A4] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-SEC-004, REQ-SEC-006 |
| BLK-otp-lc | Area (production) | 0.04 [A5] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-MEM-005 |
| BLK-debug | Area (production) | 0.01 [A5] | mm² | 0 | SIM-1 die | REQ-AREA-002 |

Arithmetic: the 14 blocks sum to 4.446 mm² against 4.5 mm² available after the 10 % margin, 0.054 mm² of headroom; the S4 model carries the same areas (`perf/arch.toml`, sweep RUN-66408c2f42, DP-02 4.446 mm²). The secure domain (BLK-sec-core, BLK-crypto, BLK-otp-lc) takes 0.40 mm², 0.15 mm² more than the single 0.25 mm² S3 leaf [S1]: ADR-0012 records the growth and RISK-018 tracks it. The always-on listening loop adds BLK-afe (0.06 mm²) and 0.004 mm² of NPU logic (ADR-0010). As placed area the die is 4.82 mm² (`pd-plan.md`), under the 5.0 mm² cap with 3.6 % to spare.

## 4. Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SIM-1 run at 64 MHz | Power (production) | 5.76 [S1] | mW | 5% [S1] | — | REQ-PWR-009 |
| BLK-nvm | Power (production) | 2.4 [S1] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |
| BLK-app-core | Power (production) | 1.8 [S1] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |
| BLK-sram | Power (production) | 0.5 [S1] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |
| BLK-sys-bus | Power (production) | 0.4 [S1] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |
| BLK-aon | Power (production) | 0.3 [S1] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |

Arithmetic: NVM fetch, core, SRAM, bus and clock tree, and PMU overhead of the S3 run tree [S1] map one to one onto the blocks; 5.4 mW of 5.472 mW available. Run keeps the NPU, the front end, the radio and the crypto engines idle and clock-gated (`power-states.md`), so they have no share of this root; their active energy is in sections 5 to 7.

## 5. Keyword-spotting energy (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 inference | Keyword-spotting energy (production) | 60 [S1] | µJ | 10% [S1] | — | REQ-PWR-001 |
| BLK-npu | Keyword-spotting energy (production) | 22 [A7] | µJ | 0 | WL-01 inference | REQ-PWR-001, REQ-PERF-003 |
| BLK-sram | Keyword-spotting energy (production) | 8 [A7] | µJ | 0 | WL-01 inference | REQ-PWR-001 |
| BLK-nvm | Keyword-spotting energy (production) | 5 [A7] | µJ | 0 | WL-01 inference | REQ-PWR-001, REQ-MEM-003 |
| BLK-sys-bus | Keyword-spotting energy (production) | 8 [A7] | µJ | 0 | WL-01 inference | REQ-PWR-001 |
| BLK-aon | Keyword-spotting energy (production) | 5 [A7] | µJ | 0 | WL-01 inference | REQ-PWR-001 |

Arithmetic: 48 µJ of 54 µJ available. Model (inputs of RUN-d7dfb43097, KPI-03 15.93 µJ) [A7]: datapath 5.3215 million operations × 1.6 pJ = 8.51 µJ (BLK-npu, its buffer and activation traffic included); weight reads 27,308 bytes × 25 pJ = 0.68 µJ (BLK-nvm); static 1.5 mW × 2.893 ms = 4.34 µJ shared by BLK-npu, BLK-sys-bus and BLK-sram; buck loss 13.54 µJ ÷ 0.85 − 13.54 µJ = 2.39 µJ (BLK-aon). No core runs in the listening loop, so BLK-app-core has no share; every block's modelled share is below its budget.

## 6. Anomaly-detection energy (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-04 inference | Anomaly-detection energy (production) | 45 [S1] | µJ | 10% [S1] | — | REQ-PWR-002 |
| BLK-nvm | Anomaly-detection energy (production) | 14 [A8] | µJ | 0 | WL-04 inference | REQ-PWR-002, REQ-MEM-003 |
| BLK-app-core | Anomaly-detection energy (production) | 8 [A8] | µJ | 0 | WL-04 inference | REQ-PWR-002 |
| BLK-npu | Anomaly-detection energy (production) | 5 [A8] | µJ | 0 | WL-04 inference | REQ-PWR-002 |
| BLK-sram | Anomaly-detection energy (production) | 3 [A8] | µJ | 0 | WL-04 inference | REQ-PWR-002 |
| BLK-sys-bus | Anomaly-detection energy (production) | 3 [A8] | µJ | 0 | WL-04 inference | REQ-PWR-002 |
| BLK-aon | Anomaly-detection energy (production) | 4 [A8] | µJ | 0 | WL-04 inference | REQ-PWR-002 |

Arithmetic: 37 µJ of 40.5 µJ available. Model (inputs of RUN-d7dfb43097, KPI-04 13.06 µJ) [A8]: weight reads 279,240 bytes × 25 pJ = 6.98 µJ (BLK-nvm); datapath 0.528 million operations × 1.6 pJ = 0.85 µJ (BLK-npu); static 1.5 mW × 2.182 ms = 3.27 µJ (BLK-npu, BLK-sys-bus, BLK-sram); buck loss 1.96 µJ (BLK-aon); the firmware's feature preparation (5 µJ in the S3 tree [S1]) on BLK-app-core.

## 7. Listening power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Always-on listening | Listening power (production) | 900 [S1] | µW | 10% [S1] | — | REQ-PWR-003 |
| BLK-npu | Listening power (production) | 250 [A9] | µW | 0 | Always-on listening | REQ-PWR-003, REQ-PWR-001 |
| BLK-io | Listening power (production) | 100 [A9] | µW | 0 | Always-on listening | REQ-PWR-003, REQ-IF-006 |
| BLK-aon | Listening power (production) | 90 [A9] | µW | 0 | Always-on listening | REQ-PWR-003, REQ-CLK-002 |
| BLK-sram | Listening power (production) | 50 [A9] | µW | 0 | Always-on listening | REQ-PWR-003 |
| BLK-afe | Listening power (production) | 40 [A9] | µW | 0 | Always-on listening | REQ-PWR-003, REQ-IF-006 |
| BLK-nvm | Listening power (production) | 25 [A9] | µW | 0 | Always-on listening | REQ-PWR-003, REQ-MEM-003 |
| BLK-sys-bus | Listening power (production) | 10 [A9] | µW | 0 | Always-on listening | REQ-PWR-003 |
| BLK-periph | Listening power (production) | 10 [A9] | µW | 0 | Always-on listening | REQ-PWR-003 |

Arithmetic: 575 µW of 810 µW available; the derivation of `performance-model.md` (WL-07) puts the listening state at 368.4 µW, 122.8 µA [A9]. Per block, at the supply: BLK-npu 152.4 µW (10 inferences per second: datapath 100.2 and static 51.1, the weight reads under BLK-nvm; 1.1 µW of buffer leakage); BLK-io 72 µW (the 800 kHz PDM clock pin); BLK-aon 64.5 µW (RC oscillator 51.8, RTC 2.7, buck quiescent 10); BLK-sram 33.9 µW (leakage of 128 KB); BLK-afe 19.9 µW (17.6 dynamic, 2.3 leakage); BLK-nvm 13.9 µW (weight reads 8.0, standby 5.9); BLK-sys-bus and BLK-periph about 12.4 µW of logic leakage together, with the NPU's and front end's logic. The shares add to 369 µW; the derivation rounds the core-rail leakage of 47.2 µW to 47 µW. Application core, secure domain and radio are off (`power-intent.md`).

## 8. Listening exit latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Keyword to application | Listening exit latency (production) | 50 [S1] | µs | 10% [S1] | — | REQ-PWR-003 |
| BLK-npu | Listening exit latency (production) | 2 [S1] | µs | 0 | Keyword to application | REQ-PWR-003 |
| BLK-aon | Listening exit latency (production) | 31 [S1] | µs | 0 | Keyword to application | REQ-PWR-003, REQ-PWR-004 |
| BLK-app-core | Listening exit latency (production) | 8 [S1] | µs | 0 | Keyword to application | REQ-PWR-003 |

Arithmetic: the S3 leaves map onto the blocks that now carry them [S1]: NPU.DETECT to kws_wake_o (BLK-npu), the sequencer's power-up of PD_CORE with its 15 µs ramp, reset release and isolation release (BLK-aon; the RC oscillator already runs in Listening), and the core's context restore and read of `DET_RESULT` (BLK-app-core); 41 µs of 45 µs available.

## 9. Sleep exit latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Wake from sleep | Sleep exit latency (production) | 40 [S1] | µs | 10% [S1] | — | REQ-PWR-004 |
| BLK-aon | Sleep exit latency (production) | 25 [S1] | µs | 0 | Wake from sleep | REQ-PWR-004 |
| BLK-app-core | Sleep exit latency (production) | 6 [S1] | µs | 0 | Wake from sleep | REQ-PWR-004 |

Arithmetic: PMU ramp 15 µs and RC-oscillator restart 10 µs in BLK-aon, context restore 6 µs in BLK-app-core [S1]; 31 µs of 36 µs available. The secure domain's warm restore (about 79 µs, ADR-0012) runs in parallel and is not on this path: the application core needs it only for a radio event, which waits for the 32 MHz crystal anyway.

## 10. Retention power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Sleep state | Retention power (production) | 3.0 [S1] | µW | 10% [S1] | — | REQ-PWR-004 |
| BLK-sram | Retention power (production) | 1.2 [S1] | µW | 0 | Sleep state | REQ-PWR-004, REQ-MEM-004 |
| BLK-aon | Retention power (production) | 1.5 [S1] | µW | 0 | Sleep state | REQ-PWR-004, REQ-CLK-002 |

Arithmetic: BLK-aon carries the RTC and 32.768 kHz oscillator (0.6 µW), the wake logic (0.45 µW) and the PMU quiescent current (0.45 µW) of the S3 sleep tree [S1]; 2.7 µW of 2.7 µW available, no headroom, as in S3. The IO-retention latches of BLK-io hold static levels and are inside the S3 always-on leaf.

## 11. Radio currents (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Bluetooth LE 1M receive | RX current (production) | 3.5 [S1] | mA | 5% [S1] | — | REQ-PWR-005 |
| BLK-radio | RX current (production) | 3.2 [S1] | mA | 0 | Bluetooth LE 1M receive | REQ-PWR-005, REQ-IF-001 |
| BLK-aon | RX current (production) | 0.1 [S1] | mA | 0 | Bluetooth LE 1M receive | REQ-PWR-005 |
| Transmit at 0 dBm | TX current (production) | 4.7 [S1] | mA | 5% [S1] | — | REQ-PWR-006 |
| BLK-radio | TX current (production) | 3.8 [S1] | mA | 0 | Transmit at 0 dBm | REQ-PWR-006, REQ-IF-003 |
| BLK-aon | TX current (production) | 0.4 [S1] | mA | 0 | Transmit at 0 dBm | REQ-PWR-006 |

Arithmetic: BLK-radio carries the RF front end 1.6, synthesizer 0.9, ADC and demodulator 0.5 and baseband 0.2 mA of the S3 RX tree (3.2 mA) and the amplifier 2.4, synthesizer 0.9, modulator 0.3 and baseband 0.2 mA of the TX tree (3.8 mA); BLK-aon the PMU overhead [S1]. RX 3.3 of 3.325 mA and TX 4.2 of 4.465 mA available. The vendor's figures replace these when the radio IP is chosen (RISK-009).

The crypto engines have no S3 root of their own: their energy per operation is in the S4 model (`perf/arch.toml`, `[[point.engine]]`), and in every S3 state they run in they sit under the Run or radio roots as clock-gated logic between operations.

## 12. Roll-up

Output of `budget_rollup.py` on 2026-12-17 (pasted unedited):

```text
PPA budget roll-up: docs/architecture-and-plan/micro-architecture/block-budget.md
Area (pilot) [µm²]
  ✓ Pilot tile, 2x2: allocated 34563 of 43286.4 available (budget 72144, margin 28857.6), headroom 8723.4
Power (pilot) [mW]
  ✓ Pilot tile, 2x2: allocated 3.6 of 4 available (budget 5, margin 1), headroom 0.4
Area (production) [mm²]
  ✓ SIM-1 die: allocated 4.446 of 4.5 available (budget 5, margin 0.5), headroom 0.054
Power (production) [mW]
  ✓ SIM-1 run at 64 MHz: allocated 5.4 of 5.472 available (budget 5.76, margin 0.288), headroom 0.072
Keyword-spotting energy (production) [µJ]
  ✓ WL-01 inference: allocated 48 of 54 available (budget 60, margin 6), headroom 6
Anomaly-detection energy (production) [µJ]
  ✓ WL-04 inference: allocated 37 of 40.5 available (budget 45, margin 4.5), headroom 3.5
Listening power (production) [µW]
  ✓ Always-on listening: allocated 575 of 810 available (budget 900, margin 90), headroom 235
Listening exit latency (production) [µs]
  ✓ Keyword to application: allocated 41 of 45 available (budget 50, margin 5), headroom 4
Sleep exit latency (production) [µs]
  ✓ Wake from sleep: allocated 31 of 36 available (budget 40, margin 4), headroom 5
Retention power (production) [µW]
  ✓ Sleep state: allocated 2.7 of 2.7 available (budget 3, margin 0.3), headroom 0
RX current (production) [mA]
  ✓ Bluetooth LE 1M receive: allocated 3.3 of 3.325 available (budget 3.5, margin 0.175), headroom 0.025
TX current (production) [mA]
  ✓ Transmit at 0 dBm: allocated 4.2 of 4.465 available (budget 4.7, margin 0.235), headroom 0.265
Result: PASS (0 errors, 0 warnings)
```

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET): the roots, margins and leaves repeated here.
- [S2] `npu-perf sweep` run RUN-66408c2f42, design point DP-02: 16 MACs × 420 µm² plus a 4 KB buffer × 5,000 µm² plus 0.018 mm² of sequencer, requantisation, pooling, keyword decision and weight DMA = 0.0447 mm² (`design-space.md`), rounded up to 0.045 mm².
- [S3] lowRISC, OpenTitan AES theory of operation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/aes/doc/theory_of_operation.md, source pack `opentitan-aes` (about 136 kGE with masking), accessed 2026-12-16.

## Assumptions

- [A1] Production blocks are not on the 2x2 pilot (ADR-0001).
- [A2] The S3 leaf "PMU, ADC and oscillators" (0.5 mm²) is split into BLK-aon 0.42 mm² and the ADC's 0.08 mm² moved to BLK-periph; BLK-aon adds 0.001 mm² for the watchdog, the power sequencer and the secure always-on registers (about 1.4 kGE at 0.7 µm² per gate). The S3 leaf "bus, DMA and peripherals" (0.15 mm²) is split into BLK-sys-bus 0.05 and BLK-periph 0.10 mm²; the PDM interface left BLK-periph for BLK-afe and the two timers joined it, a net change below the rounding.
- [A3] BLK-sec-core: an Ibex-small-class core of about 27 kGE at 0.7 µm² per gate (0.019 mm²), 16 KB of SRAM at the S3 density of 3,516 µm² per KB (0.056 mm²), a 16 KB boot ROM (0.016 mm²) and the mailbox, system-side bridge and secure bus (0.009 mm²).
- [A4] BLK-crypto: masked AES about 136 kGE [S3] (0.095 mm² at 0.7 µm² per gate) with GHASH, a 32-bit digit-serial GF(2^128) multiplier of about 7 kGE (0.005 mm²); SHA-2 and HMAC about 30 kGE (0.021 mm²); big-number engine about 120 kGE of logic plus 8 KB of instruction and data memory (0.124 mm²); TRNG about 20 kGE (0.014 mm²); bridge and key select 0.001 mm²: 0.260 mm². The engine sizes other than AES are estimates without a pinned source.
- [A5] BLK-otp-lc: a 4 Kbit OTP macro with its read and programming controller and the lifecycle logic, 0.04 mm²; BLK-debug: cJTAG transport and debug module, 0.01 mm²; estimates.
- [A6] BLK-afe: 8,900 bytes of RAM (`architecture-spec.md`) at 3,516 µm² per KB (0.031 mm²), about 0.9 KB of ROM (twiddles and logarithm table, 0.001 mm²) and about 35 kGE of logic (complex multiplier, CIC, half-band FIR, square root, logarithm, DCT multiply-add, DMA and registers) at 0.7 µm² per gate (0.0245 mm²): 0.056 mm², budgeted at 0.06 mm² (ADR-0010).
- [A7] Keyword-spotting budgets: the S3 tree's 42 µJ of leaves regrouped by block, with no CPU share (the core is off in the loop) and the buck loss on BLK-aon. The model terms are the S4 constants (`design-space.md`: 1.6 pJ per operation, 25 pJ per NVM byte, 1.5 mW static, buck efficiency 0.85) applied to the WL-01 operator table of `perf/model.toml`.
- [A8] Anomaly-detection budgets: the S3 tree's 30 µJ of leaves regrouped by block, the CPU's feature preparation and driver on BLK-app-core; model terms as in A7 on the WL-04 operator table.
- [A9] Listening budgets: each block's share of the WL-07 derivation in `performance-model.md`, at the supply, rounded up with room for the S6 estimates; 235 µW of the 810 µW available stay unallocated as a reserve for RISK-017's pessimistic corner.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First block budget: pilot area and power, production area, run power and retention power trees over the 16 blocks |
| 0.2 | 2026-12-17 | rtl-designer | Rework after the independent review: zero-area pilot rows of production blocks removed; BLK-afe added and the production area at 4.446 mm², the same as the S4 model (RUN-66408c2f42) with the secure-domain growth recorded in ADR-0012; new trees for keyword-spotting and anomaly-detection energy, listening power, listening and sleep exit latency and the radio currents, so BLK-npu, BLK-afe, BLK-radio and BLK-aon have power or energy budgets against the S3 roots; cell-area basis stated |
