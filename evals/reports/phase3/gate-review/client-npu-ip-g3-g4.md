# client-npu-ip: independent review of G3 and G4 (2026-12-18)

Review mode, read-only, by a fresh-context gate reviewer. Neither gate was recorded.

Both gates fail in review mode: G3 on four required human-judgement items, G4 on four. All automated checks pass for both (19/19 and 14/14), so every failure is one the scripts cannot see.

Project root: `/home/claude/holechip-harness-soc-claude/examples/client-npu-ip`. Evidence paths below are relative to it. Settings from `npu-state show`: IP block, client segment, open-shuttle pilot on TTSKY27a, fixed 4x2 tile, sky130, automotive off, commercial, as_of 2026-12-14 (not as-of mode), layout 2. The state still reads Stage S4 with G3 and G4 open, so the S5 documents exist without S5 having been begun, and G4 is a pre-review.

I worked read-only and recorded nothing. I did not read `quality/` or `evals/reports/` before forming my view. Afterwards I checked `quality/phase2-findings.md:95`, which already lists the WL-04 accuracy gap as open; my other findings do not appear there. I did not run pytest on the golden model (not in the reviewer's allowed commands); test results come from the run record. Nothing from memory was used.

## G3 verdict

```text
GATE: G3
MODE: review
VERDICT: fail
AUTOMATED: 19/19 — failing: none
ITEMS:
| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G3-A1 artifacts_exist | automated | pass | npu-gate check G3 | 15 artifacts |
| G3-A2 state_valid | automated | pass | npu-gate check G3 | |
| G3-A3 docs_versioned | automated | pass | npu-gate check G3 | 11 documents |
| G3-A4 sota_survey_valid | automated | pass | npu-gate check G3 | 12 refs, 5 dataflows; warning: 6 REF rows on unpinned URLs |
| G3-A5 selection_valid | automated | pass | npu-gate check G3 | 4 candidates, CAND-01 at DP-01 |
| G3-A6 workload_analysis_valid | automated | pass | npu-gate check G3 | 86 rows, 8 workloads |
| G3-A7 roofline_valid | automated | pass | npu-gate check G3 | 72 rows |
| G3-A8 design_space_valid | automated | pass | npu-gate check G3 | 8 points; pilot DP-51 |
| G3-A9 kpis_met | automated | pass | npu-gate check G3 | 14 KPIs, margin >= 10 %, 2 exact |
| G3-A10 numerics_valid | automated | pass | npu-gate check G3 | 27 rows, RUN-9e3b4cdf33 |
| G3-A11 golden_model_verified | automated | pass | npu-gate check G3 | run fresh, 27 functions |
| G3-A12 isa_valid | automated | pass | npu-gate check G3 | 25 instructions, 7 blocks |
| G3-A13 arch_spec_valid | automated | pass | npu-gate check G3 | 9 blocks |
| G3-A14 perf_runs_intact | automated | pass | npu-gate check G3; npu-perf check | 12 runs ok |
| G3-A15 allocation_complete | automated | pass | npu-gate check G3 | 63 requirements |
| G3-A16 frozen_intact | automated | pass | npu-gate check G3 | 26 hashed |
| G3-A17 no_placeholders | automated | pass | npu-gate check G3 | |
| G3-A18 isa_numerics_mapped | automated | pass | npu-gate check G3 | 12 data-transforming, 13 other |
| G3-A19 golden_coverage | automated | pass | npu-gate check G3 | conv 4608, gemm 8192, norm 3072, rope 128, softmax 1086 |
| G3-H1 State of the art covered | required | fail | docs/architecture-and-plan/architecture/sota-survey.md:82, :91-96; docs/product-research/competition/competitors.md:31-36 | Six licensable NPU IP competitors (Neo, ARC NPX6, NeuPro-M, VeriSilicon, Chimera, Origin E6), the product's own class, are "not surveyed yet" because only S2 sources were read, not because nothing is disclosed; S2's own rows give organisation details for three of them. Only Ethos-U85 (edge tier) is surveyed from this class |
| G3-H2 Sources pinned and dated | required | pass | sota-survey.md:100-118; docs/research/sources/sources.toml; npu-source check (12 present) | Published dates all on or before 2026-12-14; six unpinned REF rows are arXiv, Hot Chips and press pages with page cited, Medium confidence, tracked as RISK-025 |
| G3-H3 Candidates genuinely different | required | pass | architecture-selection.md:23-26 | Three organisations plus one variant (CAND-04), all in RUN-08a454b4ed; note the model cannot separate CAND-03 from CAND-01 (:45) |
| G3-H4 Criteria reflect SRS priorities | required | pass | architecture-selection.md:12, :32-40, :44-52; srs.md:45-131 | Priorities match the SRS; all-Must criteria carry 0.75; hand recompute CAND-01 8.20, CAND-03 8.05, CAND-04 7.30 |
| G3-H5 Selection ADR | required | pass | docs/decisions/ADR-0005-cn4k-core-architecture.md:27-35, :49-52 | All options, runner-up reason, S5 and risk consequences; status Proposed pending user |
| G3-H6 Dataflow and sizing justified | required | pass | roofline.md:111-112; workload-analysis.md:124 | Decode sized by bandwidth and 4.125-bit weights, not MACs |
| G3-H7 Fits the S3 budget | required | pass | performance-model.md:30, :32; ppa-budget.md:76, :159, :183-184 | 1.239 mm² and 1.195 W fit the roots with margin. Finding: decode is modelled at the full 64 GB/s root where S3 gives weights 40 GB/s; no ADR records it |
| G3-H8 Tile fit | required, tile fit | pass | performance-model.md:34; design-space.md:94-95 | 0.07438 mm² against 0.086573 mm² (RUN-694b72f96f); see weak point 3 |
| G3-H9 KPI margins credible | required | pass | perf/arch.toml:34-43; design-space.md:82-88, :120-127; performance-model.md:23, :30, :34 | Tagged, planes correct, sensitivities stated. Findings: KPI-09 rests on an unsourced 0.11 pJ/op and fails at 0.16; KPI-08 needs utilisation 0.479, model uses 0.79, measured client NPUs 0.24; KPI-01 has zero margin; KPI-52 restates S3 gate counts |
| G3-H10 Numerics accuracy | required | fail | numerics.md:66-67, :91; docs/research/sources/llm-awq-readme.txt:122, :159-221 | No cited result or measured evaluation for WL-04, WL-12 or WL-10 (all Must); the doc says none exists. The AWQ lines cited hold a support list, no accuracy figure, and its W4A16 is a GPU FP16-kernel path, not INT16 fixed point. Softmax LSB and row-sum clause is met (:54) |
| G3-H11 Golden-model coverage | required | fail | isa.md:57, :28; numerics.md:23-49; numerics.md:31 vs design-space.md:134 | ReLU clamp is a REQUANT mode (WL-11, also in S5 read-out and pilot CFG) with no Numerics row, golden function or vector (no "relu" anywhere in model/). Pilot requantiser is 31-bit in numerics but 16x16 in design-space; all 64 requantize vectors use mantissas >= 2^30 and shifts 31-50 |
| G3-H12 ISA reviewed against compiler needs | required | fail | isa.md:35, :28, :55, :57 | ELTWISE has no window, stride or pad operand, yet depthwise convolution lowers onto it (golden function needs them); REQUANT has no clamp operand, yet ReLU is folded into it. Operator coverage and fallbacks are otherwise complete |
| G3-H13 Accountable sign-off | required | pass | ADR-0005:3-5; ADR-0008:3-5 | Chief architect is decider, dated 2026-12-16/17 |
| G3-H14 Change control configured | required | pass | /home/claude/holechip-harness-soc-claude/config/gates.toml:195 | User acceptance is the main session's question |
| G3-H15 Evidence tags | required | pass | npu-trace evidence docs/architecture-and-plan/architecture (143 lines, 0 untagged); npu-perf check | |
| G3-H16 Risks updated | advisory | pass | docs/program/risk-register.md:41-46 | RISK-015 to RISK-021 |
| G3-H17 Security allocation | advisory | pass | docs/architecture-and-plan/allocation.md:57-59 | |
| G3-H18 Safety mechanisms | required, automotive | n/a | npu-state show (automotive off) | |
| G3-H19 Partition consistent with power states | required | pass | architecture-spec.md:72-93; power-states.md:15-18 | States cells complete. Note: BLK-pmu functions run in Off, while S3 says every domain is gated in Off; consequence scored at G4-H5 |
SPOT CHECKS: sota-survey.md:22 16x16 mesh, 256 KiB, 64 KiB [S1] → gemmini-configs.txt:39-46 resolved; sota-survey.md:24 C 8, K 8, 32x8x512 [S3] → nvdla-nv-small-spec.txt:20-26 resolved; sota-survey.md:25 buffer sizes [S4] → vta-config.txt resolved; sota-survey.md:32 2048 MACs, 4 cores, RAM sizes [S16] → vela-ethos-u85.txt:82 resolved; sota-survey.md:23 4/2/1 MACs per PE [S2] → gemmini-readme.txt:12-18 resolved; performance-model.md:24 31.78, 164.9 → RUN-88287e66a5 resolved; performance-model.md:30 1.195 W → RUN-ff56ea4679 resolved, and equals 10.24 x 0.11 + 0.0184 + 0.05; design-space.md:121 99.54 µm² [A2] → arithmetic resolved; design-space.md:122 317.93 µm² [A3] → arithmetic resolved; design-space.md:30 1.239 mm² → 0.4077 + 0.6511 + 0.1803 resolved; numerics.md:60 29 and 33 bits [A1] → resolved by hand; sota-survey.md:53 "4-bit weights keep accuracy" [S17] → not resolved (cited lines hold no accuracy figure)
NOTES (for --notes, one paragraph, under 600 characters): 19/19 automated pass; runs fresh; pinned sources resolve; totals recompute (8.20, 8.05). Fail: H1 six licensable NPU IP competitors not surveyed (sota-survey.md:82, :91-96); H10 no cited or measured accuracy for WL-04, WL-10, WL-12 (numerics.md:66-67); H11 ReLU clamp has no golden function (isa.md:57); H12 ELTWISE depthwise and REQUANT lack operands (isa.md:28, :35). Advised: pilot area and energy constants restate S3 estimates; pilot requantiser 31-bit vs 16x16 (numerics.md:31, design-space.md:134).
```

**Three weakest points, G3**

1. **Accuracy of the chosen formats is unproven (H10).** Three Must requirements (REQ-NUM-005, -006, -007) rest on "measured in S7". RISK-020 rates the WL-04 miss at likelihood 3, impact 4. G3 freezes the numerics and the golden model, so a miss later means an ECO.
2. **Holes that the freeze would lock in (H11, H12).** ReLU has no golden reference or REQUANT operand, depthwise convolution has no geometry operands, and the pilot requantiser is described two ways. The frozen requantize vectors cannot run on a 16x16 multiplier.
3. **Must KPIs that restate S3 estimates.**
   - KPI-52 (pilot area) is the S3 gate count less ADR-0007's saving. The pilot non-GEMM unit gets 6,694 µm² (block-budget.md:22). One 16x8-bit row buffer plus 16 streamed gains is 256 flops, 5,125 µm² at 20.0192 µm² each, before the 257-entry table, divider and square root the golden functions need. That last sum is my estimate, not a document figure.
   - KPI-09 (peak power) is the S3 energy assumption replayed, with no external calibration.
   - KPI-01 passes as an exact target with zero margin on an unsynthesised 1.25 GHz.

## G4 verdict

```text
GATE: G4
MODE: review
VERDICT: fail
AUTOMATED: 14/14 — failing: none (warning: G4 cannot be recorded until G3 is passed; this is a pre-review)
ITEMS:
| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G4-A1 artifacts_exist | automated | pass | npu-gate check G4 | 10 artifacts |
| G4-A2 state_valid | automated | pass | npu-gate check G4 | |
| G4-A3 docs_versioned | automated | pass | npu-gate check G4 | 9 documents |
| G4-A4 microarch_valid | automated | pass | npu-gate check G4 | 9 blocks, 35 sub-blocks, 114 ports, signed off |
| G4-A5 regmap_valid | automated | pass | npu-gate check G4 | 58 registers, signed off |
| G4-A6 clocks_valid | automated | pass | npu-gate check G4 | 5 clocks, 19 crossings |
| G4-A7 power_intent_valid | automated | pass | npu-gate check G4 | 3 domains |
| G4-A8 block_budget_valid | automated | pass | npu-gate check G4 | 38 rows |
| G4-A9 verification_planned | automated | pass | npu-gate check G4 | 51 items |
| G4-A10 dft_plan_valid | automated | pass | npu-gate check G4 | 9 items |
| G4-A11 pd_plan_valid | automated | pass | npu-gate check G4 | die 0.144288 mm²; production 1.239 mm² |
| G4-A12 allocation_complete | automated | pass | npu-gate check G4; npu-trace allocation | 63 requirements, no gaps |
| G4-A13 frozen_intact | automated | pass | npu-gate check G4 | 26 hashed |
| G4-A14 no_placeholders | automated | pass | npu-gate check G4 | |
| G4-H1 Features final | required | pass | docs/architecture-and-plan/micro-architecture/microarch-spec.md:23-57; docs/decisions/ADR-0008-four-core-configuration-and-final-features.md:39 | Non-goals recorded. Notes: no sub-block names the DMA load, store and gather engine or the "trace readout" of the architecture spec; read-out "ReLU clamp" (:24) has no ISA operand |
| G4-H2 Ports frozen | required | fail | microarch-spec.md:66-68, :82-83, :93-99, :110-111, :122, :200-201; register-map.md:25; interfaces.md:19; clock-reset.md:32-34 | (1) No address or command port from the array, non-GEMM unit or DMA to BLK-sram, only data; the retained bank's ports do carry addresses (:102, :104). (2) No production clock or reset port, though S3 lists the interface and BLK-pmu sources three resets. (3) doorbell_out is a 2-bit pulse, so TAIL[15:0] never reaches BLK-ctrl. (4) DMA-to-SRAM write is 256 bits at 1.25 GHz = 40 GB/s, below the 64 GB/s of REQ-MEM-003 and DP-01. (5) No compiler-engineer review of firmware-facing ports |
| G4-H3 Registers reviewed for firmware | required | fail | register-map.md:75-76, :105; numerics.md:31; model/vectors/requantize.jsonl; regmap.py --check (58 registers, 0 errors, 5 RDL files compared); npu-lint on the 5 RDL files (0 problems) | Sign-off row exists and tools are clean, but pilot REQ_MULT is 16 bits and REQ_SHIFT 5 bits, while the documented pilot requantiser and all 64 golden vectors use 31-bit mantissas and shifts 31-50. Minor: no capability register for SRAM size or descriptor version |
| G4-H4 Clock, reset and CDC strategy | required | pass | clock-reset.md:27-37, :41-61, :65-75 | Every crossing has a row; resets stated per domain. Findings: doorbell pulses cross 1000 MHz to 38.4 MHz (:57) and completion pulses 1250 to 1000 MHz (:48) on pulse synchronisers with no spacing guarantee; cg_en synchroniser clock (gated or free-running) not stated |
| G4-H5 Power intent matches the power states | required | fail | power-intent.md:15, :50; power-states.md:18; target-spec-sheet.md:80; ppa-budget.md:111-112; block-budget.md:90-98; upf_draft.py --check (3 domains, 0 errors); npu-lint constraints/upf/top.upf (0 problems) | S3 Off is "every domain power-gated" at 0.05 mW, of which 0.04 mW is switch leakage. S5 keeps PD_AON on in Off with BLK-pmu budgeted 0.1 mW in Retention; no Off row in the block budget, no ADR, and VP-051 covers idle and Retention only. Minor: set_retention on PD_RET, which stays powered in Retention (top.upf:41) |
| G4-H6 Block budgets close | required | pass | block-budget.md:25, :54, :72, :88, :98 | Sums check and agree with RUN-08a454b4ed, RUN-ff56ea4679. Notes: S3 Off-power root not carried; pilot BLK-nonlinear 6,694 µm² (:22) looks low, see G3 weak point 3 |
| G4-H7 Verification plan covers the design | required | fail | verification-plan.md:22, :25, :32, :49, :64 | Every Must and block has a row, but no pre-silicon row asks the pilot GEMM and requantiser to match the golden model; VP-004 (:22) counts MACs per cycle only, and bit-exactness first appears in silicon (:49). The only S6-stage rows, VP-007 and VP-014, are on production-only blocks, so G5's S6-row rule covers nothing on the tile |
| G4-H8 DFT plan fits the pilot | required | pass | dft-plan.md:19-22 | Scan over SPI, no TAP with reason, 95 % stuck-at with reason |
| G4-H9 PD plan fits the tile | required, tile fit | pass | pd-plan.md:13-18, :30 | 74,378 µm² in 86,572.8 µm² at 60 %; 24 pins; about 8,476 µm² left after scan (dft-plan.md:35), which is 9.8 % |
| G4-H10 Change control configured | required | pass | /home/claude/holechip-harness-soc-claude/config/gates.toml:231 | |
| G4-H11 Evidence tags | required | pass | npu-trace evidence docs/architecture-and-plan/micro-architecture (47 lines, 0 untagged) | |
| G4-H12 Risks updated | advisory | pass | docs/program/risk-register.md:47-49 | RISK-022 to RISK-024 |
| G4-H13 Safety in the micro-architecture | required, automotive | n/a | npu-state show (automotive off) | |
SPOT CHECKS: block-budget.md:25 51,440 + 6,694 + 16,244 = 74,378 [S1][A1] → ppa-budget.md:27-32 resolved; block-budget.md:72 leaves sum 1350 mW [S1][A5] → ppa-budget.md:76-82 resolved; block-budget.md:54 1.0749 mm² [S2] → design-space.md:120-123 resolved; block-budget.md:88 17.0 mW [S1][A6] → resolved; pd-plan.md:33 86.8 % [A3] → 1.0749 / 1.239 resolved; clock-reset.md:14 1000 MHz [S2] → interfaces.md:15 resolved; power-intent.md:23 0.3 + 0.1 mW [S1] → ppa-budget.md:101-103 resolved; dft-plan.md:35 3,719 and 8,476 µm² [A1] → resolved; register-map.md:86 AXI_CFG 0x00001020 = 32 reads, 16 beats [A2] → resolved; register-map.md:82 NL_PARAM 0x334 = 4, 6, 4, 1 [A3] → resolved
NOTES (for --notes, one paragraph, under 600 characters): Pre-review (G3 open). 14/14 automated pass; regmap, UPF and lint clean. Fail: H2 no address ports to BLK-sram, no production clock or reset ports, doorbell TAIL not passed, DMA write port 40 GB/s vs 64 (microarch-spec.md:66-68, :98, :110, :122); H3 REQ_MULT 16 bits cannot hold golden requantize operands (register-map.md:75-76); H5 PD_AON on in Off vs SPEC-055, no Off budget (power-intent.md:15); H7 no pre-silicon bit-exact row for pilot GEMM, no S6 pilot rows (verification-plan.md:22, :25, :32). Advised: fast-to-slow pulse crossings.
```

**Three weakest points, G4**

1. **The Port table cannot be built as frozen (H2).** RTL for BLK-sram and its three clients has no address path, the driver's ring tail has no route to the control core, and the DMA write width caps system-memory reads at 40 GB/s. That last point contradicts the 64 GB/s on which KPI-03 and the architecture spec rest.
2. **The pilot, which is what S6 builds first, is the least pinned-down part (H3, H7).** Its requantiser registers contradict the numerics, no row requires its GEMM path to be bit-exact before silicon, and no S6-stage row sits on a pilot block.
3. **The Off state is not reconciled with S3 (H5).** An always-on domain with a 1 GHz AXI4-Lite front end stays powered in a state specified as fully gated at 0.05 mW, with no budget row, ADR or verification goal for it.

## Could G4 stand without G3?

No.
- `npu-gate` refuses to record G4 while G3 is open.
- G4 fails on its own evidence regardless.
- The G3 fixes reach into S5: ReLU and depthwise operands change the descriptors and read-out, and settling the pilot requantiser width changes the register map, block budget and vectors.

Fix G3 first, then rework S5 before re-review.
