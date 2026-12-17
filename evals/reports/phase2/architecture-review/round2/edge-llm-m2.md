# Architecture review, round 2: edge-llm-m2

**Date:** 2026-12-17
**Reviewer:** independent senior chip-architecture reviewer, fresh context, read-only on the project and the plugin (no gate recorded, nothing approved; the only file written is this report, after one corrected cache incident noted under Method).
**Project:** `examples/edge-llm-m2` (npu plugin 0.6.0), stage S4, G0 to G2 passed, G3 and G4 open; segment edge, PDK sky130, open-shuttle pilot TTSKY27a, tile estimate, automotive off, as_of 2026-12-14.

## Method

- Acted as `agents/gate-reviewer.md` with `skills/gate-review/SKILL.md`, the G3 and G4 tables of `skills/gate-review/references/checklists.md` and `docs/dev/phase2-contract.md` §4 to §6 as the standard; judged evidence only.
- Ran every automated check myself from the plugin root with `--project-dir examples/edge-llm-m2` (table below), the two generator checks from the project folder, the golden-model tests from a temporary directory (project tree hashed before and after: unchanged), and re-ran the cited KPI and pessimistic sweep runs with `--no-record` (run folder hash unchanged).
- Spot checks (a) to (f) of the brief, each with `file:line`. Independent golden checks ran from `/tmp` with my own float references.
- Scores and verdicts below were written before I opened the project's `quality/` files and the round-1 reviews; "Since round 1" was added afterwards.
- **Incident, corrected.** My first independent golden probe ran with `python3 -I`, which ignores `PYTHONDONTWRITEBYTECODE`, and wrote six `.pyc` files into `model/npu_golden/__pycache__/` (09:40 UTC). I deleted that directory, which did not exist before; the project's SHA-256 file list again equals the pre-review snapshot. The gates skip `__pycache__` (contract §6), so no check was affected.
- **Plugin edited during the review.** At 09:54 UTC someone else changed `docs/dev/phase2-contract.md`, `lib/npu_harness/perfmodel.py`, `perfinputs.py`, `goldencov.py`, four skill files and tests. My automated results predate that; after it, `npu-gate check G3` (19/19), `check G4` (14/14) and `npu-perf check` (green) gave the same results. Running the CLIs refreshed git-ignored bytecode in `lib/npu_harness/__pycache__/`.

## Summary

| Gate | Verdict | Blocking items |
| --- | --- | --- |
| G3 Architecture review (review, not recorded) | **fail** | B1 numerics accuracy evidence does not apply to the implemented integer pipeline (G3-H10); B2 the "maximum power" KPI is an average-utilisation figure and is exceeded at plausible activity or the pessimistic energies, with no power limiter (G3-H9); B3 the survey misses the 2025 to 2026 LLM co-processors with in-package or PIM DRAM and licensable NPU IP (G3-H1) |
| G4 Micro-architecture review (pre-review; G3 not passed) | **pass with conditions** | none of its own; conditions C1 to C9 below, and B2 will add a limiter to S5 if chosen |

**Rubric total: 26 / 40**

## Automated results

| Check | Result | Detail |
| --- | --- | --- |
| `npu-gate check G3` | 19/19 pass | `sota_survey_valid` warns that 10 REF rows rest only on unpinned URLs (REF-tpu-v1, REF-flightllm, REF-hsa-edge-llm, REF-intel-npu4 and the six competitor rows) |
| `npu-gate check G4` | 14/14 pass | warning: G4 cannot be recorded until G3 passes |
| `npu-gate ci` | passed | 35 files, 0 errors, 0 warnings; G0 to G2 pass; G3 (information) 19/19 |
| `npu-perf check` | green | RUN-3055ae71f6, RUN-6803e23f42, RUN-7b13b712a3, RUN-eba433fee0, RUN-f13de004ab fresh; `npu-perf runs` lists five superseded runs as stale, none cited |
| `npu-source check` | green | 16 sources present and unchanged; 15 notes: retrieved after as_of with no publication date recorded (all publications predate as_of) |
| `npu-trace allocation` | complete | 64 REQs; no unallocated Must; no testable Must without a VP row; no Analysis Must without an `analysis` row; no dangling reference |
| `npu-trace validate` | clean | 35 files, 0 errors, 0 warnings |
| `npu-trace evidence docs/architecture-and-plan` | clean | 19 files, 183 numeric lines, 0 without a tag or trace ID |
| `npu-lint` on `perf/*.toml` (4), `constraints/upf/*.upf` (2), `rtl/regs/*.rdl` (7) | 0 problems each | the RDL check is braces and `addrmap` only; PeakRDL is not installed, so no RDL compile was done (harness defect D4) |
| `regmap.py --check` (project folder) | clean | 60 registers, 0 errors, 0 warnings; 7 RDL files compared, no drift |
| `upf_draft.py --check` / `--pilot --check` | clean | 3 domains, 0 errors / 1 domain, 0 errors |
| Golden tests (`/tmp`, `PYTHONDONTWRITEBYTECODE=1`, Hypothesis storage in `/tmp`) | 153 passed in 17.7 s | project tree SHA-256 list identical before and after |
| `npu-perf kpi --no-record` | reproduces RUN-f13de004ab | all 14 rows identical |
| `npu-perf sweep --no-record --arch perf/arch-pessimistic.toml` | reproduces RUN-7b13b712a3 | DP-02: 4.397 W, 11.47 tokens/s, 795.9 ms, 60.15 frames/s, 2.617 W at 8 tokens/s, 273.0 mJ/token |

## Spot checks

### (a) REF rows against their sources

| REF row | Source checked | Result |
| --- | --- | --- |
| REF-gemmini (`sota-survey.md:21`) | `npu-source text gemmini-configs` p. 1 | match: SInt(8) inputs and weights, SInt(32) accumulator, 20-bit array output, 16 x 16 mesh, `Dataflow.BOTH`, 256 KiB scratchpad, 64 KiB accumulator |
| REF-vta (`sota-survey.md:23`) | `npu-source text vta-config` | match: LOG_BATCH 0, LOG_BLOCK 4 (1 x 16 x 16), 8-bit inputs and weights, 32-bit accumulator, buffers 2^15, 2^15, 2^18, 2^17 bytes |
| REF-nvdla-small (`sota-survey.md:22`) | `npu-source text nvdla-nv-small-spec` | match: INT8, MAC atomics C 8 x K 8, CBUF 32 banks x 8 B x 512, `SDP_LUT_DISABLE`, PDP and CDP enabled |
| REF-coral-npu (`sota-survey.md:24`) | `npu-source text coralnpu-overview` lines 39 to 89 | match for the 4-wide core, RVV 1.0 with VLEN 128, 8 KB ITCM and 32 KB DTCM, INT8/FP32/BF16 matrix array; the 256 MACs and 0.512 TOPS rest on unpinned [S10] [S11] and are rated Low, correctly |
| REF-tmac-cpu (`sota-survey.md:34`) | `npu-source text tmac-readme` lines 32 to 44 | match: 20 and 48 tokens/s on 3B BitNet, 4 to 5 times llama.cpp |
| REF-hsa-edge-llm (`sota-survey.md:26`) | arXiv 2507.09010v1 HTML (WebFetch) | match: 256 PEs in 4 clusters, 500 MHz, TSMC 28 nm, 0.636 mm², 0.108 W, 0.256 TOPS, 2.37 TOPS/W, DDR5 51.2 GB/s, 24.06 mJ/token; Table I gives 37.6 against 11.8 tokens/s and 37.6 for a vector unit, as `architecture-selection.md:49` says |
| REF-axelera-metis (`sota-survey.md:28`) | Axelera blog of 2023-12-10 (WebFetch) | match: 4 cores, 53.5 TOPS per core, 214 TOPS, 6.65 TOPS/mm², 15 TOPS/W, 12 nm, 1 MiB + 4 MiB per core, 32 MiB L2, over 52 MiB, INT8 with INT32 accumulation |
| REF-tpu-v1 (`sota-survey.md:20`) | arXiv 1704.04760 abstract (WebFetch) | match: 65,536 8-bit MACs, 92 TOPS, 28 MiB on chip (24 + 4); clock and node not in the abstract, not rechecked |

Finding: REF-sakura-ii (`sota-survey.md:30`) rests on a vendor product page ([S21], `sota-survey.md:137`) and is rated Medium; G3-H2 asks Low for marketing claims.

### (b) Hand re-derivation of decode, time to first token and maximum power

- **Decode, WL-01.** Bits per weight (2,818,572,288 x 4.25 + 394,002,432 x 8) / 3,212,574,720 = 4.71 (`perf/model.toml:33`) gives 1,891 MB; the KV cache at the 1,152-token mean context is 28 x 2 x 8 x 128 x 1,152 B = 66.1 MB; 1,958 MB per token. 34.1 GB/s x 0.70 = 23.87 GB/s, so 23.87 / 1.958 = 12.19 tokens/s, equal to KPI-03 (`performance-model.md:18`). With the S3 tree's 6 ms of overhead, 11.36 tokens/s (`performance-model.md:47`): agrees.
- **Time to first token, WL-02, with the W4A8 rate.** 5,120 MACs x 4 operations x 1.0 GHz = 20.48 TOPS (`perf/arch.toml:104`, SPEC-002). Projections and FFN 5,772 GOP / (20,480 x 0.6) GOPS = 469.8 ms; attention 180.6 GOP at the INT8 rate x 0.6 = 29.4 ms; nonlinear 4.71 GOP / (256 x 0.7) GOPS = 26.3 ms; LM head 232 MB / 23.87 GB/s = 9.7 ms; total 535.2 ms, equal to KPI-04 (`performance-model.md:19`). WL-05 196.1 ms and WL-08 2,435 ms also reproduce from the run's operator rows.
- **Maximum power, KPI-09.** (5,958.5 GOP x 0.2125 pJ + 1,950 MB x 48.45 pJ + 0.86 W x 0.5352 s) / 0.85 / 0.5352 s = 4.003 W at the supply, equal to KPI-09 (`performance-model.md:24`). The §5.3 formulas make phase power proportional to the array utilisation, and KPI-09 uses the performance model's 0.6 (`perf/arch.toml:30`). With the same constants the whole WL-02 prefill reaches 5.0 W at utilisation 0.82, 5.35 W at 0.9 and 5.78 W at 1.0 (back-to-back prompts), and the FFN window (352 ms at 0.6, 211 ms at 1.0) draws 6.47 W at 1.0. The pessimistic energies of `perf/arch-pessimistic.toml` at the nominal 0.6 give 5.84 W on WL-02 and 5.27 W on one WL-08 prompt, which lasts 2.4 s and so fills the 1 s window of REQ-PWR-001. The pessimistic corner pairs the higher energies with utilisation 0.4 (`design-space.md:62`, `:99`), the lowest-power combination, and reports 4.397 W. Computed by hand from RUN-3055ae71f6's operator rows (the script reproduces 4.003 W exactly); `npu-perf` refuses an arch file outside the project, so these what-ifs are not run records.
- **Energy per token and typical power.** Dynamic 1.451 mJ (array) + 94.87 mJ (DRAM) per token, static 0.86 W x 82.05 ms = 70.6 mJ, divided by 0.85: 196.3 mJ (KPI-13); (96.32 mJ x 8 + 860 mW) / 0.85 = 1,918 mW (KPI-08). Both agree.

### (c) Selection matrix

Recomputed from `architecture-selection.md:25-35`: CAND-01 7.40, CAND-02 7.95, CAND-03 6.75; the weight test of `:59` and `:77` (7.80, 7.35, 6.85; and 7.80, 7.70, 6.90 with criterion 4 equal) also agrees. DP-01 and DP-02 are the same TOML apart from the dataflow label (`perf/arch.toml:68-119`) and identical in RUN-3055ae71f6 (`design-space.md:55`), so the 0.55 lead rests only on criteria 4 and 9 (`architecture-selection.md:52`, `:57`), both scored from provenance and flexibility arguments, not from a modelled difference.

### (d) Golden functions against independent references at production sizes

| Function | Independent check | Result |
| --- | --- | --- |
| `softmax_i8_u16_cum` | rows of 4,096 (random, flat, one peak, attention sink), 4,034 (flat, random), 3,971 flat, 1,152 random against a float softmax of the same logits | max element error 1.514e-5 against the 2.0e-5 bound; row sums 1.000488 (4,034 flat) and 1.000732 (3,971 flat), others within 9.2e-5 of one, against the 9.92e-4 tolerance; no element whose true probability is at least 2^-16 returns 0 |
| `softmax_causal_u16` | 2-row block at offset 4,094 of 4,096 keys | last row equals the unmasked row; masked key returns 0 |
| `gemm_w4a8_grouped` | K = 8,192 against a naive triple loop; all-worst-case operands | equal; worst case 2,139,095,040 below 2^31 − 1 |
| `rmsnorm_i8` | 3,072 elements against float | 0.4996 LSB |
| `rope_i8` | head 128, position 4,095, base 500,000 against float | 0.486 LSB |
| `encode_group_scales` | 256 groups with a 16 x spread | 2.3 % worst relative error, bound 3.2 % |

Finding: the RoPE table and vectors use plain `base^(-2i/d)` frequencies (`model/npu_golden/rope.py:41-43`, identical to the plugin template), while the pinned Llama 3.2 arguments set `use_scaled_rope` True (`docs/research/sources/llama-stack-sku-list.txt:311`, `:330`). The table lives in DRAM, so the datapath is unaffected, but the claim of vectors "at the Llama 3.2 geometry" (`golden-model.md:41`) is incomplete and the compiler's table generator must apply the scaling.

### (e) Ports, registers, clocks, power domains, UPF and power states

- **Registers against clocks and the ISA:** `THERM_LIMIT` resets to 0x69 = 105 °C (`register-map.md:31`); `THERM_STEP` 0x303E8 = 1,000 µs and 3 °C (`:45`) as `clock-reset.md:63`; `CLK_CTRL` 0x2 = throttle on, divider off (`:43`) as `clock-reset.md:62-63`; `ROPE_CFG` 0x100080 = head 128 and 4,096 positions (`:69`) as `isa.md:14`; `MAC_CFG` 0x20 = group 32 (`:61`); `STREAM_CFG` cluster mask 0xFF = 8 clusters (`:58`); `VERSION` ISA 1 (`:21`) as `isa.md:12`. Consistent.
- **Domains against states:** PD_AON on in every D0 state and D3hot-standby; PD_NPU and PD_DDR on in D0-active and D0-idle (`power-intent.md:17-19`), matching `power-states.md:13-16` (SRAM powered in D0-idle, NPU and SRAM gated in D3hot). Partition rows agree (`architecture-spec.md:66-78`).
- **DRAM retention path:** `sr_req`/`sr_ack` on `clk_osc` with 2-flop crossings (`clock-reset.md:48-49`), IO retention on `lpddr_cke` and `lpddr_reset_n` (`microarch-spec.md:121`, `power-intent.md:19`, `:23`) controlled by `pd_ddr_ioret` (`microarch-spec.md:162`), and the order of `power-intent.md:28-29` (self-refresh, then latch, isolate, reset, switch off; on the way back restore the controller before releasing CKE) are right, with VP-053 (`verification-plan.md:76`). Gaps: the UPF renders the retention as a `-clamp_value latch -location parent` isolation on VDD_AON (`constraints/upf/top.upf:39-40`) and models no PHY IO supply, so it describes a core-side latch, not pad retention (vendor confirmation is open, RISK-026); only CKE and RESET_n are held, and the state of CS, CK and CA pads while PD_DDR is off is not stated (`microarch-spec.md:122`); the power-up sequence "waits for the supply" (`power-intent.md:29`) but no switch acknowledge exists (`top.upf:29`, `:35`; no port).
- **Clocks:** `clk_npu` comes from a PLL referenced to the PCIe REFCLK (`clock-reset.md:14`), which stops in L1.2; the control core runs on `clk_npu` (`microarch-spec.md:46`), yet the Partition places the firmware power-state function in D3hot-standby (`architecture-spec.md:74`). The hardware wake path (`pwr_mgr`, `pcie_lpm` on `clk_osc`) works, so only the attribution is wrong. The LPDDR4X PLL's reference is not stated (`clock-reset.md:17`).
- **Resets:** no reset is synchronised to `clk_npu` for BLK-host-if's `pcie_bridge` or BLK-ddr-ctrl's `ddr_port_arb`, nor to `clk_osc` for BLK-host-if's `pcie_lpm` (`clock-reset.md:26-33` against the sub-block clocks of `microarch-spec.md`).

### (f) Optimistic, back-derived or off-point numbers

1. KPI-09 is an average at utilisation 0.6, not a maximum (spot check b); RISK-022's mitigation "the thermal throttle of REQ-REL-002 caps power" (`docs/program/risk-register.md:48`) is unsupported: the throttle acts on junction temperature every 1 ms (`clock-reset.md:63`), not on supply current, so REQ-PWR-007's 1.6 A is unprotected on a cool module.
2. The MAC area of 1,170 gate equivalents (`design-space.md:92`) has no group-scale multiplier, although RISK-023 says each PE holds one (`risk-register.md:49`) and `operand_fe` feeds scales into the array edges (`microarch-spec.md:19`); `microarch-spec.md:20` describes `group_scale` as a separate two-stage unit. Uncosted area and timing in the largest logic block; KPI-10's 23 % margin absorbs it, the PD plan's 3.6 % production fit (`pd-plan.md:44`) may not.
3. Prefill activations are assumed to stay on chip (`workload-analysis.md:12`), but the FFN intermediate of a 1,024-token prompt is 1,024 x 8,192 B = 8 MiB per layer against a 1.5 MiB activation partition (`architecture-spec.md:50`). The spill or weight re-reads are not modelled; their DRAM time fits under compute, their energy (roughly 0.3 W for about 3 GB of extra traffic, my estimate) is not in KPI-09.
4. The W4A8 accuracy basis is SpinQuant with per-token dynamic activations (`numerics.md:60`, `ADR-0002-numerics-w4a8-and-int8.md:11`); the datapath requantises with static per-column multipliers (`isa.md:13`, `numerics.md:28`), keeps the residual in INT8 (`numerics.md:34`) and clips logits to Q3.4 (`numerics.md:12`). The cited result does not transfer (B1).
5. The D0-idle power at hot: the model's own x4 leakage factor at 105 °C (`design-space.md:96`) puts NPU and SRAM leakage at 480 mW, above the 400 mW idle root (`ppa-budget.md:94`); no idle or retention block tree exists. REQ-PWR-003 is a Should with no temperature, so advisory.
6. Timing is closed at the typical corner only (`verification-plan.md:70`), as frozen REQ-CLK-001 allows; slow parts would lose prefill, not decode, throughput. Advisory.

## Competitiveness

| Metric | This design (model, DP-02) | S2 competitors (frozen S2 rows) | State of the art at as_of |
| --- | --- | --- | --- |
| 3B-class decode | 12.19 tokens/s (11.47 pessimistic) at 34.1 GB/s peak | Hailo-10H 2.60 tokens/s measured on Llama 3.2 3B (BM-01, `benchmarks.md:33`), above 10 on unnamed 2B (BM-03); Ara240 about 20 3B-equivalent tokens/s claimed (BM-08) | Rockchip RK1820/RK1828 M.2 and SO-DIMM modules with 2.5 and 5 GB on-chip DRAM: 59 to 180 tokens/s across Qwen-class models up to 3B and 7B ([CNX Software, 2025-12-30](https://www.cnx-software.com/2025/12/30/rockchip-rk1820-rk1828-so-dimm-and-m-2-llm-vlm-ai-accelerator-modules-devkits-and-benchmarks/)) |
| Decode energy | 196.3 mJ/token = 5.1 tokens/J at the supply | Ara240 3.1 3B-eq tokens/J claimed (BM-09); Hailo-10H system 0.91 tokens/J (BM-05) | — |
| Peak compute | 10.24 TOPS INT8, 20.48 TOPS W4A8 | Hailo-10H 20/40, DX-M1 25, SAKURA-II 60, Metis 214 (`competitors.md:22-28`) | DEEPX DX-M2: 80 TOPS at about 5 W target, 2 nm, LPDDR5X-PIM with three times DX-M1's bandwidth, samples Q2 2027 ([Jon Peddie Research, 2026-12-03](https://www.jonpeddie.com/news/deepx-tapes-out-2nm-edge-npu/)) |
| DRAM bandwidth | 34.1 GB/s (frozen REQ-IF-003) | SAKURA-II 68 GB/s; DX-M1 LPDDR5 | in-package DRAM (RK182x), LPDDR5X-PIM (DX-M2) |
| YOLO11m | 90.2 frames/s, 29.5 frames/s per W at the supply | DX-M1 about 155 and Metis about 272 YOLO11m-equivalent frames/s (BM-11, BM-13); DX-M1 31.0 per W of NPU power, Metis 27.2 per W of TDP | — |

Against the frozen S2 set the design is credible: it beats the only measured LLM competitor on 3B decode, its modelled decode energy leads the published claims (Low-confidence constants), and its vision is a deliberate half to a third of the vision leaders. Against the state of the art at the as-of date it is not competitive on its lead metric: decode is capped by the frozen 64-bit LPDDR4X (17.4 tokens/s at 100 % efficiency, `workload-analysis.md` A4), while LLM-oriented edge parts of 2025 to 2026 moved to in-package DRAM or processing-in-memory LPDDR5X; neither is in the survey. Inside the bound the architecture is sound but conventional (W4A8 group-wise weights, integer nonlinear engines, descriptor DMA); the hybrid GEMV mode buys nothing at 23.87 bytes per cycle against 10,240 products per cycle. What remains distinctive is the open golden model and nonlinear RTL, the fanless 5 W M.2 envelope and a 15 to 16 mm² 16nm-class die. The product owner should weigh an ECO on REQ-IF-003 (for example 64-bit LPDDR5X) before S6; that is a business decision outside this gate.

## Rubric

| # | Criterion | Score | Justification |
| --- | --- | --- | --- |
| 1 | State-of-the-art coverage | 3 | 15 REF rows, 16 techniques, six competitor architectures as REF rows and an edge-LLM levers table (`sota-survey.md:20-34`, `:53-68`, `:107-112`); eight rows verified against their sources. Missing: the 2025 to 2026 LLM co-processors with in-package or PIM DRAM that attack this design's binding constraint, licensable NPU IP and ISSCC edge-LLM silicon; 10 of 15 rows unpinned; SAKURA-II confidence too high (`:30`) |
| 2 | Candidate diversity and selection rigour | 3 | Three candidates plus the DP-04 ablation, arithmetic and weight test correct (`architecture-selection.md:25-35`, `:59`); but CAND-01 and CAND-02 are identical in the model (`design-space.md:55`, `perf/arch.toml:68-119`), the lead rests on two judgement criteria (`architecture-selection.md:52`, `:57`), and the selected organisation's defining GEMV mode has no modelled benefit at this bandwidth (`design-space.md:55`, A11 `:102`) |
| 3 | Specification compliance | 3 | Operating point exactly at SPEC-003 and SPEC-095 (`design-space.md:11`); 14 KPIs pass with at least 19.9 % margin at the supply plane (`performance-model.md:17-30`); allocation complete. But REQ-PWR-001/007's maximum is not shown at any credible maximum activity (spot check b), REQ-NUM-005/006 accuracy is unshown for the implemented numerics (B1), and REQ-PERF-002 rests on an ISA Req cell (`performance-model.md:35`) |
| 4 | Model fidelity | 3 | Engine version 3 with per-operator time, the W4A8 rate, engines, supply-plane power and hot leakage; every number I re-derived matches (spot check b). Against: the maximum-power coupling to utilisation and a pessimistic corner that lowers power (`design-space.md:62`); uncosted group-scale multipliers (`design-space.md:92`); prefill spill traffic unmodelled (`workload-analysis.md:12`); no cycle-level cross-check (`performance-model.md:57`) |
| 5 | Numerics and golden-model coverage | 3 | Golden coverage is strong: UINT16 softmax with per-lane cumulative rounding, production-size vectors, row sums, 153 tests and my independent checks all pass (`numerics.md:29-30`, `:45-47`; spot check d). But accuracy evidence is for a different pipeline (per-token dynamic activations, BF16 scales, float residual) and is deferred to S7 after G3 freezes the numerics (`numerics.md:60-61`, `verification-plan.md:51`) |
| 6 | ISA, programming model and HW/SW partition | 4 | Descriptor rings with versioning, decoupled queues, a compiler mapping for every operator, costed host fallbacks and a Partition with states (`isa.md:11-14`, `:48-65`; `architecture-spec.md:64-78`). Conditions: no command for dynamic activation quantisation; the INT16 logits that TOKEN.OUT returns have no producing op or golden function (`isa.md:64`) |
| 7 | Micro-architecture completeness | 3 | 36 sub-blocks and 115 ports with checked peers, DVFS and throttle clocking, a gated DDR domain with retention, and registers consistent with clocks and ISA (spot check e). Gaps: group-scale placement and cost (`microarch-spec.md:19-20`), no switch acknowledge, missing resets for three block-clock pairs, pilot RoPE table source unstated, no power limiter, UPF retention as a core latch (`top.upf:39-40`) |
| 8 | Verification, DFT and physical-design plans | 4 | 55 VP rows over every block and Must REQ, golden-model-driven benches, formal CDC, power-aware simulation, emulation throughput (`verification-plan.md:24-78`); DFT with pilot scan unlock, production scan, ATPG, MBIST, IJTAG and power-domain tests (`dft-plan.md:19-31`); pilot fit with 18.7 % headroom (`pd-plan.md:38`). Conditions: no pre-silicon maximum-power analysis (VP-027 is silicon, `verification-plan.md:50`); VP-028 runs MMLU through a pure-Python golden model (`:51`), impractical; production die fit 3.6 % without switch or channel area (`pd-plan.md:44`) |

## Checklist G3

Automated items G3-A1 to G3-A19: pass (`npu-gate check G3`, 19/19).

| Item | Result | Evidence |
| --- | --- | --- |
| G3-H1 State of the art covered | **fail** | Competitors and open-source, research and Hot Chips designs covered (`sota-survey.md:20-34`, `:91-101`); missing the LLM co-processor class with in-package or PIM DRAM published before as_of (RK1820/RK1828, 2025-12-30; DX-M2, 2026-12-03), licensable NPU IP briefs and ISSCC edge-LLM chips, neither surveyed nor named as gaps (`sota-survey.md:13`) |
| G3-H2 Sources pinned and dated | pass (advisory) | `npu-source check` green; arXiv URLs are stable; vendor pages not pinned (`sota-survey.md:14`); publications all before as_of; REF-sakura-ii should be Low (`:30`, `:137`) |
| G3-H3 Candidates genuinely different | pass (advisory) | Dataflow and organisation differ (`architecture-selection.md:19-21`), all in RUN-3055ae71f6; but CAND-01 and CAND-02 are one design point to the model (`design-space.md:55`) |
| G3-H4 Criteria reflect the SRS priorities | pass (advisory) | Every criterion cites REQ IDs, weights justified (`architecture-selection.md:11-13`, `:25-35`), modelled criteria scored from runs (`:49-56`); the deciding criteria 4 and 9 are provenance and flexibility judgements (`:52`, `:57`) |
| G3-H5 Selection ADR | pass | Options for every candidate and DP-04, runner-up and why it lost, consequences and risks, cites the selection and the sweep (`ADR-0005-architecture-selection-hybrid-array.md:15-33`, `:41-43`) |
| G3-H6 Dataflow and sizing justified | pass (advisory) | Decode sized by bandwidth and bytes per token (`roofline.md:102`, `workload-analysis.md:153`); SRAM sizing not checked against prefill tiling (`workload-analysis.md:12` against `architecture-spec.md:50`) |
| G3-H7 Fits the S3 budget | pass (advisory) | 15.33 mm² under 18, 4.003 W under 4.5, peak equal to SPEC (`design-space.md:46-49`); changed S3 leaves (MAC array 0.5 to 1.69 mm² of cells, NPU power 1.5 to 2.5 W, die 13 to 15.33 mm²) are not recorded as such in an ADR (`ppa-budget.md:172`; `block-budget.md:45`, `:62`) |
| G3-H8 Tile fit | pass | 126,508 µm² of cells in 0.3111 mm² at 50 % (`pd-plan.md:14-15`, `:36-38`; `block-budget.md:24`) |
| G3-H9 KPI margins credible | **fail** | KPI-09 is met only at the 0.6 utilisation of the performance model (`perf/arch.toml:30`, `performance-model.md:38`); 5.0 W is reached at 0.82, and the pessimistic energies at 0.6 give 5.27 to 5.84 W (spot check b); the pessimistic corner lowers utilisation (`design-space.md:62`); the plane is right (`perf/kpis.toml:93`) and prefill and decode are both covered |
| G3-H10 Numerics accuracy | **fail** | Softmax LSB below 1/(2 x 4,096) and row sums recorded (`numerics.md:12`, `:47`); but no cited result or measurement covers static per-column activation requantisation, an INT8 residual stream, UINT8 relative group scales and Q3.4 logits (`isa.md:13`, `numerics.md:26`, `:34`, `:60-61`); measured only at S7 (`verification-plan.md:51`) |
| G3-H11 Golden-model coverage | pass (advisory) | Every data-transforming command has a measured golden function at production size (`isa.md:21-44`, `numerics.md:21-39`, `golden-model.md:59`); advisory: RoPE vectors without Llama 3 scaling (spot check d) and the INT16 logits path (`isa.md:64`) |
| G3-H12 ISA reviewed against compiler needs | pass (advisory) | Dated compiler-engineer review (`isa.md:72`); every operator mapped (`isa.md:48-60`); advisory: dynamic activation quantisation and the INT16 logits producer |
| G3-H13 Accountable sign-off | pass | Chief-architect review dated 2026-12-17 (`architecture-spec.md:92`); ADR-0005 deciders (`:5`) |
| G3-H14 Change control configured | pass | G3 freeze globs in `config/gates.toml:185`; user acceptance is the main session's |
| G3-H15 Evidence tags | pass | 0 untagged numbers; `npu-perf check` green |
| G3-H16 Risks updated | pass (advisory) | RISK-015 to RISK-026 (`risk-register.md:41-52`); RISK-022's mitigation wrong (finding f1) |
| G3-H17 Security allocation | pass | REQ-SEC-001/002 on BLK-ctrl `otp_boot` (`architecture-spec.md:43`, `microarch-spec.md:47`) |
| G3-H18 Safety mechanisms | n/a | automotive off |
| G3-H19 Partition consistent with the power states | pass (advisory) | Every function on a block powered in its states (`architecture-spec.md:66-78`, G4-A7 green); host fallbacks run while the host is awake (`isa.md:64`); the D3hot firmware attribution is wrong, the hardware wake path is right (spot check e) |

## Checklist G4

Pre-review: G3 is not passed. Automated items G4-A1 to G4-A14: pass (`npu-gate check G4`, 14/14).

| Item | Result | Evidence |
| --- | --- | --- |
| G4-H1 Features final | pass with conditions | Sub-blocks implement the architecture spec (`microarch-spec.md:16-53`); conditions C1 (group-scale placement and cost, `:19-20`), C7 (pilot RoPE rows: the latch store is fully allocated to activations and KV, `architecture-spec.md:52`), C8 (INT16 logits) |
| G4-H2 Ports frozen | pass with conditions | Peers checked by G4-A4; DRAM, PCIe sideband and wake pins present (`microarch-spec.md:116-130`); dated sign-offs (`:197-198`); condition C2: no power-switch acknowledge inputs, clock and reset distribution not in the Port table, no compiler-engineer review of firmware-facing ports (`msi_req`, `irq_out`) |
| G4-H3 Registers reviewed for firmware | pass | Compiler-engineer sign-off (`register-map.md:96`); `regmap.py --check` clean, no drift; RW1C causes (`:24`, `:56`); RDL compile not possible (PeakRDL absent) |
| G4-H4 Clock, reset and CDC strategy | pass with conditions | Every crossing has a fitting synchronizer (`clock-reset.md:41-56`); rules for levels, buses and resets (`:69-71`); condition C3: resets missing for three block-clock pairs (spot check e) |
| G4-H5 Power intent matches the power states | pass with conditions | Domains and sequences match the states (`power-intent.md:17-29`), checks clean; condition C6: UPF retention as a core latch with no IO supply and no switch acknowledge (`top.upf:29-40`); state of CS, CK, CA pads unstated |
| G4-H6 Block budgets close | pass with conditions | Area, maximum and decode trees close and tie to the S3 roots (`block-budget.md:44-87`, roll-up `:93-106`); condition C4: no idle or retention block tree; the MAC leaf omits the group-scale multipliers (`:45`) |
| G4-H7 Verification plan covers the design | pass with conditions | Every block and Must REQ covered with method, goal and stage (`verification-plan.md:24-78`); condition C5: no pre-silicon maximum-power analysis, VP-028 impractical and too late |
| G4-H8 DFT plan fits the pilot | pass | Pilot scan through shared pins after an unlock, ATPG ≥ 95 %; production ≥ 99 % stuck-at, ≥ 90 % transition (`dft-plan.md:21-31`) |
| G4-H9 PD plan fits the tile | pass | 8x2 die box 1,378.16 x 225.76 µm (`pd-plan.md:30`; `tt-sky130-tile-sizes.txt` 8x2 row), 50 % utilisation, 18.7 % headroom, 8/8/8 pins plus clock and reset (`pd-plan.md:23`) |
| G4-H10 Change control configured | pass | G4 freeze globs in `config/gates.toml:221` |
| G4-H11 Evidence tags | pass | 0 untagged numbers in `docs/architecture-and-plan` |
| G4-H12 Risks updated | pass | RISK-020 to RISK-026 cover softmax timing, array timing, CDC, gating and PHY IP (`risk-register.md:46-52`) |
| G4-H13 Safety in the micro-architecture | n/a | automotive off |

## Blocking items

- **B1 (G3-H10) Accuracy of the implemented numerics.** The only accuracy evidence is Meta's SpinQuant result (`numerics.md:60`), measured with per-token dynamic 8-bit activations (`ADR-0002-numerics-w4a8-and-int8.md:11`), BF16 group scales and floating-point residual, norm and softmax. The datapath uses static per-column requantisation (`isa.md:13`), an INT8 residual stream (`numerics.md:34`), UINT8 relative group scales (`numerics.md:26`) and Q3.4 INT8 logits (`numerics.md:12`), and the measurement is deferred to S7 (`verification-plan.md:51`) although G3 freezes `model/**` and the numerics (`config/gates.toml:185`). Needed before G3: a bit-faithful, vectorised fake-quant evaluation of Llama 3.2 3B and 1B MMLU 5-shot with exactly this pipeline (and YOLO11m/ResNet50 at INT8), or an ISA and numerics change that adds per-token dynamic activation quantisation, with the result in `numerics.md`.
- **B2 (G3-H9) Maximum module power.** KPI-09 evaluates "any workload" at the performance model's average utilisation 0.6 (`perf/arch.toml:30`, `performance-model.md:24`, `:38`, `:46`); the same constants exceed 5.0 W at 0.82, the pessimistic energies exceed it at 0.6, and the pessimistic corner hides this by lowering utilisation (`design-space.md:62`). There is no power or current limiter (the throttle acts on temperature, `clock-reset.md:63`). Needed: evaluate REQ-PWR-001/007 at the highest credible activity (utilisation 1 at the W4A8 rate, with the per-operation energy split by rate and stated) at nominal and pessimistic energies, or add an activity or current limiter with its registers, ports and a VP row and show the KPI under it; correct RISK-022 (`risk-register.md:48`).
- **B3 (G3-H1) Survey completeness.** Add, or name as gaps with reasons, the LLM co-processors with in-package or PIM DRAM published before as_of (Rockchip RK1820/RK1828, DEEPX DX-M2), licensable NPU IP (for example Arm Ethos, Synopsys NPX, Cadence, Ceva, Expedera) and ISSCC edge-LLM chips; record the competitive risk of the frozen 34.1 GB/s interface in the risk register. Documentation only; the selection need not change.

Conditions (G4 pre-review, and for S6 entry):

- C1 Decide where the group-scale multiply sits (per PE, as RISK-023 and `operand_fe` imply, or on a drain path) and add its area and timing to `design-space.md:92`, `perf/arch.toml:24` and the BLK-mac-array leaf (`block-budget.md:45`).
- C2 Port table: power-switch acknowledge inputs, the reference-clock and reset distribution, and a compiler-engineer review of `msi_req`/`irq_out`.
- C3 Reset rows for BLK-host-if (`clk_npu`, `clk_osc`) and BLK-ddr-ctrl (`clk_npu`).
- C4 Idle and retention block trees (PD_AON leakage against the 40 mW leaf; D0-idle at hot against 400 mW).
- C5 A gate-level maximum-power analysis VP before tapeout; make VP-028 executable (vectorised bit-exact emulator) and run it before G3 (B1); state the STA corner set.
- C6 UPF: the PHY IO supply and its retention mode, switch acknowledge, a power-state table; the CS, CK and CA pad states in self-refresh.
- C7 Pilot: where the RoPE cos and sin rows come from (no DRAM; the 3,072 latch bits are allocated to activations and KV).
- C8 ISA: the op and golden function that produce the INT16 logits TOKEN.OUT returns (`isa.md:64`).
- C9 Selection hygiene: show a modelled benefit of the GEMV mode (for example decode power with clusters gated) or prefer the simpler CAND-01; record the changed S3 leaves in an ADR (G3-H7).

## Since round 1

Written after the scores and verdicts above, from `evals/reports/phase2/architecture-review/edge-llm-m2.md` (round 1: G3 fail, G4 fail, 25/40 as 2, 3, 4, 3, 2, 4, 3, 4), `evals/reports/phase2/review-edge-llm-m2.md` (first review) and `examples/edge-llm-m2/quality/phase2-findings.md` (the authors' rework log). Round 2: G3 fail, G4 pass with conditions (pre-review), 26/40 as 3, 3, 3, 3, 3, 4, 3, 4.

**Fixed, confirmed in the evidence**

- Softmax at production context (round-1 G3-H10): UINT16 output with per-lane cumulative rounding, a row-length guard and row-sum records; my 4,096- and 4,034-key probes keep their mass (spot check d).
- Golden coverage (G3-H11): golden functions and vectors for CONV, EWADD, POOL, the causal mask, the SwiGLU gate and the probability-value product; vectors at production sizes; `golden_coverage` and `isa_numerics_mapped` pass.
- KPIs (G3-H9, round-1 item): KPI-16 and the KPI-02 proxy retired; KPI-09 now at the W4A8 rate with hot leakage at the supply plane (`perf/kpis.toml:84-93`).
- Selection (G3-H4): criterion 1 re-based on the run with equal scores, criterion 7 no longer circular (`architecture-selection.md:49`, `:55`).
- Survey (G3-H1, G3-H2): six competitor architectures as REF rows, TECH-12 to TECH-16, the 2024 to 2026 levers table, REF-coral-npu rated Low (`sota-survey.md:24`, `:28-33`, `:107-112`).
- Operating point: DP-02 is now the frozen 5,120 MACs; round 1's 6,144 MACs exceeded SPEC-003 (`design-space.md:11`). Decode bytes use the datapath's 4.71 and 5.05 bits (`perf/model.toml:33`, `:115`).
- Dated chief-architect review on the architecture spec (G3-H13, `architecture-spec.md:92`).
- G4: 148-byte operand ports; LPDDR4X CKE, CS, RESET_n, DMI and ZQ and the Tiny Tapeout `ena`; dated port and register sign-offs; ring head and completion, firmware and OTP registers, `ROPE_BASE`/`ROPE_CFG`, P.MODE; production maximum and decode power trees; DVFS and throttle clocking (ADR-0008); STA, EWADD, POOL, emulation and retention VP rows; pilot test-mode unlock; S5 risks RISK-020 to RISK-026; the JTAG read crossing; CONV padding and groups and GEMV formats; DP-03's cores counted; no `quality/` file cited by a project document; the golden run command now redirects Hypothesis storage.

**Not fixed or only partly fixed**

- G3-H7: the growth of the S3 leaves (MAC array 0.5 mm² to 1.69 mm² of cells, NPU maximum power 1.5 W to 2.5 W, die 13 to 15.33 mm²) is still not recorded as such in an ADR; the authors mark it closed.
- Ten REF rows remain unpinned (network policy), as in round 1.
- The `.hypothesis/` folder written by the old command (2026-12-16 01:23) is still in the project root (git-ignored, harmless to the gates).
- Group-scale accuracy: measured as an encoding error only; MMLU still open (RISK-019, VP-028), as the authors say.

**Claims the evidence does not support**

- KPI-09 as an "upper bound" (`design-space.md:39`, `performance-model.md:38`, `:46`) and the authors' "Closed" for G3-H9: it is an average at utilisation 0.6; 5.0 W is exceeded at 0.82, and at 0.6 with the pessimistic energies; the pessimistic corner lowers power by lowering utilisation (B2).
- RISK-022's "the thermal throttle of REQ-REL-002 caps power" (`risk-register.md:48`): the throttle responds to junction temperature, not supply current.
- "G3-H7 Closed": the per-MAC area also omits the group-scale multiply that RISK-023 says each PE holds (`design-space.md:92`, `risk-register.md:49`).
- "G3-H1 Closed": the competitor rows are there, but the LLM co-processors with in-package or PIM DRAM published before as_of, and licensable NPU IP, are neither surveyed nor named as gaps (B3).
- "A 3.2 % scale error on a group is smaller than the ±7 % step of a 4-bit weight" (`numerics.md:61`): a group-scale error is systematic across the group's 32 weights, not comparable with independent rounding, and is no accuracy evidence.
- "G4-H6 Closed": only the maximum and decode trees exist; ADR-0007's case rests on the standby budget, which has no block tree.
- The 0.5 GHz decode point "halves the NPU's dynamic power" (`ADR-0008-dvfs-and-throttle-clocking.md:11`, from the frozen power states): without voltage scaling (ADR-0008 Consequences) the energy per operation is unchanged and only the clock tree's power falls; no KPI relies on it.

**New in this review**

B1 (static per-column activation scales, INT8 residual and Q3.4 logits against an accuracy result measured with per-token dynamic activations), B2 (utilisation coupling of the maximum-power KPI), B3 (in-package and PIM DRAM co-processors, IP vendors), the uncosted group-scale multipliers, missing resets and switch acknowledges, the UPF retention rendering, the pilot RoPE table, the INT16 logits path, D0-idle at hot, the missing Llama 3 RoPE scaling in the vectors and the impractical VP-028.

**Score changes.** Criterion 1 rises (2 to 3: competitor rows and levers). Criterion 5 rises (2 to 3: the golden model is now strong; the accuracy evidence is not). Criterion 3 falls (4 to 3): round-1 deductions are fixed, but the maximum-power proof and the accuracy evidence for the implemented numerics, both present in round 1 and not scored then, are now found wanting; the drop reflects review depth, not a regression. Criterion 7 stays at 3: round 1's gaps are fixed, smaller ones remain (C1 to C3, C6 to C8). The G4 pre-review moves from fail to pass with conditions.

## Harness defects noticed

Plugin problems, separate from the project's.

- **D1 Phase roofline is not an upper bound when `rates` exist.** `roofline.md:13` reports an effective 11,134 GOPS against an attainable 6,144 GOPS for WL-02. At the start of this review the contract called the phase roofline an upper bound without qualification; an edit made during the review (09:54 UTC) now limits that claim to base-rate phases and lists the rest as a known limit (`docs/dev/phase2-contract.md:387`, `:393`). The engine is unchanged: the Roofline table still misstates the bound of every W4A8 phase.
- **D2 No maximum-activity power.** `power_w` is energy over the phase time at the assumed utilisation, so a "maximum power" KPI scales with a performance assumption; `kpis_met` and the design-space guidance accept it, and a pessimistic corner that lowers utilisation lowers power. Suggest a `peak_power_w` (utilisation 1 per engine) metric for maximum-power requirements, or a lint warning when a power KPI cites a `Must` maximum requirement.
- **D3 No per-precision peak metric.** `peak_tops` is the base rate only, so REQ-PERF-002 (W4A8 peak) can be "covered" only by an ISA row's Req cell (`performance-model.md:35`; contract §6 `kpis_met`), a weak cover for a throughput requirement. The edit made during this review documents it as a known limit (`phase2-contract.md:394`); it is not fixed.
- **D4 `npu-lint` does not compile SystemRDL.** `lib/npu_harness/lint.py:329-355` checks braces and an `addrmap` only and never calls PeakRDL, while G4-H3 reads "the SystemRDL compiles where PeakRDL is installed (`npu-lint` is clean)" (`checklists.md:161`); the output does not say compilation was skipped.
- **D5 `upf_draft.py` io-retention rendering.** It writes `set_isolation ... -clamp_value latch -location parent` on the always-on supply (`top.upf:39-40`) with no IO supply, switch acknowledge or power-state table; a reader may take a core-side latch for pad retention.
- **D6 Read-only what-ifs refused.** `npu-perf sweep --no-record --arch <file outside the project>` stops with "is outside the project", so a reviewer cannot test an assumption without writing into the project.
- **D7 `clocks_valid` does not check reset coverage** per block and clock: the three missing block-clock resets (spot check e) pass G4-A6.
- **D8 Golden template RoPE lacks Llama 3 frequency scaling** (`skills/python-golden-model/templates/model/npu_golden/rope.py`, copied unchanged into the project), so "Llama 3.2 geometry" vectors are generated with the wrong table.
- **D9 Cache in the plugin template.** `skills/python-golden-model/templates/model/npu_golden/__pycache__/` exists (two `.pyc` files dated 2026-12-17 08:02 and 08:05, before this review), and could be copied into projects with the template.
- **D10 `npu-lint` on a directory** still reports "1 file checked, 0 problems" for `rtl/regs/` (7 files), as the first review reported.

Already reported by the authors (`quality/phase2-findings.md`): D1 is their R2-3 and D3 their R2-6, both now documented as known limits but not fixed; D9 is their round-1 item 10, still present. Round-1 harness defects fixed in 0.6.0, as far as this project shows: golden coverage, row sums and ISA-to-numerics mapping (G3-A18, G3-A19); exact KPI targets; per-precision rates, engines and per-point utilisation; `analysis` VP rows at G4; `npu-state as-of` for stage dates; `npu-trace evidence` on directories without flagging `allocation.md`; the pilot UPF (`--pilot`); the G4-before-G3 warning; `regmap.py` RDL drift. Still partial: unpinned sources warned only in the G3-A4 detail (`npu-source check` stays green); `block_budget_valid` still needs only area rows; the gate-reviewer allowlist still forbids `npu-perf kpi` and `sweep` outright (`agents/gate-reviewer.md:24`) although `--no-record` now exists, which this review needed.
