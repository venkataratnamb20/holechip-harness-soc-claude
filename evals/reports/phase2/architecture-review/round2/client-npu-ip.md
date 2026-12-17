# Architecture review, round 2: client-npu-ip

- **Date:** 2026-12-17
- **Reviewer:** independent senior chip-architecture reviewer (acting as `npu:gate-reviewer`), fresh context, read-only on the project and the plugin. The only file written is this report.
- **Project:** `examples/client-npu-ip` (CN-4K, a licensable client NPU IP core with a 4x2 Tiny Tapeout Sky130 pilot), made with the `npu` plugin 0.6.0. State: stage S4, G0 to G2 passed, G3 and G4 open, `as_of` 2026-12-14, pilot `open-shuttle` (TTSKY27a, fixed 4x2 tile), automotive off, business model commercial (`npu-state show`).
- **Paths:** relative to `examples/client-npu-ip/` unless they start with a plugin folder (`lib/`, `skills/`, `config/`, `docs/dev/`).

## Method

- Standard: `agents/gate-reviewer.md`, `skills/gate-review/SKILL.md`, the G3 and G4 tables of `skills/gate-review/references/checklists.md` (lines 94-171) and `docs/dev/phase2-contract.md` §4-§6. Evidence only; the authors' rework notes inside the documents were read as claims to verify, not as evidence.
- Automated checks run by the reviewer from the plugin root with `--project-dir examples/client-npu-ip`: `npu-gate check G3`, `check G4`, `ci`; `npu-perf check`; `npu-source check`; `npu-trace allocation`, `validate`, `evidence`; `npu-lint` on every perf TOML, both UPF files, every RDL file and the vector manifest; `regmap.py --check`, `upf_draft.py --check` and `--pilot --check` from the project folder; the golden-model tests from a temporary directory with `PYTHONDONTWRITEBYTECODE=1`, a temporary Hypothesis folder and `-p no:cacheprovider` (no cache landed in `model/`). Three KPI runs re-run with `npu-perf kpi --no-record`; `perf/runs/` unchanged afterwards.
- Independent checks: golden functions called from a script fed on stdin in a temporary directory and compared with references written for this review (not the package's own `*_ref` functions).
- Web: two pages read (EE Times Japan ISSCC 2021 preview for REF-samsung-5nm-npu; SemiEngineering, 2022-05-05, for the ARC NPX6 organisation). An AMiner page for the Samsung paper did not load; no published Samsung NPU area was found, so none is used here.
- The `quality/` files and the round-1 review were read only after the scores and verdicts below were written.

## Summary

| Gate | Verdict | Automated | Required human items failing | Blocking items |
| --- | --- | --- | --- | --- |
| G3 Architecture review | **fail** | 19/19 pass | G3-H1, G3-H10, G3-H11 | B1 survey misses the licensable-IP competitors and makes an unsupported differentiator claim; B2 no model-level accuracy evidence for REQ-NUM-005 (Must); B3 ReLU-clamp and hard-swish modes without golden functions |
| G4 Micro-architecture review (pre-review: G3 not passed) | **fail** | 14/14 pass (G3 warning) | G4-H1, G4-H2, G4-H5 | B4 Off state keeps PD_AON on against the S3 Off definition and its 0.05 mW cap; B5 the firmware fallback for rare operators has no data path; B6 the APB4 debug port hangs the bus while PD_CORE is off |

The rework fixed most of round 1's structural defects: every automated check is green, the KPIs are now judged at the frozen 1.25 GHz with no clock margin, die area comes from a sourced density model, the golden model reaches production sizes and is bit-exact, and the doorbell wake path is always on. What remains are evidence gaps (survey depth against IP competitors, model-level accuracy) and three micro-architecture defects that the green checks cannot see.

**Rubric total: 25 / 40**

## Automated results

| Check | Result | Detail (reviewer's own run) |
| --- | --- | --- |
| `npu-gate check G3` | 19/19 pass | sota_survey_valid warns: REF-tpu-v1, REF-eyeriss-v2, REF-intel-npu4, REF-amd-xdna2, REF-samsung-5nm-npu, REF-qualcomm-hexagon rest only on unpinned URLs; kpis_met "14 KPIs pass at DP-01 and the pilot DP-51 with margin >= 10 % (2 exact)"; golden_coverage "conv 4608, gemm 8192, norm 3072, rope 128, softmax 1086; 3 probability outputs check their row sums" |
| `npu-gate check G4` | 14/14 pass | "warning: G4 cannot be recorded as passed or waived until G3 is passed"; microarch_valid "9 blocks with 35 sub-blocks and 114 ports (53 connections); signed off"; pd_plan_valid "die 0.144288 mm2 ... production die 1.239 mm2" |
| `npu-gate ci` | passed | 35 files, 0 errors, 3 warnings; G0-G2 green; G3 information only, 19/19 |
| `npu-trace validate` | 0 errors, 3 warnings | `docs/architecture-and-plan/architecture/performance-model.md:50` and `:81` cite the retired KPI-02; `docs/program/risk-register.md:69` cites RUN-9e399ebfb3, which no longer exists (revision-history row) |
| `npu-trace evidence docs/architecture-and-plan` | 0 untagged | 19 files, 190 numeric prose lines |
| `npu-trace allocation` | complete | 63 requirements; no unallocated Must, no Must without a VP row, every block has a VP row |
| `npu-perf check` | 12/12 ok | every cited run present and fresh |
| `npu-source check` | 12 sources present and unchanged | |
| `npu-lint` | 0 problems | 11 perf TOMLs, `top.upf`, `pilot.upf`, 5 RDL files, `model/vectors/manifest.toml` (the RDL check is only braces and an `addrmap`, see Harness defects) |
| `regmap.py --check` | 58 registers, 0 errors, 0 warnings | 5 RDL files compared, no drift |
| `upf_draft.py --check` / `--pilot --check` | 3 domains, 0 errors / 1 domain, 0 errors | |
| Golden-model tests | 148 passed in 10.7 s | no `__pycache__`, `.hypothesis` or `.pytest_cache` left in `model/` |
| KPI re-runs (`--no-record`) | identical | RUN-88287e66a5 (9 rows), RUN-ff56ea4679 (KPI-09), RUN-694b72f96f (4 pilot rows) reproduce the table of `performance-model.md:23-36` |
| PeakRDL / systemrdl-compiler | not installed | the RDL files were not compiled |

## Spot checks

### (a) REF rows against their sources

| REF row | Source checked | Result |
| --- | --- | --- |
| REF-gemmini (`sota-survey.md:22`) | `npu-source` text of `gemmini-configs` lines 20-50 | 16x16 mesh, `Dataflow.BOTH`, SInt8 inputs, SInt32 accumulator, 256 KiB scratchpad, 64 KiB accumulator: match |
| REF-nvdla-small (`sota-survey.md:24`) | `nvdla-nv-small-spec` | MAC_ATOMIC_C_SIZE_8 × K_SIZE_8 = 64 MACs; 32 banks × 8 B × 512 = 128 KiB; SDP_LUT_DISABLE, PDP_ENABLE, CDP_ENABLE: match |
| REF-vta (`sota-survey.md:25`) | `vta-config` | LOG_BLOCK 4, LOG_BATCH 0 (16x16 = 256 MACs); buffers 2^15, 2^18, 2^17, 2^15 bytes: match |
| REF-arm-ethos-u85 (`sota-survey.md:32`) | `vela-ethos-u85` lines 38-41, 66-84, 98-108, 158-176 | Ethos_U85_2048: 2048 MACs, 4 cores, micro-blocks (2,2,64), (1,4,64), (4,4,16), RAMs 32768/131072/8192/12288 B, Acc48 stored in 64 bits, 2048-byte LUT: match |
| REF-coral-npu (`sota-survey.md:27`) | `coralnpu-overview` lines 6, 46-51, 70 | 4-wide dispatch scalar core, VLEN 128, 2 vector MAC units, 8 KB/32 KB TCM up to 1 MB: match |
| REF-samsung-5nm-npu (`sota-survey.md:30`) | EE Times Japan page of [S12] (web) | about 6,000 MACs, 13.6 TOPS/W, 623 inferences/s: match; the page states no area, clock or voltage |
| Pilot cell constants (`design-space.md:109`) | `sky130-hd-fa-1`, `-and2-1`, `-mux2-1` | 20.0192, 6.256, 11.2608 µm²: match; ADR-0007's 6,406.1 removed and 440.4 µm² added recompute exactly |
| [A1] of the survey (`sota-survey.md:122`) | arithmetic | 48 TOPS ÷ (2 × 6 × 2,048 MACs) = 1.95 GHz: correct |

### (b) KPIs re-derived by hand (contract §5.3 formulas)

| KPI | Hand derivation | Model | Result |
| --- | --- | --- | --- |
| KPI-03 decode (`perf/model.toml:16-34`) | Per layer: Q and O 2 × 3072² + K and V 2 × 3072 × 1024 + gated FFN 3 × 3072 × 8192 = 100.66 M weights; × 32 layers + LM head 3072 × 200,064 = 3,835.8 M weights × 4.125 bit = 1,977.8 MB; KV cache at the mean context 256 tokens × 32 layers × 4 KiB = 33.6 MB; 2,011 MB ÷ 64 GB/s = 31.4 ms | 31.78 tokens/s (31.47 ms) | agrees within 1%; margin (31.78 ÷ 12 − 1) = 164.9% |
| KPI-09 peak power (`perf/peak/*.toml`) | 10.24 TOPS × 0.11 pJ = 1.1264 W; 7.346 MB × 1,252 inferences/s × 2 pJ = 18.4 mW; static 50 mW; total 1.1948 W | 1.195 W | agrees; margin 20.35% |
| KPI-11 die area (tightest production row, `perf/arch.toml:37-39`) | 4,096 × 99.54 µm² = 0.4077 mm²; 2,048 KiB × 317.93 µm² = 0.6511 mm²; fixed 0.1803 mm²; total 1.2391 mm². Constants: 2,188.6 × 0.028944 × 1.1 ÷ 0.7 = 99.54; 0.0078125 Mib ÷ 31.8 ÷ 0.85 × 1.1 = 317.93 µm²; 3.069 M × 0.045483 µm² + 2 × 64 × 317.93 µm² = 0.1803 mm² | 1.239 mm² | agrees; margin 17.39% |
| KPI-52 pilot area (tightest row overall, `perf/pilot/arch.toml:17-19`) | 16 × 2,750 + 30,378.3 = 74,378.3 µm² against 144,288 × 0.6 = 86,572.8 µm² | 0.07438 mm² | agrees; margin 14.09% |
| KPI-08 ResNet-50 | 8.18 GOP ÷ (10.24 TOPS × 0.79) = 1.011 ms; memory 7.346 MB ÷ 64 GB/s = 0.115 ms | 988.9 inferences/s | agrees; compute-bound |
| KPI-10 camera energy | 0.2 GOP × 0.11 pJ = 22 µJ + 0.368 MB × 2 pJ = 0.74 µJ + 50 mW × 0.78 ms = 39 µJ | 0.0618 mJ | agrees; static power is 63% of it |

### (c) Selection matrix recomputed (`architecture-selection.md:30-40`)

Weights 0.15, 0.05, 0.15, 0.075, 0.075, 0.15, 0.15, 0.15, 0.05 sum to 1.00. Totals: CAND-01 8.200, CAND-02 6.925, CAND-03 8.050, CAND-04 7.300, matching the Candidate table (6.92 within the 0.05 tolerance). The two sensitivity claims recompute: moving 0.075 from area to non-GEMM gives 8.20 and 8.20 (tie); moving 0.05 from pilot to contexts gives CAND-01 8.05 and CAND-03 8.15 (`architecture-selection.md:61-62`). The 0.15 lead rests on qualitative scores (pilot 9 against 7, contexts 6 against 9, non-GEMM 8 against 9, area 8 against 7); the builtin model cannot separate CAND-01 from CAND-03 (`architecture-selection.md:45`).

### (d) Golden functions against independent references at production size

| Function | Check | Result |
| --- | --- | --- |
| `softmax_i16_u16`, 1,086 logits (WL-03 context), 20 rows, half with a random causal valid length | max abs error against `exp`-based float softmax; row sum; masked positions | 7.8e-6 (bound 1.75e-5); worst row-sum error 4.3e-4 (tolerance 8.3e-3); masked positions exactly 0 |
| same, uniform row of 1,086 | row mass | every p = 60/65536; mass lost 0.57%, inside the tolerance but systematic |
| same, full-range INT16 logits | error, row sum | 7.9e-6, 3.1e-5 |
| `softmax_i8_u16`, 3,072 logits | error, row sum | 7.6e-6; 1.1e-3 against 2.35e-2 |
| `gemm_w4a16_grouped`, K = 8,192, N = 3, random scales | exact integer reference written for this review | exact; the all-extreme case needs 46 bits plus sign, inside the 48-bit read-out (`numerics.md:26`) |
| `gemm_i16`, K = 1,086, INT16 × INT16 and UINT16 × INT16 | exact integer reference | exact |
| `rmsnorm_i16`, 3,072 wide | float reference | 0.4995 LSB (bound 0.51); realistic gains 0.4997 LSB |
| `rope_i16`, head_dim 128, position 1,085 | float reference | 0.49 LSB (bound 0.51) |

The datapath functions are correct and bit-exact at production size. Coverage gaps are in modes, not in the functions present (G3-H11).

### (e) Ports, registers, clocks, power domains, UPF and power states

- **Off state contradicts S3.** S3 defines Off as "Every domain power-gated" at 0.05 mW (`docs/product-research/requirements/power-states.md:18`), with an Off tree of only power-switch leakage 0.04 mW (`ppa-budget.md:111-112`). S5 keeps PD_AON powered in Off (`power-intent.md:15`) and runs the SLVERR path and the handshake there (`power-intent.md:30`, `:33`). BLK-pmu's own leakage leaf is 0.1 mW (`block-budget.md:96`), so Off draws at least 0.14 mW, about three times the cap of REQ-PWR-005 (Must, `srs.md:67`). `block-budget.md` carries no Off tree, and no VP row analyses Off power (VP-051 covers D0-idle and Retention only, `verification-plan.md:69`).
- **Debug port hangs the bus.** BLK-debug's APB4 subordinate (`microarch-spec.md:157`) sits in PD_CORE, whose outputs clamp to 0 (`power-intent.md:16`, `top.upf:30`). In Retention or Off, PREADY is held low and an external APB access never completes. Round 1's fix moved the AXI4-Lite port into the always-on block for exactly this reason (`power-intent.md:35`); the APB4 port was not given the same treatment, and VP-045 tests only the AXI4-Lite path.
- **Firmware fallback has no data path.** The Partition table runs "rare operators without an engine" in firmware on BLK-ctrl (`architecture-spec.md:81`), and ADR-0005 relies on this to answer CAND-03's programmability (`docs/decisions/ADR-0005-cn4k-core-architecture.md:44`). BLK-ctrl's only memory port reaches the 64 KiB BLK-ret-sram (`microarch-spec.md:41`, `:132`). It has no port to BLK-sram, and BLK-dma has no SRAM-to-retained-bank transfer (ISA DMA.LOAD and DMA.STORE go between system memory and BLK-sram, `isa.md:24-25`). Tensor data cannot reach the control core.
- **UPF retention is the wrong construct.** PD_RET is powered in Retention (`power-intent.md:17`); the SRAM keeps its data through the macro's own retention mode (`ret_ctrl`). The draft nevertheless emits flop retention with save and restore signals on VDD_AON for PD_RET (`constraints/upf/top.upf:41-42`). That describes balloon-latch retention for a domain that never loses power while it retains. It is a draft, but S6 will inherit a wrong strategy (see Harness defects).
- **Cluster events.** EVT.WAIT waits until lines "have risen" (`ADR-0008:29`), while the inputs are 2-flop synchronised (`clock-reset.md:69`). Whether a signal is a level, a toggle or a pulse is not stated, and a one-cycle pulse from another core's clock can be lost. This is a protocol gap for S6.
- **Doorbell crossing.** Doorbell writes cross from clk_fabric (1 GHz) to clk_aon (38.4 MHz) through a pulse synchroniser (`clock-reset.md:57`). Back-to-back doorbells need either spacing or a held tail register, and neither is stated. This is minor, because the tail value is latched in BLK-pmu.
- **Consistent items.** Partition States against the domains: every powered function sits on a domain that is on in its states (G3-A13 and G4-A7 are green, and the reviewer's reading of `architecture-spec.md:74-93` agrees). Doorbell wake from D0-idle and Retention goes through the always-on front end (`power-intent.md:29-31`). Wake latencies of 10, 200 and 2,000 µs are plausible for the stated sequences (`power-intent.md:40-50`). Register blocks match the sub-blocks, and the secure-only firmware registers clear AUTH on a base or length write (`register-map.md:31-34`). Pilot: one rail, Clock-stopped by clock stop (`power-intent.md:57-60`), 24 pins (`microarch-spec.md:161-169`).
- **Minor.** The source of the group scales and the REQUANT table for the read-out stage is not a port; they presumably ride the 1024-bit weight path, but nothing says so (`microarch-spec.md:24`, `:66-68`).

### (f) Optimistic, back-derived, foreign-node or off-point numbers

- **Energy per operation, 0.11 pJ** (`design-space.md:124`). It derives from the S3 chief-architect estimate of 0.16 pJ per INT8 MAC (`ppa-budget.md:290`, Low confidence) and states no voltage, corner or temperature. KPI-09 holds only up to about 0.14 pJ (`design-space.md:139`), and the pessimistic corner fails at 1.775 W (RUN-29f1215f32). The risk is disclosed as RISK-021, but no measured or published per-operation energy at 5 nm anchors the number. At the block level, the model's SRAM share (about 0.027 pJ × 10.24 TOPS ≈ 273 mW) exceeds the BLK-sram power leaf of 250 mW (`block-budget.md:64`).
- **Static power, 50 mW**, is the S3 "clock tree and leakage" leaf (`design-space.md:126`). It is typical-corner leakage plus the whole 1.25 GHz clock tree for about 10 M NAND2-equivalents. Clock-tree dynamic power is not otherwise modelled, so the figure is likely low. It is not checked against the 0-105 °C range of REQ-REL-001 (`srs.md:162`).
- **Area density.** The model takes 138.2 MTr/mm² as 0.028944 µm² per NAND2-equivalent (`design-space.md:121`). That is the node's headline logic density, softened only by 70% placement and 10% for scan. No published NPU area calibrates it, and the pessimistic corner varies placement and SRAM efficiency but not the gate counts. The non-GEMM unit's 2.0 M NAND2-equivalents include 16 lanes × 20.5 kbit of activation tables (`design-space.md:123`); about 328 kbit held in flip-flops alone would take most of that budget, so the unit is probably under-counted (an impact of about +0.06 mm², which still fits).
- **Utilisation.** The 0.8 system factor (`design-space.md:127`) is an estimate. ResNet-50 at 0.79 is 3.3 times the 0.24 measured on shipping client NPUs (RUN-7f9fd6d777 fails REQ-PERF-009, a Should). This is disclosed as RISK-017.
- **Bandwidth.** 64 GB/s is exactly 2 × 32 B × 1.0 GHz (`architecture-spec.md:97`). REQ-MEM-003 asks to sustain it (`srs.md:85`), so the interface has zero headroom over its theoretical peak, and no risk records this. The decode KPI does not depend on it (164.9% margin).
- **Pilot constants** come from the Sky130 typical liberty (tt_025C_1v80); 50 MHz closure at the slow corner is left to VP-036. They are not borrowed from another node.
- **No KPI** rests on a clock above SPEC-070 (DP-02 only prices it).

## Competitiveness

| Axis | CN-4K (model) | S2 competitors and state of the art |
| --- | --- | --- |
| Peak INT8 | 10.24 TOPS per core (KPI-01); 40.96 TOPS in four cores (DP-07) | Intel NPU 4 48, NPU 5 50, XDNA 2 50-60, Snapdragon X2 Elite 80 TOPS (`competitors.md`); IP: Cadence Neo 80, ARC NPX6 250, NeuPro-M 256, VeriSilicon 40, Quadric 28, Ethos-U85 4 |
| Efficiency | about 8.6 TOPS/W at full activity, core rail, typical, from an unanchored constant (KPI-09) | Samsung 5 nm NPU 13.6 TOPS/W, sparsity-aware [S12]; vendor "up to" claims of 18 to 350 TOPS/W without conditions; the S3 floor is 6.8 |
| Area | 1.239 mm² of die with 2 MiB of SRAM at 5 nm, about 8.3 TOPS/mm² | No vendor publishes area; if it holds after synthesis, this is the design's strongest commercial point |
| Formats | INT8, W4A8, W4A16 with group scales, FP16 at half rate | NPU 5 adds FP8; NPX6 and Neo offer BF16; MxGemmini has MX formats; CN-4K has no BF16, FP8 or MX (non-goals, `ADR-0008:39-43`) |
| LLM decode | memory-bound, 31.78 tokens/s for a 3.8B W4 model at 64 GB/s | Every competitor is bandwidth-bound as well; per byte moved, CN-4K is on par with the X Elite and X2 Elite results (BM-03, BM-04), with no compression or sparsity advantage |
| Non-GEMM | fixed-function softmax, norms, activation tables and RoPE | ARC NPX6's tensor accelerator has a programmable LUT for transformer operators; Ethos-U85 claims native transformer support; Intel uses SHAVE DSPs, Hexagon HVX |
| Sparsity, contexts | none; two contexts | Ethos-U85 2:4 weight sparsity; NPX6 and NeuPro-M quote sparsity; XDNA 2 runs eight isolated streams |

Placement: a credible, conventional small licensable core, architecturally close to ARC NPX6's 4K-MAC core with a fixed-function tensor unit and to a TPU/Gemmini-style array. The four-core configuration only just reaches the 40 TOPS Copilot+ line and trails every in-house client NPU in the S2 table on peak. It leads on no axis that is proven: its only potential edge, area per TOPS, is an unsynthesised estimate. The surveyed state of the art (MX formats, FP8, sparsity) is consciously left out. That is acceptable for an MVP but should be stated in the positioning.

## Rubric

| # | Criterion | Score | Justification |
| --- | --- | --- | --- |
| 1 | State-of-the-art coverage | 3 | 12 REF rows over 5 dataflows and 15 techniques, a gap table to the specification, and pinned open-source sources that check out (spot check a). Hexagon and Ethos-U85 are now REF rows (`sota-survey.md:31-32`). However, 8 of the 15 S2 competitors, every licensable IP vendor except Arm, are "Not surveyed yet" because "S2 gives no array organisation" (`sota-survey.md:82`, `:88-96`), although ARC NPX6's 4K-MAC core organisation was published in 2022. The gap row's claim that "no reference documents a fixed-point softmax and RMSNorm engine" (`sota-survey.md:63`) is contradicted by I-BERT and Softermax, which `numerics.md:74-75` itself cites. No 2023-2026 LLM-inference accelerator research is surveyed. |
| 2 | Candidate diversity and selection rigour | 3 | Three genuinely different organisations plus one interface variant (CAND-04); weights follow the SRS priorities (`architecture-selection.md:12`); totals and sensitivity recompute exactly (spot check c). But the model cannot tell CAND-01 from CAND-03 (`:45`), and CAND-02 and CAND-03 differ from DP-01 only by factors (`design-space.md:129-130`). Area scores 8, 7 and 6 rest on modelled differences of 2-6% at Low confidence (`:48`). The deciding pilot criterion leans on "the pilot proves the production PE" (`ADR-0005:41`, `architecture-spec.md:89`), while the pilot implements only INT8 and W4A8 (`numerics.md:17`). The firmware answer to CAND-03's programmability has no data path (spot check e). |
| 3 | Specification compliance | 3 | Every KPI passes at the frozen 1.25 GHz and 4096 MACs with at least 14% margin, and the exact targets copy fixed values (`performance-model.md:23-36`). Area and peak power fit the S3 roots. Open: REQ-NUM-005 (Must) has no evidence (`numerics.md:66`); the S5 Off state cannot meet REQ-PWR-005's 0.05 mW (spot check e); REQ-MEM-003 has zero headroom over the bus peak; WL-08's 16-bit activations (`workload-catalogue.md:95`) are modelled and quantised as INT8 (`perf/model.toml:110`, `numerics.md:42-43`). |
| 4 | Model fidelity | 3 | A per-operator engine model with an imported array mapping (RUN-8584d6d199) and three sensitivity corners; hand derivations agree within 1% (spot check b). But the system factor, the energy, static power and area constants are unanchored estimates without voltage or corner (spot check f); the candidates' differences are modelled as fudge factors; and the cycle-level cross-check is deferred to S6 (`performance-model.md:57`). |
| 5 | Numerics and golden-model coverage | 3 | 27 bit-exact functions at production size, with row-sum checks and accumulator widths derived and pinned; the independent checks agree (spot check d). But model-level accuracy rests on no cited result or measurement for WL-04, WL-12 or WL-10 (`numerics.md:66-67`); the AWQ README cited is a support list without scores (`docs/research/sources/llm-awq-readme.txt:159-175`). The REQUANT and read-out ReLU clamp (`isa.md:57`, `microarch-spec.md:24`, `register-map.md:74`) and the hard-swish tables of ACT (`isa.md:55`) have no golden function; `requantize` and `requantize_channels` take no clamp (`model/npu_golden/quant.py:175`, `:203`). |
| 6 | ISA, programming model and HW/SW partition | 3 | A complete descriptor ISA with Numerics mapping, per-context rings and windows, a firmware-authentication path, cluster events and a compiler mapping per workload; host and pilot fallbacks are named (`isa.md:22-60`). However, the firmware fallback in the Partition table cannot work as built (`architecture-spec.md:81` against `microarch-spec.md:41`, `:132`). WL-08's STFT, ISTFT and filter stages are neither mapped nor named as host work (`isa.md:56`). The cluster-event signalling protocol is undefined. |
| 7 | Micro-architecture completeness | 3 | 35 sub-blocks and 114 ports with every Peer named back, sign-offs, a CDC table, a three-domain power intent, a 58-register map and a block budget tied to the model (all G4 checks green). Defects: Off keeps PD_AON on against S3; the APB4 port hangs while PD_CORE is off; there is no control-core data path; the UPF uses flop retention for an SRAM retention mode; the group-scale and table path is unspecified (spot check e). |
| 8 | Verification, DFT and physical-design plans | 4 | 51 VP rows with production-size golden vectors, formal for CDC and windows, power-aware UPF simulation and `analysis` rows for every Analysis Must (`verification-plan.md:15-69`). DFT has pilot scan over SPI, 99% stuck-at and 90% transition targets for production, MBIST including the retention mode, and isolation-cell test. The PD plan fits the 4x2 tile and the production die. Conditions: VP-010's A3 arithmetic is wrong (32 outstanding × 64 B covers only about 10 GB/s per manager at 200 ns, `verification-plan.md:84`, against the 512 B bursts of `register-map.md:116`); there is no VP for Off power or for APB access while off; VP-022 to VP-024 need a fast bit-exact emulation, which the standard-library golden model is not; there is no on-chip clock control or memory repair in the DFT plan. |

## Checklist G3

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G3-A1 artifacts_exist | automated | pass | `npu-gate check G3` | 15 artifacts |
| G3-A2 state_valid | automated | pass | `npu-gate check G3` | |
| G3-A3 docs_versioned | automated | pass | `npu-gate check G3` | 11 documents |
| G3-A4 sota_survey_valid | automated | pass | `npu-gate check G3` | warning: 6 REF rows unpinned (RISK-025, `risk-register.md:50`) |
| G3-A5 selection_valid | automated | pass | `npu-gate check G3` | |
| G3-A6 workload_analysis_valid | automated | pass | `npu-gate check G3` | 86 rows, 8 workloads |
| G3-A7 roofline_valid | automated | pass | `npu-gate check G3` | 72 rows |
| G3-A8 design_space_valid | automated | pass | `npu-gate check G3` | DP-01 Yes, DP-51 Pilot |
| G3-A9 kpis_met | automated | pass | `npu-gate check G3` | 14 KPIs, 2 exact |
| G3-A10 numerics_valid | automated | pass | `npu-gate check G3` | 27 rows |
| G3-A11 golden_model_verified | automated | pass | `npu-gate check G3` | RUN-4d67b85c11 |
| G3-A12 isa_valid | automated | pass | `npu-gate check G3` | 25 instructions |
| G3-A13 arch_spec_valid | automated | pass | `npu-gate check G3` | |
| G3-A14 perf_runs_intact | automated | pass | `npu-gate check G3`, `npu-perf check` | 12 runs fresh |
| G3-A15 allocation_complete | automated | pass | `npu-gate check G3` | 63 requirements |
| G3-A16 frozen_intact | automated | pass | `npu-gate check G3` | 26 hashed |
| G3-A17 no_placeholders | automated | pass | `npu-gate check G3` | |
| G3-A18 isa_numerics_mapped | automated | pass | `npu-gate check G3` | 12 data-transforming, 13 control |
| G3-A19 golden_coverage | automated | pass | `npu-gate check G3` | |
| G3-H1 State of the art covered | required | **fail** | `sota-survey.md:63`, `:82`, `:88-96`; `numerics.md:74-75` | The licensable-IP competitors that disclose an organisation are dismissed with a reason that does not hold. ARC NPX6, the closest analogue (a 4K-MAC core, a tensor accelerator with an activation LUT, per-core L1 and shared L2; SemiEngineering 2022-05-05), is not a REF row. The "no reference documents a fixed-point softmax and RMSNorm engine" differentiator is contradicted by the project's own numerics sources. |
| G3-H2 Sources pinned and dated | required | pass | `sota-survey.md:100-118`; `npu-source check`; `npu-source list` | Pinned sources dated on or before 2026-12-14 by `published`. The six unpinned references use stable URLs with the page or slide cited; confidence ratings are honest (secondary sources Medium). |
| G3-H3 Candidates genuinely different | required | pass | `architecture-selection.md:23-26`; `design-space.md:40-46` | CAND-01, -02 and -03 differ in organisation and non-GEMM support, all in one sweep (RUN-08a454b4ed). CAND-04 is a variant. The modelled differences are factors, not architecture (criterion 2). |
| G3-H4 Criteria reflect SRS priorities | required | pass | `architecture-selection.md:11-13`, `:30-40`, `:44-52` | Must criteria carry 0.75; each criterion cites REQ- IDs; rejected rationales name a criterion. Condition: define the value-to-score mapping; small area differences are over-scored. |
| G3-H5 Selection ADR | required | pass | `ADR-0005:23-56` | Options, trade-offs, decision at DP-01, runner-up CAND-03 and why it lost, follow-ups to RISK-017 and RISK-021; cites the selection document and RUN-08a454b4ed. Condition: correct the "pilot proves the production PE" claim (`:41`). |
| G3-H6 Dataflow and sizing justified | required | pass | `roofline.md:111-118`, `:127` | Decode is sized by bandwidth and 4.125-bit weights; the 1024-bit weight-load path keeps the batch-1 ceiling at 2× the memory roof. |
| G3-H7 Fits the S3 budget | required | pass | `performance-model.md:30-32`; `block-budget.md:42-50`, `:62-70` | 1.239 mm² ≤ 1.35 mm²; 1.195 W ≤ 1.35 W; changes against S3 recorded in ADR-0006. |
| G3-H8 Tile fit | required, tile fit | pass | `performance-model.md:34`; `pd-plan.md:30-33` | 74,378 µm² ≤ 86,573 µm² (14.09%) after ADR-0007. |
| G3-H9 KPI margins credible | required | pass | `performance-model.md:17`, `:40-46`; `design-space.md:80-90` | At the specified operating point; core plane matches the NPU-rail requirements; prefill and decode covered. KPI-09 and KPI-08 are model-sensitive (fail at 0.16 pJ and at the measured client utilisation); both are disclosed with corners and risks. Notes in spot check f. |
| G3-H10 Numerics accuracy | required | **fail** | `numerics.md:66-67`, `:42-43`; `workload-catalogue.md:95`; `llm-awq-readme.txt:159-175` | REQ-NUM-005 (Must) has neither a cited quantisation result nor a measurement for INT4-g128 with INT16 activations; WL-12 and WL-10 cite a method, not a result at 99% of FP32; WL-08's 16-bit activations are not addressed. The softmax LSB rule and row sums pass (`numerics.md:53-54`). |
| G3-H11 Golden-model coverage | required | **fail** | `isa.md:55`, `:57`; `microarch-spec.md:24`; `register-map.md:74`; `model/npu_golden/quant.py:175`, `:203` | The ReLU-clamp mode of REQUANT and the read-out (used by WL-11, a Must accuracy path, and by the pilot's RELU bit) and the hard-swish and hard-sigmoid tables of ACT for WL-06 have no golden function or vectors. Everything else is covered at production size and bit-exact (spot check d). |
| G3-H12 ISA reviewed against compiler needs | required | pass | `isa.md:52-60` | Every operator of the workload analysis maps; host and pilot fallbacks are named. Conditions: name WL-08's STFT, ISTFT and filter stages as host or NPU work; fix the firmware fallback path (G4-H1). |
| G3-H13 Accountable sign-off | required | pass | `ADR-0005:3-5`; `ADR-0006:3-5` | Chief architect as decider, dated, Proposed for user acceptance at G3. |
| G3-H14 Change control configured | required | pass | `config/gates.toml:185` | G3 freeze globs listed; the user's acceptance is the main session's question. |
| G3-H15 Evidence tags | required | pass | `npu-trace evidence`: 0 untagged; `npu-perf check` green | Note the 3 validate warnings (Automated results). |
| G3-H16 Risks updated | advisory | pass | `risk-register.md:41-50` | RISK-015 to RISK-025. Missing: zero headroom on REQ-MEM-003; the Off-state power. |
| G3-H17 Security allocation | advisory | pass | `architecture-spec.md:46-48`; `register-map.md:19`, `:31-35` | REQ-SEC-001 to -003 allocated. Advisory: the root of trust verifies the image in system memory and the DMA copies it later from the same memory, a time-of-check to time-of-use window unless that memory is protected. |
| G3-H18 Safety mechanisms | required, automotive | n/a | `CLAUDE.md` settings | Automotive off. |
| G3-H19 Partition consistent with the power states | required | pass | `architecture-spec.md:74-93`; `power-intent.md:15-17` | Every function runs on a block powered in its States; wake latencies plausible. The Off-state conflict is judged at G4-H5. |

VERDICT G3: **fail**. AUTOMATED 19/19; failing required items G3-H1, G3-H10, G3-H11.

## Checklist G4

Pre-review: `npu-gate check G4` warns that G4 cannot be recorded until G3 is passed.

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G4-A1 artifacts_exist | automated | pass | `npu-gate check G4` | 10 artifacts |
| G4-A2 state_valid | automated | pass | `npu-gate check G4` | |
| G4-A3 docs_versioned | automated | pass | `npu-gate check G4` | 9 documents |
| G4-A4 microarch_valid | automated | pass | `npu-gate check G4` | 114 ports, 53 connections, signed off |
| G4-A5 regmap_valid | automated | pass | `npu-gate check G4`; `regmap.py --check` | 58 registers |
| G4-A6 clocks_valid | automated | pass | `npu-gate check G4` | 5 clocks, 19 crossings |
| G4-A7 power_intent_valid | automated | pass | `npu-gate check G4`; `upf_draft.py --check` | 3 domains |
| G4-A8 block_budget_valid | automated | pass | `npu-gate check G4` | 38 rows |
| G4-A9 verification_planned | automated | pass | `npu-gate check G4` | 51 items |
| G4-A10 dft_plan_valid | automated | pass | `npu-gate check G4` | 9 items |
| G4-A11 pd_plan_valid | automated | pass | `npu-gate check G4` | pilot and production die fit |
| G4-A12 allocation_complete | automated | pass | `npu-gate check G4` | |
| G4-A13 frozen_intact | automated | pass | `npu-gate check G4` | |
| G4-A14 no_placeholders | automated | pass | `npu-gate check G4` | |
| G4-H1 Features final | required | **fail** | `architecture-spec.md:81`; `ADR-0005:44`; `microarch-spec.md:41`, `:132`; `isa.md:24-25` | The architecture spec's firmware fallback for rare operators is not implemented by BLK-ctrl's sub-blocks (no path to tensor data). Otherwise ADR-0008 records the non-goals and no feature is left optional. |
| G4-H2 Ports frozen | required | **fail** | `microarch-spec.md:41`, `:132`, `:157`, `:24` | A port is missing for the control core's tensor access. The APB4 debug port has no safe behaviour while PD_CORE is off (see G4-H5). The read-out's scale and table input is not a port. Sign-offs exist (`:200-201`), but they did not catch these gaps. |
| G4-H3 Registers reviewed for firmware | required | pass | `register-map.md:23-82`, `:103-106`; `regmap.py --check` clean | Compiler-engineer sign-off dated 2026-12-17; RW1C interrupt causes; secure-only firmware registers; core ID and count. PeakRDL is not installed, and `npu-lint` does not compile RDL, so compilation is unverified. |
| G4-H4 Clock, reset and CDC strategy | required | pass | `clock-reset.md:11-75` | Every crossing has a fitting synchroniser (FIFOs for buses, 2-flop for levels, pulse and handshake); resets per domain with release clocks. Conditions: define the cluster-event protocol (level, toggle or pulse) and doorbell spacing across the 1 GHz to 38.4 MHz pulse synchroniser. |
| G4-H5 Power intent matches the power states | required | **fail** | `power-states.md:18`; `ppa-budget.md:111-112`; `power-intent.md:15`, `:30`, `:33`; `block-budget.md:96`; `top.upf:30`, `:41-42`; `verification-plan.md:69` | Off keeps PD_AON on, against S3's "every domain power-gated" and its 0.05 mW cap (at least 0.14 mW). PD_CORE's clamp-0 outputs hang the external APB4 bus. PD_RET is drafted with flop retention instead of the SRAM macro's retention mode. `upf_draft.py --check` and `npu-lint` are clean, which shows only structural agreement. |
| G4-H6 Block budgets close | required | pass | `block-budget.md:42-50`, `:62-70`, `:78-96` | Leaves sum within every root less its margin; area leaves equal the die model. Note: the modelled SRAM power share (about 273 mW) exceeds the 250 mW BLK-sram leaf, and the S3 Off tree is not carried down. |
| G4-H7 Verification plan covers the design | required | pass | `verification-plan.md:15-69` | Every Must and block has a row with a measurable goal and a sensible method. Conditions listed under rubric 8. |
| G4-H8 DFT plan fits the pilot | required | pass | `dft-plan.md:19-27` | Scan over SPI, pilot JTAG decision recorded, 95% / 99% / 90% targets, MBIST, isolation test. |
| G4-H9 PD plan fits the tile | required, tile fit | pass | `pd-plan.md:13-33` | 0.144288 mm² at 60%, 50 MHz, 24 pins, no macros in the pilot; production die 1.239 mm² ≤ 1.5 mm². |
| G4-H10 Change control configured | required | pass | `config/gates.toml:221` | |
| G4-H11 Evidence tags | required | pass | `npu-trace evidence`: 0 untagged | |
| G4-H12 Risks updated | advisory | pass | `risk-register.md:47-49` | RISK-022 (CDC), RISK-023 (power gating), RISK-024 (integration). Missing: the Off-state power and the APB hang. |
| G4-H13 Safety in the micro-architecture | required, automotive | n/a | | Automotive off. |

VERDICT G4 (pre-review): **fail**. AUTOMATED 14/14; failing required items G4-H1, G4-H2, G4-H5.

## Blocking items

1. **B1 (G3-H1) Survey depth.** Survey as REF rows the licensable competitors that disclose an organisation: ARC NPX6 at least (4K-MAC core, tensor accelerator with LUT, L1/L2), and Ceva NeuPro-M, Quadric Chimera, Expedera Origin, Cadence Neo and VeriSilicon wherever block diagrams or white papers exist. Keep a gap row only with a reason about the vendor's disclosure. Remove or source the claim that no reference documents a fixed-point softmax and RMSNorm engine (`sota-survey.md:63`), and add recent LLM-inference accelerator research.
2. **B2 (G3-H10) Model-level accuracy.** Cite a published accuracy result for INT4-g128 weights with 16-bit integer activations on a model of Phi-4-mini's class, or measure WL-04 now with a fast bit-exact emulation. Do the same for WL-12 (a published INT8 ResNet-50 result at or above 99% of FP32) and WL-10. Resolve WL-08's 16-bit activations against the INT8 tables.
3. **B3 (G3-H11) Golden modes.** Add golden functions and vectors for the ReLU clamp of REQUANT and the read-out (and the pilot's RELU bit), and for the ACT tables WL-06 uses (hard-swish, hard-sigmoid), or a generic table-lookup golden function with the tables as data.
4. **B4 (G4-H5) Off state.** Either power PD_AON down in Off (the SoC power controller restores it, as S3 describes) and move the SLVERR and handshake paths out of Off, or open an ECO on the S3 Off definition and its 0.05 mW cap. Then add an Off-power tree to the block budget and an Off-power VP row.
5. **B5 (G4-H1, G4-H2) Firmware fallback.** Give BLK-ctrl a data path to BLK-sram (a port, or DMA transfers between BLK-sram and BLK-ret-sram), or remove the firmware fallback from the Partition table and ADR-0005 and rescore the non-GEMM criterion accordingly.
6. **B6 (G4-H2, G4-H5) Debug port.** Make the APB4 port safe while PD_CORE is off: always-on termination with PSLVERR, or a clamp-1 PREADY with an error response. Add it to VP-045.

Conditions that do not block: correct "the pilot proves the production PE" (`ADR-0005:41`, `architecture-spec.md:89`); record a risk for REQ-MEM-003's zero headroom; fix VP-010's A3 arithmetic; replace the PD_RET flop-retention strategy in the UPF; specify the read-out's scale and table path and the cluster-event protocol; state a voltage and corner for the energy constants and check the non-GEMM gate count; reconcile the SRAM power leaf with the model; clean the validate warnings (KPI-02, RUN-9e399ebfb3).

## Since round 1

Read after the scores above: the round-1 review (`evals/reports/phase2/architecture-review/client-npu-ip.md`, 20/40, G3 and G4 failed) and the authors' notes (`quality/phase2-findings.md`, "Round 2 rework"). The rubric moves from 20 to 25: model fidelity 2 → 3, numerics 1 → 3, micro-architecture 2 → 3, plans 3 → 4. The other four criteria are unchanged at 3.

### Fixed (verified on the evidence)

- **Operating point (G3-H9).** DP-01 now runs at the frozen 1.25 GHz with KPI-01 exact (`design-space.md:40`, `performance-model.md:23`). KPI-09 is at full activity (RUN-ff56ea4679). The W4A16 rate agrees between the spec and the model (`architecture-spec.md:12`). KPI-02 is retired and DP-07 plus the EVT commands architect REQ-PERF-011. KPI-52 is in the table at 14.09% after ADR-0007. Batch-1 GEMV weight reload is modelled through the mapping import and the 1024-bit load path (`roofline.md:117-118`).
- **Area model.** The area model is no longer circular: die area comes from gate counts and node densities (`design-space.md:18-32`). It is now honest but unanchored (spot check f).
- **Selection weights (G3-H4).** They follow the SRS priorities and the frozen MRD (`architecture-selection.md:12-13`). Totals and sensitivity recompute. CAND-02 is no longer rejected on an assumed clock.
- **Golden model (G3-H10, G3-H11).** It reaches production sizes. The UINT16 and masked INT16 softmax carry row-sum checks, and 16-bit RMSNorm, SiLU and RoPE were added, as were ELTWISE, POOL, sigmoid and tanh, FP16, per-channel INT16 requantisation and the attention operand formats. 148 tests pass, and the reviewer's independent references agree (spot check d).
- **ISA (G3-H12).** It has a Numerics column, per-channel REQUANT, group scales, GEMM.I16, CONV and FP16 with golden functions, named pilot host fallbacks and FW.BOOT (`isa.md:22-60`).
- **Survey (part of G3-H1).** Hexagon and Ethos-U85 are REF rows, verified against the pinned Vela source. AWQ and wide accumulators are techniques, and the W4A16 and decode gap rows use BM-03 and BM-04.
- **Micro-architecture (G4-H1, -H2, -H3, -H5, -H7).** Every port names its Peer and the widths match. Sign-off tables exist. The register map has ring HEAD and DONE, WIN_LOCK, secure-only firmware registers, 64-bit snapshots and a compiler-engineer sign-off. The SRAM is split into BLK-sram (PD_CORE) and BLK-ret-sram (PD_RET). The AXI4-Lite doorbell decode is always on with SLVERR while PD_CORE is off. PD_PILOT is in its own table and `pilot.upf`. Analysis VP rows exist for every Analysis Must, along with production-size, concurrent-context and Retention-wake rows. ADR-0008 records the non-goals. S5 risks RISK-022 to RISK-024 were added, and the idle and retention power trees are carried down.

### Not fixed

- **Survey (G3-H1).** Round 1 rejected "not in the S2 sources" as a gap reason for Ethos-U85. The rework fixed the two named examples but kept the pattern: eight competitors, including every remaining IP vendor, are still "Not surveyed yet" because "S2 gives no array organisation" (`sota-survey.md:88-96`). No LLM-inference accelerator research was added; AWQ is a quantisation method, not an architecture.
- **Accuracy (G3-H10).** REQ-NUM-005 still has no cited result or measurement; it is deferred to S7 under RISK-020 (`numerics.md:66`).
- **Bandwidth.** Decode still assumes 100% of 64 GB/s. The authors acknowledge this, and DP-06 bounds it. The zero headroom of REQ-MEM-003 over the 2 × 256-bit × 1 GHz peak has no risk row.
- **Unanchored constants.** The energy constant and the system factor remain unanchored estimates (RISK-017, RISK-021), as the authors state.
- **Control-core access to tensor data.** Round 1 noted "no ctrl-to-SRAM port". The rework added the retained-bank fetch path but still gives the control core no access to tensor data, which the Partition's firmware fallback needs (B5).
- **Off power.** The Off-power tree is still not carried down (round 1's G4-H6 note), which now hides the Off-state conflict (B4).
- **Selection sign-off (G3-H13).** Still a weak pass: the ADRs only, no sign-off line in the architecture-spec header.

### New in this round

These came with the rework or were not visible before it:

- **B4.** PD_AON is on in Off, against the S3 Off definition and its cap.
- **B6.** The APB4 debug port hangs while PD_CORE is off: the same class of defect as the round-1 doorbell, on the other bus.
- **B3.** The ReLU-clamp and hard-swish modes have no golden functions.
- **UPF.** The draft uses flop retention for the SRAM retention mode.
- **WL-08.** Its 16-bit activations are not addressed.
- **Survey claim.** `sota-survey.md:63` claims no reference documents a fixed-point softmax engine.

### Claims the evidence does not support

- **"Competitors not yet surveyed are no longer called undisclosed"** (`quality/phase2-findings.md`, G3-H1 row). The wording changed, but the reason given is still what S2 recorded rather than what the vendor discloses, and ARC NPX6's organisation is public.
- **"Group-scaled INT4 (AWQ INT4-g128)"** as the answer to the W4A16 accuracy finding. The pinned AWQ README rows cited (`llm-awq-readme.txt:159-175`) are a support list with no accuracy figures, and AWQ's W4A16 uses FP16 activations, not the INT16 activations CN-4K quantises to.
- **"Pilot, firmware, doorbell, idle, clock-gate and event paths complete"** (`microarch-spec.md:200`), and "G4-H2 ... paths complete". The firmware fallback has no data path, and the APB4 port has no safe off-state behaviour.
- **"The pilot (DP-51) proves the production PE"** (`ADR-0005:41`, `architecture-spec.md:89`). The pilot builds the INT8 and W4A8 PE only (`numerics.md:17`). The W4A16 byte split, the 16-bit attention passes, FP16 and the 48-bit read-out with group scales, which carry every LLM workload, are not in it.
- **"Every feature the SRS names is either designed with a golden function or recorded as a non-goal"** (`ADR-0008`, Consequences). The ReLU clamp and the ACT tables WL-06 needs have no golden function, and WL-08's 16-bit activations are not designed.
- **Authors' harness item R2-1.** The template vector test rejects `reduction`; this was not verified by the reviewer. Their R2-2 matches harness defect 6 below, and their F13 matches harness defect 10.

### Round-1 harness defects

- **Fixed.** `kpis_met` now requires every row of a cited run in the table; `golden_coverage` guards sizes and row sums; Peer, Sign-off and sub-block placement are checked; the specified-operating-point rule stops over-clock margins; `verification_planned` requires an `analysis` row for Analysis Musts; the generated `allocation.md` is no longer flagged.
- **Still open.** The template caches exist (`skills/python-golden-model/templates/model/npu_golden/__pycache__`, `.../tests/__pycache__`). The tile areas disagree. The G4 freeze still omits `rtl/regs/**` (`config/gates.toml:221`). `npu-gate check G4` still prints "a open-shuttle".

## Harness defects noticed

Plugin problems, separate from the project's defects:

1. **`npu-lint` never compiles SystemRDL.** It checks only balanced braces and an `addrmap` (`lib/npu_harness/lint.py:329-356`), and says "0 problems" whether or not PeakRDL is installed. The G4-H3 checklist wording ("the SystemRDL compiles where PeakRDL is installed (`npu-lint` is clean)", `skills/gate-review/references/checklists.md:161`) implies otherwise. Either compile when PeakRDL is importable, or print that compilation was skipped.
2. **`upf_draft.py` and contract §4.2 force flop retention for SRAM retention modes.** Any switchable domain whose Retention cell is not `none` gets `set_retention` with save and restore on the always-on supply (`top.upf:41-42`). The contract has no way to express a macro retention mode in a domain that stays powered in Retention, so a correct power intent produces a wrong UPF draft.
3. **No check ties the low-power budgets to the domains powered in each state.** `power_intent_valid` checks Partition States against domains, and `block_budget_valid` checks the roots it finds. Neither requires the S3 Idle, Retention and Off trees to be carried, nor compares an always-on domain's leakage with the Off cap, so B4 passes every check.
4. **No check covers bus ports of a switchable domain that leave the design.** A switchable domain's external subordinate ports (APB4 PREADY here) get the domain-wide clamp with no warning. A warning on any external subordinate port in a switchable domain would catch B6.
5. **Modes named only in free text escape `isa_numerics_mapped`.** The check sees only the ops in the Numerics cell, so a mode named only in the Operation text or a register field (ReLU clamp, hard-swish tables) is invisible. A warning on mode words (`clamp`, `relu`, `table`) in an Operation cell without a matching Numerics op would help G3-H11.
6. **Engines cannot have zero area.** `area_per_mac_um2` must be above 0 (`lib/npu_harness/perfinputs.py:1104`). Mode engines that reuse counted hardware need a 0.0001 µm² hack (`design-space.md:63`), which adds a meaningless term to every area.
7. **`npu-trace validate` flags superseded run IDs in revision-history rows** (`risk-register.md:69`) as dangling references. History rows legitimately cite runs that no longer exist; they should be exempt or reported at a lower level.
8. **The gate-reviewer agent cannot run the golden tests.** Its allowed command list (`agents/gate-reviewer.md:19-26`) has no read-only way to run them: `npu-perf golden` records a run and pytest is not listed. G3-H11 asks the reviewer to judge that "its tests pass in the cited run", which leaves the reviewer trusting the recorded run. A `npu-perf golden --no-record` (or a listed pytest form with the cache flags) would close this.
9. **The exact-target rule makes peak KPIs tautological.** The specified-operating-point rule fixes clock and MACs, so a `peak_tops` KPI (KPI-01, KPI-51) restates the spec rather than measuring anything. The contract could exempt peak requirements from needing a KPI and carry them by Inspection or Analysis VP rows.
10. **Tile areas disagree.** The harness's Sky130 4x2 tile is 682.64 × 225.76 µm (`lib/npu_harness/tiles.py:82`, 0.1541 mm²), while this project's frozen S3 budget uses 0.144288 mm². `pd_plan_valid` reads the harness figure, so a project that took the harness value in S3 would be allowed about 7% more cells than one that took the template's `info.yaml`. One source of truth is needed. This was also reported in round 1.
11. **Still open from round 1.** Git-ignored `__pycache__` folders in `skills/python-golden-model/templates/model/` reach a project's frozen `model/**` on a plain copy. The G4 freeze (`config/gates.toml:221`) does not cover `rtl/regs/**`, so the generated RDL can drift after G4. "9 DFT items for a open-shuttle pilot" is still printed.
