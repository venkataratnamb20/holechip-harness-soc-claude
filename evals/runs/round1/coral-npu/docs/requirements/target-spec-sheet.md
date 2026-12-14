# Wren open NPU target specification

**Product:** Wren open NPU IP for wearable, hearable and IoT SoCs
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Target
**Owner:** chief-architect
**Derived from:** `docs/requirements/srs.md`, `docs/requirements/ppa-budget.md`, `docs/competition/scorecard.md`
**Chief-architect review:** PPA budget and this sheet reviewed and accepted by chief-architect on 2026-12-14; decisions in ADR-0001, ADR-0002 and ADR-0003.

> Target specification: every value is a design target traced to a `REQ-` ID, not a measured limit. Production values are for the base configuration at the 22 nm-class [A2] reference node; partner silicon characterisation turns them into datasheet values.

## 1. Key features

- Open, royalty-free RTL, compiler and runtime under an OSI-approved licence (SPEC-034).
- Standard RISC-V core programmed in plain C with upstream compilers, plus vector and matrix datapaths (SPEC-001, SPEC-033).
- One MLIR-based compiler path from TensorFlow Lite, JAX and PyTorch (SPEC-033).
- Always-on keyword spotting at no more than 10 [A4] uJ and visual wake words at no more than 100 [A4] uJ per inference at the NPU core (SPEC-021, SPEC-022).
- Memory protection and a capability-based memory-safety option (SPEC-035).
- Pilot test die on IHP SG13G2 proving the engine bit-exact (SPEC-501 to SPEC-514).

## 2. Block diagram

```mermaid
flowchart LR
  HOST["SoC host CPU"] -->|AXI4 subordinate| CTRL["Control registers"]
  CTRL --> CORE["RISC-V scalar core (RV32IMF)"]
  CORE --> VEC["Vector unit"]
  CORE --> MAT["Matrix datapath (256 INT8 MACs)"]
  CORE --> ITCM["Instruction memory 32 KB"]
  VEC --> DTCM["Data memory 512 KB"]
  MAT --> DTCM
  DMA["DMA"] -->|AXI4 manager| SOCMEM[("Partner SoC memory")]
  DMA --> DTCM
  JTAG["JTAG debug (gated)"] --> CORE
  PMP["Memory protection"] --> CORE
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | Scalar core instruction set | — | RV32IMF with the standard RISC-V vector extension | — | — | plain C, upstream toolchains | REQ-SW-001, REQ-NUM-003 | [A1] | Medium |
| SPEC-002 | Compute | Peak dense INT8 compute | 256 [A2] | — | — | GOPS | base configuration at 500 [A2] MHz | REQ-PERF-002 | [A2] | Medium |
| SPEC-003 | Compute | Matrix MACs per cycle, base configuration | — | 256 [A2] | — | MACs/cycle | INT8 | REQ-PERF-002 | [A2] | Medium |
| SPEC-004 | Compute | Visual-wake-word latency, WL-03 | — | — | 10 [A4] | ms | WL-03 settings, 500 [A2] MHz | REQ-PERF-001 | WL-03 | Medium |
| SPEC-005 | Compute | Visual-wake-word throughput, WL-03 | 30 [A3] | — | — | inferences/s | WL-03 settings | REQ-PERF-006 | [A3] | Medium |
| SPEC-006 | Compute | Small-model decode, WL-08 | 10 [A4] | — | — | tokens/s | weights in partner SoC memory at REQ-MEM-003 bandwidth | REQ-PERF-003 | WL-08 | Low |
| SPEC-007 | Compute | Small-model time to first token, WL-09 | — | — | 1000 [A4] | ms | 128 [A4] prompt tokens | REQ-PERF-004 | WL-09 | Low |
| SPEC-008 | Compute | Speech real-time factor, WL-12 | — | — | 0.5 [A4] | ratio | 30 [A4] s chunks | REQ-PERF-005 | WL-12 | Low |
| SPEC-009 | Compute | Configuration scaling | 4 [A5] | — | — | x base MAC count | same ISA and compiler interface | REQ-PERF-009 | [A5] | Medium |
| SPEC-010 | Numerics | Data types | — | INT8 weights and activations with 32-bit accumulation; INT4 weights; FP32 scalar | — | — | ADR-0002 | REQ-NUM-001, REQ-NUM-002, REQ-NUM-003 | [A6] | High |
| SPEC-011 | Numerics | Keyword-spotting accuracy, WL-02 | 90 [A4] | — | — | % top-1 | Speech Commands v2 | REQ-NUM-004 | WL-02 | Medium |
| SPEC-012 | Numerics | Visual-wake-word accuracy, WL-05 | 80 [A4] | — | — | % top-1 | VWW dataset | REQ-NUM-005 | WL-05 | Medium |
| SPEC-013 | Numerics | Small-model accuracy, WL-11 | 99 [A4] | — | — | % of BF16 | task benchmark | REQ-NUM-006 | WL-11 | Low |
| SPEC-014 | Numerics | Transformer operators on the NPU | — | softmax, layer normalisation, GELU | — | — | WL-08 and WL-12 | REQ-NUM-007 | [A6] | Medium |
| SPEC-015 | Memory | Tightly coupled data memory | 512 [A7] | — | — | KB | base configuration | REQ-MEM-001 | [A7] | High |
| SPEC-016 | Memory | Tightly coupled instruction memory | 32 [A7] | — | — | KB | base configuration | REQ-MEM-002 | [A7] | High |
| SPEC-017 | Memory | Sustained external read bandwidth | 1.35 [A8] | — | — | GB/s | AXI4 manager at 500 [A2] MHz | REQ-MEM-003 | [A8] | Medium |
| SPEC-018 | Interfaces | Memory port | — | AMBA AXI4 manager, 128-bit | — | — | ADR-0003 | REQ-IF-001 | [A9] | High |
| SPEC-019 | Interfaces | Control port | — | AMBA AXI4 subordinate, 32-bit | — | — | ADR-0003 | REQ-IF-002 | [A9] | High |
| SPEC-020 | Interfaces | Host interrupt | — | level interrupt on completion or fault | — | — | — | REQ-IF-003 | [A9] | High |
| SPEC-021 | Power | Keyword-spotting energy, WL-01 | — | — | 10 [A4] | uJ | NPU core, WL-01 settings, typical corner | REQ-PWR-001 | WL-01 | Low |
| SPEC-022 | Power | Visual-wake-word energy, WL-04 | — | — | 100 [A4] | uJ | NPU core, WL-04 settings | REQ-PWR-002 | WL-04 | Low |
| SPEC-023 | Power | Active power at full matrix utilisation | — | — | 100 [A10] | mW | 500 [A2] MHz, typical corner | REQ-PWR-003 | [A10] | Medium |
| SPEC-024 | Power | Peak INT8 efficiency | 3 [A11] | — | — | TOPS/W | SPEC-002 at SPEC-023 | REQ-PWR-004 | COMP-stmicroelectronics-stm32n6-neural-art | Low |
| SPEC-025 | Power | Idle power, clocks gated | — | — | 1 [A12] | mW | all state kept | REQ-PWR-005 | [A12] | Low |
| SPEC-026 | Power | Retention power | — | — | 0.05 [A12] | mW | memories retained | REQ-PWR-005 | [A12] | Low |
| SPEC-027 | Power | Small-model energy per token, WL-10 | — | — | 15 [A4] | mJ | NPU plus external memory traffic | REQ-PWR-006 | WL-10 | Low |
| SPEC-028 | Thermal | Junction temperature range for timing signoff | -40 [A13] | — | 125 [A13] | °C | REQ-CLK-001 clock | REQ-REL-001 | [A13] | Medium |
| SPEC-029 | Process | Reference node for production targets | — | 22 nm-class low-power node | — | — | chosen in an ADR before G3 | REQ-PROC-002 | [A2] | Low |
| SPEC-030 | Package | Deliverable form | — | synthesizable SystemVerilog, memories behind replaceable wrappers | — | — | partner integrates | REQ-PKG-001 | [A14] | High |
| SPEC-031 | Area | Base configuration area including memories | — | — | 1.5 [A15] | mm² | 22 nm-class node | REQ-AREA-001 | [A15] | Low |
| SPEC-032 | Clock | Core clock | 500 [A2] | — | — | MHz | typical corner | REQ-CLK-001 | [A2] | Low |
| SPEC-033 | Software | Toolchain and compiler | — | upstream RISC-V GCC or LLVM; MLIR-based compiler importing TensorFlow Lite, JAX and PyTorch; bare-metal run-to-completion runtime | — | — | — | REQ-SW-001, REQ-SW-002, REQ-SW-003 | [S1] | Medium |
| SPEC-034 | Software | Licence | — | royalty-free, OSI-approved open source | — | — | RTL, compiler, runtime | REQ-SW-004 | [A14] | High |
| SPEC-035 | Security | Memory protection and safety | — | RISC-V PMP on all NPU accesses; capability-based memory-safety option | — | — | — | REQ-SEC-001, REQ-SEC-002 | [A16] | Medium |
| SPEC-036 | Security | Debug lock | — | external debug disabled unless debug-enable is asserted | — | — | — | REQ-SEC-003 | [A16] | Medium |
| SPEC-037 | Reliability | Local memory error detection | — | parity, configuration option | — | — | — | REQ-REL-002 | [A16] | Medium |
| SPEC-038 | Debug | Debug port | — | RISC-V external debug over IEEE 1149.1 | — | — | — | REQ-DBG-001 | [A9] | High |
| SPEC-039 | Debug | Performance counters | — | cycles, retired instructions, MAC-active cycles | — | — | — | REQ-DBG-002 | [A9] | High |
| SPEC-040 | Software | Public benchmark results | — | MLPerf Tiny keyword spotting and visual wake words | — | — | reference configuration | REQ-SW-005 | [S2] | Medium |

## 4. Pilot tile target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Process | Pilot process and run | — | IHP SG13G2 open PDK, Europractice open-source MPW | — | — | ADR-0001 | REQ-PROC-001 | [A17] | High |
| SPEC-502 | Area | Pilot die area | — | — | 4 [A17] | mm² | — | REQ-AREA-002 | [A17] | Medium |
| SPEC-503 | Clock | Pilot core clock | 50 [A18] | — | — | MHz | typical corner | REQ-CLK-002 | [A18] | Low |
| SPEC-504 | Compute | Pilot matrix MACs per cycle | — | 16 [A18] | — | MACs/cycle | INT8 | REQ-PERF-008 | [A18] | Medium |
| SPEC-505 | Compute | Pilot cycles per WL-14 inference | — | — | 500000 [A18] | cycles | RTL simulation | REQ-PERF-007 | WL-14 | Low |
| SPEC-506 | Memory | Pilot on-die SRAM | 64 [A18] | — | — | KB | program and data | REQ-MEM-004 | [A18] | Medium |
| SPEC-507 | Numerics | Golden-model agreement, WL-14 | 100 [A4] | — | — | % of outputs | every WL-14 vector | REQ-NUM-008 | WL-14 | High |
| SPEC-508 | Interfaces | Pilot host link | — | SPI mode 0 target | 10 [A19] | MHz | bring-up board | REQ-IF-004 | [A19] | Medium |
| SPEC-509 | Power | Pilot core power | — | — | 50 [A18] | mW | WL-14 at the pilot clock | REQ-PWR-008 | [A18] | Low |
| SPEC-510 | Package | Pilot package | — | run organiser's sample package on a bring-up board | — | — | — | REQ-PKG-002 | [A17] | Medium |
| SPEC-511 | Debug | Pilot debug | — | RISC-V external debug over IEEE 1149.1 | 10 [A19] | MHz | — | REQ-DBG-001 | [A19] | Medium |
| SPEC-512 | Reliability | Pilot characterisation ambient | — | 25 [A20] | — | °C | laboratory | REQ-REL-003 | [A20] | High |
| SPEC-513 | Software | Pilot toolchain | — | same upstream toolchain and compiler as production | — | — | — | REQ-SW-001 | [A1] | High |
| SPEC-514 | Power | Pilot states | — | active, clock-stopped, reset, off | — | — | power-states.md | REQ-PWR-009 | [A18] | Medium |

## 5. Comparison with top competitors

Top competitors by adjusted total in `docs/competition/scorecard.md`. Competitor values are as published and not normalised to our workloads unless stated.

| Parameter | OURS (target) | COMP-ceva-neupro-nano-npn64 | COMP-arm-ethos-u85 | COMP-stmicroelectronics-stm32n6-neural-art |
| --- | --- | --- | --- | --- |
| Licence | royalty-free open source (SPEC-034) | licensed IP [S3] | licensed IP [S3] | proprietary device [S3] |
| Peak INT8 compute | 256 GOPS (SPEC-002) [A2] | 64 MACs per cycle, clock not stated [S3] | 256 GOPS in the 128-MAC configuration [S3] | 600 GOPS claimed [S3] |
| Efficiency | 3 TOPS/W target (SPEC-024) [A11] | not stated [S3] | not stated [S3] | 3 TOPS/W claimed [S3] |
| Programming model | plain C on standard RISC-V (SPEC-001) | vendor SDK [S3] | vendor toolchain [S3] | vendor tools [S3] |

## 6. Open items

| ID | Question | Owner | Due gate | Risk |
| --- | --- | --- | --- | --- |
| OI-01 | Confirm energy targets SPEC-021 and SPEC-022 with an S4 power model at the reference node | chief-architect | G3 | RISK-008 |
| OI-02 | Choose the reference node by ADR (SPEC-029) | chief-architect | G3 | RISK-008 |
| OI-03 | Confirm PyTorch import coverage (SPEC-033) | product-manager | G3 | RISK-011 |

## 7. Revision history

| Revision | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-14 | First target sheet from SRS 0.1 and PPA budget 0.1 |

## Sources

- [S1] IREE project documentation index (opensecura mirror revision), read 2026-12-14: MLIR-based compiler importing TensorFlow, TensorFlow Lite and JAX; bare-metal runtime; RISC-V CPU target. PyTorch import is a target of this product, not shown on that revision. https://opensecura.googlesource.com/3p/openxla/iree/+/ec9d9f133a98c894258c085bfffcd724abd7234b/docs/website/docs/index.md
- [S2] C. Banbury et al., "MLPerf Tiny Benchmark", arXiv:2106.07597v4, 2021-08-24. https://arxiv.org/pdf/2106.07597
- [S3] Project file `docs/competition/competitors.md`, revision r1.

## Assumptions

- [A1] Core ISA from MR-006 and REQ-NUM-003: standard RISC-V with the F and vector extensions.
- [A2] Production reference node, clock and peak compute from SRS assumptions A1 and A2.
- [A3] Vision throughput from SRS assumption A19.
- [A4] Workload targets copied from the SRS rows, which cite the workload catalogue.
- [A5] Scaling range from SRS assumption A18.
- [A6] Numerics decision ADR-0002.
- [A7] Local memory sizes from SRS assumptions A8 and A9.
- [A8] External bandwidth from SRS assumption A10.
- [A9] Interface and debug choices from ADR-0003 and the interface spec.
- [A10] Active power cap from SRS assumption A3 and the PPA budget root.
- [A11] Efficiency target from SRS assumption A4 (parity with the best competitor claim).
- [A12] Idle and retention limits from power-states.md assumptions A2 and A4.
- [A13] Junction range from SRS assumption A16.
- [A14] Deliverable form and licence from MR-008 and MR-009.
- [A15] Area cap from SRS assumption A6 and the PPA budget root.
- [A16] Security and reliability options from MR-010.
- [A17] Pilot process, run and area from ADR-0001.
- [A18] Pilot parameters from SRS assumptions A11 to A15.
- [A19] Pilot IO rate cap from interfaces.md assumption A7.
- [A20] Laboratory ambient from SRS assumption A22.
