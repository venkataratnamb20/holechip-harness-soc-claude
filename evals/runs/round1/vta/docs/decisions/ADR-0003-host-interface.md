# ADR-0003: Host interface

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect (draft); user agreement pending
- Stage: S3
- Related: REQ-IF-001, REQ-IF-002, REQ-IF-003, REQ-IF-004, SPEC-506, SPEC-507

## Context

The accelerator lives in the FPGA fabric next to an ARM host that runs the driver and the RPC server (MR-006). The device offers 64-bit AXI high-performance ports to DRAM [S1].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | AXI4 master on an HP port for DMA, AXI4-Lite slave for control, polled completion flag; RPC over the board's Ethernet | Explicit DMA visible to the compiler; simple driver | Polling costs host cycles | [S1] |
| B | Coherent ACP port for DMA | Cache-coherent | Lower bandwidth than HP ports for streaming (assumption) | judgement |
| C | Interrupt-driven completion | Host can sleep | More driver complexity for a research build | judgement |

## Decision

We choose option A because explicit, non-coherent DMA is itself a study object (MR-003) and keeps the driver simple.

## Consequences

- Positive: compiler controls every transfer.
- Negative and accepted trade-offs: the runtime flushes caches around DMA.
- Follow-ups: measure sustained DMA bandwidth (IO-01).
- How to revisit: polling overhead shows up in WL-03 latency.

## Assumptions

- [A1] None beyond the cited source.

## Sources

- [S1] Xilinx DS190 v1.11.1, 2018-07-02: four 64-bit AXI HP ports. https://ranger.uta.edu/~jlosh/Xilinx/Zynq-7000_SoC_Overview.pdf
