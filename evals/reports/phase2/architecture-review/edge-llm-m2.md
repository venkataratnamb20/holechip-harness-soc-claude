# Architecture review: edge-llm-m2 (S4 architecture, S5 micro-architecture)

- **Date:** 2026-12-16
- **Reviewer:** independent architecture reviewer (fresh context). Read-only: no gate recorded, no document approved, no state changed, nothing committed.
- **Project:** `examples/edge-llm-m2`: an NLP inference NPU on an M.2 2280 edge LLM and vision module. Segment edge, pilot open-shuttle TTSKY27a on sky130, tile estimate, commercial, automotive off, as_of 2026-12-14. `npu-state show --json`: stage S4, G0 to G2 passed, G3 and G4 open.
- **Method:** `agents/gate-reviewer.md`, `skills/gate-review/SKILL.md`, the G3 and G4 tables of `skills/gate-review/references/checklists.md`, and `docs/dev/phase2-contract.md` §4 to §6. The project's `quality/` files (evaluator reasoning) were not used. The scores below were formed before reading the first review (`evals/reports/phase2/review-edge-llm-m2.md`).

## Summary

| Gate | Verdict | Blocking |
| --- | --- | --- |
| G3 Architecture review | **fail** | Softmax numerics at production context (G3-H10). Golden-model coverage and vector sizes (G3-H11). A contrived KPI and the basis of the maximum-power KPI (G3-H9). Survey depth on disclosed competitors (G3-H1). Evidence behind the heaviest selection criterion (G3-H4) |
| G4 Micro-architecture review | **fail** (pre-review: G3 is not passed, so G4 cannot be recorded) | Operand-port width and LPDDR4X and pilot pins (G4-H2). Firmware register gaps and no reviews recorded (G4-H3). No production power tree (G4-H6). The DVFS and throttle clocking of the frozen power states (G4-H1). Pilot test-mode entry (G4-H8). VP gaps (G4-H7) |

**Rubric total: 25 / 40** (2, 3, 4, 3, 2, 4, 3, 4).

All 31 automated checks pass (G3 17/17, G4 14/14), and the performance model reproduces by hand. The architecture choice is sensible for a decode-first MVP: memory-bound sizing, W4A8 group-scaled weights and fixed-function transformer engines. The weaknesses are what G3 would freeze:

- **Golden softmax.** It outputs UINT8 probabilities with no row-length guard. At the 1,152-token mean decode context of WL-01, a flat attention row returns all zeros. At 4,096 tokens (REQ-MEM-005), typical rows keep about a third of their probability mass. No vector is longer than 32 logits, and the manifest has no row-sum check.
- **Golden coverage.** Five data-transforming ISA operations have no golden function.
- **Survey.** It leans on 2017 to 2019 CNN accelerators. It dismisses every S2 competitor as undisclosed, although Axelera has published the Metis architecture.

## Automated results

| Command (all with `--project-dir examples/edge-llm-m2`) | Result |
| --- | --- |
| `npu-gate check G3` | 17/17 pass. `sota_survey_valid` warns that REF-tpu-v1, REF-flightllm, REF-hsa-edge-llm and REF-intel-npu4 rest only on unpinned URLs |
| `npu-gate check G4` | 14/14 pass, then "warning: G4 cannot be recorded as passed or waived until G3 is passed" |
| `npu-perf check` | 5/5 runs ok and fresh: RUN-20539b90a6 (golden), RUN-5ee533ce85 (kpi), RUN-a8a9ff5eb3 (workload), RUN-e1bc2dc09e and RUN-ef4038c86f (sweep) |
| `npu-source check` | 11 sources present and unchanged (the four unpinned papers are not in the pack) |
| `npu-trace allocation` | 64 REQs. No unallocated Must hardware REQ, no Must of another area left uncarried, no dangling reference, no testable Must without a VP row, no block without a VP row |
| `npu-trace evidence docs/architecture-and-plan` | 19 files and 135 numeric prose lines. 1 line without a tag, in the generated summary at `allocation.md:74` |
| `npu-trace validate` | 35 files, 0 errors, 0 warnings |
| `npu-lint` on `perf/*.toml` (4), `constraints/upf/top.upf` (1), `rtl/regs/*.rdl` (7) | 0 problems in each of the 12 files. PeakRDL (`systemrdl`) is not installed, so the RDL was not compiled |
| `regmap.py --check` | 41 registers, 0 errors, 0 warnings. "Compared 7 files in rtl/regs with the register map" (rdl-drift clean) |
| `upf_draft.py --check` | 2 domains, 0 errors |
| Golden-model tests, run from a fresh temporary directory (`PYTHONPATH=<project>/model PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider <project>/model/tests`) | 86 passed in 6.4 s. Hypothesis wrote its cache into the temporary directory, not the project. No `__pycache__` or `.pytest_cache` appeared in the project. The project's `.hypothesis/` (01:23 to 01:24, git-ignored) predates this run. It comes from the authors' command in `golden-model.md:36`, which omits the `HYPOTHESIS_STORAGE_DIRECTORY` that the plugin template uses |

## Spot checks

### a. REF rows against their sources

| Row | Source read | Checked | Result |
| --- | --- | --- | --- |
| REF-tpu-v1 (`sota-survey.md:20`) | arXiv 1704.04760 abstract (WebFetch) | 65,536 8-bit MACs, 92 TOPS, 28 MiB on-chip (= 24 MiB unified buffer + 4 MiB accumulators); submitted 2017-04-16 | **confirmed** (700 MHz and 28 nm come from the paper's Table 2; not re-read) |
| REF-gemmini (`:21`) | pinned `gemmini-configs` (`npu-source text`) | SInt(8) inputs and weights, SInt(32) accumulator, SInt(20) array output, 16x16 mesh, Dataflow.BOTH, 256 KiB scratchpad, 64 KiB accumulator | **confirmed** |
| REF-vta (`:23`) | pinned `vta-config` | LOG_BLOCK 4 (16x16), batch 1, 8/8/32-bit, buffers 2^15, 2^15, 2^18 and 2^17 bytes (32, 32, 256 and 128 KiB) | **confirmed** |
| REF-hsa-edge-llm (`:26`) | arXiv 2507.09010 PDF (WebFetch) | 256 PEs as 16x16 in 4 clusters, 500 MHz, TSMC 28 nm, 0.636 mm², 0.108 W, 0.256 TOPS, 2.37 TOPS/W, 16 kB weight SRAM per cluster, 66 kB activation SRAM, DDR5 at 51.2 GB/s, 24.06 mJ/token (RetNet 1.3B); Table I: 11.8 (conventional systolic array) and 37.6 tokens/s (SILO) | **confirmed**. Table I also gives a plain vector unit 37.6 tokens/s, equal to the hybrid array (bears on G3-H4) |
| Extra: REF-coral-npu (`:24`), REF-nvdla-small (`:22`) | pinned `coralnpu-overview`, `nvdla-nv-small-spec` | 4-wide RV32, VLEN 128, 8 KB ITCM and 32 KB DTCM; C8 x K8 = 64 MACs, CBUF 32 x 8 B x 512 = 128 KiB, SDP_LUT_DISABLE | confirmed. Coral's 0.512 TOPS is a blog "GOPS range" claim, still rated Medium |

### b. Decode tokens/s and TTFT re-derived (contract §5.2 and §5.3; `perf/model.toml:14-31`, `perf/arch.toml:16-25, 72-81`)

- **Weights per decode token.** Llama 3.2 3B linear layers: 28 × (2 × 3072² + 2 × 3072 × 1024 + 3 × 3072 × 8192) = 2,818,572,288. The LM head is 3072 × 128,256 = 394,002,432. Together, 3,212,574,720 weights × 6 / 8 bits = 2,409,431,040 B.
- **KV traffic per token.** Reads at the mean context of 1024 + 256 / 2 = 1,152 tokens: 2 × 28 × 8 × 128 × 1,152 = 66,060,288 B. The append is 57,344 B. Total traffic: 2,475,548,672 B per token.
- **KPI-03 (WL-01 decode).** 6.828 GOP / 2,475.5 MB = 2.758 op/B. The memory roof is 2.758 × 23.87 GB/s = 65.84 GOPS, below the compute roof of 6,144 × 2 × 1 GHz × 0.6 = 7,372.8 GOPS. Time is 103.7 ms, so **9.642 tokens/s**: run 9.6423, margin 20.5 % against REQ-PERF-003's 8. Adding the S3 tree's 6 ms of nonlinear and token-return time gives 9.12 tokens/s (`performance-model.md:45`). At the pessimistic corner the run gives 9.077, and 8.61 with the 6 ms (my arithmetic).
- **KPI-04 (WL-02 TTFT).** 2 × 2,818,572,288 × 1024 = 5,772.4 GOP. Causal attention is 2 products × 2 ops × 24 heads × 128 × (1024 × 1025 / 2) × 28 = 180.6 GOP. The last-token LM head is 0.79 GOP and the nonlinear operators 4.7 GOP (RUN-a8a9ff5eb3). Total 5,958.5 GOP, against 5,959 in the run. Intensity is 2,414 op/B, so the phase is compute-bound. 5,959 / 7,372.8 GOPS = **808.2 ms**: run 808.17, margin 46.1 % against 1,500 ms. Prompt transfer and one decode step give about 917 ms (`performance-model.md:46`).
- **Model rows equal the run.** KPI-03, -04, -09 and -13 in RUN-5ee533ce85 equal `performance-model.md:19-29`.

Two fidelity findings come out of this derivation.

1. **Decode bytes are about 26 % conservative.** `weight_bits = 6` spreads the whole 2,435 MB release over every weight (`workload-analysis.md:180`). But decode gathers one embedding row and does not stream the table, and the datapath's own format is 4 bits plus one UINT8 scale per 32 weights (`numerics.md:11`). With 4.25 bits on the linear layers, an 8-bit LM head and the KV reads, traffic is 1,497 + 394 + 66 ≈ 1,957 MB per token, about 12.2 tokens/s at 23.87 GB/s (my estimate). The margin is real but mis-attributed.
2. **Peak power is not evaluated at the W4A8 rate.** The model credits only the INT8 rate (`perf/arch.toml:12-13`), while the architecture claims a W4A8 double rate (`architecture-spec.md:13`). With the same 0.25 pJ per operation, WL-02 prefill at the double rate draws 1.490 J / 0.404 s = 3.69 W for compute, plus 0.35 W for DRAM and 0.6 W static: **about 4.6 W**. That is 7 % under REQ-PWR-001's 5.0 W and above the 4.5 W constraint. The true figure lies between the modelled 2.62 W and about 4.6 W, and nothing models it.

### c. Technology constants (`perf/arch.toml:19-25`; `design-space.md:24-33, 85-92`; ADR-0006)

Every constant carries a tag, and the regulator conversion (÷ 0.85) is written out (`design-space.md:87-89`).

| Constant | Value | Plausibility for a 16nm-class FinFET |
| --- | --- | --- |
| Logic | 250 µm² per W4A8-capable INT8 MAC (about 800 GE at 0.28 µm²/GE, plus wiring) | Plausible to conservative. The S3 leaf implied about 98 µm² |
| SRAM | 1000 µm²/KB, from a 0.074 µm² bitcell at 60 % efficiency | Plausible. The bitcell label is "inferred" in S3 (Low) |
| Compute energy | 0.25 pJ/op at the module boundary | Plausible (about 0.5 pJ per MAC including SRAM operands and clock) |
| DRAM energy | 57 pJ/B (LPDDR4X devices + PHY + regulator) | Plausible |
| Static power | 600 mW | Plausible at 25 °C. No leakage at the 70 °C ambient of REQ-PWR-001 |
| Utilisation | 0.6 of the INT8 peak | Plausible |
| DRAM efficiency | 70 % | Plausible: between the 65.9 % FlightLLM measured on HBM and the 75 % of S3 |

The energy and static constants are back-derived from the S3 budget leaves, not from vendor or literature data. The power KPIs therefore partly re-check the budget's own assumptions (RISK-015). The pessimistic corner (RUN-e1bc2dc09e: utilisation 0.4, 65.9 % DRAM efficiency, energies 23 to 40 % higher) keeps every DP-02 target with at least 13 % margin (`design-space.md:61-73`).

### d. Selection weights and rejections (`architecture-selection.md:12, 19-35, 49-61`)

- **Weights.** They sum to 1.00. Must criteria carry 0.90 and the Should criterion (area, REQ-AREA-001) 0.10. The order follows the MRD (decode first, then the openness and pilot differentiators). This matches the SRS priorities.
- **Totals.** Recomputed by hand: CAND-01 6.75, CAND-02 8.25, CAND-03 6.55, all matching. The three weight-test variants give 8.10/6.65, 8.10/6.85 and 7.65/7.35, also matching (`:78`).
- **Rejection reasons.** CAND-03's holds: it misses criterion 7 (a RISC-V vector core is far beyond the pilot's 16,400 NAND2 equivalents, though only by assumption, `:77`), and it has the largest area, 15.06 mm², understated because `perf/arch.toml:83-92` counts no cores. CAND-01's power and area reasons hold: 4.156 W, and 4.526 W at the pessimistic corner against 4.5 W. Its decode reason does not.
- **Criterion 1 (weight 0.20).** It is scored 9/6/7 from HSA's 37.6 against 11.8 tokens/s (`:49`). That result comes from a compute-limited 256-PE array, while this project's own run shows every point memory-bound at 9.642 tokens/s with decode utilisation 0.0054 (RUN-ef4038c86f). Scored equal for all candidates, the totals become 8.25 / 7.35 / 6.95, so the selection holds.
- **Criterion 7 (weight 0.15).** It is partly circular: the S3 pilot budget was sized for CAND-02's slice (`:55`).

### e. Golden softmax at the longest context the requirements name

REQ-MEM-005 (`srs.md:88`) names a 4,096-token context, and WL-01 decodes at a 1,152-token mean context. `softmax_i8` returns UINT8 probabilities in 1/256 steps with no row-length guard (`model/npu_golden/softmax.py:59-77`). The checklist rule needs an LSB below 1/(2 × 4096) = 1/8192. Probe run from a temporary directory with the project's own function (`frac_bits` 4):

| Row length | Row | Output row sum (ideal 1) | Zero outputs |
| --- | --- | --- | --- |
| 127 | one logit 6.25 above 126 others | 0.805 | 126 |
| 512 | uniform | 2.000 (ties round up) | 0 |
| 1,152 | uniform | **0.000** | 1,152 |
| 1,152 | random N(0, 1.5) | 0.590 | 1,042 |
| 4,096 | random N(0, 1.5) | **0.324** | 4,029 |
| 4,096 | one peak | 0.113 | 4,095 |

The per-element abs error stays inside the 0.0045 bound in every case, so the bound cannot see the lost mass. `manifest.toml:54-62` records no `sum_error` or `sum_tolerance`. The longest softmax vector has 32 logits, the longest norm vector 63 elements (production hidden size 3,072), and the largest GEMM reductions are K = 16 for INT8 and K = 96 for grouped W4A8 (production up to 8,192). The K = 8,192 grouped case, where INT32 has zero headroom (`numerics.md:37`), is checked only by the sizing helper (`test_gemm.py:129`). RoPE vectors do reach the production geometry: head 128 at positions up to 4,070. SiLU and GELU vectors are exhaustive (256 inputs each).

## Competitiveness

The OURS column is DP-02 as modelled (RUN-5ee533ce85). Competitor figures come from the frozen S2 files (`competitors.md:22-28`, `benchmarks.md:33-46`).

| Metric | OURS (model) | S2 competitors |
| --- | --- | --- |
| Decode, Llama 3.2 3B, batch 1 | 9.64 tokens/s (KPI-03); 9.08 at the pessimistic corner | COMP-hailo-10h 2.60, measured with early software (BM-01, Low); COMP-nxp-ara240 about 20.1 3B-equivalent, a 7B claim that exceeds a 64-bit LPDDR4 ceiling (BM-08, Low); COMP-hailo-10h over 10 on unnamed 2B models (BM-03, not normalised); host CPU (Pi 5) 4.78 (BM-06); the others publish no LLM rate |
| Time to first token | 0.81 s for a 1,024-token 3B prompt (KPI-04); about 0.92 s with overheads | COMP-hailo-10h under 1 s on 2B models, prompt length unstated (BM-04, Medium); the others n/a |
| Peak TOPS | 12.29 INT8 (KPI-01); 24.58 W4A8 by arithmetic only (KPI-02), not modelled | Hailo-10H 20 INT8 / 40 INT4; DX-M1 25; Hailo-8 26; MX3 24; SAKURA-II 60; Metis 214 (precision n/a); Ara240 40 "eTOPS" |
| Power | 1.98 W on WL-01 decode (KPI-08); 3.76 W modelled maximum (KPI-09), possibly about 4.6 W at the W4A8 prefill rate (spot check b) | Hailo-10H 2.5 typ; Hailo-8 2.5 typ; DX-M1 5 max; Ara240 6.5 typ; MX3 8 board; SAKURA-II 10 typ; Metis 10 TDP |
| Decode energy | 205 mJ/token = 4.9 tokens/J (KPI-13) | Ara240 3.1 3B-equivalent tokens/J, a claim (BM-09); Hailo-10H 0.91 tokens/J at system level on 1.5B (BM-05) |
| DRAM bandwidth | 34.1 GB/s peak, 23.87 GB/s sustained | SAKURA-II up to 68 GB/s; the others n/a |

**Judgement.** For a scaled-down MVP the architecture is appropriate, though not state of the art for an edge LLM module in 2026.

- **Strengths.**
  - Decode is sized by bandwidth and bytes per token, not MACs.
  - W4A8 group-scaled weights match the released Llama 3.2 quantisation.
  - All four transformer nonlinear operators run on chip.
  - The modelled 9.6 tokens/s at about 2 W beats the only measured competitor figure, and tokens/J beats the published claims.
- **Why not state of the art.**
  - Decode is capped by the frozen 64-bit LPDDR4X interface: about 13.8 tokens/s even at 100 % efficiency. SAKURA-II already ships 68 GB/s and Ara240 claims about twice the OURS rate.
  - Peak compute is a half to a fifth of the field.
  - The design uses none of the 2025 to 2026 edge-LLM levers: speculative decoding, KV-cache compression, sub-4-bit or sparse weights, LPDDR5 or LPDDR5X.
- **What the lead rests on.** A modelled figure against a Low-confidence measurement taken with early software (RISK-012).

## Rubric

| # | Criterion | Score | Justification |
| --- | --- | --- | --- |
| 1 | State-of-the-art coverage | 2 | Eight REFs, four dataflows and eleven TECHs; six rows spot-checked and confirmed. Half are 2017 to 2019 CNN accelerators (`sota-survey.md:20-23`), and only two are LLM-specific: an FPGA design and a 256-PE research array (`:25-26`). All seven S2 competitors are "gaps" (`:73-83`), though Axelera's 2023-12-10 deep-dive discloses Metis (4 D-IMC cores, 12 nm, about 52 MiB on chip). The four key LLM references are unpinned (`:87, :98-100`). No 2025 to 2026 edge-LLM techniques |
| 2 | Candidate diversity and selection rigour | 3 | Three organisations (WS systolic, hybrid GEMM/GEMV, programmable vector) built from REF and TECH rows (`architecture-selection.md:19-21`); totals and weight tests recompute. But the run cannot separate them (one utilisation, `:75`), so 0.50 of the weight rests on survey scores; criterion 1 uses evidence that does not transfer (`:49`) and criterion 7 is partly circular (`:55`) |
| 3 | Specification compliance | 4 | 16 KPIs pass with at least 20 % margin, prefill and decode both covered, and at least 13 % margin at the pessimistic corner (`performance-model.md:17-32`; `design-space.md:61-73`). Deductions: KPI-16 is contrived (`:32, :40`), KPI-02 is a proxy (`:18`), and maximum power is not evaluated at the W4A8 prefill rate |
| 4 | Model fidelity | 3 | Constants tagged and plausible, DRAM efficiency sourced, pessimistic sensitivity run, limits stated honestly (`performance-model.md:51-55`). But energy and static constants are back-derived from the S3 leaves (`design-space.md:87-89`); there is no per-dataflow or per-precision rate, no nonlinear-engine throughput and no hot leakage; bytes per token use a 6-bit average (`workload-analysis.md:180`); no cycle-level cross-check |
| 5 | Numerics and golden-model coverage | 2 | Bit-exact integer model, 86 tests, exhaustive LUT vectors, RoPE at production geometry, accumulator-width analysis (`numerics.md:36-40`). But the UINT8 softmax collapses at production context (spot check e); vectors reach 32 / 63 / 96 elements against 4,096 / 3,072 / 8,192; there is no row-sum record; CONV, EWADD, POOL, the causal mask and the SwiGLU gate have no golden function (`isa.md:26-32`); group-scale encoding accuracy is unmeasured (`numerics.md:45`) |
| 6 | ISA, programming model and HW/SW partition | 4 | Versioned 64-byte descriptor chains with decoupled queues, a complete operator mapping and costed host fallbacks (`isa.md:11-12, 45-60`). The partition is consistent with the power states (`architecture-spec.md:61-71`; `power-intent.md:17-18`). Gaps: CONV has no padding or group field, though YOLO11's detect head uses depthwise convolutions (`isa.md:26`); GEMV has no weight-format field for INT8 KV in decode (`:25`) |
| 7 | Micro-architecture completeness | 3 | 30 sub-blocks, 62 ports, 41 registers, 7 clocks, 13 crossings, 2 domains and a clean UPF. But `opnd_in` (128 B/cycle) cannot feed INT8 x INT8 or the W4A8 double rate (`microarch-spec.md:56, :137`); the LPDDR4X ports lack CKE, CS and RESET_n (`:84-90`); there is no DVFS or throttle clocking (`clock-reset.md:14`); there is no ring head index or OTP and firmware registers (`register-map.md:26-36`), no production power tree (`block-budget.md:43-52`) and no reviews recorded |
| 8 | Verification, DFT and physical-design plans | 4 | 42 measurable VP rows covering every block and testable Must, with formal for queues, registers and CDC and power-aware simulation (`verification-plan.md:22-63`); DFT with 95 % / 99 % / 90 % targets and reasons (`dft-plan.md`); the pilot fits the 8x2 die box with 21.5 % headroom (`pd-plan.md:14-15, :34`). Gaps: no STA row for REQ-CLK-001, the softmax VP inherits 32-logit vectors (`:26`), and throughput is verified at S14 silicon only. Verified after reading the first review: the pilot test-mode entry is unreachable (G4-H8) and VP-007 promises gate vectors that do not exist; with these this row would be 3 (total 24) |
| | **Total** | **25 / 40** | |

## Checklist G3 (human-judgement items)

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G3-H1 State of the art covered | required | **fail** | sota-survey.md:20-27, :73-83 | Open-source, research and one commercial disclosure are present, but each competitor gap's reason ("no source read") does not hold for a disclosed architecture: Axelera, "The Metis AI platform: a technical deep-dive", 2023-12-10, gives cores, D-IMC, memory and node. Recent edge-LLM work and the LPDDR5X-class memory systems are missing |
| G3-H2 Sources pinned and dated | required | pass | sota-survey.md:87-101, :109 | Pinned rows resolve. The unpinned references are stable arXiv and Hot Chips URLs with pages or sections. Publication dates are on or before as_of; retrieval on 2026-12-16 is covered by [A1]. Note: REF-coral-npu's marketing peak is rated Medium (`:24`, `:33`), where the checklist asks for Low |
| G3-H3 Candidates genuinely different | required | pass | architecture-selection.md:19-21; design-space.md:42-44 | They differ in dataflow, compute organisation and non-GEMM support, and all sit in RUN-ef4038c86f. The run gives them identical decode and TTFT |
| G3-H4 Criteria reflect SRS priorities | required | **fail** | architecture-selection.md:12, :49; roofline.md:36 | Weights and REQ citations are fine. Criterion 1 (0.20) is scored from compute-limited research results that the project's memory-bound run contradicts. Re-scored equal, the totals are 8.25 / 7.35 / 6.95 and the decision stands |
| G3-H5 Selection ADR | required | pass | ADR-0005:13-34 | Options A to D, trade-offs, CAND-02 at DP-02, why the runner-up lost, RISK-016 and RISK-018, cites the selection and the runs |
| G3-H6 Dataflow and sizing justified | required | pass | roofline.md:36-37; design-space.md:55; architecture-spec.md:49 | Decode at 2.758 op/B against a ridge of 309: sized by bandwidth and 4-bit weights. MACs sized by the peak margin |
| G3-H7 Fits the S3 budget | required | pass | design-space.md:12-17, :43; ADR-0005 Consequences | 14.03 ≤ 18 mm², 3.755 ≤ 4.5 W, 1.977 ≤ 2.7 W, 12.29 ≥ 11.264 TOPS. The 6,144-MAC change is in ADR-0005. The MAC-area growth from 0.5 to 1.536 mm² appears only in design-space.md:85 and RISK-015 |
| G3-H8 Tile fit | required (tile fit) | pass | pd-plan.md:14-15, :34; pinned `tt-sky130-tile-sizes` | 0.1222 ≤ 0.3111 × 50 % = 0.1556 mm² |
| G3-H9 KPI margins credible | required | **fail** | performance-model.md:18, :25, :32, :40; perf/kpis.toml:7, :157; numerics.md:23 | KPI-16 is a self-declared contrived KPI; its stated reason is wrong, since the Numerics row already cites REQ-PERF-014. KPI-09 ignores the W4A8 prefill rate (about 4.6 W) and hot leakage. The power plane is right: the module boundary, with the conversion written out (design-space.md:87-89) |
| G3-H10 Numerics accuracy | required | **fail** | numerics.md:25, :38, :45; softmax.py:59-77; manifest.toml:54-62 | Softmax LSB 1/256 against the 1/8,192 needed. Row mass collapses at 1,152 to 4,096 positions. No row-sum tolerance. Group-scale encoding accuracy unmeasured (RISK-019) |
| G3-H11 Golden-model coverage | required | **fail** | isa.md:26, :27, :29, :31, :32; model/npu_golden/*.py; spot check e | No golden function or vectors for CONV, EWADD, POOL, the causal mask or the SwiGLU gate. Vectors do not reach the production sizes. No row-sum check |
| G3-H12 ISA against compiler needs | required | pass | isa.md:43-60 | Every workload-analysis operator is mapped and the fallbacks are costed. Advisory: CONV lacks padding and groups (YOLO11 depthwise convolutions); GEMV lacks a weight format; no compiler-engineer review is recorded |
| G3-H13 Accountable sign-off | required | pass (weak) | ADR-0005:5 | The chief architect is a dated decider. There is no dated review line in the `architecture-spec.md` header |
| G3-H14 Change control configured | required | pass | config/gates.toml:183 | User acceptance is for the main session |
| G3-H15 Evidence tags | required | pass | npu-trace evidence; npu-perf check | 0 untagged in `architecture/`; 5/5 runs fresh |
| G3-H16 Risks updated | advisory | pass | risk-register.md:44-45, :59 | RISK-018 and RISK-019 added. Missing: softmax at long context, W4A8 prefill power, hot leakage |
| G3-H17 Security allocation | advisory | pass | architecture-spec.md:42, :67 | REQ-SEC-001 and REQ-SEC-002 on BLK-ctrl |
| G3-H18 Safety mechanisms | automotive | n/a | state `automotive: false` | |
| G3-H19 Partition consistent with power states | required | pass | architecture-spec.md:66-71; power-intent.md:17-18; power-states.md:16 | Firmware runs on BLK-ctrl in PD_AON, and D3hot gates only PD_NPU. The host fallbacks (sampling, NMS) run on the host |

## Checklist G4 (human-judgement items; pre-review)

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G4-H1 Features final | required | **fail** | microarch-spec.md:18-47; power-states.md:59-65; clock-reset.md:14; register-map.md:30 | The sub-blocks match the blocks. But the frozen DVFS decode point (0.5 GHz) and the stepped throttle clock (REQ-REL-002, Must) have no clocking mechanism or register, and no ADR defers them. The W4A8 double rate is unrealised (H2) |
| G4-H2 Ports frozen | required | **fail** | microarch-spec.md:56, :84-90, :98-104, :137 | `opnd_in` 128 B/cycle: INT8 x INT8 needs 160 B and the W4A8 double rate at least 160 B. The LPDDR4X ports lack CKE, CS and RESET_n (CKE is needed for self-refresh). The Tiny Tapeout `ena` input is missing. There is no dated RTL-designer and chief-architect sign-off |
| G4-H3 Registers reviewed for firmware | required | **fail** | register-map.md:26-28, :36, :49, :61; isa.md:30, :37-41 | No compiler-engineer sign-off. Tail-only doorbell with no device head or completion index. No firmware-image or OTP-provisioning registers. P_PINMODE is reachable by no pin command. The RoPE table location is undefined. `regmap.py --check` (including rdl-drift) and `npu-lint` are clean |
| G4-H4 Clock, reset and CDC | required | pass | clock-reset.md:14-33, :37-53, :57-61 | The synchronizers fit the signals and reset release is stated per domain. Note: the JTAG read path clk_npu → clk_tck is not listed |
| G4-H5 Power intent matches power states | required | pass | power-intent.md:17-18, :24-27; constraints/upf/top.upf:6-28 | PD_NPU is off only in D3hot. Retention `none` is justified by the context save to DRAM. `upf_draft.py --check` and `npu-lint` are clean |
| G4-H6 Block budgets close | required | **fail** | block-budget.md:14-52 | The area tree ties to DP-02 (11.032 + 3.0 = 14.03 ≤ 18 mm²) and the pilot trees close. There is no production power tree under REQ-PWR-001 and REQ-PWR-002 |
| G4-H7 Verification plan covers the design | required | **fail** | verification-plan.md:26, :28, :45-48; prd.md:79 | REQ-CLK-001 (Must) has no timing VP. VP-005 has no long-row or row-sum goal. VP-007 promises gate vectors that do not exist. EWADD and POOL have no row. KPIs are verified only at S14, although the PRD release criteria need pre-silicon emulation |
| G4-H8 DFT plan fits the pilot | required | **fail** | dft-plan.md:12; isa.md:37-41 | Test mode is entered "through a pin command" that does not exist. The targets and reasons are otherwise sound |
| G4-H9 PD plan fits the tile | required (tile fit) | pass | pd-plan.md:14-15, :34 | 8x2 die box, 50 % utilisation, 21.5 % headroom, 20 MHz, 8/8/8 IO |
| G4-H10 Change control configured | required | pass | config/gates.toml:219 | |
| G4-H11 Evidence tags | required | pass | npu-trace evidence | 0 untagged in `micro-architecture/` |
| G4-H12 Risks updated | advisory | **fail** | risk-register.md:59 | The last revision is the S4 refresh. No 1 GHz timing, CDC, power-gating or PHY-IP risks |
| G4-H13 Safety in the micro-architecture | automotive | n/a | state | |

## Blocking items

**G3** (all must land before G3 freezes `model/**`, `perf/**` and the architecture documents):

1. **Softmax.**
   - Change the output: UINT16 output, a per-row scale, or normalisation deferred until after the probability-value product.
   - Add a row-length guard and `sum_error` and `sum_tolerance` to the manifest.
   - Add vectors at 1,152, 3,906 and 4,096 logits.
   - Update `numerics.md:25, :38` and VP-005.
2. **Golden functions and vectors.**
   - Add them for CONV (padding and stride), EWADD (with requantisation), POOL (max and average), the causal mask and the SwiGLU gate multiply.
   - Add production-size vectors: grouped GEMM at K = 8,192 (the zero-headroom case) and norm rows of 3,072.
3. **KPIs.** Delete KPI-16. Either evaluate maximum power at the W4A8 prefill rate with hot leakage, or state that prefill runs at the INT8 rate and reconcile REQ-PERF-002 with the operand ports. Re-run `npu-perf kpi`.
4. **Survey.** Add REF rows for disclosed competitor architectures (Axelera Metis at least; check Hailo and EdgeCortix). Add 2025 to 2026 edge-LLM techniques. Rate REF-coral-npu Low.
5. **Criterion 1.** Re-base it on the run (equal scores) or on evidence for memory-bound decode, and update ADR-0005.

**G4** (after G3 passes):

1. **Operand ports.** Widen `opnd_in`, or restate how INT8 x INT8 and the W4A8 rate are fed.
2. **Missing pins.** Add the LPDDR4X CKE, CS and RESET_n ports and the Tiny Tapeout `ena` input.
3. **Reviews.** Record the dated port sign-off (RTL designer and chief architect) and the compiler engineer's register review.
4. **Registers.**
   - Add a ring head or completion index.
   - Add firmware-image and OTP-provisioning registers.
   - Define the RoPE table's location and size.
   - Add a pin command that sets the pilot's test mode.
5. **Power tree.** Add a production power tree to `block-budget.md`.
6. **Clocking.** Specify the DVFS and throttle clocking (PLL or divider, glitch-free switch, register), or record an ADR deferring the 0.5 GHz decode point.
7. **VP rows.** Add a timing row for REQ-CLK-001 and rows for EWADD and POOL, plus a pre-silicon throughput item.
8. **Risks (advisory).** Refresh the risk register for S5.

## Since the first review

The first review (`review-edge-llm-m2.md`, 02:38) reached the same verdicts, G3 fail and G4 fail.

- **Changed in the project since then:**
  - `sota-survey.md` v0.3 adds a `## Competitor coverage` section that names all seven competitors as gaps. This satisfies G3-A4, but G3-H1 still fails, because the gap reasons do not hold for a disclosed architecture such as Metis.
  - VP-039 to VP-042 (`verification-plan.md:60-63`) carry REQ-MEM-001, REQ-IF-002, REQ-PKG-001, REQ-PROC-001 and REQ-PROC-002, and `allocation.md` was regenerated, which clears the earlier allocation warning.
  - Every other project finding still holds unchanged: REF-coral-npu rated Medium (G3-H2); criterion 1 (H4); KPI-16 (H9); the UINT8 softmax (H10); the missing EWADD, POOL, mask and gate golden functions and the short vectors (H11); `opnd_in`, the missing CKE, CS, RESET_n and `ena` ports and the absent sign-offs (G4-H2); the head index, RoPE table, P_PINMODE and OTP registers (H3); the production power tree (H6); REQ-CLK-001 without a VP and the absent VP-007 vectors (H7); the pilot test-mode entry (H8); and no S5 risks (H12).
- **Changed in the harness since then:**
  - `regmap.py --check` now compares `rtl/regs/*.rdl` (rdl-drift), fixing first-review defect 5.
  - `npu-gate check G4` now warns that G4 cannot be recorded before G3. This is partial for defect 1: the checks still pass 14/14.
  - `sota_survey_valid` now warns about unpinned REF rows. This is partial for defect 9: `npu-source check` itself is still silent.
- **New in this review:**
  - the decode-bytes conservatism;
  - the W4A8 prefill-power exposure;
  - the DVFS and throttle clocking gap;
  - the CONV padding and group and GEMV format gaps;
  - the confirmation of HSA's SRAM sizes, which the first review could not verify;
  - the project's golden-model run command, which omits the template's Hypothesis redirect.

## Harness defects noticed (separate from project defects)

1. **The golden checks cannot see production fitness.** `golden_model_verified` and `numerics_valid` do not:
   - require `sum_error` and `sum_tolerance` on a softmax-type function;
   - compare vector sizes with the longest sequence and the hidden size of the requirements;
   - check the softmax LSB rule;
   - map ISA data-transforming opcodes to Numerics rows.

   The project's `softmax_i8` dropped the template's 127-logit guard and still passed. The template's row-sum tolerance of (n/2 + 1) LSB, which the project's property test uses (`test_properties.py:96`), allows total mass loss for UINT8 rows longer than about 510.
2. **`kpis_met` applies `kpi_margin_pct` to definitional peak-compute requirements.** REQ-PERF-001 is "Peak = MACs × 2 × clock". The 10 % margin pushed the design to 20 % more MACs (DP-04 infeasible) to satisfy the gate rather than a workload. Analysis-only arithmetic rows need an exemption or an exact-target form.
3. **The engine has one `ops_per_mac` per point and one utilisation per point** (no per-phase or per-precision rate). A mixed INT8 and W4A8 datapath cannot be modelled, which forces proxy KPIs (KPI-02). Peak power at the faster rate is never evaluated, and non-GEMM engine throughput is folded into the MAC rate.
4. **G4 structure checks are weaker than their checklist items.**
   - `block_budget_valid` accepts area rows only, with no power tree (G4-H6).
   - `verification_planned` skips Analysis-verified Musts such as REQ-CLK-001 (G4-H7).
   - Nothing cross-checks DVFS points in `power-states.md` against `clock-reset.md`.
5. **The as_of date is fixed at the init date**, so every S4 retrieval date falls after it. G3-H2 does not separate publication from retrieval dates.
6. **`npu-trace evidence` flags its own generated `allocation.md:74`.**
7. **`npu-source check` stays green while the key LLM references are unpinned.** Only the G3-A4 detail warns.
8. **The UPF tooling cannot describe a separate pilot top** (rule `block-twice`), which forced ADR-0007's shared partition and the 0.8 V labelling of pilot states.
9. **The reviewer's command allowlist has no read-only way to probe golden functions or re-derive KPIs** (`agents/gate-reviewer.md:24-26`), though the checklist requires both.
