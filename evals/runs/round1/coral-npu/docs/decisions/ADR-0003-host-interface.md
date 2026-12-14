# ADR-0003: Host interface for the IP and the pilot

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect (draft); user agreement pending
- Stage: S3
- Related: REQ-IF-001, REQ-IF-002, REQ-IF-004, SPEC-018, SPEC-019, SPEC-508, MR-009

## Context

Partners integrate the IP inside their SoCs on a standard on-chip bus (MR-009). The pilot test die needs a host link that a microcontroller board can drive with few pins.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | AMBA AXI4 manager and subordinate for the IP; SPI target and JTAG on the pilot | AXI4 is the common SoC fabric; competitors expose AXI | Partners on other fabrics add a bridge | COMP-arm-ethos-u85 exposes up to six 128-bit AXI interfaces [S1] |
| B | TileLink for the IP | Native to several open RISC-V cores | Less common in commercial wearable SoCs | judgement |
| C (do nothing) | Decide in S4 | — | Interface spec cannot be written | — |

## Decision

We choose option A because it matches the integration practice of the incumbent IP and the partners' fabrics.

## Consequences

- Positive: no bridge for most partners; the pilot needs 13 signal pins [S2].
- Negative and accepted trade-offs: TileLink users need a bridge.
- Follow-ups: AXI4 protocol checkers in the S7 verification plan.
- How to revisit: a launch partner on a different fabric.

## Assumptions

- [A1] None beyond the interface spec's own.

## Sources

- [S1] Project file `docs/competition/competitors.md`, revision r1.
- [S2] Project file `docs/requirements/interfaces.md`, revision 0.1.
