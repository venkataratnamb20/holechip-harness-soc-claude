# Architecture review: secure-iot-mcu (SIM-1), S4 and S5

- **Date:** 2026-12-16
- **Reviewer:** independent architecture reviewer (fresh context). The reviewer did not write any of the evidence and changed none of it.
- **Project:** `examples/secure-iot-mcu`. SIM-1 is a secure wireless IoT microcontroller with a small ML engine, not an NPU-first product. Product kind SoC; profile `embedded`; pilot `open-shuttle` (TTSKY27a, Sky130, tile fixed at 2x2); production node 40 nm ULP (proposed, ADR-0008); automotive off; business model commercial; `as_of` 2026-12-14. Stage S4: G0 to G2 passed, G3 and G4 open (`npu-state show --json`, `CLAUDE.md:7-22`).
- **Independence:** the project's `quality/` folder (the authors' self-assessment) was not opened. The earlier review (`evals/reports/phase2/review-secure-iot-mcu.md`) was read only after the scores below were set.
- **Paths** are relative to `examples/secure-iot-mcu/` unless they start with `config/`, `evals/` or `skills/` (plugin root).

## Summary

| Gate | Verdict | Automated | Blocking items |
| --- | --- | --- | --- |
| G3 Architecture review | **fail** | 17/17 pass | G3-H1, G3-H9, G3-H10, G3-H11, G3-H19 |
| G4 Micro-architecture review (pre-review: G3 not passed) | **fail** | 14/14 pass, plus a warning that G4 cannot be recorded before G3 | G4-H1, G4-H2, G4-H3, G4-H5, G4-H6, G4-H7 |

**Rubric total: 23 / 40.**

The selection arithmetic is right, and so are the runs and the cited cycle counts. All five REF rows checked agree with their sources, and the golden crypto matches three standard vectors the project's own tests do not use. The security subsystem is a sound, state-of-the-art-appropriate choice for this class.

The gates fail for six reasons:

1. **Energy plane.** The energy KPIs compare core-rail figures with chip-boundary targets. No regulator term is set (`perf/arch.toml:9-18`).
2. **Contrived KPI.** KPI-09 is still there.
3. **Accuracy.** INT8 accuracy rests on cited targets, not on a cited or measured result.
4. **Golden-model gaps.** The golden model misses the first-layer convolution and the AES CBC, CTR and GCM modes. Its vectors are far below production sizes.
5. **Listening state.** S3 turns the application core off in Listening, but the partition runs MFCC, pooling and argmax on that core.
6. **S5 not implementable.** The S5 set has missing ports and registers, no sign-offs, and no power budget for the NPU.

## Automated results

| Command (all with `--project-dir examples/secure-iot-mcu`) | Result |
| --- | --- |
| `npu-gate check G3` | 17/17 pass. `sota_survey_valid` warns that REF-ethos-u55, REF-xpulpnn and REF-atomic-aes rest on unpinned URLs. `allocation_complete` warns that REQ-PROC-003 is not carried |
| `npu-gate check G4` | 14/14 pass. It warns "G4 cannot be recorded as passed or waived until G3 is passed" |
| `npu-perf check` / `npu-perf runs` | RUN-82124d5b61 (kpi), RUN-8c1ebd2bb6 (golden), RUN-92c7ddcbfb (sweep) and RUN-c2c058e432 (workload) are all `ok` and none is stale |
| `npu-source check` | 9 sources present and unchanged. All were retrieved 2026-12-16, after `as_of` (see G3-H2) |
| `npu-trace allocation` | 76 REQs. No unallocated `Must` hardware REQ, no testable `Must` without a VP row, no block without a VP row. REQ-PROC-003 is not carried (warning) |
| `npu-trace evidence docs/architecture-and-plan` | 19 files, 109 numeric prose lines, 3 untagged: `allocation.md:86` (generated counts) and `architecture/performance-model.md:46-47`, which repeat the 0.5 and 0.3 utilisations of `design-space.md` [A7], [A8]. All 3 are justified |
| `npu-trace validate` | 35 files, 0 errors, 0 warnings |
| `npu-lint` on `perf/arch.toml`, `perf/kpis.toml`, `perf/model.toml`, `constraints/upf/top.upf` and `rtl/regs/*.rdl` (8 files) | 0 problems each. PeakRDL is not installed (`import systemrdl` fails), so the SystemRDL was linted but not compiled |
| `skills/register-map/scripts/regmap.py --check` | 128 registers, 0 errors, 0 warnings; "Compared 8 files in rtl/regs with the register map" (no drift) |
| `skills/low-power-upf/scripts/upf_draft.py --check` | 9 domains, 0 errors |
| Golden-model tests (`PYTHONPATH=<project>/model PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider <project>/model/tests`, run from a temporary directory) | **73 passed** in 8.4 s. No `__pycache__`, `.pytest_cache` or `.hypothesis` folder was left in the project, and the temporary directory was removed |

## Spot checks

### 1. REF rows against their sources

| REF row (`architecture/sota-survey.md`) | Figures checked | Source read | Result |
| --- | --- | --- | --- |
| REF-opentitan-earlgrey (`:20`) | Masked AES 56 cycles (12 unmasked), about 136 kGE masked; SHA-2 80 cycles per block; OTBN P-256 scalar multiplication 670,089 cycles, verify 420,220 | `npu-source find` in `opentitan-aes`, `opentitan-hmac`, `opentitan-otbn` | **Confirmed.** The source labels the 420,220 row "ECDH-P256 verify", but its test is `p256_ecdsa_verify_test`, so the survey reads it correctly |
| REF-ibex-small (`:21`) | 2.47 CoreMark/MHz; 26.60 kGE (Yosys) | `ibex-readme` configuration table | **Confirmed** |
| REF-caliptra (`:23`) | SHA-256 of 1 KiB in 1163 cycles; ECC secp384 verify 960,404 cycles at 400 MHz | `docs/research/sources/caliptra-hw-spec.txt:1176-1185`, `:1887-1889` | **Confirmed.** The 128 KiB ICCM and DCCM come from the unpinned 1.x web page, while the pinned main-branch spec shows 256 KiB and adds ML-DSA and SHA3 engines. The row mixes revisions, which `:30` discloses |
| REF-ethos-u55 (`:25`, unpinned) | 32, 64, 128 or 256 8x8 MACs; 64 to 512 GOP/s at 1 GHz; 18 to 50 KB SRAM | WebFetch of the Arm Ethos-U product brief cited in `[S10]` | **Confirmed.** Peak is a vendor figure at a nominal 1 GHz, so Confidence `Medium` is generous |
| REF-xpulpnn (`:26`, unpinned, extra) | 4, 8 or 16 MACs per dot product at 8, 4 or 2 bits; 2.22 TOPS/W peak; GF 22 nm FDX; 128 kB TCDM in 16 banks | WebFetch of the UniBo PDF cited in `[S11]` | **Confirmed.** The row does not say at which precision the 2.22 TOPS/W peak applies, yet `:54` uses it as the closest reference for an INT8 keyword-spotting target |

No REF number was found invented or wrong. Three key rows stay unpinned (warning in `sota_survey_valid`).

### 2. Two KPIs re-derived by hand (contract §5.3)

DP-02 from `perf/arch.toml:51-58`: peak = 16 × 2 × 64 MHz = 2.048 GOPS. The compute roof at utilisation 0.5 is 1.024 GOPS, and the NVM port is 0.128 GB/s.

- **ML: KPI-01 and KPI-03 (WL-01, `perf/model.toml:21-50`).**
  - GOP = 0.00064 + 0.000576 + 0.004096 + 0.000001536 = 0.005313536. MB = 0.0386, so intensity is 137.7 op/B and the memory roof is 17.6 GOPS: the workload is compute-bound.
  - Time = 0.005313536 / 1.024 = **5.189 ms**.
  - Energy = 5.3135e6 op × 1.5 pJ (7.970 µJ) + 38,600 B × 25 pJ (0.965 µJ) + 1.5 mW × 5.189 ms (7.784 µJ) = **16.72 µJ**.
  - Both equal RUN-82124d5b61 (`performance-model.md:19,21`). The MAC counts match the MLPerf Tiny DS-CNN shapes (320,000 + 288,000 + 2,048,000 + 768).
- **ML: KPI-02 and KPI-04 (WL-04).** GOP 0.000528384, MB 0.264192, intensity 2 op/B. The memory roof is 0.256 GOPS, so time = **2.064 ms**. Energy = 0.793 + 6.605 + 3.096 = **10.49 µJ**. Both match.
- **Crypto: KPI-07 (WL-10).** (0.01072142 + 0.000512) / 1.024 GOPS = **10.97 ms** = 670,089 cycles / 64 MHz + 0.5 ms firmware. This matches, but the run only returns the time that was typed in as cycle-equivalents (harness defect HD-1).
- **Crypto: KPI-06 (WL-09).** 35 blocks × 56 cycles / 64 MHz + 400 cycles / 32 MHz = 30.625 + 12.5 = 43.125 µs per packet. That gives **23,188 packets/s** against 7,969, a 191 % margin, which matches. The 400-cycle driver for 35 blocks (280 word transfers on a 32 MHz core) is optimistic, but the margin absorbs it.
- **Supply-referred power.** The requirements are at the chip boundary: REQ-PWR-001 is "chip energy" (`docs/product-research/requirements/srs.md:64`), WL-03 and WL-05 are "Energy per inference, chip boundary" (`workload-catalogue.md:31,33`), and the supply is 1.7 to 3.6 V (`srs.md:75`). The model is core-rail at about 1.1 V (`design-space.md:48`), and `regulator_efficiency` is absent, so it defaults to 1 (RUN-92c7ddcbfb `points[].regulator_efficiency` is null). The reviewer's conversions:

  | Case | KPI-03 (target 60 µJ) | KPI-04 (target 45 µJ) |
  | --- | --- | --- |
  | Core rail (as modelled) | 16.72 µJ, 72 % margin | 10.49 µJ, 77 % |
  | Linear regulator from 3.0 V (η = 1.1 / 3.0) | 45.6 µJ, 24 % | 28.6 µJ, 36 % |
  | Linear regulator from 3.6 V (η = 1.1 / 3.6) | 54.7 µJ, **8.8 %** (below the 10 % G3 margin) | 34.3 µJ, 24 % |
  | Buck converter, assumed η 0.85 to 0.90 (`interfaces.md:54` budgets two DC-DC pins) | 18.6 to 19.7 µJ | 11.7 to 12.3 µJ |
  | Pessimistic constants (`design-space.md:35`: 59.76 µJ core-rail) | fails at any η < 0.996 | — |

  The WL-07 listening current (`performance-model.md:35`) also mixes planes. It adds the core-rail inference power (167 µW) to the S3 supply-plane terms (153 µW) and divides by 3.0 V as if conversion were lossless.

### 3. Technology constants (`perf/arch.toml:9-18`, tags at `design-space.md:45-52`)

Every constant has a tag that resolves. All are `Low`-confidence estimates with no 40 nm library, NVM or foundry source (RISK-013, RISK-018), and the `node` field is free text.

| Constant | Value | Judgement |
| --- | --- | --- |
| Area per MAC | 420 µm² (600 GE × 0.7 µm²/GE) | Plausible for a 40 nm library |
| Buffer area | 5,000 µm²/KB, against 3,516 µm²/KB for 128 KB | Plausible |
| Energy per op | 1.5 pJ per INT8 op with buffer delivery at 1.1 V | Plausible |
| NVM read energy | 25 pJ/B | Plausible, mid-range |
| Static power | 1.5 mW | Plausible |

The weak points are elsewhere:

- **Utilisation.** 0.5 is the S3 placeholder that the SRS asked S4 to replace (`srs.md:242`). S4 kept it, for every dataflow (`design-space.md:51`).
- **SRAM traffic.** Activation traffic, which is a 10 µJ leaf in the S3 WL-01 energy tree (`ppa-budget.md:99`), is not modelled.
- **Regulator.** No regulator term is set (section 2).
- **Pilot.** No Pilot point uses Sky130 constants. The pilot's own PERF and PWR requirements are `Could`.

### 4. Selection weights and rejections (`architecture/architecture-selection.md`)

- **Totals.** The reviewer recomputed all four: 8.25, 7.70, 7.15 and 5.20, equal to `:43-46`.
- **Weights.** They follow the ranked success criteria of the catalogue (`workload-catalogue.md:14-19`): security 0.45, ML 0.40, cost 0.10, pilot 0.05. Criteria made only of `Must` REQs carry 0.80. Crypto-agility (0.10) leans on a `Could` (REQ-SEC-012) plus REQ-SW-004.
- **CAND-03 rejection** holds on REQ-SEC-006 (`Must`, programmable engine for P-256): the pinned Caliptra spec has a secp384 engine only. The REQ-SEC-012 half is weak, because the same pinned spec lists ML-DSA and SHA3 hardware. Its crypto-performance score of 8 (`:29`) is also inconsistent with an engine that cannot run P-256.
- **CAND-04 rejection** holds on REQ-SEC-004 (no masking). The ECDH half rests on the 10× judgement `[A2]` (`:73`); it is directionally safe.
- **Runner-up CAND-02** loses by 0.55. Of that, 0.45 comes from ML latency and energy scores that rest on `[A3]` (`:74`), while the model gives DP-03 the same latency and energy as DP-02 (`design-space.md:30`). With modelled-equal scores CAND-01 still leads, 8.25 to 8.15, on the pilot criterion. The decision stands, but it is thin.

### 5. Crypto known-answer vectors against their standards

These vectors were run through the project's golden functions from `/tmp`, with nothing written to the project. None of them is used by the project's tests.

| Vector | Expected output | Result |
| --- | --- | --- |
| FIPS 197 App. C.3, AES-256 (`aes.encrypt_block`) | `8ea2b7ca516745bfeafc49904b496089` | **match** |
| NIST SP 800-38C Example 2 (`ccm.ccm_encrypt`): 8-byte nonce, 16-byte AAD, 16-byte payload, 6-byte tag | `d2a1f0e051ea5f62081a7792073d593d1fc64fbfaccd` | **match** |
| NIST CAVS ECC CDH primitive, P-256 COUNT 0 (`p256.ecdh`) | Z = `46fc6210…bd7b`; QIUT recomputed from dIUT as `ead21859…b230`, `28af6128…5141` | **match** |

The golden crypto is correct. The gaps are in coverage (G3-H11): the project's P-256 tests use no external known-answer vector, only self-consistency against a second implementation in the same file.

## Competitiveness

SIM-1's modelled KPIs at DP-02 (RUN-82124d5b61) set against the S2 figures (`docs/product-research/competition/benchmarks.md:31-59`, `competitors.md:20-27`):

| Metric | SIM-1 | Best S2 figure for the same metric | Reading |
| --- | --- | --- | --- |
| Keyword spotting latency (MLPerf Tiny DS-CNN) | 5.189 ms (model) | Syntiant NDP120 1.80 ms (BM-05, baseline, Medium); Cortex-M7 MCU 19.50 ms (BM-07) | 2.9× slower than dedicated KWS silicon, 3.8× faster than a high-end MCU without an NPU |
| Keyword spotting energy | 16.72 µJ core-rail; 45.6 µJ at 3.0 V via a linear regulator (reviewer) | NDP120 49.59 µJ (BM-06) | Lead only if the PMU is a buck converter; MLPerf Tiny energy is measured at the supply |
| Anomaly detection latency | 2.064 ms (model) | EFR32MG24 5 ms (BM-01, Low) | 2.4× faster than the parity target |
| Anomaly detection energy | 10.49 µJ core-rail; 28.6 µJ via a linear regulator | EFR32MG24 45 µJ (BM-02, Low) | Lead holds in every case |
| ML engine | 16 INT8 MACs/clock at 64 MHz, 2.048 GOPS peak | Balletto B1: Ethos-U55 with 128 MACs/clock, 0.046 TOPS [A2]; nRF54LM20B Axon at 128 MHz (undisclosed) | 1/8 the MACs per clock, about 1/22 the peak: MVP scale by design (REQ-PERF-003) |
| Application CPU | RV32IMC at 64 MHz | nRF54L15 Cortex-M33 at 128 MHz; EFR32MG24 at 78 MHz; STM32WBA55 at 100 MHz | Lowest clock of the field except CC2340R5 (48 MHz) |
| NVM / SRAM | 1 MB / 128 KB | nRF54L15 1.5 MB / 256 KB; EFR32MG24 1536 kB / 256 kB; STM32WBA55 1 MB / 128 KB | At STM32WBA55 parity, below Nordic and Silicon Labs |
| Security engines | Separate secure core; first-order masked AES-128/256 (ECB, CBC, CTR, CCM, GCM); SHA-256 and HMAC; programmable P-256 engine; ECDH 10.97 ms, secure boot 20.81 ms (model) | EFR32MG24: AES, ChaCha20-Poly1305, P-192 to P-521, Ed25519, DPA countermeasures, PUF; STM32WBA55: DPA-resistant AES and PKA; nRF54L15: side-channel-protected engine | No S2 crypto timing exists (`workload-catalogue.md:64`). SIM-1's isolation and masking match the best; its curve set is narrower than the EFR32MG24's |
| Sleep current | 1.0 µA target (REQ-PWR-004, not modelled in S4) | nRF54L15 0.7 µA; STM32WBA55 0.9 µA; EFR32MG24 1.3 µA | Parity target, not a modelled result |

**Is the architecture state-of-the-art-appropriate?**

- **Security: yes.** For a secure IoT MCU with ML on a 40 nm ULP node, the secure subsystem is state-of-the-art-appropriate. It is an OpenTitan-class separate core with masked AES, a programmable big-number engine, OTP lifecycle and a debug lock, and it is the strongest part of the design.
- **ML: appropriate for its own targets only.** The ML engine meets the MLPerf Tiny KWS and AD targets in the model at deliberate MVP scale. It beats the EFR32MG24's published AD figures (Low confidence) but trails dedicated KWS silicon on latency.
- **Not yet credible:**
  - The energy lead depends on a regulator the model does not contain.
  - The always-on listening path is not coherent (G3-H19), so the product's core ML use case is not yet shown to work.
  - The product competes on security and cost, not ML performance, and the cost leg (REQ-PROC-003, USD 1.05) is not analysed in S4.

## Rubric

| # | Criterion | Score | Justification |
| --- | --- | --- | --- |
| 1 | State-of-the-art coverage | 3 | Nine REFs across roots of trust, open MCUs, ML engines and compact AES; all 5 spot-checked rows confirmed; gaps named (`sota-survey.md:18-28,71-82`). But ML-engine depth is thin, and the EFR32MG24 accelerator, whose figures set the REQ-PERF-002 and REQ-PWR-002 parity targets, is dismissed as "not disclosed" (`:76`) although Silicon Labs documents it (FP16 internal math with INT8 I/O, 5 array controllers, operator list; page created 2022, before `as_of`) |
| 2 | Candidate diversity and selection rigour | 3 | Four organisations that really differ (`architecture-selection.md:19-22`); totals recompute; weight test done (`:59,75`). But the runner-up's loss rests mostly on `[A3]` (`:74`); CAND-03 crypto score 8 is inconsistent (`:29`); DP-01 is labelled CAND-03 in `design-space.md:28` and `perf/arch.toml:42` but CAND-04 in `:22`; DP-04 is claimed by CAND-01 and CAND-03 |
| 3 | Specification compliance | 3 | 9/9 KPIs pass with ≥ 15 % (`performance-model.md:19-27`), but energy is on the wrong plane; KPI-09 is contrived (a `Could` pilot target at 25 MHz evaluated on the production engine at 64 MHz, `:27,29`); KPI-03 has 0.4 % margin at pessimistic constants (`design-space.md:35`); REQ-PROC-002 acceptance is unmet (`ADR-0008:23,28`); REQ-PROC-003 is not carried (`allocation.md:80`) |
| 4 | Model fidelity | 2 | Constants tagged and plausible, sensitivity done. But no `regulator_efficiency` (`perf/arch.toml:9-18`); utilisation is the S3 placeholder (`srs.md:242`); SRAM traffic energy is unmodelled; sensitivity runs are unrecorded (`design-space.md:52`). Crypto engines enter as cycle-equivalents on the NPU roof (`perf/model.toml:11-18`): honest, but their latency moves with NPU utilisation, and the 512 KB boot image is charged to the NPU weight port (`:91`) |
| 5 | Numerics and golden-model coverage | 3 | Bit-exact integer model; 73 tests pass; FIPS 197, SP 800-38C and FIPS 180-4 anchors; 3 independent standard vectors match. Missing golden rows or vectors: NPU.CONV2D (`isa.md:21`); AES CBC, CTR and GCM (`isa.md:29`); CCM decrypt (`model/npu_golden/ccm.py:107`); ECDSA sign (`p256.py:169`). The largest vectors are GEMM 4×16×3, pointwise 16→3 channels and depthwise 5×5×3, against production K = 640 and 64×64×125 |
| 6 | ISA, programming model and HW/SW partition | 2 | The descriptor and command set covers every modelled operator, with fallbacks named (`isa.md:19-61`). But the partition puts MFCC, pooling and argmax on BLK-app-core (`architecture-spec.md:84`), which the S3 Listening state turns off (`power-states.md:16`), with no autonomous NPU trigger. The post-quantum partition relies on "the SHA-2 engine" (`architecture-spec.md:90`), while REQ-SEC-012's FIPS 204 verify needs SHAKE, which SIM-1 has in software only. AES.KEY "key words" has no registers |
| 7 | Micro-architecture completeness | 3 | Complete tables (45 sub-blocks, 55 ports, 128 registers, 8 clocks, 17 CDC rows, 9 domains, UPF) and every check green. But no sign-off lines; port counterparts missing (radio DMA master, sys-bus slaves for debug and DMA, wake inputs to BLK-aon); no NVM, watchdog, timer, interrupt or OTP-program registers; block power budgets only for Run and Sleep (`block-budget.md:71,84`) |
| 8 | Verification, DFT and PD plans | 4 | Every block has VP rows with measurable goals and stages; formal for the security boundary and crossings; power-aware simulation (`verification-plan.md:21-74`). The DFT plan fits the pilot and gives a reason for no pilot JTAG (`dft-plan.md:9-27`), and the PD plan fits the tile at 87 % (`pd-plan.md:24-28`). Gaps: no ECDSA sign in VP-014 (`:34`); REQ-MEM-007 and REQ-PROC-003 have no VP; there is no end-to-end listening VP |
| | **Total** | **23 / 40** | |

## Checklist G3 (human-judgement items)

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G3-H1 State of the art covered | required | **fail** | `sota-survey.md:18-28,71-82`, `:76` | Right class of design (roots of trust, open RISC-V MCUs, ML engines) and every COMP- is mentioned. But the gap reason for COMP-silicon-labs-efr32mg24 ("no precision or MAC count") does not hold: Silicon Labs' MVP developer page (created 2022) states FP16 internal math with INT8 I/O, 5 array controllers and the accelerated operators. This is the competitor whose AD figures set the parity targets. The Syntiant NDP120 baseline used for KWS anchors is not surveyed, and no other MCU-class ML engine with a published design is |
| G3-H2 Sources pinned and dated | required | pass | `sota-survey.md:12-14,86-108`; `npu-source check` | 9 pinned and green; 3 key REFs unpinned, 2 of them verified on the web here. Pins were fetched 2026-12-16, after `as_of`, which `[A1]` (`:106`) discloses. Confidence is generous for Ethos-U55 (`:25`, vendor brief) and Atomic-AES (`:28`, `High` though cited second-hand from S1) |
| G3-H3 Candidates genuinely different | required | pass | `architecture-selection.md:19-22`; RUN-92c7ddcbfb | They differ in ML organisation, public-key engine style and bus. The candidate-to-DP labels contradict each other (`design-space.md:28`, `perf/arch.toml:42` against `:22`), and the model cannot separate CAND-01 from CAND-02 (`design-space.md:30`) |
| G3-H4 Criteria reflect the SRS priorities | required | pass | `architecture-selection.md:26-35,72` | Every criterion cites REQs; weights follow the ranked criteria. Notes: the runner-up's ML scores rest on `[A3]`; CAND-03's crypto score is inconsistent; rejections name REQ-SEC-006, REQ-SEC-004 and REQ-PERF-006 |
| G3-H5 Selection ADR | required | pass | `docs/decisions/ADR-0007-…md:13-32` | All options, trade-offs, DP-02, the runner-up's losses, S5 and risk consequences, and the run are cited. One error: "the only option with programmable public-key crypto" (`:25`) is false, since CAND-02 shares the subsystem |
| G3-H6 Dataflow and sizing justified | required | pass | `workload-analysis.md:51-52`; `design-space.md:29-31` | WL-04 is bandwidth-bound, so the NVM port is sized to REQ-MEM-003; WL-01 is compute-bound with MACs fixed by REQ-PERF-003 |
| G3-H7 Fits the S3 budget | required | pass | `design-space.md:20`; `ADR-0007:25` | 4.221 mm² against the 4.5 mm² available; NPU 0.041 mm² against its 0.05 leaf; the 64 MHz crypto clock is recorded in ADR-0007. S5 later found the secure domain 0.15 mm² over its S3 leaf (see G4-H6) |
| G3-H8 Tile fit | required, tile fit | pass | `ADR-0001`; `block-budget.md:33`; `pd-plan.md:24` | 34,563 µm² + 3,300 µm² of scan, against 43,286 µm² usable |
| G3-H9 KPI margins credible | required | **fail** | `perf/arch.toml:9-18`; `srs.md:64,75`; `workload-catalogue.md:31,33`; `performance-model.md:21-22,27,29,35`; `design-space.md:35` | The energy KPIs are core-rail against chip-boundary targets, with no `regulator_efficiency`, no topology and no written conversion. At 3.6 V through a linear regulator KPI-03 falls to an 8.8 % margin, and at pessimistic constants it fails on any regulator. KPI-09 is contrived: REQ-PERF-007 is a `Test` bit-exactness REQ that needs no KPI, and its target comes from a `Could` pilot REQ at 25 MHz. Utilisation is the S3 placeholder |
| G3-H10 Numerics accuracy | required | **fail** | `numerics.md:41-42,55`; `model/npu_golden/quant.py:196` | No cited quantisation result and no measured evaluation: the text cites the MLPerf Tiny targets, not a result. The claimed equality with TFLM arithmetic is an unconfirmed `[A3]`. The golden model rounds once, while TFLM's default reference requantisation uses a high-multiply and then a rounding shift (two roundings), so bit-exactness with the SDK is in doubt. Average pooling and MFCC have no method or bound |
| G3-H11 Golden-model coverage | required | **fail** | `isa.md:21,29`; `numerics.md:18-30`; `model/vectors/manifest.toml` | No golden for NPU.CONV2D (the stride-2 10x4 first layer); none for AES.CRYPT's CBC, CTR and GCM modes (GHASH in hardware, `architecture-spec.md:86`); `ccm_decrypt` and `ecdsa_sign` exist but have no Numerics row or vectors (REQ-SEC-006 asks for sign known-answer tests). Vectors stop far below production sizes, so INT32 accumulators are never exercised past about 19 bits |
| G3-H12 ISA reviewed against compiler needs | required | pass | `isa.md:19-61` | Every modelled operator maps to commands; fallbacks are named; the 32-byte descriptor fits the listed fields (`:70`). Notes: the descriptor layout against the register map is still "to be confirmed in S5" and was not; the Listening-state problem is judged under G3-H19 |
| G3-H13 Accountable sign-off | required | pass | `ADR-0007:3-5` | Chief architect as decider, dated, `Proposed`. No dated review line in the `architecture-spec.md` header |
| G3-H14 Change control configured | required | pass | `config/gates.toml:183` | `architecture/**`, `perf/**`, `model/**`. The user's acceptance is asked by the main session |
| G3-H15 Evidence tags | required | pass | `npu-trace evidence`; `npu-perf check` | 2 S4 lines repeat tagged values; all runs fresh |
| G3-H16 Risks updated | advisory | pass | `docs/program/risk-register.md:42,44-46` | RISK-017 to RISK-020 added. Mitigations due "before G3" (RISK-009, RISK-013, RISK-014) are neither done nor re-planned |
| G3-H17 Security allocation | advisory | fail | `allocation.md:61-62` | REQ-SEC-010 (certification) and REQ-SEC-011 (TVLA on the AES) have no block, and the architecture spec does not say why |
| G3-H18 Safety mechanisms | required, automotive | n/a | `npu-state show --json` | automotive off |
| G3-H19 Partition consistent with the power states | required | **fail** | `architecture-spec.md:84`; `isa.md:11,61`; `power-states.md:16,33,45`; `power-intent.md:19,31` | Listening powers the application core off, yet MFCC (the front end), argmax (the decision) and the NPU driver run on BLK-app-core 10 times a second. The only Listening exit is "keyword detected". No hardware block computes features or re-arms the NPU. `power-states.md:33` maps Listening to Zephyr runtime idle (core on), which contradicts `:16` |

**G3 verdict: fail.** All 17 automated checks pass. Five required items fail: G3-H1, H9, H10, H11 and H19.

## Checklist G4 (human-judgement items; pre-review while G3 is open)

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G4-H1 Features final | required | **fail** | `architecture-spec.md:57`; `microarch-spec.md:40-43`; `clock-reset.md:30`; `power-intent.md:37` | The architecture spec's peripheral timers have no sub-block. The watchdog is a reset source (`clock-reset.md:30`) with no sub-block or register. GHASH for GCM is not a sub-block. The Listening front end has no home. PD_SRAM's retention split and the pilot UPF are deferred to S6 (ADR-0009 lists them as follow-ups, which is acceptable) |
| G4-H2 Ports frozen | required | **fail** | `microarch-spec.md:61-117,151` | No dated sign-off by the RTL designer and chief architect, and no compiler-engineer review of the firmware-facing ports. Counterparts are missing: BLK-radio has no DMA master port (the architecture spec says it has one); BLK-sys-bus has no slave ports for `dbg_m`, the DMA or the radio master, and one `core_s` for two core masters; `mem_m` serves only SRAM, NVM and the mailbox, so nothing reaches the NPU `cfg_s` or the radio `bus_s`; BLK-aon has no wake inputs from the NPU, GPIO or radio timer, although `WAKE_EN` lists them |
| G4-H3 Registers reviewed for firmware | required | **fail** | `register-map.md:29,163`; `isa.md:28` | No dated compiler-engineer sign-off. Missing registers that firmware needs: the NVM program and erase controller (no BLK-nvm rows, needed for REQ-SW-003 secure update); OTP programming (keys cannot be provisioned); the watchdog; timers and the application-core interrupt controller; interrupt status and enable for GPIO, UART, SPI and I2C; AES key words (promised by AES.KEY); GCM length and tag. `regmap.py --check` is clean and the RDL does not drift, but the RDL was not compiled |
| G4-H4 Clock, reset and CDC strategy | required | pass | `clock-reset.md:11-67` | Synchronizers fit the signals (handshake for the mailbox, async FIFO for the radio, synchronous 2:1 interfaces timed by STA); reset assertion and release order stated. Notes: the 2-bit `ret_i` crosses through 2-flop synchronizers (`:53`), against the document's own multi-bit rule (`:67`); synchronizers for asynchronous pin inputs are not listed |
| G4-H5 Power intent matches the power states | required | **fail** | `power-intent.md:19,22,31,33`; `power-states.md:16,45` | PD_CORE is off in Listening while the Listening functions need the core (G3-H19). PD_SEC is off in Listening and Sleep and reboots from ROM on every wake, but no S5 document shows that encrypted radio events after a Sleep wake (40 µs exit) can wait for that restart. The UPF and `upf_draft.py --check` are clean |
| G4-H6 Block budgets close | required | **fail** | `block-budget.md:65,71,84` | Area closes: 4.381 of 4.5 mm². But it disagrees with the selected point's 4.221 mm² (the secure domain is 0.15 mm² over its S3 leaf), which is tracked by RISK-018, not recorded in an ADR, and not fed back into the model. The power trees cover only Run and Sleep: BLK-npu, BLK-crypto and BLK-radio have no power or energy budget, and the S3 listening and per-inference energy roots are not split into blocks |
| G4-H7 Verification plan covers the design | required | **fail** | `allocation.md:31,38,80`; `verification-plan.md:34` | Every block and every testable `Must` has a VP row with a sensible method, measurable goal and stage. But three `Must` REQs have no VP row: REQ-AREA-002 (carried only by KPI-08), REQ-MEM-007 and REQ-PROC-003 (no verification anywhere). VP-014 omits the ECDSA sign known-answer tests that REQ-SEC-006 requires. No VP exercises the end-to-end Listening loop |
| G4-H8 DFT plan fits the pilot | required | pass | `dft-plan.md:9-27` | One pilot scan chain on shared pins with ≥ 99 % stuck-at; a reason is given for no pilot JTAG; the production TAP, scan, MBIST and secure scan are planned |
| G4-H9 PD plan fits the tile | required, tile fit | pass | `pd-plan.md:13-30` | 0.0379 of 0.0433 mm² usable (87 %); 8/8/8 pins at 25 MHz |
| G4-H10 Change control configured | required | pass | `config/gates.toml:219` | `docs/architecture-and-plan/**` and `constraints/upf/**` are frozen; `rtl/regs/**` is not (harness note) |
| G4-H11 Evidence tags | required | pass | `npu-trace evidence` | No untagged number under `micro-architecture/` |
| G4-H12 Risks updated | advisory | fail | `risk-register.md:60` | Last revision 0.5 (S4). No S5 risks: masked-AES timing at 64 MHz, the 2:1 crossings, PD_SEC restart latency, radio-IP integration, pilot flop count with scan |
| G4-H13 Safety in the micro-architecture | required, automotive | n/a | `npu-state show --json` | automotive off |

**G4 verdict: fail.** This is a pre-review: G4 cannot be recorded before G3. All 14 automated checks pass. Six required items fail: G4-H1, H2, H3, H5, H6 and H7.

## Blocking items

G3, in priority order:

1. **G3-H19 and G3-H12: the Listening loop.** Give MFCC, the decision step and the NPU re-arm a block that is powered in Listening (a hardware front end and an NPU timer or PDM-frame trigger), or change the S3 state to a per-frame core wake through an ECO on the frozen `power-states.md`. Then re-derive WL-07 from the chosen path.
2. **G3-H9: the energy plane.** Set `regulator_efficiency` in `perf/arch.toml` with the PMU topology tagged in `design-space.md` (the pin budget implies a buck converter), re-run the sweep and KPIs, and report margins at the 1.7 V and 3.6 V supply ends. Model the SRAM activation-traffic energy or argue it is inside the 1.5 pJ/op. Drop KPI-09 and the REQ-PERF-003, -009 and -010 attachments, which the current `kpis_met` no longer needs.
3. **G3-H11: golden coverage.** Add a conv2d (stride and padding) function. Add AES CBC, CTR and GCM functions with NIST vectors. Add vectors for `ccm_decrypt` and `ecdsa_sign`, plus an external P-256 known-answer vector. Add production-size vectors (K = 640 dense, 64×64 pointwise over 125 positions, 25×5×64 depthwise).
4. **G3-H10: accuracy evidence.** Cite the INT8 reference-model accuracies (MLPerf Tiny paper or results), or run the INT8 models through the golden functions. Settle single against double rounding with TFLM. Bound pooling and the MFCC front end.
5. **G3-H1: survey depth.** Survey the EFR32MG24 MVP as a REF row from Silicon Labs' documentation, and add at least one more disclosed MCU-class ML engine.

G3 conditions, to fix alongside: correct the candidate-to-DP labels in `design-space.md:28` and `perf/arch.toml:42`, and the false sentence in `ADR-0007:25`. REQ-PROC-002's acceptance ("ADR at G3 with foundry quotes") is unmet (ADR-0008 is `Proposed`), and accepting that gap is the user's decision.

G4:

1. **Ports (G4-H2).** Complete the counterparts (radio DMA master, sys-bus slaves, NPU and radio register paths, wake inputs to BLK-aon) and add the dated port sign-off.
2. **Registers (G4-H3).** Add the missing registers (NVM controller, OTP programming, watchdog, timers and interrupt controller, peripheral interrupts, AES key words, GCM) and the compiler engineer's dated sign-off.
3. **Power intent (G4-H5).** Fix it with G3-H19, and show that the secure-domain restart latency after wake is achievable.
4. **Budgets (G4-H6).** Add block power and energy budgets for BLK-npu, BLK-crypto and BLK-radio against the S3 listening and per-inference roots. Record the secure-domain area growth in an ADR and carry it into the model.
5. **Verification (G4-H7).** Add analysis VP rows for REQ-AREA-002, REQ-MEM-007 and REQ-PROC-003, ECDSA sign known-answer tests in VP-014, and an end-to-end Listening VP.
6. **Features (G4-H1).** Add sub-blocks for the timers, watchdog and GHASH.

## Since the first review

Most of the first review's findings still hold:

- **G3:** the energy reference plane and the contrived KPI-09 (G3-H9); no INT8 accuracy evidence (G3-H10); no golden function for NPU.CONV2D or for AES CBC, CTR and GCM (G3-H11); the MFCC and argmax fallback on a core the Listening state turns off (G3-H12 then, now judged under the new G3-H19); the candidate-to-DP label drift (G3-H3); REQ-SEC-010 and REQ-SEC-011 without a block (G3-H17); the unmet REQ-PROC-002 acceptance; Ethos-U55 confidence still `Medium`.
- **G4:** the missing timers, watchdog and features (G4-H1); incomplete ports and no sign-off (G4-H2); missing NVM, key, GCM and watchdog registers (G4-H3); Listening and PD_SEC wake latency (G4-H5); the area disagreement and the Run-only power tree (G4-H6; it was a condition then and is a fail here, because the NPU has no power budget); no S5 risks (G4-H12).

Some things were addressed since:

- `sota-survey.md` 0.2 added a Competitor coverage section that maps all eight S2 products. This addresses the first review's G3-H1 complaint that the competitors were never mentioned, but not the depth gap for the EFR32MG24.
- `verification-plan.md` 0.2 added VP-048 to VP-054. That cuts the `Must` REQs without a VP row from 11 to 3 (all `Analysis`), and the allocation warning from three REQs to one (REQ-PROC-003).
- `architecture-spec.md` 0.2 added BLK-io.
- On the harness side:
  - `regulator_efficiency` exists in contract §5.3.
  - G3-H19 is a new checklist item.
  - `regmap.py --check` now compares the RDL.
  - `npu-gate check G4` warns while G3 is open.
  - `kpis_met` no longer demands KPIs for `Test` or `Inspection` REQs.
  - `block_budget_valid` accepts either area scope.

  The project has adopted none of these. It still has no regulator term, still carries KPI-09, and still has 13 zero pilot-area rows under the stale note "the harness requires an `Area (pilot)` row for every block" (`block-budget.md:11`).

## Harness defects noticed (separate from project defects)

Ordered by impact. HD-1 to HD-5 are places where the stage-2 method does not fit a non-ML SoC.

- **HD-1. One compute roof per design point.** Crypto, CPU and DSP engines can enter only as cycle-equivalent `ops` on the NPU's peak and utilisation (`perf/model.toml:11-18`). This causes four problems:
  - The RUN passes the authors' hand-computed times straight through.
  - Crypto latency moves with NPU utilisation in sensitivity runs, although `design-space.md:35` says it does not.
  - The boot image read is charged to the NPU weight port.
  - The point's `power_w` gains fictitious crypto energy.

  Needed: a per-engine roof (clock, cycles, energy per cycle, own memory port) or a fixed-latency workload kind.
- **HD-2. Supply plane not enforced.** `regulator_efficiency` exists but defaults to 1 silently. Nothing links an SRS target stated at the chip boundary or the supply (`srs.md:64`, `workload-catalogue.md:31`) to the KPI plane, so `kpis_met` passes core-rail energies against supply targets. There are still no µJ, µA, Mbit/s or cycle metrics, so MCU targets are converted by hand (`perf/kpis.toml:3-6`).
- **HD-3. G3-H19 has no automated check.** The data to check it exist: the Partition Block, the Sub-block power domain, and the power-domain States column against the S3 states. A Partition function on a block whose domain is off in a state where the function must run could fail `arch_spec_valid` or `power_intent_valid`. Today the contradiction passes all 31 checks.
- **HD-4. Golden coverage is structural only.** Neither `isa_valid` nor `numerics_valid` checks that each data-transforming opcode and mode (`AES.CRYPT` ECB, CBC, CTR, GCM; `NPU.CONV2D`) maps to a Numerics row. The production-size rule of contract §5.5 is written only for softmax rows, so integer GEMM and conv vectors can stop at K = 16.
- **HD-5. Design-point schema covers only the ML engine.** `area_fixed_mm2` is constant across points, and the Design-point table has no Candidate column. Candidates that differ in their security subsystem therefore look identical in the run, and the candidate-to-DP mapping lives in prose, where it drifted (DP-01 labelled CAND-03 and CAND-04). `selection_valid` cannot see it.
- **HD-6. `verification_planned` against G4-H7.** The check excludes `Analysis` `Must` REQs, while the checklist asks for a VP row on every `Must`. REQ-MEM-007 and REQ-PROC-003 have no verification anywhere and pass green; `allocation_complete` only warns for areas outside its list (PROC).
- **HD-7. Leftover KPI rows are not flagged.** Nothing flags a KPI whose REQ is `Test` or `Inspection`, or whose target comes from a `[Pilot]` REQ evaluated at the production point (KPI-09).
- **HD-8. Port connectivity is not checked.** `microarch_valid` and `regmap_valid` do not check master-to-slave pairing, interrupt-to-controller links, wake-source-to-PMU links, or that each reset source and ISA command has registers. Missing NVM, watchdog and AES key-word registers pass green.
- **HD-9. Competitor coverage is a wording test.** `sota_survey_valid` accepts any three-word gap statement, so a disclosed competitor architecture (the EFR32MG24 MVP) can be dismissed as undisclosed.
- **HD-10. As-of pinning.** `npu-source` cannot pin a revision dated on or before `as_of`, so every pin postdates it (`sota-survey.md:106`). The G4 freeze excludes `rtl/regs/**` (`config/gates.toml:219`), so generated RDL can drift after G4.
- **HD-11. Reviewer independence.** Evidence files point to the authors' self-assessment (`perf/model.toml:18`, `performance-model.md:29`, `workload-analysis.md:13` cite `quality/phase2-findings.md`), which mixes the authors' reasoning into gate evidence.

## What the reviewer ran or wrote

- **Read-only commands:**
  - `npu-state show --json`
  - `npu-gate check G3` and `G4`
  - `npu-perf check` and `runs`
  - `npu-source check`, `list` and `find`
  - `npu-trace allocation`, `evidence` and `validate`
  - `npu-lint`
  - `regmap.py --check` and `upf_draft.py --check`
- **Golden-model tests** ran from a temporary directory, which was then removed; no cache was left in the project.
- **Known-answer checks** ran in Python from `/tmp`, importing the project's golden package without writing to it.
- **Web reads:** the Arm Ethos-U brief, the XpulpNN paper and Silicon Labs' MVP page (`https://docs.silabs.com/machine-learning/2.1.0/aiml-fundamentals/mvp-accelerator`).
- **Nothing changed state:** no gate record, approval, state change, ECO or commit. This file is the only file written.
