# ADR-0001: Pilot form is an FPGA prototype

- Status: Proposed
- Date: 2026-12-14
- Deciders: product-manager (drafted), chief-architect (to accept)
- Stage: S1
- Related: IDEA-01, IDEA-02, WL-09, RISK-007

## Context

The harness assumes an open-PDK shuttle pilot. At the 2019 concept date no open-PDK shuttle existed [A1], and the process node is not fixed (brief). The coalition still needs to prove the boot ROM, crypto and host-flash flow before releasing the design.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | FPGA prototype | Open, cheap, fast; proves the logical flow | No evidence on flash, OTP, entropy source or physical attacks | nre-cost-model.md `pilot-fpga-prototype` |
| B | Partner MPW with embedded flash | Silicon evidence for flash, OTP, entropy | NDA PDK; layout not publishable; partner cost | nre-cost-model.md shuttle options |
| C (do nothing) | Release without a pilot | No pilot cost | Untested boot flow at release | brief |

## Decision

Option A, because the first risk is the logical boot and crypto flow, which an FPGA proves openly; silicon evidence comes from partners' tape-outs.

## Consequences

- Positive: open, repeatable pilot.
- Negative: analog and memory macros (embedded flash, OTP, entropy source) stay unproven until a partner tapes out (RISK-007).
- How to revisit: a partner commits to an MPW before the release.

## Assumptions

- [A1] Open-PDK shuttles started after 2019 (shuttle-selection reference).

## Sources

- None beyond the project files named above.
