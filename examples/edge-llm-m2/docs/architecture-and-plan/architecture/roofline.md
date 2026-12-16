# edge-llm-m2 roofline analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-ROOFLINE | 0.1 | Draft | 2026-12-16 | performance-modeler |

> Where each workload phase sits against each design point's compute roof and memory-bandwidth roof, pasted from the sweep RUN-ef4038c86f of `npu-perf sweep`.

## 1. Method

- Attainable throughput is the lower of two roofs: the compute roof (peak GOPS times the utilisation of `perf/arch.toml`, 0.6 in RUN-ef4038c86f) and the memory roof (operational intensity times the sustained DRAM bandwidth, 23.87 GB/s in RUN-ef4038c86f) [S1].
- The ridge is the compute roof divided by the bandwidth: about 412 operations per byte at DP-01, 309 at DP-02 and DP-03, and 257 at DP-04 [A1]. A phase below its ridge is memory-bound.
- Intensities are the `total` rows of `EDGELLMM2-AP-WORKLOAD-ANALYSIS` (RUN-a8a9ff5eb3); peaks and bandwidths are the Design-point rows of `EDGELLMM2-AP-DESIGN-SPACE`.

## 2. Roofline table

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | WL-01 | prefill | 16380 | 23.87 | 2414 | 9830 | compute | RUN-ef4038c86f |
| DP-01 | WL-01 | decode | 16380 | 23.87 | 2.758 | 65.84 | memory | RUN-ef4038c86f |
| DP-01 | WL-02 | prefill | 16380 | 23.87 | 2414 | 9830 | compute | RUN-ef4038c86f |
| DP-01 | WL-02 | decode | 16380 | 23.87 | 2.758 | 65.84 | memory | RUN-ef4038c86f |
| DP-01 | WL-08 | prefill | 16380 | 23.87 | 9372 | 9830 | compute | RUN-ef4038c86f |
| DP-01 | WL-08 | decode | 16380 | 23.87 | 2.961 | 70.67 | memory | RUN-ef4038c86f |
| DP-01 | WL-10 | prefill | 16380 | 23.87 | 2414 | 9830 | compute | RUN-ef4038c86f |
| DP-01 | WL-10 | decode | 16380 | 23.87 | 2.758 | 65.84 | memory | RUN-ef4038c86f |
| DP-01 | WL-04 | prefill | 16380 | 23.87 | 1881 | 9830 | compute | RUN-ef4038c86f |
| DP-01 | WL-04 | decode | 16380 | 23.87 | 2.388 | 56.99 | memory | RUN-ef4038c86f |
| DP-01 | WL-05 | prefill | 16380 | 23.87 | 1881 | 9830 | compute | RUN-ef4038c86f |
| DP-01 | WL-05 | decode | 16380 | 23.87 | 2.388 | 56.99 | memory | RUN-ef4038c86f |
| DP-01 | WL-11 | single | 16380 | 23.87 | 680.3 | 9830 | compute | RUN-ef4038c86f |
| DP-01 | WL-13 | single | 16380 | 23.87 | 510 | 9830 | compute | RUN-ef4038c86f |
| DP-01 | WL-14 | single | 16380 | 23.87 | 320.3 | 7646 | memory | RUN-ef4038c86f |
| DP-01 | WL-16 | single | 16380 | 23.87 | 680.3 | 9830 | compute | RUN-ef4038c86f |
| DP-02 | WL-01 | prefill | 12290 | 23.87 | 2414 | 7373 | compute | RUN-ef4038c86f |
| DP-02 | WL-01 | decode | 12290 | 23.87 | 2.758 | 65.84 | memory | RUN-ef4038c86f |
| DP-02 | WL-02 | prefill | 12290 | 23.87 | 2414 | 7373 | compute | RUN-ef4038c86f |
| DP-02 | WL-02 | decode | 12290 | 23.87 | 2.758 | 65.84 | memory | RUN-ef4038c86f |
| DP-02 | WL-08 | prefill | 12290 | 23.87 | 9372 | 7373 | compute | RUN-ef4038c86f |
| DP-02 | WL-08 | decode | 12290 | 23.87 | 2.961 | 70.67 | memory | RUN-ef4038c86f |
| DP-02 | WL-10 | prefill | 12290 | 23.87 | 2414 | 7373 | compute | RUN-ef4038c86f |
| DP-02 | WL-10 | decode | 12290 | 23.87 | 2.758 | 65.84 | memory | RUN-ef4038c86f |
| DP-02 | WL-04 | prefill | 12290 | 23.87 | 1881 | 7373 | compute | RUN-ef4038c86f |
| DP-02 | WL-04 | decode | 12290 | 23.87 | 2.388 | 56.99 | memory | RUN-ef4038c86f |
| DP-02 | WL-05 | prefill | 12290 | 23.87 | 1881 | 7373 | compute | RUN-ef4038c86f |
| DP-02 | WL-05 | decode | 12290 | 23.87 | 2.388 | 56.99 | memory | RUN-ef4038c86f |
| DP-02 | WL-11 | single | 12290 | 23.87 | 680.3 | 7373 | compute | RUN-ef4038c86f |
| DP-02 | WL-13 | single | 12290 | 23.87 | 510 | 7373 | compute | RUN-ef4038c86f |
| DP-02 | WL-14 | single | 12290 | 23.87 | 320.3 | 7373 | compute | RUN-ef4038c86f |
| DP-02 | WL-16 | single | 12290 | 23.87 | 680.3 | 7373 | compute | RUN-ef4038c86f |
| DP-03 | WL-01 | prefill | 12290 | 23.87 | 2414 | 7373 | compute | RUN-ef4038c86f |
| DP-03 | WL-01 | decode | 12290 | 23.87 | 2.758 | 65.84 | memory | RUN-ef4038c86f |
| DP-03 | WL-02 | prefill | 12290 | 23.87 | 2414 | 7373 | compute | RUN-ef4038c86f |
| DP-03 | WL-02 | decode | 12290 | 23.87 | 2.758 | 65.84 | memory | RUN-ef4038c86f |
| DP-03 | WL-08 | prefill | 12290 | 23.87 | 9372 | 7373 | compute | RUN-ef4038c86f |
| DP-03 | WL-08 | decode | 12290 | 23.87 | 2.961 | 70.67 | memory | RUN-ef4038c86f |
| DP-03 | WL-10 | prefill | 12290 | 23.87 | 2414 | 7373 | compute | RUN-ef4038c86f |
| DP-03 | WL-10 | decode | 12290 | 23.87 | 2.758 | 65.84 | memory | RUN-ef4038c86f |
| DP-03 | WL-04 | prefill | 12290 | 23.87 | 1881 | 7373 | compute | RUN-ef4038c86f |
| DP-03 | WL-04 | decode | 12290 | 23.87 | 2.388 | 56.99 | memory | RUN-ef4038c86f |
| DP-03 | WL-05 | prefill | 12290 | 23.87 | 1881 | 7373 | compute | RUN-ef4038c86f |
| DP-03 | WL-05 | decode | 12290 | 23.87 | 2.388 | 56.99 | memory | RUN-ef4038c86f |
| DP-03 | WL-11 | single | 12290 | 23.87 | 680.3 | 7373 | compute | RUN-ef4038c86f |
| DP-03 | WL-13 | single | 12290 | 23.87 | 510 | 7373 | compute | RUN-ef4038c86f |
| DP-03 | WL-14 | single | 12290 | 23.87 | 320.3 | 7373 | compute | RUN-ef4038c86f |
| DP-03 | WL-16 | single | 12290 | 23.87 | 680.3 | 7373 | compute | RUN-ef4038c86f |
| DP-04 | WL-01 | prefill | 10240 | 23.87 | 2414 | 6144 | compute | RUN-ef4038c86f |
| DP-04 | WL-01 | decode | 10240 | 23.87 | 2.758 | 65.84 | memory | RUN-ef4038c86f |
| DP-04 | WL-02 | prefill | 10240 | 23.87 | 2414 | 6144 | compute | RUN-ef4038c86f |
| DP-04 | WL-02 | decode | 10240 | 23.87 | 2.758 | 65.84 | memory | RUN-ef4038c86f |
| DP-04 | WL-08 | prefill | 10240 | 23.87 | 9372 | 6144 | compute | RUN-ef4038c86f |
| DP-04 | WL-08 | decode | 10240 | 23.87 | 2.961 | 70.67 | memory | RUN-ef4038c86f |
| DP-04 | WL-10 | prefill | 10240 | 23.87 | 2414 | 6144 | compute | RUN-ef4038c86f |
| DP-04 | WL-10 | decode | 10240 | 23.87 | 2.758 | 65.84 | memory | RUN-ef4038c86f |
| DP-04 | WL-04 | prefill | 10240 | 23.87 | 1881 | 6144 | compute | RUN-ef4038c86f |
| DP-04 | WL-04 | decode | 10240 | 23.87 | 2.388 | 56.99 | memory | RUN-ef4038c86f |
| DP-04 | WL-05 | prefill | 10240 | 23.87 | 1881 | 6144 | compute | RUN-ef4038c86f |
| DP-04 | WL-05 | decode | 10240 | 23.87 | 2.388 | 56.99 | memory | RUN-ef4038c86f |
| DP-04 | WL-11 | single | 10240 | 23.87 | 680.3 | 6144 | compute | RUN-ef4038c86f |
| DP-04 | WL-13 | single | 10240 | 23.87 | 510 | 6144 | compute | RUN-ef4038c86f |
| DP-04 | WL-14 | single | 10240 | 23.87 | 320.3 | 6144 | compute | RUN-ef4038c86f |
| DP-04 | WL-16 | single | 10240 | 23.87 | 680.3 | 6144 | compute | RUN-ef4038c86f |

## 3. Roofline chart

Attainable GOPS on WL-01 decode and WL-02 prefill per design point (RUN-ef4038c86f):

```mermaid
xychart-beta
  title "Attainable GOPS per design point (RUN-ef4038c86f)"
  x-axis ["DP-01", "DP-02", "DP-03", "DP-04"]
  y-axis "GOPS" 0 --> 10000
  bar [9830, 7373, 7373, 6144]
  line [65.84, 65.84, 65.84, 65.84]
```

Bars: WL-02 prefill (compute-bound). Line: WL-01 decode (memory-bound), identical at every point.

## 4. Findings

- **Decode is memory-bound on every point.** WL-01 decode attains 65.84 GOPS at every design point, at an intensity of 2.758 operations per byte (RUN-ef4038c86f), about a hundredth of the ridge. Doubling MACs from DP-04 to DP-01 changes nothing for it; only more sustained bandwidth or fewer bytes per token would (TECH-04 of `EDGELLMM2-AP-SOTA-SURVEY`).
- **Prefill and vision are compute-bound.** WL-02 prefill at 2414 operations per byte and WL-11 at 680.3 sit above every ridge (RUN-ef4038c86f): the array size and its utilisation set time to first token and frames per second.
- **ResNet50 is closest to the ridge.** WL-14 at 320.3 operations per byte is just above DP-02's ridge of 309 [A1] (RUN-ef4038c86f); keeping its 25.6 MB of weights resident across a batch would move it well clear [S2].
- **Survey check.** TPU v1's ridge is about 1350 operations per byte with 34 GB/s of weight bandwidth [S3]: its array is far larger for the same bandwidth class, and four of its six workloads were memory-bound [S3]. DP-02's lower ridge of 309 [A1] keeps prefill and vision compute-bound without stranding MACs.

## Sources

- [S1] S. Williams, A. Waterman and D. Patterson, "Roofline: an insightful visual performance model for multicore architectures", Communications of the ACM 52(4), 2009, https://doi.org/10.1145/1498765.1498785.
- [S2] Project file `docs/product-research/concept/workload-catalogue.md`, document EDGELLMM2-PR-WORKLOAD-CATALOGUE (frozen at G2): ResNet50-v1.5 with 25.6M parameters.
- [S3] N. P. Jouppi et al., "In-datacenter performance analysis of a tensor processing unit", ISCA 2017, arXiv 1704.04760, https://arxiv.org/pdf/1704.04760 (ridge about 1350 operations per byte; 34 GB/s; four of six applications memory-bound), read 2026-12-16.

## Assumptions

- [A1] Ridge = peak × 0.6 ÷ 23.87 GB/s from the run's values: 16380 × 0.6 ÷ 23.87 ≈ 412; 12290 × 0.6 ÷ 23.87 ≈ 309; 10240 × 0.6 ÷ 23.87 ≈ 257 operations per byte (RUN-ef4038c86f).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First roofline of the four design points from RUN-ef4038c86f |
