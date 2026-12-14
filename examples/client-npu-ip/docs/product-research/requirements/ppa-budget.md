# PPA budget: client NPU IP (CN-4K)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-PPA-BUDGET | 1.0 | Approved | 2026-12-14 | chief-architect |

**Product:** CN-4K, the MVP configuration of a licensable client NPU IP core
**Inputs:** `docs/product-research/requirements/srs.md` (0.2), `docs/product-research/concept/workload-catalogue.md` (1.0), `docs/product-research/concept/nre-cost-model.md` (1.0), ADR-0001

## 1. How to read this budget

- Each `Metric` value is one budget tree, written `<Quantity> (<scope>)` where the scope is `pilot` or `production`.
- Budgets are additive caps: power, area, latency of serial stages, cycles, memory capacity or a bandwidth share. At every parent: children sum ≤ parent budget − parent margin.
- `Margin` is an absolute value in the unit or a percentage of the row's own budget, held at that level.
- The root of each tree has `—` as its parent and links to the `REQ-` that sets the cap.
- The production trees budget the reference configuration a licensee receives (one core, 2,048 KiB local SRAM) on a 5 nm-class reference node [A1]; licensees re-budget on their own node.
- The Idle power, Retention power, Off power, SRAM capacity and transition-latency trees feed `power-states.md`; the SRAM capacity and DRAM bandwidth trees feed `interfaces.md`.

## 2. Pilot tile budgets

**Tile fit.** The pilot is a SkyWater Sky130 design on Tiny Tapeout TTSKY27a, and the state's `tile` is fixed at 4x2. One tile is about 167 × 108 µm [S1], so 4x2 is taken as 8 × 167 × 108 µm = 144,288 µm² [S1], the area `tile_fit.py` uses; the analog-template outlines suggest the real 4x2 outline, with its routing channel, is slightly larger [A2], so this root is conservative. The root margin of 40% [S2] is the space the template's 60% placement density leaves for routing, so the leaves must fit in 86,573 µm² [S1][S2]. The fit plan that brings the leaves under that line is ADR-0001: a 4 × 4 array, one time-multiplexed requantisation unit, operand streaming with 192 skew bits, and a reduced softmax and RMSNorm unit [S6]. Fill is 92.7% of the usable area [S1][S2][A3]; Tiny Tapeout users report placement densities up to 80% working [S2], which is the headroom behind RISK-008.

### Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile (4x2) | Area (pilot) | 144288 [S1] | µm² | 40% [S2] | — | REQ-AREA-002 |
| MAC array (4 × 4) | Area (pilot) | 44000 [A3] | µm² | 0 | Pilot tile (4x2) | REQ-PERF-012, REQ-NUM-001, REQ-NUM-002 |
| Skew registers (192 bits) | Area (pilot) | 3844 [S4][A3] | µm² | 0 | Pilot tile (4x2) | REQ-MEM-005 |
| Requantisation unit | Area (pilot) | 7000 [A3] | µm² | 0 | Pilot tile (4x2) | REQ-NUM-001 |
| Non-GEMM unit (softmax, RMSNorm) | Area (pilot) | 13100 [A3] | µm² | 0 | Pilot tile (4x2) | REQ-NUM-008 |
| Control and IO | Area (pilot) | 12400 [A3] | µm² | 0 | Pilot tile (4x2) | REQ-IF-005, REQ-IF-006, REQ-DBG-002 |

### Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile (4x2) | Power (pilot) | 10 [A4] | mW | 2 [A4] | — | REQ-PWR-006 |
| MAC array (4 × 4) | Power (pilot) | 3.0 [A4] | mW | 0 | Pilot tile (4x2) | REQ-PERF-012 |
| Non-GEMM unit (softmax, RMSNorm) | Power (pilot) | 1.0 [A4] | mW | 0 | Pilot tile (4x2) | REQ-NUM-008 |
| Requantisation unit | Power (pilot) | 0.5 [A4] | mW | 0 | Pilot tile (4x2) | REQ-NUM-001 |
| Control and IO | Power (pilot) | 1.5 [A4] | mW | 0 | Pilot tile (4x2) | REQ-IF-006 |
| Clock tree | Power (pilot) | 1.5 [A4] | mW | 0 | Pilot tile (4x2) | REQ-CLK-002 |

### Idle power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile, clock stopped | Idle power (pilot) | 0.05 [A5] | mW | 0.01 [A5] | — | REQ-PWR-008 |
| Logic leakage | Idle power (pilot) | 0.03 [A5] | mW | 0 | Pilot tile, clock stopped | REQ-PWR-008 |
| IO leakage | Idle power (pilot) | 0.005 [A5] | mW | 0 | Pilot tile, clock stopped | REQ-PWR-008 |

### Latency (pilot)

WL-13 forward pass, serial stages, in cycles at 50 MHz [S3].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-13 forward pass | Latency (pilot) | 50000 [A6] | cycles | 5000 [A6] | — | REQ-PERF-013 |
| Weight streaming | Latency (pilot) | 16384 [A6] | cycles | 0 | WL-13 forward pass | REQ-MEM-005 |
| Activation streaming | Latency (pilot) | 4096 [A6] | cycles | 0 | WL-13 forward pass | REQ-MEM-005 |
| GEMM compute | Latency (pilot) | 8192 [A6] | cycles | 0 | WL-13 forward pass | REQ-PERF-012 |
| Softmax and RMSNorm | Latency (pilot) | 4096 [A6] | cycles | 0 | WL-13 forward pass | REQ-NUM-008 |
| Output drain over SPI | Latency (pilot) | 8192 [A6] | cycles | 0 | WL-13 forward pass | REQ-IF-006 |

## 3. Production budgets

Reference configuration: one CN-4K core, 4,096 INT8 MACs per cycle at 1.25 GHz, 2,048 KiB local SRAM, on a 5 nm-class node at nominal voltage and the typical corner [A1].

### Power (production)

Peak INT8 throughput on WL-11.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| CN-4K core, peak | Power (production) | 1500 [A7] | mW | 150 [A7] | — | REQ-PWR-001 |
| MAC array | Power (production) | 800 [A7] | mW | 0 | CN-4K core, peak | REQ-PERF-001 |
| Local SRAM | Power (production) | 250 [A7] | mW | 0 | CN-4K core, peak | REQ-MEM-001 |
| Non-GEMM unit | Power (production) | 80 [A7] | mW | 0 | CN-4K core, peak | REQ-NUM-008, REQ-NUM-009 |
| DMA and AXI ports | Power (production) | 120 [A7] | mW | 0 | CN-4K core, peak | REQ-MEM-003, REQ-IF-001 |
| Control processor and sequencer | Power (production) | 50 [A7] | mW | 0 | CN-4K core, peak | REQ-SEC-003 |
| Clock tree and leakage | Power (production) | 50 [A7] | mW | 0 | CN-4K core, peak | REQ-CLK-001 |

### Idle power (production)

D0-idle: powered, all sub-block clocks gated.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| CN-4K core, D0-idle | Idle power (production) | 20 [A8] | mW | 2 [A8] | — | REQ-PWR-003 |
| Local SRAM leakage | Idle power (production) | 10 [A8] | mW | 0 | CN-4K core, D0-idle | REQ-MEM-001 |
| Logic leakage | Idle power (production) | 5 [A8] | mW | 0 | CN-4K core, D0-idle | REQ-CLK-003 |
| Always-on control | Idle power (production) | 2 [A8] | mW | 0 | CN-4K core, D0-idle | REQ-IF-004 |

### Retention power (production)

Retention: compute and most SRAM power-gated; 64 KiB [A11] of firmware and descriptor SRAM retained.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| CN-4K core, Retention | Retention power (production) | 0.5 [A8] | mW | 0.1 [A8] | — | REQ-PWR-004 |
| Retained firmware and descriptor SRAM (64 KiB) | Retention power (production) | 0.3 [A8] | mW | 0 | CN-4K core, Retention | REQ-PWR-004 |
| Always-on wake logic | Retention power (production) | 0.1 [A8] | mW | 0 | CN-4K core, Retention | REQ-IF-004 |

### Off power (production)

Off: every domain power-gated, nothing retained.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| CN-4K core, Off | Off power (production) | 0.05 [A8] | mW | 0.01 [A8] | — | REQ-PWR-005 |
| Power-switch leakage | Off power (production) | 0.04 [A8] | mW | 0 | CN-4K core, Off | REQ-PWR-005 |

### Transition latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| D0-idle entry | D0-idle entry latency (production) | 5 [A9] | µs | 1 [A9] | — | REQ-PWR-005 |
| Gate sub-block clocks | D0-idle entry latency (production) | 1 [A9] | µs | 0 | D0-idle entry | REQ-CLK-003 |

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| D0-idle exit | D0-idle exit latency (production) | 10 [A9] | µs | 2 [A9] | — | REQ-PWR-005 |
| Ungate clocks | D0-idle exit latency (production) | 1 [A9] | µs | 0 | D0-idle exit | REQ-CLK-003 |
| Restart pipelines | D0-idle exit latency (production) | 2 [A9] | µs | 0 | D0-idle exit | REQ-PWR-005 |

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Retention entry | Retention entry latency (production) | 100 [A9] | µs | 10 [A9] | — | REQ-PWR-005 |
| Drain DMA | Retention entry latency (production) | 20 [A9] | µs | 0 | Retention entry | REQ-MEM-003 |
| Save context to retained SRAM | Retention entry latency (production) | 30 [A9] | µs | 0 | Retention entry | REQ-PWR-004 |
| Isolate and power-gate | Retention entry latency (production) | 10 [A9] | µs | 0 | Retention entry | REQ-IF-004 |

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Retention exit | Retention exit latency (production) | 200 [A9] | µs | 20 [A9] | — | REQ-PWR-005 |
| Power ramp | Retention exit latency (production) | 50 [A9] | µs | 0 | Retention exit | REQ-IF-004 |
| Restore context | Retention exit latency (production) | 50 [A9] | µs | 0 | Retention exit | REQ-PWR-004 |
| Resume firmware | Retention exit latency (production) | 30 [A9] | µs | 0 | Retention exit | REQ-SEC-003 |

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Off entry | Off entry latency (production) | 100 [A9] | µs | 10 [A9] | — | REQ-PWR-005 |
| Drain DMA | Off entry latency (production) | 20 [A9] | µs | 0 | Off entry | REQ-MEM-003 |
| Isolate and power-gate | Off entry latency (production) | 10 [A9] | µs | 0 | Off entry | REQ-IF-004 |

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Off exit | Off exit latency (production) | 2000 [A9] | µs | 200 [A9] | — | REQ-PWR-005 |
| Power ramp | Off exit latency (production) | 50 [A9] | µs | 0 | Off exit | REQ-IF-004 |
| Firmware load | Off exit latency (production) | 1000 [A9] | µs | 0 | Off exit | REQ-SEC-003 |
| Firmware authentication by the SoC root of trust | Off exit latency (production) | 500 [A9] | µs | 0 | Off exit | REQ-SEC-003 |
| Initialisation | Off exit latency (production) | 200 [A9] | µs | 0 | Off exit | REQ-PWR-005 |

### Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| CN-4K core | Area (production) | 1.5 [A10] | mm² | 0.15 [A10] | — | REQ-AREA-001 |
| MAC array (4,096 MACs, INT8, INT4 and FP16 modes) | Area (production) | 0.40 [S7][A10] | mm² | 0 | CN-4K core | REQ-PERF-001, REQ-NUM-004 |
| Local SRAM (2,048 KiB) | Area (production) | 0.55 [S8][A10] | mm² | 0 | CN-4K core | REQ-MEM-001 |
| Non-GEMM unit | Area (production) | 0.10 [A10] | mm² | 0 | CN-4K core | REQ-NUM-008, REQ-NUM-009 |
| DMA and AXI ports | Area (production) | 0.12 [A10] | mm² | 0 | CN-4K core | REQ-IF-001, REQ-MEM-003 |
| Control processor and sequencer | Area (production) | 0.08 [A10] | mm² | 0 | CN-4K core | REQ-SEC-003 |
| Debug counters and context isolation | Area (production) | 0.05 [A10] | mm² | 0 | CN-4K core | REQ-DBG-001, REQ-SEC-002 |

### SRAM capacity (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Local SRAM | SRAM capacity (production) | 2048 [A11] | KiB | 64 [A11] | — | REQ-MEM-001 |
| Weight double buffer | SRAM capacity (production) | 1024 [A11] | KiB | 0 | Local SRAM | REQ-MEM-004 |
| Activation buffers | SRAM capacity (production) | 768 [A11] | KiB | 0 | Local SRAM | REQ-PERF-006 |
| KV-cache window | SRAM capacity (production) | 128 [A11] | KiB | 0 | Local SRAM | REQ-PERF-003 |
| Firmware and descriptors (retained) | SRAM capacity (production) | 64 [A11] | KiB | 0 | Local SRAM | REQ-PWR-004 |

### DRAM bandwidth (production)

Share of the two 256-bit AXI4 manager ports.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| AXI manager ports | DRAM bandwidth (production) | 64 [A12] | GB/s | 10% [A12] | — | REQ-MEM-003 |
| Weight streaming | DRAM bandwidth (production) | 40 [A12] | GB/s | 0 | AXI manager ports | REQ-MEM-004, REQ-PERF-003 |
| Activations and KV cache | DRAM bandwidth (production) | 12 [A12] | GB/s | 0 | AXI manager ports | REQ-PERF-003 |
| Descriptors and other traffic | DRAM bandwidth (production) | 4 [A12] | GB/s | 0 | AXI manager ports | REQ-IF-001 |

### Time per token (production)

WL-01 decode, serial stages per output token; 12 tokens/s is 83.3 ms per token, budgeted as 83 ms [S3].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 token | Time per token (production) | 83 [S3] | ms | 8 [A13] | — | REQ-PERF-003 |
| Weight streaming (1.9 GB at 40 GB/s) | Time per token (production) | 47.5 [S3][A12] | ms | 0 | WL-01 token | REQ-MEM-004 |
| Attention and non-GEMM operators | Time per token (production) | 10 [A13] | ms | 0 | WL-01 token | REQ-NUM-008 |
| Runtime and driver overhead | Time per token (production) | 5 [A13] | ms | 0 | WL-01 token | REQ-SW-003 |

### Time to first token (production)

WL-02, serial stages.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-02 first token | Time to first token (production) | 0.5 [S3] | s | 0.03 [A13] | — | REQ-PERF-004 |
| Host transfer and tokenisation | Time to first token (production) | 0.02 [A13] | s | 0 | WL-02 first token | REQ-SW-003 |
| Prefill (128 tokens) | Time to first token (production) | 0.38 [S3] | s | 0 | WL-02 first token | REQ-PERF-001 |
| First decode step | Time to first token (production) | 0.07 [A13] | s | 0 | WL-02 first token | REQ-PERF-003 |

## 4. Technology anchors

| Anchor | Value | Use | Source |
| --- | --- | --- | --- |
| Sky130 NAND2 (`sky130_fd_sc_hd__nand2_1`) | 3.7536 µm² | Pilot logic leaves | [S5] |
| Sky130 D flip-flop (`sky130_fd_sc_hd__dfxtp_1`) | 20.0192 µm² | Pilot registers and skew bits | [S4] |
| Tiny Tapeout Sky130 tile | about 167 × 108 µm; 4x2 valid | Pilot root | [S1] |
| Tiny Tapeout template placement density | 60% (users report up to 80%) | Pilot root margin | [S2] |
| Tiny Tapeout template clock period | 20 ns (50 MHz) | Pilot clock and cycles | [S2] |
| TSMC N5 logic density | 138.2 MTr/mm² | Production MAC-array estimate | [S7] |
| TSMC N5 high-density SRAM | 0.021 µm² bitcell; about 32 Mib/mm² with assist overhead | Production SRAM estimate | [S8] |

No production NPU area, power or efficiency is published by any client NPU or IP vendor at stated conditions (competitors.md), so the production leaves are estimates with Low confidence [A7][A10]; the pilot leaves rest on Sky130 cell areas with Medium confidence [A3].

## 5. Roll-up summary

Pasted from `budget_rollup.py docs/product-research/requirements/ppa-budget.md --srs docs/product-research/requirements/srs.md`:

```text
PPA budget roll-up: docs/product-research/requirements/ppa-budget.md
Area (pilot) [µm²]
  ✓ Pilot tile (4x2): allocated 80344 of 86572.8 available (budget 144288, margin 57715.2), headroom 6228.8
Power (pilot) [mW]
  ✓ Pilot tile (4x2): allocated 7.5 of 8 available (budget 10, margin 2), headroom 0.5
Idle power (pilot) [mW]
  ✓ Pilot tile, clock stopped: allocated 0.035 of 0.04 available (budget 0.05, margin 0.01), headroom 0.005
Latency (pilot) [cycles]
  ✓ WL-13 forward pass: allocated 40960 of 45000 available (budget 50000, margin 5000), headroom 4040
Power (production) [mW]
  ✓ CN-4K core, peak: allocated 1350 of 1350 available (budget 1500, margin 150), headroom 0
Idle power (production) [mW]
  ✓ CN-4K core, D0-idle: allocated 17 of 18 available (budget 20, margin 2), headroom 1
Retention power (production) [mW]
  ✓ CN-4K core, Retention: allocated 0.4 of 0.4 available (budget 0.5, margin 0.1), headroom 0
Off power (production) [mW]
  ✓ CN-4K core, Off: allocated 0.04 of 0.04 available (budget 0.05, margin 0.01), headroom 0
D0-idle entry latency (production) [µs]
  ✓ D0-idle entry: allocated 1 of 4 available (budget 5, margin 1), headroom 3
D0-idle exit latency (production) [µs]
  ✓ D0-idle exit: allocated 3 of 8 available (budget 10, margin 2), headroom 5
Retention entry latency (production) [µs]
  ✓ Retention entry: allocated 60 of 90 available (budget 100, margin 10), headroom 30
Retention exit latency (production) [µs]
  ✓ Retention exit: allocated 130 of 180 available (budget 200, margin 20), headroom 50
Off entry latency (production) [µs]
  ✓ Off entry: allocated 30 of 90 available (budget 100, margin 10), headroom 60
Off exit latency (production) [µs]
  ✓ Off exit: allocated 1750 of 1800 available (budget 2000, margin 200), headroom 50
Area (production) [mm²]
  ✓ CN-4K core: allocated 1.3 of 1.35 available (budget 1.5, margin 0.15), headroom 0.05
SRAM capacity (production) [KiB]
  ✓ Local SRAM: allocated 1984 of 1984 available (budget 2048, margin 64), headroom 0
DRAM bandwidth (production) [GB/s]
  ✓ AXI manager ports: allocated 56 of 57.6 available (budget 64, margin 6.4), headroom 1.6
Time per token (production) [ms]
  ✓ WL-01 token: allocated 62.5 of 75 available (budget 83, margin 8), headroom 12.5
Time to first token (production) [s]
  ✓ WL-02 first token: allocated 0.47 of 0.47 available (budget 0.5, margin 0.03), headroom 0
Result: PASS (0 errors, 0 warnings)
```

## Sources

- [S1] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, retrieved 2026-12-14: a single tile is about 167 × 108 µm; valid tiles 1x1, 1x2, 2x2, 3x2, 4x2, 6x2 or 8x2. https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/info.yaml
- [S2] Tiny Tapeout, `ttsky-verilog-template` `src/config.json`, retrieved 2026-12-14: `PL_TARGET_DENSITY_PCT` 60, users report up to 80 working; `CLOCK_PERIOD` 20 ns (50 MHz). https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/src/config.json
- [S3] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-01 12 tokens/s with 1.9 GB of 4-bit weights per token; WL-02 0.5 s; prefill sanity check about 0.38 s for 128 tokens; WL-13 at 50 MHz.
- [S4] SkyWater `sky130_fd_sc_hd__dfxtp_1` liberty JSON (tt_100C_1v80), retrieved 2026-12-14: area 20.0192 µm². https://foss-eda-tools.googlesource.com/skywater-pdk/libs/sky130_fd_sc_hd/+/e95890ac25f7109e8cb0347b586a41edb48f52f3/cells/dfxtp/sky130_fd_sc_hd__dfxtp_1__tt_100C_1v80.lib.json
- [S5] SkyWater `sky130_fd_sc_hd__nand2_1` liberty JSON (ss_100C_1v40), retrieved 2026-12-14: area 3.7536 µm². https://foss-eda-tools.googlesource.com/skywater-pdk/libs/sky130_fd_sc_hd/+/cda3df2a40a56fbc51a320205445be338492363e/cells/nand2/sky130_fd_sc_hd__nand2_1__ss_100C_1v40.lib.json
- [S6] Project file `docs/decisions/ADR-0001-pilot-fit-plan-for-4x2-tiles.md`: fit plan and block areas.
- [S7] WikiChip, "N5" (TSMC 5 nm), retrieved 2026-12-14: logic density 138.2 MTr/mm²; high-density SRAM bitcell 0.021 µm²; about 32 Mib/mm² of cache with about 30% assist overhead. https://en.wikichip.org/wiki/N5
- [S8] Tom's Hardware, "TSMC's 3nm Node: No SRAM Scaling", 2022-12-16, retrieved 2026-12-14: N5 SRAM bitcell 0.021 µm²; about 31.8 Mib/mm² for a 0.021 µm² bitcell. https://www.tomshardware.com/news/no-sram-scaling-implies-on-more-expensive-cpus-and-gpus

## Assumptions

- [A1] Reference configuration and node: one CN-4K core at 1.25 GHz on a 5 nm-class node at nominal voltage and the typical corner (ideation A2; SRS REQ-CLK-001). Licensees on 6 nm or 3 nm re-budget.
- [A2] The analog templates give 2x2 as about 334 × 225 µm (Tiny Tapeout analog specs page, https://tinytapeout.com/specs/analog/, retrieved 2026-12-14), larger than 4 × 167 × 108 µm because of the channel between tile rows; the 4x2 outline is therefore taken as the conservative 8 × 167 × 108 µm until the TTSKY27a template is released.
- [A3] Pilot block cell areas from the gate-level count in ADR-0001 (processing element 2,750 µm², requantisation unit 7,000 µm², reduced non-GEMM unit 13,100 µm², control and IO 12,400 µm², skew registers 192 × 20.0192 µm² ≈ 3,844 µm²); fill 80,344 ÷ 86,573 = 92.7%. Medium confidence: no synthesis yet.
- [A4] Pilot power leaves estimated by the chief architect for about 21 thousand NAND2 equivalents toggling at 50 MHz at 1.8 V; cap 10 mW with 2 mW margin. Low confidence until the S6 netlist is simulated with switching activity.
- [A5] Pilot leakage with the clock stopped: about 0.035 mW for 80,000 µm² of Sky130 high-density cells at room temperature; cap 0.05 mW. Low confidence.
- [A6] Pilot WL-13 cycle budget: about 4 K parameters streamed over the 8-bit port in four passes (16,384 cycles), 16-token activations (4,096), 16 MACs per cycle compute (8,192), the softmax and RMSNorm unit (4,096) and SPI output drain (8,192); cap 50,000 cycles with 5,000 margin.
- [A7] Production peak power leaves estimated by the chief architect: about 0.16 pJ per INT8 MAC in the array at 1.25 GHz (800 mW for 10.24 TOPS), SRAM access at about a third of that, DMA and control from the bus traffic of WL-11; cap 1,500 mW, giving 10.24 ÷ 1.5 = 6.8 TOPS/W at peak. Low confidence; vendors claim 18 to 30 TOPS/W without conditions, which this budget does not rely on.
- [A8] Idle, retention and off caps set by the chief architect: D0-idle leakage of 2 MiB of SRAM and the logic about 15 mW; 64 KiB retained at about 0.3 mW; off-state switch leakage about 0.04 mW. Low confidence until library leakage data on the reference node is read.
- [A9] Transition latencies set by the chief architect from the steps listed (clock ungating in about a microsecond, context save and restore of tens of microseconds, firmware load and authentication in about 1.5 ms). Low confidence.
- [A10] Production area: MAC array of about 6,500 transistors per MAC (INT8 with INT4 and FP16 modes and pipeline registers) × 4,096 = 26.6 M transistors at 60% of the N5 logic density [S7] ≈ 0.32 mm², budgeted at 0.40 mm²; 16 Mib of SRAM at about 32 Mib/mm² [S7][S8] = 0.50 mm² plus 10% halo = 0.55 mm²; the other leaves are team estimates. Root 1.5 mm² with 0.15 mm² margin. Low confidence.
- [A11] SRAM split by what it holds: a double-buffered weight tile of 1,024 KiB, 768 KiB of activations (WL-06 and WL-11 feature maps), a 128 KiB KV-cache window, 64 KiB of firmware and descriptors that the Retention state keeps.
- [A12] Two 256-bit AXI4 ports at a 1.0 GHz fabric clock = 64 GB/s; 10% held as margin; WL-01 needs 1.9 GB × 12 = 22.8 GB/s of weight reads, so a 40 GB/s weight share leaves headroom for 8B-class decode (WL-05, 24 GB/s).
- [A13] Decode and prefill stage estimates of the chief architect: attention and non-GEMM about 10 ms per token, runtime overhead 5 ms, first decode step 70 ms, host transfer 20 ms; margins of 8 ms and 0.03 s.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | chief-architect | First draft: pilot trees with the fixed 4x2 root (area, power, idle power, latency) and production trees (power, idle, retention, off, transition latencies, area, SRAM, DRAM bandwidth, time per token, TTFT) |
| 1.0 | 2026-12-14 | example product owner | Approved for G2 (auto) |
