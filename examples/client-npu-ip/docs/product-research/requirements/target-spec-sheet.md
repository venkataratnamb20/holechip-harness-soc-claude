# CN-4K client NPU IP target specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-TARGET-SPEC-SHEET | 1.0 | Approved | 2026-12-14 | chief-architect |

**Product:** CN-4K, licensable client NPU IP core (MVP configuration) and its Sky130 pilot tile
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Target
**Derived from:** `docs/product-research/requirements/srs.md` (0.2), `docs/product-research/requirements/ppa-budget.md` (0.1), `docs/product-research/requirements/power-states.md` (0.1), `docs/product-research/requirements/interfaces.md` (0.1), `docs/product-research/competition/scorecard.md` (1.0)
**Chief architect sign-off:** reviewed the PPA budget (all trees pass `budget_rollup.py --strict`) and this sheet's roots against it on 2026-12-14; chief-architect.

> Target specification: every value is a design target traced to a `REQ-` ID, not a measured limit. Production values are for the reference configuration on a 5 nm-class reference node at the typical corner; licensees re-characterise on their own node. Pilot values are for Sky130 through Tiny Tapeout TTSKY27a.

## 1. Key features

- One NPU core of 4,096 INT8 MACs per cycle: 10.24 TOPS INT8 and 20.48 TOPS with INT4 weights at 1.25 GHz [A1] (SPEC-001, SPEC-002); four cores reach 40.96 TOPS for Copilot+ SoCs [A1] (SPEC-005).
- Native 4-bit weights with 16-bit activations, the scheme Windows uses for Phi Silica, plus INT8 and FP16 (SPEC-020 to SPEC-022).
- Fixed-function softmax, RMSNorm, GELU and SiLU unit, so no transformer operator falls back to the host (SPEC-026, SPEC-027).
- 2,048 KiB local SRAM and two 256-bit AXI4 manager ports for 64 GB/s of weight streaming [S5] (SPEC-030, SPEC-032).
- At most 1.5 W at peak [S5], 20 mW clock-gated idle and 0.5 mW in retention [S7] (SPEC-050, SPEC-053, SPEC-054).
- Windows and Linux drivers and an ONNX Runtime execution provider in the deliverable (SPEC-090 to SPEC-092).
- A Sky130 pilot tile in the fixed 4x2 Tiny Tapeout footprint proves the MAC datapath, INT4 mode and softmax and RMSNorm bit-exact (SPEC-501 to SPEC-515).

## 2. Block diagram

```mermaid
flowchart LR
  HOST["Host CPU (licensee)"] -->|"AXI4-Lite 32-bit"| CTRL["Control processor + sequencer + register map"]
  CTRL --> DMA["DMA engines"]
  DMA -->|"2 x AXI4 256-bit"| FAB["Licensee SoC fabric + LPDDR"]
  DMA --> SRAM["Local SRAM 2048 KiB"]
  SRAM --> MAC["MAC array: 4096 INT8 MAC/cycle; INT4-weight; FP16"]
  MAC --> NG["Non-GEMM unit: softmax, RMSNorm, GELU, SiLU"]
  NG --> SRAM
  PMU["Power handshake + always-on logic"] --> CTRL
  DBG["APB4 debug + counters"] --> CTRL
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | Peak INT8 throughput, one core | 10.24 [A1] | — | — | TOPS | 4,096 MACs × 2 × 1.25 GHz; dense | REQ-PERF-001 | [A1] | Medium |
| SPEC-002 | Compute | Peak INT4-weight throughput, one core | 20.48 [A1] | — | — | TOPS | INT4 weights × INT8 activations; dense | REQ-PERF-002 | [A1] | Medium |
| SPEC-003 | Compute | Peak FP16 throughput, one core | 5.12 [A1] | — | — | TOPS | Half the INT8 MAC rate | REQ-NUM-004 | [A1] | Medium |
| SPEC-004 | Compute | INT8 MACs per cycle, one core | — | 4096 [A1] | — | MACs/cycle | Reference configuration | REQ-PERF-001 | [A1] | High |
| SPEC-005 | Compute | Peak INT8 throughput, four-core configuration | 40.96 [A1] | — | — | TOPS | Four cores, same driver and compiler | REQ-PERF-011 | [S1] | Medium |
| SPEC-006 | Compute | Assistant decode rate | 12 [S2] | — | — | tokens/s | WL-01 (Phi-4-mini, INT4 weights, 16-bit activations, batch 1) | REQ-PERF-003 | WL-01 | Low |
| SPEC-007 | Compute | Time to first token, short prompt | — | — | 0.5 [S2] | s | WL-02 (128-token prompt) | REQ-PERF-004 | WL-02 | Low |
| SPEC-008 | Compute | Time to first token, document prompt | — | — | 3.0 [S2] | s | WL-03 (830-token prompt) | REQ-PERF-005 | WL-03 | Low |
| SPEC-009 | Compute | Camera background effect rate | 30 [S2] | — | — | frames/s | WL-06 (256 × 256 segmentation, INT8) | REQ-PERF-006 | WL-06 | Medium |
| SPEC-010 | Compute | Voice focus real-time factor | — | — | 0.2 [S2] | ratio | WL-08 (10 ms hops at 48 kHz) | REQ-PERF-007 | WL-08 | Medium |
| SPEC-011 | Compute | Live caption real-time factor | — | — | 0.25 [S2] | ratio | WL-09 (Whisper small, 30 s chunks) | REQ-PERF-008 | WL-09 | Low |
| SPEC-012 | Compute | ResNet-50 throughput | 600 [S2] | — | — | inferences/s | WL-11, MLPerf Offline, INT8 | REQ-PERF-009 | WL-11 | Low |
| SPEC-013 | Compute | 8B-class decode rate | 6 [S2] | — | — | tokens/s | WL-05 (Qwen3 8B, INT4 weights) | REQ-PERF-010 | WL-05 | Low |
| SPEC-020 | Numerics | Weight and activation formats | — | INT8 × INT8; INT4 × INT8; INT4 × INT16; FP16 | — | — | ADR-0003 | REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-NUM-004 | [A2] | High |
| SPEC-021 | Numerics | INT8 accumulator width | 32 [A2] | — | — | bits | Production datapath | REQ-NUM-001 | [A2] | High |
| SPEC-022 | Numerics | Native 4-bit-weight, 16-bit-activation execution | — | Yes | — | — | Phi Silica scheme; no host fallback | REQ-NUM-003 | [S3] | High |
| SPEC-023 | Numerics | Assistant accuracy with 4-bit weights | 98 [S2] | — | — | % of BF16 | WL-04 | REQ-NUM-005 | WL-04 | Medium |
| SPEC-024 | Numerics | ResNet-50 top-1 accuracy | 99 [S4] | — | — | % of FP32 | WL-12; FP32 reference 76.46% | REQ-NUM-006 | [S4] | High |
| SPEC-025 | Numerics | Whisper word accuracy | 99 [S4] | — | — | % of FP32 | WL-10 | REQ-NUM-007 | [S4] | High |
| SPEC-026 | Numerics | Softmax and RMSNorm error | — | — | 1/256 [S2] | mean absolute error | WL-14 operator test against FP32 | REQ-NUM-008 | WL-14 | Medium |
| SPEC-027 | Numerics | GELU and SiLU in hardware | — | Yes | — | — | WL-01, WL-09 without host fallback | REQ-NUM-009 | [A2] | Medium |
| SPEC-030 | Memory | Local SRAM, reference configuration | — | 2048 [S5] | — | KiB | Options 1,024 and 4,096 KiB | REQ-MEM-001, REQ-MEM-002 | [S5] | High |
| SPEC-031 | Memory | Retained SRAM in Retention | — | 64 [S5] | — | KiB | Firmware and descriptors | REQ-PWR-004 | [S5] | Medium |
| SPEC-032 | Memory | System memory read bandwidth | 64 [S5] | — | — | GB/s | Two 256-bit AXI4 ports at 1.0 GHz | REQ-MEM-003 | [S5] | Medium |
| SPEC-033 | Memory | Weight streaming from system memory | — | Yes | — | — | Models larger than local SRAM | REQ-MEM-004 | [S5] | High |
| SPEC-040 | Interfaces | Memory manager ports | — | 2 × AMBA AXI4, 256-bit data, 40-bit address | — | — | ADR-0004 | REQ-IF-001 | [S6] | High |
| SPEC-041 | Interfaces | Control port | — | AMBA AXI4-Lite, 32-bit | — | — | Register map and doorbells | REQ-IF-002 | [S6] | High |
| SPEC-042 | Interfaces | Interrupt lines | — | 2 [S6] | — | lines | One per context | REQ-IF-003 | [S6] | High |
| SPEC-043 | Interfaces | Power-state handshake | — | Request and acknowledge per domain | — | — | D0-idle, Retention, Off | REQ-IF-004 | [S6] | High |
| SPEC-044 | Debug | Debug and counter port | — | AMBA APB4, 32-bit | — | — | Cycle, MAC, stall and byte counters per context | REQ-DBG-001 | [S6] | High |
| SPEC-050 | Power | Peak active power | — | — | 1500 [S5] | mW | WL-11 at 1.25 GHz, reference node, typical corner | REQ-PWR-001 | [S5] | Low |
| SPEC-051 | Power | Peak INT8 efficiency | 6.8 [A3] | — | — | TOPS/W | SPEC-001 ÷ SPEC-050 | REQ-PWR-001, REQ-PERF-001 | [A3] | Low |
| SPEC-052 | Power | Camera effect energy | — | — | 1 [S2] | mJ/frame | WL-07, NPU rail | REQ-PWR-002 | WL-07 | Low |
| SPEC-053 | Power | D0-idle power | — | — | 20 [S7] | mW | Clocks gated, SRAM kept | REQ-PWR-003 | [S7] | Low |
| SPEC-054 | Power | Retention power | — | — | 0.5 [S7] | mW | 64 KiB retained | REQ-PWR-004 | [S7] | Low |
| SPEC-055 | Power | Off power | — | — | 0.05 [S7] | mW | All domains gated | REQ-PWR-005 | [S7] | Low |
| SPEC-056 | Power | Retention exit latency | — | — | 200 [S7] | µs | Retention to D0-active | REQ-PWR-005 | [S7] | Low |
| SPEC-057 | Power | Off exit latency | — | — | 2000 [S7] | µs | Includes firmware authentication | REQ-PWR-005, REQ-SEC-003 | [S7] | Low |
| SPEC-058 | Power | Published energy figures | — | WL-01, WL-06, WL-08, WL-11 | — | — | Datasheet with voltage, clock, node | REQ-PWR-007 | [A2] | Medium |
| SPEC-060 | Area | Core area with 2,048 KiB SRAM | — | — | 1.5 [S5] | mm² | 5 nm-class reference node, after place and route | REQ-AREA-001 | [S5] | Low |
| SPEC-070 | Clock | Core clock | 1.25 [S5] | — | — | GHz | Nominal voltage, typical corner, reference node | REQ-CLK-001 | [S5] | Medium |
| SPEC-071 | Clock | Per-sub-block clock gating | — | Yes | — | — | Idle sub-blocks gated | REQ-CLK-003 | [A2] | High |
| SPEC-080 | Process | Supported node classes | — | 5 nm-class reference; 6 nm-class | — | — | Synthesisable RTL | REQ-PROC-002 | [A2] | Medium |
| SPEC-081 | Process | Lint and CDC violations at release | — | — | 0 [A2] | unwaived violations | Licensee-grade signoff tools | REQ-PROC-003 | [A2] | Medium |
| SPEC-082 | Process | Release for licensing | — | 2028 [S8] | — | year | Deliverables of SPEC-093 | REQ-PROC-004 | [S8] | Medium |
| SPEC-090 | Software | Operating system drivers | — | Windows NPU driver; Linux kernel driver | — | — | FPGA prototype demonstration | REQ-SW-001, REQ-SW-002 | [A2] | Medium |
| SPEC-091 | Software | Runtime | — | ONNX Runtime execution provider | — | — | 12 [S2] catalogue models, no custom kernels | REQ-SW-003 | WL-01 | Medium |
| SPEC-092 | Software | Quantisation formats supported by the compiler | — | INT4 and INT8 weights; INT8 and 16-bit activations | — | — | From FP16 or BF16 checkpoints | REQ-SW-004 | [A2] | Medium |
| SPEC-093 | Software | Release deliverables | — | Integration guide, register map, datasheet, area and power figures | — | — | Release package | REQ-SW-006, REQ-SW-005 | [A2] | Medium |
| SPEC-100 | Security | Concurrent isolated contexts | — | 2 [S9] | — | contexts | Separate memory windows | REQ-SEC-001, REQ-SEC-002 | [S9] | Medium |
| SPEC-101 | Security | Firmware authentication | — | By the SoC root of trust | — | — | Before the control processor runs | REQ-SEC-003 | [A2] | Medium |
| SPEC-110 | Reliability | Junction temperature range | 0 [S9] | — | 105 [S9] | °C | Timing and power closed at both corners | REQ-REL-001 | [S9] | Medium |

## 4. Pilot tile target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Process | Pilot process and shuttle | — | SkyWater Sky130 through Tiny Tapeout TTSKY27a | — | — | Open flow; ADR-0002 | REQ-PROC-001 | [S10] | High |
| SPEC-502 | Area | Tile configuration and slots | — | 4x2 tiles, 1 slot | — | — | Fixed by the product owner; ADR-0001 | REQ-AREA-002 | [S11] | High |
| SPEC-503 | Area | Project outline | — | 144288 [S11] | — | µm² | 8 tiles of about 167 × 108 µm | REQ-AREA-002 | [S11] | Medium |
| SPEC-504 | Area | Cell area | — | 80344 [S5] | 86573 [S5] | µm² | 60% placement density of the outline | REQ-AREA-002 | [S5] | Medium |
| SPEC-505 | Compute | MACs per cycle | — | 16 [S12] | — | MACs/cycle | 4 × 4 weight-stationary array | REQ-PERF-012 | [S12] | High |
| SPEC-506 | Compute | Peak INT8 throughput | 1.6 [A4] | — | — | GOPS | 16 MACs × 2 × 50 MHz | REQ-PERF-012 | [A4] | High |
| SPEC-507 | Compute | WL-13 forward pass | — | — | 50000 [S5] | cycles | Operands streamed over the 8-bit port | REQ-PERF-013 | [S5] | Medium |
| SPEC-508 | Clock | Pilot clock | 50 [S11] | — | — | MHz | Tiny Tapeout template period 20 ns | REQ-CLK-002 | [S11] | Medium |
| SPEC-509 | Power | Pilot core power | — | — | 10 [S5] | mW | WL-13 at 50 MHz, 1.8 V | REQ-PWR-006 | [S5] | Low |
| SPEC-510 | Power | Pilot clock-stopped leakage | — | — | 0.05 [S5] | mW | Registers kept | REQ-PWR-008 | [S5] | Low |
| SPEC-511 | Numerics | Pilot formats | — | INT8 × INT8 and INT4 × INT8, 24-bit accumulators | — | — | ADR-0001, ADR-0003 | REQ-NUM-001, REQ-NUM-002 | [S12] | High |
| SPEC-512 | Numerics | Bit-exact agreement with the golden model | 100 [S2] | — | — | % of output words | WL-13 vectors | REQ-SW-007, REQ-NUM-001 | WL-13 | High |
| SPEC-513 | Numerics | Pilot softmax and RMSNorm error | — | — | 1/256 [S2] | mean absolute error | WL-14 | REQ-NUM-008 | WL-14 | Medium |
| SPEC-514 | Interfaces | Pilot pins | — | 24 [S13] | — | pins | 8 in (stream), 8 out (results), 8 bidirectional (SPI and handshakes) | REQ-IF-005, REQ-IF-006 | [S13] | High |
| SPEC-515 | Memory | Operand skew storage | — | — | 192 [S12] | bits | No operand buffer; weights streamed | REQ-MEM-005 | [S12] | High |
| SPEC-516 | Debug | Register and accumulator read-back | — | Over SPI | — | — | Bring-up | REQ-DBG-002 | [S12] | High |

## 5. Categories not covered

- **Package:** soft IP has no package; the pilot's chips arrive on Tiny Tapeout dev kits (ADR-0002), recorded in SPEC-501 and the NRE model.
- **Thermal:** the licensee's package and cooling set thermal limits; the core's peak power (SPEC-050) is the input.
- **Safety:** the automotive profile is off.

## 6. MVP scale

The MRD declares CN-4K a minimum viable, scaled-down configuration. Scaled rows:

| Spec row | MVP value | Market reference | Scale |
| --- | --- | --- | --- |
| SPEC-001 | 10.24 [A1] TOPS INT8 | Intel NPU 4 48 TOPS; AMD XDNA 2 50 TOPS [S14] | About 1/5 |
| SPEC-006 | 12 [S2] tokens/s on 3.8B | Phi Silica up to 20 tokens/s on 40+ TOPS NPUs [S3] | 3/5 |
| SPEC-007 | 0.5 [S2] s | Phi Silica 0.23 s [S3] | About 2x slower |
| SPEC-030 | 2048 [S5] KiB | Intel NPU 5 4.5 MB scratchpad for three times the MACs [S15] | About 1/2 the total |
| SPEC-100 | 2 [S9] contexts | AMD XDNA 2 up to 8 streams [S14] | 1/4 |
| SPEC-505 | 16 [S12] MACs per cycle (pilot) | 4,096 in the MVP core [A1] | 1/256 |

## 7. Comparison with top competitors

| Parameter | CN-4K target | COMP-intel-npu-4 | COMP-amd-xdna-2 | COMP-quadric-chimera-qc-perform | COMP-arm-ethos-u85 |
| --- | --- | --- | --- | --- | --- |
| Peak INT8 TOPS | 10.24 [A1] | 48 [S14] | 50 [S14] | 28 [S14] | 4 [S14] |
| Formats | INT8, INT4 weights, 16-bit activations, FP16 [A2] | INT8, FP16 [S14] | INT8, block FP16 [S14] | INT8, FP16, optional 4-bit weights [S14] | INT8 weights, INT8 or INT16 activations [S14] |
| Licensable | Yes | No | No | Yes | Yes |
| Windows NPU driver documented | Planned (SPEC-090) | Yes [S14] | Yes [S14] | n/a [S14] | n/a [S14] |
| Scorecard adjusted total | 3.44 [S16] | 5.32 [S16] | 3.99 [S16] | 4.76 [S16] | 3.31 [S16] |

## 8. Open items

- OI-01: production power and area are Low-confidence estimates until reference synthesis in S9 (RISK-014 and the PPA budget assumptions).
- OI-02: the Windows driver path is planned, not prototyped (RISK-011); due at G3.
- OI-03: confirm the TTSKY27a 4x2 outline and tile price when the run opens (RISK-004).

## Sources

- [S1] Microsoft Support, "Windows next-generation AI device hardware requirements", retrieved 2026-12-14: 40+ TOPS NPU for Copilot+ PCs. https://support.microsoft.com/en-us/topic/windows-next-generation-ai-device-hardware-requirements-35782169-6eab-4d63-a5c5-c498c3037364
- [S2] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-01 12 tokens/s; WL-02 0.5 s; WL-03 3.0 s; WL-04 98%; WL-05 6 tokens/s; WL-06 30 frames/s; WL-07 1 mJ; WL-08 0.2; WL-09 0.25; WL-11 600 inferences/s; WL-13 100% bit-exact; WL-14 1/256.
- [S3] Microsoft Windows Experience Blog, "Phi Silica, small but mighty on-device SLM", 2024-12-06, retrieved 2026-12-14: 4-bit weights and 16-bit activations; 230 ms first token; up to 20 tokens/s. https://blogs.windows.com/windowsexperience/2024/12/06/phi-silica-small-but-mighty-on-device-slm/
- [S4] MLCommons, MLPerf Inference rules, retrieved 2026-12-14: ResNet50-v1.5 99% of FP32 (76.46%); Whisper 99% of FP32. https://raw.githubusercontent.com/mlcommons/inference_policies/master/inference_rules.adoc
- [S5] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: production power 1,500 mW, area 1.5 mm², SRAM 2,048 KiB with 64 KiB retained, 64 GB/s, clock 1.25 GHz; pilot cell area 80,344 of 86,573 µm², power 10 mW, leakage 0.05 mW, 50,000-cycle forward pass.
- [S6] Project file `docs/product-research/requirements/interfaces.md`, version 0.1: AXI4, AXI4-Lite, APB4, two interrupt lines and the power handshake.
- [S7] Project file `docs/product-research/requirements/power-states.md`, version 0.1: D0-idle 20 mW, Retention 0.5 mW, Off 0.05 mW; Retention exit 200 µs; Off exit 2,000 µs.
- [S8] Project file `docs/product-research/concept/ideation.md`, version 1.0: release for licensing in 2028.
- [S9] Project file `docs/product-research/requirements/srs.md`, version 0.2: two contexts (REQ-SEC-001); junction temperature 0 to 105 °C (REQ-REL-001).
- [S10] Project file `docs/decisions/ADR-0002-pilot-shuttle-and-pdk.md`: TTSKY27a on Sky130.
- [S11] Tiny Tapeout, `ttsky-verilog-template` `info.yaml` (tile about 167 × 108 µm; 4x2 valid) and `src/config.json` (20 ns clock period, 60% placement density), retrieved 2026-12-14. https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/info.yaml and https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/src/config.json
- [S12] Project file `docs/decisions/ADR-0001-pilot-fit-plan-for-4x2-tiles.md`: 4 × 4 array, 24-bit accumulators, 192 skew bits, SPI read-back.
- [S13] Tiny Tapeout, FAQ, retrieved 2026-12-14: 24 general-purpose IO pins. https://tinytapeout.com/faq/
- [S14] Project file `docs/product-research/competition/competitors.md`, version 1.0: peaks and formats of Intel NPU 4, AMD XDNA 2, Quadric Chimera QC Perform and Arm Ethos-U85; Windows NPU drivers listed by MLPerf Client for Intel and AMD; XDNA 2 up to eight streams.
- [S15] PCWorld, "Panther Lake unveiled", 2025-10-09, retrieved 2026-12-14: Intel NPU 5 4.5 MB scratchpad, 12,288 MACs. https://www.pcworld.com/article/2928765/panther-lake-unveiled-a-deep-dive-into-intels-next-gen-laptop-cpu.html
- [S16] Project file `docs/product-research/competition/scorecard.md`, version 1.0: adjusted totals.

## Assumptions

- [A1] Reference configuration from the SRS (REQ-PERF-001, REQ-PERF-002, REQ-NUM-004, REQ-PERF-011): 4,096 MACs × 2 × 1.25 GHz = 10.24 TOPS INT8; INT4 weights at twice the rate = 20.48 TOPS; FP16 at half = 5.12 TOPS; four cores = 40.96 TOPS.
- [A2] Design choices recorded in ADR-0003 (formats, 32-bit production accumulators) and ADR-0004 (interfaces), and release-package contents from the SRS; qualitative rows restate SRS requirements.
- [A3] 10.24 TOPS ÷ 1.5 W = 6.8 TOPS/W, derived from SPEC-001 and SPEC-050; not separately budgeted.
- [A4] 16 MACs × 2 operations × 50 MHz = 1.6 GOPS.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | chief-architect | First draft: 52 production rows and 16 pilot rows, each traced to REQ- IDs; chief architect sign-off line |
| 1.0 | 2026-12-14 | example product owner | Approved for G2 (auto) |
