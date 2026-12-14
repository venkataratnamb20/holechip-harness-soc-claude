# Business case: Heron accelerator generator

**Project:** heron
**Revision:** r2
**Date:** 2026-12-14
**Status:** Draft
**Owner:** product-manager
**Decision requested at:** G1 Concept approval

## Problem

Accelerators are evaluated in isolation, with idealised memory, no OS, no virtual memory and no realistic host, and the lab has seen conclusions change once the accelerator sits in a real SoC [S1]. Researchers, students and instructors lack an open platform that captures these effects end to end (IDEA-01) [S1].

## Solution

An open, parameterised systolic-array accelerator generator inside the lab's RISC-V SoC generator, attached through the coprocessor port, with virtual-memory support, a model-import path and a C kernel interface; its default configuration is taped out on the lab's shared test chip (IDEA-02) [S1]. It is judged on the workloads WL-01 to WL-10, led by end-to-end speedup over the host on full networks [S2].

## Why now

- Open RISC-V SoC generators and FPGA-accelerated cloud simulation exist in the lab at the concept date [S1].
- Open accelerators of the time are standalone or FPGA-only, so the system-level gap is open (see Competition summary) [S5].
- Deep-learning chipset shipments are forecast to grow from 164.9 M units in 2018 to more than 2.9 B a year by 2025, so industry wants ML-SoC answers [S6].

## Market

Value-equivalent, not revenue (open licence): academic adoption SOM USD 0.29 M to 1.15 M a year, industry prototyping SOM USD 67.5 K a year; confidence Low [S3].

## Competition summary

S2 result (`docs/competition/competitive-brief.md`, `docs/competition/scorecard.md`) [S5]: OURS ranks first on both raw (8.35) and confidence-adjusted (5.84) totals, ahead of COMP-nvidia-nvdla-2048-mac (5.75 raw, 4.89 adjusted); the lead rests on targets, not silicon. OURS leads on SoC-integration realism and evaluation infrastructure; COMP-nvidia-nvdla-2048-mac leads on configurability and efficiency (924 inferences/s/W on ResNet-50, an estimate) [S5]. COMP-google-edge-tpu and COMP-arm-ethos-n77 bound the commercial end. Earlier S1 view: standalone (NVDLA [S7]) or FPGA-only (VTA [S8]) designs.

## Costs

| Item | Value | Source |
| --- | --- | --- |
| Test-chip path (generator plus default configuration on the shared FinFET die) | USD 232 K to 412 K, base USD 322.25 K [S4] | NRE model, sensitivity table |
| FPGA-only fallback | USD 169.40 K [S4] | NRE model |
| Adopter's own chip (reference, not ours) | USD 18.27 M [S4] | NRE model, estimates not quotes |

## Revenue scenarios

There is no sales revenue [S1]. The scenarios compare the test-chip NRE with the yearly adoption value it unlocks: years to recover = test-chip NRE ÷ academic SOM value [A1].

| Scenario | Academic SOM value a year | Years of adoption value to match the test-chip NRE |
| --- | --- | --- |
| Low | USD 288 K [S3] | 1.1 [S3][S4][A1] |
| Base | USD 720 K [S3] | 0.45 [S3][S4][A1] |
| High | USD 1.15 M [S3] | 0.28 [S3][S4][A1] |

These ignore the ramp before year 3 and the fact that value accrues to adopters, not to the lab [A1].

## Risks

Top risks, kept in `docs/program/risk-register.md`:

- RISK-007: the lab's tapeout slot slips, delaying silicon evidence.
- RISK-008: the harness PDK flag names an open PDK while the test chip uses a commercial node.
- RISK-009: adoption below the market-sizing assumptions.
- RISK-010: host-side layers cap end-to-end speedup below the WL-01 target.
- RISK-003: unsourced numbers drive requirements (several market inputs are assumptions).

## Recommendation

**Go with conditions** for the generator and test chip; **No-go** for any commercial chip (outside the academic mission).

- Generator and test chip: Go, provided (1) G1 confirms at least three differentiators against S2 competitors with `COMP-` evidence, and (2) by G2 the default configuration's area estimate fits the lab's slot of 2 mm2 [S4] with the margin in the PPA budget.
- Commercial chip: No-go; industry adopters build their own (reference cost USD 18.27 M [S4]).

## Sources

- [S1] Project Heron concept brief, concept date 2019 (project input `brief.md`).
- [S2] Project file `docs/business/workload-catalogue.md`, revision r1: WL-01 to WL-10.
- [S3] Project file `docs/business/market-sizing.md`, revision r1: segment ranges and sensitivity.
- [S4] Project file `docs/business/nre-cost-model.md`, revision r1: scenarios and sensitivity.
- [S5] Project files `docs/competition/competitive-brief.md` and `docs/competition/scorecard.md`, revision r1 (S2).
- [S7] NVIDIA, "NVDLA Primer", http://nvdla.org/primer.html (accessed 2026-12-14).
- [S8] T. Moreau et al., VTA, arXiv:1807.04188, 2018-07-11, https://arxiv.org/abs/1807.04188 (accessed 2026-12-14).
- [S6] Edge AI and Vision Alliance (Tractica data), 2019-05-07, https://www.edge-ai-vision.com/2019/05/deep-learning-chipset-shipments-to-increase-to-2-9-billion-units-annually-by-2025/ (accessed 2026-12-14).

## Assumptions

- [A1] Method: simple ratio of one-time cost to yearly value-equivalent; ignores ramp, cost of capital and who captures the value; rounded to two significant digits.
