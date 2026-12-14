# Product requirements document: Wren open NPU

**Product:** Wren open NPU IP for wearable, hearable and IoT SoCs
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/business/mrd.md` (r2, frozen), `docs/business/workload-catalogue.md`, `docs/competition/competitive-brief.md`

## 1. Product overview and scope

**Problem.** Always-on ML on wearables is limited by energy per inference, by proprietary NPUs that each need their own compiler, and by user trust in on-device processing (MRD vision).

**Product.** Wren is royalty-free, open-source NPU IP: a C-programmable RISC-V core with vector and matrix datapaths, local memories, and an open MLIR-based compiler path, delivered as synthesizable RTL that partners integrate into their SoCs at modern nodes. A pilot test die of the same architecture is built first on IHP SG13G2 through the Europractice open-source MPW [S1] (ADR-0001) to prove the engine and compiler path.

**Scope.**

| Scope | In | Out |
| --- | --- | --- |
| Production (IP release; partner silicon) | Synthesizable RTL, compiler and runtime, documentation, FPGA platform, reference configuration | Partner SoC integration, package, qualification of partner silicon |
| Pilot test die | Same blocks at small scale on IHP SG13G2, WL-14 bit-exact, SPI and JTAG bring-up | Production energy or speed, qualification |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome |
| --- | --- | --- | --- | --- |
| UC-01 Always-on wake word | Earbud user | WL-01, WL-02 | Microphone frame arrives | Keyword detected within the energy target |
| UC-02 Visual wake | Glasses or watch user | WL-03 to WL-05 | Camera frame arrives | Person detected within latency and energy targets |
| UC-03 Short assistant reply | Watch user | WL-08 to WL-11 | User asks a short question | Reply streams at readable speed |
| UC-04 Live captions | Hearable user | WL-12, WL-13 | Speech starts | Transcript keeps up with speech |
| UC-05 Deploy a model | ML developer | all WL rows | Model exported from a framework | Model compiles and runs without hand-written kernels |
| UC-06 Integrate the IP | SoC architect | n/a | New SoC project | IP synthesizes and connects on a standard bus |
| UC-07 Pilot bring-up | Bring-up engineer | WL-14 | Pilot die arrives | Output matches the golden model bit for bit |

## 3. Non-goals

- Training or fine-tuning on the device.
- Client-PC, phone flagship or datacenter inference; models beyond the 270-million-parameter class [S2].
- Text and speech translation in this generation (IDEA-03 parked).
- Production energy, speed or reliability from the pilot test die.
- Packaging and qualification of partner silicon (the partners' responsibility).

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The product shall run one WL-01 keyword-spotting inference using at most 10 [S2] uJ at the NPU core. | MR-001 | Must | energy <= 10 [S2] uJ per WL-01 inference |
| PR-002 | The product shall keep WL-02 keyword-spotting accuracy at or above 90 [S2] % top-1 after INT8 quantisation. | MR-001, MR-005 | Must | top-1 >= 90 [S2] % on Speech Commands v2 |
| PR-003 | The product shall complete one WL-03 visual-wake-word inference within 10 [S2] ms. | MR-002 | Must | latency <= 10 [S2] ms per WL-03 inference |
| PR-004 | The product shall run one WL-04 visual-wake-word inference using at most 100 [S2] uJ at the NPU core. | MR-002 | Must | energy <= 100 [S2] uJ per WL-04 inference |
| PR-005 | The product shall keep WL-05 visual-wake-word accuracy at or above 80 [S2] % top-1 after quantisation. | MR-002, MR-005 | Must | top-1 >= 80 [S2] % on the VWW dataset |
| PR-006 | The product shall execute every operator of WL-08 and WL-12 on the NPU without host or cloud fallback. | MR-003 | Must | pass: operator trace of WL-08 and WL-12 shows no host fallback |
| PR-007 | The product shall decode WL-08 at no less than 10 [S2] tokens/s. | MR-004 | Should | decode >= 10 [S2] tokens/s on WL-08 |
| PR-008 | The product shall return the first WL-09 token within 1000 [S2] ms. | MR-004 | Should | TTFT <= 1000 [S2] ms on WL-09 |
| PR-009 | The product shall generate WL-10 tokens using at most 15 [S2] mJ per token including external memory traffic. | MR-004 | Should | energy <= 15 [S2] mJ per output token |
| PR-010 | The product shall keep WL-11 task scores at or above 99 [S2] % of the BF16 reference. | MR-003, MR-005 | Must | score ratio >= 99 [S2] % |
| PR-011 | The product shall be programmable in standard C with an unmodified RISC-V compiler and run each model to completion without an operating system. | MR-006 | Must | pass: C test programs built with upstream GCC or LLVM run on the RTL and FPGA |
| PR-012 | The product shall compile every catalogue model exported from TensorFlow Lite, JAX or PyTorch through the open MLIR-based compiler without hand-written kernels. | MR-007 | Must | pass: all WL models compile and run with zero hand-written kernels |
| PR-013 | The product shall be released under a royalty-free, OSI-approved open-source licence covering RTL, compiler and runtime. | MR-008 | Must | pass: licence review finds no royalty or field-of-use term |
| PR-014 | The product shall be delivered as synthesizable RTL that connects to a partner SoC over AMBA AXI4. | MR-009 | Must | pass: reference SoC integration simulates WL-01 over AXI4 |
| PR-015 | The product shall isolate NPU software and data from the rest of the SoC with hardware memory protection. | MR-010 | Should | pass: protection tests block every unauthorised access |
| PR-016 | The product shall offer configurations whose matrix MAC count spans at least 4 [A1] times the base without changing the ISA or the compiler interface. | MR-011 | Should | ratio of largest to base MAC count >= 4 [A1] with the same binary interface |
| PR-017 | The product shall transcribe WL-12 speech at a real-time factor of at most 0.5 [S2]. | MR-012 | Should | RTF <= 0.5 [S2] on WL-12 |
| PR-018 | The product shall run one WL-06 anomaly-detection inference using at most 20 [S2] uJ at the NPU core. | MR-013 | Could | energy <= 20 [S2] uJ per WL-06 inference |
| PR-019 | The product shall publish MLPerf Tiny keyword-spotting and visual-wake-word results for a reference configuration. | MR-014 | Should | pass: results for WL-01 and WL-03 tasks published |
| PR-020 | A pilot test die of the same architecture shall run WL-14 on open-PDK silicon bit-exact with the golden model. | MR-015 | Should | pass: silicon output matches the golden model on every WL-14 vector |
| PR-021 | The product shall process WL-03 at no less than 30 [A2] inferences/s within the WL-04 energy target. | MR-016 | Should | throughput >= 30 [A2] inferences/s on WL-03 |
| PR-022 | The product shall accept 4-bit quantised weights for WL-08. | MR-017 | Could | pass: WL-08 runs with INT4 weights and meets PR-010 |

## 5. Release criteria

| Release | Criteria | Evidence |
| --- | --- | --- |
| Pilot tapeout | G8 approved; every pilot-scope PR traced to verified REQ rows in simulation | Gate record G8, traceability matrix |
| Pilot validated | PR-020 met on silicon | Gate record G10, validation report |
| IP release | Every `Must` PR verified in simulation, FPGA or analysis at a partner-class node; licence review closed | Gate records G5 and G6, release note |

## 6. Requirement quality review

| Check | Result |
| --- | --- |
| Every row has one `shall` and one measurable acceptance criterion | pass |
| Every `Must` MR is covered by a PR (`npu-trace matrix`) | pass |
| No design choices in the PRD (AXI4 and RISC-V are market-imposed constraints from MR-006 and MR-009) | pass |
| Every number tagged `[S#]` or `[A#]` | pass |

## 7. Open issues

- OI-01: no edge benchmark covers transformers at this power class; WL-08 to WL-13 targets stay team targets until S4 (owner product-manager, due G3, RISK-010).
- OI-02: PyTorch import maturity in the open compiler is unverified (owner product-manager, due G3, RISK-011).

## Sources

- [S1] Project file `docs/business/nre-cost-model.md`, revision r1, Shuttle options (Europractice IHP SG13G2 open-source MPW) and ADR-0001.
- [S2] Project file `docs/business/workload-catalogue.md`, revision r1: targets of WL-01 to WL-14 with their own tags.

## Assumptions

- [A1] Scaling range set by the product manager from MR-011 so that a glasses-class configuration can reach several times the base throughput.
- [A2] Frame rate for glasses vision features beyond wake-up (MR-016), product-manager judgement.
