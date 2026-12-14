# PPA budget: AVS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-PPA-BUDGET | 1.0 | Approved | 2026-12-14 | chief-architect |

**Product:** AVS-1 automotive front-camera vision SoC
**Inputs:** `docs/product-research/requirements/srs.md`, `docs/product-research/concept/workload-catalogue.md` (1.0), `docs/product-research/concept/nre-cost-model.md` (1.0)

## 1. Method

- One tree per additive metric and scope; each root carries the number of its SRS row (Req column) and a margin. Children must sum to at most the parent's budget minus its margin; `budget_rollup.py` and G2's `budget_valid` check this.
- Throughput targets are budgeted as latencies or bandwidth shares, never as TOPS or frames/s.
- Margins: larger where no synthesis or silicon data exist; pilot area margin also covers routing and placement density.
- Pilot leaves are anchored in GF180MCU cell data [S1] and the Tiny Tapeout GF180 tile [S2]; production leaves at 16 nm are estimates (no 16 nm cell or macro anchor could be read in this run), so they carry Low confidence and RISK-015 tracks them.

## 2. Pilot tile budgets

**Tile fit.** The pilot is a GF180MCU design on Tiny Tapeout TTGF27a and the state's `tile` is `estimate`. The cell estimate of 0.1579 mm² [A1] at a planned utilisation of 55% [A1] needs 0.287 mm² [A1], and the smallest GF180 configuration that covers it is 3x2: 1020 × 320 µm = 326400 µm² [S2] (ADR-0001). The pilot area root is that outline, so `budget_valid` enforces the fit from now on; one slot is enough.

### Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot design, 3x2 GF180 tiles | Area (pilot) | 326400 [S2] | µm² | 45% [A2] | — | REQ-AREA-002 |
| MAC lanes and requantisation | Area (pilot) | 39514 [S1] [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002, REQ-NUM-005 |
| Lockstep shadow and comparator | Area (pilot) | 40611 [S1] [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002, REQ-SAF-017 |
| SECDED buffers and codec | Area (pilot) | 61290 [S1] [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002, REQ-MEM-005, REQ-SAF-018 |
| Stream interface, CRC, watchdog and fault-injection control | Area (pilot) | 16464 [S1] [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002, REQ-IF-007 |

### Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile active | Power (pilot) | 20 [A3] | mW | 15% [A2] | — | REQ-PWR-005 |
| MAC lanes and requantisation, active | Power (pilot) | 6 [A3] | mW | 0 | Pilot tile active | REQ-PWR-005 |
| Lockstep shadow and comparator, active | Power (pilot) | 6 [A3] | mW | 0 | Pilot tile active | REQ-PWR-005 |
| SECDED buffers and codec, active | Power (pilot) | 2.5 [A3] | mW | 0 | Pilot tile active | REQ-PWR-005 |
| Stream interface and control, active | Power (pilot) | 2.5 [A3] | mW | 0 | Pilot tile active | REQ-PWR-005 |

### Idle power (pilot)

Leakage with the clock stopped; feeds the clock-stopped pilot state in `power-states.md`.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile clock stopped | Idle power (pilot) | 1 [A3] | mW | 20% [A2] | — | REQ-PWR-006 |
| MAC lanes, clock stopped | Idle power (pilot) | 0.2 [A3] | mW | 0 | Pilot tile clock stopped | REQ-PWR-006 |
| Lockstep shadow, clock stopped | Idle power (pilot) | 0.2 [A3] | mW | 0 | Pilot tile clock stopped | REQ-PWR-006 |
| SECDED buffers, clock stopped | Idle power (pilot) | 0.25 [A3] | mW | 0 | Pilot tile clock stopped | REQ-PWR-006 |
| Stream interface and control, clock stopped | Idle power (pilot) | 0.15 [A3] | mW | 0 | Pilot tile clock stopped | REQ-PWR-006 |

### Latency (pilot)

Serial stages of the WL-12 layer; the pilot does not overlap transfer and compute [A4].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-12 layer on the pilot | Latency (pilot) | 16000 [A4] | cycles | 15% [A2] | — | REQ-PERF-009 |
| Load 216 weights and 8 biases | Latency (pilot) | 224 [A4] | cycles | 0 | WL-12 layer on the pilot | REQ-PERF-009, REQ-IF-007 |
| Load the 16 x 16 x 3 input tile | Latency (pilot) | 768 [A4] | cycles | 0 | WL-12 layer on the pilot | REQ-PERF-009, REQ-IF-007 |
| 42336 MACs on four lanes | Latency (pilot) | 10584 [A4] | cycles | 0 | WL-12 layer on the pilot | REQ-PERF-009 |
| Read the 14 x 14 x 8 output | Latency (pilot) | 1568 [A4] | cycles | 0 | WL-12 layer on the pilot | REQ-PERF-009, REQ-IF-007 |

## 3. Production budgets

### Power (production)

Worst case: WL-03 at 125 °C [A5] junction and fast-leakage silicon.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SoC at worst case | Power (production) | 2500 [A5] | mW | 10% [A2] | — | REQ-PWR-001 |
| CNN engine | Power (production) | 1000 [A6] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-PERF-005 |
| Application CPUs | Power (production) | 300 [A6] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-PERF-010 |
| Safety island | Power (production) | 60 [A6] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-SAF-009 |
| Image pipeline and CSI-2 receiver | Power (production) | 250 [A6] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-PERF-007, REQ-IF-001 |
| LPDDR4X controller and PHY | Power (production) | 350 [A6] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-MEM-001 |
| On-chip SRAM and interconnect | Power (production) | 150 [A6] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-MEM-002 |
| Peripherals, security and IO | Power (production) | 140 [A6] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-SEC-002 |

### Typical power (production)

WL-03 at 25 °C and typical silicon; 4 TOPS at 2.0 W is 2 TOPS/W [A5].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SoC at typical conditions | Typical power (production) | 2000 [A5] | mW | 10% [A2] | — | REQ-PWR-002 |
| CNN engine, typical | Typical power (production) | 800 [A6] | mW | 0 | SoC at typical conditions | REQ-PWR-002 |
| Application CPUs, typical | Typical power (production) | 220 [A6] | mW | 0 | SoC at typical conditions | REQ-PWR-002 |
| Safety island, typical | Typical power (production) | 50 [A6] | mW | 0 | SoC at typical conditions | REQ-PWR-002 |
| Image pipeline and CSI-2 receiver, typical | Typical power (production) | 200 [A6] | mW | 0 | SoC at typical conditions | REQ-PWR-002 |
| LPDDR4X controller and PHY, typical | Typical power (production) | 280 [A6] | mW | 0 | SoC at typical conditions | REQ-PWR-002 |
| On-chip SRAM and interconnect, typical | Typical power (production) | 120 [A6] | mW | 0 | SoC at typical conditions | REQ-PWR-002 |
| Peripherals, security and IO, typical | Typical power (production) | 110 [A6] | mW | 0 | SoC at typical conditions | REQ-PWR-002 |

### Idle power (production)

D-Idle: pipeline paused, camera stream stopped, CNN engine clock-gated, LPDDR4X active, 25 °C [A7].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SoC in D-Idle | Idle power (production) | 800 [A7] | mW | 10% [A2] | — | REQ-PWR-003 |
| CNN engine, clock-gated | Idle power (production) | 150 [A7] | mW | 0 | SoC in D-Idle | REQ-PWR-003 |
| Application CPUs, idle | Idle power (production) | 80 [A7] | mW | 0 | SoC in D-Idle | REQ-PWR-003 |
| Safety island, running | Idle power (production) | 50 [A7] | mW | 0 | SoC in D-Idle | REQ-PWR-003 |
| Image pipeline, stopped | Idle power (production) | 40 [A7] | mW | 0 | SoC in D-Idle | REQ-PWR-003 |
| LPDDR4X controller and PHY, active idle | Idle power (production) | 200 [A7] | mW | 0 | SoC in D-Idle | REQ-PWR-003 |
| On-chip SRAM and interconnect, idle | Idle power (production) | 80 [A7] | mW | 0 | SoC in D-Idle | REQ-PWR-003 |
| Peripherals and IO, idle | Idle power (production) | 80 [A7] | mW | 0 | SoC in D-Idle | REQ-PWR-003 |

### Standby power (production)

D-Standby: LPDDR4X in self-refresh, application domains power-gated, safety island at reduced clock listening for a CAN wake, 25 °C [A7].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SoC in D-Standby | Standby power (production) | 100 [A7] | mW | 20% [A2] | — | REQ-PWR-004 |
| Safety island at reduced clock | Standby power (production) | 30 [A7] | mW | 0 | SoC in D-Standby | REQ-PWR-004 |
| CAN wake logic and always-on domain | Standby power (production) | 10 [A7] | mW | 0 | SoC in D-Standby | REQ-PWR-004, REQ-IF-002 |
| LPDDR4X self-refresh and retention IO | Standby power (production) | 25 [A7] | mW | 0 | SoC in D-Standby | REQ-PWR-004, REQ-MEM-001 |
| Leakage of power-gated domains | Standby power (production) | 10 [A7] | mW | 0 | SoC in D-Standby | REQ-PWR-004 |

### Area (production)

16 nm FinFET die (ADR-0002); estimates without a 16 nm anchor (RISK-015).

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Production die | Area (production) | 25 [A8] | mm² | 15% [A2] | — | REQ-AREA-001 |
| CNN engine (MAC array, vector unit, DMA) | Area (production) | 5.0 [A9] | mm² | 0 | Production die | REQ-AREA-001, REQ-PERF-005 |
| On-chip SRAM, 2 MB with ECC | Area (production) | 3.0 [A9] | mm² | 0 | Production die | REQ-AREA-001, REQ-MEM-002 |
| Application CPUs with L2 | Area (production) | 1.5 [A9] | mm² | 0 | Production die | REQ-AREA-001, REQ-PERF-010 |
| Safety island | Area (production) | 0.6 [A9] | mm² | 0 | Production die | REQ-AREA-001, REQ-SAF-009 |
| Image pipeline | Area (production) | 1.5 [A9] | mm² | 0 | Production die | REQ-AREA-001, REQ-PERF-007 |
| LPDDR4X controller and PHY | Area (production) | 2.5 [A9] | mm² | 0 | Production die | REQ-AREA-001, REQ-MEM-001 |
| CSI-2 D-PHY and controller | Area (production) | 0.6 [A9] | mm² | 0 | Production die | REQ-AREA-001, REQ-IF-001 |
| Peripherals, security and power management | Area (production) | 1.2 [A9] | mm² | 0 | Production die | REQ-AREA-001, REQ-SEC-002 |
| IO, clocking and test | Area (production) | 2.5 [A9] | mm² | 0 | Production die | REQ-AREA-001 |

### SRAM capacity (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| On-chip SRAM | SRAM capacity (production) | 2048 [A10] | KiB | 10% [A2] | — | REQ-MEM-002 |
| CNN activation buffers | SRAM capacity (production) | 960 [A10] | KiB | 0 | On-chip SRAM | REQ-MEM-002, REQ-PERF-001 |
| CNN weight cache | SRAM capacity (production) | 512 [A10] | KiB | 0 | On-chip SRAM | REQ-MEM-002, REQ-PERF-001 |
| Image pipeline line buffers | SRAM capacity (production) | 128 [A10] | KiB | 0 | On-chip SRAM | REQ-MEM-002, REQ-PERF-007 |
| Safety island memory | SRAM capacity (production) | 96 [A10] | KiB | 0 | On-chip SRAM | REQ-MEM-002, REQ-SAF-009 |
| Shared system memory | SRAM capacity (production) | 96 [A10] | KiB | 0 | On-chip SRAM | REQ-MEM-002 |

### DRAM bandwidth (production)

Average LPDDR4X traffic on WL-03 at 30 frames/s [A11].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| LPDDR4X traffic on WL-03 | DRAM bandwidth (production) | 6.4 [A11] | GB/s | 15% [A2] | — | REQ-MEM-003 |
| Camera frames, YUV write and network reads | DRAM bandwidth (production) | 0.35 [A11] | GB/s | 0 | LPDDR4X traffic on WL-03 | REQ-MEM-003, REQ-PERF-007 |
| HDR exposure buffers | DRAM bandwidth (production) | 0.5 [A11] | GB/s | 0 | LPDDR4X traffic on WL-03 | REQ-MEM-003, REQ-PERF-007 |
| CNN weights | DRAM bandwidth (production) | 0.63 [S3] [A11] | GB/s | 0 | LPDDR4X traffic on WL-03 | REQ-MEM-003, REQ-PERF-001 |
| CNN activation spill | DRAM bandwidth (production) | 2.5 [A11] | GB/s | 0 | LPDDR4X traffic on WL-03 | REQ-MEM-003, REQ-PERF-001 |
| CPUs and software | DRAM bandwidth (production) | 0.8 [A11] | GB/s | 0 | LPDDR4X traffic on WL-03 | REQ-MEM-003, REQ-PERF-010 |

### Latency (production)

Serial stages from a frame's last line to its object and lane list (WL-03, 99.9th percentile).

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Frame to object and lane list | Latency (production) | 50 [A12] | ms | 20% [A2] | — | REQ-PERF-004 |
| Image pipeline tail and scaler | Latency (production) | 2 [A12] | ms | 0 | Frame to object and lane list | REQ-PERF-004, REQ-PERF-007 |
| Object detection, WL-01 | Latency (production) | 17 [S3] [A12] | ms | 0 | Frame to object and lane list | REQ-PERF-004, REQ-PERF-001 |
| Lane detection, WL-04 | Latency (production) | 11 [S3] [A12] | ms | 0 | Frame to object and lane list | REQ-PERF-004, REQ-PERF-002 |
| Sign classification, WL-06 | Latency (production) | 1 [A12] | ms | 0 | Frame to object and lane list | REQ-PERF-004, REQ-PERF-003 |
| Post-processing and tracking on the CPUs | Latency (production) | 5 [A12] | ms | 0 | Frame to object and lane list | REQ-PERF-004, REQ-PERF-010 |
| Object list out on Ethernet and CAN-FD | Latency (production) | 1 [A12] | ms | 0 | Frame to object and lane list | REQ-PERF-004, REQ-IF-003 |

### Idle entry latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Enter D-Idle: finish the frame, gate the CNN clock, stop the stream | Idle entry latency (production) | 35 [A13] | ms | 0 | — | REQ-PWR-003 |

### Idle exit latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Leave D-Idle to the first valid list | Idle exit latency (production) | 120 [A13] | ms | 10% [A2] | — | REQ-PWR-003 |
| Restart the sensor stream | Idle exit latency (production) | 35 [A13] | ms | 0 | Leave D-Idle to the first valid list | REQ-PWR-003, REQ-IF-005 |
| First frame exposure and readout | Idle exit latency (production) | 34 [A13] | ms | 0 | Leave D-Idle to the first valid list | REQ-PWR-003, REQ-IF-001 |
| First pipeline pass | Idle exit latency (production) | 37 [A12] | ms | 0 | Leave D-Idle to the first valid list | REQ-PWR-003, REQ-PERF-004 |

### Standby entry latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Enter D-Standby | Standby entry latency (production) | 20 [A13] | ms | 10% [A2] | — | REQ-PWR-004 |
| Stop the pipeline and camera | Standby entry latency (production) | 5 [A13] | ms | 0 | Enter D-Standby | REQ-PWR-004 |
| Flush state to LPDDR4X | Standby entry latency (production) | 2 [A13] | ms | 0 | Enter D-Standby | REQ-PWR-004 |
| LPDDR4X self-refresh entry | Standby entry latency (production) | 1 [A13] | ms | 0 | Enter D-Standby | REQ-PWR-004, REQ-MEM-001 |
| Power-gate application domains | Standby entry latency (production) | 2 [A13] | ms | 0 | Enter D-Standby | REQ-PWR-004 |

### Standby exit latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Leave D-Standby to the first valid list | Standby exit latency (production) | 150 [A14] | ms | 10% [A2] | — | REQ-PWR-007 |
| Supply ramp of gated domains | Standby exit latency (production) | 2 [A14] | ms | 0 | Leave D-Standby to the first valid list | REQ-PWR-007 |
| Domain restart and lockstep check | Standby exit latency (production) | 5 [A14] | ms | 0 | Leave D-Standby to the first valid list | REQ-PWR-007, REQ-SAF-009 |
| Self-test of woken domains | Standby exit latency (production) | 50 [A14] | ms | 0 | Leave D-Standby to the first valid list | REQ-PWR-007, REQ-SAF-012 |
| LPDDR4X self-refresh exit | Standby exit latency (production) | 1 [A14] | ms | 0 | Leave D-Standby to the first valid list | REQ-PWR-007, REQ-MEM-001 |
| Integrity check of retained firmware and networks | Standby exit latency (production) | 20 [A14] | ms | 0 | Leave D-Standby to the first valid list | REQ-PWR-007, REQ-SEC-001 |
| Camera restart and first frame | Standby exit latency (production) | 40 [A14] | ms | 0 | Leave D-Standby to the first valid list | REQ-PWR-007, REQ-IF-001 |

### Cold boot latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Power-on to the first valid list | Cold boot latency (production) | 500 [A14] | ms | 10% [A2] | — | REQ-PWR-008 |
| Supply ramp and PMIC release | Cold boot latency (production) | 10 [A14] | ms | 0 | Power-on to the first valid list | REQ-PWR-008, REQ-IF-006 |
| Boot ROM and secure-boot verification | Cold boot latency (production) | 100 [A14] | ms | 0 | Power-on to the first valid list | REQ-PWR-008, REQ-SEC-001 |
| Built-in self-test | Cold boot latency (production) | 50 [A14] | ms | 0 | Power-on to the first valid list | REQ-PWR-008, REQ-SAF-012 |
| LPDDR4X training | Cold boot latency (production) | 20 [A14] | ms | 0 | Power-on to the first valid list | REQ-PWR-008, REQ-MEM-001 |
| Load firmware and networks from flash | Cold boot latency (production) | 110 [A14] | ms | 0 | Power-on to the first valid list | REQ-PWR-008, REQ-IF-004 |
| Camera start and first frame | Cold boot latency (production) | 40 [A14] | ms | 0 | Power-on to the first valid list | REQ-PWR-008, REQ-IF-005 |
| First pipeline pass | Cold boot latency (production) | 37 [A12] | ms | 0 | Power-on to the first valid list | REQ-PWR-008, REQ-PERF-004 |

### Safe state entry latency (production)

Worst-case path from a fault to the safe state (REQ-SAF-007, REQ-SAF-008).

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Fault to safe state | Safe state entry latency (production) | 10 [A15] | ms | 20% [A2] | — | REQ-SAF-007 |
| Fault detection, worst case (pipeline watchdog window) | Safe state entry latency (production) | 5 [A15] | ms | 0 | Fault to safe state | REQ-SAF-007, REQ-IF-006 |
| Error aggregation and interrupt to the safety island | Safe state entry latency (production) | 0.05 [A15] | ms | 0 | Fault to safe state | REQ-SAF-007 |
| Safety-island reaction | Safe state entry latency (production) | 1 [A15] | ms | 0 | Fault to safe state | REQ-SAF-007, REQ-SAF-009 |
| Pipeline stop and list invalidation | Safe state entry latency (production) | 1.9 [A15] | ms | 0 | Fault to safe state | REQ-SAF-008 |
| Error output pin assertion | Safe state entry latency (production) | 0.05 [A15] | ms | 0 | Fault to safe state | REQ-SAF-008 |

## 4. Technology anchors

| Anchor | Value | Source |
| --- | --- | --- |
| GF180MCU 7-track NAND2 cell (`gf180mcu_fd_sc_mcu7t5v0__nand2_1`) | 2.8 × 3.92 µm = 10.976 µm² | [S1] |
| Tiny Tapeout GF180 tile | about 340 × 160 µm; 3x2 outline 1020 × 320 µm | [S2] |
| Planned pilot utilisation | 55% | [A1] |
| GF180MCU 512 × 8 SRAM macro | 431.86 × 484.88 µm, larger than the pilot's whole cell area, so the pilot uses flip-flop buffers | [S4] |
| 16 nm wafer price (die-cost basis) | USD 5,500 per 300 mm wafer | [S5] |
| 16 nm standard-cell and SRAM density | not found in a source readable in this run; production area leaves are Low-confidence estimates | RISK-015 |

## 5. Roll-up summary

Output of `budget_rollup.py --srs srs.md` on this file (pasted after the last change):

```text
PPA budget roll-up: docs/product-research/requirements/ppa-budget.md
Area (pilot) [µm²]
  ✓ Pilot design, 3x2 GF180 tiles: allocated 157879 of 179520 available (budget 326400, margin 146880), headroom 21641
Power (pilot) [mW]
  ✓ Pilot tile active: allocated 17 of 17 available (budget 20, margin 3), headroom 0
Idle power (pilot) [mW]
  ✓ Pilot tile clock stopped: allocated 0.8 of 0.8 available (budget 1, margin 0.2), headroom 0
Latency (pilot) [cycles]
  ✓ WL-12 layer on the pilot: allocated 13144 of 13600 available (budget 16000, margin 2400), headroom 456
Power (production) [mW]
  ✓ SoC at worst case: allocated 2250 of 2250 available (budget 2500, margin 250), headroom 0
Typical power (production) [mW]
  ✓ SoC at typical conditions: allocated 1780 of 1800 available (budget 2000, margin 200), headroom 20
Idle power (production) [mW]
  ✓ SoC in D-Idle: allocated 680 of 720 available (budget 800, margin 80), headroom 40
Standby power (production) [mW]
  ✓ SoC in D-Standby: allocated 75 of 80 available (budget 100, margin 20), headroom 5
Area (production) [mm²]
  ✓ Production die: allocated 18.4 of 21.25 available (budget 25, margin 3.75), headroom 2.85
SRAM capacity (production) [KiB]
  ✓ On-chip SRAM: allocated 1792 of 1843.2 available (budget 2048, margin 204.8), headroom 51.2
DRAM bandwidth (production) [GB/s]
  ✓ LPDDR4X traffic on WL-03: allocated 4.78 of 5.44 available (budget 6.4, margin 0.96), headroom 0.66
Latency (production) [ms]
  ✓ Frame to object and lane list: allocated 37 of 40 available (budget 50, margin 10), headroom 3
Idle exit latency (production) [ms]
  ✓ Leave D-Idle to the first valid list: allocated 106 of 108 available (budget 120, margin 12), headroom 2
Standby entry latency (production) [ms]
  ✓ Enter D-Standby: allocated 10 of 18 available (budget 20, margin 2), headroom 8
Standby exit latency (production) [ms]
  ✓ Leave D-Standby to the first valid list: allocated 118 of 135 available (budget 150, margin 15), headroom 17
Cold boot latency (production) [ms]
  ✓ Power-on to the first valid list: allocated 367 of 450 available (budget 500, margin 50), headroom 83
Safe state entry latency (production) [ms]
  ✓ Fault to safe state: allocated 8 of 8 available (budget 10, margin 2), headroom 0
Result: PASS (0 errors, 0 warnings)
```

Every tree closes. Trees with zero headroom (pilot power, worst-case production power, safe-state entry) are fully allocated: any growth in a leaf must come from a sibling or a recorded margin change.

## Sources

- [S1] GlobalFoundries GF180MCU PDK, `gf180mcu_fd_sc_mcu7t5v0__nand2_1.lef`, read 2026-12-14: SIZE 2.8 BY 3.92 µm. https://foss-eda-tools.googlesource.com/globalfoundries-pdk/libs/gf180mcu_fd_sc_mcu7t5v0/+/775d5684dfba56dcfddb3944d6aacdc77b665342/cells/nand2/gf180mcu_fd_sc_mcu7t5v0__nand2_1.lef
- [S2] Tiny Tapeout, `ttgf-verilog-template` `info.yaml`, read 2026-12-14 (stored copy of 2026-09-30): a single tile is about 340 × 160 µm; 3x2 is a valid configuration. https://github.com/TinyTapeout/ttgf-verilog-template/blob/main/info.yaml
- [S3] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0, sizing check: 26.8 G and 16.6 G operations per frame for WL-01 and WL-04; weights of about 21 MB, about 0.63 GB/s at 30 frames/s; 40% sustained utilisation of 4 TOPS.
- [S4] GlobalFoundries GF180MCU PDK, `gf180mcu_fd_ip_sram__sram512x8m8wm1` physical dimensions, read 2026-12-14: 431.86 × 484.88 µm. https://foss-eda-tools.googlesource.com/globalfoundries-pdk/ip/gf180mcu_fd_ip_sram/+/894afa53abe42b2cad8ce9460dc7b4c0ec43fc44/cells/gf180mcu_fd_ip_sram__sram512x8m8wm1/specs/6_Physical_Dimensions.csv
- [S5] Silicon Analysts, wafer pricing by node, last updated Aug 2026, read 2026-12-14: TSMC 16 nm USD 5,500 per 300 mm wafer. https://siliconanalysts.com/data/wafer-pricing

## Assumptions

- [A1] Pilot cell area 0.1579 mm² (about 14,400 NAND2 equivalents × 10.976 µm² [S1]) split as in the NRE model's die-size estimate: MAC lanes and requantisation 3,600, lockstep shadow and comparator 3,700, buffers and codec 5,584, control 1,500 NAND2 equivalents; utilisation 55%; 0.1579 ÷ 0.55 = 0.287 mm². Medium confidence: the cell size is sourced, the gate counts are pre-RTL estimates.
- [A2] Margins set by the chief architect: 45% on the pilot area (utilisation 55%, which also covers routing and density); 10% to 20% on power, latency and capacity roots without synthesis or silicon data; 0 on leaves.
- [A3] Pilot power at 25 MHz: about 14,400 gate equivalents switching at an estimated activity on GF180MCU; leakage with the clock stopped about 1 mW; Low confidence until gate-level power analysis.
- [A4] Pilot cycle counts at one byte per cycle on the 8-bit input and output ports and four MACs per cycle: 216 weights and 8 biases = 224; 16 × 16 × 3 = 768 input bytes; 14 × 14 × 8 × 27 = 42,336 MACs ÷ 4 = 10,584; 14 × 14 × 8 = 1,568 output bytes; total 13,144; no overlap of transfer and compute.
- [A5] Power roots from the SRS: 2500 mW worst case (REQ-PWR-001) and 2000 mW typical (REQ-PWR-002).
- [A6] Block power split by the chief architect from the block mix (CNN engine about 40% of the total, LPDDR4X about 14%); Low confidence until the S4 power model at 16 nm.
- [A7] Idle and standby power split by the chief architect; LPDDR4X active idle dominates D-Idle, the safety island dominates D-Standby; Low confidence.
- [A8] Die area root 25 mm² from REQ-AREA-001 (the unit-cost basis).
- [A9] Production block areas at 16 nm: engineering estimates without a sourced 16 nm anchor (CNN engine with about 2,048 INT8 MACs and its DMA 5.0 mm²; 2 MB SRAM with ECC 3.0 mm²; LPDDR4X x32 PHY and controller 2.5 mm²); Low confidence, RISK-015.
- [A10] SRAM split: activation buffers sized for the largest YOLOX-S layer working set at 640 × 640 in tiles, a weight cache for the lane and sign networks, ISP line buffers for 2048-pixel lines, the safety island's tightly coupled memory; Low confidence until the S4 tiling study.
- [A11] DRAM traffic at 30 frames/s: YUV frames of 2048 × 1280 × 1.5 bytes written once and read about three times (0.35 GB/s); three HDR exposures of 12-bit RAW (0.5 GB/s); weights 0.63 GB/s [S3]; activation spill for tiles that do not fit in SRAM 2.5 GB/s; CPUs 0.8 GB/s. Root 6.4 GB/s from REQ-MEM-003.
- [A12] Latency stages: YOLOX-S 26.8 G operations at 40% of 4 TOPS = 16.75 ms, budgeted 17 ms; lane network 16.6 G operations = 10.4 ms, budgeted 11 ms [S3]; sign network 0.4 G = 0.25 ms, budgeted 1 ms; ISP tail 2 ms, post-processing 5 ms, output 1 ms; total 37 ms within the 40 ms the 20% margin leaves under 50 ms (REQ-PERF-004).
- [A13] D-Idle and D-Standby transition steps: finishing the current frame bounds idle entry at about one 33 ms frame period plus clock gating (35 ms); sensor stream restart 35 ms and first frame 34 ms at 30 frames/s; standby entry steps from the controller's sequence; chief-architect estimates.
- [A14] Standby exit and cold boot steps: self-test 50 ms (REQ-SAF-012), secure-boot verification 100 ms, LPDDR4X training 20 ms, loading about 21 MB from octal-SPI flash at about 200 MB/s (110 ms), camera start and first frame 40 ms; roots 150 ms (REQ-PWR-007) and 500 ms (REQ-PWR-008).
- [A15] Safe-state path: hardware mechanisms (lockstep compare, ECC, clock and supply monitors) detect within microseconds; the worst case is a hung pipeline caught by the 5 ms pipeline watchdog window; error aggregation 0.05 ms, safety-island reaction 1 ms, pipeline stop and invalidation 1.9 ms, pin assertion 0.05 ms; root 10 ms from REQ-SAF-007.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | chief-architect | First draft: pilot area, power, idle and latency trees; production power, typical, idle, standby, area, SRAM, DRAM bandwidth, latency and transition trees |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
