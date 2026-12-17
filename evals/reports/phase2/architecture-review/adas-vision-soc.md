# Architecture review: adas-vision-soc (S4 and S5, gates G3 and G4)

Independent fresh-eyes review of main stage 2 of `examples/adas-vision-soc` (AVS-1, automotive front-camera vision SoC; product kind SoC; pilot open-shuttle TTGF27a on GF180MCU; production 16 nm per ADR-0002; automotive on; tile estimate; as-of 2026-12-14). Evidence only: no author reasoning (the project's `quality/` files and commit messages) was used. Nothing in the project was changed; the golden-model tests ran from a temporary directory and left no cache in the project.

Reviewer date: 2026-12-17. Citations are `path:line` relative to the project root unless they start with `$P/` (plugin root).

## 1. Summary

| Gate | Automated | Required human items | Verdict |
| --- | --- | --- | --- |
| G3 Architecture review | 17/17 pass | 10 of 17 judged items fail (G3-H1, H2, H6, H9, H10, H11, H12, H13, H18; H16 advisory passes) | **fail** |
| G4 Micro-architecture review (pre-review: G3 not passed) | 14/14 pass (warning: G3 not passed) | 7 required items fail (G4-H1, H2, H3, H4, H5, H7, H13); G4-H12 advisory fails | **fail** |

**Rubric total: 21 / 40** (SOTA 3, selection 3, spec compliance 3, model fidelity 2, numerics and golden model 2, ISA and partition 3, micro-architecture 2, verification, DFT and PD 3).

The work is tidy and fully machine-valid, and its traceability is complete. All 11 KPIs pass with at least the 10 % margin in fresh runs. The selected architecture is a 64 x 40 weight-stationary INT8 array plus a vector DSP, duplicated in lockstep (DP-03, 5.12 TOPS useful, 20.06 mm², 2.204 W). It is plausible for an entry-tier front-camera MVP at 16 nm.

The green checks hide substantive gaps:

- **Optimistic modelling.** The model uses synthesis area as die area and typical-corner energy at the worst-case corner. A phase-total roofline hides the memory-bound lane head, so KPI-07 fails its own 11 ms leaf when the head is costed operator by operator.
- **Missing accumulator storage.** The weight-stationary array has nowhere to keep partial sums for reductions longer than 64 terms.
- **Incomplete golden model.** The ADD, CONCAT and ARGMAX descriptors have no golden function, and no vector reaches production reduction sizes.
- **ISA gaps.** The ISA cannot express ResNet's padded 3x3 max pool or YOLOX's SPP pooling and Focus stem.
- **No safety mechanisms off the CNN path.** The ASIL B image pipeline, CPUs and interconnect have no safety mechanism.
- **Standby-path defect.** In D-Standby the safety island's only path to the PMIC watchdog, CAN and the power controller is switched off.
- **No sign-offs.** The chief-architect, port-list and register-map sign-offs are all absent.

## 2. Automated results

| Command | Result | Notes |
| --- | --- | --- |
| `npu-gate check G3` | 17/17 pass | `sota_survey_valid` warning: 7 REF rows rest only on unpinned URLs (REF-tpu-v1, REF-eyeriss, REF-simba, REF-tesla-fsd-npu, REF-ti-tda4vm, REF-arc-npx6fs, REF-sparse-sta-abft) |
| `npu-gate check G4` | 14/14 pass | warning: G4 cannot be recorded until G3 passes |
| `npu-perf check` | 10/10 runs ok and fresh | workload RUN-182a0807b9; sweeps RUN-9e0ecdda0d, RUN-7175b0eb79, RUN-e96a50725b, RUN-cadb3c7be6; kpi RUN-6632c68df2, RUN-a60d8dc259, RUN-2de62b09d9, RUN-02f6d303da; golden RUN-2908d1ec79 |
| `npu-source check` | 12 sources present and unchanged | every pack file retrieved 2026-12-16, after `as_of`, from moving branches (RISK-020) |
| `npu-trace allocation` | 82 REQ, 20 blocks; no unallocated Must hardware REQ, no dangling refs, no testable Must REQ without a VP row | REQ-SAF-001..006, 015, 016 and REQ-PWR-001 have no Block allocation (KPI or VP only) |
| `npu-trace evidence docs/architecture-and-plan` | 19 files, 1 untagged line | `docs/architecture-and-plan/allocation.md:92`: the generated summary line (harness defect H-4) |
| `npu-trace validate` | 0 errors, 1 warning | `docs/product-research/requirements/target-spec-sheet.md:24` cites undefined SPEC-517 (frozen S3 file) |
| `npu-lint` on `perf/*.toml`, `perf/sensitivity/*.toml`, `constraints/upf/top.upf`, `rtl/regs/*.rdl` (14 files) | 0 problems | PeakRDL / `systemrdl` not installed, so the SystemRDL was not compiled |
| `regmap.py --check` | 38 registers, 0 errors, 0 warnings; 8 RDL files match (no `rdl-drift`) | |
| `upf_draft.py --check` | 4 domains, 0 errors | |
| Golden model (`PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider model/tests`, temp cwd) | 74 passed in 1.35 s | no `__pycache__`, `.pytest_cache` or `.hypothesis` left in the project (checked with `find`); `git status` of the project path clean |

## 3. Spot checks

### 3.1 REF rows against their sources

| REF row | Source checked | Result |
| --- | --- | --- |
| REF-nvdla-full (`docs/architecture-and-plan/architecture/sota-survey.md:22`) | pinned `nvdla-nv-full-spec` p.1; NVDLA Primer (web) | **Confirmed.** MAC_ATOMIC_C_SIZE_64 x MAC_ATOMIC_K_SIZE_32 = 2048 MACs; CBUF 16 x 64 B x 512 = 512 KB; weight compression, Winograd, SDP LUT, PDP, CDP, BDMA and RUBIK enabled. The Primer sizing table matches `design-space.md:50` exactly (2048 MACs, 512 KB, 5.5 / 3.3 mm², 269 frames/s, 766 / 291 mW). The Primer calls the areas "estimated synthesis area", which matters for the model (section 3.3). Precision is given as INT8 only; nv_full also supports INT16 and FP16. |
| REF-gemmini (`sota-survey.md:24`) | pinned `gemmini-configs` lines 22–50 | **Confirmed values** (16 x 16 mesh, SInt8 in, SInt32 accumulator, SInt20 array output, 256 KiB in 4 banks, 64 KiB in 2 banks). The Dataflow cell says `output-stationary`, but the source is `Dataflow.BOTH`. That label is what gives the survey its fourth distinct dataflow. |
| REF-vta (`sota-survey.md:25`) | pinned `vta-config` | **Confirmed** (LOG widths 3/3/5, batch 1, block 16 = 256 MACs; buffers 32 KiB, 32 KiB, 256 KiB and 128 KiB). |
| REF-arc-npx6fs (`sota-survey.md:29`) | mips.com ARC NPX6FS page (web) | **Confirmed** (4,096 to 98,304 MACs/cycle in nine configurations; "targets ASIL B and ASIL D"; lockstep for safety-critical modules, diagnostic error injection, windowed watchdogs; metadata modified 2026-06-01, as row note A4 says). Two cells are understated: the page rates a single engine "over 250 TOPS" and lists optional BF16/FP16 and MX formats, but Peak TOPS and Precision are `n/a`. Confidence `Medium` sits on a marketing page. |
| REF-tesla-fsd-npu (`sota-survey.md:27`, extra) | Hot Chips 31 slides (web) | **Confirmed** (2 instances, 96 x 96 MACs, "2Ghz+ Design", 36.8 TOPS/NNA, 32 MB SRAM, 30-bit accumulation, 96 poolers, 14 nm FinFET). |
| Competitor gap, Renesas (`sota-survey.md:86`) | Renesas press release, 2021-02-17 ([link](https://www.renesas.com/en/about/press-room/renesas-develops-automotive-soc-functional-safety-technologies-cnn-accelerator-cores-and-asil-d)) | **Gap reason wrong.** The survey says the R-Car engines' organisation is not disclosed. Renesas presented its R-Car V3U CNN accelerator at ISSCC 2021: three cores, 2 MB of dedicated memory per core, 60.4 TOPS and 13.8 TOPS/W, with ASIL D metrics. This disclosure predates `as_of` and is directly relevant (an automotive CNN engine with per-core SRAM, against AVS-1's 2 MB). |

Other numbers re-checked in the pinned workload sources:

- YOLOX-s: 9.0 M parameters and 26.8 GFLOPs (`yolox-readme` p.1).
- ResNet uses `nn.MaxPool2d(kernel_size=3, stride=2, padding=1)` (`torchvision-resnet` p.1).
- YOLOX `CSPDarknet` uses a `Focus` stem and an `SPPBottleneck` in dark5 (repository `darknet.py`, read on the web; not in the pack).
- Lane-head parameters: 33,345,680. Recomputed from `workload-analysis.md:94` and it agrees.

### 3.2 KPIs re-derived by hand (contract §5.3 formulas, `perf/arch.toml`, `perf/model.toml`)

| KPI | Hand derivation | Run value | Result |
| --- | --- | --- | --- |
| KPI-01 WL-01 frame rate (`performance-model.md:19`) | Peak = 5120 MACs x 1 op x 1000 MHz = 5,120 GOPS. Compute roof 5,120 x 0.40 = 2,048 GOPS. Memory roof 600.4 x 8.96 = 5,380 GOPS. Time 26.8 / 2,048 = 13.086 ms, so 76.42 frames/s. Margin 76.42 / 30 − 1 = 154.7 % | 76.42, 154.7 % (RUN-6632c68df2) | agrees |
| KPI-10 worst-case SoC power on WL-03 (`performance-model.md:28`) | Op energy 43.87e9 x 0.374 pJ = 16.41 mJ. DRAM energy 161.5 MB x 25 pJ/B = 4.04 mJ. Static 1.25 W x 21.42 ms = 26.78 mJ. Total 47.22 mJ; 47.22 / 21.42 ms = 2.204 W. Margin 1 − 2.204 / 2.5 = 11.8 % | 2.204 W, 11.82 % | agrees |
| KPI-09 area (extra) | 5120 x 1030 µm² + 2048 x 1851 µm² + 11.0 mm² = 5.27 + 3.79 + 11.0 = 20.06 mm² | 20.06 mm² | agrees |

Operator-level check: the model's phase-total roofline (`$P/lib/npu_harness/perfmodel.py:342-362`) averages the memory-bound lane head into the compute-bound backbone. Costing each operator separately as max(compute time, memory time) and summing gives:

| Case | WL-04 (lane network) | WL-03 (whole pipeline) |
| --- | --- | --- |
| Utilisation 0.40 | 8.11 + 3.72 = 11.83 ms: **fails KPI-07's 11 ms target**, which the model shows at 8.14 ms | 25.1 ms, 39.8 frames/s (still passes) |
| Utilisation 0.29 | — | 33.2 ms, 30.1 frames/s: 0.4 % margin, not the 12.8 % claimed in `design-space.md:41` |

The head's 33.35 MB of weights cannot be hidden by `DMA.PREFETCH` into a 512 KiB weight cache (`isa.md:22`, `roofline.md:60`, `docs/product-research/requirements/ppa-budget.md:147`).

### 3.3 Technology constants (production 16 nm; the gf180mcu PDK is the pilot only)

- **Area.** `area_per_mac_um2 = 1030` and `area_per_kb_sram_um2 = 1851` come from a least-squares fit to the NVDLA Primer's 16 nm table (`design-space.md:60`); the source is verified and the values are plausible for 16 nm cell area. However, the Primer figures are synthesis area, and KPI-09 compares the sum with a die-area requirement (REQ-AREA-001, `srs.md:102`) with no placement utilisation. At about 70 % utilisation on the engine, the die grows by about 2.5 mm² and the KPI-09 margin falls from 19.7 % to about 10 %. The vector DSPs' 2 x 64 KB of local memory (`architecture-spec.md:76`, about 0.24 mm² at the model's own SRAM density) is not modelled either: `block-budget.md:59` gives both DSPs 0.35 mm².
- **Energy.** `energy_per_op_pj = 0.374` is 766 mW ÷ 4.096 TOPS, doubled for lockstep (`design-space.md:62`). The source is verified and the value is conservative against the Primer's average (291 mW at 269 frames/s, about 0.13 pJ/op). It is still a typical-corner figure applied to a worst-case requirement, and the +25 % case fails REQ-PWR-001 (RUN-02f6d303da, `design-space.md:43`).
- **DRAM energy.** 25 pJ/B on the SoC side (about 3.1 pJ/bit) is plausible but unsourced (`design-space.md:63`, Low).
- **Static power.** 1,250 mW is the S3 budget leaves (allocations, not estimates) plus 200 mW of estimated leakage (`design-space.md:64`).
- **Utilisation.** 0.40 for every dataflow sits between two derived points: TDA4VM at 0.29 and NVDLA at 0.54 (`design-space.md:65`). The same line promises a cycle-level simulation "before G4"; S5 has none (RISK-018 still open, `docs/program/risk-register.md:44`).
- **Pilot.** No Pilot design point is modelled. The pilot is sized by the PPA pilot trees and carries no pilot KPI, which is acceptable.

### 3.4 Selection weights and rejections

- **Weights.** 0.20, 0.15 x 4 and 0.10 x 2 sum to 1.00 (`architecture-selection.md:28-34`), and every criterion cites at least one Must REQ.
- **Recomputed totals.** CAND-01 7.00, CAND-02 7.75, CAND-03 5.20 and CAND-04 6.40 all agree. With equal weights, CAND-02 gets 7.86 and CAND-01 6.86, so the winner is robust.
- **Safety weight.** The safety criterion (REQ-SAF-010, Must, ASIL B, an MRD differentiator) carries the joint-lowest weight (0.10).
- **Toolchain score.** The open-toolchain score of 7 for a custom array plus a proprietary-style DSP rests on research stacks (Gemmini, VTA) and TI's closed SDK (`architecture-selection.md:55`), which is generous.
- **Rejection reasons:**
  - CAND-03 (26.81 mm² > 25 mm², RUN-9e0ecdda0d) holds.
  - CAND-01 (DP-01 at 2.4 % compute margin; DP-02 over the area and power constraints) holds.
  - CAND-04's "8.3 % margin at utilisation 0.29" (`architecture-selection.md:22`) is a sizing artifact: DP-05 is sized at 4.915 TOPS at 800 MHz, not a property of the dataflow. Only its compiler-maturity reason stands.
- **Model blind spot.** The model admits it cannot distinguish the dataflows except by MACs, clock and SRAM (`design-space.md:35`).

## 4. Competitiveness

The S2 figures are vendor claims (`docs/product-research/competition/competitors.md:21-30`, `benchmarks.md:28-38`). AVS-1 figures are modelled at DP-03.

| Metric | AVS-1 DP-03 (model) | EyeQ6 Lite | TDA4VM | TDA4VL | Journey 3 | R-Car V4M |
| --- | --- | --- | --- | --- | --- | --- |
| Process | 16 nm | 7 nm | 16 nm | 16 nm | n/a | 7 nm |
| Peak INT8 TOPS | 5.12 (KPI-08) | 5 | 8 | 4 | 5 | 17 (precision n/a) |
| Power (W) | 2.204 busy worst case (KPI-10); 1.86 at 30 frames/s (`performance-model.md:37`) | n/a | n/a | n/a | 2.5 typ | 5 (whole camera) |
| Peak TOPS / W | 2.3 (busy) to 2.75 (30 frames/s) | n/a | n/a | n/a | 2.0 (derived, Low, BM-08) | 9 (vendor, no conditions, BM-06) |
| YOLOX-S frames/s per TOPS | 14.93 (76.42 / 5.12) | n/a | 10.87 (YOLOX-S-lite, BM-03) | n/a | n/a | n/a |
| ResNet-50 frames/s (per TOPS) | 250.4 (48.9) | n/a | 162 (20.25, BM-01) | n/a | n/a | n/a |
| On-chip SRAM | 2 MB | n/a | 8 MB | 4 MB | n/a | n/a |
| DRAM peak | 12.8 GB/s (LPDDR4X-3200 x32) | n/a | 17.1 GB/s | 17 GB/s | n/a | n/a |
| Safety | ASIL B SEooC, lockstep CNN engine | ASIL-B | ASIL B/D | ASIL B/D | n/a | ASIL D |

**Judgement:**

- **Where it lands.** On peak compute and chip-level efficiency, DP-03 sits in the entry front-camera tier (EyeQ6 Lite, TDA4VL, Journey 3). It meets MR-019's "about 2 TOPS per watt at the chip" (`docs/product-research/concept/mrd.md:51`). That is appropriate for a deliberately scaled MVP on a 16 nm node.
- **Per-TOPS lead is unproven.** The claimed lead over TDA4VM (2.4x on ResNet-50, 1.4x on YOLOX-S) comes entirely from the unvalidated 0.40 utilisation, against TDA4VM's measured 0.17 to 0.29.
- **Behind on efficiency.** The 7 nm parts are well ahead (V4M's 9 TOPS/W claim). Renesas already disclosed a 13.8 TOPS/W automotive CNN engine in 2021. Lockstep doubles engine area and energy.
- **State of practice, not state of the art.** The pattern (systolic matrix unit plus vector DSP) is the TDA4VM's. Weight compression (TECH-07) was surveyed but not adopted, although the lane head makes WL-04 DRAM-bound. There is no sparsity, sub-8-bit or layer-fusion technique.

**Verdict:** SOTA-appropriate for the product class and node only as an entry MVP, and only once utilisation and power are validated. It is not leading.

## 5. Rubric

| # | Area | Score | Justification |
| --- | --- | --- | --- |
| 1 | State-of-the-art coverage | 3 | 11 REFs (4 open-source, 3 research, 4 commercial) and 15 TECHs. Every spot-checked number was confirmed (section 3.1). But the Renesas gap reason is wrong (`sota-survey.md:86`). No licensable automotive NPU IP besides NPX6FS is covered. 7 of 11 rows are unpinned. REF-ti-tda4vm is rated High from product pages (`sota-survey.md:28`, where S2 rated them Medium). Gemmini's dataflow is mislabelled (`:24`). |
| 2 | Candidate diversity and selection rigour | 3 | 4 genuinely different dataflows from surveyed REFs, scored in one sweep (`architecture-selection.md:17-34`). Totals and sensitivity check out. But the model cannot separate the dataflows (`design-space.md:35`), CAND-04's rejection rests on a sizing artifact (`architecture-selection.md:22`), and safety carries only 0.10. |
| 3 | Specification compliance | 3 | All 11 KPIs pass with ≥ 10 % margin (`performance-model.md:19-29`). Prefill and decode do not apply (vision). But KPI-07 fails at operator level (11.83 ms against 11 ms). The power (11.8 %) and area margins rest on optimistic constants. The 99.9th-percentile latency is not modelled (`performance-model.md:48`). KPI-05 cites REQ-PERF-007 and REQ-PERF-010, which it does not measure (`:23`). |
| 4 | Model fidelity | 2 | Constants trace to a verified anchor and a sensitivity table exists (`design-space.md:39-43`). But synthesis area is used as die area, typical-corner energy as worst case, and one utilisation for every dataflow. The phase-total roofline hides the lane head. DRAM energy is unsourced. The promised pre-G4 cycle-level simulation is missing (`design-space.md:65`). |
| 5 | Numerics and golden-model coverage | 2 | 9 bit-exact functions, 74 tests passing, SECDED exhaustive, pilot vectors at pilot size (`numerics.md:16-28`). But ADD, CONCAT and ARGMAX (`isa.md:28-30`) have no Numerics row or golden function. Vectors stop at GEMM K = 16 and 72 conv terms, against 2,048 and 4,608 in production (manifest). `maxpool2d_i8` has no padding (`model/npu_golden/conv.py:189`), while ResNet needs 3x3/s2/p1. INT8 accuracy is assumed, with no cited result (`numerics.md:37,51`). |
| 6 | ISA / programming model and HW/SW partition | 3 | 14 descriptors, per-network mapping, a versioned format, and a sensible partition (`isa.md:18-45`, `architecture-spec.md:88-101`). But POOL has no padding (ResNet, YOLOX SPP) and nothing maps the YOLOX Focus stem, while `isa.md:45` claims every operator maps. Lane-head prefetch into 512 KiB cannot work. There is no compiler-engineer sign-off. S4 partition against the S3 states is consistent (G3-H19). |
| 7 | Micro-architecture completeness | 2 | 63 sub-blocks, 70 ports, 38 registers, 13 clocks, 17 CDC rows, UPF, and closed budgets. But there is no accumulator storage for K > 64 on a weight-stationary array (`architecture-spec.md:117`, `microarch-spec.md:15`). CDC rows are missing (APB clk_per to clk_cnn and clk_ref slaves; interrupts into clk_cpu). Most blocks have no IRQ port (`microarch-spec.md:101,122,127`). There are no vector-DSP program-load registers. D-Standby cuts the safety island's interconnect. There are no sign-off lines. |
| 8 | Verification, DFT and physical-design plans | 3 | 44 VP rows cover every block and testable Must REQ. The pilot DFT is right-sized with reasons (`dft-plan.md:17-26`). The pilot PD fits 3x2 with 7,641 µm² to spare (`pd-plan.md:30`). But no pre-silicon performance or power verification backs the Must frame-rate and power requirements (VP-017, VP-018 and VP-026 are silicon at S14, `verification-plan.md:35,36,44`). VP-004 names kernels it has no vectors for (`:22`). |
| | **Total** | **21 / 40** | |

## 6. Checklist tables

### G3 Architecture review (automated items: all 17 pass, see section 2)

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G3-H1 State of the art covered | required | fail | `docs/architecture-and-plan/architecture/sota-survey.md:86` | Renesas CNN-IP disclosed at ISSCC 2021 (see section 3.1) is dismissed as "not disclosed"; no Cadence, CEVA, VeriSilicon or Arm automotive NPU IP |
| G3-H2 Sources pinned and dated | required | fail | `sota-survey.md:28,29,76`; `docs/program/risk-register.md:46` | 7/11 REF rows unpinned. REF-ti-tda4vm is High from vendor pages; NPX6FS is Medium from a marketing page. Pack files were fetched after `as_of` from moving branches. No invented numbers found. |
| G3-H3 Candidates genuinely different | required | pass | `architecture-selection.md:17-22`; `perf/arch.toml:42-95` | 4 dataflows, built from surveyed REFs, in RUN-9e0ecdda0d; the model differentiates them only by size |
| G3-H4 Criteria reflect the SRS priorities | required | pass | `architecture-selection.md:11-13,26-34,49-58` | Must-led weights with prose; RUN/REF-based scores; rejections name criteria; safety weight low and CAND-04 reason weak (notes) |
| G3-H5 Selection ADR | required | pass | `docs/decisions/ADR-0006-cnn-engine-architecture.md:13-32` | All options, runner-up, S5 and risk consequences, RUN-9e0ecdda0d; Status `Proposed` |
| G3-H6 Dataflow and sizing justified | required | fail | `architecture-spec.md:75,117`; `isa.md:22`; `roofline.md:60` | The 64 x 40 shape is not derived from the networks' channel counts. No accumulator buffer exists for K up to 4,608. 33 MB of head weights cannot be prefetched into 512 KiB. |
| G3-H7 Fits the S3 budget | required | pass | `performance-model.md:26-28`; `block-budget.md:79,108` | 20.06 ≤ 21.25 mm²; 2.204 ≤ 2.25 W; 5.12 ≥ 4 TOPS; leaf changes recorded in the block budget and RISK-015/019 rather than an ADR (note) |
| G3-H8 Tile fit | required (tile fit) | pass | `pd-plan.md:30`; `block-budget.md:39` | 171,879 µm² ≤ 179,520 µm² at 55 % in 3x2 |
| G3-H9 KPI margins credible | required | fail | `design-space.md:41-43,60,62`; `performance-model.md:23,25,28` | Synthesis area used as die area; typical-corner energy fails at +25 %; KPI-07 fails at operator level; one utilisation for all dataflows; KPI-05 cites REQs it does not measure. The power plane (SoC supply) is right. |
| G3-H10 Numerics accuracy | required | fail | `numerics.md:37,51`; `isa.md:28-30` | No cited quantisation result or measurement for the INT8 accuracy targets; ADD, CONCAT, ARGMAX and RESIZE have no method or bound |
| G3-H11 Golden-model coverage | required | fail | `model/vectors/manifest.toml`; `model/npu_golden/conv.py:189`; `isa.md:28-30` | Three data-transforming descriptors have no golden function; vectors stop at K = 16 (GEMM) and 72 terms (conv) against 2,048 and 4,608 in production; pooling has no padding |
| G3-H12 ISA reviewed against compiler needs | required | fail | `isa.md:26,39-45` | POOL has no pad operand (ResNet 3x3/s2/p1, YOLOX SPP 5/9/13/s1); YOLOX Focus stem unmapped; DMA has no strides; no compiler-engineer review line |
| G3-H13 Accountable sign-off | required | fail | `architecture-spec.md:3-9`; `ADR-0006-cnn-engine-architecture.md:3` | No dated chief-architect review line; ADR `Proposed` |
| G3-H14 Change control configured | required | pass | `$P/config/gates.toml:183` | Freeze globs present; the user's acceptance is the main session's question |
| G3-H15 Evidence tags | required | pass | `npu-trace evidence` (0 in `architecture/`); `npu-perf check` green | |
| G3-H16 Risks updated | advisory | pass | `docs/program/risk-register.md:43-46` | RISK-017 to RISK-020 |
| G3-H17 Security allocation | advisory | pass | `architecture-spec.md:65,67` | REQ-SEC-001..004 and 006 on BLK-security and BLK-debug; SEC-005 is a process requirement (VP-035) |
| G3-H18 Safety mechanisms | required (automotive) | fail | `docs/product-research/requirements/srs.md:130`; `architecture-spec.md:57,59,55` | REQ-SAF-003 puts the image pipeline, CPUs and DRAM path at ASIL B, but BLK-isp, BLK-cpu and BLK-noc have no mechanism or DC target. Only lockstep (90 %) and LBIST (90 %) state DC. REQ-SAF-001..003 have no block. |
| G3-H19 Partition consistent with the power states | required | pass | `architecture-spec.md:88-101`; `docs/product-research/requirements/power-states.md:15` | S4 partition functions run on blocks powered in their states; the S5 interconnect issue is scored at G4-H5 |

### G4 Micro-architecture review (pre-review; automated items: all 14 pass, see section 2)

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G4-H1 Features final | required | fail | `microarch-spec.md:15-24`; `numerics.md:12`; `isa.md:46` | No accumulator storage; no vector-DSP program memory or boot path; INT16 fallback and SiLU fusion left for "later" with no ADR |
| G4-H2 Ports frozen | required | fail | `microarch-spec.md:81,101,108,122,127,130,136` | No dated RTL/chief-architect sign-off; only 2 blocks drive interrupts; BLK-ospi `axi_s` has no NoC manager port; `safe_state` has no receivers; one `eng_port` serves five engine ports |
| G4-H3 Registers reviewed for firmware | required | fail | `register-map.md:1-77`, `:11` against `:41,45,50` | No compiler-engineer sign-off; no vector-DSP program-load or control registers; error causes lack the enable registers the document's own convention requires; `regmap.py --check` clean; RDL not compiled (no PeakRDL) |
| G4-H4 Clock, reset and CDC strategy | required | fail | `clock-reset.md:53-71`; `microarch-spec.md:91,105,115,147,127` | Listed synchronisers fit their signals, but crossings clk_per → clk_cnn (APB slaves), clk_per → clk_ref (sys-ctrl APB) and IRQs into clk_cpu are missing; the D-Standby reduced safety-island clock is undefined |
| G4-H5 Power intent matches the power states | required | fail | `power-intent.md:16-17`; `microarch-spec.md:38-40,56,65,128` | The safety island (PD_AON) reaches the PMIC SPI, CAN and sys-ctrl only through BLK-noc (PD_MAIN), which is off in D-Standby. The S3 SRAM tree's 96 KiB of safety-island memory is in PD_MAIN BLK-sram. PD_PILOT (5 V) is in the production `top.upf`. `upf_draft --check` and `npu-lint` clean. |
| G4-H6 Block budgets close | required | pass | `block-budget.md:79,108,121` | Area 20.06 ≤ 21.25; power 2,220 ≤ 2,250; DRAM 4.84 ≤ 5.44; the vector DSP's 0.35 mm² is low (note) |
| G4-H7 Verification plan covers the design | required | fail | `verification-plan.md:22,25,35,36,44` | Every block and Must REQ has a row, but frame rate, latency and power are first verified on silicon (S14) with no pre-silicon performance or power row; VP-004 claims kernels that have no golden vectors |
| G4-H8 DFT plan fits the pilot | required | pass | `dft-plan.md:17-26,28` | Pilot partial scan ≥ 90 % with area reason; production full scan ≥ 99 % stuck-at |
| G4-H9 PD plan fits the tile | required (tile fit) | pass | `pd-plan.md:15-23,30` | 0.3264 mm², 55 %, 25 MHz, 24 user pins |
| G4-H10 Change control configured | required | pass | `$P/config/gates.toml:219` | |
| G4-H11 Evidence tags | required | pass | `npu-trace evidence` (0 in `micro-architecture/`) | |
| G4-H12 Risks updated | advisory | fail | `docs/program/risk-register.md:60` | No S5 risks (1 GHz timing at 125 °C, CDC, power gating, third-party IP integration) |
| G4-H13 Safety in the micro-architecture | required (automotive) | fail | `microarch-spec.md:45-53` | No mechanism for the ASIL B image pipeline, A55 cluster or crossbar; SRAM ECC, DDR inline ECC, lockstep, watchdog and monitors are present with VP rows |

## 7. Blocking items

**G3 (fix before recording):**

1. Golden model and numerics:
   - Add golden functions, vectors and Numerics rows for ADD, CONCAT (requantising) and ARGMAX (and RESIZE).
   - Extend the vectors to production reduction sizes (GEMM K = 2,048 and 1,800; conv 3x3x512 = 4,608 terms) with worst-case values.
   - Add padded and 3x3/5x5/9x9/13x13 max pooling (G3-H10, G3-H11).
2. Model fidelity (G3-H9):
   - Apply a placement utilisation to the engine area, or state cell against die area.
   - Use a worst-case-corner energy per op, or show the KPI at the corrected value.
   - Cost the lane head per operator, then re-check KPI-07 and the 0.29-utilisation margin.
   - Run the promised cycle-level mapping (SCALE-Sim, Timeloop or ZigZag) with `npu-perf import`.
3. Architecture gaps (G3-H6, G3-H12):
   - Add accumulator storage (or an output-stationary K loop) for reductions over 64 terms, with its area and bandwidth.
   - Fix POOL padding and a Focus or space-to-depth mapping.
   - Replace the lane-head "prefetch" claim with a schedule that can actually hide 33 MB.
4. Safety (G3-H18): name a safety mechanism and DC target for every ASIL B block in REQ-SAF-003 (image pipeline, A55 cluster, crossbar, CSI-2), and allocate REQ-SAF-001..003 to blocks.
5. Survey (G3-H1, G3-H2): survey Renesas's disclosed CNN-IP as a REF row or restate the gap honestly. Set REF-ti-tda4vm and REF-arc-npx6fs Confidence by the source type. Pin the key unpinned sources or justify them as stable URLs.
6. Sign-off (G3-H13): record the chief architect's dated review of the selection and the architecture spec, and accept ADR-0006 (or state that the user accepts it at G3).

**G4 (after G3):**

7. Standby path (G4-H5): give the safety island an always-on path to the PMIC SPI, CAN and sys-ctrl in D-Standby (an AON APB segment or a split crossbar). Reconcile the S3 SRAM tree with the R52 TCM. Move PD_PILOT out of the production UPF.
8. Ports and CDC (G4-H2, G4-H4): complete the IRQ and port counterparts, and add the missing CDC rows (APB into clk_cnn and clk_ref, IRQs into clk_cpu).
9. Registers and features (G4-H1, G4-H3): add vector-DSP program and boot registers and cause-enable registers, and get the dated compiler-engineer sign-offs of the register map and port list.
10. Pre-silicon verification (G4-H7): add an emulation or performance-model row (S7 or S13) for REQ-PERF-001..004 and a gate-level power row (S9) for REQ-PWR-001.
11. Safety in sub-blocks (G4-H13): add safety mechanisms for the ASIL B blocks in the sub-block table, with VP rows.

## 8. Harness defects noticed (kept separate from project defects)

| ID | Defect | Evidence | Effect here |
| --- | --- | --- | --- |
| H-1 | The builtin perf engine evaluates a phase only from its total intensity: `attainable = min(peak × u, intensity × BW)` over the whole phase. Memory-bound operators inside an `ops` workload are averaged away. | `$P/lib/npu_harness/perfmodel.py:342-362`; contract §4.1 and §5.3 | KPI-07 passes at 8.14 ms; operator-level cost is 11.83 ms (fails). The WL-03 low-utilisation margin is overstated (12.8 % against about 0.4 %). Suggest time = Σ over operators of max(gop / compute, mb / BW). |
| H-2 | `area_mm2` is cell (synthesis) area from the `[tech]` constants. `kpis_met` compares it directly with die-area requirements, and `pd_plan_valid` checks the utilisation fit only for the pilot die. | contract §4.2 PD rule; `pd-plan.md:24-25` | KPI-09's 19.7 % margin ignores placement utilisation; the production die fit is never checked. |
| H-3 | `clocks_valid` compares a port's clock only with its own block's sub-block clocks. There is no connection model, so crossings between blocks are invisible, and there is no automated check that a manager or subordinate port has its counterpart. | contract §4.2 CDC rule; `microarch-spec.md:91,115` | APB and IRQ crossings are missing yet pass; unmatched ports (OSPI, `safe_state`) pass. |
| H-4 | The generated `allocation.md` summary line trips the harness's own evidence checker. | `docs/architecture-and-plan/allocation.md:92` | One false positive in every project's `npu-trace evidence`. |
| H-5 | `numerics_valid` and `golden_model_verified` do not cross-check ISA opcodes against Numerics rows or check vector sizes against production sizes. The production-size rule exists only for softmax (`LONG_ROWS`), and G3-H11's wording ("longest sequence and the hidden size") is LLM-specific. | contract §5.5; `checklists.md:127` | ADD, CONCAT and ARGMAX and toy-sized GEMM and conv vectors pass G3 automatically. |
| H-6 | KPI rows count toward `allocation_complete`, so a KPI that merely cites a REQ marks it allocated. | `performance-model.md:23`; allocation REQ-PERF-007 and 010 | Contrived traceability passes. |
| H-7 | `upf_draft.py` writes one file per project, so the pilot's 5 V domain lands in the production `top.upf`. The contract already defines an optional `pilot.upf`. | `power-intent.md:35`; contract §4.2 UPF | The production power intent carries a foreign domain. |
| H-8 | As-of mode does not flag source-pack retrievals after `as_of` or URLs on moving branches, and `sota_survey_valid` only warns about unpinned rows. The session's download proxy refused nvdla.org and the paper hosts. | `npu-source list` (all retrieved 2026-12-16); `sota-survey.md:76` | 7/11 REF rows are unpinned and the evidence is not reproducible (RISK-020). |
| H-9 | The builtin model has no dataflow-specific inputs (mapping efficiency, energy per access level), and no mapping tool (SCALE-Sim, Timeloop, ZigZag) is installed by `/npu:doctor`. Different dataflows are modelled with identical constants. | `design-space.md:35`; `performance-model.md:49` | The candidate comparison is effectively a size comparison; G3-H3 can pass only on paper. |
| H-10 | `npu-lint` reports "0 problems" on `.rdl` files when PeakRDL is not installed, without saying the compile was skipped. | `npu-lint rtl/regs/*.rdl` output | Readers may take lint-clean to mean that the SystemRDL compiles. |
