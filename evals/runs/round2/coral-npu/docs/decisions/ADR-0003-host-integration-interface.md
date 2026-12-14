# ADR-0003: Host and integration interface

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, requirements-engineer
- Stage: S3
- Related: REQ-IF-001, REQ-IF-002, REQ-IF-003, REQ-MEM-002, COMP-arm-ethos-u85

## Context

Wren is IP inside a partner SoC; the partner's interconnect decides what integrates without glue [S1]. Licensed IP in the segment uses AXI (Ethos-U85: up to six 128-bit AXI ports) [S2]. The control core runs run-to-completion C jobs that the host starts and that end with an interrupt [S1].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | One AXI4 manager (128-bit) for memory, one AXI4 subordinate (32-bit) for control and local-memory access, one interrupt and one wake input | Standard in Arm and RISC-V SoCs; enough for 1.0 GB/s weight streaming | Two ports to verify | [S2] |
| B | Custom coprocessor interface to a host RISC-V core | Lowest latency | Ties Wren to one host core; fewer adopters | [A1] |
| C (do nothing) | Leave it to each partner | none | Every partner writes glue logic | [A1] |

## Decision

We choose option A because AXI4 is what the segment's SoCs already use, and it carries the REQ-MEM-002 bandwidth with margin.

## Consequences

- Positive: drops into Arm- and RISC-V-based SoCs; the FPGA board's AXI fabric hosts it unchanged.
- Negative and accepted trade-offs: no cache coherence with the host.
- Follow-ups: interfaces.md rows; AXI protocol checks in S5.
- How to revisit: a launch partner needs a coherent or coprocessor port.

## Assumptions

- [A1] Judgement on partner integration effort.

## Sources

- [S1] Project file `docs/requirements/srs.md`, revision 0.1 (2026-12-14).
- [S2] Project file `docs/competition/competitors.md`, revision r1 (2026-12-14).
