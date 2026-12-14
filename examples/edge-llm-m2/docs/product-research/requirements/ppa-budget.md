# PPA budget: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-PPA-BUDGET | 1.0 | Approved | 2026-12-14 | chief-architect |

**Inputs:** `srs.md` (version 1.0), `workload-catalogue.md` (version 1.0), `nre-cost-model.md` (version 1.0, die-size estimate and tile fit), ADR-0001.

## 1. How to read this budget

- One Budget table per metric and scope; each metric is one tree whose root carries the SRS cap and whose children must sum to at most the parent minus its margin (`budget_valid`).
- Throughput targets are budgeted as time or energy per unit (time per token, energy per token), because tokens/s and TOPS do not add.
- Leaves carry `[S#]` when they come from a cited document or anchor and `[A#]` when they are estimates; the assumption states the method and confidence.
- Two levels only; S4 and S5 refine the leaves.

## 2. Pilot tile budgets

**Tile fit.** The pilot is a Sky130 design on Tiny Tapeout TTSKY27a in estimate mode. One tile is about 167 x 108 µm [S1]; the largest configuration, 8x2, is about 16 × 18,036 µm² = 288,576 µm² [S1][A1], the root below. Tiny Tapeout's own guidance is about 320 flip-flops or up to 512 latch bits per tile [S3], so flip-flop and latch storage is budgeted at those densities and logic at the cell area ÷ 60% utilisation [A2]. The leaves sum to about 212,000 µm², which fits 8x2 after a 15% margin; 6x2 (about 216,000 µm²) does not leave the margin, so the suggestion is 8x2 in one slot (ADR-0004).

### Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile | Area (pilot) | 288576 [S1][A1] | µm² | 15% [A3] | — | REQ-AREA-002 |
| MAC slice | Area (pilot) | 27527 [S2][A4] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-NUM-008 |
| Nonlinear units | Area (pilot) | 56303 [S2][A4] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-NUM-004 |
| Control and weight stream | Area (pilot) | 18768 [S2][A4] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-IF-006 |
| Latch storage | Area (pilot) | 95232 [S3][A5] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-MEM-006 |
| Flip-flop scratch | Area (pilot) | 14438 [S3][A5] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-MEM-006 |

### Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile | Power (pilot) | 10 [A6] | mW | 20% [A3] | — | REQ-PWR-008 |
| MAC slice | Power (pilot) | 1.0 [A6] | mW | 0 | Pilot tile | REQ-PWR-008 |
| Nonlinear units | Power (pilot) | 1.5 [A6] | mW | 0 | Pilot tile | REQ-PWR-008 |
| Control and weight stream | Power (pilot) | 0.5 [A6] | mW | 0 | Pilot tile | REQ-PWR-008 |
| Latch and flip-flop storage | Power (pilot) | 1.0 [A6] | mW | 0 | Pilot tile | REQ-PWR-008 |

## 3. Production budgets

### Power (production)

Worst case: prefill at the full W4A8 rate with concurrent DRAM traffic, at 70 °C ambient.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Module | Power (production) | 5000 [A7] | mW | 10% [A3] | — | REQ-PWR-001, REQ-PWR-007 |
| NPU cluster | Power (production) | 1500 [A8] | mW | 0 | Module | REQ-PWR-001, REQ-PERF-002 |
| On-chip SRAM | Power (production) | 300 [A8] | mW | 0 | Module | REQ-PWR-001, REQ-MEM-004 |
| LPDDR4X devices | Power (production) | 800 [A9] | mW | 0 | Module | REQ-PWR-001, REQ-MEM-002 |
| LPDDR4X controller and PHY | Power (production) | 400 [A9] | mW | 0 | Module | REQ-PWR-001, REQ-IF-003 |
| PCIe controller and PHY | Power (production) | 300 [A10] | mW | 0 | Module | REQ-PWR-001, REQ-IF-001 |
| Control core and always-on | Power (production) | 150 [A10] | mW | 0 | Module | REQ-PWR-001 |
| Regulator losses | Power (production) | 610 [A11] | mW | 0 | Module | REQ-PWR-001, REQ-PWR-007 |

### Decode power (production)

Average module power while running WL-01 (Llama 3.2 3B decode at 8 tokens/s).

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Module on WL-01 | Decode power (production) | 3000 [A7] | mW | 10% [A3] | — | REQ-PWR-002 |
| LPDDR4X devices | Decode power (production) | 600 [A9] | mW | 0 | Module on WL-01 | REQ-PWR-002, REQ-MEM-003 |
| LPDDR4X controller and PHY | Decode power (production) | 350 [A9] | mW | 0 | Module on WL-01 | REQ-PWR-002 |
| NPU cluster | Decode power (production) | 250 [A8] | mW | 0 | Module on WL-01 | REQ-PWR-002 |
| On-chip SRAM | Decode power (production) | 150 [A8] | mW | 0 | Module on WL-01 | REQ-PWR-002 |
| PCIe controller and PHY | Decode power (production) | 250 [A10] | mW | 0 | Module on WL-01 | REQ-PWR-002 |
| Control core and always-on | Decode power (production) | 100 [A10] | mW | 0 | Module on WL-01 | REQ-PWR-002 |
| Regulator losses | Decode power (production) | 380 [A11] | mW | 0 | Module on WL-01 | REQ-PWR-002 |

### Energy per token (production)

The WL-10 target of 2.5 tokens/J is 400 mJ per token; the children are the decode-power leaves divided by 8 tokens/s [A12].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Token on WL-10 | Energy per token (production) | 400 [A12] | mJ/token | 10% [A3] | — | REQ-PWR-005 |
| LPDDR4X devices | Energy per token (production) | 75 [A12] | mJ/token | 0 | Token on WL-10 | REQ-PWR-005 |
| LPDDR4X controller and PHY | Energy per token (production) | 43.75 [A12] | mJ/token | 0 | Token on WL-10 | REQ-PWR-005 |
| NPU cluster | Energy per token (production) | 31.25 [A12] | mJ/token | 0 | Token on WL-10 | REQ-PWR-005 |
| On-chip SRAM | Energy per token (production) | 18.75 [A12] | mJ/token | 0 | Token on WL-10 | REQ-PWR-005 |
| PCIe controller and PHY | Energy per token (production) | 31.25 [A12] | mJ/token | 0 | Token on WL-10 | REQ-PWR-005 |
| Control core and always-on | Energy per token (production) | 12.5 [A12] | mJ/token | 0 | Token on WL-10 | REQ-PWR-005 |
| Regulator losses | Energy per token (production) | 47.5 [A12] | mJ/token | 0 | Token on WL-10 | REQ-PWR-005 |

### Idle power (production)

Idle: NPU clocks gated, SRAM powered, DRAM in self-refresh, PCIe link in L1.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Module idle | Idle power (production) | 400 [A13] | mW | 10% [A3] | — | REQ-PWR-003 |
| DRAM self-refresh | Idle power (production) | 30 [A13] | mW | 0 | Module idle | REQ-PWR-003 |
| PCIe PHY in L1 | Idle power (production) | 60 [A13] | mW | 0 | Module idle | REQ-PWR-003 |
| NPU and SRAM leakage | Idle power (production) | 120 [A13] | mW | 0 | Module idle | REQ-PWR-003 |
| Control core and always-on | Idle power (production) | 50 [A13] | mW | 0 | Module idle | REQ-PWR-003 |
| Regulator quiescent and losses | Idle power (production) | 60 [A13] | mW | 0 | Module idle | REQ-PWR-003 |

### Retention power (production)

Standby (D3hot): NPU and SRAM power-gated, model weights kept in DRAM self-refresh, PCIe in L1.2.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Module standby | Retention power (production) | 150 [A13] | mW | 10% [A3] | — | REQ-PWR-004 |
| DRAM self-refresh | Retention power (production) | 30 [A13] | mW | 0 | Module standby | REQ-PWR-004, REQ-MEM-001 |
| Always-on logic and PCIe in L1.2 | Retention power (production) | 40 [A13] | mW | 0 | Module standby | REQ-PWR-004 |
| Regulator quiescent | Retention power (production) | 40 [A13] | mW | 0 | Module standby | REQ-PWR-004 |

### Transition latency (production)

One tree per transition of the states in `power-states.md`; each step of the entry or wake path is a child.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Enter Idle | Idle entry latency (production) | 1000 [A14] | µs | 10% [A3] | — | REQ-PWR-003 |
| Drain command queue | Idle entry latency (production) | 500 [A14] | µs | 0 | Enter Idle | REQ-PWR-003 |
| Gate NPU clocks | Idle entry latency (production) | 10 [A14] | µs | 0 | Enter Idle | REQ-PWR-003 |
| Link L0 to L1 | Idle entry latency (production) | 100 [A14] | µs | 0 | Enter Idle | REQ-PWR-003, REQ-IF-001 |
| Wake from Idle | Idle exit latency (production) | 1000 [A14] | µs | 10% [A3] | — | REQ-PWR-003 |
| Link L1 to L0 | Idle exit latency (production) | 100 [A14] | µs | 0 | Wake from Idle | REQ-PWR-003, REQ-IF-001 |
| Ungate NPU clocks | Idle exit latency (production) | 10 [A14] | µs | 0 | Wake from Idle | REQ-PWR-003 |
| Restart command queue | Idle exit latency (production) | 50 [A14] | µs | 0 | Wake from Idle | REQ-PWR-003 |
| Enter Standby | Standby entry latency (production) | 10000 [A14] | µs | 10% [A3] | — | REQ-PWR-004 |
| Drain and save NPU context to DRAM | Standby entry latency (production) | 1500 [A14] | µs | 0 | Enter Standby | REQ-PWR-004 |
| DRAM self-refresh entry | Standby entry latency (production) | 50 [A14] | µs | 0 | Enter Standby | REQ-PWR-004 |
| Power-gate NPU and SRAM | Standby entry latency (production) | 200 [A14] | µs | 0 | Enter Standby | REQ-PWR-004 |
| Link to L1.2 | Standby entry latency (production) | 300 [A14] | µs | 0 | Enter Standby | REQ-PWR-004, REQ-IF-001 |
| Wake from Standby | Standby exit latency (production) | 20000 [A14] | µs | 10% [A3] | — | REQ-PWR-004 |
| Link L1.2 to L0 | Standby exit latency (production) | 500 [A14] | µs | 0 | Wake from Standby | REQ-PWR-004, REQ-IF-001 |
| Power ramp of the NPU domain | Standby exit latency (production) | 1000 [A14] | µs | 0 | Wake from Standby | REQ-PWR-004 |
| DRAM self-refresh exit | Standby exit latency (production) | 50 [A14] | µs | 0 | Wake from Standby | REQ-PWR-004 |
| Restore NPU context | Standby exit latency (production) | 1000 [A14] | µs | 0 | Wake from Standby | REQ-PWR-004 |
| D3hot to D0 recovery time | Standby exit latency (production) | 10000 [A14] | µs | 0 | Wake from Standby | REQ-PWR-004, REQ-IF-001 |
| Stop and lose power | Off entry latency (production) | 10000 [A15] | µs | 0 | — | REQ-PWR-001 |
| Cold start | Off exit latency (production) | 2000000 [A15] | µs | 10% [A3] | — | REQ-PWR-001, REQ-SEC-001 |
| Power ramp and reset | Off exit latency (production) | 5000 [A15] | µs | 0 | Cold start | REQ-PWR-001 |
| Boot ROM | Off exit latency (production) | 10000 [A15] | µs | 0 | Cold start | REQ-SEC-001 |
| PCIe link training and enumeration | Off exit latency (production) | 100000 [A15] | µs | 0 | Cold start | REQ-IF-001 |
| Firmware download and signature check | Off exit latency (production) | 100000 [A15] | µs | 0 | Cold start | REQ-SEC-001 |
| Reload 3B model weights | Off exit latency (production) | 761000 [A15] | µs | 0 | Cold start | REQ-MEM-001, REQ-IF-001 |

### Decode time per token (production)

The WL-01 target of 8 tokens/s is 125 ms per token.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Token on WL-01 | Decode time per token (production) | 125 [A16] | ms | 10% [A3] | — | REQ-PERF-003 |
| Weight streaming from DRAM | Decode time per token (production) | 95.1 [A16] | ms | 0 | Token on WL-01 | REQ-PERF-003, REQ-MEM-003 |
| KV-cache read | Decode time per token (production) | 2.3 [A16] | ms | 0 | Token on WL-01 | REQ-PERF-003, REQ-MEM-005 |
| Nonlinear operations and synchronisation | Decode time per token (production) | 5 [A16] | ms | 0 | Token on WL-01 | REQ-PERF-003, REQ-NUM-004 |
| Token return to the host | Decode time per token (production) | 1 [A16] | ms | 0 | Token on WL-01 | REQ-PERF-003, REQ-IF-001 |

### First-token latency (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| First token on WL-02 | First-token latency (production) | 1500 [A17] | ms | 10% [A3] | — | REQ-PERF-004 |
| Prompt transfer and setup | First-token latency (production) | 5 [A17] | ms | 0 | First token on WL-02 | REQ-PERF-004, REQ-IF-001 |
| Prefill matrix work | First-token latency (production) | 645 [A17] | ms | 0 | First token on WL-02 | REQ-PERF-004, REQ-PERF-002 |
| Prefill attention and nonlinear operations | First-token latency (production) | 50 [A17] | ms | 0 | First token on WL-02 | REQ-PERF-004, REQ-NUM-004 |
| First decode step | First-token latency (production) | 104 [A17] | ms | 0 | First token on WL-02 | REQ-PERF-004, REQ-PERF-003 |

### Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Die | Area (production) | 20 [A18] | mm² | 10% [A3] | — | REQ-AREA-001 |
| NPU MAC arrays | Area (production) | 0.5 [A19] | mm² | 0 | Die | REQ-AREA-001, REQ-PERF-001 |
| Nonlinear engines, DMA and scheduler | Area (production) | 0.3 [A19] | mm² | 0 | Die | REQ-AREA-001, REQ-NUM-004 |
| On-chip SRAM, 4 MiB | Area (production) | 4.1 [S4][A20] | mm² | 0 | Die | REQ-AREA-001, REQ-MEM-004 |
| LPDDR4X controller and PHY | Area (production) | 3.0 [A21] | mm² | 0 | Die | REQ-AREA-001, REQ-IF-003 |
| PCIe controller and PHY | Area (production) | 1.5 [A21] | mm² | 0 | Die | REQ-AREA-001, REQ-IF-001 |
| Control core, boot ROM, OTP and always-on | Area (production) | 0.6 [A19] | mm² | 0 | Die | REQ-AREA-001, REQ-SEC-002 |
| IO ring, PLLs and spacing | Area (production) | 3.0 [A21] | mm² | 0 | Die | REQ-AREA-001 |

### SRAM capacity (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| On-chip SRAM | SRAM capacity (production) | 4096 [A8] | KiB | 128 [A3] | — | REQ-MEM-004 |
| Weight double buffer | SRAM capacity (production) | 1024 [A22] | KiB | 0 | On-chip SRAM | REQ-MEM-004, REQ-MEM-003 |
| Prefill activation tiles | SRAM capacity (production) | 1536 [A22] | KiB | 0 | On-chip SRAM | REQ-MEM-004, REQ-PERF-004 |
| KV-cache window | SRAM capacity (production) | 1024 [A22] | KiB | 0 | On-chip SRAM | REQ-MEM-004, REQ-MEM-005 |
| Vision feature buffers | SRAM capacity (production) | 256 [A22] | KiB | 0 | On-chip SRAM | REQ-MEM-004, REQ-PERF-010 |
| Firmware and control data | SRAM capacity (production) | 128 [A22] | KiB | 0 | On-chip SRAM | REQ-MEM-004 |

### DRAM capacity (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Module DRAM | DRAM capacity (production) | 4096 [A23] | MiB | 10% [A3] | — | REQ-MEM-001 |
| Llama 3.2 3B 4-bit weights | DRAM capacity (production) | 2322 [S5][A23] | MiB | 0 | Module DRAM | REQ-MEM-001, REQ-PERF-003 |
| KV cache, 4096 tokens | DRAM capacity (production) | 224 [A23] | MiB | 0 | Module DRAM | REQ-MEM-005 |
| Vision models and frame buffers | DRAM capacity (production) | 128 [A23] | MiB | 0 | Module DRAM | REQ-PERF-011 |
| Firmware and runtime | DRAM capacity (production) | 256 [A23] | MiB | 0 | Module DRAM | REQ-SW-001 |
| Activation spill | DRAM capacity (production) | 256 [A23] | MiB | 0 | Module DRAM | REQ-PERF-008 |

### DRAM bandwidth (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| LPDDR4X interface | DRAM bandwidth (production) | 34.1 [S6][A24] | GB/s | 25% [A24] | — | REQ-MEM-002 |
| Weight streaming at 8 tokens/s | DRAM bandwidth (production) | 19.5 [S5][A24] | GB/s | 0 | LPDDR4X interface | REQ-MEM-003, REQ-PERF-003 |
| KV-cache traffic | DRAM bandwidth (production) | 0.5 [A24] | GB/s | 0 | LPDDR4X interface | REQ-MEM-005 |
| Concurrent detection, one stream | DRAM bandwidth (production) | 1.5 [A24] | GB/s | 0 | LPDDR4X interface | REQ-PERF-013 |
| Host DMA | DRAM bandwidth (production) | 0.5 [A24] | GB/s | 0 | LPDDR4X interface | REQ-IF-001 |
| Firmware and other | DRAM bandwidth (production) | 0.3 [A24] | GB/s | 0 | LPDDR4X interface | REQ-SW-001 |

## 4. Technology anchors

| Anchor | Value | Use | Source |
| --- | --- | --- | --- |
| sky130_fd_sc_hd__nand2_1 cell area | 3.7536 µm² | Pilot logic area per NAND2 equivalent | [S2] |
| sky130_fd_sc_hd__dfxtp_1 cell area | 20.0192 µm² | Pilot flip-flop area | [S2] |
| Tiny Tapeout Sky130 tile | about 167 x 108 µm; 1x1 to 8x2 | Pilot outline | [S1] |
| Flip-flops per Tiny Tapeout tile | about 320 (40 bytes) | Placed flip-flop density | [S3] |
| Latch bits per Tiny Tapeout tile | up to 512, using 88% of the tile in the cited example | Placed latch density | [S3] |
| 16nm high-density SRAM bitcell | about 0.074 µm² (table label inferred) | Production SRAM area, Low confidence | [S4] |
| 16nm/12nm logic density | no sourced anchor found | Production logic area, Low confidence ([A19]); RISK-015 | — |

## 5. Roll-up summary

Output of `budget_rollup.py --srs srs.md` on the version approved for G2 (2026-12-14). The tightest trees are SRAM capacity (zero headroom after its 128 KiB reserve), decode time per token (9.1 ms headroom after the margin) and Area (pilot) (about 33,000 µm² after the margin).

```text
PPA budget roll-up: docs/product-research/requirements/ppa-budget.md
Area (pilot) [µm²]
  ✓ Pilot tile: allocated 212268 of 245289.6 available (budget 288576, margin 43286.4), headroom 33021.6
Power (pilot) [mW]
  ✓ Pilot tile: allocated 4 of 8 available (budget 10, margin 2), headroom 4
Power (production) [mW]
  ✓ Module: allocated 4060 of 4500 available (budget 5000, margin 500), headroom 440
Decode power (production) [mW]
  ✓ Module on WL-01: allocated 2080 of 2700 available (budget 3000, margin 300), headroom 620
Energy per token (production) [mJ/token]
  ✓ Token on WL-10: allocated 260 of 360 available (budget 400, margin 40), headroom 100
Idle power (production) [mW]
  ✓ Module idle: allocated 320 of 360 available (budget 400, margin 40), headroom 40
Retention power (production) [mW]
  ✓ Module standby: allocated 110 of 135 available (budget 150, margin 15), headroom 25
Idle entry latency (production) [µs]
  ✓ Enter Idle: allocated 610 of 900 available (budget 1000, margin 100), headroom 290
Idle exit latency (production) [µs]
  ✓ Wake from Idle: allocated 160 of 900 available (budget 1000, margin 100), headroom 740
Standby entry latency (production) [µs]
  ✓ Enter Standby: allocated 2050 of 9000 available (budget 10000, margin 1000), headroom 6950
Standby exit latency (production) [µs]
  ✓ Wake from Standby: allocated 12550 of 18000 available (budget 20000, margin 2000), headroom 5450
Off exit latency (production) [µs]
  ✓ Cold start: allocated 976000 of 1800000 available (budget 2000000, margin 200000), headroom 824000
Decode time per token (production) [ms]
  ✓ Token on WL-01: allocated 103.4 of 112.5 available (budget 125, margin 12.5), headroom 9.1
First-token latency (production) [ms]
  ✓ First token on WL-02: allocated 804 of 1350 available (budget 1500, margin 150), headroom 546
Area (production) [mm²]
  ✓ Die: allocated 13 of 18 available (budget 20, margin 2), headroom 5
SRAM capacity (production) [KiB]
  ✓ On-chip SRAM: allocated 3968 of 3968 available (budget 4096, margin 128), headroom 0
DRAM capacity (production) [MiB]
  ✓ Module DRAM: allocated 3186 of 3686.4 available (budget 4096, margin 409.6), headroom 500.4
DRAM bandwidth (production) [GB/s]
  ✓ LPDDR4X interface: allocated 22.3 of 25.575 available (budget 34.1, margin 8.525), headroom 3.275
Result: PASS (0 errors, 0 warnings)
```

## Sources

- [S1] Tiny Tapeout ttsky-verilog-template `info.yaml`, read 2026-12-14 (copy dated 2026-11-04): a single tile is about 167 x 108 µm; valid sizes 1x1 to 8x2. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S2] SkyWater PDK sky130_fd_sc_hd liberty data, read 2026-12-14: nand2_1 area 3.7536 µm² (https://foss-eda-tools.googlesource.com/skywater-pdk/libs/sky130_fd_sc_hd/+/23c9281bdb9d2bbcc75a2efa0b8077ec9f77fca6/cells/nand2/sky130_fd_sc_hd__nand2_1__ff_100C_1v95.lib.json); dfxtp_1 area 20.0192 µm² (https://foss-eda-tools.googlesource.com/skywater-pdk/libs/sky130_fd_sc_hd/+/e95890ac25f7109e8cb0347b586a41edb48f52f3/cells/dfxtp/sky130_fd_sc_hd__dfxtp_1__tt_025C_1v80.lib.json)
- [S3] Tiny Tapeout memory specification, read 2026-12-14: about 320 DFFs (40 bytes) per tile as a rule of thumb; up to 512 latch bits in one tile, the 64-byte latch example using 88% of a tile. https://tinytapeout.com/specs/memory/
- [S4] WikiChip, "16 nm lithography process", read 2026-12-14: a 0.074 µm² SRAM bitcell value in the TSMC column (unlabelled in the copy read). https://en.wikichip.org/wiki/16_nm
- [S5] Meta, Llama 3.2 1B model card, read 2026-12-14: 3B SpinQuant file of 2,435 MB; 3.21B parameters. https://huggingface.co/meta-llama/Llama-3.2-1B
- [S6] Micron, LPDDR4X/LPDDR4 SDRAM datasheet (z42m), Rev. I 04/2023, read 2026-12-14: 4266 Mb/s per pin. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8606/z42m-embedded-lpddr4x-lpddr4.pdf

## Assumptions

- [A1] Pilot outline: 16 × 167 µm × 108 µm = 288,576 µm²; the real 8x2 outline includes the spacing between tiles and is somewhat larger, so this is conservative. Suggested configuration 8x2 in one slot (ADR-0004).
- [A2] Pilot logic placed at 60% utilisation (Tiny Tapeout examples reach 70% to 76% [S3]); storage placed at Tiny Tapeout's per-tile densities, which already include routing.
- [A3] Margins set by the chief architect: 15% on the pilot area (no synthesis yet), 20% on pilot power, 10% on production power, energy, latency, area and DRAM capacity (estimates without silicon), 128 KiB on SRAM capacity (a whole macro bank), 25% on DRAM bandwidth (refresh, page misses and read-write turnaround).
- [A4] Pilot logic leaves = NAND2 equivalents × 3.7536 µm² ÷ 0.6: MAC slice 4,400 (8 W4A8 MACs with 24-bit accumulators at about 550 each) → 27,527 µm²; nonlinear units 9,000 → 56,303 µm²; control and weight stream 3,000 → 18,768 µm². Team estimates before RTL; Medium confidence.
- [A5] Pilot storage leaves: 3,072 latch bits × (18,036 µm² × 0.88 ÷ 512) ≈ 95,232 µm²; 256 flip-flops × (18,036 µm² ÷ 320) ≈ 14,438 µm²; Medium confidence.
- [A6] Pilot power leaves estimated from about 20,000 gate equivalents switching at 20 MHz at 1.8 V; the 10 mW root is a cap well above the expected total of a few milliwatts; Low confidence until gate-level power analysis.
- [A7] Roots from REQ-PWR-001 (5 W maximum) and REQ-PWR-002 (3 W on WL-01), the MVP scope in the MRD.
- [A8] NPU and SRAM power at a 16nm/12nm node: about 1.5 W for 20.48 W4A8 TOPS at full rate and 0.25 W during memory-bound decode; SRAM 0.3 W at full rate, 0.15 W in decode; 4 MiB SRAM capacity from REQ-MEM-004. Low confidence until the S4 power model.
- [A9] LPDDR4X power: devices about 0.6 W at the 19.5 GB/s of decode and 0.8 W at higher prefill traffic; controller and PHY 0.35 to 0.4 W. Low confidence; S4 uses the DRAM vendor's power calculator.
- [A10] PCIe Gen3 x4 controller and PHY 0.25 to 0.3 W active; control core and always-on 0.1 to 0.15 W. Low confidence.
- [A11] Regulator losses at about 85% conversion efficiency from 3.3 V: 3,450 mW of loads ÷ 0.85 − 3,450 ≈ 610 mW (maximum); 2,000 mW ÷ 0.85 − 2,000 ≈ 350 mW, rounded up to 380 mW (decode).
- [A12] Energy per token = decode-power leaf ÷ 8 tokens/s (WL-01); 400 mJ/token = 1 ÷ 2.5 tokens/J (WL-10).
- [A13] Idle and standby leaves: DRAM self-refresh about 30 mW for two devices, PCIe PHY in L1 about 60 mW, NPU and SRAM leakage about 120 mW when powered, always-on logic 40 to 50 mW, regulator quiescent 40 to 60 mW; Low confidence.
- [A14] Transition steps estimated by the chief architect; the 10 ms D3hot-to-D0 recovery is the PCIe convention the host waits for; S4 replaces estimates with firmware timing.
- [A15] Cold start: power ramp 5 ms, boot ROM 10 ms, link training and enumeration 100 ms, firmware download and verification 100 ms, model reload of 2.435 GB at about 3.2 GB/s effective PCIe Gen3 x4 throughput ≈ 761 ms; root 2 s set by the product manager.
- [A16] Decode time: 2.435 GB ÷ (34.1 GB/s × 0.75 efficiency) ≈ 95.1 ms; KV read of about 58.7 MB at 1024 tokens ÷ 25.6 GB/s ≈ 2.3 ms; 5 ms for nonlinear operations and synchronisation; 1 ms to return the token; root 1 ÷ 8 tokens/s = 125 ms.
- [A17] First token: prefill 2 × 3.21 × 10^9 × 1024 ≈ 6.57 × 10^12 operations at 50% of 20.48 TOPS ≈ 641 ms, rounded to 645 ms; attention and nonlinear operations 50 ms; one decode step 104 ms; root 1.5 s from REQ-PERF-004.
- [A18] Die area cap of 20 mm² from REQ-AREA-001.
- [A19] Production logic at about 0.28 mm² per million gate equivalents placed (no sourced 16nm/12nm density was found; RISK-015): MAC arrays of about 1.8 million gate equivalents (5,120 MACs at about 350 each) → 0.5 mm²; nonlinear engines, DMA and scheduler about 1 million → 0.3 mm²; control core, boot ROM, OTP and always-on 0.6 mm². Low confidence.
- [A20] SRAM: 4 MiB = 33.55 Mbit × 0.074 µm² ≈ 2.48 mm² of bitcells [S4], ÷ 0.6 array efficiency ≈ 4.1 mm²; Low confidence.
- [A21] Hard IP and ring areas: LPDDR4X x64 controller and PHY 3.0 mm², PCIe Gen3 x4 controller and PHY 1.5 mm², IO ring, PLLs and spacing 3.0 mm²; estimates pending IP vendor data; Low confidence.
- [A22] SRAM split chosen by the chief architect: a 1 MiB weight double buffer streams one layer slice while the next loads; 1.5 MiB of prefill activation tiles for 1024 tokens; a 1 MiB KV window; 256 KiB for vision feature tiles; 128 KiB for firmware and control.
- [A23] DRAM capacity: 4 GB = 4,096 MiB; the 2,435 MB 3B file is 2,322 MiB [S5]; KV cache 235 MB ≈ 224 MiB (srs.md section 5); other leaves estimated by the chief architect.
- [A24] DRAM bandwidth root 4266 MT/s × 64 bits ÷ 8 = 34.1 GB/s [S6] with a 25% reserve; weight streaming 8 tokens/s × 2.435 GB = 19.5 GB/s [S5]; other leaves estimated.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | chief-architect | First draft: pilot area and power trees; production power, decode power, energy, idle, retention, transition latency, decode time, first-token, area, SRAM, DRAM capacity and bandwidth trees |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
