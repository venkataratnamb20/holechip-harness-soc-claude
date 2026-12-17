# CN-4K verification plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-VERIFICATION-PLAN | 0.4 | Draft | 2026-12-17 | dv-engineer |

**Inputs:** CLIENTNPUIP-PR-SRS (Verification column), CLIENTNPUIP-AP-MICROARCH-SPEC, CLIENTNPUIP-AP-REGISTER-MAP, CLIENTNPUIP-AP-CLOCK-RESET, CLIENTNPUIP-AP-POWER-INTENT, CLIENTNPUIP-AP-GOLDEN-MODEL (vectors of RUN-9e3b4cdf33), CLIENTNPUIP-AP-PERFORMANCE-MODEL, ADR-0006, ADR-0007, ADR-0008.

## 1. Strategy

- Reference: the golden model's vectors in `model/vectors/` are the expected values of every datapath test; RTL must match them bit for bit, and approximate operators must stay within the bounds of CLIENTNPUIP-AP-NUMERICS (RUN-9e3b4cdf33). The first vectors of every case are at production size (K up to 8192, rows of 3072, head dimension 128, a convolution reduction of 4608), so no datapath goal rests on toy sizes.
- Methods: block and core simulation with cocotb and Verilator in S6 and S7, formal proofs of the clock crossings, register policies and context windows, power-aware simulation of the UPF drafts, an FPGA prototype for the drivers and the workload rates, analysis of synthesis, timing and power results for the requirements the SRS verifies by Analysis, and silicon tests of the pilot in S14 [S1].
- Coverage: every block has at least one row; every `Must` requirement has at least one row, whatever its verification method; KPI-linked rows re-measure the performance-model numbers.

## 2. Plan

| ID | Feature | Block | Req | Method | Coverage goal | Stage |
| --- | --- | --- | --- | --- | --- | --- |
| VP-001 | INT8 GEMM matches the golden model at INT32 | BLK-mac-array | REQ-NUM-001, REQ-PERF-001 | simulation | 100% of the 64 gemm_i8 vectors bit-exact plus 10,000 random GEMMs up to K = 8192 [A1] | S7 |
| VP-002 | INT4-weight GEMM with INT8 activations | BLK-mac-array | REQ-NUM-002 | simulation | 100% of the 64 gemm_w4a8 vectors bit-exact [A1] | S7 |
| VP-003 | INT4-weight GEMM with 16-bit activations, group scales and the 48-bit read-out | BLK-mac-array | REQ-NUM-003 | simulation | 100% of the 64 gemm_w4a16 and 64 gemm_w4a16_grouped vectors bit-exact, including K = 8192 in one pass [A1] | S7 |
| VP-004 | Pilot 4x4 tile retires 16 MACs per cycle at 50 MHz | BLK-mac-array | REQ-PERF-012, REQ-NUM-001, REQ-NUM-002 | simulation | 16 MACs per cycle on 100% of streamed WL-13 GEMM cycles; setup slack >= 0 at 20 ns in the flow's timing report | S7 |
| VP-005 | INT8 softmax and RMSNorm within their bounds | BLK-nonlinear | REQ-NUM-008 | simulation | max error <= 0.0045 (softmax) and 0.51 LSB (RMSNorm) on 100% of golden vectors; mean error <= 1/256 on WL-14 rows | S7 |
| VP-006 | GELU, SiLU, sigmoid, tanh, RoPE, LayerNorm, residual add, gated multiply, depthwise convolution and pooling within their bounds | BLK-nonlinear | REQ-NUM-009, REQ-NUM-005, REQ-NUM-007 | simulation | max error <= the numerics bound on 100% of the golden vectors of those 11 functions | S7 |
| VP-007 | SRAM banks and arbiter, read after write and bank conflicts | BLK-sram | REQ-MEM-001, REQ-MEM-002 | simulation | 100% of addresses of one bank and 100% of port-pair conflict crosses, for 1024, 2048 and 4096 KiB builds | S6 |
| VP-008 | Retained bank keeps its contents through Retention | BLK-ret-sram | REQ-PWR-004 | simulation | 100% of 64 KiB patterns intact after 10 power-aware Retention cycles of top.upf, with BLK-sram switched off [A2] | S7 |
| VP-009 | AXI4 protocol on both 256-bit managers | BLK-dma | REQ-IF-001 | simulation | 0 protocol-checker violations; 100% of burst lengths and types covered | S7 |
| VP-010 | Sustained system-memory read bandwidth | BLK-dma | REQ-MEM-003 | simulation | >= 64 GB/s over 16 MB of streamed reads with a 200 ns memory model [A3] | S7 |
| VP-011 | WL-01 weight streaming and decode rate | BLK-dma | REQ-MEM-004, REQ-PERF-003 | fpga | WL-01 runs with weights streamed from system memory; decode >= 13.2 tokens/s scaled to 1.25 GHz and 64 GB/s [A4] | S7 |
| VP-012 | Context memory windows block cross-context access | BLK-dma | REQ-SEC-002 | formal | 100% of window properties proven: no access outside the issuing context's window, error interrupt raised, and no host write changes a window once WIN_LOCK is set | S7 |
| VP-013 | Clock crossings of the DMA, control and debug blocks | BLK-ctrl | REQ-IF-002, REQ-IF-003 | formal | 100% of CDC rows of CLIENTNPUIP-AP-CLOCK-RESET for BLK-dma, BLK-ctrl and BLK-debug proven by structural CDC and FIFO ordering properties | S7 |
| VP-014 | AXI4-Lite register access policies and reset values | BLK-ctrl | REQ-IF-002 | simulation | 100% of the BLK-pmu, BLK-ctrl and BLK-dma registers read, written and reset-checked through the always-on front end, including forwarding in D0 | S6 |
| VP-015 | Per-context completion and error interrupts | BLK-ctrl | REQ-IF-003, REQ-SEC-001 | simulation | 2 interrupt lines asserted on completion and on error; 100% of the IRQ_STATUS causes covered | S7 |
| VP-016 | Only authenticated firmware runs | BLK-pmu | REQ-SEC-003 | simulation | 100% of FW_BOOT writes without FW_AUTH rejected with the core held in reset; 100% of non-secure writes to FW_BASE, FW_LEN and FW_AUTH ignored; a write to FW_BASE or FW_LEN clears FW_AUTH; 100% of authenticated images copied into BLK-ret-sram and run | S7 |
| VP-017 | Power states and transitions within their limits | BLK-pmu | REQ-PWR-005, REQ-IF-004 | simulation | 100% of the 6 transitions of CLIENTNPUIP-PR-POWER-STATES complete through the handshake within their limits in power-aware simulation | S7 |
| VP-018 | Idle sub-blocks show no clock toggles | BLK-pmu | REQ-CLK-003, REQ-PWR-003 | simulation | 0 clock toggles on gated sub-blocks during 10,000 idle cycles [A2] | S7 |
| VP-019 | Counters match simulation | BLK-debug | REQ-DBG-001 | simulation | every counter within 1% of the simulation's own count on WL-11 layers | S7 |
| VP-020 | Camera effect frame rate | BLK-nonlinear | REQ-PERF-006 | fpga | WL-06 at >= 30 frames/s scaled to 1.25 GHz [A4] | S7 |
| VP-021 | Voice focus real-time factor | BLK-mac-array | REQ-PERF-007 | fpga | WL-08 latency <= 2 ms per 10 ms hop scaled to 1.25 GHz [A4] | S7 |
| VP-022 | Assistant accuracy with 4-bit weights and 16-bit activations | BLK-mac-array | REQ-NUM-005 | analysis | WL-04 task score >= 98% of BF16 with the golden model on the evaluation set | S7 |
| VP-023 | ResNet-50 accuracy at INT8 | BLK-mac-array | REQ-NUM-006 | analysis | WL-12 top-1 >= 99% of FP32 (76.46%) with the golden model | S7 |
| VP-024 | Whisper accuracy at INT8 | BLK-nonlinear | REQ-NUM-007 | analysis | WL-10 word accuracy >= 99% of FP32 with the golden model | S7 |
| VP-025 | Windows driver runs the catalogue | BLK-ctrl | REQ-SW-001 | fpga | WL-01 to WL-12 run on Windows through the driver on the prototype | S7 |
| VP-026 | Linux driver and runtime run the catalogue | BLK-ctrl | REQ-SW-002 | fpga | WL-01 to WL-12 run on Linux through the driver on the prototype | S7 |
| VP-027 | ONNX Runtime provider without custom kernels | BLK-ctrl | REQ-SW-003 | fpga | 12 catalogue models import and run with no custom kernels | S7 |
| VP-028 | Pilot SPI commands, read-back and the SPI clock crossing | BLK-pilot-io | REQ-IF-006, REQ-DBG-002 | simulation | 100% of SPI opcodes and frame lengths covered; every pilot register read back; CDC rows of BLK-pilot-io proven | S7 |
| VP-029 | Pilot pin use and precheck | BLK-pilot-io | REQ-IF-005, REQ-AREA-002 | inspection | <= 24 pins used; Tiny Tapeout precheck passes | S11 |
| VP-030 | Pilot operand streaming with 192 skew bits | BLK-pilot-io | REQ-MEM-005, REQ-IF-006 | simulation | 100% of WL-13 operands streamed and skewed correctly; skew storage = 192 bits | S7 |
| VP-031 | Pilot silicon runs WL-13 bit-exact | BLK-pilot-io | REQ-IF-006, REQ-PERF-012, REQ-SW-007 | silicon | 100% of WL-13 output words equal the golden model on the dev kit | S14 |
| VP-032 | IP release package: integration guide, register map, datasheet and reference-node area and power figures | BLK-ctrl | REQ-SW-006 | inspection | pass: the four documents are in the release package [S1] | S14 |
| VP-033 | Pilot tile built on Sky130 through TTSKY27a with the open flow | BLK-pilot-io | REQ-PROC-001 | inspection | pass: GDS accepted by the TTSKY27a precheck [S1] | S11 |
| VP-034 | Peak INT8 throughput at the specified operating point | BLK-mac-array | REQ-PERF-001 | analysis | pass: MACs in the synthesised netlist x 2 x the post-route clock >= 10.24 TOPS (4096 x 2 x 1.25 GHz); KPI-01 re-run with the post-route clock | S11 |
| VP-035 | Core clock closes 1.25 GHz | BLK-mac-array | REQ-CLK-001 | analysis | setup slack >= 0 at a 0.8 ns clk_core period at the typical corner in reference place and route of the 5 nm-class node | S11 |
| VP-036 | Pilot tile closes 50 MHz | BLK-pilot-io | REQ-CLK-002 | analysis | setup slack >= 0 at a 20 ns clk_pilot period in the LibreLane signoff timing of the 4x2 tile | S11 |
| VP-037 | Peak power on WL-11 | BLK-mac-array | REQ-PWR-001 | analysis | <= 1500 mW at peak INT8 activity on WL-11 from gate-level switching activity on the reference node, typical corner; KPI-09 re-run with the measured energy per operation (RISK-021) | S11 |
| VP-038 | Camera-effect energy per frame | BLK-mac-array | REQ-PWR-002 | analysis | <= 1 mJ per frame at the NPU rail on WL-07 from gate-level power of the reference netlist; KPI-10 re-run with the measured constants | S11 |
| VP-039 | Four-core configuration | BLK-ctrl | REQ-PERF-011 | analysis | pass: 4 x 10.24 = 40.96 TOPS (DP-07) and a four-core RTL simulation in which EVT.SIGNAL and EVT.WAIT order a WL-02 layer split across the cores, with outputs equal to the one-core run, built with the same driver and compiler | S7 |
| VP-040 | Synthesis on both node classes | BLK-sram | REQ-PROC-002 | analysis | pass: the RTL synthesises on a 5 nm-class and a 6 nm-class library with each SRAM compiler's macros for BLK-sram, BLK-ret-sram and the accumulator SRAM of BLK-mac-array; reference place and route on one | S9 |
| VP-041 | 16-bit and long-row non-GEMM operators at production size | BLK-nonlinear | REQ-NUM-008, REQ-NUM-009, REQ-NUM-005 | simulation | 100% of the vectors of softmax_i8_u16, softmax_i16_u16 (with the causal mask), rmsnorm_i16, silu_i16 and rope_i16 bit-exact, including 3072-element rows and head dimension 128; every row sum within the manifest tolerance | S7 |
| VP-042 | 16-bit attention products and FP16 GEMM | BLK-mac-array | REQ-NUM-003, REQ-NUM-004 | simulation | 100% of the gemm_i16 vectors (K up to 1086) and gemm_fp16 vectors (K up to 3072) bit-exact | S7 |
| VP-043 | Convolution and per-channel requantisation | BLK-mac-array | REQ-NUM-006, REQ-NUM-001 | simulation | 100% of the conv2d_i8 vectors (reduction up to 4608, through the im2col addressing) and requantize_channels vectors bit-exact | S7 |
| VP-044 | Two contexts run concurrently | BLK-ctrl | REQ-SEC-001, REQ-SEC-002 | simulation | pass: WL-06 and WL-01 run concurrently in two contexts, each meeting its PERF row scaled to the simulated clock, with 0 cross-context accesses | S7 |
| VP-045 | Doorbell wake from Retention and D0-idle | BLK-pmu | REQ-IF-004, REQ-PWR-005 | simulation | 100% of doorbells written in D0-idle and Retention wake the core within the exit limits and reach the ring; 100% of other register accesses in Retention and Off answered with SLVERR without a bus hang, in power-aware simulation of top.upf | S7 |
| VP-046 | Pilot non-GEMM unit on the shared multiplier | BLK-nonlinear | REQ-NUM-008, REQ-PERF-012 | simulation | 100% of pilot softmax and RMSNorm vectors bit-exact through the shared multiplier, interleaved with PILOT.RUN passes; 0 cycles in which both users drive it | S7 |
| VP-047 | First-token latency of the language models | BLK-mac-array | REQ-PERF-004, REQ-PERF-005 | fpga | WL-02 first token <= 0.5 s and WL-03 <= 3.0 s scaled to 1.25 GHz and 64 GB/s [A4] | S7 |
| VP-048 | Speech recognition real-time factor | BLK-mac-array | REQ-PERF-008 | fpga | WL-09 real-time factor <= 0.25 scaled to 1.25 GHz [A4] | S7 |
| VP-049 | ResNet-50 Offline throughput | BLK-mac-array | REQ-PERF-009 | fpga | WL-11 >= 600 inferences/s in the MLPerf Offline scenario, scaled to 1.25 GHz; the measured convolution utilisation replaces the model's system factor (RISK-017) [A4] | S7 |
| VP-050 | Pilot WL-13 forward pass in cycles | BLK-pilot-io | REQ-PERF-013 | simulation | <= 50000 cycles for the WL-13 forward pass in RTL simulation of the pilot tile | S7 |
| VP-051 | D0-idle and Retention power | BLK-pmu | REQ-PWR-003, REQ-PWR-004 | analysis | <= 20 mW in D0-idle and <= 0.5 mW in Retention from library leakage of the reference netlist with the domains of top.upf | S11 |

## 3. Coverage and sign-off

- S7 signs off when every row above at S6 or S7 meets its goal, line and toggle coverage of the RTL reach 95% [A5], and every waived item has a written reason.
- Uncovered requirements: none of the `Must` rows. Every `Must` requirement verified by Analysis has its own `analysis` row (VP-034 to VP-040), and the `Should` performance rows REQ-PERF-004, REQ-PERF-005, REQ-PERF-008, REQ-PERF-009 and REQ-PERF-013 have their own rows (VP-047 to VP-050).

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): Verification column and acceptance criteria of every REQ- row cited above.

## Assumptions

- [A1] Random GEMMs and the vector counts come from the golden model's seeded generator; 10,000 random cases per mode is the dv-engineer's choice for S7.
- [A2] Ten Retention cycles and 10,000 idle cycles are enough to expose state loss or a stray enable in simulation.
- [A3] A 200 ns system-memory latency model is a typical LPDDR5X round trip; 32 outstanding reads of 64 bytes per manager cover it (CLIENTNPUIP-AP-REGISTER-MAP, AXI_CFG).
- [A4] The FPGA prototype runs below 1.25 GHz; its rates are scaled by clock and bandwidth to DP-01 and compared with the KPI targets plus the G3 margin (13.2 tokens/s is 12 × 1.1).
- [A5] 95% line and toggle coverage is the sign-off bar set by the dv-engineer for licensee-grade IP (REQ-PROC-003).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dv-engineer | First plan: 31 items covering every block and every testable Must requirement |
| 0.2 | 2026-12-16 | dv-engineer | VP rows for Inspection-verified Must requirements |
| 0.3 | 2026-12-17 | dv-engineer | Rework after the independent review: `analysis` rows for REQ-PERF-001, REQ-CLK-001, REQ-CLK-002, REQ-PWR-001, REQ-PWR-002, REQ-PERF-011 and REQ-PROC-002; production-size and 16-bit non-GEMM rows, attention, FP16, convolution and per-channel requantisation rows from RUN-4d67b85c11; concurrent contexts, doorbell wake from Retention, firmware authentication, window lock and the pilot's shared multiplier; the Should performance rows; 1.25 GHz throughout |
| 0.4 | 2026-12-17 | dv-engineer | Re-recorded golden run RUN-4d67b85c11 as RUN-9e3b4cdf33 after formatting the golden model (ruff format and docstring fixes, no code change; vectors unchanged); results unchanged |
