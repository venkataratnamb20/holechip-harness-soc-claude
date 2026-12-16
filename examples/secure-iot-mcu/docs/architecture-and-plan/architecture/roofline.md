# SIM-1 roofline analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-ROOFLINE | 0.1 | Draft | 2026-12-16 | performance-modeler |

Where each ML workload sits against each design point's compute roof and NVM-bandwidth roof, from the sweep run RUN-92c7ddcbfb.

## 1. Method

- Attainable throughput is the lower of the compute roof (peak GOPS × utilisation) and the memory roof (intensity × NVM weight bandwidth) [S1]. The run's utilisation is 0.5 [A1].
- The ridge point is the compute roof divided by the bandwidth: 1.024 GOPS over 0.064, 0.128 and 0.256 GB/s gives 16, 8 and 4 operations per byte for DP-01, DP-02 and DP-03, and DP-04 (RUN-92c7ddcbfb).
- Only the ML workloads are shown. The sweep also lists WL-08, WL-09 and WL-10 at every point, but their GOP is a cycle-equivalent of engines outside the NPU (`workload-analysis.md`, section 1), so their roofline rows carry no meaning and are left out of this table.

## 2. Roofline table

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | WL-01 | single | 2.048 | 0.064 | 137.7 | 1.024 | compute | RUN-92c7ddcbfb |
| DP-01 | WL-04 | single | 2.048 | 0.064 | 2 | 0.128 | memory | RUN-92c7ddcbfb |
| DP-01 | WL-15 | single | 2.048 | 0.064 | 250 | 1.024 | compute | RUN-92c7ddcbfb |
| DP-02 | WL-01 | single | 2.048 | 0.128 | 137.7 | 1.024 | compute | RUN-92c7ddcbfb |
| DP-02 | WL-04 | single | 2.048 | 0.128 | 2 | 0.256 | memory | RUN-92c7ddcbfb |
| DP-02 | WL-15 | single | 2.048 | 0.128 | 250 | 1.024 | compute | RUN-92c7ddcbfb |
| DP-03 | WL-01 | single | 2.048 | 0.128 | 137.7 | 1.024 | compute | RUN-92c7ddcbfb |
| DP-03 | WL-04 | single | 2.048 | 0.128 | 2 | 0.256 | memory | RUN-92c7ddcbfb |
| DP-03 | WL-15 | single | 2.048 | 0.128 | 250 | 1.024 | compute | RUN-92c7ddcbfb |
| DP-04 | WL-01 | single | 2.048 | 0.256 | 137.7 | 1.024 | compute | RUN-92c7ddcbfb |
| DP-04 | WL-04 | single | 2.048 | 0.256 | 2 | 0.512 | memory | RUN-92c7ddcbfb |
| DP-04 | WL-15 | single | 2.048 | 0.256 | 250 | 1.024 | compute | RUN-92c7ddcbfb |

## 3. Roofline chart

```mermaid
xychart-beta
  title "WL-04 attainable GOPS per design point (RUN-92c7ddcbfb)"
  x-axis ["DP-01", "DP-02", "DP-03", "DP-04"]
  y-axis "GOPS" 0 --> 0.6
  bar [0.128, 0.256, 0.256, 0.512]
```

## 4. Findings

- WL-04 is memory-bound on every point (intensity 2 against ridges of 4 to 16 operations per byte, RUN-92c7ddcbfb): its speed is bought with NVM bandwidth, never with MACs. A dedicated port (DP-02) doubles it over the shared bus (DP-01).
- WL-01 and WL-15 are compute-bound on every point (intensities 137.7 and 250, RUN-92c7ddcbfb): the 16-MAC engine and its utilisation set their latency, so the engine's utilisation on DS-CNN layers is the number to measure first.
- No design point is limited by its local buffer in this model: the builtin engine has no SRAM-capacity term, so the buffer size (2 to 32 KB) only changes area. Tile reuse in the buffer is assumed [A2].
- Sanity check against the survey: the smallest surveyed microcontroller NPU, Ethos-U55, starts at 32 MACs per cycle (`sota-survey.md`, REF-ethos-u55); SIM-1's 16-MAC engine has half that compute roof per clock, consistent with the MVP scale of the SRS.

## Sources

- [S1] S. Williams, A. Waterman and D. Patterson, "Roofline: an insightful visual performance model for multicore architectures", Communications of the ACM 52(4), 2009, https://doi.org/10.1145/1498765.1498785.

## Assumptions

- [A1] Utilisation 0.5, the SRS planning value (SECUREIOTMCU-PR-SRS, its A22); see `design-space.md` for the sensitivity at 0.3.
- [A2] The engine buffer holds one weight tile and the activations of one output row, so each weight is read from NVM once per inference; a buffer too small for that would raise the NVM traffic, which the model would not show.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | Roofline of the ML workloads on four design points from RUN-92c7ddcbfb |
