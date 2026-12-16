# Gate review: edge-llm-m2, G3 (architecture) and G4 (micro-architecture)

- **Date:** 2026-12-16
- **Reviewer:** independent gate-reviewer (fresh context)
- **Project:** `examples/edge-llm-m2` (NLP inference NPU, segment edge, pilot open-shuttle TTSKY27a on sky130, tile estimate, commercial, automotive off, as_of 2026-12-14)
- **State at review:** stage S4, G0 to G2 passed, G3 and G4 open (`npu-state show --json`). The S5 documents already exist although S5 entry needs G3 (CLAUDE.md stage table), so the G4 review is a pre-review: G4 cannot be recorded before G3 passes.
- **Method:** the role and method in `agents/gate-reviewer.md`, `skills/gate-review/SKILL.md`, and the G3 and G4 tables of `skills/gate-review/references/checklists.md`. Evidence comes only from project files, read-only CLI output, pinned sources and two web fetches. The project's `quality/` files (evaluator reasoning) were not used. Python probes of the golden model, the KPI arithmetic and the RDL comparison ran in memory (`python3 -I -B`); nothing was written. No gate was recorded and nothing was committed.

## 1. Automated results

| Command | Result |
| --- | --- |
| `npu-gate check G3` | 17/17 pass; `allocation_complete` warns REQ-PKG-001, REQ-PROC-001, REQ-PROC-002 not carried |
| `npu-gate check G4` | 14/14 pass (same allocation warning). `state_valid` passes with no G3 record; `frozen_intact` is vacuous because G3 has not frozen `perf/**` or `model/**` |
| `npu-perf check` | 5/5 runs ok and fresh: RUN-20539b90a6 (golden), RUN-5ee533ce85 (kpi), RUN-a8a9ff5eb3 (workload), RUN-e1bc2dc09e and RUN-ef4038c86f (sweep) |
| `npu-source check` | 11 sources present and unchanged. The arXiv and Hot Chips references are not pinned (sota-survey.md:14) |
| `npu-trace allocation` | 64 REQs; no unallocated Must hardware REQ; no testable Must without a VP row; every block has a VP row |
| `npu-trace evidence docs/architecture-and-plan` | 1 line without a tag, in the generated `allocation.md:74`; 0 in architecture/ and micro-architecture/ |
| `npu-trace validate` | 35 files, 0 errors, 0 warnings |
| `regmap.py --check` | 41 registers, 0 errors. The reviewer rendered the RDL in memory: 7/7 files in `rtl/regs/` equal the table |
| `upf_draft.py --check` | 2 domains, 0 errors |
| `npu-lint constraints/upf/top.upf`, `npu-lint rtl/regs/*.rdl` | 0 problems (1 and 7 files). PeakRDL is not installed |

## 2. G3 checklist

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G3-A1 artifacts_exist | automated | pass | npu-gate check G3 | 15 artifacts |
| G3-A2 state_valid | automated | pass | npu-gate check G3 | |
| G3-A3 docs_versioned | automated | pass | npu-gate check G3 | 11 documents |
| G3-A4 sota_survey_valid | automated | pass | npu-gate check G3 | 8 references, 4 dataflows, 11 techniques |
| G3-A5 selection_valid | automated | pass | npu-gate check G3 | CAND-02 at DP-02 |
| G3-A6 workload_analysis_valid | automated | pass | npu-gate check G3 | 128 rows, 10 workloads |
| G3-A7 roofline_valid | automated | pass | npu-gate check G3 | 64 rows |
| G3-A8 design_space_valid | automated | pass | npu-gate check G3 | 4 points, DP-02 Yes, no Pilot point |
| G3-A9 kpis_met | automated | pass | npu-gate check G3 | 16 KPIs, margin ≥ 10 % |
| G3-A10 numerics_valid | automated | pass | npu-gate check G3 | 11 rows |
| G3-A11 golden_model_verified | automated | pass | npu-gate check G3 | RUN-20539b90a6, 86 tests passed |
| G3-A12 isa_valid | automated | pass | npu-gate check G3 | 23 instructions |
| G3-A13 arch_spec_valid | automated | pass | npu-gate check G3 | 7 blocks |
| G3-A14 perf_runs_intact | automated | pass | npu-gate check G3 | 5 runs fresh |
| G3-A15 allocation_complete | automated | pass | npu-gate check G3 | warning: PKG-001, PROC-001, PROC-002 |
| G3-A16 frozen_intact | automated | pass | npu-gate check G3 | 25 hashed |
| G3-A17 no_placeholders | automated | pass | npu-gate check G3 | |
| G3-H1 State of the art covered | required | **fail** | sota-survey.md:13, :18-27; competitors.md:22-28 | Open-source (Gemmini, NVDLA, VTA, Coral NPU), research (TPU v1, FlightLLM, HSA) and one commercial disclosure (Intel NPU 4) are covered. None of the seven S2 competitors (Hailo-10H, Hailo-8, Axelera Metis, DEEPX DX-M1, NXP Ara240, EdgeCortix SAKURA-II, MemryX MX3) is surveyed or named as a gap, though several have published architecture disclosures |
| G3-H2 Sources pinned and dated | required | **fail** (minor) | sota-survey.md:24, :33 | REF-coral-npu takes its peak (0.512 TOPS) from a blog "512 GOPS range" marketing claim but is rated Medium; the checklist requires Low. Otherwise: pinned rows resolve, unpinned papers have stable URLs with pages or sections, and publication dates are ≤ as_of. One cell in REF-hsa-edge-llm (SRAM sizes) could not be verified (§4a) |
| G3-H3 Candidates genuinely different | required | pass | architecture-selection.md:19-21; design-space.md:42-45 | Weight-stationary systolic plus fixed function, hybrid GEMM/GEMV plus dedicated engines, and a programmable vector cluster differ in dataflow, compute organisation and non-GEMM support. All three are built from REF and TECH rows and are in RUN-ef4038c86f. Note: DP-03's area leaves out the eight RISC-V cores (perf/arch.toml:83-92) |
| G3-H4 Criteria reflect SRS priorities | required | **fail** | architecture-selection.md:12, :49; sota-survey.md:26 | Weights are fine: Must criteria carry 0.90 and Should 0.10, with prose justification. But criterion 1 (weight 0.20) is scored 6/9/7 from the HSA paper's 11.8 vs 37.6 tokens/s. Those figures come from a 256-PE array that is compute-limited, while the project's own run shows every point memory-bound at 9.642 tokens/s. Table I of the same paper also gives a vector unit 37.6 tokens/s, equal to the hybrid array, which contradicts CAND-03's 7. With criterion 1 scored equal for all, the totals are 8.25/7.35/6.95 and the selection holds |
| G3-H5 Selection ADR | required | pass | ADR-0005:13-34 | Covers all options and trade-offs, CAND-02 at DP-02, the runner-up CAND-01 and why it lost, consequences (RISK-016, RISK-018), and cites the selection and the runs. Status Proposed |
| G3-H6 Dataflow and sizing justified | required | pass | workload-analysis.md:150-152; design-space.md:54-55; architecture-spec.md:49 | Decode is memory-bound at 2.758 op/B against a ridge of 309; MACs are sized by the peak margin; bandwidth is fixed by REQ-MEM-002 and 4-bit weights |
| G3-H7 Fits the S3 budget | required | pass | design-space.md:12-17, :43; ADR-0005:29 | 14.03 ≤ 18 mm², 3.755 ≤ 4.5 W, 1.977 ≤ 2.7 W, 12.29 ≥ 11.264 TOPS (RUN-ef4038c86f). Advisory: the MAC-array leaf grew from 0.5 to 1.536 mm² against S3 (design-space.md:85). This is recorded only in an assumption and RISK-015, not in an ADR |
| G3-H8 Tile fit | required, tile fit | pass | ADR-0004; architecture-selection.md:55; pd-plan.md:13, :30-33 | The 8x2 die box of 0.3111 mm² was verified against the pinned `tt-sky130-tile-sizes`; 0.1222 ≤ 0.1556 mm² at 50 % utilisation |
| G3-H9 KPI margins credible | required | **fail** | perf/kpis.toml:7, :156-162; performance-model.md:32, :40 | KPI-16 ("macs ≥ 8", margin 76700 %) is a contrived KPI for REQ-PERF-014 and REQ-NUM-008. Those are already carried by the Numerics row GEMM (pilot W4A8, 24-bit) (numerics.md:23) and ISA P.RUN (isa.md:39). Its stated reason is false: `checks.py:1150-1163` accepts Numerics and ISA rows. Otherwise `[tech]` is tagged and plausible, there are no overrides and no exact targets, and prefill and decode are both present. Advisory: at the pessimistic corner plus the S3 tree's 6 ms of unmodelled time, decode is 8.61 tokens/s (7.6 % margin) |
| G3-H10 Numerics accuracy | required | **fail** | numerics.md:25, :38, :44-45; RISK-019 | Softmax outputs UINT8 in 1/256 steps. The golden function returns all zeros for a uniform 1152- or 4096-element row, and on a random 1152-element row the outputs sum to only 0.19. Yet numerics.md:38 plans the probability-value product over up to 4096 positions, and the abs bound of 0.0045 cannot see the loss. Model-level accuracy cites SpinQuant results for a different group-scale encoding and float nonlinear operators; this datapath's accuracy is unmeasured until S6 |
| G3-H11 Golden-model coverage | required | **fail** | isa.md:29, :31, :32; architecture-spec.md:37; model/vectors/manifest.toml; vectors.py:172, :181 | There is no golden function or vector set for EWADD (residual add with requantisation), POOL (max and average), the SwiGLU gate multiply, or the SOFTMAX causal mask. Softmax vectors are 1 to 32 elements and norm vectors 1 to 64, against production rows of 1152 to 4096 and 3072. Tests pass (86/86) and the arithmetic is integer where the hardware is |
| G3-H12 ISA vs compiler needs | required | pass | isa.md:45-60 | Every workload-analysis operator is mapped and host fallbacks are costed. Advisory: the YOLO11 attention block is missing from the vision mapping (:57); the ROPE `table` operand conflicts with the register path (G4-H3) |
| G3-H13 Accountable sign-off | required | pass (weak) | ADR-0005:5; architecture-spec.md:5 | The chief architect is a dated decider of the selection. There is no separate review line for the architecture spec |
| G3-H14 Change control | required | pass | config/gates.toml:183 | The user's acceptance is asked by the main session |
| G3-H15 Evidence tags | required | pass | npu-trace evidence; npu-perf check | 0 untagged numbers in architecture/; 5/5 runs fresh; spot checks in §4 |
| G3-H16 Risks updated | advisory | pass | risk-register.md:41-45, :59 | Missing: softmax long-context accuracy, PHY IP availability, leakage at 105 °C Tj |
| G3-H17 Security allocation | advisory | pass | architecture-spec.md:42; microarch-spec.md:43 | |
| G3-H18 Safety mechanisms | automotive | n/a | state `automotive: false` | |

## 3. G4 checklist

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G4-A1 to G4-A14 | automated | pass | npu-gate check G4 | 14/14. A2 passes without a G3 record; A13 is vacuous (see §6) |
| G4-H1 Features final | required | pass | microarch-spec.md:18-47; architecture-spec.md:36-42 | Sub-blocks match the blocks and nothing is left optional. The W4A8 double rate claimed at architecture-spec.md:13 cannot be fed by the ports (G4-H2) |
| G4-H2 Ports frozen | required | **fail** | microarch-spec.md:56, :137, :84-90, :98-104, :144 | `opnd_in` is 1024 bits = 96 B of activations + 32 B of INT4 weights. INT8×INT8 needs 160 B per cycle, capping the array at 80 % of the INT8 peak, and the W4A8 double rate needs at least twice the operands. The LPDDR4X ports lack CKE, CS and RESET_n; CKE is needed for the self-refresh the power intent uses. The Tiny Tapeout `ena` input is missing. There is no dated sign-off of the port list by the RTL designer and the chief architect |
| G4-H3 Registers reviewed for firmware | required | **fail** | register-map.md:25-27, :49, :61, :83; isa.md:30, :37-41 | No compiler-engineer review is recorded. There is no device-side ring head (consumer) index. TABLE_SEL INDEX[19:8] addresses 4096 entries, but the RoPE table in numerics and the golden model is 4096 positions × 64 pairs, and the ISA passes a memory `table` operand instead, so the table's location and size are undefined. P_PINMODE is RW but no pin command writes it. There are no OTP-provisioning or firmware-image registers for REQ-SEC-001 and REQ-SEC-002. The `--check` run, the RDL match and the lint are clean |
| G4-H4 Clock, reset and CDC | required | pass | clock-reset.md:20-33, :37-53, :57-61 | Synchronizers fit the signals, and assertion and release are stated per domain. Note: the JTAG read-return path clk_npu→clk_tck is not listed (:53 covers one direction only) |
| G4-H5 Power intent matches states | required | pass | power-intent.md:15-18, :24-27; power-states.md:15-16; top.upf | D0-idle gates the clock and D3hot-standby gates PD_NPU with clamps; retention `none` is justified by saving context to DRAM. Note: pilot states are labelled 0.8 V on production rows; the pilot UPF is neither drafted nor checked |
| G4-H6 Block budgets close | required | **fail** | block-budget.md:27-54 | There is no production power tree: the REQ-PWR-001 and REQ-PWR-002 roots are not split over the blocks. The 3.0 mm² IO ring and PLLs belong to no block. The area tree ties to DP-02 (11.032 + 3.0 = 14.032 mm²); the pilot trees close (122,191 of 245,289.6 µm²; 4.0 of 8 mW) |
| G4-H7 Verification plan covers the design | required | **fail** | verification-plan.md:26, :28, :63; allocation | REQ-CLK-001 (Must, Fmax ≥ 1.0 GHz at sign-off) has no VP row (no STA item); neither do REQ-MEM-002, REQ-IF-002, REQ-PKG-001, REQ-PROC-001 and REQ-PROC-002. VP-007 promises golden vectors for the SwiGLU gate that do not exist; EWADD and POOL have no VP row or golden reference; VP-005 inherits 1- to 32-element softmax vectors. The methods are otherwise sensible |
| G4-H8 DFT plan fits the pilot | required | **fail** | dft-plan.md:12, :20-22; isa.md:37-41; interfaces.md:33 | Pilot scan enters test mode by writing P_PINMODE.TEST_MODE "through a pin command", but no such command exists. The coverage targets have reasons (95 % pilot, 99 % production), and JTAG on the pilot is dropped with a reason |
| G4-H9 PD plan fits the tile | required, tile fit | pass | pd-plan.md:13-23, :30-33 | Die box pinned, 50 % utilisation, 21.5 % headroom, 20 MHz, no macros, 8/8/8 IO plus clk and rst_n |
| G4-H10 Change control | required | pass | config/gates.toml:219 | |
| G4-H11 Evidence tags | required | pass | npu-trace evidence | 0 untagged numbers in micro-architecture/ |
| G4-H12 Risks updated | advisory | **fail** | risk-register.md:59 | The last revision is the S4 refresh. There are no risks for 1 GHz timing, CDC, PD_NPU power-gating or PHY IP integration |
| G4-H13 Safety in the micro-architecture | automotive | n/a | state | |

## 4. Adversarial spot checks

**(a) REF rows against their sources.**

| Row | Checked figures | Result |
| --- | --- | --- |
| REF-tpu-v1 (arXiv 1704.04760, fetched) | 92 TOPS, 700 MHz, 28 nm, 65,536 MACs, 24 MiB UB, 4 MiB accumulators, 34 GB/s, ridge 1350; no softmax | confirmed |
| REF-gemmini (pinned `gemmini-configs`) | SInt(8) in, SInt(32) acc, SInt(20) array out, 16x16, Dataflow.BOTH, 256 KiB scratchpad, 64 KiB accumulator | confirmed |
| REF-nvdla-small (pinned `nvdla-nv-small-spec`) | C8 × K8 = 64 MACs, CBUF 32 × 8 B × 512 = 128 KiB, INT8, SDP_LUT_DISABLE, BS/BN, PDP/CDP | confirmed |
| REF-vta (pinned `vta-config`) | LOG_BLOCK 4 (16x16), 8/8/32-bit, uop 32 KiB, inp 32 KiB, wgt 256 KiB, acc 128 KiB | confirmed. The source list calls it the "default Pynq configuration" but the file says TARGET "sim" |
| REF-hsa-edge-llm (arXiv 2507.09010v1 HTML, fetched) | 256 PEs (16x16, 4 clusters), 500 MHz, TSMC 28 nm, 0.636 mm², 0.108 W, 0.256 TOPS, 2.37 TOPS/W, DDR5 51.2 GB/s, 24.06 mJ/token, RetNet 1.3B, RoPE ~4 % area, 11.8 vs 37.6 tokens/s | confirmed. The "4 × 16 kB weight and 66 kB activation SRAM" cell is unverifiable from the text. Table I gives a vector unit the same 37.6 tokens/s (relevant to G3-H4) |

**(b) Two KPI rows re-derived** with the formulas of phase2-contract §5.3 from `perf/model.toml` and `perf/arch.toml`:

- **KPI-03 and KPI-08/KPI-13 (WL-01 decode).**
  - Weights: 3,212,574,720 parameters × 6/8 B = 2,409,431,040 B.
  - KV reads: 2 × 28 × 8 × 128 × 1152 = 66,060,288 B, plus a 57,344 B KV write, for 2,475,548,672 B per token.
  - 23.87 GB/s ÷ that = 9.6423 tokens/s (run: 9.64231). ✓
  - Energy: 6.8283 GOP × 0.25 pJ (1.707 mJ) + 57 pJ/B × 2.4755 GB (141.106 mJ) + 0.6 W × 103.71 ms (62.226 mJ) = 205.04 mJ, so 1.977 W (run: 205.039 mJ, 1.97705 W). ✓
- **KPI-06 and KPI-15 (WL-11).**
  - Intensity 68.1 GOP ÷ 100.1 MB = 680.3 op/B. The memory bound (680.3 × 23.87 = 16,239 GOPS) exceeds the compute bound (12,288 × 0.6 = 7,372.8 GOPS), so the phase is compute-bound.
  - Time 9.2367 ms, so 108.26 frames/s (run: 108.264). ✓
  - Energy 17.025 + 5.706 + 5.542 = 28.27 mJ (run: 28.2727). ✓
- **Also checked:** KPI-04 is about 5953.8 GOP by hand (linear layers 5772.4, causal attention 180.6, LM head 0.79), giving 807.5 ms against 808.2 ms in the run; the difference is the 4.7 GOP of nonlinear operations. KPI-10 is 6144 × 250 µm² + 4096 × 1000 µm² + 8.4 mm² = 14.032 mm². ✓

**(c) Technology constants.** Every `[tech]` constant carries a tag (perf/arch.toml:18-25; design-space.md:24-33, :85-92), and each is plausible for a 16nm-class node (ADR-0006):

| Constant | Value | Judgement |
| --- | --- | --- |
| Logic area | 0.28 µm² per placed gate equivalent; 250 µm² per W4A8-capable MAC with INT32 accumulator | Conservative (the S3 leaf was 98 µm²) |
| SRAM area | 0.074 µm² bitcell at 60 % array efficiency, about 1000 µm² per KB | Matches published 16nm high-density cells |
| Compute energy | 0.25 pJ per op at the module boundary | Conservative |
| DRAM energy | 57 pJ/B for LPDDR4X devices, PHY and regulator | Plausible to conservative |
| Static power | 600 mW | Plausible |
| Utilisation | 0.6 | Plausible |
| DRAM efficiency | 70 % | Plausible for streaming reads |

There is no Pilot point, so "pilot uses pilot PDK constants" is n/a. The sky130 cell areas in the block budget match the pinned liberty files (nand2_1 3.7536, dfxtp_1 20.0192, sdfxtp_1 26.2752, dlxtp_1 15.0144 µm²). Gaps:

- Leakage at the 70 °C ambient of REQ-PWR-001 is not modelled.
- `weight_bits = 6`, while the file size gives 6.07. The engine accepts fractional values (perfinputs.py:459), contrary to workload-analysis.md:180, which makes decode about 1 % optimistic.

**(d) Selection weights and rejections.**

- The weights sum to 1; Must criteria carry 0.90.
- Weighted totals recomputed by hand: 6.75, 8.25 and 6.55. ✓ The three weight-test variants give 8.10/6.65, 8.10/6.85 and 7.65/7.35. ✓
- CAND-03's rejection holds: pilot fit at assumption level (A4, no synthesis) and the largest area, which is understated because its cores are not counted.
- CAND-01's power and area reasons hold by the run (4.156 W, and 4.526 W at the pessimistic corner against 4.5 W). Its decode reason does not (G3-H4).
- The selection is robust to re-scoring criterion 1.

**(e) Golden model against the hardware non-GEMM operators.**

- **Covered:** softmax (no mask), RMSNorm, LayerNorm, SiLU, GELU, RoPE and requantize.
- **Missing:** EWADD, POOL, the SwiGLU gate multiply and the causal mask.
- **Long rows:** probing `softmax_i8` shows the probability mass collapsing at production lengths (G3-H10).

**Evidence spot checks** (each tag resolves to its Sources or Assumptions entry, and the arithmetic holds):

- design-space.md:26 (250 µm² [A1])
- design-space.md:32 (23.87 GB/s = 34.1 × 0.70 [A6])
- isa.md:59 (256.5 KB = 128,256 × 2 B [A3])
- clock-reset.md:17 (533.25 MHz [A3])
- block-budget.md:18 (16516 = 4,400 × 3.7536 [A1])
- block-budget.md A2 (55,003 µm²)
- pd-plan.md:13 (0.3111 mm², pinned)
- architecture-spec.md:78 (16.3 GB/s = 68 % of 23.87)

## 5. Verdicts

```text
GATE: G3
MODE: review
VERDICT: fail
AUTOMATED: 17/17 — failing: none
ITEMS: see section 2 (fails: G3-H1, G3-H2, G3-H4, G3-H9, G3-H10, G3-H11)
SPOT CHECKS: see section 4
NOTES: Automated 17/17 pass. Fails: H1 survey omits all seven S2 competitors (sota-survey.md:13); H2 Coral peak from marketing rated Medium (:24); H4 criterion-1 scores rest on evidence that does not transfer and that the same paper contradicts for CAND-03 (architecture-selection.md:49), decision unchanged on recompute; H9 contrived KPI-16 (kpis.toml:7); H10 UINT8 softmax zeroes long rows (numerics.md:25,38); H11 no golden for EWADD, POOL, gate multiply, causal mask (isa.md:29-32).
```

```text
GATE: G4
MODE: review
VERDICT: fail
AUTOMATED: 14/14 — failing: none
ITEMS: see section 3 (fails: G4-H2, G4-H3, G4-H6, G4-H7, G4-H8; advisory G4-H12)
SPOT CHECKS: see section 4
NOTES: Automated 14/14 pass, but G3 is open (stage S4), so G4 cannot be recorded. Fails: H2 opnd_in too narrow for INT8xINT8 and W4A8 double rate, LPDDR4X CKE/CS/RESET_n and TT ena missing, no port sign-off (microarch-spec.md:56,87); H3 no firmware review, no ring head index, RoPE table undefined, P_PINMODE unwritable (register-map.md:25-61); H6 no production power tree; H7 REQ-CLK-001 without VP, VP-007 vectors absent; H8 pilot test-mode entry undefined.
```

**Blocking items, G3:**

1. Survey the S2 competitors' disclosed architectures, or name each as a gap.
2. Rate REF-coral-npu Low.
3. Re-base criterion 1 on the run (equal scores) or on evidence that applies to memory-bound decode.
4. Delete KPI-16 and re-run `npu-perf kpi`.
5. Redesign the softmax output: 16-bit output, a per-row scale, or normalisation deferred until after the probability-value product. Then add long-row vectors and an accuracy measurement or argument.
6. Add golden functions and vectors for EWADD, POOL, the gate multiply and the causal mask.

All of these must land before G3 freezes `model/**` and the architecture documents.

**Blocking items, G4** (after G3 passes):

1. Widen `opnd_in`, or restate REQ-PERF-002 delivery through an ECO.
2. Add the LPDDR4X CKE, CS and RESET_n ports and the Tiny Tapeout `ena` input.
3. Record port sign-off and a compiler-engineer register review.
4. Add a ring head index, define the RoPE table's location and size, add a pilot mode command, and add OTP and firmware registers.
5. Add a production power tree.
6. Add an STA VP row for REQ-CLK-001 and VP rows for EWADD and POOL.
7. Add an S5 risk refresh (advisory).

## 6. Harness defects (separate from project defects)

1. **G4 can be checked and passed before G3 is recorded.** `state_valid` at G4 passes with G3 open, while checklist G4-A2 says "G0 to G3 records exist". Nothing flags S5 artifacts written in stage S4, and `frozen_intact` passes vacuously.
2. **Golden-model checks only compare the manifest against its own vectors.** `golden_model_verified` and `numerics_valid` do not check that vector sizes reach production shapes, or that every hardware operator in the ISA, Numerics and Block tables has a golden function. EWADD, POOL and the gate multiply passed unnoticed, and an `abs` softmax bound hides total probability-mass loss.
3. **The G4 verification check is weaker than its checklist item.** `verification_planned` and `allocation_complete` at G4 require VP rows only for Test, Simulation and Demonstration Musts, while G4-H7 requires every Must; REQ-CLK-001 (1 GHz sign-off) slips through.
4. **`block_budget_valid` needs only area rows.** A missing production power tree passes, although G4-H6 asks for power.
5. **`regmap.py --check` never compares `rtl/regs/*.rdl` with the table.** G4-H3 needs that drift check; the reviewer had to render the RDL in memory.
6. **`npu-lint` misreports a directory.** Given `rtl/regs/`, it prints "1 file checked, 0 problems"; the explicit files give 7.
7. **`npu-trace evidence` flags its own generated file.** It reports the summary line of `allocation.md:74`.
8. **The UPF tooling cannot describe the pilot.** `upf_draft.py` (rule `block-twice`) and `power_intent_valid` cannot express a second top with its own supply, and `pilot.upf` is never checked. This forced ADR-0007's shared partition and the 0.8 V labelling of pilot states.
9. **`npu-source check` reads green while the key papers are unpinned.** It reports 11 pinned sources, while the TPU, FlightLLM, HSA and Intel NPU 4 references are unpinned because the network policy refused the downloads.
10. **The as_of date conflates publication and retrieval dates.** as_of stays at the init date, so every S4 retrieval date falls after it, and G3-H2 does not distinguish publication from retrieval.
11. **The reviewer's command allowlist does not cover the review method.** `agents/gate-reviewer.md` has no read-only way to probe golden functions, re-derive KPIs or render RDL, all of which the method and checklists require. A read-only `npu-perf explain` or `regmap --diff` would close the gap.

Project-level minor defects, not blocking:

- workload-analysis.md:180 claims the engine takes integer bits only.
- The VTA source label says "Pynq" while the file says TARGET "sim".
- DP-03's area leaves out its cores.
- power-intent.md:47 cites an evaluator file (`quality/phase2-findings.md`) as rationale.
