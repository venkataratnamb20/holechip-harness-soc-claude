# adas-vision-soc: independent review of G3 and G4 (2026-12-18)

Review mode, read-only, by a fresh-context gate reviewer. Neither gate was recorded.

Gate review of `/home/claude/holechip-harness-soc-claude/examples/adas-vision-soc` (review mode, read-only): **G3 fails and G4 fails.** The automated checks are green for both (19/19 and 14/14); the failures are required human-judgement items.

How I worked: I read the role definition, the skill and the checklists first, then the evidence files and CLI output only. I read `quality/phase2-findings.md` only after forming my view, to check whether known problems were fixed. Nothing was written: `git status` on the project path is clean and no caches were created. The delegation prompt contained no author reasoning. Nothing in this report comes from memory.

Path prefixes used below, all relative to the project root:
- `AR/` = `docs/architecture-and-plan/architecture/`
- `MA/` = `docs/architecture-and-plan/micro-architecture/`
- `PR/` = `docs/product-research/requirements/`
- `ADR-000n` = `docs/decisions/ADR-000n-*.md`
- `SRC/` = `docs/research/sources/`

Project facts (`npu-state show`): stage S4, as_of 2026-12-14, pilot open-shuttle TTGF27a on gf180mcu, tile `estimate`, automotive on, business model commercial, layout 2. G0 to G2 are passed; G3 and G4 are open.

## G3 verdict block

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
| G3-A4 sota_survey_valid | automated | pass | npu-gate check G3 | 13 references; warning: 9 REF rows rest only on unpinned URLs |
| G3-A5 selection_valid | automated | pass | npu-gate check G3 | CAND-02 at DP-06 |
| G3-A6 workload_analysis_valid | automated | pass | npu-gate check G3 | 14 operator rows |
| G3-A7 roofline_valid | automated | pass | npu-gate check G3 | 30 rows |
| G3-A8 design_space_valid | automated | pass | npu-gate check G3 | 6 design points |
| G3-A9 kpis_met | automated | pass | npu-gate check G3 | 10 KPIs, margin >= 10 % |
| G3-A10 numerics_valid | automated | pass | npu-gate check G3 | RUN-48f4732fb8 |
| G3-A11 golden_model_verified | automated | pass | npu-gate check G3 | |
| G3-A12 isa_valid | automated | pass | npu-gate check G3 | 14 instructions, 4 blocks |
| G3-A13 arch_spec_valid | automated | pass | npu-gate check G3 | 21 blocks |
| G3-A14 perf_runs_intact | automated | pass | npu-gate check G3; npu-perf check | 13 cited runs fresh |
| G3-A15 allocation_complete | automated | pass | npu-gate check G3 | 82 requirements |
| G3-A16 frozen_intact | automated | pass | npu-gate check G3 | 25 hashed |
| G3-A17 no_placeholders | automated | pass | npu-gate check G3 | |
| G3-A18 isa_numerics_mapped | automated | pass | npu-gate check G3 | 8 data-transforming, 6 control |
| G3-A19 golden_coverage | automated | pass | npu-gate check G3 | conv 4608, gemm 2048; 0 probability outputs |
| G3-H1 State of the art covered | required | pass | AR/sota-survey.md:20-32, 85-90 | Open-source, research and commercial all present. Gap reasons for Mobileye, Ambarella and Horizon say only "not disclosed in the sources read" |
| G3-H2 Sources pinned and dated | required | pass | AR/sota-survey.md:79, 94-113; npu-source check | Every area, energy and derate anchor ([S1], [S5], [S12]) is unpinned. 15 pinned files have no `published` date and were fetched after as_of. Vendor marketing figures are rated Medium, not Low (:29-31) |
| G3-H3 Candidates genuinely different | required | pass | AR/architecture-selection.md:19-22; AR/design-space.md:40-45 | Four dataflows in RUN-41d1f7d2ba. CAND-01 and CAND-02 differ in the model only through area constants from two sources |
| G3-H4 Criteria reflect the SRS priorities | required | pass | AR/architecture-selection.md:28-34, 49-56 | All four weighted totals recomputed by hand: 7.15, 5.95, 4.85, 4.05 |
| G3-H5 Selection ADR | required | pass | ADR-0006:15-32 | Options, runner-up and fallback named. Status is still `Proposed` (:3) |
| G3-H6 Dataflow and sizing justified | required | pass | AR/design-space.md:32-34, 62; AR/roofline.md:75 | Mapping run and the memory-bound lane head drive the 64 x 64 array |
| G3-H7 Fits the S3 budget | required | pass | AR/design-space.md:68-69; ADR-0006:30; PR/ppa-budget.md:130-132 | Cell area 20.06 against 21.25 mm². Die estimate 23.4 mm² uses most of the 15 % margin. The DRAM weight leaf change (0.63 to 1.61 GB/s) is in RISK-019, not an ADR |
| G3-H8 Tile fit | required, tile fit | pass | AR/design-space.md:7; AR/architecture-spec.md:15 | Pilot unchanged from S3, sized by the pilot trees |
| G3-H9 KPI margins credible | required | pass | AR/performance-model.md:25, 45; AR/design-space.md:75, 103-104 | Finding: KPI-07 passes only at the 0.45 derate and fails at the TDA4VM calibration (RUN-b1b02b2c36). SRS-level targets hold there, so not failed |
| G3-H10 Numerics accuracy | required | fail | AR/numerics.md:45-46, 62; ADR-0007:22, 34; MA/register-map.md:40 | No cited or measured INT8 result for YOLOX-S, the lane network or the sign CNN |
| G3-H11 Golden-model coverage | required | pass | AR/golden-model.md:55-61, 65; AR/isa.md:22-35 | 115 tests, 14 functions, production sizes; manifest bounds match the run |
| G3-H12 ISA reviewed against compiler needs | required | pass | AR/isa.md:43-49, 55 | AR/isa.md:12 points to an S5 descriptor layout that does not exist. Per-channel multiplier location not stated |
| G3-H13 Accountable sign-off | required | pass | ADR-0006:5; AR/architecture-spec.md:138 | Dated chief-architect review |
| G3-H14 Change control configured | required | pass | config/gates.toml:195 | User acceptance is the main session's to ask |
| G3-H15 Evidence tags | required | pass | npu-trace evidence (0 of 113 lines untagged); npu-perf check | ADR-0007:39 cites a plugin report as a source |
| G3-H16 Risks updated | advisory | pass | docs/program/risk-register.md:43-48 | RISK-017 to RISK-022 |
| G3-H17 Security allocation | advisory | pass | AR/architecture-spec.md:68, 70 | REQ-SEC-005 (process) has no block and no stated reason |
| G3-H18 Safety mechanisms | required, automotive | fail | AR/architecture-spec.md:80-81, 85; PR/srs.md:134; PR/ppa-budget.md:236 | Per-frame and 100 ms mechanisms against a 10 ms Must requirement, unreconciled |
| G3-H19 Partition consistent with the power states | required | pass | AR/architecture-spec.md:112-124; AR/isa.md:43-44; PR/power-states.md:13-17 | CAN wake detection in D-Standby and Ethernet list output have no Partition row |
SPOT CHECKS: AR/sota-survey.md:22 NVDLA 64 x 32 atomics, 16 x 64 x 512 buffer [S3] → resolved (SRC/nvdla-nv-full-spec.txt:17-23); AR/sota-survey.md:24 Gemmini 16 x 16, 256 and 64 KiB [S6] → resolved (SRC/gemmini-configs.txt:39-50); AR/sota-survey.md:25 VTA buffers [S8] → resolved (SRC/vta-config.txt); AR/workload-analysis.md:23 YOLOX-S 26.8 G operations [S2] → resolved (SRC/yolox-readme.txt:28); AR/numerics.md:45 69.494 and 75.920 [S7] → resolved (SRC/torchvision-quantization-resnet-0-16-0.txt:175, 196); AR/workload-analysis.md:95 lane head 33,345,680 parameters [A5] → resolved, arithmetic checked (SRC/ufld-model-py.txt:62-67); AR/performance-model.md:25 KPI-07 9.628 ms, 12.48 % → equals `npu-perf show RUN-374668d5ca`; AR/performance-model.md:27 KPI-10 1.986 W → equals the run, recomputed by hand; AR/design-space.md:15 568 µm² per MAC [S8] [A1] → arithmetic resolves, source unpinned and could not be opened; AR/design-space.md:86 NVDLA 3.3 mm² at 16 nm [S1] → entry resolves, source unpinned and could not be opened.
NOTES (for --notes, one paragraph, under 600 characters): 19/19 checks green; survey, selection, ADR-0006, golden model and ISA pass. Fail G3-H10: no cited or measured INT8 accuracy for YOLOX-S, lane or sign networks (AR/numerics.md:46) while ADR-0007 drops INT16. Fail G3-H18: REQ-SAF-007's 10 ms is unmet by per-frame and 100 ms mechanisms (AR/architecture-spec.md:81, 85). Advised: KPI-07 fails at the TDA4VM derate; die estimate 6.4% under 25 mm² on unpinned anchors; ADR-0006 to 0008 still Proposed.
```

### Why the two G3 items fail

**G3-H10 Numerics accuracy.** The checklist asks for a cited quantisation result or a measured evaluation per accuracy workload.
- Only WL-11 (ResNet50) has one. `AR/numerics.md:46` says no figure was found for YOLOX-S (WL-02, WL-08), the lane head (WL-05) or the sign CNN (WL-07), and `:62` rests them on a planning assumption.
- At the same gate ADR-0007 removes the INT16 mode (`:22`, `:34`), so a miss has no hardware fallback.
- `AR/numerics.md:46` names a fallback ("a layer kept at higher precision on the vector DSP") that ADR-0007 does not contain.
- `AR/numerics.md:12` promises per-tensor activation scales, but SiLU runs through a table with fixed fractional bits (`:29`) and the hardware has four table slots (`MA/register-map.md:40`). Nothing shows YOLOX-S keeps 99 % of FP32 under that limit.

**G3-H18 Safety mechanisms.** REQ-SAF-007 (Must) requires detection plus reaction within 10 ms, and the frozen safe-state tree gives detection 5 ms (`PR/ppa-budget.md:236`).
- The image-pipeline signature runs once per frame, about 33 ms at 30 frames/s (`AR/architecture-spec.md:81`), and the CPU test library every 100 ms (`:85`).
- REQ-SAF-007 is allocated only to BLK-cnn-safety and BLK-safety-island. No document, ADR or risk reconciles the intervals.
- REQ-SAF-012 covers the whole ASIL B path but is allocated to BLK-cnn-safety only.
- The five unallocated rows (REQ-SAF-004 to 006, 015, 016) are metrics, qualification and work products carried by VP rows; I did not fail on those.

### Three weakest points of G3
1. **Numerics evidence (fails).** The product's three own networks have no INT8 accuracy evidence, and the only fallback was removed in the same gate.
2. **Safety fault-handling time (fails).** The mechanisms outside the CNN engine cannot meet the 10 ms requirement as written, and nobody has said so.
3. **Thin margins on stacked, unpinned constants (not failed).**
   - KPI-07 has 12.48 % margin and depends on the 0.45 derate, an unsourced 0.70 LPDDR4X efficiency with no sensitivity case (`AR/design-space.md:104`), and timing closure at 1.0 GHz.
   - The die estimate is 6.4 % under REQ-AREA-001 and holds only with the TPU-derived 568 µm² per MAC. At NVDLA's constant the cell area is 23.84 mm² (RUN-fc641868d7).
   - The die-area KPI was retired, which the contract allows (`docs/dev/phase2-contract.md:159`), but it removes the 10 % margin rule from that requirement.

## G4 verdict block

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
| G4-A4 microarch_valid | automated | pass | npu-gate check G4 | 84 sub-blocks, 149 ports, signed off |
| G4-A5 regmap_valid | automated | pass | npu-gate check G4 | 90 registers, signed off |
| G4-A6 clocks_valid | automated | pass | npu-gate check G4 | 13 clocks, 56 crossings |
| G4-A7 power_intent_valid | automated | pass | npu-gate check G4 | 3 domains |
| G4-A8 block_budget_valid | automated | pass | npu-gate check G4 | 56 rows |
| G4-A9 verification_planned | automated | pass | npu-gate check G4 | 55 items |
| G4-A10 dft_plan_valid | automated | pass | npu-gate check G4 | 10 items |
| G4-A11 pd_plan_valid | automated | pass | npu-gate check G4 | pilot die 0.3264 mm², production die 23.4 mm² |
| G4-A12 allocation_complete | automated | pass | npu-gate check G4 | |
| G4-A13 frozen_intact | automated | pass | npu-gate check G4 | |
| G4-A14 no_placeholders | automated | pass | npu-gate check G4 | |
| G4-H1 Features final | required | pass | MA/microarch-spec.md:9, 15-48; ADR-0007:29, 35 | Descriptor bit layout and vector-DSP firmware interface deferred to S6 by ADR. The pilot test access port of MA/dft-plan.md:18 has no sub-block |
| G4-H2 Ports frozen | required | fail | MA/microarch-spec.md:182-183, 233, 276-279; AR/architecture-spec.md:57, 68 | Memory control pins and the security AXI port missing; no compiler-engineer port review |
| G4-H3 Registers reviewed for firmware | required | fail | MA/register-map.md:79-84, 97-105, 119; MA/microarch-spec.md:71, 95, 193, 246 | CNN engine complete; other in-house blocks lack registers. regmap.py --check clean (90 registers, 13 files, no drift); npu-lint clean on the 13 RDL files; PeakRDL not installed (:113) |
| G4-H4 Clock, reset and CDC strategy | required | fail | MA/clock-reset.md:37, 39, 42, 73, 84, 98-99, 115; MA/microarch-spec.md:32, 60, 68, 73, 80, 82, 94, 237 | The 56 listed crossings fit their signals; rows and resets are missing |
| G4-H5 Power intent matches the power states | required | pass | MA/power-intent.md:16-18, 37-43; constraints/upf/top.upf:6-37 | upf_draft.py --check 3 domains, 0 errors; npu-lint clean on top.upf and pilot.upf. Standby-exit steps are not budgeted in S5 |
| G4-H6 Block budgets close | required | pass | MA/block-budget.md:23, 65, 95, 108 | All five roll-ups recomputed. Typical, idle and standby power trees are not re-split for the new always-on domain |
| G4-H7 Verification plan covers the design | required | fail | MA/verification-plan.md:21, 38, 59-60, 65-68; lib/npu_harness/designchecks.py:1134-1139 | S6 rows on pilot-judged blocks test production properties; contradictory detection times |
| G4-H8 DFT plan fits the pilot | required | pass | MA/dft-plan.md:17-20, 28 | Partial scan at >= 90 % with the area reason; shared-pin test access port |
| G4-H9 PD plan fits the tile | required, tile fit | pass | MA/pd-plan.md:15-22, 32 | 171,879 of 179,520 µm² at 55 %: 4.3 % headroom |
| G4-H10 Change control configured | required | pass | config/gates.toml:231 | User acceptance is the main session's to ask |
| G4-H11 Evidence tags | required | pass | npu-trace evidence (0 of 38 lines untagged) | |
| G4-H12 Risks updated | advisory | pass | docs/program/risk-register.md:49-51 | RISK-023 to RISK-025 |
| G4-H13 Safety in the micro-architecture | required, automotive | pass | MA/microarch-spec.md:16, 34-40, 50, 61, 64, 71, 100; MA/verification-plan.md:27-30, 65-69 | Memory self-test of the shared SRAM and the island memory (MA/dft-plan.md:23) has no sub-block. The detection-time conflict is scored under G4-H7 |
SPOT CHECKS: MA/block-budget.md:44 5.143 mm² [S2] [A2] → resolved (8192 x 568 µm² + 0.29 + 0.2); MA/block-budget.md:78 271 mW [A7] → resolved (150 + 80 + 41); MA/pd-plan.md:24 23.4 mm² [A3] → resolved, arithmetic checked; MA/clock-reset.md:20 clk_ddr 400 MHz [S1] [A2] → resolved; MA/verification-plan.md:73 489 MHz [S2] → resolved (4.0 T ÷ (4096 x 2)); MA/dft-plan.md:19 864 buffer bits [S2] → resolved (12 x 72); MA/microarch-spec.md:43 16 banks of 122 KiB [S2] → resolved, agrees with MA/register-map.md:63; MA/register-map.md:56 reset 0x7A120 [A3] → value resolves (500,000), but [A3] at :133 calls 500 ms "longer than the 500 ms cold boot", which is equal, not longer.
NOTES (for --notes, one paragraph, under 600 characters): Pre-review: G3 is not passed. 14/14 checks green; power intent, budgets, DFT and PD plans pass, and the pilot slice is consistent. Fail G4-H2: LPDDR4X control pins and the security AXI port are missing, no compiler-engineer port review. Fail G4-H3: no registers for pads, image pipeline, PLLs or the island's error aggregator. Fail G4-H4: reset table and return-path crossings incomplete. Fail G4-H7: VP-040 and VP-041 (S6) need production properties from pilot-judged blocks; VP-019 conflicts with VP-046, 047, 049.
```

### Why the four G4 items fail

**G4-H2 Ports frozen.**
- The LPDDR4X port list has only 32 data and 6 command pins (`MA/microarch-spec.md:182-183`). Clock, clock-enable, chip-select, strobe, mask and reset pins are absent; the checklist names memory control pins explicitly.
- `AR/architecture-spec.md:57` and `:68` give BLK-security an AXI port on the crossbar. The micro-architecture gives it only a 32-bit APB port (`MA/microarch-spec.md:233`) and the crossbar three AXI subordinates (`:49`).
- There is no port or register by which the application CPUs deliver their result hashes to the safety island (`MA/microarch-spec.md:71`).
- The sign-off table has rtl-designer and chief-architect rows only (`:276-279`); the compiler engineer's review of firmware-facing ports is not recorded.

**G4-H3 Registers reviewed for firmware.** The compiler engineer's note covers the CNN engine only (`MA/register-map.md:119`), and that part is complete. Missing elsewhere:
- BLK-io-ring has a `pad_cfg` port and a "pad configuration registers" sub-block (`MA/microarch-spec.md:95`, `:246`) but no register rows.
- BLK-isp's port is described as "Pipeline, pattern and signature registers" (`:193`), but only the safety registers exist (`MA/register-map.md:79-84`).
- No PLL registers for BLK-sys-ctrl (`:97-105`), and none for the island's error aggregator.
- None of these are in the third-party list at `MA/register-map.md:13`.
- The descriptor layout that `AR/isa.md:12` places in S5 does not exist.

**G4-H4 Clock, reset and CDC.**
- `rst_sys_n` lists three blocks (`MA/clock-reset.md:39`), but seven other blocks have sub-blocks on clk_sys (`MA/microarch-spec.md:32, 60, 68, 73, 80, 82, 94`). BLK-noc's clk_cnn and clk_per sub-blocks (`:51-52`) have no reset in those domains.
- The document's own rule (`MA/clock-reset.md:115`) gives a data-carrying return path its own row. Rows are missing for CPU read data, island read data, Ethernet transmit and the flash command path (`:73`, `:84`, `:98-99` are one-directional).
- The asynchronous `pmic_wake` pin (`MA/microarch-spec.md:237`) has no synchroniser row, and the RGMII receive clock is not in the Clock table.

**G4-H7 Verification plan.**
- G5 requires a `Pass` test for every S6 row on a judged block (`lib/npu_harness/designchecks.py:1134-1139`). The judged blocks here are BLK-pilot-io, BLK-cnn-array, BLK-cnn-safety and BLK-sram.
- The only S6 rows on them are VP-040 (32-bit accumulation, `MA/verification-plan.md:59`) and VP-041 (2 MB of SRAM in the memory map, `:60`). The pilot has 24-bit accumulators and 96 bytes, so it cannot show either.
- The pilot's own tests (VP-002 at `:21`, VP-030 at `:49`) are staged S7.
- VP-019 demands detection plus reaction within 10 ms for every fault class (`:38`), while VP-046 and VP-047 accept "within one frame" and VP-049 a 100 ms period (`:65-68`).

### Three weakest points of G4
1. **Verification plan staging and contradictory safety goals (fails).** As frozen, G5 could only go green with a test claiming production properties on the pilot, or with a change order.
2. **Port list and register map are complete for the engine and pilot but not for the rest of the SoC (fails).** S6 would have to invent pins and registers that G4 claims to freeze.
3. **Reset and crossing tables are incomplete against the document's own rules (fails).** The 56 listed crossings are sound; the unlisted ones get no formal property under VP-013.

Also thin: pilot area headroom is 4.3 % and pilot power headroom is zero (`MA/block-budget.md:23`, `:35`).

## Can G4 stand without G3?
No, for three separate reasons.
- **Tooling:** `npu-gate check G4` warns that G4 cannot be recorded until G3 is passed.
- **Its own evidence:** G4 fails four required items that do not depend on G3.
- **Knock-on from G3:** closing G3-H18 will change the S5 verification rows and probably the island's gating of list publication. Closing G3-H10 leaves S5 alone unless the evaluation forces a higher-precision path.

The pilot slice itself (four MAC lanes, lockstep shadow, ECC buffers, stream interface, one clock, one domain) is consistent across both gates and is untouched by every failing item except the VP staging and the missing test-access sub-block.

## Likely G5 blocker for this tile
I read only the start of this check, so treat it as a strong suspicion. `lib/npu_harness/designchecks.py:1143-1160` collects every Numerics op named by the ISA rows of an implemented judged block. For BLK-cnn-array that is `AR/isa.md:25-26`: convolution, the pilot convolution, requantize, ReLU, SiLU, sigmoid and GEMM. The pilot executes only the pilot layer, so `golden_compared` would ask its simulation for vector files of operations the tile does not implement. `AR/isa.md` freezes at G3, so this is worth settling before either gate is recorded.

## Smaller items to fix before any record
- ADR-0006, ADR-0007 and ADR-0008 are `Proposed` and each defers acceptance to the user, including the decision that REQ-NUM-006 is not met (ADR-0007:29).
- `npu-source check` is green but prints 15 notes: pinned files without a `published` date, fetched on 2026-12-16 and 2026-12-17, after as_of.
- `perf/arch.toml:16` still names the stale RUN-376a8c24c0 in a comment and would be frozen with it.
- `npu-trace validate` reports one warning in a frozen S3 file: `PR/target-spec-sheet.md:24` cites an undefined SPEC-517.
- S5 documents were written while the state is still S4 with G3 open.

I recorded nothing and suggest no waiver or change order; those are the user's call.
