# AVS-1 design-space exploration

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-DESIGN-SPACE | 0.3 | Draft | 2026-12-17 | performance-modeler |

The design points compared for the AVS-1 CNN engine, from `perf/arch.toml` and the sweep run RUN-41d1f7d2ba (engine version 3: each operator at its own roof, operators summed). The candidates of ADASVISIONSOC-AP-ARCHITECTURE-SELECTION map onto these points; the chief architect's choice is the single `Yes` row. The model is the production SoC on the 16 nm node of ADR-0002; the GF180MCU pilot tile runs only WL-12 and WL-13 and is sized by the PPA budget's pilot trees, not by this sweep.

## 1. Objective, constraints and technology

- Objective: maximise concurrent pipeline frames per second on WL-03 (`inferences_per_s`), because one camera's three networks at 30 frames/s are the first MRD need (REQ-PERF-001 to REQ-PERF-003) [S3].
- Constraints [A12]: cell area at most 21.25 mm², the S3 area tree's 25 mm² die less its 15% margin (REQ-AREA-001); average WL-03 power at the 30 frames/s of D-Active at most 2.25 W (REQ-PWR-001 less the 10% G3 margin); peak dense INT8 compute at least 4.4 TOPS (REQ-PERF-005 plus the margin); WL-04 latency at most 9.9 ms, the S3 latency tree's 11 ms leaf less the margin (REQ-PERF-004) [S2] [S3].
- Lockstep: every candidate runs its CNN engine as two copies compared cycle by cycle (MRD differentiator; REQ-SAF-010; proven by the pilot on WL-13). `MACs` counts both copies and each MAC is credited one useful operation per cycle, so Peak (TOPS) counts only useful operations while Area pays for both copies [A11].
- Area is cell area (standard cells and macro outlines), not die area. The die-area requirement REQ-AREA-001 is closed by the production die fit of ADASVISIONSOC-AP-PD-PLAN (section 5 below); the former die-area KPI, which compared synthesis area with the die, is retired.
- Technology constants (`[tech]` in `perf/arch.toml`): 1030 µm² per MAC (whole-engine logic) and 1851 µm² per KB of SRAM, fitted to the NVDLA 16 nm sizing table [S1] [A1]; the weight-stationary candidate's array at 568 µm² per MAC, from the TPU's matrix-unit die share [S8] [A1]; 0.4675 pJ per useful operation at the worst-case corner [S1] [A3]; 25 pJ per DRAM byte [A4]; 1291 mW of static power [S2] [A5]; DRAM 7.31 GB/s left to the engine [S3] [A7]; regulator efficiency 1 [A13].
- Utilisation per point is measured, not assumed flat: the lowest weight-stationary mapping utilisation of the point's array shape over the three modelled networks (RUN-2c9dfdb0d9), times a 0.45 derate for every other loss [A6].

## 2. Mapping analysis

`perf/mapping/ws_mapping.py` builds the layer tables of YOLOX-S at 640 x 640, the Ultra-Fast-Lane-Detection ResNet-18 at 288 x 800 and ResNet50-v1.5 at 224 x 224 from the pinned network sources, and counts the cycles of each layer on a weight-stationary array with a 256-position accumulator (RUN-2c9dfdb0d9). Its MAC totals match the published ones: 13.34 G for YOLOX-S against 13.4 G, 4.089 G for ResNet-50 (RUN-2c9dfdb0d9) [S7].

| Array (rows x columns) | YOLOX-S | ResNet-18 backbone | ResNet50-v1.5 | Lowest |
| --- | --- | --- | --- | --- |
| 64 x 32 | 0.9804 | 0.9768 | 0.8993 | 0.8993 |
| 64 x 40 | 0.81 | 0.8395 | 0.8118 | 0.81 |
| 64 x 48 | 0.8179 | 0.7946 | 0.7923 | 0.7923 |
| 64 x 64 | 0.9152 | 0.9756 | 0.8958 | 0.8958 |
| 32 x 128 | 0.7378 | 0.7486 | 0.8498 | 0.7378 |
| 128 x 32 | 0.9213 | 0.9139 | 0.6768 | 0.6768 |
| 128 x 64 | 0.8492 | 0.9116 | 0.6713 | 0.6713 |

- Shape. The networks' channel counts are powers of two (32 to 2048) [S7]: 64 rows divide every reduction of Cin of 64 or more without padding, and 64 columns map every layer of 64 or more output channels whole. A 40-column array pads the 64- and 128-channel layers to 80 and 160 columns, so it loses 16 to 19% (RUN-2c9dfdb0d9). The 64 x 64 shape is the channel-count fit; 64 x 32 maps equally well but gives only 4.096 TOPS.
- Accumulator depth. With 64 rows, every reduction longer than 64 terms (up to 3 x 3 x 512 = 4,608) needs its partial sums held between passes. At 64 x 64 the convolution mapping is 0.8378, 0.9226, 0.9226 and 0.9358 on ResNet50-v1.5 for depths of 64, 128, 256 and 512 positions (RUN-2c9dfdb0d9): 256 positions keeps every weight-tile load hidden behind a stream at least as long as the array is deep, and doubling it gains 1.3 points. The selected accumulator is 2 banks of 256 positions x 64 columns x INT32 = 128 KiB (ADASVISIONSOC-AP-ARCHITECTURE-SPEC).
- Derate. The 0.45 derate covers every non-mapping loss (SRAM bank conflicts, layer switches, vector-DSP work between layers, DMA stalls). It is the mean of two published points divided by their own mapping: the TDA4VM runs YOLOX-S-lite at 0.2913 of its 64 x 64 matrix's peak, a derate of 0.318, and NVDLA runs ResNet-50 at 0.5371 of its 2048 MACs, a derate of 0.597 [S1] [S7] [A6]. The sensitivity cases run both ends.

## 3. Design-point table

| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | other | 4096 | 1000 | 2048 | 7.31 | INT8 | 4.096 | 19.11 | 2.226 | No | RUN-41d1f7d2ba |
| DP-02 | other | 8192 | 1000 | 2048 | 7.31 | INT8 | 8.192 | 23.33 | 2.959 | No | RUN-41d1f7d2ba |
| DP-03 | weight-stationary | 5120 | 1000 | 1952 | 7.31 | INT8 | 5.12 | 18.13 | 2.302 | No | RUN-41d1f7d2ba |
| DP-04 | row-stationary | 6144 | 800 | 5120 | 7.31 | INT8 | 4.915 | 26.91 | 2.302 | No | RUN-41d1f7d2ba |
| DP-05 | weight-stationary | 6144 | 800 | 2464 | 7.31 | INT8 | 4.915 | 21.99 | 2.302 | No | RUN-41d1f7d2ba |
| DP-06 | weight-stationary | 8192 | 1000 | 1952 | 7.31 | INT8 | 8.192 | 20.06 | 2.959 | Yes | RUN-41d1f7d2ba |

Power is the highest busy-time power over the modelled workloads, the SoC's draw while the engine computes without pause (WL-01 sets it at DP-06); the requirement REQ-PWR-001 is the average at 30 frames/s, KPI-10 (ADASVISIONSOC-AP-PERFORMANCE-MODEL). Area is cell area. Feasible in RUN-41d1f7d2ba: DP-06 only.

## 4. Comparison

Per-operator results of RUN-41d1f7d2ba (the lane head is its own operator, memory-bound at 4.562 ms on every point):

| Point | WL-01 (ms) | WL-04 backbone + head (ms) | WL-03 (frames/s) | Cell area (mm2) | Why not selected |
| --- | --- | --- | --- | --- | --- |
| DP-01 | 16.357 | 10.132 + 4.562 = 14.694 | 31.95 | 19.11 | WL-04 misses its 11 ms leaf; WL-03 only 6.5% above 30 frames/s |
| DP-02 | 8.179 | 5.066 + 4.562 = 9.628 | 55.78 | 23.33 | Same speed as DP-06, but NVDLA's per-MAC logic puts it 2.08 mm² over the 21.25 mm² leaves |
| DP-03 | 14.54 | 9.006 + 4.562 = 13.568 | 35.3 | 18.13 | WL-04 misses its 11 ms leaf by 23% |
| DP-04 | 13.631 | 8.443 + 4.562 = 13.005 | 37.26 | 26.91 | Above the 25 mm² die even as cell area; WL-04 misses its leaf |
| DP-05 | 13.631 | 8.443 + 4.562 = 13.005 | 37.26 | 21.99 | Over the leaves; WL-04 misses its leaf |
| DP-06 | 8.179 | 5.066 + 4.562 = 9.628 | 55.78 | 20.06 | Selected |

- DP-03, the first S4 sizing of CAND-02 (64 x 40), passed with the version-1 phase-total roofline but fails the WL-04 leaf once the lane head is costed on its own: the head's 33.35 MB of weights need 4.562 ms at the 7.31 GB/s the engine gets, whatever the array (RUN-41d1f7d2ba). Only the backbone can shrink, so the array grows: DP-06 keeps CAND-02's dataflow at the 64 x 64 channel-count fit and is the objective's only feasible point.
- DP-06 against DP-02: the same 4096 useful MACs and the same model speed, 3.27 mm² less cell area (RUN-41d1f7d2ba), because a systolic MAC carries no direct-convolution sequencer or 64-input adder tree [S8] [A1].
- The model separates the dataflows by array shape (mapping), clock, SRAM and area per MAC; energy per operation is still one constant for all, so the selection scores energy from the survey (ADASVISIONSOC-AP-ARCHITECTURE-SELECTION).

## 5. Cell area and die area

- DP-06's 20.06 mm² of cell area (RUN-41d1f7d2ba) is 8192 MACs x 568 µm² = 4.65 mm², 1952 KB x 1851 µm² = 3.61 mm², 1.29 mm² of further engine parts [A9] and 10.5 mm² of S3 leaves and S5 additions [A2]; it is within the 21.25 mm² the S3 area tree allows its leaves [S2].
- Die estimate (the floorplan arithmetic of ADASVISIONSOC-AP-PD-PLAN): the S3 leaves are already die shares (10.4 mm²), the array placed at the TPU's own density (8192 x 758 µm² = 6.21 mm²), SRAM macros at 90% (4.55 mm² for the 4.1 mm² of shared, accumulator and vector memories) and the other new logic at 70% (1.29 mm²), plus 4% of top-level channels: about 23.4 mm², 6.4% under REQ-AREA-001 [A1] [A14]. The die margin is thinner than the old 19.7%, which compared synthesis area with the die; RISK-021 tracks it.

## 6. Sensitivity

| Case | Changed constant | Sweep run | KPI run at DP-06 | Result at DP-06 |
| --- | --- | --- | --- | --- |
| Low utilisation | derate 0.318 (the TDA4VM's), utilisation 0.28 [A6] | RUN-f19db88b74 | RUN-b1b02b2c36 | WL-04 11.8 ms: KPI-07 fails by 7.3%; WL-03 42.27 frames/s and 23.66 ms still pass with 40.9% and 52.7% margin; no point is feasible |
| High utilisation | derate 0.597 (NVDLA's), utilisation 0.53 [A6] | RUN-ce558dc79b | RUN-a8d78fc50c | WL-04 8.455 ms (23.1% margin), WL-03 67.94 frames/s; DP-06 stays the only feasible point |
| High energy | energy per operation +25% beyond the worst-case corner, static power +10% [A3] [A5] | RUN-27d968e5ea | RUN-206de9f758 | Average WL-03 power 2.269 W: REQ-PWR-001 holds with 9.3% margin, below the G3 margin; no point keeps the 2.25 W constraint |
| NVDLA array area | the systolic array at NVDLA's 1030 µm² per MAC [A1] | RUN-fc641868d7 | RUN-f3d01f8af6 | DP-06 23.84 mm² of cell area, over the 21.25 mm² leaves; performance unchanged |

- The choice of DP-06 holds against utilisation: it is the only feasible point at the base and high utilisation; at the low end no point meets the WL-04 leaf, and DP-06 still meets every SRS-level target (RUN-b1b02b2c36). RISK-018 tracks the derate.
- Power: at 30 frames/s the engine is busy 53.8% of each frame (duty cycle 0.538, RUN-41d1f7d2ba), so the SoC averages 1.986 W while drawing 2.583 W during the busy part of a WL-03 frame and 2.959 W at most (WL-01). Thermal design follows the average; the PMIC's current rating follows the busy figure (assumption of use in the safety manual, RISK-017).
- Area: the die fits only with a systolic array near the TPU's per-MAC area; at NVDLA's per-MAC area it does not (RUN-fc641868d7), RISK-021.

## Sources

- [S1] NVIDIA, "NVDLA Primer", https://nvdla.org/primer.html (read 2026-12-16; download refused by the session proxy): sizing table at 1 GHz, INT8 ResNet-50: 2048, 1024, 512, 256, 128, 64 and 32 MACs with 512, 256, 256, 256, 256, 128 and 128 KB of convolution buffer in 3.3, 1.8, 1.4, 1.0, 0.84, 0.55 and 0.51 mm² at 16 nm and 5.5 mm² for 2048 MACs at 28 nm ("estimated synthesis area"); 2048 MACs: 269 frames/s, 766 mW peak and 291 mW average at 16 nm.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET): production area root 25 mm² with a 15% margin; area leaves CPUs 1.5, safety island 0.6, image pipeline 1.5, LPDDR4X 2.5, CSI-2 0.6, peripherals 1.2, IO, clocking and test 2.5 mm² (10.4 mm² together); worst-case power leaves CPUs 300, safety island 60, image pipeline and CSI-2 250, LPDDR4X 350, SRAM and interconnect 150, peripherals 140 mW; DRAM leaves 0.35 and 0.5 GB/s (image pipeline) and 0.8 GB/s (CPUs); latency leaf of WL-04 11 ms.
- [S3] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): REQ-PERF-001 to REQ-PERF-005, REQ-PWR-001 (2500 mW), REQ-AREA-001 (25 mm²), REQ-MEM-001 (LPDDR4X 3200 MT/s x32, 12.8 GB/s).
- [S4] Texas Instruments, TDA4VM-Q1 product page, https://www.ti.com/product/TDA4VM-Q1 (read 2026-12-16): MMA up to 8 TOPS at 1.0 GHz on 16-nm FinFET.
- [S5] Y.-H. Chen et al., Eyeriss, IEEE JSSC, https://eems.mit.edu/wp-content/uploads/2016/11/eyeriss_jssc_2017.pdf (read 2026-12-16): PE scratchpads of 224 x 16 b (filter), 12 x 16 b (ifmap) and 24 x 16 b (psum).
- [S6] Y. S. Shao et al., Simba, MICRO 2019, https://research.nvidia.com/sites/default/files/pubs/2019-10_Simba%3A-Scaling-Deep-Learning/shao2019-micro.pdf (read 2026-12-16): per PE 32 KiB weight, 8 KiB input and 3 KiB accumulation buffers, 64 MACs per PE (Table 2).
- [S7] Project file `docs/product-research/concept/workload-catalogue.md` (ADASVISIONSOC-PR-WORKLOAD-CATALOGUE): YOLOX-S-lite at 640 x 640 in 11.50 ms on the 8 TOPS TDA4VM (sizing check); and the pinned network sources the mapping reads (source pack `yolox-darknet-0-3-0`, `yolox-network-blocks-0-3-0`, `yolox-yolo-head-0-3-0`, `yolox-pafpn`, `torchvision-resnet`, `ufld-model-py`), retrieved 2026-12-16 and 2026-12-17.
- [S8] N. P. Jouppi et al., "In-datacenter performance analysis of a tensor processing unit", ISCA 2017, https://arxiv.org/pdf/1704.04760 (read 2026-12-17 with the web reader; download refused by the session proxy): "the Matrix Multiply Unit is a quarter" of the die; Table 2 footnote "The TPU die is ≤ half the Haswell die size", Haswell 662 mm²; 65,536 8-bit MACs on 28 nm.
- [S9] Texas Instruments, SPRY344A white paper, https://www.ti.com/document-viewer/lit/html/SPRY344/GUID-A605292E-E4B2-4F65-8F64-F1C3D01D09C3 (read 2026-12-16): MMA with 4K 8-bit fixed multiply-accumulates per cycle beside a C71 DSP.

## Assumptions

- [A1] Area constants are cell area. NVDLA: a least-squares fit of area = a x MACs + b x KB + c over the seven 16 nm rows of [S1] gives a = 1030 µm² per MAC (the MAC with its share of NVDLA's sequencer, accumulation and post-processing), b = 1851 µm² per KB and c = 0.27 mm², every row within 0.13 mm²; the primer calls its figures synthesis area, so they are cell area. Systolic array: the TPU's matrix unit is at most a quarter of a die of at most 331 mm² [S8], so at most 0.25 x 331 mm² / 65,536 = 1263 µm² per MAC placed on 28 nm; NVDLA's own 28 nm to 16 nm ratio for the same configuration, 3.3 / 5.5 = 0.6 [S1], gives at most 758 µm² placed on 16 nm, and at the 75% standard-cell utilisation used throughout, 568 µm² of cell area. The TPU's MAC (8-bit multiply, partial sums flowing down the column, weights double-buffered) is the same structure as DP-06's; the figure is an upper bound because the die bound is.
- [A2] Fixed area: the S3 non-CNN leaves of 10.4 mm² [S2], 0.1 mm² of S5 safety and always-on logic (image-pipeline signature checkers, interconnect parity and timeout monitors, the always-on peripheral bus; ADASVISIONSOC-AP-ARCHITECTURE-SPEC), and for the candidates without an explicit engine budget 0.6 mm² of engine control (DMA, sequencer, lockstep comparators); estimates, Low confidence.
- [A3] Energy per useful operation: 766 mW ÷ (2048 MACs x 2 x 1 GHz) = 0.187 pJ at NVDLA's typical corner [S1], doubled for the lockstep copy (0.374 pJ) and multiplied by 1.25 for the worst-case corner of REQ-PWR-001: a supply 10% above nominal scales switching energy by 1.1² = 1.21, rounded up for the fast corner's larger short-circuit and glitch energy; 0.4675 pJ. The high-energy case adds 25% on top.
- [A4] SoC-side LPDDR4X controller and PHY energy 25 pJ per byte (about 3.1 pJ per bit); no source was read, Low confidence.
- [A5] Static power 1291 mW at 125 °C junction and fast-leakage silicon: the PPA budget's worst-case leaves for the CPUs, safety island, image pipeline and CSI-2, SRAM and interconnect, and peripherals (900 mW [S2]), 150 mW of the LPDDR4X leaf that does not scale with traffic, 200 mW of CNN-engine leakage for both lockstep copies, and the image pipeline's and CPUs' DRAM energy, 1.65 GB/s x 25 pJ/B = 41 mW; estimates, Low confidence.
- [A6] Utilisation = lowest mapping utilisation of the point's array over WL-01, WL-04's backbone and WL-10 (RUN-2c9dfdb0d9) x 0.45, rounded down to two decimals: DP-01 (64 x 32, the NVDLA atomic-C 64 x atomic-K 32 array) 0.8993 x 0.45 = 0.40; DP-02 and DP-06 (64 x 64) 0.8958 x 0.45 = 0.40; DP-03 (64 x 40) 0.81 x 0.45 = 0.36; DP-04 and DP-05 have no mapping model of their own dataflow and keep 0.40. Derate calibration: the TDA4VM's 26.8 G operations in 11.50 ms on 8 TOPS [S7] is 0.2913 of peak, and its 4,096-MAC matrix [S9] is a 64 x 64 array, mapping 0.9152, so 0.318; NVDLA's 269 frames/s x 8.178 G ÷ 4.096 TOPS [S1] is 0.5371, mapping 0.8993 on its 64 x 32 atomics, so 0.597; the mean 0.458 is taken as 0.45. The cycle-level simulation (SCALE-Sim or Timeloop) replaces the derate in S7.
- [A7] Sustained DRAM bandwidth 12.8 GB/s x 0.70 = 8.96 GB/s after refresh, bank conflicts and read-write turnaround [S3], less the image pipeline's 0.85 GB/s and the CPUs' 0.8 GB/s, which run concurrently with the engine [S2]: 7.31 GB/s for the engine; estimate.
- [A8] DP-04 scratchpads: (224 + 12 + 24) x 16 b = 520 B per PE [S5], taken as 0.5 KB; 6144 PEs of both copies x 0.5 KB = 3072 KB plus 2048 KB shared = 5120 KB. DP-05 PE buffers: Simba's 32 + 8 + 3 = 43 KiB per 64-MAC PE [S6] scaled to 8 + 4 + 3 = 15 KB; 96 PEs x 15 KB = 1440 KB plus 1024 KB shared = 2464 KB.
- [A9] CAND-02 engine parts outside the array, cell area: accumulator buffer of two banks x 256 positions x the array's columns x INT32 with (39,32) SECDED, single-port sub-banks (128 KiB x 1.22 x 1851 µm² = 0.29 mm² at 64 columns; 80 KiB, 0.18 mm² at 40); write-back requantisation and activation tables for both copies (0.2 mm² at 64 columns, 0.125 at 40); vector-DSP pair 0.3 mm² and its 64 KiB data and 32 KiB instruction memory with SECDED (96 x 1.125 x 1851 µm² = 0.2 mm²); DMA and scheduler 0.15, lockstep comparators and monitors 0.1, control 0.05 mm². DP-06 1.29 mm², DP-03 1.11 mm²; estimates, Low confidence.
- [A10] The S3 SRAM tree's 96 KiB of safety-island memory is the island's own TCM in the always-on domain, inside the island's area leaf [S2]; the shared SRAM of CAND-02 is the remaining 1952 KiB.
- [A11] Lockstep accounting: MACs = 2 x useful MACs and ops_per_mac = 1, so peak = useful MACs x 2 x clock; for example DP-06 is 2 x 4096 MACs, 4096 x 2 x 1 GHz = 8.192 TOPS.
- [A12] Constraint values: 25 x 0.85 = 21.25 mm² [S2], 2.5 x 0.9 = 2.25 W, 4 x 1.1 = 4.4 TOPS and 11 x 0.9 = 9.9 ms [S2] [S3], the requirement or leaf with the 10% G3 margin `kpi_margin_pct`, or the area tree's own 15%.
- [A13] REQ-PWR-001 is SoC power at the SoC's own supply pins, fed by the external PMIC; AVS-1 has no on-die voltage regulator, so the supply-referred power equals the sum of its rails and the regulator efficiency is 1, stated explicitly in `perf/arch.toml`.
- [A14] Die-estimate densities: SRAM macros placed at 90%, new standard-cell logic at 70%, the systolic array at the TPU's own placed density, 4% of the die for top-level channels; the S3 leaves are die shares already; estimates, Low confidence (ADASVISIONSOC-AP-PD-PLAN).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First draft from the first sweep (engine version 1, superseded): five design points for four candidates, DP-03 selected; sensitivity runs at utilisation 0.29 and 0.54 and at +25% energy |
| 0.2 | 2026-12-17 | performance-modeler | Rework after the G3 pre-review: engine version 3 (per-operator time); cell area with a TPU-anchored systolic array; worst-case-corner energy; DRAM bandwidth net of the image pipeline and CPUs; utilisation from the layer-level mapping (RUN-376a8c24c0) and a calibrated derate; new DP-06 (64 x 64) selected because DP-03 fails the WL-04 leaf per operator; die-area KPI retired for the PD die fit; four sensitivity cases (RUN-41d1f7d2ba) |
| 0.3 | 2026-12-17 | performance-modeler | Re-recorded RUN-376a8c24c0 as RUN-2c9dfdb0d9 after formatting the mapping script; results unchanged |
