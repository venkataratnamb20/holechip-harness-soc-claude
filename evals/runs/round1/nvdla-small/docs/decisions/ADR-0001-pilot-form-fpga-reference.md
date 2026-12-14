# ADR-0001: Pilot form is an FPGA reference platform, not a shuttle tile

- Status: Proposed
- Date: 2026-12-14
- Deciders: product-manager (drafted), chief-architect (to accept)
- Stage: S1
- Related: IDEA-05, WL-09, RISK-007

## Context

The harness plan assumes an open-PDK shuttle pilot. At the 2017 concept date no open-PDK shuttle existed [A1], the brief assumes no foundry, and its success test is an FPGA reference flow plus a working driver. A pilot is still needed to prove the RTL, driver and compiler before the open release.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | FPGA reference platform | Proves the full stack end to end; cheap; same open licence | No silicon power or area evidence | nre-cost-model.md, scenario `pilot-fpga-reference` |
| B | Commercial MPW test chip | Silicon area and power evidence | NDA PDK, views not publishable, about USD 1.68 M [A2] | scenario `testchip-mpw-28nm` |
| C (do nothing) | Release without a pilot | No pilot cost | Unproven driver and compiler flow at release | brief success criteria |

## Decision

We choose A, because it proves the brief's success criterion (FPGA flow and driver end to end) at the lowest cost and keeps every artifact open.

## Consequences

- Positive: pilot is open and repeatable by integrators.
- Negative and accepted trade-offs: area and power targets stay analysis-based until a third party or option B tapes out.
- Follow-ups: RISK-007; pilot rows in the SRS verified by Simulation and FPGA Demonstration.
- How to revisit: two or more integrators ask for silicon evidence before adoption.

## Assumptions

- [A1] Open-PDK shuttle programmes started after 2017 (shuttle-selection reference).
- [A2] Test-chip NRE from `docs/business/nre-cost-model.md`, all lines estimates.

## Sources

- None beyond the project files named above.
