# Architecture review (fresh eyes): smart-camera-soc

Independent review of main stage 2 (S4 architecture, S5 micro-architecture) of `examples/smart-camera-soc`, a smart-camera SoC (SCS-1) with an IHP SG13G2 TTIHP27a pilot slice. Review date 2026-12-16; project `as_of` 2026-12-14; stage S4; G0 to G2 passed (auto); G3 and G4 open. The reviewer judged the files and the output of commands only. The project's `quality/` folder (the authors' self-assessment) was not read, and nothing in the project was changed.

## Summary

| Gate | Verdict | Blocking items |
| --- | --- | --- |
| G3 Architecture review | **fail** (17/17 automated checks pass; 6 required human items fail) | H1 survey depth (a disclosed competitor NPU is treated as a gap), H7 logic-size fit, H10 numerics (softmax at the production row length), H11 golden-model coverage, H12 ISA gaps, H13 no chief-architect review record |
| G4 Micro-architecture review | **fail**, pre-review (14/14 automated checks pass; G3 not passed; 5 required human items fail) | H1 undefined weight-compression feature, H2 port counterparts and sign-off, H3 register gaps and sign-off, H5 UPF clamps the DDR3L RESET_n, H6 logic tree does not close |

**Rubric total: 23 / 40** (3, 3, 3, 2, 2, 3, 3, 4).

The architecture choice holds: CAND-02 is an INT8 systolic array with a vector unit, a command stream and a 512 KiB buffer. The KPIs pass under the authors' own sensitivity checks, and also at the competitor-measured utilisation. The failures sit in three places:

- the evidence behind the choice: survey depth and the self-contradictory per-MAC area figures;
- the numerical proof: softmax over 400-token rows, operators with no golden function, and vectors that never reach production sizes;
- S5 sign-off and completeness: missing sign-offs, port counterparts, register gaps and the UPF reset clamp.

## Automated results

| Command | Result |
| --- | --- |
| `npu-gate check G3` | 17/17 pass. `sota_survey_valid` warns that REF-eyeriss-v2, REF-tpu-v1, REF-ethos-u55 and REF-sg2002 rest only on unpinned URLs |
| `npu-gate check G4` | 14/14 pass; warning: G4 cannot be recorded until G3 passes |
| `npu-perf check` | 6 runs ok and fresh (RUN-15e4c7d257, RUN-22631e5813, RUN-5b71f68740, RUN-d5c4f4eff1, RUN-deff6df7e2, RUN-f6f7d31e92) |
| `npu-trace allocation` | 72 requirements; no unallocated Must hardware requirement; no testable Must without a VP row; no block without a VP row |
| `npu-trace evidence docs/architecture-and-plan` | 19 files, 119 numeric lines, 1 flagged: `allocation.md:82` (the generated summary line, justified) |
| `npu-lint` | 0 problems in `perf/arch.toml`, `perf/arch-pilot.toml`, `perf/kpis.toml`, `perf/model.toml`, `perf/model-pilot.toml`, `constraints/upf/top.upf` and the 10 `rtl/regs/*.rdl` files |
| `regmap.py --check` | 59 registers, 0 errors, 0 warnings; 10 RDL files compared, no drift |
| `upf_draft.py --check` | 4 domains, 0 errors |
| `npu-source check` | 5 pinned sources present and unchanged |
| Golden-model tests (temporary working directory, `PYTHONPATH=model`, `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`) | 78 passed in 2.8 s. The temporary folder was removed. No `__pycache__` or `.pytest_cache` appeared in the project. A `.hypothesis/` folder at the project root predates this run (01:27 UTC, gitignored) and was left in place |

## Spot checks

### REF rows against their sources

| REF row | Source checked | Result |
| --- | --- | --- |
| REF-nvdla-small (`sota-survey.md:20`) | Pinned `nvdla-nv-small-spec`: INT8 data types, MAC_ATOMIC_C/K 8, CBUF 32 × 512 × 8 B = 128 KiB, SDP_BS/BN enabled, SDP_LUT/EW disabled, PDP and CDP enabled | **Confirmed** |
| REF-gemmini (`sota-survey.md:21`) | Pinned `gemmini-configs-scala`: SInt(8) in, SInt(32) accumulator, 20-bit array output, 16 × 16 mesh, Dataflow.BOTH, 256 KB scratchpad, 64 KB accumulator, `has_nonlinear_activations`. Paper (ar5iv 1911.09925): 22FFL, 116K/544K/146K µm², 67.1 % SRAM, 22.8 frames/s on ResNet50 and 18.7 on MobileNetV2 at 1 GHz | **Confirmed**. The "3.0x power" (`sota-survey.md:59`) is quoted without its context: the TPU-like design also runs at 2.7× the clock, so it is not an energy-per-operation ratio |
| REF-eyeriss-v2 (`sota-survey.md:23`) | ar5iv 1807.07928: 192 PEs (16 clusters of 12), 384 MACs, 192 KB global buffer, 246 KB SRAM, TSMC 65 nm LP, 200 MHz, 8-bit data with 20-bit partial sums, 1470.6 inferences/s and 2560.3 inferences/J on sparse MobileNet | **Confirmed** |
| REF-sg2002 (`sota-survey.md:27`) | milkv.io/chips/sg2002: C906 at 1 GHz, C906 at 700 MHz, A53 at 1 GHz; 1 TOPS INT8; 256 MB SiP DRAM; ISP 5M at 30 frames/s with HDR and 3DNR; H.265/H.264 5M at 30 frames/s; 4-lane CSI | **Confirmed**. Confidence should be Low: a board vendor's marketing figure |
| REF-ethos-u55 (`sota-survey.md:26`) | Hot Chips 32 slides 11, 12 and 14: 32 to 256 MAC/cc, 8- or 16-bit activations, weight decoder, autonomous command run with SRAM as scratch, softmax falls back to the CPU | **Confirmed** |
| REF-vta and REF-coral-npu (`sota-survey.md:22`, `:25`) | Pinned `vta-config-json` (buffers 32/256/128/32 KiB, 1 × 16 × 16) and `coralnpu-readme` (RV32IMF_Zve32x, 128-bit SIMD, 8 KB ITCM, 32 KB DTCM) | **Confirmed** |
| Competitor gap COMP-texas-instruments-am62a3 (`sota-survey.md:78`) | ti.com/product/AM62A3: "Neural Processing Unit based on Single-core C7x DSP", "256-bit Vector C7x DSP", "Matrix Multiply Accelerator (MMA), up to 2TOPS (8b)", 1.25 MB L2 | **Wrong as a gap**. TI discloses the organisation: a matrix engine beside a vector DSP, the same organisation as CAND-02. It belongs in a REF row. `competitors.md:47` already mentions the MMA |

### KPI re-derivation by hand (contract §5.3 formulas, DP-03)

- **Peak:** 1,024 × 2 × 600 / 1,000 = 1,228.8 GOPS. Compute roof at utilisation 0.30 = 368.64 GOPS.
- **KPI-01, WL-01 detection rate:**
  - GOP = 6.42 + 0.06 + 0.02 = 6.50 per frame; MB = 22.5 (`perf/model.toml:15-28`).
  - Intensity = 288.9 operations per byte; memory roof = 288.9 × 2.612 = 754.6 GOPS, so the frame is compute-bound.
  - 368.64 / 6.5 = **56.71 frames/s**, margin 183.6 %. Matches `performance-model.md:20`.
- **KPI-04, the thinnest margin (WL-12 concurrent pipeline):**
  - MB = 450 + 368 + 184 + 827 + 220 + 45 + 200 = 2,294; GOP = 130.
  - Intensity = 56.67; memory roof = 148.0 GOPS (memory-bound).
  - 148.0 / 130 = **1.1386 pipeline-seconds/s**, margin 13.86 %. Matches `performance-model.md:23`.
- **KPI-05 cross-check:** 65 + 279.9 + 470 × 0.878 = 757.6 mJ. Over the full second it is 814.9 mJ (margin 18.5 %), as disclosed.
- **Real-time frame budgets:**
  - At Hailo-15L's measured YOLO11n utilisation (146 × 6.5 / 7,000 = 13.6 %, BM-01), WL-01 still reaches 25.7 frames/s.
  - Under WL-12 the NPU's 450 MB/s share allows exactly 22.5 MB × 20 frames/s. That is 0 % margin on its own share; with all of the pipeline's DRAM slack it allows 34.1 frames/s.
  - The 50 ms detection frame budget therefore holds only through the aggregate DRAM slack. The isolated KPI-01 margin overstates the margin in the product's operating condition.

### Technology constants (`perf/arch.toml:11-20`, `design-space.md:18`, `:69-76`)

The production `[tech]` constants come from Gemmini's Intel 22FFL figures, a FinFET node. They stand in for the 22 nm planar node of ADR-0003.

| Constant | Basis | Judgement |
| --- | --- | --- |
| Area per MAC, 600 µm² | 453 µm² per Gemmini PE + 30 % (`design-space.md:69`) | The order of magnitude is plausible. The +30 % is attributed to datapath features, not to the node. No planar-versus-FinFET correction is made |
| SRAM area, 2,200 µm²/KB | Gemmini SRAMs (`design-space.md:70`) | Not adjusted to planar bitcells; probably optimistic |
| Energy, 0.5 pJ/op | Chief-architect estimate (`design-space.md:72`) | Half the 1.15 pJ/op that the S3 NPU power leaf implies (same line) |
| DRAM energy, 122 pJ/byte | Derived from the S3 budget leaf (`design-space.md:73`) | Circular |
| Static power, 470 mW | Derived from the S3 budget leaf (`design-space.md:74`) | Circular. KPI-05 therefore mostly restates the S3 budget |

**Internal contradiction.** The logic budget assumes about 500 gate equivalents (GE) per MAC (`design-space.md:76`, `block-budget.md:104`). Paired with 600 µm² per MAC, that implies 1.2 µm² per GE. A 22 nm-class NAND2 is far smaller: the project's own IHP 130 nm NAND2 is 7.26 µm² (`ppa-budget.md:215`), and (22/130)² scaling gives about 0.2 µm². The pilot budget itself uses 625 GE per MAC for a simpler output-stationary, 24-bit PE (`ppa-budget.md:36`). The 1,000 kGE NPU leaf is therefore probably exceeded.

The pilot constants (`perf/arch-pilot.toml`) correctly use IHP-derived leaves.

### Utilisation (0.30)

- Basis (`design-space.md:75`): Gemmini 36.5 % on ResNet50, RV1126B 16 % (or 32 % on an assumed dense peak) and Hailo-15L 13.6 % on YOLO11n.
- The only measurement on the same workload (Hailo-15L, YOLO11n) is less than half of 0.30. On a 32 × 32 array, YOLO11n's 16- to 64-channel layers and its depthwise head layers also argue for a lower figure.
- KPI-01 survives at 0.136 (25.7 frames/s). The low corner, 0.15, is in the sensitivity table (`design-space.md:51`). No per-point `utilization` overrides were used, although the contract allows them.

### Selection weights and rejections

- **Weights:** Must-bearing criteria carry 0.90; the only Should-only criterion is logic size at 0.10 (`architecture-selection.md:28-34`). This follows MR-001, MR-011 and the SRS priorities.
- **Totals recomputed:** CAND-02 = 0.2·9 + 0.2·9 + 0.15·6 + 0.15·7 + 0.1·7 + 0.1·7 + 0.1·9 = 7.85; CAND-04 = 7.10; CAND-01 = 5.50; CAND-03 = 5.50. All four match.
- **CAND-01 rejection:**
  - "C2PSA softmax on the CPU" holds (nv_small has `SDP_LUT_DISABLE`; Ethos-U55 sends softmax to the CPU).
  - "1.024 TOPS under the margin" is a sizing artefact. CAND-01 and CAND-03 were modelled only at 500 MHz, while CAND-02 got a 600 MHz point.
  - At equal clocks CAND-01 scores about 6.3 and still loses.
- **CAND-03 rejection:**
  - "Breaks REQ-MEM-004" is wrong. REQ-MEM-004 is a floor (≥ 512 KiB for the NPU, `srs.md:79`). The 768 KB breaks the PPA SRAM leaf and root, not the requirement.
  - "No non-GEMM unit" holds.
- **CAND-04 (fallback):** the reason is qualitative ([A2], `architecture-selection.md:69`).
- **ADR-0006:** its claim that CAND-02 is the "only candidate" meeting operators, peak and buffer (`ADR-0006:25`) is false, because DP-05 meets all three.

### Evidence-tag spot checks (all resolve)

- `architecture-spec.md:100`: 300 / 245.1 = 22 % [A3].
- `design-space.md:69`: 453 × 1.3 ≈ 600 [S1][A1].
- `performance-model.md:35`: 1,228.8 × 0.022 / 1.16 = 23.3 [S3][A3].
- `sota-survey.md:106`: 1,024 × 2 × 550 MHz = 1.126 TOPS [A1].
- `isa.md:55`: 80² + 40² + 20² = 8,400 [A3].
- `workload-analysis.md:81`: C2PSA ≈ 2 heads × 400² × (32 + 64) MACs = 0.061 GOP [A2].
- `numerics.md:39`: 2,304 × 2¹⁴ needs 27 bits [A3].
- `block-budget.md:70`: 5,750 kGE.
- `dft-plan.md:31`: 3 % of 5,750 ≈ 170 kGE.

## Competitiveness

Sources: the KPI rows of RUN-5b71f68740, `architecture-spec.md:100`, `competitors.md:20-42` and `benchmarks.md:32-43`.

| Metric | SCS-1 (DP-03, modelled) | RV1106G3 | AM62A3 | Hailo-15L | RV1126B | CV25S / CV72S | V861 / C305X |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Peak INT8 TOPS | 1.229 (KPI-03) | 1.0 | 1 headline (MMA up to 2) | 7 (precision n/a) | n/a dense (3.0 sparse) | n/a | 1 / 2 (precision n/a) |
| YOLO11n 640 frames/s | 56.71 isolated (KPI-01); 25.7 at Hailo's utilisation; at most 34.1 under the WL-12 DRAM share | n/a | n/a | 146 (BM-01) | 73.7 (BM-05) | n/a | n/a |
| Frames/s per peak TOPS | 46.1 modelled; 20.9 at Hailo's utilisation | — | — | 20.9 | 24.6 (sparse denominator) | — | — |
| Whole-SoC power | 757.6 mJ/s by the engine, 815 mW over the full second (KPI-05, DRAM included) | n/a | 2 W typ. (family, full load) | < 3 W | n/a | n/a / < 3 W | n/a |
| Detection per watt | 24.5 inf/s/W at the 20 frames/s target | n/a | n/a | > 48.67 (BM-03, Low) | n/a | n/a | n/a |
| INT8 accuracy retention | not measured (RISK-018) | n/a | n/a | 97.4 % (BM-02) | n/a | n/a | n/a |
| ISP | 245 MPixel/s target, 300 capacity | 8M at 15 frames/s, 2-frame HDR | 315 MPixel/s | 4K30 | 12M at 30 | 504 MPixel/s / n/a | n/a / 5M at 30 |
| Encode | 4MP at 30 H.265 + 640 × 360 H.264 + JPEG (200 MPixel/s) | 8MP at 15 | 4K | n/a | 12M at 30 | 4KP30+, 8 streams / 4KP60 | 4K at 25 / 1080p30 |
| DRAM | DDR3L-1866 x16 in package, 3.73 GB/s | DDR3L x16 in package | LPDDR4 x32, 3733 MT/s | external | external 32-bit | external 32-bit LPDDR | 128 MB in package / external |
| Node | 22 nm planar | n/a | 16 nm FinFET | n/a | n/a | 10 nm / 5 nm | n/a / 11 nm |

**Judgement.** The architecture is state-of-the-art-appropriate for its price class: the 1-TOPS, in-package-DRAM tier of RV1106G3, V861 and SG2002, at a target blended ASP of USD 9.24 (MRD).

- Its organisation (matrix engine + programmable vector unit + autonomous command stream) matches what the class discloses: TI C7x + MMA, Coral NPU, and the Ethos-U command stream.
- Keeping attention and softmax on the NPU is ahead of NPUs that fall back to the CPU.
- It is a tier below Hailo-15L and RV1126B on detection throughput, by design (ADR-0002 MVP scaling).

Weak points against the class:

- no INT4 (RV1106 offers it) and no sparsity;
- 22 nm planar against 16 nm and below for the parts that publish power;
- the shared 16-bit DDR3L as the binding constraint (the same as RV1106);
- a realistic YOLO11n rate probably about half the modelled one.

The 1 W pipeline target is aggressive but not implausible next to AM62A's 2 W.

## Rubric

| # | Criterion | Score | Justification |
| --- | --- | --- | --- |
| 1 | State-of-the-art coverage | 3 | 8 REFs, 4 dataflows, open-source, research and IP; 7/7 spot-checked rows confirmed. However, all 9 S2 competitors are treated as gaps (`sota-survey.md:72-80`) although TI discloses the AM62A NPU; no commercial camera-NPU, vendor-IP or recent ISSCC entry; 4 of 8 rows unpinned |
| 2 | Candidate diversity and selection rigour | 3 | Four genuinely different organisations, weights follow priorities, totals recompute. But the engine cannot tell DP-01 from DP-02 (`design-space.md:25-26`), clocks are unequal, 5 of 7 criteria are scored qualitatively ([A2] `architecture-selection.md:69`), the CAND-03 reason is wrong (`:21` against `srs.md:79`), and ADR-0006:25 overstates |
| 3 | Specification compliance | 3 | 8/8 KPIs ≥ 10 % (thinnest KPI-04, 13.86 %, re-derived); frame budgets hold at Hailo's utilisation and through the WL-12 DRAM slack. But KPI-02's 317.8 is known not to be credible (`performance-model.md:35`), KPI-08 echoes an input, KPI-04 claims REQ-PERF-006/007/008/010 it does not model (`:23`), and accuracy is not shown |
| 4 | Model fidelity | 2 | FinFET constants for a planar node; 0.5 pJ/op is half the S3-implied value (`design-space.md:72`); DRAM energy and static power are circular from the budget (`:73-74`); one utilisation, 2× the same-workload evidence (`:75`); 600 µm² against 500 GE per MAC are inconsistent (`:69`, `:76`). Three-corner sensitivity done (`:49-55`) |
| 5 | Numerics and golden-model coverage | 2 | 11 bit-exact functions, 78 tests pass, accumulator widths well analysed (`numerics.md:36-42`). But softmax is UINT8 over 400-token rows: measured row sum up to 1.5625, no row-sum check (`manifest.toml:74-82`); no golden function for ELTWISE, average pooling, UINT8 × INT8 attention or decompression; vectors far below production sizes (`vectors.py:105`, `:132`, `:176`) |
| 6 | ISA, programming model, HW/SW partition | 3 | Clean versioned descriptor model with queues, SYNC and IRQ; operator mapping table; named CPU post-processing (`isa.md:41-55`). But no UINT8 or average-pool mode, descriptor layout undefined (`:67`), 32-bit descriptor addresses against a 40-bit JOB_ADDR, "FW on BLK-aon" with no processor (`architecture-spec.md:92`), and the WL-07 "before full wake" pre-filter cannot run before a full resume |
| 7 | Micro-architecture completeness | 3 | 60 sub-blocks, 74 ports, 59 registers, 15 clocks, 26 CDC rows, 4 domains with UPF, block budgets. But port counterparts are missing (`microarch-spec.md:142-143`, no interrupt or reset ports), firmware registers are missing (`register-map.md:41-48`, `:65-69`), the UPF clamps RESET_n (`top.upf:34`), there are no sign-offs, and the buffer bandwidth sum omits OS-mode weight streaming and WS partial-sum traffic (`architecture-spec.md:74`) |
| 8 | Verification, DFT and PD plans | 4 | 38 VP rows driven by golden vectors with formal, emulation, FPGA and silicon stages; neat scan-over-SPI pilot DFT (`dft-plan.md:18-21`); the pilot PD fits (`pd-plan.md:30`). Missing: a pre-silicon power-analysis VP for REQ-PWR-001 (VP-018 is silicon at S14 only); a golden reference for ELTWISE coverage; the production PD and DFT budget are deferred |
| | **Total** | **23 / 40** | |

## Checklist G3 (Architecture review)

Automated G3-A1 to G3-A17: all pass (`npu-gate check G3`, 17/17).

| Item | Result | Evidence / note |
| --- | --- | --- |
| G3-H1 State of the art covered | **fail** | Breadth is fine, but `sota-survey.md:72-80` treats every S2 competitor as a gap "not described in the S2 sources". TI discloses the AM62A3 NPU (C7x vector DSP + MMA, 1.25 MB L2), so it must be a REF row; the gap reasons for Hailo, Rockchip and Ambarella were not researched beyond S2 |
| G3-H2 Sources pinned and dated | pass (note) | 5 pinned, `npu-source check` green; 4 unpinned on stable URLs with sections cited (`sota-survey.md:86-93`); years ≤ 2026. Notes: REF-sg2002 Medium should be Low (`:27`); [S11] is listed but never cited (`:94`); every access (2026-12-16) post-dates as_of, covered only by [A2] (`:107`) |
| G3-H3 Candidates genuinely different | pass (note) | Dataflow, non-GEMM support and organisation differ (`architecture-selection.md:19-22`); all in RUN-d5c4f4eff1. Notes: the engine cannot tell them apart (`design-space.md:37`), and CAND-01/03 are modelled at 500 MHz only |
| G3-H4 Criteria reflect SRS priorities | pass (note) | REQ IDs on every criterion; Must-bearing weight 0.90; totals recompute. Notes: qualitative scores ([A2] `:69`), a misread Gemmini power ratio (`:52`), and a wrong CAND-03 reason (`:21` against `srs.md:79`) |
| G3-H5 Selection ADR | pass (note) | ADR-0006 has options, trade-offs, DP-03, consequences for S5 and risks, and cites the selection and the sweep. Note: the "only candidate" sentence (`ADR-0006:25`) is false for CAND-04; the runner-up's real loss reason is qualitative efficiency and energy |
| G3-H6 Dataflow and sizing justified | pass (note) | The pipeline is DRAM-bound and sized by bytes, not MACs (`roofline.md:76`). Note: the 32 × 32 shape is not derived from YOLO11n channel counts, and the model makes traffic independent of SRAM size (`performance-model.md:43`) |
| G3-H7 Fits the S3 budget | **fail** | Peak, power (NPU 80 of 150 mW, `block-budget.md:94`), SRAM and the clock change (ADR-0006) fit. The logic fit, however, rests on 500 GE per MAC (`design-space.md:76`) against 600 µm² per MAC (`:69`), which implies 1.2 µm² per GE (see Spot checks); the pilot uses 625 GE per MAC (`ppa-budget.md:36`). The 1,000 kGE NPU leaf is unsupported |
| G3-H8 Tile fit | pass | DP-07 cell area 0.2248 ≤ 0.2505 mm² usable (`design-space.md:31`, `:42`; RUN-f6f7d31e92) |
| G3-H9 KPI margins credible | pass (note) | All ≥ 10 %, tagged, with three sensitivity corners. KPI-01 holds at the evidence-based utilisation (25.7 frames/s), and the package-level power plane matches REQ-PWR-001. Notes: KPI-02's model value is not credible and its pass rests on [A4] (`performance-model.md:35`, `:57`; RISK-017); KPI-08 echoes the input clock; KPI-04's Req cell over-claims (`:23`) |
| G3-H10 Numerics accuracy | **fail** | The softmax output is UINT8 (`numerics.md:27`) for C2PSA rows of 400 (`:41-42`): LSB 1/256 against the 1/800 rule. `softmax_i8` on 400-entry rows gives a row sum of up to 1.5625, and the manifest has no row-sum tolerance. ELTWISE and global average pooling have no Numerics row. WL-04 accuracy has no cited evidence (`:46`) |
| G3-H11 Golden-model coverage | **fail** | No golden function for ELTWISE add, multiply, upsample or concat (`isa.md:30`), global average pooling (`:51`), the UINT8 × INT8 attention-value product (`numerics.md:41`), or weight decompression (`isa.md:22`). Vectors stop at GEMM K ≤ 16, softmax rows ≤ 32 and conv C ≤ 8 (`vectors.py:105`, `:132`, `:176`) against production 400 and 2,304. Only the pilot layer reaches full size. The project dropped the template's row-length guard and row-sum check (`softmax.py:59-77`) |
| G3-H12 ISA reviewed against compiler needs | **fail** | Mapping is complete at operator level (`isa.md:43-55`). Missing: a UINT8-operand GEMM mode and an average-pool mode. The descriptor layout is deferred to S5 (`:67`) and was not done there. Descriptor addresses are 32-bit while JOB_ADDR is 40-bit (`register-map.md:26`) and the NPU port is 32-bit (`interfaces.md:29`) |
| G3-H13 Accountable sign-off | **fail** | No dated chief-architect review line in the `architecture-spec.md` header (`:1-8`); ADR-0006 is `Proposed` (`:3`) and authored by the same role |
| G3-H14 Change control configured | pass | `config/gates.toml:183` freezes `docs/architecture-and-plan/architecture/**`, `perf/**` and `model/**`; user acceptance is the main session's |
| G3-H15 Evidence tags | pass | Only generated `allocation.md:82` is flagged; `npu-perf check` green; 9 spot checks resolve |
| G3-H16 Risks updated (advisory) | pass | RISK-014 to RISK-019 cover power, area anchor, budget headroom, utilisation, accuracy and DFT (`risk-register.md:40-45`) |
| G3-H17 Security allocation (advisory) | pass | REQ-SEC-001 to REQ-SEC-006 sit on BLK-sec and BLK-dbg (`architecture-spec.md:56`, `:59`) |
| G3-H18 Safety mechanisms | n/a | Automotive off |
| G3-H19 Partition consistent with power states | pass (note) | Every Partition function runs in Active; Standby and Off functions (wake, RTC) are on PD_AON (`power-intent.md:18`). Notes: "Power-state sequencing FW on BLK-aon" (`architecture-spec.md:92`), though AON has no processor; the WL-07 pre-filter "before full wake" (`workload-catalogue.md:30`) can only run after a full Standby exit (`power-states.md:16`), so MR-013's saving is not realised (a Could item) |

**Verdict G3: fail.**

## Checklist G4 (Micro-architecture review, pre-review)

Automated G4-A1 to G4-A14: all pass (`npu-gate check G4`, 14/14), with the warning that G3 is not passed.

| Item | Result | Evidence / note |
| --- | --- | --- |
| G4-H1 Features final | **fail** | Weight decompression is a feature (`isa.md:22`, `microarch-spec.md:34`) with no format, golden function or VP row. The production floorplan and the DFT logic overrun are deferred without an ADR (`pd-plan.md:25`, `dft-plan.md:31`, RISK-019) |
| G4-H2 Ports frozen | **fail** | No dated RTL-designer or chief-architect sign-off anywhere. Missing counterparts: BLK-sec has only `s_apb` and `dbg_lock` (`microarch-spec.md:142-143`), although `architecture-spec.md:56` and `:97` give it AXI ports and a security DMA. BLK-periph, BLK-sec, BLK-ddr and BLK-aon have no interrupt outputs. BLK-clkrst has no reset outputs. One 128-bit `s_axi_mgrs` port serves five managers, two of them 64-bit (`:124`, `:131`, `:140`) |
| G4-H3 Registers reviewed for firmware | **fail** | `regmap.py --check` and `npu-lint` are clean, but there is no compiler-engineer sign-off. BLK-sec lacks key, data, digest, DMA, OTP and unlock-token registers (`register-map.md:65-69`). BLK-venc lacks sub-stream, JPEG and reference addresses (`:41-48`). BLK-isp lacks the sub-stream output and 3A statistics addresses (`:33-40`). JOB_ADDR is 40-bit against the 32-bit NPU port |
| G4-H4 Clock, reset and CDC strategy | pass (note) | 26 crossings with fitting synchronisers; per-domain reset kinds and release order (`clock-reset.md:29-50`, `:85-90`). Note: the DMI response (clk_cpu to clk_tck) and the AON `pd_ctrl` outputs are not listed |
| G4-H5 Power intent matches power states | **fail** | Domains and states match (`power-intent.md:18-21`); the UPF check and lint are clean. But `top.upf:34` clamps every PD_SOC output to 0 with no IO-retention or clamp-1 exception, while `power-intent.md:19` and `:25` require DDR3L RESET_n held high in Standby. A clamp-0 RESET_n resets the self-refreshing DRAM and breaks the resume (REQ-PWR-003, REQ-PERF-013). Every switch is fed from VDD_AON, against the PMIC rail groups (`power-states.md:71`) |
| G4-H6 Block budgets close | **fail** | Roll-ups close (`block-budget.md:70`, `:94`) and NPU power agrees with the model. But the NPU kGE split (`:104`, 500 GE per MAC) contradicts the modelled 600 µm² per MAC, and DFT adds about 170 kGE against 100 kGE of headroom (`dft-plan.md:31`), so the production logic tree does not close |
| G4-H7 Verification plan covers the design | pass (note) | 38 rows with sensible methods, measurable goals and stages (`verification-plan.md:20-59`). Notes: REQ-PWR-001 is verified only on silicon at S14 (VP-018, `:39`), with no pre-silicon power analysis; VP-006's "every ELTWISE mode" has no golden reference |
| G4-H8 DFT plan fits the pilot | pass | Pilot scan over the SPI pins at ≥ 95 % with a reason; JTAG deferred with a reason (`dft-plan.md:18-21`); production 98 % stuck-at and 90 % transition with a reason (`:23`) |
| G4-H9 PD plan fits the tile | pass | 0.50096 mm² at 50 % holds 0.2248 mm² of cells; 24 pins; the rotated macro fits (`pd-plan.md:14-24`, `:30`) |
| G4-H10 Change control configured | pass | `config/gates.toml:219` |
| G4-H11 Evidence tags | pass | Nothing flagged in micro-architecture; spot checks resolve (`block-budget.md:70`, `dft-plan.md:31`; FRAME_SIZE reset 0x05F00A80 = 2688 × 1520) |
| G4-H12 Risks updated (advisory) | fail (note) | No risk row for 600 MHz timing on 22 nm planar, for CDC, or for the DDR IO-retention sign-off that `ADR-0007:28` names |
| G4-H13 Safety in the micro-architecture | n/a | Automotive off |

**Verdict G4: fail** (a pre-review; it cannot pass before G3).

## Blocking items

**G3**

1. **Softmax at production size** (G3-H10, G3-H11). Use a UINT16 output (or the template's `softmax_i8_u16`) for the 400-token C2PSA rows. Add the row-length guard, `sum_error` and `sum_tolerance` to the manifest, and vectors at length 400.
2. **Golden functions, Numerics rows and VP coverage for every data-transforming command** (G3-H11). This means the ELTWISE modes (add and multiply with requantisation, upsample, concat), global average pooling, the UINT8 × INT8 attention-value product (or an INT8 redefinition), and the weight-compression decoder (or remove compression by ADR). Add vectors at production reduction lengths (K = 2,304 for convolutions; 400 for GEMM).
3. **Reconcile the per-MAC area with the GE budget** (G3-H7). Re-derive the NPU logic size and either close the 1,000 kGE leaf or raise it through an ECO on the S3 logic tree.
4. **Survey depth** (G3-H1). Add REF rows for the disclosed competitor NPUs (at least the TI AM62A C7x + MMA) and re-justify each remaining gap.
5. **ISA completeness** (G3-H12). Add the UINT8-operand and average-pool modes, and a descriptor field layout whose address widths agree with the 32-bit NPU port and JOB_ADDR.
6. **Chief architect's dated review** (G3-H13) of the selection and the architecture spec. Also correct the "only candidate" sentence in ADR-0006 and CAND-03's REQ-MEM-004 reason.

Conditions to clear with them (not blocking on their own):

- a cycle-level or vector-unit cross-check for KPI-02 and the C2PSA block (RISK-017);
- per-point utilisation overrides, including a YOLO11n-specific one near the 13.6 % evidence;
- Req cells limited to what KPI-04 and KPI-08 actually model;
- REF-sg2002 Confidence set to Low.

**G4** (after G3)

1. Dated sign-off lines: ports by the RTL designer and chief architect; registers by the compiler engineer.
2. Port counterparts: BLK-sec AXI ports and the security DMA, interrupt outputs to `irq_in`, reset outputs, and per-manager AXI ports with width conversion.
3. Firmware registers for BLK-sec, BLK-venc (sub-stream, JPEG, references) and BLK-isp (sub-stream, 3A).
4. UPF: IO retention or clamp-1 for DDR3L RESET_n (and CKE held low), and switch supplies taken from the core rail.
5. A production logic tree that closes with the corrected per-MAC GE and the DFT logic.
6. Weight compression either specified (format, golden function, VP) or removed by ADR.

## Harness defects (separate from project defects)

1. **`golden_model_verified` and `numerics_valid` cannot see a missing row-sum check.**
   - The project's softmax dropped the template's row-length guard, UINT16 variant and `sum_error`/`sum_tolerance`. The template's `vectors.py` has 15 references to `sum_tolerance`; the project's has none.
   - Both checks stay green, and nothing compares the output LSB with the longest row that `numerics.md` names.
   - Suggested fix: require the sum fields for any `op = "softmax"` function, and check the LSB against stated row lengths.
2. **No check ties ISA opcodes to Numerics rows, or vectors to production sizes.** An opcode whose Operation transforms data (ELTWISE, LOAD with decompression) passes `isa_valid` and `numerics_valid` with no golden function. Vector shapes are never compared with the reduction lengths `numerics.md` states.
3. **The builtin engine charges static power only over busy time.**
   - So `energy_mj_per_inference` on a "one pipeline-second" ops workload understates package power by about 57 mJ here; the authors patched this in prose.
   - `power_w` overstates it the other way.
   - There is no metric for average power at a fixed real-time rate.
4. **KPIs and allocation over-credit.**
   - Point-level KPIs such as `clock_mhz` and `peak_tops` restate design inputs and pass trivially.
   - `npu-trace allocation` counts every REQ in a KPI's Req cell as KPI-covered: KPI-04 credits REQ-PERF-006/007/008/010, which the engine does not evaluate.
5. **As-of semantics are ambiguous for a live project.**
   - `as_of` was fixed at init (2026-12-14), and S4 ran on 2026-12-16.
   - Every S4 access date and every source-pack `retrieved` date post-date `as_of`, yet neither `sota_survey_valid` nor `npu-source check` reports it.
   - The checklist rule "a source dated after as_of is a finding" then makes every S4 source a finding unless publication date and access date are told apart.
6. **`upf_draft.py` emits a blanket isolation.**
   - It writes clamp-0 on all outputs and feeds every switch from VDD_AON.
   - It cannot express the IO retention or clamp-1 exceptions that the Power-domain table's prose names, and `--check` stays clean.
7. **No automated check for the sign-off lines** that G3-H13, G4-H2 and G4-H3 require (G1 checks the product manager's agreement line in a similar way). All three are absent here while G3 shows 17/17 and G4 14/14.
8. **`npu-trace evidence` flags the generated `allocation.md`** summary line (`allocation.md:82`). Generated files should be skipped, or the generator should write trace IDs.
9. **Hygiene.**
   - `golden-model.md:35-38` tells users to run pytest from the project root. Hypothesis then writes `.hypothesis/` there whatever `-p no:cacheprovider` says, as happened in this project (pre-existing, gitignored).
   - The documented command should use a temporary working directory, as `npu-perf golden` does.
   - Gitignored `__pycache__` folders sit in `skills/python-golden-model/templates/model/npu_golden/`, `skills/register-map/scripts/` and `skills/low-power-upf/scripts/` (local only).
10. **`microarch_valid` only checks that every block has ports.** It does not check that a manager port has a subordinate counterpart or that interrupt outputs reach a CPU input. Both gaps here went unflagged.
