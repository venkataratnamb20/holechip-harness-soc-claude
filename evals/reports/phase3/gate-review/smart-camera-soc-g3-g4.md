# smart-camera-soc: independent review of G3 and G4 (2026-12-18)

Review mode, read-only, by a fresh-context gate reviewer. Neither gate was recorded.

Both gates fail in review mode: G3 on three required human items, G4 on five. All automated checks are green (G3 19/19, G4 14/14). G4 cannot stand without G3, and it also fails on its own evidence.

I wrote nothing and recorded nothing. I did not open `evals/reports/` or the `quality/` review notes before judging; afterwards one keyword grep of `quality/` showed none of the blocking findings below is listed there. The delegation prompt contained no authors' reasoning to discard. Paths are relative to `/home/claude/holechip-harness-soc-claude/examples/smart-camera-soc` unless they start with `config/` (plugin root).

## G3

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
| G3-A4 sota_survey_valid | automated | pass | npu-gate check G3 | warning: 5 REF rows rest only on unpinned URLs |
| G3-A5 selection_valid | automated | pass | npu-gate check G3 | CAND-02 at DP-02 |
| G3-A6 workload_analysis_valid | automated | pass | npu-gate check G3 | |
| G3-A7 roofline_valid | automated | pass | npu-gate check G3 | |
| G3-A8 design_space_valid | automated | pass | npu-gate check G3 | DP-02 selected, pilot DP-07 |
| G3-A9 kpis_met | automated | pass | npu-gate check G3 | 6 KPIs, margin >= 10 % |
| G3-A10 numerics_valid | automated | pass | npu-gate check G3 | |
| G3-A11 golden_model_verified | automated | pass | npu-gate check G3 | RUN-05fb406876 fresh |
| G3-A12 isa_valid | automated | pass | npu-gate check G3 | |
| G3-A13 arch_spec_valid | automated | pass | npu-gate check G3 | |
| G3-A14 perf_runs_intact | automated | pass | npu-gate check G3; npu-perf check | 9 cited runs fresh |
| G3-A15 allocation_complete | automated | pass | npu-gate check G3 | 72 requirements |
| G3-A16 frozen_intact | automated | pass | npu-gate check G3 | 25 hashed |
| G3-A17 no_placeholders | automated | pass | npu-gate check G3 | |
| G3-A18 isa_numerics_mapped | automated | pass | npu-gate check G3 | |
| G3-A19 golden_coverage | automated | pass | npu-gate check G3 | conv 4608, gemm 2048, softmax 400 |
| G3-H1 State of the art covered | required | pass | docs/architecture-and-plan/architecture/sota-survey.md:20-29, :76-84 | Open-source, research and commercial rows; 2 of 9 competitors as REF rows, 7 named gaps. Survey is NPU-only for an SoC: no ISP, encoder, CPU or PHY IP surveyed |
| G3-H2 Sources pinned and dated | required | pass | sota-survey.md:13, :110, :117; npu-source check | 6 pinned and unchanged; the rest are stable URLs read through a web reader. Undated repository files accessed after as_of are covered by [A2]. REF-ti-am62a is High on unpinned vendor pages |
| G3-H3 Candidates genuinely different | required | pass | architecture-selection.md:21-24 | Four organisations in one sweep (RUN-e15112b943). CAND-01 and CAND-03 lack a non-GEMM unit, which the survey had already ruled out (sota-survey.md:69) |
| G3-H4 Criteria reflect the SRS priorities | required | pass | architecture-selection.md:30-36, :59 | Recomputed: CAND-02 8.00, CAND-04 7.85 (also 4.45, 4.50). Must criteria carry most weight. No stated mapping from modelled value to score; one point on a 0.15-weight criterion ties the top two |
| G3-H5 Selection ADR | required | pass | docs/decisions/ADR-0006-npu-architecture-cand-02.md:17-31 | Runner-up, reasons, consequences, sweep cited; status still Proposed |
| G3-H6 Dataflow and sizing justified | required | pass | design-space.md:60; performance-model.md:41, :51 | Array shape from the mapping run; pipeline treated as DRAM-bound. Buffer size inherited from S3, not derived |
| G3-H7 Fits the S3 budget | required | pass | performance-model.md:40; ADR-0009; ADR-0010 | 0.875 W under the root less margin; DRAM leaf and NPU logic leaf overruns recorded |
| G3-H8 Tile fit | required, tile fit | pass | design-space.md:59 | 0.2248 mm² of cells against 0.25048 mm² usable (RUN-9ecae4f30e) |
| G3-H9 KPI margins credible | required | pass | performance-model.md:21-26, :40; perf/arch.toml:80; perf/arch-pilot.toml:16, :18 | KPI-01 and KPI-05 re-read against RUN-45f2714edb and recomputed by hand. Three tags in perf/ point at the wrong design-space assumption; DP-01's 0.45 pJ has no basis there |
| G3-H10 Numerics accuracy | required | fail | numerics.md:60-62; ADR-0004-npu-number-formats.md:29 | No cited or measured result for WL-04; WL-02 rests on one competitor figure, 97.4 % against a 97 % Must; the S4 study ADR-0004 promised is deferred |
| G3-H11 Golden-model coverage | required | fail | model/npu_golden/conv.py:143, :328, :368; gemm.py:86; numerics.md:22-40 | No bias term in any convolution, GEMM, layer or requantise function; "bias" occurs nowhere in model/ |
| G3-H12 ISA reviewed against compiler needs | required | fail | isa.md:26-28, :33, :46-64, :63 | Descriptor has no bias operand; vector-unit microcode has no format and no load path; HDR count is 16 bits against JOB_LEN[19:0] |
| G3-H13 Accountable sign-off | required | pass | architecture-spec.md:9; architecture-selection.md:7 | Dated chief-architect review lines; role played by the agent |
| G3-H14 Change control configured | required | pass | config/gates.toml:195 | |
| G3-H15 Evidence tags | required | pass | npu-trace evidence docs/architecture-and-plan/architecture; npu-perf check | 132 numeric lines, 0 untagged |
| G3-H16 Risks updated | advisory | pass | docs/program/risk-register.md:43-49 | RISK-017 to RISK-023 |
| G3-H17 Security allocation | advisory | pass | architecture-spec.md:60, :63 | REQ-SEC-001 to -006 on BLK-sec and BLK-dbg |
| G3-H18 Safety mechanisms | required, automotive | not applicable | npu-state show | automotive off |
| G3-H19 Partition consistent with the power states | required | pass | architecture-spec.md:88-112, :128 | WL-07 cannot run before leaving Standby; stated openly |
SPOT CHECKS: design-space.md:19 230 µm² per MAC [A1] → resolved (:91; 650 x 0.25 / 0.70 = 232); design-space.md:19 120 pJ per byte [S8][A5] → resolved (:85, :95; 103.8 and 108.9 recomputed), source unpinned; sota-survey.md:20 128 KiB buffer [S1] → resolved against the pinned nv_small.spec; performance-model.md:40 0.231 W [A2] → resolved (1,925 MB x 120 pJ); numerics.md:51 27 and 28 bits [S3][A4] → resolved, recomputed; workload-analysis.md:88 1,925 MB [A7] → resolved (seven masters sum); design-space.md:97 8.7 GOP [S9][A7] → not resolved (marked "recalled", no source)
NOTES (for --notes, one paragraph, under 600 characters): 19/19 checks pass; survey, selection, ADR, budget fit and KPIs hold (totals recomputed 8.00 and 7.85). Fail on G3-H11 and G3-H12: no bias add in the golden model (model/npu_golden/conv.py:143, :328), the Numerics table or the descriptor format (isa.md:46-64); vector-unit microcode has no format or load path (isa.md:33). Fail on G3-H10: no accuracy evidence for WL-04, and the S4 study of ADR-0004:29 is deferred (numerics.md:62). Advised: fix three stale tags in perf/ before the freeze.
```

**Three weakest points, G3**

1. **No bias anywhere in the datapath (blocking).** Every Must network has a per-channel bias after batch-norm folding, and the ONNX Conv that REQ-SW-001 must import carries one. The golden functions take only inputs, weights, multipliers and shifts; the POST descriptor carries "per-channel multiplier and shift table" only. Freezing `model/**` and descriptor format 2.0 now makes the fix an ECO.
2. **Accuracy rests on one competitor number.** REQ-NUM-003 (Must) covers WL-02 and WL-04. The only evidence is Hailo's 97.4 % on YOLO11n (BM-02, Medium confidence) against a 97 % floor. numerics.md:12 uses symmetric zero-point-0 activations but calls this the scheme of [S7] (numerics.md:61). That reading of [S7] is from my own knowledge, not checked here: the paper describes asymmetric quantisation.
3. **The selection is within scoring noise.** CAND-02 leads by 0.15, and the document's own check gives a tie or a flip for a 0.05 weight move (architecture-selection.md:59). The deciding power gap is 0.5 against 0.7 pJ per operation, both Low-confidence estimates (design-space.md:94, :102). The low corner scales that override proportionally (design-space.md:104), which widens the gap. KPI-05's 12.5 % falls to 0.18 % at that corner, and 455 of its 875 mW are S3 budget leaves, not model output.

Smaller G3 items:
- The S3 open item "choose D-PHY, DDR3L PHY and USB PHY suppliers, due G3" is neither closed nor re-dated (docs/product-research/requirements/interfaces.md:71).
- ADR-0010:49 cites a plugin `evals/` file as a source.
- From my own knowledge, not verified here: the Rockchip NPU may have a public NVDLA lineage that would close the gap claimed at sota-survey.md:80.

## G4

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
| G4-A4 microarch_valid | automated | pass | npu-gate check G4 | 18 blocks, 73 sub-blocks, 214 ports |
| G4-A5 regmap_valid | automated | pass | npu-gate check G4 | 138 registers |
| G4-A6 clocks_valid | automated | pass | npu-gate check G4 | 15 clocks, 45 crossings |
| G4-A7 power_intent_valid | automated | pass | npu-gate check G4 | 5 domains |
| G4-A8 block_budget_valid | automated | pass | npu-gate check G4 | 60 rows |
| G4-A9 verification_planned | automated | pass | npu-gate check G4 | 44 items |
| G4-A10 dft_plan_valid | automated | pass | npu-gate check G4 | 9 items |
| G4-A11 pd_plan_valid | automated | pass | npu-gate check G4 | die 0.50096 mm² |
| G4-A12 allocation_complete | automated | pass | npu-gate check G4 | |
| G4-A13 frozen_intact | automated | pass | npu-gate check G4 | |
| G4-A14 no_placeholders | automated | pass | npu-gate check G4 | |
| G4-H1 Features final | required | fail | docs/architecture-and-plan/micro-architecture/microarch-spec.md:27, :107; architecture/numerics.md:55-56; ppa-budget.md:72 | Vector lane lacks what the numerics need; pilot is fed 1 MAC per cycle against a 16-MAC schedule; no bias stage; UART console mux and watchdog have no sub-block |
| G4-H2 Ports frozen | required | fail | microarch-spec.md:131-139, :259, :336-337; register-map.md:75 | Production NPU buffer has no address or request port; RMII lacks TX_EN, CRS_DV, MDC, MDIO; no self-refresh acknowledge port to BLK-aon; no scan ports; sign-off rows say "pending human confirmation" |
| G4-H3 Registers reviewed for firmware | required | fail | register-map.md:22, :28, :75; isa.md:33, :63 | regmap.py --check clean (138 registers, 10 RDL files compared) and npu-lint clean, but no register or command loads the microcode or sets VERSION.UCODE; JOB_LEN is 20 bits against a 16-bit HDR count |
| G4-H4 Clock, reset and CDC strategy | required | fail | clock-reset.md:96, :109, :90-91, :38 | 2-bit PWR_STATUS.STATE crosses through 2-flop synchronisers against the document's own rule; no read-back crossing for the Ethernet MAC and USB registers; reset table names a watchdog that does not exist |
| G4-H5 Power intent matches the power states | required | fail | power-intent.md:42, :27; constraints/upf/top.upf | upf_draft.py --check and npu-lint clean, domains match the states, but the Standby-to-Active sequence cannot run as written; no level-shifter statement for 0.8 V to 1.35 V |
| G4-H6 Block budgets close | required | pass | block-budget.md logic and power roll-ups | 5,838 of 5,850 kGE and 895 of 900 mW, both recomputed; S3 margins intact, headroom 12 kGE and 5 mW |
| G4-H7 Verification plan covers the design | required | pass | verification-plan.md:27, :54 | Method, goal and stage on every row. VP-005 runs COCO val2017 through a pure-Python model and its stage disagrees with numerics.md:62; BLK-noc has no functional bench; no encoder conformance goal |
| G4-H8 DFT plan fits the pilot | required | pass | dft-plan.md:18-26 | Scan over SPI (ADR-0008), 95 % pilot and 98 % production targets with reasons |
| G4-H9 PD plan fits the tile | required, tile fit | pass | pd-plan.md:13-24, :28 | 0.224826 mm² in 0.25048 mm²; 24 pins; macro fits rotated |
| G4-H10 Change control configured | required | pass | config/gates.toml:231 | |
| G4-H11 Evidence tags | required | pass | npu-trace evidence docs/architecture-and-plan/micro-architecture | 46 numeric lines, 0 untagged |
| G4-H12 Risks updated | advisory | pass | docs/program/risk-register.md:46-51 | RISK-020, -022, -024, -025 |
| G4-H13 Safety in the micro-architecture | required, automotive | not applicable | npu-state show | automotive off |
SPOT CHECKS: block-budget.md logic roll-up 5,838 kGE [S1][A3][A4][A8] → resolved, sum recomputed; block-budget.md power roll-up 895 mW [S1][S2] → resolved, recomputed; pd-plan.md:28 0.25048 mm² [S1] → resolved (0.50096 x 50 %); microarch-spec.md [A4] 1,872 of 2,048 bytes → resolved (1,152 + 384 + 256 + 80); register-map.md TIMING reset 0x000D0D0D [A3] → resolved (13-13-13); clock-reset.md clk_csi 187.5 MHz [S1] → resolved (1.5 Gbit/s / 8); dft-plan.md [A1] 20 ms → resolved (200 x 1,000 bits at 10 MHz)
NOTES (for --notes, one paragraph, under 600 characters): Pre-review (G3 not passed). 14/14 checks pass; budgets, DFT, PD and evidence hold. Fail on G4-H1, H2, H3: NPU buffer has no address ports (microarch-spec.md:131-139); vector lane lacks the 64-bit, divide and 31-bit multiply of numerics.md:55-56; pilot gets one activation and weight per cycle (:107) against 16 MACs per cycle; no microcode load path (register-map.md:22); RMII pins missing (:259). Fail on H4 (clock-reset.md:96) and H5 (resume sequence, power-intent.md:42).
```

**Three weakest points, G4**

1. **The pilot slice cannot meet its cycle budget as specified.** This matters most for the tile you are about to build. The frozen latency tree assumes 16 MACs every cycle, 18,432 cycles per WL-14 layer (ppa-budget.md:72, :286). The pilot port delivers one activation and one weight byte per cycle from a single-port 1024 x 16 SRAM (microarch-spec.md:107). Sixteen output-stationary PEs need 16 weights per input value, so a layer takes at least 147,456 cycles by my arithmetic, against the 20,000 of REQ-PERF-501 and VP-032. The 0.98 pilot utilisation at design-space.md:107 inherits the same error.
2. **The port list is not complete enough to freeze.**
   - The production buffer has nine data ports and no address, request or descriptor input, so nothing tells it what to read (microarch-spec.md:131-139). The pilot does have an address port, which shows the omission.
   - RMII has 4 data pins and a reference clock only (microarch-spec.md:259).
   - register-map.md:75 says the power sequencer waits for IN_SELF_REFRESH, but no port carries it to BLK-aon.
   - The pilot scan chains of dft-plan.md:18 have no scan-enable or scan-data ports between blocks.
3. **The vector unit is undefined where the numerics are demanding.** microarch-spec.md:27 gives 32 INT8 MACs with 32-bit lane accumulators. numerics.md:55-56 requires 39-bit sums in 64-bit lanes, a division per softmax element and 31-bit requantisation factors. The microcode has no instruction format and no load mechanism, yet VERSION.UCODE is read-only and resets to 0 (register-map.md:22).

The resume sequence at power-intent.md:42 also needs rewriting, for two reasons:
- The boot ROM is said to restore DDR settings from the always-on SRAM while PD_SOC isolation still clamps the APB into BLK-aon (power-intent.md:27).
- The controller is said to leave self-refresh before IO retention releases CKE.

The separate `pd_soc_iso` and `pd_soc_ioret` controls already allow the right order, so this is a document fix.

**If G3 is fixed, can G4 stand?** No. Adding a bias stage changes the post-processing sub-blocks, the descriptor and table ports, the vector set and the verification rows, so the S5 documents must be re-issued after G3. G4 also fails independently on H1 to H5.
