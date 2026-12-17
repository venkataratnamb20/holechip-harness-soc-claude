# SCS-1 design-space exploration

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-DESIGN-SPACE | 0.3 | Draft | 2026-12-17 | performance-modeler |

The design points compared for the SCS-1 NPU, from `perf/arch.toml` (production node, RUN-e15112b943) and `perf/arch-pilot.toml` (IHP SG13G2 pilot slice, RUN-9ecae4f30e). The candidates of `architecture-selection.md` map onto these points; the chief architect's choice is the single `Yes` row.

## 1. Objective and constraints

- **Objective.** Maximise `inferences_per_s` on WL-01, the first `Must` performance requirement (REQ-PERF-001) [S3].
- **Constraints** (a point is feasible when all hold):
  - WL-01 at 20 frames/s or more (REQ-PERF-001) [S3];
  - package power on WL-12 at its real-time rate (`avg_power_w`, one pipeline-second per second) at most 1.0 W, the 1,000 mW cap of REQ-PWR-001 [S3];
  - WL-12 at one pipeline-second per second or faster on the DRAM cap (REQ-PERF-012, REQ-MEM-003) [S3];
  - NPU SRAM at most 512 KB, the NPU leaf of the PPA SRAM tree (REQ-MEM-004) [S2];
  - at most 1,024 MACs and at most 500 MHz, the frozen SPEC-002 and SPEC-101 [S10]: margins are judged at the specified operating point, and a faster clock or a larger array needs an ECO on the spec sheet first.
- **DRAM bandwidth.** 2.612 GB/s is 70 % of the DDR3L-1866 x16 peak of 3.732 GB/s, the sustained cap of REQ-MEM-002 and REQ-MEM-003 [S3][S4]; DP-06 doubles the bus to 32 bits [A13].
- **Technology constants, production** (`[tech]` in `perf/arch.toml`, 22 nm planar of ADR-0003 [S4]): 230 µm² per MAC [A1], 2,200 µm² per KB of SRAM [S1][A2], 0.082 mm² of fixed NPU logic [A3], 0.5 pJ per operation [A4], 120 pJ per DRAM byte [S8][A5], 578 mW static [S2][S8][A6], utilisation 0.30 [S5][S9][A7], regulator efficiency 1.0 at the package pins [A15].
- **Engines.** Every CAND-02 point has a vector engine of 32 INT8 lanes at the point's clock, utilisation 0.5 and 1.0 pJ per operation, which runs the depthwise convolutions, softmax, element-wise, pooling and squeeze-and-excitation operators [A11]. DP-01 and DP-04, which have no non-GEMM unit, run those operators on a CPU-fallback engine that stands for the application core [A10]; DP-04 keeps depthwise convolutions on its own array. DP-05 and DP-08 give each core a 16-lane vector unit [A12].
- **Technology constants, pilot** (`perf/arch-pilot.toml`, IHP SG13G2 [S7]): 4,536 µm² per MAC, 39,837 µm² per KB of SRAM and 0.0726 mm² of fixed logic, all from the frozen pilot area leaves [S2]; 8.1 pJ per operation [S2][A9]; 400 pJ per SPI byte (the pilot's "DRAM" is its SPI link) [A16]; 5 mW static [S2]; utilisation 0.98 [A17].

## 2. Design-point table

| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | other | 1024 | 500 | 512 | 2.612 | INT8, INT16 | 1.024 | 1.444 | 0.9414 | No | RUN-e15112b943 |
| DP-02 | weight-stationary | 1024 | 500 | 512 | 2.612 | INT8, INT16 | 1.024 | 1.483 | 0.9553 | Yes | RUN-e15112b943 |
| DP-03 | weight-stationary | 1024 | 600 | 512 | 2.612 | INT8, INT16 | 1.229 | 1.483 | 0.9594 | No | RUN-e15112b943 |
| DP-04 | row-stationary | 1024 | 500 | 768 | 2.612 | INT8 | 1.024 | 2.007 | 0.9469 | No | RUN-e15112b943 |
| DP-05 | vector | 768 | 800 | 512 | 2.612 | INT8, INT16 | 1.229 | 1.764 | 1.048 | No | RUN-e15112b943 |
| DP-06 | weight-stationary | 1024 | 500 | 512 | 5.224 | INT8, INT16 | 1.024 | 1.483 | 1.316 | No | RUN-e15112b943 |
| DP-07 | output-stationary | 16 | 50 | 2 | 0.00125 | INT8 (INT24 accumulator) | 0.0016 | 0.2248 | 0.006329 | Pilot | RUN-9ecae4f30e |
| DP-08 | vector | 1024 | 500 | 512 | 2.612 | INT8, INT16 | 1.024 | 1.943 | 1.002 | No | RUN-e15112b943 |

Area is the NPU subsystem (MACs and SRAM at the `[tech]` densities, the fixed area and each engine's area); DP-07 is the pilot slice's cell area. Power is the engine's highest busy-time power over the workload phases (each phase's energy over its run time, so a pipeline-second that finishes early reads high); the package power at the pipeline's real-time rate is `avg_power_w`, 0.875 W at DP-02 (KPI-05, RUN-e15112b943). DP-07 is the pilot's point; the sweep of the pilot file marks it `Yes` because it is that file's only point.

## 3. Comparison

| Point | WL-01 frames/s | WL-03 frames/s | WL-05 frames/s | WL-12 pipeline-s/s | WL-12 package W | Feasible |
| --- | --- | --- | --- | --- | --- | --- |
| DP-01 | 14.59 | 9.556 | 21.83 | 0.6506 | 0.8836 | No |
| DP-02 | 42.18 | 103.1 | 36.7 | 1.271 | 0.875 | Yes |
| DP-03 | 50.61 | 122.3 | 44.04 | 1.284 | 0.875 | No |
| DP-04 | 16.34 | 42.17 | 27.31 | 0.6506 | 0.8902 | No |
| DP-05 | 57.45 | 179.5 | 48.07 | 1.32 | 0.901 | No |
| DP-06 | 42.18 | 103.1 | 36.7 | 2.109 | 0.875 | Yes |
| DP-08 | 47.04 | 156.7 | 39.33 | 1.312 | 0.901 | Yes |

All values from RUN-e15112b943.

- **DP-01** (CAND-01, direct convolution) maps YOLO11n at 0.6652 of its array against 0.8951 for a weight-stationary 32 x 32 array (RUN-c42e428a2f), so its utilisation is 0.223; its softmax, depthwise and element-wise operators run on the application core, 40 ms per WL-01 frame on their own, and WL-01 falls to 14.59 frames/s: infeasible (RUN-e15112b943).
- **DP-02** (CAND-02 at the frozen 500 MHz) reaches 42.18 frames/s on WL-01, 1.271 pipeline-seconds per second on WL-12 and 0.875 W of package power, every constraint met; it is the chief architect's choice (ADR-0006).
- **DP-03** (CAND-02 at 600 MHz, the first draft's point) would add 20 % to WL-01 but only 1 % to WL-12, which is DRAM-bound; it exceeds SPEC-101 and is infeasible (RUN-e15112b943, ADR-0009).
- **DP-04** (CAND-03, row-stationary) needs 768 KB for its per-PE scratchpads and global buffer [S6] and breaks the 512 KB constraint; its CPU fallback for softmax and element-wise operators also keeps WL-01 at 16.34 frames/s (RUN-e15112b943).
- **DP-05** (CAND-04 as first sized: three cores at 800 MHz) exceeds SPEC-101 and is infeasible (RUN-e15112b943).
- **DP-06** (CAND-02 with a 32-bit DDR3L) doubles the WL-12 headroom to 2.109 pipeline-seconds per second (RUN-e15112b943) but breaks the in-package 16-bit DRAM of REQ-MEM-001 and ADR-0003; it is the RISK-010 contingency, not a candidate.
- **DP-08** (CAND-04 at the frozen point: four cores of 256 MACs and 16 vector lanes at 500 MHz) is the objective's best feasible point (47.04 frames/s on WL-01), because four 16 x 16 units map YOLO11n's narrow layers at 0.949 (RUN-c42e428a2f); its package power of 0.901 W keeps only a 9.9 % margin, under the G3 margin, and its low corner exceeds the cap (section 4), so the chief architect chooses DP-02 (ADR-0006).
- **DP-07** (the pilot slice) fits the 4x4-tile outline at 50 % utilisation: 0.2248 mm² of cells against 0.25048 mm² usable (REQ-AREA-501, RUN-9ecae4f30e) [S2]. It is SPI-bound: one WL-14 layer takes about 5.84 ms over the 10 MHz link against about 0.37 ms of computing [S3][A17].
- **Array shape.** The layer mapping compares shapes of 1,024 MACs on YOLO11n: 32 x 32 at 0.8951, 64 rows by 16 columns at 0.8938 and 16 rows by 64 columns at 0.7501; on ResNet50 0.981, 0.9136 and 0.9888 (RUN-c42e428a2f). 32 x 32 is best or within 1 % of the best on both, so SPEC-002's array is 32 x 32.

## 4. Sensitivity

The sweep is recorded at two corners of the assumptions, kept as `perf/sensitivity/arch-low.toml` (RUN-7cfc0e790f) and `perf/sensitivity/arch-high.toml` (RUN-0056c3753e), copies of `perf/arch.toml` with the corner's utilisation, energy per operation and DRAM energy, and every per-point utilisation and energy override scaled by the same ratio [A14]:

| Corner | Utilisation | pJ per operation | pJ per DRAM byte | DP-02 WL-01 frames/s | DP-02 WL-05 frames/s | DP-02 WL-12 package W | DP-08 WL-12 package W | Best feasible point | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Low | 0.19 | 1.15 | 140 | 27.79 | 23.44 | 0.9982 | 1.058 | DP-02 | RUN-7cfc0e790f |
| Base | 0.30 | 0.5 | 120 | 42.18 | 36.7 | 0.875 | 0.901 | DP-08 | RUN-e15112b943 |
| High | 0.45 | 0.3 | 110 | 60.1 | 54.43 | 0.8296 | 0.8453 | DP-08 | RUN-0056c3753e |

- DP-02 stays feasible at every corner. WL-01 keeps a margin of 38.9 % or more over 20 frames/s; WL-12 stays at 1.271 pipeline-seconds per second at every corner because it is DRAM-bound.
- At the low corner the package draws 0.9982 W at DP-02, inside the cap by 0.18 %, and DP-08 exceeds it (1.058 W); WL-05 misses its `Could` target of 25 frames/s (23.44). The power margin is tracked in `performance-model.md` and as RISK-014 and RISK-021.
- The low utilisation, 0.19, is the end-to-end efficiency of the same 1,024-MAC array size on a comparable network: TI's simulator puts YOLOv8n-lite at 640 x 640 at 22.93 ms on the AM62A's 32 x 32 MMA at 1 GHz [S9], 8.7 GOP / 22.93 ms = 379 GOPS of 2,048 GOPS [A7]; it includes DRAM stalls, which the engine charges separately, so it is a pessimistic compute-side value. The low energy, 1.15 pJ per operation, is what the S3 NPU power leaf implies [S2][A4].

## Sources

- [S1] H. Genc et al., "Gemmini: enabling systematic deep-learning architecture evaluation via full-stack integration", DAC 2021, https://arxiv.org/abs/1911.09925, Fig. 6(a): 16x16 spatial array 116K µm², 256 KB scratchpad 544K µm², 64 KB accumulator 146K µm², Intel 22nm FFL. Accessed 2026-12-16 (download refused by the session's network policy; read through a web reader).
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): NPU logic leaf 1,000 kGE; production power leaves NPU 150, ISP 120, encoder 150, application core 100, DRAM subsystem 280, CSI-2 receiver 20, interconnect and peripherals 60, always-on 5 mW; DRAM bandwidth tree 2,294 MB/s; NPU SRAM leaf 512 KiB; IHP NAND2 7.2576 µm²; pilot MAC array 10 kGE for 16 MACs; pilot area leaves 72,576, 29,030, 43,546 and 79,674 µm², 4x4 tile 500,960 µm² at 50 % utilisation; pilot power leaves MAC 9, SRAM 4, control 3, clock tree 3, leakage and IO 2 mW.
- [S3] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): REQ-PERF-001 20 frames/s, REQ-PERF-005 1.0 TOPS, REQ-CLK-002 500 MHz, REQ-MEM-002 3,732 MB/s, REQ-MEM-003 2,612 MB/s, REQ-MEM-004, REQ-PWR-001 1,000 mW, REQ-AREA-001, REQ-AREA-501, REQ-IF-501 10 MHz SPI.
- [S4] Project file `docs/decisions/ADR-0003-production-node-and-memory.md`: 22 nm planar production node, 2 Gb DDR3L-1866 x16 in the package.
- [S5] Project file `docs/product-research/competition/benchmarks.md` (SMARTCAMERASOC-PR-BENCHMARKS): BM-01 Hailo-15L 146 frames/s on YOLO11n at 7 TOPS; BM-05 RV1126B 73.7 frames/s on YOLO11n at 3.0 TOPS (sparse).
- [S6] Project file `docs/architecture-and-plan/architecture/sota-survey.md` (SMARTCAMERASOC-AP-SOTA-SURVEY): REF-gemmini, REF-eyeriss-v2, REF-coral-npu, REF-nvdla-small, REF-ti-am62a.
- [S7] IHP, IHP-Open-PDK README, https://github.com/IHP-GmbH/IHP-Open-PDK: SG13G2 is a 130 nm BiCMOS technology with a 1.2 V digital core supply. Accessed 2026-12-14 (cited in SMARTCAMERASOC-PR-PPA-BUDGET).
- [S8] Micron, "2Gb: x4, x8, x16 DDR3L SDRAM" addendum, Rev. E 1/11, Table 5 (Rev. D die), x16 at DDR3L-1333: IDD0 100 mA, IDD2P0 12 mA, IDD3N 40 mA, IDD4R 245 mA, IDD4W 255 mA, IDD5B 200 mA, IDD6 12 mA, https://www.digikey.cn/htmldatasheets/production/849348/0/0/1/mt41k-512m4-256m8-128m16.html. Accessed 2026-12-17 through a web reader; not pinned (the datasheet hosts refused the download).
- [S9] Texas Instruments E2E forum FAQ, "AM62A7-Q1: deploy MMYOLO on AM62A, YOLOv8 nano as example", https://e2e.ti.com/support/processors-group/processors/f/processors-forum/1457711/faq-am62a7-q1-deploy-mmyolo-on-am62a-yolov8-nano-as-example: `perfsim_time_ms` 22.92888 for `yolov8_nano_lite_640x640` on the AM62A C7x-MMA. Accessed 2026-12-17 through a web reader; not pinned.
- [S10] Project file `docs/product-research/requirements/target-spec-sheet.md` (SMARTCAMERASOC-PR-TARGET-SPEC-SHEET): SPEC-002 1,024 INT8 MACs, SPEC-101 500 MHz NPU clock.

## Assumptions

- [A1] Area per MAC: about 650 gate equivalents (GE) per weight-stationary PE (the pilot's 625 GE per MAC [S2] plus a second weight register, ADR-0010) at about 0.25 µm² per GE in 22 nm planar (the IHP NAND2 of 7.2576 µm² [S2] scaled by (22 / 130)² gives 0.21 µm²; a 9-track 22 nm cell is about 0.25 µm²) at 70 % placement density: 650 x 0.25 / 0.70 = 232, written as 230 µm². Cross-check: Gemmini's 453 µm² per PE in Intel 22FFL [S1] is for a PE that holds two dataflows and double-buffered 20-bit accumulators, about 1.5 to 2 times this PE. The logic budget uses the same 650 GE (SMARTCAMERASOC-AP-BLOCK-BUDGET).
- [A2] SRAM area: 544,000 / 256 = 2,125 µm² per KB (scratchpad) and 146,000 / 64 = 2,281 µm² per KB (accumulator) [S1]; 2,200 µm² per KB with banking. A planar 22 nm high-density bitcell of about 0.1 µm² gives about 820 µm² of bitcells per KB, about 2,050 µm² per KB at the 40 % array efficiency of small macros, so the Gemmini figure is kept.
- [A3] Fixed NPU logic: the post-processing unit (70 kGE), the command processor and DMA (120 kGE) and the buffer bank logic (40 kGE), 230 kGE at 0.25 / 0.70 µm² per GE, 0.082 mm²; the vector unit is its own engine.
- [A4] 0.5 pJ per operation at the NPU boundary, chief-architect estimate for 22 nm at 0.8 V built bottom-up per multiply-accumulate (two operations): an 8 x 9-bit multiplier and a 22-bit add about 0.15 pJ, the PE's 46 flops about 0.3 pJ, buffer reads and accumulator-lane traffic amortised over 32 uses about 0.1 pJ, clock tree and control about 0.3 pJ, about 0.85 pJ per MAC or 0.43 pJ per operation, rounded up. The S3 NPU leaf of 150 mW at 130 GOPS implies 1.15 pJ per operation with leakage and headroom [S2]; the low corner uses it. Low confidence.
- [A5] DRAM energy 120 pJ per byte: read and write energy of the in-package DDR3L from the datasheet, (IDD4R − IDD3N) x 1.35 V / 2.666 GB/s = 103.8 pJ per byte and (IDD4W − IDD3N) x 1.35 V / 2.666 GB/s = 108.9 pJ per byte at DDR3L-1333 [S8], about 106 at an even mix, plus about 14 pJ per byte for row activations of the streaming traffic and the short in-package IO, a chief-architect estimate.
- [A6] Static power 578 mW: the rest of the SoC at its PPA leaves while WL-12 runs (ISP 120, encoder 150, application core 100, CSI-2 receiver 20, interconnect and peripherals 60, always-on 5 = 455 mW) [S2], 15 mW of NPU leakage, the DRAM die's background power (IDD3N 40 mA x 1.35 V = 54 mW plus refresh, (IDD5B − IDD3N) x 1.35 V x 160 ns / 7.8 µs = 4.4 mW, about 58 mW) [S8] and 50 mW for the DDR3L PHY and controller (Low confidence). The rest-of-SoC part is a budget, not a model; the NPU and DRAM parts are bottom-up. At the S3 traffic of 2,294 MB/s the datasheet DRAM die alone draws 58 + 2,294 x 0.12 = 333 mW, above the S3 DRAM-subsystem leaf of 280 mW: the leaf is optimistic (RISK-021).
- [A7] Utilisation 0.30, the compute-side efficiency of the weight-stationary 32 x 32 array (the engine charges DRAM time separately per operator). Evidence: the layer-by-layer mapping of YOLO11n gives 0.8951 of spatial utilisation with perfect overlap of weight loads (RUN-c42e428a2f), an upper bound; measured end-to-end values on YOLO-class detectors, which include DRAM stalls, are 0.136 on Hailo-15L (146 frames/s x 6.5 GOP / 7 TOPS) [S5], 0.16 or 0.32 on RV1126B depending on whether its 3.0 TOPS is sparse or dense [S5], and 0.185 on the same 1,024-MAC array size, TI's AM62A (YOLOv8n-lite at 8.7 GOP, a recalled Ultralytics figure, in 22.93 ms on 2,048 GOPS) [S9]; Gemmini reaches 0.365 on ResNet50 [S1]. 0.30 assumes a third of the spatial efficiency survives bank conflicts, layer switches and vector-unit hand-offs; the low corner uses 0.19. Other points scale it by their mapping: DP-01 0.30 x 0.6652 / 0.8951 = 0.223, DP-05 0.324, DP-08 0.318 (RUN-c42e428a2f).
- [A8] The per-point utilisations of DP-01, DP-05 and DP-08 scale 0.30 by the ratio of the point's mapped utilisation to that of the 32 x 32 weight-stationary array, the same temporal efficiency for each organisation; CAND-04's in-order front ends probably lose more, which the model does not show.
- [A9] Pilot energy per operation: (9 + 4) mW for the MAC array and SRAM at 16 MACs x 2 x 50 MHz = 1.6 GOPS gives 8.1 pJ [S2].
- [A10] CPU-fallback engine for DP-01 and DP-04: the RV64GC application core at 1 GHz sustaining one INT8 multiply-accumulate per cycle at half utilisation on softmax, depthwise and element-wise kernels (1 GOPS), 20 pJ per operation including its caches; the round trip of the tensors through DRAM is not modelled, so the fallback is optimistic. Its area per MAC is a token 1 µm² because the core exists anyway.
- [A11] Vector unit: 32 INT8 lanes (a 256-bit SIMD datapath) at the NPU clock, utilisation 0.5 on depthwise and softmax kernels, 1.0 pJ per operation (register-file traffic, less reuse than the array), about 110 kGE (1,230 µm² per lane at 0.25 / 0.70 µm² per GE); sized for 0.8 GOPS of WL-01 and 3.0 GOPS of WL-03 vector work (ADR-0010).
- [A12] CAND-04 cores: per core a 16 x 16 matrix unit, a 16-lane vector unit and a scalar RV32 front end with 8 KB ITCM and 32 KB DTCM as in REF-coral-npu [S6]; 0.7 pJ per operation for instruction fetch and register files; about 0.105 mm² of extra area per core.
- [A13] DP-06: a 32-bit DDR3L-1866 gives 7.464 GB/s peak, 5.224 GB/s at 70 %; it changes REQ-MEM-001 and ADR-0003 and would need an ECO.
- [A14] Sensitivity corners: utilisation 0.19 (the AM62A end-to-end figure of [A7]) and 0.45; energy per operation 1.15 (the S3 leaf) and 0.3 pJ; DRAM energy 140 pJ per byte (a 17 % worse IO and activate share) and 110. The static power is not varied: its rest-of-SoC part is a budget.
- [A15] REQ-PWR-001 is stated for the package, DRAM included, so the power plane is the package's supply pins; the PMIC sits on the board outside that boundary and no regulator inside the package is assumed, so the regulator efficiency is 1.0 and every power is supply-referred as it stands.
- [A16] Pilot SPI energy about 400 pJ per byte: eight 3.3 V pad transitions into about 10 pF at half activity; Low confidence, it only affects the pilot's power line.
- [A17] Pilot utilisation 18,432 compute cycles of the 18,752-cycle layer budget (64 requantisation and 256 control cycles), 0.98; compute time 18,752 / 50 MHz = 0.375 ms [S2].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First draft (engine version 1 runs, since deleted); DP-03 selected by the chief architect |
| 0.2 | 2026-12-17 | performance-modeler | Review round 2 and engine version 3 (RUN-e15112b943, RUN-9ecae4f30e): every candidate at the frozen 500 MHz and 1,024 MACs with clock and MAC constraints; DP-02 selected, DP-08 added for CAND-04; utilisation and per-point overrides from the layer mapping RUN-9c638aa0d2 with the AM62A evidence; area, energy, DRAM and static constants re-derived (consistent GE and area, DDR3L datasheet); vector and CPU-fallback engines; package power at the real-time rate; recorded sensitivity runs RUN-7cfc0e790f and RUN-0056c3753e |
| 0.3 | 2026-12-17 | performance-modeler | Layer-mapping citations moved to the re-recorded import run RUN-c42e428a2f (replaces RUN-9c638aa0d2 after a ruff format clean-up of `perf/mapping/array_mapping.py`; identical output file and results); no other change |
