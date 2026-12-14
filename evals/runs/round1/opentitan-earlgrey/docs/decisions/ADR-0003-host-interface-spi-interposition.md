# ADR-0003: Host interface is quad SPI with flash interposition and a reset gate

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect, requirements-engineer
- Stage: S3
- Related: REQ-IF-001, REQ-IF-002, REQ-SEC-002, COMP-google-titan, COMP-microsoft-cerberus

## Context

First-instruction integrity needs the RoT between the host and its boot flash (COMP-google-titan, COMP-microsoft-cerberus in competitors.md), plus control of the host reset.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | SPI device to the host, SPI host to the flash, GPIO reset gate | Matches published data-centre designs; simple | Adds a hop on the flash path | COMP-google-titan |
| B | Measured boot over I2C or LPC like a TPM | No flash path change | No first-instruction integrity | COMP-infineon-optiga-tpm-slb-9670 |
| C | eSPI host interface | Modern platform bus | More complex; not needed for flash interposition | interfaces.md OI-01 |

## Decision

Option A, quad SPI at up to 50 [A1] MHz on both sides, because it gives first-instruction integrity with standard flash parts.

## Consequences

- Positive: meets REQ-SEC-002 and REQ-PERF-002.
- Negative: eSPI platforms need an open item (interfaces.md OI-01).
- How to revisit: platform owners require eSPI.

## Assumptions

- [A1] SPI rate of REQ-IF-001 and REQ-IF-002.

## Sources

- None beyond the project files named above.
