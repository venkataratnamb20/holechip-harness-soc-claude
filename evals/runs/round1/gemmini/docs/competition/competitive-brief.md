# Competitive brief: Heron accelerator generator

Project: heron · Segment: open and research DNN accelerators for SoC research (as of the concept year) · Revision: r1 · Date: 2026-12-14 · Owner: competitive-analyst

## Landscape

- Six competitor products or configurations compared (`competitors.md`) [S1]: two NVDLA configurations, VTA, Edge TPU, Ethos-N77 and Eyeriss.
- On adjusted totals OURS ranks first (5.84) ahead of COMP-nvidia-nvdla-2048-mac (4.89) [S2]; on raw totals the order is the same (8.35 against 5.75) [S2], and across the three audience profiles OURS stays first (5.53 to 6.12) [S2]. The lead rests on targets (Low confidence) [A1].
- No competitor documents running under an OS with virtual memory inside a RISC-V SoC [S1]; NVDLA is the strongest open alternative on configurability and efficiency.

## Positioning

Generated with `scorecard.py quadrant` (score ÷ 10) [S2]:

```mermaid
quadrantChart
    title Research accelerator positioning
    x-axis Low Performance efficiency --> High Performance efficiency
    y-axis Low SoC integration realism --> High SoC integration realism
    quadrant-1 Strong on both
    quadrant-2 SoC integration realism only
    quadrant-3 Weak on both
    quadrant-4 Performance efficiency only
    COMP-nvidia-nvdla-2048-mac: [1.00, 0.30]
    COMP-nvidia-nvdla-32-mac: [0.23, 0.30]
    COMP-apache-vta: [0.20, 0.20]
    COMP-google-edge-tpu: [0.60, 0.10]
    COMP-arm-ethos-n77: [0.50, 0.40]
    COMP-mit-eyeriss: [0.40, 0.10]
    OURS: [0.50, 1.00]
```

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| Efficiency and configurability lead | COMP-nvidia-nvdla-2048-mac | 924 inferences/s/W on ResNet-50 at INT8 (BM-01) [S3]; MAC array 8–64 by 4–64 [S1] | Researchers may pick NVDLA and add their own SoC glue |
| Mature compiler stack | COMP-apache-vta | TVM stack [S1] | Software coverage decides course and research adoption |
| Commercial efficiency bar | COMP-google-edge-tpu | 4 TOPS at 2 W [S1] | Sets the efficiency readers expect from any accelerator paper |

## KPI gaps vs OURS

Score gaps from `scorecard.py gaps` (OURS minus the best competitor; Lead or Gap at ±1 point) [S2]:

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| SoC integration realism | 0.25 | 10 | COMP-arm-ethos-n77 | 4 | +6 | Lead |
| Configurability for design-space exploration | 0.20 | 8 | COMP-nvidia-nvdla-2048-mac | 9 | -1 | Gap |
| Software stack and full-network support | 0.15 | 8 | COMP-apache-vta | 8 | 0 | Parity |
| Performance efficiency | 0.15 | 5 | COMP-nvidia-nvdla-2048-mac | 10 | -5 | Gap |
| Openness and licence | 0.10 | 10 | COMP-apache-vta | 9 | +1 | Lead |
| Evaluation infrastructure | 0.10 | 9 | COMP-mit-eyeriss | 6 | +3 | Lead |
| Small default configuration area | 0.05 | 8 | COMP-nvidia-nvdla-32-mac | 10 | -2 | Gap |

KPI values behind the scores:

| KPI | OURS target | Best competitor | Best value | Basis |
| --- | --- | --- | --- | --- |
| End-to-end speedup over host on ResNet-50 | at least 100x (MR-007) | none reported | n/a | WL-01, BM-05 |
| ResNet-50 inferences/s/W | no target set in S1 | COMP-nvidia-nvdla-2048-mac | 924 [S3] | BM-01 |

## Recommended positioning

Position Heron as the open accelerator generator for **system-level** research: the only one that runs full networks under Linux with virtual memory inside a RISC-V SoC, backed by fast FPGA simulation and a taped-out default. Do not claim efficiency leadership: NVDLA's estimates lead by a wide margin [S3], and S3 should set an efficiency target only after the S4 model.

## Differentiators for the MRD

- SoC integration realism: OURS leads COMP-arm-ethos-n77 by 6 points and COMP-nvidia-nvdla-2048-mac by 7 points (scorecard; MR-002, MR-003, WL-08; competitors.md interfaces) [S2].
- Evaluation infrastructure: OURS leads COMP-mit-eyeriss by 3 points with FPGA-accelerated full-network simulation plus a taped-out default (scorecard; MR-009, IDEA-02) [S2].
- Openness and full-network software together: OURS leads on openness by 1 point over COMP-apache-vta and matches its software score, while the higher-efficiency COMP-nvidia-nvdla-2048-mac trails by 4 points on software (scorecard; MR-004, MR-005, MR-011) [S2].

## Sources

- [S1] `docs/competition/competitors.md` (Competitor table)
- [S2] `docs/competition/scorecard.md` (Scorecard table, Weighted totals, gap table)
- [S3] `docs/competition/benchmarks.md` (Benchmark table)

## Assumptions

- [A1] OURS carries Low evidence confidence (multiplier 0.70) until an S4 performance model or silicon backs the targets.
