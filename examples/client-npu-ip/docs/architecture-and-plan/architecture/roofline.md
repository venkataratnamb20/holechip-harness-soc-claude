# CN-4K roofline analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-ROOFLINE | 0.1 | Draft | 2026-12-16 | performance-modeler |

**Inputs:** CLIENTNPUIP-AP-WORKLOAD-ANALYSIS (RUN-635189023e, RUN-cbb26185f3), CLIENTNPUIP-AP-DESIGN-SPACE, the production sweep RUN-15fde73ddd and the pilot sweep RUN-710b35648f.

## 1. Method

- Attainable throughput is the lower of the compute roof (peak × utilisation, with utilisation 0.5 from `perf/arch.toml` [A1]) and the memory roof (the phase's total intensity × DRAM bandwidth). `Bound` is `memory` when the memory roof is lower.
- Every row is pasted from the sweep run it cites: production points from RUN-15fde73ddd, the pilot slice DP-51 from RUN-710b35648f, where "DRAM" is the 8-bit operand stream of the tile IO.
- The ridge point (peak × utilisation ÷ bandwidth) is 89.6 operations per byte for DP-01 and DP-04, 80 for DP-02, 64 for DP-03, 44.8 for DP-05, 168.7 for DP-06 and 16 for DP-51 [A2].

## 2. Roofline table: production points

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | WL-01 | prefill | 11470 | 64 | 428.8 | 5734 | compute | RUN-15fde73ddd |
| DP-01 | WL-01 | decode | 11470 | 64 | 3.985 | 255 | memory | RUN-15fde73ddd |
| DP-01 | WL-02 | prefill | 11470 | 64 | 428.8 | 5734 | compute | RUN-15fde73ddd |
| DP-01 | WL-02 | decode | 11470 | 64 | 3.985 | 255 | memory | RUN-15fde73ddd |
| DP-01 | WL-03 | prefill | 11470 | 64 | 2708 | 5734 | compute | RUN-15fde73ddd |
| DP-01 | WL-03 | decode | 11470 | 64 | 3.942 | 252.3 | memory | RUN-15fde73ddd |
| DP-01 | WL-06 | single | 11470 | 64 | 543.5 | 5734 | compute | RUN-15fde73ddd |
| DP-01 | WL-07 | single | 11470 | 64 | 543.5 | 5734 | compute | RUN-15fde73ddd |
| DP-01 | WL-08 | single | 11470 | 64 | 3.114 | 199.3 | memory | RUN-15fde73ddd |
| DP-01 | WL-11 | single | 11470 | 64 | 1114 | 5734 | compute | RUN-15fde73ddd |
| DP-02 | WL-01 | prefill | 10240 | 64 | 428.8 | 5120 | compute | RUN-15fde73ddd |
| DP-02 | WL-01 | decode | 10240 | 64 | 3.985 | 255 | memory | RUN-15fde73ddd |
| DP-02 | WL-02 | prefill | 10240 | 64 | 428.8 | 5120 | compute | RUN-15fde73ddd |
| DP-02 | WL-02 | decode | 10240 | 64 | 3.985 | 255 | memory | RUN-15fde73ddd |
| DP-02 | WL-03 | prefill | 10240 | 64 | 2708 | 5120 | compute | RUN-15fde73ddd |
| DP-02 | WL-03 | decode | 10240 | 64 | 3.942 | 252.3 | memory | RUN-15fde73ddd |
| DP-02 | WL-06 | single | 10240 | 64 | 543.5 | 5120 | compute | RUN-15fde73ddd |
| DP-02 | WL-07 | single | 10240 | 64 | 543.5 | 5120 | compute | RUN-15fde73ddd |
| DP-02 | WL-08 | single | 10240 | 64 | 3.114 | 199.3 | memory | RUN-15fde73ddd |
| DP-02 | WL-11 | single | 10240 | 64 | 1114 | 5120 | compute | RUN-15fde73ddd |
| DP-03 | WL-01 | prefill | 8192 | 64 | 428.8 | 4096 | compute | RUN-15fde73ddd |
| DP-03 | WL-01 | decode | 8192 | 64 | 3.985 | 255 | memory | RUN-15fde73ddd |
| DP-03 | WL-02 | prefill | 8192 | 64 | 428.8 | 4096 | compute | RUN-15fde73ddd |
| DP-03 | WL-02 | decode | 8192 | 64 | 3.985 | 255 | memory | RUN-15fde73ddd |
| DP-03 | WL-03 | prefill | 8192 | 64 | 2708 | 4096 | compute | RUN-15fde73ddd |
| DP-03 | WL-03 | decode | 8192 | 64 | 3.942 | 252.3 | memory | RUN-15fde73ddd |
| DP-03 | WL-06 | single | 8192 | 64 | 543.5 | 4096 | compute | RUN-15fde73ddd |
| DP-03 | WL-07 | single | 8192 | 64 | 543.5 | 4096 | compute | RUN-15fde73ddd |
| DP-03 | WL-08 | single | 8192 | 64 | 3.114 | 199.3 | memory | RUN-15fde73ddd |
| DP-03 | WL-11 | single | 8192 | 64 | 1114 | 4096 | compute | RUN-15fde73ddd |
| DP-04 | WL-01 | prefill | 11470 | 64 | 428.8 | 5734 | compute | RUN-15fde73ddd |
| DP-04 | WL-01 | decode | 11470 | 64 | 3.985 | 255 | memory | RUN-15fde73ddd |
| DP-04 | WL-02 | prefill | 11470 | 64 | 428.8 | 5734 | compute | RUN-15fde73ddd |
| DP-04 | WL-02 | decode | 11470 | 64 | 3.985 | 255 | memory | RUN-15fde73ddd |
| DP-04 | WL-03 | prefill | 11470 | 64 | 2708 | 5734 | compute | RUN-15fde73ddd |
| DP-04 | WL-03 | decode | 11470 | 64 | 3.942 | 252.3 | memory | RUN-15fde73ddd |
| DP-04 | WL-06 | single | 11470 | 64 | 543.5 | 5734 | compute | RUN-15fde73ddd |
| DP-04 | WL-07 | single | 11470 | 64 | 543.5 | 5734 | compute | RUN-15fde73ddd |
| DP-04 | WL-08 | single | 11470 | 64 | 3.114 | 199.3 | memory | RUN-15fde73ddd |
| DP-04 | WL-11 | single | 11470 | 64 | 1114 | 5734 | compute | RUN-15fde73ddd |
| DP-05 | WL-01 | prefill | 11470 | 128 | 428.8 | 5734 | compute | RUN-15fde73ddd |
| DP-05 | WL-01 | decode | 11470 | 128 | 3.985 | 510 | memory | RUN-15fde73ddd |
| DP-05 | WL-02 | prefill | 11470 | 128 | 428.8 | 5734 | compute | RUN-15fde73ddd |
| DP-05 | WL-02 | decode | 11470 | 128 | 3.985 | 510 | memory | RUN-15fde73ddd |
| DP-05 | WL-03 | prefill | 11470 | 128 | 2708 | 5734 | compute | RUN-15fde73ddd |
| DP-05 | WL-03 | decode | 11470 | 128 | 3.942 | 504.5 | memory | RUN-15fde73ddd |
| DP-05 | WL-06 | single | 11470 | 128 | 543.5 | 5734 | compute | RUN-15fde73ddd |
| DP-05 | WL-07 | single | 11470 | 128 | 543.5 | 5734 | compute | RUN-15fde73ddd |
| DP-05 | WL-08 | single | 11470 | 128 | 3.114 | 398.6 | memory | RUN-15fde73ddd |
| DP-05 | WL-11 | single | 11470 | 128 | 1114 | 5734 | compute | RUN-15fde73ddd |
| DP-06 | WL-01 | prefill | 11470 | 34 | 428.8 | 5734 | compute | RUN-15fde73ddd |
| DP-06 | WL-01 | decode | 11470 | 34 | 3.985 | 135.5 | memory | RUN-15fde73ddd |
| DP-06 | WL-02 | prefill | 11470 | 34 | 428.8 | 5734 | compute | RUN-15fde73ddd |
| DP-06 | WL-02 | decode | 11470 | 34 | 3.985 | 135.5 | memory | RUN-15fde73ddd |
| DP-06 | WL-03 | prefill | 11470 | 34 | 2708 | 5734 | compute | RUN-15fde73ddd |
| DP-06 | WL-03 | decode | 11470 | 34 | 3.942 | 134 | memory | RUN-15fde73ddd |
| DP-06 | WL-06 | single | 11470 | 34 | 543.5 | 5734 | compute | RUN-15fde73ddd |
| DP-06 | WL-07 | single | 11470 | 34 | 543.5 | 5734 | compute | RUN-15fde73ddd |
| DP-06 | WL-08 | single | 11470 | 34 | 3.114 | 105.9 | memory | RUN-15fde73ddd |
| DP-06 | WL-11 | single | 11470 | 34 | 1114 | 5734 | compute | RUN-15fde73ddd |

## 3. Roofline table: pilot slice

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-51 | WL-13 | prefill | 1.6 | 0.05 | 33.62 | 0.8 | compute | RUN-710b35648f |
| DP-51 | WL-13 | decode | 1.6 | 0.05 | 2.224 | 0.1112 | memory | RUN-710b35648f |

## 4. Chart

WL-01 decode, attainable GOPS per production design point (RUN-15fde73ddd):

```mermaid
xychart-beta
    title "WL-01 decode attainable GOPS (RUN-15fde73ddd)"
    x-axis ["DP-01", "DP-02", "DP-03", "DP-04", "DP-05", "DP-06"]
    y-axis "GOPS" 0 --> 600
    bar [255, 255, 255, 255, 510, 135.5]
```

## 5. Findings

- Decode is memory-bound on every point: WL-01 decode has an intensity of 3.985 operations per byte (RUN-635189023e), far left of every ridge, so its attainable rate is 255 GOPS at 64 GB/s whether the array runs at 1.0, 1.25 or 1.4 GHz (RUN-15fde73ddd). Only bandwidth (DP-05, DP-06) moves it; fewer bytes per token (4-bit weights already, 8-bit KV cache) would too.
- Prefill, WL-06, WL-07 and WL-11 are compute-bound everywhere (intensities 428.8 to 2708, RUN-15fde73ddd): their attainable rate is 5734 GOPS at DP-01, 5120 at DP-02 and 4096 at DP-03, so the clock and MAC count set time to first token and ResNet-50 throughput.
- WL-08 (voice focus) is memory-bound at 199.3 GOPS on DP-01 (RUN-15fde73ddd) because its weights are re-read every hop, but at 0.0072 GOP per hop its latency stays far below its 2 ms budget (CLIENTNPUIP-AP-PERFORMANCE-MODEL, KPI-07).
- The pilot prompt pass is compute-bound at 0.8 GOPS and its decode step memory-bound at 0.1112 GOPS on the 8-bit stream (RUN-710b35648f), as ADR-0001 expected for a tile fed through its IO pins.
- Sanity check against the survey: REF-intel-npu4 reaches 48 TOPS with 12,288 MACs (CLIENTNPUIP-AP-SOTA-SURVEY); a client NPU with that compute and the same 64 GB/s would have a ridge near 375 operations per byte [A3], so its decode would be just as memory-bound; the conclusion does not depend on our array size.

## Sources

- [S1] Project file `perf/arch.toml` and CLIENTNPUIP-AP-DESIGN-SPACE: utilisation 0.5 and the design points' peaks and bandwidths.

## Assumptions

- [A1] Utilisation 0.5 applies to every compute-bound phase (CLIENTNPUIP-AP-DESIGN-SPACE, assumption A4) [S1].
- [A2] Ridge arithmetic from the table: 11470 × 0.5 ÷ 64, 10240 × 0.5 ÷ 64, 8192 × 0.5 ÷ 64, 11470 × 0.5 ÷ 128, 11470 × 0.5 ÷ 34 and 1.6 × 0.5 ÷ 0.05 [S1].
- [A3] 48,000 GOPS × 0.5 ÷ 64 GB/s = 375 operations per byte, applying our utilisation and bandwidth to the published peak, not a published ridge.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First roofline from RUN-15fde73ddd and RUN-710b35648f |
