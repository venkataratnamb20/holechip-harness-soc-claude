# Architecture review, round 2: secure-iot-mcu

- **Date:** 2026-12-17
- **Reviewer:** independent architecture reviewer, fresh context, read-only. The reviewer wrote none of the evidence and changed none of it; this file is the only file written.
- **Project:** `examples/secure-iot-mcu` (SIM-1), made with the `npu` plugin 0.6.0. Product kind SoC, profile `embedded`, pilot `open-shuttle` (TTSKY27a, Sky130, tile fixed at 2x2), production node 40 nm ULP (ADR-0008, Proposed), automotive off, business model commercial, `as_of` 2026-12-14, no `stage_as_of` for S4. Stage S4; G0 to G2 passed; G3 and G4 open (`npu-state show --json`, `CLAUDE.md:7-22`).
- **Paths** are relative to `examples/secure-iot-mcu/` unless they start with `config/`, `lib/`, `skills/` or `evals/` (plugin root).

## Method

- Standard: `agents/gate-reviewer.md`, `skills/gate-review/SKILL.md`, the G3 and G4 tables of `skills/gate-review/references/checklists.md`, and `docs/dev/phase2-contract.md` §4 to §6. Only evidence was judged.
- Independence: the project's `quality/` folder and the earlier reviews were opened only after the scores and verdicts below were written down (scratch note outside the repository). The pre-reading rubric was 27/40. After reading round 1, criteria 7 and 8 were each raised from 3 to 4 to match round 1's scale. The defects that held them at 3 are counted under criteria 3, 5 and 6, and round 1 gave a less complete S5 a 3 and the pilot-only PD plan a 4. No verdict changed.
- Every automated check of the brief was run from the plugin root with `--project-dir examples/secure-iot-mcu`. `regmap.py` and `upf_draft.py` were run with `--check` from the project folder. The golden tests ran from `/tmp` with `PYTHONPATH`, `PYTHONDONTWRITEBYTECODE=1` and `HYPOTHESIS_STORAGE_DIRECTORY` in `/tmp`, so no cache landed in the project. Perf runs were re-run only with `--no-record`.
- Independent checks: Python scripts in `/tmp` (outside the repository) imported the project's golden package read-only. They compared it with standard vectors the project does not use, with OpenSSL through the `cryptography` package, and with numpy re-implementations at production size.
- Integrity: a SHA-256 manifest of all 196 project files was taken before the checks and compared after them, with no difference. No gate was recorded, no document approved, no ECO opened and no git command run.
- Web reads: the Silicon Labs MVP page, the Vega arXiv abstract, the CEA-Leti ISSCC 2024 press page and Nordic's AXONS product-specification page. The last one returned only navigation text.

## Summary

| Gate | Verdict | Automated | Blocking items |
| --- | --- | --- | --- |
| G3 Architecture review | **fail** | 19/19 pass | G3-H10 and G3-H12 (B1: the NPU has no activation zero points, so the claimed TFLM bit-exactness and the cited INT8 accuracies do not carry); G3-H7 (B2: the production die keeps 3.6 % against a 10 % margin, and even that rests on unsourced 97 % macro placement density) |
| G4 Micro-architecture review (pre-review: G3 not passed) | **fail** | 14/14 pass, plus the warning that G4 cannot be recorded before G3 | G4-H3 (B1 in the descriptor, the QPARAM table and the NPU registers). Conditions: the GCM nonce of the secure key wrap, AES key shares and masked GHASH, application-domain access to `PWR_EN` and `PWR_ISO`, NVM power-up in the sleep-exit tree |

**Rubric total: 29 / 40** (round 1: 23 / 40)

The rework closed every round-1 blocker:

- The listening loop now runs with every core off.
- The energy KPIs are at the supply plane, and recorded corner runs back them.
- The golden model is complete at production sizes. It passed 194 of 195 independent known-answer and OpenSSL checks; the one failure is a documented 64 KiB associated-data limit.
- Ports, registers, sign-offs, budgets and VP rows are complete.

Two defects remain, both new in this round's reading:

- **B1, zero points.** The NPU's programming model cannot express TFLite's asymmetric INT8 activations.
- **B2, die fit.** The production die fit depends on an optimistic, unsourced placement density.

## Automated results

| Command | Result |
| --- | --- |
| `npu-gate check G3` | 19/19 pass. `sota_survey_valid` warns that REF-ethos-u55, REF-xpulpnn, REF-atomic-aes, REF-efr32mg24-mvp, REF-syntiant-ndp120 and REF-vega rest on unpinned URLs. `kpis_met`: 7 KPIs pass at DP-02 with margin ≥ 10 %. `golden_coverage`: reaches conv 64 and gemm 640 |
| `npu-gate check G4` | 14/14 pass: 17 blocks, 65 sub-blocks, 122 ports (62 connections), 239 registers, 10 clocks, 28 crossings, 8 domains, die 0.072144 mm² (pilot) and 4.818 mm² (production). It warns "G4 cannot be recorded as passed or waived until G3 is passed" |
| `npu-gate ci` | Passed: 35 files, 0 errors, 4 warnings; G0 to G2 green; G3 19/19 |
| `npu-trace validate` | 0 errors, 4 warnings: `performance-model.md:14,88` cite the retired KPI-08 and KPI-09 in prose (`dangling-reference`) |
| `npu-perf check` | 7 cited runs `ok` and fresh: RUN-7939d46eb3 (workload), RUN-66408c2f42 (sweep), RUN-d7dfb43097, RUN-ec2ec4d7ec, RUN-43ae7e8e71, RUN-4e03c9f147 (kpi), RUN-ac1cffa268 (golden). `npu-perf runs` also lists four stale engine-version-1 runs from round 1 that nothing cites |
| `npu-source check` | 19 sources present and unchanged. 18 carry a note: accessed 2026-12-16 or 2026-12-17, after `as_of`, with no publication date. Only `tflite-common-cc` records one (2023) |
| `npu-trace allocation` | 76 REQs, 17 blocks. No unallocated `Must`, no testable `Must` without a VP, no `Analysis` `Must` without an analysis VP, no block without a VP, no dangling reference |
| `npu-trace evidence docs/architecture-and-plan` | 19 files, 150 numeric prose lines, 0 without a tag or trace ID |
| `npu-lint` on `perf/model.toml`, `arch.toml`, `kpis.toml`, the three `perf/sensitivity/*.toml`, `model/vectors/manifest.toml`, `constraints/upf/top.upf`, `pilot.upf` and the 11 `rtl/regs/*.rdl` | 0 problems in every file. PeakRDL is not installed (`npu-lint --tools`), so the SystemRDL was linted structurally, not compiled. `--json` lists nothing as skipped (see HD-R2-7) |
| `regmap.py --check` | 239 registers, 0 errors, 0 warnings; "Compared 11 files in rtl/regs" (no drift) |
| `upf_draft.py --check` and `--pilot --check` | 8 domains, 0 errors; 1 domain, 0 errors. The Path-table check gives no warning |
| Golden tests from `/tmp` | **122 passed** in 9.7 s. The project manifest was unchanged afterwards |
| `npu-perf kpi --no-record` (base) and `--arch perf/sensitivity/arch-pessimistic.toml --no-record` | Both reproduce their cited runs row for row. The pessimistic set fails KPI-03 (61.13 µJ, −1.877 %), as `design-space.md:52` states |
| `npu-perf sweep --no-record` | Reproduces RUN-66408c2f42: DP-02 4.445724 mm², feasible, η 0.85; DP-01 infeasible; objective best DP-04 |

## Spot checks

### a. REF rows against their sources

| REF row | Figures checked | Source read | Result |
| --- | --- | --- | --- |
| REF-opentitan-earlgrey (`sota-survey.md:20`) | 12 cycles unmasked and 56 masked per AES-128 block; about 136 kGE with masking; SHA-2 80 cycles per block; OTBN P-256 scalar multiplication 670,089, sign 704,126, verify 420,220 | `npu-source find` in `opentitan-aes`, `opentitan-hmac` and `opentitan-otbn` | **Confirmed.** The 136 kGE already includes GCM: the source says "112 kGE if support for GCM is disabled". `block-budget.md:199` [A4] adds about 7 kGE of GHASH on top, which is conservative. The source also masks GHASH, with two 32-cycle multipliers "to avoid accidentally unmasking the hash subkey"; SIM-1's GHASH is a 4-cycle digit-serial unit with no masking stated (`microarch-spec.md:25`) |
| REF-ibex-small (`:21`) | 2.47 CoreMark/MHz; 26.60 kGE | `ibex-readme` configuration table | **Confirmed** |
| REF-caliptra (`:23`) | SHA-256 of 1 KiB in 1163 cycles; ECC verify 960,404 cycles at 400 MHz | `caliptra-hw-spec` | **Confirmed** |
| REF-coral-npu (`:24`) | 8 KB ITCM, 32 KB DTCM, 128-bit SIMD | `coralnpu-readme` | **Confirmed** |
| REF-max78000 (`:30`) | 64 processors in four quadrants of 16; 432 KiB of kernel memory; up to 32 chained layers | `ai8x-synthesis-readme` | **Confirmed** |
| REF-efr32mg24-mvp (`:29`, unpinned) | 5 array controllers; FP16 internal math with INT8 input and output; operator list; CMSIS-NN or reference fallback; blocking driver; no MAC rate or memory size | WebFetch of [Silicon Labs, MVP accelerator](https://docs.silabs.com/machine-learning/2.1.0/aiml-fundamentals/mvp-accelerator) | **Confirmed** |
| REF-vega (`:32`, unpinned) | 10 cores; 1.7 µW cognitive sleep; 32.2 GOPS at 49.4 mW | WebFetch of [arXiv 2110.09101](https://arxiv.org/abs/2110.09101) | **Confirmed.** The abstract also gives 1.3 TOPS/W with hardware acceleration, while the row says TOPS/W `n/a`. That is conservative, not invented |
| MLPerf Tiny features used by BLK-afe (`numerics.md:60`) | 16 kHz, 30 ms window, 20 ms stride, 10 DCT coefficients; Hann STFT with `fft_length=None` (512 points for 480 samples); 40 mel bins from 20 to 4000 Hz; `log(x + 1e-6)` | `mlperf-tiny-kws-util` lines 63-89; `mlperf-tiny-kws-get-dataset` lines 107-122 | **Confirmed** |

No REF number was found wrong or invented.

### b. KPIs re-derived by hand (contract §5.3, DP-02 in `perf/arch.toml:119-171`)

Peak = 16 × 2 × 64 MHz = 2.048 GOPS; compute roof at η_util 0.9 = 1.8432 GOPS; NVM port 0.128 GB/s; η_reg 0.85.

| KPI | Derivation | Hand result | Run (`performance-model.md:20-26`) |
| --- | --- | --- | --- |
| KPI-01, WL-01 latency | Per operator (`perf/model.toml:29-56`): first conv 0.34722 ms, depthwise 0.3125, pointwise 2.2222, pool 0.00434 (compute-bound); the classifier is memory-bound at 0.876 kB ÷ 0.128 GB/s = 0.00684 ms | **2.8931 ms** | 2.893 ✓ |
| KPI-03, WL-01 energy at the supply | 5.3215 M op × 1.6 pJ = 8.514 µJ, plus 27,308 B × 25 pJ = 0.683 µJ, plus 1.5 mW × 2.8931 ms = 4.340 µJ, gives 13.537 µJ core rail; ÷ 0.85 | **15.93 µJ** | 0.01593 mJ ✓ |
| KPI-02, WL-04 latency | Memory-bound: 0.136776 ÷ 0.128 + 0.142464 ÷ 0.128 | **2.1816 ms** | 2.182 ✓ |
| KPI-04, WL-04 energy at the supply | (0.8454 + 6.981 + 3.272) µJ ÷ 0.85 | **13.06 µJ** | 0.01306 ✓ |
| KPI-05, boot | SHA 655,360 cycles at 64 MHz = 10.24 ms (the image read, 4.10 ms, overlaps); verify 420,220 at 64 MHz = 6.566 ms; ROM 128,000 at 32 MHz = 4 ms | **20.81 ms** | 20.81 ✓ |
| KPI-06, CCM | 35 × 56 cycles at 64 MHz (30.625 µs) + 2,000 at 32 MHz (62.5 µs) | **10,738 packets/s**, margin 34.75 % | 10,740 ✓ |
| KPI-07, ECDH | 670,089 cycles at 64 MHz + 16,000 at 32 MHz | **10.97 ms** | 10.97 ✓ |
| WL-07 listening current (`performance-model.md:36-45`) | 159.3 + 17.6 + 72 + 51.8 + 55 + 2.7 + 10 = 368.4 µW, ÷ 3.0 V | **122.8 µA** | 122.8 ✓ |

- **Workload shapes.** The DS-CNN and autoencoder shapes recompute: 2,656,768 MACs, 22,016 weights plus 588 channels × 9 bytes = 27,308 B, 264,192 + 1,672 × 9 = 279,240 B (`workload-analysis.md:81-83`). The CCM block count of 35 matches SP 800-38C for one header byte and a 251-byte payload.
- **Utilisation 0.9** (`design-space.md:88`).
  - The 4,501 passes and 12,496 overhead cycles recompute, giving 166,548 ÷ 179,044 = 0.930.
  - The derivation leaves out the load of each 2,000-byte depthwise activation tile into the 2 KB buffer region: 16 group-layers, with no second tile to double-buffer.
  - It also ignores that act_m has one outstanding OBI transaction with no response-to-request path (`microarch-spec.md:245`), which caps a master at one word every two cycles.
  - With those included, utilisation is 0.85 to 0.89. That is immaterial to the verdicts (KPI-01 margin about 70 %) but slightly optimistic.
- **Listening current at other operating points.** The SRS fixes every current and energy at 3.0 V and 25 °C (`srs.md:246`, A26), so leakage at 25 °C is the specified operating point. REQ-PWR-012 also asks for all specifications from 1.7 to 3.6 V (`srs.md:75`). The reviewer's corners, which the document does not show:
  - Buck at 1.7 V: about 188 µA.
  - Linear regulator: about 234 µA at 1.7 V and 249 µA at 3.6 V (core-rail terms ÷ 1.1 V, plus the PDM pin at C·V·f).
  - REQ-PWR-003 therefore holds at every corner, at 17 % margin in the worst case.
  - `performance-model.md:53` claims the inductor is only "a recommendation". That was shown for KPI-03 and KPI-04, not for WL-07, but it holds.

### c. Selection matrix recomputed (`architecture-selection.md:26-35`)

- **Totals.** Weights sum to 1.00. CAND-01 = 1.8 + 1.2 + 0.9 + 1.2 + 1.2 + 0.6 + 0.7 + 0.45 = **8.05**. CAND-02 = **7.60**, CAND-03 = **6.90**, CAND-04 = **5.65**. All equal `:43-46`.
- **Weight test.** All three shifted-weight cases of [A4] (`:76`) recompute exactly; for example security 0.15 with ML latency 0.20 gives 8.00, 7.55, 7.00 and 5.85.
- **Scoring rule.** The modelled scores follow the stated rule [A5] (`:77`) cell by cell:
  - ML latency: 9 for DP-04, 8 for DP-02 and DP-03, and 7 for DP-01 at 12.7 %.
  - Area: 6 for under 10 % headroom, 5 for CAND-03 on an assumption.
- **Area scores are circular.** Every point shares `area_fixed_mm2` = 4.056, back-derived from the S5 block budget (`design-space.md:84`). The area criterion therefore separates candidates only by their small engine deltas.

### d. Crypto golden functions against vectors the project does not use, and one NN operator at production size

| Check | Result |
| --- | --- |
| SP 800-38A F.1.1, F.1.2, F.1.5, F.1.6 (ECB, AES-128 and AES-256, encryption and decryption, 4 blocks each) | 16/16 match |
| GCM test cases 13, 14, 15, 16 (AES-256) and decryption of 16 | 5/5 match |
| SP 800-38C example 3 (12-byte nonce, 20-byte AAD, 8-byte tag) | match |
| SP 800-38C example 4 (64 KiB AAD, 14-byte tag) | **refused**: "associated data of 2\*\*16 - 2\*\*8 bytes or more is not supported" (`model/npu_golden/ccm.py:31`). The limit is documented only in the code docstring (`:11`), not in `numerics.md` or `isa.md` |
| SHA-256: empty string, the 448-bit two-block message, one million "a"; 11 random lengths against `hashlib` | 14/14 match |
| HMAC-SHA-256: RFC 4231 test cases 1, 2 and 6 (131-byte key); 11 random cases against `hmac` | 14/14 match |
| RFC 6979 A.2.5, P-256 and SHA-256, message "test": public key, signature with the given k, verification, and rejection of s + 1 | 4/4 match |
| OpenSSL (`cryptography`): 6 ECDH agreements, 6 ECDSA verifications of OpenSSL signatures, 6 golden signatures verified by OpenSSL, 40 CCM (13-byte nonce, tags of 4, 8 and 16 bytes), 40 AES-256-GCM, 40 CBC, a 128-bit CTR wrap; ECDH with an off-curve point refused | all match |
| `conv.conv2d_i8` at production size (49 × 10 × 1, 10 × 4 × 1 × 64, stride 2, SAME) against numpy with TensorFlow's asymmetric SAME padding (4/5 rows, 1/1 columns) | bit-exact |
| `depthwise_conv_i8` (25 × 5 × 64, 3 × 3) and `pointwise_layer_i8` (125 × 64 × 64, independent gemmlowp double rounding) against numpy | both bit-exact |
| **Zero points.** A depthwise layer with TFLite's arithmetic for a post-ReLU tensor (input and output zero point −128; padded taps skipped) against what SIM-1 can express: no zero point, the input offset folded into the bias, ReLU at 0 (`numerics.md:11`, `conv.py:155-158`) | 72 of 8,000 outputs equal. Even with an output zero point added in software, 56 of 125 positions differ, all on the padded border |

The golden model is correct at production size and against external vectors. The last row is blocking item B1: the hardware it defines cannot reproduce TFLite's INT8 arithmetic for asymmetric activations.

### e. Consistency of Listening, power states, partition, ports, registers, clocks, domains and UPF, including the wake path and the key wrap

- **Listening.** S3 Listening is "Application core off; NPU running WL-01 10 times per second from the PDM front end; 16 KB retained; RTC on" (`power-states.md:16`). The Listening functions sit on blocks that are powered in Listening:
  - The partition (`architecture-spec.md:92-103`) puts them on BLK-afe and BLK-npu (PD_NPU), BLK-nvm and BLK-sys-bus (PD_SYS), BLK-sram (PD_SRAM), BLK-aon (PD_AON) and BLK-io (PD_IO).
  - Each of those domains lists Listening (`power-intent.md:15-20`), and `top.upf:41-48` agrees.
  - PD_CORE and PD_SEC are off with clamp-0 isolation (`top.upf:66-69,86-89`).
- **Wake path.** The port chain matches, and the Path table (`power-intent.md:38`) passes `upf_draft.py --check`:
  - BLK-afe.feat_rdy_o to BLK-npu.feat_rdy_i, then BLK-npu.kws_wake_o to BLK-aon.npu_wake_i (`microarch-spec.md`, port rows).
  - The wake sets an asynchronous latch, which reaches the sequencer through two flops on clk_sys (`clock-reset.md:84`).
- **Wake registers and clock.** `WAKE_EN.NPU`, `STATE_REQ`, `LISTEN_*` and `DET_*` exist (`register-map.md:40-47,159,165`). clk_sys stays on from the RC oscillator in Listening (`clock-reset.md:24`).
- **Listening exit.** 2 + 31 + 8 = 41 µs of the 45 µs available (`block-budget.md:113-118`). All of it is consistent.
- **Listening SRAM.** All seven non-retained banks stay powered in Listening (PD_SRAM on), not only the 16 KB that S3 names. That is consistent with the 20 KB of activations and with the 128 KB leakage term in the derivation (`performance-model.md:78`).
- **Secure key wrap, consistent parts.**
  - MBX.SUSPEND wraps the session keys with AES-GCM into the retained bank; the counter, blob address and warm flag live in the secure always-on registers (`ADR-0012:16`, `microarch-spec.md:217`, `register-map.md:178-181`).
  - The key-wrapping key comes from OTP slot 2 through the key sideload, never over a bus (`microarch-spec.md:215`).
  - `boot_ok` stays sticky in PD_AON, so the application core does not wait (`clock-reset.md:44`).
- **Secure key wrap, inconsistencies.**
  - The GCM IV is specified nowhere, although the key-wrapping key is a fixed long-term OTP key. `SEC_CNT` resets to 0 and `SEC_WARM` "cleared by power-on reset" (`register-map.md:178-180`). If S6 derives the IV from that counter, IVs repeat after every power-on reset under the same key, which is GCM nonce reuse. VP-059 (`verification-plan.md:79`) does not test nonce uniqueness.
  - `isa.md:48` says the wrap uses "a device key", while ADR-0012 says the key-wrapping key.
- **Other consistency findings.**
  - `PWR_EN` and `PWR_ISO` (`register-map.md:156-157`) sit on BLK-aon's application-side APB segment (`cfg_s`), so the application domain can power PD_SEC down or drop its isolation directly, bypassing MBX.SUSPEND and the sequencer.
  - The sleep-exit tree (`block-budget.md:128`: PMU ramp 15 µs, RC restart 10 µs, context restore 6 µs) does not include NVM power-up and read-ready, although PD_SYS (with BLK-nvm) is off in Sleep and the core resumes from NVM. Headroom is 5 µs.
  - `top.upf:63` retains all of PD_SRAM with a domain-wide `set_retention`, which `power-intent.md:48` defers to S6.
  - The watchdog is paused in Listening (`microarch-spec.md:67`), so a hung listen sequencer has no recovery.

### f. Optimistic, back-derived or unsourced numbers

| Number | Where | Judgement |
| --- | --- | --- |
| Production die 4.818 mm² at 92.28 % blended utilisation: macros "at 97 % with their halos", logic at 75 % | `pd-plan.md:23-24,33,50` | **Optimistic and unsourced** ("typical planning values"). The 97 % applies to the radio and the pad ring too. At a 90 % macro density the die is 5.11 mm², over the 5.0 mm² cap; at 85 % blended, 5.23 mm². The density sensitivity (`:34`) varies only the logic. Blocking item B2 |
| S4 area constants | `design-space.md:62,84` | **Back-derived.** `area_fixed_mm2` = the S5 block budget (4.446) minus the engines, so DP-02 equals the budget by construction (`block-budget.md:51`). This is agreement, not independent evidence |
| Regulator efficiency 0.85 | `design-space.md:91` | Assumed without a source ("Low confidence"), but bounded by recorded linear-regulator runs: KPI-04 keeps 19.29 % at 3.6 V (RUN-ec2ec4d7ec). Acceptable |
| 1.6 pJ/op, 25 pJ/B NVM, 1.5 mW static | `design-space.md:85-87` | Low-confidence 40 nm estimates. At the recorded pessimistic set KPI-03 fails by 1.877 % (RUN-4e03c9f147); RISK-017 is open. Honest |
| Utilisation 0.9 | `design-space.md:88` | Slightly optimistic (spot check b) |
| Listening: RC oscillator 40 µA, PDM pin load 10 pF, front end 15 µW, leakage 47 µW | `performance-model.md:75-78` | Unsourced estimates at the specified 3.0 V and 25 °C point. The total has 59 % margin |
| Retention tree 2.7 of 2.7 µW, 0 headroom | `block-budget.md:138` | The brown-out and glitch detectors run in Sleep (`power-intent.md:41`), but no leaf budgets them |
| Big-number engine 0.124 mm², SHA-2 0.021, TRNG 0.014 | `block-budget.md:199` | "estimates without a pinned source". Plausible |
| IO ring 0.40 mm² (S3 leaf, frozen) | `ppa-budget.md:78` | Reviewer judgement: low for about 40 pads on a 2.2 mm die. Not re-opened, since S3 is frozen |

## Competitiveness

S2 figures are from `docs/product-research/competition/benchmarks.md:31-49` and the scorecard (`scorecard.md:115-124`). SIM-1 figures are modelled at DP-02 (RUN-d7dfb43097) on Low-confidence 40 nm constants.

| Metric | SIM-1 (model) | S2 and state of the art | Reading |
| --- | --- | --- | --- |
| Keyword spotting latency (MLPerf Tiny DS-CNN) | 2.893 ms | NDP120 1.80 ms (BM-05); a Cortex-M7 MCU 19.50 ms (BM-07) | 1.6× the dedicated part, 6.7× faster than an MCU without an NPU |
| Keyword spotting energy | 15.93 µJ at the supply; 61.13 µJ at the pessimistic corner | NDP120 49.59 µJ at 1.1 V (BM-06); MAX78000 251 µJ for a 12-class co-designed model (REF-max78000) | A lead if the constants hold. Not a published measurement |
| Anomaly detection | 2.182 ms, 13.06 µJ | EFR32MG24 5 ms and 45 µJ (BM-01, BM-02, Low) | 2.3× faster and 3.4× less energy than the parity target |
| Always-on listening | 122.8 µA (368 µW) at 3.0 V, core-free | Vega: 1.7 µW cognitive sleep ([arXiv 2110.09101](https://arxiv.org/abs/2110.09101)); CEA-Leti, ISSCC 2024: 988 nW time-domain feature extraction, 91 % on 10 words, 65 nm ([press release](https://cea.fr/cea-tech/leti/english/Pages/What's-On/Press%20release/ISSCC-2024-Presentation-Reports-Accurate-Speech-Recognition--At-Power-Consumption-Below-One-Microwatt.aspx)) | Meets its 300 µA target with margin, but two to three orders above research always-on KWS. Fixed costs dominate: the PDM clock pin (72 µW), the 64 MHz RC oscillator (51.8 µW) and leakage with all 128 KB SRAM powered (55 µW). The inferences are 43 % |
| ML engine | 16 INT8 MACs/clock, 2.048 GOPS | Balletto B1 Ethos-U55 with 128 MACs/clock; nRF54LM20B Axon at 128 MHz; Coral NPU 256 MACs/cycle | MVP scale by REQ-PERF-003. Its distinctive feature, a core-free listening loop with a hardware MFCC front end, is something none of the S2 MCUs documents (`sota-survey.md:76`) |
| Security | Separate RV32IMC secure core; first-order masked AES-128/256 (ECB, CBC, CTR, GCM; CCM in firmware); SHA-256 and HMAC; programmable P-256 engine; ECDH 10.97 ms, boot 20.81 ms | EFR32MG24 Secure Vault with DPA countermeasures and PUF; STM32WBA55 DPA-resistant AES and PKA; nRF54L15 side-channel-protected engine (`sota-survey.md:85-91`) | OpenTitan-class isolation and programmability match the best in class. Three gaps against that reference and the market: keys are loaded unshared (`register-map.md:101-108`); GHASH is not masked (`microarch-spec.md:25`); there is no ECC or parity on NVM, OTP or SRAM anywhere in S4 or S5 (the S2 quality bar flags memory ECC as the market norm) |
| Die and cost | 4.446 mm² cell area, 4.818 mm² die estimate, 40 nm, QFN40 | — | Cost parity depends on B2 |

**Verdict on state-of-the-art fit.** For a secure Bluetooth LE and 802.15.4 MCU, the architecture is appropriate:

- The OpenTitan-class subsystem is a sound choice.
- A dedicated NVM weight port is the right lever for the bandwidth-bound anomaly-detection workload (`roofline.md:44`).
- The core-free listening loop answers the S3 state the way the NDP120 and MAX78000 references do (TECH-13 and TECH-14).

It is not yet credible on ML interoperability (B1) or on die area (B2), and its always-on power is MCU-class, not KWS-ASIC-class.

## Rubric

| # | Criterion | Score | Justification |
| --- | --- | --- | --- |
| 1 | State-of-the-art coverage | 4 | 13 REFs across open-source roots of trust and MCUs, research (XpulpNN, Vega, Atomic-AES) and commercial ML engines, including the S2 competitor's own MVP and the KWS baseline (`sota-survey.md:20-32`). 14 techniques; gaps tied to requirements (`:57-69`); 8 of 8 spot-checked REF rows confirmed. Missing: research always-on KWS front ends at µW level, against which TECH-13 should be judged. Nordic's AXONS product-specification chapter exists, and the Axon gap rests on reachability (`:86`). 18 pins carry no publication date |
| 2 | Candidate diversity and selection rigour | 4 | Four organisations that differ in ML organisation, weight path and crypto engines, one design point each in one sweep (`design-space.md:20-25`). Modelled scores follow a written rule [A5] (`architecture-selection.md:77`). Totals and weight tests recompute. Labels are consistent; the ADR names the runner-up's loss (`ADR-0007:54,61`). Limits: three candidates share one 16-MAC engine; the area criterion is circular; security, agility and coverage scores are still judgement |
| 3 | Specification compliance | 3 | All 7 KPIs pass at the specified point with margins of 34.75 % to 73.46 % at the supply plane (`performance-model.md:20-26`); allocation is complete; the listening current holds at every supply corner. But REQ-AREA-002 rests on an optimistic die estimate with the 10 % margin consumed (B2, `pd-plan.md:33`). The accuracy basis of REQ-NUM-002 and REQ-NUM-003, "the same logits as the runtime", does not hold for zero-point models (B1, `numerics.md:58`). REQ-PROC-002's acceptance is still open (ADR-0008 Proposed) |
| 4 | Model fidelity | 4 | Engine version 3 with per-operator time. Crypto engines run at their own clocks with published cycle counts. Energy is supply-referred with η tagged. SRAM traffic is modelled. Recorded corner runs cover both supply ends and a pessimistic set (`design-space.md:47-54`). Utilisation is derived from a cycle schedule. The hand-derived listening current is transparent (`performance-model.md:36-45`). Conditions: utilisation omits tile loads and the OBI limit (0.85 to 0.89); the area constants are back-derived; the constants are Low confidence with no 40 nm data |
| 5 | Numerics and golden-model coverage | 3 | Excellent golden model: 24 functions, production-size vectors, TFLM double rounding exact. It passed 194 of 195 independent known-answer and OpenSSL checks (one documented limit) and was bit-exact against numpy at production size. Every non-GEMM operator has a method and a bound (`numerics.md:22-45`). But the numerics omit activation zero points: ReLU clamps at 0, padding is with zeros, there is no input offset (`numerics.md:11,25`; `conv.py:155-158`). So the central claim that SIM-1 reproduces TFLM's logits and inherits its 91.6 % and 0.86 AUC (`numerics.md:57-58`, `ADR-0011:27`) is unsupported, with 0.01 AUC of margin |
| 6 | ISA, programming model and HW/SW partition | 3 | Complete descriptor and CSR set with listen mode, mailbox and compiler mapping. Fallback rules include "the compiler refuses such a model for listen mode" (`isa.md:74`). The partition matches the power states (`architecture-spec.md:90-125`). But the descriptor and the QPARAM table (`isa.md:27,78-89`) carry no input offset, output zero point or activation range, so TFLite INT8 layers cannot be lowered bit-exactly, and a model needing CPU fallback cannot run in Listening. Word 0's packing is ambiguous: 3 bits for a 1-bit padding flag, 16 bits for two 2-bit strides (`:82`). MBX.SUSPEND names the wrong key and no IV (`:48`) |
| 7 | Micro-architecture completeness | 4 | 65 sub-blocks, 122 ports with every peer named back, 239 registers, 10 clocks, 13 resets, 28 CDC rows, 8 production domains plus a pilot table, UPF clean, 12 budget trees closing. Sign-offs present. Listening and warm-restore sequences described (`microarch-spec.md`, `power-intent.md:26-44`). Conditions: no zero-point registers (B1); unshared AES key words and an unmasked GHASH against REQ-SEC-004's first-order masking; `PWR_EN` and `PWR_ISO` reachable from the application domain; GCM nonce; NVM wake missing from the sleep-exit tree; no memory ECC |
| 8 | Verification, DFT and physical-design plans | 4 | 64 VP rows with golden-based benches, formal properties for every crossing and the security boundary, power-aware simulation, an end-to-end core-off Listening loop (VP-058), warm restore (VP-059) and analysis rows for every Analysis `Must` (`verification-plan.md:21-84`). The DFT plan covers secure scan, MBIST and pilot scan on shared pins (`dft-plan.md:12-28`). The pilot PD fits at 87 % with scan (`pd-plan.md:30`). Conditions: the production die rests on unsourced densities (counted in criterion 3); production `Test` REQs close by analysis (stated); VP-059 lacks a nonce-uniqueness goal; VP-007 and VP-008 depend on B1 |
| | **Total** | **29 / 40** | |

## Checklist G3

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G3-A1 to G3-A19 | automated | pass (19/19) | `npu-gate check G3` | Warning: 6 REF rows rest on unpinned URLs |
| G3-H1 State of the art covered | required | pass | `sota-survey.md:20-32,80-91` | The S2 competitor whose figures set the targets is now a REF row, and the KWS baseline and autonomous-wake designs are surveyed. Advisory: research always-on KWS ICs are absent; the Axon gap rests on reachability, and an AXONS product-spec chapter exists |
| G3-H2 Sources pinned and dated | required | pass | `sota-survey.md:95-125`; `npu-source check` | 19 pins green; 6 key REFs on stable URLs, two verified on the web here. Advisory: 18 pins record no `published` date and S4 has no `stage_as_of`. [A1] (`:123`) argues the designs predate `as_of`; record the dates or the S4 as-of date (user decision) |
| G3-H3 Candidates genuinely different | required | pass | `architecture-selection.md:17-22`; `design-space.md:20-41`; RUN-66408c2f42 | They differ in ML organisation (vector unit in the core against a command engine), weight path (shared bus, 32-bit and 64-bit ports) and crypto style (masked, programmable, fixed-function, software). All are modelled in one sweep |
| G3-H4 Criteria reflect the SRS priorities | required | pass | `architecture-selection.md:9-13,26-35,71-77` | Every criterion cites REQs; weights follow the catalogue ranking; `Must`-only criteria carry most weight; scores come from runs by rule [A5] or from cited sources; rejections name REQ-SEC-006 and REQ-PERF-004/005/006 plus REQ-SEC-004 |
| G3-H5 Selection ADR | required | pass | `ADR-0007:51-68` | Options A to E, trade-offs, DP-02, why CAND-02 lost (the Listening state and modelled energy), S5 follow-ups, RISK-017, the sweep and the KPI run |
| G3-H6 Dataflow and sizing justified | required | pass | `workload-analysis.md:52-55`; `roofline.md:44-47` | WL-04 is memory-bound and sized by the NVM port; WL-01 is compute-bound with the MACs fixed by REQ-PERF-003; the buffer is sized by the schedule |
| G3-H7 Fits the S3 budget | required | **fail** | `pd-plan.md:23-24,33-34,50`; `block-budget.md:51`; `ADR-0012:15,20`; `ppa-budget.md:69` | Cell area 4.446 mm² fits the 4.5 mm² available, by construction (the model copies the budget). The die estimate of 4.818 mm² consumes the 10 % margin of the S3 root (3.6 % left) and rests on 97 % macro and 75 % logic placement densities with no source. At 90 % macro density the die is 5.11 mm², over the 5.0 mm² cap of REQ-AREA-002. ADR-0012 records the growth, but it is Proposed and does not show that the die fits (B2) |
| G3-H8 Tile fit | required, tile fit | pass | `pd-plan.md:29-31`; `block-budget.md:18` | 34,563 µm² + 3,300 µm² of scan against 43,286 µm² usable (87 %) |
| G3-H9 KPI margins credible | required | pass | `perf/arch.toml:16-26`; `perf/kpis.toml:40-60`; `design-space.md:47-54,69,91`; `performance-model.md:53-54` | Energy is at the supply plane with η 0.85 tagged and bounded by recorded linear-regulator runs at 1.7 and 3.6 V. The clock and MACs equal the frozen spec rows. No contrived KPI is left. Notes: the constants are Low confidence; KPI-03 fails by 1.877 % at the recorded pessimistic set (RISK-017 open); utilisation 0.9 is slightly optimistic |
| G3-H10 Numerics accuracy | required | **fail** | `numerics.md:11,25,57-58`; `ADR-0011:27`; `model/npu_golden/conv.py:155-158`; spot check d | Cited INT8 results now exist (91.6 %, AUC 0.86), and the TFLM rounding is exact. But they are results of TFLite INT8 models with asymmetric activations. SIM-1's NPU has no input offset, no output zero point and a ReLU clamp at 0, and zero padding differs at SAME borders even with bias folding. The reviewer's test matched 72 of 8,000 outputs at zero point −128. No quantisation flow with zero-point-free activations and its accuracy is cited (B1) |
| G3-H11 Golden-model coverage | required | pass | `isa.md:23-56`; `numerics.md:22-45`; `model/vectors/manifest.toml`; RUN-ac1cffa268 | Every data-transforming command and mode has a golden function and vectors at production size (K = 640, 125 × 64 × 64, 25 × 5 × 64, 49 × 10 × 1 with stride 2). Known answers come first; 122 tests pass; there is no probability output. Advisory: the CCM 64 KiB AAD limit is undocumented outside the code |
| G3-H12 ISA reviewed against compiler needs | required | **fail** | `isa.md:27,60-74,78-91` | Every workload operator maps to commands and fallbacks are named. But the descriptor and QPARAM table cannot carry the zero points and activation range that TFLite INT8 layers need, and the compiler would have to refuse those layers for listen mode (`:74`). The word-0 bit layout (`:82`) is ambiguous (B1) |
| G3-H13 Accountable sign-off | required | pass | `ADR-0007:3-5`; `ADR-0010:3-5` | The chief architect is a dated decider; the ADRs are Proposed for the product owner |
| G3-H14 Change control configured | required | pass | `config/gates.toml:185` | `architecture/**`, `perf/**`, `model/**`. The user's acceptance is asked by the main session |
| G3-H15 Evidence tags | required | pass | `npu-trace evidence`; `npu-perf check` | 0 untagged lines; every cited run fresh |
| G3-H16 Risks updated | advisory | pass | `docs/program/risk-register.md:42-50` | RISK-017 to RISK-025 cover model, area, crypto timing, front-end fidelity, warm restore and radio IP |
| G3-H17 Security allocation | advisory | pass | `npu-trace allocation`; `architecture-spec.md:55-57` | Every REQ-SEC- has a block |
| G3-H18 Safety mechanisms | required, automotive | n/a | `npu-state show --json` | automotive off |
| G3-H19 Partition consistent with the power states | required | pass | `architecture-spec.md:92-125`; `power-intent.md:15-22,30-31`; `isa.md:74` | Every Listening function is on a block powered in Listening; the core and secure domain are off. CPU fallbacks are confined to Run, and listen mode refuses models that need them. Note: under B1 a standard TFLite model may need such a fallback |

**G3 verdict: fail.** All 19 automated checks pass. Three required items fail: G3-H7, G3-H10 and G3-H12.

## Checklist G4

Pre-review: G4 cannot be recorded before G3 passes.

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G4-A1 to G4-A14 | automated | pass (14/14) | `npu-gate check G4` | G3-open warning |
| G4-H1 Features final | required | pass (conditions) | `microarch-spec.md:14-82`; `ADR-0012:16` | Sub-blocks implement the architecture spec and ADR-0010 and ADR-0012; nothing is left optional. Conditions: specify the key wrap's GCM IV (unique under the fixed OTP key across power-on resets) and correct the key name in `isa.md:48`. Advisory: no ECC or parity on NVM, OTP or SRAM |
| G4-H2 Ports frozen | required | pass | `microarch-spec.md:81-209,230-235` | Every port's peer is named back, including the wake inputs, the interrupt concatenation, the radio DMA and the NVM weight port. Sign-offs by rtl-designer, chief-architect and compiler-engineer (ports) are dated 2026-12-17, by role agents, "to be confirmed by the product owner". Note: one outstanding OBI transaction per master (`:245`) halves the bus rate assumed in `architecture-spec.md:129` |
| G4-H3 Registers reviewed for firmware | required | **fail** | `register-map.md:29-47,101-108,156-157,267`; `isa.md:27` | Compiler-engineer sign-off present; `regmap.py --check` clean; the RDL does not drift (not compiled: no PeakRDL). But firmware cannot program activation zero points or ranges: no NPU register, descriptor field or QPARAM entry holds them (B1). Conditions: AES key words are a single share (`:101-108`); `PWR_EN` and `PWR_ISO` are writable from the application domain (`:156-157`) |
| G4-H4 Clock, reset and CDC strategy | required | pass | `clock-reset.md:11-78` | Synchronizers fit their signals. The `other` rows are synchronous integer ratios timed by STA; asynchronous pins have their own synchronizers; resets and release order are stated. Note: the debug enable is synchronised to clk_sys only, not into the clk_tck transport |
| G4-H5 Power intent matches the power states | required | pass (conditions) | `power-intent.md:13-44`; `top.upf:40-90`; `block-budget.md:117-128`; `upf_draft.py --check` | The domains implement Run to Off; the Listening exit budget closes at 41 of 45 µs; `upf_draft.py --check` and `npu-lint` are clean. Conditions: add the NVM's power-up to the sleep-exit tree, which has 5 µs headroom; narrow the domain-wide `set_retention` to the 16 KB bank; restrict `PWR_*` to the sequencer or the secure side |
| G4-H6 Block budgets close | required | pass (condition) | `block-budget.md:157-186` | Every tree passes `budget_rollup.py`; the roots tie to S3; area agrees with DP-02 (by construction). Condition: the S3 area root is a die area, and the die-level fit is B2. The retention tree has 0 headroom with the brown-out and glitch detectors unbudgeted |
| G4-H7 Verification plan covers the design | required | pass | `verification-plan.md:21-84`; `npu-trace allocation` | Every block and `Must` REQ is covered with a sensible method, a measurable goal and a stage. Notes: production `Test` REQs close by analysis (stated, because the production die is not built); VP-059 should add IV uniqueness; VP-007 and VP-008 will fail or need a symmetric-activation model until B1 is resolved |
| G4-H8 DFT plan fits the pilot | required | pass | `dft-plan.md:7-28` | Pilot scan on three shared pins, ≥ 99 % stuck-at, and the reason for no pilot JTAG; production TAP, scan, MBIST, secure scan |
| G4-H9 PD plan fits the tile | required, tile fit | pass | `pd-plan.md:13-31` | 87 % of the usable area; 8/8/8 pins at 25 MHz. RISK-025 tracks routability with 704 flops |
| G4-H10 Change control configured | required | pass | `config/gates.toml:221` | `docs/architecture-and-plan/**`, `constraints/upf/**`; `rtl/regs/**` is not frozen (HD-R2-5) |
| G4-H11 Evidence tags | required | pass | `npu-trace evidence` | 0 untagged lines under `micro-architecture/` |
| G4-H12 Risks updated | advisory | pass | `risk-register.md:44-50` | RISK-018 and RISK-021 to RISK-025 |
| G4-H13 Safety in the micro-architecture | required, automotive | n/a | `npu-state show --json` | automotive off |

**G4 verdict: fail (pre-review).** All 14 automated checks pass. One required item fails, G4-H3. G4-H1, H5 and H6 pass with conditions.

## Blocking items

**B1. Activation zero points.** G3-H10 and G3-H12 fail, and G4-H3 fails through them.

- SIM-1's NPU defines INT8 activations with no zero point:
  - QPARAM holds bias, multiplier and shift only (`isa.md:27`).
  - The descriptor has no offset field (`:78-89`), and no NPU register holds one (`register-map.md:29-47`).
  - ReLU clamps at 0 and padding is with zeros (`numerics.md:11,25`; `conv.py:155-158`).
- The requirements' accuracy and bit-exactness argument rests on TFLite INT8 models, whose activations are asymmetric (`numerics.md:57-58`, `ADR-0011:27`).
- Fix, choice 1: add an input offset (applied before the MAC and used as the padding value), an output zero point and an activation range to QPARAM or the descriptor, the golden functions, vectors and registers.
- Fix, choice 2: record in an ADR a quantisation flow with zero-point-free activations, and cite or measure the accuracy of WL-01 and WL-04 with it. That flow must work for listen mode, which cannot fall back to a core.

**B2. Die fit with margin.** G3-H7 fails.

- The 4.818 mm² die rests on unsourced 97 % macro (radio and pad ring included) and 75 % logic densities, and it consumes the S3 10 % margin.
- At 90 % macro density the die exceeds the 5.0 mm² cap of REQ-AREA-002.
- Fix: a block-level floorplan estimate with sourced densities (macro halos, radio isolation, power grid, routing channels), showing the die at or under the cap. Otherwise, area cuts or an ECO, and an accepted ADR for the margin.

**G4 conditions**, to resolve with or before the B1 fix:

- **(i) Key-wrap IV.** Specify the GCM IV of MBX.SUSPEND so that it is unique under the fixed OTP key across power-on resets (for example a TRNG nonce stored in the blob). Fix the key name in `isa.md:48`. Add IV uniqueness to VP-059.
- **(ii) Key shares and GHASH.** Load AES keys in two shares and mask GHASH, or state why first-order masking (REQ-SEC-004) holds without them.
- **(iii) Power-control access.** Make `PWR_EN` and `PWR_ISO` sequencer-only or secure-only.
- **(iv) NVM power-up.** Add it to the sleep-exit tree.
- **(v) Bank retention.** Narrow the UPF retention to the 16 KB bank.

## Since round 1

Round 1 (`evals/reports/phase2/architecture-review/secure-iot-mcu.md`, 23/40) and the first review (`evals/reports/phase2/review-secure-iot-mcu.md`) were read after the verdicts above.

**Fixed (verified against the evidence):**

- **G3-H19 and G3-H12, the Listening loop.**
  - BLK-afe has a hardware MFCC; the NPU has a listen sequencer, AVGPOOL and DETECT.
  - The partition gained a States column, and the power intent puts BLK-afe in PD_NPU.
  - WL-07 was re-derived at the supply.
  - Consistent end to end (spot check e).
- **G3-H9, the energy plane.**
  - `plane = "supply"` with η 0.85, and the linear-regulator corners are recorded.
  - KPI-08 and KPI-09 are retired; utilisation is derived, not the placeholder.
  - SRAM traffic is in the energy per operation; the sensitivity runs are recorded.
- **G3-H11, golden coverage.**
  - conv2d, AES CBC, CTR and GCM, CCM decrypt, ECDSA sign, pooling, keyword decision, decimation, MFCC and TRNG are covered.
  - Vectors are at production size, with external known answers first.
  - Independently confirmed (spot check d).
- **G3-H10, in part.** The rounding is now TFLM's default double rounding, verified bit-exact in an independent re-implementation, and INT8 accuracies are cited. Not fixed: see B1, which round 1 did not raise.
- **G3-H1, survey depth.** REF-efr32mg24-mvp from Silicon Labs' page (confirmed), plus REF-max78000, REF-syntiant-ndp120 and REF-vega.
- **Round-1 G3 conditions.**
  - The candidate-to-DP labels are consistent.
  - CAND-03's crypto score follows the rule.
  - ADR-0007's false sentence is gone.
  - Ethos-U55 confidence is Low.
  - REQ-SEC-010 and REQ-SEC-011 have blocks; REQ-PROC-003 is carried (VP-057).
- **G4 blockers.**
  - Ports: peers and sign-offs.
  - Registers: NVM, OTP programming, watchdog, timers, interrupt controller, peripheral interrupts, AES key words, GCM length and tag.
  - Features: timers, watchdog and GHASH sub-blocks.
  - Budgets: energy, listening, latency and radio trees; ADR-0012 for the secure-area growth.
  - VP: VP-055 to VP-064, ECDSA sign in VP-014.
  - Power intent: warm restore, so PD_SEC no longer cold-boots on every wake.
  - `ret_i` no longer crosses multi-bit through two flops. S5 risks were added. The evidence files no longer cite `quality/`.

**Not fixed or still open:**

- REQ-PROC-002's acceptance (ADR-0008 Proposed, no quotes).
- No publication dates on the pins.
- Six REF rows unpinned (proxy).
- The RDL is not compiled.
- ADR-0007 and ADR-0010 to ADR-0012 are still Proposed; the sign-offs are by role agents and await the product owner.

**New in this round:**

- B1 (zero points) and B2 (die density).
- The key-wrap IV and the key-name mismatch.
- Unshared AES keys and the unmasked GHASH.
- Application-side `PWR_*`.
- NVM wake missing from the sleep-exit tree.
- The utilisation derivation omits tile loads and the OBI limit.
- The CCM AAD limit is undocumented.

**Author claims the evidence does not support** (`quality/phase2-findings.md`, "Round 2 rework"):

- "G3-H10 … Closed". The rounding is fixed, but bit-exactness with the reference runtime fails for asymmetric activations (B1).
- "G3-H12 … descriptor layout fixed … Closed". It has no zero-point fields, and word 0 is ambiguous.
- "G3-H7 / G4-H6 Area agreement … Closed". The agreement is by construction: S4's fixed area is the S5 budget minus the engines. The 3.6 % die headroom rests on unsourced densities (B2).
- "utilisation derived (0.9)". The derivation gives 0.930 but omits depthwise tile loads and the bus-protocol limit; 0.85 to 0.89 by the reviewer's count. Immaterial to the verdicts.
- "G4-H5 Power intent … Closed". Conditions (i), (iii), (iv) and (v) remain.
- `quality/quality-score.md`: "94.1 / 100 (datasheet-grade)" and a reviewer rubric of 4.26 / 5. Not consistent with two G3 blocking items.
- `performance-model.md:53`: the inductor is only a recommendation. Shown for KPI-03 and KPI-04, not for WL-07. It holds there too, by the reviewer's corner calculation (spot check b).

## Harness defects noticed

These are plugin problems, separate from the project's defects.

- **HD-R2-1. The golden template is not TFLM-exact and has no input offset.**
  - `skills/python-golden-model/templates/model/npu_golden/quant.py:196` still rescales with one rounding, ties away from zero, which matches neither TFLM build (the defect this project fixed in ADR-0011).
  - The template GEMM has no input offset either.
  - Every new project inherits both, and no G3 check or checklist item asks whether the programming model carries the quantisation parameters (zero points, offsets, activation range) its numerics claim. `isa_numerics_mapped` maps op names only. B1 passed every automated check.
- **HD-R2-2. Stray bytecode in the plugin.** `skills/python-golden-model/templates/model/npu_golden/__pycache__/` holds `.pyc` files for CPython 3.11 and 3.13, dated 2026-12-16 and 2026-12-17 (before this review). They would ship with the plugin and could be copied into projects.
- **HD-R2-3. No judgement item for the production die.**
  - G4-H9 is tile-only.
  - G4-H6 compares cell area with a root that is a die area.
  - `pd_plan_valid` accepts any utilisation up to 100 % with a tag as its only basis (92.28 % passed).
  - Needed: a checklist item (or a bound in the check) that asks for sourced macro and logic densities, and that compares the die, not cell area, with the S3 root and its margin.
- **HD-R2-4. The UPF draft is too thin for simulation.** `upf_draft.py` writes the power states as comments only (`top.upf:40-48`, no `add_power_state` or state table). It can express retention only domain-wide (`top.upf:63`), so a retained SRAM bank inside a switched domain cannot be drafted, and power-aware simulation (VP plans) cannot use the generated file as is.
- **HD-R2-5. `rtl/regs/**` is still not frozen at G4** (`config/gates.toml:221`; round-1 HD-10).
- **HD-R2-6. Retired IDs warn as dangling.** `npu-trace validate` reports the retired KPI-08 and KPI-09 as `dangling-reference` (`performance-model.md:14,88`), although the project rules say to retire IDs in prose (the authors' R2-07, not addressed).
- **HD-R2-7. `npu-lint` passes RDL silently without a compiler.** On RDL without PeakRDL it reports "0 problems" and `--json` shows `"skipped": []`. The SystemRDL compile that G4-H3 asks for is skipped silently; the output should say "linted, not compiled".
- **HD-R2-8. Pins have no publication dates.** Raw repository pins record no publication date, so 18 of 19 sources stay "accessed after as_of" while `sota_survey_valid` checks only the Year column (the authors' R2-09; round-1 HD-10).
- **HD-R2-9. Duty-cycled states cannot be modelled.** The engine has one static power per point, so the listening current, the defining number of an always-on product, is derived by hand outside any run, and no check re-derives it (the authors' R2-01).
- **HD-R2-10. Competitor coverage is still a wording test** (round-1 HD-9). A gap justified by "could not be reached from this environment" passes, although the vendor's product specification has an AXONS chapter.
