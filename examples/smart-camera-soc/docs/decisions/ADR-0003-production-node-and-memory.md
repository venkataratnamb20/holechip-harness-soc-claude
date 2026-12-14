# ADR-0003: Production node 22 nm planar, with 2 Gb DDR3L x16 in the package

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, product-manager; accepted by the example's product owner (the agent running this worked example; no user was present)
- Stage: S3
- Related: REQ-PROC-001, REQ-MEM-001, REQ-MEM-002, REQ-MEM-003, SPEC-030, SPEC-070, RISK-009, RISK-010, RISK-015

## Context

The MRD needs a camera SoC with no DRAM on the camera board (MR-007) at a price below the USD 12 reference (MR-008) [S1]. The low-cost references put 1 Gb or 2 Gb of 16-bit DDR3L in a QFN128 package [S2]; the mainstream references use 10 nm and 16 nm FinFET nodes with external 32-bit LPDDR4 [S3]. The production NRE model assumed a 22 nm mask set of USD 1.5 M and a total of USD 23.02 M [S4].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | 22 nm planar, 2 Gb DDR3L x16 in package (DDR3L-1866) | Lowest mask and IP cost of the options; matches the RV1106G3 integration level; board needs no DRAM | 3,732 MB/s peak bounds the pipeline (RISK-010); older node costs power against FinFET parts | [S2][S4][S5] |
| B | 16 or 12 nm FinFET, external 32-bit LPDDR4 | More bandwidth and lower power per operation | Higher mask and IP cost; board DRAM cost; breaks MR-007 | [S3] |
| C | 22 nm, external 32-bit LPDDR4 | Bandwidth headroom | Board DRAM cost; breaks MR-007 | [S3] |

## Decision

We choose option A because it meets MR-007 and MR-008 at the lowest NRE, and the DRAM traffic plan of the PPA budget (2,294 MB/s, 61% of peak) fits under the 70% cap [S5].

## Consequences

- Positive: single-package camera board; RV1106-class board cost; lowest production NRE of the options.
- Negative and accepted trade-offs: the bandwidth headroom is 318 MB/s [S5]; 4K or a second sensor would not fit (out of scope by the MVP scale).
- Follow-ups: DRAM traffic model in S4 (RISK-010); 22 nm library anchors for die area (RISK-015); DRAM die quotes (RISK-011) [S5].
- How to revisit: the traffic model exceeds 70% of peak [S5], or a foundry quote makes a FinFET node cheaper per die.

## Sources

- [S1] Project file `docs/product-research/concept/mrd.md`, version 1.0: MR-007, MR-008.
- [S2] Rockchip, "RV1106 Datasheet", Rev 1.8, 2025-03-12: 1 Gb or 2 Gb DDR3L x16 in package, QFN128. https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf
- [S3] Project file `docs/product-research/competition/competitors.md`, version 1.0: CV25S 10 nm and AM62A3 16 nm with external 32-bit LPDDR4.
- [S4] Project file `docs/product-research/concept/nre-cost-model.md`, version 1.0: 22 nm mask set estimate USD 1.5 M; production NRE USD 23.02 M.
- [S5] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: DRAM bandwidth tree, 2,294 MB/s of 3,732 MB/s peak, headroom 318 MB/s under the 70% cap.
