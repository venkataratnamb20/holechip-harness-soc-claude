# ADR-0003: On-chip bus and host access (the "host interface" decision)

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect, requirements-engineer
- Stage: S3
- Related: REQ-IF-001, REQ-IF-005, REQ-DBG-001, REQ-DBG-002, SPEC-004, SPEC-009, COMP-epfl-x-heep, COMP-efabless-caravel

## Context

The brief asks for a simple standard on-chip bus and a debug port, with a clear area for student designs [S1]. X-HEEP uses OBI [S2]; Caravel gives the user project a Wishbone port to its management SoC [S3]. For a teaching chip the "host" is the bench computer, reached through JTAG and the UART.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | OBI everywhere; JTAG debug loads programs into SRAM; no boot ROM | Native to the reused core family; one protocol to read; no ROM content | No boot without a debugger | [S2], REQ-IF-001 |
| B | AXI4 with AXI-Lite peripherals | Industry standard | Several channels; harder to read | judgement |
| C | Wishbone | Simple, common in open shuttles | Different from the core's native protocol; needs adapters | [S3] |

## Decision

We choose option A because a single, simple protocol native to the core keeps the whole SoC readable, and JTAG loading avoids maintaining a boot ROM.

## Consequences

- Positive: one bus protocol for students to learn; student area uses the same ports.
- Negative: every boot needs a JTAG probe; a ROM bootloader can be added later as a student project.
- Follow-ups: REQ-IF-001, REQ-IF-005, REQ-DBG-002.
- How to revisit: if courses need standalone boot without a debugger.

## Assumptions

- None.

## Sources

- [S1] Project Finch concept brief, concept date 2024 (project input `brief.md`).
- [S2] EPFL, X-HEEP preprint arXiv:2401.05548v1, https://arxiv.org/html/2401.05548v1 (accessed 2026-12-14).
- [S3] Efabless, Caravel README, https://foss-eda-tools.googlesource.com/third_party/shuttle/sky130/mpw-002/slot-011/+/de4a4d45d3ccc4305667eadc5fcd92a52ec65a52/caravel/README.rst (accessed 2026-12-14).
