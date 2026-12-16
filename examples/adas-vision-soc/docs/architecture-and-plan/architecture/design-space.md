# AVS-1 design-space exploration

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-DESIGN-SPACE | 0.1 | Draft | 2026-12-16 | performance-modeler |

The design points compared for the AVS-1 CNN engine, from `perf/arch.toml` and the sweep run RUN-9e0ecdda0d. The candidates of ADASVISIONSOC-AP-ARCHITECTURE-SELECTION map onto these points; the chief architect's choice is the single `Yes` row. The model is the production SoC on the 16 nm node of ADR-0002; the GF180MCU pilot tile runs only WL-12 and WL-13 and is sized by the PPA budget's pilot trees, not by this sweep.

## 1. Objective, constraints and technology

- Objective: maximise concurrent pipeline frames per second on WL-03 (`inferences_per_s`), because one camera's three networks at 30 frames/s are the first MRD need (REQ-PERF-001 to REQ-PERF-003) [S3].
- Constraints, each a requirement less the 10% G3 margin so that a feasible point can pass its KPI: die area at most 22.5 mm² (REQ-AREA-001, 25 mm²), WL-03 power at most 2.25 W (REQ-PWR-001, 2.5 W) and peak dense INT8 compute at least 4.4 TOPS (REQ-PERF-005, 4 TOPS) [S3] [A12].
- Lockstep: every candidate runs its CNN engine as two copies compared cycle by cycle (MRD differentiator; REQ-SAF-010; proven by the pilot on WL-13). `MACs` counts both copies and each MAC is credited one useful operation per cycle, so Peak (TOPS) counts only useful operations while Area pays for both copies [A11].
- Technology constants (`[tech]` in `perf/arch.toml`): 1030 µm² per MAC and 1851 µm² per KB of SRAM, fitted to the NVDLA 16 nm sizing table [S1] [A1]; 11.0 mm² of fixed area, the PPA budget's non-CNN, non-SRAM leaves of 10.4 mm² [S2] plus 0.6 mm² of engine control [A2]; 0.374 pJ per useful operation [S1] [A3]; 25 pJ per DRAM byte on the SoC side [A4]; 1250 mW of static power [S2] [A5]; sustained utilisation 0.40 [A6]; DRAM 8.96 GB/s sustained on LPDDR4X-3200 x32 [S3] [A7].

## 2. Design-point table

| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | other | 4096 | 1000 | 2048 | 8.96 | INT8 | 4.096 | 19.01 | 2.032 | No | RUN-9e0ecdda0d |
| DP-02 | other | 8192 | 1000 | 2048 | 8.96 | INT8 | 8.192 | 23.23 | 2.612 | No | RUN-9e0ecdda0d |
| DP-03 | weight-stationary | 5120 | 1000 | 2048 | 8.96 | INT8 | 5.12 | 20.06 | 2.227 | Yes | RUN-9e0ecdda0d |
| DP-04 | row-stationary | 6144 | 800 | 5120 | 8.96 | INT8 | 4.915 | 26.81 | 2.188 | No | RUN-9e0ecdda0d |
| DP-05 | weight-stationary | 6144 | 800 | 2464 | 8.96 | INT8 | 4.915 | 21.89 | 2.188 | No | RUN-9e0ecdda0d |

Power is the highest average power over the modelled workloads while the CNN engine runs (WL-10 sets it at DP-03); area is MACs and SRAM at the `[tech]` densities plus the fixed area. Feasible in RUN-9e0ecdda0d: DP-03 and DP-05.

## 3. Comparison

- DP-01 (CAND-01 at the S3 sizing: NVDLA-style atomic-C 64 x atomic-K 32, in lockstep): 4.096 TOPS (RUN-9e0ecdda0d) misses the 4.4 TOPS constraint, so REQ-PERF-005 would pass with 2.4% margin; at the low utilisation it delivers 27.08 frames/s on WL-03 (RUN-7175b0eb79), below REQ-PERF-001.
- DP-02 (CAND-01 at the next NVDLA atomic size, atomic-K 64): 55.49 frames/s on WL-03, memory-bound (RUN-9e0ecdda0d), but 23.23 mm² and 2.384 W on WL-03 break the area and power constraints: the doubled array buys little because WL-03 hits the 8.96 GB/s DRAM roof (ADASVISIONSOC-AP-ROOFLINE).
- DP-03 (CAND-02: weight-stationary 64 x 40 systolic array with a vector DSP): 46.68 frames/s and 21.42 ms on WL-03, 20.06 mm², 2.204 W on WL-03 (RUN-9e0ecdda0d); the only point that keeps every constraint and still meets REQ-PERF-001 with more than 10% margin at the low utilisation (33.85 frames/s, RUN-7175b0eb79). It is the objective's best feasible point and the chief architect's selection (ADR-0006).
- DP-04 (CAND-03: row-stationary array of 3072 PEs): 44.82 frames/s (RUN-9e0ecdda0d), but the per-PE scratchpads of both lockstep copies add 3072 KB of SRAM [A8], so the die reaches 26.81 mm², above REQ-AREA-001 itself.
- DP-05 (CAND-04: multi-core weight-stationary tiles in lockstep pairs): feasible at 21.89 mm² and 2.166 W on WL-03 with 44.82 frames/s (RUN-9e0ecdda0d), but only 32.49 frames/s at the low utilisation (RUN-7175b0eb79), 8.3% above REQ-PERF-001, and 12.4% area margin against 19.7% for DP-03.
- The model cannot tell the dataflows apart except through MACs, clock and SRAM: utilisation, area per MAC and energy per operation are single `[tech]` values. The selection scores the dataflow-specific differences (energy, non-GEMM coverage, toolchain, lockstep fit) from the survey's evidence (ADASVISIONSOC-AP-SOTA-SURVEY).

## 4. Sensitivity

| Case | Changed constant | Sweep run | KPI run at DP-03 | Result at DP-03 |
| --- | --- | --- | --- | --- |
| Low utilisation | utilization 0.29, the TDA4VM's YOLOX-S-lite level [A6] | RUN-7175b0eb79 | RUN-a60d8dc259 | WL-03 33.85 frames/s and 29.55 ms pass with 12.8% and 40.9% margin; the WL-01 and WL-04 latency leaves fail (18.05 ms against 17 ms, 11.23 ms against 11 ms); DP-03 stays the best feasible point |
| High utilisation | utilization 0.54, the NVDLA ResNet-50 level [S1] [A6] | RUN-e96a50725b | RUN-2de62b09d9 | WL-03 becomes memory-bound at 55.49 frames/s on every point; power while the engine runs rises to 2.384 W, 4.6% margin, because the same energy is spent in less time; no point meets the 2.25 W constraint |
| High energy | energy per operation +25% and static power +10% [A3] [A5] | RUN-cadb3c7be6 | RUN-02f6d303da | WL-03 power 2.521 W fails REQ-PWR-001 by 0.8%; frame rates are unchanged |

- The choice of DP-03 holds against utilisation: it is the best feasible point at 0.29 and 0.40, and at 0.54 every point is limited by DRAM bandwidth.
- Worst-case power is the binding margin. The KPI uses the engine's busy-time average power, an upper bound: at the required 30 frames/s the frame-average power is (47.22 mJ − 1.25 W x 21.42 ms) x 30 + 1.25 W = 1.86 W (RUN-9e0ecdda0d, WL-03 energy and latency) [A5], 25.6% under REQ-PWR-001. RISK-017 tracks the energy-per-operation assumption.

## Sources

- [S1] NVIDIA, "NVDLA Primer", https://nvdla.org/primer.html (read 2026-12-16; download refused by the session proxy): sizing table at 1 GHz, INT8 ResNet-50: 2048, 1024, 512, 256, 128, 64 and 32 MACs with 512, 256, 256, 256, 256, 128 and 128 KB of convolution buffer in 3.3, 1.8, 1.4, 1.0, 0.84, 0.55 and 0.51 mm² at 16 nm; 2048 MACs: 269 frames/s, 766 mW peak and 291 mW average at 16 nm.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET): production area leaves CPUs 1.5, safety island 0.6, image pipeline 1.5, LPDDR4X 2.5, CSI-2 0.6, peripherals 1.2, IO, clocking and test 2.5 mm² (10.4 mm² together); worst-case power leaves CPUs 300, safety island 60, image pipeline and CSI-2 250, LPDDR4X 350, SRAM and interconnect 150, peripherals 140 mW.
- [S3] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): REQ-PERF-001 to REQ-PERF-005, REQ-PWR-001 (2500 mW), REQ-AREA-001 (25 mm²), REQ-MEM-001 (LPDDR4X 3200 MT/s x32, 12.8 GB/s).
- [S4] Texas Instruments, TDA4VM-Q1 product page, https://www.ti.com/product/TDA4VM-Q1 (read 2026-12-16): MMA up to 8 TOPS at 1.0 GHz on 16-nm FinFET.
- [S5] Y.-H. Chen et al., Eyeriss, IEEE JSSC, https://eems.mit.edu/wp-content/uploads/2016/11/eyeriss_jssc_2017.pdf (read 2026-12-16): PE scratchpads of 224 x 16 b (filter), 12 x 16 b (ifmap) and 24 x 16 b (psum).
- [S6] Y. S. Shao et al., Simba, MICRO 2019, https://research.nvidia.com/sites/default/files/pubs/2019-10_Simba%3A-Scaling-Deep-Learning/shao2019-micro.pdf (read 2026-12-16): per PE 32 KiB weight, 8 KiB input and 3 KiB accumulation buffers, 64 MACs per PE (Table 2).
- [S7] Project file `docs/product-research/concept/workload-catalogue.md` (ADASVISIONSOC-PR-WORKLOAD-CATALOGUE): YOLOX-S-lite at 640 x 640 in 11.50 ms on the 8 TOPS TDA4VM (sizing check).

## Assumptions

- [A1] Area constants: a least-squares fit of area = a x MACs + b x KB + c over the seven rows of [S1] gives a = 1030 µm² per MAC (the MAC with its share of the NVDLA datapath and post-processing), b = 1851 µm² per KB and c = 0.27 mm², with every row within 0.13 mm² of the table. The per-KB value comes from a banked convolution buffer and is conservative for single-port SRAM macros; the typical-corner area is used at the 125 °C worst case.
- [A2] Engine control area 0.6 mm² that does not scale with MACs: DMA, sequencer, lockstep comparators and the vector or post-processing unit; estimate, Low confidence, to be replaced by S5 block budgets.
- [A3] Energy per useful operation: 766 mW ÷ (2048 MACs x 2 x 1 GHz) = 0.187 pJ [S1], doubled for the lockstep copy = 0.374 pJ; a typical-corner figure used at the worst case, so the high-energy case adds 25%.
- [A4] SoC-side LPDDR4X controller and PHY energy 25 pJ per byte (about 3.1 pJ per bit); no source was read in this run, Low confidence.
- [A5] Static power 1250 mW: the PPA budget's worst-case leaves for the CPUs, safety island, image pipeline and CSI-2, SRAM and interconnect, and peripherals (900 mW [S2]), 150 mW of the LPDDR4X leaf that does not scale with traffic, and 200 mW of CNN-engine leakage for both lockstep copies at 125 °C junction; estimates, Low confidence.
- [A6] Sustained utilisation 0.40: the sizing assumption behind REQ-PERF-008 [S3], between the TDA4VM's derived 29% on YOLOX-S-lite (26.8 G ÷ 11.50 ms ÷ 8 TOPS) [S7] and NVDLA's derived 54% on ResNet-50 (269 x 8.18 G ÷ 4.096 TOPS) [S1]; to be replaced by a cycle-level simulation before G4.
- [A7] Sustained DRAM bandwidth 12.8 GB/s x 0.70 = 8.96 GB/s after refresh, bank conflicts and read-write turnaround [S3]; estimate.
- [A8] DP-04 scratchpads: (224 + 12 + 24) x 16 b = 520 B per PE [S5], taken as 0.5 KB; 6144 PEs of both copies x 0.5 KB = 3072 KB plus 2048 KB shared = 5120 KB.
- [A9] DP-05 PE buffers: Simba's 32 + 8 + 3 = 43 KiB per 64-MAC PE [S6] scaled to 8 + 4 + 3 = 15 KB for these smaller layers; 96 PEs x 15 KB = 1440 KB plus 1024 KB shared = 2464 KB.
- [A10] Clocks: 1000 MHz from the TDA4VM's 16 nm matrix accelerator [S4] for the array candidates; 800 MHz for the row-stationary and multi-core candidates, whose PE-local SRAM reads set a longer cycle; estimates.
- [A11] Lockstep accounting: MACs = 2 x useful MACs and ops_per_mac = 1, so peak = useful MACs x 2 x clock; for example DP-03 is 2 x 2560 MACs, 2560 x 2 x 1 GHz = 5.12 TOPS.
- [A12] Constraint values: 25 x 0.9 = 22.5 mm², 2.5 x 0.9 = 2.25 W and 4 x 1.1 = 4.4 TOPS, the requirement values with the 10% G3 margin `kpi_margin_pct` [S3].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First draft from RUN-9e0ecdda0d: five design points for four candidates, DP-03 selected; sensitivity runs at utilisation 0.29 and 0.54 and at +25% energy |
