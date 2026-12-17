# AVS-1 roofline analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-ROOFLINE | 0.2 | Draft | 2026-12-17 | performance-modeler |

Where each workload sits against each design point's compute roof and LPDDR4X bandwidth roof, from the sweep run RUN-41d1f7d2ba. The workloads are single-phase vision workloads (ADASVISIONSOC-AP-WORKLOAD-ANALYSIS); there is no prefill or decode.

## 1. Method

- Phase roofline: attainable throughput is the lower of the compute roof (peak GOPS x the point's utilisation) and the memory roof (intensity x DRAM bandwidth) [S1]. The utilisation is the point's own (ADASVISIONSOC-AP-DESIGN-SPACE, assumption A6): 0.40 at DP-01, DP-02, DP-04, DP-05 and DP-06, 0.36 at DP-03 (RUN-41d1f7d2ba).
- DRAM bandwidth is the 7.31 GB/s the engine gets after the image pipeline's and the CPUs' concurrent traffic [A1]. Intensities are the `total` rows of RUN-91badfb362.
- The phase roofline averages a phase's operators into one intensity, so it is an upper bound. The KPIs use the per-operator time of the current engine (RUN-41d1f7d2ba), each operator at its own roof and the operators summed; section 4 gives that cost, which the old phase-total model hid.
- Ridge point = peak x utilisation ÷ DRAM bandwidth (RUN-41d1f7d2ba values): DP-01 1638 ÷ 7.31 = 224.1, DP-02 and DP-06 3277 ÷ 7.31 = 448.3, DP-03 1843 ÷ 7.31 = 252.1, DP-04 and DP-05 1966 ÷ 7.31 = 269 operations per byte.

## 2. Roofline table

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | WL-01 | single | 4096 | 7.31 | 600.4 | 1638 | compute | RUN-41d1f7d2ba |
| DP-01 | WL-04 | single | 4096 | 7.31 | 269.7 | 1638 | compute | RUN-41d1f7d2ba |
| DP-01 | WL-06 | single | 4096 | 7.31 | 13020 | 1638 | compute | RUN-41d1f7d2ba |
| DP-01 | WL-03 | single | 4096 | 7.31 | 412 | 1638 | compute | RUN-41d1f7d2ba |
| DP-01 | WL-10 | single | 4096 | 7.31 | 242.4 | 1638 | compute | RUN-41d1f7d2ba |
| DP-02 | WL-01 | single | 8192 | 7.31 | 600.4 | 3277 | compute | RUN-41d1f7d2ba |
| DP-02 | WL-04 | single | 8192 | 7.31 | 269.7 | 1972 | memory | RUN-41d1f7d2ba |
| DP-02 | WL-06 | single | 8192 | 7.31 | 13020 | 3277 | compute | RUN-41d1f7d2ba |
| DP-02 | WL-03 | single | 8192 | 7.31 | 412 | 3012 | memory | RUN-41d1f7d2ba |
| DP-02 | WL-10 | single | 8192 | 7.31 | 242.4 | 1772 | memory | RUN-41d1f7d2ba |
| DP-03 | WL-01 | single | 5120 | 7.31 | 600.4 | 1843 | compute | RUN-41d1f7d2ba |
| DP-03 | WL-04 | single | 5120 | 7.31 | 269.7 | 1843 | compute | RUN-41d1f7d2ba |
| DP-03 | WL-06 | single | 5120 | 7.31 | 13020 | 1843 | compute | RUN-41d1f7d2ba |
| DP-03 | WL-03 | single | 5120 | 7.31 | 412 | 1843 | compute | RUN-41d1f7d2ba |
| DP-03 | WL-10 | single | 5120 | 7.31 | 242.4 | 1772 | memory | RUN-41d1f7d2ba |
| DP-04 | WL-01 | single | 4915 | 7.31 | 600.4 | 1966 | compute | RUN-41d1f7d2ba |
| DP-04 | WL-04 | single | 4915 | 7.31 | 269.7 | 1966 | compute | RUN-41d1f7d2ba |
| DP-04 | WL-06 | single | 4915 | 7.31 | 13020 | 1966 | compute | RUN-41d1f7d2ba |
| DP-04 | WL-03 | single | 4915 | 7.31 | 412 | 1966 | compute | RUN-41d1f7d2ba |
| DP-04 | WL-10 | single | 4915 | 7.31 | 242.4 | 1772 | memory | RUN-41d1f7d2ba |
| DP-05 | WL-01 | single | 4915 | 7.31 | 600.4 | 1966 | compute | RUN-41d1f7d2ba |
| DP-05 | WL-04 | single | 4915 | 7.31 | 269.7 | 1966 | compute | RUN-41d1f7d2ba |
| DP-05 | WL-06 | single | 4915 | 7.31 | 13020 | 1966 | compute | RUN-41d1f7d2ba |
| DP-05 | WL-03 | single | 4915 | 7.31 | 412 | 1966 | compute | RUN-41d1f7d2ba |
| DP-05 | WL-10 | single | 4915 | 7.31 | 242.4 | 1772 | memory | RUN-41d1f7d2ba |
| DP-06 | WL-01 | single | 8192 | 7.31 | 600.4 | 3277 | compute | RUN-41d1f7d2ba |
| DP-06 | WL-04 | single | 8192 | 7.31 | 269.7 | 1972 | memory | RUN-41d1f7d2ba |
| DP-06 | WL-06 | single | 8192 | 7.31 | 13020 | 3277 | compute | RUN-41d1f7d2ba |
| DP-06 | WL-03 | single | 8192 | 7.31 | 412 | 3012 | memory | RUN-41d1f7d2ba |
| DP-06 | WL-10 | single | 8192 | 7.31 | 242.4 | 1772 | memory | RUN-41d1f7d2ba |

## 3. Roofline chart

```mermaid
xychart-beta
  title "WL-03 at DP-06: phase roofline against per-operator effective GOPS (RUN-41d1f7d2ba)"
  x-axis ["Compute roof", "Phase attainable", "Per-operator effective"]
  y-axis "GOPS" 0 --> 3500
  bar [3277, 3012, 2447]
```

## 4. Per-operator cost at the selected point

| Workload | Operator | GOP | MB | Time at DP-06 (ms) | Bound |
| --- | --- | --- | --- | --- | --- |
| WL-01 | YOLOX-S network, 640 x 640 | 26.8 | 44.64 | 8.179 | compute |
| WL-04 | ResNet-18 backbone, 288 x 800 | 16.6 | 28.46 | 5.066 | compute |
| WL-04 | lane classification head | 0.06849 | 33.35 | 4.562 | memory |
| WL-06 | sign CNN, 10 crops (WL-03) | 0.4 | 0.03072 | 0.122 | compute |
| WL-10 | ResNet50-v1.5, 224 x 224 | 8.178 | 33.74 | 4.615 | memory |

All rows from RUN-41d1f7d2ba (GOP and MB from RUN-91badfb362). WL-04's effective throughput is 1731 GOPS against a phase roofline of 1972, and WL-03's 2447 GOPS against 3012 (RUN-41d1f7d2ba).

## 5. Findings

- The lane head is memory-bound at 2.054 operations per byte (RUN-91badfb362): its 33.35 MB of INT8 weights take 4.562 ms at 7.31 GB/s on every design point (RUN-41d1f7d2ba), half of WL-04's time at DP-06. The version-1 phase roofline averaged it into the backbone and showed WL-04 compute-bound; per operator it is the term no array size can shrink, which is why the WL-04 leaf of 11 ms forces a faster backbone (DP-06) instead of the 64 x 40 array (DP-03, 13.568 ms).
- The head's weights cannot be prefetched into the 512 KiB weight cache: they are 65 times its size. The DMA streams them through two 256 KiB halves of the cache, the array or the vector DSP consuming one half while the DMA fills the other, so the head runs at DRAM speed and its time is the memory term above (ADASVISIONSOC-AP-ISA, `DMA.STREAM`) [A2].
- WL-10 (ResNet50-v1.5 at batch 1) is memory-bound on every point at 7.31 GB/s (RUN-41d1f7d2ba): its 25.56 M weights per frame [S2] dominate. It still runs at 216.7 frames/s, 3.6 times REQ-PERF-006.
- WL-01 and the lane backbone are compute-bound at every point (intensities 600.4 and 583.3 above every ridge, RUN-91badfb362), so their time follows peak x utilisation: the array's size and its mapping set KPI-01, KPI-06 and the backbone half of KPI-07.
- Sanity check against the survey: the TDA4VM's 8 TOPS on one 32-bit LPDDR4 at up to 4266 MT/s [S3] has a ridge near 8000 x 0.4 ÷ (17.1 x 0.7) ≈ 267 operations per byte [A3], below DP-06's 448.3 because DP-06 has the same compute per byte of bandwidth as a part twice its DRAM speed would need.

## Sources

- [S1] S. Williams, A. Waterman and D. Patterson, "Roofline: an insightful visual performance model for multicore architectures", Communications of the ACM 52(4), 2009, https://doi.org/10.1145/1498765.1498785.
- [S2] PyTorch, torchvision `torchvision/models/resnet.py`, source pack `torchvision-resnet`, retrieved 2026-12-16: ResNet-50 25,557,032 parameters.
- [S3] Texas Instruments, TDA4VM-Q1 product page, https://www.ti.com/product/TDA4VM-Q1 (read 2026-12-16): MMA up to 8 TOPS; LPDDR4 up to 4266 MT/s, 32-bit data bus.

## Assumptions

- [A1] Engine bandwidth 7.31 GB/s: 12.8 GB/s x 0.70 sustained less 0.85 GB/s of image-pipeline and 0.8 GB/s of CPU traffic (ADASVISIONSOC-AP-DESIGN-SPACE, assumption A7).
- [A2] Weight streaming: two 256 KiB halves of the 512 KiB weight cache (ADASVISIONSOC-PR-PPA-BUDGET SRAM tree) are deep enough to cover the DMA's latency; each half holds 128 rows of the 2048-wide FC weights, consumed in about 36 µs at 7.31 GB/s.
- [A3] TDA4VM ridge for comparison only: 4266 MT/s x 4 bytes = 17.1 GB/s peak [S3], utilisation 0.4 and 0.70 DRAM efficiency as for AVS-1.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First draft from the first sweep (engine version 1, superseded): 25 roofline rows, ridges, WL-03 chart, findings |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 (RUN-41d1f7d2ba): 30 rows with DP-06, bandwidth net of the image pipeline and CPUs, per-operator cost of the lane head (4.562 ms memory-bound), the impossible 33 MB prefetch replaced by weight streaming |
