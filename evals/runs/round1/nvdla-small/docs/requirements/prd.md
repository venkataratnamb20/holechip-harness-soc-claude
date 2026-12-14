# Product requirements document: Lynx open inference accelerator

**Product:** Lynx open CNN inference accelerator IP, smallest configuration
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/business/mrd.md` (r2, frozen), `docs/business/workload-catalogue.md`, `docs/competition/competitive-brief.md`

## 1. Product overview and scope

**Problem.** Low-cost IoT SoCs need CNN inference, but the available accelerators are licensed, royalty-bearing and each has its own programming model (MRD).

**Product.** Lynx is free, open soft IP: a configurable CNN inference accelerator with RTL, verification environment, compiler and Linux driver under a permissive licence with a patent grant. This release is the smallest configuration for IoT SoCs that share DRAM with the host. The pilot is an FPGA reference platform (ADR-0001), not a shuttle tile.

| Scope | In | Out |
| --- | --- | --- |
| Production (open IP release) | Smallest configuration: RTL, verification environment, compiler, Linux driver, documentation | Larger configurations (IDEA-02, parked), training, recurrent and transformer networks, a chip or module |
| Pilot (FPGA reference platform) | Same RTL on FPGA running WL-09 end to end with the driver | ASIC area, power and frequency |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome |
| --- | --- | --- | --- | --- |
| UC-01 Live classification | IoT camera running on an SoC with Lynx | WL-01, WL-02 | Camera frame arrives | Class label per frame at the WL-01 rate |
| UC-02 Reference classification | SoC architect evaluating Lynx | WL-03, WL-04 | Benchmark run | ResNet-50 at the WL-03 rate within the accuracy row |
| UC-03 Event detection | Smart camera | WL-05, WL-06 | Motion trigger | Boxes per frame at the WL-05 rate |
| UC-04 Integration | SoC architect | WL-08 | SoC integration | Accelerator on the SoC buses, sharing DRAM within the traffic cap |
| UC-05 Evaluation on FPGA | University or start-up team | WL-09 | Release download | RTL and driver run LeNet-5 bit-exact on the FPGA board |

## 3. Non-goals

- Training or fine-tuning.
- Recurrent and transformer networks.
- A packaged chip, module or reference silicon in this release (test chip deferred, see the NRE model).
- Per-unit royalties or paid licences.
- Configurations larger than the smallest one (later release).

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The smallest configuration shall classify WL-01 images at no less than 30 [A1] frames/s. | MR-001 | Must | >= 30 [A1] frames/s on WL-01 at the reference operating point |
| PR-002 | The smallest configuration shall classify WL-03 images at no less than 5 [A1] frames/s. | MR-001 | Must | >= 5 [A1] frames/s on WL-03 |
| PR-003 | The smallest configuration shall run WL-05 detection at no less than 5 [A1] frames/s. | MR-002 | Must | >= 5 [A1] frames/s on WL-05 |
| PR-004 | The product shall keep 8-bit accuracy within the WL-02, WL-04 and WL-06 rows. | MR-003 | Must | top-1 >= 99% [A2] of FP32 on WL-02 and WL-04; mAP >= 98% [A2] of FP32 on WL-06 |
| PR-005 | The smallest configuration shall occupy no more than 0.6 [A3] mm² in a 28 nm-class process, buffer included. | MR-004 | Must | area <= 0.6 [A3] mm² from reference synthesis and SRAM compiler data |
| PR-006 | The product shall reach DRAM only through the SoC's shared memory system and move no more than 20 [A4] MB per WL-01 frame. | MR-005 | Must | <= 20 [A4] MB per frame measured on the memory port |
| PR-007 | The product shall attach to the SoC through standard AMBA buses and an interrupt, with the host CPU scheduling all work. | MR-006 | Must | pass: integrates on the FPGA platform's interconnect with no custom bus logic |
| PR-008 | The release shall include RTL, documentation, verification environment and Linux driver under a permissive licence with a patent grant. | MR-007 | Must | pass: release audit finds every item and the licence text |
| PR-009 | The RTL shall synthesise with any standard-cell library and run in simulation and on FPGA. | MR-008 | Must | pass: synthesis on two libraries and the FPGA build complete without RTL changes |
| PR-010 | The product shall let integrators set the MAC count and buffer size by configuration parameters. | MR-009 | Should | pass: two configurations build and pass the regression |
| PR-011 | The compiler shall import Caffe models of WL-01, WL-03 and WL-05 without hand-written kernels. | MR-010 | Should | pass: all three networks compile and run |
| PR-012 | The smallest configuration shall deliver at least 300 [A5] WL-01 inferences per joule at the IP boundary. | MR-011 | Should | >= 300 [A5] inferences/J by power analysis at the reference operating point |
| PR-013 | The product shall expose performance counters and status registers to the host. | MR-012 | Could | pass: counters read back over the register bus |
| PR-014 | The FPGA reference platform shall run WL-09 end to end with the Linux driver, bit-exact with the golden model. | MR-008, MR-007 | Must | pass: every WL-09 output matches the golden model |

## 5. Release criteria

| Release | Criteria | Evidence |
| --- | --- | --- |
| Pilot validated | PR-014 met on the FPGA platform; PR-007 and PR-009 demonstrated | Gate records of the later stages, FPGA run logs |
| Open release v1 | Every `Must` PR verified in simulation, synthesis analysis or on FPGA; release audit for PR-008 | Gate records, traceability matrix, release audit |

## 6. Requirement quality review

| Check | Result |
| --- | --- |
| One `shall` and one measurable acceptance criterion per row | pass |
| Every `Must` MR covered (`npu-trace matrix`) | pass |
| No architecture choices in the PRD (MAC count and buffer size are left to the SRS and PPA budget) | pass |
| Every number tagged | pass |

## 7. Open issues

- OI-01: the 28 nm-class [A3] reference library for PR-005 and PR-012 is a stand-in for "any process"; owner chief-architect; before the later architecture gate; RISK-007.

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r1: WL targets and sizing check.

## Assumptions

- [A1] Frame-rate targets copied from WL-01, WL-03 and WL-05 [S1].
- [A2] Accuracy targets copied from WL-02, WL-04 and WL-06 [S1].
- [A3] Area cap set by the product manager for a low-cost IoT SoC: under about one tenth of a small SoC die; 28 nm-class stands in for "any process".
- [A4] DRAM traffic cap copied from WL-08 [S1].
- [A5] Energy target copied from WL-07 [S1].
