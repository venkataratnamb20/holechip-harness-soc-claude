# ADR-0002: Core and ISA (the "numerics" decision for a non-ML SoC)

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect
- Stage: S3
- Related: REQ-PROC-005, REQ-PERF-001, SPEC-001, SPEC-002, COMP-openhw-cv32e20

## Context

The brief asks for an existing small RISC-V core that students can read [S1]. The decision-record skill lists "numerics" as a Phase 1 decision; for a microcontroller it becomes the core and ISA choice. The CV32E20 core offers an RV32IMC two-stage "small" configuration at 26.60 kGE and 2.47 CoreMark/MHz, and an RV32EC "micro" configuration at 16.85 kGE and 0.904 CoreMark/MHz [S2].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | RV32IMC two-stage core (CV32E20 small class) | Meets the 2.0 CoreMark/MHz floor; GCC default target; readable | Larger than the micro configuration | [S2], REQ-PERF-001 |
| B | RV32EC micro configuration | Smallest | 0.904 CoreMark/MHz misses REQ-PERF-001; 16 registers confuse students | [S2] |
| C | Bit-serial core | Tiny area | Very slow; unusual microarchitecture for a first course | judgement |

## Decision

We choose option A because it is the smallest configuration that meets REQ-PERF-001 with a mainstream toolchain target.

## Consequences

- Positive: standard RV32IMC GCC target; known CoreMark figure.
- Negative: about 0.19 mm² of the 1.08 mm² core area [A1] (ppa-budget.md).
- Follow-ups: REQ-PROC-005, SPEC-001, SPEC-002.
- How to revisit: if the core area squeezes the student area below 25% [A2].

## Assumptions

- [A1] Core and core-area estimates from ppa-budget.md.
- [A2] Student-area floor from REQ-AREA-002.

## Sources

- [S1] Project Finch concept brief, concept date 2024 (project input `brief.md`).
- [S2] OpenHW Group, CVE2 (CV32E20) README, https://github.com/openhwgroup/cve2 (accessed 2026-12-14).
