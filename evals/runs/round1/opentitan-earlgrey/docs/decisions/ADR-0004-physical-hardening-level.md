# ADR-0004: Physical hardening limited to glitch detection in the first release

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect, product-manager
- Stage: S3
- Related: REQ-SEC-010, MR-013, RISK-010

## Context

The brief puts logical security first and leaves physical hardening open. Certification at FIPS 140-3 Level 2 (REQ-SEC-009) does not demand side-channel resistance [A1].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Clock and supply glitch detectors with alerts only | Small; testable | No side-channel protection | MR-013 Could |
| B | Masked crypto and shielding | Higher attack resistance | Large area and schedule cost | RISK-010 |
| C (do nothing) | No physical countermeasures | Smallest | Easy fault attacks on boot | RISK-010 |

## Decision

Option A for the first release; keep the crypto architecture ready for masking (B) in a later release.

## Consequences

- Negative: side-channel attacks remain a risk (RISK-010).
- How to revisit: a published attack on a comparable open core, or a certification target above Level 2.

## Assumptions

- [A1] FIPS 140-3 Level 2 physical requirements are tamper evidence, not side-channel resistance; recalled, not verified in this run.

## Sources

- None beyond the project files named above.
