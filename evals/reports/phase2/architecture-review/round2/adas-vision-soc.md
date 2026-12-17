# Architecture review, round 2: adas-vision-soc

- Date: 2026-12-17
- Reviewer: independent senior chip-architecture reviewer, fresh context, read-only (acting as `npu:gate-reviewer`); no gate recorded, nothing approved, no project or plugin file changed.
- Project: `examples/adas-vision-soc` (AVS-1, automotive front-camera vision SoC; pilot TTGF27a on GF180MCU, production 16 nm; automotive on; as-of 2026-12-14), plugin `npu` 0.6.0.
- Paths below are relative to `examples/adas-vision-soc/` unless they start with the plugin root (`lib/`, `config/`, `skills/`, `docs/dev/`).

## Method

- Standard: `agents/gate-reviewer.md`, `skills/gate-review/SKILL.md`, the G3 and G4 tables of `skills/gate-review/references/checklists.md`, and `docs/dev/phase2-contract.md` §4–§6. Evidence only; the authors' reasoning was not taken on trust.
- Automated checks run by me from the plugin root with `--project-dir examples/adas-vision-soc` (table below), the two skill scripts with `--check` from the project folder, and the golden-model tests from a temporary directory with `PYTHONDONTWRITEBYTECODE=1` and a temporary Hypothesis store.
- Spot checks (a) to (f) of the brief, each with `file:line`. KPI and sweep runs re-run with `--no-record`. Independent re-computations (per-layer roofline, inline-ECC bandwidth, golden vectors) were done with scripts in temporary folders on copies of the project's files.
- Order: the scores and verdicts below were written before I read the project's `quality/` files and the round-1 review; the section "Since round 1" was added afterwards.
- Incidents, for transparency: (1) one of my scripts imported `perf/mapping/ws_mapping.py` in place with `python3 -I`, which ignores `PYTHONDONTWRITEBYTECODE`, and wrote `perf/mapping/__pycache__/ws_mapping.cpython-313.pyc`; I deleted that file and the empty folder immediately (no other file touched; `integrity` skips `__pycache__` anyway). (2) Another session edited the plugin during this review (`lib/npu_harness/perfmodel.py`, `perfinputs.py`, `goldencov.py`, `sources.py`, `lint.py`, `skills/low-power-upf/scripts/upf_draft.py`, `docs/dev/phase2-contract.md` and others); I re-ran the gate, perf, source, lint, UPF and CI checks at 10:08 UTC against the edited plugin and every result was unchanged (engine version 3, golden template 4). No project file changed during the review.

## Summary

| Gate | Verdict | Automated | Blocking items |
| --- | --- | --- | --- |
| G3 Architecture review | **fail** | 19/19 pass | B1 KPI-07 margin not credible (G3-H9); B2 per-channel requantisation and activation-table programming missing from the descriptor set (G3-H12); B3 no INT8 accuracy evidence for the detection, lane and sign networks (G3-H10); B5 (small) vendor marketing figures at `Medium` and undated moving-branch sources (G3-H2) |
| G4 Micro-architecture review (pre-review; G3 not recorded) | **fail** | 14/14 pass (warning: cannot be recorded before G3) | B2 again (no register or memory location for per-channel parameters; G4-H3); B4 incomplete external pin bundles, LPDDR4X control pins first (G4-H2) |

The automated gates are green. The failures are judgement items: the tightest KPI's margin disappears once two assumptions are corrected, and the programming model cannot express a format the requirements and the numerics document promise.

**Rubric total: 26 / 40**

## Automated results

| Check | Command | Result |
| --- | --- | --- |
| G3 gate | `scripts/cli/npu-gate check G3` | 19/19 pass. `sota_survey_valid` warning: 9 REF rows rest only on unpinned URLs (REF-tpu-v1, -eyeriss, -simba, -tesla-fsd-npu, -ti-tda4vm, -arc-npx6fs, -renesas-v3u-cnn, -ceva-neupro-m, -sparse-sta-abft) |
| G4 gate | `scripts/cli/npu-gate check G4` | 14/14 pass; warning "G4 cannot be recorded as passed or waived until G3 is passed" |
| CI | `scripts/cli/npu-gate ci` | passed; validate 35 files, 0 errors, 1 warning (`SPEC-517` dangling in `docs/product-research/requirements/target-spec-sheet.md:24`, a G2-frozen file) |
| Runs | `scripts/cli/npu-perf check` | 13 cited runs ok and fresh |
| Sources | `scripts/cli/npu-source check` | 16 present and unchanged; 15 notes: accessed 2026-12-16/17, after as_of 2026-12-14, no publication date recorded (only `torchvision-quantization-resnet-0-16-0` has `published 2023-10`) |
| Allocation | `scripts/cli/npu-trace allocation` | 82 REQs; no unallocated Must hardware requirement, no dangling reference, no testable Must without a VP row, no Analysis Must without an analysis row, every block has a VP row |
| Validate | `scripts/cli/npu-trace validate` | 35 files, 0 errors, 1 warning (as CI) |
| Evidence | `scripts/cli/npu-trace evidence docs/architecture-and-plan` | 19 files, 151 numeric prose lines, 0 without a tag or trace ID |
| Lint, perf | `scripts/cli/npu-lint` on `perf/arch.toml`, `kpis.toml`, `model.toml` and the four `perf/sensitivity/*.toml` | 0 problems each |
| Lint, UPF | `npu-lint constraints/upf/top.upf`, `pilot.upf` | 0 problems each |
| Lint, RDL | `npu-lint rtl/regs/*.rdl` (13 files) | 0 problems each; `systemrdl` is not installed, so nothing was compiled |
| Register map | `python3 ../../skills/register-map/scripts/regmap.py --check` | 90 registers, 0 errors, 0 warnings; 13 RDL files compared, no drift |
| UPF | `upf_draft.py --check`; `--pilot --check` | 3 domains, 0 errors; 1 domain, 0 errors; no Path-table warning |
| Golden model | pytest from a temp dir, `PYTHONPATH=model` | 115 passed in 8.3 s; no cache written under `model/` |
| KPI re-run | `npu-perf kpi --no-record` | reproduces RUN-374668d5ca row for row; with `perf/sensitivity/arch-u029.toml` reproduces RUN-b1b02b2c36 (KPI-07 11.8 ms, Fail) |
| Sweep re-run | `npu-perf sweep --no-record --format json` | reproduces RUN-41d1f7d2ba; DP-06 the only feasible point, 20.056 mm², 2.959 W |

## Spot checks

### (a) REF rows against their sources

| Row | Source checked | Result |
| --- | --- | --- |
| REF-nvdla-full (`docs/architecture-and-plan/architecture/sota-survey.md:22`) | pinned `nvdla-nv-full-spec` (`MAC_ATOMIC_C_SIZE_64`, `MAC_ATOMIC_K_SIZE_32`, `CBUF_BANK_NUMBER_16`, `_WIDTH_64`, `_DEPTH_512`, Winograd, weight compression, SDP LUT enabled) | match (2048 MACs, 512 KB) |
| REF-nvdla-small (`sota-survey.md:23`) | pinned `nvdla-nv-small-spec` (8 x 8 atomics, 32 x 8 B x 512, INT8, SDP LUT, Winograd, compression disabled) | match |
| REF-gemmini (`sota-survey.md:24`) | pinned `gemmini-configs` lines 24–50 (16 x 16 mesh, `Dataflow.BOTH`, SInt 8/32/20, 256 KiB in 4 banks, 64 KiB in 2) | match |
| REF-vta (`sota-survey.md:25`) | pinned `vta-config` (LOG_BLOCK 4, buffers 2^15, 2^15, 2^18, 2^17 bytes) | match |
| REF-tpu-v1 (`sota-survey.md:20`) and the area basis (`design-space.md:98`) | arXiv 1704.04760 PDF (web) | match: 65,536 MACs, 92 TOPS, 700 MHz, 28 nm, 24 MiB buffer, 4 MiB accumulators; "the Matrix Multiply Unit is a quarter" of the die; Table 2 footnote "TPU die is ≤ half the Haswell die size", Haswell 662 mm² |
| NVDLA primer sizing (`design-space.md:86`) | nvdla.org/primer.html (web) | match: 2048 MACs/512 KB, 3.3 mm² at 16 nm, 5.5 mm² at 28 nm, 269 frames/s, 766/291 mW, "estimated synthesis area". Not stated in the project: the table assumes 20 GB/s of SDRAM bandwidth for that row |
| REF-renesas-v3u-cnn (`sota-survey.md:30`) | Renesas press release 2021-02-17 (web) | match: 3 cores, 2 MB each, 60.4 TOPS, 13.8 TOPS/W on an "optimized network", ASIL D, SPFM ≥ 99%, LFM ≥ 90% |
| REF-ceva-neupro-m (`sota-survey.md:31`) | EE Journal reprint, 2022-01-06 (web) | match: 4K MACs, NPM11 20 TOPS at 1.25 GHz, up to 24 TOPS/W on ResNet50, ASIL B. Confidence `Medium` for an "up to" vendor claim; the checklist asks `Low` for marketing claims |
| REF-ti-tda4vm (`sota-survey.md:28`) | ti.com TDA4VM-Q1 page (web) | match: 8 TOPS at 1.0 GHz, C7x 256 GOPS, 8 MB L3 with ECC, 16 nm, LPDDR4 32-bit at 4266 MT/s with inline ECC |

WebFetch was not blocked. Every checked number matches its source.

### (b) KPIs re-derived by hand (contract §5.3: per-operator time `max(GOP / (peak x u), MB / (1000 x BW))`, operators summed; average power `(dynamic energy x rate + static) / η`)

| KPI | Hand calculation | Result |
| --- | --- | --- |
| KPI-07, the tightest (`docs/architecture-and-plan/architecture/performance-model.md:25`) | peak x u = 8192 x 0.40 = 3276.8 GOPS; backbone max(16.6 / 3276.8 = 5.066 ms, 28.457 MB / 7.31 = 3.893 ms) = 5.066 ms; head max(0.021 ms, 33.346 / 7.31 = 4.562 ms) = 4.562 ms; total 9.628 ms; margin 1 − 9.628 / 11 = 12.47% | matches |
| KPI-04, KPI-05 (`performance-model.md:22-23`) | WL-03 = 8.179 + 5.066 + 4.562 + 0.122 = 17.93 ms → 55.78 frames/s | matches |
| KPI-10 (`performance-model.md:27`) | 43.868 GOP x 0.4675 pJ = 20.51 mJ, 106.47 MB x 25 pJ = 2.66 mJ; 23.17 mJ x 30 = 0.695 W + 1.291 W static = 1.986 W; busy 23.17 mJ / 17.93 ms + 1.291 = 2.583 W; WL-01 busy 2.959 W | matches |
| KPI-11 | WL-10 max(2.496 ms, 33.738 / 7.31 = 4.615 ms) → 216.7 frames/s (memory-bound) | matches |
| DP-06 area (`design-space.md:68`) | 8192 x 568 µm² + 1952 x 1851 µm² + 10.5 + 1.29 = 20.056 mm² | matches |

The arithmetic is right. The inputs are where the tightest KPI is weak. I rebuilt the lane network layer by layer from the project's own layer tables (`perf/mapping/ws_mapping.py`) and spill rule (`docs/architecture-and-plan/architecture/workload-analysis.md:91`), and recomputed WL-04 with each layer at its own roof and with the inline-ECC tax that `docs/product-research/requirements/interfaces.md:52` names ("inline ECC takes part of the 12.8 GB/s peak") but `design-space.md:104` leaves out (12.8 x 0.70 = 8.96 GB/s "after refresh, bank conflicts and read-write turnaround" only). Inline ECC at 1/9 of each transfer leaves the engine 6.31 GB/s instead of 7.31.

| Case (u = 0.40) | Backbone (ms) | Head (ms) | WL-04 (ms) | Margin vs 11 ms |
| --- | --- | --- | --- | --- |
| Project model: each network one operator, 7.31 GB/s | 5.08 | 4.56 | 9.64 | 12.3% (run: 12.48%) |
| Per-layer roofs, 7.31 GB/s | 5.76 | 4.56 | 10.32 | 6.2% |
| One operator, inline ECC (6.31 GB/s) | 5.08 | 5.28 | 10.36 | 5.8% |
| Per-layer roofs and inline ECC | 6.10 | 5.28 | 11.38 | −3.4% (fails the leaf) |

Either correction alone takes KPI-07 below the 10% G3 margin, both together past the leaf, before the utilisation derate (RISK-018, already a fail at 11.8 ms). The same per-layer accounting puts YOLOX-S at 10.0–10.6 ms (KPI-06 still passes its 17 ms leaf) and WL-03 at about 20 ms (KPI-04 still about 50 frames/s). The SRS-level targets keep wide margins; the S3 lane leaf and the claimed 12.48% do not.

### (c) Selection matrix recomputed

`docs/architecture-and-plan/architecture/architecture-selection.md:26-34`: CAND-01 = 1.6 + 0.9 + 0.3 + 0.75 + 0.6 + 0.9 + 0.9 = 5.95; CAND-02 = 1.6 + 0.9 + 0.9 + 0.9 + 0.9 + 0.6 + 1.35 = 7.15; CAND-03 = 4.05; CAND-04 = 4.85; weights sum to 1.00. All equal the Candidate table (`:19-22`) and `## Weighted totals` (`:40-45`); the equal-weight sensitivity (`:75`) gives 50/7 = 7.14 and 42/7 = 6.00 as stated. Robustness: with CAND-02's area score dropped to CAND-01's 2 (the NVDLA per-MAC area case, RUN-fc641868d7, 23.84 mm²), CAND-02 still totals 6.55 against 5.95, so the choice does not hinge on the TPU-derived area.

### (d) Golden functions against independent references at production sizes

| Function | Independent reference | Result |
| --- | --- | --- |
| `npu_golden.conv.conv2d_i8` | numpy int64 NHWC correlation with padding, stride and pad value | 64/64 vectors equal, including 3 x 3 x 512 = 4,608 terms (outputs 74,597,686 and 75,615,613, inside INT32) |
| `npu_golden.gemm.gemm_i8` | numpy `a @ b` in int64 | 64/64 equal, K up to 2,048 |
| `npu_golden.quant.requantize` | exact rational `acc x m / 2^s`, round half away from zero, saturate | 64/64 equal |
| `npu_golden.activation.sigmoid_u8`, `silu_i8` | float sigmoid and SiLU over all 256 inputs | within 0.497 and 0.499 LSB |

Gaps found: the largest convolution vector has 4 output channels and 30 output positions, and the largest GEMM N is 4, so no vector exercises a second 64-column fold or the 256-position accumulator chunk that VP-001 says it verifies (`docs/architecture-and-plan/micro-architecture/verification-plan.md:20`). The SiLU and sigmoid functions accept only power-of-two scales (`model/npu_golden/activation.py:52-91`, `in_frac_bits` 0 to 7), and `docs/architecture-and-plan/architecture/numerics.md:29` fixes SiLU at 5 fractional bits in and out, a range of ±4.

### (e) Ports, registers, clocks, power domains, UPF and power states

Consistent:
- Domains against states: PD_AON on in D-Active, D-Idle, D-Standby, D-Safe; PD_MAIN off only in D-Standby; PD_CNN on in D-Active and D-Idle only (`docs/architecture-and-plan/micro-architecture/power-intent.md:16-18`), matching `docs/product-research/requirements/power-states.md:13-17` (engine clock-gated in D-Idle, stopped in D-Safe). `constraints/upf/top.upf` creates the three domains with a switch and isolation for each switchable one and `none` retention with reasons. All seven low-power paths sit in PD_AON (`power-intent.md:37-43`); `upf_draft.py --check` raises no path warning. Partition States (`architecture-spec.md:112-126`) agree.
- Wake and watchdog: CAN `wake_evt` to `sys-ctrl.wake_in` on clk_ref, both PD_AON; clk_safe and clk_per move to clk_ref before PLL_SYS stops (`clock-reset.md:17, 21, 29`); island to always-on-bus handshakes in both directions (`clock-reset.md:93-94`).
- Port arithmetic: `BLK-cpu.irq_in` 12 sources for 12 bits; `BLK-safety-island.err_in` 4 + 2 + 2 + 2 + 2 + 3 + 2 + 2 + 1 + 1 = 21 bits (`microarch-spec.md`, Port table).
- Register reset values decode correctly: `ENGINE_VERSION` 0x00020002, `ARRAY_CFG` 0x00400040 (64 x 64), `ACC_CFG` 0x00020100 (2 x 256), SRAM `ECC_ADDR` WORD[12:0] for 16 banks x 7,808 words x 16 B = 1952 KiB (`register-map.md:33-36, 63`).

Inconsistencies:
1. LPDDR4X pins: only `lpddr4x_dq` (32) and `lpddr4x_ca` (6) (`microarch-spec.md:182-183`). A x32 LPDDR4X has two channels with their own 6-bit CA, and needs CK, CKE, CS, DQS pairs, DMI, RESET_n and ZQ; none is listed. RGMII (`:218`) has no MDIO/MDC for the external PHY. No port links `BLK-security` to `BLK-debug` for the signed-token debug lock (`:245`).
2. `BLK-io-ring.pad_cfg` is an APB subordinate (`microarch-spec.md:246`) with no register rows (`register-map.md:18-109`). `BLK-ddr` has only ECC and self-refresh status registers and is not in the third-party list (`register-map.md:13`).
3. Per-channel requantisation: `numerics.md:12` promises per-output-channel weight scales and the write-back is "per-column" (`microarch-spec.md:19`), but `CONV` and `GEMM` carry one scalar `multiplier, shift` (`isa.md:25-26`) and no register or memory location holds per-channel values.
4. Activation tables are loaded one entry at a time through `ACT_TABLE_DATA` over APB (`register-map.md:40-41`); with power-of-two-scale tables and four slots, layers with different SiLU scales need CPU writes between layers, against "a whole network runs without a CPU round trip per layer" (`isa.md:11`).
5. Resets: `rst_sys_n` covers `BLK-ddr` (PD_AON) together with PD_MAIN blocks (`clock-reset.md:39`), and the standby exit "releases rst_sys_n" (`power-intent.md:29`); which resets are asserted on D-Standby and D-Safe entry, per domain, is not written down, and the self-refresh controller must not lose its state.

### (f) Optimistic, back-derived, borrowed or off-corner numbers

| Number | Where | Finding |
| --- | --- | --- |
| Engine DRAM bandwidth 7.31 GB/s | `design-space.md:104`, `perf/arch.toml:65` | Omits the inline-ECC overhead the S3 interface table names; optimistic by about 1 GB/s (spot check b) |
| One operator per network | `perf/model.toml:27-31, 39-48` | Hides per-layer memory-bound time inside network averages, the averaging that engine version 2 was built to remove at phase level; +0.7 ms on the lane backbone |
| 568 µm² per systolic MAC | `design-space.md:98` | Back-derived upper bound: TPU 28 nm die share, times NVDLA's 28-to-16 nm synthesis ratio, times an assumed 75% utilisation; two borrowed factors and no allowance for 1 GHz worst-corner sizing. Sensitivity run exists (RUN-fc641868d7); RISK-021 |
| Shared SRAM 3.613 mm² | `block-budget.md:48`, `design-space.md:68` | 1952 KB x 1851 µm²/KB without the (72,64) SECDED check bits (+12.5%, about 0.45 mm² of cells); the accumulator (x 1.22) and vector memories (x 1.125) include theirs (`design-space.md:106`). Die estimate 23.4 mm² becomes about 23.9 mm², 4.4% under 25 mm² |
| Energy 0.4675 pJ per useful op | `design-space.md:100` | Derived from NVDLA's typical-corner peak power; x 2 lockstep, x 1.25 corner. Plausible and covered by the +25% case (RUN-206de9f758) |
| DRAM energy 25 pJ/B | `design-space.md:101` | Unsourced, `Low`; small share of KPI-10 |
| Utilisation derate 0.45 | `design-space.md:103` | Mean of two calibration points (0.318 and 0.597); the low end fails KPI-07 (RISK-018) |
| Engine clock 1 GHz at the 125 °C slow corner | `clock-reset.md:14`; RISK-023 | No spec-sheet row freezes the engine clock or MAC count (SPEC-001 fixes only 4 TOPS, `target-spec-sheet.md:49`), so G3-A9's operating-point check binds nothing; the clock is an S4 choice |
| KPI-03 margin note | `performance-model.md:30` | Says the check needs 0.5 percentage points; the validator also accepts 0.1% relative (`lib/npu_harness/validators.py:89-91, 598-599`), so the reason given is wrong (cosmetic) |

## Competitiveness

| Part | Node | Peak INT8 | Efficiency | Memory | NN-engine safety |
| --- | --- | --- | --- | --- | --- |
| AVS-1 at DP-06 (modelled) | 16 nm | 8.192 TOPS useful (16.4 physical, lockstep) | 1.99 W average on WL-03 at 125 °C; 0.66 TOPS/W delivered (1.32 TOPS sustained at 30 frames/s), 2.8 TOPS/W at busy power | 1952 KiB + 96 KiB TCM; LPDDR4X x32 12.8 GB/s | full lockstep array and vector DSP, 99% DC target |
| TI TDA4VM | 16 nm | 8 TOPS | not published | 8 MB L3; LPDDR4 x32 17.1 GB/s | ASIL B main domain |
| TI TDA4VL | 16 nm | 4 TOPS | n/a | up to 4 MB L3 | ASIL B main domain |
| Mobileye EyeQ6 Lite | 7 nm | 5 TOPS | n/a | n/a | ASIL B, closed stack |
| Renesas R-Car V4M | 7 nm | 17 TOPS | 9 TOPS/W (vendor) | n/a | ASIL D real-time part |
| Horizon Journey 3 | n/a | 5 TOPS | 2.0 TOPS/W | n/a | no ASIL stated |

(Competitor rows from `docs/product-research/competition/competitors.md:20-30`, checked for the TDA4VM on ti.com.)

- Against its own node: AVS-1 matches the TDA4VM's 8 TOPS on 16 nm with a quarter of its on-chip memory and three quarters of its DRAM bandwidth, so it is memory-bound where the TDA4VM is not: ResNet50 runs at the DRAM roof (KPI-11), and the lane head alone costs 4.6–5.3 ms per frame. The modelled 216.7 frames/s against the TDA4VM's measured 162 frames/s compares a first-order model with silicon and should not be quoted as a lead.
- Against the market: R-Car V4M (17 TOPS, 9 TOPS/W, 7 nm, in production from 2026) dominates on compute and efficiency in the same entry front-camera slot; EyeQ6 Lite owns the incumbent position. AVS-1 is 5 to 9 times behind the state of the art on efficiency: Renesas's ISSCC 2021 engine reports 13.8 TOPS/W and licensable NeuPro-M up to 24 TOPS/W, against AVS-1's modelled 2.8 TOPS/W at busy power (different nodes and vendor conditions, not normalised).
- Differentiators: an open toolchain, a small package and NN-engine lockstep evidence on pilot silicon remain real. The survey itself weakens one MRD claim: Synopsys NPX6FS documents "lockstep capabilities for safety-critical modules" and ASIL D (`sota-survey.md:29`), and CEVA claims ASIL B compliance, so any rival that licenses such IP closes the "no competitor documents lockstep inside the NN engine" gap (`docs/product-research/concept/mrd.md:60`). AVS-1 pays for full lockstep with a second 4096-MAC array and DSP (about 2.6 mm² and a doubled engine energy per useful operation); selective lockstep plus ABFT or periodic tests is the competitors' cheaper route.
- Verdict: credible as an open, safety-evidenced entry part at 16 nm; not competitive on TOPS/W or TOPS/mm², and its compute was doubled to meet a latency leaf that is half DRAM-bound.

## Rubric

| # | Criterion | Score | Justification |
| --- | --- | --- | --- |
| 1 | State-of-the-art coverage | 3 | 13 references, 3 dataflows, open-source, research and commercial, with the ISSCC Renesas engine and NeuPro-M added (`sota-survey.md:20-32`); pinned files match, web sources match. Missing references any automotive reviewer expects: NVIDIA's Xavier/Orin DLA (the production, safety-qualified descendant of the NVDLA anchor), Arm Ethos-N/U, Hailo-8; the Mobileye gap reason (`:87`) rests on "sources read". 9 of 13 rows unpinned (refused hosts, `:79`), no publication dates in the pack, CEVA/NPX6FS marketing figures at `Medium` |
| 2 | Candidate diversity and selection rigour | 4 | Four candidates that differ in dataflow, memory, non-GEMM support and organisation (`architecture-selection.md:19-22`), modelled in one sweep; totals and weight sensitivity recompute exactly; ADR-0006 names options, runner-up and revisit thresholds; the choice survives the NVDLA-area case. Conditions: DP-04/DP-05 borrow the 0.40 utilisation without a mapping of their own dataflow (`design-space.md:103`), one energy constant for all dataflows, and 0.30 of the weight (power, lockstep) scored qualitatively |
| 3 | Specification compliance | 3 | Every KPI passes at DP-06 (RUN-374668d5ca), power 20.6% under, die estimate under 25 mm². But KPI-07's leaf margin does not survive corrected bandwidth and per-layer accounting (spot check b); REQ-NUM-001's per-channel quantisation cannot be expressed by the descriptors (`isa.md:25-26`); REQ-NUM-002 to -004 are unevidenced; REQ-NUM-006 dropped by ADR-0007; busy power 2.583–2.959 W exceeds 2.5 W under the average-power reading of REQ-PWR-001 (stated, `design-space.md:81`) |
| 4 | Model fidelity | 3 | Real progress: per-operator engine v3, a layer-level mapping (`perf/mapping/ws_mapping.py`) checked against published MAC totals, a two-point calibrated derate, worst-corner energy, bandwidth net of concurrent traffic, four sensitivity runs. Still first-order where it matters: whole networks as single operators, no inline-ECC tax, SRAM ECC area missing, cross-node array area, no dataflow-specific energy; the tightest KPI flips (spot check b) |
| 5 | Numerics and golden-model coverage | 3 | Golden model strong: 14 bit-exact functions, production reductions (4,608, 2,048) verified independently, accumulator-width analysis, zero-point folding, Focus and SPP equivalence tests, 115 tests pass. Numerics weak: INT8 accuracy cited only for ResNet-18/50 (`numerics.md:45`), the detection, lane-head and sign networks rest on a planning assumption (`:46, 62`); table activations limited to power-of-two scales (±4 at 5 fractional bits) with no range analysis for YOLOX; vectors never exceed 4 output channels |
| 6 | ISA, programming model and HW/SW partition | 3 | A complete descriptor set with a per-network mapping, host fallbacks inside the 5 ms leaf, format versioning and a Partition table with power states (`isa.md:22-47`, `architecture-spec.md:110-126`). Gaps: no per-channel requantisation operand, tables loadable only by CPU over APB, descriptor bit layout deferred to S6 (`isa.md:55`), and the compiler review (`isa.md:55`) missed both |
| 7 | Micro-architecture completeness | 3 | 84 sub-blocks, 149 ports with named peers, 56 CDC rows, 90 registers, three domains with UPF and a Path table, budgets that sum to the model. Missing LPDDR4X control pins, MDIO, the debug-lock link and pad registers; per-domain reset assertion at standby entry unstated; no register home for per-channel parameters (spot check e) |
| 8 | Verification, DFT and physical-design plans | 4 | 55 VP rows with measurable goals, pre-silicon performance (VP-045, VP-052) and power (VP-051) rows, fault injection per safety mechanism (`verification-plan.md:18-75`); pilot DFT with a reasoned partial scan and production full scan, MBIST, LBIST, IJTAG (`dft-plan.md:15-26`); pilot area fit with numbers (`pd-plan.md:32`). Conditions: VP-001's vectors cannot reach array folding; the production die estimate is Low-confidence with a thin, ECC-uncorrected margin |

## Checklist G3

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G3-A1 to G3-A19 (19 checks) | automated | pass | `npu-gate check G3` | sota warning: 9 unpinned REF rows |
| G3-H1 State of the art covered | required | pass | `sota-survey.md:20-32, 81-90` | Advisory: add NVIDIA DLA, Arm Ethos, Hailo-8; firm up the Mobileye gap |
| G3-H2 Sources pinned and dated | required | **fail** | `sota-survey.md:29, 31, 79, 94-113`; `npu-source check` | Stable URLs with page or table cited, and TDA4VM is now `Medium`. Fails on the checklist's own rule: REF-arc-npx6fs ("over 250 TOPS", a product page) and REF-ceva-neupro-m ("up to 20 TOPS", "up to 24 TOPS/W", a press release) are marketing claims at `Medium`, not `Low`; and 15 pack files from master/main branches, fetched after as_of, carry no publication date (`npu-source check` notes). Small fix (B5) |
| G3-H3 Candidates genuinely different | required | pass | `architecture-selection.md:19-22`; `perf/arch.toml:58-132` | Advisory: DP-04/05 lack a dataflow-specific mapping and energy |
| G3-H4 Criteria reflect the SRS priorities | required | pass | `architecture-selection.md:11-13, 26-34, 47-58` | Recomputed. Advisory: lockstep "pilot representativeness" partly rewards the pilot S3 already chose |
| G3-H5 Selection ADR | required | pass | `docs/decisions/ADR-0006-cnn-engine-architecture.md` | Options, runner-up, consequences, revisit thresholds; status `Proposed` until the user accepts |
| G3-H6 Dataflow and sizing justified | required | pass | `design-space.md:22-34, 62`; ADR-0006 | 64 x 64 from mapping. Advisory: the array was doubled to offset a memory-bound head under an S3 leaf; an ECO re-splitting the latency leaves (WL-01 has 8.8 ms slack) or head compression is the cleaner lever |
| G3-H7 Fits the S3 budget | required | pass | `block-budget.md:43-65, 73-95, 103-108`; `pd-plan.md:24-27` | Condition: add SRAM check-bit area; die margin then about 4.4% |
| G3-H8 Tile fit | required, tile fit | pass | `pd-plan.md:32`; `block-budget.md:17-23` | 171,879 ≤ 179,520 µm² in 3x2 tiles |
| G3-H9 KPI margins credible | required | **fail** | `performance-model.md:25`; `design-space.md:104`; `docs/product-research/requirements/interfaces.md:52`; `perf/model.toml:39-48` | KPI-07's 12.48% rests on network-level averaging and a bandwidth without the inline-ECC tax; corrected 6.2%, 5.8%, −3.4% (spot check b). KPI-10's plane is right (`supply`, η = 1 stated, `design-space.md:110`) |
| G3-H10 Numerics accuracy | required | **fail** | `numerics.md:29-30, 45-46, 62` | No cited or measured INT8 result for WL-02, WL-05, WL-07, WL-08; power-of-two table scales unanalysed; the cited ResNet results assume per-channel weights the descriptors cannot express |
| G3-H11 Golden-model coverage | required | pass | `golden-model.md:18-35`; `model/vectors/manifest.toml`; spot check d | Advisory: add vectors with > 64 output channels and > 256 positions; define user-table semantics |
| G3-H12 ISA reviewed against compiler needs | required | **fail** | `isa.md:11, 25-26, 55`; `register-map.md:40-41`; `microarch-spec.md:19` | No per-channel multiplier/shift operand; tables reloadable only by CPU over APB |
| G3-H13 Accountable sign-off | required | pass | `architecture-spec.md:138` | Dated chief-architect review |
| G3-H14 Change control configured | required | pass | `config/gates.toml:185` (plugin) | User acceptance is the main session's |
| G3-H15 Evidence tags | required | pass | `npu-trace evidence` 0/151; `npu-perf check` green | Advisory: ADR-0007 cites the plugin's evaluation report as `[S1]` (`docs/decisions/ADR-0007-cnn-engine-features.md:39`), which is guidance, not a project source |
| G3-H16 Risks updated | advisory | pass | `docs/program/risk-register.md:43-51` | RISK-017 to RISK-025 |
| G3-H17 Security allocation | advisory | pass | `npu-trace allocation` (REQ-SEC-001 to -004, -006 on BLK-security, BLK-debug; -005 on VP-035) | |
| G3-H18 Safety mechanisms | required, automotive | pass | `architecture-spec.md:76-88` | DC targets `Low` until the FMEDA; shared accumulator storage needs the DFA (ADR-0008) |
| G3-H19 Partition consistent with the power states | required | pass | `architecture-spec.md:110-126`; `power-intent.md:16-18` | |

**G3 verdict: fail.** Automated 19/19; required items G3-H2, G3-H9, G3-H10 and G3-H12 fail.

## Checklist G4 (pre-review)

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G4-A1 to G4-A14 (14 checks) | automated | pass | `npu-gate check G4` | Warning: not recordable before G3 |
| G4-H1 Features final | required | pass | `microarch-spec.md:9`; ADR-0007 | Advisory: "two user tables" have no golden semantics |
| G4-H2 Ports frozen | required | **fail** | `microarch-spec.md:182-183, 218, 245-246, 278-279` | LPDDR4X control pins and second CA channel missing; no MDIO/MDC; no debug-lock link. Sign-off rows exist |
| G4-H3 Registers reviewed for firmware | required | **fail** | `register-map.md:13, 40-41, 119`; `regmap.py --check` clean | No location for per-channel requantisation parameters; no `pad_cfg` registers; tables APB-only. RDL not compiled (no PeakRDL) |
| G4-H4 Clock, reset and CDC strategy | required | pass | `clock-reset.md:50, 54-111, 115-120` | Synchronisers fit the signals. Condition: state reset assertion per domain on D-Standby and D-Safe entry; split `rst_sys_n` so PD_AON's `BLK-ddr` is not reset with PD_MAIN |
| G4-H5 Power intent matches the power states | required | pass | `power-intent.md:14-45`; `top.upf`; `upf_draft.py --check` | Advisory: the UPF has no power-state table and no switch acknowledge (generator output) |
| G4-H6 Block budgets close | required | pass | `block-budget.md:65, 95, 108` | Condition: SRAM check-bit area |
| G4-H7 Verification plan covers the design | required | pass | `verification-plan.md:18-75` | Advisory: VP-001 needs layer-shaped vectors; VP-045 should model inline-ECC traffic |
| G4-H8 DFT plan fits the pilot | required | pass | `dft-plan.md:15-26` | Partial scan justified by area |
| G4-H9 PD plan fits the tile | required, tile fit | pass | `pd-plan.md:15-23, 32` | 24 user pins, 3x2 tiles |
| G4-H10 Change control configured | required | pass | `config/gates.toml:221` (plugin) | |
| G4-H11 Evidence tags | required | pass | `npu-trace evidence` 0 | |
| G4-H12 Risks updated | advisory | pass | `risk-register.md:49-51` | RISK-023 to RISK-025 |
| G4-H13 Safety in the micro-architecture | required, automotive | pass | `microarch-spec.md:13-36, 100`; VP-008 to VP-011, VP-046 to VP-050, VP-053 | |

**G4 pre-review verdict: fail.** Automated 14/14; G4-H2 and G4-H3 fail; and G4 cannot be recorded before G3.

## Blocking items

- **B1 (G3-H9) KPI-07 margin.** Take the inline-ECC overhead off the engine's DRAM bandwidth (`design-space.md:104`, against `interfaces.md:52`) and split WL-01, WL-04 and WL-10 into per-layer or per-stage operators (the layer tables already exist in `perf/mapping/ws_mapping.py`), re-run the sweep and KPIs. If KPI-07 falls below 10% (my reconstruction: 10.36–11.38 ms), either ask for an ECO re-splitting the S3 latency leaves (WL-01 keeps about 6.4–7 ms of slack against 17 ms even per layer) or reduce the head's bytes (compression, TECH-07), and record the choice in ADR-0006.
- **B2 (G3-H12, G4-H3) Per-channel requantisation and table programming.** Add a per-channel parameter operand (address of a multiplier/shift array) to `CONV` and `GEMM`, its fetch path into the write-back and its memory or register location; define how per-layer activation tables reach the array without a CPU write per layer (DMA-loadable tables or more slots), and give user tables golden semantics. This touches `isa.md`, `numerics.md`, `register-map.md`, `microarch-spec.md` and the golden model, all frozen at G3/G4, so it must land before G3.
- **B3 (G3-H10) Accuracy evidence.** Before G3 freezes the numerics, cite a published INT8 result with matching formats for YOLOX-S (and the lane network), or run the quantised networks through the golden functions on a small COCO/CULane subset, with the power-of-two SiLU and sigmoid scales and per-channel weights as the hardware will compute them. Record the result in `numerics.md` §4.
- **B4 (G4-H2) External pin bundles.** List the complete LPDDR4X interface (both channels' CA, CK, CKE, CS, DQS, DMI, RESET_n, ZQ), RGMII management (MDIO/MDC) and the debug-lock link, then re-check pad count against the 15 mm x 15 mm package target.
- **B5 (G3-H2, small) Source honesty.** Set REF-arc-npx6fs and REF-ceva-neupro-m Confidence to `Low` (vendor "over"/"up to" claims); record `published` dates for the pack files (commit dates, or `undated`) or re-pin them at tags or commits, as was done for YOLOX.

Conditions that do not block alone: SRAM check-bit area in the budget and die estimate; per-domain reset assertion at standby entry; vectors for array folding; ADR-0007's citation of the evaluation report; the KPI-03 note; the G2-frozen `SPEC-517` warning (needs an ECO to fix).

## Since round 1

Read after the scores and verdicts above were written: the round-1 review (`evals/reports/phase2/architecture-review/adas-vision-soc.md`, 21/40, G3 and G4 fail) and the authors' rework log (`quality/phase2-findings.md`, section "Round 2 rework"). The other `quality/` files (`quality-review.md`, `quality-score.*`, `quality-bar.toml`) score the Phase 1 documents and bear on nothing here. After reading them I changed one item: G3-H2 from pass to fail, for consistency with round 1, which failed it on the same Confidence rule that the new CEVA row breaks again. No score changed.

Rubric: 21 → 26 / 40 (model fidelity 2 → 3, numerics and golden model 2 → 3, micro-architecture 2 → 3, selection 3 → 4, verification/DFT/PD 3 → 4; the other three unchanged at 3).

### Round-1 findings fixed (evidence checked)

| Round-1 finding | Now | Evidence |
| --- | --- | --- |
| Renesas gap reason wrong; no licensable automotive NPU IP but NPX6FS (G3-H1) | fixed | REF-renesas-v3u-cnn and REF-ceva-neupro-m (`sota-survey.md:30-31`), both checked on the web |
| REF-ti-tda4vm `High` from vendor pages; Gemmini mislabelled (G3-H2) | fixed | `sota-survey.md:24, 28` |
| No accumulator storage for K > 64; 64 x 40 shape not derived; impossible 33 MB prefetch (G3-H6) | fixed | 128 KiB accumulator (`architecture-spec.md:52`, ADR-0007); mapping run RUN-376a8c24c0 (`design-space.md:22-34`); `DMA.STREAM` (`isa.md:24`) |
| Synthesis area as die area; typical-corner energy; lane head averaged into the phase (G3-H9) | fixed | Die-area KPI retired, PD die fit (`pd-plan.md:24-27`); 0.4675 pJ worst corner (`design-space.md:100`); per-operator KPI-07 (RUN-374668d5ca) |
| ADD, CONCAT, ARGMAX, RESIZE without Numerics rows; vectors at K = 16 and 72 terms; unpadded pooling (G3-H10, G3-H11) | fixed | `numerics.md:18-31`; vectors reach 4,608 and 2,048, verified independently (spot check d); padded max pool |
| POOL padding, Focus stem, DMA strides, no compiler review (G3-H12) | fixed | `isa.md:22-36, 43-55` |
| No chief-architect sign-off (G3-H13) | fixed | `architecture-spec.md:138` |
| No mechanism for the ASIL B image pipeline, CPUs, crossbar, CSI-2 (G3-H18, G4-H13) | fixed | `architecture-spec.md:76-88`; safety sub-blocks; VP-046 to VP-050, VP-053 |
| Features left "for later": accumulator, DSP program memory, INT16, SiLU fusion (G4-H1) | fixed | ADR-0007 decides each; `microarch-spec.md:9` |
| Missing IRQ ports, OSPI manager, `safe_state` receivers, sign-offs (G4-H2) | fixed | 149 ports with Peer (`npu-gate check G4`: 83 connections); `microarch-spec.md:278-279` |
| No DSP program registers, no cause enables, no compiler sign-off (G4-H3) | fixed | `register-map.md:42-52, 119` |
| Missing CDC rows (APB into clk_cnn and clk_ref, IRQs into clk_cpu), standby clock undefined (G4-H4) | fixed | `clock-reset.md:56-111, 29` |
| Safety island cut off in D-Standby; island memory in PD_MAIN; PD_PILOT in `top.upf` (G4-H5) | fixed | BLK-aon-bus, island TCM (`power-intent.md:16, 22`); Path table (`:37-43`); `pilot.upf` |
| No pre-silicon performance or power rows (G4-H7) | fixed | VP-045, VP-051, VP-052 (`verification-plan.md:64, 70, 71`) |
| No S5 risks (G4-H12) | fixed | RISK-023 to RISK-025 |

### Round-1 findings not fixed, or fixed only in part

| Round-1 finding | Now |
| --- | --- |
| G3-H2 unpinned sources and post-as-of branch fetches | Partly: YOLOX re-pinned at tag 0.3.0, torchvision at v0.16.0 with `published`; NVDLA, Gemmini, VTA and the UFLD files still on master/main without dates; 9 of 13 REF rows unpinned (refused hosts); NPX6FS still `Medium`. Still a fail (B5) |
| G3-H9 KPI-07 credibility | The round-1 causes are fixed, but the margin still is not credible: whole networks are single operators and the bandwidth omits inline ECC (B1). The low-derate case still fails (RISK-018) |
| G3-H10 INT8 accuracy unevidenced | Only ResNet-18/50 now cited; YOLOX-S, the lane network and the sign CNN still rest on a planning assumption (B3) |
| Round-1 rubric 4: cycle-level simulation before G4 | Still not run; deferred to VP-045 in S7 (authors say so) |
| Weight compression for the DRAM-bound head | Still not adopted; the array was doubled instead (G3-H6 advisory) |

### New findings this round

Not raised in round 1 and found by this review: per-channel requantisation not expressible in `CONV`/`GEMM` and no register home for it (B2); activation tables limited to power-of-two scales and loadable only by the CPU (B2, B3); inline-ECC bandwidth and per-layer roofs (B1); LPDDR4X control pins, MDIO and the debug-lock link missing from the Port table (B4); `pad_cfg` without registers; SRAM check-bit area missing; reset assertion per domain at standby entry; golden vectors never exceed 4 output channels. The descriptor and LPDDR4X gaps were probably present in round 1 already (the scalar `multiplier, shift` and the two DDR ports predate the rework); round 1 did not raise them.

### Author claims the evidence does not support (`quality/phase2-findings.md`, "Round 2 rework")

- "G3-H12 ISA against compiler needs: Addressed", and the compiler review's "the operand lists carry what the compiler must set (… requantisation pairs)" (`isa.md:55`): the operands carry one scalar pair, not the per-channel values REQ-NUM-001 and `numerics.md:12` require.
- "G4-H2 Ports frozen: Addressed": the LPDDR4X bundle lacks its clock, enable, select, strobe, mask and reset pins and the second channel's CA.
- "G3-H9 … KPI-07 costed per operator, 9.628 ms, 12.48%": costed per network, not per layer, and at a bandwidth that ignores inline ECC; corrected, it is 6.2%, 5.8% or −3.4% (spot check b).
- "G3-H11 … vectors at production sizes": true for reduction length only; VP-001's claim that these vectors verify multi-pass accumulation on the 64 x 64 array cannot hold with at most 4 output channels and 30 positions.
- "G3-H2 … TDA4VM rated Medium; NPX6FS re-read": correct, but the new CEVA row repeats the round-1 defect (`Medium` for "up to" marketing figures) and NPX6FS's "over 250 TOPS" stays `Medium`.
- `performance-model.md:30` and authors' plugin finding #2: the margin tolerance is relative in the current validator (`lib/npu_harness/validators.py:89-91`), so the stated reason for retyping KPI-03 no longer holds.
- ADR-0007 cites the round-1 review (a plugin evaluation report) as its source `[S1]` (`ADR-0007-cnn-engine-features.md:39`). The project's own rules make plugin files guidance, not sources; the review is not project evidence.

Everything else the rework log claims (19/19, 14/14, CI clean, 13 fresh runs, 115 tests, the regenerated UPF and RDL, the VP rows, the risk rows) matches what I ran.

## Harness defects noticed

Plugin problems, separate from the project's defects. Round-1 harness findings rechecked first.

| Round-1 ID | Status in 0.6.0 (as run on 2026-12-17) |
| --- | --- |
| H-1 phase-total roofline | Fixed (engine v2/v3 per-operator time). Residual: see N1 |
| H-2 cell area compared with die area; no production die fit | Fixed (`kpis_met` "die" rule; `pd_plan_valid` reports "production die 23.4 mm2 holds its blocks") |
| H-3 no connection model for CDC and counterparts | Fixed (Peer column, connected-port CDC rule) |
| H-4 `allocation.md` trips the evidence checker | Fixed (0 untagged) |
| H-5 golden sizes only for softmax | Fixed for reductions (`goldencov`, `reduction`). Residual: see N4 |
| H-6 KPI rows allocate any REQ | Fixed (metric-area rule) |
| H-7 pilot domain in `top.upf` | Fixed (`--pilot`, `pilot.upf`) |
| H-8 as-of not applied to the source pack | Partly: `npu-source check` now notes post-as-of, undated sources, but only as notes (exit 0), and no gate check reads them |
| H-9 no dataflow-specific model inputs | Partly: per-point utilisation, area and energy overrides and engines exist; there is still no mapping or energy model per dataflow |
| H-10 `npu-lint` reports "0 problems" on RDL without compiling | Not fixed: `lib/npu_harness/lint.py:334-360` only checks braces and an `addrmap`, nothing in `lib/` calls PeakRDL, yet checklist G4-H3 reads "the SystemRDL compiles where PeakRDL is installed (`npu-lint` is clean)" |

New this round:

| ID | Defect | Evidence | Effect here |
| --- | --- | --- | --- |
| N1 | Per-operator time stops at the operator: an `ops` workload may model a whole network as one operator, which re-creates inside the network the averaging H-1 removed between operators. Nothing warns, and the design-space skill does not ask for layer- or stage-level operators even when a layer table exists | `perf/model.toml:27-31, 39-48`; contract §5.2–§5.3 | KPI-07 margin 12.48% instead of about 6% (spot check b) |
| N2 | `kpis_met`'s operating-point rule is silent when no spec row binds the `Yes` point (no frequency or MAC-count row for the engine), so a design point's clock is unconstrained without a warning | `lib/npu_harness/checks.py:1376-1400`; SPEC-001 is a TOPS row only | 1 GHz at the 125 °C slow corner is an unfrozen S4 choice |
| N3 | `regmap_valid` does not check that every block with an APB subordinate port has registers or is declared third-party | `microarch-spec.md:246` against `register-map.md:18-109` | `BLK-io-ring.pad_cfg` passes with no registers |
| N4 | `golden_coverage` measures reduction length (`max_dim`, `reduction`) only; nothing asks for vectors that cross the array's column count or accumulator depth, which a fixed-size array's verification needs | manifest; vectors max 4 output channels, 30 positions | VP-001 cannot be met by the vectors it names |
| N5 | `upf_draft.py` writes the power states only as comments (no `add_power_state` or power-state table) and no switch acknowledge port; `npu-lint` passes the file | `constraints/upf/top.upf` | A UPF-aware tool cannot check the domains against the S3 states |
| N6 | The evidence checker accepts any `[S#]` with a Sources entry, including plugin evaluation reports, which the project rules exclude as sources | `ADR-0007-cnn-engine-features.md:39` | Review text became "evidence" in a project ADR |
| N7 | Reproducibility: another session changed `lib/npu_harness/*.py`, `skills/low-power-upf/scripts/upf_draft.py` and `docs/dev/phase2-contract.md` during this review while the plugin version stayed 0.6.0. Reviews and gate records name only the version, so a result cannot be tied to the code that produced it | file timestamps during the review; `.claude-plugin/plugin.json` | My results were unchanged on re-run, but nothing would have shown it otherwise; record the plugin commit or a content hash with each gate record and review |
| N8 | Checklist G4-H2 leans on the reviewer to spot missing memory control pins, but no skill provides standard pin bundles (LPDDR4X, RGMII, D-PHY) to fill the Port table from | `skills/interface-spec`, G4-H2 text | The LPDDR4X bundle shipped incomplete through two rounds |

