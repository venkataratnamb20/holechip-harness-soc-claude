# AVS-1 roofline analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-ROOFLINE | 0.1 | Draft | 2026-12-16 | performance-modeler |

Where each workload sits against each design point's compute roof and LPDDR4X bandwidth roof, from the sweep run RUN-9e0ecdda0d. The workloads are single-phase vision workloads (ADASVISIONSOC-AP-WORKLOAD-ANALYSIS); there is no prefill or decode.

## 1. Method

- Attainable throughput is the lower of the compute roof (peak GOPS x the sustained utilisation) and the memory roof (intensity x DRAM bandwidth) [S1]. The run's utilisation is 0.40 (RUN-9e0ecdda0d) [A1].
- Intensities are the `total` rows of RUN-182a0807b9; peak and bandwidth come from ADASVISIONSOC-AP-DESIGN-SPACE. Peak counts useful operations only: every point runs its engine in lockstep.
- Ridge point = peak x utilisation ÷ DRAM bandwidth (RUN-9e0ecdda0d values): DP-01 1638 ÷ 8.96 = 182.8, DP-02 3277 ÷ 8.96 = 365.7, DP-03 2048 ÷ 8.96 = 228.6, DP-04 and DP-05 1966 ÷ 8.96 = 219.4 operations per byte.

## 2. Roofline table

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | WL-01 | single | 4096 | 8.96 | 600.4 | 1638 | compute | RUN-9e0ecdda0d |
| DP-01 | WL-04 | single | 4096 | 8.96 | 269.7 | 1638 | compute | RUN-9e0ecdda0d |
| DP-01 | WL-06 | single | 4096 | 8.96 | 13020 | 1638 | compute | RUN-9e0ecdda0d |
| DP-01 | WL-03 | single | 4096 | 8.96 | 271.7 | 1638 | compute | RUN-9e0ecdda0d |
| DP-01 | WL-10 | single | 4096 | 8.96 | 242.4 | 1638 | compute | RUN-9e0ecdda0d |
| DP-02 | WL-01 | single | 8192 | 8.96 | 600.4 | 3277 | compute | RUN-9e0ecdda0d |
| DP-02 | WL-04 | single | 8192 | 8.96 | 269.7 | 2417 | memory | RUN-9e0ecdda0d |
| DP-02 | WL-06 | single | 8192 | 8.96 | 13020 | 3277 | compute | RUN-9e0ecdda0d |
| DP-02 | WL-03 | single | 8192 | 8.96 | 271.7 | 2434 | memory | RUN-9e0ecdda0d |
| DP-02 | WL-10 | single | 8192 | 8.96 | 242.4 | 2172 | memory | RUN-9e0ecdda0d |
| DP-03 | WL-01 | single | 5120 | 8.96 | 600.4 | 2048 | compute | RUN-9e0ecdda0d |
| DP-03 | WL-04 | single | 5120 | 8.96 | 269.7 | 2048 | compute | RUN-9e0ecdda0d |
| DP-03 | WL-06 | single | 5120 | 8.96 | 13020 | 2048 | compute | RUN-9e0ecdda0d |
| DP-03 | WL-03 | single | 5120 | 8.96 | 271.7 | 2048 | compute | RUN-9e0ecdda0d |
| DP-03 | WL-10 | single | 5120 | 8.96 | 242.4 | 2048 | compute | RUN-9e0ecdda0d |
| DP-04 | WL-01 | single | 4915 | 8.96 | 600.4 | 1966 | compute | RUN-9e0ecdda0d |
| DP-04 | WL-04 | single | 4915 | 8.96 | 269.7 | 1966 | compute | RUN-9e0ecdda0d |
| DP-04 | WL-06 | single | 4915 | 8.96 | 13020 | 1966 | compute | RUN-9e0ecdda0d |
| DP-04 | WL-03 | single | 4915 | 8.96 | 271.7 | 1966 | compute | RUN-9e0ecdda0d |
| DP-04 | WL-10 | single | 4915 | 8.96 | 242.4 | 1966 | compute | RUN-9e0ecdda0d |
| DP-05 | WL-01 | single | 4915 | 8.96 | 600.4 | 1966 | compute | RUN-9e0ecdda0d |
| DP-05 | WL-04 | single | 4915 | 8.96 | 269.7 | 1966 | compute | RUN-9e0ecdda0d |
| DP-05 | WL-06 | single | 4915 | 8.96 | 13020 | 1966 | compute | RUN-9e0ecdda0d |
| DP-05 | WL-03 | single | 4915 | 8.96 | 271.7 | 1966 | compute | RUN-9e0ecdda0d |
| DP-05 | WL-10 | single | 4915 | 8.96 | 242.4 | 1966 | compute | RUN-9e0ecdda0d |

## 3. Roofline chart

```mermaid
xychart-beta
  title "WL-03 attainable GOPS per design point (RUN-9e0ecdda0d)"
  x-axis ["DP-01", "DP-02", "DP-03", "DP-04", "DP-05"]
  y-axis "GOPS" 0 --> 3500
  bar [1638, 2434, 2048, 1966, 1966]
```

## 4. Findings

- Every workload is compute-bound at DP-01, DP-03, DP-04 and DP-05 (RUN-9e0ecdda0d): their ridges (182.8 to 228.6 operations per byte) sit below the lowest workload intensity, WL-10 at 242.4. Their frame rates follow peak x utilisation, so the array size and its sustained utilisation set the KPIs.
- DP-02 doubles the array of DP-01 but WL-03, WL-04 and WL-10 hit the LPDDR4X roof: WL-03 attains 2434 GOPS against a 3277 GOPS compute roof (RUN-9e0ecdda0d). Above about 2.4 TOPS of sustained compute, more MACs buy nothing without fewer bytes per frame (weight compression, a pruned lane head, layer fusion) or more bandwidth, which REQ-MEM-001 fixes at one 32-bit LPDDR4X-3200 interface.
- The selected DP-03 keeps 18.8% headroom on WL-03 against its own memory roof: 271.7 x 8.96 = 2434 GOPS against 2048 attainable (RUN-9e0ecdda0d). The high-utilisation case (RUN-e96a50725b) moves every point onto the memory roof at 55.49 frames/s.
- The lane classification head is memory-bound on its own at 2.054 operations per byte (RUN-182a0807b9); inside WL-04 it is averaged with the backbone. A scheduler that overlaps the head's weight stream with backbone compute is needed to reach the averaged roof (ADASVISIONSOC-AP-ARCHITECTURE-SPEC, DMA prefetch).
- Sanity check against the survey: the TDA4VM's 8 TOPS on one 32-bit LPDDR4 at up to 4266 MT/s [S2] has a ridge near 8000 x 0.4 ÷ (17.1 x 0.7) ≈ 267 operations per byte [A2], the same order as DP-03's 228.6; its published 2.49 GB/s on YOLOX-S-lite at 30 frames/s [S3] is below the 4.84 GB/s of WL-03 because it runs one network and keeps more on chip.

## Sources

- [S1] S. Williams, A. Waterman and D. Patterson, "Roofline: an insightful visual performance model for multicore architectures", Communications of the ACM 52(4), 2009, https://doi.org/10.1145/1498765.1498785.
- [S2] Texas Instruments, TDA4VM-Q1 product page, https://www.ti.com/product/TDA4VM-Q1 (read 2026-12-16): MMA up to 8 TOPS; LPDDR4 up to 4266 MT/s, 32-bit data bus.
- [S3] Project file `docs/product-research/concept/workload-catalogue.md` (ADASVISIONSOC-PR-WORKLOAD-CATALOGUE), sizing check: the TDA4VM measured 2.49 GB/s of total DDR traffic for its YOLOX-S-lite demo at 30 frames/s.

## Assumptions

- [A1] Sustained utilisation 0.40 of peak on the CNN layers, the REQ-PERF-008 sizing assumption; the basis and the sensitivity runs are in ADASVISIONSOC-AP-DESIGN-SPACE (assumption A6 there).
- [A2] TDA4VM ridge for comparison only: 4266 MT/s x 4 bytes = 17.1 GB/s peak [S2], the same 0.40 utilisation and 0.70 DRAM efficiency as AVS-1.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First draft from RUN-9e0ecdda0d: 25 roofline rows, ridges, WL-03 chart, findings |
