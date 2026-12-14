# ADR-0003: OBI bus fabric and JTAG debug

- Status: Proposed
- Date: 2026-12-14 (as-of 2024-06-30)
- Deciders: chief-architect, requirements-engineer
- Stage: S3
- Related: REQ-IF-001, REQ-IF-005, REQ-DBG-001, COMP-epfl-x-heep

## Context

The brief asks for a simple standard on-chip bus and a debug port; students must read the interconnect.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | OBI, the core's native bus, with a small crossbar; JTAG to a RISC-V debug module | No protocol bridges; used by open platforms | Less known than AXI | COMP-epfl-x-heep |
| B | AXI4 or AXI4-Lite | Widely known | Bridges and more RTL to read | — |
| C | Wishbone | Simple | Bridge from the core's bus | COMP-efabless-caravel |

## Decision

Option A: no bridges, least RTL. Debug through a JTAG port to a RISC-V debug module, which also loads programs (REQ-DBG-001).

## Consequences

- Students learn OBI; an AXI bridge can be added in the user area if needed.

## Assumptions

- None.

## Sources

- None beyond the project files named above.
