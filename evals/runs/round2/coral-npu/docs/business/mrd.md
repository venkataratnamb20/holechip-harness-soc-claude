# Market requirements document: Wren open NPU IP

**Project:** wren
**Revision:** r2
**Date:** 2026-12-14
**As of:** 2025-01-01; every external source is dated on or before it, or its dated item is
**Status:** Draft
**Owner:** product-manager

## Product vision

An open, royalty-free RISC-V NPU IP that lets always-on, battery-powered devices run sensing, audio, vision and small transformer models at the lowest energy per inference, programmed in plain C and compiled from mainstream frameworks by an open toolchain (IDEA-01) [S1].

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| Wearable and hearable SoC | IDEA-01, IDEA-02 | SoC architect at an earbud, watch or glasses chip vendor | Energy per inference, always-on power, area, licence terms, compiler |
| IoT microcontroller and sensor SoC | IDEA-01 | MCU product line architect | Area, always-on power, RISC-V fit, toolchain, cost |
| ML developers on those devices | IDEA-01 | Embedded ML engineer | Framework import, operator coverage, debug, no hand porting |

## Use cases

- Always-on keyword spotting and ambient sensing on a coin-cell or earbud battery (WL-01, WL-06, WL-15).
- Person detection and small-image classification on glasses and cameras (WL-03, WL-08).
- Speech enhancement in hearables (WL-10).
- On-device intent and short replies with small transformers (WL-11, WL-13).
- Compiling a framework model to the device without hand edits (WL-16).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Run always-on keyword spotting and sensing inside an average NPU power of about 1 mW | Wearable and hearable SoC | Must | WL-01, WL-06, WL-15, [S1] |
| MR-002 | Lowest energy per inference on the standard tiny-ML tasks | All | Must | WL-01, WL-03, WL-06, [S2] |
| MR-003 | Keep accuracy close to the full-precision model after INT8 quantisation | All | Must | WL-02, WL-05, WL-07, WL-09 |
| MR-004 | Run vision models for person detection at interactive latency | Wearable and hearable SoC | Must | WL-03, WL-04 |
| MR-005 | Run small transformer encoders and a 100M-class decoder on device | Wearable and hearable SoC | Should | WL-11, WL-13, [S1] |
| MR-006 | Compile models from TensorFlow, PyTorch and JAX through an open toolchain without hand edits | ML developers on those devices | Must | WL-16, [S1], [S3] |
| MR-007 | Program the control core in plain C with run-to-completion execution and standard RISC-V tools | ML developers on those devices | Must | [S1], IDEA-01 |
| MR-008 | Royalty-free open licence for RTL, compiler and documentation | All | Must | [S1], IDEA-01 |
| MR-009 | Integrate as synthesisable IP on a standard on-chip bus with a small area | Wearable and hearable SoC | Must | IDEA-01, IDEA-02 |
| MR-010 | Security and memory safety designed in, isolating models and data | All | Should | [S1], IDEA-07 |
| MR-011 | Scale the same architecture to larger configurations without changing the software | All | Should | [S1], IDEA-05 |
| MR-012 | Prove correctness on an FPGA reference platform before partner tape-out | All | Must | WL-17, IDEA-02 |
| MR-013 | Run real-time speech enhancement in hearables | Wearable and hearable SoC | Could | WL-10 |

## Differentiators

- Licence terms and openness (scorecard lead): royalty-free open RTL and compiler; OURS leads every licensed competitor by seven points and COMP-nvidia-nvdla by one on that criterion [S4].
- Open compiler from mainstream frameworks (lead over the open-IP subset): the MR-006 target scores 8 against 3 for COMP-nvidia-nvdla and equals COMP-arm-ethos-u85 [S4]; built on IREE [S3] (WL-16).
- One open RISC-V ISA for control, vector and matrix, programmed in plain C (non-scorecard axis: openness of the programming model): the licensed blocks need a host core or a proprietary NPU ISA [S4] (MR-007).
- Always-on without a host core (lead over a named subset): OURS ties COMP-ceva-neupro-nano-npn64 and leads COMP-arm-ethos-u85, COMP-cadence-neo-npu, COMP-sifive-intelligence-x390 and COMP-nvidia-nvdla on always-on power [S4] (MR-001, WL-15). The energy-per-inference target is parity, not a lead, until S4 backs it.

Agreed by product-manager on 2026-12-14 from docs/competition/competitive-brief.md.

## Constraints

- The FPGA pilot proves correctness (WL-17); power, area and frequency targets assume the partner's modern node and are confirmed only on partner silicon (ADR-0001).
- No royalty income: value is adoption and displaced fees (business-case.md).

## Out of scope

- Training; LLMs beyond the 100M to 1B class; datacenter or phone-class TOPS [S1].

## Questions for S2

- Which licensed NPUs publish energy per inference on the tiny-ML tasks, and at what values?
- Does any open-source NPU at the as-of date ship with a full compiler from mainstream frameworks?
- Which competitors support transformers in microcontroller-class IP?

## Revision history

| Revision | Date | Stage | Change |
| --- | --- | --- | --- |
| r1 | 2026-12-14 | S1 | Draft from ideation, market sizing and the workload catalogue |
| r2 | 2026-12-14 | S2 | Differentiators confirmed or replaced with COMP- evidence from the scorecard; energy moved from lead to parity |

## Sources

- [S1] Project Wren concept brief, concept date 2025 (project input `brief.md`).
- [S2] Project file `docs/business/ideation.md`, revision r1 (2026-12-14): licensed edge NPU IP from Arm, Ceva and Cadence with their own toolchains; MLPerf Tiny tasks.
- [S3] IREE project page, https://iree.dev/ (accessed 2026-12-14; dated item used: LF AI & Data sandbox project since 2024-05-23): MLIR-based compiler from JAX, ONNX, PyTorch and TensorFlow to RISC-V and bare metal.

- [S4] Project file `docs/competition/competitive-brief.md` and `docs/competition/scorecard.md`, revision r1 (2026-12-14): weighted totals, gap table and threats.

## Assumptions

- [A1] Always-on budget of about 1 mW from WL-15 in the workload catalogue (its assumption A10).
