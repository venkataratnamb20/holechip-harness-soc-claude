# ADR-0003: AXI4 memory master and APB register slave as the host interface

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect, requirements-engineer
- Stage: S3
- Related: REQ-IF-001, REQ-IF-002, REQ-IF-003, MR-006

## Context

The brief asks for simple standard buses that fit existing SoC interconnects, with the host CPU scheduling work. The memory port must share DRAM with the host and carry at most 1.0 GB/s [A1].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | AXI4 master (64-bit) plus APB slave plus one interrupt | Ubiquitous in ARM-based IoT SoCs; APB is simple for registers | Two bus protocols to verify | MR-006 |
| B | AXI4 master plus AXI4-Lite slave | One protocol family | AXI4-Lite is heavier than APB for a register file | MR-006 |
| C | Custom memory port with an adapter kit | Simplest core | Every integrator writes glue logic | brief |

## Decision

Option A, because APB and AXI4 are the most common peripheral and memory buses in the target SoCs and keep the register slave trivial; 64-bit data gives 4.0 GB/s peak at the reference clock [A2], four times the sustained need.

## Consequences

- Positive: drop-in for common interconnects; register slave reusable on FPGA.
- Negative: an AXI4-Lite-only SoC needs a bridge.
- Follow-ups: REQ-IF-001 to REQ-IF-003; interfaces.md.
- How to revisit: two integrators request a different register bus.

## Assumptions

- [A1] Bandwidth cap of REQ-MEM-003.
- [A2] 64 bits ÷ 8 × 500 MHz reference clock of REQ-CLK-001.

## Sources

- None beyond the project files named above.
