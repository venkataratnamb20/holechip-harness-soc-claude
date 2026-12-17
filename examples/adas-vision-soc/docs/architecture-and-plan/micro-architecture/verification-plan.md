# AVS-1 verification plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-VERIFICATION-PLAN | 0.5 | Draft | 2026-12-17 | dv-engineer |

## 1. Strategy

- Block benches in cocotb on Verilator compare every datapath result bit-exact with the golden model's vectors (`model/vectors/`, 14 functions at production sizes, golden run RUN-48f4732fb8); a mismatch is a failure, never a tolerance [S1].
- SymbiYosys formal properties cover the register access policies, the valid/ready rules, the lockstep comparators and every clock-domain crossing of ADASVISIONSOC-AP-CLOCK-RESET.
- Fault injection in simulation (S7) and on the pilot silicon (S14) measures every safety mechanism of ADASVISIONSOC-AP-ARCHITECTURE-SPEC section 4 against its diagnostic-coverage target: the engine's lockstep and memories (VP-008, VP-010, VP-011, VP-053), the camera input (VP-046), the image pipeline (VP-047), the crossbar (VP-048), the CPUs' post-processing (VP-049) and the always-on bus (VP-050); the production FMEDA (VP-033) uses the S7 campaign's coverage.
- Performance and power are verified before silicon: a cycle-level model of the engine, SRAM, DMA and LPDDR4X calibrated against the engine RTL in S7 (VP-045), cycle counts of the concurrent networks on the FPGA prototype in S13 (VP-052), and gate-level power of the netlist with the S7 activity in S9 (VP-051). The modelled KPIs of ADASVISIONSOC-AP-PERFORMANCE-MODEL are replaced by these measurements, recorded with `npu-perf import`.
- Gate-level simulation in S9 replays the golden vectors on the netlist; an FPGA prototype in S13 runs the three networks end to end with the driver; silicon tests in S14 close the interface, power, ESD and timing rows.
- Model-level accuracy (REQ-NUM-002 to REQ-NUM-004) is measured by running the quantised networks through the golden model's functions on the datasets of the workload catalogue; the RTL then only has to be bit-exact.

## 2. Plan

| ID | Feature | Block | Req | Method | Coverage goal | Stage |
| --- | --- | --- | --- | --- | --- | --- |
| VP-001 | Convolution and GEMM bit-exact on the 64 x 64 array with multi-pass accumulation and write-back activation, both lockstep copies | BLK-cnn-array | REQ-PERF-005, REQ-NUM-001, REQ-NUM-005, REQ-SW-004 | simulation | 100% of the golden conv2d_i8 (reductions up to 4608), gemm_i8 (K up to 2048), requantize, relu_i8, silu_i8 and sigmoid_u8 vectors pass bit-exact | S7 |
| VP-002 | Pilot layer WL-12 bit-exact on the four MAC lanes | BLK-cnn-array | REQ-NUM-005, REQ-SW-004 | simulation | 100% of the 64 golden pilot_layer_i8 vectors pass bit-exact | S7 |
| VP-003 | Pilot silicon runs WL-12 bit-exact | BLK-cnn-array | REQ-NUM-005, REQ-SW-004 | silicon | 100% of output words equal the golden model on every pilot vector | S14 |
| VP-004 | Pooling, residual add, concatenation, nearest upsampling, arg-max and table activations on the vector DSP against the golden model | BLK-cnn-vector | REQ-NUM-002, REQ-NUM-003, REQ-NUM-004 | simulation | 100% of the golden maxpool2d_i8, avgpool2d_i8, add_i8, concat_i8, resize_nearest_i8, argmax_i8, silu_i8 and sigmoid_u8 vectors pass bit-exact | S7 |
| VP-005 | Quantised networks within 1% of FP32 on WL-02, WL-05, WL-07, WL-08 and WL-11 | BLK-cnn-vector | REQ-NUM-002, REQ-NUM-003, REQ-NUM-004, REQ-SW-002 | analysis | score >= 0.99 x FP32 on every listed workload | S7 |
| VP-006 | Descriptor ring, format-2 version check, SYNC ordering, weight streaming, vector-DSP program load and completion interrupts | BLK-cnn-dma | REQ-SW-001, REQ-PERF-004 | simulation | 100% functional coverage of every opcode of ADASVISIONSOC-AP-ISA, of ring wrap, of both weight-cache halves and of the program load with a good and a bad CRC | S7 |
| VP-007 | ONNX exports of WL-01, WL-04 and WL-06 compile and run on the FPGA prototype | BLK-cnn-dma | REQ-SW-001, REQ-PERF-001, REQ-PERF-002, REQ-PERF-003 | fpga | pass: all three networks run with outputs equal to the golden model | S13 |
| VP-008 | Lockstep comparators flag every injected datapath fault | BLK-cnn-safety | REQ-SAF-010, REQ-SAF-007, REQ-SAF-001, REQ-SAF-002 | simulation | >= 99% of injected single-point faults in the array, accumulator adders, write-back and vector DSP detected | S7 |
| VP-009 | Pilot lockstep and ECC fault-injection campaign WL-13 | BLK-cnn-safety | REQ-SAF-017, REQ-SAF-018 | silicon | 100% of injected faults flagged within 2 cycles; 100% of single-bit buffer faults corrected | S14 |
| VP-010 | Start-up self-test with injected stuck-at faults | BLK-cnn-safety | REQ-SAF-012 | simulation | self-test <= 50 ms and 100% of injected stuck-at faults in the tested blocks flagged | S7 |
| VP-011 | SECDED encode and correct against `npu_golden.secded`, address in the code, scrubbing | BLK-sram | REQ-SAF-011, REQ-SAF-018 | simulation | 100% of the 64 golden secded_decode vectors and all 72 single-bit flips corrected; 100% of injected wrong-address reads flagged | S7 |
| VP-012 | Crossbar QoS keeps the image pipeline real-time under full CNN load | BLK-noc | REQ-PERF-004 | simulation | no line-buffer overflow over 1000 simulated frames | S7 |
| VP-013 | AXI to SRAM, APB bridges and every crossing of the CDC table | BLK-noc | REQ-PERF-004 | formal | 100% of FIFO ordering, handshake stability and Gray-code properties proven on the 56 crossings of ADASVISIONSOC-AP-CLOCK-RESET | S7 |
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
| VP-031 | Register access policies and reset values of every block | BLK-cnn-dma | REQ-SW-001 | formal | 100% of register properties of the 90 registers of ADASVISIONSOC-AP-REGISTER-MAP proven | S6 |
| VP-032 | Power-state transitions, isolation and the D-Standby clock switch | BLK-sys-ctrl | REQ-PWR-001, REQ-PWR-004, REQ-PWR-007, REQ-SAF-008 | simulation | 100% of transitions of ADASVISIONSOC-AP-POWER-INTENT within their entry and exit budgets, every isolation clamp checked, glitch-free switching of clk_safe and clk_per proven | S7 |
| VP-033 | FMEDA of the ASIL B path with the S7 fault-injection coverage | BLK-safety-island | REQ-SAF-001, REQ-SAF-002, REQ-SAF-004, REQ-SAF-005, REQ-SAF-006 | analysis | SPFM >= 90%, LFM >= 60% and PMHF contribution <= 10 FIT for SG-01 and SG-02 | S11 |
| VP-034 | Safety concept, ASIL allocation, dependent-failure analysis, safety manual and safety software | BLK-safety-island | REQ-SAF-003, REQ-SAF-016, REQ-SW-003 | inspection | pass: every work product reviewed by the external assessor | S11 |
| VP-035 | Threat analysis and risk assessment and the cybersecurity case | BLK-security | REQ-SEC-005 | inspection | pass: TARA and cybersecurity case reviewed | S11 |
| VP-036 | Mission-profile reliability analysis (electromigration, ageing) | BLK-sys-ctrl | REQ-REL-003 | analysis | lifetime >= 10000 operating hours at the Grade 2 mission profile | S11 |
| VP-037 | Pilot process, precheck and devkit carrier | BLK-pilot-io | REQ-PROC-003, REQ-PKG-002 | inspection | pass: TTGF27a or TTGF27b precheck accepted and the devkit received | S13 |
| VP-038 | Production node and unit-cost model | BLK-io-ring | REQ-PROC-001, REQ-PROC-002 | analysis | pass: node of ADR-0002; die, package, test and royalty <= USD 8 at 400000 units a year | S11 |
| VP-039 | Application CPU cores and their clock at the worst-case corner | BLK-cpu | REQ-PERF-010 | inspection | pass: two Cortex-A55-class cores in the RTL configuration at >= 1.2 GHz at the worst-case corner of the sign-off timing report [S2] | S11 |
| VP-040 | CNN datapath and accumulator widths against the golden model | BLK-cnn-array | REQ-NUM-001 | inspection | pass: datapath widths 8 x 8 bits in and 32 bits accumulated, checked against the golden model [S2] | S6 |
| VP-041 | On-chip SRAM capacity with SECDED ECC | BLK-sram | REQ-MEM-002 | inspection | pass: >= 2 MB usable SRAM in the memory map with SECDED on every bank (1952 KiB shared plus the safety island's 96 KiB TCM); single-bit errors corrected, double-bit errors flagged (VP-011) [S2] [S3] | S6 |
| VP-042 | Pilot SECDED flip-flop buffers | BLK-sram | REQ-MEM-005 | inspection | pass: 96 bytes as 12 (72,64) codewords in the netlist [S2] | S9 |
| VP-043 | Pilot hardened-macro footprint | BLK-pilot-io | REQ-AREA-002 | inspection | pass: hardened macro <= 1020 x 320 µm, 6 tiles, one slot [S2] | S11 |
| VP-044 | Dual-core lockstep safety island of Cortex-R52 class | BLK-safety-island | REQ-SAF-009 | inspection | pass: lockstep comparator in the RTL and the ASIL D certificate of the core IP in the safety manual [S2] | S11 |
| VP-045 | Frame rate, lane latency, sign rate and perception latency of WL-03 before silicon: cycle-level simulation of the three networks on the 64 x 64 array with SRAM-bank, DMA, weight-streaming and LPDDR4X timing, calibrated against the engine RTL's cycle counts | BLK-cnn-array | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-PERF-004, REQ-PERF-006, REQ-PERF-008 | simulation | >= 30 frames/s on WL-01 and WL-04 with >= 300 crops/s on WL-06 concurrently; WL-04 lane latency <= 11 ms; 99.9th-percentile latency <= 50 ms over 10,000 simulated frames with DRAM contention; >= 60 frames/s on WL-10; >= 40% utilisation on WL-01; model cycle counts within 5% of the RTL on 20 layers [S2] [S3] | S7 |
| VP-046 | CSI-2 input safety: CRC and header-ECC errors, dropped and repeated lines and frames, frozen embedded frame counter | BLK-csi2 | REQ-SAF-003, REQ-SAF-001, REQ-SAF-002 | simulation | 100% of injected CRC, header-ECC, line-count and frame-counter faults flagged to the safety island within one frame; >= 99% of the receiver's fault list detected [S3] | S7 |
| VP-047 | Image-pipeline safety: known-pattern signature, statistics bounds and line-memory ECC | BLK-isp | REQ-SAF-003, REQ-SAF-001, REQ-SAF-002 | simulation | >= 90% of injected permanent datapath faults detected within one frame by the signature; 100% of injected single-bit line-memory faults corrected and double-bit faults flagged [S3] | S7 |
| VP-048 | Crossbar safety: end-to-end ECC, parity, timeouts, duplicated arbitration and firewalls | BLK-noc | REQ-SAF-003, REQ-SAF-001, REQ-SAF-002 | simulation | >= 90% of injected data, address, control and arbitration faults detected; 100% of QM-manager accesses to ASIL B regions blocked and flagged; 100% of hung transactions flagged within the timeout [S3] | S7 |
| VP-049 | CPU post-processing safety: cache ECC and parity, dual-core result hashes compared by the island, software test library | BLK-cpu | REQ-SAF-003, REQ-SAF-001, REQ-SAF-002, REQ-SW-003 | simulation | >= 90% of injected faults in box decoding, non-maximum suppression, lane fitting and list formatting detected before the list is published; the test library completes within its 100 ms period [S3] | S7 |
| VP-050 | Always-on bus safety and the D-Standby path: parity, response timeout, PMIC watchdog service, CAN and power requests with the main and CNN domains off | BLK-aon-bus | REQ-SAF-008, REQ-PWR-004, REQ-IF-006 | simulation | 100% of injected parity and timeout faults flagged; the island services the PMIC watchdog and reaches the CAN controllers and the power controller in D-Standby in 100% of runs | S7 |
| VP-051 | Worst-case SoC power on WL-03 from gate-level power analysis of the netlist with the S7 activity of the three networks at the 125 °C fast-leakage corner | BLK-cnn-array | REQ-PWR-001, REQ-PWR-002 | analysis | average SoC power <= 2500 mW on WL-03 at 30 frames/s and 125 °C; engine energy per useful operation within 10% of the model's 0.4675 pJ [S2] | S9 |
| VP-052 | Cycle counts of the concurrent networks on the FPGA prototype with LPDDR4X bandwidth throttled to the production bytes per engine cycle | BLK-cnn-dma | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-PERF-004 | fpga | <= 33.3 million engine cycles per WL-03 frame (30 frames/s at 1.0 GHz) and <= 11 million for the lane network; within 10% of VP-045 [S2] | S13 |
| VP-053 | Accumulator-buffer and vector-memory SECDED with the address in the code | BLK-cnn-array | REQ-SAF-011, REQ-SAF-010, REQ-NUM-001 | simulation | 100% of injected single-bit faults corrected and 100% of double-bit and wrong-address faults reported to the safety monitor; `folded_dot_i8` reductions of 4608 terms bit-exact through the buffer [S1] | S7 |
| VP-054 | Peak INT8 compute from the netlist configuration and the signed-off engine clock | BLK-cnn-array | REQ-PERF-005 | analysis | 4096 useful MACs x 2 operations x the worst-corner engine clock of the S9 timing report >= 4.0 TOPS, which needs >= 489 MHz; 8.192 TOPS at the planned 1.0 GHz [S2] | S9 |
| VP-055 | Production die area from the floorplan against the die-area limit | BLK-io-ring | REQ-AREA-001 | analysis | floorplanned die <= 25 mm² with every Area (production) leaf of ADASVISIONSOC-AP-BLOCK-BUDGET placed; synthesised array cell area within 568 µm² per MAC [S2] | S9 |

## 3. Coverage and sign-off

- Every block has at least one row and every testable `Must` requirement (53 of them, verified by test, simulation, demonstration or inspection) at least one; every `Must` requirement verified by analysis (7 of them) has an analysis row: VP-033 (REQ-SAF-004 to REQ-SAF-006), VP-036 (REQ-REL-003), VP-038 (REQ-PROC-002), VP-054 (REQ-PERF-005) and VP-055 (REQ-AREA-001); VP-034, VP-035, VP-037 and VP-039 to VP-044 inspect the Inspection requirements; `npu-trace allocation` reports none uncovered [S2].
- Frame rate, latency and power have pre-silicon rows (VP-045 and VP-052 for REQ-PERF-001 to REQ-PERF-004, VP-051 for REQ-PWR-001) before the silicon rows VP-017, VP-018 and VP-026 close them.
- A row closes when its coverage goal is met in its stage; S7 closes the simulation and formal rows, S9 repeats VP-001, VP-002, VP-004 and VP-011 on the netlist and closes VP-051, VP-054 and VP-055, S13 closes VP-007 and VP-052, and S14 the silicon rows.
- The golden vectors are the reference for every datapath row; a change to the golden model after G3 needs an ECO and reruns every row that uses it.

## Sources

- [S1] Project files `model/vectors/manifest.toml` (64 vectors per function, 14 functions) and `docs/architecture-and-plan/architecture/golden-model.md` (ADASVISIONSOC-AP-GOLDEN-MODEL), golden run RUN-48f4732fb8: convolution reductions up to 4608 and GEMM K up to 2048, the production sizes of `perf/model.toml`.
- [S2] Project files `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS) and `ppa-budget.md`, and the design point DP-06 of ADASVISIONSOC-AP-DESIGN-SPACE (4096 useful MACs per copy at 1.0 GHz, 8.192 TOPS, 0.4675 pJ per useful operation, 568 µm² per MAC, RUN-41d1f7d2ba): acceptance criteria of the requirements in the plan (30 frames/s, 300 crops/s, 50 ms over 100,000 frames, 80 MPixel/s, 2500 mW at 125 °C, 10 ms safe state, 50 ms self-test, 2000 V HBM, 500 V and 750 V CDM, 1 hour of CSI-2 frames; SPFM 90%, LFM 60%, 10 FIT; 10,000 operating hours; USD 8 at 400,000 units; two cores at 1.2 GHz; 8 x 8 bits in and 32 bits accumulated; 2 MB of SECDED SRAM; 96 bytes as 12 (72,64) codewords; 1020 x 320 µm and 6 tiles; ASIL D; 4 TOPS; 25 mm²; 60 frames/s on WL-10; 40% utilisation; the 11 ms lane leaf).
- [S3] Project file `docs/architecture-and-plan/architecture/architecture-spec.md` (ADASVISIONSOC-AP-ARCHITECTURE-SPEC): safety mechanisms and diagnostic-coverage targets (99% for the camera input and the engine, 90% for the image pipeline, crossbar, CPUs and the always-on path); the software test library every 100 ms; 1952 KiB of shared SRAM and the island's 96 KiB TCM.

## Assumptions

- [A1] cocotb, Verilator and SymbiYosys are the open verification tools of the project's toolchain; the CAD engineer pins them in `config/toolchain.lock` before S6 [S2].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dv-engineer | First plan: 32 items over the 20 blocks and the 37 testable Must requirements |
| 0.2 | 2026-12-16 | dv-engineer | Added VP-033 to VP-038 for the Must requirements verified by analysis or inspection (safety metrics and work products, TARA, reliability, pilot process, node and cost) |
| 0.3 | 2026-12-16 | dv-engineer | VP rows for Inspection-verified Must requirements |
| 0.4 | 2026-12-17 | dv-engineer | Rework for DP-06 and the G4 pre-review: golden run RUN-097d778c28 with production sizes; VP-001 and VP-004 name only kernels that have golden vectors; pre-silicon performance (VP-045 simulation, VP-052 FPGA cycles) and power (VP-051) rows; safety-mechanism rows for CSI-2, image pipeline, crossbar, CPUs and the always-on bus (VP-046 to VP-050) and the engine memories (VP-053); analysis rows for REQ-PERF-005 (VP-054) and REQ-AREA-001 (VP-055) |
| 0.5 | 2026-12-17 | dv-engineer | Re-recorded RUN-097d778c28 as RUN-48f4732fb8 after formatting the golden model; results unchanged |
