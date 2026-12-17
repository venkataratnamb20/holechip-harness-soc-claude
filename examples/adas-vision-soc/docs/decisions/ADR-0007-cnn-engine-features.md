# ADR-0007: CNN engine features: accumulator buffer, write-back activation, no INT16 mode, vector-DSP program memory

- Status: Proposed
- Date: 2026-12-17
- Deciders: chief-architect with the compiler-engineer and the ml-numerics-engineer (proposed in S4; the user accepts at G3)
- Stage: S4
- Related: REQ-NUM-001, REQ-NUM-002, REQ-NUM-006, REQ-PERF-001, REQ-PERF-002, REQ-PERF-004, REQ-SW-001, ADR-0003, ADR-0006, DP-06, RISK-018, RISK-022

## Context

The G3 pre-review found the engine of ADR-0006 incomplete: a weight-stationary array of 64 rows had nowhere to keep the partial sums of reductions up to 3 x 3 x 512 = 4,608 terms; SiLU after every YOLOX-S convolution was left to the vector DSP "for later"; the INT16 fallback of REQ-NUM-006 (Could) was undecided; the vector DSP had no program memory or boot path; the descriptor set could not express ResNet's padded pool, YOLOX's SPP pools and Focus stem, and promised to prefetch 33.35 MB of lane-head weights into a 512 KiB cache [S1]. S5 cannot freeze ports and registers on open features.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A1 | Accumulator buffer in BLK-cnn-array: two banks of 256 positions x 64 columns x INT32 (128 KiB), SECDED, read-modify-write per pass | Mapping 0.9152, 0.9756 and 0.9226 on the three networks (64 x 64); weight-tile reloads at 16 bytes per cycle | 0.29 mm² of cell area | RUN-2c9dfdb0d9; ADASVISIONSOC-AP-DESIGN-SPACE A9 |
| A2 | Partial sums in the shared SRAM | No new memory | 512 GB/s of read-modify-write against 256 GB/s of SRAM | ADASVISIONSOC-AP-ARCHITECTURE-SPEC A1, A2 |
| A3 | 64-position accumulator | 0.07 mm² | Mapping falls to 0.8378 on ResNet50-v1.5 (64-cycle chunks barely cover weight loads) | RUN-2c9dfdb0d9 |
| B1 | Requantisation plus a 256-entry activation table per column at write-back (ReLU, SiLU, sigmoid) | SiLU costs no extra pass over YOLOX-S's activations | 0.2 mm² for both copies | ADASVISIONSOC-AP-DESIGN-SPACE A9 |
| B2 | SiLU on the vector DSP after each convolution | No array change | An extra read and write of every YOLOX-S activation tensor | ADASVISIONSOC-AP-ISA |
| C1 | No INT16 activation mode; a layer that misses accuracy is fixed by per-channel calibration or quantisation-aware fine-tuning in the toolkit (REQ-SW-002) | Keeps the array 8 x 8 bits | REQ-NUM-006 (Could) is not met | ADR-0003 |
| C2 | INT16 activations by two INT8 passes | Meets REQ-NUM-006 | Unsigned low byte needs a 9-bit operand path; a second golden function and descriptor format | — |
| D1 | Vector-DSP program memory of 32 KiB with SECDED, loaded by the DMA from the signed image at boot and checked by CRC before release | A boot path, protected program store | 0.07 mm² | ADASVISIONSOC-AP-REGISTER-MAP |
| E1 | Descriptor format 2: `POOL` padding and average mode, `CONV` pad value, Focus as one 6 x 6 / 2 / 2 `CONV`, strided DMA, `DMA.STREAM` for weights larger than the cache | Every operator of the four networks maps; bit-exact golden tests for Focus and SPP | A format change for the compiler and runtime before their first release | RUN-48f4732fb8 |

## Decision

We choose A1, B1, C1, D1 and E1. The accumulator depth of 256 positions is the shortest that keeps every weight-tile load hidden behind a stream at least as long as the array is deep (RUN-2c9dfdb0d9); the lockstep copies share its storage, protected by SECDED with the address in the code, and duplicate its adders, which the comparators check. The lane head's weights stream through two 256 KiB halves of the weight cache at DRAM speed; nothing claims to prefetch them. REQ-NUM-006 is not met in this product version; the user accepts or rejects that at G3.

## Consequences

- Positive: every reduction of the networks (at most 4,608 terms, 72 passes) runs on the array with INT32 partial sums that never leave INT32 (golden function `folded_dot_i8`, RUN-48f4732fb8); YOLOX-S needs no vector-DSP pass for SiLU; the ISA maps every layer (ADASVISIONSOC-AP-ISA); the vector DSP has a boot path.
- Negative: 1.29 mm² of engine cell area outside the array (ADASVISIONSOC-AP-DESIGN-SPACE A9); descriptor format 2 is incompatible with format 1; a network layer that misses the INT8 accuracy target has no hardware INT16 fallback (RISK-022).
- Follow-ups: S6 lays out the descriptor fields and the vector-DSP firmware ABI; the S7 cycle-level simulation measures the accumulator's bank conflicts.

## Sources

- [S1] Independent G3 pre-review of the project (plugin evaluation report `adas-vision-soc`, 2026-12-17), blocking items 1 and 3; and project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): REQ-NUM-006 (Could), REQ-SW-001, REQ-SW-002.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-17 | chief-architect | Proposed: accumulator buffer, write-back activation, no INT16 mode, vector-DSP program memory, descriptor format 2 |
| 0.2 | 2026-12-17 | chief-architect | Re-recorded RUN-097d778c28 as RUN-48f4732fb8 and RUN-376a8c24c0 as RUN-2c9dfdb0d9 after formatting the golden model and the mapping script; results unchanged |
