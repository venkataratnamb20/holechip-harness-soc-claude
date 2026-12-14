# Findings: coral-npu, round 2 (updated plugin)

Recorded by the main session from the eval runner's report (a subagent hook blocks findings.md writes). The runner had not seen this SoC's ground truth before; it recognised the brief as Coral NPU and marked recall-biased rows in comparison.md. Init: `--as-of 2025-01-01 --pilot fpga --business-model open-source --pdk other --profile embedded`. G0–G2 passed in auto mode (G1 9/9, G2 8/8); human items answered by the evaluator with caveats (unverified FPGA board prices; openness differentiator rests on one Medium row; most power-state latencies are dashes; production power and area rest on Low-confidence estimates).

| # | Severity | Component | File | Finding | Suggested fix |
| --- | --- | --- | --- | --- | --- |
| R2N-1 | medium | script | `skills/benchmark-normalization/scripts/normalize.py` (lint) | Rejects WL- IDs as the Source of OURS rows, flags project files as dated after as_of, and warns about units already defined in Assumptions. | Accept WL-/MR- IDs for OURS rows, exempt project files, read units from Assumptions. |
| R2N-2 | medium | CLI, skill | `npu-state doctor`; `skills/eda-env-doctor` | An `fpga` pilot gets no FPGA toolchain check. | Probe the FPGA tools when pilot is fpga. |
| R2N-3 | medium | skills, templates | `skills/ppa-budget`, `skills/power-state-spec` | No tree for state-transition latencies, so power-states.md gets dashes or invented numbers. | Add a "Transition latency" tree. |
| R2N-4 | medium | skills | `skills/system-requirements-spec`, `skills/target-spec-sheet` | Nothing prompts for an IP block's architecture parameters (ISA string, VLEN, pipeline); they fell out between S1 and S3. | Add a checklist row for each. |
| R2N-5 | low | validator | target-spec-sheet Basis column | Rejects ADR IDs. | Allow ADR-NNNN. |
| R2N-6 | low | gates | G0, G1 | G0 passes with a one-line CLAUDE.md; G1 has no automated check for the business case's `## S2 refresh`. | Add light checks. |
| R2N-7 | low | script | `skills/ppa-budget/scripts/budget_rollup.py` | Prints float noise (`1.38778e-17`). | Round the output. |
| R2N-8 | low | script | datasheet-mining lint | An undated source falls back to its access date and triggers the as-of warning. | Do not warn on access dates. |
| R2N-9 | low | scorer | `evals/score_phase1.py` | Counts every table with a Verdict column; a Counts table inflated the result until renamed. | Count only the table with GT columns. |
| R2N-10 | info | skill | market-sizing (adoption mode) | Device-shipment anchors cannot be used for design counts. | Explain the conversion or accept it as a limitation. |

## Main misses (comparison.md)

Data memory 8x too large; peak power (100 mW) far above the "few mW" class; FP16/BF16 rejected; the vector ISA and VLEN did not carry over from S1 to S3.

## Hooks

Denied every write to frozen paths (Edit, `sed -i`, redirect, `cp`, python) and Write to `.npu/`; asked before gate record and ECO open; the Stop hook blocked a running stage; `begin S3` refused after G2; S4/G3 refused as not built.

## Round-1 findings re-tested

- Fixed: as-of, pilot, business-model and kind flags; pdk other/none; open-source market and NRE models; tiny-ML workloads; the Bash guard; frozen_intact; stub gates refused; ECO `--paths`; the compete business-case step; back-propagation; score_options.py; the untagged scorecard-totals line (0 evidence defects); the begin-S3-after-G2 hole.
- Not exercised: BrokenPipe and frames/s units.

## Worked well

Adoption mode and the NRE kind/adoption blocks, the "Not applicable" FPGA path with score_options.py, non-LLM workload classes, non-scorecard differentiators plus the agreed line, the business-case S2 refresh, the S3 order with back-propagation (ADR-0004, WL-13 INT8→INT4), the G1/G2 human items, frozen_intact and the hooks.
