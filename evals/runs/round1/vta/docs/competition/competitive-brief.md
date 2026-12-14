# Competitive brief: Otter open accelerator

Project: vta · Segment: open and low-cost deep-learning accelerators for research and teaching (edge profile) · Revision: r1 · Date: 2026-12-14 · Owner: competitive-analyst

## Landscape

- Four alternatives were found at the concept date: one open accelerator RTL (COMP-nvidia-nvdla), one open but network-specific FPGA generator (COMP-xilinx-research-finn), one closed USB accelerator (COMP-intel-movidius-neural-compute-stick) and the board's own CPU (COMP-xilinx-zynq-7020-cortex-a9) [S1].
- Adjusted totals are a three-way tie: OURS 5.53, COMP-nvidia-nvdla 5.52 and COMP-xilinx-zynq-7020-cortex-a9 5.50 [S2]. On raw totals OURS leads clearly (7.90 against 6.50) [S2], so the lead depends on unproven targets and the Low evidence multiplier decides the ranking [A1].
- Under the throughput-heavy client and datacenter profiles COMP-nvidia-nvdla leads (5.87 and 6.50) [S2]: OURS wins only when openness and compiler integration carry the weight, which is what the MRD's `Must` needs say.

## Positioning

Generated with `scorecard.py quadrant` (score ÷ 10) [S2]:

```mermaid
quadrantChart
    title Research accelerator positioning
    x-axis Low Openness and modifiability --> High Openness and modifiability
    y-axis Low End-to-end compiler stack integration --> High End-to-end compiler stack integration
    quadrant-1 Strong on both
    quadrant-2 End-to-end compiler stack integration only
    quadrant-3 Weak on both
    quadrant-4 Openness and modifiability only
    COMP-nvidia-nvdla: [0.80, 0.40]
    COMP-xilinx-research-finn: [0.80, 0.40]
    COMP-intel-movidius-neural-compute-stick: [0.00, 0.30]
    COMP-xilinx-zynq-7020-cortex-a9: [0.20, 0.80]
    OURS: [1.00, 1.00]
```

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| Open RTL with far higher throughput | COMP-nvidia-nvdla | 4.6 against our 0.95 ResNet-50 inferences/s at 100 MHz [S3] | Researchers who only need an open design may pick it and write their own compiler path |
| CPU baseline is already compiler-integrated and free | COMP-xilinx-zynq-7020-cortex-a9 | scores 8 on compiler stack and 10 on generality [S2] | If our speedup is small, the CPU is the simpler research target |
| Cheap closed accelerator | COMP-intel-movidius-neural-compute-stick | USD 79 [S1] | Students wanting fast results rather than co-design may choose it |

## KPI gaps vs OURS

Score gaps from `scorecard.py gaps` [S2]:

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| End-to-end compiler stack integration | 0.25 | 10 | COMP-xilinx-zynq-7020-cortex-a9 | 8 | +2 | Lead |
| Openness and modifiability | 0.25 | 10 | COMP-nvidia-nvdla | 8 | +2 | Lead |
| CNN throughput (ResNet-50 basis) | 0.15 | 2 | COMP-nvidia-nvdla | 10 | -8 | Gap |
| Cost and accessibility | 0.15 | 9 | COMP-intel-movidius-neural-compute-stick | 9 | 0 | Parity |
| Generality across networks | 0.10 | 8 | COMP-xilinx-zynq-7020-cortex-a9 | 10 | -2 | Gap |
| Energy efficiency | 0.05 | 3 | COMP-nvidia-nvdla | 9 | -6 | Gap |
| Documentation and community | 0.05 | 6 | COMP-xilinx-zynq-7020-cortex-a9 | 8 | -2 | Gap |

| KPI | OURS target | Best competitor | Best value | Basis |
| --- | --- | --- | --- | --- |
| ResNet-50 inferences/s at 100 MHz | 0.95 [S3] | COMP-nvidia-nvdla | 4.6 [S3] | BM-01, BM-06 |
| Hardware cost to a student | USD 199 board [S4] | COMP-intel-movidius-neural-compute-stick | USD 79 [S1] | competitors.md |

## Recommended positioning

Position OURS as the open, compiler-integrated research accelerator: the only option where the team's compiler, runtime, JIT and driver target an editable HLS design end to end on a student board. Do not compete on throughput; close enough of the gap to beat the board CPU clearly (WL-01), and treat the three-way tie on adjusted totals as a warning that the speedup target must be proven early.

## Differentiators for the MRD

- End-to-end compiler stack integration: OURS leads the best alternative, COMP-xilinx-zynq-7020-cortex-a9, by 2 points, and COMP-nvidia-nvdla and COMP-xilinx-research-finn by 6 (scorecard; MR-001, MR-006) [S2].
- Openness and modifiability: OURS leads COMP-nvidia-nvdla and COMP-xilinx-research-finn by 2 points with editable HLS and parameters (scorecard; MR-004, MR-005, MR-008) [S2].
- Cost and accessibility: parity with COMP-intel-movidius-neural-compute-stick and a lead of 6 points over COMP-nvidia-nvdla, which needs silicon or cloud hardware (scorecard; MR-007) [S2]. Parity, not a lead, against the closed stick.

## Sources

- [S1] `docs/competition/competitors.md` (Competitor table)
- [S2] `docs/competition/scorecard.md` (Scorecard table, Weighted totals, gap table)
- [S3] `docs/competition/benchmarks.md`, BM-01 and BM-06
- [S4] `docs/business/mrd.md`, MR-007

## Assumptions

- [A1] OURS carries Low evidence confidence (multiplier 0.70) until an S4 model or the first board build backs the targets.
