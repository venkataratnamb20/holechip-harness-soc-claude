# Findings: croc, round 2 (updated plugin)

Recorded by the main session from the eval runner's report (a subagent hook blocks findings.md writes). The runner had not seen this SoC's ground truth before; it recognised the brief as PULP Croc. Init: `--kind soc --profile embedded --pdk ihp-sg13g2 --pilot open-shuttle --business-model academic --as-of 2024-06-30`. G0–G2 passed in auto mode (20/20 checks); human items answered by the evaluator (G1-H11 passed with a reservation about 2026 copies of older pages).

| # | Severity | Component | File | Finding | Suggested fix |
| --- | --- | --- | --- | --- | --- |
| R2C-1 | high | skill | `skills/ppa-budget/SKILL.md` step 6 | With no standard-cell density or pad anchor found, die and logic budgets rest on guesses; caused the area (2.2x), kGE (7x) and SRAM (3x) misses. | Ship a dated, cited anchor table per open PDK. |
| R2C-2 | medium | skill | `skills/nlp-workload-catalogue` (non-ML adaptation) | No step to rank conflicting success criteria (readability vs CoreMark) and no program-size use case; caused the ISA (RV32IMC vs RV32I) and SRAM misses. | Rank criteria; add a program-size use case. |
| R2C-3 | medium | CLI | `npu-state init` | The PDK is fixed before shuttle selection; changing it needs `--force`, which wipes gates. | Allow amending the PDK before G1. |
| R2C-4 | medium | skill | shuttle-selection, as-of mode | "Cite archived copies" fails when the archive is blocked; no rule for current pages that describe older facts. | Accept dated facts on current pages; lower confidence otherwise. |
| R2C-5 | medium | skill | `skills/datasheet-mining` step 2 | Tells Claude to read `open-ip-landscape.md`, which blind runs forbid. | Note that blind evaluations skip it. |
| R2C-6 | medium | eval data | `evals/socs/croc/ground_truth.toml` | "On-chip SRAM (main v2.0.0 default)" is a 2026 fact without a post_concept flag. | Flag it (done by the main session). |
| R2C-7 | low | script | `scorecard.py check` | The profile column must be named after the project's profile ("Embedded weight"); the template does not show this. | Document or relax the naming. |
| R2C-8 | low | CLI | all CLIs | A broken pipe still prints `[Errno 32] Broken pipe`; contract §7 says end quietly. | Make it silent. |
| R2C-9 | low | skill | system-requirements-spec scope tags | `[Pilot]`/`[Prod]`/`[Both]` fit badly when the pilot chip is the product. | Use `[Both]` or omit. |
| R2C-10 | low | skill | ppa-budget pitfall | "`3 mW [A4]` … fails" reads as if tags are not allowed in Budget cells. | Reword. |

## Round-1 findings re-tested

- Fixed: `--as-of`/`--pilot`/`--pdk` options; non-revenue business models; S2 business-case refresh; `budget_valid` in the G2 checklist; CLI-only ECO with `--paths`/`--path`; tagged scorecard totals text; CoreMark/MHz and MHz units; interface instance counts and address widths; `npu-state begin` refusing a closed stage; three differentiators via non-scorecard axes; multi-tag TOML inputs; scorer accuracy component.
- Still present: the broken-pipe message (improved, not silent); research leaning on undated current pages.
- Not re-tested: the PRD "shall" check.

## Worked well

As-of mode, adoption-mode market sizing and cost per adopter, the shuttle scoring script, S2 business-case and risk refreshes, budget-before-interfaces order, the peripheral role checklist, the Bash guard deny and ECO "ask", `frozen_intact`, and the post-G2 context message.
