# Competitive brief: Wren open NPU IP

Project: wren · Segment: always-on edge NPU IP for wearable, hearable and IoT SoCs (MRD) · Revision: r1 · Date: 2026-12-14 · As of: 2025-01-01 · Owner: competitive-analyst

## Landscape

- Six products found for the segment as of 2025-01-01 (`competitors.md`) [S1]: four licensed IP blocks (Arm Ethos-U85, Ceva NeuPro-Nano, Cadence Neo, SiFive Intelligence X390), one open-source IP (NVIDIA NVDLA) and one always-on chip used as an energy reference (Syntiant NDP120).
- On adjusted totals COMP-ceva-neupro-nano-npn64 leads at 5.40, then OURS at 5.25 and COMP-arm-ethos-u85 at 4.90 [S2]. OURS has the highest raw total (7.50) [S2] but its evidence is a target, so it ranks second [A1].
- No competitor energy-per-inference value on the MLPerf Tiny basis was read in this run [S3]; every product's energy score is a judgement, so the energy comparison is the weakest part of this brief.

## Positioning

Generated with `scorecard.py quadrant --x Energy --y Licence` from the scorecard (score ÷ 10) [S2]:

```mermaid
quadrantChart
    title Energy versus openness
    x-axis Low Energy per inference --> High Energy per inference
    y-axis Low Licence terms and openness --> High Licence terms and openness
    quadrant-1 Strong on both
    quadrant-2 Licence terms and openness only
    quadrant-3 Weak on both
    quadrant-4 Energy per inference only
    COMP-arm-ethos-u85: [0.70, 0.30]
    COMP-ceva-neupro-nano-npn64: [0.70, 0.30]
    COMP-cadence-neo-npu: [0.60, 0.30]
    COMP-sifive-intelligence-x390: [0.40, 0.30]
    COMP-nvidia-nvdla: [0.30, 0.90]
    OURS: [0.70, 1.00]
```

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| Self-sufficient tiny NPU that runs control code without a companion MCU | COMP-ceva-neupro-nano-npn64 | press release [S1]; leads the adjusted totals [S2] | The same always-on pitch as Wren, with Medium evidence today |
| Mature toolchain and Cortex-M ecosystem | COMP-arm-ethos-u85 | scores 8, equal to the OURS target, on software [S2] | SoC teams already use Arm's flow; switching cost is high |
| Widest configuration range | COMP-cadence-neo-npu | 256 to 32K MACs [S1]; scores 9 against OURS 7 on configurability [S2] | One licence covers always-on and larger designs |
| Open RTL already exists | COMP-nvidia-nvdla | open-source RTL [S1] | Openness alone is not unique; the open compiler and always-on focus must be |

## KPI gaps vs OURS

Score gaps from `scorecard.py gaps` (OURS minus the best competitor; Lead or Gap at one point or more) [S2]:

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Latency per inference (MLPerf Tiny tasks) | 0.20 | 8 | COMP-cadence-neo-npu | 10 | -2 | Gap |
| Energy per inference (uJ) | 0.25 | 7 | COMP-arm-ethos-u85 | 7 | 0 | Parity |
| Always-on and sleep power | 0.15 | 8 | COMP-ceva-neupro-nano-npn64 | 8 | 0 | Parity |
| Memory footprint (on-chip SRAM, flash) | 0.10 | 6 | COMP-ceva-neupro-nano-npn64 | 8 | -2 | Gap |
| Accuracy at the deployed precision | 0.10 | 7 | COMP-cadence-neo-npu | 8 | -1 | Gap |
| Software (tiny ML runtimes, model coverage) | 0.10 | 8 | COMP-arm-ethos-u85 | 8 | 0 | Parity |
| IP deliverables and configurability | 0.05 | 7 | COMP-cadence-neo-npu | 9 | -2 | Gap |
| Licence terms and openness | 0.05 | 10 | COMP-nvidia-nvdla | 9 | +1 | Lead |

KPI values behind the scores:

| KPI | OURS target | Best competitor | Best value | Basis |
| --- | --- | --- | --- | --- |
| Peak INT8 at 256 MACs | 0.512 TOPS [S3] | COMP-cadence-neo-npu | 0.64 TOPS, optimistic [S3] | BM-03, BM-08 |
| Energy per inference, keyword spotting | 10 µJ or less [S3] | n/a | n/a | WL-01, BM-06 |
| Always-on average power | 1 mW or less [S3] | n/a | n/a | WL-15, BM-07 |

## Recommended positioning

Position Wren as the open, royalty-free always-on NPU with an open compiler from mainstream frameworks: equal to the licensed leaders on the energy and power targets, ahead on licence terms and openness, behind Cadence on configurability and Ceva on memory footprint. The raw lead does not survive the evidence discount [A1], so the energy target must be backed by a performance model in S4 before it is claimed, and the Syntiant and Ceva energy results should be read before G2.

## Differentiators for the MRD

The scorecard shows one lead for OURS, so the other bullets use stated non-scorecard axes or a lead over a named subset:

- Licence terms and openness: OURS leads every licensed competitor by seven points and COMP-nvidia-nvdla by one (royalty-free RTL and compiler) [S2].
- Open compiler from mainstream frameworks: OURS scores 8 on software against 3 for the only open competitor, COMP-nvidia-nvdla, and matches COMP-arm-ethos-u85 [S2]; lead over the open-IP subset.
- One open ISA for control, vector and matrix (non-scorecard axis: openness of the programming model): the licensed blocks need a host core or a proprietary NPU ISA [S1], while Wren's control core runs plain C (MR-007).
- Always-on without a host core: OURS ties COMP-ceva-neupro-nano-npn64 at 8 and leads the other four on always-on power by two to five points [S2]; lead over a named subset.

## Sources

- [S1] `docs/competition/competitors.md` (Competitor table), revision r1, 2026-12-14
- [S2] `docs/competition/scorecard.md` (Scorecard table, Weighted totals, gap table), revision r1, 2026-12-14
- [S3] `docs/competition/benchmarks.md` (Benchmark table), revision r1, 2026-12-14

## Assumptions

- [A1] OURS carries Low evidence confidence (the scorecard's multiplier for Low) until an S4 performance model or silicon backs the targets.
