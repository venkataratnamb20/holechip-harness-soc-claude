# Phase 2 harness findings: edge-llm-m2 (S4 and S5)

Date: 2026-12-16. Plugin checkout: `/home/claude/holechip-harness-soc-claude` (AGENTS.md reports 0.5.0). Method: the example was taken through `/npu:arch` (S4) and the `/npu:uarch` documents (S5) exactly as a user session would, with each subagent role played in turn. `npu-state begin S4` and `npu-state end` were run; S5 could not be begun because G3 is not recorded (by design). No plugin file was edited.

## Outcome

| Item | Result |
| --- | --- |
| `npu-gate check G3` | 17/17 pass |
| `npu-gate check G4` | 14/14 pass |
| `npu-gate ci` | pass (G0 to G2 still green, G3 information only) |
| `evals/score_phase2.py` | 100.0 / 100; survey matches ground truth on Gemmini, NVDLA, VTA and Coral NPU |
| Runs | workload RUN-a8a9ff5eb3, sweep RUN-ef4038c86f, pessimistic sweep RUN-e1bc2dc09e, golden RUN-20539b90a6 (86 tests), KPI RUN-5ee533ce85 (16 KPIs, minimum margin 20 %) |
| Selected | CAND-02 hybrid GEMM/GEMV array at DP-02 (6144 MACs, 1000 MHz, 4096 KB, 14.03 mm²), ADR-0005 |

## Defects and friction

Severity: **High** blocks or silently corrupts a user's result; **Medium** forces a workaround or a contrived document; **Low** wording, ergonomics or a lax check.

| # | Severity | Where | Finding | Suggested fix |
| --- | --- | --- | --- | --- |
| 1 | High | `skills/harness-setup/templates/gitignore:11` (copied into every example's `.gitignore`) | `runs/` has no leading slash, so it also ignores `perf/runs/`. The run records are G3 evidence (`perf_runs_intact`, `golden_model_verified`); they would never be committed, and `npu-gate ci` on a fresh clone would fail G3. Confirmed with `git check-ignore -v perf/runs/RUN-5ee533ce85.json`. Worked around here with `!perf/runs/`. | Anchor it (`/runs/`) or add `!perf/runs/` to the template, and patch the five examples; add a `plugin_health.py` or `npu-gate ci` check that cited run files are not ignored. |
| 2 | Medium | `lib/npu_harness/checks.py:1104-1110` (`kpis_met`) | Every `Must` REQ-PERF- must sit on a KPI row, including REQ-PERF-014 (pilot bit-exactness, verification Simulation), which no §5.6 metric measures. The only way to pass was a contrived coverage row (KPI-16, `macs >= 8`, margin 76700 %). | Require KPI rows only for REQ-PERF- rows with Verification `Analysis` or `Test` and a numeric criterion, or accept a `## Not modelled` reason in performance-model.md, or accept a golden-run citation for bit-exact requirements. |
| 3 | Medium | `lib/npu_harness/perfinputs.py:425` (`weight_bits` is `int`) and `perfmodel.py:_transformer_rows` | A 4-bit group-wise format with 16-bit scales per 32 weights is 4.5 bits, and released models keep the embedding and LM head at 8 bits. Integer bits and one precision for all matrices make the weight traffic wrong by 30 % or more; I calibrated "effective" bits (6 for 3B, 7 for 1B) to the released file sizes. | Allow a float `weight_bits`, add `group_size`/`scale_bits`, and an `lm_head_bits`/`embedding_bits` override. |
| 4 | Medium | `lib/npu_harness/perfmodel.py:322` (one `tech.utilization`) and the `dataflow` field | Dataflow is a label: it changes nothing in the model, and utilisation is one number for every point and phase. Three candidates with the same MAC count and bandwidth give identical results, so the selection matrix had to score dataflow from survey evidence only. No DRAM efficiency parameter exists, so `dram_gbps` must be pre-derated by hand and the roofline column "DRAM GB/s" reads as a peak. | Per-point (or per-dataflow and per-phase) `utilization`; a `dram_efficiency` in `[tech]` with peak and sustained columns; document which columns are sustained. |
| 5 | Medium | `perf/arch.toml` schema, contract §5.3 (`ops_per_mac` per point) | One `ops_per_mac` per point cannot express an INT8 peak and a W4A8 double-rate peak at the same time; REQ-PERF-001 and REQ-PERF-002 both need KPIs. I modelled the INT8 rate (conservative for LLM prefill) and restated REQ-PERF-002 as `macs >= 5120` at the fixed clock. | A per-precision rate map (for example `rates = {INT8 = 2, W4A8 = 4}`) and a `precision` key per workload, so vision runs at INT8 and language models at W4A8. |
| 6 | Medium | `skills/low-power-upf/scripts/upf_draft.py:347` (`block-twice`), `skills/block-budget/SKILL.md` and `checks.py:1500` | The S5 model assumes one implementation per block. With a shuttle pilot plus a production die, every block has two instances (different supplies). A `PD_PILOT` domain is impossible because a block may sit in one domain only, and production-only blocks (BLK-ddr-ctrl) need a 0 µm² `Area (pilot)` row. Worked around with a shared partition (ADR-0007). | Add a `Design` (or `Profile`: pilot or production) column to the Sub-block, Power-domain and Budget tables, one UPF per design, and an explicit "not in the pilot" marker instead of a 0 area. |
| 7 | Medium | `skills/arch/SKILL.md:54`, `skills/design-space-exploration/SKILL.md:28`, contract §5.3 (one `[tech]`) | The project's PDK is the pilot's (sky130), but the G3 KPIs are production KPIs. The guidance says to use "the node's" or "the PDK's" constants and does not say which; one `[tech]` per file cannot hold both. I used production-node constants (16nm class, ADR-0006) and a second file for the sensitivity corner. | State in the arch skill that KPIs are evaluated with production constants when the SRS KPIs are `[Prod]`; allow `--arch` per profile; say how to treat REQ-PROC-002-style "node chosen by ADR in S4". |
| 8 | Medium | `skills/arch/SKILL.md:79`, `skills/design-space-exploration/SKILL.md:72`, `skills/uarch/SKILL.md:75` | The documented quality check `npu-trace evidence docs/architecture-and-plan/architecture` (a directory) fails: "error: [unreadable] cannot read the file", exit 1. The default `npu-trace evidence` (no paths) also skips `docs/decisions/`, so untagged numbers in ADRs go unnoticed (I found three only by naming the ADR files). | Accept directories (recurse over `*.md`); include `docs/decisions/` and `docs/program/` in the default list. |
| 9 | Medium | `lib/npu_harness/checks.py:1610` (`_area_fit`) versus `docs/product-research/requirements/ppa-budget.md` §2 | No convention says whether `Area (pilot)` leaves are cell area or placed area. The S3 budget's leaves are placed areas (cell area ÷ 0.6); `pd_plan_valid` multiplies the die by utilisation and compares with the leaves, so S3-style leaves would be counted against utilisation twice (or pass a wrong plan with 100 %). I converted to cell areas with pinned sky130 cell sizes. | Define leaves as standard-cell area in the block-budget skill and the contract §4.2, and say so in the ppa-budget skill (or add a "basis" column). |
| 10 | Medium | `skills/python-golden-model/templates/model/**/__pycache__/`, `skills/*/scripts/__pycache__/`; `skills/python-golden-model/SKILL.md:43` | The plugin ships `.pyc` caches inside the template; the skill says "copy" the folder, so a plain `cp -r` puts caches under `model/`, a path G3 freezes. | Delete the caches from the repository and add them to the plugin's `.gitignore`/`plugin_health.py`; say "copy without `__pycache__`" or provide a copy command (`npu-perf golden --init`). |
| 11 | Low | `skills/python-golden-model/SKILL.md:47` | Running the tests from the project root, as instructed, creates `.hypothesis/` in the project root (Hypothesis's example database). The Phase 1 project `.gitignore` did not ignore it. | Set `HYPOTHESIS_STORAGE_DIRECTORY` to a temporary folder in the documented command or in `npu-lint`, or keep the `.hypothesis/` line (now in the template) and add it to existing projects. |
| 12 | Medium | `lib/npu_harness/perfmodel.py` (`decode_tokens_per_s`, `ttft_ms`) | The modelled decode time is weight and KV traffic only; the frozen S3 decode-time tree adds 6 ms per token (nonlinear operations, synchronisation, token return) and the first-token tree adds the prompt transfer and one decode step. KPI margins are therefore optimistic by the fixed overheads (20.5 % becomes about 14 % for WL-01). Recorded in performance-model.md by hand. | Optional `per_token_overhead_ms` and `ttft_overhead_ms` in `[tech]` or per workload, or a `ttft_ms` that includes the first decode step. |
| 13 | Low | `lib/npu_harness/perfmodel.py:460` (`_best`) | When every point is memory-bound on the objective, all tie and the first feasible point in file order wins (DP-01, the largest array). The objective has no tie-break. | A secondary objective (for example minimise `area_mm2` or `power_w`) or report the tie. |
| 14 | Low | `lib/npu_harness/perfmodel.py` (one workload at a time) | Concurrent workloads (WL-17: decode plus a camera stream) cannot be modelled; the bandwidth sum was checked by hand in the architecture spec. | A `concurrent = ["WL-01", "WL-13"]` workload kind that sums traffic and compute per second. |
| 15 | Low | `lib/npu_harness/checks.py:928` (`_not_modelled`) | Only the first WL- ID of each `## Not modelled` line counts. Writing "WL-03, WL-06, WL-12 and WL-15 are accuracy targets" fails with three uncovered IDs. The docstring says so; the skill and the error message do not. | Accept every WL- ID before the first colon or dash, or say "one workload per line" in `transformer-workload-analysis/SKILL.md` and in the message. |
| 16 | Low | `docs/dev/phase2-contract.md:152`, `skills/numerics-quantization/SKILL.md:33` | The format vocabulary has no INT24, yet the frozen REQ-NUM-008 asks for a 24-bit pilot accumulator; the validator does not check formats at all (lax), so INT24 passes silently. | Add INT24 (and arbitrary `INT<n>`) to the vocabulary and validate the column. |
| 17 | Low | `lib/npu_harness/checks.py:1362` (`_crossing_gaps`) | Only ports whose clock is foreign to all of a block's sub-blocks need a CDC row. A block whose sub-blocks run on two clocks (BLK-ddr-ctrl, BLK-host-if) has an internal crossing that the check does not require, although the clock-reset skill says to list it. | Require a CDC row for every pair of distinct clocks among a block's sub-blocks. |
| 18 | Low | `lib/npu_harness/checks.py:1549` (`dft_plan_valid`) | A shuttle pilot must have rows whose Item contains "scan" and "JTAG". A Tiny Tapeout tile has no pins for a TAP, so the plan needs a row saying there is no JTAG; the word match passes it, which shows the check is literal rather than meaningful. | For Tiny Tapeout pilots, accept a "test access" row instead of JTAG, or check the Approach column for a stated access method. |
| 19 | Low | `lib/npu_harness/checks.py:1440` (`power_intent_valid`) versus `upf_draft.py` | The gate check does not enforce one domain per block, the generator does: a hand-written UPF could pass G4 with a table the generator rejects. | Run the same `upf_draft` rules inside `power_intent_valid`. |
| 20 | Low | `lib/npu_harness/checks.py:827` (`sota_survey_valid`) and `skills/architecture-research/SKILL.md:52` | The contract says every survey source is pinned in the source pack; the check only requires `[S#]` to be listed. In this session the network policy refused arxiv.org and hc2024.hotchips.org, so papers were read with the web reader and cited by URL ("not pinned"); the skill has no guidance for a policy refusal other than "save from a browser". | Report unpinned sources as a warning in the check; document the "not pinned, refused by network policy" status in the skill and let `npu-source add` take a URL-only stub. |
| 21 | Low | `skills/uarch/SKILL.md:38` | The Outputs paragraph shows the unrendered `{{DOC_PREFIX}}-AP-<FILE>`; other command skills say "the prefix from `CLAUDE.md`". | Replace with `<PREFIX>-AP-<FILE>` and the pointer to `CLAUDE.md`. |
| 22 | Low | `examples/edge-llm-m2/CLAUDE.md:37`, `:107` | The project instructions written by the Phase 1 init still say "S4 onward: not built yet" and define document areas `PR` and `PRG` only; the `AP` area, the stage-2 paths, `perf/`, `model/` and `constraints/` are missing. There is no migration step when the plugin gains Phase 2. | Have `/npu:arch` (or `npu-state doctor`) offer to refresh the project's `CLAUDE.md` and `AGENTS.md` sections from the current templates. |
| 23 | Low | `examples/edge-llm-m2/CLAUDE.md:23` and the state's `as_of` | `as_of` is the init date, so two days later the project is in as-of mode by the rule in the settings table, while the preset note says it is "not in as-of mode". Repository files fetched today from default branches are, strictly, after `as_of`. | Store `as_of = null` (live mode) unless the user asks for as-of mode; or define as-of mode by a separate flag. |
| 24 | Low | `lib/npu_harness/cli_state.py:556` (`cmd_end`) | `npu-state end` always prints "No stage command is running now.", whether it ended `/npu:arch` or nothing was running. | Print "Ended /npu:arch (S4)" or "Nothing was running". |
| 25 | Low | `evals/score_phase2.py` (survey check) | The on-chip-memory comparison adds every size in the cell; "8 KB ITCM and 32 KB DTCM by default, up to 1 MB each" scored 1064 KB against 40 KB ("off"). The row was rewritten to the default configuration only. | Parse the first configuration, or ask the survey skill's column rule to hold one named configuration per cell (it is only in `references/where-to-look.md` §4). |
| 26 | Low | evidence lint (`npu-trace evidence`) | Node names such as "16nm" count as untagged numbers, so every ADR or note that names a process node needs a tag on the name. | Treat `\d+nm` and tile shapes such as `8x2` as identifiers, like `WL-01`. |

## Missing tooling met

- No cycle-level or mapping tool (Timeloop, ZigZag, SCALE-Sim, LLMCompass, ONNXim) is installed, so the recommended `npu-perf import` cross-check could not run; the design-space skill could ship a tiny SCALE-Sim recipe for the selected point.
- The session's network policy refused arxiv.org and hc2024.hotchips.org for `npu-source fetch`; GitHub raw hosts worked (Gemmini, NVDLA, VTA, Coral NPU, llama-stack, sky130 liberty, Tiny Tapeout tile sizes).

## What worked well

- The contract, the skills and the checks agree closely: every G3 and G4 failure message named the file, the row and the rule, and each fix took one edit.
- `npu-perf` is fast and deterministic, the run IDs are stable, and stale-run detection caught nothing spurious; pasting tables from the run output kept every table within the 1 % agreement rule.
- The golden-model template is solid: test-first extension (group-scaled W4A8, 24-bit pilot GEMM, Llama 3.2 RoPE geometry) took minutes, `npu-perf golden` ran without writing caches, and `numerics_valid` ties each bound to the measured worst case.
- `selection_matrix.py` (totals and cross-checks with the survey and design space), `regmap.py` (SystemRDL with valid identifiers) and `upf_draft.py` (control signals that match the port names) are well designed and caught real mistakes.
- `npu-trace allocation` gives a clear REQ to block, KPI and VP picture and made the G4 coverage gaps obvious.
- `evals/score_phase2.py` checks the survey against ground truth and found a real omission (VTA's micro-op buffer).

## Changes made in the project outside the stage documents

- `.gitignore`: added the model and lint caches, `docs/research/sources/*` with `!docs/research/sources/sources.toml`, and `!perf/runs/` (finding 1).
- `docs/program/risk-register.md` 0.5: RISK-015 and RISK-016 refreshed with the S4 results; RISK-018 (hybrid GEMV mode) and RISK-019 (group-scale encoding accuracy) added.
- ADR-0005 (architecture), ADR-0006 (production node, needed by REQ-PROC-002) and ADR-0007 (power domains and pilot test access), all `Proposed` for the user to accept at G3 and G4.

## Round 2 rework (plugin 0.6.0)

Date: 2026-12-17. Plugin 0.6.0 (AGENTS.md). Scope: every blocking finding of `evals/reports/phase2/review-edge-llm-m2.md` (round 1) and `evals/reports/phase2/architecture-review/edge-llm-m2.md` (round 2), and the 0.6.0 migration (CHANGELOG 0.6.0, `docs/dev/phase2-contract.md` §4 to §6). Only files under `examples/edge-llm-m2/` were edited; no frozen S0 to S3 file, `.npu/**` or `config/gates.toml` was touched (`frozen_intact` passes); no gate was recorded, no ECO opened, no document approved.

### Outcome

| Item | Result |
| --- | --- |
| `npu-gate check G3` | 19/19 pass |
| `npu-gate check G4` | 14/14 pass (plus the expected warning that G4 cannot be recorded before G3) |
| `npu-gate ci` | pass: 35 documents, 0 errors; G0 to G2 green; G3 19/19 (information only) |
| `npu-perf check` | 5 cited runs fresh, all engine version 3: workload RUN-eba433fee0, sweep RUN-3055ae71f6, pessimistic sweep RUN-7b13b712a3, KPI RUN-f13de004ab, golden RUN-6803e23f42 |
| `npu-lint` | 4 perf TOMLs 0 problems; `top.upf`, `pilot.upf` and the 7 `rtl/regs/*.rdl` files 0 problems |
| `upf_draft.py --check`, `--pilot --check` | 3 domains, 0 errors; 1 domain, 0 errors |
| `regmap.py --check` | 60 registers, 0 errors; 7 RDL files compared, no drift |
| `npu-trace validate` / `allocation` | 35 files, 0 errors, 0 warnings; 64 requirements allocated, no gaps or dangling references |
| `npu-trace evidence --strict docs/architecture-and-plan docs/program/risk-register.md` | 0 untagged numeric lines (ADR-0005 to ADR-0008 also clean) |
| Golden tests from a temporary directory | 153 passed; no `__pycache__`, `.pytest_cache` or new `.hypothesis` in the project |
| Selected | CAND-02 at DP-02: 5,120 MACs (80 x 64 in 8 clusters of 10 x 64), 1000 MHz, W4A8 rate 4 operations per MAC per cycle, 15.33 mm² die (RUN-f13de004ab, KPI-10); ADR-0005 |

### Review findings

| Finding | What changed (file, version) | Status |
| --- | --- | --- |
| G3-H1 survey: disclosed competitor architectures called gaps | `sota-survey.md` 0.4: REF-axelera-metis, REF-hailo-10h, REF-sakura-ii, REF-kinara-ara2, REF-deepx-dx-m1, REF-memryx-mx3 and REF-tmac-cpu with their published dataflow and memory; competitor coverage rewritten per competitor; TECH-12 to TECH-16 and an "Edge-LLM techniques, 2024 to 2026" table (BitNet, KIVI, T-MAC, Medusa pinned) | Closed; vendor pages could not be pinned (see open items) |
| G3-H2 REF-coral-npu peak from a marketing claim rated Medium | `sota-survey.md` 0.4: rated Low | Closed |
| G3-H4 criterion 1 scored from compute-bound research the memory-bound run contradicts | `architecture-selection.md` 0.2: criterion 1 re-based on RUN-3055ae71f6 (equal decode, every candidate scores 8); criterion 7 no longer cites the selection itself; totals CAND-02 7.95, CAND-01 7.40, CAND-03 6.75 (`selection_matrix.py` 0 problems); `ADR-0005` revised | Closed |
| G3-H7 MAC-area growth visible only in prose | DP-02 back to the frozen 5,120 MACs (SPEC-003); area model in `design-space.md` 0.2 and `perf/arch.toml` (471 µm² per MAC with two accumulators, 1100 µm² per KB, 8.25 mm² fixed) | Closed |
| G3-H9 KPI-16 contrived; KPI-09 ignores the W4A8 prefill rate and hot leakage | `perf/kpis.toml` and `performance-model.md` 0.2: KPI-16 and the KPI-02 proxy retired (rows 02 and 16); KPI-01 exact (`= 10.24`); KPI-09 is WL-02 prefill at the W4A8 rate with static power at Tj 105 °C, supply-referred through a 0.85 regulator efficiency: 4.003 W against 5 W, margin 19.94 % (RUN-f13de004ab); RISK-022 for the leakage estimate | Closed |
| G3-H10 UINT8 softmax collapses at long rows; no row-sum tolerance; group-scale accuracy unmeasured | `model/npu_golden/softmax.py`: UINT16 output with per-lane cumulative rounding over 128 lanes (`softmax_i8_u16_cum`), row-length guard, causal variant; manifest carries `sum_error`/`sum_tolerance` (4 probability outputs checked); bound 2.0e-5, measured 1.526e-5 (RUN-6803e23f42); `encode_group_scales` measured at 0.032 relative error; `numerics.md` 0.2 (19 rows), VP-005 updated; RISK-019 and RISK-020 | Closed for numerics; MMLU accuracy stays open (RISK-019, VP-028) |
| G3-H11 golden functions missing; vectors short | `conv.py`, `eltwise.py`, `pool.py` (new), `softmax_causal_u16`, `swiglu_i8`, `gemm_pv_u16`; vectors at the production sizes the harness derives from `perf/model.toml` (conv 4608, gemm 8192, norm 3072, rope 128, softmax 4034), grouped GEMM at K = 8,192 on the INT32 edge; `golden-model.md` 0.2; 21 vector files. The review's 3,906-key row is covered by the 4,034-key row (WL-08's 3,906-token prompt plus 128 generated tokens) and the 4,096-key row | Closed |
| G3-H12 (advisory) CONV padding and groups, GEMV format, no compiler review | `isa.md` 0.2: CONV `pad`/`groups`, `afmt`/`wfmt` on GEMM and GEMV, Numerics column, review record by compiler-engineer and chief-architect | Closed |
| G3-H13 (weak) no dated review line on the architecture spec | `architecture-spec.md` 0.2: review record (chief-architect, performance-modeler) | Closed |
| G3-H16 (advisory) risks for long-context softmax, W4A8 prefill power, hot leakage | `risk-register.md` 0.6: RISK-020, RISK-021, RISK-022 | Closed |
| Round 2 "new": decode-bytes conservatism | `perf/model.toml`: `weight_bits` 4.71 (3B) and 5.05 (1B) from the release's tensor mix of 4.25-bit grouped matrices and 8-bit embedding and head, replacing the file-size average | Closed |
| Round 2 "new": golden run command omits the Hypothesis redirect | `golden-model.md` 0.2: command sets `HYPOTHESIS_STORAGE_DIRECTORY` to a temporary folder | Closed; the `.hypothesis/` folder of 2026-12-16 left by the old command is git-ignored and still present |
| G4-H1 DVFS decode point and throttle have no clocking | `clock-reset.md` 0.2 §4: one PLL, divide-by-2 with a glitch-free switch, 16-slot pulse-swallowing throttle, CDC rows; `register-map.md` 0.2: `CLK_CTRL`, `CLK_STATUS`, `THERM_STEP`; ADR-0008 (new); VP-048 | Closed |
| G4-H2 `opnd_in` too narrow; LPDDR4X CKE, CS, RESET_n and Tiny Tapeout `ena` missing; no port sign-off | `microarch-spec.md` 0.2: `act_in` 640, `wgt_in` 512 and `scale_in` 64 bits (148 bytes per cycle for both rates); `lpddr_cke`, `lpddr_cs`, `lpddr_reset_n`, `lpddr_dmi`, `lpddr_zq`, `ena`; Peer column on 115 ports; sign-off by rtl-designer and chief-architect | Closed |
| G4-H3 no compiler review, ring head, firmware/OTP, RoPE table, P_PINMODE path | `register-map.md` 0.2 (60 registers): `RING_HEAD`, `COMPL_*`, `FW_*`, `OTP_*`, `ROPE_BASE`, `ROPE_CFG`, `P_PINMODE.KEY`; compiler-engineer sign-off; `rtl/regs/*.rdl` regenerated; P.MODE (0x85) in `isa.md` 0.2 | Closed |
| G4-H4 note: JTAG read path clk_npu to clk_tck not listed | `clock-reset.md` 0.2: crossing added (16 crossings) | Closed |
| G4-H6 no production power tree; IO ring and PLLs in no block | `block-budget.md` 0.2: Power (production) and Decode power (production) trees tied to KPI-09 and KPI-08 (`budget_rollup` PASS); the 3.0 mm² IO ring and PLLs stay a die-level item, which `pd-plan.md` 0.2 places on the 16.0 mm² production die at 72 % | Closed (IO ring has no BLK by design) |
| G4-H7 no STA row; VP-005 without long rows; VP-007 vectors absent; no EWADD or POOL rows; throughput only at S14 | `verification-plan.md` 0.3: VP-047 (STA at 1.0 GHz), VP-049 to VP-051 (analysis rows for REQ-PERF-001, REQ-PERF-002, REQ-MEM-002), VP-043 (EWADD), VP-044 (POOL), VP-045 (CONV), VP-046 (probability-value product), VP-052 (pre-silicon throughput on an emulator at S7), VP-053 (DRAM through standby), VP-054 (pilot test mode), VP-055 (firmware and OTP); VP-005 and VP-007 at production sizes with vectors present | Closed |
| G4-H8 pilot test mode entered by a non-existent pin command | `dft-plan.md` 0.2: P.MODE with a two-command unlock (0xA then 0x5), `TEST_MODE` held until `rst_n`, `P_PINMODE` off the chain, `ena` gating (template source pinned as `tt-template-project-v`); ADR-0007 revised | Closed |
| G4-H12 (advisory) no S5 risks | `risk-register.md` 0.6: RISK-023 (1 GHz timing), RISK-024 (CDC), RISK-025 (DRAM retention through gating), RISK-026 (PHY IP) | Closed |
| Round 1 / round 2 harness defects (G4 before G3, golden fitness, `kpis_met` margin on definitional peaks, one rate per point, weak G4 checks, as_of, evidence on `allocation.md`, `npu-source check`, pilot UPF, reviewer allowlist) | Plugin items, not project items; 0.6.0 fixed most of them and this project now uses the fixes (exact KPI targets, per-precision rates, golden coverage, analysis VP rows, power trees, `--pilot` UPF) | n/a for the project |

### Migration items (0.6.0)

| Item | What changed (file, version) | Status |
| --- | --- | --- |
| Golden template v4 | `model/npu_golden/__init__.py` `__template_version__ = 4`, package 2.0.0; template tests adopted; 153 tests | Done |
| Production-size vectors | `vectors.py` `LONG_ROWS`, `LONG_K`, `ROPE_DIMS`, `LONG_CONV`; `golden_coverage` passes | Done |
| `plane` and `regulator_efficiency` on power and energy KPIs | `perf/kpis.toml`: KPI-08, -09, -13, -15 `plane = "supply"`; `perf/arch.toml` 0.85, `arch-pessimistic.toml` 0.80 | Done |
| MAC count at most the frozen 5,120 | Every design point at 5,120 MACs (`perf/arch.toml`) | Done |
| Every run at engine version 3 | 5 runs re-recorded; engine-1 citations removed from every document (history rows say "superseded") | Done |
| ISA Numerics, Partition States, Port Peer columns | `isa.md` 0.2, `architecture-spec.md` 0.2, `microarch-spec.md` 0.2 | Done |
| Sign-off tables | `microarch-spec.md` 0.2 (rtl-designer, chief-architect: micro-architecture, ports); `register-map.md` 0.2 (compiler-engineer: registers) | Done |
| CDC rows between connected blocks on different clocks | `clock-reset.md` 0.2: 16 crossings cover every port | Done |
| Analysis VP rows for REQ-PERF-001, PERF-002, MEM-002, CLK-001 | VP-049, VP-050, VP-051, VP-047 | Done |
| PD plan `Die area (production)`, `Utilisation (production)` | `pd-plan.md` 0.2: 16.0 mm², 72 % | Done |
| KPI-10 unit `mm2 die` | `perf/kpis.toml`, `performance-model.md` 0.2 | Done |
| Pilot power states in a pilot table under `## 4. Pilot die` | `power-intent.md` 0.2: PD_PILOT on VCCD 1.8 V | Done |
| LPDDR4X RESET_n and CKE ports with IO-retention exceptions | `microarch-spec.md` 0.2 ports; `power-intent.md` 0.2 PD_DDR `io-retention: BLK-ddr-ctrl/lpddr_cke, BLK-ddr-ctrl/lpddr_reset_n` | Done |
| Regenerate `top.upf` and `pilot.upf` | `constraints/upf/top.upf` (3 domains), `pilot.upf` (new, 1 domain) | Done |
| Regenerate `allocation.md` and `rtl/regs/*.rdl` | Both regenerated; no drift | Done |

### Design changes in this round

- **MAC count.** DP-02 is exactly the frozen 5,120 MACs (8 clusters of 10 x 64) at 1.0 GHz; the earlier 6,144-MAC margin is gone. The W4A8 rate (two 4 x 8 products per PE sharing one activation, two INT32 accumulators) and 4.71 bits per weight carry prefill and decode. ADR-0005 revised.
- **Softmax at production context.** UINT16 probabilities with per-lane cumulative rounding over 128 lanes, so every row of up to 4,096 keys keeps its mass within the stated row-sum tolerance; the probability-value product runs UINT16 x INT8 in two unsigned-byte passes (`gemm_pv_u16`).
- **Power tree.** Third domain PD_DDR for the LPDDR4X controller and PHY, gated in D3hot-standby with IO retention on CKE (low) and RESET_n (high); pilot die in its own PD_PILOT; production power trees in the block budget. ADR-0007 revised.
- **DVFS clocking.** Glitch-free divide-by-1/2 switch and 16-slot pulse-swallowing throttle in `clk_gen`, firmware and thermal-loop registers, crossings and VP-048. ADR-0008 (new).

### KPIs at DP-02 (RUN-f13de004ab)

| KPI | Value | Target | Margin |
| --- | --- | --- | --- |
| KPI-01 peak INT8 | 10.24 TOPS | = 10.24 | 0 (exact) |
| KPI-03 WL-01 decode | 12.19 tokens/s | >= 8 | 52.35 % |
| KPI-04 WL-02 first token | 535.2 ms | <= 1500 | 64.32 % |
| KPI-05 WL-05 first token | 196.1 ms | <= 600 | 67.32 % |
| KPI-06 WL-11 | 90.22 frames/s | >= 50 | 80.44 % |
| KPI-07 WL-13 | 71.11 frames/s per stream | >= 30 | 137 % |
| KPI-08 WL-01 typical power | 1.918 W | <= 3 | 36.06 % |
| KPI-09 maximum power | 4.003 W | <= 5 | 19.94 % |
| KPI-10 die area | 15.33 mm2 die | <= 20 | 23.34 % |
| KPI-11 WL-04 decode | 29.85 tokens/s | >= 18 | 65.86 % |
| KPI-12 WL-08 first token | 2435 ms | <= 6000 | 59.42 % |
| KPI-13 WL-10 energy | 196.3 mJ/token | <= 400 | 50.93 % |
| KPI-14 WL-14 | 749.3 images/s | >= 400 | 87.32 % |
| KPI-15 WL-16 energy | 33.95 mJ/frame | <= 66.67 | 49.08 % |

At the pessimistic corner (RUN-7b13b712a3) every DP-02 target still holds; the thinnest are WL-16 energy 56.56 mJ and WL-11 60.15 frames/s, and the highest power is 4.397 W.

### Still open

- **Unpinned sources.** Ten REF rows rest on URLs the network policy refused to pin (`sota_survey_valid` warning): REF-tpu-v1, REF-flightllm, REF-hsa-edge-llm, REF-intel-npu4, REF-axelera-metis, REF-hailo-10h, REF-sakura-ii, REF-kinara-ara2, REF-deepx-dx-m1, REF-memryx-mx3. The four README sources pinned today (bitnet, kivi, tmac, medusa) have no publication date recorded, because a README on a default branch has no fixed date; `npu-source check` notes them. Recording the stage's own date needs `npu-state as-of`, which is the user's call.
- **RISK-021.** Decode at its full rate draws 3.132 W at the pessimistic corner, above REQ-PWR-002's 3.0 W; at the frozen 8 tokens/s it draws 2.617 W (RUN-7b13b712a3). The runtime paces decode or uses the 0.5 GHz point.
- **RISK-022.** Static power at Tj 105 °C is 4 x the S3 leakage leaf, an engineering estimate without foundry data.
- **RISK-019.** The group-scale encoding error is measured (0.032 relative); the MMLU accuracy of REQ-NUM-005 and REQ-NUM-006 is measured only at VP-028.
- **RISK-016, RISK-023.** DRAM efficiency and 1 GHz timing of the two-accumulator PE are model assumptions until S6 and S9.
- **No cycle-level cross-check.** No mapping or cycle simulator is installed, so `npu-perf import` was not run.
- **ADRs.** ADR-0005, ADR-0007 and ADR-0008 are `Proposed` for the user to accept at G3 and G4.
- **Old run files.** The five engine-version-1 runs committed in round 1 (RUN-20539b90a6, RUN-5ee533ce85, RUN-a8a9ff5eb3, RUN-e1bc2dc09e, RUN-ef4038c86f) remain in `perf/runs/` uncited; they are stale and no document relies on them.

### Plugin defects found in this round

| # | Severity | Where | Finding |
| --- | --- | --- | --- |
| R2-1 | Medium | `skills/python-golden-model/templates/model/tests/test_vectors.py` (`WriteTest`) | `WriteTest` compares each manifest row's keys with a fixed set that lacks `reduction`, so it fails as soon as a project case states the reduction the v4 guidance asks a convolution set to state; the template passes only because its own cases state none. Fixed in the project copy only. |
| R2-2 | Medium | `isa_numerics_mapped` | A Numerics cell naming several ops is split on `;` and `,`, so an op name that contains a comma ("GEMM (W4A8, group 32)") is broken into two unknown names; ops were renamed to avoid commas. |
| R2-3 | Low | contract §5 roofline rule | With per-precision `rates`, the phase roofline uses the base rate, so effective GOPS can exceed "attainable" (WL-02 at the W4A8 rate); the contract's effective <= attainable reading does not hold. |
| R2-4 | Low | block-budget contract | Leaves must name BLK- IDs, but the S3 module roots also hold off-chip DRAM, regulator loss and PHY items with no block; handled here with supply-referred block leaves and prose. |
| R2-5 | Low | `perfinputs.py` engine validation | `area_per_mac_um2` must be > 0, so a view engine that reuses the main array (INT8 attention on the W4A8 array) needs a token area of 1e-4 µm² per MAC. |
| R2-6 | Low | `kpis_met` metric `peak_tops` | Peak is evaluated at the base rate only, so a W4A8 peak requirement (REQ-PERF-002) cannot be a KPI and is closed by an analysis VP row instead. |
| R2-7 | Low | run identity | Any byte change in a perf TOML, a comment included, makes every run that read it stale; by design, but worth a line in the skill, since a comment fix forced a KPI re-run and citation updates. |
| R2-8 | Low | Sign-off table schema | The `Role / Scope / Date / Note` table is recognised in every document and its Scope enum allows only micro-architecture, ports and registers, so an architecture-spec or ISA review record must use other headers. |
