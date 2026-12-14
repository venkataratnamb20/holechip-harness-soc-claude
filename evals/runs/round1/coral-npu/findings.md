# Findings: coral-npu run

Recorded by the main session from the eval runner's report; a subagent hook blocked the runner from writing this file itself. The runner recognised the project from the brief (contamination noted).

## Findings (both coral-npu and vta runs)

| # | Severity | Component | File | Finding | Suggested fix |
| --- | --- | --- | --- | --- | --- |
| F-02 | high | skill | `skills/datasheet-mining/references/seed-landscape.md:18,50` | The seed landscape lists eval targets (Coral NPU with its datasheet, NVDLA, Gemmini); following the skill leaks ground truth. | Remove them or add a blind-mode exclusion list. |
| F-03 | high | script + scorer | `skills/competitor-scorecard/scripts/scorecard.py:824` | The generated weighted-totals line has untagged numbers, counted as 4 evidence defects in every run. | Tag the numbers or emit the totals as a table. |
| F-04 | high | scorer | `evals/score_phase1.py` (category_coverage) | Score 97/100 while 11 of 22 values are off or missing: coverage counts categories, not values. | Add a value-agreement component. |
| F-05 | high | skills | `skills/nlp-workload-catalogue/SKILL.md:19`; `references/mlperf-and-reference-models.md:40`; `skills/benchmark-normalization/references/mlperf-suites.md:5`; `skills/competitor-scorecard/references/scoring-method.md:9` | No adaptation for non-LLM ML (vision, audio, sensing); MLPerf Tiny missing. | Add vision, audio and sensing profiles and MLPerf Tiny. |
| F-06 | medium | script | `skills/benchmark-normalization/scripts/normalize.py:612` | "MLPerf results must name the scenario" rejects MLPerf Tiny rows. | Allow `n/a` for suites without scenarios. |
| F-07 | high | skills | `skills/product-ideation/references/ideation-method.md:31`; market-sizing; `skills/business-case/SKILL.md` step 8; `nre-cost-elements.md` §7 | No open-source or royalty-free business model; payback computed at about 250 years for free IP. | Add adoption metrics and non-revenue models. |
| F-08 | medium | init, CLI, contract | `skills/init`, `lib/npu_harness/cli_state.py`, contract §4 | `--pdk` allows only three open PDKs; the pilot/production split is fixed. | Add `--pdk none|other` and IP or FPGA profiles. |
| F-09 | medium | skill | `skills/product-ideation/SKILL.md:44` | The four NLP segments are mandatory. | Derive segments from the brief. |
| F-10 | medium | skills | `skills/shuttle-selection/SKILL.md:36`; `skills/market-sizing/templates/market-sizing.md:8` | No as-of date; re-verifying everything exceeds the research budget. | Add `as_of` to state. |
| F-11 | medium | contract, CLI, template | contract `:219`; `lib/npu_harness/cli_state.py:82`; harness-setup `CLAUDE.md` template `:86` | ECO syntax differs (`--paths` vs `--path`; template says hand-edit state.json). | Align on one ECO procedure. |
| F-12 | medium | command | `skills/gate/SKILL.md:46` | Auto mode skips required human items, including G2-H7 change control. | Refuse auto mode for gates that freeze paths, or ask the human items. |
| F-13 | medium | CLI | `lib/npu_harness/cli_state.py:158-168` | After G2 the context hook says "run /npu:gate G3", which is not built. | Report that main stage 1 is complete. |
| F-14 | low | CLI | `lib/npu_harness/cli_common.py:124` | BrokenPipe traceback when output is piped to `head`. | Catch BrokenPipeError. |
| F-15 | low | script | `skills/datasheet-mining/scripts/competitors.py` (lint) | Lint wants configuration text in the COMP ID. | Make it a warning. |
| F-16 | medium | command | `skills/compete/SKILL.md:54` | The PM brief omits the business-case S2 summary and the S2 risk refresh. | Add both to the brief. |
| F-17 | low | skill | `skills/system-requirements-spec/SKILL.md:83` | No command sets SRS rows to Frozen. | Drop the Frozen step or automate it. |
| F-18 | low | skill | `skills/harness-setup/SKILL.md:47` | The git check accepts a nested repo. | Check the repo root. |
| F-19 | low | template | harness-setup `templates/CLAUDE.md` | No product-kind or tracker placeholder. | Add them. |
| F-20 | medium | skill | `skills/target-spec-sheet` | No prompt for always-on average power, IP configuration rows (VLEN, default vs maximum memory) or ISA rows; caused misses. | Add these row prompts. |
| F-21 | low | script | `skills/competitor-scorecard/scripts/scorecard.py` (check) | Forces client and datacenter weight profiles. | Require only the project's segment. |
| F-22 | low | CLI | `npu-state begin` | Accepts S2/S3 after their gates passed and S4, which is not built. | Refuse with a clear message. |

## Gate human-judgement items

- G0-H5 (tracker decision): fail (advisory).
- Auto mode never asked G2-H7 (change control).

## Worked well

- CLIs and validators were precise; hooks behaved as the contract says (deny on frozen files, block on broken tables, Stop block on failing checks, silent outside an npu project and on malformed input).
- Roll-up, market, NRE and scorecard scripts carried evidence tags through their outputs; the trace matrix came out complete.
