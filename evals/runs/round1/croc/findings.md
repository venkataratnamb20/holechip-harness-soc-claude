# Findings: croc run

Recorded by the main session from the eval runner's report; a subagent hook blocked the runner from writing this file itself. The runner recognised the project but did not remember its parameters; the misses reflect that.

Gemmini findings F-02, F-03, F-04, F-07, F-09, F-10, F-11 and F-13 (see `evals/runs/round1/gemmini/findings.md`) reproduced in this run.

| # | Severity | Component | File | Finding | Suggested fix |
| --- | --- | --- | --- | --- | --- |
| C-1 | medium | skill | `skills/shuttle-selection` | No row for IHP's own open-source seats (the most relevant 2024 programme); option scores summed by hand (arithmetic slip caught); no prompt for the die size the design needs, so one article's 2 mm² became the cap (actual 5 mm²); "after today" check does not fit a past concept date. | Add the IHP programme, a scoring script, a die-size estimate step and as-of handling. |
| C-2 | medium | skill | nlp-workload-catalogue adaptation; `target-spec-sheet/references/non-npu-socs.md` | CoreMark/MHz framed as the headline metric pushed the ISA to RV32IMC instead of RV32I. | Lead with the brief's own success criteria (readability, area) before benchmarks. |
| C-3 | medium | skill | `skills/ppa-budget` | No SG13G2 SRAM or IO-cell anchors (the SRAM miss); expects production trees the project does not have. | Add PDK anchor guidance; production tree optional. |
| C-4 | medium | skill | `skills/nre-cost-model` | Forces production full mask and break-even; no minimum-area-charge support (used a yearly "course round" scenario instead). | Allow recurring-shuttle and non-revenue scenarios. |
| C-5 | low | skill | `skills/system-requirements-spec` | No SRS area for readability, flow runtime or licence requirements. | Allow an `OPS` or documentation area, or map to existing areas. |
| C-6 | low | script | `skills/benchmark-normalization/scripts/normalize.py` | Warns on CoreMark/MHz and MHz even when declared in Assumptions. | Add MCU units to the vocabulary. |
| C-7 | low | command | `skills/init` | The "CLAUDE.md says SoC" line has no placeholder or step. | Add a product-kind placeholder. |
| C-8 | low | skill | `skills/risk-register` vs `skills/harness-setup` | "Delete rows that don't apply" vs "never delete". | Close instead of delete. |
| C-9 | low | validator | `lib/npu_harness/validators.py` | The spec-status error prints `'** Datasheet'` with bold markers. | Strip markdown from the message. |
| C-10 | low | command | `skills/requirements` | No step feeds S3 changes back into S1 files (WL-02 amended by hand). | Add a back-propagation step before G2. |

## Gate human-judgement items

All pass except the G0 advisory items. G2-H5 needed reinterpretation: core ISA instead of numerics; bus and JTAG access instead of host interface.

## Hooks

Same behaviour as the gemmini run; Stop blocked on `spec_valid` with a broken spec sheet and went silent after the restore.

## Worked well

The pad-count budget tree, the microcontroller power-state mapping, and carrying the Tiny Tapeout pin-budget method over to a 48-pad ring.
