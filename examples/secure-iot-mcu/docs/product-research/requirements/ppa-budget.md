# PPA budget: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-PPA-BUDGET | 1.0 | Approved | 2026-12-14 | chief-architect |

**Product:** SIM-1 (production die, both SKUs) and its fixed 2x2-tile pilot.
**Inputs:** `docs/product-research/requirements/srs.md` (version 0.2), `docs/product-research/concept/workload-catalogue.md`, `docs/product-research/concept/nre-cost-model.md`, ADR-0001.

## 1. How to read this budget

- Each `Metric` value is one budget tree, written `<Quantity> (<scope>)`, scope `pilot` or `production`.
- Budgets are additive caps: area, power, energy per inference, current, latency of serial steps and memory capacity. At every parent: children sum ≤ parent budget − parent margin.
- `Margin` is reserve held at that level (absolute in the unit, or a percentage of the row's own budget).
- The production trees are estimates for a 40 nm ultra-low-power node with RF and embedded NVM that the program has not quoted yet; their leaves are `Low` confidence until S4 and foundry data replace them. The pilot area tree rests on Sky130 library data and the Tiny Tapeout template.

## 2. Pilot tile budgets

**Tile fit.** The pilot is a SkyWater Sky130 design on Tiny Tapeout TTSKY27a, and the state's `tile` is fixed at 2x2 by the product owner. One tile is about 167 × 108 µm [S1], so the 2x2 root is 4 × 167 × 108 = 72,144 µm² [S1][A1]. The root margin of 40% [A2] is the 60% placement utilisation of ADR-0001, so the leaves (standard-cell area) must stay below 43,286 µm² [S1][A1][A2]. The full wish of S1 (27,764 GE, 104,215 µm² [S2][A3]) did not fit; the fit plan of ADR-0001 (cut the buffer to 32 bytes, scale to 4 MAC lanes, host-driven sequencer) closes the gap with 8,723 µm² of headroom [S1][S2][A1][A2][A3].

### Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile, 2x2 | Area (pilot) | 72144 [S1] [A1] | µm² | 40% [A2] | — | REQ-AREA-001 |
| NPU MAC slice, 4 INT8 lanes | Area (pilot) | 9009 [S2] [A3] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001, REQ-PERF-007 |
| Requantise and control registers | Area (pilot) | 5630 [S2] [A3] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001, REQ-NUM-001 |
| On-tile buffer, 32 bytes | Area (pilot) | 5285 [S2] [A3] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001, REQ-MEM-006 |
| AES-128 core, 8-bit serial | Area (pilot) | 9009 [S2] [S3] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001, REQ-PERF-008 |
| Host interface and test mux | Area (pilot) | 5630 [S2] [A3] | µm² | 0 | Pilot tile, 2x2 | REQ-AREA-001, REQ-IF-010, REQ-DBG-002 |

**Cross-check.** Tiny Tapeout's rule of thumb is about 320 flip-flops per tile, fewer with logic [S4]. The selected design holds about 704 flip-flops (256 in the buffer, 128 in the accumulators, about 256 of AES state and key inside the 2,400 GE core, about 64 in the host interface) [A3], about 2.2 tiles' worth by that rule [S4][A3], leaving about 1.8 tiles for the remaining logic. The GE estimate fits; the rule of thumb says the fit is tight. RISK-007 stays open until synthesis; the fallback is latches for the AES key or a 16-byte buffer (ADR-0001).

### Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile, 2x2 | Power (pilot) | 5 [A4] | mW | 20% [A2] | — | REQ-PWR-011 |
| NPU MAC slice, 4 INT8 lanes | Power (pilot) | 1.2 [A4] | mW | 0 | Pilot tile, 2x2 | REQ-PWR-011 |
| AES-128 core, 8-bit serial | Power (pilot) | 0.8 [A4] | mW | 0 | Pilot tile, 2x2 | REQ-PWR-011 |
| On-tile buffer, 32 bytes | Power (pilot) | 0.6 [A4] | mW | 0 | Pilot tile, 2x2 | REQ-PWR-011 |
| Requantise and control registers | Power (pilot) | 0.5 [A4] | mW | 0 | Pilot tile, 2x2 | REQ-PWR-011 |
| Host interface and test mux | Power (pilot) | 0.5 [A4] | mW | 0 | Pilot tile, 2x2 | REQ-PWR-011 |

### SRAM capacity (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile, 2x2 | SRAM capacity (pilot) | 32 [A3] | B | 0 | — | REQ-MEM-006 |
| Weight and activation buffer, flip-flops | SRAM capacity (pilot) | 32 [A3] | B | 0 | Pilot tile, 2x2 | REQ-MEM-006 |

### Layer latency (pilot)

Serial steps of one WL-15 pointwise layer at 25 MHz [A5].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile, 2x2 | Layer latency (pilot) | 10 [A5] | ms | 20% [A2] | — | REQ-PERF-011 |
| MAC compute, 128,000 cycles | Layer latency (pilot) | 5.12 [A5] | ms | 0 | Pilot tile, 2x2 | REQ-PERF-011 |
| Byte streaming over the pins, 20,096 transfers | Layer latency (pilot) | 0.8 [A5] | ms | 0 | Pilot tile, 2x2 | REQ-PERF-011, REQ-IF-010 |
| Host command overhead | Layer latency (pilot) | 1 [A5] | ms | 0 | Pilot tile, 2x2 | REQ-PERF-011 |

## 3. Production budgets

### Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SIM-1 die | Area (production) | 5.0 [A6] | mm² | 10% [A2] | — | REQ-AREA-002 |
| Embedded NVM, 1 MB | Area (production) | 1.2 [A7] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-MEM-001 |
| Radio (RF, PHY, link layer) | Area (production) | 1.2 [A7] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-IF-001 |
| Application SRAM, 128 KB | Area (production) | 0.45 [A7] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-MEM-002 |
| PMU, ADC and oscillators | Area (production) | 0.5 [A7] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-IF-007 |
| Secure subsystem (core, 16 KB SRAM, OTP, crypto) | Area (production) | 0.25 [A7] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-MEM-005 |
| NPU, 16 INT8 MACs | Area (production) | 0.05 [A7] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-PERF-003 |
| Application core, RV32IMC | Area (production) | 0.03 [A7] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-PERF-009 |
| Bus, DMA and peripherals | Area (production) | 0.15 [A7] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-IF-008 |
| IO ring and seal ring | Area (production) | 0.4 [A7] | mm² | 0 | SIM-1 die | REQ-AREA-002, REQ-PKG-001 |

### Power (production)

Active state with the application core running from NVM at 64 MHz: 30 µA/MHz × 64 MHz × 3.0 V = 5.76 mW [A8].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SIM-1 run at 64 MHz | Power (production) | 5.76 [A8] | mW | 5% [A2] | — | REQ-PWR-009 |
| NVM instruction fetch | Power (production) | 2.4 [A8] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |
| Application core | Power (production) | 1.8 [A8] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |
| SRAM | Power (production) | 0.5 [A8] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |
| Bus and clock tree | Power (production) | 0.4 [A8] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |
| PMU overhead | Power (production) | 0.3 [A8] | mW | 0 | SIM-1 run at 64 MHz | REQ-PWR-009 |

### Keyword-spotting energy (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 inference | Keyword-spotting energy (production) | 60 [A9] | µJ | 10% [A2] | — | REQ-PWR-001 |
| NPU datapath | Keyword-spotting energy (production) | 16 [A9] | µJ | 0 | WL-01 inference | REQ-PWR-001, REQ-PERF-003 |
| SRAM activation traffic | Keyword-spotting energy (production) | 10 [A9] | µJ | 0 | WL-01 inference | REQ-PWR-001 |
| NVM weight reads | Keyword-spotting energy (production) | 5 [A9] | µJ | 0 | WL-01 inference | REQ-PWR-001, REQ-MEM-003 |
| CPU and bus during the inference | Keyword-spotting energy (production) | 8 [A9] | µJ | 0 | WL-01 inference | REQ-PWR-001 |
| Leakage and clocks | Keyword-spotting energy (production) | 3 [A9] | µJ | 0 | WL-01 inference | REQ-PWR-001 |

### Anomaly-detection energy (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-04 inference | Anomaly-detection energy (production) | 45 [A9] | µJ | 10% [A2] | — | REQ-PWR-002 |
| NVM weight reads, about 264 KB | Anomaly-detection energy (production) | 13 [A9] | µJ | 0 | WL-04 inference | REQ-PWR-002, REQ-MEM-003 |
| Feature preparation | Anomaly-detection energy (production) | 5 [A9] | µJ | 0 | WL-04 inference | REQ-PWR-002 |
| CPU and bus during the inference | Anomaly-detection energy (production) | 5 [A9] | µJ | 0 | WL-04 inference | REQ-PWR-002 |
| SRAM activation traffic | Anomaly-detection energy (production) | 3 [A9] | µJ | 0 | WL-04 inference | REQ-PWR-002 |
| NPU datapath | Anomaly-detection energy (production) | 2 [A9] | µJ | 0 | WL-04 inference | REQ-PWR-002 |
| Leakage and clocks | Anomaly-detection energy (production) | 2 [A9] | µJ | 0 | WL-04 inference | REQ-PWR-002 |

### Listening power (production)

Always-on keyword listening at 10 inferences per second; root = 300 µA × 3.0 V [A10].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Always-on listening | Listening power (production) | 900 [A10] | µW | 10% [A2] | — | REQ-PWR-003 |
| Keyword inferences, 10 per second | Listening power (production) | 600 [A10] | µW | 0 | Always-on listening | REQ-PWR-003, REQ-PWR-001 |
| PDM front end and feature extraction | Listening power (production) | 150 [A10] | µW | 0 | Always-on listening | REQ-PWR-003, REQ-IF-006 |
| Sleep floor | Listening power (production) | 3 [A10] | µW | 0 | Always-on listening | REQ-PWR-003, REQ-PWR-004 |

### Retention power (production)

Sleep with the RTC running and 16 KB retained; root = 1.0 µA × 3.0 V [A11].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Sleep state | Retention power (production) | 3.0 [A11] | µW | 10% [A2] | — | REQ-PWR-004 |
| Retained SRAM, 16 KB | Retention power (production) | 1.2 [A11] | µW | 0 | Sleep state | REQ-PWR-004, REQ-MEM-004 |
| RTC and 32.768 kHz oscillator | Retention power (production) | 0.6 [A11] | µW | 0 | Sleep state | REQ-PWR-004, REQ-CLK-002 |
| Always-on domain and wake logic | Retention power (production) | 0.45 [A11] | µW | 0 | Sleep state | REQ-PWR-004 |
| PMU quiescent | Retention power (production) | 0.45 [A11] | µW | 0 | Sleep state | REQ-PWR-004 |

### Idle power (production)

Off state with no retention and pin wake-up; root = 0.2 µA × 3.0 V [A11].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Off state | Idle power (production) | 0.6 [A11] | µW | 10% [A2] | — | REQ-PWR-010 |
| PMU and pin-wake comparator | Idle power (production) | 0.3 [A11] | µW | 0 | Off state | REQ-PWR-010 |
| Leakage of switched-off domains | Idle power (production) | 0.2 [A11] | µW | 0 | Off state | REQ-PWR-010 |

### RX current (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Bluetooth LE 1M receive | RX current (production) | 3.5 [A12] | mA | 5% [A2] | — | REQ-PWR-005 |
| RF front end (LNA, mixer) | RX current (production) | 1.6 [A12] | mA | 0 | Bluetooth LE 1M receive | REQ-PWR-005 |
| Synthesizer | RX current (production) | 0.9 [A12] | mA | 0 | Bluetooth LE 1M receive | REQ-PWR-005, REQ-CLK-001 |
| ADC and demodulator | RX current (production) | 0.5 [A12] | mA | 0 | Bluetooth LE 1M receive | REQ-PWR-005 |
| Baseband and link layer | RX current (production) | 0.2 [A12] | mA | 0 | Bluetooth LE 1M receive | REQ-PWR-005, REQ-IF-001 |
| PMU overhead | RX current (production) | 0.1 [A12] | mA | 0 | Bluetooth LE 1M receive | REQ-PWR-005 |

### TX current (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Transmit at 0 dBm | TX current (production) | 4.7 [A12] | mA | 5% [A2] | — | REQ-PWR-006 |
| Power amplifier | TX current (production) | 2.4 [A12] | mA | 0 | Transmit at 0 dBm | REQ-PWR-006, REQ-IF-003 |
| Synthesizer | TX current (production) | 0.9 [A12] | mA | 0 | Transmit at 0 dBm | REQ-PWR-006, REQ-CLK-001 |
| PMU overhead | TX current (production) | 0.4 [A12] | mA | 0 | Transmit at 0 dBm | REQ-PWR-006 |
| Modulator | TX current (production) | 0.3 [A12] | mA | 0 | Transmit at 0 dBm | REQ-PWR-006 |
| Baseband and link layer | TX current (production) | 0.2 [A12] | mA | 0 | Transmit at 0 dBm | REQ-PWR-006, REQ-IF-001 |

### SRAM capacity (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Application SRAM | SRAM capacity (production) | 128 [A13] | KiB | 10% [A2] | — | REQ-MEM-002, REQ-MEM-007 |
| Radio stacks (Bluetooth LE and Thread) | SRAM capacity (production) | 48 [A13] | KiB | 0 | Application SRAM | REQ-MEM-002 |
| RTOS and application | SRAM capacity (production) | 28 [A13] | KiB | 0 | Application SRAM | REQ-MEM-002 |
| ML activations and feature buffers | SRAM capacity (production) | 20 [A13] | KiB | 0 | Application SRAM | REQ-MEM-002, REQ-PERF-001 |
| Packet buffers | SRAM capacity (production) | 12 [A13] | KiB | 0 | Application SRAM | REQ-MEM-002 |

The 16 KB retained in sleep (REQ-MEM-004) is a bank inside this SRAM holding the radio-stack and RTOS state [A13].

### Secure SRAM capacity (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Secure-core private SRAM | Secure SRAM capacity (production) | 16 [A14] | KiB | 0 | — | REQ-MEM-005 |
| Secure firmware data and stack | Secure SRAM capacity (production) | 10 [A14] | KiB | 0 | Secure-core private SRAM | REQ-MEM-005 |
| Crypto buffers | Secure SRAM capacity (production) | 4 [A14] | KiB | 0 | Secure-core private SRAM | REQ-MEM-005, REQ-SEC-004 |
| Key cache | Secure SRAM capacity (production) | 2 [A14] | KiB | 0 | Secure-core private SRAM | REQ-MEM-005, REQ-SEC-003 |

### NVM capacity (production)

Consumer-SKU reference image (WL-13); the industrial image (WL-14) is about 770 KiB [A15].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Embedded NVM | NVM capacity (production) | 1024 [A15] | KiB | 10% [A2] | — | REQ-MEM-001, REQ-MEM-007 |
| Bluetooth LE host and controller | NVM capacity (production) | 250 [A15] | KiB | 0 | Embedded NVM | REQ-MEM-001 |
| OpenThread end device | NVM capacity (production) | 250 [A15] | KiB | 0 | Embedded NVM | REQ-MEM-001 |
| RTOS and application | NVM capacity (production) | 150 [A15] | KiB | 0 | Embedded NVM | REQ-MEM-001 |
| Secure firmware | NVM capacity (production) | 100 [A15] | KiB | 0 | Embedded NVM | REQ-MEM-001, REQ-SEC-001 |
| Keyword-spotting model | NVM capacity (production) | 52.5 [S5] | KiB | 0 | Embedded NVM | REQ-MEM-001, REQ-PERF-001 |

### Sleep entry latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Enter sleep | Sleep entry latency (production) | 20 [A16] | µs | 10% [A2] | — | REQ-PWR-004 |
| Save context | Sleep entry latency (production) | 5 [A16] | µs | 0 | Enter sleep | REQ-PWR-004 |
| Gate clocks and power domains | Sleep entry latency (production) | 5 [A16] | µs | 0 | Enter sleep | REQ-PWR-004 |
| PMU to low-power mode | Sleep entry latency (production) | 6 [A16] | µs | 0 | Enter sleep | REQ-PWR-004 |

### Sleep exit latency (production)

To the first instruction on the 64 MHz RC clock; the 32 MHz crystal for the radio starts in parallel [A16].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Wake from sleep | Sleep exit latency (production) | 40 [A16] | µs | 10% [A2] | — | REQ-PWR-004 |
| PMU ramp | Sleep exit latency (production) | 15 [A16] | µs | 0 | Wake from sleep | REQ-PWR-004 |
| RC oscillator restart | Sleep exit latency (production) | 10 [A16] | µs | 0 | Wake from sleep | REQ-PWR-004 |
| Restore context | Sleep exit latency (production) | 6 [A16] | µs | 0 | Wake from sleep | REQ-PWR-004 |

### Listening exit latency (production)

From a detected keyword to the application core running.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Keyword to application | Listening exit latency (production) | 50 [A16] | µs | 10% [A2] | — | REQ-PWR-003 |
| NPU result interrupt | Listening exit latency (production) | 2 [A16] | µs | 0 | Keyword to application | REQ-PWR-003 |
| Wake the application core | Listening exit latency (production) | 31 [A16] | µs | 0 | Keyword to application | REQ-PWR-003, REQ-PWR-004 |
| Hand the result to the application | Listening exit latency (production) | 8 [A16] | µs | 0 | Keyword to application | REQ-PWR-003 |

### Off entry latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Enter off | Off entry latency (production) | 10 [A16] | µs | 10% [A2] | — | REQ-PWR-010 |
| Store wake configuration and cut supplies | Off entry latency (production) | 8 [A16] | µs | 0 | Enter off | REQ-PWR-010 |

### Off exit latency (production)

From a wake pin to the verified application running: a full secure boot [A16].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Wake from off | Off exit latency (production) | 60 [A16] | ms | 10% [A2] | — | REQ-PWR-010, REQ-PERF-004 |
| Power-on reset and PMU ramp | Off exit latency (production) | 2 [A16] | ms | 0 | Wake from off | REQ-PWR-010 |
| Boot ROM and lifecycle checks | Off exit latency (production) | 4 [A16] | ms | 0 | Wake from off | REQ-PERF-004, REQ-SEC-001 |
| SHA-256 of the 512 KB image | Off exit latency (production) | 16 [A16] | ms | 0 | Wake from off | REQ-PERF-004, REQ-SEC-005 |
| ECDSA P-256 verify | Off exit latency (production) | 12 [A16] | ms | 0 | Wake from off | REQ-PERF-004, REQ-SEC-006 |
| Application initialisation | Off exit latency (production) | 10 [A16] | ms | 0 | Wake from off | REQ-PERF-004 |

## 4. Technology anchors

| Anchor | Value | Use | Source |
| --- | --- | --- | --- |
| Sky130 NAND2 (`sky130_fd_sc_hd__nand2_1`) | 3.7536 µm² per gate equivalent | Pilot logic area = GE × 3.7536 µm² | [S2] |
| Tiny Tapeout Sky130 tile | about 167 × 108 µm | Pilot area root | [S1] |
| Tiny Tapeout flip-flops per tile | about 320, fewer with logic | Pilot fit cross-check | [S4] |
| Compact AES-128 encryption | about 2,400 gates | Pilot AES leaf | [S3] |
| Pilot placement utilisation | 60% | Pilot root margin | [A2] |
| 40 nm ULP standard cells, SRAM bit cell, embedded NVM and radio areas | not found in a public source in this round | Production area leaves | [A7] |

The production die is core-limited: a QFN40 needs about 40 pads, and even at a pad pitch of about 60 µm [A7] the pad ring sets an edge of under 1 mm [A7], far smaller than the core of about 2 mm per side [A7].

## 5. Roll-up summary

Output of `budget_rollup.py` (pasted unedited):

```text
PPA budget roll-up: docs/product-research/requirements/ppa-budget.md
Area (pilot) [µm²]
  ✓ Pilot tile, 2x2: allocated 34563 of 43286.4 available (budget 72144, margin 28857.6), headroom 8723.4
Power (pilot) [mW]
  ✓ Pilot tile, 2x2: allocated 3.6 of 4 available (budget 5, margin 1), headroom 0.4
SRAM capacity (pilot) [B]
  ✓ Pilot tile, 2x2: allocated 32 of 32 available (budget 32, margin 0), headroom 0
Layer latency (pilot) [ms]
  ✓ Pilot tile, 2x2: allocated 6.92 of 8 available (budget 10, margin 2), headroom 1.08
Area (production) [mm²]
  ✓ SIM-1 die: allocated 4.23 of 4.5 available (budget 5, margin 0.5), headroom 0.27
Power (production) [mW]
  ✓ SIM-1 run at 64 MHz: allocated 5.4 of 5.472 available (budget 5.76, margin 0.288), headroom 0.072
Keyword-spotting energy (production) [µJ]
  ✓ WL-01 inference: allocated 42 of 54 available (budget 60, margin 6), headroom 12
Anomaly-detection energy (production) [µJ]
  ✓ WL-04 inference: allocated 30 of 40.5 available (budget 45, margin 4.5), headroom 10.5
Listening power (production) [µW]
  ✓ Always-on listening: allocated 753 of 810 available (budget 900, margin 90), headroom 57
Retention power (production) [µW]
  ✓ Sleep state: allocated 2.7 of 2.7 available (budget 3, margin 0.3), headroom 0
Idle power (production) [µW]
  ✓ Off state: allocated 0.5 of 0.54 available (budget 0.6, margin 0.06), headroom 0.04
RX current (production) [mA]
  ✓ Bluetooth LE 1M receive: allocated 3.3 of 3.325 available (budget 3.5, margin 0.175), headroom 0.025
TX current (production) [mA]
  ✓ Transmit at 0 dBm: allocated 4.2 of 4.465 available (budget 4.7, margin 0.235), headroom 0.265
SRAM capacity (production) [KiB]
  ✓ Application SRAM: allocated 108 of 115.2 available (budget 128, margin 12.8), headroom 7.2
Secure SRAM capacity (production) [KiB]
  ✓ Secure-core private SRAM: allocated 16 of 16 available (budget 16, margin 0), headroom 0
NVM capacity (production) [KiB]
  ✓ Embedded NVM: allocated 802.5 of 921.6 available (budget 1024, margin 102.4), headroom 119.1
Sleep entry latency (production) [µs]
  ✓ Enter sleep: allocated 16 of 18 available (budget 20, margin 2), headroom 2
Sleep exit latency (production) [µs]
  ✓ Wake from sleep: allocated 31 of 36 available (budget 40, margin 4), headroom 5
Listening exit latency (production) [µs]
  ✓ Keyword to application: allocated 41 of 45 available (budget 50, margin 5), headroom 4
Off entry latency (production) [µs]
  ✓ Enter off: allocated 8 of 9 available (budget 10, margin 1), headroom 1
Off exit latency (production) [ms]
  ✓ Wake from off: allocated 44 of 54 available (budget 60, margin 6), headroom 10
Result: PASS (0 errors, 0 warnings)
```

## Sources

- [S1] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, read 2026-12-14 (stored copy of 2026-11-04): a single tile is about 167 × 108 µm; valid sizes 1x1 to 8x2. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S2] SkyWater `sky130_fd_sc_hd` liberty data for `sky130_fd_sc_hd__nand2_1`, read 2026-12-14: area 3.7536 µm². https://foss-eda-tools.googlesource.com/skywater-pdk/libs/sky130_fd_sc_hd/+/23c9281bdb9d2bbcc75a2efa0b8077ec9f77fca6/cells/nand2/sky130_fd_sc_hd__nand2_1__ff_100C_1v95.lib.json
- [S3] Banik, Bogdanov and Regazzoni, "Atomic-AES", IACR ePrint 2016/927, read 2026-12-14: compact AES-128 encryption in about 2,400 gates on an 8-bit datapath. https://eprint.iacr.org/2016/927
- [S4] Tiny Tapeout, memory specification page, read 2026-12-14 (stored copy of 2026-12-13): "about 320 DFFs (40 bytes of memory) in a single tile", reduced by logic. https://tinytapeout.com/specs/memory
- [S5] Banbury et al., "MLPerf Tiny Benchmark", arXiv 2106.07597, read 2026-12-14: keyword-spotting DS-CNN model of 52.5 KB. https://ar5iv.arxiv.org/html/2106.07597

## Assumptions

- [A1] 2x2 outline = 4 × 167 µm × 108 µm = 72,144 µm² from [S1]; the sum of tiles is used as the conservative outline (ADR-0001).
- [A2] Margins set by the chief architect: 40% on the pilot area root (60% placement utilisation, routing and power grid); 20% on pilot power and layer latency (no synthesis data); 10% on production area, energy, power-state and latency trees (estimates without foundry data); 5% on the active-power and radio-current roots, whose leaves add up to near the parity targets on purpose so S4 sees how little room there is; 10% on memory capacity (the update margin of REQ-MEM-007); 0 on the secure SRAM and pilot buffer, which are fixed sizes.
- [A3] Pilot gate-equivalent estimates from ADR-0001: 4 MAC lanes × 600 GE = 2,400 GE; requantise and control 1,500 GE; 32-byte buffer 256 flip-flops × 5.5 GE = 1,408 GE; AES-128 about 2,400 GE [S3]; host interface and test mux 1,500 GE; area = GE × 3.7536 µm² [S2]. Flip-flop counts for the cross-check are estimates from the same blocks.
- [A4] Pilot power at 25 MHz and 1.8 V estimated by the chief architect per block, Low confidence; the pilot carries no product power target.
- [A5] Pilot layer timing: 125 × 64 × 64 = 512,000 MACs ÷ 4 lanes = 128,000 cycles = 5.12 ms at 25 MHz; 4,096 + 8,000 + 8,000 = 20,096 byte transfers at one byte per cycle = 0.80 ms; 1 ms of host command overhead estimated.
- [A6] Production die cap of 5.0 mm², from the NRE model's unit cost of USD 1.05 for a die of about 5 mm² at 40 nm.
- [A7] Production block areas at 40 nm, estimated by the chief architect without a public 40 nm anchor (Low confidence): 1 MB embedded NVM 1.2 mm²; radio 1.2 mm²; 128 KB SRAM 0.45 mm²; PMU, ADC and oscillators 0.5 mm²; secure subsystem 0.25 mm²; NPU 0.05 mm²; RV32IMC core 0.03 mm²; bus, DMA and peripherals 0.15 mm²; IO and seal rings 0.4 mm². Pad pitch of about 60 µm assumed for the pad-limit check. S4 replaces them with foundry and IP-vendor data (RISK-013).
- [A8] Active power at 64 MHz from the 30 µA/MHz run-current target × 64 MHz × 3.0 V; the split between NVM fetch, core, SRAM, bus and PMU is a chief-architect estimate.
- [A9] Energy splits per inference estimated by the chief architect from the WL-01 and WL-04 sizes (about 2.66 million MACs; about 264 KB of weights read from NVM); Low confidence until the S4 energy model.
- [A10] Listening power: 300 µA × 3.0 V = 900 µW root; 10 inferences × 60 µJ = 600 µW; PDM front end and features 150 µW and sleep floor 3 µW as in the workload catalogue (WL-07).
- [A11] Sleep root = 1.0 µA × 3.0 V = 3.0 µW and off root = 0.2 µA × 3.0 V = 0.6 µW; block splits estimated by the chief architect.
- [A12] RX and TX current splits estimated by the chief architect for a licensed radio IP; the roots are the parity targets of ADR-0004.
- [A13] SRAM split from typical open-source builds of the Bluetooth LE host, OpenThread, Zephyr and the ML runtime, estimated by the requirements engineer; replace with linker maps in S4.
- [A14] Secure SRAM split set by the chief architect for the secure firmware, crypto buffers and a key cache.
- [A15] NVM split carried from the workload catalogue's WL-13 estimate (KB read as KiB); industrial image about 770 KiB.
- [A16] Transition-step latencies estimated by the chief architect for a 40 nm MCU with an RC wake clock; the off-exit path reuses the secure-boot steps of the SRS sizing.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | chief-architect | First draft: pilot area tree with the fixed 2x2 root and the ADR-0001 fit; pilot power, buffer and latency trees; production area, power, energy, current, memory and transition-latency trees |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
