# Architecture review: client-npu-ip (main stage 2, S4 and S5)

Independent fresh-eyes review of `examples/client-npu-ip` (product kind IP block, segment client, pilot open-shuttle TTSKY27a on sky130, fixed 4x2 tile, commercial, automotive off, as_of 2026-12-14, stage S4 with G3 open). Evidence only: the project files, read-only CLI output and the cited sources. The project's `quality/` folder (author-side notes) was not used. Reviewed 2026-12-16.

## Summary

| Gate | Verdict | Automated | Required human items failing |
| --- | --- | --- | --- |
| G3 Architecture review | **fail** | 17/17 pass | G3-H1, G3-H4, G3-H9, G3-H10, G3-H11, G3-H12 |
| G4 Micro-architecture review (pre-review: G3 not passed) | **fail** | 14/14 pass | G4-H1, G4-H2, G4-H3, G4-H5, G4-H7 |

**Rubric total: 20 / 40** (3, 3, 3, 2, 1, 3, 2, 3).

The architecture choice is sound and defensible for an entry-tier licensable client NPU MVP. It is a 64x64 weight-stationary array with fixed-function non-GEMM engines, a descriptor DMA and a RISC-V control core. It survives a priority-faithful re-weighting of the selection, and every modelled production KPI passes with at least 12% margin. The proof of the architecture is what fails:

- The golden model and numerics stop at toy sizes and INT8 inputs. At the production attention row length, the UINT8 softmax drops all probability mass. The 16-bit activation path of the main LLM workload has no golden function.
- The survey labels a disclosed competitor architecture (Qualcomm Hexagon) as a gap.
- Several KPI margins rest on favourable modelling choices: power at 0.5 utilisation against a cap stated at peak, a 1.4 GHz design clock above the frozen spec, and a contradiction about the W4A16 rate.
- The S5 documents are structurally green but have real defects: the UPF puts the whole SRAM in the retained domain, the doorbell can't wake the core in Retention, ports have no counterparts, and no sign-offs exist.

## Automated results

| Command (all with `--project-dir examples/client-npu-ip`) | Result |
| --- | --- |
| `npu-gate check G3` | 17/17 pass. `sota_survey_valid` warns that REF-tpu-v1, REF-eyeriss-v2, REF-intel-npu4, REF-amd-xdna2 and REF-samsung-5nm-npu rest only on unpinned URLs. `allocation_complete` warns "not yet carried: REQ-PROC-002". `kpis_met`: "14 KPIs pass at DP-01 and the pilot DP-51 with margin >= 10 % (1 exact)" |
| `npu-gate check G4` | 14/14 pass; "warning: G4 cannot be recorded as passed or waived until G3 is passed" |
| `npu-perf check` | 8 cited runs ok and fresh. `npu-perf runs` also lists an uncited stale kpi run, RUN-0351cd64f0 (stale on `perf/pilot/kpis.toml`) |
| `npu-source check` | 5 sources present and unchanged (gemmini-configs, gemmini-readme, nvdla-nv-small-spec, vta-config, coralnpu-overview) |
| `npu-trace allocation` | 63 REQs; "Unallocated Must hardware requirements: none"; "Testable Must requirements without a VP row: none"; REQ-PROC-002 not carried. Must REQs carried only by a block, with no KPI or VP: REQ-CLK-001, REQ-CLK-002. Carried only by a KPI: REQ-PWR-001, REQ-PWR-002, REQ-PERF-011 |
| `npu-trace evidence docs/architecture-and-plan` | 19 files, 132 numeric prose lines, 1 untagged: `allocation.md:73` (a generated file) |
| `npu-trace validate` | 35 files, 0 errors, 0 warnings |
| `npu-lint` on `perf/*.toml`, `perf/pilot/*.toml`, `perf/sensitivity/*.toml`, `constraints/upf/top.upf`, `rtl/regs/*.rdl` (13 files) | 0 problems each. PeakRDL/`systemrdl` is not installed, so the RDL was not compiled |
| `regmap.py --check` | 40 registers, 0 errors, 0 warnings; 5 RDL files compared, no drift |
| `upf_draft.py --check` | 4 domains, 0 errors |
| Golden-model tests, run from a temp dir with `PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider model/tests` | 79 passed in 0.78 s. No cache was left in the project. The pre-existing `.hypothesis/` at the project root dates from 01:22 UTC, before this review |

## Spot checks

### REF rows against their sources

| REF row (sota-survey.md) | Checked against | Result |
| --- | --- | --- |
| REF-gemmini (line 22): 16x16 mesh, Dataflow.BOTH, SInt8 in, SInt32 acc, 256 KiB scratchpad, 64 KiB accumulator | Pinned `gemmini-configs.scala:23-46` | **Confirmed** (meshRows/meshColumns 16, `Dataflow.BOTH`, `CapacityInKilobytes(256)` and `(64)`) |
| REF-coral-npu (line 27): 4-wide scalar, RVV VLEN 128, 2 vector MAC units, experimental matrix PE array INT8/FP32/BF16, 8 KB ITCM / 32 KB DTCM up to 1 MB | Pinned `coralnpu-overview` p.1 (`npu-source find`) | **Confirmed** ("4-wide dispatch", "`VLEN=128`", "2x VMUL/MAC", "INT8/FP32/BF16 GEMM", "8KB ITCM / 32KB DTCM ... up to 1MB") |
| REF-tpu-v1 (line 21): 65,536 8-bit MACs, 92 TOPS, 28 MiB on-chip, Process and TOPS/W n/a | arXiv 1704.04760 abstract (WebFetch) | **Confirmed**. The abstract states all three numbers and gives no node or absolute TOPS/W, so `n/a` is honest |
| REF-samsung-5nm-npu (line 30): 5 nm, about 6,000 MACs, 8-bit, 13.6 TOPS/W | EE Times Japan ISSCC 2021 preview, paper 9.5 (WebFetch) | **Confirmed** (5 nm, 6000 MACs, 8-bit, 13.6 TOPS/W, 623 inferences/s). This is a secondary source, so Medium confidence is right |
| REF-vta (line 25), extra check: 16x16 at batch 1, INT8/INT32, 32/256/128/32 KiB buffers | Pinned `vta-config.json:4-12` | **Confirmed** (LOG_BLOCK 4, LOG_BATCH 0, log buffer sizes 15/18/17/15) |

### KPIs re-derived by hand (contract §5.3 formulas, from the TOML inputs)

- **Production, KPI-03 (WL-01 decode, DP-01).** Weights: 32 × (3072×5120 + 3072×3072 + 3×3072×8192) + 200064×3072 = 3,835,822,080 parameters × 4 bit = 1917.9 MB. KV reads at the mean context of 256 tokens: 32 × 2 × 8 × 128 × 256 × 2 B = 33.55 MB, plus a 0.13 MB append, for 1951.6 MB per token in all. Decode ops are 7.772 GOP, so intensity is 3.98 op/B. Attainable throughput is min(11,468.8 × 0.5, 3.98 × 64) = 254.9 GOPS, which is memory-bound, giving **32.79 tokens/s**. The margin is **173.3%** against `performance-model.md:23` (32.79, 173.3). **Match.**
- **Production, KPI-09 (WL-11 power).** 8.18 GOP and 7.346 MB, compute-bound at 5734.4 GOPS, so 1.4265 ms per inference. Energy is 8.18e9 × 0.11 pJ + 7.346e6 × 2 pJ + 50 mW × t = 0.986 mJ, giving **0.6911 W** (`performance-model.md:29`). **Match.** The same formula at full array activity (utilisation 1.0) gives 1.332 W, an 11.2% margin. With the pessimistic constants of `perf/sensitivity/arch-pessimistic.toml` it gives 1.98 W, which fails. See G3-H9.
- **Pilot, KPI-54 (WL-13 prompt, DP-51).** Linear layers are 2 × 3072 weights × 16 tokens = 98,304 op. Causal attention is 4 × 16 × 136 = 8,704 op. Non-GEMM operators add 13,480 op, matching the RUN-cbb26185f3 rows, for 120,488 op in all. At 16 × 2 × 50 MHz × 0.5 = 0.8 GOPS (compute-bound, since intensity 33.6 × 0.05 = 1.68 GOPS is higher) this gives **0.1506 ms**. KPI-53: (120,488 × 1.875 pJ + 3,584 B × 20 pJ) / 0.1506 ms + 4.5 mW = **6.476 mW**. Both match `performance-model.md:33-34`.

### Technology constants (`perf/arch.toml:12-21`, basis `design-space.md:13`, A1-A4)

| Constant | Value | Source | Plausibility for a 5 nm-class node |
| --- | --- | --- | --- |
| area_per_mac_um2 | 97.66 | S3 leaf 0.40 mm² / 4096 (6,500 transistors per MAC at 60% of N5's 138.2 MTr/mm², `ppa-budget.md` A10) | Plausible for an INT8 MAC with INT4 and FP16 modes. The value is **circular**: the S3 budget leaf becomes the constant and then the KPI, so KPI-11 cannot fail by construction |
| area_per_kb_sram_um2 | 268.6 | S3 leaf 0.55 mm² / 2048 KiB (about 29.8 Mib/mm² including halo) | Slightly optimistic for 16 banks of 16 B per cycle at 1.4 GHz. Same circularity |
| energy_per_op_pj | 0.11 | 0.16 pJ/MAC (an S3 estimate) + SRAM | Plausible, but `design-space.md:63` calls it "conservative against measured 5 nm silicon" by comparing it with REF-samsung-5nm-npu. That NPU is feature-map-sparsity-aware (TECH-09) at unstated voltage, so the comparison does not support the claim |
| energy_per_byte_dram_pj / static_power_mw | 2.0 / 50 | NPU-side AXI and DMA; S3 clock and leakage leaf | Plausible. Core-rail power matches REQ-PWR-001 and REQ-PWR-002, which name the NPU rail, so leaving `regulator_efficiency` at its default 1 is correct |
| utilization | 0.5 | Workload catalogue sanity value, not derived from a mapping | Optimistic for ResNet-50 next to measured client NPUs (19-24% in SingleStream, `benchmarks.md:53`). Tracked by RISK-017 and the pessimistic run RUN-efc4f093bb |
| clock (DP-01) | 1400 MHz | `design-space.md:68` A7, inferred from REF-intel-npu4 at about 1.95 GHz | Plausible on N5, but 12% above the frozen REQ-CLK-001 1.25 GHz (`srs.md:145`), and it is the only source of the peak-KPI margin |
| Pilot constants (`perf/pilot/arch.toml:14-20`) | 2,750 µm² per PE; 1.875 pJ/op at 1.8 V | ADR-0001 gate count | The area is plausible for Sky130 HD. The energy may be optimistic by up to about 1.5x (my estimate is 2 to 2.5 pJ/op), but KPI-53 has 35% margin. The pilot point correctly uses Sky130 constants |

### Selection weights and rejection reasons (`architecture-selection.md`)

- **Weighted totals recomputed by hand:** CAND-01 8.10, CAND-03 7.80, CAND-04 7.20, CAND-02 5.80, all equal to lines 19-22 and 60-63. The sensitivity claims at line 51 (7.95, 7.70 and a tie at 8.10) also check out.
- **Weights against priorities.** Criteria made only of Must REQs carry 0.55 of the weight. The mixed criterion carries 0.05, and Should-only criteria carry 0.40. Two Should criteria take the joint-top weight of 0.15: non-GEMM (REQ-NUM-008 and -009, both Should) and area (REQ-AREA-001, Should). The Must criteria for decode (REQ-PERF-003), power (REQ-PWR-001 and -002), interface (REQ-IF-001) and pilot sit at 0.10. The justification at line 12 ("the non-GEMM differentiator first, with area as the licensee's hard limit") contradicts `mrd.md:61`, where the MRD explicitly dropped "transformer operations in hardware" as a differentiator. Area is a Should in both MR-017 and REQ-AREA-001, not a hard limit.
- **Re-weighting.** With Musts at 0.15 each, compute at 0.05, non-GEMM and area at 0.075 each and contexts at 0.05, CAND-01 scores 8.20 and CAND-03 7.93. **The decision stands.**
- **Rejection reasons:**
  - CAND-04 breaks REQ-IF-001's two managers: **holds**.
  - CAND-02's REQ-PERF-001 miss rests entirely on an unsourced 1.0 GHz clock (`design-space.md:66` A5: "no surveyed source states a Coral NPU clock"), so it is **weak**. Its pilot-fit miss (line 48, A9) **holds**: a RISC-V vector core cannot fit in 0.087 mm² of Sky130.
  - CAND-03's fallback rationale rests on an estimated 0.10 mm² delta (A4) and an unmodelled utilisation penalty (A7). DP-04 models identically to DP-01 (`design-space.md:25`).

## Competitiveness

CN-4K figures are modelled at DP-01 (RUN-127ac47f23 and RUN-15fde73ddd). Competitor figures come from S2 (`competitors.md`, `benchmarks.md`) and are published or measured, often under different conditions.

| Metric | CN-4K (DP-01, model) | S2 competitors (row) | Reading |
| --- | --- | --- | --- |
| Peak INT8 TOPS | 11.47 per core; 45.88 for four cores (selection A6) | Intel NPU 4 48, NPU 5 50, XDNA 2 50 to 60, X Elite 45, X2 Elite 80, CIX P1 28.8 (`competitors.md:22-29`); Ethos-U85 4, Quadric QC Perform 28, VeriSilicon 40, Cadence Neo 80, NPX6 250 (`:30-35`) | Entry tier by design (MVP-scaled, `srs.md:33`): about a quarter of Copilot+ class. The four-core 40+ TOPS claim (REQ-PERF-011, Must) is not architected |
| Decode, implied weight-read GB/s | 62.9 (32.79 tokens/s × 3.836 B × 0.5 B), bounded by an assumed 64 GB/s sustained | Intel NPU 4 64.9 (BM-01), X Elite 42.5 (BM-03), X2 Elite 88.8 (BM-04), Phi Silica 38.0 (BM-11), phone CPU 31.6 (BM-12) (`benchmarks.md:32-43`) | At par with shipping NPUs only if the licensee gives 64 GB/s. At 34 GB/s (DP-06) it is 17.42 tokens/s, still above the 12 tokens/s target. For an IP, decode is the licensee's DRAM, not the core |
| TTFT, short prompt | 144.7 ms for a 128-token Phi-4-mini prompt (289 ms if W4A16 runs at half rate) | Phi Silica 230 ms on a 40+ TOPS NPU (BM-10) | Competitive on paper |
| ResNet-50 | 701 inferences/s Offline at an assumed 50% utilisation, i.e. 61 inferences/s per peak TOPS | X Elite 1038 and X2 Elite 2364 SingleStream, measured: 23 and 30 per TOPS, 19% and 24% utilisation (BM-05, BM-06) | Utilisation is about 2x what shipping client NPUs measure (in a different scenario). This is the main credibility gap (RISK-017) |
| Efficiency | 8.3 TOPS/W achieved on WL-11; 8.6 TOPS/W at full activity; 1,014 inferences/s/W | MIPS up to 30, Ceva up to 350, Expedera 18 TOPS/W at 7 nm and 2,000 inferences/s/W (unconditioned claims, `competitors.md:41`); Samsung 5 nm research NPU 13.6 TOPS/W measured (REF-samsung-5nm-npu) | Below the measured 5 nm research point and every vendor claim. Acceptable for a dense, conservative MVP, not leading |
| Density | 8.8 TOPS/mm² (11.47 / 1.3 mm², circular area model) | Not published by any competitor | No evidence either way |
| Formats | INT8, W4A8, W4A16, FP16 (no golden model for FP16) | NPU 5 FP8 (`competitors.md:23`); Cadence INT4 to BF16; MxGemmini MXFP4/6/8 (REF-mxgemmini) | Behind the 2025-26 state of the art (FP8 and MX formats, group-scaled INT4) |
| Concurrency | 2 contexts, time-sliced | XDNA 2 up to 8 isolated streams | MVP-scaled on purpose (`srs.md:37`) |

**Is it state-of-the-art-appropriate?** Partly. For an entry-tier licensable client IP at a 5 nm-class node, the organisation is a proven, low-risk lineage (TPU, Gemmini, NVDLA, VTA). It meets its own scaled targets, and decode is correctly treated as a bandwidth problem. It is not state of the art in four ways:

- It has no programmable vector or DSP unit for new operators, unlike Intel's SHAVE, Qualcomm's HVX or Ethos-U85's elementwise engine. Rare operators fall back to an RV32 control core.
- It has no FP8, MX or group-scaled INT4 support, and no KV-cache compression.
- Its efficiency is below the measured 5 nm research point.
- Its Copilot+ four-core path is asserted (KPI-02), not designed.

It is acceptable as an MVP, but it can't support a "competitive with shipping client NPUs" claim until the utilisation, the four-core configuration and the numerics are proven.

## Rubric

| # | Criterion | Score | Justification |
| --- | --- | --- | --- |
| 1 | State-of-the-art coverage | 3 | It has 10 REFs across open-source, research and commercial designs and 13 TECH rows, and 5 of 5 spot checks confirm. But the Qualcomm Hexagon NPU is called a gap (`sota-survey.md:80`) although its tensor unit was shown at Hot Chips 2023 and its scalar and HVX design is documented. The closest licensable competitor, Ethos-U85, is dismissed because its dataflow is not in "the S2 sources" (`:83`). There is no LLM-decode or low-bit research, and line 58 claims no W4A16 reference exists despite the S2 w4a16 NPU results (`benchmarks.md:34-35`). Half the REFs are unpinned |
| 2 | Candidate diversity and selection rigour | 3 | Three genuinely different organisations plus a bandwidth variant (`architecture-selection.md:19-22`), with correct totals and sensitivity and a good ADR-0005. But the model cannot tell CAND-01 from CAND-03 (`design-space.md:22,25` are identical). CAND-02's loss rests on an assumed clock (`:66`). Area deltas are estimates (`architecture-selection.md:75-77`). The weights misread the MRD (`:12` against `mrd.md:61`) |
| 3 | Specification compliance | 3 | All 11 production KPIs pass with at least 12%, and both prefill and decode are covered (`performance-model.md:21-31`). But KPI-52 (REQ-AREA-002, Must) at 7.2% is left out of the table (`:54`). KPI-02 stands in for an unarchitected four-core REQ-PERF-011 (`perf/kpis.toml:21-27`). REQ-PERF-008 (Should) has no model (`workload-analysis.md:134`). The peak margin exists only through a clock above REQ-CLK-001 (`performance-model.md:38`) |
| 4 | Model fidelity | 2 | The constants are tagged and a pessimistic sweep exists (RUN-efc4f093bb). But the area constants are circular (`perf/arch.toml:5-9`). Utilisation is a single 0.5 (`:21`). Power is evaluated at 0.5 against a cap stated at peak. W4A16 is modelled at the INT8 rate (`performance-model.md:41`) while the arch spec says half rate (`architecture-spec.md:36`). The weight reload of a weight-stationary array in batch-1 GEMV is not modelled. Non-GEMM ops are charged to the MAC roofline. The pilot's IO-streamed activations are not modelled. The planned cycle-level cross-check was not done (`performance-model.md:45`) |
| 5 | Numerics and golden-model coverage at production sizes | 1 | GEMM is exact for three modes and the accumulator analysis is good (`numerics.md:36-41`). But the vectors stop at K 16, softmax rows of 32, norm rows of 63 and RoPE head_dim 64 (production: 8192, 1086, 3072, 128). The UINT8 softmax returns a row sum of 0.000 on a uniform row of 1086 (`softmax.py:77`), and the manifest has no row-sum check (`manifest.toml:44-52`). There are no 16-bit nonlinear functions (`numerics.md:34`) and no golden function for ELTWISE, POOL, the mask, sigmoid/tanh, FP16, INT16 requantisation or the attention operand formats |
| 6 | ISA, programming model and HW/SW partition | 3 | 20 descriptor commands with versioning, contexts and a mapping for every workload (`isa.md:18-47`). The partition is consistent with the S3 power states. But GEMM's formats (`isa.md:23`) don't cover 16-bit K and V or UINT8 probabilities for attention. REQUANT takes one scalar multiplier (`:25`) while weights are per output channel (`numerics.md:12`), and there are no group scales. Pilot host fallbacks for GELU, SiLU and RoPE (ADR-0001) are missing from `isa.md` |
| 7 | Micro-architecture completeness | 2 | 30 sub-blocks, 60 ports, 40 registers, 5 clocks, 11 crossings and 4 domains; all automated checks green. But ports lack counterparts (`microarch-spec.md:95-102`). The control core has no SRAM port although it "runs from the retained bank" (`:33`). The UPF puts all SRAM in PD_RET (`top.upf:8`). The doorbell path is dead in Retention (`:34`, `:40`). Ring-head, window-lock and firmware-load registers are missing. There are no sign-offs |
| 8 | Verification, DFT and physical-design plans | 3 | 33 VP rows with sensible methods (golden-model simulation, formal for CDC and windows, power-aware simulation, FPGA, silicon), a credible DFT plan (pilot scan over SPI, production scan, compression and MBIST) and a pilot area fit. But six Analysis-verified Must REQs have no VP row. The Should perf rows are deferred (`verification-plan.md:56`). Datapath goals rest on toy vectors, apart from VP-001. Pilot scan uses about 4,000 of the 6,229 µm² of headroom (`dft-plan.md:13`) |
| | **Total** | **20 / 40** | |

## Checklist G3

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G3-A1 to G3-A17 | automated | pass (17/17) | `npu-gate check G3` | `sota_survey_valid` warns about 5 unpinned REFs |
| G3-H1 State of the art covered | required | **fail** | `sota-survey.md:80`, `:83`, `:57-58` | Qualcomm Hexagon is disclosed (Hot Chips 2023 tensor-unit talk; Chips and Cheese 2023-10-04 from the V73 programmer's references) yet listed as a gap. Ethos-U85 is dismissed on "S2 sources", which is not a valid gap reason. No LLM-decode research is surveyed |
| G3-H2 Sources pinned and dated | required | pass | `npu-source check`; `sota-survey.md:98-104` | 5/10 REFs unpinned (proxy refused). All are dated on or before as_of, with honest confidence. Spot checks confirm |
| G3-H3 Candidates genuinely different | required | pass | `architecture-selection.md:19-22`; RUN-15fde73ddd | Three organisations differ in dataflow, non-GEMM and compute organisation. Note that DP-04 models identically to DP-01 |
| G3-H4 Criteria reflect the SRS priorities | required | **fail** | `architecture-selection.md:12`, `:31-32`, `:75-79`; `mrd.md:61` | Should criteria share the top weight, and the justification contradicts the MRD. Area and utilisation scores rest on estimates. The outcome survives re-weighting (8.20 against 7.93) |
| G3-H5 Selection ADR | required | pass | `ADR-0005:15-32` | Options, trade-offs, DP-01, the fallback, consequences and RISK-015 to RISK-018 are all present |
| G3-H6 Dataflow and sizing justified | required | pass | `roofline.md:100-104`; `workload-analysis.md:123` | MACs, SRAM and bandwidth are fixed by the SRS, and decode is sized by bandwidth. Batch-1 GEMV weight reload is unmodelled (see G3-H9) |
| G3-H7 Fits the S3 budget | required | pass | `block-budget.md:57`, `:73`; ADR-0005:30 | 1.3 ≤ 1.35 mm² (circular), 0.69 ≤ 1.35 W, 11.47 ≥ 10.24 TOPS. The clock change is recorded in ADR-0005 |
| G3-H8 Tile fit | required, tile fit | pass | `pd-plan.md:28`; ADR-0001 | Fixed 4x2 tile: 80,344 of 86,573 µm² (92.8%). Thin margin; about 97% with scan |
| G3-H9 KPI margins credible | required | **fail** | `performance-model.md:29`, `:38`, `:41`, `:54`; `architecture-spec.md:36`; `perf/kpis.toml:21-27` | KPI-09's 53.9% falls to 11% at full activity and fails with the pessimistic constants. The peak margin comes only from 1.4 GHz. W4A16 is at the INT8 rate in the model but half rate in the spec. KPI-02 is contrived. KPI-52 at 7.2% is omitted. Decode assumes 100% of 64 GB/s. The pilot constants and exact KPI-51 are correct |
| G3-H10 Numerics accuracy | required | **fail** | `numerics.md:24`, `:34`, `:12`, `:45-47` | UINT8 softmax for rows up to 1086 (the LSB must be below 1/2172). No row-sum check. No method or bound for 16-bit nonlinear inputs. No quantisation result for per-channel W4A16 on Phi-4-mini against 98% of BF16 |
| G3-H11 Golden-model coverage | required | **fail** | `manifest.toml:4-102`; vector shapes; `isa.md:30-32` | Toy sizes only. ELTWISE, POOL, mask, sigmoid/tanh, FP16, INT16 requantisation and the attention operand formats have no golden function. The tests pass (79/79) |
| G3-H12 ISA reviewed against compiler needs | required | **fail** | `isa.md:23`, `:25`, `:47` | Attention operand formats, scalar REQUANT against per-channel weights, and unnamed pilot host fallbacks |
| G3-H13 Accountable sign-off | required | pass | `ADR-0005:4-5` | Weak pass: a chief-architect-dated ADR (Proposed). No dated review line in the architecture-spec header |
| G3-H14 Change control configured | required | pass | `config/gates.toml:183` | User acceptance is for the main session |
| G3-H15 Evidence tags | required | pass | `npu-trace evidence`; `npu-perf check` | Only the generated `allocation.md:73` is flagged |
| G3-H16 Risks updated | advisory | pass | `risk-register.md:41-45` | Missing: long-row softmax, power at peak activity, unpinned sources |
| G3-H17 Security allocation | advisory | pass | `architecture-spec.md:39-40`; allocation | REQ-SEC-001 to -003 are allocated. The window registers have no lock (see G4-H3) |
| G3-H18 Safety mechanisms | automotive | n/a | state `automotive: false` | |
| G3-H19 Partition consistent with the power states | required | pass | `architecture-spec.md:60-71`; `power-states.md:13-18` | No partition function runs in Retention or Off, and fallbacks run on the host. The wake path is broken at S5 (see G4-H5) |

## Checklist G4 (pre-review)

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G4-A1 to G4-A14 | automated | pass (14/14) | `npu-gate check G4` | G3 is not passed, so G4 cannot be recorded |
| G4-H1 Features final | required | **fail** | `numerics.md:12`, `:34`; `microarch-spec.md:33`; allocation REQ-PERF-011 | The FP16 golden model, the 16-bit nonlinear path, the firmware load and authentication path and the four-core configuration are open |
| G4-H2 Ports frozen | required | **fail** | `microarch-spec.md:60`, `:68-70`, `:78`, `:95-102`, `:119` | idle_in[6], doorbell_in, events[16] and 4 of 6 cg_en have no driver. pilot_x_in and pilot_y_out have no BLK-pilot-io counterpart. ret_mode is 1 bit against ret_ctrl's 2. There is no ctrl-to-SRAM port. No dated RTL-designer, chief-architect or compiler-engineer sign-off line |
| G4-H3 Registers reviewed for firmware | required | **fail** | `register-map.md:19-58`; grep finds no sign-off | No compiler-engineer sign-off. Missing ring HEAD and completion pointers, a window lock (WIN0/1 are RW from the host, `:34-37`), a firmware load address and root-of-trust handshake for REQ-SEC-003, and pilot nonlinear parameters. 64-bit RC counters are read as 32-bit halves. `regmap.py --check` is clean; RDL compile is n/a |
| G4-H4 Clock, reset and CDC strategy | required | pass | `clock-reset.md:35-54` | Synchronisers fit the signals and the resets are per domain. Note: the control core's fetch from ret_bank (clk_fabric to clk_core) has no CDC row and no port |
| G4-H5 Power intent matches the power states | required | **fail** | `power-intent.md:15`, `:20`; `top.upf:8-9`; `microarch-spec.md:34`, `:40`; `power-states.md:17` | The UPF puts all of `u_sram` (2 MiB) in PD_RET, against Retention's 64 KiB and 0.5 mW. The AXI4-Lite subordinate that decodes doorbells is in PD_CORE, which is off and clamped in Retention, so a host doorbell cannot reach wake_latch and the bus may hang. The pilot domain sits in the production-die UPF. `upf_draft.py --check` and `npu-lint` are clean |
| G4-H6 Block budgets close | required | pass | `block-budget.md:25`, `:41`, `:57`, `:73` | Sums close: area headroom 0.05 mm², power headroom 0. Only the area and power roots are carried down; the idle, retention and off trees are not |
| G4-H7 Verification plan covers the design | required | **fail** | `verification-plan.md:19-51`, `:56`; allocation | Must REQs with no VP row: REQ-PWR-001, REQ-PWR-002, REQ-CLK-001, REQ-CLK-002, REQ-PERF-011, REQ-PROC-002. No long-row softmax, 16-bit nonlinear or concurrent-context (REQ-SEC-001 acceptance) rows |
| G4-H8 DFT plan fits the pilot | required | pass | `dft-plan.md:9-27` | Pilot scan over SPI, JTAG decision documented, 95% stuck-at with a reason. Scan uses most of the area margin |
| G4-H9 PD plan fits the tile | required, tile fit | pass | `pd-plan.md:13-30` | 0.1443 mm², 60%, 50 MHz, 24 pins, no macros. Thin margin |
| G4-H10 Change control configured | required | pass | `config/gates.toml:219` | |
| G4-H11 Evidence tags | required | pass | `npu-trace evidence` | None in micro-architecture/ |
| G4-H12 Risks updated | advisory | fail | `risk-register.md:59-60` | No S5 risks (CDC, power gating, the SRAM domain split, IP integration). The last update was at S4 |
| G4-H13 Safety in the micro-architecture | automotive | n/a | state `automotive: false` | |

## Blocking items

### G3

1. **Golden model at production sizes** (H10, H11):
   - Add a UINT16 or long-row softmax with a row-sum check (`sum_error`/`sum_tolerance`) and vectors at 1086-element rows.
   - Add golden functions and vectors for 16-bit-input softmax, RMSNorm, SiLU and RoPE (RISK-019 cannot be deferred past G3: it is the main LLM path).
   - Add GEMM vectors at K 3072 and 8192, norms at 3072, and RoPE at head_dim 128.
   - Add golden functions for ELTWISE, POOL, the causal mask, sigmoid/tanh, INT16 requantisation and the attention operand formats.
   - Give FP16 a golden function or remove it from the ISA.
2. **Quantisation scheme** (H10, H12): justify per-channel INT4 for Phi-4-mini at 98% of BF16 with a cited result, or add group scales. Make REQUANT per-channel (a pointer to a multiplier and shift table).
3. **KPI credibility** (H9):
   - Evaluate KPI-09 at peak activity.
   - Reconcile the W4A16 rate between `architecture-spec.md:36` and `performance-model.md:41`, and re-run KPI-04 and KPI-05 at the architected rate.
   - Replace KPI-02 with an architected four-core configuration, or record REQ-PERF-011's coverage honestly.
   - Show KPI-52 in the table, or record a user waiver.
   - Model or cross-check batch-1 GEMV weight reload on the weight-stationary array (the cycle-level cross-check the project itself planned).
4. **Survey depth** (H1): survey the Qualcomm Hexagon NPU and Ethos-U85 as REF rows, plus at least one LLM-decode or low-bit reference. Fix the "no W4A16 reference" claim.
5. **Selection weights** (H4): align the weights with the REQ priorities and the MRD as frozen, or justify them in an ADR. The decision is expected to stand.

### G4

6. **Power intent** (H5): split `u_sram` so the main banks sit in PD_CORE and the 64 KiB bank in PD_RET. Put the doorbell decode (or an always-on AXI4-Lite responder or bus isolation) in PD_AON. Move PD_PILOT to `pilot.upf`.
7. **Ports** (H2): add the missing counterparts (idle, doorbell, events, cg_en, the pilot nonlinear path, the ctrl-to-retained-bank fetch path) and fix the ret_mode width. Add the dated sign-off lines.
8. **Registers** (H3): add ring HEAD, a window lock or privilege, a firmware load address and root-of-trust handshake, and a 64-bit counter snapshot. Add the compiler-engineer sign-off.
9. **Verification plan** (H7): add `analysis` VP rows for REQ-PWR-001 and -002, REQ-CLK-001 and -002, REQ-PERF-011 and REQ-PROC-002. Add production-size and 16-bit nonlinear rows and a concurrent-context row.
10. **Features final** (H1): close the FP16, 16-bit nonlinear, firmware path and four-core items, or record each as an ADR non-goal.

## Harness defects noticed (separate from project defects)

1. **`kpis_met` checks only the rows in the KPI table**, not that every row of a cited kpi run appears (`lib/npu_harness/checks.py:1255-1290`). The below-margin pilot KPI-52 (REQ-AREA-002 Must, 7.2%, in RUN-9e399ebfb3) was dropped from the table and G3 still reports "margin >= 10 %".
2. **No automated guard on probability outputs or production sizes.** `golden_model_verified` and `numerics_valid` check `sum_error` only when present (`checks.py:1395-1400`). A project on the older golden template (no `softmax_i8_u16`, no `LONG_ROWS`; the current template has them) passes G3 although its softmax loses all mass at the workloads' row length. Examples were not migrated to the current template.
3. **Domain consistency is not checked.** `microarch_valid` and `power_intent_valid` don't cross-check sub-block power domains against the Power-domain table's Blocks. `upf_draft.py` places each block in one domain, so the generated UPF contradicts the sub-block table (`power-intent.md:20` admits it). `power_intent_valid` also accepts a pilot-only domain in the production-die table and UPF, against contract §4.2.
4. **Port counterparts are not checked.** `microarch_valid` does not verify counterparts or widths between blocks, so idle_in, doorbell_in, events and cg_en without drivers, and the ret_mode/ret_ctrl width mismatch, all pass.
5. **The margin rule rewards over-clocking.** `kpi_margin_pct` applied to a definitional peak requirement (MACs × 2 × the frozen clock) can only be met by raising the design clock above the frozen REQ-CLK-001 (12% "margin" from 1.4 GHz). Consider requiring exact targets for definitional rows, or flagging design-clock margins taken over the spec clock.
6. **Generated file flagged.** `npu-trace evidence` flags the generated `allocation.md:73`. Generated files should be exempt, or the generator should tag them.
7. **Stale runs under frozen paths.** An uncited stale run (RUN-0351cd64f0) stays in `perf/runs/`, which G3 freezes; `npu-perf check` ignores uncited runs. Consider warning about stale uncited runs before a freeze.
8. **Cache in a template.** `skills/python-golden-model/templates/model/npu_golden/__pycache__/` exists in the plugin template, which `/npu:init` copies under `model/**`, a path G3 freezes.
9. **Two tile-area values.** The harness Sky130 4x2 tile area (0.1541 mm²) differs from the Tiny Tapeout template value S3 used (0.1443 mm², `pd-plan.md:29`, `:42`). Use one source.
10. **Gaps between automated and human items.** `allocation_complete` and `verification_planned` let Must REQs verified by Analysis (REQ-CLK-001 and -002, REQ-PROC-002) pass with no KPI or VP row, while G4-H7 requires one for every Must REQ. The G4 freeze does not cover `rtl/regs/**`.
11. **Cosmetic.** `npu-gate check G4` prints "9 DFT items for a open-shuttle pilot".
