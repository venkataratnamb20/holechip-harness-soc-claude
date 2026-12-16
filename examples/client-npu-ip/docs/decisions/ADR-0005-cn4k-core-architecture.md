# ADR-0005: CN-4K core architecture

- Status: Proposed
- Date: 2026-12-16
- Deciders: chief-architect, with architecture-researcher and performance-modeler; to be accepted by the user at G3
- Stage: S4
- Related: CAND-01, CAND-02, CAND-03, CAND-04, DP-01, DP-51, REQ-PERF-001, REQ-PERF-003, REQ-PERF-009, REQ-PERF-011, REQ-PERF-012, REQ-NUM-008, REQ-NUM-009, REQ-AREA-001, REQ-IF-001, REQ-CLK-001, RISK-015, RISK-016, RISK-017, RISK-018

## Context

S4 must choose the CN-4K core architecture from the state of the art and prove it meets the frozen specification. The survey (CLIENTNPUIP-AP-SOTA-SURVEY) found three non-GEMM approaches (fixed-function engines, programmable vector units, none) and three organisations (one systolic array, replicated engines around a shared scratchpad, programmable vector cores). The workload analysis shows WL-01 decode is bound by system-memory bandwidth at 3.985 operations per byte, while prefill and ResNet-50 are compute-bound (RUN-635189023e). The SRS fixes 4096 INT8 MACs per cycle and at least 10.24 TOPS at 1.25 GHz or faster (REQ-PERF-001, REQ-CLK-001), two 256-bit AXI4 managers (REQ-IF-001), 1.5 mm² with 2048 KiB of SRAM (REQ-AREA-001, REQ-MEM-001) and a 16-MAC pilot slice in a 4x2 Tiny Tapeout tile (REQ-PERF-012, REQ-AREA-002) [S1]. G3 needs every KPI to pass with at least a 10% margin [S2]. Without a decision the architecture spec, ISA and S5 micro-architecture cannot start.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A (CAND-01) | Weight-stationary 64x64 systolic array of 4x4 tiles at a 1.4 GHz design clock, fixed-function non-GEMM engines, requantisation on read-out, decoupled descriptor DMA, two AXI4 managers, small RISC-V control processor (DP-01) | Weighted total 8.10; every KPI passes with at least 12% margin (RUN-127ac47f23); 1.3 mm² modelled; the 4x4 tile is the pilot slice | Non-GEMM operators fixed at tape-out; contexts time-share one array | CLIENTNPUIP-AP-ARCHITECTURE-SELECTION; REF-tpu-v1, REF-gemmini, REF-nvdla-small, REF-vta |
| B (CAND-02) | Sixteen programmable RISC-V vector cores with matrix units (DP-03) | Any operator in software | 8.192 TOPS at 1.0 GHz misses REQ-PERF-001; 500.7 WL-11 inferences/s misses REQ-PERF-009 (RUN-15fde73ddd); total 5.80 | REF-coral-npu, REF-mxgemmini |
| C (CAND-03) | Four 32x32 engines with a vector DSP each around a shared scratchpad, per-engine gating (DP-04) | Programmable non-GEMM; engines partitioned between contexts; total 7.80 | About 0.10 mm² more area [A1]; a vector DSP does not fit the pilot tile | REF-intel-npu4, REF-amd-xdna2 |
| D (CAND-04) | Option A with four AXI4 managers (DP-05) | Doubles decode to 65.59 tokens/s (RUN-15fde73ddd) | Breaks REQ-IF-001; decode already has 173% margin; total 7.20 | CLIENTNPUIP-AP-DESIGN-SPACE |
| E (do nothing) | Leave the architecture open | — | No architecture spec, ISA or S5 plan; G3 cannot pass | — |

## Decision

We choose option A (CAND-01 at DP-01) because it has the best weighted total against criteria that all cite REQ- IDs, passes every production KPI with at least 12% margin at a 1.4 GHz design clock that holds 12% over the REQ-CLK-001 floor, has the smallest area, and its 4x4 tile is exactly the pilot slice that ADR-0001 fits in the 4x2 tile. Option C is the fallback.

## Consequences

- Positive: one array, one compiler target; the pilot (DP-51) proves the production PE, the INT4-weight mode and the fixed-point softmax and RMSNorm bit-exact; decode holds 17.42 tokens/s even on a 34 GB/s licensee memory system (DP-06, RUN-15fde73ddd), which answers RISK-016's S4 action.
- Negative and accepted trade-offs: the 1.4 GHz design clock is above the PPA budget's 1.25 GHz basis, so the reference implementation must close timing with that margin (RISK-015); non-GEMM operators beyond softmax, RMSNorm, GELU, SiLU and RoPE run on the control processor; the two contexts share the array by time slicing.
- Follow-ups: CLIENTNPUIP-AP-ARCHITECTURE-SPEC with the Block, Memory and Partition tables for DP-01; CLIENTNPUIP-AP-ISA; RISK-017 (ResNet-50 needs a sustained utilisation of at least 0.43) and RISK-018 (pilot KPIs cannot carry the G3 margin and are outside the G3 KPI table) in the risk register; a cycle-level cross-check of the 64x64 array before G4.
- How to revisit: a cycle-level utilisation below 0.43 on ResNet-50 (RUN-efc4f093bb), reference synthesis that cannot close 1.4 GHz on the 5 nm-class node (RISK-015), or a licensee requirement for new non-GEMM operators after tape-out or more than two isolated contexts (then option C).

## Assumptions

- [A1] Four vector DSPs and a four-port crossbar, net of the fixed-function non-GEMM unit, about 0.10 mm² on the reference node (CLIENTNPUIP-AP-ARCHITECTURE-SELECTION, assumption A4).

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-PERF-001, REQ-CLK-001, REQ-IF-001, REQ-AREA-001, REQ-MEM-001, REQ-PERF-012, REQ-AREA-002.
- [S2] The G3 gate definition of the npu harness as applied to this project by `npu-gate check G3` (`kpis_met` with `kpi_margin_pct` of 10).
