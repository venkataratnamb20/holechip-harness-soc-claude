# SCS-1 roofline analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-ROOFLINE | 0.1 | Draft | 2026-12-16 | performance-modeler |

Where each workload sits against the compute and memory roofs of each design point, from the production sweep RUN-d5c4f4eff1 and the pilot sweep RUN-f6f7d31e92.

## 1. Method

- Attainable throughput is the lower of two roofs: the compute roof (peak GOPS times the utilisation in the architecture file) and the memory roof (operational intensity times the DRAM bandwidth) [S1].
- The ridge point is the compute roof divided by the DRAM bandwidth, in operations per byte; a workload below it is memory-bound.
- Intensities come from `workload-analysis.md` (RUN-22631e5813, RUN-15e4c7d257); peaks, bandwidths and utilisation from `design-space.md`. The production runs use utilisation 0.30 and the pilot run 0.98 [S2].
- The production DRAM roof is the sustained cap of REQ-MEM-003, shared in WL-12 and whole for the single-network workloads [A1].
- For the pilot, the "DRAM" roof is the SPI host link of REQ-IF-501 (1.25 MB/s), its only external path [S2].

## 2. Roofline table

### Production design points (RUN-d5c4f4eff1)

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | WL-01 | single | 1024 | 2.612 | 288.9 | 307.2 | compute | RUN-d5c4f4eff1 |
| DP-01 | WL-03 | single | 1024 | 2.612 | 149.7 | 307.2 | compute | RUN-d5c4f4eff1 |
| DP-01 | WL-05 | single | 1024 | 2.612 | 243 | 307.2 | compute | RUN-d5c4f4eff1 |
| DP-01 | WL-07 | single | 1024 | 2.612 | 42.49 | 111 | memory | RUN-d5c4f4eff1 |
| DP-01 | WL-12 | single | 1024 | 2.612 | 56.67 | 148 | memory | RUN-d5c4f4eff1 |
| DP-02 | WL-01 | single | 1024 | 2.612 | 288.9 | 307.2 | compute | RUN-d5c4f4eff1 |
| DP-02 | WL-03 | single | 1024 | 2.612 | 149.7 | 307.2 | compute | RUN-d5c4f4eff1 |
| DP-02 | WL-05 | single | 1024 | 2.612 | 243 | 307.2 | compute | RUN-d5c4f4eff1 |
| DP-02 | WL-07 | single | 1024 | 2.612 | 42.49 | 111 | memory | RUN-d5c4f4eff1 |
| DP-02 | WL-12 | single | 1024 | 2.612 | 56.67 | 148 | memory | RUN-d5c4f4eff1 |
| DP-03 | WL-01 | single | 1229 | 2.612 | 288.9 | 368.6 | compute | RUN-d5c4f4eff1 |
| DP-03 | WL-03 | single | 1229 | 2.612 | 149.7 | 368.6 | compute | RUN-d5c4f4eff1 |
| DP-03 | WL-05 | single | 1229 | 2.612 | 243 | 368.6 | compute | RUN-d5c4f4eff1 |
| DP-03 | WL-07 | single | 1229 | 2.612 | 42.49 | 111 | memory | RUN-d5c4f4eff1 |
| DP-03 | WL-12 | single | 1229 | 2.612 | 56.67 | 148 | memory | RUN-d5c4f4eff1 |
| DP-04 | WL-01 | single | 1024 | 2.612 | 288.9 | 307.2 | compute | RUN-d5c4f4eff1 |
| DP-04 | WL-03 | single | 1024 | 2.612 | 149.7 | 307.2 | compute | RUN-d5c4f4eff1 |
| DP-04 | WL-05 | single | 1024 | 2.612 | 243 | 307.2 | compute | RUN-d5c4f4eff1 |
| DP-04 | WL-07 | single | 1024 | 2.612 | 42.49 | 111 | memory | RUN-d5c4f4eff1 |
| DP-04 | WL-12 | single | 1024 | 2.612 | 56.67 | 148 | memory | RUN-d5c4f4eff1 |
| DP-05 | WL-01 | single | 1229 | 2.612 | 288.9 | 368.6 | compute | RUN-d5c4f4eff1 |
| DP-05 | WL-03 | single | 1229 | 2.612 | 149.7 | 368.6 | compute | RUN-d5c4f4eff1 |
| DP-05 | WL-05 | single | 1229 | 2.612 | 243 | 368.6 | compute | RUN-d5c4f4eff1 |
| DP-05 | WL-07 | single | 1229 | 2.612 | 42.49 | 111 | memory | RUN-d5c4f4eff1 |
| DP-05 | WL-12 | single | 1229 | 2.612 | 56.67 | 148 | memory | RUN-d5c4f4eff1 |
| DP-06 | WL-01 | single | 1229 | 5.224 | 288.9 | 368.6 | compute | RUN-d5c4f4eff1 |
| DP-06 | WL-03 | single | 1229 | 5.224 | 149.7 | 368.6 | compute | RUN-d5c4f4eff1 |
| DP-06 | WL-05 | single | 1229 | 5.224 | 243 | 368.6 | compute | RUN-d5c4f4eff1 |
| DP-06 | WL-07 | single | 1229 | 5.224 | 42.49 | 222 | memory | RUN-d5c4f4eff1 |
| DP-06 | WL-12 | single | 1229 | 5.224 | 56.67 | 296 | memory | RUN-d5c4f4eff1 |

### Pilot slice (RUN-f6f7d31e92)

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-07 | WL-14 | single | 1.6 | 0.00125 | 81.96 | 0.1025 | memory | RUN-f6f7d31e92 |

## 3. Roofline chart

Attainable GOPS on the WL-12 pipeline, the workload that sets the shared-DRAM margin (RUN-d5c4f4eff1):

```mermaid
xychart-beta
  title "WL-12 pipeline, attainable GOPS per design point"
  x-axis ["DP-01", "DP-02", "DP-03", "DP-04", "DP-05", "DP-06"]
  y-axis "GOPS" 0 --> 320
  bar [148, 148, 148, 148, 148, 296]
```

## 4. Findings

- **Ridge points.** 307.2 / 2.612 = 117.6 operations per byte for DP-01, DP-02 and DP-04; 368.6 / 2.612 = 141.1 for DP-03 and DP-05; 368.6 / 5.224 = 70.6 for DP-06; 1.568 / 0.00125 = 1,254 for the pilot DP-07 (RUN-d5c4f4eff1, RUN-f6f7d31e92).
- **The detectors are compute-bound.** WL-01 (288.9), WL-05 (243) and WL-03 (149.7 operations per byte) sit above every production ridge, so the array, its clock and its utilisation set their frame rates: DP-03's 600 MHz clock buys 20 % more WL-01 frames per second than DP-02 at the same area (RUN-d5c4f4eff1).
- **The pipeline is DRAM-bound.** WL-12 (56.67) is below every ridge; more MACs leave it at 148 GOPS of NPU work per 2.294 GB of pipeline traffic, and only more bandwidth (DP-06, 296 GOPS) or fewer bytes (layer fusion on the NPU, reference-frame compression in the encoder) move it. This is the S4 confirmation of RISK-010.
- **WL-07 is memory-bound but tiny.** Its 0.353 MB per image at 2.612 GB/s caps it at 111 GOPS, still about 0.135 ms per inference (RUN-d5c4f4eff1); keeping its 0.325 MB of weights resident in the 512 KiB buffer would lift it to the compute roof.
- **The pilot is link-bound.** WL-14's 81.96 operations per byte against a ridge of 1,254 means the 10 MHz SPI, not the 16 MACs, sets the pilot's wall-clock time; REQ-PERF-501 counts core cycles excluding serial transfers, so the pilot still proves the schedule (RUN-f6f7d31e92).
- **Against the survey.** REF-tpu-v1 publishes 92 TOPS [S3] for a datacenter memory system and no camera reference publishes a bandwidth; no ridge comparison is possible, and the shared-DRAM ridge above is specific to the 16-bit DDR3L of ADR-0003.

## Sources

- [S1] S. Williams, A. Waterman and D. Patterson, "Roofline: an insightful visual performance model for multicore architectures", Communications of the ACM 52(4), 2009, https://doi.org/10.1145/1498765.1498785.
- [S2] Project file `docs/architecture-and-plan/architecture/design-space.md` (SMARTCAMERASOC-AP-DESIGN-SPACE): utilisation 0.30 (production) and 0.98 (pilot); DRAM 2.612 GB/s; SPI 1.25 MB/s.
- [S3] Project file `docs/architecture-and-plan/architecture/sota-survey.md` (SMARTCAMERASOC-AP-SOTA-SURVEY): REF-tpu-v1 peak 92 TOPS.

## Assumptions

- [A1] The DRAM roof is the sustained 70 % cap of REQ-MEM-003, shared by every block in WL-12 and available to the NPU alone in WL-01 to WL-07; under the concurrent pipeline the NPU receives its 450 MB/s budget share, which WL-12 checks.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First roofline from RUN-d5c4f4eff1 and RUN-f6f7d31e92 |
