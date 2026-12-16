# CN-4K verification plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-VERIFICATION-PLAN | 0.2 | Draft | 2026-12-16 | dv-engineer |

**Inputs:** CLIENTNPUIP-PR-SRS (Verification column), CLIENTNPUIP-AP-MICROARCH-SPEC, CLIENTNPUIP-AP-REGISTER-MAP, CLIENTNPUIP-AP-CLOCK-RESET, CLIENTNPUIP-AP-POWER-INTENT, CLIENTNPUIP-AP-GOLDEN-MODEL (vectors of RUN-d58b7305ca), CLIENTNPUIP-AP-PERFORMANCE-MODEL.

## 1. Strategy

- Reference: the golden model's vectors in `model/vectors/` are the expected values of every datapath test; RTL must match them bit for bit, and approximate operators must stay within the bounds of CLIENTNPUIP-AP-NUMERICS (RUN-d58b7305ca).
- Methods: block and core simulation with cocotb and Verilator in S6 and S7, formal proofs of the clock crossings, register policies and context windows, power-aware simulation of the UPF draft, an FPGA prototype for the drivers and the workload rates, and silicon tests of the pilot in S14 [S1].
- Coverage: every block has at least one row; every testable `Must` requirement (Verification Test, Simulation or Demonstration) has at least one row; KPI-linked rows re-measure the performance-model numbers.

## 2. Plan

| ID | Feature | Block | Req | Method | Coverage goal | Stage |
| --- | --- | --- | --- | --- | --- | --- |
| VP-001 | INT8 GEMM matches the golden model at INT32 | BLK-mac-array | REQ-NUM-001, REQ-PERF-001 | simulation | 100% of the 64 gemm_i8 vectors bit-exact plus 10,000 random GEMMs up to K = 8192 [A1] | S7 |
| VP-002 | INT4-weight GEMM with INT8 activations | BLK-mac-array | REQ-NUM-002 | simulation | 100% of the 64 gemm_w4a8 vectors bit-exact [A1] | S7 |
| VP-003 | INT4-weight GEMM with 16-bit activations and the two-pass K split | BLK-mac-array | REQ-NUM-003 | simulation | 100% of the 64 gemm_w4a16 vectors bit-exact and the K = 8192 two-pass case equal to the exact product [A1] | S7 |
| VP-004 | Pilot 4x4 tile retires 16 MACs per cycle at 50 MHz | BLK-mac-array | REQ-PERF-012, REQ-NUM-001, REQ-NUM-002 | simulation | 16 MACs per cycle on 100% of streamed WL-13 GEMM cycles; setup slack >= 0 at 20 ns in the flow's timing report | S7 |
| VP-005 | Softmax and RMSNorm within their bounds | BLK-nonlinear | REQ-NUM-008 | simulation | max error <= 0.0045 (softmax) and 0.51 LSB (RMSNorm) on 100% of golden vectors; mean error <= 1/256 on WL-14 rows | S7 |
| VP-006 | GELU, SiLU, RoPE and LayerNorm within their bounds | BLK-nonlinear | REQ-NUM-009, REQ-NUM-005, REQ-NUM-007 | simulation | max error <= the numerics bound on 100% of golden vectors | S7 |
| VP-007 | SRAM banks and arbiter, read after write and bank conflicts | BLK-sram | REQ-MEM-001, REQ-MEM-002 | simulation | 100% of addresses of one bank and 100% of port-pair conflict crosses, for 1024, 2048 and 4096 KiB builds | S6 |
| VP-008 | Retained bank keeps its contents through Retention | BLK-sram | REQ-PWR-004 | simulation | 100% of 64 KiB patterns intact after 10 power-aware Retention cycles [A2] | S7 |
| VP-009 | AXI4 protocol on both 256-bit managers | BLK-dma | REQ-IF-001 | simulation | 0 protocol-checker violations; 100% of burst lengths and types covered | S7 |
| VP-010 | Sustained system-memory read bandwidth | BLK-dma | REQ-MEM-003 | simulation | >= 64 GB/s over 16 MB of streamed reads with a 200 ns memory model [A3] | S7 |
| VP-011 | WL-01 weight streaming and decode rate | BLK-dma | REQ-MEM-004, REQ-PERF-003 | fpga | WL-01 runs with weights streamed from system memory; decode >= 13.2 tokens/s scaled to 1.4 GHz and 64 GB/s [A4] | S7 |
| VP-012 | Context memory windows block cross-context access | BLK-dma | REQ-SEC-002 | formal | 100% of window properties proven: no access outside the issuing context's window, error interrupt raised | S7 |
| VP-013 | Clock crossings of the DMA, control and debug blocks | BLK-ctrl | REQ-IF-002, REQ-IF-003 | formal | 100% of CDC rows of CLIENTNPUIP-AP-CLOCK-RESET for BLK-dma, BLK-ctrl and BLK-debug proven by structural CDC and FIFO ordering properties | S7 |
| VP-014 | AXI4-Lite register access policies and reset values | BLK-ctrl | REQ-IF-002 | simulation | 100% of the BLK-ctrl, BLK-dma and BLK-pmu registers read, written and reset-checked | S6 |
| VP-015 | Per-context completion and error interrupts | BLK-ctrl | REQ-IF-003, REQ-SEC-001 | simulation | 2 interrupt lines asserted on completion and on error; 100% of the IRQ_STATUS causes covered | S7 |
| VP-016 | Modified firmware is rejected | BLK-ctrl | REQ-SEC-003 | simulation | 100% of corrupted-signature images rejected and the core held in reset | S7 |
| VP-017 | Power states and transitions within their limits | BLK-pmu | REQ-PWR-005, REQ-IF-004 | simulation | 100% of the 6 transitions of CLIENTNPUIP-PR-POWER-STATES complete through the handshake within their limits in power-aware simulation | S7 |
| VP-018 | Idle sub-blocks show no clock toggles | BLK-pmu | REQ-CLK-003, REQ-PWR-003 | simulation | 0 clock toggles on gated sub-blocks during 10,000 idle cycles [A2] | S7 |
| VP-019 | Counters match simulation | BLK-debug | REQ-DBG-001 | simulation | every counter within 1% of the simulation's own count on WL-11 layers | S7 |
| VP-020 | Camera effect frame rate | BLK-nonlinear | REQ-PERF-006 | fpga | WL-06 at >= 30 frames/s scaled to 1.4 GHz [A4] | S7 |
| VP-021 | Voice focus real-time factor | BLK-mac-array | REQ-PERF-007 | fpga | WL-08 latency <= 2 ms per 10 ms hop scaled to 1.4 GHz [A4] | S7 |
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

## 3. Coverage and sign-off

- S7 signs off when every row above at S6 or S7 meets its goal, line and toggle coverage of the RTL reach 95% [A5], and every waived item has a written reason.
- Uncovered requirements: no testable `Must` row is uncovered. The `Should` performance rows REQ-PERF-004, REQ-PERF-005, REQ-PERF-008, REQ-PERF-009 and REQ-PERF-013 get their own FPGA or simulation rows in the next revision, once the compiler maps WL-02, WL-03, WL-09, WL-11 and WL-13.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): Verification column and acceptance criteria of every REQ- row cited above.

## Assumptions

- [A1] Random GEMMs and the vector counts come from the golden model's seeded generator; 10,000 random cases per mode is the dv-engineer's choice for S7.
- [A2] Ten Retention cycles and 10,000 idle cycles are enough to expose state loss or a stray enable in simulation.
- [A3] A 200 ns system-memory latency model is a typical LPDDR5X round trip; 32 outstanding reads of 64 bytes per manager cover it (CLIENTNPUIP-AP-REGISTER-MAP, AXI_CFG).
- [A4] The FPGA prototype runs below 1.4 GHz; its rates are scaled by clock and bandwidth to DP-01 and compared with the KPI targets plus the G3 margin (13.2 tokens/s is 12 × 1.1).
- [A5] 95% line and toggle coverage is the sign-off bar set by the dv-engineer for licensee-grade IP (REQ-PROC-003).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dv-engineer | First plan: 31 items covering every block and every testable Must requirement |
| 0.2 | 2026-12-16 | dv-engineer | VP rows for Inspection-verified Must requirements |
