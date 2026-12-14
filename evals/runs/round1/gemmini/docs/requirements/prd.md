# Product requirements document: Heron accelerator generator

**Product:** Heron open DNN accelerator generator and its default configuration
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/business/mrd.md` (r2, frozen), `docs/business/workload-catalogue.md`, `docs/competition/competitive-brief.md`

## 1. Product overview and scope

**Problem.** Accelerators are evaluated without an OS, caches, virtual memory or a realistic host; the lab needs an open generator inside its RISC-V SoC generator that measures these effects on full networks (MRD).

**Product.** Heron is an open-source accelerator generator plus a software stack, released as source. Its **default configuration** is the "production" scope of this harness; the **pilot** scope is the same configuration taped out on the lab's shared research test chip (ADR-0001).

| Scope | In | Out |
| --- | --- | --- |
| Production (released generator and default configuration) | Generator, default configuration, model import, C library, FPGA simulation flow, reports | Training, commercial silicon, standalone use without a host core |
| Pilot (test chip) | Default configuration on the lab's shared FinFET test chip, bring-up kernel WL-10 | Production characterisation, qualification |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome |
| --- | --- | --- | --- | --- |
| UC-01 End-to-end network under Linux | Researcher | WL-01, WL-03, WL-05, WL-08 | Model exported to the exchange format | Network runs with a large speedup over the host and OS effects measured |
| UC-02 Hand-written kernel | Student | WL-07 | New kernel idea | Kernel reaches high array utilisation through the C interface |
| UC-03 Design-space point | Researcher | WL-09 | Parameter change | New configuration's area and end-to-end result within a day |
| UC-04 Test-chip bring-up | Lab team | WL-10 | Silicon arrives | Outputs match the golden model bit for bit |

## 3. Non-goals

- Training or backpropagation on the accelerator.
- Peak-efficiency leadership against commercial NPUs (competitive brief).
- A standalone bus-attached product without a RISC-V host.
- Production qualification of the test chip.

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The generator shall produce accelerator configurations from parameters for array dimensions, dataflow and on-chip memory sizes without hardware-code edits. | MR-001, MR-012 | Must | pass: at least 3 [A1] distinct configurations generate and pass the regression with no RTL edits |
| PR-002 | The accelerator shall attach to the lab's RISC-V core generators through the tightly coupled coprocessor port. | MR-002 | Must | pass: default configuration elaborates with the in-order and out-of-order host cores |
| PR-003 | The product shall run WL-08 under Linux with virtual memory within the WL-08 slowdown target. | MR-003 | Must | slowdown <= 10% [A2] on WL-08 |
| PR-004 | The software stack shall import WL-01, WL-03 and WL-05 from the model-exchange format and run them end to end. | MR-004, MR-015 | Must | pass: all three networks run end to end from exported files |
| PR-005 | The C programming interface shall let a hand-written WL-07 kernel reach the WL-07 utilisation target. | MR-005 | Must | utilisation >= 90% [A3] on WL-07 |
| PR-006 | The default configuration shall fit the academic test-chip area share of 2 mm2 [A4] together with its host-tile share. | MR-006 | Must | area <= 2 mm2 [A4] for accelerator plus host-tile share |
| PR-007 | The default configuration shall speed up WL-01 end to end over the host core by the WL-01 target. | MR-007 | Must | speedup >= 100x [A5] on WL-01 |
| PR-008 | The default configuration shall speed up WL-03 end to end over the host core by the WL-03 target. | MR-007 | Should | speedup >= 20x [A5] on WL-03 |
| PR-009 | The default configuration shall speed up WL-05 end to end over the host core by the WL-05 target. | MR-015 | Should | speedup >= 50x [A5] on WL-05 |
| PR-010 | The product shall keep INT8 accuracy within the WL-02, WL-04 and WL-06 tolerances. | MR-008 | Must | loss <= 1.0 point on WL-02 and WL-06 and <= 2.0 points on WL-04 [A6] |
| PR-011 | The FPGA-accelerated simulation flow shall return a WL-09 result within the WL-09 turnaround. | MR-009, MR-010 | Should | turnaround <= 24 h [A7] on WL-09 |
| PR-012 | The generator shall report area and performance counters for each generated configuration. | MR-010, MR-016 | Should | pass: report lists area per block and ResNet-50 inferences/s and inferences/s/W |
| PR-013 | The product shall be released under a permissive open-source licence. | MR-011 | Must | pass: licence file is a permissive OSI-approved licence |
| PR-014 | A test-chip instance of the default configuration shall run WL-10 bit-exact with the golden model. | MR-006, MR-014 | Must | pass: every WL-10 output matches the golden model on silicon |
| PR-015 | The project shall publish course-ready documentation for the generator and simulation flow. | MR-013 | Could | pass: at least 2 [A8] lab exercises run from the documentation alone |
| PR-016 | The default configuration shall stay within the power budget the shared test chip allots to it. | MR-006 | Should | power <= 500 mW [A9] at the target clock on WL-07 |

## 5. Release criteria

| Release | Criteria | Evidence |
| --- | --- | --- |
| Generator release | Every Must PR met in RTL or FPGA simulation; licence in place | Regression results, traceability matrix |
| Test-chip tapeout (pilot) | PR-006 and PR-014 met in simulation; lab tapeout review passed | Gate record G8, signoff reports |
| Test chip validated | PR-014 met on silicon | Gate record G10, bring-up report |

## 6. Requirement quality review

| Check | Result |
| --- | --- |
| One `shall` and one measurable acceptance criterion per row | pass |
| Every Must MR covered by a PR (`npu-trace matrix`) | pass |
| No array sizes or memory sizes in the PRD (appropriate level) | pass |
| Every number tagged | pass |

## 7. Open issues

- OI-01: the power share the lab's test chip can deliver to the accelerator is an assumption [A9]; owner chief-architect; due before G8; RISK-007.

## Sources

- None beyond the project files listed under Inputs.

## Assumptions

- [A1] Three configurations (small, default, large) are enough to show parameterisation works.
- [A2] OS and virtual-memory slowdown target from WL-08 in the workload catalogue.
- [A3] Utilisation target from WL-07.
- [A4] Area share of the lab's test chip from the NRE model (2 mm2 for accelerator plus host-tile share).
- [A5] Speedup targets from WL-01, WL-03 and WL-05.
- [A6] Accuracy tolerances from WL-02, WL-04 and WL-06.
- [A7] Turnaround target from WL-09.
- [A8] Two lab exercises is the minimum for one course module; product-manager judgement.
- [A9] Power share of 500 mW for the accelerator on the shared test chip; chief-architect estimate pending the lab's power-delivery plan.
