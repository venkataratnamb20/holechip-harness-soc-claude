# SIM-1 block budget

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-BLOCK-BUDGET | 0.1 | Draft | 2026-12-16 | rtl-designer |

Each root repeats a row of the frozen S3 PPA budget [S1] with the same budget and margin; the children are the `BLK-` blocks of the architecture spec. The pilot trees cover the 2x2 tile, the production trees the 5.0 mm² die.

## 1. Area (pilot)

The harness requires an `Area (pilot)` row for every block when the project has a shuttle pilot. The 13 production blocks are not on the pilot tile, so their pilot area is 0 [A1].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile, 2x2 | Area (pilot) | 72144 [S1] | µm² | 40% [S1] | — | REQ-AREA-001 |
| BLK-pilot-mac | Area (pilot) | 19924 [S1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001, REQ-PERF-007, REQ-MEM-006 |
| BLK-pilot-aes | Area (pilot) | 9009 [S1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001, REQ-PERF-008 |
| BLK-pilot-hostif | Area (pilot) | 5630 [S1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001, REQ-IF-010 |
| BLK-app-core | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |
| BLK-sec-core | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |
| BLK-crypto | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |
| BLK-otp-lc | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |
| BLK-npu | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |
| BLK-nvm | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |
| BLK-sram | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |
| BLK-sys-bus | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |
| BLK-periph | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |
| BLK-radio | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |
| BLK-aon | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |
| BLK-debug | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |
| BLK-io | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001 |

Arithmetic: BLK-pilot-mac = MAC slice 9,009 + requantise and control 5,630 + buffer 5,285 µm² of the S3 leaves [S1]; the three pilot blocks sum to 34,563 µm² against 43,286 µm² available after the 40 % placement margin, 8,723 µm² of headroom [S1].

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
| BLK-aon | Area (production) | 0.42 [S1] [A2] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-PWR-012 |
| BLK-periph | Area (production) | 0.18 [S1] [A2] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-IF-007, REQ-IF-008 |
| BLK-sys-bus | Area (production) | 0.05 [S1] [A2] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-IF-008 |
| BLK-app-core | Area (production) | 0.03 [S1] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-PERF-009 |
| BLK-npu | Area (production) | 0.041 [S2] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-PERF-003 |
| BLK-sec-core | Area (production) | 0.10 [A3] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-MEM-005 |
| BLK-crypto | Area (production) | 0.26 [S3] [A4] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-SEC-004, REQ-SEC-006 |
| BLK-otp-lc | Area (production) | 0.04 [A5] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-MEM-005 |
| BLK-debug | Area (production) | 0.01 [A5] | mm² | 0 | SIM-1 die | REQ-AREA-002 |
| BLK-io | Area (production) | 0.40 [S1] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-PKG-001 |

Arithmetic: the 13 blocks sum to 4.381 mm² against 4.5 mm² available after the 10 % margin, 0.119 mm² of headroom. The secure domain (BLK-sec-core, BLK-crypto, BLK-otp-lc) takes 0.40 mm², 0.15 mm² more than the single 0.25 mm² S3 leaf [S1], mostly the masked AES and the big-number engine [S3][A4]; the S3 headroom of 0.27 mm² [S1] absorbs it. The S4 model put the die at 4.221 mm² (RUN-82124d5b61, KPI-08); on this S5 split KPI-08's margin would be 12.4 % instead of 15.6 %, still above the G3 margin; RISK-018 tracks it.

## 4. Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SIM-1 run at 64 MHz | Power (production) | 5.76 [S1] | mW | 5% [S1] | — | REQ-PWR-009 |
| BLK-nvm | Power (production) | 2.4 [S1] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |
| BLK-app-core | Power (production) | 1.8 [S1] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |
| BLK-sram | Power (production) | 0.5 [S1] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |
| BLK-sys-bus | Power (production) | 0.4 [S1] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |
| BLK-aon | Power (production) | 0.3 [S1] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |

Arithmetic: NVM fetch, core, SRAM, bus and clock tree, and PMU overhead of the S3 run tree [S1] map one to one onto the blocks; 5.4 mW of 5.472 mW available.

## 5. Retention power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Sleep state | Retention power (production) | 3.0 [S1] | µW | 10% [S1] | — | REQ-PWR-004 |
| BLK-sram | Retention power (production) | 1.2 [S1] | µW | 0 | Sleep state | REQ-PWR-004, REQ-MEM-004 |
| BLK-aon | Retention power (production) | 1.5 [S1] | µW | 0 | Sleep state | REQ-PWR-004, REQ-CLK-002 |

Arithmetic: BLK-aon carries the RTC and 32.768 kHz oscillator (0.6 µW), the wake logic (0.45 µW) and the PMU quiescent current (0.45 µW) of the S3 sleep tree [S1]; 2.7 µW of 2.7 µW available, no headroom, as in S3.

## 6. Roll-up

Output of `budget_rollup.py` on 2026-12-16 (pasted unedited):

```text
PPA budget roll-up: docs/architecture-and-plan/micro-architecture/block-budget.md
Area (pilot) [µm²]
  ✓ Pilot tile, 2x2: allocated 34563 of 43286.4 available (budget 72144, margin 28857.6), headroom 8723.4
Power (pilot) [mW]
  ✓ Pilot tile, 2x2: allocated 3.6 of 4 available (budget 5, margin 1), headroom 0.4
Area (production) [mm²]
  ✓ SIM-1 die: allocated 4.381 of 4.5 available (budget 5, margin 0.5), headroom 0.119
Power (production) [mW]
  ✓ SIM-1 run at 64 MHz: allocated 5.4 of 5.472 available (budget 5.76, margin 0.288), headroom 0.072
Retention power (production) [µW]
  ✓ Sleep state: allocated 2.7 of 2.7 available (budget 3, margin 0.3), headroom 0
Result: PASS (0 errors, 0 warnings)
```

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET): the roots, margins and leaves repeated here.
- [S2] `npu-perf sweep` run RUN-92c7ddcbfb, design point DP-02: 16 MACs × 420 µm² plus a 4 KB buffer × 5,000 µm² = 0.0267 mm², plus 0.014 mm² of engine control from `design-space.md` (its A3).
- [S3] lowRISC, OpenTitan AES theory of operation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/aes/doc/theory_of_operation.md, source pack `opentitan-aes` (about 136 kGE with masking), accessed 2026-12-16.

## Assumptions

- [A1] Production blocks are not on the 2x2 pilot (ADR-0001); their pilot area is zero.
- [A2] The S3 leaf "PMU, ADC and oscillators" (0.5 mm²) is split into BLK-aon 0.42 mm² and the ADC's 0.08 mm² moved to BLK-periph; the S3 leaf "bus, DMA and peripherals" (0.15 mm²) is split into BLK-sys-bus 0.05 and BLK-periph 0.10 mm².
- [A3] BLK-sec-core: an Ibex-small-class core of about 27 kGE at 0.7 µm² per gate (0.019 mm²), 16 KB of SRAM at the S3 density of 3,516 µm² per KB (0.056 mm²), a 16 KB boot ROM (0.016 mm²) and the mailbox and secure bus (0.009 mm²).
- [A4] BLK-crypto: masked AES about 136 kGE [S3] (0.095 mm² at 0.7 µm² per gate), SHA-2 and HMAC about 30 kGE (0.021 mm²), big-number engine about 120 kGE of logic plus 8 KB of instruction and data memory (0.124 mm²), TRNG about 20 kGE (0.014 mm²); 0.254 mm², rounded up to 0.26 mm². The engine sizes other than AES are estimates without a pinned source.
- [A5] BLK-otp-lc: a 4 Kbit OTP macro with its controller and the lifecycle logic, 0.04 mm²; BLK-debug: cJTAG transport and debug module, 0.01 mm²; estimates.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First block budget: pilot area and power, production area, run power and retention power trees over the 16 blocks |
