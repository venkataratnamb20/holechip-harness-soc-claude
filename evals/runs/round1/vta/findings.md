# Findings: vta run

Recorded by the main session from the eval runner's report; a subagent hook blocked the runner from writing this file itself. The runner recognised the project from the brief, so value agreement in this run is weak evidence (contamination).

## Findings specific to the vta run

| # | Severity | Component | File | Finding | Suggested fix |
| --- | --- | --- | --- | --- | --- |
| V-01 | high | eval | `evals/runs/round1/vta/comparison.md` | Values likely contaminated by recognising the design. | Weight process quality over value match for this run. |
| V-03 | medium | skill | `skills/eda-env-doctor` | Does not see vendor FPGA and HLS tools needed by an FPGA-first project. | Add an FPGA profile with its tools as optional checks. |
| V-04 | medium | skill | `skills/harness-setup` step 4 vs `skills/risk-register` pitfall | harness-setup says delete seed risks; risk-register says never delete risks. | Say "close seed risks that do not apply". |
| V-08 | low | validator | `lib/npu_harness/validators.py` (`_spec_header_issues`) | The error message shows `'** Datasheet'`. | Clean up the message. |
| V-12 | medium | skill | `skills/benchmark-normalization` | No "baseline" product row for CPU-speedup targets. | Allow a baseline row and speedup metrics. |
| V-14 | low | skill | `skills/ppa-budget` | "Every metric has a production tree" is not enforced and does not fit a parameterised product. | Make the production tree optional when the product is configurable IP. |

## Findings shared with the coral-npu run

F-02 to F-22 in `evals/runs/round1/coral-npu/findings.md` apply to this run too. The highest-impact ones here:

| # | Severity | Component | File | Finding |
| --- | --- | --- | --- | --- |
| F-05 | high | skills | nlp-workload-catalogue, benchmark-normalization, competitor-scorecard | No adaptation for non-LLM ML workloads; MLPerf Tiny missing. |
| F-07 | high | skills | product-ideation, market-sizing, business-case, nre-cost-model | No open-source or royalty-free business model. |
| F-08 | medium | init, CLI | `skills/init`, `lib/npu_harness/cli_state.py` | Only open PDKs; an FPGA-first project cannot describe itself. |

## Gate human-judgement items

- G0-H5 (tracker decision): fail (advisory).
- G1-H4 and G2-H5 pass only if the shuttle and PDK wording is adapted to an FPGA board.
- Auto mode never asked G2-H7 (change control).

## Worked well

- CLIs, validators and hooks behaved as the contract says; scripts carried evidence tags through; the trace matrix came out complete.
