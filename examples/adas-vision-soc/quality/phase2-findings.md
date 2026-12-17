# Phase 2 harness findings: adas-vision-soc through S4 and S5

Run on 2026-12-16 by one agent session that played every S4 and S5 role in turn (no subagents), following `skills/arch/SKILL.md` and `skills/uarch/SKILL.md`. Plugin files were not edited; every defect below is reported, not fixed, except where a project file had to change (noted).

## Outcome

- S4 (`/npu:arch`): `npu-state begin S4` and `npu-state end` ran; `npu-gate check G3` **17/17**. S5 documents written without `begin S5` (G3 not recorded); `npu-gate check G4` **14/14**. `npu-gate ci` clean; `evals/score_phase2.py` 100/100.
- Survey: 11 references (4 dataflows), 15 techniques; 11 repository files pinned with `npu-source fetch`; papers and vendor pages read by URL because the session proxy refused non-repository hosts (RISK-020).
- Selection: CAND-02 (weight-stationary 64 x 40 systolic array plus vector DSP, in lockstep) at DP-03, 7.75 against 7.00 (CAND-01, NVDLA-derived, fallback), 6.40 and 5.20 (ADR-0006).
- Runs: workload RUN-182a0807b9, sweep RUN-9e0ecdda0d, KPI RUN-6632c68df2, golden RUN-2908d1ec79 (74 tests), sensitivity RUN-7175b0eb79, RUN-a60d8dc259, RUN-e96a50725b, RUN-2de62b09d9, RUN-cadb3c7be6, RUN-02f6d303da.
- Not exercised: `npu-state begin S5` refusing before G3 (the session's auto-mode classifier blocked the command), `npu-gate record` and `approve-docs` (out of scope), the perfmodel MCP server, `npu-perf import` (no external simulator installed).

## Defects and friction

Severity: **High** breaks a real user's run or hides evidence; **Medium** forces a workaround or a misleading result; **Low** friction.

| # | Severity | Where | Finding | Suggested fix |
| --- | --- | --- | --- | --- |
| 1 | High | `skills/harness-setup/templates/gitignore:11` | The unanchored `runs/` pattern also ignores `perf/runs/RUN-*.json` (confirmed with `git check-ignore`). Run records are G3 evidence: after a commit and a fresh clone every cited `RUN-` is missing and `perf_runs_intact` fails. The project's `.gitignore` was changed to `/runs/`. | Anchor it as `/runs/`; add a `plugin_health.py` test that `perf/runs/x.json` is not ignored; migrate existing projects (see 14). |
| 2 | High | `lib/npu_harness/perfmodel.py:734-736` (`_num`, used for `margin_pct` in `render_kpis` from line 816) against `lib/npu_harness/validators.py:628-634` | `npu-perf kpi` prints margins to four significant digits (`16970`), but the KPI table check recomputes the margin within 0.5 percentage points (16966.67), so pasting the run's own output fails `kpis_met`, contradicting the "paste, never retype" rule. KPI-03 had to be retyped. | Render `Margin (%)` with two decimals, or make the margin tolerance relative for large margins. |
| 3 | High | `lib/npu_harness/checks.py:1101-1110` (`kpis_met`) | Every `Must` `REQ-PERF-` needs a KPI row, even requirements the analytical model cannot evaluate: REQ-PERF-007 (image-pipeline pixel rate) and REQ-PERF-010 (two Cortex-A55 cores, verified by Inspection). The workaround cites them in the latency KPI's Req cell, which overstates what KPI-05 measures (explained in performance-model.md section 3). | Require KPI rows only for `Must` `REQ-PERF-` rows verified by Test, Simulation or Analysis that name a modelled `WL-`; accept a Block-table allocation plus a `## Not modelled` reason for the rest. |
| 4 | High | `lib/npu_harness/checks.py:734-736`, `1498-1502` (`block_budget_valid`), `1610-1630` (`_area_fit`) | With a shuttle pilot every `BLK-` must have an `Area (pilot)` row, so 16 production-only blocks needed zero-area pilot rows; and the PD fit checks only the pilot tree, so the production die's fit (20.06 mm² against 21.25 mm²) is never checked at G4. | Require area rows only in the tree(s) where the block has sub-blocks or pilot ports; check every area tree whose root has a PD `Die area` row (pilot and production). |
| 5 | Medium | `docs/dev/phase2-contract.md:201`, `skills/low-power-upf/scripts/upf_draft.py` | One `constraints/upf/top.upf` per project, although a shuttle-pilot project has two dies; the pilot's PD_PILOT is rendered into the production UPF (explained in power-intent.md section 3). | Add a die column (or a `PD_PILOT`-style tag) and write `constraints/upf/pilot.upf` separately. |
| 6 | Medium | `docs/dev/phase2-contract.md:201`, `lib/npu_harness/checks.py:1463-1466`, `upf_draft.py:428-432` | A switchable domain must have a `set_retention` command even when its Retention is `none`; the generator then emits `set_retention … -elements {}`, which UPF tools may reject. | When Retention starts with `none`, require the comment line only and emit no `set_retention`. |
| 7 | Medium | `skills/arch/SKILL.md:79`, `skills/uarch/SKILL.md:75`, `skills/design-space-exploration/SKILL.md:72`; `lib/npu_harness/cli_trace.py:349` | The prescribed quality check `npu-trace evidence <directory>` fails with `[unreadable] cannot read the file`. | Expand directory arguments to their Markdown files, or change the skills to call `npu-trace evidence` without arguments. |
| 8 | Medium | `lib/npu_harness/perfinputs.py:651-659` (`[tech]` fields), `perfmodel.py:189-202` | Utilisation, area per MAC and energy per operation are single values per `perf/arch.toml`, and an `ops` workload's MB does not depend on `sram_kb`. Candidates with different dataflows or memory sizes differ in the model only through MACs, clock and the SRAM's area; the dataflow differences had to be scored qualitatively. | Optional per-point overrides (`utilization`, `area_per_mac_um2`, `energy_per_op_pj`) and an optional SRAM-dependent spill term for `ops` workloads. |
| 9 | Medium | `lib/npu_harness/perfmodel.py:327-337` | `power_w` is the average while the phase runs, so the same frame energy reads as more power on a faster point: at utilisation 0.54 every point became infeasible on power (RUN-e96a50725b) although the frame-average power falls. The frame-average figure (1.86 W) lives in prose. | Add a rate-aware metric, for example `power_at_rate_w` = energy x a workload `rate` + static power. |
| 10 | Medium | `docs/dev/phase2-contract.md` §5.2; `perfinputs.py` `ops` fields | No fixed-latency term for stages outside the engine (image-pipeline tail, CPU post-processing), and no concurrency model; "concurrently with WL-01" needed a composite workload (WL-03 = all networks per frame) and the end-to-end latency an arithmetic note. | Optional `fixed_ms` per `ops` workload; document the composite-workload pattern in the transformer-workload-analysis "Other SoCs" line. |
| 11 | Medium | `docs/dev/phase2-contract.md:152`; `lib/npu_harness/validators.py:1018-1027` | The Numerics format list has no INT24, which the frozen SRS (REQ-NUM-005) and ADR-0003 need for the pilot accumulators, and the validator does not enforce the list at all (`INT24` passed). | Allow `INT<n>` and `UINT<n>` and enforce the format column. |
| 12 | Medium | `skills/python-golden-model/SKILL.md:36,50`, `templates/golden-model.md:5` | The skill names the document `{{DOC_PREFIX}}-AP-GOLDEN`, the contract's rule gives `-AP-GOLDEN-MODEL`; `docs_versioned` does not check document IDs, so both pass. This project uses `ADASVISIONSOC-AP-GOLDEN-MODEL`. | Align the skill and template with the `<PREFIX>-AP-<FILE>` rule and have `docs_versioned` verify the ID. |
| 13 | Medium | `skills/arch/SKILL.md:6` (`allowed-tools`) | The command allows `npu-source check` only, while step 3.1 requires pinned sources; in a session or a tool without subagents the main agent cannot `fetch`, `add`, `find` or `text` without prompts. | Add `Bash(npu-source fetch *)`, `add`, `find` and `text` (and the sources MCP tools). |
| 14 | Medium | `examples/adas-vision-soc/CLAUDE.md:31,39,109`, `.gitignore` | Phase 1 projects are not migrated: CLAUDE.md still says S4 is "not built yet" and lists no `AP` area (the current `skills/harness-setup/templates/CLAUDE.md:134` has it), and `.gitignore` lacked the source-pack and cache lines (added here). | A migration step (`/npu:doctor --migrate` or an init refresh) that updates CLAUDE.md, AGENTS.md and `.gitignore` when the plugin version changes. |
| 15 | Medium | `npu-source fetch` (`--date` is the retrieval date) | Only a retrieval date is recorded (today, after `as_of`), and branch URLs (`…/master/…`) are accepted, so as-of compliance of repository files cannot be shown (RISK-020). | A `--published` field and a warning for non-commit GitHub URLs in as-of mode. |
| 16 | Medium | `evals/score_phase2.py` (name matching near line 261 and the capacity sum above it) | The survey cross-check maps REF-nvdla-full (nv_full, 512 KB) to the `nvdla-small` ground truth and reports "off"; it also sums every capacity in the cell (the 64 B bank width). It did catch a real omission in REF-vta (micro-op buffer), fixed in sota-survey.md 0.2. | Match on the configuration name; parse only the first size or a dedicated KB column. |
| 17 | Low | evidence lint (`npu-trace evidence`) | Register access names and "write 1 to clear" count as untagged numbers (register-map.md needed a tag on its conventions line). | Ignore numbers inside backticks and inside identifiers such as `RW1C`. |
| 18 | Low | `skills/design-space-exploration/SKILL.md` step 2 | Constraints take raw requirement values; to make "feasible" mean "passes the G3 margin" they had to be scaled by `kpi_margin_pct` by hand (22.5 mm², 2.25 W, 4.4 TOPS). | An optional `margin = "gate"` on `[[objective.constraint]]`. |
| 19 | Low | `skills/design-space-exploration/SKILL.md` step 5 | Nothing warns that a KPI on `utilization` (REQ-PERF-008) is circular: on a compute-bound phase the model returns its own input. | Say so in the skill and point to the cycle-level import instead. |
| 20 | Low | `skills/python-golden-model/SKILL.md` step 6 | Running pytest from the project root, as prescribed, leaves `.hypothesis/` in the project root (removed after this run). | Set `database=None` in the template's Hypothesis settings, or pass `-p no:hypothesispytest` alongside `-p no:cacheprovider`. |
| 21 | Low | `skills/uarch/SKILL.md` step 3, `skills/physical-design-plan/SKILL.md` | No guidance for a project whose pilot is a slice of the production blocks: which tree the PD plan sizes, and how pilot sub-blocks share `BLK-` IDs. This project marks pilot sub-blocks in the microarch spec and gives them clk_pilot and PD_PILOT. | A short "shuttle pilot plus production" paragraph in the uarch command and the block-budget skill. |

## What worked well

- `npu-perf` makes every number traceable: run IDs derived from the inputs, staleness detection, and paste-ready Markdown tables. Sensitivity cases in separate `perf/sensitivity/*.toml` files stay fresh and citable.
- The G3 and G4 checks give precise, actionable messages (the margin mismatch named the exact expected value; `allocation_complete` named every unallocated requirement), and `npu-trace allocation` drove the verification plan to zero gaps.
- The block budget exposed a real architecture gap: the S3 leaf "IO, clocking and test" had no block, so `BLK-io-ring` was added before G3. The DFT sizing against the pilot headroom showed full scan does not fit and partial scan does.
- `selection_matrix.py`, `regmap.py`, `upf_draft.py` and `budget_rollup.py` each check and generate in one step with clear output.
- The golden-model template (Fraction rounding, seeded per-function vectors, hashed manifest, unittest classes) adapted cleanly to vision operators (convolution, pilot layer, SiLU, sigmoid, ReLU, max pool, SECDED) test first; `npu-perf golden` runs without writing caches into `model/`.
- The workload analysis forced a real finding: the lane network's head holds 33.35 M weights (RUN-182a0807b9), three times the S3 sizing, now RISK-019 and a re-split DRAM tree.
- `evals/score_phase2.py` is a useful independent health check; its survey cross-check caught an error.

## Round 2 rework (plugin 0.6.0)

Run on 2026-12-17 by one agent session against the independent review `evals/reports/phase2/architecture-review/adas-vision-soc.md` (rubric 21/40) and the 0.6.0 migration. No gate was recorded, no ECO opened, no frozen file edited. Result: `npu-gate check G3` 19/19, `npu-gate check G4` 14/14 (G3 not yet recorded), `npu-gate ci` clean, `npu-perf check` 13 cited runs fresh, `npu-trace validate` 0 errors, golden tests 115 passed from a clean temporary copy.

### Review findings

| Finding | Status | What changed (file, version) or why open |
| --- | --- | --- |
| G3-H1 State of the art | Addressed in part | `sota-survey.md` 0.4: REF-renesas-v3u-cnn from the 2021-02-17 disclosure (wrong "not disclosed" reason removed), REF-ceva-neupro-m (licensable ASIL B NPU IP), 13 REFs. Cadence, VeriSilicon and Arm automotive NPU IP are still not surveyed. |
| G3-H2 Sources pinned and dated | Addressed in part | Pinned with published dates: YOLOX 0.3.0 network files and torchvision v0.16.0 quantised ResNet (`docs/research/sources/sources.toml`); TDA4VM rated Medium; NPX6FS re-read. Open: 9 REF rows rest on unpinned URLs (the proxy refuses arxiv.org, nvdla.org, renesas.com and mips.com; the TI, MIT, NVIDIA Research and Hot Chips PDFs need the user's go-ahead to download); the NVDLA, Gemmini and VTA files pinned in round 1 came from branch URLs after the as-of date. |
| G3-H6 Dataflow and sizing | Addressed | `perf/mapping/ws_mapping.py` (RUN-376a8c24c0) derives 64 x 64 from the networks' channel counts; 128 KiB accumulator buffer and `DMA.STREAM` through two 256 KiB halves instead of prefetch (ADR-0007 0.1, `architecture-spec.md` 0.3, `isa.md` 0.2, `roofline.md` 0.2, `design-space.md` 0.2, ADR-0006 0.2: DP-06). |
| G3-H9 KPI margins credible | Addressed in part | Cell area and die area separated (former die-area KPI retired; die estimate 23.4 mm² in `pd-plan.md` 0.2, RISK-021); worst-case-corner energy 0.4675 pJ; per-shape utilisation from the mapping x a 0.45 derate calibrated on TDA4VM and NVDLA; KPI-07 costed per operator, 9.628 ms, 12.48% (RUN-374668d5ca); KPI-05 cites REQ-PERF-004 only. Open: KPI-07 fails at the TDA4VM derate (11.8 ms, RUN-b1b02b2c36; RISK-018, VP-045); DRAM energy per byte is still an assumption. |
| G3-H10 Numerics accuracy | Addressed in part | `numerics.md` 0.2: rows with bounds for average pool, residual add, concatenation, arg-max and nearest upsample; published INT8 results for ResNet-18 and ResNet-50 (torchvision v0.16.0). Open: no INT8 accuracy figure exists for YOLOX-S, the lane network or the sign CNN (RISK-022, VP-005). |
| G3-H11 Golden-model coverage | Addressed | Template v4, 14 functions incl. padded and average pooling, add, concat, arg-max, upsample, `folded_dot_i8`; vectors at production sizes (conv 4608, GEMM 2048); RUN-097d778c28, 115 tests (`golden-model.md` 0.2). |
| G3-H12 ISA against compiler needs | Addressed | `isa.md` 0.2: descriptor format 2 (POOL padding and mode, CONV pad value and activation, Focus as one 6 x 6 / 2 CONV, strided DMA, `DMA.STREAM`), Numerics column, dated compiler-engineer review. |
| G3-H13 Accountable sign-off | Addressed in part | Dated chief-architect review in `architecture-spec.md` 0.3; ADR-0006 to ADR-0008 stay `Proposed` until the user accepts them at G3 and G4. |
| G3-H18 Safety mechanisms | Addressed | `architecture-spec.md` 0.3 section 4: mechanism and DC target for every ASIL B block; REQ-SAF-001 to -003 allocated; ADR-0008 0.1; VP-046 to VP-050 and VP-053. DC targets wait for the S11 FMEDA. |
| G4-H1 Features final | Addressed | `microarch-spec.md` 0.2: accumulator buffer, write-back activation, vector-DSP instruction memory with DMA load and CRC-gated release; INT16 activations (REQ-NUM-006, Could) not provided by decision (ADR-0007, RISK-022). |
| G4-H2 Ports frozen | Addressed | `microarch-spec.md` 0.2: 149 ports with Peer, 83 connections; 12 interrupt lines concatenated into `BLK-cpu.irq_in`, 21 error lines into `BLK-safety-island.err_in`; OSPI `axi_s` fed by `BLK-noc.axi_m_ospi`; the safe state split into `engine_stop`, `err_pin_req` and `irq_cpu` with receivers; one SRAM port per engine stream; dated rtl-designer and chief-architect sign-off. |
| G4-H3 Registers for firmware | Addressed in part | `register-map.md` 0.2: 90 registers on 13 blocks, vector-DSP program-load, CRC and run registers, an enable register for every cause register, dated compiler-engineer sign-off; `rtl/regs/*.rdl` regenerated, `regmap.py --check` no drift. Open: PeakRDL is not installed, so the RDL is not compiled. |
| G4-H4 Clock, reset and CDC | Addressed | `clock-reset.md` 0.2: 56 crossings incl. APB into clk_cnn, clk_ref and every other target clock, every interrupt into clk_cpu, the island's error lines, the always-on bus; D-Standby clocks defined (clk_safe and clk_per on the 25 MHz reference). |
| G4-H5 Power intent vs states | Addressed | `power-intent.md` 0.2: BLK-aon-bus and the island's 96 KiB TCM in PD_AON; Path table of seven always-on paths (no warning); PD_PILOT moved to the Pilot power-domain table; `top.upf` and `pilot.upf` regenerated, both `--check` 0 errors, 0 warnings. |
| G4-H6 Block budgets (note) | Addressed | `block-budget.md` 0.3: production area leaves sum to DP-06's 20.056 mm² (vector DSP 0.5 mm² with its memories), power tree equals KPI-10's 1986 mW with the busy 2.583 W and 2.959 W stated, DRAM tree from RUN-91badfb362. |
| G4-H7 Verification covers the design | Addressed | `verification-plan.md` 0.4: VP-045 (S7 cycle-level simulation) and VP-052 (S13 FPGA cycle counts) for REQ-PERF-001 to -004, VP-051 (S9 gate-level power) for REQ-PWR-001; VP-004 lists only kernels with golden vectors; 55 rows. |
| G4-H12 Risks updated | Addressed | `risk-register.md` 0.7: RISK-021 (die margin), RISK-023 (1 GHz timing), RISK-024 (56 crossings and isolation), RISK-025 (third-party IP). |
| G4-H13 Safety in the micro-architecture | Addressed | Safety sub-blocks `csi_monitor`, `isp_safety`, `noc_safety`, cache ECC in `a55_cluster`, `aon_safety`, `ecc_collect`, `selftest_seq`, `err_aggregator`, with VP rows VP-046 to VP-050 and VP-053. |
| Rubric 4: pre-G4 cycle-level simulation | Open | Not run: no cycle-level simulator is installed; VP-045 plans it for S7 with `npu-perf import`. |
| SOTA verdict: weight compression | Open | TECH-07 is still not adopted; the lane head is streamed at DRAM speed and KPI-07 passes at the 0.45 derate only. |

### Migration items (0.6.0)

| Item | Status | What changed |
| --- | --- | --- |
| Golden model template v4, `dims`, `reduction`, production-size vectors, golden run | Done | `model/npu_golden` 1.1.0, `perf/model.toml` dims conv 4608 and GEMM 2048, RUN-097d778c28 |
| KPI `plane` with explicit `regulator_efficiency` | Done | `perf/kpis.toml` KPI-10 plane `supply`; `perf/arch.toml` `regulator_efficiency = 1.0` [A13] |
| All `npu-perf` runs at engine version 3 | Done | RUN-91badfb362, RUN-41d1f7d2ba, RUN-374668d5ca and four sensitivity pairs; engine-version-1 IDs removed from revision histories |
| ISA `Numerics` | Done | `isa.md` 0.2 |
| Partition `States` | Done | `architecture-spec.md` 0.3 |
| Port `Peer` | Done | `microarch-spec.md` 0.2 |
| Sign-off tables | Done | `microarch-spec.md` 0.2 (rtl-designer, chief-architect), `register-map.md` 0.2 (compiler-engineer) |
| CDC rows for connected ports | Done | `clock-reset.md` 0.2 |
| Analysis VP rows for Must Analysis requirements | Done | VP-054 (REQ-PERF-005), VP-055 (REQ-AREA-001) in `verification-plan.md` 0.4 |
| PD plan production rows | Done | `pd-plan.md` 0.2: Die area (production) 23.4 mm², Utilisation (production) 86% |
| Die-area KPI as `mm2 die` or dropped | Done | Dropped from `perf/kpis.toml`; die area closed in the PD plan (RISK-021) |
| Pilot power-domain table and Path table | Done | `power-intent.md` 0.2 |
| `top.upf`, `pilot.upf`, `allocation.md`, `rtl/regs/*.rdl` regenerated | Done | `upf_draft.py`, `upf_draft.py --pilot`, `npu-trace allocation --write`, `regmap.py` |

### Plugin observations from this round

| # | Severity | Where | Finding |
| --- | --- | --- | --- |
| R2-1 | Medium | `checks.py` `perf_runs_intact` | A run ID in a revision-history row counts as a citation, so recording which superseded run a version used fails G3; history rows had to be rewritten without their IDs. |
| R2-2 | Low | `npu-trace validate` dangling-reference rule | A retired ID mentioned in prose ("KPI-09 retired") is a dangling-reference warning, although CLAUDE.md says to retire IDs in prose. |
| R2-3 | Low | contract §4.1 Dataflow values | No value for an array that supports two dataflows (Gemmini: weight- and output-stationary); `other` was used. |
| R2-4 | Low | `npu-trace evidence --strict` | Eight lines in frozen S1 to S3 documents are flagged ("3D", "year 3", a sign-off date); they cannot be changed without an ECO. |
| R2-5 | Low | `checks.py` `_pd_values` | The PD items are matched by substring and the first row wins, so an item such as "Production die area" without the `(production)` suffix would silently be read as the pilot die if it came first. |
