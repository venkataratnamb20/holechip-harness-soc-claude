# Phase 1 evaluation summary

| Run | Kind | Score | Gate checks | Category coverage | Accuracy | Untagged numbers | Trace | Verdicts (match / 2x / off / missing / n/a) | Findings (H / M / L) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| coral-npu | npu | 79.0 | 23/23 | 100% | 53% | 4 | 1.00 | 9 / 2 / 7 / 4 / 0 | 5 / 9 / 7 |
| croc | soc | 80.5 | 23/23 | 100% | 56% | 4 | 1.00 | 8 / 5 / 5 / 1 / 1 | 0 / 4 / 6 |
| gemmini | npu | 87.0 | 23/23 | 100% | 72% | 4 | 1.00 | 14 / 3 / 2 / 3 / 0 | 2 / 9 / 8 |
| nvdla-small | npu | 80.1 | 23/23 | 100% | 57% | 5 | 1.00 | 11 / 4 / 3 / 5 / 0 | 2 / 9 / 9 |
| opentitan-earlgrey | soc | 86.3 | 23/23 | 100% | 71% | 4 | 1.00 | 11 / 4 / 3 / 4 / 1 | 3 / 10 / 5 |
| vta | npu | 92.4 | 23/23 | 100% | 86% | 4 | 1.00 | 16 / 1 / 0 / 2 / 0 | 3 / 4 / 2 |

Mean score: 84.2 / 100.

## Skill rubric

Mean 1–5 scores across runs, weakest first.

| Skill | clarity | completeness | correctness | adaptability | output_quality | Overall |
| --- | --- | --- | --- | --- | --- | --- |
| shuttle-selection | 3.8 | 3.0 | 2.8 | 1.5 | 2.7 | 2.77 |
| market-sizing | 4.0 | 3.7 | 4.0 | 1.8 | 3.5 | 3.40 |
| business-case | 4.3 | 3.7 | 3.7 | 2.2 | 3.7 | 3.50 |
| benchmark-normalization | 4.3 | 3.5 | 4.0 | 2.7 | 3.8 | 3.67 |
| nlp-workload-catalogue | 4.3 | 3.7 | 3.8 | 2.8 | 3.8 | 3.70 |
| competitor-scorecard | 4.3 | 4.0 | 3.5 | 2.7 | 4.0 | 3.70 |
| nre-cost-model | 4.3 | 3.8 | 3.8 | 2.5 | 4.2 | 3.73 |
| init | 5.0 | 3.8 | 3.8 | 2.0 | 4.3 | 3.80 |
| gate-review | 4.5 | 3.5 | 3.5 | 3.3 | 4.3 | 3.83 |
| interface-spec | 4.2 | 3.5 | 4.3 | 3.3 | 3.8 | 3.83 |
| harness-setup | 4.3 | 4.0 | 3.7 | 3.7 | 4.0 | 3.93 |
| compete | 4.7 | 3.3 | 4.3 | 3.5 | 4.0 | 3.97 |
| concept | 5.0 | 3.7 | 4.3 | 3.0 | 4.0 | 4.00 |
| power-state-spec | 4.3 | 4.0 | 4.3 | 3.7 | 3.8 | 4.03 |
| product-ideation | 4.7 | 4.2 | 4.3 | 3.2 | 4.0 | 4.07 |
| target-spec-sheet | 5.0 | 3.7 | 4.3 | 3.5 | 4.3 | 4.17 |
| gate | 4.7 | 3.7 | 3.7 | 4.5 | 4.3 | 4.17 |
| datasheet-mining | 5.0 | 4.3 | 4.2 | 3.7 | 4.0 | 4.23 |
| system-requirements-spec | 5.0 | 4.0 | 4.0 | 3.5 | 4.8 | 4.27 |
| ppa-budget | 5.0 | 4.0 | 4.0 | 3.8 | 4.7 | 4.30 |
| requirements | 5.0 | 4.2 | 4.3 | 3.3 | 4.8 | 4.33 |
| eda-env-doctor | 5.0 | 4.3 | 4.8 | 3.8 | 4.5 | 4.50 |
| risk-register | 5.0 | 4.5 | 4.8 | 3.8 | 4.7 | 4.57 |
| prd-writer | 5.0 | 4.7 | 4.7 | 4.3 | 4.7 | 4.67 |
| decision-record | 5.0 | 5.0 | 5.0 | 4.8 | 4.3 | 4.83 |
| mrd-writer | 5.0 | 5.0 | 4.8 | 4.8 | 5.0 | 4.93 |
| traceability-matrix | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.00 |

## Failing gate checks

None.

## Ground-truth categories missing from the spec sheet

None.
