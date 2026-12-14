# ADR-0003: Host interface through the coprocessor port with coherent DMA

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect, requirements-engineer
- Stage: S3
- Related: REQ-IF-001, REQ-IF-002, REQ-IF-003, REQ-SEC-001, SPEC-015, SPEC-016, SPEC-017, COMP-nvidia-nvdla-2048-mac

## Context

The brief requires attachment through the lab's tightly coupled coprocessor port and coexistence with an OS and virtual memory (MR-002, MR-003). NVDLA uses a memory-mapped control bus and a separate data bus with physical addresses (competitors.md).

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Custom instructions over the coprocessor port; DMA on the coherent system bus to the shared L2; private TLB backed by the host page-table walker | Meets the brief; user-space use under Linux; shares caches | Tied to the lab's core generators | MR-002, MR-003 |
| B | Memory-mapped registers plus a non-coherent DMA engine with physical addresses | Portable to any SoC | Needs a kernel driver and pinned buffers; hides VM effects the lab wants to study | COMP-nvidia-nvdla-2048-mac |
| C (do nothing) | Use an existing standalone accelerator | No design effort | Fails MR-002 and MR-003 | competitive-brief.md |

## Decision

We choose option A because it is the brief's constraint and the source of the main differentiator (SoC integration realism).

## Consequences

- Positive: the accelerator runs from Linux user processes with page protection (REQ-SEC-001).
- Negative: TLB misses add latency; the 4-entry [A1] TLB size must be checked against WL-08 in S4.
- Follow-ups: REQ-IF-001 to REQ-IF-003; interfaces.md.
- How to revisit: if WL-08 overhead exceeds 10% [A2] in simulation.

## Assumptions

- [A1] TLB size from REQ-IF-003.
- [A2] Overhead target from REQ-PERF-006.

## Sources

- None external.
