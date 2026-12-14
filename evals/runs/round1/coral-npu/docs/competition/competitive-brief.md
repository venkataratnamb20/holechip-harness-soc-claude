# Competitive brief: Wren open NPU

Project: coral-npu · Segment: wearable, hearable and IoT SoC NPUs (edge profile) · Revision: r1 · Date: 2026-12-14 · Owner: competitive-analyst

## Landscape

- Four products announced by the concept year sell into always-on wearable and IoT ML in the sources read: two licensable NPU IPs (COMP-arm-ethos-u85, COMP-ceva-neupro-nano-npn64) and two devices (COMP-stmicroelectronics-stm32n6-neural-art, COMP-syntiant-ndp120) [S1].
- On adjusted totals OURS ranks first (5.84), then COMP-ceva-neupro-nano-npn64 (3.74) and COMP-arm-ethos-u85 (3.43) [S2]. The lead rests on targets, not silicon: OURS carries Low confidence [A1].
- The ranking does not depend on the multipliers: with all multipliers at one, OURS still leads (8.35 against 4.90) [S2]. It does depend on the weights: the openness criterion alone contributes 2.0 of the OURS raw total [S2].
- Only one competitor has an audited energy figure at this power class: 49.59 uJ per keyword-spotting inference, system level [S3].
- No product in the set is open or royalty-free, and none is programmed as a standard ISA in plain C [S1].

## Positioning

Generated with `scorecard.py quadrant` (score ÷ 10) [S2]:

```mermaid
quadrantChart
    title Wearable NPU positioning
    x-axis Low Always-on energy per inference --> High Always-on energy per inference
    y-axis Low Openness and licence terms --> High Openness and licence terms
    quadrant-1 Strong on both
    quadrant-2 Openness and licence terms only
    quadrant-3 Weak on both
    quadrant-4 Always-on energy per inference only
    COMP-arm-ethos-u85: [0.50, 0.10]
    COMP-ceva-neupro-nano-npn64: [0.50, 0.10]
    COMP-stmicroelectronics-stm32n6-neural-art: [0.60, 0.00]
    COMP-syntiant-ndp120: [0.20, 0.00]
    OURS: [1.00, 1.00]
```

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| Incumbent IP with transformer support and a standard bus | COMP-arm-ethos-u85 | transformer support and up to six AXI interfaces stated; scores 8 and 9 [S1][S2] | Wearable SoC vendors already license its host CPUs; design-in friction is low |
| Throughput lead | COMP-stmicroelectronics-stm32n6-neural-art | 600 GOPS claimed, OURS scores 5 against 10 [S2][S4] | Vision-heavy glasses may prefer raw throughput |
| Measured always-on energy | COMP-syntiant-ndp120 | 35.29 uJ per keyword inference in low-power mode [S3] | Sets the bar our WL-01 target must beat with silicon, not with a target |
| Low-bit weights and sparsity | COMP-ceva-neupro-nano-npn64 | 4-bit weights and 2x sparse speed-up claimed [S5] | Could beat our energy per inference if our numerics stay at INT8 |

## KPI gaps vs OURS

Score gaps from `scorecard.py gaps` (OURS minus the best competitor; Lead or Gap at ±1 point) [S2]:

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Always-on energy per inference (WL-01, WL-04) | 0.25 | 10 | COMP-stmicroelectronics-stm32n6-neural-art | 6 | +4 | Lead |
| Vision and audio throughput (peak compute, latency) | 0.10 | 5 | COMP-stmicroelectronics-stm32n6-neural-art | 10 | -5 | Gap |
| Transformer and small-model support | 0.10 | 8 | COMP-arm-ethos-u85 | 8 | 0 | Parity |
| Openness and licence terms | 0.20 | 10 | COMP-arm-ethos-u85 | 1 | +9 | Lead |
| Software: framework import and programmability | 0.20 | 7 | COMP-arm-ethos-u85 | 6 | +1 | Lead |
| Integration as IP and scalability | 0.10 | 8 | COMP-arm-ethos-u85 | 9 | -1 | Gap |
| Security and memory safety | 0.05 | 7 | COMP-arm-ethos-u85 | 3 | +4 | Lead |

KPI values behind the scores:

| KPI | OURS target | Best competitor | Best value | Basis |
| --- | --- | --- | --- | --- |
| Keyword-spotting energy per inference | <= 10 uJ, NPU core [S6] | COMP-syntiant-ndp120 | 35.29 uJ, system [S3] | WL-01, BM-02, BM-07 |
| Peak compute | not set until S3 | COMP-stmicroelectronics-stm32n6-neural-art | 0.6 TOPS claimed [S4] | BM-05 |

## Recommended positioning

Position OURS as the open, royalty-free, standard-ISA NPU for always-on wearables: the only option a partner can adopt without a licence and program in plain C through one open compiler. Treat energy as parity-to-lead that S4 must prove, because the competitor figure is measured and ours is a target. Close the throughput gap only as far as glasses vision needs; do not chase peak compute.

## Differentiators for the MRD

- Openness and licence terms: OURS leads COMP-arm-ethos-u85 and COMP-ceva-neupro-nano-npn64 by 9 points; both are licensed IP and the devices are proprietary (scorecard; MR-008; competitors.md) [S2].
- Software and programmability: OURS leads COMP-arm-ethos-u85 by 1 point with plain-C programming on a standard RISC-V ISA and one open compiler path; marginal, survives only if the importer coverage of MR-007 holds (scorecard; MR-006, MR-007) [S2].
- Security and memory safety: OURS leads every competitor by 4 points because none states it at this class (scorecard; MR-010) [S2].
- Always-on energy per inference: OURS leads by 4 points on targets only (WL-01, BM-07 against BM-02); not a claim until an S4 model or silicon backs it [S2][A1].

## Sources

- [S1] `docs/competition/competitors.md` (Competitor table)
- [S2] `docs/competition/scorecard.md` (Scorecard table, Weighted totals, gap table)
- [S3] `docs/competition/benchmarks.md`, BM-01 and BM-02 (NDP120 MLPerf Tiny keyword spotting)
- [S4] `docs/competition/benchmarks.md`, BM-05 (STM32N6 peak compute claim)
- [S5] Ceva press release via Edge AI and Vision Alliance, 2024-06-24, https://www.edge-ai-vision.com/2024/06/ceva-extends-its-smart-edge-ip-leadership-adding-new-tinyml-optimized-npus-for-aiot-devices-to-enable-edge-ai-everywhere/
- [S6] `docs/business/workload-catalogue.md`, WL-01

## Assumptions

- [A1] OURS carries Low evidence confidence (multiplier 0.70) until an S4 performance and power model or silicon backs the targets.
