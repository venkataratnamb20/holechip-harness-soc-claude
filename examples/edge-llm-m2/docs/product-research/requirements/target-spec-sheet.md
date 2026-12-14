# edge-llm-m2 target specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-TARGET-SPEC-SHEET | 1.0 | Approved | 2026-12-14 | chief-architect |

**Product:** edge-llm-m2, M.2 2280 accelerator module for 1-3B language models and vision models (production), and its Sky130 pilot tile
**Revision:** 1.0
**Date:** 2026-12-14
**Status:** Target
**Derived from:** `docs/product-research/requirements/srs.md`, `docs/product-research/requirements/ppa-budget.md`, `docs/product-research/requirements/power-states.md`, `docs/product-research/requirements/interfaces.md`, `docs/product-research/competition/scorecard.md`
**Chief-architect sign-off:** 2026-12-14, chief-architect: every value below checked against `srs.md`, `ppa-budget.md`, `power-states.md` and `interfaces.md` at their current versions.

> Target specification: every value is a design target traced to a `REQ-` ID, not a measured limit. It becomes a preliminary datasheet only after silicon characterization (S15). Rows marked `MVP-scaled` in Conditions are set at the scale the MRD declares against the market references (section 6).

## 1. Key features

- Runs Llama 3.2 3B at 8 tokens/s or more and 1B at 18 tokens/s or more per user, entirely from on-module memory, through a 64-bit LPDDR4X path of 34.1 GB/s (SPEC-004, SPEC-006, SPEC-032).
- Camera analytics on the same module: YOLO11m at 50 frames/s or more, four YOLO11s streams at 30 frames/s each, alongside the assistant (SPEC-011, SPEC-012, SPEC-014).
- 4-bit group-wise weights with 8-bit activations at 20.48 TOPS and INT8 at 10.24 TOPS, keeping at least 97% of the BF16 MMLU score on the 3B model (SPEC-001, SPEC-002, SPEC-024).
- Softmax, RMSNorm, rotary embedding and SiLU in hardware, with no host fallback; the pilot publishes these units' RTL and test vectors (SPEC-023, SPEC-514).
- Fanless M.2 2280 Key M card on PCIe Gen3 x4: at most 5 W, 3 W typical on 3B decode, 2.5 tokens/J or more (SPEC-040, SPEC-042, SPEC-050, SPEC-051, SPEC-055).
- Signed-firmware boot with the key hash in OTP; Linux driver and runtime for x86-64 and Arm64 hosts (SPEC-100, SPEC-110).

## 2. Block diagram

```mermaid
flowchart LR
  HOST["Host (PCIe Gen3 x4, M.2 Key M)"] --> PCIE["PCIe controller and PHY"]
  PCIE --> NOC["On-chip interconnect"]
  CTRL["Control core, boot ROM, OTP, secure boot"] --> NOC
  NOC --> NPU["NPU cluster: 5,120 MACs (INT8, W4A8)"]
  NPU --> NL["Nonlinear engines: softmax, RMSNorm, RoPE, SiLU"]
  NOC --> SRAM["On-chip SRAM, 4 MiB"]
  NOC --> DDR["LPDDR4X controller and PHY, 64-bit"]
  DDR --> DRAM["4 GB LPDDR4X on module"]
  DBG["JTAG and performance counters"] --> NOC
  TEMP["Junction sensor and throttle"] --> CTRL
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | Peak INT8 compute, dense | 10.24 [S1] | — | — | TOPS | 5,120 MACs at 1.0 GHz; MVP-scaled | REQ-PERF-001 | [S1][A1] | Medium |
| SPEC-002 | Compute | Peak 4-bit-weight compute (W4A8), dense | 20.48 [S1] | — | — | TOPS | 4-bit weights x 8-bit activations at 1.0 GHz (ADR-0002); MVP-scaled | REQ-PERF-002 | [S1][A1] | Medium |
| SPEC-003 | Compute | MAC array size | — | 5120 [S1] | — | MACs | INT8 MACs, each split into two W4A8 products | REQ-PERF-001, REQ-CLK-001 | [S1][A1] | Medium |
| SPEC-004 | Compute | Decode throughput, Llama 3.2 3B Instruct (WL-01) | 8 [S1] | — | — | tokens/s | Batch 1, 1024 in and 256 out, W4A8 | REQ-PERF-003 | WL-01 | Medium |
| SPEC-005 | Compute | Time to first token, Llama 3.2 3B (WL-02) | — | — | 1.5 [S1] | s | 1024-token prompt | REQ-PERF-004 | WL-02 | Medium |
| SPEC-006 | Compute | Decode throughput, Llama 3.2 1B Instruct (WL-04) | 18 [S1] | — | — | tokens/s | Batch 1, 1024 in and 256 out | REQ-PERF-005 | WL-04 | Medium |
| SPEC-007 | Compute | Time to first token, Llama 3.2 1B (WL-05) | — | — | 0.6 [S1] | s | 1024-token prompt | REQ-PERF-006 | WL-05 | Medium |
| SPEC-008 | Compute | Decode throughput, Qwen3-1.7B (WL-07) | 15 [S1] | — | — | tokens/s | Batch 1, 1024 in and 256 out | REQ-PERF-007 | WL-07 | Medium |
| SPEC-009 | Compute | Time to first token, 3906-token prompt (WL-08) | — | — | 6 [S1] | s | Llama 3.2 3B, MLPerf Client intermediate summarisation shape | REQ-PERF-008 | WL-08 | Medium |
| SPEC-010 | Compute | Decode throughput, Phi-4-mini-instruct (WL-09) | 7 [S1] | — | — | tokens/s | 128 in and 256 out; stretch above the 3B range | REQ-PERF-009 | WL-09 | Low |
| SPEC-011 | Compute | Detection, YOLO11m at 640 x 640 (WL-11) | 50 [S1] | — | — | frames/s | Single stream, INT8; MVP-scaled | REQ-PERF-010 | WL-11 | Medium |
| SPEC-012 | Compute | Detection, four YOLO11s streams at 640 x 640 (WL-13) | 30 [S1] | — | — | frames/s per stream | Slowest of four streams | REQ-PERF-011 | WL-13 | Medium |
| SPEC-013 | Compute | Classification, ResNet50-v1.5 (WL-14) | 400 [S1] | — | — | images/s | Offline scenario, 224 x 224 | REQ-PERF-012 | WL-14 | Medium |
| SPEC-014 | Compute | Decode with one YOLO11s stream at 30 frames/s (WL-17) | 6 [S1] | — | — | tokens/s | Llama 3.2 3B concurrent with detection | REQ-PERF-013 | WL-17 | Low |
| SPEC-020 | Numerics | Supported precisions | — | INT8 x INT8; 4-bit group-wise weights (group size 32) x INT8 activations [S2] | — | — | LLM weights W4A8; vision INT8 | REQ-NUM-001, REQ-NUM-002 | [S2] | High |
| SPEC-021 | Numerics | Accumulator width | — | 32 [S1] | — | bits | Production MAC | REQ-NUM-001 | [S1] | High |
| SPEC-022 | Numerics | KV-cache precision | — | 8 [S1] | — | bits | Per-head scales | REQ-NUM-003 | [S1] | Medium |
| SPEC-023 | Numerics | Nonlinear operators in hardware | — | softmax, RMSNorm, rotary position embedding, SiLU | — | — | No host fallback | REQ-NUM-004 | [S1] | High |
| SPEC-024 | Numerics | MMLU retention, Llama 3.2 3B | 97 [S3] | — | — | % of BF16 | MMLU 5-shot; BF16 score 63.4 | REQ-NUM-005 | [S3] | Medium |
| SPEC-025 | Numerics | MMLU retention, Llama 3.2 1B | 95 [S3] | — | — | % of BF16 | MMLU 5-shot; BF16 score 49.3 | REQ-NUM-006 | [S3] | Medium |
| SPEC-026 | Numerics | Vision accuracy retention | 99 [S1] | — | — | % of FP32 | YOLO11m mAP 50-95 and ResNet50-v1.5 top-1 | REQ-NUM-007 | WL-12 | Medium |
| SPEC-030 | Memory | On-module DRAM capacity | — | 4 [S4] | — | GB | LPDDR4X; MVP-scaled | REQ-MEM-001 | [S4] | High |
| SPEC-031 | Memory | DRAM interface | — | 64-bit LPDDR4X at 4266 MT/s, two 32-bit channel pairs [S5] | — | — | — | REQ-IF-003 | [S5] | High |
| SPEC-032 | Memory | Peak DRAM bandwidth | 34.1 [S5] | — | — | GB/s | 4266 MT/s x 64 bits | REQ-MEM-002 | [S5][A2] | High |
| SPEC-033 | Memory | Sustained weight-streaming bandwidth | 20 [S1] | — | — | GB/s | During WL-01 | REQ-MEM-003 | [S1][A2] | Medium |
| SPEC-034 | Memory | On-chip SRAM | 4 [S1] | — | — | MiB | Weight double buffer, activations, KV window, vision buffers | REQ-MEM-004 | [S14] | Medium |
| SPEC-035 | Memory | Maximum context, Llama 3.2 3B | 4096 [S1] | — | — | tokens | 8-bit KV cache of about 235 MB in module DRAM | REQ-MEM-005 | [S1][A3] | Medium |
| SPEC-036 | Memory | Largest supported model | — | Llama 3.2 3B (3.21B parameters) at 4-bit [S6] | — | — | 2,435 MB model file plus a 4096-token context in 4 GB | REQ-MEM-001, REQ-SW-004 | [S6] | Medium |
| SPEC-040 | Interfaces | Host link | — | PCIe Gen3 x4, trains at x2 and x1 [S7] | — | — | 8 Gb/s per lane | REQ-IF-001 | [S7] | High |
| SPEC-041 | Interfaces | Host link throughput per direction | — | — | 3.94 [S16] | GB/s | x4 with 128b/130b encoding | REQ-IF-001 | [S16] | High |
| SPEC-042 | Interfaces | Form factor and connector | — | M.2 2280 Key M, 22 mm x 80 mm [S8] | — | — | MVP-scaled (no 2242 variant) | REQ-IF-002, REQ-PKG-001 | [S8] | High |
| SPEC-043 | Debug | Debug port | — | IEEE 1149.1 JTAG on test pads at 10 MHz [S16] | — | — | — | REQ-IF-004 | [S16] | Medium |
| SPEC-044 | Debug | Performance counters | — | Cycles, MAC operations and DRAM bytes per layer | — | — | Exposed to the runtime | REQ-DBG-001 | [S1] | Medium |
| SPEC-050 | Power | Maximum module power | — | — | 5.0 [S14] | W | Any workload, 70 °C ambient, 1 s average | REQ-PWR-001 | [S14] | Medium |
| SPEC-051 | Power | Typical module power, WL-01 | — | — | 3.0 [S14] | W | Llama 3.2 3B decode at 8 tokens/s | REQ-PWR-002 | [S14] | Medium |
| SPEC-052 | Power | Idle power, D0-idle | — | — | 0.4 [S15] | W | NPU clocks gated, DRAM self-refresh, PCIe L1 | REQ-PWR-003 | [S15] | Medium |
| SPEC-053 | Power | Standby power, D3hot-standby | — | — | 0.15 [S15] | W | Model kept in DRAM self-refresh, PCIe L1.2 | REQ-PWR-004 | [S15] | Medium |
| SPEC-054 | Power | Duty-cycle average power | — | 0.585 [S15] | — | W | 10% decode, 60% idle, 30% standby | REQ-PWR-002, REQ-PWR-003, REQ-PWR-004 | [S15][A4] | Low |
| SPEC-055 | Power | Decode energy efficiency (WL-10) | 2.5 [S1] | — | — | tokens/J | Module boundary, Llama 3.2 3B | REQ-PWR-005 | WL-10 | Medium |
| SPEC-056 | Power | Detection energy efficiency (WL-16) | 15 [S1] | — | — | frames/s per W | Module boundary, YOLO11m | REQ-PWR-006 | WL-16 | Medium |
| SPEC-057 | Power | Supply voltage | — | 3.3 [S1] | — | V | Single M.2 supply | REQ-PWR-007 | [S1] | High |
| SPEC-058 | Power | Supply current | — | — | 1.6 [S1] | A | 1 s average | REQ-PWR-007 | [S1][A5] | Medium |
| SPEC-059 | Power | Resume time from D3hot-standby | — | — | 20 [S15] | ms | Includes the 10 ms D3hot-to-D0 recovery | REQ-PWR-004 | [S15] | Medium |
| SPEC-060 | Power | Cold start to first job, 3B model | — | — | 2 [S15] | s | Firmware load and signature check plus 2.435 GB model reload | REQ-PWR-001, REQ-SEC-001 | [S15] | Low |
| SPEC-070 | Thermal | Operating ambient temperature | -20 [S4] | — | 70 [S4] | °C | Passive heatsink; MVP-scaled | REQ-REL-001 | [S4] | Medium |
| SPEC-071 | Thermal | Junction temperature limit | — | — | 105 [S1] | °C | Clock throttles to hold it | REQ-REL-002 | [S1] | Medium |
| SPEC-080 | Process | Production node | — | 16nm or 12nm FinFET, chosen by ADR in S4 [S9] | — | — | Deferred commercial track | REQ-PROC-002 | [S9] | Low |
| SPEC-085 | Package | Die package size | — | — | 15 [S1] | mm per side | Flip-chip BGA | REQ-PKG-002 | [S1] | Low |
| SPEC-090 | Area | Die area | — | 13 [S14] | 20 [S1] | mm² | Budget estimate 13 mm², cap 20 mm², IO ring included | REQ-AREA-001 | [S14] | Low |
| SPEC-095 | Clock | NPU clock | — | 1.0 [S1] | — | GHz | Typical corner, nominal voltage | REQ-CLK-001 | [S1] | Medium |
| SPEC-100 | Software | Host operating system and architectures | — | Linux on x86-64 and Arm64 [S4] | — | — | Kernel driver and user runtime; MVP-scaled | REQ-SW-001 | [S4] | High |
| SPEC-101 | Software | Model import | — | ONNX and PyTorch export | — | — | Model compiler | REQ-SW-002 | [S1] | Medium |
| SPEC-102 | Software | Open runtime backend, decode rate | 90 [S1] | — | — | % of the vendor runtime | llama.cpp or ONNX Runtime backend on WL-01 | REQ-SW-003 | [S10] | Low |
| SPEC-103 | Software | Supported model families | — | Llama 3.2 1B and 3B, Qwen3-1.7B, Phi-4-mini-instruct, YOLO11, ResNet50-v1.5 | — | — | From public releases | REQ-SW-004 | WL-01 | Medium |
| SPEC-104 | Software | Benchmark report | — | TTFT and tokens/s on the MLPerf Client v2.5 task shapes [S10] | — | — | Runtime report | REQ-SW-005 | [S10] | Low |
| SPEC-110 | Security | Signed firmware boot | — | ECDSA P-256 over SHA-256; public-key hash in OTP | — | — | 100% of altered or unsigned images rejected | REQ-SEC-001, REQ-SEC-002 | [S1][A6] | Medium |
| SPEC-120 | Reliability | Service life | 5 [S1] | — | — | years | Continuous operation at 70 °C ambient | REQ-REL-003 | [S1] | Low |
| SPEC-121 | Reliability | Industrial variant ambient range | -40 [S11] | — | 85 [S11] | °C | Later SKU, not the MVP | REQ-REL-004 | [S11] | Low |

## 4. Pilot tile target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Process | PDK and cell library | — | SkyWater Sky130, sky130_fd_sc_hd [S12] | — | — | Open flow | REQ-PROC-001 | [S12] | High |
| SPEC-502 | Process | Shuttle | — | Tiny Tapeout TTSKY27a, backup TTSKY27b [S13] | — | — | ADR-0001 | REQ-PROC-001 | [S13] | Medium |
| SPEC-503 | Area | Tile configuration | — | 8x2 Tiny Tapeout tiles in one slot [S13] | — | — | ADR-0004 | REQ-AREA-002 | [S13] | High |
| SPEC-504 | Area | Tile outline area | — | — | 288576 [S14] | µm² | 16 tiles of about 167 x 108 µm | REQ-AREA-002 | [S14] | Medium |
| SPEC-505 | Compute | MAC slice | — | 8 [S1] | — | W4A8 MACs | Same datapath semantics as production | REQ-NUM-008 | [S1] | Medium |
| SPEC-506 | Numerics | Pilot accumulator width | — | 24 [S1] | — | bits | Matches the pilot golden model | REQ-NUM-008 | [S1] | High |
| SPEC-507 | Numerics | Nonlinear operators in hardware | — | softmax, RMSNorm, rotary position embedding, SiLU | — | — | Same units as production at small scale | REQ-NUM-004 | [S1] | High |
| SPEC-508 | Memory | On-tile storage | — | 3328 [S1] | — | bits | 3,072 in latches and 256 in flip-flops | REQ-MEM-006 | [S14] | Medium |
| SPEC-509 | Interfaces | Pins | — | 8 inputs, 8 outputs, 8 bidirectional, clock, reset [S12] | — | — | Tiny Tapeout project pins | REQ-IF-005 | [S12] | High |
| SPEC-510 | Interfaces | Weight stream rate | — | 1 [S1] | — | byte per clock | Over the 8 bidirectional pins | REQ-IF-006 | [S16] | Medium |
| SPEC-511 | Clock | Pilot clock | 20 [S1] | — | — | MHz | Typical corner, sky130_fd_sc_hd | REQ-CLK-002 | [S1] | Medium |
| SPEC-512 | Power | Pilot core power | — | — | 10 [S14] | mW | WL-18 at 20 MHz, 1.8 V core | REQ-PWR-008 | [S14] | Low |
| SPEC-513 | Compute | Golden-model agreement, WL-18 | 100 [S1] | — | — | % of output words | WL-18 in simulation and on silicon | REQ-PERF-014 | WL-18 | High |
| SPEC-514 | Software | Published golden model, RTL and test vectors | — | Open-source licence, public repository | — | — | — | REQ-SW-006 | [S1] | Medium |
| SPEC-515 | Debug | Register read-back | — | Every accumulator and buffer word over the output pins | — | — | — | REQ-DBG-002 | [S1] | High |

## 5. Categories not covered

| Scope | Category | Status | Reason |
| --- | --- | --- | --- |
| Production | Safety | n/a | Automotive profile off (state `automotive` is false): no ASIL or AEC-Q100 targets |
| Pilot | Thermal | n/a | Characterized at laboratory ambient on the Tiny Tapeout dev kit |
| Pilot | Package | n/a | The shuttle packages the chip on its dev-kit carrier |
| Pilot | Security | n/a | The pilot has no firmware to protect; read-back stays open by design |
| Pilot | Reliability | n/a | Engineering samples; no service-life target |
| Pilot | Safety | n/a | Automotive profile off |

## 6. MVP scale

The MRD declares the module a scaled-down version of the LLM-capable M.2 modules on the market [S4]. These rows are set below the market references on purpose:

| Spec | MVP target | Market reference | Scale |
| --- | --- | --- | --- |
| SPEC-001 | 10.24 TOPS INT8 [S1] | Hailo-10H 20 TOPS INT8 [S11] | About 1/2 |
| SPEC-002 | 20.48 TOPS W4A8 [S1] | Hailo-10H 40 TOPS INT4 [S11] | About 1/2 (and W4A8, not W4A4) |
| SPEC-011 | 50 frames/s YOLO11m [S1] | DX-M1 about 155 YOLO11m-equivalent frames/s [S17] | About 1/3 |
| SPEC-030 | 4 GB [S4] | Hailo-10H 4 or 8 GB [S11] | Lower option |
| SPEC-042 | M.2 2280 only [S4] | Hailo-10H M.2 2242 and 2280 [S11] | 2242 removed |
| SPEC-070 | -20 to 70 °C [S4] | Hailo-10H -40 to 85 °C [S11] | Narrowed |
| SPEC-100 | Linux [S4] | Hailo-10H Linux, Windows, Android [S11] | Windows and Android removed |

Not scaled: decode memory bandwidth (SPEC-032), host link (SPEC-040), nonlinear operators (SPEC-023) and the power class (SPEC-050).

## 7. Comparison with top competitors

Top three by adjusted weighted total in `docs/product-research/competition/scorecard.md`: COMP-nxp-ara240, COMP-axelera-ai-metis, COMP-hailo-10h [S17].

| Metric | OURS (target) | COMP-nxp-ara240 | COMP-axelera-ai-metis | COMP-hailo-10h | Basis |
| --- | --- | --- | --- | --- | --- |
| LLM decode, 3B basis | 8 tokens/s (SPEC-004) [S1] | 20.1 3B-equivalent tokens/s, scaled from a Llama2-7B claim [S17] | No published rate [S17] | 2.60 tokens/s measured on Llama 3.2 3B [S17] | Normalized in benchmarks.md (BM-08, BM-01); the Ara240 value is a scaled claim |
| Detection, YOLO11m-equivalent | 50 frames/s (SPEC-011) [S1] | 40.0 frames/s scaled from YOLOv8n [S17] | 272.3 frames/s scaled from YOLOv8m [S17] | No published rate [S17] | Normalized by GFLOPs in benchmarks.md (BM-10, BM-13) |
| Typical power | 3.0 W on WL-01 (SPEC-051) [S14] | 6.5 W typical [S17] | 3.5 to 9 W typical, 10 W TDP [S17] | 2.5 W typical [S17] | Vendor typical figures, not measured on the same workload |
| Module memory | 4 GB, 34.1 GB/s (SPEC-030, SPEC-032) [S4][S5] | Up to 16 GB LPDDR4 [S17] | 1 GB (M.2) or up to 16 GB (M.2 Max) [S17] | 4 or 8 GB LPDDR4/4X [S17] | Datasheets; competitor bandwidths not published |
| Host link | PCIe Gen3 x4 (SPEC-040) [S7] | PCIe Gen4 x4, USB 3.2 [S17] | PCIe Gen3 x4 [S17] | PCIe Gen3 x4 [S17] | Datasheets |
| Hardware nonlinear operators | Yes (SPEC-023) | Not stated [S17] | Not stated [S17] | Not stated [S17] | Datasheets |

## 8. Open items

- OI-01: find a sourced logic and SRAM density for the 16nm/12nm production node and replace the Low-confidence area leaves behind SPEC-090; owner chief-architect; due G3; RISK-015.
- OI-02: confirm the volume ASP and unit cost with OEM quotes (business basis of SPEC-090 and the production go decision); owner product-manager; due G3; RISK-007.
- OI-03: re-read the Llama 3.2 3B configuration (layers, KV heads, head dimension) behind SPEC-035; owner chief-architect; due G3; RISK-003.
- OI-04: read the Tiny Tapeout calculator price and the Sky130 chip terms for SPEC-502 and SPEC-503; owner program-manager; due G8; RISK-009.
- OI-05: build the open runtime backend behind SPEC-102; owner product-manager; due G4; RISK-013.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md`, version 1.0 (approved for G2): REQ rows behind every SPEC row (10.24 and 20.48 TOPS, 5,120 MACs, 1.0 GHz, 8, 18, 15, 7 and 6 tokens/s, 1.5, 0.6 and 6 s, 50, 30 and 400 per second, 32-bit and 24-bit accumulators, 8-bit KV cache, 4 MiB SRAM, 4096 tokens, 20 GB/s, 2.5 tokens/J, 15 frames/s per W, 3.3 V and 1.6 A, 105 °C, 15 mm, 20 mm², 90%, 5 years, 3,328 bits, 8 MACs, 20 MHz, 100%).
- [S2] Project file `docs/decisions/ADR-0002-numerics-w4a8-and-int8.md`: W4A8 with group size 32 and INT8.
- [S3] Meta, Llama 3.2 3B Instruct model card, read 2026-12-14: MMLU BF16 63.4 (3B) and 49.3 (1B); SpinQuant 62 and 47.3. https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct
- [S4] Project file `docs/product-research/concept/mrd.md`, version 1.0 (frozen): MVP scope (4 GB, M.2 2280, -20 to 70 °C, Linux on x86-64 and Arm64).
- [S5] Micron, LPDDR4X/LPDDR4 SDRAM datasheet (z42m), Rev. I 04/2023, read 2026-12-14: 4266 Mb/s per pin; x32 per die. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8606/z42m-embedded-lpddr4x-lpddr4.pdf
- [S6] Meta, Llama 3.2 1B model card, read 2026-12-14: 3.21B parameters for 3B; 3B SpinQuant file 2,435 MB. https://huggingface.co/meta-llama/Llama-3.2-1B
- [S7] Hailo, Hailo-8 M.2 module page, read 2026-12-14: PCIe Gen3, 4 lanes, up to 32 Gb/s. https://hailo.ai/products/ai-accelerators/hailo-8-m2-ai-acceleration-module/
- [S8] DFRobot, DX-M1 AI Accelerator wiki, read 2026-12-14: M.2 M-Key 2280, 22 mm x 80 mm. https://wiki.dfrobot.com/SKU_DFR1252_DX-M1%20AI%20Accelerator
- [S9] Silicon Analysts, Foundry Engagement Guide, August 2026, read 2026-12-14: 16nm/12nm full mask set USD 2M to 3M (estimates). https://siliconanalysts.com/guide/foundry-engagement
- [S10] MLCommons, MLPerf Client page, read 2026-12-14: v2.5 task shapes; runtime paths llama.cpp and ONNX Runtime GenAI. https://mlcommons.org/benchmarks/client/
- [S11] Hailo, Hailo-10H M.2 module page, read 2026-12-14: 40 TOPS INT4, 20 TOPS INT8; 4 or 8 GB; M.2 2242 and 2280; -40 to 85 °C; Linux, Windows, Android. https://hailo.ai/products/generative-ai-accelerators/hailo-10h-m-2-generative-ai-acceleration-module/
- [S12] Tiny Tapeout ttsky-verilog-template `info.yaml`, read 2026-12-14: Sky130 tiles; 8 input, 8 output and 8 bidirectional pins. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S13] Project files `docs/decisions/ADR-0001-pilot-shuttle-ttsky27a.md` and `ADR-0004-pilot-tile-configuration.md`: TTSKY27a primary, TTSKY27b backup; 8x2 tiles.
- [S14] Project file `docs/product-research/requirements/ppa-budget.md`, version 1.0 (approved for G2): roots 5,000 and 3,000 mW, 10 mW pilot, 288,576 µm² pilot outline, die estimate 13 mm², 4,096 KiB SRAM split, pilot storage leaves.
- [S15] Project file `docs/product-research/requirements/power-states.md`, version 1.0 (approved for G2): 400 and 150 mW states, 20 ms resume, 2 s cold start, 585 mW duty-cycle average.
- [S16] Project file `docs/product-research/requirements/interfaces.md`, version 1.0 (approved for G2): 3.94 GB/s per direction, JTAG at 10 MHz, one byte per clock pilot stream.
- [S17] Project files `docs/product-research/competition/competitors.md`, `benchmarks.md` and `scorecard.md`, version 1.0: competitor values and normalizations quoted in section 7.

## Assumptions

- [A1] 5,120 MACs × 2 × 1.0 GHz = 10.24 TOPS; W4A8 at twice that rate = 20.48 TOPS (SRS [A1]).
- [A2] 4266 MT/s × 64 bits ÷ 8 = 34.1 GB/s peak; 8 tokens/s × 2.435 GB = 19.5 GB/s sustained, rounded up to 20 GB/s.
- [A3] KV cache 2 × 28 × 8 × 128 × 4096 × 1 byte ≈ 235 MB, with the model geometry still to be re-read (OI-03).
- [A4] Duty cycle of an edge-box assistant from `power-states.md`: 10% decode, 60% idle, 30% standby.
- [A5] 5.0 W ÷ 3.3 V ≈ 1.52 A, rounded up to 1.6 A.
- [A6] Signature scheme chosen by the chief architect as a widely supported default (SRS [A13]).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | chief-architect | First draft: 58 production and 15 pilot rows, MVP-scale table, comparison with the top three competitors, open items |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
