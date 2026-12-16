# AVS-1 verification plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-VERIFICATION-PLAN | 0.3 | Draft | 2026-12-16 | dv-engineer |

## 1. Strategy

- Block benches in cocotb on Verilator compare every datapath result bit-exact with the golden model's vectors (`model/vectors/`, golden run RUN-2908d1ec79); a mismatch is a failure, never a tolerance [S1].
- SymbiYosys formal properties cover the register access policies, the valid/ready rules, the lockstep comparators and every clock-domain crossing of ADASVISIONSOC-AP-CLOCK-RESET.
- Fault injection in simulation (S7) and on the pilot silicon (S14) measures the safety mechanisms against REQ-SAF-010, REQ-SAF-017 and REQ-SAF-018; the production FMEDA uses the S7 campaign's coverage.
- Gate-level simulation in S9 replays the golden vectors on the netlist; an FPGA prototype in S13 runs the three networks end to end with the driver; silicon tests in S14 close the interface, power, ESD and timing rows.
- Model-level accuracy (REQ-NUM-002 to REQ-NUM-004) is measured by running the quantised networks through the golden model's functions on the datasets of the workload catalogue; the RTL then only has to be bit-exact.

## 2. Plan

| ID | Feature | Block | Req | Method | Coverage goal | Stage |
| --- | --- | --- | --- | --- | --- | --- |
| VP-001 | Convolution and GEMM bit-exact against `conv2d_i8` and `gemm_i8`, both lockstep copies | BLK-cnn-array | REQ-PERF-005, REQ-NUM-005, REQ-SW-004 | simulation | 100% of the golden conv2d_i8, gemm_i8 and requantize vectors pass bit-exact | S7 |
| VP-002 | Pilot layer WL-12 bit-exact on the four MAC lanes | BLK-cnn-array | REQ-NUM-005, REQ-SW-004 | simulation | 100% of the 64 golden pilot_layer_i8 vectors pass bit-exact | S7 |
| VP-003 | Pilot silicon runs WL-12 bit-exact | BLK-cnn-array | REQ-NUM-005, REQ-SW-004 | silicon | 100% of output words equal the golden model on every pilot vector | S14 |
| VP-004 | SiLU, sigmoid, ReLU, pooling, resize, concat, add and arg-max kernels against the golden model | BLK-cnn-vector | REQ-NUM-002, REQ-NUM-003, REQ-NUM-004 | simulation | 100% of the golden silu_i8, sigmoid_u8, relu_i8 and maxpool2d_i8 vectors pass bit-exact | S7 |
| VP-005 | Quantised networks within 1% of FP32 on WL-02, WL-05, WL-07, WL-08 and WL-11 | BLK-cnn-vector | REQ-NUM-002, REQ-NUM-003, REQ-NUM-004, REQ-SW-002 | analysis | score >= 0.99 x FP32 on every listed workload | S7 |
| VP-006 | Descriptor ring, version check, SYNC ordering and completion interrupts | BLK-cnn-dma | REQ-SW-001, REQ-PERF-004 | simulation | 100% functional coverage of the 14 opcodes and of ring wrap | S7 |
| VP-007 | ONNX exports of WL-01, WL-04 and WL-06 compile and run on the FPGA prototype | BLK-cnn-dma | REQ-SW-001, REQ-PERF-001, REQ-PERF-002, REQ-PERF-003 | fpga | pass: all three networks run with outputs equal to the golden model | S13 |
| VP-008 | Lockstep comparators flag every injected datapath fault | BLK-cnn-safety | REQ-SAF-010, REQ-SAF-007 | simulation | >= 90% of injected single-point faults in the array and vector DSP detected | S7 |
| VP-009 | Pilot lockstep and ECC fault-injection campaign WL-13 | BLK-cnn-safety | REQ-SAF-017, REQ-SAF-018 | silicon | 100% of injected faults flagged within 2 cycles; 100% of single-bit buffer faults corrected | S14 |
| VP-010 | Start-up self-test with injected stuck-at faults | BLK-cnn-safety | REQ-SAF-012 | simulation | self-test <= 50 ms and 100% of injected stuck-at faults in the tested blocks flagged | S7 |
| VP-011 | SECDED encode and correct against `npu_golden.secded` | BLK-sram | REQ-SAF-011, REQ-SAF-018 | simulation | 100% of the 64 golden secded_decode vectors and all 72 single-bit flips corrected | S7 |
| VP-012 | Crossbar QoS keeps the image pipeline real-time under full CNN load | BLK-noc | REQ-PERF-004 | simulation | no line-buffer overflow over 1000 simulated frames | S7 |
| VP-013 | AXI to SRAM, APB bridges and every crossing of the CDC table | BLK-noc | REQ-PERF-004 | formal | 100% of FIFO ordering and handshake stability properties proven | S7 |
| VP-014 | LPDDR4X with inline ECC at 3200 MT/s, injected errors | BLK-ddr | REQ-MEM-001, REQ-SAF-011 | silicon | pass: single-bit errors corrected, double-bit errors flagged at 3200 MT/s | S14 |
| VP-015 | Image pipeline pixel rate with three exposures | BLK-isp | REQ-PERF-007 | simulation | >= 80 MPixel/s of RAW input sustained with 3 exposures merged | S7 |
| VP-016 | CSI-2 reception of 2048 x 1280 frames at 30 frames/s without CRC errors | BLK-csi2 | REQ-IF-001 | silicon | 0 CRC errors over 1 hour of frames | S14 |
| VP-017 | Concurrent networks at camera rate on silicon | BLK-cpu | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003 | silicon | >= 30 frames/s on WL-01 and WL-04 and >= 300 crops/s on WL-06 together | S14 |
| VP-018 | Worst-case perception latency over 100,000 frames | BLK-cpu | REQ-PERF-004 | silicon | 99.9th-percentile latency <= 50 ms over 100,000 frames | S14 |
| VP-019 | Safe-state reaction to every injected fault class | BLK-safety-island | REQ-SAF-007, REQ-SAF-008 | simulation | detection plus reaction <= 10 ms; no new list, last list invalid, error pin asserted for 100% of classes | S7 |
| VP-020 | CAN-FD object list at 5 Mbit/s and the wake frame | BLK-can | REQ-IF-002, REQ-SAF-014 | simulation | 100% of frame formats sent at 5 Mbit/s; corrupted or repeated lists rejected by the receiver model | S7 |
| VP-021 | Ethernet object list through an external 1000BASE-T1 PHY | BLK-eth | REQ-IF-003, REQ-SAF-014 | silicon | pass: lists sent at frame rate for 1 hour with 0 CRC or counter errors | S14 |
| VP-022 | Secure boot from octal-SPI flash at 200 MHz | BLK-ospi | REQ-IF-004, REQ-SEC-001 | simulation | 100% of signed images boot; 100% of unsigned or modified images rejected | S7 |
| VP-023 | I2C sensor configuration, GPIO frame sync and PMIC watchdog | BLK-periph | REQ-IF-005, REQ-IF-006 | simulation | 100% of I2C transactions acknowledged; a missed watchdog answer resets the SoC | S7 |
| VP-024 | Crypto known-answer tests and authenticated update with anti-rollback | BLK-security | REQ-SEC-002, REQ-SEC-003 | simulation | 100% of AES-256, SHA-256 and TRNG known-answer tests pass; 100% of unsigned and rolled-back updates rejected | S7 |
| VP-025 | Clock-loss and supply-excursion monitors | BLK-sys-ctrl | REQ-SAF-013 | simulation | 100% of injected clock losses and supply excursions trigger the safe state | S7 |
| VP-026 | Worst-case SoC power on WL-03 at 125 °C junction | BLK-sys-ctrl | REQ-PWR-001 | silicon | SoC power <= 2500 mW on WL-03 at 125 °C, fast-leakage parts | S14 |
| VP-027 | AEC-Q100 Grade 2 temperature range | BLK-sys-ctrl | REQ-SAF-015 | silicon | pass at -40 °C and +105 °C ambient on the qualification lot | S14 |
| VP-028 | Debug lock with and without a signed token | BLK-debug | REQ-SEC-004 | simulation | debug port closed without a token and open with a valid token in 100% of cases | S7 |
| VP-029 | HBM and CDM ESD robustness | BLK-io-ring | REQ-REL-001, REQ-REL-002 | silicon | HBM >= 2000 V on every pin; CDM >= 500 V and >= 750 V on corner pins | S14 |
| VP-030 | Pilot status mode reads back flags and the cycle counter | BLK-pilot-io | REQ-DBG-002, REQ-IF-007 | simulation | 100% of status words read back after each injection in the WL-13 bench | S7 |
| VP-031 | Register access policies and reset values of every block | BLK-cnn-dma | REQ-SW-001 | formal | 100% of register properties of the 38 registers proven | S6 |
| VP-032 | Power-state transitions and isolation | BLK-sys-ctrl | REQ-PWR-001, REQ-SAF-008 | simulation | 100% of transitions of ADASVISIONSOC-AP-POWER-INTENT within their entry and exit budgets, isolation clamps checked | S7 |
| VP-033 | FMEDA of the ASIL B path with the S7 fault-injection coverage | BLK-safety-island | REQ-SAF-001, REQ-SAF-002, REQ-SAF-004, REQ-SAF-005, REQ-SAF-006 | analysis | SPFM >= 90%, LFM >= 60% and PMHF contribution <= 10 FIT for SG-01 and SG-02 | S11 |
| VP-034 | Safety concept, ASIL allocation, dependent-failure analysis, safety manual and safety software | BLK-safety-island | REQ-SAF-003, REQ-SAF-016, REQ-SW-003 | inspection | pass: every work product reviewed by the external assessor | S11 |
| VP-035 | Threat analysis and risk assessment and the cybersecurity case | BLK-security | REQ-SEC-005 | inspection | pass: TARA and cybersecurity case reviewed | S11 |
| VP-036 | Mission-profile reliability analysis (electromigration, ageing) | BLK-sys-ctrl | REQ-REL-003 | analysis | lifetime >= 10000 operating hours at the Grade 2 mission profile | S11 |
| VP-037 | Pilot process, precheck and devkit carrier | BLK-pilot-io | REQ-PROC-003, REQ-PKG-002 | inspection | pass: TTGF27a or TTGF27b precheck accepted and the devkit received | S13 |
| VP-038 | Production node and unit-cost model | BLK-io-ring | REQ-PROC-001, REQ-PROC-002 | analysis | pass: node of ADR-0002; die, package, test and royalty <= USD 8 at 400000 units a year | S11 |
| VP-039 | Application CPU cores and their clock at the worst-case corner | BLK-cpu | REQ-PERF-010 | inspection | pass: two Cortex-A55-class cores in the RTL configuration at >= 1.2 GHz at the worst-case corner of the sign-off timing report [S2] | S11 |
| VP-040 | CNN datapath and accumulator widths against the golden model | BLK-cnn-array | REQ-NUM-001 | inspection | pass: datapath widths 8 x 8 bits in and 32 bits accumulated, checked against the golden model [S2] | S6 |
| VP-041 | On-chip SRAM capacity with SECDED ECC | BLK-sram | REQ-MEM-002 | inspection | pass: >= 2 MB usable SRAM in the memory map with SECDED on every bank; single-bit errors corrected, double-bit errors flagged (VP-011) [S2] | S6 |
| VP-042 | Pilot SECDED flip-flop buffers | BLK-sram | REQ-MEM-005 | inspection | pass: 96 bytes as 12 (72,64) codewords in the netlist [S2] | S9 |
| VP-043 | Pilot hardened-macro footprint | BLK-pilot-io | REQ-AREA-002 | inspection | pass: hardened macro <= 1020 x 320 µm, 6 tiles, one slot [S2] | S11 |
| VP-044 | Dual-core lockstep safety island of Cortex-R52 class | BLK-safety-island | REQ-SAF-009 | inspection | pass: lockstep comparator in the RTL and the ASIL D certificate of the core IP in the safety manual [S2] | S11 |

## 3. Coverage and sign-off

- Every block has at least one row and every testable `Must` requirement (53 of them, verified by test, simulation, demonstration or inspection) at least one; the safety, security, reliability and process requirements verified by analysis or inspection have rows too (VP-033 to VP-038), and VP-039 to VP-044 inspect the remaining Inspection requirements; `npu-trace allocation` reports none uncovered [S2].
- A row closes when its coverage goal is met in its stage; S7 closes the simulation and formal rows, S9 repeats VP-001, VP-002, VP-004 and VP-011 on the netlist, S13 closes VP-007, and S14 the silicon rows.
- The golden vectors are the reference for every datapath row; a change to the golden model after G3 needs an ECO and reruns every row that uses it.

## Sources

- [S1] Project files `model/vectors/manifest.toml` (64 vectors per function) and `docs/architecture-and-plan/architecture/golden-model.md` (ADASVISIONSOC-AP-GOLDEN-MODEL), golden run RUN-2908d1ec79.
- [S2] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): acceptance criteria of the requirements in the plan (30 frames/s, 300 crops/s, 50 ms over 100,000 frames, 80 MPixel/s, 2500 mW at 125 °C, 10 ms safe state, 50 ms self-test, 2000 V HBM, 500 V and 750 V CDM, 1 hour of CSI-2 frames; SPFM 90%, LFM 60%, 10 FIT; 10,000 operating hours; USD 8 at 400,000 units; two cores at 1.2 GHz; 8 x 8 bits in and 32 bits accumulated; 2 MB of SECDED SRAM; 96 bytes as 12 (72,64) codewords; 1020 x 320 µm and 6 tiles; ASIL D).

## Assumptions

- [A1] cocotb, Verilator and SymbiYosys are the open verification tools of the project's toolchain; the CAD engineer pins them in `config/toolchain.lock` before S6 [S2].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dv-engineer | First plan: 32 items over the 20 blocks and the 37 testable Must requirements |
| 0.2 | 2026-12-16 | dv-engineer | Added VP-033 to VP-038 for the Must requirements verified by analysis or inspection (safety metrics and work products, TARA, reliability, pilot process, node and cost) |
| 0.3 | 2026-12-16 | dv-engineer | VP rows for Inspection-verified Must requirements |
