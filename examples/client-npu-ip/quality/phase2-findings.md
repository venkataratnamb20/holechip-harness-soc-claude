# Phase 2 harness findings: client-npu-ip through S4 and S5

Run date 2026-12-16. The example project was taken through `/npu:arch` (S4) and the `/npu:uarch` (S5) documents exactly as a session would, without subagents (each role played in turn). Paths below are relative to the plugin repository unless they start with `examples/client-npu-ip/`.

## Outcome

| Item | Result |
| --- | --- |
| `npu-gate check G3` | 16/17: every check green except `kpis_met` (finding F1) |
| `npu-gate check G4` | 14/14 green |
| `npu-gate ci` | exit 0 (G3 shown as information) |
| `evals/score_phase2.py` | 98.7 / 100; only G3 `kpis_met` lost points |
| Selected architecture | CAND-01 (weighted 8.10) at DP-01: weight-stationary 64x64 array, 1.4 GHz, 2048 KiB SRAM, 64 GB/s; fallback CAND-03 (7.80) |
| KPIs at DP-01 | 11 rows, all Pass, smallest margin 12% (RUN-127ac47f23) |
| Runs | workload RUN-635189023e, sweep RUN-15fde73ddd, kpi RUN-127ac47f23, golden RUN-d58b7305ca, sensitivity RUN-efc4f093bb, pilot RUN-cbb26185f3 / RUN-710b35648f / RUN-0351cd64f0 |

## Defects and friction

Severity: **High** blocks a gate or loses evidence, **Medium** forces a workaround or misleads, **Low** is friction or cosmetic.

### High

- **F1. `kpis_met` cannot cover a pilot-scope `Must` performance requirement.** `lib/npu_harness/checks.py:1086-1110` requires every KPI row's run to model the selected design point and every `Must` `REQ-PERF-` to be cited by a KPI row. REQ-PERF-012 (`[Pilot]` 16 MACs at 50 MHz on Sky130) can only be evaluated at a pilot point (DP-51) with a Sky130 `[tech]` block, and a second `kpi` run at DP-51 is rejected (`RUN-… models DP-51, not the selected point`). On top, the 10% `kpi_margin_pct` applies to exact-value requirements (16 MACs at a fixed 50 MHz template clock passes at 0% by construction), so no honest design can pass it. The only ways to green are a misleading proxy row or a waiver; this run left it red, documented the pilot KPIs in `performance-model.md` section 5 (RUN-0351cd64f0) and logged RISK-018. Fix: let `perf/kpis.toml` (and the KPI table) carry per-row `point`, accepting the selected point plus a pilot point declared in `design-space.md` (for example a `Pilot` column or `Selected: Pilot`); skip `[Pilot]`-scope requirements at the production point when a pilot point exists; and allow a declared `margin = "exact"` (or a per-metric margin, none for point metrics fixed by a requirement) instead of applying 10% to equalities. Contract §4.1 KPI table and §6 `kpis_met` need the same change.
- **F2. The `.gitignore` template ignores the G3 evidence.** `skills/harness-setup/templates/gitignore:11` has `runs/`, which matches `perf/runs/` at any depth (`git check-ignore` confirmed `perf/runs/RUN-*.json` ignored). Cited run records would never be committed, so `perf_runs_intact` and G3 fail on any clean clone or in CI. The same line is in `examples/edge-llm-m2/.gitignore:11`, `examples/secure-iot-mcu/.gitignore:11` and `examples/smart-camera-soc/.gitignore:11` (not edited here). Fix: `/runs/` (anchored) or an explicit `!perf/runs/`; add a health check that every `perf/runs/*.json` of an example is tracked. Fixed in this project's `.gitignore`.
- **F3. Rendered KPI margins fail their own validator.** `npu-perf kpi` renders every number to four significant digits (`lib/npu_harness/perfmodel.py:734-736` `_num`, used by `render_kpis` at 816-842), but `_margin_check` (`lib/npu_harness/validators.py:628-634`) requires the Margin within 0.5 percentage points of the value recomputed from the Target and Model cells. KPI-06 (28,672 frames/s against 30) rendered `95470` while the check wanted `95466.67`, so pasting the run verbatim, as every skill demands, fails `npu-trace validate` and `kpis_met`. Workaround used: the run record's exact values (28672, 95473.33). Fix: render Margin with two decimals (and Model with enough digits that the recomputed margin agrees), or make the tolerance relative (for example 0.5 pp or 0.1%, whichever is larger).

### Medium

- **F4. One technology node per `perf/arch.toml`.** `lib/npu_harness/perfinputs.py` (`_TECH`, one `[tech]` table) and contract §5.3. A project with an open-PDK pilot and a production node (every `[Pilot]`/`[Prod]` SRS) needs a second set of files (`perf/pilot/*.toml` here), which the skills never mention and the gates only half support (F1). Fix: allow `[[tech]]` tables named by `node` and a `tech` key per point.
- **F5. The engine ignores precision.** `perfmodel.peak_gops` (`lib/npu_harness/perfmodel.py:284-293`) uses `ops_per_mac` only; `precision` is a label. INT4 weights at twice the INT8 rate (REQ-PERF-002), FP16 at half (REQ-NUM-004) and W4A16 cannot be modelled per workload, so the time-to-first-token KPIs carry an unmodelled assumption (performance-model.md section 3). Fix: per-precision rate factors on a point (`rates = {INT8 = 1, W4A8 = 2, FP16 = 0.5}`) and a `precision` key per workload.
- **F6. Candidates that differ in organisation model identically.** One `utilization` and one `area_fixed_mm2` per `[tech]` (`perfinputs.py` `_TECH`): CAND-03 (four engines with vector DSPs) gives exactly DP-01's numbers (DP-04 = DP-01 in RUN-15fde73ddd), so the selection's area and utilisation differences live only in hand assumptions. Fix: optional per-point `utilization` and `area_extra_mm2` (and `static_power_mw`) overrides.
- **F7. `npu-trace evidence <directory>` does not walk the directory.** `skills/arch/SKILL.md:79`, `skills/uarch/SKILL.md:75` and `skills/design-space-exploration/SKILL.md:72` tell the agent to run `npu-trace evidence docs/architecture-and-plan/architecture`; the CLI reports `[unreadable] cannot read the file`, and `npu-trace evidence docs` prints "1 files checked, 0 numeric prose lines" — a false green over a whole tree. Fix: recurse into directories (every `*.md`), or fail loudly and change the skill text to a glob.
- **F8. `npu-source` has no path for sources a sandbox cannot download.** `npu-source fetch` was refused by the session proxy for arxiv.org (and the skill offers only `npu-source add <file>`), so six of the survey's sources are cited by URL and read through the web, unpinned. GitHub designs worked through a sparse `git clone` at a dated commit plus `npu-source add`, which no skill mentions. Fix: document the git route for repositories in `skills/architecture-research/references/where-to-look.md`, and add `npu-source note <url> --quote "…" --date …` that pins a dated excerpt file when the document itself cannot be downloaded.
- **F9. Plain-text sources get no searchable text.** `lib/npu_harness/sources.py:441` returns "no text: the file is neither a PDF nor a web page" for `.scala`, `.spec` and `.json` sources (Gemmini `Configs.scala`, NVDLA `nv_small.spec`, VTA `vta_config.json`), so `npu-source find` cannot search the very configuration files the skill calls the best evidence. Fix: treat any UTF-8 file as text.
- **F10. The `.gitignore` template drops the pinned files that `npu-source check` needs.** `docs/research/sources/*` is ignored (template lines 20-21), but `/npu:arch` step 4 runs `npu-source check`, which exits 1 when a pinned file is missing, so a second machine or CI cannot pass the command's own validation. Fix: give `npu-source check` a `--manifest` mode (hashes recorded, files optional) for CI, or say in the arch skill that the check runs only where the pack was fetched.
- **F12. The project `CLAUDE.md` is stale for Phase 2.** `examples/client-npu-ip/CLAUDE.md:29` and `:37` say S4 onward is "not built yet", its artifact table and document-ID rule list only the `PR` and `PRG` areas (no `AP`), and no `perf/`, `model/` or `constraints/` paths. `CLAUDE.md` is the project's "source of truth" for agents. Fix: regenerate the stage, artifact and ID sections from `npu_harness.layout` when Phase 2 is installed (an upgrade command for existing projects), and refresh the five examples.
- **F13. Two areas for the same tile.** `lib/npu_harness/tiles.py` gives the Sky130 4x2 tile 0.1541 mm² (from the analog outline 682.64 × 225.76 µm), while the frozen S3 budget uses 8 × 167 × 108 µm = 0.1443 mm²; `pd_plan_valid` checks the larger one, so a die between the two passes G4 but breaks the S3 root. Fix: one tile table used by both `ppa-budget` and `pd_plan_valid`.
- **F14. The UPF draft's one-domain-per-block rule contradicts the sub-block table.** `skills/low-power-upf/scripts/upf_draft.py:11` requires each block in one power domain, while contract §4.2 gives each sub-block its own domain; BLK-sram's retained 64 KiB bank (PD_RET) and its main banks (PD_CORE) cannot both be expressed, so the UPF places the whole SRAM in PD_RET (noted in `power-intent.md`). Fix: allow `BLK-<slug>.<sub-block>` elements in the Blocks column.
- **F15. Retention `none` produces `set_retention … -elements {}`.** Contract §4.2 says to write `none` when nothing is retained, but `power_intent_valid` still requires a `set_retention` for every switchable domain, so the draft emits an empty-element retention strategy (`constraints/upf/top.upf`, PD_CORE) that real UPF tools are likely to reject. Fix: accept a switchable domain whose Retention is `none` without `set_retention`.

### Low

- **F11. Copying the golden-model template can bring caches into `model/`.** In a working checkout `skills/python-golden-model/templates/model/npu_golden/__pycache__/` and `templates/model/tests/__pycache__/` exist (untracked and git-ignored, left by the plugin's own test runs), and `skills/python-golden-model/SKILL.md` step 2 says only "copy the template"; a plain `cp -r` from a local plugin checkout puts caches under `model/`, which G3 freezes. Copied here with `tar --exclude=__pycache__`. Fix: give the exact copy command (excluding caches) in the skill, or a small `npu-perf golden --init` that copies the template cleanly.
- **F16. Unresolved template placeholder in a command skill.** `skills/uarch/SKILL.md:38` says "`{{DOC_PREFIX}}-AP-<FILE>`" where `skills/arch/SKILL.md` says `<PREFIX>`; agents may copy the literal braces.
- **F17. Golden-model document ID breaks the `<PREFIX>-AP-<FILE>` rule.** `skills/python-golden-model/SKILL.md:36`, `:50` and `templates/golden-model.md:5` use `-AP-GOLDEN` for `golden-model.md` (this run used `CLIENTNPUIP-AP-GOLDEN-MODEL`). `docs_versioned` does not notice either way: `lib/npu_harness/versioning.py:31` only checks the ID's shape, not its prefix, area or file stem. Fix: align the template and check the ID against `layout`.
- **F18. KPI targets are rounded when rendered.** `str(Target)` uses `format_number` (`lib/npu_harness/perfinputs.py:107`), so `<= 0.086573` (the SRS's 86,573 µm²) shows as `<= 0.08657`; a reviewer comparing KPI targets with the SRS sees a different number. Fix: render the target as written in `kpis.toml`.
- **F19. Missing metrics force unit conversions of frozen targets.** Contract §5.6 has no real-time factor (REQ-PERF-007 had to become latency ≤ 2 ms per 10 ms hop) and no core-count multiplier (REQ-PERF-011's 40.96 TOPS for four cores became 10.24 TOPS per core). Both are equivalent but read like moved targets at review. Fix: `real_time_factor` (with an `audio_ms` key on the workload) and a `cores` factor for point metrics.
- **F20. Objective constraints cannot use DRAM bandwidth.** Point metrics are `peak_tops`, `area_mm2`, `sram_kb`, `macs`, `clock_mhz` only (contract §5.6), so the sweep's objective best was DP-05, which needs four AXI managers against REQ-IF-001; the architect overrode it. Fix: add `dram_gbps` to the point metrics.
- **F21. Evidence lint counts identifiers as numbers.** "4x2", "Hot Chips 2024", "ISSCC 2021", "2-flop" and "64-byte" were flagged as untagged numbers (`npu-trace evidence`), so prose gets tags on names. Fix: ignore years inside venue names and tokens such as `NxM`, `N-flop`, `N-byte` when they name a thing.
- **F22. Pilot KPI IDs cited in prose are "dangling".** `performance-model.md` cites KPI-51 to KPI-54 of the pilot run; `npu-trace validate` warns because only the KPI machine table defines KPI IDs. Fix follows F1.
- **F23. `regmap.py` copies evidence tags into SystemRDL.** `rtl/regs/ctrl.rdl` has `desc = "Register-map version 1.0 [A1]"`; tags belong to documents, not generated RTL collateral. Fix: strip `[S#]`/`[A#]` in `skills/register-map/scripts/regmap.py`.
- **F24. `npu-perf sweep` reports a broken pipe as an error.** `npu-perf sweep … | head -1` printed `npu-perf sweep: [Errno 32] Broken pipe` (the run was recorded); Phase 1 §7 asks for a silent exit 141 on a closed stdout, as `npu-perf show` does.
- **F25. `selection_matrix.py totals --write` places the totals after the score-basis section.** With no existing section it writes `## Weighted totals` just before `## Sources` (`skills/architecture-selection/scripts/selection_matrix.py`), far from the matrix it summarises; the template puts it right after the matrix.
- **F26. Eval over-counts on-chip memory.** `evals/score_phase2.py:245-257` sums every size in the cell, so REF-coral-npu's "8 KB ITCM and 32 KB DTCM by default, up to 1 MB each" scores 1064 KB against the ground truth of 40 KB ("off"). Fix: ignore sizes after "up to" or parse only the default configuration.
- **F27. `Area (pilot)` rows for production-only blocks.** Contract §4.2 (Budget) requires an `Area (pilot)` row for every `BLK-` of a shuttle-pilot project, so five production-only blocks carry zero rows in `block-budget.md`. Fix: a scope column (pilot, production, both) in the Block table that the budget and PD checks honour.
- **F28. The arch command's allowed tools omit `npu-source fetch` and `add`.** `skills/arch/SKILL.md:6` allows only `npu-source check`; this is right when the researcher subagent runs, but a host without subagents (Cowork chat, Codex) must ask for every fetch.

## What worked well

- Run records (`perf/runs/RUN-*.json`) with input hashes, staleness and kind checks made every number traceable; `perf_runs_intact`, `design_space_valid`, `roofline_valid` and `workload_analysis_valid` caught real mismatches immediately and their messages named the row and the column.
- `npu-perf show RUN --format md` made it easy to paste tables instead of retyping them; the 1% agreement checks are the right strictness.
- `selection_matrix.py` (totals, check with `--survey` and `--design-space`) worked first time and made the weight-sensitivity test cheap.
- The golden-model template is solid: test-first extension with `gemm_w4a16` took minutes, vectors are deterministic, and `npu-perf golden` ran pytest without leaving caches in `model/`.
- `regmap.py`, `upf_draft.py` and `budget_rollup.py` gave immediate, specific feedback; G4's checks (ports versus clocks, CDC coverage, UPF versus power states, budget roots versus S3, area fit) are concrete and caught a non-measurable coverage goal.
- `npu-trace allocation` made the REQ → BLK/KPI/VP chain visible and its G3/G4 switch on the verification plan worked as specified.
- `frozen_intact` and the guard kept every frozen product-research file untouched through the whole run.

## Round 2 rework (plugin 0.6.0)

Run date 2026-12-17. Rework of S4 and S5 after the independent architecture review (`evals/reports/phase2/architecture-review/client-npu-ip.md`, 20/40, G3 and G4 failed), and migration to plugin 0.6.0. Frozen S0–S3 files, `.npu/**` and `config/gates.toml` were not touched; no gate was recorded and no ECO opened. Every run is engine version 3.

### Outcome

| Check | Result |
| --- | --- |
| `npu-gate check G3` | 19/19 pass. The one warning is that six REF rows rest on unpinned URLs (RISK-025) |
| `npu-gate check G4` | 14/14 pass. Warning: G4 cannot be recorded until G3 is passed (expected) |
| `npu-gate ci` | ok: 35 files, 0 errors, 3 warnings (KPI-02 retired in prose twice; a historical revision row of the risk register cites a deleted run) |
| `npu-perf check` | 12 runs, all fresh and ok |
| `npu-lint` | 18 files (10 perf TOMLs, `top.upf`, `pilot.upf`, 5 RDL), 0 problems |
| `upf_draft.py --check` / `--pilot --check` | 3 domains, 0 errors, 0 warnings / 1 domain, 0 errors, 0 warnings |
| `regmap.py --check` | 58 registers, 0 errors, 0 warnings, no drift in 5 RDL files |
| `npu-trace validate` | 0 errors |
| `npu-trace evidence --strict` | `docs/architecture-and-plan/` and `docs/program/`: 0 untagged lines. The default scope still exits 1 on 10 pre-existing lines in 8 frozen S0–S3 documents (fixing them needs an ECO). ADR-0001, ADR-0002 and ADR-0004 keep 4 pre-existing untagged lines |
| Golden tests from a temp dir | 148 passed (RUN-4d67b85c11), template version 4; no `__pycache__`, `.pytest_cache` or `.hypothesis` left in the project |
| Runs | workload RUN-9db2c733be (production) and RUN-229150d4da (pilot); sweeps RUN-08a454b4ed (production), RUN-1f1006e717 (pilot), RUN-9a73fdb595 (pessimistic), RUN-7f9fd6d777 (client utilisation), RUN-29f1215f32 (peak, pessimistic); kpi RUN-88287e66a5, RUN-ff56ea4679 (peak activity), RUN-694b72f96f (pilot); import RUN-8584d6d199 (array mapping); golden RUN-4d67b85c11. The nine version-1 runs and the stale intermediates were deleted |

### Review findings

| Finding | What changed (file, version) or why it stays open |
| --- | --- |
| G3-H1 Survey: Hexagon called a gap, Ethos-U85 dismissed, no low-bit or decode research, "no W4A16 reference" | `sota-survey.md` 0.3: REF-qualcomm-hexagon (Chips and Cheese, from the V73 references) and REF-arm-ethos-u85 (Arm's pinned Vela 5.3.0 model: 4 cores, output micro-blocks, Acc48); TECH-14 group-scaled INT4 (pinned AWQ README), TECH-15 wide accumulators; decode and W4A16 gap rows rewritten with BM-03 and BM-04; a REQ-PERF-011 gap row; competitors not yet surveyed are no longer called undisclosed |
| G3-H4 Selection weights against the SRS and MRD | `architecture-selection.md` 0.2: all-Must criteria 0.15 each, non-GEMM and area 0.075 each, latency and contexts 0.05 each; rescored from RUN-08a454b4ed at 1.25 GHz with die areas from the density model. CAND-01 8.20, CAND-03 8.05, CAND-04 7.30, CAND-02 6.92. Sensitivity stated: a tie when non-GEMM takes area's weight, and CAND-03 first if 0.05 moves from the pilot to contexts. `ADR-0005` revised |
| G3-H9 KPI credibility | `performance-model.md` 0.3 and ADR-0006. DP-01 at 1.25 GHz, KPI-01 the exact `= 10.24`. KPI-09 at full activity (RUN-ff56ea4679, 1.195 W). W4A16 at the INT8 rate everywhere. KPI-02 retired; REQ-PERF-011 is carried by DP-07, the EVT commands and VP-039. KPI-52 is in the table (14.09%, ADR-0007). GEMV weight reload is modelled with an array mapping (RUN-8584d6d199) and a 1024-bit load path. Decode is still at 100% of 64 GB/s (DP-06 shows 34 GB/s) |
| G3-H10 Numerics: UINT8 softmax on long rows, no row sum, no 16-bit method, no W4A16 accuracy result | `numerics.md` 0.2: UINT16 long-row and masked INT16 softmax with row-sum checks, INT16 RMSNorm, SiLU and RoPE methods and bounds, group-scaled INT4 (AWQ INT4-g128). **Open:** no source states the WL-04 score at INT4-g128; it is measured in S7 (RISK-020, VP-022) |
| G3-H11 Golden coverage at production sizes | Golden template v4; 27 functions, vectors at K 8192, rows of 3072, head dimension 128, conv reduction 4608; ELTWISE, POOL, mask, sigmoid and tanh, FP16, INT16 requantisation and attention operands added (RUN-4d67b85c11). `golden-model.md` 0.2 |
| G3-H12 ISA against compiler needs | `isa.md` 0.2: Numerics column; GEMM.I16 for attention operands; per-channel REQUANT table; group scales; CONV; FP16 with a golden function; pilot host fallbacks named; EVT.SIGNAL and EVT.WAIT; FW.BOOT; GEMM.ACC retired |
| G3-H13 (weak pass) No dated sign-off on the architecture | ADR-0005 to ADR-0008 dated 2026-12-17 by the chief architect; contract Sign-off scopes do not include `architecture`, so no Sign-off table was added to `architecture-spec.md` |
| G3-H16 (advisory) Risks missing | `risk-register.md` 0.7: RISK-020 (WL-04 accuracy), RISK-021 (energy per operation), and RISK-015, -016 and -017 restated |
| G4-H1 Features final | ADR-0008: FP16 kept with a golden function; 16-bit non-GEMM path final; firmware load and authentication path final (FW_BASE, FW_LEN, FW_AUTH, FW_BOOT); four-core configuration architected (DP-07, cluster events, CORE_ID and CORE_COUNT); FP8, MX, sparsity, KV compression, more contexts and a vector unit recorded as MVP non-goals |
| G4-H2 Ports frozen | `microarch-spec.md` 0.2: 114 ports with Peer, 53 connections all checked; idle, clock-gate, events, doorbell, register forward, firmware, retained-bank and pilot non-GEMM paths complete; ret_ctrl widths match; Sign-off rows for rtl-designer and chief-architect |
| G4-H3 Registers for firmware | `register-map.md` 0.2: RINGn_HEAD and RINGn_DONE, WIN_LOCK (RW1S), secure-only firmware handshake registers, CORE_ID, CORE_COUNT, EVT_STATUS, 64-bit counter snapshots (SNAP, SNAP_SEQ), pilot NL_LEN and NL_PARAM; compiler-engineer Sign-off; RDL regenerated |
| G4-H5 Power intent | `power-intent.md` 0.2: BLK-sram (1984 KiB) in PD_CORE, new BLK-ret-sram (64 KiB) in PD_RET; the AXI4-Lite subordinate and doorbell decode in BLK-pmu (PD_AON), with SLVERR while PD_CORE is off; idle flags clamp to 1; Path table; PD_PILOT in `## 4. Pilot die`; `top.upf` and `pilot.upf` regenerated |
| G4-H6 (note) Only area and power roots carried down | `block-budget.md` 0.3: idle and retention power trees added; production area leaves from the die model, not the S3 leaves |
| G4-H7 Verification plan | `verification-plan.md` 0.3: `analysis` rows VP-034 to VP-040 (REQ-PERF-001, REQ-CLK-001, REQ-CLK-002, REQ-PWR-001, REQ-PWR-002, REQ-PERF-011, REQ-PROC-002); production-size and 16-bit non-GEMM rows (VP-041 to VP-043); concurrent contexts (VP-044); doorbell wake from Retention (VP-045); shared multiplier (VP-046); Should performance rows (VP-047 to VP-050); 51 rows |
| G4-H12 (advisory) No S5 risks | RISK-022 (CDC), RISK-023 (power gating and retention), RISK-024 (licensee integration), RISK-025 (unpinned sources) |
| Rubric 4: area constants circular, single utilisation, pilot energy | Area from Sky130 cells (pinned), the Ibex README and N5 densities (die model in `design-space.md` 0.3); per-engine utilisation from the array mapping times a 0.8 system factor. **Open:** the 0.8 system factor and 0.11 pJ per operation are estimates until S6 (RISK-017, RISK-021). The pilot energy constant is unchanged (KPI-53 has 35.24% margin) |
| Rubric 2: CAND-02 rejected on an assumed clock; CAND-03 models like CAND-01 | DP-03 runs at the specified clock with its own utilisation, energy and area (A10); DP-04 carries its DSP area. The model still cannot tell CAND-03's throughput from CAND-01's, and the selection says so |
| Stale cache (`.hypothesis/`, 2026-12-16 01:22) and stale uncited run RUN-0351cd64f0 | Deleted, together with all version-1 runs |

### Migration items (0.6.0)

| Item | What changed (file, version) or why it stays open |
| --- | --- |
| Golden template v4, production-size vectors | `model/npu_golden/` 2.0.0 (template 4), 27 cases with LONG_ROWS, LONG_K, ROPE_DIMS and `reduction`; `model/vectors/` regenerated; golden RUN-4d67b85c11 |
| `plane` on power and energy KPIs | `perf/kpis.toml` KPI-10, `perf/peak/kpis.toml` KPI-09, `perf/pilot/kpis.toml` KPI-53: `plane = "core"` |
| `Yes` point at or below SPEC-070 | DP-01 at 1250 MHz with 4096 MACs; DP-02 keeps 1400 MHz as "needs an ECO" (ADR-0006) |
| Every run at engine version 3 | All 12 cited runs re-recorded (list above) |
| ISA `Numerics` column | `isa.md` 0.2, 12 data-transforming commands mapped |
| Partition `States` column | `architecture-spec.md` 0.2 |
| Port `Peer` column, Sign-off tables | `microarch-spec.md` 0.2, `register-map.md` 0.2 |
| CDC rows between connected blocks on different clocks | Every inter-block connection is on one clock; `clock-reset.md` 0.2 has 19 crossings, including BLK-pmu's idle_in (clk_core to clk_aon) and each block's cg_en |
| `analysis` VP rows | VP-034 to VP-040 |
| PD rows `Die area (production)` and `Utilisation (production)` | `pd-plan.md` 0.2: 1.239 mm2, 87% (1.078 ≥ 1.0749 mm2 of leaves) |
| KPI-11 in `mm2 die`, modelled honestly | Sourced die model (99.54 µm² per MAC, 317.93 µm² per KiB, 0.1803 mm² fixed); 1.239 mm² die, 17.39% margin; pessimistic corner 1.417 mm² |
| PD_PILOT in a pilot table | `power-intent.md` 0.2 `## 4. Pilot die`; `pilot.upf` |
| `u_sram` split into two blocks | BLK-sram (PD_CORE) and BLK-ret-sram (PD_RET) |
| Doorbell Path row for Retention | `power-intent.md` 0.2 Path table |
| `top.upf` and `pilot.upf` regenerated | `upf_draft.py` and `upf_draft.py --pilot`, 0 errors, 0 warnings |
| `allocation.md` and RDL regenerated | `npu-trace allocation --write`; `regmap.py` |

### Harness defects found in round 2

- **R2-1. The template's vector test rejects its own `reduction` key.** `skills/python-golden-model/templates/model/tests/test_vectors.py` (WriteTest) checks the manifest keys without `reduction`, which template v4 writes for convolution cases. Fixed in this project's copy of the test.
- **R2-2. Mode engines cannot have zero area.** Engine v3 refuses `area_per_mac_um2 = 0`, so engines that are another mode of the same array or unit (attn16, gemv, conv, nonlinear) carry a nominal 0.0001 µm² per lane (`perf/arch.toml`).
- **R2-3. Engine selectors cannot select by phase.** `runs` matches `WL-NN:operator`, an operator or `WL-NN`, but not a phase, so the WL-01 prompt (prefill) is forced onto the gemv engine with its decode. Its first token is not a KPI, so no verdict depends on it.
- **R2-4. `npu-source add` names the stored file after the URL's extension.** The pinned Vela source is stored as `vela-ethos-u85.gz` but holds the extracted `.cpp` text.
- **R2-5. Caches in the plugin tree.** Git-ignored `__pycache__/` folders sit in `skills/python-golden-model/templates/model/` (review defect 8, still present) and under ten `skills/*/scripts/` folders, written by whoever runs the scripts. Only the template ones reach a project, because `/npu:init` and the golden skill copy the template under `model/**`, which G3 freezes. This project's `model/` has none.
- **R2-6. Evidence lint scope.** `npu-trace evidence --strict` with no path covers frozen S0–S3 documents but not `docs/decisions/`, so a project fails strict mode on lines it may not edit without an ECO, and ADRs are never checked.
- **R2-7. The Sign-off scopes have no `architecture` value.** G3-H13 asks for an accountable sign-off on the architecture, but the Sign-off table allows only `micro-architecture`, `ports` and `registers`.
- **R2-8. Retired IDs warn as dangling.** A KPI retired in prose (KPI-02), as the ID rules require, is reported as a dangling reference by `npu-trace validate`.
