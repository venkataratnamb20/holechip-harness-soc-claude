# Verification plan: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-VERIFICATION-PLAN | 0.3 | Draft | 2026-12-17 | dv-engineer |

**Product:** edge-llm-m2 NPU, production die (DP-02) and Sky130 pilot tile
**Inputs:** `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS), `docs/architecture-and-plan/micro-architecture/microarch-spec.md`, `clock-reset.md`, `power-intent.md`, `register-map.md`, the golden model (`EDGELLMM2-AP-GOLDEN`, golden run RUN-6803e23f42)

## 1. Strategy

- **Reference.** The golden model `model/npu_golden` is the reference for every datapath operation: block benches in cocotb on Verilator or Icarus replay `model/vectors/*.jsonl` and compare bit for bit [S1] [S2]. Expected values are never hand-written.
- **Formal.** SymbiYosys properties cover the descriptor queues, the register access policies and every clock crossing of `EDGELLMM2-AP-CLOCK-RESET` (FIFO ordering, gray-pointer stability, handshake data stability) [S3].
- **Power-aware simulation.** The power-state transitions run with the UPF draft (`constraints/upf/top.upf`) so isolation and reset ordering are checked.
- **Gate level and pilot.** At S9 the pilot netlist reruns the WL-18 vectors; the TTSKY27a precheck covers the pin map and the tile fit at S11; pilot silicon reruns them at S14.
- **Analysis.** Requirements the SRS verifies by analysis get an `analysis` row: static timing for the 1.0 GHz clock (REQ-CLK-001), the peak-compute arithmetic on the synthesised netlist, the DRAM peak from the PHY configuration.
- **Pre-silicon throughput.** The PRD's release criteria need throughput shown before silicon: the RTL of the whole NPU runs WL-01, WL-02 and WL-11 on an emulator at S7, with the LPDDR4X controller and its DRAM model, and the measured cycles are scaled to 1.0 GHz.
- **System.** The production-path features (PCIe, LPDDR4X, model throughput, power) are proven on the FPGA prototype at S13 and on production silicon at S14.

## 2. Plan

| ID | Feature | Block | Req | Method | Coverage goal | Stage |
| --- | --- | --- | --- | --- | --- | --- |
| VP-001 | INT8 GEMM matches `gemm_i8` | BLK-mac-array | REQ-NUM-001 | simulation | 100% of golden vectors bit-exact and 10^6 random vectors bit-exact | S7 |
| VP-002 | Group-scaled W4A8 GEMM and GEMV match `gemm_w4a8_grouped`, including the K = 8,192 worst case at the INT32 edge | BLK-mac-array | REQ-NUM-002 | simulation | 100% of golden vectors and of the Llama 3.2 3B layer traces bit-exact | S7 |
| VP-003 | Pilot W4A8 MAC with 24-bit accumulators matches `gemm_w4a8_pilot` | BLK-mac-array | REQ-NUM-008, REQ-PERF-014 | simulation | 100% of golden vectors bit-exact at RTL | S7 |
| VP-004 | Requantiser and saturation counter | BLK-mac-array | REQ-NUM-001 | simulation | 100% of `requantize` vectors bit-exact; error <= 0.51 LSB | S7 |
| VP-005 | Softmax engine matches `softmax_i8_u16_cum` and `softmax_causal_u16` on rows of up to 4,096 keys | BLK-nonlinear | REQ-NUM-004 | simulation | 100% of golden vectors bit-exact, including the flat and random rows of 4,096, 4,034, 3,072, 2,048 and 1,152 keys; error <= 2.0e-5; every row sum within 0.000992 of one; every masked key exactly 0 | S7 |
| VP-006 | RMSNorm and LayerNorm modes match `rmsnorm_i8` and `layernorm_i8` | BLK-nonlinear | REQ-NUM-004 | simulation | 100% of golden vectors bit-exact; error <= 0.51 LSB | S7 |
| VP-007 | SiLU and GELU tables and the SwiGLU gate match `silu_i8`, `gelu_i8` and `swiglu_i8` | BLK-nonlinear | REQ-NUM-004 | simulation | 100% of golden vectors bit-exact, the 8,192-wide gate included; all 256 inputs of each table | S7 |
| VP-008 | RoPE engine matches `rope_i8` at head 128 and 4096 positions | BLK-nonlinear | REQ-NUM-004 | simulation | 100% of golden vectors bit-exact; error <= 0.52 LSB | S7 |
| VP-009 | No host fallback in the WL-01 and WL-18 operator traces | BLK-nonlinear | REQ-NUM-004 | inspection | 0 operators of either trace on the host | S13 |
| VP-010 | Shared SRAM banks, arbitration and back-to-back access | BLK-sram | REQ-MEM-004 | simulation | 100% of the bank-conflict and back-to-back coverage bins hit | S7 |
| VP-011 | Pilot latch and flip-flop storage march test | BLK-sram | REQ-MEM-006 | simulation | March C- passes on 100% of 3,072 latch bits and 256 flip-flops | S7 |
| VP-012 | Pilot weight stream at one word per clock | BLK-dma | REQ-IF-006 | simulation | WL-18 weights load at 1 word per cycle with 0 stall cycles | S7 |
| VP-013 | Descriptor queues and SYNC tags keep order | BLK-dma | REQ-PERF-003 | formal | 100% of queue-ordering and tag properties proven | S7 |
| VP-014 | Weight-stream bandwidth on WL-01 decode | BLK-dma | REQ-MEM-003, REQ-PERF-003 | fpga | sustained DRAM read >= 20 GB/s and >= 64% of the 34.1 GB/s peak | S13 |
| VP-015 | 4096-token KV cache on WL-08 | BLK-dma | REQ-MEM-005 | fpga | pass: WL-08 runs with a 4096-token context, 3 of 3 runs | S13 |
| VP-016 | Pilot read-back of every word | BLK-ctrl | REQ-DBG-002 | simulation | 100% of accumulator and buffer words read back | S7 |
| VP-017 | Pilot WL-18 end to end at gate level | BLK-ctrl | REQ-PERF-014, REQ-NUM-008 | simulation | 100% of WL-18 output words equal the golden model | S9 |
| VP-018 | Pilot WL-18 on silicon | BLK-ctrl | REQ-PERF-014 | silicon | 100% of WL-18 output words equal on every tested die | S14 |
| VP-019 | Power-state transitions with isolation, IO retention and context save | BLK-ctrl | REQ-PWR-003, REQ-PWR-004 | simulation | 6 of 6 transitions of the power-state table pass in power-aware simulation with `top.upf`, both switchable domains included | S7 |
| VP-020 | Register access policies and reset values, all blocks | BLK-ctrl | REQ-DBG-001 | formal | 100% of the 60 registers' access and reset properties proven | S6 |
| VP-021 | Clock crossings of BLK-ctrl (power manager, temperature, JTAG) | BLK-ctrl | REQ-REL-002, REQ-IF-004 | formal | 100% of handshake and synchronizer properties proven; 0 unwaived CDC violations | S7 |
| VP-022 | Thermal throttling keeps the junction at or below 105 °C | BLK-ctrl | REQ-REL-002 | silicon | Tj <= 105 °C in a 70 °C chamber on WL-01 and WL-11 | S14 |
| VP-023 | Model coverage: Llama 3.2 1B and 3B, Qwen3-1.7B, Phi-4-mini, YOLO11, ResNet50 | BLK-ctrl | REQ-SW-004 | fpga | 6 of 6 model families run their WL rows | S13 |
| VP-024 | Decode throughput, Llama 3.2 3B | BLK-mac-array | REQ-PERF-003 | silicon | >= 8 tokens/s over 256 output tokens on WL-01 | S14 |
| VP-025 | Time to first token, Llama 3.2 3B and 1B | BLK-mac-array | REQ-PERF-004, REQ-PERF-006 | silicon | TTFT <= 1.5 s on WL-02 and <= 0.6 s on WL-05 | S14 |
| VP-026 | Detection throughput, YOLO11m and four YOLO11s streams | BLK-mac-array | REQ-PERF-010, REQ-PERF-011 | silicon | >= 50 frames/s on WL-11 and >= 30 frames/s per stream on WL-13 | S14 |
| VP-027 | Module power, worst case and typical | BLK-ctrl | REQ-PWR-001, REQ-PWR-002, REQ-PWR-007 | silicon | 1 s average <= 5.0 W and <= 1.6 A at 3.3 V; WL-01 average <= 3.0 W | S14 |
| VP-028 | Quantised accuracy, Llama 3.2 3B and 1B, through the golden model | BLK-mac-array | REQ-NUM-005, REQ-NUM-006 | simulation | MMLU >= 61.5 (3B) and >= 46.8 (1B) | S7 |
| VP-029 | Quantised accuracy, YOLO11m and ResNet50 | BLK-mac-array | REQ-NUM-007 | simulation | mAP 50-95 >= 51.0 and top-1 >= 75.69% | S7 |
| VP-030 | PCIe endpoint enumeration, DMA and MSI against a bus-functional model | BLK-host-if | REQ-IF-001 | simulation | 100% of enumeration, DMA and MSI sequences pass | S7 |
| VP-031 | PCIe link trains at Gen3 x4, x2 and x1 | BLK-host-if | REQ-IF-001 | silicon | 3 of 3 widths train in the reference host | S14 |
| VP-032 | Clock crossings of BLK-host-if | BLK-host-if | REQ-IF-001 | formal | 100% of FIFO ordering and gray-pointer properties proven; 0 unwaived CDC violations | S7 |
| VP-033 | Linux driver and runtime on x86-64 and Arm64 hosts | BLK-host-if | REQ-SW-001 | fpga | WL-01 and WL-11 run on 2 of 2 reference hosts | S13 |
| VP-034 | Pilot pin map | BLK-host-if | REQ-IF-005 | inspection | pass: TTSKY27a precheck accepts the pin map | S11 |
| VP-035 | LPDDR4X controller, refresh and self-refresh with a DRAM model | BLK-ddr-ctrl | REQ-IF-003, REQ-PWR-004 | simulation | 100% of initialisation, refresh and self-refresh sequences pass | S7 |
| VP-036 | Clock crossings of BLK-ddr-ctrl | BLK-ddr-ctrl | REQ-IF-003 | formal | 100% of FIFO and synchronizer properties proven; 0 unwaived CDC violations | S7 |
| VP-037 | LPDDR4X memory test at 4266 MT/s on both channel pairs | BLK-ddr-ctrl | REQ-IF-003 | silicon | memory test passes on 2 of 2 channel pairs at 4266 MT/s | S14 |
| VP-038 | Pilot tile fit | BLK-ctrl | REQ-AREA-002 | inspection | pass: TTSKY27a precheck at 8x2 | S11 |
| VP-039 | On-module LPDDR4X capacity | BLK-ddr-ctrl | REQ-MEM-001 | inspection | capacity = 4 GB of LPDDR4X on the module [S4] | S13 |
| VP-040 | M.2 2280 Key M edge connector and module outline | BLK-host-if | REQ-IF-002, REQ-PKG-001 | inspection | pass: edge connector matches the M.2 2280 Key M outline; module outline 22 mm x 80 mm [S4] | S13 |
| VP-041 | Pilot built in Sky130 with sky130_fd_sc_hd cells and the open flow | BLK-ctrl | REQ-PROC-001 | inspection | pass: the TTSKY27a precheck accepts the GDS [S4] | S11 |
| VP-042 | Production node decision | BLK-ctrl | REQ-PROC-002 | inspection | pass: the node ADR (ADR-0006, a 16nm or 12nm FinFET node) accepted at G3 [S4] | S6 |
| VP-043 | Residual add matches `ewadd_i8` | BLK-nonlinear | REQ-NUM-004 | simulation | 100% of golden vectors bit-exact, the 3,072-wide row included; error <= 0.51 LSB | S7 |
| VP-044 | Max and average pooling match `maxpool2d_i8` and `avgpool2d_i8` | BLK-nonlinear | REQ-NUM-007, REQ-PERF-010 | simulation | 100% of golden vectors bit-exact on the global 7 x 7, SPPF 5 x 5 and stem 3 x 3 windows and random ones; error <= 0.51 LSB | S7 |
| VP-045 | CONV with padding, stride and groups matches `conv2d_i8` | BLK-mac-array | REQ-NUM-001, REQ-PERF-010 | simulation | 100% of golden vectors bit-exact, the 3 x 3 x 512 reduction of 4,608 terms and a depthwise kernel included | S7 |
| VP-046 | Probability-value product in two byte passes matches `gemm_pv_u16` | BLK-mac-array | REQ-NUM-004, REQ-NUM-003 | simulation | 100% of golden vectors bit-exact over 4,096 and 4,034 keys | S7 |
| VP-047 | Static timing of the NPU clock | BLK-mac-array | REQ-CLK-001 | analysis | 0 setup and hold violations at 1.0 GHz in STA of the synthesised netlist at the typical corner and nominal voltage, every BLK-mac-array, BLK-nonlinear, BLK-sram and BLK-dma path included | S9 |
| VP-048 | Glitch-free DVFS switch and thermal throttle loop | BLK-ctrl | REQ-REL-002, REQ-PWR-002 | simulation | 0 clock pulses shorter than 1 ns over 1,000 random divider switches; throttle level rises by one per 1 ms sample above THERM_LIMIT and falls 3 °C below it, 100% of the loop's coverage bins hit | S7 |
| VP-049 | Peak INT8 compute by analysis: MACs x 2 x clock | BLK-mac-array | REQ-PERF-001 | analysis | pass: the synthesised netlist has 5,120 INT8 MACs per cycle and VP-047 closes 1.0 GHz, so 5,120 x 2 x 1.0 GHz = 10.24 TOPS | S9 |
| VP-050 | Peak W4A8 compute by analysis | BLK-mac-array | REQ-PERF-002 | analysis | pass: the netlist's 5,120 PEs each complete two 4 x 8 products per cycle in W4A8 mode (checked in VP-002) and VP-047 closes 1.0 GHz, so 20.48 TOPS | S9 |
| VP-051 | DRAM peak bandwidth by analysis | BLK-ddr-ctrl | REQ-MEM-002 | analysis | pass: the PHY datasheet and the controller configuration give 64 data bits at 4266 MT/s, 34.1 GB/s | S6 |
| VP-052 | Pre-silicon throughput of the whole NPU on an emulator | BLK-mac-array | REQ-PERF-003, REQ-PERF-004, REQ-PERF-010 | emulation | scaled to 1.0 GHz: WL-01 decode >= 8.8 tokens/s, WL-02 time to first token <= 1.36 s and WL-11 >= 55 frames/s (10 % above each target); within 15 % of the KPI run's values | S7 |
| VP-053 | DRAM contents survive D3hot-standby with PD_DDR gated | BLK-ddr-ctrl | REQ-PWR-004, REQ-MEM-001 | simulation | 100% of a 1 MiB pattern in the DRAM model intact after 10 standby cycles; RESET_n never low and CKE never high while PD_DDR is off; restart from saved training values without retraining | S7 |
| VP-054 | Pilot test-mode entry through P.MODE | BLK-host-if | REQ-IF-005, REQ-DBG-002 | simulation | test mode entered only after the key nibbles 0xA then 0x5; 0 entries over 10^6 random pin commands; a full scan shift through ui[1] and uo[0]; exit only by rst_n | S7 |
| VP-055 | Firmware load, signature check and OTP provisioning | BLK-ctrl | REQ-SEC-001, REQ-SEC-002 | simulation | 100% of altered or unsigned images rejected; after OTP_CTRL.LOCK 100% of programming attempts refused | S7 |

## 3. Notes

- Every block has rows; every `Must` requirement verified by test, simulation, demonstration or inspection has at least one row, and every `Must` requirement verified by analysis has an `analysis` row (VP-047, VP-049, VP-050, VP-051) (`npu-trace allocation`, `docs/architecture-and-plan/allocation.md`). The S4 KPI run RUN-f13de004ab is the model; the analysis rows close the requirements on the implementation.
- The bounds in VP-004 to VP-008 and VP-043 to VP-046 are the golden-function bounds of `EDGELLMM2-AP-NUMERICS` [S1]; every golden vector set starts at production size, so these rows exercise the long rows and reductions.
- VP-028 measures the risk RISK-019 (group-scale encoding); VP-014 measures RISK-016 and RISK-018 (DRAM efficiency and the GEMV stream).

## Sources

- [S1] Project files `docs/architecture-and-plan/architecture/numerics.md` (EDGELLMM2-AP-NUMERICS) and `golden-model.md` (EDGELLMM2-AP-GOLDEN): bounds 0.51 LSB, 2.0e-5 with a row-sum tolerance of 0.000992, and 0.52 LSB; golden run RUN-6803e23f42.
- [S2] cocotb documentation, https://docs.cocotb.org/en/stable/.
- [S3] SymbiYosys documentation, https://symbiyosys.readthedocs.io/en/latest/.
- [S4] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS): acceptance criteria of REQ-MEM-001 (4 GB), REQ-IF-002 (M.2 2280 Key M), REQ-PKG-001 (22 mm x 80 mm), REQ-PROC-001 (TTSKY27a precheck) and REQ-PROC-002 (node ADR accepted at G3).

## Assumptions

- [A1] The FPGA prototype of S13 carries the production NPU at reduced clock with a PCIe Gen3 x4 hard block and LPDDR4X; throughput rows on it are scaled to 1000 MHz, and the production silicon rows of S14 confirm them.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dv-engineer | First verification plan: 38 items over seven blocks, every testable Must requirement covered |
| 0.2 | 2026-12-16 | dv-engineer | VP rows for Inspection-verified Must requirements |
| 0.3 | 2026-12-17 | dv-engineer | Analysis rows for REQ-PERF-001, REQ-PERF-002, REQ-MEM-002 and REQ-CLK-001 (STA); rows for the residual add, pooling, convolution and probability-value product; long-row and row-sum goals for the softmax; PD_DDR retention, DVFS switch, pilot test-mode entry and firmware rows; pre-silicon throughput on an emulator (VP-043 to VP-055) |
