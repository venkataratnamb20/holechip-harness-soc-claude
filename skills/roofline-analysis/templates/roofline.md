# NX-1 roofline analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-ROOFLINE | 0.1 | Draft | 2026-12-16 | performance-modeler |

> Where each workload phase sits against each design point's compute roof and memory-bandwidth roof, from the `sweep` run of `npu-perf sweep`. Every row and bullet marked EXAMPLE shows the format only: replace it with the project's own run and delete the marker. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Method

- Attainable throughput is the lower of two roofs: the compute roof (peak GOPS times the achievable utilisation in `perf/arch.toml`) and the memory roof (operational intensity times DRAM bandwidth) [S1].
- The ridge point is where the two roofs meet: compute roof divided by DRAM bandwidth, in operations per byte. A phase whose intensity is below the ridge is memory-bound; above it, compute-bound.
- Intensities come from `workload-analysis.md` (the `total` row of each workload and phase); peak, bandwidth and utilisation come from `design-space.md`. The run's utilisation is EXAMPLE: 0.7 [A1].

## 2. Roofline table

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: DP-01 | WL-01 | prefill | 19660 | 68 | 1621 | 13760 | compute | RUN-2b3c4d5e6f |
| EXAMPLE: DP-01 | WL-01 | decode | 19660 | 68 | 4.065 | 276.4 | memory | RUN-2b3c4d5e6f |
| EXAMPLE: DP-01 | WL-10 | single | 19660 | 68 | 156 | 10610 | memory | RUN-2b3c4d5e6f |
| EXAMPLE: DP-02 | WL-01 | prefill | 39320 | 68 | 1621 | 27530 | compute | RUN-2b3c4d5e6f |
| EXAMPLE: DP-02 | WL-01 | decode | 39320 | 68 | 4.065 | 276.4 | memory | RUN-2b3c4d5e6f |
| EXAMPLE: DP-02 | WL-10 | single | 39320 | 68 | 156 | 10610 | memory | RUN-2b3c4d5e6f |
| EXAMPLE: DP-03 | WL-01 | prefill | 39320 | 136 | 1621 | 27530 | compute | RUN-2b3c4d5e6f |
| EXAMPLE: DP-03 | WL-01 | decode | 39320 | 136 | 4.065 | 552.8 | memory | RUN-2b3c4d5e6f |
| EXAMPLE: DP-03 | WL-10 | single | 39320 | 136 | 156 | 21220 | memory | RUN-2b3c4d5e6f |

## 3. Roofline chart

```mermaid
xychart-beta
  title "EXAMPLE: WL-01 decode, attainable GOPS per design point"
  x-axis ["DP-01", "DP-02", "DP-03"]
  y-axis "GOPS" 0 --> 600
  bar [276.4, 276.4, 552.8]
```

## 4. Findings

- EXAMPLE: WL-01 decode is memory-bound on every design point (RUN-2b3c4d5e6f): doubling the MAC array from DP-01 to DP-02 leaves decode unchanged, while doubling DRAM bandwidth from DP-02 to DP-03 doubles it. Decode throughput is bought with bandwidth and with fewer bytes per token (weight compression, lower weight precision), not with MACs.
- EXAMPLE: WL-01 prefill is compute-bound on every design point (RUN-2b3c4d5e6f), so the array size and its utilisation set the time to first token.
- EXAMPLE: WL-10 sits below the ridge of every point (RUN-2b3c4d5e6f); keeping its weights in on-chip SRAM would lift it to the compute roof. Record that option in `design-space.md` if the KPI needs it.

## Sources

- [S1] EXAMPLE: S. Williams, A. Waterman and D. Patterson, "Roofline: an insightful visual performance model for multicore architectures", Communications of the ACM 52(4), 2009, https://doi.org/10.1145/1498765.1498785, accessed 2026-12-16.

## Assumptions

- [A1] EXAMPLE: Achievable utilisation of the MAC array on large GEMMs; replace with a measured or simulated figure (SCALE-Sim, Timeloop) as soon as one exists and record it as an `import` run.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | EXAMPLE: performance-modeler | EXAMPLE: First draft from the first sweep run |
