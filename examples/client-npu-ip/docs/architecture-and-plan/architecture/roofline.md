# CN-4K roofline analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-ROOFLINE | 0.3 | Draft | 2026-12-17 | performance-modeler |

**Inputs:** CLIENTNPUIP-AP-WORKLOAD-ANALYSIS (RUN-9db2c733be, RUN-229150d4da), CLIENTNPUIP-AP-DESIGN-SPACE, the production sweep RUN-08a454b4ed and the pilot sweep RUN-1f1006e717 (engine version 3).

## 1. Method

- The table is the phase roofline of each point's main engine, the 64x64 array at its base INT8 rate: attainable throughput is the lower of the compute roof (peak × the point's utilisation [A1]) and the memory roof (the phase's intensity × DRAM bandwidth). `Bound` is `memory` when the memory roof is lower. It is an upper bound: engine version 3 times every operator on its own engine (16-bit attention, batch-1 matrix-vector work, convolutions and the non-GEMM unit, CLIENTNPUIP-AP-DESIGN-SPACE) and adds the operator times, so a phase's effective rate is at or below its attainable rate.
- Every row is pasted from the sweep it cites: production points from RUN-08a454b4ed, the pilot slice DP-51 from RUN-1f1006e717, where "DRAM" is the 8-bit operand stream of the tile IO.
- Ridge points (peak × utilisation ÷ bandwidth): 128 operations per byte for DP-01 and DP-04, 143.4 for DP-02, 96 for DP-03, 64 for DP-05, 240.9 for DP-06, 341.3 for DP-07 and 16 for DP-51 [A2].

## 2. Roofline table: production points

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | WL-01 | prefill | 10240 | 64 | 415.9 | 8192 | compute | RUN-08a454b4ed |
| DP-01 | WL-01 | decode | 10240 | 64 | 3.866 | 247.4 | memory | RUN-08a454b4ed |
| DP-01 | WL-02 | prefill | 10240 | 64 | 415.9 | 8192 | compute | RUN-08a454b4ed |
| DP-01 | WL-02 | decode | 10240 | 64 | 3.866 | 247.4 | memory | RUN-08a454b4ed |
| DP-01 | WL-03 | prefill | 10240 | 64 | 2630 | 8192 | compute | RUN-08a454b4ed |
| DP-01 | WL-03 | decode | 10240 | 64 | 3.829 | 245.1 | memory | RUN-08a454b4ed |
| DP-01 | WL-06 | single | 10240 | 64 | 543.5 | 8192 | compute | RUN-08a454b4ed |
| DP-01 | WL-07 | single | 10240 | 64 | 543.5 | 8192 | compute | RUN-08a454b4ed |
| DP-01 | WL-08 | single | 10240 | 64 | 3.114 | 199.3 | memory | RUN-08a454b4ed |
| DP-01 | WL-11 | single | 10240 | 64 | 1114 | 8192 | compute | RUN-08a454b4ed |
| DP-02 | WL-01 | prefill | 11470 | 64 | 415.9 | 9175 | compute | RUN-08a454b4ed |
| DP-02 | WL-01 | decode | 11470 | 64 | 3.866 | 247.4 | memory | RUN-08a454b4ed |
| DP-02 | WL-02 | prefill | 11470 | 64 | 415.9 | 9175 | compute | RUN-08a454b4ed |
| DP-02 | WL-02 | decode | 11470 | 64 | 3.866 | 247.4 | memory | RUN-08a454b4ed |
| DP-02 | WL-03 | prefill | 11470 | 64 | 2630 | 9175 | compute | RUN-08a454b4ed |
| DP-02 | WL-03 | decode | 11470 | 64 | 3.829 | 245.1 | memory | RUN-08a454b4ed |
| DP-02 | WL-06 | single | 11470 | 64 | 543.5 | 9175 | compute | RUN-08a454b4ed |
| DP-02 | WL-07 | single | 11470 | 64 | 543.5 | 9175 | compute | RUN-08a454b4ed |
| DP-02 | WL-08 | single | 11470 | 64 | 3.114 | 199.3 | memory | RUN-08a454b4ed |
| DP-02 | WL-11 | single | 11470 | 64 | 1114 | 9175 | compute | RUN-08a454b4ed |
| DP-03 | WL-01 | prefill | 10240 | 64 | 415.9 | 6144 | compute | RUN-08a454b4ed |
| DP-03 | WL-01 | decode | 10240 | 64 | 3.866 | 247.4 | memory | RUN-08a454b4ed |
| DP-03 | WL-02 | prefill | 10240 | 64 | 415.9 | 6144 | compute | RUN-08a454b4ed |
| DP-03 | WL-02 | decode | 10240 | 64 | 3.866 | 247.4 | memory | RUN-08a454b4ed |
| DP-03 | WL-03 | prefill | 10240 | 64 | 2630 | 6144 | compute | RUN-08a454b4ed |
| DP-03 | WL-03 | decode | 10240 | 64 | 3.829 | 245.1 | memory | RUN-08a454b4ed |
| DP-03 | WL-06 | single | 10240 | 64 | 543.5 | 6144 | compute | RUN-08a454b4ed |
| DP-03 | WL-07 | single | 10240 | 64 | 543.5 | 6144 | compute | RUN-08a454b4ed |
| DP-03 | WL-08 | single | 10240 | 64 | 3.114 | 199.3 | memory | RUN-08a454b4ed |
| DP-03 | WL-11 | single | 10240 | 64 | 1114 | 6144 | compute | RUN-08a454b4ed |
| DP-04 | WL-01 | prefill | 10240 | 64 | 415.9 | 8192 | compute | RUN-08a454b4ed |
| DP-04 | WL-01 | decode | 10240 | 64 | 3.866 | 247.4 | memory | RUN-08a454b4ed |
| DP-04 | WL-02 | prefill | 10240 | 64 | 415.9 | 8192 | compute | RUN-08a454b4ed |
| DP-04 | WL-02 | decode | 10240 | 64 | 3.866 | 247.4 | memory | RUN-08a454b4ed |
| DP-04 | WL-03 | prefill | 10240 | 64 | 2630 | 8192 | compute | RUN-08a454b4ed |
| DP-04 | WL-03 | decode | 10240 | 64 | 3.829 | 245.1 | memory | RUN-08a454b4ed |
| DP-04 | WL-06 | single | 10240 | 64 | 543.5 | 8192 | compute | RUN-08a454b4ed |
| DP-04 | WL-07 | single | 10240 | 64 | 543.5 | 8192 | compute | RUN-08a454b4ed |
| DP-04 | WL-08 | single | 10240 | 64 | 3.114 | 199.3 | memory | RUN-08a454b4ed |
| DP-04 | WL-11 | single | 10240 | 64 | 1114 | 8192 | compute | RUN-08a454b4ed |
| DP-05 | WL-01 | prefill | 10240 | 128 | 415.9 | 8192 | compute | RUN-08a454b4ed |
| DP-05 | WL-01 | decode | 10240 | 128 | 3.866 | 494.8 | memory | RUN-08a454b4ed |
| DP-05 | WL-02 | prefill | 10240 | 128 | 415.9 | 8192 | compute | RUN-08a454b4ed |
| DP-05 | WL-02 | decode | 10240 | 128 | 3.866 | 494.8 | memory | RUN-08a454b4ed |
| DP-05 | WL-03 | prefill | 10240 | 128 | 2630 | 8192 | compute | RUN-08a454b4ed |
| DP-05 | WL-03 | decode | 10240 | 128 | 3.829 | 490.2 | memory | RUN-08a454b4ed |
| DP-05 | WL-06 | single | 10240 | 128 | 543.5 | 8192 | compute | RUN-08a454b4ed |
| DP-05 | WL-07 | single | 10240 | 128 | 543.5 | 8192 | compute | RUN-08a454b4ed |
| DP-05 | WL-08 | single | 10240 | 128 | 3.114 | 398.6 | memory | RUN-08a454b4ed |
| DP-05 | WL-11 | single | 10240 | 128 | 1114 | 8192 | compute | RUN-08a454b4ed |
| DP-06 | WL-01 | prefill | 10240 | 34 | 415.9 | 8192 | compute | RUN-08a454b4ed |
| DP-06 | WL-01 | decode | 10240 | 34 | 3.866 | 131.4 | memory | RUN-08a454b4ed |
| DP-06 | WL-02 | prefill | 10240 | 34 | 415.9 | 8192 | compute | RUN-08a454b4ed |
| DP-06 | WL-02 | decode | 10240 | 34 | 3.866 | 131.4 | memory | RUN-08a454b4ed |
| DP-06 | WL-03 | prefill | 10240 | 34 | 2630 | 8192 | compute | RUN-08a454b4ed |
| DP-06 | WL-03 | decode | 10240 | 34 | 3.829 | 130.2 | memory | RUN-08a454b4ed |
| DP-06 | WL-06 | single | 10240 | 34 | 543.5 | 8192 | compute | RUN-08a454b4ed |
| DP-06 | WL-07 | single | 10240 | 34 | 543.5 | 8192 | compute | RUN-08a454b4ed |
| DP-06 | WL-08 | single | 10240 | 34 | 3.114 | 105.9 | memory | RUN-08a454b4ed |
| DP-06 | WL-11 | single | 10240 | 34 | 1114 | 8192 | compute | RUN-08a454b4ed |
| DP-07 | WL-01 | prefill | 40960 | 96 | 415.9 | 32770 | compute | RUN-08a454b4ed |
| DP-07 | WL-01 | decode | 40960 | 96 | 3.866 | 371.1 | memory | RUN-08a454b4ed |
| DP-07 | WL-02 | prefill | 40960 | 96 | 415.9 | 32770 | compute | RUN-08a454b4ed |
| DP-07 | WL-02 | decode | 40960 | 96 | 3.866 | 371.1 | memory | RUN-08a454b4ed |
| DP-07 | WL-03 | prefill | 40960 | 96 | 2630 | 32770 | compute | RUN-08a454b4ed |
| DP-07 | WL-03 | decode | 40960 | 96 | 3.829 | 367.6 | memory | RUN-08a454b4ed |
| DP-07 | WL-06 | single | 40960 | 96 | 543.5 | 32770 | compute | RUN-08a454b4ed |
| DP-07 | WL-07 | single | 40960 | 96 | 543.5 | 32770 | compute | RUN-08a454b4ed |
| DP-07 | WL-08 | single | 40960 | 96 | 3.114 | 299 | memory | RUN-08a454b4ed |
| DP-07 | WL-11 | single | 40960 | 96 | 1114 | 32770 | compute | RUN-08a454b4ed |

## 3. Roofline table: pilot slice

| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-51 | WL-13 | prefill | 1.6 | 0.05 | 33.62 | 0.8 | compute | RUN-1f1006e717 |
| DP-51 | WL-13 | decode | 1.6 | 0.05 | 2.224 | 0.1112 | memory | RUN-1f1006e717 |

## 4. Chart

WL-01 decode, effective GOPS per production design point after the per-operator timing (RUN-08a454b4ed):

```mermaid
xychart-beta
    title "WL-01 decode effective GOPS (RUN-08a454b4ed)"
    x-axis ["DP-01", "DP-02", "DP-03", "DP-04", "DP-05", "DP-06", "DP-07"]
    y-axis "GOPS" 0 --> 600
    bar [247.2, 247.2, 247.1, 247.2, 493.8, 131.4, 371.0]
```

## 5. Findings

- Decode is memory-bound on every point: WL-01 decode has an intensity of 3.866 operations per byte (RUN-9db2c733be), far left of every ridge, so its rate is 247.4 GOPS at 64 GB/s whether the array runs at 1.25 or 1.4 GHz (DP-01, DP-02, RUN-08a454b4ed). Only bandwidth moves it (DP-05, DP-06, DP-07).
- Batch-1 decode on a weight-stationary array has a second ceiling: each 64x64 weight tile serves one token, so the weight-load path, not the MACs, bounds the matrix-vector work. With the 1024-bit load path of ADR-0006 the W4A16 ceiling is about 512 GOPS, twice the 64 GB/s memory roof, so decode stays memory-bound with headroom and DP-05's doubled bandwidth doubles decode (493.8 against 247.2 GOPS, RUN-08a454b4ed). With a 512-bit path the ceiling would sit 3.5% above the memory roof and DP-05 would gain about 4% [A3].
- Prefill, WL-06, WL-07 and WL-11 are compute-bound on the phase roofline (intensities 415.9 to 2630, RUN-08a454b4ed); the array's clock, MAC count and mapped utilisation set time to first token and ResNet-50 throughput. WL-06 and WL-07 run as matrix-vector work on the gemv engine (depthwise and narrow layers under-fill 64-deep tiles), so their effective rate is 256 GOPS at DP-01, a deliberate lower bound (CLIENTNPUIP-AP-DESIGN-SPACE).
- WL-08 (voice focus) is memory-bound at 199.3 GOPS on DP-01 (RUN-08a454b4ed) because its weights are re-read every hop; at 0.0072 GOP per hop its latency stays far below its 2 ms budget (KPI-07).
- The pilot prompt pass is compute-bound at 0.8 GOPS and its decode step memory-bound at 0.1112 GOPS on the 8-bit stream (RUN-1f1006e717), as ADR-0001 expected for a tile fed through its IO pins.
- Sanity check against the survey: REF-intel-npu4 reaches 48 TOPS with 12,288 MACs (CLIENTNPUIP-AP-SOTA-SURVEY); with our utilisation and 64 GB/s its ridge would be near 600 operations per byte [A4], so its decode would be just as memory-bound; the conclusion does not depend on our array size.

## Sources

- [S1] Project file `perf/arch.toml` and CLIENTNPUIP-AP-DESIGN-SPACE: design points, per-engine utilisations and bandwidths.
- [S2] Project files `perf/mapping/ws_map.py` and `perf/mapping/ws-util.csv`, recorded as RUN-b3fbeb82e3: GEMV utilisation of the 64x64 array with a 512-bit and a 1024-bit weight-load path.

## Assumptions

- [A1] The main engine's utilisation is 0.8 on DP-01, DP-02, DP-04 to DP-07 and 0.6 on DP-03, the mapped prefill utilisation times the system factor of CLIENTNPUIP-AP-DESIGN-SPACE (assumptions A8 and A10) [S1]; the pilot's is 0.5.
- [A2] Ridge arithmetic: 10240 × 0.8 ÷ 64, 11468.8 × 0.8 ÷ 64, 10240 × 0.6 ÷ 64, 10240 × 0.8 ÷ 128, 10240 × 0.8 ÷ 34, 40960 × 0.8 ÷ 96 and 1.6 × 0.5 ÷ 0.05 [S1].
- [A3] The gemv engine's utilisation 0.025 is the mapped INT8 matrix-vector utilisation 0.0312 of the 1024-bit path [S2] times the 0.8 system factor; 4-bit weights load four rows per cycle, twice INT8's two, entered as a W4A16 rate of 4 operations per MAC per cycle: 4096 × 4 × 1.25 GHz × 0.025 = 512 GOPS. A 512-bit path loads half as many rows per cycle, so tile loads take twice as long and the ceiling halves to 256 GOPS, 3.5% above the 247.4 GOPS memory roof (RUN-08a454b4ed); DP-05 would then decode at most 256 ÷ 7.777 ≈ 32.9 tokens/s, about 4% above DP-01's 31.78 (RUN-9db2c733be, RUN-08a454b4ed).
- [A4] 48,000 GOPS × 0.8 ÷ 64 GB/s = 600 operations per byte, applying our utilisation and bandwidth to the published peak, not a published ridge.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First roofline from the first production and pilot sweeps |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 runs at the specified 1.25 GHz clock (RUN-08a454b4ed, RUN-1f1006e717); DP-07 four-core configuration; batch-1 weight-load ceiling and the 1024-bit load path (ADR-0006); per-operator effective rates |
| 0.3 | 2026-12-17 | performance-modeler | Re-recorded mapping import RUN-8584d6d199 as RUN-b3fbeb82e3 after formatting the mapping script `perf/mapping/ws_map.py` (ruff format, no code change; `ws-util.csv` unchanged); results unchanged |
