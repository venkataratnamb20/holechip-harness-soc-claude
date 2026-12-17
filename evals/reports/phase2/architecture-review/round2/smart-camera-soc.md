# Architecture review, round 2: smart-camera-soc

**Date:** 2026-12-17
**Reviewer:** independent senior chip-architecture reviewer acting as `npu:gate-reviewer`; fresh context; read-only on the project and the plugin (no gate recorded, nothing approved, no file changed except this report)
**Project:** `examples/smart-camera-soc` (SoC, edge, pilot `open-shuttle` TTIHP27a on IHP SG13G2, production 22 nm planar, automotive off, `as_of` 2026-12-14), plugin `npu` 0.6.0, stage S4 with G3 and G4 open

## Method

- Standard: `agents/gate-reviewer.md`, `skills/gate-review/SKILL.md`, the G3 and G4 tables of `skills/gate-review/references/checklists.md` (lines 94-171) and `docs/dev/phase2-contract.md` §4 to §6. Evidence only; the authors' reasoning in prose was checked against files and runs, never taken as evidence.
- Every automated check of the task was run by me from the plugin root with `--project-dir examples/smart-camera-soc` (results below). `npu-perf kpi` and `npu-perf sweep` (base and low corner) were re-run with `--no-record`; `perf/runs/` was unchanged afterwards. The golden-model tests ran from a temporary directory with `PYTHONPATH=<project>/model PYTHONDONTWRITEBYTECODE=1 HYPOTHESIS_STORAGE_DIRECTORY=<tmp>`; no cache landed in the project.
- Independent checks: KPIs re-derived by hand from `perf/*.toml` with the §5.3 formulas; the selection matrix recomputed; golden vectors recomputed with numpy without importing `npu_golden`; four pinned sources read with `npu-source text`; three unpinned sources read on the web (TI AM62A3 product page, TI E2E FAQ, Gemmini paper on ar5iv).
- Order: the scores and verdicts below were written before I opened the project's `quality/` files and the round-1 review; "Since round 1" was added after.

## Summary

| Gate | Verdict | Blocking items |
| --- | --- | --- |
| G3 Architecture review (not recorded) | **Pass with conditions** | C1 no accuracy evidence for WL-04 or for the INT8-logit attention softmax (G3-H10); C2 ISA gaps: vector-unit microcode load path, the QK score requantisation before SOFTMAX, the DFL expectation step (G3-H12). Automated 19/19. |
| G4 Micro-architecture review (pre-review; G3 not passed) | **Fail** | B1 missing ports for the self-refresh acknowledge and the per-domain reset requests (G4-H2); B2 UPF without level shifters or a power-state table, and a Standby-exit order that cannot work (G4-H5); B3 PLL reset values that deadlock boot, DDR mode and refresh registers missing (G4-H3); B4 clk_noc and clk_apb logic in PD_NPU and PD_MEDIA never reset when only that domain is cycled (G4-H4); B5 the pilot SRAM test needs an SPI read the command set does not have (G4-H8). Automated 14/14. |

**Rubric total: 28 / 40** (3, 3, 4, 3, 4, 4, 3, 4)

## Automated results

| Command | Result | Note |
| --- | --- | --- |
| `npu-gate check G3` | 19/19 pass | `sota_survey_valid` warns that REF-eyeriss-v2, REF-tpu-v1, REF-ethos-u55, REF-sg2002 and REF-hailo-dataflow rest only on unpinned URLs |
| `npu-gate check G4` | 14/14 pass | warning: G4 cannot be recorded until G3 is passed (pre-review) |
| `npu-gate ci` | passed | 35 files, 0 errors, 0 warnings; G0 to G2 intact; G3 19/19 (information) |
| `npu-perf check` | 9 runs ok, fresh | RUN-e15112b943 sweep, RUN-45f2714edb kpi, RUN-b1f4cbaeb3 and RUN-9c95180b7e workload, RUN-9ecae4f30e pilot sweep, RUN-7cfc0e790f and RUN-0056c3753e corners, RUN-9c638aa0d2 import, RUN-b4fe6750a1 golden |
| `npu-perf kpi --no-record`, `sweep --no-record` (base and `perf/sensitivity/arch-low.toml`) | reproduce RUN-45f2714edb, RUN-e15112b943, RUN-7cfc0e790f | the sweep's own `Selected` column marks DP-08 (objective best); `design-space.md:28` selects DP-02 by the chief architect's decision |
| `npu-source check` | 6 present and unchanged, exit 0 | 6 notes: every pinned source was retrieved 2026-12-16 or -17, after `as_of`, with no `published` date recorded |
| `npu-trace allocation` | 72 requirements, no gaps | no unallocated Must, no dangling reference, every testable Must has a VP row, every Analysis Must an `analysis` row |
| `npu-trace validate` | 35 files, 0 errors, 0 warnings | |
| `npu-trace evidence docs/architecture-and-plan` | 19 files, 178 numeric lines, 0 untagged | |
| `npu-lint` on 7 perf TOMLs, `top.upf`, `pilot.upf`, 10 RDL files | 0 problems | RDL check is structural only (braces, `addrmap`); PeakRDL is not installed and the JSON reports nothing as skipped |
| `regmap.py --check` (project folder) | 138 registers, 0 errors, 0 warnings; 10 RDL files compared, no drift | |
| `upf_draft.py --check` / `--pilot --check` | 5 domains, 0 errors / 1 domain, 0 errors | checks the table only; it does not compare the hand-edited `top.upf` with the table |
| Golden-model tests (temporary directory) | 127 passed | matches RUN-b4fe6750a1 |

## Spot checks

### (a) Reference rows against their sources

| REF row | Source read | Result |
| --- | --- | --- |
| REF-nvdla-small (`sota-survey.md:20`) | pinned `nvdla-nv-small-spec`, page 1 | MAC_ATOMIC_C 8 × K 8 = 64 MACs; CBUF 32 banks × 8 bytes × 512 = 128 KiB; SDP_LUT and SDP_EW disabled; PDP and CDP enabled: matches |
| REF-vta (`:22`) | pinned `vta-config-json` | LOG_BLOCK 4 (16 × 16 = 256 MACs), 8-bit input and weight, 32-bit accumulator; 32 KiB input, 256 KiB weight, 128 KiB accumulator, 32 KiB micro-op buffers: matches |
| REF-gemmini (`:21`) | pinned `gemmini-configs-scala` lines 21-60; ar5iv of [S3] on the web | 16 × 16 mesh, SInt8, 32-bit accumulator, 20-bit array output, `Dataflow.BOTH`, 256 KB scratchpad, 64 KB accumulator; paper Fig. 6: 116K, 544K, 146K µm², SRAMs 67.1 %; 22.8 and 18.7 frames/s at 1 GHz; TPU-like 3.0x power at 2.7x clock: matches, and supports the 2,125 to 2,281 µm² per KB of `design-space.md:92` |
| REF-coral-npu (`:25`) | pinned `coralnpu-readme` | RV32IMF_Zve32x, four-way scalar and two-way vector dispatch, 128-bit SIMD, 8 KB ITCM, 32 KB DTCM: matches |
| REF-ti-am62a (`:28`, [S17], [S19]) | TI AM62A3 product page and E2E FAQ on the web | "up to 2TOPS (8b) at 1.0GHz", 256-bit C7x, 1.25 MB L2 with SECDED, LPDDR4 32-bit 3733 MT/s, 315 MPixel/s; `perfsim_time_ms` 22.92888 for `yolov8_nano_lite_640x640`, logs dated 2025-01-05: matches |

Not checked: TI SPRAD74 (the 32 × 32 = 1,024-MAC statement; consistent with 2 TOPS at 1 GHz) and the Hailo IEEE Spectrum article. Dating: the six pinned files carry no publication date and were fetched after `as_of`; `sota-survey.md:117` [A2] assumes the default configurations predate it, which is plausible for these long-standing files but unproven (G3-H2 note).

### (b) KPIs re-derived from `perf/*.toml` and contract §5.3

DP-02 main engine: 1,024 × 2 × 0.5 GHz = 1,024 GOPS × 0.30 = 307.2 GOPS effective (`perf/arch.toml:25`, `:94-100`); vector engine 32 × 2 × 0.5 GHz × 0.5 = 16 GOPS (`:102-108`); DRAM 2.612 GB/s.

| KPI | Hand calculation | Model (`performance-model.md:21-26`) |
| --- | --- | --- |
| KPI-01 WL-01 | conv max(6.454 / 307.2 = 21.01 ms, 22.5 MB / 2.612 = 8.61 ms) + attention 0.0614 / 307.2 = 0.20 ms + vector 0.04 / 16 = 2.50 ms = 23.71 ms → 42.18 frames/s | 42.18 ✓ |
| KPI-04 WL-12 | op 1 max(130.31 / 307.2 = 0.4242 s, 1,925 / 2,612 = 0.7370 s) + op 2 0.8 / 16 = 0.05 s = 0.787 s → 1.271 pipeline-s/s | 1.271 ✓ |
| KPI-05 WL-12 package | dynamic 130.31 GOP × 0.5 pJ + 0.8 × 1.0 + 1,925 MB × 120 pJ = 65.2 + 0.8 + 231.0 = 297.0 mJ per s; + 578 mW static = 0.875 W; low corner 130.31 × 1.15 + 0.8 + 1,925 × 0.14 + 578 = 998.2 mW | 0.875 ✓; 0.9982 (RUN-7cfc0e790f) ✓ |
| KPI-02, -06, -07 | 3.45 + 5.0 + 1.25 = 9.70 ms → 103.1; 26.61 + 0.013 + 0.625 = 27.25 ms → 36.70; DRAM-bound 0.353 / 2.612 = 0.135 ms | ✓ ✓ ✓ |

- **Concurrent pipeline as one operator** (`perf/model.toml:99-124`, `workload-analysis.md:18`, `performance-model.md:41`). Sound as a capacity check: total demand 1,925 MB/s ≤ the 2,612 MB/s sustained cap, which is what REQ-MEM-003 states, and NPU compute 0.42 s per second. It is a necessary, not a sufficient, condition: it assumes perfect overlap of the array with every master's streams and an evenly spread NPU spill, whereas YOLO11n's early high-resolution layers carry most of the spill while running at 0.22 to 0.42 spatial utilisation (`workload-analysis.md:57`); the per-frame argument is an average-rate argument. Acceptable at G3 with VP-015 (`verification-plan.md:37`) as closure; KPI-04's 27 % is a bandwidth margin, not a latency proof.
- **Package power.** 455 of the 875 mW are S3 budget leaves for blocks that are not modelled (ISP, encoder, core, CSI-2, interconnect, always-on; `perf/arch.toml:24`, `design-space.md:96`), so KPI-05 says "NPU and DRAM fit if the rest of the SoC meets its leaves". The NPU energy of 0.5 pJ per operation is a Low-confidence bottom-up estimate (`design-space.md:94`); at the 1.15 pJ the S3 NPU leaf implies, the margin is 0.18 %. The plane (`supply`, η = 1.0 at the package pins, `design-space.md:105`) and the corner (25 °C, typical silicon, `srs.md:87`) match the requirement.
- **Sensitivity defect.** `design-space.md:64` says every per-point utilisation and energy override is scaled at the corners, but the vector engine keeps 0.5 utilisation and 1.0 pJ in `perf/sensitivity/arch-low.toml:107-108`. Hand check: with the vector unit also at 0.19 utilisation WL-01 still reaches about 24.9 frames/s and WL-03 about 45.6 frames/s, so no verdict changes.

### (c) Selection matrix recomputed (`architecture-selection.md:28-36`)

Weights sum to 1.00. CAND-01 0.4 + 0.4 + 0.3 + 1.05 + 0.7 + 0.8 + 0.8 = 4.45; CAND-02 1.6 + 1.8 + 1.2 + 1.2 + 0.7 + 0.7 + 0.8 = 8.00; CAND-03 0.6 + 0.8 + 0.75 + 1.05 + 0.3 + 0.4 + 0.6 = 4.50; CAND-04 1.8 + 2.0 + 1.35 + 0.9 + 0.6 + 0.4 + 0.8 = 7.85. All equal the Candidate table (`:21-24`). Both robustness perturbations of `:59` reproduce (8.0 against 8.0; 8.05 against 8.10): the second flips the ranking. The power gap that decides it, 0.875 against 0.901 W, is (0.7 − 0.5) pJ × 130.31 GOP = 26 mW, the assumed per-operation overhead of CAND-04 (`design-space.md:102` [A12]), not a modelled effect.

### (d) Golden functions against independent references at production sizes

A numpy script outside the project, without importing `npu_golden`, recomputed every vector:

| Function | Vectors | Largest size | Result |
| --- | --- | --- | --- |
| `conv2d_i8` | 64 | reduction 4,608 | 0 mismatches |
| `conv2d_a16w8` | 64 | reduction 2,304, INT16 to ±32,765 | 0 mismatches |
| `conv2d_u8i8` | 64 | reduction 36, UINT8 0 to 255 | 0 mismatches |
| `gemm_i8` | 64 | K 2,048 | 0 mismatches |
| `gemm_u16i8` | 64 | K 400, probabilities to 65,455 | 0 mismatches |
| `softmax_i8_u16` vs float softmax | 64 | rows of 400 | worst 1.000 LSB (1.525e-5 ≤ bound 1.75e-5); worst row-sum error 9.77e-4, 0.32 of its tolerance; uniform 400-row gives 164 per element (ideal 163.84), sum 65,600 |
| `softmax_i8` vs float softmax | 64 | rows of 127 | worst 1 LSB; every row sum within tolerance (worst 0.67 of it) |
| `requantize` vs acc × real | 64 | shifts to 46 | worst 0.461 LSB |

The accumulator widths of `numerics.md:51-55` re-derive (21-bit column sums in a 22-bit PE; 28 bits at 4,608; 33 bits for the UINT16 × INT8 product at 400; 39 bits for the Q30 softmax sum). The random vectors reach only 21 bits of accumulator at 4,608 terms, so the width proof rests on `required_acc_bits`, not on the vectors. Minor coverage notes: `global_avgpool_i8` vectors stop at 7 × 7 while WL-03's squeeze-and-excitation pools 40 × 40 maps; the activation-table functions fix 5 fractional bits while `LUTLD` loads arbitrary per-layer tables (`isa.md:29`).

### (e) Ports, registers, clocks, power domains, UPF and power states

Consistent: domains against the S3 states (`power-intent.md:18-22` against `power-states.md:14-17`); Partition States against domains (`architecture-spec.md:90-112`); clock and reset fan-out widths (28 and 31 bits sum correctly, `microarch-spec.md:300-301`); the 48 DDR3L pins and the 46 + 2 + 2 + 16 + 21 pad bus (`:215-243`); the IO-retention concept for DRAM self-refresh (PD_DDRIO on the DRAM rail, latches on CKE and RESET_n, DRAM VDD and VDDQ kept, `power-intent.md:19-27`, `top.upf:47-48`). Defects:

1. **Self-refresh handshake has no port.** `register-map.md:75` says the power sequencer waits for `IN_SELF_REFRESH` before it latches IO retention, and `power-intent.md:41` says the controller "acknowledges", but `BLK-ddr` has no output to `BLK-aon` and `BLK-aon` no such input (`microarch-spec.md:212-221`, `:284-295`), and no clk_ddr → clk_rtc CDC row exists (`clock-reset.md:56-102`). Either add the port and CDC row, or state that software orders it and runs the last suspend steps from on-chip memory.
2. **Standby exit cannot run in the stated order.** `power-intent.md:42`: "the controller exits self-refresh with CKE driven low; then BLK-aon releases the IO retention". Self-refresh exit needs CKE high, which the latch prevents. The order must be: restore the controller, drive CKE low and RESET_n high at its outputs, release retention and isolation, then exit self-refresh (CKE high, tXS), ZQ calibration and retraining.
3. **No level shifters.** VDD_CORE 0.8 V (PD_SOC, `BLK-ddr`) drives VDD_DDR 1.35 V (PD_DDRIO, `BLK-ddr-io`) through `pad_tx`, `pad_cke` and others, and the 0.8 V `pd_soc_ioret` controls latches powered from VDD_DDR (`top.upf:47-48`); `top.upf` has no `set_level_shifter` and no power-state table (`add_power_state`); states appear only as comments (`top.upf:35-40`).
4. **PD_DDRIO is "Switchable No" but is off in Off** (`power-intent.md:19`, `power-states.md:17`); the UPF needs it as an externally switched supply in its state table.
5. **Per-domain resets have no port.** `power-intent.md:41-42` has the sequencer assert and release the PD_NPU and PD_MEDIA resets and `clock-reset.md:39` names "the PD_NPU power-up sequence" as a source of `rst_npu_n`, but `BLK-aon` drives only `pd_ctrl` (iso, ioret, switch enables) and `soc_rst_req` (`microarch-spec.md:288-291`).
6. **Switchable domains with unreset logic.** `BLK-npu-ctrl.axi_bridge` and `csr` (clk_noc, PD_NPU, `microarch-spec.md:36-37`) and the media `axi_if` and APB sides are reset only by `rst_noc_n` and `rst_apb_n` (`clock-reset.md:40`, `:45`), which are not asserted when `PD_REQ.NPU_OFF` or `MEDIA_OFF` (`register-map.md:152`) cycles one domain; asynchronous FIFOs would restart with one side unreset.
7. **Boot deadlock in the register reset values.** `PLL_CTRL` resets to `PLL_EN = 0`, `BYPASS = 0` (`register-map.md:155`), while `rst_cpu_n` and `rst_noc_n` release only after PLL0 and PLL2 lock (`clock-reset.md:38`, `:40`); no hardware auto-start is stated.
8. **DDR registers too thin for firmware.** Seven registers with only tRCD, tRP and CL (`register-map.md:73-79`): no mode-register (MR0 to MR3) programming, no tREFI, tRFC, tXS, tFAW or tWR, no training results (only drive, ODT and ZQ codes are saved for resume).
9. **Vector local memory ownership.** `architecture-spec.md:49` puts the 32 KiB vector memory inside `BLK-npu-buffer`'s 512 KiB; `:71` and `microarch-spec.md:29` put it in `BLK-npu-vector`. How microcode reaches it (no command or register; `VERSION.UCODE` is read-only with no stated source, `register-map.md:22`) is undefined.
10. Advisory: the DDR controller scheduler on clk_ddr at 933 MHz (`clock-reset.md:18`, `microarch-spec.md:61`) is aggressive for 22 nm planar (a 1:2 DFI ratio is usual) and has no risk row; no sensor MCLK output in the Port table; the IO rail's state in Off (power-button wake pad) is not stated (`power-intent.md:73`).

### (f) Optimistic, back-derived or off-point numbers; retired KPIs

- **Operating point.** DP-02 equals SPEC-002 and SPEC-101 (1,024 MACs, 500 MHz) and every KPI is judged there (`design-space.md:17`, `performance-model.md:11`). ✓
- **Utilisation 0.30** sits between the same-array-size end-to-end evidence (0.185 on AM62A, `design-space.md:97`) and the mapped spatial bound 0.8951; KPI-01 still passes at 0.19 (27.79 frames/s). Not a margin-maker. ✓
- **NPU energy 0.5 pJ per operation** (Low confidence) is what gives KPI-05 its 10 % margin; the S3 leaf implies 1.15 pJ and leaves 0.18 %. Optimistic end of plausible for 22 nm planar at the NPU boundary; tracked as RISK-014 and RISK-021 (`risk-register.md:40`, `:47`).
- **Rest-of-SoC power** is budget, not model (455 mW).
- **WL-01 traffic** of 22.5 MB per frame is the S3 assumption, not derived from the 512 KiB buffer and the layer list (`performance-model.md:51`, `workload-analysis.md:84`); a rough layer count suggests it is about right, not demonstrably conservative.
- **The 8.7 GOP of YOLOv8n-lite** used for the AM62A utilisation is "a recalled Ultralytics figure" (`design-space.md:97`), honestly flagged.
- **Retired peak and clock KPIs** (`performance-model.md:32-33`, `perf/kpis.toml:4-7`). Legitimate: 1,024 × 2 × 500 MHz = 1.024 TOPS is an identity of two frozen spec rows and a KPI would add no model evidence; REQ-PERF-005 is carried by the ISA rows of `CONV` and `GEMM` (`isa.md:26-27`) and closed by VP-002 (`verification-plan.md:24`). The residual risk is real and stated: the spec defines both at the typical corner (`srs.md:49`, `:165`; VP-039 at typical only), so any shortfall in timing fails a Must, with 2.4 % headroom (RISK-020, `risk-register.md:46`). The harness lets an ISA Req cell "cover" a Must performance requirement, which here is honest but could hide a failing margin elsewhere (harness note 5).

## Competitiveness

SCS-1 is a same-class answer to the Rockchip RV1106G3 (`competitors.md:23`, `:37`): 1.0 TOPS INT8, a 2 Gb x16 DDR3L in the package, 4MP30 two-exposure HDR with 3DNR and H.265, now with a 64-bit RISC-V core in place of a Cortex-A7. Its modelled differentiators are full on-NPU execution of YOLO11n including C2PSA (REQ-SW-002), 42 frames/s standalone and 20 frames/s inside the pipeline at 0.875 W for the whole package (against AM62A's 2 W typical and CV72S's < 3 W, `benchmarks.md:39-40`), and an ONNX flow. The modelled 42 frames/s per TOPS on YOLO11n (0.30 utilisation) is above AM62A's same-array efficiency (about 0.185) and in line with RV1126B's 73.7 frames/s at 3 TOPS sparse; Hailo-15L (146 frames/s, 7 TOPS) is a class above.

Against the state of the art it is an MVP: 22 nm planar, 1 TOPS, no INT4 (RV1106 and RV1126B offer INT4; ADR-0004), no sparsity, no frame-buffer or reference compression (deferred as ADR-0009 option D while the pipeline is DRAM-bound at 73.7 % of the cap), and a 16-bit DDR3L that caps any future NPU growth. The power lead rests on budgets for the ISP and encoder and on a Low-confidence NPU energy. The survey does not consider licensing an NPU (VeriSilicon VIP, Arm Ethos-U85, Cadence or Synopsys NPU IP), which is the usual route for camera-SoC newcomers; the build decision is therefore not tested against buy.

## Rubric

| # | Criterion | Score | Justification |
| --- | --- | --- | --- |
| 1 | State-of-the-art coverage | 3 | Ten references across open source, research and commercial, two dataflow families plus `other` (`sota-survey.md:20-29`); TI AM62A and Hailo now surveyed from the competitors' own disclosures, seven gaps with researched reasons (`:76-84`); five references checked true (spot check a). Missing: licensable camera-SoC NPU IP (VeriSilicon VIP, Ethos-U85, Cadence, Synopsys), Rockchip's NPU as documented in its TRMs, and 2023-2026 research; 10 of 16 web sources unpinned (`:108-110`). |
| 2 | Candidate diversity and selection rigour | 3 | Four genuinely different organisations in one sweep at the frozen point (`architecture-selection.md:21-24`, RUN-e15112b943); totals recompute; robustness stated honestly (`:59`). But CAND-01 and CAND-03 fail Must requirements by construction, the real contest is decided by 0.15 points that a 0.05 weight shift reverses, the deciding power gap is the assumed 0.7 against 0.5 pJ (spot check c), and buy-versus-build is absent. |
| 3 | Specification compliance | 4 | DP-02 at the frozen SPEC-002 and SPEC-101 (`design-space.md:17`); six KPIs pass with ≥ 10 % (`performance-model.md:21-26`); budgets close against the S3 roots with deviations in ADR-0009, ADR-0010 and RISK-021 (`block-budget.md:73`, `:101-104`); every Must allocated. Thin: peak at 2.4 %, clock at 0 %, package at 0.18 % at the low corner, logic headroom 12 kGE, power headroom 5 mW. |
| 4 | Model fidelity | 3 | Engine version 3 per-operator model, layer-by-layer mapping of YOLO11n and ResNet50 (RUN-9c638aa0d2), utilisation anchored on TI perfsim, recorded corners (`design-space.md:62-74`). Limits: concurrency merged by hand into one operator, WL-03 not layer-counted, traffic independent of SRAM size, 455 mW of budgeted power inside the "model", vector unit not varied at the corners, no cycle-level cross-check (`performance-model.md:46-53`). |
| 5 | Numerics and golden-model coverage | 4 | 20 bit-exact functions with vectors at the production sizes, UINT16 softmax with row-sum checks, accumulator widths derived (`numerics.md:22-56`, `golden-model.md:59-65`); independent recomputation matches (spot check d); 127 tests pass. Condition: no measured or cited INT8 accuracy for WL-04 or the INT8-logit attention (`numerics.md:60-62`). |
| 6 | ISA, programming model and HW/SW partition | 4 | Concrete 32-byte descriptor layout, three queues with tokens, version checks, operand modes, per-operator compiler mapping and named host post-processing (`isa.md:9-83`); Partition table with states (`architecture-spec.md:88-112`). Minor gaps: microcode load path, the QK score requantisation before `SOFTMAX` and the DFL expectation (`isa.md:73-74`), no raw SRAM access in the pilot SPI set (`isa.md:38-42`). |
| 7 | Micro-architecture completeness | 3 | Broad and mostly consistent: 73 sub-blocks, 214 ports with Peers, 45 CDC rows, 138 registers, five domains (G4 checks). But spot check (e) found missing sequencing ports, an impossible Standby-exit order, no level shifters or state table in the UPF, unreset logic in switchable domains, a boot-deadlocking PLL reset value and a DDR register set too thin to bring up the memory. |
| 8 | Verification, DFT and physical-design plans | 4 | VP rows for every block and Must with sensible methods and measurable goals, including pre-silicon power (VP-044) and `analysis` rows for the Analysis Musts (`verification-plan.md:23-66`); pilot scan through SPI and itemised production JTAG, scan, MBIST and compression (`dft-plan.md:18-26`); pilot fits the 4x4 tile with 10 % headroom (`pd-plan.md:29`). Minor conditions: the pilot SRAM march (`dft-plan.md:20`, VP-034) needs an SPI command that does not exist; no static low-power check; timing sign-off at the typical corner only (VP-039); no production die-area estimate (`pd-plan.md:25`). |

## Checklist G3

Automated G3-A1 to G3-A19: 19/19 pass (`npu-gate check G3`).

| Item | Result | Evidence |
| --- | --- | --- |
| G3-H1 State of the art covered | pass (advisory) | `sota-survey.md:20-29`, `:76-84`; two competitors as REF rows, gaps researched; advisory: licensable NPU IP and Rockchip TRM disclosures not surveyed |
| G3-H2 Sources pinned and dated | pass (note) | 6 pinned (`npu-source check`), unpinned ones are stable URLs with sections (`sota-survey.md:90-106`); spot check (a) true; pinned files undated and fetched after `as_of`, covered by assumption `:117`; Confidence honest (Hailo and SG2002 Low, `:27`, `:29`) |
| G3-H3 Candidates genuinely different | pass (advisory) | `architecture-selection.md:21-24`; four dataflows and organisations in RUN-e15112b943; advisory: two candidates fail Musts by construction |
| G3-H4 Criteria reflect SRS priorities | pass (note) | every criterion cites REQs (`:30-36`); every criterion but logic size (a Should) cites a Must, 0.90 of the weight; three scores from RUN-e15112b943, four from survey and budget [A2] (`:71`); rejected rationales name the missed REQ (`:21`, `:23`); note: decisive gap rests on [A12] |
| G3-H5 Selection ADR | pass | `ADR-0006:13-35`: all options, runner-up CAND-04 and why it lost, consequences, fallback, revisit triggers, cites the selection and RUN-e15112b943 |
| G3-H6 Dataflow and sizing justified | pass (note) | array shape from the layer mapping (`design-space.md:60`); DRAM-bound pipeline answered by traffic cuts (ADR-0009); note: 512 KiB and the 22.5 MB spill are S3 inputs, not derived (`performance-model.md:51`) |
| G3-H7 Fits the S3 budget | pass | `block-budget.md:73`, `:101`; NPU leaf 1,066 against 1,000 kGE and DRAM leaf 340 against 280 mW recorded (ADR-0010, RISK-021) |
| G3-H8 Tile fit | pass | DP-07 0.2248 mm² against 0.25048 mm² (`design-space.md:59`, RUN-9ecae4f30e) |
| G3-H9 KPI margins credible | pass with condition | margins re-derived (spot check b); plane and corner right (`design-space.md:105`, `srs.md:87`); KPI-05's 12.5 % rests on 0.5 pJ (Low) and 455 mW of budget leaves, 0.18 % at the S3-implied energy; concurrency check sound as capacity only; retired KPIs legitimate (spot check f) |
| G3-H10 Numerics accuracy | **condition C1** | formats, methods and bounds complete; softmax LSB 1/65536 < 1/800 at 400 tokens (`numerics.md:46`); accuracy evidence only Hailo's 97.4 % on YOLO11n with another quantiser, none for WL-04 or the INT8-logit attention (`:60-62`), RISK-018 |
| G3-H11 Golden-model coverage | pass | every data-transforming ISA op mapped (`isa.md:26-34`), vectors at production sizes and row sums (spot check d); advisory: average-pool and table coverage notes |
| G3-H12 ISA against compiler needs | **condition C2** | all operators mapped and host post-processing named (`isa.md:70-81`); missing microcode load path, QK score requantisation and DFL expectation (`:33`, `:73-74`; `register-map.md:22`) |
| G3-H13 Accountable sign-off | pass | `architecture-selection.md:7`, `architecture-spec.md:9` (agent in role; human confirmation at recording) |
| G3-H14 Change control configured | pass | `config/gates.toml:185` (plugin copy; the project has none) |
| G3-H15 Evidence tags | pass | `npu-trace evidence`: 0 untagged; `npu-perf check` green |
| G3-H16 Risks updated | pass (advisory) | `risk-register.md:40-51` (RISK-014 to RISK-025) |
| G3-H17 Security allocation | pass (advisory) | REQ-SEC-001 to -006 on BLK-sec and BLK-dbg (`architecture-spec.md:60`, `:63`) |
| G3-H18 Safety mechanisms | n/a | automotive off |
| G3-H19 Partition and power states | pass | `architecture-spec.md:90-112` against `power-intent.md:18-22`; wake paths `power-intent.md:32-36`; WL-07 honestly placed after Standby exit (`architecture-spec.md:128`) |

## Checklist G4

Automated G4-A1 to G4-A14: 14/14 pass (`npu-gate check G4`), pre-review because G3 is open.

| Item | Result | Evidence |
| --- | --- | --- |
| G4-H1 Features final | pass (advisory) | sub-blocks match the architecture (`microarch-spec.md:18-90`); advisory: vector-memory ownership differs (`architecture-spec.md:49` against `microarch-spec.md:29`) |
| G4-H2 Ports frozen | **fail** | no self-refresh acknowledge `BLK-ddr` → `BLK-aon` (`register-map.md:75` against `microarch-spec.md:212-221`, `:284-295`); no PD_NPU or PD_MEDIA reset request from the sequencer (`power-intent.md:41-42`, `clock-reset.md:39`); advisory: sensor MCLK |
| G4-H3 Registers reviewed for firmware | **fail** | `PLL_CTRL` reset deadlocks boot (`register-map.md:155` against `clock-reset.md:38`, `:40`); DDR mode, refresh and tXS registers missing (`:73-79`); microcode version source undefined (`:22`); `NPU_DVFS.DONE` is a status bit in an RW register (`:159`); `regmap.py --check` clean; RDL compile unverified (no PeakRDL) |
| G4-H4 Clock, reset and CDC strategy | **fail** | synchronisers fit their signals (`clock-reset.md:56-110`), but the clk_noc and clk_apb parts of PD_NPU and PD_MEDIA have no domain reset (`:40`, `:45`, `register-map.md:152`); advisory: 933 MHz controller clock (`clock-reset.md:18`) |
| G4-H5 Power intent matches the power states | **fail** | domains match the states; DRAM retention concept right; but no level shifters or `add_power_state` in `top.upf` (`:35-63`), PD_DDRIO "Switchable No" though off in Off (`power-intent.md:19`), Standby-exit order impossible (`:42`); `upf_draft.py --check` and `npu-lint` clean but blind to these |
| G4-H6 Block budgets close | pass (note) | 5,838 ≤ 5,850 kGE and 895 ≤ 900 mW (`block-budget.md:73`, `:101`), agreeing with RUN-45f2714edb; headroom 0.2 % and 0.6 % (RISK-016, RISK-022) |
| G4-H7 Verification plan covers the design | pass (advisory) | every Must and block covered with measurable goals (`verification-plan.md:23-66`); advisory: no static UPF check; timing at typical only (VP-039) |
| G4-H8 DFT plan fits the pilot | **fail** | pilot scan via SPI and production DFT sound (`dft-plan.md:18-26`), but the pilot SRAM march (`:20`, VP-034) needs raw SRAM reads and writes that the five SPI commands do not offer (`isa.md:38-42`) |
| G4-H9 PD plan fits the tile | pass | `pd-plan.md:14-29`: 0.2248 of 0.25048 mm², 24 pins, macro in 2x2 tiles; advisory: no production die estimate (`:25`) |
| G4-H10 Change control configured | pass | `config/gates.toml:221` |
| G4-H11 Evidence tags | pass | `npu-trace evidence`: 0 untagged |
| G4-H12 Risks updated | pass (advisory) | RISK-020, RISK-024, RISK-025 (`risk-register.md:46`, `:50-51`); advisory: no risk for the DDR controller timing or for UPF hand-edit drift |
| G4-H13 Safety in the micro-architecture | n/a | automotive off |

## Blocking items

G3 (conditions to record a pass):

- **C1** Accuracy evidence for WL-04 (SSDLite MobileNetV3) and for the INT8-logit attention softmax: cite a published INT8 result for the same network and format, or run a short post-training quantisation check through the golden model (`numerics.md:60-62`).
- **C2** Complete the programming model: how vector-unit microcode is loaded and how `VERSION.UCODE` is set; the requantisation of the QK products to INT8 logits before `SOFTMAX`; the DFL expectation step (`isa.md:33`, `:73-74`; `register-map.md:22`).

G4 (pre-review; fix before G4):

- **B1** Add the self-refresh acknowledge port (with its CDC row) and the sequencer's PD_NPU and PD_MEDIA reset requests, or rewrite the sequences as software-ordered (`microarch-spec.md:284-295`, `power-intent.md:41-42`).
- **B2** Fix the Standby-exit order; add level-shifter strategies for the 0.8 V ↔ 1.35 V boundary and the retention controls, a power-state table in `top.upf`, and PD_DDRIO's Off state (`power-intent.md:19`, `:42`; `top.upf`).
- **B3** `PLL_CTRL` reset values consistent with boot; DDR mode-register, refresh and self-refresh-exit timing registers (`register-map.md:73-79`, `:155`).
- **B4** Domain-qualified resets for the clk_noc and clk_apb logic inside PD_NPU and PD_MEDIA (`clock-reset.md:40`, `:45`).
- **B5** A pilot SPI command for raw SRAM read and write, or a different SRAM test (`isa.md:38-42`, `dft-plan.md:20`, VP-034).

## Since round 1

Added after the scores and verdicts above were written, from the round-1 review (`evals/reports/phase2/architecture-review/smart-camera-soc.md`, 23/40, G3 and G4 fail) and the authors' `quality/phase2-findings.md` (round-2 rows R1 to R30, M1 to M8, P1 to P5). One score moved on reading round 1: criterion 8 had been written as 3; round 1 gave it 4 with notes that are now fixed, and the one new defect (the pilot SRAM test) is a minor condition, so it stays at 4 for consistency. Nothing else changed.

**Rubric: 23 → 28** (criterion by criterion 3→3, 3→3, 3→4, 2→3, 2→4, 3→4, 3→3, 4→4). **G3: fail → pass with conditions. G4 (pre-review): fail → fail**, on new findings rather than the old ones.

### Round-1 findings fixed (verified in the evidence)

| Round-1 item | Now | Evidence |
| --- | --- | --- |
| G3 blocking 1: UINT8 softmax over 400-token rows, no row-sum check | Fixed | `softmax_i8_u16` with the row-length guard and row-sum tolerance (`numerics.md:31-32`, `:46`); independent recomputation in spot check (d) |
| G3 blocking 2: no golden function for ELTWISE, average pooling, UINT8 × INT8 attention, decompression; vectors far below production sizes | Fixed | 20 functions (`golden-model.md:18-39`); vectors at 4,608, 2,304, 2,048 and 400 (spot check d); decompression removed (ADR-0010) |
| G3 blocking 3: 600 µm² against 500 GE per MAC | Fixed | 650 GE × 0.25 µm² / 0.70 = 232 µm² (`design-space.md:91`, `block-budget.md:115`); tree closes at 5,838 of 5,850 kGE |
| G3 blocking 4: every competitor treated as a gap | Fixed for TI and Hailo | REF-ti-am62a, REF-hailo-dataflow (`sota-survey.md:28-29`); seven gaps re-researched (`:80-84`) |
| G3 blocking 5: no UINT8 or average-pool mode, no descriptor layout, 32/40-bit address mismatch | Fixed | `isa.md:26-34`, `:44-66`; `register-map.md:27` |
| G3 blocking 6: no chief-architect review; false "only candidate" sentence; wrong CAND-03 reason | Fixed | `architecture-spec.md:9`, `architecture-selection.md:7`; `ADR-0006:27`; `architecture-selection.md:23` |
| Unequal clocks; engine cannot tell DP-01 from DP-02; KPI-02 at 317.8 | Fixed | all candidates at 500 MHz and 1,024 MACs with per-point utilisations and engines (RUN-e15112b943); KPI-02 103.1 with the vector engine |
| Circular DRAM energy and static power | Mostly fixed | DRAM from the Micron datasheet (`design-space.md:95-96`); the 455 mW rest-of-SoC part is still budget (disclosed) |
| KPI-04 and KPI-08 Req over-claims; KPI-08 echoes an input | Fixed | `perf/kpis.toml:31-39`; KPI-03 and KPI-08 retired (legitimate, spot check f) |
| G4 blocking 1 to 6: sign-offs, port counterparts, firmware registers for sec, venc and isp, RESET_n clamp and switch supply, logic tree with DFT, weight compression | Fixed | `microarch-spec.md:335-336`, `:96-311`; `register-map.md:173-174`; `top.upf:47-48`, `:53`, `:60`; `block-budget.md:73`; ADR-0010 |
| G4-H4 notes, G4-H7 pre-silicon power, G4-H12 risks, G3-H19 FW-on-AON and WL-07 | Fixed | `clock-reset.md:99-101`; VP-044; RISK-020, RISK-024, RISK-025; `architecture-spec.md:108`, `:128` |
| Round-1 harness defects 1, 2, 3, 4, 7, 8, 10 | Fixed in plugin 0.6.0 | `golden_coverage` row sums and sizes, `isa_numerics_mapped`, `avg_power_w` with `rate`, KPI area by unit, sign-off rows in `microarch_valid` and `regmap_valid`, Peer checks; `npu-trace evidence` now flags nothing |

### Not fixed or only partly fixed

- **WL-04 accuracy evidence** (round-1 G3-H10 note): still open (R28); it is now condition C1, together with the INT8-logit attention.
- **Survey depth beyond the competitors**: round 1 asked for vendor IP and recent ISSCC entries; neither was added.
- **0.5 pJ per operation**: now derived bottom-up but still half the S3-implied value and still the thing that gives KPI-05 its 10 % (spot check f).
- **Utilisation at the YOLO11n evidence**: no run near 0.136; the authors' hand estimate of about 20.3 frames/s there (R8) reproduces (6.454 / 139.3 GOPS + 0.44 + 2.5 ms = 49.3 ms).
- **Cycle-level cross-check of the vector unit and C2PSA** (RISK-017): partly; the spatial mapping exists, no cycle model.
- **DRAM traffic independent of SRAM size; production floorplan**: open and disclosed (R12, R23).
- **UPF generator**: the clamp-only defect of round 1 is fixed by exceptions, but the PMIC rail still needs hand edits (P3), and the hand-edited file is unchecked.

### New since round 1 (introduced by the rework or missed before)

- Introduced: the sequencing ports, the Standby-exit order, the missing level shifters and state table, PD_DDRIO's switchability, the PD_NPU and PD_MEDIA reset gap, the `PLL_CTRL` reset value, the thin DDR register set, the vector-memory ownership (spot check e); the sensitivity corner that leaves the vector engine unscaled (spot check b); the C2PSA mapping gaps (C2).
- Missed by round 1 and still present: the pilot SPI command set has no raw SRAM access for the march test (B5).

### Author claims the evidence does not support

1. `design-space.md:64`: the corners scale "every per-point utilisation and energy override"; the vector engine's are not scaled (`perf/sensitivity/arch-low.toml:107-108`).
2. `power-intent.md:61` and R21/M8: "`upf_draft.py --check` and `npu-lint` check the table and the file". `upf_draft.py --check` reads only the table; `npu-lint` checks only domain, isolation and retention names, so neither checks the three hand edits, the supplies or level shifting.
3. `register-map.md:75`: "the power sequencer waits for IN_SELF_REFRESH"; no port or crossing carries that signal (spot check e1).
4. `power-intent.md:41-42`: the sequencer "asserts reset" and "releases ... reset" for PD_NPU and PD_MEDIA; no port exists (e5). The Standby exit "exits self-refresh with CKE driven low" before retention is released, which cannot happen (e2).
5. `dft-plan.md:20` and VP-034: "March C- through the SPI write and read commands"; the five pilot commands (`isa.md:38-42`) cannot read arbitrary SRAM words.
6. `architecture-selection.md:59`: the deciding "facts" that "no weight change moves" (DP-08's power margin and low-corner infeasibility) follow from the assumed 0.7 pJ per operation of [A12], not from a model or measurement.
7. `quality/quality-score.md` (92.3/100, rubric 4.40/5) and `quality/quality-review.md` score the stage-1 documents of 2026-12-14; they are not evidence for stage 2 and were not used here.

Verified author claims: ADR-0010's PPU throttle (36,192 of 3,554,176 array cycles, `perf/mapping/array-mapping.json`); the per-frame DRAM arithmetic (`performance-model.md:41`); R8's 20.3 frames/s at 0.136; the round-2 automated results listed in `phase2-findings.md:53`.

## Harness defects noticed

1. **`upf_draft.py` cannot express the rail structure, and `--check` cannot see the result.** It cannot write a PMIC-switched domain or switches fed from a non-top supply, so `top.upf` carries three hand edits (`power-intent.md:55-60`); `--check` validates only the table and never compares the hand-edited file with it, so a regeneration that drops the edits passes. It also emits power states as comments (no `add_power_state`) and no `set_level_shifter` when domain voltages differ (0.8 V and 1.35 V here).
2. **IO-retention supply rule forces a false "always on".** An `io-retention@SUPPLY` exception must name the supply of a `Switchable No` row (`phase2-contract.md` §4.2), so PD_DDRIO, which the PMIC turns off in Off, has to be declared non-switchable; the table cannot say "not switched on die but off in some states".
3. **`npu-lint` reports RDL clean without a SystemRDL compiler.** The RDL check is braces plus `addrmap` (`lib/npu_harness/lint.py:20-21`), a missing PeakRDL is skipped silently and `--json` lists nothing under `skipped`, so G4-H3's "the SystemRDL compiles" can look satisfied when it was never compiled. The UPF lint likewise checks only domain, isolation and retention names.
4. **`npu-source check` exits 0 with every pinned source undated and fetched after `as_of`.** The notes are right, but nothing in G3-A4 or the check makes publication dates necessary, so G3-H2 dating rests on prose assumptions.
5. **A Must `Analysis` performance requirement can be "covered" by an ISA row's Req cell** (G3-A9, `phase2-contract.md` §6 `kpis_met`). Here it is honest (an identity of frozen spec rows), but the check cannot tell this from a KPI moved to an ISA row to escape a failing margin.
6. **No engine support for concurrency or corners.** Operators run serially, so a concurrent camera pipeline has to be hand-merged into one operator; sensitivity corners are hand-copied `arch.toml` files with no check that every override (here the vector engine) is scaled.
7. **The sweep's `Selected` column disagrees with the chosen point** (DP-08 in RUN-e15112b943, DP-02 in `design-space.md:28`); intended, but confusing in a reproduced run.
8. **Single-block VP rows** force system-level items onto arbitrary blocks (package power on BLK-aon, every register's reset on BLK-npu-ctrl, CDC on BLK-noc and BLK-clkrst; `verification-plan.md:40`, `:52`, `:38`, `:64`).
9. **No production die-area check without an S3 `Area (production)` root**: `pd_plan_valid` passes a production SoC with no die estimate at G4, although the unit cost rests on it.
10. **`rtl/regs/**` is not in the G4 freeze globs** (`config/gates.toml:221`), although the RDL is generated from the frozen register map; drift is caught only by `regmap.py --check`.
