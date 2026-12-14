# ADR-0002: Reuse a small open RV32IMC core

- Status: Proposed
- Date: 2026-12-14 (as-of 2024-06-30)
- Deciders: chief-architect
- Stage: S3
- Related: REQ-PERF-001, REQ-PERF-002, REQ-AREA-003

## Context

The brief asks for a small RISC-V core from existing open IP; WL-06 asks for at least 2.0 [A1] CoreMark/MHz and the logic cap is 55 [A2] kGE.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Small RV32IMC configuration (Ibex "small": 26.6 kGE, 2.47 CoreMark/MHz) | Meets WL-06; verified configuration | Core RTL is large to read; vendored | [S1] |
| B | RV32EC "micro" configuration (16.85 kGE, 0.904 CoreMark/MHz) | Smallest | Misses WL-06; little verification | [S1] |
| C | Higher-performance RV32 core | Faster | More area; harder to read | COMP-pulp-platform-pulpissimo |

## Decision

Option A, the smallest verified configuration that meets WL-06.

## Consequences

- The core is vendored and excluded from the RTL line count (WL-01).

## Assumptions

- [A1] WL-06 target.
- [A2] REQ-AREA-003 cap.

## Sources

- [S1] lowRISC Ibex README configuration table, https://github.com/lowRISC/ibex (stored copy; configurations predate the as-of date).
