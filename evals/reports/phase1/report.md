# Phase 1 evaluation report: product research (S0–S3, gates G0–G2)

14 December 2026 · branch `feat/phase1-product-research` · plugin `npu` 0.1.0

## Summary

Phase 1 of the `npu` plugin is built, tested and evaluated. It takes a chip from a blind concept brief through ideation, market sizing, workloads, cost and business case, competitor analysis, requirements and a target spec sheet, with three gate reviews. All 2,041 tests pass with 100% line and branch coverage of every Python file. `claude plugin validate --strict` passes, and the plugin self-check reports no errors or warnings.

Six open-source designs were run through Phase 1 blind and compared with what the real projects built: four NPUs (NVDLA nv_small, Gemmini, Coral NPU, VTA) and two SoCs (OpenTitan Earl Grey, Croc). An independent auditor attacked the CLIs and hooks. Their findings drove a fix round across every skill, command, agent, CLI and hook. Two new blind runs and a re-audit then checked the fixes.

What the evidence shows:

- **The process is sound.** Every run passed all automated gate checks. The trace chain from market need to spec-sheet row was complete in every run, and the hooks behaved as specified.
- **The fixes worked.** Skill ratings rose from 4.07 to 4.67 out of 5 across the 27 skills scored in both rounds. Adaptability to non-NPU and non-commercial projects, the weakest dimension in round 1, rose from 3.36 to 4.78. Untagged numbers fell from 4–5 per run to zero.
- **Spec accuracy is the open problem.** Only about half of the published parameters are matched or within 2× (53–72% on the four runs least affected by recognition). It did not improve between rounds: 55% and 53% in round 2. The remaining misses trace to sizing anchors and to architecture parameters that did not carry from S1 to S3. Both were addressed after round 2 but not re-measured.
- **The gate controls hold up.** The audit's only high finding (Claude could rewrite gate state) is fixed. All 103 Bash bypasses from the re-audit are now blocked or need the user's approval; they are kept as regression tests.

## What was built

| Part | Count | Notes |
| --- | --- | --- |
| Command skills | 13 | `init`, `concept`, `compete`, `requirements`, `stage`, `status`, `next`, `gate`, `trace`, `risk`, `research`, `review`, `doctor`; user-invoked only |
| Capability skills | 23 | S1: product-ideation, market-sizing, nlp-workload-catalogue, nre-cost-model, shuttle-selection, business-case, mrd-writer. S2: datasheet-mining, benchmark-normalization, competitor-scorecard. S3: prd-writer, system-requirements-spec, ppa-budget, power-state-spec, interface-spec, target-spec-sheet. Shared: harness-setup, eda-env-doctor, gate-review, risk-register, traceability-matrix, decision-record, status-report |
| Templates, references, scripts | 27, 20, 7 | Templates use the exact machine-table headers. Scripts are stdlib Python with their own tests |
| Subagents | 8 | cad-engineer, product-manager, competitive-analyst, requirements-engineer, chief-architect, program-manager, gate-reviewer, research-librarian |
| Hooks | 6 | SessionStart context; PreToolUse guard for Write/Edit/NotebookEdit; PreToolUse guard for Bash; PostToolUse table validation; Stop exit check; FileChanged notice |
| CLIs | 4 | `npu-state`, `npu-gate`, `npu-guard`, `npu-trace`, on a 22-module library (`lib/npu_harness/`) |
| Gates | G0–G2 | 3, 11 and 9 automated checks plus human-judgement checklists. G3–G12 are refused as not built |
| Tests | 2,041 in 57 files | Unit, Hypothesis property, subprocess integration (hook JSON on stdin), behavioural flows (init → G2 → freeze → ECO), and a 144-row Bash bypass table |

The interfaces are fixed in [docs/dev/phase1-contract.md](../../../docs/dev/phase1-contract.md).

## How it was tested

1. **Code tests.** Python was written test-first, in functional style with Google docstrings. Coverage is 100% line and branch for the library, the skill scripts, the scorer, the aggregator and the health script. Ruff check and format are clean.
2. **Plugin health.** `claude plugin validate --strict .` passes for both the plugin and the marketplace. `scripts/plugin_health.py` checks every skill's frontmatter, sections, size and referenced files. It also checks each agent's model and skills, each hook's event and handler, and that the launchers are executable.
3. **Retro-spec evaluation.** For each SoC, a runner got only a blind brief: the problem, users and constraints at the project's start, with no spec numbers. It followed the command and skill text literally, playing both main session and subagents, from `/npu:init` to G2. Only after G2 did it open the published ground truth and compare the target spec sheet row by row. `evals/score_phase1.py` scores each run out of 100:

   | Component | Weight | What it measures |
   | --- | --- | --- |
   | Gates | 25 | Automated G0–G2 checks passed |
   | Category coverage | 10 | Ground-truth categories present in the spec sheet |
   | Accuracy | 40 | (matches + half the within-2× values) ÷ scored rows, excluding n/a and post-concept rows |
   | Evidence | 10 | Numbers without a source or assumption tag |
   | Trace | 15 | Dangling references, coverage of market requirements, and spec rows that trace to requirements |

4. **Independent audit.** A separate agent, which never saw the runs, re-ran the health checks, attacked the CLIs and hooks in throwaway folders, checked contract conformance, and spot-checked cited facts on the web. It repeated this after the fixes.

## Round 1 results (plugin as first built)

| SoC | Kind | Score, first scorer | Score, final scorer | Accuracy | Untagged numbers | Findings (high / medium / low) |
| --- | --- | --- | --- | --- | --- | --- |
| NVDLA nv_small | NPU | 96.2 | 80.1 | 57% | 5 | 2 / 9 / 9 |
| Gemmini | NPU | 97.0 | 87.0 | 72% | 4 | 2 / 9 / 8 |
| Coral NPU | NPU | 97.0 | 79.0 | 53% | 4 | 5 / 9 / 7 |
| VTA | NPU | 97.0 | 92.4 | 86% | 4 | 3 / 4 / 2 |
| OpenTitan Earl Grey | SoC | 97.0 | 86.3 | 71% | 4 | 3 / 10 / 5 |
| Croc | SoC | 97.0 | 80.5 | 56% | 4 | 0 / 4 / 6 |
| **Mean** | | **96.9** | **84.2** | | | |

The first scorer counted spec-sheet categories, not values, so every run scored about 97 even when a third of the parameters were wrong. The final scorer adds the accuracy component and excludes ground-truth rows decided after the concept year (20 rows across five projects, 11 of them OpenTitan's), which a concept-stage team could not have known. The runners recognised five of the six projects from their briefs, so value matches carry recall bias. The VTA run in particular should be read as weak evidence.

## What the evaluation found, and what changed

| Theme | Evidence | Fix |
| --- | --- | --- |
| The score did not measure accuracy | All runners; scorer findings F-04 and F-19 | Accuracy component (weight 40); post-concept rows excluded; a positional fallback maps reworded rows when the category sequence matches |
| Gate controls could be bypassed | Audit H1; runs F-02 and F-03 | Write/Edit to `.npu/` and the gate config is denied. A Bash guard denies shell writes to frozen or protected paths and asks the user before `npu-gate record`, ECO commands and `init --force`. Frozen files are hashed, with a file manifest per glob. A project gate config can only tighten. Stub gates are refused. Gate records are checked against digests at every gate and at `begin` |
| Only one project shape was supported | Every runner: open-PDK pilot forced, revenue assumed, everything dated today | `npu-state init --as-of`, `--pilot open-shuttle\|fpga\|commercial-shuttle\|none`, `--business-model commercial\|open-source\|academic\|internal`; `embedded` profile; `--pdk other\|none`. `npu-state set` amends these before G1. Skills branch on each field: as-of research, adoption metrics, cost per adopter, no-tape-out and FPGA paths |
| ML skills assumed LLMs | Coral NPU, VTA and Gemmini runs | Workload classes for encoder NLP, speech, vision, keyword spotting and sensing; MLPerf Tiny and the vision tasks; frames/s, inferences/s, CoreMark/MHz and µA units; scorecard criteria sets for vision, tiny ML and MCU/root of trust |
| SoC gaps in S3 | OpenTitan and Croc runs | Peripheral selection with instance counts and bus widths; a crypto-agility prompt; retained-memory size per power state; IP configuration, ISA and VLEN rows in the spec sheet; non-NPU guidance that leads with the brief's own success criteria |
| Order and handoff bugs | Audit M4, M5, M7; runs F-11, F-16, C-10 | S3 runs PRD → SRS → PPA budget → power states and interfaces → spec sheet; S1 drafts the Differentiators; S2 refreshes the business case and risks; the NRE file is created before shuttle selection writes into it; changes back-propagate to S1 |
| Contract and CLI drift | Audit M3; runs F-10 and F-11 | One ECO procedure (`npu-state eco open --paths … --reason …`), CLI-only, with the user's approval |
| Eval leak | Runs F-02 and F-05 | Open-source IP competitors (including the eval targets) moved to `open-ip-landscape.md`, which blind runs may not read |
| Evidence defects from generated text | Every run lost points | Scorecard totals emitted as a tagged table |
| Robustness | Audit L1–L11; runs F-13, F-14 | No tracebacks on bad UTF-8 or a broken pipe; table parser handles a BOM, U+2028 and indented code; trace matrix is built in linear time; narrower example detection; exact error messages |

## Round 2 results (updated plugin)

Two of the original runners each took a SoC whose ground truth they had never seen.

| SoC | Setup | Score | Accuracy | Untagged numbers | Findings (high / medium / low) |
| --- | --- | --- | --- | --- | --- |
| Croc (round 1: 80.5, 56%) | SoC, embedded, IHP SG13G2, open shuttle, academic, as of 2024-06-30 | 81.2 | 53% | 0 | 1 / 5 / 4 |
| Coral NPU (round 1: 79.0, 53%) | IP block, embedded, PDK other, FPGA pilot, open source, as of 2025-01-01 | 82.1 | 55% | 0 | 0 / 4 / 5 |

Both runners confirmed that the round-1 issues they re-tested are fixed: concept-date mode, the pilot and business-model paths, the S2 refresh, CLI-only ECOs, tagged totals, peripheral counts, closed-stage refusal, and that the Bash guard blocked `sed -i`, redirects, `cp` and Python writes.

The skill ratings below are the runners' judgement, from six runs in round 1 and two in round 2:

| Dimension (27 skills in both rounds) | Round 1 | Round 2 |
| --- | --- | --- |
| Clarity | 4.66 | 4.76 |
| Completeness | 3.99 | 4.61 |
| Correctness | 4.15 | 4.70 |
| Adaptability | 3.36 | 4.78 |
| Output quality | 4.19 | 4.50 |
| **Mean** | **4.07** | **4.67** |

Biggest gains: shuttle-selection (2.77 → 4.20), nre-cost-model (3.73 → 5.00), business-case (3.50 → 4.80), market-sizing (3.40 → 4.50), init (3.80 → 5.00) and gate-review (3.83 → 5.00). datasheet-mining, eda-env-doctor and prd-writer dipped by 0.1–0.2; their round-2 findings were fixed afterwards.

**Why accuracy stayed flat.** The round-2 misses were die area (2.2×), logic size (7×), SRAM (3× and 8×), peak power and ISA choices. Most trace to two gaps, both fixed after round 2 but not re-measured:

- **No dated density anchors for the open PDKs, so area budgets were guesses.** `skills/ppa-budget/references/pdk-anchors.md` now gives cited NAND2 cell areas, SRAM macro densities and pad cell sizes for IHP SG13G2, sky130 and GF180MCU, plus a die-area method.
- **No checklist carried S1 architecture choices (ISA, VLEN, datapath widths, precisions) into requirements and spec rows.** The SRS and spec-sheet skills now have one, and non-ML SoCs rank conflicting success criteria before choosing ISA features.

## Audit results

| | Round 1 | Re-audit after fixes | After hardening |
| --- | --- | --- | --- |
| High | 1 | 0 | 0 |
| Medium | 7 | 4 new (Bash guard gaps, root deletion, approval-prompt bypasses, hash-check gaps), plus H1 residual and M2 partly fixed | Addressed; the 103-command re-audit set and 144 bypass rows pass as regression tests |
| Low | 19 | 13 fixed, 4 partly; 8 new | Addressed (NotebookEdit guarded, analysis time capped, weaker modes need notes, `--reopen` needs `--cascade`, case-insensitive globs, silent broken pipe) |

The hardening after the re-audit was checked by its regression tests, not by a third audit. The audit log, with every adversarial case and fact check, is in [audit.md](audit.md).

## Known limitations

- **Recognition bias.** The runners recognised most of the projects from their briefs. Accuracy is a useful signal only alongside the process measures; a fairer test needs briefs for designs the model has not seen.
- **No live session test.** Headless Claude Code could not sign in here, so behaviour was tested by agents following the skill text, by CLI and hook subprocess tests, and by the official validator. A smoke test in a signed-in Claude Code session (`/plugin install`, then `/npu:stage 1` on a small brief) is the next check.
- **The Bash guard is a guardrail, not a security boundary.** It parses shell heuristically. Its documented limits include code generated at runtime, obscure tools and pre-existing scripts. Frozen-file hashes and gate-record digests make tampering visible after the fact.
- **Unverified facts.** Current Tiny Tapeout prices, IHP free MPW dates for 2026–27 and the Europractice 2027 schedule are marked unverified in the shuttle references. Two pad-cell dimensions in the PDK anchors are marked estimated or unverified.
- **Small round 2.** Two runs show direction, not significance.

## Next steps

1. Run a live smoke test of `/npu:stage 1` in a signed-in Claude Code session.
2. Re-run three blind evaluations (one NPU, one SoC, one FPGA-first IP), ideally on briefs for less famous designs, to measure the PDK-anchor and architecture-checklist fixes.
3. Start Phase 2 (architecture and golden model, S4) on top of the same contract, state and gate machinery.

## Files

- Per-run summaries: [summary-round1.md](summary-round1.md) (round 1, final scorer), [summary-round1-first-scorer.md](summary-round1-first-scorer.md) (round 1, first scorer), [summary-round2.md](summary-round2.md)
- Audit: [audit.md](audit.md)
- Runs: `evals/runs/round1/<soc>/` and `evals/runs/round2/<soc>/`, each with `comparison.md`, `findings.md`, `rubric.toml` and `score.json`
- Corpus: [evals/socs/](../../socs/README.md)
