# Wren target specification

**Product:** Wren, open RISC-V NPU IP for always-on edge devices
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Target
**Owner:** chief-architect
**Derived from:** `docs/requirements/srs.md`, `docs/requirements/ppa-budget.md`, `docs/requirements/power-states.md`, `docs/requirements/interfaces.md`, `docs/competition/scorecard.md`
**Sign-off:** Signed off by chief-architect on 2026-12-14: every number below is copied from the files above; no new numbers.

## 1. Key features

- Three tiers in one open RISC-V IP: scalar control core running plain C (RV32 with F), vector unit and a 256-MAC INT8 matrix engine, 512 GOPS peak at 1 GHz [S1].
- Always-on average of 1 mW or less on WL-15; 10 µJ or less per keyword-spotting inference (WL-01) [S1].
- 256 KiB data and 16 KiB instruction memory in the reference configuration, 64 to 1024 KiB data memory as an option [S1].
- AXI4 manager (128-bit) and subordinate (32-bit), one interrupt and one wake line [S4].
- Open compiler from TensorFlow, PyTorch and JAX; Apache 2.0, royalty-free [S1].

## 2. Block diagram

```text
            AXI4 subordinate (32-bit)        AXI4 manager (128-bit)
                    |                                ^
                    v                                |
   +--------------------------------------------------------------+
   |  Scalar control core (RV32 + F, PMP, debug)  <-- JTAG         |
   |        |                    |                                  |
   |   Vector unit         Matrix engine (256 INT8 MACs)            |
   |        \____________________/                                  |
   |     Data memory 256 KiB | Instruction memory 16 KiB | DMA      |
   +--------------------------------------------------------------+
        interrupt -->                                   <-- wake
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | Peak INT8 dense throughput | 512 [S1] | — | — | GOPS | 256 MACs at 1 GHz [S1] | REQ-PERF-001 | [S1] | Low |
| SPEC-002 | Clock | Core clock | — | 1 [S1] | — | GHz | typical corner, 22 nm-class partner node | REQ-CLK-001 | [S1] | Low |
| SPEC-003 | Compute | Latency, WL-03 | — | — | 10 [S1] | ms | WL-03, including wake and input DMA | REQ-PERF-002 | [S2] | Low |
| SPEC-004 | Compute | Latency, WL-11 | — | — | 50 [S1] | ms | WL-11 | REQ-PERF-003 | [S1] | Low |
| SPEC-005 | Compute | Decode, WL-13 | 10 [S1] | — | — | tokens/s | WL-13 INT4 weights over the AXI manager | REQ-PERF-004 | [S2] | Low |
| SPEC-006 | Power | Average power, WL-15 duty cycle | — | — | 1 [S1] | mW | WL-15 | REQ-PWR-001 | [S2] | Low |
| SPEC-007 | Power | Energy per inference, WL-01 | — | — | 10 [S1] | µJ | WL-01 | REQ-PWR-002 | [S2] | Low |
| SPEC-008 | Power | Energy per inference, WL-03 | — | — | 100 [S1] | µJ | WL-03 | REQ-PWR-003 | [S2] | Low |
| SPEC-009 | Power | Peak active power | — | — | 100 [S2] | mW | matrix engine fully loaded at 1 GHz [S1] | REQ-PWR-004 | [S2] | Low |
| SPEC-010 | Power | Idle power | — | — | 0.5 [S3] | mW | clocks gated, memories powered | REQ-PWR-005 | [S3] | Low |
| SPEC-011 | Power | Retention power | — | — | 0.1 [S3] | mW | logic gated, data memory retained | REQ-PWR-006 | [S3] | Low |
| SPEC-012 | Power | Power states | — | Active, Idle, Retention, Off | — | — | limits in power-states.md | REQ-PWR-005, REQ-PWR-006 | [S3] | Medium |
| SPEC-013 | Power | Speech enhancement power, WL-10 | — | — | 5 [S1] | mW | WL-10 in real time | REQ-PWR-007 | [S1] | Low |
| SPEC-014 | Area | Reference configuration area | — | — | 1.0 [S2] | mm² | 22 nm-class node, memories included | REQ-AREA-001 | [S2] | Low |
| SPEC-015 | Memory | Data memory, reference configuration | — | 256 [S2] | — | KiB | — | REQ-MEM-001 | [S2] | High |
| SPEC-016 | Memory | Instruction memory, reference configuration | — | 16 [S2] | — | KiB | — | REQ-MEM-001 | [S2] | High |
| SPEC-017 | Memory | Data memory option range | 64 [S1] | — | 1024 [S1] | KiB | configuration option | REQ-MEM-003 | [S1] | Medium |
| SPEC-018 | Memory | Sustained AXI reads | 1.0 [S2] | — | — | GB/s | AXI manager streaming | REQ-MEM-002 | [S2] | Low |
| SPEC-019 | Numerics | Matrix formats | — | INT8 weights × INT8 or INT16 activations, INT32 accumulate; INT4 weights | — | — | — | REQ-NUM-001, REQ-NUM-002 | [S6] | Medium |
| SPEC-020 | Numerics | Scalar floating point | — | RISC-V F (FP32) | — | — | — | REQ-NUM-003 | [S6] | High |
| SPEC-021 | Numerics | Quantised accuracy | — | meets WL-02, WL-05, WL-07 and WL-09 | — | — | compiled models | REQ-NUM-004 | [S1] | Low |
| SPEC-022 | Interfaces | Memory port | — | AXI4 manager, 128-bit data [S4] | — | — | — | REQ-IF-001 | [S4] | High |
| SPEC-023 | Interfaces | Control port | — | AXI4 subordinate, 32-bit data [S4] | — | — | — | REQ-IF-002 | [S4] | High |
| SPEC-024 | Interfaces | Interrupt and wake | — | one interrupt, one wake input | — | — | — | REQ-IF-003 | [S4] | High |
| SPEC-025 | Software | Compile coverage, WL-16 zoo | 90 [S1] | — | — | % | TensorFlow, PyTorch, JAX; no hand edits | REQ-SW-001 | [S1] | Low |
| SPEC-026 | Software | C toolchains | — | upstream RISC-V GCC and LLVM | — | — | — | REQ-SW-002 | [S1] | High |
| SPEC-027 | Software | Licence | — | Apache 2.0, royalty-free | — | — | RTL, compiler, simulator, documentation | REQ-SW-003 | [S1] | High |
| SPEC-028 | Software | Simulator agreement with RTL | — | bit-exact | — | — | WL-17 suite | REQ-SW-004 | [S1] | Medium |
| SPEC-029 | Security | Memory protection | 16 [S1] | — | — | PMP regions | control core | REQ-SEC-001 | [S1] | Medium |
| SPEC-030 | Security | Memory-safety option | — | capability-based extension, configuration option | — | — | — | REQ-SEC-002 | [S1] | Low |
| SPEC-031 | Debug | Debug access | — | RISC-V external debug over JTAG | — | — | — | REQ-DBG-001 | [S4] | High |
| SPEC-032 | Process | RTL form | — | vendor-neutral synthesisable SystemVerilog, open lint clean | — | — | — | REQ-PROC-002 | [S1] | High |

## 4. Pilot target (FPGA)

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Area | FPGA logic | — | — | 150000 [S2] | LUTs | reference configuration on board A | REQ-AREA-002 | [S2] | Low |
| SPEC-502 | Clock | FPGA core clock | 50 [S1] | — | — | MHz | board A | REQ-CLK-002 | [S1] | Medium |
| SPEC-503 | Numerics | Golden-model agreement | 100 [S1] | — | — | % | WL-17: WL-01 and WL-03 test vectors | REQ-PROC-001 | [S1] | High |

## 5. Categories not covered

| Scope | Category | Status | Reason |
| --- | --- | --- | --- |
| Production | Package | n/a | Soft IP; the partner's SoC package applies |
| Production | Reliability | n/a | Qualification belongs to the partner's SoC |
| Pilot | Power | n/a | FPGA power carries no product target (ADR-0001) |

## 6. Comparison with top competitors

Values from `docs/competition/scorecard.md` (adjusted totals) and `docs/competition/benchmarks.md` [S5].

| Metric | OURS (target) | COMP-ceva-neupro-nano-npn64 | COMP-arm-ethos-u85 | Basis |
| --- | --- | --- | --- | --- |
| Adjusted scorecard total | 5.25 [S5] | 5.40 [S5] | 4.90 [S5] | Embedded profile weights |
| Peak INT8 at 256 MACs | 0.512 TOPS [S5] | n/a | 0.512 TOPS, derived [S5] | BM-01, BM-08 |
| Licence | Apache 2.0, royalty-free | commercial | commercial | Scorecard licence criterion |

## 7. Open items

- OI-01: read Ceva and Syntiant energy-per-inference results and confirm SPEC-007; owner product-manager; before S4 (RISK-010).
- OI-02: technology anchors for the partner node (SRAM density, leakage) to firm SPEC-010, SPEC-011 and SPEC-014; owner chief-architect; S4.
- OI-03: budget the entry and exit latencies of power states; owner chief-architect; S4.

## 8. Revision history

| Revision | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-14 | First target from SRS revision 0.1 and budget revision 0.1 |

## Sources

- [S1] Project file `docs/requirements/srs.md`, revision 0.1 (2026-12-14).
- [S2] Project file `docs/requirements/ppa-budget.md`, revision 0.1 (2026-12-14).
- [S3] Project file `docs/requirements/power-states.md`, revision 0.1 (2026-12-14).
- [S4] Project file `docs/requirements/interfaces.md`, revision 0.1 (2026-12-14).
- [S5] Project files `docs/competition/scorecard.md` and `docs/competition/benchmarks.md`, revision r1 (2026-12-14).
- [S6] Project file `docs/decisions/ADR-0002-numeric-formats.md`, Accepted 2026-12-14.

## Assumptions

- [A1] None: this sheet adds no numbers of its own.
