# CN-4K design-space exploration

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-DESIGN-SPACE | 0.4 | Draft | 2026-12-17 | performance-modeler |

**Inputs:** `perf/model.toml`, `perf/arch.toml`, `perf/peak/arch.toml`, `perf/pilot/arch.toml`, `perf/sensitivity/*.toml`, `perf/mapping/ws_map.py`, CLIENTNPUIP-AP-ARCHITECTURE-SELECTION (candidates CAND-01 to CAND-04), ADR-0006, ADR-0007, CLIENTNPUIP-PR-PPA-BUDGET, CLIENTNPUIP-PR-SRS and CLIENTNPUIP-PR-TARGET-SPEC-SHEET (frozen at G2).

## 1. Objective, constraints and technology

- Objective: maximise `decode_tokens_per_s` on WL-01, the first `Must` performance requirement on a workload (REQ-PERF-003) [S3].
- Constraints: core die area at most 1.5 mm² (REQ-AREA-001, the PPA budget's Area (production) root) and power at most 1.5 W on WL-11 (REQ-PWR-001, the Power (production) root) [S1][S3]. Every single-core point below is feasible (RUN-08a454b4ed); the four-core configuration DP-07 is not, by design.
- **Specified operating point.** The production points run at the 1.25 GHz of SPEC-070 (REQ-CLK-001) with the 4096 MACs of SPEC-004 [S14]; the previous 1.4 GHz design clock, which bought the old KPI-01 margin, is now DP-02, kept only to price the over-clock (section 3). Peak at DP-01 is exactly 4096 × 2 × 1.25 GHz = 10.24 TOPS (RUN-08a454b4ed).
- **Area is die area, from sourced densities, not from the budget's leaves.** The constants of `perf/arch.toml` come from a gate-level breakdown (section 1.1) and the published N5 densities [S1]; the PPA budget's leaves are no longer an input, so the area KPI can fail (KPI-11). Logic is placed at 70% density with 10% for scan and clock tree, SRAM macros keep a 10% halo [A2][A3].
- **Energy:** 0.11 pJ per operation [A5], 2 pJ per external byte [A6], 50 mW static [A7]; power is at the NPU (core) rail, the plane REQ-PWR-001 and REQ-PWR-002 name, so no regulator efficiency applies.
- **Utilisation comes from a mapping, not a placeholder.** `perf/mapping/ws_map.py` maps ResNet-50 v1.5, the Phi-4-mini prefill and decode GEMMs and the 16-bit attention onto the 64x64 weight-stationary array and counts array cycles (RUN-b3fbeb82e3, an `import` run) [S9]; each engine's utilisation is that mapping times a system factor of 0.8 for losses outside the array [A8].

### 1.1 Die-area breakdown of DP-01

| Item | NAND2-eq or KiB | Cell or macro area (mm2) | Basis |
| --- | --- | --- | --- |
| Processing element, INT modes | 1173.3 per PE | — | [A1] |
| FP16 share per PE (one binary32 adder per PE pair) | 1015.3 per PE | — | [A1] |
| 4096 PEs (2188.6 NAND2-eq each, +10% scan and clock tree) | 8.96 M | 0.2854 | [A1][A2] |
| Read-out stage, 64 lanes (48-bit accumulate, group scale, requantise) | 0.704 M | 0.0224 | [A4] |
| Accumulator SRAM, 64 KiB dual-port | 64 | 0.0407 | [A3][A4] |
| Local SRAM, 2048 KiB in 16 banks (1984 KiB switched, 64 KiB retained) | 2048 | 0.6511 | [A3] |
| Non-GEMM unit | 2.0 M | 0.0637 | [A4] |
| DMA, control processor, PMU and debug | 0.365 M | 0.0116 | [A4][S8] |
| Die: macros with halo + logic ÷ 70% placement | — | 1.239 | RUN-08a454b4ed |

Without the FP16 mode a PE is 1173.3 NAND2-eq and the die about 1.05 mm² [A1]: FP16 at half rate (REQ-NUM-004, Should) costs about 0.19 mm², and it fits.

## 2. Design-point table

Production points (5 nm-class, RUN-08a454b4ed) and the pilot slice (Sky130, RUN-1f1006e717). The chief architect's selection is the single `Yes` row (ADR-0005, ADR-0006); the sweep's own objective best is DP-05 (section 3). DP-51, the slice the shuttle tile builds, is the `Pilot` row (section 5).

| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | weight-stationary | 4096 | 1250 | 2048 | 64 | INT8 | 10.24 | 1.239 | 0.9544 | Yes | RUN-08a454b4ed |
| DP-02 | weight-stationary | 4096 | 1400 | 2048 | 64 | INT8 | 11.47 | 1.239 | 1.063 | No | RUN-08a454b4ed |
| DP-03 | vector | 4096 | 1250 | 2048 | 64 | INT8 | 10.24 | 1.316 | 0.9248 | No | RUN-08a454b4ed |
| DP-04 | other | 4096 | 1250 | 2048 | 64 | INT8 | 10.24 | 1.285 | 0.9544 | No | RUN-08a454b4ed |
| DP-05 | weight-stationary | 4096 | 1250 | 2048 | 128 | INT8 | 10.24 | 1.239 | 0.9544 | No | RUN-08a454b4ed |
| DP-06 | weight-stationary | 4096 | 1250 | 2048 | 34 | INT8 | 10.24 | 1.239 | 0.9544 | No | RUN-08a454b4ed |
| DP-07 | weight-stationary | 16384 | 1250 | 8192 | 96 | INT8 | 40.96 | 4.957 | 3.668 | No | RUN-08a454b4ed |
| DP-51 | weight-stationary | 16 | 50 | 0 | 0.05 | INT8 | 0.0016 | 0.07438 | 0.006476 | Pilot | RUN-1f1006e717 |

Power is the highest average power over the modelled workload phases at the mapped utilisations; area is die area. DP-51 uses the Sky130 constants of `perf/pilot/arch.toml` [S5][S6][A15].

### 2.1 Engines

Engine version 3 times every operator on its own engine and adds the times (CLIENTNPUIP-AP-ROOFLINE). Every production point has the same five engines, sized to its array; their utilisations are the mapping's times the system factor [A8]:

| Engine | What it is | Rate | Utilisation (DP-01) | Runs |
| --- | --- | --- | --- | --- |
| main | the 64x64 array on prefill GEMMs | INT8 2, W4A8 4, W4A16 2, FP16 1 operations per MAC per cycle | 0.8 | everything not below |
| attn16 | the array on 16-bit attention operands in four byte passes | 0.5 (a quarter of INT8); 0.44 pJ per operation | 0.48 | attention |
| gemv | the array on batch-1 matrix-vector work, bound by the 1024-bit weight-load path | INT8 2, W4A16 4 | 0.025 | WL-01, the LM head of WL-02 and WL-03, WL-06 to WL-08 |
| conv | the array on convolutions lowered to GEMM | INT8 2 | 0.79 | WL-11 |
| nonlinear | BLK-nonlinear's 64 lanes | 2 per lane per cycle | 0.8 | softmax, norm, activation, RoPE |

The mode engines are the same hardware as the array or BLK-nonlinear, whose area is already counted: each carries a nominal 0.0001 µm² per lane because the engine format refuses an area of 0 [A8]. WL-06 to WL-08 run on the gemv engine as a lower bound [A9].

## 3. Comparison

- **DP-01 (CAND-01 at 1.25 GHz, selected):** 10.24 TOPS of peak, WL-01 decode 31.78 tokens/s, WL-02 and WL-03 first tokens in 111.8 and 799.7 ms, ResNet-50 at 988.9 inferences/s, 1.239 mm² of die (RUN-08a454b4ed).
- **DP-02 (the same array at the former 1.4 GHz):** 12% more peak (11.47 TOPS) and ResNet-50 throughput (1108 inferences/s), first tokens 10% faster, decode unchanged at 31.79 tokens/s (RUN-08a454b4ed). It exceeds SPEC-070, so it is not selectable without an ECO on the spec sheet [A18]; nothing the specification asks for needs it.
- **DP-03 (CAND-02, programmable RISC-V vector and matrix cores at the same 1.25 GHz):** the same peak, so it no longer loses on the clock; it loses on what instruction issue and register-file traffic cost [A10]: first tokens of 147.4 and 1065 ms, ResNet-50 at 738.6 inferences/s and 1.316 mm² (RUN-08a454b4ed). Decode is memory-bound, 31.77 tokens/s.
- **DP-04 (CAND-03, four 32x32 engines with a vector DSP each):** models like DP-01 on every workload, with 0.0455 mm² more area for the four DSPs, 1.285 mm² in all (RUN-08a454b4ed) [A11]; what it buys is programmability, scored in the selection.
- **DP-05 (CAND-04, four AXI managers, 128 GB/s):** doubles decode to 63.5 tokens/s (RUN-08a454b4ed) and is the objective's best, because the 1024-bit weight-load path keeps decode memory-bound (CLIENTNPUIP-AP-ROOFLINE). It needs four 256-bit managers where REQ-IF-001 fixes two [S3]; decode already passes with 164.9% margin at 64 GB/s (KPI-03).
- **DP-06 (DP-01 at 34 GB/s):** a licensee system that gives the NPU half of a 64-bit LPDDR5X still decodes WL-01 at 16.89 tokens/s, above 12 (RUN-08a454b4ed) [A12].
- **DP-07 (the four-core configuration of REQ-PERF-011):** four DP-01 cores, 40.96 TOPS of peak at the specified clock, the 40.96 TOPS REQ-PERF-011 asks for (RUN-08a454b4ed). On a 96 GB/s share of a Copilot+ SoC's memory [A13] it decodes WL-01 at 47.71 tokens/s and returns WL-02's first token in 30.01 ms; its 4.957 mm² and 3.668 W are four cores' worth, so it is infeasible against the one-core caps by construction. The cores synchronise through the cross-core event commands of CLIENTNPUIP-AP-ISA (ADR-0008).
- Prefill and the vision and benchmark loads are compute-bound and decode is memory-bound on every point (CLIENTNPUIP-AP-ROOFLINE): the array and its mapping set time to first token and WL-11; DRAM bandwidth sets decode.

## 4. Sensitivity

Each corner is a file under `perf/sensitivity/`, run with `--arch`:

| Corner | What changes | Result at DP-01 | Run |
| --- | --- | --- | --- |
| Pessimistic constants | system factor 0.5, 0.16 pJ per operation, 4 pJ per byte, 100 mW static, 60% placement, SRAM bank efficiency 0.75 [A16] | die 1.417 mm²; decode 31.76 tokens/s; first tokens 175.9 and 1277 ms; ResNet-50 613.4 inferences/s; WL-11 power 0.9208 W at its mapped utilisation | RUN-9a73fdb595 |
| Measured client-NPU utilisation | conv utilisation 0.24, every engine scaled by 0.24 ÷ 0.79 [A17] | ResNet-50 300.4 inferences/s (fails 600); decode 20.03 tokens/s; first tokens 359.6 and 2624 ms | RUN-7f9fd6d777 |
| Full activity at pessimistic energy | `perf/peak/arch.toml` with 0.16 pJ per operation, 4 pJ per byte, 100 mW static [A16] | WL-11 power 1.775 W at full activity (fails 1.5 W) | RUN-29f1215f32 |

- Every specification row except two holds in every corner; the area fit survives the pessimistic densities (1.417 mm², RUN-9a73fdb595).
- **REQ-PERF-009 (Should)** needs a sustained convolution utilisation of at least 0.479 at 1.25 GHz [A19]: the pessimistic system factor (0.49) passes by 2.2%, the 0.24 measured on shipping client NPUs in SingleStream fails (RUN-7f9fd6d777). RISK-017 tracks it until a cycle-level model replaces the system factor.
- **REQ-PWR-001 (Must)** holds at full activity up to about 0.14 pJ per operation [A20]; at 0.16 pJ it fails (RUN-29f1215f32). RISK-021 tracks the energy constant until a PE tile is synthesised and its switching power simulated in S6.
- Decode stays above 12 tokens/s down to about 18% of the mapped matrix-vector efficiency (the client-utilisation corner, at 30%, keeps 20.03 tokens/s, RUN-7f9fd6d777) [A21].
- The selection holds in every corner: the corners move every candidate the same way, and DP-01 stays the best feasible two-manager point.

## 5. Pilot point

- DP-51 is CAND-01's 4x4 slice on Sky130 (ADR-0001 option A): 16 MACs at 50 MHz, no SRAM, operands streamed over the 8-bit IO at 0.05 GB/s. Its modelled cell area is 0.07438 mm² and its power 0.006476 W (RUN-1f1006e717); it is the `Pilot` design point and feasible in its run, and its KPIs (RUN-694b72f96f) are rows of the KPI table of CLIENTNPUIP-AP-PERFORMANCE-MODEL, KPI-52 included.
- The area is 5,965.7 µm² below the ADR-0001 fit because the reduced non-GEMM unit now uses the requantisation unit's 16 x 16 multiplier instead of its own (ADR-0007) [A15]: the pilot's single operand stream never needs both at once. This lifts the pilot area margin from 7.2% to 14.09% (KPI-52).

## 6. Peak-activity point

`perf/peak/arch.toml` is DP-01 with every array engine at utilisation 1.0, the condition REQ-PWR-001 names ("at peak INT8 throughput on WL-11"); only KPI-09 is evaluated on it (RUN-ff56ea4679) [A14]. The mapped DP-01 would report WL-11 power at 0.79 of peak activity and understate the cap's condition.

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET), section 4 technology anchors: TSMC N5 logic density 138.2 MTr/mm² (WikiChip), N5 high-density SRAM about 31.8 Mib/mm² (Tom's Hardware), Sky130 NAND2 3.7536 µm² and flip-flop 20.0192 µm²; assumption A7: about 0.16 pJ per INT8 MAC in the array, SRAM access about a third of that; the 50 mW clock-tree and leakage leaf; the Area (production) root of 1.5 mm² and the Power (production) root of 1500 mW.
- [S2] Project file `docs/product-research/concept/workload-catalogue.md` (CLIENTNPUIP-PR-WORKLOAD-CATALOGUE): the NPU-rail energy metric.
- [S3] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-PERF-001 10.24 TOPS, REQ-PERF-003 12 tokens/s, REQ-PERF-009 600 inferences/s, REQ-PERF-011 40.96 TOPS in four cores, REQ-CLK-001 1.25 GHz, REQ-IF-001 two 256-bit AXI4 managers, REQ-MEM-003 64 GB/s, REQ-AREA-001 1.5 mm², REQ-PWR-001 1500 mW.
- [S4] Project file `docs/product-research/concept/tile-fit.toml` and ADR-0001 assumption A2: the pilot processing element (INT8 by INT8, INT4-weight mode, 24-bit accumulator, 40 flip-flops) is 2,750 µm² from a gate-level count with Sky130 cells.
- [S5] Project file `docs/product-research/requirements/ppa-budget.md`, pilot trees: processing elements 44,000 µm² for 16 MACs, skew registers 3,844, requantisation 7,000, non-GEMM 13,100, control and IO 12,400 µm²; MAC array 3.0 mW, other leaves 4.5 mW; root 144,288 µm² with 40% margin; the Tiny Tapeout template's 60% placement density.
- [S6] Project file `docs/decisions/ADR-0001-pilot-fit-plan-for-4x2-tiles.md`: option A, 4x4 array, 1.6 GOPS at 50 MHz.
- [S7] SkyWater `sky130_fd_sc_hd` liberty JSON at commit ac7fb61 (2020-11-10), https://github.com/google/skywater-pdk-libs-sky130_fd_sc_hd, source pack `sky130-hd-fa-1`, `sky130-hd-and2-1` and `sky130-hd-mux2-1` (tt_025C_1v80): full adder 20.0192 µm², AND2 6.256 µm², MUX2 11.2608 µm²; accessed 2026-12-17.
- [S8] lowRISC Ibex, `README.md` at commit c06c5bd (2026-10-26), https://github.com/lowRISC/ibex/blob/c06c5bde6c73315f37d5523c5a3827380d71a7bf/README.md, source pack `ibex-readme`: RV32IMC "small" configuration 26.60 kGE and "maxperf" 32.48 kGE with Yosys; accessed 2026-12-17.
- [S9] Project files `perf/mapping/ws_map.py` and `perf/mapping/ws-util.csv` (recorded as RUN-b3fbeb82e3): array-cycle utilisation of ResNet-50 v1.5 at batch 8 (0.9889) and batch 1 (0.9693), WL-02 and WL-03 prefill GEMMs (0.9998, 1.0), 16-bit attention at its byte-pass rate (0.6 for WL-02, 0.8742 for WL-03) and matrix-vector work (INT8 0.0312, W4A16 0.0624); ResNet-50 layer shapes from `torchvision-resnet` (CLIENTNPUIP-AP-WORKLOAD-ANALYSIS).
- [S10] Project file `docs/product-research/competition/benchmarks.md` (CLIENTNPUIP-PR-BENCHMARKS): ResNet-50 SingleStream on Snapdragon X Elite and X2 Elite at about 19% and 24% of peak (BM-05, BM-06).
- [S11] Project file `docs/product-research/competition/competitors.md` (CLIENTNPUIP-PR-COMPETITORS): Snapdragon X2 Elite shares a 128-bit LPDDR5X-9523 at 152 GB/s.
- [S12] CLIENTNPUIP-AP-SOTA-SURVEY: REF-samsung-5nm-npu (13.6 TOPS/W, feature-map-sparsity-aware, voltage not stated), REF-intel-npu4 and REF-qualcomm-hexagon.
- [S13] Project file `docs/decisions/ADR-0006-operating-point-and-numerics-after-review.md`: the 1024-bit weight-load path, the 48-bit read-out, group-scaled INT4 and 16-bit attention by byte passes.
- [S14] Project file `docs/product-research/requirements/target-spec-sheet.md` (CLIENTNPUIP-PR-TARGET-SPEC-SHEET): SPEC-004 4096 MACs per cycle, SPEC-070 1.25 GHz.

## Assumptions

- [A1] Processing element gate count: the pilot PE's 2,750 µm² is 732.6 NAND2-eq at 3.7536 µm² [S4][S1]. The production PE adds 8 accumulator bits (8 flip-flops at 5.333 NAND2-eq and 8 adder bits at 7, 98.7), the 16-bit activation path with signed and unsigned 9-bit multiplier inputs for W4A16 and the byte passes (8 flip-flops and 150 of logic, 192.7) and a shadow weight register (42.7), then 10% for retiming to 1.25 GHz (106.7): 1173.3. FP16 at half rate shares one binary32 adder (1,600), a significand-multiplier correction (200), exponent logic (60) and a 32-bit pipeline register (170.7) per PE pair, 1015.3 per PE: 2188.6 in all. Low confidence until a PE tile is synthesised in S6.
- [A2] One NAND2-eq on N5 is 4 transistors at 138.2 MTr/mm², 0.028944 µm² [S1]; scan and clock tree add 10% to logic; standard cells are placed at 70% (the Tiny Tapeout open flow uses 60% [S5]; the pessimistic corner uses 60% too). Per MAC: 2188.6 × 0.028944 × 1.10 ÷ 0.70 = 99.54 µm².
- [A3] SRAM: 31.8 Mib/mm² for N5 high-density macros [S1], so 1 KiB (0.0078125 Mib) takes 245.68 µm²; 16 banks of 1 Mib reach 85% of that efficiency (289.03 µm²) and keep a 10% halo, 317.93 µm² per KiB of die; the dual-port accumulator SRAM takes twice the single-port area.
- [A4] Fixed blocks in NAND2-eq: read-out 64 lanes × 11,000 (48-bit accumulator, 27 x 15 group-scale multiplier, 48 x 31 requantisation multiplier, rounding and clamp); non-GEMM 2.0 M (64 lanes of softmax, norm and element-wise datapath, 32 RoPE lanes, 16 activation lanes with 20.5 kbit of tables each); DMA 275,000 (two AXI managers, 6 KiB of buffers, address generators, window checks, CDC FIFOs); control 70,000 (an RV32IMC core of the "small" class, 26.6 kGE [S8], registers, queues, boot and authentication handshake); PMU and debug 10,000 each. 3.069 M × 0.028944 µm² × 1.10 ÷ 0.70 = 0.1396 mm², plus the accumulator SRAM 0.0407 mm²: 0.1803 mm² of fixed die.
- [A5] 0.11 pJ per operation: the PPA budget's 0.16 pJ per INT8 MAC in the array, 0.08 pJ per operation, plus SRAM access at about a third of it [S1], an estimate with Low confidence. No pinned source gives the energy of a dense INT8 MAC on a 5 nm-class node: REF-samsung-5nm-npu's 13.6 TOPS/W [S12] is sparsity-aware at an unstated voltage and cannot calibrate it. 16-bit attention products take four byte passes, 0.44 pJ per operation.
- [A6] 2 pJ per external byte covers the NPU-side AXI managers, DMA and on-chip transport only; DRAM device energy is excluded, as the catalogue's NPU-rail metric excludes it [S2].
- [A7] 50 mW of static power is the PPA budget's clock-tree and leakage leaf [S1], an estimate with Low confidence.
- [A8] Engine utilisations = mapped array utilisation [S9] × a system factor of 0.8 for dispatch, DMA and compute contention, SRAM bank conflicts and read-out bubbles that the array-cycle mapping does not see: prefill GEMMs 1.0 → 0.8; ResNet-50 at batch 8 0.9889 → 0.79; attention at its byte-pass rate, the lower WL-02 value 0.6 → 0.48; INT8 matrix-vector 0.0312 → 0.025, with 4-bit weights loading twice as many rows per cycle (rate 4); the non-GEMM unit at 2 operations per lane per cycle, the slowest of its operators per element, at 0.8. The 0.8 is the chief architect's estimate with Low confidence, replaced by a cycle-level tool before S6 (RISK-017). The mode engines carry 0.0001 µm² per lane, 0.0000012 mm² for a point.
- [A9] WL-06 to WL-08 run as batch-1 matrix-vector work: MobileNetV3's depthwise and narrow layers and DeepFilterNet's recurrent layers under-fill 64-deep tiles; the gemv engine's rate is a lower bound for them.
- [A10] DP-03 (CAND-02): 16 RISC-V scalar and vector front ends at about 105,000 NAND2-eq each (an RV32 core of the "maxperf" class, 32.48 kGE [S8], plus a 32 x 128-bit vector register file and vector issue), 1.68 M in all, 0.0764 mm² of die at the factors of A2; a quarter of the array's issue slots lost to instructions (every utilisation × 0.75); 30% more energy per operation for vector register traffic (0.143 pJ). No pinned source states a Coral NPU clock, so DP-03 runs at the same specified clock and its comparison does not rest on a clock.
- [A11] DP-04 (CAND-03): four vector DSPs of about 250,000 NAND2-eq each, 1.0 M, 0.0455 mm² of die at the factors of A2; the four-engine split is otherwise modelled like DP-01.
- [A12] A 64-bit LPDDR5X-8533 system peaks at 8533 MT/s × 8 bytes = 68.3 GB/s; the NPU is taken to get half of it sustained, 34 GB/s.
- [A13] A Copilot+ SoC of the Snapdragon X2 Elite class has 152 GB/s of LPDDR5X [S11]; the four-core NPU cluster is taken to get 96 GB/s of it, about 63%, beside the CPU and GPU. The three extra cores' fixed blocks are extra area, 3 × 0.1803 mm².
- [A14] `perf/peak/arch.toml` sets every array engine's utilisation to 1.0 and changes nothing else, so WL-11 runs at 10.24 TOPS, the peak INT8 throughput REQ-PWR-001 names.
- [A15] ADR-0007: sharing the requantiser's 16 x 16 multiplier removes the non-GEMM unit's own (256 AND2 × 6.256 + 240 full adders × 20.0192 = 6,406.1 µm² [S7]) and adds two 16-bit input multiplexers and 4 control flip-flops (32 × 11.2608 + 4 × 20.0192 = 440.4 µm² [S7][S1]): 5,965.7 µm² saved, a fixed pilot area of 30,378.3 µm².
- [A16] Pessimistic corner: system factor 0.5 instead of 0.8, 0.16 pJ per operation (the PPA budget's array-only MAC energy taken per operation), 4 pJ per byte, 100 mW static, placement 60% and SRAM bank efficiency 0.75: 116.13 µm² per MAC, 360.33 µm² per KiB, 0.2036 mm² fixed.
- [A17] The higher of the two ResNet-50 SingleStream utilisations the S2 benchmarks derive for shipping client NPUs, 24% [S10], applied to the conv engine, and the same ratio (0.24 ÷ 0.79) to every other engine. A different scenario (SingleStream, batch 1) on different arrays: a floor for the risk, not a prediction.
- [A18] Choosing a clock above SPEC-070's 1.25 GHz needs an ECO on the frozen spec sheet first; the G3 check `kpis_met` refuses a `Yes` point above it.
- [A19] 600 inferences/s × 8.18 GOP = 4.908 TOPS, 0.479 of DP-01's 10.24 TOPS (RUN-08a454b4ed).
- [A20] At full activity, WL-11 power = 10.24 TOPS × E + 9.19 GB/s × 2 pJ + 50 mW (RUN-ff56ea4679 gives 1.195 W at E = 0.11 pJ); it reaches 1.5 W at E ≈ (1.5 − 0.0184 − 0.05) ÷ 10.24 ≈ 0.14 pJ per operation.
- [A21] Decode needs 7.777 GOP per token (RUN-9db2c733be) in at most 83.3 ms for 12 tokens/s. Below about 48% of the mapped efficiency every decode operator is load-bound, so the time is 7.777 GOP ÷ (512 GOPS × f): 12 tokens/s needs f ≥ 7.777 ÷ (512 × 0.0833) ≈ 0.18. The client-utilisation corner (f = 0.0076 ÷ 0.025 = 0.30) gives 7.777 ÷ 155.6 GOPS ≈ 50 ms, 20 tokens/s, as RUN-7f9fd6d777 reports.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First draft from the first production, pilot and sensitivity sweeps; DP-01 selected by the chief architect |
| 0.2 | 2026-12-16 | performance-modeler | DP-51 marked as the `Pilot` design point; its KPIs move into the KPI table |
| 0.3 | 2026-12-17 | performance-modeler | Rework after the independent review: DP-01 at the specified 1.25 GHz (SPEC-070), DP-02 prices the former 1.4 GHz; die-area constants from a gate-level breakdown and sourced densities; utilisations from the mapping import RUN-8584d6d199; five engines per point (engine version 3); DP-03 at the same clock; DP-07 four-core configuration; pilot shared multiplier (ADR-0007); peak-activity file for KPI-09; three sensitivity corners (RUN-9a73fdb595, RUN-7f9fd6d777, RUN-29f1215f32) |
| 0.4 | 2026-12-17 | performance-modeler | Re-recorded mapping import RUN-8584d6d199 as RUN-b3fbeb82e3 after formatting the mapping script `perf/mapping/ws_map.py` (ruff format, no code change; `ws-util.csv` unchanged); results unchanged |
