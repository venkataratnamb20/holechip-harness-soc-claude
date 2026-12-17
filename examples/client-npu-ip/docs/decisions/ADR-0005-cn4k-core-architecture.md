# ADR-0005: CN-4K core architecture

- Status: Proposed
- Date: 2026-12-16 (revised 2026-12-17 after the independent architecture review)
- Deciders: chief-architect, with architecture-researcher and performance-modeler; to be accepted by the user at G3
- Stage: S4
- Related: CAND-01, CAND-02, CAND-03, CAND-04, DP-01, DP-07, DP-51, REQ-PERF-001, REQ-PERF-003, REQ-PERF-009, REQ-PERF-011, REQ-PERF-012, REQ-NUM-008, REQ-NUM-009, REQ-AREA-001, REQ-IF-001, REQ-CLK-001, RISK-015, RISK-016, RISK-017, RISK-018, ADR-0006, ADR-0007, ADR-0008

## Context

- S4 must choose the CN-4K core architecture from the state of the art and prove it meets the frozen specification.
- The survey (CLIENTNPUIP-AP-SOTA-SURVEY) found three non-GEMM approaches (fixed-function engines, programmable vector units, none) and three organisations (one systolic array, replicated engines around a shared scratchpad, programmable vector cores).
- The workload analysis shows WL-01 decode is bound by system-memory bandwidth at 3.866 operations per byte, while prefill and ResNet-50 are compute-bound (RUN-9db2c733be).
- The SRS fixes [S1]:
  - 4096 INT8 MACs per cycle and at least 10.24 TOPS at 1.25 GHz (REQ-PERF-001, REQ-CLK-001; SPEC-070 fixes the clock at 1.25 GHz);
  - two 256-bit AXI4 managers (REQ-IF-001);
  - 1.5 mm² with 2048 KiB of SRAM (REQ-AREA-001, REQ-MEM-001);
  - a four-core configuration of at least 40.96 TOPS (REQ-PERF-011);
  - a 16-MAC pilot slice in a 4x2 Tiny Tapeout tile (REQ-PERF-012, REQ-AREA-002).
- G3 needs every KPI to pass with at least a 10% margin, an exact target excepted, at a design point no faster than the specification [S2].
- Without a decision the architecture spec, ISA and S5 micro-architecture cannot start.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A (CAND-01) | Weight-stationary 64x64 systolic array of 4x4 tiles at the specified 1.25 GHz, 48-bit read-out with group scales and per-channel requantisation, fixed-function non-GEMM engines, decoupled descriptor DMA, two AXI4 managers, small RISC-V control processor (DP-01) | Weighted total 8.20; every KPI passes at the specified clock (RUN-88287e66a5, RUN-ff56ea4679, RUN-694b72f96f); 1.239 mm² of modelled die; the 4x4 tile is the pilot slice; four cores give 40.96 TOPS (DP-07) | Non-GEMM operators fixed at tape-out; contexts time-share one array | CLIENTNPUIP-AP-ARCHITECTURE-SELECTION; REF-tpu-v1, REF-gemmini, REF-nvdla-small, REF-vta, REF-arm-ethos-u85 |
| B (CAND-02) | Sixteen programmable RISC-V vector cores with matrix units (DP-03) | Any operator in software | At the same clock, first tokens of 147.4 and 1065 ms, 738.6 WL-11 inferences/s and 1.316 mm² (RUN-08a454b4ed); no core fits the pilot tile; total 6.92 | REF-coral-npu, REF-mxgemmini |
| C (CAND-03) | Four 32x32 engines with a vector DSP each around a shared scratchpad, per-engine gating (DP-04) | Programmable non-GEMM; engines partitioned between contexts; models like A on every workload; total 8.05 | 0.0455 mm² more die (RUN-08a454b4ed); a vector DSP does not fit the pilot tile | REF-intel-npu4, REF-amd-xdna2 |
| D (CAND-04) | Option A with four AXI4 managers (DP-05) | Doubles decode to 63.5 tokens/s (RUN-08a454b4ed) | Breaks REQ-IF-001; decode already has 164.9% margin; total 7.30 | CLIENTNPUIP-AP-DESIGN-SPACE |
| E (do nothing) | Leave the architecture open | — | No architecture spec, ISA or S5 plan; G3 cannot pass | — |

## Decision

We choose option A (CAND-01 at DP-01). It has the best weighted total against criteria that follow the SRS priorities and all cite REQ- IDs. It passes every production KPI at the specified 1.25 GHz, peak throughput as an exact target. It has the smallest die, and its 4x4 tile is exactly the pilot slice that ADR-0001 fits in the 4x2 tile. Option C is the fallback. The operating point and number formats are in ADR-0006, the pilot's shared multiplier in ADR-0007, and the four-core configuration and final feature set in ADR-0008.

## Consequences

- **Positive.**
  - One array, one compiler target.
  - The pilot (DP-51) proves the production PE, the INT4-weight mode and the fixed-point softmax and RMSNorm bit-exact.
  - Decode holds 16.89 tokens/s even on a 34 GB/s licensee memory system (DP-06, RUN-08a454b4ed), which answers RISK-016's S4 action.
- **Negative, accepted trade-offs.**
  - Non-GEMM operators beyond the BLK-nonlinear set run on the control processor.
  - The two contexts share the array by time slicing.
  - Peak throughput meets REQ-PERF-001 exactly, with no margin: the frozen clock and MAC count define it.
- **Follow-ups.**
  - CLIENTNPUIP-AP-ARCHITECTURE-SPEC for DP-01, and CLIENTNPUIP-AP-ISA.
  - RISK-017: ResNet-50 needs a sustained convolution utilisation of at least 0.479, and the client-utilisation corner fails (RUN-7f9fd6d777).
  - RISK-021: REQ-PWR-001 at full activity holds only up to about 0.14 pJ per operation (RUN-29f1215f32).
  - A cycle-level cross-check of the array in S6, to replace the mapping's system factor (RISK-017).
- **How to revisit.**
  - A cycle-level convolution utilisation below 0.479 (RISK-017).
  - Reference synthesis that cannot close 1.25 GHz on the 5 nm-class node, or that measures more than about 0.14 pJ per operation (RISK-015, RISK-021).
  - A licensee requirement for new non-GEMM operators after tape-out, or for more than two isolated contexts (then option C).

## Revisions

- 2026-12-17: after the independent architecture review, DP-01 moved from a 1.4 GHz design clock to the specified 1.25 GHz (ADR-0006). Every number was re-run with engine version 3, and the selection weights were set from the SRS priorities. The decision stands.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-PERF-001, REQ-PERF-011, REQ-CLK-001, REQ-IF-001, REQ-AREA-001, REQ-MEM-001, REQ-PERF-012, REQ-AREA-002; project file `docs/product-research/requirements/target-spec-sheet.md`: SPEC-070.
- [S2] The G3 gate definition of the npu harness as applied to this project by `npu-gate check G3` (`kpis_met` with `kpi_margin_pct` of 10, the exact-target exemption and the specified-operating-point rule).
