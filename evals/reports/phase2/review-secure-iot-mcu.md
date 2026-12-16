# Independent gate review: secure-iot-mcu, G3 and G4

- **Date:** 2026-12-16
- **Reviewer:** independent gate-reviewer (fresh context)
- **Project:** `examples/secure-iot-mcu` (SIM-1, secure wireless IoT MCU with a 16-MAC NPU). Product kind SoC, profile `embedded`, pilot `open-shuttle` on Sky130 TTSKY27a, tile fixed 2x2, automotive off, business model commercial, `as_of` 2026-12-14 (`npu-state show --json`, `CLAUDE.md`).
- **State at review:** stage `S4`, G0 to G2 passed, G3 and G4 open (`npu-state show --json`). S5 documents already exist although G3 is not recorded.
- **Mode:** review (scores only; nothing recorded, approved or committed).
- **Independence:** this review uses the evidence files and read-only command output only. The project's `quality/` folder (the authors' own findings and scores) was not opened. Evidence files that point to it (`perf/model.toml:17-18`, `workload-analysis.md:13`, `performance-model.md:29`) were judged on their own content.

## 1. Automated results

| Command | Result |
| --- | --- |
| `npu-gate check G3 --project-dir examples/secure-iot-mcu` | 17/17 pass (exit 0); `allocation_complete` warns that REQ-SW-004, REQ-PROC-002 and REQ-PROC-003 are not yet carried |
| `npu-gate check G4 --project-dir examples/secure-iot-mcu` | 14/14 pass (exit 0), the same warning. This check passes even though G3 is still open (see harness defect HD-7) |
| `npu-perf check` | RUN-82124d5b61 (kpi), RUN-8c1ebd2bb6 (golden), RUN-92c7ddcbfb (sweep), RUN-c2c058e432 (workload): all `ok`, none stale |
| `npu-source check` | 9 sources present and unchanged |
| `npu-trace allocation` | 76 requirements; no unallocated `Must` hardware requirement; no testable `Must` without a VP row; no block without a VP row; 3 `Must` requirements not carried (REQ-SW-004, REQ-PROC-002, REQ-PROC-003) |
| `npu-trace evidence docs/architecture-and-plan` | 19 files, 106 numeric prose lines, 3 without a tag or trace ID: `allocation.md:86` (generated), `performance-model.md:46` and `:47` (repeat the `[tech]` utilisation 0.5 and the sensitivity value 0.3; justified) |
| `npu-trace validate` | 35 files, 0 errors, 0 warnings |
| `regmap.py --check` | 128 registers, 0 errors, 0 warnings. `--check` does not compare `rtl/regs/*.rdl` with the table, so the reviewer regenerated them into a temporary folder outside the repository: identical to the committed files |
| `upf_draft.py --check` | 9 domains, 0 errors |
| `npu-lint constraints/upf/top.upf` | 0 problems (PeakRDL / `systemrdl` not installed, so the SystemRDL was not compiled) |
| Golden-model tests (`PYTHONPATH=model python3 -m pytest -q -p no:cacheprovider model/tests`, from a temporary working directory) | 73 passed; no `__pycache__` or `.pytest_cache` created under the project |

## 2. G3 checklist (Architecture review)

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G3-A1 `artifacts_exist` | automated | pass | `npu-gate check G3` | 15 artifacts |
| G3-A2 `state_valid` | automated | pass | `npu-gate check G3` | |
| G3-A3 `docs_versioned` | automated | pass | `npu-gate check G3` | 11 documents |
| G3-A4 `sota_survey_valid` | automated | pass | `npu-gate check G3` | 9 references, 3 dataflows, 12 techniques |
| G3-A5 `selection_valid` | automated | pass | `npu-gate check G3` | 4 candidates, CAND-01 at DP-02 |
| G3-A6 `workload_analysis_valid` | automated | pass | `npu-gate check G3` | 21 operator rows |
| G3-A7 `roofline_valid` | automated | pass | `npu-gate check G3` | 12 rows |
| G3-A8 `design_space_valid` | automated | pass | `npu-gate check G3` | 4 points, DP-02 selected |
| G3-A9 `kpis_met` | automated | pass | `npu-gate check G3` | 9 KPIs, margin ≥ 10 % |
| G3-A10 `numerics_valid` | automated | pass | `npu-gate check G3` | 11 rows within bound (RUN-8c1ebd2bb6) |
| G3-A11 `golden_model_verified` | automated | pass | `npu-gate check G3` | |
| G3-A12 `isa_valid` | automated | pass | `npu-gate check G3` | 25 instructions |
| G3-A13 `arch_spec_valid` | automated | pass | `npu-gate check G3` | 16 blocks |
| G3-A14 `perf_runs_intact` | automated | pass | `npu-gate check G3`, `npu-perf check` | 4 runs fresh |
| G3-A15 `allocation_complete` | automated | pass | `npu-gate check G3` | warning: SW-004, PROC-002, PROC-003 not carried |
| G3-A16 `frozen_intact` | automated | pass | `npu-gate check G3` | 26 files hashed |
| G3-A17 `no_placeholders` | automated | pass | `npu-gate check G3` | |
| G3-H1 State of the art covered | required | **fail** | `sota-survey.md:20-28`; `competitors.md:21-24` | The survey covers open RISC-V platforms and roots of trust (the right class of design), but it never mentions the S2 competitors that disclose an architecture: the EFR32MG24 matrix-vector ML accelerator and its crypto set (`competitors.md:22`), the nRF54LM20B Axon NPU and RISC-V coprocessor (`:21`), the STM32WBA55 DPA-resistant AES and PKA (`:23`), and the Balletto B1 Cortex-M0+ security CPU and secure enclave (`:24`, which is the same separate-core pattern as TECH-12). Only Ethos-U55 is covered, as an IP. No gap is named for vendors that disclose nothing. Research covers one paper on ML (XpulpNN) and one on crypto (Atomic-AES). |
| G3-H2 Sources pinned and dated | required | pass | `sota-survey.md:12-14,73-87,91` | 9 of 15 sources are pinned and `npu-source check` is green; the rest are stable URLs (arXiv, IACR ePrint, an institutional PDF, an Arm PDF). Notes: the pinned files were fetched on 2026-12-16, after `as_of`, which `[A1]` (`:91`) admits; the Ethos-U55 peak is a vendor-brief figure at a nominal 1 GHz, so Confidence should be Low rather than Medium (`:25`); the Caliptra row mixes 1.x memory sizes with main-branch cycle counts (`:30`). |
| G3-H3 Candidates genuinely different | required | pass, with a condition | `architecture-selection.md:19-22`; `design-space.md:28,31`; `perf/arch.toml:42,69`; `ADR-0007:19-20` | The four candidates do differ in organisation: a command-driven engine, a vector unit in the core, fixed versus programmable public-key crypto, and a shared bus versus a dedicated weight port. However, the candidate-to-point mapping contradicts itself across files. The selection document and ADR-0007 give DP-01 to CAND-04 and DP-04 to CAND-03, while `design-space.md:28` and `arch.toml:42` label DP-01 "CAND-03", and `design-space.md:31` and `arch.toml:69` call DP-04 a CAND-01 variant. DP-04 is listed under both CAND-01 and CAND-03. The model also cannot tell the candidates apart outside the ML engine: DP-03 models the same speed and power as DP-02 (`design-space.md:30`), and the area of the secure subsystem is in the constant `area_fixed_mm2`. |
| G3-H4 Criteria reflect the SRS priorities | required | pass (notes) | `architecture-selection.md:11,28-35,50-60,72-75` | Every criterion cites `REQ-` IDs. Criteria made only of `Must` requirements carry 0.80 of the weight. The weights come from the catalogue's ranking of success criteria (`:72`), not from the SRS priorities directly. The crypto-agility criterion (0.10) rests on a `Could` requirement (REQ-SEC-012) plus REQ-SW-004. The reviewer's recomputed totals match the document (8.25 / 7.70 / 7.15 / 5.20). Two scores of the runner-up, ML latency 7 and ML energy 6, rest on opinion `[A3]` and contradict the model, which gives DP-03 the same latency and power as DP-02. Rescored with the modelled-equal values (8 and 8), CAND-02 reaches 8.15 against 8.25, so the choice of CAND-01 still holds, but only narrowly, on area and the pilot criterion. A candidate that misses a `Must` (CAND-03 misses REQ-SEC-006) is scored rather than knocked out. |
| G3-H5 Selection ADR | required | pass | `ADR-0007:13-32` | It covers all four candidates and a do-nothing option, the trade-offs, CAND-01 at DP-02, the runner-up's losses (`:18`), consequences for S5 and RISK-017, and cites the selection and RUN-92c7ddcbfb. Status `Proposed`. |
| G3-H6 Dataflow and sizing justified | required | pass (notes) | `roofline.md:44-46`; `design-space.md:31`; `srs.md:242` | WL-04 is bandwidth-bound, so the NVM port is sized from it, and WL-01 is compute-bound with 16 MACs fixed by REQ-PERF-003; both are sound. The 4 KB engine buffer is asserted, not derived (`roofline.md:46,56`). Utilisation 0.5 is the S3 planning value that S3 asked S4 to replace (`srs.md:242`); S4 kept it. |
| G3-H7 Fits the S3 budget | required | pass | `design-space.md:20`; `ADR-0007:25` | DP-02 area is 4.221 mm² against 4.5 available, and peak compute is 2.048 GOPS (RUN-92c7ddcbfb). The 64 MHz crypto clock is recorded in ADR-0007. |
| G3-H8 Tile fit | required (tile fit) | pass | `ADR-0001`; `ppa-budget.md:19-31` | Fixed 2x2 tile: ADR-0001's fit plan gives 34,563 of 43,286 µm². S4 has no Pilot point, so it adds no new estimate on Sky130 constants. |
| G3-H9 KPI margins credible | required | **fail** | `design-space.md:35,48`; `srs.md:21`; `power-intent.md:11,46`; `ppa-budget.md:99`; `performance-model.md:27,29,35`; `perf/kpis.toml` | (1) **Reference plane.** The energy model is a core-rail estimate at about 1.1 V (`design-space.md:48`, `power-intent.md:46`), but the SRS energies and currents are at 3.0 V (`srs.md:21`). No S4 or S5 document states the regulator topology or its efficiency, and the WL-07 current (`performance-model.md:35`) divides core power by 3.0 V as if conversion were lossless. With a linear regulator, KPI-03's 16.72 µJ would be about 45.6 µJ at the battery (reviewer's arithmetic: × 3.0/1.1). (2) The S3 leaf "SRAM activation traffic" of 10 µJ (`ppa-budget.md:99`) has no model term. Together with (1) that leaves about 7 % margin, below the 10 % `kpi_margin_pct`. (3) KPI-09 is a contrived KPI: a latency KPI on the production die, carrying REQ-PERF-011's 10 ms target, is attached to REQ-PERF-007, which is a bit-exactness requirement (`performance-model.md:27`). The authors justify it as forced by G3 (`:29`), but `kpis_met` also accepts a Numerics row (`lib/npu_harness/checks.py:1150-1163`), and `numerics.md:23` already carries REQ-PERF-007. (4) KPI-01 and KPI-05 also carry the inspection requirements PERF-003, PERF-009 and PERF-010. (5) At the documented pessimistic constants the WL-01 energy margin is 0.4 % (`design-space.md:35`); this is disclosed, and RISK-017 is open. |
| G3-H10 Numerics accuracy | required | **fail** | `numerics.md:41-42,55` | No cited quantization result and no measured evaluation. The text cites the MLPerf Tiny quality targets, not a result, and argues equivalence with TFLM arithmetic as `[A3]` "to be confirmed". The golden requantise rounds once (`model/npu_golden/quant.py:194`); the reviewer understands TFLM's reference kernels to round twice by default (not verified in this review). The non-GEMM firmware operators (average pooling, MFCC) have no error bound. |
| G3-H11 Golden-model coverage | required | **fail** | `isa.md:21,29`; `architecture-spec.md:86`; `model/npu_golden/conv.py:6`; `model/vectors/manifest.toml` | The hardware runs NPU.CONV2D (the stride-2 10x4 first layer), but there is no conv2d or im2col golden function: `depthwise_conv_i8` is stride 1 only. AES.CRYPT's hardware CBC, CTR and GCM modes, and GHASH in hardware, have no golden function or vectors; only the block cipher and the firmware CCM are covered. Everything that is covered is exact and verified (section 5e). |
| G3-H12 ISA reviewed against compiler needs | required | **fail** | `isa.md:61`; `architecture-spec.md:84`; `power-states.md:16`; `power-intent.md:31` | The command set is complete for the modelled layers, and the CPU fallback is named: MFCC, average pooling and argmax run on BLK-app-core. That fallback cannot run in the always-on use case, though: the frozen S3 Listening state powers the application core off, yet WL-01 needs MFCC before every inference and argmax after it, 10 times per second. Either the partition or the power state is wrong, and nothing in S4 reconciles them. |
| G3-H13 Accountable sign-off | required | pass | `ADR-0007:3-5`; `architecture-spec.md:5` | The chief architect is decider and owner, with a date. ADR-0007 is `Proposed` pending the product owner at G3. |
| G3-H14 Change control configured | required | pass | `config/gates.toml:183` | `architecture/**`, `perf/**`, `model/**`. The user's acceptance of the freeze is asked by the main session. |
| G3-H15 Evidence tags | required | pass | `npu-trace evidence`; `npu-perf check` | 2 S4 lines without a tag, both repeating tagged values; all runs fresh. |
| G3-H16 Risks updated | advisory | pass | `risk-register.md:42,44-46` | RISK-017 to RISK-020. Note: mitigations due "before G3" are not done or re-planned (RISK-009 `:35`, RISK-013 `:39`, RISK-014 `:43`). |
| G3-H17 Security allocation | advisory | fail (advisory) | `npu-trace allocation` | REQ-SEC-010 (certification) and REQ-SEC-011 (TVLA) have no block, and the architecture spec does not say why. |
| G3-H18 Safety mechanisms | required (automotive) | n/a | `npu-state show --json` | automotive off |

## 3. G4 checklist (Micro-architecture review)

| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G4-A1 `artifacts_exist` | automated | pass | `npu-gate check G4` | 10 artifacts |
| G4-A2 `state_valid` | automated | pass | `npu-gate check G4` | passes with G3 open (HD-7) |
| G4-A3 `docs_versioned` | automated | pass | `npu-gate check G4` | 9 documents |
| G4-A4 `microarch_valid` | automated | pass | `npu-gate check G4` | 45 sub-blocks, 55 ports |
| G4-A5 `regmap_valid` | automated | pass | `npu-gate check G4`; `regmap.py --check` | 128 registers |
| G4-A6 `clocks_valid` | automated | pass | `npu-gate check G4` | 8 clocks, 17 crossings |
| G4-A7 `power_intent_valid` | automated | pass | `npu-gate check G4`; `upf_draft.py --check` | 9 domains |
| G4-A8 `block_budget_valid` | automated | pass | `npu-gate check G4` | 44 rows |
| G4-A9 `verification_planned` | automated | pass | `npu-gate check G4` | 47 items (testable `Must` only; HD-6) |
| G4-A10 `dft_plan_valid` | automated | pass | `npu-gate check G4` | 12 items |
| G4-A11 `pd_plan_valid` | automated | pass | `npu-gate check G4` | die 0.072144 mm² |
| G4-A12 `allocation_complete` | automated | pass | `npu-gate check G4` | same warning as G3 |
| G4-A13 `frozen_intact` | automated | pass | `npu-gate check G4` | vacuous for `perf/**` and `model/**` (G3 not passed) |
| G4-A14 `no_placeholders` | automated | pass | `npu-gate check G4` | |
| G4-H1 Features final | required | **fail** | `architecture-spec.md:57,84`; `microarch-spec.md:40-43`; `clock-reset.md:30`; `register-map.md:157`; `power-intent.md:37` | The architecture spec's BLK-periph "timers" have no sub-block. The watchdog is a reset source with no sub-block and no registers. The secure-domain 2:1 bridge of ADR-0007 is not a sub-block. The MFCC and argmax fallback contradicts PD_CORE being off in Listening (G3-H12). The system memory map (base addresses) and the PD_SRAM retention split are deferred to S6 without an ADR. |
| G4-H2 Ports frozen | required | **fail** | `microarch-spec.md:69-73,90-93,98-101,107,121`; `architecture-spec.md:50,58`; `isa.md:35,37` | The Port table is incomplete. BLK-sys-bus has no slave port for the debug master `dbg_m` and no DMA-request input for `dma_req_o`. BLK-radio lacks the DMA master the architecture spec gives it. BLK-sec-core has no master onto the application SRAM, although MBX.CCM and MBX.VERIFY pass payload and image addresses and the architecture spec mentions a "mailbox DMA", so the secure core cannot fetch a CCM payload. There is no dated sign-off by the RTL designer and the chief architect (`:121` only says "frozen at G4"). |
| G4-H3 Registers reviewed for firmware | required | **fail** | `register-map.md:29,43,66,157`; `isa.md:28,36`; `clock-reset.md:30` | No review by the compiler engineer is recorded. Registers firmware needs are missing: the NVM controller (no BLK-nvm rows, so no program or erase for secure update, REQ-SW-003); software AES and HMAC key words, or any key-slot write path (AES.KEY promises "key slot or key words", and MBX.ECDH writes "into a key slot"); GCM phase and tag control; the watchdog; clock gating and RC trim; application-core reset release; GPIO interrupt configuration. KEY_SLOT is 3 bits in AES_CTRL but 4 bits in MBX_REQ0. On the positive side, `regmap.py --check` is clean, the RDL matches a regeneration, the RW1C causes are consistent, and `npu-lint` is clean (PeakRDL not installed). |
| G4-H4 Clock, reset and CDC strategy | required | pass (notes) | `clock-reset.md:22,39,43-63,67` | Synchronizers fit the signals; the synchronous 2:1 interfaces are justified; the release order is stated. Notes: the 2-bit `ret_i` crosses through 2-flop synchronizers, against the document's own multi-bit rule (`:53` vs `:67`); asynchronous GPIO and UART inputs are not listed. |
| G4-H5 Power intent matches the power states | required | **fail** | `power-states.md:16-17,44`; `power-intent.md:22,31,33,37`; `workload-analysis.md:85`; `constraints/upf/top.upf:60-91` | (1) Listening turns PD_CORE off, but the WL-01 front end and decision need the application core (G3-H12). (2) PD_SEC is off in Listening and Sleep and "reboots from ROM" on power-up, while the Sleep-to-Run exit budget is ≤ 40 µs and the ROM and lifecycle checks alone are estimated at 4 ms, so a wake that needs the secure domain (any encrypted radio event) is not shown to be achievable. (3) "Keys are never retained" and the secure SRAM is zeroed, so link session keys are lost at every sleep, with no wrapped-key or re-keying path described. (4) `power-intent.md:37` says the script writes empty `set_retention` statements; the UPF has comments only. On the positive side, the UPF lint and `upf_draft --check` are clean. |
| G4-H6 Block budgets close | required | pass, with a condition | `block-budget.md:65,92-106` | The roll-up passes for every tree. The production area of 4.381 mm² does not agree with the selected point's modelled 4.221 mm² (KPI-08): the secure domain grew 0.15 mm² above its S3 leaf. That is explained in prose, but it is not recorded in an ADR or reflected in the model. The block budget covers only the Run power tree, not the listening and energy trees. |
| G4-H7 Verification plan covers the design | required | **fail** | `npu-trace allocation`; `verification-plan.md:21-67,72` | Every block has a VP row, and the methods are sensible (golden-vector simulation for datapaths, formal for the security boundary and CDC). But 11 `Must` requirements have no VP row: REQ-PERF-010, REQ-AREA-001 (the fixed-tile cell area), REQ-AREA-002, REQ-MEM-002, REQ-MEM-005 (secure memory), REQ-MEM-006, REQ-MEM-007, REQ-PKG-002, REQ-SW-004, REQ-PROC-002 and REQ-PROC-003. The plan already uses `inspection` rows (VP-040), so these could be added. |
| G4-H8 DFT plan fits the pilot | required | pass | `dft-plan.md:9,16-19,31` | One scan chain over shared pins, ≥ 99 % stuck-at, and a stated reason for no pilot JTAG. Scan adds about 3,300 µm² (38 % of the headroom). |
| G4-H9 PD plan fits the tile | required (tile fit) | pass | `pd-plan.md:13-30` | 0.0379 of 0.0433 mm² usable; 8/8/8 pins at 25 MHz. Notes: `[S5]` cites the harness's tile table as a source (`:39`), and plugin files are guidance, not sources. The S3 flip-flop cross-check already puts the design at about 2.2 tiles' worth before scan (RISK-007). |
| G4-H10 Change control configured | required | pass | `config/gates.toml:219` | `docs/architecture-and-plan/**`, `constraints/upf/**` (not `rtl/regs/**`, HD-8) |
| G4-H11 Evidence tags | required | pass | `npu-trace evidence` | no untagged number under `micro-architecture/` |
| G4-H12 Risks updated | advisory | fail (advisory) | `risk-register.md:5,65` | The register was last revised for S4 (0.5). There are no S5 risks: timing of the masked AES at 64 MHz, the 2:1 crossings, PD_SEC gating and session keys, radio-IP integration, or the pilot flop count with scan. |
| G4-H13 Safety in the micro-architecture | required (automotive) | n/a | `npu-state show --json` | automotive off |

## 4. Verdicts

```text
GATE: G3
MODE: review
VERDICT: fail
AUTOMATED: 17/17 — failing: none
BLOCKING: G3-H1 (S2 competitor architectures not surveyed), G3-H9 (energy KPIs on core rail vs 3.0 V targets with no regulator term; KPI-09 contrived),
          G3-H10 (no cited or measured INT8 accuracy), G3-H11 (no golden for NPU.CONV2D and AES CBC/CTR/GCM),
          G3-H12 (CPU fallback for MFCC/argmax runs on a core that Listening powers off)
CONDITIONS (to fix with the above): G3-H3 candidate-to-DP labels in design-space.md and arch.toml; Ethos-U55 confidence;
          REQ-PROC-002 acceptance ("ADR at G3 with foundry quotes") is unmet (ADR-0008 Proposed) and needs the user's decision
NOTES: Survey, selection arithmetic, ADR, runs and golden crypto are sound; KPIs reproduce by hand. Fail on survey breadth
       (no S2 competitors), energy reference plane, contrived KPI-09, missing accuracy evidence, golden gaps (CONV2D, AES modes)
       and an MFCC/argmax fallback on a core the Listening state turns off.
```

```text
GATE: G4
MODE: review
VERDICT: fail
AUTOMATED: 14/14 — failing: none
PRECONDITION: G3 is open (stage S4); G4 cannot be recorded before G3 passes, and S5 was built on an unfrozen S4
BLOCKING: G4-H1 (features: timers, watchdog, bridge, memory map deferred), G4-H2 (incomplete ports, no secure-core data path,
          no sign-off), G4-H3 (NVM, key, GCM, watchdog, clock registers missing; no firmware review),
          G4-H5 (Listening and PD_SEC wake latency and session keys), G4-H7 (11 Must REQs without a VP row)
CONDITIONS: G4-H6 record the secure-domain area growth (ADR) and carry it into the model at the next S4 ECO; G4-H4 notes
NOTES: Regmap, UPF, DFT and PD checks are clean and the pilot fits the 2x2 tile, but the S5 set is not yet implementable by
       firmware or RTL as written: missing registers and ports, a power intent that conflicts with the Listening state and
       with secure-domain wake, and Must requirements without a verification row.
```

## 5. Spot checks

### a. REF- rows against their sources

| Row | Figures checked | Source read | Result |
| --- | --- | --- | --- |
| REF-opentitan-earlgrey (`sota-survey.md:20`) | AES 12 cycles unmasked, 56 masked, about 136 kGE masked; SHA-2 80 cycles per block; OTBN P-256 scalar multiplication 670,089 cycles, verify 420,220 | `npu-source find` on `opentitan-aes` (lines 20, 57, 69), `opentitan-hmac` (line 181, "it takes 80 cycles to complete a block", SHA-2 256), `opentitan-otbn` table (lines 79-81) | **confirmed**. The source labels the 420,220 row "ECDH-P256 verify", but its test target is `p256_ecdsa_verify_test`, so the survey reads it correctly |
| REF-ibex-small (`:21`) | RV32IMC, 3-cycle multiplier, 2.47 CoreMark/MHz, 26.60 kGE (Yosys) | `ibex-readme.txt:35-39` | **confirmed** |
| REF-caliptra (`:23`) | SHA-256 1 KiB in 1163 cycles; ECC verify 960,404 cycles | `caliptra-hw-spec.txt:1185` (SHA256 section, pure hardware), `:1895` (ECC, @ 400 MHz) | **confirmed** (main-branch figures; the memory sizes are from the 1.x web page) |
| REF-coral-npu (`:24`) | 256 MACs per cycle; int8, int16, FP32, FP16, BF16; 8 KB ITCM, 32 KB DTCM | pinned `coralnpu-readme.txt:27-29`; WebFetch of the datasheet URL ("256 MACs per-cycle", last updated 2026-11-10) | **confirmed** |
| REF-ethos-u55 (`:25`, extra) | 32 to 256 MACs; 64 to 512 GOP/s at 1 GHz; 18 to 50 KB SRAM | WebFetch of the Arm product brief | **confirmed** (a vendor figure at a nominal clock; Confidence should be Low) |

### b. Two KPIs re-derived by hand (contract §5.3 formulas)

DP-02 from `perf/arch.toml`: 16 MACs × 2 × 64 MHz gives peak 2.048 GOPS; at utilisation 0.5 the compute roof is 1.024 GOPS; NVM bandwidth is 0.128 GB/s.

- **KPI-01 and KPI-03 (WL-01).** GOP = 0.00064 + 0.000576 + 0.004096 + 0.000001536 = 0.005313536 and MB = 0.0386 (`perf/model.toml:29-50`). Intensity is 137.7 op/B, so the memory roof is 17.6 GOPS and the workload is compute-bound: time = 0.005313536 / 1.024 = **5.189 ms**. Energy = 5.3135e6 ops × 1.5 pJ (7.970 µJ) + 38,600 B × 25 pJ (0.965 µJ) + 1.5 mW × 5.189 ms (7.784 µJ) = **16.72 µJ**. The run gives 5.189 ms and 0.01672 mJ: **match**.
- **KPI-02 and KPI-04 (WL-04).** GOP 0.000528384, MB 0.264192, intensity 2 op/B, memory roof 0.256 GOPS: time **2.064 ms**. Energy 0.793 + 6.605 + 3.096 = **10.49 µJ**. The run gives 2.064 ms and 0.01049 mJ: **match**.
- **KPI-07 (crypto, WL-10).** (0.01072142 + 0.000512) / 1.024 = 10.97 ms, which is exactly 670,089 cycles / 64 MHz + 0.5 ms. The run returns the time that was typed in.
- **Is modelling crypto as "ops" honest?** It is disclosed (`workload-analysis.md:13`, `[A5]` at `:83`, `roofline.md:13`, RISK-020), so it is not misleading in intent. In practice it is bookkeeping: the hand-computed time is passed through `npu-perf`, so the RUN- ID carries no independent model. The encoding also leaks into other figures:
  - DP-01's point power of 3.666 mW in the sweep comes from the fictitious energy of WL-08 (1.5 pJ times cycle-equivalents). DP-01's highest ML workload is WL-04 at 3.292 mW (RUN-92c7ddcbfb).
  - Crypto latency scales with the NPU utilisation. At the documented sensitivity value of 0.3, KPI-07 would read 18.28 ms, a margin of 8.6 %, below the 10 % gate, although the crypto engine does not depend on it. `design-space.md:35`, "the crypto KPIs ... do not depend on these constants", holds physically but not in the model.

### c. Technology constants (`perf/arch.toml:9-18`, tags at `design-space.md:39-52`)

Every constant carries a tag that resolves, but all are `[A#]` estimates with no 40 nm library, NVM or foundry source (RISK-013, RISK-018); the `node` string is free text. Plausibility, as the reviewer judges it for a 40 nm ULP node:

- 0.7 µm² per GE and 600 GE per INT8 MAC lane: plausible as cell area. The MAC area is negligible against the fixed area.
- 5,000 µm² per KB for a small buffer: plausible, given 3,516 µm² per KB for 128 KB.
- 1.5 pJ per INT8 op, including operand delivery: plausible.
- 25 pJ per NVM byte: plausible, mid-range.
- 1.5 mW static during an inference: plausible.

None is clearly optimistic. The weak points are elsewhere:

- utilisation 0.5 is the S3 placeholder;
- the core-rail versus battery-plane mismatch (G3-H9);
- the PDK is Sky130, but no Pilot point uses Sky130 constants (the pilot's REQ-PERF-011 and REQ-PWR-011 are `Could` and are not modelled).

### d. Selection weights and rejected candidates

- The weights sum to 1.00. The reviewer's recomputed totals equal `architecture-selection.md:43-46` for all four candidates.
- The `Must`-only criteria carry 0.80 of the weight, but the weights follow the catalogue's ranking `[A1]`, and a `Could` requirement (REQ-SEC-012) drives a 0.10 criterion.
- **CAND-03 rejection holds** on REQ-SEC-006 (`Must`, "programmable big-number engine"). Its P-384-only argument (`:50`) is weaker, since a fixed P-256 engine could be built.
- **CAND-04 rejection holds** on REQ-SEC-004 (no masking). The ECDH argument rests on `[A2]`, an unmeasured 10× judgement. The rationale also omits that CAND-04 misses REQ-SEC-006.
- **Runner-up CAND-02** loses mainly on opinion-based ML scores that the model contradicts. On modelled-equal scores it trails by 0.10 (8.15 against 8.25), so the decision is fragile but still stands.

### e. Golden model against FIPS 197 and SP 800-38C

- The tests pass: 73 passed.
- The KATs (`model/tests/test_aes.py:11-27`, `test_ccm.py:14-23`) match the standards as the reviewer reads them:
  - FIPS 197 App. B (`3925841d…0b32`, last round key `d014f9a8…0ca6`)
  - App. C.1 (`69c4e0d8…c55a`)
  - App. C.3 (`8ea2b7ca…6089`)
  - SP 800-38C Ex. 1 (`7162015b4dac255d`)
- **Independent cross-check.** A script in a temporary folder outside the repository ran OpenSSL through `cryptography` 50.0.1 on every crypto vector file. **448 of 448** match: aes_encrypt 64/64, aes_decrypt 64/64, ccm_encrypt 64/64, sha256 64/64, hmac_sha256 64/64, ecdh_p256 64/64 and ecdsa_verify_p256 64/64 (32 valid, 32 tampered). FIPS 197 App. B and SP 800-38C Ex. 1 were recomputed independently with the same result.
- **Coverage gap.** The gap is coverage, not correctness: there are no CBC, CTR, GCM or conv2d functions (G3-H11).

### f. Evidence-tag spot checks (rule 4)

**S4:**

| Location | Value | Check |
| --- | --- | --- |
| `design-space.md:45` | 420 µm² | `[A1]` resolves, = 600 × 0.7 |
| `sota-survey.md:55` | 20.5 ms | `[A2]`, = 655,360 / 32 MHz |
| `architecture-spec.md:77` | 8,000 B | `[A2]` resolves |
| `performance-model.md:35` | 150 µW | `[S1]` → `ppa-budget.md:123` |
| `verification-plan.md:34` | 1,152,000 cycles | `[A1]` resolves, = 0.9 × 1,280,000 |

**S5:**

| Location | Value | Check |
| --- | --- | --- |
| `block-budget.md:60` | 0.26 mm² | `[S3][A4]`, A4 sums to 0.254 |
| `block-budget.md:65` | 4.381 mm² | the reviewer's sum of the 13 rows agrees |
| `dft-plan.md:31` | 3,300 µm² | = 704 × 1.25 × 3.7536 |
| `pd-plan.md:28` | 87 % | = 0.03786 / 0.04329 |
| `block-budget.md:33` | 34,563 µm² | = 19,924 + 9,009 + 5,630 |

All resolve.

## 6. Harness defects (separate from project defects)

Ordered by impact. HD-1 to HD-5 and HD-12 are places where the stage-2 method does not fit a non-ML SoC.

- **HD-1. One compute roof per design point.** Non-NPU engines (crypto, DSP, CPU) can enter only as cycle-equivalent "ops" tied to the NPU's peak and utilisation. The result is pass-through KPIs, a polluted point `power_w`, and sensitivities that move crypto latency with the NPU utilisation (section 5b). Needed: a per-workload engine or roof (clock, cycles, energy per cycle), or a fixed-latency workload kind.
- **HD-2. `kpis_met` carriers.** Coverage accepts only KPI, Numerics or ISA rows, so configuration and inspection `REQ-PERF-` rows of an MCU (core ISA, a separate secure core, MAC count) get attached to unrelated KPIs (KPI-01, KPI-05). It should accept Block-table allocation for `Verification = Inspection`.
- **HD-3. Metrics and reference plane.** There are no µJ, µA, Mbit/s or cycle metrics, and no supply-voltage or regulator-efficiency term. MCU targets are battery-referred currents, so authors convert by hand (`perf/kpis.toml:3-6`) and derive currents outside any run (`performance-model.md:35`), and the core-rail versus battery mismatch goes undetected.
- **HD-4. Design-point schema covers the ML engine only.** `area_fixed_mm2` is constant across points, and the Design-point table has no Candidate or extra-area column. So candidates that differ in their security or system subsystems look identical in the RUN, and the candidate-to-DP mapping lives in prose, where it drifted (G3-H3). `extra_area_mm2` exists in the contract but nothing prompts its use.
- **HD-5. No cross-check of partition against S3 power states.** Nothing compares the S4 hardware/software partition and fallbacks with the S3 power states. The application-core-off Listening contradiction passes all 31 automated checks. The NPU-centric wording (array shape, DRAM, prefill and decode) gives MCU levers such as wake latency, security partition and memory map no automated home.
- **HD-6. `verification_planned` scope.** It checks only testable `Must` requirements, while checklist G4-H7 asks for every `Must`: 11 are uncovered with a green check.
- **HD-7. `npu-gate check G4` passes while G3 is open.** It reports 14/14 with the stage at S4. `state_valid` inspects only closed gates, and `frozen_intact` is vacuous for `perf/**` and `model/**`. The check should report that G3 has not passed, and S5 work should be blocked until it has.
- **HD-8. RDL drift.** `regmap.py --check` does not compare the committed `rtl/regs/*.rdl` with the table (the reviewer had to regenerate in a temporary folder), and the G4 freeze does not include `rtl/regs/**`.
- **HD-9. `isa_valid` and `microarch_valid` are structural only.** `isa_valid` does not check that every hardware opcode or mode has a golden function (G3-H11 passes automation). `microarch_valid` does not check port connectivity (dangling `dbg_m`, no secure-core data master).
- **HD-10. `block_budget_valid` and pilot rows.** It demands an `Area (pilot)` row for every block, even production blocks that are not on the pilot: 13 zero rows (`block-budget.md:11`).
- **HD-11. UPF draft and SRAM retention.** The draft retains a whole SRAM domain with `set_retention`, a flip-flop retention construct, which fits a retention bank inside an SRAM macro poorly. The power-intent text (empty `set_retention` for `none`) disagrees with what the script emits.
- **HD-12. As-of mode.** `npu-source` cannot fetch a revision as of `as_of` (`sota-survey.md:91`); a pin to a commit or date is needed for an honest as-of survey. The single `pdk` field also cannot express a production node that differs from the pilot PDK.
- **HD-13. Reviewer independence.** Evidence files cite the authors' `quality/phase2-findings.md` (`perf/model.toml:17-18`, `workload-analysis.md:13`), which mixes the authors' reasoning into the reviewed artifacts. Gate evidence should not point to the authors' self-assessment.

## 7. What the reviewer ran or wrote

- Read-only CLIs only: `npu-state show --json`, `npu-gate check`, `npu-perf check/runs/show`, `npu-source list/find/check`, `npu-trace allocation/evidence/validate`, `npu-lint`, `regmap.py --check`, `upf_draft.py --check`.
- `regmap.py` was also run once with `--out` set to a temporary folder outside the repository, to diff the RDL.
- pytest ran from a temporary working directory. A cross-check script and its output stayed in a temporary folder outside the repository.
- No gate record, approval, state change, ECO or commit was made. This file is the only file written in the repository.
