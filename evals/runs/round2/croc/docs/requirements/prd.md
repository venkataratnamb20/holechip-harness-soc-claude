# Product requirements document: Finch open teaching SoC

**Product:** Finch open teaching SoC
**Revision:** 0.1
**Date:** 2026-12-14 (as-of 2024-06-30)
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)

## 1. Product overview and scope

Finch is a minimal, readable RISC-V microcontroller SoC that students take to silicon with open tools and an open 130 nm PDK [S1], and that researchers reuse as a host (IDEA-01, IDEA-02). The first shuttle chip is the product; there is no separate production track (ADR-0001).

| Scope | In | Out |
| --- | --- | --- |
| Shuttle chip (pilot) | Core, bus, UART, GPIO, timer, debug, SRAM, user area, pad ring | Operating systems, security functions, analog blocks |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome |
| --- | --- | --- | --- | --- |
| UC-01 Read and run the flow | Student | WL-01 to WL-03 | Course start | Student reproduces the GDS |
| UC-02 Tape out | Two students | WL-04 | Shuttle date | GDS accepted |
| UC-03 Bring-up | Teaching assistant | WL-05, WL-09 | Chips arrive | Hello-world on the serial port |
| UC-04 Host a block | Researcher | WL-08 | Research tape-out | Block reachable on the bus |

## 3. Non-goals

- Configurability beyond the user area; high clock rates; security features; analog IP.

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The SoC RTL, excluding vendored core and debug IP, shall stay within 5000 [A1] lines. | MR-001 | Must | <= 5000 [A1] lines counted by the line-count script |
| PR-002 | Every flow script shall stay within 1500 [A2] lines in total. | MR-001 | Must | <= 1500 [A2] lines |
| PR-003 | The full RTL-to-GDS flow shall finish within 1 [A3] hour in a container on a 4-core [A3] laptop. | MR-002 | Must | <= 1 [A3] hour wall-clock |
| PR-004 | All RTL, scripts and software shall carry open-source licences. | MR-003 | Must | pass: licence audit finds no closed file |
| PR-005 | The chip shall be built with an open 130 nm-class PDK on a low-cost multi-project shuttle within the shuttle's small-die offer. | MR-004 | Must | pass: shuttle precheck accepts the GDS |
| PR-006 | Two students shall reach sign-off within 6 [A4] weeks from a working RTL release. | MR-005 | Must | <= 6 [A4] weeks in the first course round |
| PR-007 | The returned chip shall boot a program loaded through the debug port and print over the serial port. | MR-006 | Must | pass: serial output matches RTL simulation |
| PR-008 | The SoC shall provide a RISC-V core, a standard on-chip bus, a serial port, GPIO, a timer and a debug port from existing open IP. | MR-007 | Must | pass: each block present and tested in simulation |
| PR-009 | The SoC shall reserve a user area of at least 25% [A5] of the core area with a bus port for student designs. | MR-008 | Must | >= 25% [A5] of core area |
| PR-010 | The SoC shall run control firmware at no less than 2.0 [A6] CoreMark/MHz and 50 [A7] MHz. | MR-009 | Should | >= 2.0 [A6] CoreMark/MHz and >= 50 [A7] MHz |
| PR-011 | The chip shall fit a low-cost standard package and a simple lab board. | MR-010 | Should | pass: packaged parts mount on the lab board |
| PR-012 | The documentation shall let another university reproduce the flow without help. | MR-011 | Should | pass: an outside team reproduces the GDS from the documentation |

## 5. Release criteria

| Release | Criteria | Evidence |
| --- | --- | --- |
| First tape-out | PR-001 to PR-006 and PR-008, PR-009 met | Gate records, flow logs |
| First chip validated | PR-007 on silicon | Bring-up report |

## 6. Requirement quality review

| Check | Result |
| --- | --- |
| One `shall` and a measurable criterion per row | pass |
| Every `Must` MR covered | pass |

## 7. Open issues

- OI-01: next free-MPW date (RISK-007); owner program-manager.

## Sources

- [S1] IHP-Open-PDK README (SG13G2, 0.13 µm). https://github.com/IHP-GmbH/IHP-Open-PDK

## Assumptions

- [A1] WL-01 target.
- [A2] WL-02 target.
- [A3] WL-03 target.
- [A4] WL-04 target.
- [A5] WL-08 target.
- [A6] WL-06 target.
- [A7] WL-07 target.
