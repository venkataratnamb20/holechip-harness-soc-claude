# ADR-0008: Four-core configuration and the final S4 feature set

- Status: Proposed
- Date: 2026-12-17
- Deciders: chief-architect, with compiler-engineer, rtl-designer and ml-numerics-engineer; to be accepted by the user at G3 and confirmed at G4 (features final)
- Stage: S4, carried into S5
- Related: DP-07, REQ-PERF-011, REQ-NUM-004, REQ-NUM-008, REQ-NUM-009, REQ-SEC-003, REQ-SW-001, BLK-ctrl, BLK-dma, BLK-ret-sram, BLK-pmu, ADR-0004, ADR-0005, ADR-0006

## Context

- **Four cores.** REQ-PERF-011 (`Must`) asks the IP to support a four-core configuration of at least 40.96 TOPS for Copilot+ PCs, built with the same driver and compiler [S1].
  - Version 0.1 of the performance model carried it with a KPI that multiplied one core's peak by four.
  - The independent architecture review of 2026-12-16 found that KPI contrived and the configuration not architected: no inter-core synchronisation, no core numbering and no memory model.
- **Open features (G4-H1).** The review listed four features as open: the FP16 golden model, the 16-bit non-GEMM path, the firmware load and authentication path (REQ-SEC-003), and the four-core configuration.
- **Absent features.** It also noted that the current state of the art has FP8, MX formats, sparsity and KV-cache compression that CN-4K does not (CLIENTNPUIP-AP-SOTA-SURVEY).

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Four complete CN-4K cores, each with its own SRAM, DMA, AXI ports and control processor, ordered by cluster event wires and two ISA commands | No shared-resource arbitration inside the IP; one core design to verify; the driver sees N identical cores | Partial results meet in system memory; cores cannot share weights on chip | REF-intel-npu4 replicates engines (TECH-08) |
| B | One larger array (128x128) sold as the four-core configuration | Shared SRAM, no inter-core traffic | A different core to design, verify and harden; breaks the one-driver promise at the hardware level | — |
| C | Keep the four-core claim as a multiplied KPI only | No work | Not architected; fails G3-H9 and G4-H1 | Review |

## Decision

1. **Option A, the four-core configuration.**
   - **Peak.** Four DP-01 cores at 1.25 GHz give 40.96 TOPS, modelled as DP-07 (RUN-08a454b4ed).
   - **Cluster events.** Each core has a 2-bit core-number strap and 4-bit cluster event inputs and outputs, which the integrator wires core to core [A1]. EVT.SIGNAL (0x33) raises one event line; EVT.WAIT (0x34) stalls the core's descriptor queue until a chosen set of lines has risen (CLIENTNPUIP-AP-ISA).
   - **Registers.** CORE_ID and CORE_COUNT let one driver and compiler build serve one to four cores (REQ-SW-001).
   - **Model split.** The compiler splits each layer's output channels across the cores; partial results meet in system memory between EVT.SIGNAL and EVT.WAIT.
   - **Verification.** REQ-PERF-011 is verified by analysis at G4 and by a four-core simulation in S6 (CLIENTNPUIP-AP-VERIFICATION-PLAN). It has no KPI row, because the KPI table judges the single core against one-core caps.
2. **FP16 is kept**, native at half the INT8 rate with a defined summation order and a golden function (ADR-0006, REQ-NUM-004).
3. **The 16-bit non-GEMM path is final.** INT16 softmax with a causal valid length, and INT16 RMSNorm, SiLU and RoPE, each with a golden function and production-size vectors (RUN-4d67b85c11).
4. **The firmware path is final** (REQ-SEC-003).
   - The SoC root of trust verifies the firmware image in system memory, then writes FW_BASE and FW_LEN and sets FW_AUTH. These are secure-only registers of BLK-pmu's always-on front end.
   - FW.BOOT (0x60) makes BLK-dma copy the image into BLK-ret-sram. BLK-ctrl leaves reset only after the copy completes with FW_AUTH set.
   - The host cannot write FW_AUTH, and a write to FW_BASE or FW_LEN clears it.
5. **MVP non-goals**, each recorded so G4 can call the feature set final:
   - **FP8 and MX formats.** No REQ asks for them; the group-scaled INT4 of ADR-0006 covers the LLM path.
   - **Weight or activation sparsity.** It gives little gain on transformer activations (TECH-09) and no REQ asks for it.
   - **KV-cache compression.** The KV cache is 33.69 MB of WL-01's 2012 MB decode traffic (RUN-9db2c733be), so compressing it moves decode by under 2%.
   - **More than two contexts and a programmable vector unit.** These are CAND-03's features, the fallback of ADR-0005.

## Consequences

- **Positive.**
  - DP-07 decodes WL-01 at 47.71 tokens/s, and returns WL-02's and WL-03's first tokens in 30.01 and 202 ms, on a 96 GB/s share of the SoC's memory (RUN-08a454b4ed).
  - Every feature the SRS names is either designed with a golden function or recorded as a non-goal.
- **Negative, accepted.**
  - DP-07 is 4.957 mm² and 3.668 W at its mapped utilisation (RUN-08a454b4ed), four cores' worth: it exceeds the one-core caps by construction and is marked infeasible in the sweep.
  - Decode scales with the integrator's bandwidth, not with the core count.
  - Cross-core reductions go through system memory.
- **Follow-ups.**
  - The S5 Port table carries the event wires and the core-number strap.
  - The register map carries CORE_ID, CORE_COUNT and the firmware registers.
  - The verification plan has a four-core analysis row and a firmware-boot row.
- **How to revisit.**
  - A licensee who needs on-chip weight sharing across cores: a shared L2 is a new block and an ECO.
  - A REQ for FP8 or MX after an MRD change: a new ADR on numerics.

## Assumptions

- [A1] Four cores need a 2-bit core number. With four event lines per core, line j of core i's outputs drives line i of core j's inputs, so each line has one source and one destination core; a core's line to itself is tied off. A one-core build ties all of them off.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-PERF-011, REQ-NUM-004, REQ-SEC-003, REQ-SW-001.
