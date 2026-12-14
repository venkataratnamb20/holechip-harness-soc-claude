# ADR-0001: Pilot PDK and shuttle

- Status: Proposed
- Date: 2026-12-14
- Deciders: product-manager (draft), chief-architect; user agreement pending
- Stage: S1
- Related: WL-14, IDEA-06, RISK-007, RISK-008

## Context

The pilot test die must run WL-14 bit-exact and hold a RISC-V core, a small vector and matrix datapath and local SRAM in about 4 mm2 [A1] on the project PDK, IHP SG13G2. Production silicon is the partners' job at modern nodes, so the pilot proves function and the compiler path, not product energy.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Europractice IHP SG13G2 open-source MPW | Area fits the full pilot; project PDK; 20 bare dies | Price for the concept year unverified | nre-cost-model.md, Shuttle options, option A [S1] |
| B | Tiny Tapeout IHP run | Cheapest; dev kit included | Tiles too small for the full pilot; chips on loan | nre-cost-model.md, option B [S1] |
| C (do nothing) | FPGA only, no pilot die | No silicon cost | No silicon evidence of the flow before partners commit | ideation.md, IDEA-06 [S2] |

## Decision

We choose option A as primary with option B as backup for a matrix-engine slice, because only A fits the full pilot on the project PDK.

## Consequences

- Positive: one die exercises the whole engine and the compiler path.
- Negative and accepted trade-offs: 130 nm [A2] energy does not predict partner-node energy (RISK-008).
- Follow-ups: S3 writes `[Pilot]` requirements for area, clock and SRAM; S12 re-verifies the shuttle (RISK-007).
- How to revisit: a 2025 Europractice schedule that misses the plan, or a price far above the assumption in nre-cost-model.md.

## Assumptions

- [A1] Pilot area estimate from nre-cost-model.md, assumption A2 there.
- [A2] IHP SG13G2 is a 130 nm class process; node size as commonly stated for SG13G2, to be confirmed from the PDK documents in S3.

## Sources

- [S1] Project file `docs/business/nre-cost-model.md`, revision r1, section Shuttle options.
- [S2] Project file `docs/business/ideation.md`, revision r1.
