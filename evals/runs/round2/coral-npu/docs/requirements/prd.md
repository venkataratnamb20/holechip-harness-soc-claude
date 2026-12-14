# Product requirements document: Wren open NPU IP

**Product:** Wren, open RISC-V NPU IP for always-on edge devices
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/business/mrd.md`, `docs/business/workload-catalogue.md`, `docs/competition/competitive-brief.md`

## 1. Product overview and scope

**Problem.** SoC teams building earbuds, watches, glasses and IoT sensors need an NPU for always-on ML at the lowest energy per inference, but today's choices are licensed blocks with closed toolchains (MRD, competitive brief).

**Product.** Wren is synthesisable, royalty-free NPU IP with a RISC-V scalar control core, a vector unit and a matrix engine, plus an open compiler from TensorFlow, PyTorch and JAX. It is proved on an FPGA board (ADR-0001) and reaches production in a partner's SoC on a modern node.

**Scope.**

| Scope | In | Out |
| --- | --- | --- |
| Production (reference configuration in a partner SoC) | NPU IP (RTL), compiler, runtime, simulator, documentation | The partner's SoC, its masks and its qualification |
| Pilot (FPGA) | The full reference configuration on a mid-range FPGA board; WL-17 bit-exact suite | Power, area and frequency of the production node |

## 2. Users and use cases

| Use case | User | Workload | Trigger | Outcome |
| --- | --- | --- | --- | --- |
| UC-01 Always-on wake word | Earbud wearer | WL-01, WL-15 | Speech near the device | Wake word detected within the always-on budget |
| UC-02 Person detection | Glasses or camera user | WL-03 | Frame captured | Person flag raised at interactive latency |
| UC-03 On-device intent | Watch user | WL-11, WL-13 | Voice command | Intent and a short reply without the cloud |
| UC-04 Model deployment | Embedded ML engineer | WL-16 | Trained framework model | Model compiles and runs without hand edits |
| UC-05 Partner evaluation | SoC architect | WL-17 | FPGA kit received | Reference models run bit-exact on the board |

## 3. Non-goals

- Training, and language models above the 1B class [A9] (MRD out of scope).
- Phone or datacenter-class TOPS.
- A test chip by this project (ADR-0001).

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The product shall run the WL-15 always-on duty cycle within 1 [A1] mW average NPU power. | MR-001 | Must | average power <= 1 [A1] mW on WL-15, by analysis then partner-silicon test |
| PR-002 | The product shall run WL-01 within 10 [A2] µJ and WL-03 within 100 [A2] µJ per inference. | MR-002 | Must | energy per inference <= 10 [A2] µJ on WL-01 and <= 100 [A2] µJ on WL-03 |
| PR-003 | The product shall meet the INT8 accuracy targets of WL-02, WL-05, WL-07 and WL-09. | MR-003 | Must | each accuracy row met on the compiled model |
| PR-004 | The product shall complete one WL-03 inference within 10 [A3] ms. | MR-004 | Must | latency <= 10 [A3] ms on WL-03 |
| PR-005 | The product shall run WL-11 within 50 [A4] ms per query and WL-13 at 10 [A4] or more tokens/s. | MR-005 | Should | WL-11 latency <= 50 [A4] ms; WL-13 decode >= 10 [A4] tokens/s |
| PR-006 | The product shall compile at least 90% [A5] of the WL-16 model zoo from TensorFlow, PyTorch and JAX without hand edits. | MR-006 | Must | compile coverage >= 90% [A5] on WL-16 |
| PR-007 | The product shall let developers program the control core in plain C with standard RISC-V toolchains and run-to-completion execution. | MR-007 | Must | pass: a C program built with upstream GCC and LLVM runs on the simulator and FPGA |
| PR-008 | The product shall be released royalty-free under an open licence covering RTL, compiler, simulator and documentation. | MR-008 | Must | pass: licence files present in every released repository |
| PR-009 | The product shall integrate into an SoC over standard AXI interfaces within 1.0 [A6] mm² in the reference configuration. | MR-009 | Must | area <= 1.0 [A6] mm² at the reference node class; AXI compliance test passes |
| PR-010 | The product shall isolate models and data with hardware memory protection. | MR-010 | Should | pass: a protection test traps out-of-region accesses |
| PR-011 | The product shall offer configurable matrix size and memory sizes without changing the software interface. | MR-011 | Should | pass: two configurations run the same compiled WL-01 binary flow |
| PR-012 | The product shall run WL-01 and WL-03 bit-exact on the FPGA pilot board. | MR-012 | Must | 100% [A7] output agreement with the golden model on WL-17 |
| PR-013 | The product shall run WL-10 speech enhancement in real time within 5 [A8] mW. | MR-013 | Could | average power <= 5 [A8] mW at real time on WL-10 |
| PR-014 | The product shall expose standard RISC-V external debug for the control core. | MR-007 | Should | pass: a debugger halts, steps and reads memory over JTAG on the FPGA |

## 5. Release criteria

- Every `Must` PR verified on the FPGA pilot or by analysis, and listed in the traceability matrix.
- Compile coverage of WL-16 published with the release.

## 6. Requirement quality review

- Each PR names a workload or an observable pass condition; no PR mixes two subjects except PR-002 and PR-005, which share one subject and metric family.

## 7. Open items

- Energy targets are set before competitor energy values were read (business case condition; RISK-010).

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r1 (2026-12-14).

## Assumptions

- [A1] WL-15 target from the workload catalogue [S1].
- [A2] WL-01 and WL-03 energy targets from the workload catalogue [S1].
- [A3] WL-04 latency target [S1].
- [A4] WL-11 and WL-13 targets [S1].
- [A5] WL-16 coverage target [S1].
- [A6] Area target for the reference configuration at a 22 nm-class partner node; chief-architect judgement, refined in ppa-budget.md.
- [A7] WL-17 pass criterion [S1].
- [A8] WL-10 target [S1].
- [A9] Scope boundary of about 1B parameters, from the MRD out-of-scope line.
