# SIM-1 roofline analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-ROOFLINE | 0.2 | Draft | 2026-12-17 | performance-modeler |

Where each ML workload sits against each design point's compute roof and NVM-bandwidth roof, from the sweep run RUN-66408c2f42 (engine version 3).

## 1. Method

- Attainable throughput is the lower of the compute roof (peak GOPS × the point's utilisation) and the memory roof (intensity × NVM weight bandwidth) [S1]. The utilisation is 0.9 for the command-driven engine (DP-01, DP-02, DP-04), derived from its cycle schedule in `design-space.md` [A1], and 0.6 for the vector unit in the application core (DP-03) [A1].
- The ridge point is the compute roof divided by the bandwidth: 1.843 GOPS over 0.064, 0.128 and 0.256 GB/s gives 28.8, 14.4 and 7.2 operations per byte for DP-01, DP-02 and DP-04; 1.229 GOPS over 0.128 GB/s gives 9.6 for DP-03 (RUN-66408c2f42) [A2].
- The phase roofline below is an upper bound. Engine version 3 times every operator at its own roof and adds them, so a memory-bound operator inside a compute-bound workload (WL-01's classifier) costs its own time; `design-space.md` and `performance-model.md` use those per-operator times.
- Only the ML workloads are shown. The sweep also lists WL-08, WL-09 and WL-10, but they run on the crypto engines and the secure core (`[[point.engine]]`), not on the NPU whose roof this table draws.

## 2. Roofline table

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | WL-01 | single | 2.048 | 0.064 | 194.9 | 1.843 | compute | RUN-66408c2f42 |
| DP-01 | WL-04 | single | 2.048 | 0.064 | 1.892 | 0.1211 | memory | RUN-66408c2f42 |
| DP-01 | WL-15 | single | 2.048 | 0.064 | 219.2 | 1.843 | compute | RUN-66408c2f42 |
| DP-02 | WL-01 | single | 2.048 | 0.128 | 194.9 | 1.843 | compute | RUN-66408c2f42 |
| DP-02 | WL-04 | single | 2.048 | 0.128 | 1.892 | 0.2422 | memory | RUN-66408c2f42 |
| DP-02 | WL-15 | single | 2.048 | 0.128 | 219.2 | 1.843 | compute | RUN-66408c2f42 |
| DP-03 | WL-01 | single | 2.048 | 0.128 | 194.9 | 1.229 | compute | RUN-66408c2f42 |
| DP-03 | WL-04 | single | 2.048 | 0.128 | 1.892 | 0.2422 | memory | RUN-66408c2f42 |
| DP-03 | WL-15 | single | 2.048 | 0.128 | 219.2 | 1.229 | compute | RUN-66408c2f42 |
| DP-04 | WL-01 | single | 2.048 | 0.256 | 194.9 | 1.843 | compute | RUN-66408c2f42 |
| DP-04 | WL-04 | single | 2.048 | 0.256 | 1.892 | 0.4844 | memory | RUN-66408c2f42 |
| DP-04 | WL-15 | single | 2.048 | 0.256 | 219.2 | 1.843 | compute | RUN-66408c2f42 |

## 3. Plot

```text
attainable GOPS (log)
 1.843 |..........------------------  compute roof, DP-01/02/04 (0.9 x 2.048)
 1.229 |......----------------------  compute roof, DP-03 (0.6 x 2.048)
 0.484 |   / DP-04 WL-04
 0.242 |  /  DP-02, DP-03 WL-04
 0.121 | /   DP-01 WL-04
       +---+-------------------+------> intensity (op/B, log)
          1.892               194.9 (WL-01), 219.2 (WL-15)
```

## 4. Findings

- WL-04 is memory-bound on every point (intensity 1.892 against ridges of 7.2 to 28.8 operations per byte, RUN-66408c2f42): its speed is bought with NVM bandwidth, never with MACs. A dedicated port (DP-02) doubles it over the shared bus (DP-01).
- WL-01 and WL-15 are compute-bound on every point (intensities 194.9 and 219.2, RUN-66408c2f42): the 16-MAC engine and its utilisation set their latency. The vector unit's lower utilisation (DP-03) costs WL-01 a third of its throughput (1.229 against 1.843 attainable GOPS, RUN-66408c2f42).
- No design point is limited by its local buffer in this model: the builtin engine has no SRAM-capacity term. The schedule of `design-space.md` (its A7) shows the 4 KB buffer holds one 16-channel weight group, its prefetched successor and a 2 KB activation tile, so each weight is read from NVM once per inference [A3].
- Sanity check against the survey: the smallest surveyed microcontroller NPU, Ethos-U55, starts at 32 MACs per cycle (`sota-survey.md`, REF-ethos-u55); SIM-1's 16-MAC engine has half that compute roof per clock, consistent with the MVP scale of the SRS.

## Sources

- [S1] S. Williams, A. Waterman and D. Patterson, "Roofline: an insightful visual performance model for multicore architectures", Communications of the ACM 52(4), 2009, https://doi.org/10.1145/1498765.1498785.

## Assumptions

- [A1] Utilisations from `design-space.md` (its A7): 0.9 for the command-driven engine (0.930 from its cycle schedule, rounded down for bus contention), 0.6 for the vector unit inside the application core; `design-space.md` section 4 records the KPIs at 0.5.
- [A2] Ridge = attainable compute roof ÷ bandwidth: 1.843 ÷ 0.064 = 28.8; 1.843 ÷ 0.128 = 14.4; 1.843 ÷ 0.256 = 7.2; 1.229 ÷ 0.128 = 9.6 operations per byte.
- [A3] Each 16-output-channel group's weights (at most 1,024 bytes for a pointwise layer) stay in the buffer while every position of the layer is computed; the next group's weights stream in meanwhile.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | Roofline of the ML workloads on four design points (an engine-version-1 run, superseded) |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 (RUN-66408c2f42): per-point utilisation (0.9 derived from the engine's schedule, 0.6 for the vector unit) replaces the 0.5 planning value; DP-04 rows added; per-operator timing noted |
