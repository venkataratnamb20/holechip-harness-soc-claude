# edge-llm-m2 roofline analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-ROOFLINE | 0.2 | Draft | 2026-12-17 | performance-modeler |

> Where each workload phase sits against each design point's compute roof and memory-bandwidth roof, pasted from the sweep RUN-3055ae71f6 of `npu-perf sweep` (engine version 3).

## 1. Method

- Attainable throughput is the lower of two roofs: the compute roof (peak GOPS times the utilisation of `perf/arch.toml`, 0.6 in RUN-3055ae71f6, 0.5 for DP-03) and the memory roof (operational intensity times the sustained DRAM bandwidth, 23.87 GB/s in RUN-3055ae71f6) [S1].
- The table is the phase roofline on the array's base rate, INT8 x INT8, 10,240 GOPS at every point (RUN-3055ae71f6). The ridge is the compute roof divided by the bandwidth: about 257 operations per byte at DP-01, DP-02 and DP-04, and 214 at DP-03 [A1]. A phase below its ridge is memory-bound.
- Engine version 3 times every operator at its own roof and adds them (`EDGELLMM2-AP-DESIGN-SPACE`): the projections and FFN of the language models run at the W4A8 rate, 20,480 GOPS, whose ridge is about 515 operations per byte [A1]; attention and the LM head at the INT8 rate; softmax, norms, activations and RoPE on the 256-GOPS nonlinear engine. The metrics of each phase (time to first token, tokens/s, power) come from that per-operator time, so a prefill phase can reach more than the INT8 roof in this table: WL-02 prefill attains an effective 11,134 GOPS at DP-02 against 6,144 here (RUN-3055ae71f6).
- Intensities are the `total` rows of `EDGELLMM2-AP-WORKLOAD-ANALYSIS` (RUN-eba433fee0); peaks and bandwidths are the Design-point rows of `EDGELLMM2-AP-DESIGN-SPACE`.

## 2. Roofline table

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | WL-01 | prefill | 10240 | 23.87 | 3055 | 6144 | compute | RUN-3055ae71f6 |
| DP-01 | WL-01 | decode | 10240 | 23.87 | 3.488 | 83.26 | memory | RUN-3055ae71f6 |
| DP-01 | WL-02 | prefill | 10240 | 23.87 | 3055 | 6144 | compute | RUN-3055ae71f6 |
| DP-01 | WL-02 | decode | 10240 | 23.87 | 3.488 | 83.26 | memory | RUN-3055ae71f6 |
| DP-01 | WL-08 | prefill | 10240 | 23.87 | 11670 | 6144 | compute | RUN-3055ae71f6 |
| DP-01 | WL-08 | decode | 10240 | 23.87 | 3.684 | 87.94 | memory | RUN-3055ae71f6 |
| DP-01 | WL-10 | prefill | 10240 | 23.87 | 3055 | 6144 | compute | RUN-3055ae71f6 |
| DP-01 | WL-10 | decode | 10240 | 23.87 | 3.488 | 83.26 | memory | RUN-3055ae71f6 |
| DP-01 | WL-04 | prefill | 10240 | 23.87 | 2591 | 6144 | compute | RUN-3055ae71f6 |
| DP-01 | WL-04 | decode | 10240 | 23.87 | 3.288 | 78.48 | memory | RUN-3055ae71f6 |
| DP-01 | WL-05 | prefill | 10240 | 23.87 | 2591 | 6144 | compute | RUN-3055ae71f6 |
| DP-01 | WL-05 | decode | 10240 | 23.87 | 3.288 | 78.48 | memory | RUN-3055ae71f6 |
| DP-01 | WL-11 | single | 10240 | 23.87 | 680.3 | 6144 | compute | RUN-3055ae71f6 |
| DP-01 | WL-13 | single | 10240 | 23.87 | 510 | 6144 | compute | RUN-3055ae71f6 |
| DP-01 | WL-14 | single | 10240 | 23.87 | 320.3 | 6144 | compute | RUN-3055ae71f6 |
| DP-01 | WL-16 | single | 10240 | 23.87 | 680.3 | 6144 | compute | RUN-3055ae71f6 |
| DP-02 | WL-01 | prefill | 10240 | 23.87 | 3055 | 6144 | compute | RUN-3055ae71f6 |
| DP-02 | WL-01 | decode | 10240 | 23.87 | 3.488 | 83.26 | memory | RUN-3055ae71f6 |
| DP-02 | WL-02 | prefill | 10240 | 23.87 | 3055 | 6144 | compute | RUN-3055ae71f6 |
| DP-02 | WL-02 | decode | 10240 | 23.87 | 3.488 | 83.26 | memory | RUN-3055ae71f6 |
| DP-02 | WL-08 | prefill | 10240 | 23.87 | 11670 | 6144 | compute | RUN-3055ae71f6 |
| DP-02 | WL-08 | decode | 10240 | 23.87 | 3.684 | 87.94 | memory | RUN-3055ae71f6 |
| DP-02 | WL-10 | prefill | 10240 | 23.87 | 3055 | 6144 | compute | RUN-3055ae71f6 |
| DP-02 | WL-10 | decode | 10240 | 23.87 | 3.488 | 83.26 | memory | RUN-3055ae71f6 |
| DP-02 | WL-04 | prefill | 10240 | 23.87 | 2591 | 6144 | compute | RUN-3055ae71f6 |
| DP-02 | WL-04 | decode | 10240 | 23.87 | 3.288 | 78.48 | memory | RUN-3055ae71f6 |
| DP-02 | WL-05 | prefill | 10240 | 23.87 | 2591 | 6144 | compute | RUN-3055ae71f6 |
| DP-02 | WL-05 | decode | 10240 | 23.87 | 3.288 | 78.48 | memory | RUN-3055ae71f6 |
| DP-02 | WL-11 | single | 10240 | 23.87 | 680.3 | 6144 | compute | RUN-3055ae71f6 |
| DP-02 | WL-13 | single | 10240 | 23.87 | 510 | 6144 | compute | RUN-3055ae71f6 |
| DP-02 | WL-14 | single | 10240 | 23.87 | 320.3 | 6144 | compute | RUN-3055ae71f6 |
| DP-02 | WL-16 | single | 10240 | 23.87 | 680.3 | 6144 | compute | RUN-3055ae71f6 |
| DP-03 | WL-01 | prefill | 10240 | 23.87 | 3055 | 5120 | compute | RUN-3055ae71f6 |
| DP-03 | WL-01 | decode | 10240 | 23.87 | 3.488 | 83.26 | memory | RUN-3055ae71f6 |
| DP-03 | WL-02 | prefill | 10240 | 23.87 | 3055 | 5120 | compute | RUN-3055ae71f6 |
| DP-03 | WL-02 | decode | 10240 | 23.87 | 3.488 | 83.26 | memory | RUN-3055ae71f6 |
| DP-03 | WL-08 | prefill | 10240 | 23.87 | 11670 | 5120 | compute | RUN-3055ae71f6 |
| DP-03 | WL-08 | decode | 10240 | 23.87 | 3.684 | 87.94 | memory | RUN-3055ae71f6 |
| DP-03 | WL-10 | prefill | 10240 | 23.87 | 3055 | 5120 | compute | RUN-3055ae71f6 |
| DP-03 | WL-10 | decode | 10240 | 23.87 | 3.488 | 83.26 | memory | RUN-3055ae71f6 |
| DP-03 | WL-04 | prefill | 10240 | 23.87 | 2591 | 5120 | compute | RUN-3055ae71f6 |
| DP-03 | WL-04 | decode | 10240 | 23.87 | 3.288 | 78.48 | memory | RUN-3055ae71f6 |
| DP-03 | WL-05 | prefill | 10240 | 23.87 | 2591 | 5120 | compute | RUN-3055ae71f6 |
| DP-03 | WL-05 | decode | 10240 | 23.87 | 3.288 | 78.48 | memory | RUN-3055ae71f6 |
| DP-03 | WL-11 | single | 10240 | 23.87 | 680.3 | 5120 | compute | RUN-3055ae71f6 |
| DP-03 | WL-13 | single | 10240 | 23.87 | 510 | 5120 | compute | RUN-3055ae71f6 |
| DP-03 | WL-14 | single | 10240 | 23.87 | 320.3 | 5120 | compute | RUN-3055ae71f6 |
| DP-03 | WL-16 | single | 10240 | 23.87 | 680.3 | 5120 | compute | RUN-3055ae71f6 |
| DP-04 | WL-01 | prefill | 10240 | 23.87 | 3055 | 6144 | compute | RUN-3055ae71f6 |
| DP-04 | WL-01 | decode | 10240 | 23.87 | 3.488 | 83.26 | memory | RUN-3055ae71f6 |
| DP-04 | WL-02 | prefill | 10240 | 23.87 | 3055 | 6144 | compute | RUN-3055ae71f6 |
| DP-04 | WL-02 | decode | 10240 | 23.87 | 3.488 | 83.26 | memory | RUN-3055ae71f6 |
| DP-04 | WL-08 | prefill | 10240 | 23.87 | 11670 | 6144 | compute | RUN-3055ae71f6 |
| DP-04 | WL-08 | decode | 10240 | 23.87 | 3.684 | 87.94 | memory | RUN-3055ae71f6 |
| DP-04 | WL-10 | prefill | 10240 | 23.87 | 3055 | 6144 | compute | RUN-3055ae71f6 |
| DP-04 | WL-10 | decode | 10240 | 23.87 | 3.488 | 83.26 | memory | RUN-3055ae71f6 |
| DP-04 | WL-04 | prefill | 10240 | 23.87 | 2591 | 6144 | compute | RUN-3055ae71f6 |
| DP-04 | WL-04 | decode | 10240 | 23.87 | 3.288 | 78.48 | memory | RUN-3055ae71f6 |
| DP-04 | WL-05 | prefill | 10240 | 23.87 | 2591 | 6144 | compute | RUN-3055ae71f6 |
| DP-04 | WL-05 | decode | 10240 | 23.87 | 3.288 | 78.48 | memory | RUN-3055ae71f6 |
| DP-04 | WL-11 | single | 10240 | 23.87 | 680.3 | 6144 | compute | RUN-3055ae71f6 |
| DP-04 | WL-13 | single | 10240 | 23.87 | 510 | 6144 | compute | RUN-3055ae71f6 |
| DP-04 | WL-14 | single | 10240 | 23.87 | 320.3 | 6144 | compute | RUN-3055ae71f6 |
| DP-04 | WL-16 | single | 10240 | 23.87 | 680.3 | 6144 | compute | RUN-3055ae71f6 |

## 3. Roofline chart

Effective GOPS on WL-02 prefill and WL-01 decode per design point, from the per-operator phase time (RUN-3055ae71f6):

```mermaid
xychart-beta
  title "Effective GOPS per design point (RUN-3055ae71f6)"
  x-axis ["DP-01", "DP-02", "DP-03", "DP-04"]
  y-axis "GOPS" 0 --> 12000
  bar [11134, 11134, 9010, 5929]
  line [83.23, 83.23, 83.19, 83.23]
```

Bars: WL-02 prefill (compute-bound; DP-04 has no W4A8 rate). Line: WL-01 decode (memory-bound), the same at every point.

## 4. Findings

- **Decode is memory-bound on every point.** WL-01 decode attains 83.26 GOPS at an intensity of 3.488 operations per byte at every design point (RUN-3055ae71f6), about a seventieth of the INT8 ridge. More MACs or a faster rate change nothing for it; only more sustained bandwidth or fewer bytes per token would (TECH-04 of `EDGELLMM2-AP-SOTA-SURVEY`).
- **Prefill and vision are compute-bound.** WL-02 prefill at 3055 operations per byte and WL-11 at 680.3 sit above every ridge (RUN-3055ae71f6): the array's rate and its utilisation set time to first token and frames per second. The W4A8 rate nearly halves WL-02's time to first token (535.2 against 1005 ms at DP-04, `EDGELLMM2-AP-DESIGN-SPACE`).
- **ResNet50 is closest to the ridge.** WL-14 at 320.3 operations per byte sits 25 % above the INT8 ridge of 257 [A1] (RUN-3055ae71f6); keeping its 25.6 MB of weights resident across a batch would move it further clear [S2].
- **Survey check.** TPU v1's ridge is about 1350 operations per byte with 34 GB/s of weight bandwidth [S3]: its array is far larger for the same bandwidth class, and four of its six workloads were memory-bound [S3]. DP-02's ridge of 257 (515 at W4A8) [A1] keeps prefill and vision compute-bound without stranding MACs.

## Sources

- [S1] S. Williams, A. Waterman and D. Patterson, "Roofline: an insightful visual performance model for multicore architectures", Communications of the ACM 52(4), 2009, https://doi.org/10.1145/1498765.1498785.
- [S2] Project file `docs/product-research/concept/workload-catalogue.md`, document EDGELLMM2-PR-WORKLOAD-CATALOGUE (frozen at G2): ResNet50-v1.5 with 25.6M parameters.
- [S3] N. P. Jouppi et al., "In-datacenter performance analysis of a tensor processing unit", ISCA 2017, arXiv 1704.04760, https://arxiv.org/pdf/1704.04760 (ridge about 1350 operations per byte; 34 GB/s; four of six applications memory-bound), read 2026-12-16.

## Assumptions

- [A1] Ridge = peak × utilisation ÷ 23.87 GB/s from the run's values: 10240 × 0.6 ÷ 23.87 ≈ 257 (DP-01, DP-02, DP-04); 10240 × 0.5 ÷ 23.87 ≈ 214 (DP-03); 20480 × 0.6 ÷ 23.87 ≈ 515 operations per byte at the W4A8 rate (RUN-3055ae71f6). Effective GOPS in the chart = phase GOP ÷ phase time, the run's `effective_gops`.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First roofline of the four design points (engine version 1 sweep, superseded) |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 (RUN-3055ae71f6): every point at 5,120 MACs; W4A8 and INT8 roofs, per-operator effective throughput |
