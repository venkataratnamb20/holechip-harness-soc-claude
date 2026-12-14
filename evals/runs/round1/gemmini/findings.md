# Findings: gemmini run

Recorded by the main session from the eval runner's report; a subagent hook blocked the runner from writing this file itself. The runner recognised the project; exact matches are probably recognition-assisted.

| # | Severity | Component | File | Finding | Suggested fix |
| --- | --- | --- | --- | --- | --- |
| F-01 | info | eval | — | Project recognised from the brief; matches likely recognition-assisted. | Weight process quality over value match. |
| F-02 | high | CLI | `lib/npu_harness/cli_gate.py` (record); `npu-state context` | Stub gates G3–G12 pass with 0/0 checks; `record G3 --decision pass` moved the stage to S5; context says "All 0 checks pass; run /npu:gate G3". | Refuse to check or record a gate with an empty checks list; report stage 1 complete. |
| F-03 | high | hook | `hooks/hooks.json` (PreToolUse `Write\|Edit`) | Bash `sed -i` and `cp` changed frozen `srs.md` with no denial. | Hash frozen files in the gate record and verify in exit-check and context; add a Bash guard. |
| F-04 | medium | skills, state | shuttle-selection, nlp-workload-catalogue, seed-landscape, market-sizing | No `as_of` date; "deadline after today" and 2026 references do not fit a past concept date. | Add `npu-state init --as-of`. |
| F-05 | medium | skill | `skills/datasheet-mining/references/seed-landscape.md` | Lists NVDLA, Gemmini and Coral NPU (eval targets). | Move them to a file the eval harness can withhold. |
| F-06 | medium | CLI, skill | `npu-state init --pdk`; `skills/nre-cost-model` step 2 | Open-PDK enum and a forced open-PDK pilot; state says `ihp-sg13g2` while the real node is in ADR-0001. | Allow `--pdk other|none` and pilot kinds. |
| F-07 | medium | skills | market-sizing, business-case, nre-cost-model | Revenue assumed; no path for open-source or academic projects. | Add non-revenue models. |
| F-08 | medium | skills, script | nlp-workload-catalogue, gate-review G1-H3, `normalize.py`, scorecard template | NLP-only defaults: no CNN class, LLM prefill/decode demanded, no frames/s unit, LLM scorecard criteria. | Add vision/CNN profiles and units. |
| F-09 | medium | script | `skills/competitor-scorecard/scripts/scorecard.py` (totals) | Generated totals line is untagged; costs 3 points in every run. | Tag the numbers or emit a table. |
| F-10 | medium | contract, template, CLI | harness-setup CLAUDE.md template; contract §7; `cli_state.py` | ECO instructions disagree (hand-edit vs `--paths` vs `--path`). | One ECO procedure. |
| F-11 | medium | command | `skills/compete/SKILL.md` step 3.2 | No S2 update of `business-case.md` requested. | Add it to the PM brief. |
| F-12 | medium | skill | `skills/target-spec-sheet` ("no new numbers") | An absolute-throughput estimate cannot reach the spec sheet unless a REQ carries it; the ResNet-50 fps row was lost. | Prompt a REQ for each headline performance figure. |
| F-13 | low | CLI | `lib/npu_harness/cli_common.py` (`emit`) | BrokenPipeError when piped to `head`. | Handle SIGPIPE. |
| F-14 | low | CLI | `npu-state begin` | `begin S3` succeeds after G2 passed. | Refuse re-entry into a closed stage. |
| F-15 | low | script | `competitors.py` ID lint | Contradicts the column guide ("name the configuration in Product"). | Make it a warning or align the guide. |
| F-16 | low | contract | §2 | `market-model.toml`, `nre-inputs.toml` and the shuttle research note are not listed. | Add them. |
| F-17 | low | template | harness-setup `templates/CLAUDE.md` | G0-H5 (tracker decision) cannot pass; no tracker line. | Add a tracker placeholder. |
| F-18 | low | skill | `skills/ppa-budget` | Asks for "the same tag" as the SRS, but tags are file-local. | Say "cite the REQ ID and re-list the source in this file". |
| F-19 | low | scorer | `evals/score_phase1.py` | Coverage counts category labels, not values. | Add value agreement. |
| F-20 | low | skill | `skills/harness-setup` git check | Passes inside the parent plugin repo. | Compare `--show-toplevel` with the project root. |

## Gate human-judgement items

All pass except G0-H4 and G0-H5 (advisory) and G1-H4 (fails: the 2019 shuttle price has no dated primary source).

## Hooks

- PreToolUse guard denied frozen `srs.md` and `mrd.md` (relative path resolved); silent for unfrozen files, paths outside the project and malformed JSON.
- PostToolUse validate blocked a broken `srs.md` with 5 precise errors; silent after restore.
- SessionStart context is misleading after G2 (F-02).
- Stop blocked on a missing artifact; silent with `stop_hook_active`, with no active stage and with no `.npu/`.

## Worked well

Validators, `budget_rollup.py`, `market_model.py`, `nre_model.py` and `scorecard.py`; the trace order needed no rework on the first matrix run.
