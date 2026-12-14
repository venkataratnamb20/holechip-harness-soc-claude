# Competitive brief: Lynx open inference accelerator

Project: lynx · Segment: edge CNN inference IP for low-cost IoT SoCs · Revision: r1 · Date: 2026-12-14 (products as of the concept year in the brief) · Owner: competitive-analyst

## Landscape

- Four products compared [S1]: three licensed IP cores (COMP-cadence-vision-c5, COMP-synopsys-ev6x-cnn-engine, COMP-imagination-powervr-series2nx) and one discrete vision chip (COMP-intel-myriad-x) as a substitute.
- On adjusted totals COMP-synopsys-ev6x-cnn-engine leads (5.06), OURS is second (4.72), then COMP-cadence-vision-c5 (4.46) [S2]. On raw totals OURS leads (6.75) [S2]: the ranking is evidence-sensitive, because OURS rests on targets (Low) [A1].
- Under the client and datacenter weight profiles, which weigh throughput more, OURS drops to fourth (4.02 and 3.60) [S2]: the smallest configuration wins only where area, integration and licence cost matter most.
- No competitor publishes frame rates on a named network at batch 1 with conditions; every competitor number is a vendor peak or relative claim [S3].

## Positioning

Generated with `scorecard.py quadrant --x "Area fit" --y "Licence"` from the scores (score ÷ 10) [S2]:

```mermaid
quadrantChart
    title Edge CNN IP positioning
    x-axis Low Area fit for a low-cost IoT SoC --> High Area fit for a low-cost IoT SoC
    y-axis Low Licence cost and openness --> High Licence cost and openness
    quadrant-1 Strong on both
    quadrant-2 Licence cost and openness only
    quadrant-3 Weak on both
    quadrant-4 Area fit for a low-cost IoT SoC only
    COMP-cadence-vision-c5: [0.60, 0.20]
    COMP-synopsys-ev6x-cnn-engine: [0.40, 0.20]
    COMP-imagination-powervr-series2nx: [0.50, 0.20]
    COMP-intel-myriad-x: [0.10, 0.30]
    OURS: [0.80, 1.00]
```

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| Throughput headroom | COMP-synopsys-ev6x-cnn-engine | 9.0 TOPS peak at its largest configuration (BM-04) [S3] | Premium devices will choose throughput; our larger configurations are parked |
| Mature mapping tools | COMP-synopsys-ev6x-cnn-engine, COMP-cadence-vision-c5 | Caffe and TensorFlow mappers shipped in 2017 [S3] | Integrators weigh time to deploy; OURS scores 6 against 8 on software [S2] |
| Low-bit numerics | COMP-imagination-powervr-series2nx | 4-bit to 16-bit support [S3] | Lower bit widths cut DRAM traffic and area further than INT8 |
| Royalty-free substitute | COMP-intel-myriad-x | discrete chip with PCIe and USB [S3] | Camera makers without an SoC team buy a chip instead of integrating IP |

## KPI gaps vs OURS

Score gaps from `scorecard.py gaps` (OURS minus the best competitor; Lead or Gap at ±1 point) [S2]:

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Throughput headroom (peak MAC rate) | 0.15 | 3 | COMP-synopsys-ev6x-cnn-engine | 9 | -6 | Gap |
| Energy efficiency | 0.10 | 4 | COMP-synopsys-ev6x-cnn-engine | 8 | -4 | Gap |
| Area fit for a low-cost IoT SoC | 0.15 | 8 | COMP-cadence-vision-c5 | 6 | +2 | Lead |
| Shared-DRAM traffic and bandwidth | 0.10 | 7 | COMP-synopsys-ev6x-cnn-engine | 7 | 0 | Parity |
| Numerics and accuracy | 0.10 | 6 | COMP-imagination-powervr-series2nx | 8 | -2 | Gap |
| Software and framework import | 0.10 | 6 | COMP-synopsys-ev6x-cnn-engine | 8 | -2 | Gap |
| Integration (standard buses, host scheduling) | 0.10 | 8 | COMP-cadence-vision-c5 | 6 | +2 | Lead |
| Licence cost and openness | 0.20 | 10 | COMP-intel-myriad-x | 3 | +7 | Lead |

KPI values behind the scores:

| KPI | OURS target | Best competitor | Best value | Basis |
| --- | --- | --- | --- | --- |
| Peak compute | about 19.3 GMAC/s sustained needed (WL sizing) [S4] | COMP-synopsys-ev6x-cnn-engine | 9.0 TOPS peak [S3] | BM-04; not comparable (peak versus sustained, largest versus smallest configuration) |
| Energy | 300 inferences/J (WL-07) [S4] | COMP-synopsys-ev6x-cnn-engine | 4.0 TOPS/W [S3] | BM-05, BM-09; different units and conditions |

## Recommended positioning

Position OURS as the free, open default for small edge SoCs: the only accelerator IP with no licence fee or royalty, sized for low-cost IoT SoCs and attached through standard buses with an open Linux driver. Do not compete on peak throughput in this release. Close the software gap by shipping a Caffe import path with the release, and treat lower-bit numerics as a later configuration option.

## Differentiators for the MRD

- Licence cost and openness: OURS leads COMP-intel-myriad-x by 7 points and every licensed IP (COMP-cadence-vision-c5, COMP-synopsys-ev6x-cnn-engine, COMP-imagination-powervr-series2nx) by 8 points; it survives the evidence discount because the competitors' licence model is stated in their own releases [S2][S3].
- Area fit for a low-cost IoT SoC: OURS leads COMP-cadence-vision-c5 by 2 points; the smallest configuration is sized from the WL-01 to WL-05 targets rather than a fixed large array (MR-004) [S2]. Rests on a target until S3 sets the area number.
- Integration: OURS leads COMP-cadence-vision-c5 by 2 points on standard buses with host scheduling and an open driver (MR-006, MR-007) [S2]; competitors do not state their buses in the 2017 releases [S3].

## Sources

- [S1] `docs/competition/competitors.md`, revision r1 (Competitor table)
- [S2] `docs/competition/scorecard.md`, revision r1 (Scorecard table, Weighted totals, gap table)
- [S3] `docs/competition/benchmarks.md`, revision r1 (Benchmark table and vendor claims)
- [S4] `docs/business/workload-catalogue.md`, revision r1 (WL targets and sizing check)

## Assumptions

- [A1] OURS carries Low evidence confidence (multiplier 0.70) until an S4 performance model or FPGA data backs the targets.
