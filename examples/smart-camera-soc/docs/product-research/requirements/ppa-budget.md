# PPA budget: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-PPA-BUDGET | 1.0 | Approved | 2026-12-14 | chief-architect |

**Product:** SCS-1 smart-camera vision SoC [S1]
**Reads:** `docs/product-research/requirements/srs.md` (caps), `docs/product-research/concept/workload-catalogue.md`, `docs/product-research/concept/nre-cost-model.md` (tile fit)

## 1. How to read this budget

- One table per metric and scope; the root carries the SRS cap and `Parent` `—`. Children add up to at most the parent's budget minus its margin; `budget_rollup.py` checks it (section 5) [S1].
- Pilot trees cover the WL-14 NPU slice on TTIHP27a (IHP SG13G2). Production trees cover the SCS-1 package on the 22 nm commercial node, in-package DRAM included [S1].
- Production area is budgeted as logic size (kGE) and SRAM capacity (KiB), which do not depend on the node: no public 22 nm cell or SRAM density was read in this run, so a production die area in mm² is deferred to S4 with a foundry library under NDA (RISK-015) [A10].
- Throughput targets are not budgeted directly: the WL-12 power cap, the DRAM bandwidth share and the transition latencies are.

## 2. Pilot tile budgets

**Tile fit (estimate mode, state `tile` = estimate).** The cell area of the slice is 224,826 µm² [S2][S3][A2] (logic at 20 kGE plus one 1024 x 16 SRAM macro). At the planned 50% utilisation [A1] it needs 449,652 µm² of outline; the smallest Tiny Tapeout IHP configuration that covers it is **4x4 tiles in 1 slot**: 16 x 202 µm x 155 µm = 500,960 µm² [S4], fill 89.8% of the usable area [S2][S3][S4][A1][A2]. The NRE model's `tile_fit.py` run gives the same recommendation, and ADR-0001 records the pilot route. The `Area (pilot)` root is set to that outline, so `budget_valid` checks the fit from now on.

### Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile (4x4) | Area (pilot) | 500960 [S4] | µm² | 50% [A1] | — | REQ-AREA-501 |
| MAC array (16 INT8 MACs) | Area (pilot) | 72576 [S2][A2] | µm² | 0 | Pilot tile (4x4) | REQ-NUM-001, REQ-PERF-501 |
| Requantisation unit | Area (pilot) | 29030 [S2][A2] | µm² | 0 | Pilot tile (4x4) | REQ-NUM-001 |
| Control, address generation and SPI | Area (pilot) | 43546 [S2][A2] | µm² | 0 | Pilot tile (4x4) | REQ-IF-501, REQ-DBG-501 |
| SRAM macro 1024 x 16 | Area (pilot) | 79674 [S3] | µm² | 0 | Pilot tile (4x4) | REQ-MEM-501 |

### Logic size (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot slice logic | Logic size (pilot) | 25 [A2] | kGE | 10% [A3] | — | REQ-AREA-501 |
| MAC array (16 INT8 MACs) | Logic size (pilot) | 10 [A2] | kGE | 0 | Pilot slice logic | REQ-NUM-001 |
| Requantisation unit | Logic size (pilot) | 4 [A2] | kGE | 0 | Pilot slice logic | REQ-NUM-001 |
| Control, address generation and SPI | Logic size (pilot) | 6 [A2] | kGE | 0 | Pilot slice logic | REQ-IF-501 |

### Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot slice | Power (pilot) | 25 [A4] | mW | 10% [A3] | — | REQ-PWR-501 |
| MAC array (16 INT8 MACs) | Power (pilot) | 9 [A4] | mW | 0 | Pilot slice | REQ-PWR-501 |
| SRAM macro 1024 x 16 | Power (pilot) | 4 [A4] | mW | 0 | Pilot slice | REQ-PWR-501 |
| Control, address generation and SPI | Power (pilot) | 3 [A4] | mW | 0 | Pilot slice | REQ-PWR-501 |
| Clock tree | Power (pilot) | 3 [A4] | mW | 0 | Pilot slice | REQ-PWR-501 |
| Leakage and IO | Power (pilot) | 2 [A4] | mW | 0 | Pilot slice | REQ-PWR-501 |

### Idle power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot slice, clock stopped | Idle power (pilot) | 2 [A4] | mW | 0 | — | REQ-PWR-501 |
| Logic leakage | Idle power (pilot) | 0.5 [A4] | mW | 0 | Pilot slice, clock stopped | REQ-PWR-501 |
| SRAM leakage | Idle power (pilot) | 0.3 [A4] | mW | 0 | Pilot slice, clock stopped | REQ-MEM-501 |

### SRAM capacity (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Slice SRAM | SRAM capacity (pilot) | 2 [S3] | KiB | 0 | — | REQ-MEM-501 |
| Weights (1,152 bytes) | SRAM capacity (pilot) | 1.125 [A5] | KiB | 0 | Slice SRAM | REQ-MEM-501 |
| Line buffer (3 rows x 16 x 8 bytes) | SRAM capacity (pilot) | 0.375 [A5] | KiB | 0 | Slice SRAM | REQ-MEM-501 |

### Latency (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| One WL-14 layer | Latency (pilot) | 20000 [A6] | cycles | 5% [A3] | — | REQ-PERF-501 |
| MAC compute | Latency (pilot) | 18432 [A6] | cycles | 0 | One WL-14 layer | REQ-PERF-501 |
| Requantisation drain | Latency (pilot) | 64 [A6] | cycles | 0 | One WL-14 layer | REQ-PERF-501 |
| Control overhead | Latency (pilot) | 256 [A6] | cycles | 0 | One WL-14 layer | REQ-PERF-501 |

## 3. Production budgets

### Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SCS-1 package on WL-12 | Power (production) | 1000 [S5] | mW | 10% [A3] | — | REQ-PWR-001 |
| NPU | Power (production) | 150 [A7] | mW | 0 | SCS-1 package on WL-12 | REQ-PERF-001, REQ-PWR-001 |
| ISP | Power (production) | 120 [A7] | mW | 0 | SCS-1 package on WL-12 | REQ-PERF-006 |
| Video encoder (H.265, H.264, JPEG) | Power (production) | 150 [A7] | mW | 0 | SCS-1 package on WL-12 | REQ-PERF-008, REQ-PERF-010 |
| Application core | Power (production) | 100 [A7] | mW | 0 | SCS-1 package on WL-12 | REQ-PERF-015 |
| DRAM subsystem (controller, PHY, DRAM die) | Power (production) | 280 [A7] | mW | 0 | SCS-1 package on WL-12 | REQ-MEM-001, REQ-MEM-002 |
| MIPI CSI-2 receiver | Power (production) | 20 [A7] | mW | 0 | SCS-1 package on WL-12 | REQ-IF-001 |
| Interconnect and peripherals | Power (production) | 60 [A7] | mW | 0 | SCS-1 package on WL-12 | REQ-IF-002, REQ-IF-003 |
| Always-on domain | Power (production) | 5 [A7] | mW | 0 | SCS-1 package on WL-12 | REQ-MEM-005 |

### Idle power (production)

Idle: network connected, sensor in standby, NPU, ISP and encoder clock-gated, DRAM in active power-down.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SCS-1 package, idle | Idle power (production) | 150 [A8] | mW | 10% [A3] | — | REQ-PWR-002 |
| DRAM subsystem in active power-down | Idle power (production) | 50 [A8] | mW | 0 | SCS-1 package, idle | REQ-PWR-002 |
| Application core idle | Idle power (production) | 25 [A8] | mW | 0 | SCS-1 package, idle | REQ-PWR-002 |
| Interconnect and peripherals | Idle power (production) | 30 [A8] | mW | 0 | SCS-1 package, idle | REQ-PWR-002 |
| Leakage of gated NPU, ISP and encoder | Idle power (production) | 20 [A8] | mW | 0 | SCS-1 package, idle | REQ-PWR-002 |
| Always-on domain | Idle power (production) | 5 [A8] | mW | 0 | SCS-1 package, idle | REQ-PWR-002 |

### Retention power (production)

Standby (suspend to RAM): logic die power-gated except the always-on domain; DRAM in self-refresh.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SCS-1 package, standby | Retention power (production) | 25 [A8] | mW | 10% [A3] | — | REQ-PWR-003 |
| DRAM self-refresh | Retention power (production) | 16 [A8] | mW | 0 | SCS-1 package, standby | REQ-MEM-001 |
| Always-on domain (RTC, wake logic, controller, 32 KiB SRAM) | Retention power (production) | 2 [A8] | mW | 0 | SCS-1 package, standby | REQ-MEM-005 |
| IO and power-management leakage | Retention power (production) | 2 [A8] | mW | 0 | SCS-1 package, standby | REQ-PWR-003 |

### Off power (production)

Off: only the always-on domain powered; DRAM off.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SCS-1 package, off | Off power (production) | 1 [A8] | mW | 10% [A3] | — | REQ-PWR-004 |
| Always-on SRAM retention (32 KiB) | Off power (production) | 0.6 [A8] | mW | 0 | SCS-1 package, off | REQ-MEM-005 |
| RTC and wake logic | Off power (production) | 0.1 [A8] | mW | 0 | SCS-1 package, off | REQ-CLK-003 |
| IO leakage | Off power (production) | 0.2 [A8] | mW | 0 | SCS-1 package, off | REQ-PWR-004 |

### Transition latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Idle entry | Idle entry latency (production) | 10 [A9] | ms | 0 | — | REQ-PWR-002 |
| Stop pipeline and gate media clocks | Idle entry latency (production) | 5 [A9] | ms | 0 | Idle entry | REQ-PWR-002 |

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Idle exit | Idle exit latency (production) | 50 [A9] | ms | 20% [A3] | — | REQ-PWR-002 |
| Ungate media clocks | Idle exit latency (production) | 1 [A9] | ms | 0 | Idle exit | REQ-PWR-002 |
| Sensor stream restart | Idle exit latency (production) | 30 [A9] | ms | 0 | Idle exit | REQ-PWR-002 |

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Standby entry | Standby entry latency (production) | 100 [A9] | ms | 20% [A3] | — | REQ-PWR-003 |
| Stop pipeline and flush | Standby entry latency (production) | 20 [A9] | ms | 0 | Standby entry | REQ-PWR-003 |
| Save context to DRAM | Standby entry latency (production) | 10 [A9] | ms | 0 | Standby entry | REQ-PWR-003 |
| DRAM self-refresh entry | Standby entry latency (production) | 1 [A9] | ms | 0 | Standby entry | REQ-PWR-003 |
| Power-gate domains | Standby entry latency (production) | 5 [A9] | ms | 0 | Standby entry | REQ-PWR-003 |

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Standby exit to first frame | Standby exit latency (production) | 500 [S5] | ms | 10% [A3] | — | REQ-PERF-013 |
| Wake detect and power-up | Standby exit latency (production) | 5 [A9] | ms | 0 | Standby exit to first frame | REQ-PERF-013 |
| DRAM self-refresh exit and core resume | Standby exit latency (production) | 50 [A9] | ms | 0 | Standby exit to first frame | REQ-PERF-013 |
| Sensor power-up and stream start | Standby exit latency (production) | 150 [A9] | ms | 0 | Standby exit to first frame | REQ-PERF-013 |
| ISP 3A to first usable frame | Standby exit latency (production) | 200 [A9] | ms | 0 | Standby exit to first frame | REQ-PERF-013 |
| First encoded frame | Standby exit latency (production) | 34 [A9] | ms | 0 | Standby exit to first frame | REQ-PERF-013 |

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Off entry | Off entry latency (production) | 200 [A9] | ms | 0 | — | REQ-PWR-004 |
| Sync file systems | Off entry latency (production) | 150 [A9] | ms | 0 | Off entry | REQ-PWR-004 |
| Power off | Off entry latency (production) | 10 [A9] | ms | 0 | Off entry | REQ-PWR-004 |

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Off exit (cold boot to first frame) | Off exit latency (production) | 3000 [A9] | ms | 10% [A3] | — | REQ-PWR-004 |
| Power ramp and boot ROM | Off exit latency (production) | 50 [A9] | ms | 0 | Off exit (cold boot to first frame) | REQ-SEC-001 |
| Secure boot verification | Off exit latency (production) | 150 [A9] | ms | 0 | Off exit (cold boot to first frame) | REQ-SEC-001 |
| Bootloader and Linux kernel | Off exit latency (production) | 1500 [A9] | ms | 0 | Off exit (cold boot to first frame) | REQ-PWR-004 |
| Application, sensor start and first frame | Off exit latency (production) | 800 [A9] | ms | 0 | Off exit (cold boot to first frame) | REQ-PWR-004 |

### Logic size (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SCS-1 logic | Logic size (production) | 6500 [A10] | kGE | 10% [A3] | — | REQ-AREA-001 |
| NPU (1,024 MACs, vector unit, DMA) | Logic size (production) | 1000 [A10] | kGE | 0 | SCS-1 logic | REQ-PERF-005 |
| ISP | Logic size (production) | 1500 [A10] | kGE | 0 | SCS-1 logic | REQ-PERF-006 |
| Video encoder | Logic size (production) | 1400 [A10] | kGE | 0 | SCS-1 logic | REQ-PERF-008 |
| Application core | Logic size (production) | 600 [A10] | kGE | 0 | SCS-1 logic | REQ-PERF-015 |
| DDR3L controller | Logic size (production) | 300 [A10] | kGE | 0 | SCS-1 logic | REQ-MEM-002 |
| Interconnect and peripherals | Logic size (production) | 700 [A10] | kGE | 0 | SCS-1 logic | REQ-IF-008 |
| Security subsystem | Logic size (production) | 200 [A10] | kGE | 0 | SCS-1 logic | REQ-SEC-002 |
| Always-on domain | Logic size (production) | 50 [A10] | kGE | 0 | SCS-1 logic | REQ-MEM-005 |

### SRAM capacity (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| On-chip SRAM | SRAM capacity (production) | 1024 [A11] | KiB | 5% [A3] | — | REQ-MEM-004 |
| NPU buffer | SRAM capacity (production) | 512 [A11] | KiB | 0 | On-chip SRAM | REQ-MEM-004 |
| ISP line buffers | SRAM capacity (production) | 96 [A11] | KiB | 0 | On-chip SRAM | REQ-PERF-006 |
| Encoder buffers | SRAM capacity (production) | 64 [A11] | KiB | 0 | On-chip SRAM | REQ-PERF-008 |
| Application core L2 | SRAM capacity (production) | 128 [A11] | KiB | 0 | On-chip SRAM | REQ-PERF-015 |
| Application core L1 (instruction and data) | SRAM capacity (production) | 64 [A11] | KiB | 0 | On-chip SRAM | REQ-PERF-015 |
| Always-on SRAM | SRAM capacity (production) | 32 [A11] | KiB | 0 | On-chip SRAM | REQ-MEM-005 |

### DRAM bandwidth (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| DDR3L-1866 x16 peak | DRAM bandwidth (production) | 3732 [A12] | MB/s | 30% [A12] | — | REQ-MEM-002, REQ-MEM-003 |
| ISP 3D noise reduction reference (read and write) | DRAM bandwidth (production) | 368 [A13] | MB/s | 0 | DDR3L-1866 x16 peak | REQ-PERF-006 |
| ISP output write | DRAM bandwidth (production) | 184 [A13] | MB/s | 0 | DDR3L-1866 x16 peak | REQ-PERF-006 |
| Main encoder (source, reference, reconstruction) | DRAM bandwidth (production) | 827 [A13] | MB/s | 0 | DDR3L-1866 x16 peak | REQ-PERF-008 |
| Scaler for sub-stream and NPU input | DRAM bandwidth (production) | 220 [A13] | MB/s | 0 | DDR3L-1866 x16 peak | REQ-PERF-010 |
| Sub-stream and JPEG encoders | DRAM bandwidth (production) | 45 [A13] | MB/s | 0 | DDR3L-1866 x16 peak | REQ-PERF-010 |
| NPU weights and activations | DRAM bandwidth (production) | 450 [A13] | MB/s | 0 | DDR3L-1866 x16 peak | REQ-PERF-001 |
| Application core, network and storage | DRAM bandwidth (production) | 200 [A13] | MB/s | 0 | DDR3L-1866 x16 peak | REQ-PERF-015 |

## 4. Technology anchors

| Anchor | Value | Used for | Source |
| --- | --- | --- | --- |
| Tiny Tapeout IHP tile | about 202 x 155 µm; 4x4 = 500,960 µm² [S4] | Pilot area root | Shuttle template |
| sg13g2_nand2_1 | 1.92 x 3.78 µm = 7.2576 µm² [S2] | Pilot logic leaves, kGE to µm² | IHP standard-cell LEF |
| sg13g2_dfrbp_1 (flip-flop with reset) | 13.92 x 3.78 µm [S2] | Accumulator register estimate | IHP standard-cell LEF |
| IHP SRAM 1024 x 16, single port | 236.80 x 336.46 µm = 79,674 µm², minimum 2x2 tiles rotated [S3] | Pilot memory leaf | Tiny Tapeout memory page |
| IHP SG13G2 core supply | 1.2 V; 130 nm BiCMOS [S6] | Pilot power leaves | IHP Open PDK README |
| Planned pilot utilisation | 50% [A1] | Tile fit | Chief-architect choice |
| 22 nm commercial node | no public cell or SRAM density read [A10] | Production area deferred; logic budgeted in kGE | none (RISK-015) |
| DDR3L-1866 x16 | 3,732 MB/s peak [A12] | DRAM bandwidth root | Chief-architect choice |

## 5. Roll-up summary

Output of `budget_rollup.py --srs docs/product-research/requirements/srs.md` for this version (every number in it is a budget row above, with that row's tags):

```text
PPA budget roll-up: docs/product-research/requirements/ppa-budget.md
Area (pilot) [µm²]
  ✓ Pilot tile (4x4): allocated 224826 of 250480 available (budget 500960, margin 250480), headroom 25654
Logic size (pilot) [kGE]
  ✓ Pilot slice logic: allocated 20 of 22.5 available (budget 25, margin 2.5), headroom 2.5
Power (pilot) [mW]
  ✓ Pilot slice: allocated 21 of 22.5 available (budget 25, margin 2.5), headroom 1.5
Idle power (pilot) [mW]
  ✓ Pilot slice, clock stopped: allocated 0.8 of 2 available (budget 2, margin 0), headroom 1.2
SRAM capacity (pilot) [KiB]
  ✓ Slice SRAM: allocated 1.5 of 2 available (budget 2, margin 0), headroom 0.5
Latency (pilot) [cycles]
  ✓ One WL-14 layer: allocated 18752 of 19000 available (budget 20000, margin 1000), headroom 248
Power (production) [mW]
  ✓ SCS-1 package on WL-12: allocated 885 of 900 available (budget 1000, margin 100), headroom 15
Idle power (production) [mW]
  ✓ SCS-1 package, idle: allocated 130 of 135 available (budget 150, margin 15), headroom 5
Retention power (production) [mW]
  ✓ SCS-1 package, standby: allocated 20 of 22.5 available (budget 25, margin 2.5), headroom 2.5
Off power (production) [mW]
  ✓ SCS-1 package, off: allocated 0.9 of 0.9 available (budget 1, margin 0.1), headroom 0
Idle entry latency (production) [ms]
  ✓ Idle entry: allocated 5 of 10 available (budget 10, margin 0), headroom 5
Idle exit latency (production) [ms]
  ✓ Idle exit: allocated 31 of 40 available (budget 50, margin 10), headroom 9
Standby entry latency (production) [ms]
  ✓ Standby entry: allocated 36 of 80 available (budget 100, margin 20), headroom 44
Standby exit latency (production) [ms]
  ✓ Standby exit to first frame: allocated 439 of 450 available (budget 500, margin 50), headroom 11
Off entry latency (production) [ms]
  ✓ Off entry: allocated 160 of 200 available (budget 200, margin 0), headroom 40
Off exit latency (production) [ms]
  ✓ Off exit (cold boot to first frame): allocated 2500 of 2700 available (budget 3000, margin 300), headroom 200
Logic size (production) [kGE]
  ✓ SCS-1 logic: allocated 5750 of 5850 available (budget 6500, margin 650), headroom 100
SRAM capacity (production) [KiB]
  ✓ On-chip SRAM: allocated 896 of 972.8 available (budget 1024, margin 51.2), headroom 76.8
DRAM bandwidth (production) [MB/s]
  ✓ DDR3L-1866 x16 peak: allocated 2294 of 2612.4 available (budget 3732, margin 1119.6), headroom 318.4
Result: PASS (0 errors, 0 warnings)
```

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md`, version 1.0 (approved at G2): caps REQ-PWR-001 to REQ-PWR-005, REQ-PWR-501, REQ-AREA-001, REQ-AREA-501, REQ-MEM-001 to REQ-MEM-005, REQ-MEM-501, REQ-PERF-013, REQ-PERF-501.
- [S2] IHP Open PDK, `sg13g2_stdcell.lef`, read 2026-12-14: sg13g2_nand2_1 SIZE 1.92 BY 3.78; sg13g2_dfrbp_1 SIZE 13.92 BY 3.78. https://github.com/IHP-GmbH/IHP-Open-PDK/blob/main/ihp-sg13g2/libs.ref/sg13g2_stdcell/lef/sg13g2_stdcell.lef
- [S3] Tiny Tapeout, memory specification, read 2026-12-14: IHP SG13G2 single-port 1024x16 SRAM 236.80 x 336.46 µm, minimum tile 2x2 when rotated. https://tinytapeout.com/specs/memory/
- [S4] Tiny Tapeout, ttihp-verilog-template `info.yaml`, read 2026-12-14: a single tile is about 202 x 155 µm; valid shapes up to 8x4. https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
- [S5] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-12 at most 1.0 W; WL-13 at most 500 ms.
- [S6] IHP, IHP-Open-PDK README, read 2026-12-14: SG13G2 130 nm BiCMOS; digital core supply 1.2 V. https://github.com/IHP-GmbH/IHP-Open-PDK

## Assumptions

- [A1] Planned utilisation of the pilot tile outline 50% (one SRAM macro and routing to the tile pins); the root margin of 50% is that utilisation, so the leaves are cell areas without placement margin.
- [A2] Pilot logic size 20 kGE (MAC array 10 kGE, requantisation 4 kGE, control and SPI 6 kGE) at 7.2576 µm² per gate [S2]: 72,576, 29,030 and 43,546 µm²; the 25 kGE root keeps room for synthesis growth. Low confidence until the open-flow synthesis of the slice.
- [A3] Margins set by the chief architect: 10% on power, logic and idle trees without synthesis data; 5% on cycle counts and SRAM capacity derived by arithmetic; 20% on short transition latencies dominated by software; 50% pilot area (utilisation, see [A1]).
- [A4] Pilot power leaves estimated for 1.2 V [S6] at the 50 MHz pilot clock (SRS [A12]); clock-stopped leakage under 1 mW. Low confidence until power analysis in the open flow.
- [A5] Pilot SRAM use: 3 x 3 x 8 x 16 = 1,152 weight bytes (1.125 KiB) and three rows of 16 pixels x 8 channels = 384 bytes (0.375 KiB) of line buffer, in the 2 KiB macro [S3].
- [A6] Pilot cycles per WL-14 layer: 16 x 16 outputs x 16 channels x 9 x 8 = 294,912 MACs ÷ 16 MACs = 18,432 cycles, plus 64 cycles of requantisation drain and 256 cycles of control.
- [A7] Production power leaves on WL-12, chief-architect estimates for 22 nm at typical silicon and 25 °C: NPU at about 13% of peak for 20 frames/s; ISP for 245 MPixel/s; encoder for 4MP@30 plus sub-stream and JPEG; application core at 1.0 GHz partly loaded; DRAM subsystem at about 2.3 GB/s including the DDR3L die. Low confidence; the S4 power model replaces them (RISK-014).
- [A8] Production idle, standby and off leaves: chief-architect estimates; DRAM self-refresh of a 2 Gb DDR3L die at room temperature about 16 mW; always-on domain with 32 KiB SRAM about 2 mW in standby and under 1 mW in off. Low confidence; quote the DRAM die's self-refresh current in S4 (RISK-011).
- [A9] Transition steps: chief-architect estimates for Linux suspend to RAM and cold boot on a single application core; the standby-exit chain (5 + 50 + 150 + 200 + 34 = 439 ms) fits the 500 ms cap with its 10% margin; cold boot 2,500 ms fits 3,000 ms.
- [A10] Production logic size by block, chief-architect estimates from typical licensable-IP sizes; Low confidence. No public 22 nm density was read, so area in mm² waits for a foundry library (RISK-015).
- [A11] Production SRAM allocation by the chief architect (SRS [A3]): 896 KiB used of 1,024 KiB.
- [A12] DDR3L-1866 on 16 bits: 1,866 MT/s x 2 bytes = 3,732 MB/s; the 30% root margin keeps the pipeline at or below 70% of peak (REQ-MEM-003, RISK-010).
- [A13] DRAM traffic per block at 2688 x 1520, 30 frames/s, 6.13 MB per YUV 4:2:0 frame (2688 x 1520 x 1.5 bytes): ISP output 6.13 x 30 = 184 MB/s; 3D noise reduction reads and writes a 12-bit packed reference (1.5 bytes per pixel), 2 x 184 = 368 MB/s; main encoder reads the source (184), about 2.5 reference frames (460) and writes the reconstruction (184), 827 MB/s; scaler reads the frame (184) and writes the sub-stream (640 x 360 x 1.5 x 30 = 10 MB/s) and the NPU input (640 x 640 x 3 x 20 = 25 MB/s), about 220 MB/s; sub-stream and JPEG encoders 45 MB/s; NPU 2.6 MB of INT8 weights x 20 = 52 MB/s plus about 20 MB of activation spill per frame x 20 = 400 MB/s, 450 MB/s; application core, network and storage 200 MB/s. Total 2,294 MB/s, 61% of peak.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | chief-architect | First draft: pilot area, logic, power, SRAM and cycle trees; production power, idle, standby, off, transition latency, logic size, SRAM and DRAM bandwidth trees |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G2 (auto) |
