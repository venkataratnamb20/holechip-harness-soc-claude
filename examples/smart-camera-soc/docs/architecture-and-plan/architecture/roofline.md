# SCS-1 roofline analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-ROOFLINE | 0.3 | Draft | 2026-12-17 | performance-modeler |

Where each workload sits against the compute and memory roofs of each design point, from the production sweep RUN-e15112b943 and the pilot sweep RUN-9ecae4f30e.

## 1. Method

- Attainable throughput is the lower of two roofs: the compute roof (the main array's peak GOPS times the point's utilisation) and the memory roof (operational intensity times the DRAM bandwidth) [S1]. Each point's utilisation is its own: 0.30 for the weight-stationary 32 x 32 array of DP-02, DP-03 and DP-06, 0.223 for DP-01, 0.324 for DP-05 and 0.318 for DP-08, scaled from the layer-by-layer mapping of RUN-c42e428a2f [S2].
- The ridge point is the compute roof divided by the DRAM bandwidth, in operations per byte; a workload below it is memory-bound.
- The roofline row is an upper bound per phase on the main array. The engine's time (engine version 3) is the sum of each operator's own time on its own engine, so the vector-unit or CPU-fallback operators lower the effective rate below the attainable one (section 4) [S2].
- Intensities come from `workload-analysis.md` (RUN-b1f4cbaeb3, RUN-9c95180b7e); peaks, bandwidths and utilisation from `design-space.md`.
- The production DRAM roof is the sustained cap of REQ-MEM-003, shared in WL-12 and whole for the single-network workloads [A1].
- For the pilot, the "DRAM" roof is the SPI host link of REQ-IF-501 (1.25 MB/s), its only external path [S2].

## 2. Roofline table

### Production design points (RUN-e15112b943)

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | WL-01 | single | 1024 | 2.612 | 291.4 | 228.4 | compute | RUN-e15112b943 |
| DP-01 | WL-03 | single | 1024 | 2.612 | 149.7 | 228.4 | compute | RUN-e15112b943 |
| DP-01 | WL-05 | single | 1024 | 2.612 | 242.6 | 228.4 | compute | RUN-e15112b943 |
| DP-01 | WL-07 | single | 1024 | 2.612 | 42.49 | 111 | memory | RUN-e15112b943 |
| DP-01 | WL-12 | single | 1024 | 2.612 | 68.11 | 177.9 | memory | RUN-e15112b943 |
| DP-02 | WL-01 | single | 1024 | 2.612 | 291.4 | 307.2 | compute | RUN-e15112b943 |
| DP-02 | WL-03 | single | 1024 | 2.612 | 149.7 | 307.2 | compute | RUN-e15112b943 |
| DP-02 | WL-05 | single | 1024 | 2.612 | 242.6 | 307.2 | compute | RUN-e15112b943 |
| DP-02 | WL-07 | single | 1024 | 2.612 | 42.49 | 111 | memory | RUN-e15112b943 |
| DP-02 | WL-12 | single | 1024 | 2.612 | 68.11 | 177.9 | memory | RUN-e15112b943 |
| DP-03 | WL-01 | single | 1229 | 2.612 | 291.4 | 368.6 | compute | RUN-e15112b943 |
| DP-03 | WL-03 | single | 1229 | 2.612 | 149.7 | 368.6 | compute | RUN-e15112b943 |
| DP-03 | WL-05 | single | 1229 | 2.612 | 242.6 | 368.6 | compute | RUN-e15112b943 |
| DP-03 | WL-07 | single | 1229 | 2.612 | 42.49 | 111 | memory | RUN-e15112b943 |
| DP-03 | WL-12 | single | 1229 | 2.612 | 68.11 | 177.9 | memory | RUN-e15112b943 |
| DP-04 | WL-01 | single | 1024 | 2.612 | 291.4 | 307.2 | compute | RUN-e15112b943 |
| DP-04 | WL-03 | single | 1024 | 2.612 | 149.7 | 307.2 | compute | RUN-e15112b943 |
| DP-04 | WL-05 | single | 1024 | 2.612 | 242.6 | 307.2 | compute | RUN-e15112b943 |
| DP-04 | WL-07 | single | 1024 | 2.612 | 42.49 | 111 | memory | RUN-e15112b943 |
| DP-04 | WL-12 | single | 1024 | 2.612 | 68.11 | 177.9 | memory | RUN-e15112b943 |
| DP-05 | WL-01 | single | 1229 | 2.612 | 291.4 | 398.1 | compute | RUN-e15112b943 |
| DP-05 | WL-03 | single | 1229 | 2.612 | 149.7 | 391 | memory | RUN-e15112b943 |
| DP-05 | WL-05 | single | 1229 | 2.612 | 242.6 | 398.1 | compute | RUN-e15112b943 |
| DP-05 | WL-07 | single | 1229 | 2.612 | 42.49 | 111 | memory | RUN-e15112b943 |
| DP-05 | WL-12 | single | 1229 | 2.612 | 68.11 | 177.9 | memory | RUN-e15112b943 |
| DP-06 | WL-01 | single | 1024 | 5.224 | 291.4 | 307.2 | compute | RUN-e15112b943 |
| DP-06 | WL-03 | single | 1024 | 5.224 | 149.7 | 307.2 | compute | RUN-e15112b943 |
| DP-06 | WL-05 | single | 1024 | 5.224 | 242.6 | 307.2 | compute | RUN-e15112b943 |
| DP-06 | WL-07 | single | 1024 | 5.224 | 42.49 | 222 | memory | RUN-e15112b943 |
| DP-06 | WL-12 | single | 1024 | 5.224 | 68.11 | 307.2 | compute | RUN-e15112b943 |
| DP-08 | WL-01 | single | 1024 | 2.612 | 291.4 | 325.6 | compute | RUN-e15112b943 |
| DP-08 | WL-03 | single | 1024 | 2.612 | 149.7 | 325.6 | compute | RUN-e15112b943 |
| DP-08 | WL-05 | single | 1024 | 2.612 | 242.6 | 325.6 | compute | RUN-e15112b943 |
| DP-08 | WL-07 | single | 1024 | 2.612 | 42.49 | 111 | memory | RUN-e15112b943 |
| DP-08 | WL-12 | single | 1024 | 2.612 | 68.11 | 177.9 | memory | RUN-e15112b943 |

### Pilot slice (RUN-9ecae4f30e)

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-07 | WL-14 | single | 1.6 | 0.00125 | 81.96 | 0.1025 | memory | RUN-9ecae4f30e |

## 3. Roofline chart

Attainable GOPS on the WL-12 pipeline, the workload that sets the shared-DRAM margin (RUN-e15112b943):

```mermaid
xychart-beta
  title "WL-12 pipeline, attainable GOPS per design point"
  x-axis ["DP-01", "DP-02", "DP-03", "DP-04", "DP-05", "DP-06", "DP-08"]
  y-axis "GOPS" 0 --> 320
  bar [177.9, 177.9, 177.9, 177.9, 177.9, 307.2, 177.9]
```

## 4. Findings

- **Ridge points.** 307.2 / 2.612 = 117.6 operations per byte for DP-02 and DP-04; 228.4 / 2.612 = 87.4 for DP-01; 325.6 / 2.612 = 124.7 for DP-08; 368.6 / 2.612 = 141.1 for DP-03; 307.2 / 5.224 = 58.8 for DP-06; 1.568 / 0.00125 = 1,254 for the pilot DP-07 (RUN-e15112b943, RUN-9ecae4f30e).
- **The detectors are compute-bound.** WL-01 (291.4), WL-05 (242.6) and WL-03 (149.7 operations per byte) sit above every production ridge, so the array, its clock and its utilisation set their frame rates. At DP-02 the operator times are 21.01 ms of convolution, 0.2 ms of attention products and 2.5 ms on the vector unit per WL-01 frame, an effective 276.5 GOPS against the 307.2 attainable (RUN-e15112b943).
- **The pipeline is DRAM-bound.** WL-12 (68.11) is below every ridge at the 2.612 GB/s cap: the array needs 0.4242 s of compute per pipeline-second while the shared DRAM needs 0.737 s (1,925 MB at 2.612 GB/s), and the vector unit adds 0.05 s (RUN-e15112b943). More MACs or a faster clock (DP-03) leave it at 177.9 GOPS; only more bandwidth (DP-06, 307.2 GOPS) or fewer bytes move it. The ADR-0009 changes cut the pipeline from 2,294 to 1,925 MB per second; layer fusion on the NPU and reference compression in the encoder are the next levers. This is the S4 confirmation of RISK-010.
- **WL-07 is memory-bound but tiny.** Its 0.353 MB per image at 2.612 GB/s caps it at 111 GOPS, still about 0.135 ms per inference (RUN-e15112b943); keeping its 0.325 MB of weights resident in the 512 KiB buffer would lift it to the compute roof.
- **The pilot is link-bound.** WL-14's 81.96 operations per byte against a ridge of 1,254 means the 10 MHz SPI, not the 16 MACs, sets the pilot's wall-clock time; REQ-PERF-501 counts core cycles excluding serial transfers, so the pilot still proves the schedule (RUN-9ecae4f30e).
- **Against the survey.** REF-ti-am62a's 32 x 32 MMA at 1 GHz on a 32-bit LPDDR4 at up to 3,733 MT/s has 14.9 GB/s for 2 TOPS [S3], a ridge near 134 operations per byte at a utilisation of 1, against 392 for SCS-1's 1.024 TOPS on 2.612 GB/s at the same utilisation: SCS-1 is far more bandwidth-starved per operation, which is why the DRAM traffic, not the array, sets its pipeline margin.

## Sources

- [S1] S. Williams, A. Waterman and D. Patterson, "Roofline: an insightful visual performance model for multicore architectures", Communications of the ACM 52(4), 2009, https://doi.org/10.1145/1498765.1498785.
- [S2] Project file `docs/architecture-and-plan/architecture/design-space.md` (SMARTCAMERASOC-AP-DESIGN-SPACE): per-point utilisations, the vector and CPU-fallback engines; DRAM 2.612 GB/s; pilot utilisation 0.98 and SPI 1.25 MB/s.
- [S3] Project file `docs/architecture-and-plan/architecture/sota-survey.md` (SMARTCAMERASOC-AP-SOTA-SURVEY): REF-ti-am62a, 32 x 32 MMA at 1 GHz (2 TOPS), LPDDR4 32-bit up to 3,733 MT/s.

## Assumptions

- [A1] The DRAM roof is the sustained 70 % cap of REQ-MEM-003, shared by every block in WL-12 and available to the NPU alone in WL-01 to WL-07.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First roofline (engine version 1 runs, since deleted) |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 (RUN-e15112b943, RUN-9ecae4f30e): every point at the frozen 500 MHz except the explored DP-03 and DP-05, per-point utilisations from the layer mapping, DP-08 added, WL-12 at 1,925 MB per second |
| 0.3 | 2026-12-17 | performance-modeler | Layer-mapping citation moved to the re-recorded import run RUN-c42e428a2f (replaces RUN-9c638aa0d2 after a ruff format clean-up of `perf/mapping/array_mapping.py`; identical output file and results); no other change |
