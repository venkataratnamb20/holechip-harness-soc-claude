# secure-iot-mcu: independent review of G3 and G4 (2026-12-18)

Review mode, read-only, by a fresh-context gate reviewer. Neither gate was recorded.

# Gate review: secure-iot-mcu, G3 then G4 (review mode)

**Both gates fail on human-judgement items, although every automated check is green (G3 19/19, G4 14/14).** This review therefore does not support recording a pass for either gate; what to do next is the user's decision.

Project root: `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu`. Citations are relative to it, with `arch/` = `docs/architecture-and-plan/architecture/`, `uarch/` = `docs/architecture-and-plan/micro-architecture/`, `req/` = `docs/product-research/requirements/`, `src/` = `docs/research/sources/`.

Project facts (`npu-state show`): SoC, embedded, pilot open-shuttle TTSKY27a, tile fixed 2x2, sky130, automotive off, commercial, as_of 2026-12-14, layout 2, stage S4, G0 to G2 passed, G3 and G4 open.

Other CLI results: `npu-perf check` 7 runs ok; `npu-source check` rc 0 with 18 notes; `npu-trace validate` 41 files, 0 errors; `regmap.py --check` 239 registers, 0 errors, 11 rdl files compared; `upf_draft.py --check` 8 domains, 0 errors; `npu-lint` on both UPF files clean.

---

## G3

```text
GATE: G3
MODE: review
VERDICT: fail
AUTOMATED: 19/19 — failing: none
ITEMS:
| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G3-A1 artifacts_exist | automated | pass | npu-gate check G3 | 15 artifacts |
| G3-A2 state_valid | automated | pass | npu-gate check G3 | |
| G3-A3 docs_versioned | automated | pass | npu-gate check G3 | 11 documents |
| G3-A4 sota_survey_valid | automated | pass | npu-gate check G3 | 13 references, 3 dataflows; warning: 6 REF rows rest only on unpinned URLs |
| G3-A5 selection_valid | automated | pass | npu-gate check G3 | 4 candidates; CAND-01 at DP-02 |
| G3-A6 workload_analysis_valid | automated | pass | npu-gate check G3 | 21 operator rows, 6 workloads |
| G3-A7 roofline_valid | automated | pass | npu-gate check G3 | 12 rows |
| G3-A8 design_space_valid | automated | pass | npu-gate check G3 | 4 points, DP-02 selected |
| G3-A9 kpis_met | automated | pass | npu-gate check G3 | 7 KPIs, margin >= 10 % |
| G3-A10 numerics_valid | automated | pass | npu-gate check G3 | 24 rows, RUN-ac1cffa268 |
| G3-A11 golden_model_verified | automated | pass | npu-gate check G3 | golden run fresh, 24 functions |
| G3-A12 isa_valid | automated | pass | npu-gate check G3 | 34 instructions, 8 blocks |
| G3-A13 arch_spec_valid | automated | pass | npu-gate check G3 | 17 blocks |
| G3-A14 perf_runs_intact | automated | pass | npu-gate check G3; npu-perf check | 7 cited runs fresh |
| G3-A15 allocation_complete | automated | pass | npu-gate check G3 | 76 requirements |
| G3-A16 frozen_intact | automated | pass | npu-gate check G3 | 26 hashed |
| G3-A17 no_placeholders | automated | pass | npu-gate check G3 | |
| G3-A18 isa_numerics_mapped | automated | pass | npu-gate check G3 | 21 data-transforming, 13 control |
| G3-A19 golden_coverage | automated | pass | npu-gate check G3 | conv 64, gemm 640; 0 probability outputs |
| G3-H1 State of the art covered | required | pass | arch/sota-survey.md:20-32, 84-91 | 13 references across open-source, research and commercial. Six S2 competitors are gaps judged from datasheet-level sources only; the nRF54LM20B reason (:86) is that the vendor documentation could not be reached, which is an access limit, not non-disclosure |
| G3-H2 Sources pinned and dated | required | pass | npu-source check; arch/sota-survey.md:12, 115, 123 | Finding: 18 pinned sources have no publication date and were fetched 2026-12-16/17, after as_of; dating rests on assumption A1. REF-ethos-u55 (in CAND-01's Based on) is unpinned; the NDP120 page is undated. Caliptra's 128 KiB (:23) comes from an unpinned page; the pinned spec says 256 KiB (src/caliptra-hw-spec.txt:94-95), disclosed in the row notes |
| G3-H3 Candidates genuinely different | required | pass | arch/architecture-selection.md:19-22; arch/design-space.md:20-23 | MAC engine, vector unit in the core, fixed-function crypto, shared-bus minimal; all in RUN-66408c2f42 |
| G3-H4 Criteria reflect the SRS priorities | required | pass | arch/architecture-selection.md:28-35, 73, 77 | Totals recomputed by hand: CAND-01 8.05, CAND-02 7.60, CAND-03 6.90. Weights await the user's confirmation (:73) |
| G3-H5 Selection ADR | required | pass | docs/decisions/ADR-0007-soc-organisation-npu-and-secure-subsystem.md:15-32 | Options, runner-up, consequences, RISK-017; status Proposed |
| G3-H6 Dataflow and sizing justified | required | pass | arch/workload-analysis.md:52-53; arch/roofline.md:48-49; arch/design-space.md:88 | |
| G3-H7 Fits the S3 budget | required | pass | arch/design-space.md:21; arch/performance-model.md:56; ADR-0012:15, 20; ADR-0010:24 | Cell area 4.446 of 4.5 mm²; die estimate keeps 3.6 %, not the 10 % S3 intended. Changes are recorded in ADRs, but frozen req/interfaces.md:15 still says 1.024 MHz PDM |
| G3-H8 Tile fit | required | pass | docs/decisions/ADR-0001-pilot-fit-in-fixed-2x2-tiles.md:29; arch/architecture-spec.md:68-70 | Fit plan A + B + F; no Pilot design point is modelled in S4 |
| G3-H9 KPI margins credible | required | pass | arch/performance-model.md:12, 20-26; arch/design-space.md:49-52, 91; perf/arch.toml:26 | Supply plane and sensitivity runs hold. Findings on KPI-04, KPI-05 and KPI-06 are in weakest point 2 |
| G3-H10 Numerics accuracy | required | fail | arch/numerics.md:11, 58; model/npu_golden/conv.py:51, 125-158, 199; arch/isa.md:27, 80-89 | The NPU datapath has no input offset, no output zero point and no activation clamp other than ReLU at 0. Bit-exactness with TFLM and the cited accuracy are therefore not shown; there is no measured evaluation |
| G3-H11 Golden-model coverage | required | pass | npu-perf show RUN-ac1cffa268; arch/isa.md:27, 30-32, 34-35, 39, 49-53, 56 | 122 tests, 24 functions, production sizes; the `—` rows are load, control or read-out. The semantic gap is scored under H10 |
| G3-H12 ISA reviewed against compiler needs | required | fail | arch/isa.md:27, 44, 54, 69, 80-89; arch/architecture-spec.md:55, 60, 129 | Descriptor and QPARAM carry no quantisation offsets or clamps. The boot ROM and MBX.VERIFY have no path to read the NVM image. PILOT.MAC has no bias or ReLU operand although its Numerics row has both (arch/numerics.md:26) |
| G3-H13 Accountable sign-off | required | pass | ADR-0007:3-5; ADR-0010:3-5; arch/architecture-spec.md:5 | Chief architect's ADRs, dated; no Sign-off table in the architecture spec; both ADRs are Proposed |
| G3-H14 Change control configured | required | pass | /home/claude/holechip-harness-soc-claude/config/gates.toml:195 | The user's acceptance is the main session's to ask |
| G3-H15 Evidence tags | required | pass | npu-trace evidence (10 files, 100 numeric lines, 0 untagged); npu-perf check | |
| G3-H16 Risks updated | advisory | pass | docs/program/risk-register.md:42, 44-46 | RISK-017, 018, 019, 021 |
| G3-H17 Security allocation | advisory | pass | docs/architecture-and-plan/allocation.md:52-63 | Every REQ-SEC row has a block |
| G3-H18 Safety mechanisms | required, automotive | not applicable | npu-state show | automotive off |
| G3-H19 Partition consistent with the power states | required | pass | arch/architecture-spec.md:92-103; req/power-states.md:16; arch/isa.md:74 | Every Listening function sits on a block powered in Listening; the CPU fallback is Run only and refused for listen mode |
SPOT CHECKS: arch/sota-survey.md:44 670,089 cycles [S3] → src/opentitan-otbn.txt:81 resolved; :20 56 cycles masked and :43 136 kGE [S1] → src/opentitan-aes.txt:314, 178 resolved; :21 2.47 CoreMark/MHz, 26.60 kGE [S4] → src/ibex-readme.txt:38-39 resolved; :23 1163 and 960,404 cycles [S7] → src/caliptra-hw-spec.txt:1185, 1895 resolved; :30 432 KiB [S18] → src/ai8x-synthesis-readme.txt:1081 resolved; arch/performance-model.md:22 KPI-03 0.01593 mJ → RUN-d7dfb43097 resolved and recomputed from perf/arch.toml:22-26; :25 KPI-06 10740 → RUN-d7dfb43097 resolved; arch/design-space.md:60 420 µm² [S3][A1] → ADR-0001 A2 resolved; arch/numerics.md:57 91.6 % and 0.86 [S4] → Sources entry resolved, unpinned
NOTES (for --notes, one paragraph, under 600 characters): 19/19 checks green; survey, selection, ADR-0007, supply-plane KPIs and the golden run hold. Fails: H10 and H12, the NPU datapath has no input offset, output zero point or activation clamp (conv.py:125-158, isa.md:27, 80-89), so TFLM bit-exactness and the cited accuracy (numerics.md:58) are not shown; H12 also: no path for the secure core to read the boot image (architecture-spec.md:55, 60, 129) and PILOT.MAC lacks bias and ReLU operands (isa.md:54). Advised: record source dates; model the KPI-05 data mover.
```

### G3: three weakest points

1. **NPU quantisation semantics (fails H10 and H12).**
   - The golden layer calls `requantize` with zero point 0 and clamps ReLU at 0 (`model/npu_golden/conv.py:155-158`). The convolutions take no input offset and pad with zeros (`conv.py:51, 199`).
   - The descriptor and the QPARAM table carry only bias, multiplier and shift (`arch/isa.md:27, 80-89`). The NPU has no zero-point register, while the front end has one (`uarch/register-map.md:29-47, 56`).
   - A standard TFLite INT8 model uses non-zero activation zero points, so such a model cannot be reproduced bit for bit, and at `same`-padded borders an input offset cannot be folded into the bias. That standard behaviour is my domain knowledge, not project evidence.
   - `arch/numerics.md:58` and ADR-0003:27 claim the opposite. The anomaly-detection margin is thin (0.86 against 0.85, `arch/numerics.md:57`).
   - The fix touches `model/**`, `isa.md` and `numerics.md`, all of which G3 freezes, and the pilot RTL.

2. **Crypto and boot KPIs rest on unmodelled data movement.**
   - KPI-05: the model assumes the image reaches the hash engine at the engine's rate, "at 128 MB/s" (`arch/workload-analysis.md:54, 86`). That port belongs to the NPU alone (`arch/architecture-spec.md:130`), and the secure core has only a program port and an SRAM-only payload master (`:55, 60, 129`).
   - The modelled ROM firmware is 128,000 cycles for 131,072 image words (`perf/model.toml:109`), so the word movement is not in the 20.81 ms.
   - KPI-06: its 34.75 % margin rests on an unmeasured 2,000-cycle CCM firmware estimate (`arch/workload-analysis.md:88`). By my arithmetic the target is missed above about 3,036 cycles per packet. RISK-019 covers it.
   - KPI-04: it omits the S3 tree's 5 µJ feature-preparation leaf (`req/ppa-budget.md:110`). `arch/numerics.md:60` says that step runs in floating point on an RV32IMC core; 5 µJ at the 5.76 mW Run power is about 55,000 cycles.

3. **Area and node rest on estimates with almost no headroom.**
   - Cell area is 4.446 of 4.5 mm² and the die estimate keeps 3.6 % (`arch/performance-model.md:56`). Every 40 nm constant is marked Low confidence (`arch/design-space.md:82-91`).
   - REQ-PROC-002's acceptance criterion asks for an ADR at G3 with foundry quotes (`req/srs.md:175`). ADR-0008 is Proposed without quotes (`ADR-0008:3, 23, 28`); it leaves that decision to the user.
   - The source dating finding under H2 is the other soft spot.

---

## G4

```text
GATE: G4
MODE: review
VERDICT: fail
AUTOMATED: 14/14 — failing: none (warning: G4 cannot be recorded until G3 is passed; this is a pre-review)
ITEMS:
| Item | Kind | Result | Evidence | Note |
| --- | --- | --- | --- | --- |
| G4-A1 artifacts_exist | automated | pass | npu-gate check G4 | 10 artifacts |
| G4-A2 state_valid | automated | pass | npu-gate check G4 | |
| G4-A3 docs_versioned | automated | pass | npu-gate check G4 | 9 documents |
| G4-A4 microarch_valid | automated | pass | npu-gate check G4 | 17 blocks, 65 sub-blocks, 122 ports; signed off |
| G4-A5 regmap_valid | automated | pass | npu-gate check G4 | 239 registers; signed off |
| G4-A6 clocks_valid | automated | pass | npu-gate check G4 | 10 clocks, 28 crossings |
| G4-A7 power_intent_valid | automated | pass | npu-gate check G4 | 8 domains match the states and the UPF |
| G4-A8 block_budget_valid | automated | pass | npu-gate check G4 | 67 rows tie to S3 |
| G4-A9 verification_planned | automated | pass | npu-gate check G4 | 64 items |
| G4-A10 dft_plan_valid | automated | pass | npu-gate check G4 | 13 items |
| G4-A11 pd_plan_valid | automated | pass | npu-gate check G4 | die 0.072144 mm²; production 4.818 mm² |
| G4-A12 allocation_complete | automated | pass | npu-gate check G4 | 76 requirements |
| G4-A13 frozen_intact | automated | pass | npu-gate check G4 | 26 hashed |
| G4-A14 no_placeholders | automated | pass | npu-gate check G4 | |
| G4-H1 Features final | required | pass | uarch/microarch-spec.md:15-79; arch/architecture-spec.md:54-70 | Every block function has a sub-block. Findings: work deferred to S6 without an ADR on files that freeze at G4 (UPF retention scope, uarch/power-intent.md:48; block base addresses, uarch/register-map.md:278); pilot "Four INT8 MAC lanes" (:74) does not say whether multipliers are shared |
| G4-H2 Ports frozen | required | fail | uarch/microarch-spec.md:92, 95, 125, 213; uarch/register-map.md:150-155; req/interfaces.md:15, 36 | No port lets the secure core read NVM contents, so the boot ROM and MBX.VERIFY cannot hash or copy an image. Also: PDM clock 0.8 MHz (uarch/clock-reset.md:15) against frozen 1.024 MHz; pilot rst_n async (:206) against "Synchronous reset"; no request port for the clk_nvm and NPU clock gates that open per inference with no core (uarch/clock-reset.md:24) |
| G4-H3 Registers reviewed for firmware | required | fail | uarch/register-map.md:150-155, 267; regmap.py --check; npu-lint rtl/regs | The script and lint are clean, but the signed-off claim that every ISA command has its registers does not hold: the secure NVM window has program and erase only, no read data. Same root cause as H2 |
| G4-H4 Clock, reset and CDC strategy | required | fail | uarch/clock-reset.md:33, 39, 44, 48-77, 86; uarch/power-intent.md:28 | Synchronizers fit every crossing. Reset per power domain is contradictory: rst_sys_n is the only reset of the PD_SYS, PD_SRAM and PD_NPU blocks, must be held while they are isolated, and also clears the secure-boot flag that the warm wake from Sleep depends on |
| G4-H5 Power intent matches the power states | required | fail | uarch/power-intent.md:11, 15, 30, 48; constraints/upf/top.upf:63; req/power-states.md:16-18; req/ppa-budget.md:136, 146-147, 209-212; upf_draft.py --check | Checks clean and Partition functions powered, but three gaps; see weakest point 2 |
| G4-H6 Block budgets close | required | pass | uarch/block-budget.md:35-51, 138, 151, 159-185 | Roots tie; area equals RUN-66408c2f42. Notes: die headroom 3.6 %, retention 2.7 of 2.7 µW, RX headroom 0.025 mA; no block tree for the S3 Idle power, Sleep entry, Off entry and Off exit roots. Judged on G4 evidence only; phase 3 contradicts the pilot leaves |
| G4-H7 Verification plan covers the design | required | fail | uarch/verification-plan.md:61, 63, 67, 73; docs/architecture-and-plan/allocation.md:51, 78, 79; req/srs.md:117, 174, 175 | Three Must requirements have a row that cannot show them: REQ-PROC-001 and REQ-IF-010 only by gate-level simulation (VP-047), REQ-PROC-002 by a goal that is already unmet (VP-053). No protocol or RTL-level row for the pilot host interface |
| G4-H8 DFT plan fits the pilot | required | pass | uarch/dft-plan.md:9, 16-19, 32 | Scan with a 99 % target and a reasoned absence of JTAG are planned. Weakness: test mode is entered by a command while 100 % of flops are on the chain and scan-enable sits on a byte-bus pin. Judged on G4 evidence only; phase 3 shows it does not work or fit |
| G4-H9 PD plan fits the tile | required, tile fit | pass | uarch/pd-plan.md:13-22, 29-32 | 0.03786 of 0.04329 mm² at 60 %, template IO. Judged on G4 evidence only; phase 3 measures 98.8 % before scan |
| G4-H10 Change control configured | required | pass | /home/claude/holechip-harness-soc-claude/config/gates.toml:231 | Project CLAUDE.md:175 does not mention rtl/regs/*.rdl in the G4 freeze |
| G4-H11 Evidence tags | required | pass | npu-trace evidence (8 files, 50 numeric lines, 0 untagged) | |
| G4-H12 Risks updated | advisory | pass | docs/program/risk-register.md:47-50 | RISK-022 to 025 |
| G4-H13 Safety in the micro-architecture | required, automotive | not applicable | npu-state show | automotive off |
SPOT CHECKS: uarch/block-budget.md:36 1.2 mm² [S1] → req/ppa-budget.md:70 resolved; :14 19924 µm² [S1] → req/ppa-budget.md:26-28 (9009 + 5630 + 5285) resolved; :135 1.2 µW [S1] → req/ppa-budget.md:134 resolved; :114-116 2 + 31 + 8 µs [S1] → req/ppa-budget.md:232-234 resolved; uarch/pd-plan.md:23 4.818 mm² [S3][A2] → recomputed 3.671 / 0.97 + 0.775 / 0.75, resolved; uarch/microarch-spec.md:225 S-box latency 5 cycles [S2] → src/opentitan-aes.txt:199 resolved; uarch/dft-plan.md:32 704 flops and 3.7536 µm² [S2] → req/ppa-budget.md:32, 260 resolved; uarch/verification-plan.md:34 1,152,000 cycles [A1] → arithmetic resolved
NOTES (for --notes, one paragraph, under 600 characters): Pre-review: G3 not passed. 14/14 checks green; regmap and UPF checks clean. Fails: H2 and H3, no secure-core read path to NVM for secure boot and MBX.VERIFY (microarch-spec.md:92, 95, 213; register-map.md:150-155); H4, rst_sys_n is both the global reset and the reset of power-gated domains (clock-reset.md:33, 39, 44); H5, Off state, entry latency with MBX.SUSPEND, UPF retention scope (power-intent.md:15, 30, 48); H7, VP-047 and VP-053. Advised: correct pilot leaves, scan plan and area fit from phase 3.
```

H2 and H3 are the substantive failure. H4, H5 and H7 are narrower document defects, each with evidence.

### G4: three weakest points

1. **The secure core cannot read the image it must verify (fails H2 and H3).** `pay_m` reaches application SRAM only (`uarch/microarch-spec.md:92, 213`). `nvm_m` to `prog_s` is a program, erase and region window whose registers have no read data (`uarch/register-map.md:150-155`). The fix also touches `arch/architecture-spec.md` sections 3 and 6, which G3 freezes.

2. **Reset and power-state coherence (fails H4 and H5).**
   - Reset: by the documents' own rules, Sleep entry asserts `rst_sys_n`, which clears the secure-boot flag and would force a 20.81 ms secure boot on a 40 µs sleep exit (`uarch/clock-reset.md:39, 44`; `uarch/block-budget.md:124-128`).
   - Off: S3 keeps only the PMU and the wake comparator and budgets 0.5 µW with no always-on-logic leaf, but PD_AON stays fully on and unswitchable (`uarch/power-intent.md:15`).
   - Entry latency: Listening and Sleep entry now include MBX.SUSPEND before PD_SEC goes down (`:30`), against a 20 µs S3 budget whose leaves do not contain it.
   - UPF: the draft retains all of PD_SRAM while the table retains one bank, and the document defers the correction to S6, after the UPF freezes (`:48`; `constraints/upf/top.upf:63`).
   - Not shown either: sleep exit with the NVM powered off in PD_SYS.

3. **The pilot's budgets, scan plan and verification rows.** The pilot leaves are S3 estimates carried over unchanged (`uarch/block-budget.md:14-16`). The scan test mode is not workable as written (`uarch/dft-plan.md:9, 16`). Three Must requirements have rows that cannot show them (H7). Phase 3 confirms the first two with measurements.

### Could G4 stand without G3?

No.
- Formally, G4 cannot be recorded while G3 is open.
- The G3 corrections reach into S5: the NPU `rq` sub-block and its descriptor or registers, a secure-core NVM read port, and the VP rows that cite the golden functions.
- G4 also fails on its own evidence.

---

## Phase-3 findings: G4 documents to correct before they freeze

I read `quality/phase3-findings.md` only after scoring G4. Knowing these measurements, I would not accept `block-budget.md`, `dft-plan.md` or `pd-plan.md` as they stand, even though H6, H8 and H9 pass on the G4 evidence alone.

| Finding | Document | Correct before freeze? |
| --- | --- | --- |
| F-07 pilot leaves: mac about 23,750 against 19,924 µm², aes about 16,440 against 9,009; total 42,758.5 µm², 98.8 % of the limit | `uarch/block-budget.md:14-18`; `uarch/pd-plan.md:17, 30` | Yes. Two of three leaves are infeasible; the "87 % with scan, 0.0054 mm² to spare" text is no longer true |
| F-08 scan multiplexers about 9,200 µm², not 3,300; the shuttle flow inserts no chain | `uarch/dft-plan.md:16-17, 32`; `uarch/pd-plan.md:18` | Yes. Full scan and 99 % ATPG on the pilot do not fit; the plan's rows and the scan allowance should say what is really planned |
| F-05 test mode held in a flop on the chain; the RTL uses `uio[7]` as a static test pin | `uarch/dft-plan.md:9, 32` | Yes. Note that frozen `req/interfaces.md:50` assigns `uio[7]` to `error` as an output, so the pin choice also conflicts with the S3 pin map |
| F-02 no S6-stage row and no formal row for a pilot block | `uarch/verification-plan.md:61, 63` | Yes. Otherwise G5 `tests_pass` asks nothing of the pilot. This adds to the H7 fail |
| F-03 four lanes share one multiplier | `uarch/microarch-spec.md:74, 227` | Yes, a one-line statement, so S6 implements what is written |
| F-09 no command, done or select ports between pilot blocks; framing by convention | `uarch/microarch-spec.md:193-202` | Advisable: record the convention and fix the `res_o` description |
| F-10 reset-and-read exposure of AES state | `uarch/microarch-spec.md:24`; risk register | Advisable: a risk row and a production note; the risk register is approved at G4 |
| F-06 WL-15 layer takes 125.7 ms, not 10 ms | `uarch/verification-plan.md:62` copies REQ-PERF-011 (Could) | Not a G4 fix on its own: the number lives in the G2-frozen SRS, so it is the user's change-control decision. Freezing VP-042 as is freezes a goal known to fail |
| F-11 2x2 die box 75,602.5 against 72,144 µm² | `uarch/pd-plan.md:13` follows REQ-AREA-001 | Same: an SRS matter first |
| F-04 PILOT.MAC has no bias or ReLU operand | `arch/isa.md:54`, a G3 document | Yes, before G3 freezes; I reached the same point independently under G3-H12 |
| F-01 gates not recorded | process | No document change. After any approval, the generated register file must be regenerated before G5, as the finding says |

---

## How this review was run

- Read-only throughout: no file was created or changed anywhere in the repository (no file is newer than 00:50 UTC, when the review started).
- I did not open `quality/phase2-findings.md`, `quality/quality-review.md`, the quality scores or `evals/reports/`. The S4 and S5 revision histories and ADR-0010 and ADR-0012 mention an earlier independent review; I did not use it.
- Nothing in this report comes from memory.
- Where a finding rests on my domain knowledge rather than project evidence, it says so: the TFLite zero-point convention under G3-H10, and the remark on vendor reference manuals implied in G3-H1.
- Weaker or unverified observations, not scored: the 0.40 mm² pad ring in the die estimate, application-domain write access to the PD_SEC power and isolation bits (`uarch/register-map.md:156-157`), and the 128-bit unlock token registers against a "digest" in `arch/isa.md:49`.

Key files:
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/model/npu_golden/conv.py`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/docs/architecture-and-plan/architecture/isa.md`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/docs/architecture-and-plan/architecture/numerics.md`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/docs/architecture-and-plan/architecture/architecture-spec.md`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/docs/architecture-and-plan/micro-architecture/microarch-spec.md`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/docs/architecture-and-plan/micro-architecture/register-map.md`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/docs/architecture-and-plan/micro-architecture/clock-reset.md`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/docs/architecture-and-plan/micro-architecture/power-intent.md`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/docs/architecture-and-plan/micro-architecture/verification-plan.md`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/docs/architecture-and-plan/micro-architecture/dft-plan.md`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/docs/architecture-and-plan/micro-architecture/block-budget.md`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/docs/architecture-and-plan/micro-architecture/pd-plan.md`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/constraints/upf/top.upf`
- `/home/claude/holechip-harness-soc-claude/examples/secure-iot-mcu/quality/phase3-findings.md`
