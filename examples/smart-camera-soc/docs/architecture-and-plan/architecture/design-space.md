# SCS-1 design-space exploration

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-DESIGN-SPACE | 0.1 | Draft | 2026-12-16 | performance-modeler |

The design points compared for the SCS-1 NPU, from `perf/arch.toml` (production node, RUN-d5c4f4eff1) and `perf/arch-pilot.toml` (IHP SG13G2 pilot slice, RUN-f6f7d31e92). The candidates of `architecture-selection.md` map onto these points; the chief architect's choice is the single `Yes` row.

## 1. Objective and constraints

- **Objective.** Maximise `inferences_per_s` on WL-01, the first `Must` performance requirement (REQ-PERF-001) [S3].
- **Constraints** (a point is feasible when all hold):
  - WL-12 energy per pipeline-second at most 1,000 mJ, the 1,000 mW package cap of REQ-PWR-001 [S3]; energy per second is used instead of the engine's `power_w`, which divides by the busy time and overstates a real-time pipeline [A12];
  - WL-12 at one pipeline-second per second or faster on the DRAM cap (REQ-PERF-012, REQ-MEM-003) [S3];
  - NPU SRAM at most 512 KB, the NPU leaf of the PPA SRAM tree (REQ-MEM-004) [S2];
  - at most 1,400 MACs, the array that fits the 1,000 kGE NPU logic leaf (REQ-AREA-001) [S2][A8].
- **DRAM bandwidth.** 2.612 GB/s is 70 % of the DDR3L-1866 x16 peak of 3.732 GB/s, the sustained cap of REQ-MEM-002 and REQ-MEM-003 [S3][S4]; DP-06 doubles the bus to 32 bits [A13].
- **Technology constants, production** (`[tech]` in `perf/arch.toml`, 22 nm planar of ADR-0003 [S4]): 600 µm² per MAC [S1][A1], 2,200 µm² per KB of SRAM [S1][A2], 0.35 mm² of fixed NPU logic [A3], 0.5 pJ per operation [A4], 122 pJ per DRAM byte [S2][A5], 470 mW static (the rest of the SoC at its budget leaves plus NPU leakage) [S2][A6], utilisation 0.30 [S5][A7].
- **Technology constants, pilot** (`perf/arch-pilot.toml`, IHP SG13G2 [S7]): 4,536 µm² per MAC, 39,837 µm² per KB of SRAM and 0.0726 mm² of fixed logic, all from the frozen pilot area leaves [S2]; 8.1 pJ per operation [S2][A9]; 400 pJ per SPI byte [A10]; 5 mW static [S2]; utilisation 0.98 [A11].

## 2. Design-point table

| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | other | 1024 | 500 | 512 | 2.612 | INT8, INT16 | 1.024 | 2.091 | 0.874 | No | RUN-d5c4f4eff1 |
| DP-02 | weight-stationary | 1024 | 500 | 512 | 2.612 | INT8, INT16 | 1.024 | 2.091 | 0.874 | No | RUN-d5c4f4eff1 |
| DP-03 | weight-stationary | 1024 | 600 | 512 | 2.612 | INT8, INT16 | 1.229 | 2.091 | 0.9548 | Yes | RUN-d5c4f4eff1 |
| DP-04 | row-stationary | 1024 | 500 | 768 | 2.612 | INT8 | 1.024 | 2.654 | 0.874 | No | RUN-d5c4f4eff1 |
| DP-05 | vector | 768 | 800 | 512 | 2.612 | INT8, INT16 | 1.229 | 1.937 | 0.9548 | No | RUN-d5c4f4eff1 |
| DP-06 | weight-stationary | 1024 | 600 | 512 | 5.224 | INT8, INT16 | 1.229 | 2.091 | 1.255 | No | RUN-d5c4f4eff1 |
| DP-07 | output-stationary | 16 | 50 | 2 | 0.00125 | INT8 (INT24 accumulator) | 0.0016 | 0.2248 | 0.00633 | No | RUN-f6f7d31e92 |

Area is the NPU subsystem (MACs and SRAM at the `[tech]` densities plus the fixed area); DP-07 is the pilot slice's cell area. Power is the engine's highest average power over the workload phases with each phase running back to back and the rest of the SoC at its budget [A6]: for DP-01 to DP-05 it is WL-03 at about 318 frames/s or less, ten times its 30 frames/s target, and for DP-06 the WL-12 pipeline-second compressed into 0.44 s; neither is an operating condition, and REQ-PWR-001 is checked on the WL-12 energy instead (`performance-model.md`).

## 3. Comparison

- **DP-01 and DP-02** (CAND-01 and CAND-02 at the S3 sizing of 1,024 MACs at 500 MHz) reach WL-01 at 47.26 frames/s and are feasible, but their 1.024 TOPS peak is only 2.4 % above REQ-PERF-005, under the G3 margin of 10 % (RUN-d5c4f4eff1). The engine cannot tell their dataflows apart: dataflow, operator coverage and depthwise efficiency are scored in `architecture-selection.md`.
- **DP-03** (CAND-02 at 600 MHz) lifts the peak to 1.229 TOPS and WL-01 to 56.71 frames/s at the same area (2.091 mm²); WL-12 stays DRAM-bound at 1.139 pipeline-seconds per second because the bytes, not the MACs, set it (RUN-d5c4f4eff1, `roofline.md`).
- **DP-04** (CAND-03, row-stationary) needs 768 KB for its per-PE scratchpads and global buffer [S6] and breaks the 512 KB SRAM constraint: infeasible in RUN-d5c4f4eff1.
- **DP-05** (CAND-04, three vector cores with 256-MAC matrix units at 800 MHz) matches DP-03's peak with 768 MACs and a smaller modelled area (1.937 mm²); the model's single area per MAC and single utilisation do not show the larger per-core front ends or the lower convolution utilisation of vector units, which the selection scores instead.
- **DP-06** (CAND-02 on a 32-bit DDR3L) doubles the WL-12 margin (RUN-d5c4f4eff1, `roofline.md`) but breaks the in-package 16-bit DRAM of REQ-MEM-001 and ADR-0003; it is the RISK-010 contingency, not a candidate.
- **DP-07** (the pilot slice) fits the 4x4-tile outline at 50 % utilisation: 0.2248 mm² of cells against 0.25048 mm² usable (REQ-AREA-501, RUN-f6f7d31e92) [S2]. It is SPI-bound: one WL-14 layer takes 5.837 ms over the 10 MHz link against about 0.37 ms of computing [S3][A11].
- **Selection.** DP-03 is the objective's best feasible point (tied with DP-05 and DP-06 on WL-01) and the chief architect's choice (CAND-02, ADR-0006).

## 4. Sensitivity

The sweep was re-run without recording on two corners of the assumptions [A14]:

| Corner | Utilisation | pJ per operation | pJ per DRAM byte | DP-03 WL-01 frames/s | DP-03 WL-05 frames/s | DP-03 WL-12 mJ per pipeline-second | Best point |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Low | 0.15 | 1.0 | 160 | 28.36 | 22.48 | 909.8 | DP-03 |
| Base (RUN-d5c4f4eff1) | 0.30 | 0.5 | 122 | 56.71 | 44.96 | 757.6 | DP-03 |
| High | 0.45 | 0.3 | 122 | 85.07 | 67.43 | 731.6 | DP-03 |

DP-03 stays the best feasible point at every corner and WL-01 keeps a margin of 41.8 % or more over 20 frames/s; at the low corner WL-05 misses its `Could` target of 25 frames/s and the WL-12 energy margin falls to 9.0 %, below the G3 margin. Both are tracked in `performance-model.md` and the risk register (RISK-014, RISK-017) [A14].

## Sources

- [S1] H. Genc et al., "Gemmini: enabling systematic deep-learning architecture evaluation via full-stack integration", DAC 2021, https://arxiv.org/abs/1911.09925, Fig. 6(a): 16x16 spatial array 116K µm², 256 KB scratchpad 544K µm², 64 KB accumulator 146K µm², Intel 22nm FFL. Accessed 2026-12-16 (download refused by the session's network policy; read through a web reader).
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): NPU logic leaf 1,000 kGE; production power leaves NPU 150, ISP 120, encoder 150, application core 100, DRAM subsystem 280, CSI-2 receiver 20, interconnect and peripherals 60, always-on 5 mW; DRAM bandwidth tree 2,294 MB/s; NPU SRAM leaf 512 KiB; pilot area leaves 72,576, 29,030, 43,546 and 79,674 µm², 4x4 tile 500,960 µm² at 50 % utilisation; pilot power leaves MAC 9, SRAM 4, control 3, clock tree 3, leakage and IO 2 mW.
- [S3] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): REQ-PERF-001 20 frames/s, REQ-PERF-005 1.0 TOPS, REQ-CLK-002 500 MHz, REQ-MEM-002 3,732 MB/s, REQ-MEM-003 2,612 MB/s, REQ-MEM-004, REQ-PWR-001 1,000 mW, REQ-AREA-001, REQ-AREA-501, REQ-IF-501 10 MHz SPI.
- [S4] Project file `docs/decisions/ADR-0003-production-node-and-memory.md`: 22 nm planar production node, 2 Gb DDR3L-1866 x16 in the package.
- [S5] Project file `docs/product-research/competition/benchmarks.md` (SMARTCAMERASOC-PR-BENCHMARKS): BM-01 Hailo-15L 146 frames/s on YOLO11n at 7 TOPS; BM-05 RV1126B 73.7 frames/s on YOLO11n at 3.0 TOPS (sparse).
- [S6] Project file `docs/architecture-and-plan/architecture/sota-survey.md` (SMARTCAMERASOC-AP-SOTA-SURVEY): REF-gemmini, REF-eyeriss-v2, REF-coral-npu, REF-nvdla-small.
- [S7] IHP, IHP-Open-PDK README, https://github.com/IHP-GmbH/IHP-Open-PDK: SG13G2 is a 130 nm BiCMOS technology with a 1.2 V digital core supply. Accessed 2026-12-14 (cited in SMARTCAMERASOC-PR-PPA-BUDGET).

## Assumptions

- [A1] Area per MAC: 116,000 µm² / 256 = 453 µm² per Gemmini PE in Intel 22FFL [S1], plus 30 % for the 32-bit accumulation path, weight- and output-stationary multiplexing and clock gating, 600 µm²; Intel 22FFL stands in for the deferred 22 nm planar library (RISK-015).
- [A2] SRAM area: 544,000 / 256 = 2,125 µm² per KB (scratchpad) and 146,000 / 64 = 2,281 µm² per KB (accumulator) [S1]; 2,200 µm² per KB with banking.
- [A3] Fixed NPU logic 0.35 mm²: the vector unit, post-processing unit, DMA and command processor, about twice the 171,000 µm² Gemmini reports for its in-order control core [S1].
- [A4] 0.5 pJ per operation at the NPU boundary (2 TOPS/W, SRAM operand traffic and control included), chief-architect estimate for 22 nm; Low confidence. For comparison, the PPA budget's 150 mW NPU leaf at 130 GOPS of WL-01 work implies 1.15 pJ per operation with leakage [S2].
- [A5] DRAM energy 280 mW / 2,294 MB/s = 122 pJ per byte, the PPA budget's DRAM-subsystem leaf (controller, PHY and DRAM die) divided by its planned traffic [S2].
- [A6] Static power 470 mW: the rest of the SoC at its PPA leaves while WL-12 runs (ISP 120, encoder 150, application core 100, CSI-2 receiver 20, interconnect and peripherals 60, always-on 5 = 455 mW) plus 15 mW of NPU leakage [S2]. It makes the WL-12 energy comparable with the package cap; it also enters every other phase's power.
- [A7] Utilisation 0.30 for every workload (the engine has one value): Gemmini's 22.8 frames/s on ResNet50 at 1 GHz on 256 MACs is about 8.2 GOP x 22.8 = 187 GOPS, 36.5 % of 512 GOPS [S1]; RV1126B's 73.7 frames/s on YOLO11n is 479 GOPS, 16 % of its 3.0 TOPS sparse figure or 32 % if the dense peak is half of it; Hailo-15L's 146 frames/s is 949 GOPS, 13.6 % of 7 TOPS [S5]. Depthwise-heavy layers (WL-03) run far lower on a systolic array; `performance-model.md` checks that case separately.
- [A8] MAC constraint: the 1,000 kGE NPU leaf less about 300 kGE for the vector unit, DMA and control leaves about 700 kGE, which holds about 1,400 INT8 MACs at about 500 gate equivalents each with their 32-bit accumulators [S2].
- [A9] Pilot energy per operation: (9 + 4) mW for the MAC array and SRAM at 16 MACs x 2 x 50 MHz = 1.6 GOPS gives 8.1 pJ [S2].
- [A10] Pilot SPI energy about 400 pJ per byte: eight 3.3 V pad transitions into about 10 pF at half activity; Low confidence, it only affects the pilot's power line.
- [A11] Pilot utilisation 18,432 compute cycles of the 18,752-cycle layer budget (64 requantisation and 256 control cycles), 0.98; compute time 18,752 / 50 MHz = 0.375 ms [S2].
- [A12] The engine charges static power over a workload's busy time; WL-12 is one second of pipeline that the model finishes in 0.878 s, so energy per pipeline-second (mJ per s, that is mW) is the power measure. Charging the 470 mW over the full second adds 57 mJ (`performance-model.md`).
- [A13] DP-06: a 32-bit DDR3L-1866 gives 7.464 GB/s peak, 5.224 GB/s at 70 %; it changes REQ-MEM-001 and ADR-0003 and would need an ECO.
- [A14] Sensitivity corners: utilisation 0.15 (Hailo-15L's measured 13.6 % rounded up) and 0.45; energy per operation 1.0 and 0.3 pJ; DRAM energy 160 pJ per byte (20 pJ per bit) at the low corner. Runs made with `npu-perf sweep --no-record` on copies of `perf/arch.toml`.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First draft from RUN-d5c4f4eff1 and the pilot RUN-f6f7d31e92; DP-03 selected by the chief architect |
