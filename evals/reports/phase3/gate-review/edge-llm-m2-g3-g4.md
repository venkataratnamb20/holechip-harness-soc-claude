# edge-llm-m2: independent review of G3 and G4 (2026-12-18)

Review mode, read-only, by a fresh-context gate reviewer. Neither gate was recorded.

# Gate review: edge-llm-m2, G3 then G4 (review mode)

Both gates fail on human-judgement items; every automated check passes (G3 19/19, G4 14/14). G3 fails on the accuracy evidence (G3-H10). G4 is a pre-review because G3 is not passed, and it fails on its own evidence too (G4-H2 and G4-H3, one root cause).

Nothing was written, recorded or approved. The delegation prompt held no authors' reasoning. No fact below comes from memory. I read `quality/` only after forming my view; it does not mention either failing finding.

Paths are relative to `/home/claude/holechip-harness-soc-claude/examples/edge-llm-m2` unless absolute. `arch/` = `docs/architecture-and-plan/architecture/`, `uarch/` = `docs/architecture-and-plan/micro-architecture/`, `req/` = `docs/product-research/requirements/`.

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
| G3-A4 sota_survey_valid | automated | pass | npu-gate check G3 | warning: 10 REF rows rest only on unpinned URLs |
| G3-A5 selection_valid | automated | pass | npu-gate check G3 | CAND-02 at DP-02 |
| G3-A6 workload_analysis_valid | automated | pass | npu-gate check G3 | 128 rows, 10 workloads |
| G3-A7 roofline_valid | automated | pass | npu-gate check G3 | |
| G3-A8 design_space_valid | automated | pass | npu-gate check G3 | 4 points |
| G3-A9 kpis_met | automated | pass | npu-gate check G3 | 14 KPIs, margin >= 10 %, 1 exact |
| G3-A10 numerics_valid | automated | pass | npu-gate check G3 | 19 rows, RUN-6803e23f42 |
| G3-A11 golden_model_verified | automated | pass | npu-gate check G3 | 21 functions |
| G3-A12 isa_valid | automated | pass | npu-gate check G3 | 24 instructions |
| G3-A13 arch_spec_valid | automated | pass | npu-gate check G3 | 7 blocks |
| G3-A14 perf_runs_intact | automated | pass | npu-gate check G3; npu-perf check | 5 cited runs fresh |
| G3-A15 allocation_complete | automated | pass | npu-gate check G3 | 64 requirements |
| G3-A16 frozen_intact | automated | pass | npu-gate check G3 | 25 hashed |
| G3-A17 no_placeholders | automated | pass | npu-gate check G3 | |
| G3-A18 isa_numerics_mapped | automated | pass | npu-gate check G3 | 10 data-transforming |
| G3-A19 golden_coverage | automated | pass | npu-gate check G3 | softmax 4034, gemm 8192 |
| G3-H1 State of the art covered | required | pass | arch/sota-survey.md:20-34, :91-101 | 15 references across open-source, research and commercial; six of seven S2 competitors have REF rows, Hailo-8 folded into Hailo-10H |
| G3-H2 Sources pinned and dated | required | pass | arch/sota-survey.md:12, :116-145; npu-source check | No source is dated after 2026-12-14. Findings: both bases of CAND-02 (REF-hsa-edge-llm, REF-flightllm) are unpinned; 15 of 16 pinned sources have no `published` date and were fetched on 12-16/17 with no S4 as-of date recorded |
| G3-H3 Candidates genuinely different | required | pass | arch/architecture-selection.md:19-21; arch/design-space.md:46-49, :55 | Three organisations in one sweep run; weak: DP-01 and DP-02 are identical in every modelled quantity |
| G3-H4 Criteria reflect SRS priorities | required | pass | arch/architecture-selection.md:27-35, :49-59 | Totals recomputed (7.40, 7.95, 6.75); Must criteria carry 0.90; weak: the 0.55 lead rests only on criteria 4 and 9, which no run scores |
| G3-H5 Selection ADR | required | pass | docs/decisions/ADR-0005-architecture-selection-hybrid-array.md:3, :17-18, :24, :32-33 | Options, runner-up reason and revisit trigger present; status still Proposed |
| G3-H6 Dataflow and sizing justified | required | pass | arch/workload-analysis.md:152-155; arch/design-space.md:58, :81 | Decode sized by bandwidth and bytes per token; the hybrid GEMV mode has no modelled benefit, and the SRAM split is copied from S3 |
| G3-H7 Fits the S3 budget | required | pass | arch/design-space.md:14-18, :47; req/ppa-budget.md:171-172 | Roots hold: 15.33 of 18 mm², 4.003 of 4.5 W, 1.918 of 2.7 W. No ADR says the S3 MAC-array leaf (0.5 mm²) is superseded by 1.69 mm² of cells |
| G3-H8 Tile fit | required, tile fit | pass | arch/architecture-spec.md:14; arch/architecture-selection.md:55 | 8x2 kept; no new S4 pilot area estimate although the pilot softmax and engine set grew |
| G3-H9 KPI margins credible | required | pass | arch/performance-model.md:17-30; arch/design-space.md:27-36, :92-103; perf/arch.toml:21-30 | KPI-03, -04, -08 and DP-02 area recomputed by hand; supply plane through 0.85; passes at the pessimistic corner. LLM prefill activation spill is not modelled |
| G3-H10 Numerics accuracy | required | fail | arch/numerics.md:11-15, :60-61; docs/decisions/ADR-0002-numerics-w4a8-and-int8.md:11; req/srs.md:99-100 | The cited SpinQuant result uses per-token dynamic activation scales; the chosen formats are static requantisation, integer INT8 nonlinear operators and UINT8 group scales, unmeasured, with 0.5 MMLU points of margin |
| G3-H11 Golden-model coverage | required | pass | arch/isa.md:19-44; model/vectors/manifest.toml; npu-perf show RUN-6803e23f42 | 21 hashes match; five softmax vectors recomputed bit-exact. No WL-18 layer-level reference for P.RUN; INT16 logits have no Numerics row |
| G3-H12 ISA vs compiler needs | required | pass | arch/isa.md:48-65, :84 | Every operator maps or has a costed fallback. Findings: no per-operand widths; INT16 logits (isa.md:86) vs INT8 requantise (numerics.md:28); "host sleeps" (isa.md:11) vs host sampling per token (isa.md:64) |
| G3-H13 Accountable sign-off | required | pass | arch/architecture-spec.md:92; ADR-0005:3-5 | Dated chief-architect review row |
| G3-H14 Change control configured | required | pass | /home/claude/holechip-harness-soc-claude/config/gates.toml:195 | User acceptance is the main session's question |
| G3-H15 Evidence tags | required | pass | npu-trace evidence arch/ (135 numeric lines, 0 untagged); npu-perf check | |
| G3-H16 Risks updated | advisory | pass | docs/program/risk-register.md:41-49 | RISK-019 covers only the group-scale encoding, not static INT8 activations |
| G3-H17 Security allocation | advisory | pass | arch/architecture-spec.md:43 | REQ-SEC-001 and -002 on BLK-ctrl |
| G3-H18 Safety mechanisms | required, automotive | n/a | npu-state show | automotive off |
| G3-H19 Partition vs power states | required | pass | arch/architecture-spec.md:66-78; req/power-states.md:15-16 | Every function sits on a block powered in its states; row 74 calls the D3hot wake "FW" though the core's PLL reference stops in L1.2 and `pwr_mgr` on clk_osc does it |
SPOT CHECKS:
- arch/sota-survey.md:21 Gemmini 16x16, 256/64 KiB [S2] → resolved (docs/research/sources/gemmini-configs.txt:39-47)
- arch/sota-survey.md:22 NVDLA 8x8 atomics, CBUF 32x8x512 [S5] → resolved (nvdla-nv-small-spec.txt:20-26)
- arch/sota-survey.md:23 VTA buffers [S7] → resolved (vta-config.txt)
- arch/sota-survey.md:47 T-MAC 20 and 48 tokens/s [S25] → resolved (tmac-readme.txt)
- arch/workload-analysis.md:11 Llama 3.2 shapes [S1] → resolved (llama-stack-sku-list.txt:294-330); FFN 8192 recomputed
- arch/sota-survey.md:26 REF-hsa-edge-llm [S13] → partly resolved: arxiv.org/abs/2507.09010 exists with matching title, authors and 2025-07-11 date; 256 PEs, 500 MHz, 0.636 mm² not checkable from the abstract
- arch/sota-survey.md:25 REF-flightllm [S12] → partly resolved: arxiv.org/abs/2401.03868 confirms U280, VHK158, sparse DSP chain, always-on-chip decode; the 65.9 % used in the pessimistic corner is not checkable from the abstract
- arch/performance-model.md:18 KPI-03 12.19 → resolved (23.87 GB/s ÷ 1958 MB; RUN-f13de004ab)
- arch/performance-model.md:23 KPI-08 1.918 W → resolved (recomputed from perf/arch.toml constants)
- arch/numerics.md:53 worst case 2,139,095,040 → resolved (first vector of model/vectors/gemm_w4a8_grouped.jsonl)
NOTES (for --notes, one paragraph, under 600 characters): 19/19 checks pass; KPI, area, selection totals and golden vectors recompute. Fail on G3-H10: accuracy rests on Meta's SpinQuant result with per-token dynamic activation scales (ADR-0002:11), but numerics.md:11-15 fixes static INT8 requantisation, integer nonlinear engines and UINT8 group scales, unmeasured (numerics.md:61), with 0.5 MMLU points of margin (srs.md:99-100). Advised: CAND-01 and CAND-02 identical in the model; prefill activation spill unmodelled; 10 REF rows unpinned; ADR-0005 and ADR-0006 still Proposed.
```

### Three weakest points, G3

1. **Accuracy is asserted, not shown (the failing item).**
   - Meta's quantised release quantises only linear-layer inputs, per token and dynamically, in an otherwise float pipeline (`docs/product-research/concept/workload-catalogue.md:74`).
   - This design uses static per-column requantisation, an INT8 residual stream, integer softmax, RMSNorm and SiLU, an INT8 KV cache and re-encoded UINT8 group scales. No ISA command computes a per-token range.
   - The requirement leaves 0.5 MMLU points (62 against 61.5, and 47.3 against 46.8).
   - Closing it needs one of: a measured evaluation on a fast bit-equivalent model, a cited result for a static integer pipeline, or dynamic activation scaling added to the numerics, ISA and golden model.
   - If accuracy misses after the freeze, the fix reaches number formats, the INT32 accumulator (no headroom at K = 8,192) and the golden model, all under ECO.

2. **The selection separates CAND-02 from CAND-01 only by how their reference lists are scored.**
   - The model gives the two identical throughput, power and area (`arch/design-space.md:55`).
   - CAND-01 is defined with the same nonlinear units, yet scores 6 against 9 on criterion 4 because its references lack softmax.
   - With criterion 4 equalised the lead is 0.10 (`arch/architecture-selection.md:59`).
   - Decode is DRAM-bound at about 24 bytes per cycle, so the hybrid GEMV mode buys no modelled benefit and carries RISK-018.

3. **The model and the contract have unexamined gaps.**
   - "Activations stay on chip" (`arch/workload-analysis.md:13`) cannot hold in prefill: a 1024-token residual tensor is 3.1 MB against 1,536 KiB of tile SRAM. My estimate is about 1.6 GB of extra DRAM traffic on WL-02, which lowers the KPI-09 margin from 19.9 % to roughly 16 to 17 % (still a pass) and takes the pessimistic corner above its 4.5 W reserve line.
   - The golden model has no layer-level WL-18 reference for P.RUN, although REQ-PERF-014 compares the pilot against it.
   - INT16 logits have no Numerics row, and descriptor operand widths are not defined.

## G4 verdict block

```text
GATE: G4
MODE: review
VERDICT: fail
AUTOMATED: 14/14 — failing: none (warning: G4 cannot be recorded as passed or waived until G3 is passed)
ITEMS:
| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G4-A1 artifacts_exist | automated | pass | npu-gate check G4 | 10 artifacts |
| G4-A2 state_valid | automated | pass | npu-gate check G4 | G3 record absent, hence pre-review |
| G4-A3 docs_versioned | automated | pass | npu-gate check G4 | 9 documents |
| G4-A4 microarch_valid | automated | pass | npu-gate check G4 | 36 sub-blocks, 115 ports, signed off |
| G4-A5 regmap_valid | automated | pass | npu-gate check G4 | 60 registers, signed off |
| G4-A6 clocks_valid | automated | pass | npu-gate check G4 | 7 clocks, 16 crossings |
| G4-A7 power_intent_valid | automated | pass | npu-gate check G4 | 3 domains |
| G4-A8 block_budget_valid | automated | pass | npu-gate check G4 | 38 rows |
| G4-A9 verification_planned | automated | pass | npu-gate check G4 | 55 items |
| G4-A10 dft_plan_valid | automated | pass | npu-gate check G4 | 11 items |
| G4-A11 pd_plan_valid | automated | pass | npu-gate check G4 | pilot die 0.3111 mm², production 16 mm² |
| G4-A12 allocation_complete | automated | pass | npu-gate check G4; npu-trace allocation | no gaps listed |
| G4-A13 frozen_intact | automated | pass | npu-gate check G4 | 25 hashed |
| G4-A14 no_placeholders | automated | pass | npu-gate check G4 | |
| G4-H1 Features final | required | pass | uarch/microarch-spec.md:18-53; arch/architecture-spec.md:37-43 | Every block function has a sub-block. Not specified: the pilot P.RUN layer sequence, the multi-nibble count and address protocol, the pilot requantiser and its constants |
| G4-H2 Ports frozen | required | fail | uarch/microarch-spec.md:43, :125-136, :152; arch/isa.md:37 | TOKEN.OUT runs on BLK-host-if, but no descriptor or request port reaches it: `chain_out` goes only to BLK-dma. Also no DMA-error or MAC-count wire into BLK-ctrl |
| G4-H3 Registers reviewed for firmware | required | fail | uarch/register-map.md:38-41, :77-79, :96 | Same cause: BLK-host-if has only LINK_STATUS, MSI_CTRL and ASPM_CTRL, so firmware cannot launch the write to the host completion ring. `regmap.py --check` is clean (60 registers, 7 RDL files); npu-lint clean |
| G4-H4 Clock, reset and CDC | required | pass | uarch/clock-reset.md:26-33, :35, :41-56, :69-73 | Synchronisers fit their signals; release order stated per domain |
| G4-H5 Power intent vs power states | required | pass | uarch/power-intent.md:17-19, :28-29; constraints/upf/top.upf | `upf_draft.py --check` 3 domains, 0 errors; npu-lint clean. PLL relock times are not itemised in the 20 ms exit, though slack exists |
| G4-H6 Block budgets close | required | pass | uarch/block-budget.md:45-51, :62-68, :79-85, :123-124 | Leaves recomputed to 4,003 and 1,918 mW. The S3 idle (400 mW) and standby (150 mW) roots have no block split |
| G4-H7 Verification plan covers the design | required | pass | uarch/verification-plan.md:24-78; npu-trace allocation | Every block and Must requirement has a row with a measurable goal. VP-028 (line 51) is not executable as written; see weakest points |
| G4-H8 DFT plan fits the pilot | required | pass | uarch/dft-plan.md:21-31 | Scan through shared pins after an unlock; no TAP on the pilot, with the reason. Line 36 names `pin_if`; the sub-block is `pin_port_pilot` |
| G4-H9 PD plan fits the tile | required, tile fit | pass | uarch/pd-plan.md:14-23, :36-38 | 0.1265 of 0.1556 mm² usable at 50 %; tile size checked against tt-sky130-tile-sizes.txt:13 |
| G4-H10 Change control configured | required | pass | /home/claude/holechip-harness-soc-claude/config/gates.toml:231 | User acceptance is the main session's question |
| G4-H11 Evidence tags | required | pass | npu-trace evidence uarch/ (48 numeric lines, 0 untagged) | |
| G4-H12 Risks updated | advisory | pass | docs/program/risk-register.md:46-52 | RISK-024 says eight clocks and over twenty crossings; the plan has seven and sixteen |
| G4-H13 Safety in the micro-architecture | required, automotive | n/a | npu-state show | automotive off |
SPOT CHECKS:
- uarch/block-budget.md:123 [A9] 2.364 W array, 4,003 mW total → resolved (recomputed; RUN-3055ae71f6)
- uarch/block-budget.md:124 [A10] 1,918 mW → resolved (recomputed)
- uarch/block-budget.md:17 16516 µm² = 4,400 x 3.7536 [S2] → resolved (sky130-hd-nand2-1.txt area 3.7536)
- uarch/block-budget.md:117 3,072 x 15.0144 = 46,124 µm² [S2] → resolved (sky130-hd-dlxtp-1.txt)
- uarch/pd-plan.md:14 0.3111 mm² [S1] → resolved (1378.16 x 225.76, tt-sky130-tile-sizes.txt:13)
- uarch/register-map.md:45 THERM_STEP reset 0x303E8 → resolved (1,000 µs, 3 °C); :69 ROPE_CFG 0x100080 → resolved (head 128, 4,096 positions)
- uarch/pd-plan.md:44 16.0 x 0.72 = 11.52 ≥ 11.101 mm² [A3] → resolved
NOTES (for --notes, one paragraph, under 600 characters): Pre-review: G3 is not passed. 14/14 checks pass; regmap, UPF and lint checks clean. Fail on G4-H2 and G4-H3, one cause: TOKEN.OUT (isa.md:37, BLK-host-if) has no descriptor or request port into BLK-host-if (microarch-spec.md:125-136) and no transfer registers (register-map.md:77-79), so results cannot reach the host completion ring. Advised: VP-028 cannot run MMLU on the pure-Python golden model as written; pilot P.RUN sequence, nibble protocol and requantiser unspecified; idle and standby roots have no block split.
```

### Three weakest points, G4

1. **TOKEN.OUT has no path (the failing items).**
   - The command returns every token's logits and completion record, yet nothing carries its source, length and host address to BLK-host-if.
   - The fix is small: a transfer register set on BLK-host-if, or a descriptor port from BLK-dma or BLK-ctrl.
   - It belongs in the port list and register map before they freeze. The compiler engineer's sign-off (`uarch/register-map.md:96`) covers issuing commands, not executing this one.

2. **Several verification rows cannot run as written.**
   - VP-028 closes two Must accuracy requirements by MMLU "through the golden model", which is standard-library Python; a 3B model over thousands of prompts is out of reach without a fast bit-equivalent implementation the plan does not name.
   - VP-014 asks an FPGA for at least 20 GB/s of LPDDR4X reads.
   - VP-052 needs an emulator at S7 in an open-tool flow.
   - No row tests the pilot's nonlinear units or an end-to-end WL-18 run at RTL; the first end-to-end row is gate level at S9 (VP-017).
   - Only VP-020, VP-042 and VP-051 carry Stage S6, so G5's S6-row test will ask little.

3. **The pilot, the thing S6 builds, is thinly specified and its area is top-down.**
   - P.RUN's operation order, the storage map behind P.READ, the nibble protocol and the requantiser constants are left to S6.
   - The BLK-sram pilot leaf allows about 1,000 NAND2 equivalents for write decoders and read multiplexers (`uarch/block-budget.md:117`). My estimate for a 384-byte, 8-bit read multiplexer alone is about 23,000 to 35,000 µm², which would consume most of the 29,100 µm² headroom at 50 % utilisation.
   - The idle and standby power roots have no block split, and S4's own hot-leakage factor (`arch/design-space.md:96`) sits uneasily with the 120 mW leakage leaf of the 400 mW idle root.

## Could G4 stand without G3?

No. The CLI refuses to record G4 until G3 passes. Closing G3-H10 will probably change activation formats, the requantiser, the nonlinear engines or the ISA, which the S5 sub-blocks, the register map and VP-028 are written against. The clock and reset plan, power intent and UPF, DFT plan and PD plan do not depend on it and should survive a re-review.

## For the main session

- State shows stage S4 with no active stage, yet all S5 documents exist; they were written before G3.
- ADR-0005 and ADR-0006 (G3) and ADR-0007 and ADR-0008 (G4) are still `Proposed`. REQ-PROC-002's acceptance is "node ADR accepted at G3".
- `perf/runs/` holds five stale, uncited runs that a G3 pass would freeze. A `.hypothesis/` folder sits in the project root.
- Beyond the role's listed commands I made two read-only fetches of arXiv abstract pages to check the unpinned key references, and ran golden functions in memory to recompute vectors. Neither wrote files or sent project data.
