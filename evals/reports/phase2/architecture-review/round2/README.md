# Architecture evaluation, round 2 (after the 0.6.0 rework)

17 December 2026 · plugin 0.6.0 · [round 1](../README.md)

This round tests whether fixing the plugin and reworking the examples answered the round-1 reviews. It ran in three steps:
1. The plugin was hardened to 0.6.0. That fixed the 16 harness defects of round 1 and the defects the rework agents hit (see `CHANGELOG.md`).
2. Five agents reworked one example each against its review and the stricter gates.
3. Five fresh reviewers, who had not seen the earlier work, reviewed each project again on the same 40-point rubric. They scored before reading the round-1 review, then added a "Since round 1" section.

## Results

| Example | Round 1 | Round 2 | G3 review | G4 review (pre-review) |
| --- | --- | --- | --- | --- |
| [adas-vision-soc](adas-vision-soc.md) | 21 | **26** | fail | fail |
| [client-npu-ip](client-npu-ip.md) | 20 | **25** | fail | fail |
| [edge-llm-m2](edge-llm-m2.md) | 25 | **26** | fail | pass with conditions |
| [secure-iot-mcu](secure-iot-mcu.md) | 23 | **29** | fail | fail |
| [smart-camera-soc](smart-camera-soc.md) | 23 | **28** | pass with conditions | fail |
| **Mean** | **22.4** | **26.8** | | |

Every project passes all 19 automated G3 checks and all 14 G4 checks. `npu-gate ci`, run freshness, lint, the register map, the UPF drafts and the golden tests are clean in every project.

Every KPI the reviewers re-derived by hand matched its run: at least three per project, seven for secure-iot-mcu, plus its listening current.

Two reviewers raised a criterion by one after reading round 1, to keep the scale consistent:
- secure-iot-mcu, criteria 7 and 8 (from 27 before reading);
- smart-camera-soc, criterion 8 (from 27 before reading).

The mean before reading round 1 is 26.2.

## Rubric

| Criterion | adas | client | edge | secure | smart | Round 2 mean | Round 1 mean |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 State-of-the-art coverage | 3 | 3 | 3 | 4 | 3 | 3.2 | 2.8 |
| 2 Candidate diversity, selection rigour | 4 | 3 | 3 | 4 | 3 | 3.4 | 3.0 |
| 3 Specification compliance | 3 | 3 | 3 | 3 | 4 | 3.2 | 3.2 |
| 4 Model fidelity | 3 | 3 | 3 | 4 | 3 | 3.2 | 2.2 |
| 5 Numerics and golden-model coverage | 3 | 3 | 3 | 3 | 4 | 3.2 | 2.0 |
| 6 ISA, programming model, HW/SW partition | 3 | 3 | 4 | 3 | 4 | 3.4 | 3.0 |
| 7 Micro-architecture completeness | 3 | 3 | 3 | 4 | 3 | 3.2 | 2.6 |
| 8 Verification, DFT and PD plans | 4 | 4 | 4 | 4 | 4 | 4.0 | 3.6 |
| **Total (of 40)** | **26** | **25** | **26** | **29** | **28** | **26.8** | **22.4** |

## What the rework fixed

The reviewers confirmed these against the evidence:
- **Golden models (2.0 → 3.2):**
  - every data-transforming command has a golden function, with vectors at production sizes;
  - the softmax outputs check their row sums;
  - the reviewers' own numpy and OpenSSL references agree. The one exception is CCM with 64 KiB of associated data, refused by a limit documented only in the code.
- **Model fidelity (2.2 → 3.2):**
  - every design point is at the frozen clock and MAC count;
  - time is costed per operator;
  - energy is at the supply and the worst-case corner where the targets are;
  - technology constants are sourced rather than taken from the budget;
  - die area is kept separate from cell area.
- **Micro-architecture (2.6 → 3.2):**
  - every port names its counterpart;
  - sign-offs are recorded;
  - registers, clocks and crossings are complete enough to check;
  - the power intent follows the power states: the keyword-spotting path stays on while listening, a doorbell wakes the core from Retention, the safety path works in standby, and the DRAM reset and clock-enable pins are held through retention.
- **Accumulator storage and safety mechanisms:** where round 1 found them missing, they are now designed.

## Why no project passes G3 yet

The remaining blockers fall into five themes:

1. **No accuracy evidence for the chosen quantisation (G3-H10), in all five projects.**
   - adas-vision-soc: three networks have no INT8 accuracy figure.
   - client-npu-ip: the 98 % Phi-4-mini requirement has no result behind it.
   - edge-llm-m2: SpinQuant used a different datapath.
   - secure-iot-mcu: the NPU carries no activation zero points, so TFLite INT8 models cannot run bit-exactly.
   - smart-camera-soc: WL-04 has no accuracy figure.

   This needs the quantised models run through the golden functions, or cited results that match the datapath. S4 does not yet ask for either.
2. **Survey depth.** Licensable NPU IP is missing (client), and so are the 2025–26 edge-LLM co-processors (edge). One "undisclosed" claim was contradicted by a published paper (client).
3. **Gaps in the programming model.**
   - adas-vision-soc: per-channel requantisation values are not carried.
   - secure-iot-mcu: activation zero points are missing.
   - smart-camera-soc: there is no microcode loading path.
   - client-npu-ip: there is no firmware-fallback data path.
4. **Interfaces and sequencing.**
   - adas-vision-soc: the LPDDR4X pins are incomplete.
   - smart-camera-soc: the self-refresh acknowledge and per-domain reset ports are missing, and the standby exit order cannot work.
   - client-npu-ip: the always-on domain leaks more than the Off budget allows, and the debug port hangs the bus when its domain is off.
   - edge-llm-m2: maximum power is computed at average utilisation.
5. **Margins that rest on assumptions.**
   - adas-vision-soc: costing per layer and adding ECC bandwidth make KPI-07 fail at 11.38 ms.
   - secure-iot-mcu: the die headroom assumes 97 % placement density.
   - smart-camera-soc: package power assumes a low-confidence 0.5 pJ/op.

Every reviewer also found rework notes marking items "Closed" that the evidence does not support. An author's self-assessment is not evidence, which is why the human-judgement items stay with an independent reviewer.

## Harness defects from round 2

Fixed during round 2 (`fix/gates2`, `fix/perf2`, `fix/upf2`):
- revision-history rows are not citations;
- IDs retired in prose are accepted;
- `npu-trace evidence --strict` skips frozen files;
- PD-plan items are matched exactly;
- `rtl/regs/**` is frozen at G4;
- engines may have zero area, and engine selectors can name a phase;
- no bytecode caches are left in the template;
- PMIC-switched rails, a ground-net option, and `analog:` and `sram:` exceptions in the UPF drafter;
- source files are named by their content, and sources can be recorded as undated;
- the operating-point rule no longer binds interface clocks;
- off-chip budget leaves, the `configurable` dataflow and CDC rows from `async` inputs are accepted.

Still open, for the next version:

| Area | Defect |
| --- | --- |
| Numerics | No S4 step or check asks for the accuracy of the quantised workload. Nothing checks that the programming model carries zero points, per-channel scales or activation tables. Golden coverage judges only reduction length. The template's RoPE lacks Llama 3 frequency scaling. |
| Performance model | An `ops` workload can model a whole network as one operator without a warning. Operators never overlap, and there is one static power per point. There is no maximum-activity power metric and no per-precision peak. `npu-perf --no-record` refuses an arch file outside the project, so read-only what-ifs are impossible. |
| Gates | The operating-point check is silent when no spec row fixes the engine clock. An ISA row can stand in for a KPI on a Must performance requirement. No check ties Off and Retention budgets to the domains powered in each state, or flags external bus ports of switched domains. `regmap_valid` does not require registers behind APB ports. `clocks_valid` does not check reset coverage per block and clock. A VP row takes a single block. Competitor coverage is a wording test. Evaluation reports are accepted as project sources. |
| Power intent | The drafted UPF has no level shifters and no power-state table. An IO-retention domain is forced to `Switchable: No`. |
| Register map | `npu-lint` reports SystemRDL clean without compiling it (no compiler is installed) and does not say so. |
| Reviewing | The gate-reviewer agent has no read-only way to run the golden-model tests. |

## Bottom line

The rework raised every project, from a mean of 22.4 to 26.8 out of 40. The largest gains are in what the round-1 harness fixes targeted: golden coverage, model fidelity and micro-architecture.

smart-camera-soc now passes G3 with conditions, and edge-llm-m2's G4 pre-review passes with conditions. No project is ready to record G3.

The dominant remaining blocker, accuracy evidence for the chosen quantisation, is one the harness does not yet ask for. It is the first item for the next version, ahead of the programming-model and interface checks above.
